# Auto-Apply Job Agent — AI Assistant Handover Guide (`agent.md`)

Welcome! This guide is designed to help any AI coding assistant understand the context, architecture, rules, and codebase structure of the **Auto-Apply Job Agent** project to continue development efficiently.

---

## 1. Project Overview & Core Goals

The Auto-Apply Job Agent is a multi-user, self-hosted web application that automates the job application lifecycle. 
- **Discover**: Scrapes jobs from multiple ATS boards (Greenhouse, Lever, Ashby) and aggregated boards (Adzuna).
- **Match**: Ranks incoming jobs using hard filters (location, excluded titles) and a weighted semantic match score (embeddings, titles, skills, recency).
- **Tailor**: Tailors resumes and cover letters using an LLM (provider-agnostic via LangChain; defaults to Anthropic Claude), answers screening questions, and validates results against an **anti-fabrication check** to ensure the LLM did not invent fake achievements.
- **Submit**: Submits applications automatically (via API or browser automation using Playwright) or schedules them in a review queue based on the user's submission mode preferences.
- **Notify**: Sends email updates and weekly summaries via SMTP.

---

## 2. Technology Stack

- **Backend**: FastAPI (Python 3.12), SQLModel (SQLAlchemy ORM + Pydantic serialization), SQLite (local dev) / PostgreSQL (production), APScheduler (background scheduling), `smtplib` (email notifications), and **LangChain** (`langchain-core` + provider packages) for the LLM layer.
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

- **Backend Entrypoint**: [backend/main.py](backend/main.py) (starts FastAPI + in-process scheduler).
- **Background Orchestrator**: [backend/jobagent/orchestrator.py](backend/jobagent/orchestrator.py) (executes the pipeline: source -> normalize -> match -> tailor -> submit -> notify).
- **Background Scheduler**: [backend/jobagent/scheduler.py](backend/jobagent/scheduler.py) (manages APScheduler cron runs and the Sunday 9:00 AM weekly digest).
- **Frontend Entrypoint**: [frontend/src/main.tsx](frontend/src/main.tsx) (Vite client).
- **Database Schema**: [backend/jobagent/models.py](backend/jobagent/models.py) (SQLModel classes).
- **Tests**: [backend/tests/](backend/tests/) (run using `.venv/Scripts/pytest`).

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
- **To switch LLM provider**:
  Change `AI_PROVIDER`, `AI_API_KEY`, and `AI_MODEL` in `.env`. Then install the matching LangChain package from `backend/requirements-optional.txt` (e.g. `pip install langchain-openai`). No code changes needed — all provider logic is isolated inside `_build_chat_model()` in `backend/jobagent/llm.py`. Supported providers: `anthropic` (default), `openai`, `openrouter`, `gemini`, `mistral`, `groq`, `ollama`.
- **To add a new LLM provider**:
  Add a new `if provider == "..."` branch inside `_build_chat_model()` in `backend/jobagent/llm.py`, instantiating the appropriate LangChain chat class. Add the new value to the `ai_provider` `Literal` in `backend/jobagent/config.py` and document the install command in `backend/requirements-optional.txt`.
- **Frontend CSS variables**:
  All styling must follow the design system tokens defined in `frontend/src/styles/globals.css`. Do not hardcode colors in Tailwind classes.
