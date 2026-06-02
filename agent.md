# Auto-Apply Job Agent — AI Assistant Handover Guide (`agent.md`)

Welcome! This guide is designed to help any AI coding assistant understand the context, architecture, rules, and codebase structure of the **Auto-Apply Job Agent** project to continue development efficiently.

---

## 1. Project Overview & Core Goals

The Auto-Apply Job Agent is a multi-user, self-hosted web application that automates the job application lifecycle. 
- **Discover**: Scrapes jobs from multiple ATS boards (Greenhouse, Lever, Ashby) and aggregated boards (Adzuna).
- **Match**: Ranks incoming jobs using hard filters (location, excluded titles) and a weighted semantic match score (embeddings, titles, skills, recency).
- **Tailor**: Tailors resumes and cover letters using an LLM (Anthropic Claude), answers screening questions, and validates results against an **anti-fabrication check** to ensure the LLM did not invent fake achievements.
- **Submit**: Submits applications automatically (via API or browser automation using Playwright) or schedules them in a review queue based on the user's submission mode preferences.
- **Notify**: Sends email updates and weekly summaries via SMTP.

---

## 2. Technology Stack

- **Backend**: FastAPI (Python 3.12), SQLModel (SQLAlchemy ORM + Pydantic serialization), SQLite (local dev) / PostgreSQL (production), APScheduler (background scheduling), and `smtplib` (email notifications).
- **Frontend**: Vite + React 18 + TypeScript + TailwindCSS. Uses CSS variables for style tokens (`var(--accent)`, `var(--bg)`, etc.).
- **VIRTUAL ENV**: Located at `backend/.venv` (Python 3.12.3).
- **Dev Servers**:
  - API: Runs via `uvicorn main:app --reload` on port `8000`.
  - Frontend: Runs via `npm run dev` on port `5173` (proxies `/api` to `8000`).

---

## 3. Core Architectural Rules (Strict Enforcement)

Any future additions or edits must comply with the following architectural rules:

1. **User Data Isolation (`user_id` scoping)**:
   - This is a multi-user app. Every database record (Job, Application, Profile, settings, Run) must belong to a specific user.
   - All repository queries in `backend/jobagent/store/repo.py` must filter on `user_id`. Never write global endpoints that leakage could compromise.
2. **Safety: MANUAL_ONLY Submissions**:
   - Aggregated sources (like Adzuna) have strict Terms of Service. They must be configured with `SourcePolicy.MANUAL_ONLY`.
   - The submission router `backend/jobagent/submit/router.py` must structurally block auto-submitting these sources. They are always queued for review (`ApplicationStatus.NEEDS_REVIEW`), regardless of the user's settings.
3. **Anti-Fabrication Guarantee**:
   - The tailoring system compiles custom resumes using LLMs. To protect user integrity, the tailored profiles are validated by `backend/jobagent/tailor/validate.py`.
   - The validation rules strictly assert that the tailored resume must only contain skills, education, and company listings present in the user's original profile. No LLM-fabricated items are allowed.
4. **Timezone-Aware Datetimes**:
   - To prevent Python 3.12 deprecation warnings and ensure consistency across database backends, all datetimes must be timezone-aware UTC objects: `datetime.now(timezone.utc)`. Never use `datetime.utcnow()`.
5. **FastAPI Lifespan Handling**:
   - Do not use `@app.on_event("startup")` or `@app.on_event("shutdown")`. Use FastAPI's async context manager `lifespan` inside `backend/main.py`.

---

## 4. Main Entry Points & Directory Layout

- **Backend Entrypoint**: [backend/main.py](file:///e:/kowshik/projects/Auto_applier/backend/main.py) (starts FastAPI + in-process scheduler).
- **Background Orchestrator**: [backend/jobagent/orchestrator.py](file:///e:/kowshik/projects/Auto_applier/backend/jobagent/orchestrator.py) (executes the pipeline: source -> normalize -> match -> tailor -> submit -> notify).
- **Background Scheduler**: [backend/jobagent/scheduler.py](file:///e:/kowshik/projects/Auto_applier/backend/jobagent/scheduler.py) (manages APScheduler cron runs and the Sunday 9:00 AM weekly digest).
- **Frontend Entrypoint**: [frontend/src/main.tsx](file:///e:/kowshik/projects/Auto_applier/frontend/src/main.tsx) (Vite client).
- **Database Schema**: [backend/jobagent/models.py](file:///e:/kowshik/projects/Auto_applier/backend/jobagent/models.py) (SQLModel classes).
- **Tests**: [backend/tests/](file:///e:/kowshik/projects/Auto_applier/backend/tests/) (run using `.venv/Scripts/pytest`).

---

## 5. Handbook for Continued Development

- **To run backend tests**:
  ```powershell
  cd backend
  .venv\Scripts\pytest tests/ -v
  ```
- **To add a new API Router**:
  Create the file under `backend/jobagent/api/` and register it inside `create_app()` in `backend/main.py`.
- **To add a new Job Source Adapter**:
  Inherit from the `BaseAdapter` in `backend/jobagent/sources/base.py`, write your fetching logic, and register it inside `backend/jobagent/sources/registry.py`.
- **Frontend CSS variables**:
  All styling must follow the design system tokens defined in `frontend/src/styles/globals.css`. Do not hardcode colors in Tailwind classes.
