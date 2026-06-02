# Codebase File Structure & Module Directory

This document lists every important directory and file in the Auto-Apply Job Agent project, explaining what they do, how they relate, and their underlying architecture.

---

## 1. Project Root Directory Layout

```
Auto_applier/
├── agent.md                  # Handover instructions for AI assistants
├── docker-compose.yml        # Production Docker compose orchestration
├── pyproject.toml            # Root build and packaging settings
├── README.md                 # Root quickstart and running manual
├── SPEC.md                   # Original project specifications
├── backend/                  # FastAPI Application codebase
├── documents/                # Comprehensive project documentation
└── frontend/                 # Vite + React + TypeScript single page app
```

---

## 2. Backend Architecture (`backend/`)

The backend codebase is written in FastAPI with SQLModel. 

### Core App Entry & Configuration
* **[backend/main.py](../backend/main.py)**: Configures FastAPI application, sets up CORS middleware, loads API routers, and defines the async context manager `lifespan` handler that initializes the database tables and background scheduler processes.
* **[backend/pyproject.toml](../backend/pyproject.toml)**: Uses the `hatchling` build backend to define packaging metadata and python dependencies.
* **[backend/requirements.txt](../backend/requirements.txt)**: Core runtime dependencies. Includes `langchain-core` and `langchain-anthropic` (the default LLM provider).
* **[backend/requirements-optional.txt](../backend/requirements-optional.txt)**: Heavier or provider-specific dependencies: `weasyprint` (PDF rendering), `playwright` (browser automation), `sentence-transformers` / `pymupdf` (local embeddings + resume extraction), and additional LangChain provider packages (`langchain-openai`, `langchain-google-genai`, `langchain-mistralai`, `langchain-groq`, `langchain-ollama`). Install only the packages you need.

### JobAgent Framework (`backend/jobagent/`)
* **[backend/jobagent/config.py](../backend/jobagent/config.py)**: Loads settings from the system environment and `.env` file using Pydantic Settings. Covers database links, LLM providers, email SMTP credentials, and directory paths.
* **[backend/jobagent/models.py](../backend/jobagent/models.py)**: Contains SQLModel database tables and enums (`User`, `UserSettings`, `Profile`, `Job`, `MatchResult`, `TailoredArtifact`, `Application`, `Run`, `FileRecord`). Configured with timezone-aware UTC datetime defaults.
* **[backend/jobagent/normalize.py](../backend/jobagent/normalize.py)**: Formats jobs from various ATS formats into a uniform representation and generates a SHA-256 hash based on source properties to avoid importing duplicate jobs.
* **[backend/jobagent/orchestrator.py](../backend/jobagent/orchestrator.py)**: The main state machine runner. Orchestrates the workflow: sources job boards -> normalizes -> executes filters & ranking -> calls LLM tailoring -> spawns submitter router -> logs execution and notifications.
* **[backend/jobagent/scheduler.py](../backend/jobagent/scheduler.py)**: Handles the in-process background scheduler (APScheduler). Handles cron setups per user and queues a Sunday 9:00 AM job to send weekly application digests.
* **[backend/jobagent/llm.py](../backend/jobagent/llm.py)**: Provider-agnostic LLM client built on LangChain. A `_build_chat_model()` factory selects the right LangChain chat class (`ChatAnthropic`, `ChatOpenAI`, `ChatGoogleGenerativeAI`, etc.) based on `AI_PROVIDER` in `.env`. `LLMClient.structured()` uses LangChain's `.with_structured_output()` for native, schema-validated responses. Supports `anthropic`, `openai`, `openrouter`, `gemini`, `mistral`, `groq`, and `ollama`.
* **[backend/jobagent/embeddings.py](../backend/jobagent/embeddings.py)**: Embedding provider wrapper. Uses a local sentence-transformers model (`all-MiniLM-L6-v2`) or OpenAI Embeddings API.
* **[backend/jobagent/mail.py](../backend/jobagent/mail.py)**: Lightweight async helper that parses the `SMTP_URL` configuration and delivers transactional emails (review needed alerts, failure logs, and weekly summaries).

### Backend Modules (Subdirectories)
* **[backend/jobagent/api/](../backend/jobagent/api/)**: FastAPI routes:
  - `auth.py`: Handles invite-based signups, login, logout, and password resets.
  - `onboarding.py`: Handles resume parser submissions and profile CRUD endpoints.
  - `jobs.py`: Exposes list and detail routes for job matches.
  - `applications.py`: Exposes list, detail, CSV exports, skip actions, and manual review approvals.
  - `settings.py`: Resolves company boards, fetches user settings, and marks onboarding completes.
  - `runs.py`: Fetches pipeline execution logs and triggers immediate runs.
  - `files.py`: Download gateway for resume PDFs and files.
* **[backend/jobagent/auth/](../backend/jobagent/auth/)**: Password security and session cookies:
  - `password.py`: Argon2 hashing and verification utilities.
  - `session.py`: Cryptographically signed token creation, decoding, and reset mechanics.
  - `deps.py`: Fast API dependencies verifying caller cookies and returning the `CurrentUser`.
* **[backend/jobagent/parse/](../backend/jobagent/parse/)**: Profile ingestion:
  - `extract.py`: Ingests PDFs using PyMuPDF and Word documents using python-docx to produce plain text.
  - `structure.py`: Passes text to Claude and translates it into a schema-conforming Profile object.
