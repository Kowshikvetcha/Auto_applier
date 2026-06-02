"""
Per-user pipeline orchestrator.
Drives the full state machine: source → normalize → match → tailor → submit.
"""

from __future__ import annotations

import structlog
from datetime import datetime, timezone
from pathlib import Path

from sqlmodel.ext.asyncio.session import AsyncSession

from jobagent.match.rank import score_job
from jobagent.match.rules import passes_hard_filters
from jobagent.models import (
    Application,
    ApplicationStatus,
    FileRecord,
    Job,
    JobStatus,
    MatchResult,
    Run,
    TailoredArtifact,
)
from jobagent.normalize import normalize_job
from jobagent.parse.structure import parsed_profile_to_dict
from jobagent.sources.registry import get_adapter
from jobagent.store.repo import (
    ApplicationRepo,
    FileRepo,
    JobRepo,
    MatchResultRepo,
    ProfileRepo,
    RunRepo,
    SettingsRepo,
    TailoredArtifactRepo,
)
from jobagent.submit.fieldmap import build_canonical_fields, map_fields
from jobagent.submit.router import route_and_submit
from jobagent.tailor.render import render_pdf
from jobagent.tailor.tailor import tailor_resume
from jobagent.tailor.validate import validate_tailored_resume

log = structlog.get_logger()


