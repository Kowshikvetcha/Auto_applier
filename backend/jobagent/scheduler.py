"""
APScheduler-based background scheduler.
Runs the pipeline per user on their configured cron schedule.
"""

from __future__ import annotations

import asyncio
import signal
from typing import Optional

import structlog
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from jobagent.orchestrator import run_pipeline_for_user
from jobagent.store.db import AsyncSessionLocal, create_db_tables

log = structlog.get_logger()

DEFAULT_CRON = "0 */6 * * *"  # every 6 hours


class JobScheduler:
    def __init__(self):
        self.scheduler = AsyncIOScheduler()
        self._user_jobs: dict[str, str] = {}  # user_id → job_id

    async def start(self):
        await create_db_tables()
        self.scheduler.start()
        log.info("scheduler.started")
        await self._load_user_schedules()
        self._schedule_weekly_digests()

    def _schedule_weekly_digests(self):
        """Schedule the weekly digest job for all users every Sunday at 9:00 AM."""
        job_id = "weekly_digests"
        if self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)

        self.scheduler.add_job(
            self._run_weekly_digests,
            trigger=CronTrigger(day_of_week="sun", hour=9, minute=0),
            id=job_id,
            replace_existing=True,
        )
        log.info("scheduler.weekly_digests_scheduled", cron="0 9 * * 0")

    async def _run_weekly_digests(self):
        """Send weekly summaries to all active users with weekly digests enabled."""
        log.info("scheduler.weekly_digests_start")
        from sqlmodel import select
        from jobagent.models import User
        from jobagent.mail import notify_weekly_digest

        try:
            async with AsyncSessionLocal() as session:
                result = await session.exec(select(User).where(User.is_active == True, User.onboarding_complete == True))
                users = list(result.all())

            for user in users:
                try:
                    async with AsyncSessionLocal() as session:
                        await notify_weekly_digest(user.id, session)
                except Exception as ex:
                    log.error("scheduler.weekly_digest_user_error", user_id=user.id, error=str(ex))
            log.info("scheduler.weekly_digests_complete")
        except Exception as e:
            log.error("scheduler.weekly_digests_error", error=str(e))

    async def _load_user_schedules(self):
        """Load all active users and schedule their pipelines."""
        from sqlmodel import select
        from jobagent.models import User, UserSettings

        async with AsyncSessionLocal() as session:
            from sqlmodel.ext.asyncio.session import AsyncSession
            result = await session.exec(select(User).where(User.is_active == True, User.onboarding_complete == True))
            users = list(result.all())

        for user in users:
            async with AsyncSessionLocal() as session:
                result = await session.exec(
                    select(UserSettings).where(UserSettings.user_id == user.id)
                )
                settings = result.one_or_none()
                cron = settings.schedule_cron if settings else DEFAULT_CRON

            await self.schedule_user(user.id, cron)

    async def schedule_user(self, user_id: str, cron: str = DEFAULT_CRON):
        """Add or update a user's scheduled pipeline run."""
        job_id = f"pipeline_{user_id}"

        # Remove existing job if any
        if self.scheduler.get_job(job_id):
            self.scheduler.remove_job(job_id)

        self.scheduler.add_job(
            self._run_user_pipeline,
            trigger=CronTrigger.from_crontab(cron),
            id=job_id,
            args=[user_id],
            replace_existing=True,
            misfire_grace_time=300,  # 5 min grace period
        )
        self._user_jobs[user_id] = job_id
        log.info("scheduler.user_scheduled", user_id=user_id, cron=cron)

    async def run_now(self, user_id: str):
        """Immediately trigger a pipeline run for a user."""
        log.info("scheduler.run_now", user_id=user_id)
        asyncio.create_task(self._run_user_pipeline(user_id, trigger="manual"))

    async def _run_user_pipeline(self, user_id: str, trigger: str = "scheduled"):
        """Execute the pipeline for a single user."""
        log.info("scheduler.pipeline_start", user_id=user_id, trigger=trigger)
        try:
            async with AsyncSessionLocal() as session:
                run = await run_pipeline_for_user(
                    user_id=user_id,
                    session=session,
                    trigger=trigger,
                )
            log.info(
                "scheduler.pipeline_complete",
                user_id=user_id,
                run_id=run.id,
                status=run.status,
            )
        except Exception as e:
            log.error("scheduler.pipeline_error", user_id=user_id, error=str(e))

    def stop(self):
        self.scheduler.shutdown(wait=False)
        log.info("scheduler.stopped")


# Singleton
_scheduler: Optional[JobScheduler] = None


def get_scheduler() -> JobScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = JobScheduler()
    return _scheduler


async def main():
    """Entry point for running the scheduler as a standalone process."""
    import structlog
    structlog.configure(
        wrapper_class=structlog.make_filtering_bound_logger(20),
        processors=[
            structlog.processors.TimeStamper(fmt="ISO"),
            structlog.dev.ConsoleRenderer(),
        ],
    )

    scheduler = get_scheduler()
    await scheduler.start()

    loop = asyncio.get_event_loop()

    def shutdown():
        log.info("scheduler.shutdown_signal")
        scheduler.stop()
        loop.stop()

    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, shutdown)
        except NotImplementedError:
            pass  # Windows doesn't support add_signal_handler for all signals

    log.info("scheduler.running", message="Press Ctrl+C to stop")
    try:
        await asyncio.sleep(float("inf"))
    except asyncio.CancelledError:
        pass
    finally:
        scheduler.stop()


if __name__ == "__main__":
    asyncio.run(main())