* **[backend/jobagent/sources/](../backend/jobagent/sources/)**: Sourcing adapters:
  - `base.py`: Declares abstract `BaseAdapter` and formats the standardized `RawJob` dictionary.
  - `greenhouse.py`, `lever.py`, `ashby.py`: Sinks targeting public API ATS directories.
  - `adzuna.py`: Sourcing adapter targeting Adzuna's job aggregator API.
  - `registry.py`: Resolves source names and handles the UI resolver helper.
* **[backend/jobagent/match/](../backend/jobagent/match/)**: Scoring matches:
  - `rules.py`: Hard filters verifying location preferences, remote settings, and title exclusions.
  - `rank.py`: Employs embeddings and string logic to weight and score profile-job compatibility.
* **[backend/jobagent/tailor/](../backend/jobagent/tailor/)**: Modifying resumes & cover letters:
  - `tailor.py`: Instructs LLM to generate custom resumes, cover letters, and answer screening questions.
  - `validate.py`: Ensures the LLM did not fabricate skills/experience that are not in the user's base resume.
  - `render.py`: Renders tailored resumes to PDF files using WeasyPrint or HTML fallbacks.
* **[backend/jobagent/submit/](../backend/jobagent/submit/)**: Submission workers:
  - `base.py`: Interface defining `Submitter` and output `SubmitResult`.
  - `api_submitter.py`: Submits job applications directly through HTTP POST requests.
  - `browser_submitter.py`: Employs Playwright to auto-fill input fields on application forms.
  - `queue_submitter.py`: Appends files and data to the human-in-the-loop review interface.
  - `fieldmap.py`: Compiles user profiles, standard answers, and cover letters into API parameters.
  - `router.py`: Selects submission methods and enforces `MANUAL_ONLY` source policies.
* **[backend/jobagent/store/](../backend/jobagent/store/)**: Database driver:
  - `db.py`: Establishes async engine context and handles SQLite/PostgreSQL connection pools.
  - `repo.py`: Houses user-scoped repositories (`UserRepo`, `SettingsRepo`, `ProfileRepo`, `JobRepo`, `ApplicationRepo`, `RunRepo`, etc.).

---

## 3. Frontend Architecture (`frontend/`)

Built with Vite, React 18, and TypeScript. Uses TailwindCSS styled with CSS variable tokens.

### Configuration
* **[frontend/vite.config.ts](../frontend/vite.config.ts)**: Configures typescript vite support and proxies `/api` calls to `localhost:8000`.
* **[frontend/tailwind.config.js](../frontend/tailwind.config.js)**: Integrates design system tokens with Tailwind's utility class configuration.
* **[frontend/src/styles/globals.css](../frontend/src/styles/globals.css)**: Implements custom CSS variables for premium dark-themed layout variables (`--accent`, `--bg`, etc.) and Google Fonts.

### Application Logic & State (`frontend/src/lib/`)
* **[frontend/src/lib/api.ts](../frontend/src/lib/api.ts)**: Strongly typed API layer covering auth, profiles, runs, settings, and application management.
* **[frontend/src/lib/auth.tsx](../frontend/src/lib/auth.tsx)**: AuthContext and AuthProvider hook that manages user logging state and cookie checks.
* **[frontend/src/lib/queryClient.ts](../frontend/src/lib/queryClient.ts)**: Bootstraps the TanStack Query client.

### Core Routing & Page Views (`frontend/src/pages/`)
* **[frontend/src/App.tsx](../frontend/src/App.tsx)**: Establishes router paths gated behind RouteGuards.
* **[frontend/src/pages/Login.tsx](../frontend/src/pages/Login.tsx)**: Center sign-in card featuring invite codes and animations.
* **[frontend/src/pages/Onboarding.tsx](../frontend/src/pages/Onboarding.tsx)**: Guided 6-step wizard (resume parsing, profile adjustment, preference tags, sources, EEO Q&A).
* **[frontend/src/pages/Dashboard.tsx](../frontend/src/pages/Dashboard.tsx)**: Main feed reporting metrics, needs-review CTAs, instant execution buttons, and application trends.
* **[frontend/src/pages/Jobs.tsx](../frontend/src/pages/Jobs.tsx)**: Matches feed with search, source filtering, and job scores.
* **[frontend/src/pages/JobReview.tsx](../frontend/src/pages/JobReview.tsx)**: Workspace featuring side-by-side job listings, tailored resumes, skip triggers, and approvals.
* **[frontend/src/pages/Applications.tsx](../frontend/src/pages/Applications.tsx)**: Tracking board reporting historical submittals, statuses, and exporting files.
* **[frontend/src/pages/RunHistory.tsx](../frontend/src/pages/RunHistory.tsx)**: Audit logs of pipeline execution runs.
* **[frontend/src/pages/Settings.tsx](../frontend/src/pages/Settings.tsx)**: User options (schedules, notifications toggles, account passwords).

---

## 4. Tests Directory (`backend/tests/`)

* **[backend/tests/test_core.py](../backend/tests/test_core.py)**: Exercises safety controls (manual source locks, anti-fabrication blocks), content hashing, and auth guards.
* **[backend/tests/test_mail.py](../backend/tests/test_mail.py)**: Tests mail logging and mock routing for review triggers, failure alerts, and digests.