async def run_pipeline_for_user(
    user_id: str,
    session: AsyncSession,
    trigger: str = "scheduled",
    dry_run: bool = False,
) -> Run:
    """
    Run the full job application pipeline for a single user.
    Returns the completed Run record.
    """
    run = Run(user_id=user_id, trigger=trigger, status="running")
    run_repo = RunRepo(session)
    run = await run_repo.create(run)
    await session.commit()

    try:
        # Load user data
        settings_repo = SettingsRepo(session)
        profile_repo = ProfileRepo(session)
        job_repo = JobRepo(session)
        match_repo = MatchResultRepo(session)
        artifact_repo = TailoredArtifactRepo(session)
        app_repo = ApplicationRepo(session)
        file_repo = FileRepo(session)

        settings = await settings_repo.get_or_create(user_id)
        profile = await profile_repo.get(user_id)

        if not profile:
            log.warning("orchestrator.no_profile", user_id=user_id)
            run.status = "failed"
            run.error_message = "No profile found — complete onboarding first"
            run.completed_at = datetime.now(timezone.utc)
            await run_repo.update(run)
            await session.commit()
            return run

        # ── Phase 1: Source jobs ──────────────────────────────────────────
        log.info("orchestrator.sourcing", user_id=user_id)
        search_prefs = settings.search or {}
        keywords = search_prefs.get("titles", [])
        location = (search_prefs.get("locations") or [""])[0] if not search_prefs.get("remote_only") else None

        raw_jobs_all = []
        companies = (settings.sources or {}).get("companies", [])
        for company_cfg in companies:
            source_name = company_cfg.get("source")
            board_token = company_cfg.get("board_token")
            if not source_name or not board_token:
                continue
            adapter = get_adapter(source_name)
            if not adapter:
                continue
            raw_jobs = await adapter.fetch_jobs(board_token, keywords=keywords, location=location)
            raw_jobs_all.extend(raw_jobs)

        # Broad search via Adzuna
        if (settings.sources or {}).get("broad_search"):
            adapter = get_adapter("adzuna")
            if adapter:
                raw_jobs = await adapter.fetch_jobs("", keywords=keywords, location=location)
                raw_jobs_all.extend(raw_jobs)

        # ── Phase 2: Normalize + Dedup ────────────────────────────────────
        new_jobs: list[Job] = []
        for raw in raw_jobs_all:
            if await job_repo.exists_by_source(user_id, raw.source, raw.source_job_id):
                continue
            job = normalize_job(raw, user_id)
            if await job_repo.exists_by_hash(user_id, job.content_hash):
                continue
            job = await job_repo.create(job)
            new_jobs.append(job)

        run.sourced_count = len(new_jobs)
        log.info("orchestrator.sourced", user_id=user_id, count=len(new_jobs))

        # ── Phase 3: Match + Filter ───────────────────────────────────────
        ranked_jobs: list[Job] = []
        min_score = (settings.match_prefs or {}).get("min_score", 0.62)
        max_per_day = (settings.match_prefs or {}).get("max_applications_per_day", 20)
        already_today = await job_repo.count_submitted_today(user_id)

        for job in new_jobs:
            # Hard rule filter
            passes, reason = passes_hard_filters(job, search_prefs)
            if not passes:
                await job_repo.update_status(job.id, user_id, JobStatus.FILTERED_OUT, reason)
                continue

            # Daily cap check
            if already_today + len(ranked_jobs) >= max_per_day:
                await job_repo.update_status(job.id, user_id, JobStatus.FILTERED_OUT, "Daily application cap reached")
                continue

            # Semantic score
            try:
                match_result = await score_job(job, profile, settings.match_prefs or {})
                await match_repo.create_or_update(match_result)
                if match_result.total_score >= min_score:
                    await job_repo.update_status(job.id, user_id, JobStatus.RANKED)
                    ranked_jobs.append(job)
                else:
                    await job_repo.update_status(
                        job.id, user_id, JobStatus.FILTERED_OUT,
                        f"Score {match_result.total_score:.2f} below threshold {min_score}"
                    )
            except Exception as e:
                log.warning("orchestrator.score_error", job_id=job.id, error=str(e))
                await job_repo.update_status(job.id, user_id, JobStatus.FILTERED_OUT, f"Scoring error: {e}")

        run.matched_count = len(ranked_jobs)
        await session.commit()

        # ── Phase 4: Tailor + Validate + Render ──────────────────────────
        tailored_jobs: list[tuple[Job, TailoredArtifact]] = []
        for job in ranked_jobs:
            try:
                result = await tailor_resume(profile, job, settings.standard_answers or {})

                # Anti-fabrication validation
                from jobagent.tailor.validate import validate_tailored_resume
                validation = validate_tailored_resume(profile, result.tailored_profile)

                if not validation.passed:
                    log.warning("orchestrator.validation_failed", job_id=job.id, violations=validation.violations)
                    # Try once more
                    result2 = await tailor_resume(profile, job, settings.standard_answers or {})
                    validation2 = validate_tailored_resume(profile, result2.tailored_profile)
                    if validation2.passed:
                        result = result2
                        validation = validation2
                    else:
                        # Send to review with diff
                        artifact = TailoredArtifact(
                            job_id=job.id,
                            user_id=user_id,
                            tailored_profile=result.tailored_profile.model_dump(),
                            cover_letter=result.cover_letter,
                            screening_answers=result.screening_answers.model_dump(),
                            validation_passed=False,
                            validation_notes=validation.notes,
                        )
                        artifact = await artifact_repo.create_or_update(artifact)
                        await job_repo.update_status(job.id, user_id, JobStatus.NEEDS_REVIEW, "Validation failed")
                        # Create application in NEEDS_REVIEW state
                        app = Application(
                            user_id=user_id,
                            job_id=job.id,
                            run_id=run.id,
                            status=ApplicationStatus.NEEDS_REVIEW,
                            error_message=f"Anti-fabrication validation failed: {validation.notes}",
                        )
                        await app_repo.create(app)
                        run.review_count += 1
                        continue

                # Render PDF
                try:
                    pdf_path = await render_pdf(result.tailored_profile, result.cover_letter, user_id, job.id)
                    # Store file record
                    file_record = FileRecord(
                        user_id=user_id,
                        filename=pdf_path.name,
                        content_type="application/pdf",
                        size_bytes=pdf_path.stat().st_size if pdf_path.exists() else 0,
                        path=str(pdf_path.relative_to(Path(".").resolve()) if pdf_path.is_absolute() else pdf_path),
                    )
                    file_record = await file_repo.create(file_record)
                    resume_pdf_id = file_record.id
                except Exception as e:
                    log.warning("orchestrator.render_error", job_id=job.id, error=str(e))
                    resume_pdf_id = None
                    pdf_path = None

                artifact = TailoredArtifact(
                    job_id=job.id,
                    user_id=user_id,
                    tailored_profile=result.tailored_profile.model_dump(),
                    cover_letter=result.cover_letter,
                    screening_answers=result.screening_answers.model_dump(),
                    validation_passed=True,
                    resume_pdf_id=resume_pdf_id,
                )
                artifact = await artifact_repo.create_or_update(artifact)
                await job_repo.update_status(job.id, user_id, JobStatus.TAILORED)
                tailored_jobs.append((job, artifact))

            except Exception as e:
                log.error("orchestrator.tailor_error", job_id=job.id, error=str(e))
                await job_repo.update_status(job.id, user_id, JobStatus.FAILED, str(e))
                run.failed_count += 1

        run.tailored_count = len(tailored_jobs)
        await session.commit()

        # ── Phase 5: Submit ───────────────────────────────────────────────
        for job, artifact in tailored_jobs:
            # Build field data
            profile_dict = {
                "full_name": profile.full_name,
                "contact": profile.contact,
                "skills": profile.skills,
            }
            field_data_canonical = build_canonical_fields(
                profile=profile_dict,
                cover_letter=artifact.cover_letter,
                standard_answers=settings.standard_answers or {},
                screening_answers=(artifact.screening_answers or {}).get("answers", {}),
            )
            field_data = map_fields(job.source, field_data_canonical)

            # Get resume path
            resume_path = None
            if artifact.resume_pdf_id:
                file_rec = await file_repo.get(artifact.resume_pdf_id, user_id)
                if file_rec:
                    resume_path = Path(file_rec.path)

            # Create application record
            await job_repo.update_status(job.id, user_id, JobStatus.READY)
            app = Application(
                user_id=user_id,
                job_id=job.id,
                run_id=run.id,
                status=ApplicationStatus.PENDING,
            )
            app = await app_repo.create(app)

            await job_repo.update_status(job.id, user_id, JobStatus.SUBMITTING)
            app = await route_and_submit(
                job=job,
                application=app,
                field_data=field_data,
                submission_mode=settings.submission_mode or "review",
                resume_path=resume_path,
                dry_run=dry_run,
            )
            app = await app_repo.update(app)

            if app.status == ApplicationStatus.SUBMITTED:
                await job_repo.update_status(job.id, user_id, JobStatus.SUBMITTED)
                run.submitted_count += 1
            elif app.status == ApplicationStatus.NEEDS_REVIEW:
                await job_repo.update_status(job.id, user_id, JobStatus.NEEDS_REVIEW)
                run.review_count += 1
            else:
                await job_repo.update_status(job.id, user_id, JobStatus.FAILED)
                run.failed_count += 1

        await session.commit()

        # ── Finalize run ──────────────────────────────────────────────────
        run.status = "completed"
        run.completed_at = datetime.now(timezone.utc)
        await run_repo.update(run)
        await session.commit()

        # Trigger "review needed" email if review_count > 0
        if run.review_count > 0:
            try:
                from jobagent.mail import notify_review_needed
                await notify_review_needed(user_id, run.review_count, session)
            except Exception as mail_err:
                log.warning("orchestrator.mail_review_error", user_id=user_id, error=str(mail_err))

        log.info(
            "orchestrator.completed",
            user_id=user_id,
            sourced=run.sourced_count,
            matched=run.matched_count,
            tailored=run.tailored_count,
            submitted=run.submitted_count,
            review=run.review_count,
            failed=run.failed_count,
        )
        return run

    except Exception as e:
        log.error("orchestrator.fatal_error", user_id=user_id, error=str(e))
        run.status = "failed"
        run.error_message = str(e)
        run.completed_at = datetime.now(timezone.utc)
        await RunRepo(session).update(run)
        await session.commit()

        # Trigger "run failed" email
        try:
            from jobagent.mail import notify_run_failed
            await notify_run_failed(user_id, str(e), session)
        except Exception as mail_err:
            log.warning("orchestrator.mail_failed_error", user_id=user_id, error=str(mail_err))

        return run
