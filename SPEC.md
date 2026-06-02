# Auto-Apply Job Agent — Technical Specification

**Document type:** Build specification / PRD for an agentic coding platform (e.g. Claude Code)
**Version:** 1.1
**Status:** Ready to build
**Audience:** An autonomous coding agent + a human developer reviewer

> **Changelog 1.0 → 1.1:** The product is now a **small multi-user web application for non-technical users**. Added: authentication + per-user data isolation; a complete **UI/Frontend specification** ([§12](#12-ui--frontend-specification)) with a guided onboarding wizard and design system; configuration moved out of YAML/CLI and into the app for end users (operators still manage system secrets). Affected sections: 1, 2, 3, 4, 5, 8, 12–19.

> **How to use this document:** Hand it to Claude Code as `SPEC.md` at the repo root. Build in the phase order defined in [§15 Build Plan](#15-build-plan). Each phase has explicit acceptance criteria. Items marked **`<FILL IN>`** require operator-supplied values; end-user data is entered through the app, not config files.

---

## 1. Overview

A web application that lets a small set of (non-technical) users auto-apply to jobs. Each user uploads a resume and sets preferences through a guided UI; the system discovers relevant openings from multiple legitimate sources, tailors the resume + a cover letter to each job, fills the application, and either submits automatically (where the channel permits) or queues it for one-click review. Everything is tracked in a per-user dashboard.

The backend is built around a **per-job state machine** and **pluggable source/submitter adapters**. A **FastAPI** layer exposes a REST API consumed by a **React** front end. A background **worker/scheduler** runs the pipeline per user on a schedule.

### 1.1 Core principles

1. **UI-first for end users.** A non-technical user must accomplish everything — onboarding, preferences, source selection, reviewing and approving applications — entirely in the app. No end user ever edits a config file, touches a CLI, or sees a "board token."
2. **Truthful tailoring.** The tailorer may reorder, reweight, and rephrase *real* experience. It must never invent employers, titles, dates, degrees, or skills. Enforced in prompt + validated post-generation ([§9.3](#93-anti-fabrication-validation)).
3. **Channel-aware submission.** Auto-submit only via channels that allow programmatic applications (ATS APIs, email applies). ToS-restricted sources (LinkedIn, Indeed, …) are **never** auto-submitted; their matches go to the review queue. Protects users' accounts from bans.
4. **Idempotency.** A job is applied to exactly once per user. State transitions are persisted; a crash never causes a duplicate.
5. **Per-user isolation.** Every record is scoped to a `user_id`. A user can only ever see and act on their own data.
6. **Secrets isolation.** System secrets (LLM keys, Adzuna keys) live in operator-managed `.env`; user data lives in the database, never committed to git.
7. **Observable.** Structured logs; every run produces a report; every application stores its request/response for audit.

### 1.2 Goals

- Friendly onboarding: upload resume → confirm parsed profile → set targets → pick where to search → answer standard questions → choose submission mode.
- Continuous discovery, ranking, tailoring (resume PDF + cover letter), auto-fill, and submit/queue — per user, on a schedule.
- A professional dashboard to review matches, approve/skip queued applications, and track outcomes.
- In-app management of all preferences; optional email notifications.

### 1.3 Non-goals (v1)

- **Not** an open, public, self-signup SaaS — it serves a **small, trusted, invite-based** user base. No billing/subscriptions.
- No scraping of, or automated submission to, LinkedIn / Indeed / Glassdoor. They may exist only as *manual-queue* sources later.
- No CAPTCHA solving or anti-bot evasion.
- No native mobile apps — the web UI is responsive (works on mobile browsers).
- No interview scheduling or recruiter messaging.

---

## 2. High-Level Architecture

```mermaid
flowchart TD
    subgraph Client
        UI[React SPA<br/>onboarding · dashboard · review · settings]
    end

    UI <-->|REST + cookie auth| API[FastAPI API Gateway]
    API --> AUTH[Auth + Session]
    API --> STORE[(DB - per-user scoped)]
    API --> FILES[File store<br/>resumes · rendered PDFs]

    subgraph Worker[Background Worker / Scheduler]
        SCHED[Scheduler] --> ORCH[Orchestrator per user]
        ORCH --> SRC[Sourcer adapters]
        ORCH --> M[Matcher]
        ORCH --> T[Tailorer + Renderer]
        ORCH --> SUB[Submitter Router]
    end

    SRC --> STORE
    M --> STORE
    T --> FILES
    T --> STORE
    SUB --> STORE
    SUB -->|API/browser allowed| EXT[ATS endpoints / Playwright]
    SUB -->|ToS-restricted / failed| Q[Review queue -> UI]

    LLM[LLM Client - provider agnostic] -.-> T
    LLM -.-> M
    LLM -.-> SRC
    EMB[Embeddings] -.-> M
    API -. enqueue 'run now' .-> SCHED
    Q -. surfaced in .-> UI
```

### 2.1 Component responsibilities

| Component | Responsibility |
|---|---|
| React SPA | All user-facing screens; talks to API only |
| FastAPI API | REST endpoints, auth/session, per-user authorization, file upload, triggers runs |
| Auth | Signup (invite), login, sessions, password reset |
| Worker / Scheduler | Runs the per-user pipeline on schedule + on-demand; drives the state machine |
| Sourcer / Matcher / Tailorer / Renderer / Submitter | As in v1.0 ([§7](#7-job-sources)–[§11](#11-submission-subsystem)) |
| Store | Per-user persistence + repositories |
| File store | Uploaded resumes + generated PDFs (local disk volume v1; S3-compatible later) |
| LLM / Embeddings | Provider-agnostic clients ([§10](#10-llm-integration)) |

---

## 3. Tech Stack

### 3.1 Backend
| Concern | Choice |
|---|---|
| Language | Python 3.11+ |
| API | FastAPI + Uvicorn |
| Models/validation | Pydantic v2 |
| Persistence | SQLModel + **PostgreSQL** (multi-user); SQLite acceptable for local dev |
| Auth | session cookies (httpOnly, SameSite=Lax) backed by `fastapi-users` or equivalent; Argon2 password hashing |
| Background jobs | APScheduler (in-process) for v1; pluggable to Celery/RQ later |
| HTTP | httpx (async) |
| Browser automation | Playwright (Chromium, headless) |
| Embeddings | provider-configurable; local `sentence-transformers` fallback |
| LLM | LangChain-backed, provider-agnostic ([§10](#10-llm-integration)); defaults to Anthropic |
| Resume extract | PyMuPDF, python-docx |
| Render | Jinja2 + WeasyPrint (HTML→PDF) |
| Logging | structlog (JSON) |
| Tests | pytest, pytest-asyncio, respx |

### 3.2 Frontend
| Concern | Choice |
|---|---|
| Framework | React 18 + **Vite** + **TypeScript** |
| Styling | Tailwind CSS with a custom token theme ([§12.2](#122-design-system)) |
| Components | **shadcn/ui** (Radix primitives — accessible by default) |
| Data fetching | TanStack Query |
| Routing | React Router |
| Forms | react-hook-form + zod |
| Charts | Recharts (dashboard) |
| PDF preview | `react-pdf` / native `<iframe>` |
| Motion | Motion (Framer Motion) — restrained, high-impact only |
| Icons | lucide-react |

### 3.3 Ops
Docker + docker-compose (api, worker, db, web); local disk volumes for DB + file store.

---

## 4. Repository Structure

```
jobagent/
├── docker-compose.yml
├── pyproject.toml
├── .env.example                 # operator secrets template (committed)
├── README.md
├── SPEC.md
├── backend/
│   ├── jobagent/
│   │   ├── models.py            # User, Profile, Job, Application, Run, UserSettings, enums
│   │   ├── config.py            # operator config + per-user settings access
│   │   ├── auth/                # signup(invite), login, sessions, reset
│   │   ├── api/                 # FastAPI routers (auth, onboarding, jobs, applications, settings, runs)
│   │   ├── llm.py
│   │   ├── embeddings.py
│   │   ├── parse/ {extract.py, structure.py}
│   │   ├── sources/ {base.py, greenhouse.py, lever.py, ashby.py, adzuna.py, registry.py}
│   │   ├── normalize.py
│   │   ├── match/ {rules.py, rank.py}
│   │   ├── tailor/ {tailor.py, validate.py, render.py, templates/}
│   │   ├── submit/ {base.py, api_submitter.py, browser_submitter.py, queue_submitter.py, fieldmap.py, router.py}
│   │   ├── store/ {db.py, repo.py}
│   │   ├── orchestrator.py
│   │   └── scheduler.py
│   └── tests/
└── frontend/
    ├── index.html
    ├── package.json
    ├── tailwind.config.ts       # design tokens
    └── src/
        ├── main.tsx, App.tsx, router.tsx
        ├── lib/ {api.ts, auth.ts, queryClient.ts}
        ├── components/ui/        # shadcn components
        ├── components/           # StatusBadge, MatchScore, ResumePreview, WizardStepper, NeedsReviewCard, ...
        ├── pages/ {Login, Onboarding, Dashboard, Jobs, JobReview, Applications, Settings, RunHistory}
        └── styles/globals.css    # token CSS variables
```

---

## 5. Data Models

### 5.1 Entity-relationship

```mermaid
erDiagram
    USER ||--|| USERSETTINGS : has
    USER ||--o| PROFILE : has
    USER ||--o{ JOB : owns
    USER ||--o{ APPLICATION : owns
    USER ||--o{ RUN : owns
    PROFILE ||--o{ EXPERIENCE : has
    PROFILE ||--o{ EDUCATION : has
    JOB ||--o| MATCHRESULT : scored_by
    JOB ||--o| TAILOREDARTIFACT : produces
    JOB ||--o| APPLICATION : results_in
    RUN ||--o{ APPLICATION : created_during

    USER {
        string id PK
        string email
        string password_hash
        string role
        bool onboarding_complete
        datetime created_at
    }
    USERSETTINGS {
        string user_id FK
        json search
        json sources
        json standard_answers
        json match_prefs
        string submission_mode
        string schedule_cron
        json notifications
    }
    PROFILE { string id PK
        string user_id FK
        string full_name
        json contact
        string summary
        json skills }
    JOB { string id PK
        string user_id FK
        string source
        string source_job_id
        string company
        string title
        string content_hash
        string status }
    APPLICATION { string id PK
        string user_id FK
        string job_id FK
        string status
        string submit_method
        datetime submitted_at }
```

- **Every** queryable table carries `user_id`; all repository methods take `user_id` and filter on it. Authorization is enforced at the repository layer, not just the route.
- `UserSettings` holds everything that was `config.yaml` in v1.0 for the end user (see [§13.2](#132-user-settings-ui-managed)).
- All other model fields (Profile/Experience/Education, Job/Compensation, MatchResult, TailoredArtifact, Run) are unchanged from v1.0 and live in `models.py`.

---

## 6. State Machine

Unchanged from v1.0 — one lifecycle status per job, persisted on the `Application` row, scoped per user.

```mermaid
stateDiagram-v2
    [*] --> SOURCED
    SOURCED --> RANKED
    RANKED --> FILTERED_OUT
    RANKED --> TAILORED
    TAILORED --> READY
    READY --> SUBMITTING
    SUBMITTING --> SUBMITTED
    SUBMITTING --> NEEDS_REVIEW
    SUBMITTING --> FAILED
    FAILED --> SUBMITTING : retry
    FAILED --> NEEDS_REVIEW : attempts exhausted
    NEEDS_REVIEW --> SUBMITTED : user approves
    NEEDS_REVIEW --> SKIPPED : user rejects
    FILTERED_OUT --> [*]
    SUBMITTED --> [*]
    SKIPPED --> [*]
```

`NEEDS_REVIEW` is the queue the UI surfaces for one-click approve/skip. Idempotency: a job already `SUBMITTED`/`SUBMITTING`/`SKIPPED` is never re-entered.

---

## 7. Job Sources

Interfaces and adapters (Greenhouse, Lever, Ashby = `AUTO_SUBMIT`; Adzuna = `MANUAL_ONLY`) are **unchanged from v1.0**. The difference in 1.1: users select sources through a friendly UI ([§12.4 onboarding step 4](#124-onboarding-wizard)), not by editing `board_tokens`. The UI lets a user **search/add companies by name**; the backend resolves the underlying board token. "Broad search" is a single toggle that enables Adzuna.

> Endpoint patterns must be verified against each provider's current docs at build time.

| Source | Policy | Read pattern | Submit |
|---|---|---|---|
| Greenhouse | AUTO_SUBMIT | `GET boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true` | API where supported, else browser |
| Lever | AUTO_SUBMIT | `GET api.lever.co/v0/postings/{company}?mode=json` | API where supported, else browser |
| Ashby | AUTO_SUBMIT | `POST api.ashbyhq.com/posting-api/job-board/{board}` | API where enabled, else browser |
| Adzuna | MANUAL_ONLY | `GET api.adzuna.com/v1/api/jobs/{country}/search/{page}?app_id=&app_key=&what=&where=` | queue only (aggregator) |

---

## 8. Matching & Ranking

Unchanged logic from v1.0 (hard rule filters, then a weighted semantic score). In 1.1 the thresholds and weights come from `UserSettings.match_prefs` (defaults: min_score 0.62; weights sem 0.5 / skill 0.25 / title 0.15 / recency 0.10; `max_applications_per_day` 20). The UI exposes only friendly controls (e.g. a "How selective should we be?" slider mapping to `min_score`, and a daily cap), not raw weights.

---

## 9. Tailoring & Rendering

Unchanged from v1.0.

### 9.1 Tailorer
`Profile` + `Job` → `TailoredResume` JSON + cover letter + screening answers, via structured LLM output, with the hard truthfulness instruction.

### 9.2 Renderer
Jinja2 + WeasyPrint → ATS-friendly PDF in the per-user file store.

### 9.3 Anti-fabrication validation
Companies/titles/dates/degrees/institutions in the tailored resume must be set-members of the source `Profile`; skills must be a subset. On failure: regenerate once, then `NEEDS_REVIEW` with a diff — never submit.

---

## 10. LLM Integration

`LLMClient` in `backend/jobagent/llm.py` is backed by **LangChain** (`langchain-core`). Switching providers requires only `.env` changes — no code modifications.

| `AI_PROVIDER` | Package (install if non-default) | Recommended model |
|---|---|---|
| `anthropic` *(default)* | `langchain-anthropic` *(in core requirements)* | `claude-sonnet-4-6` |
| `openai` | `langchain-openai` | `gpt-4o` |
| `openrouter` | `langchain-openai` | `anthropic/claude-sonnet-4-6` |
| `gemini` | `langchain-google-genai` | `gemini-1.5-pro` |
| `mistral` | `langchain-mistralai` | `mistral-large-latest` |
| `groq` | `langchain-groq` | `llama-3.3-70b-versatile` |
| `ollama` | `langchain-ollama` | `llama3.2` |

**Key design notes:**
- `LLMClient.structured(schema)` uses LangChain's `.with_structured_output()`, which delegates to each provider's native mechanism (tool use for Anthropic/OpenAI, JSON mode for others) — no manual JSON parsing required.
- `LLMClient.complete()` supports per-call `temperature` and `max_tokens` overrides via `.bind()`.
- Provider-specific quirks (e.g. Gemini's `max_output_tokens` parameter, Ollama's `base_url`) are handled entirely inside `_build_chat_model()` in `llm.py`; all call sites are provider-agnostic.
- `AI_MAX_TOKENS` (default `4096`) is set at model construction; change it in `.env` for different token budgets.
- `AI_BASE_URL` is used by `ollama` and any custom proxy endpoint.

---

## 11. Submission Subsystem

Unchanged from v1.0: `Submitter` ABC + `ApiSubmitter` / `BrowserSubmitter` / `QueueSubmitter`, a router keyed on source policy + the user's submission mode, field mapping + screening answers (from `UserSettings.standard_answers`, LLM fallback constrained to known facts), CAPTCHA → `NEEDS_REVIEW`, retries up to `max_attempts`. **The router must make it structurally impossible to auto-submit a `MANUAL_ONLY` source.**

```mermaid
flowchart TD
    A[Job READY] --> B{source.policy}
    B -->|MANUAL_ONLY| Q[NEEDS_REVIEW]
    B -->|AUTO_SUBMIT| C{user submission_mode == auto<br/>and not dry-run?}
    C -->|review mode| Q
    C -->|auto| D{API submit supported?}
    D -->|yes| E[ApiSubmitter]
    D -->|no| F[BrowserSubmitter]
    E -->|ok| S[SUBMITTED]
    F -->|ok| S
    E & F -->|fail| R{attempts < max?}
    R -->|yes| RETRY[retry]
    R -->|no| Q
```

---

## 12. UI / Frontend Specification

### 12.1 Design goals
The audience is **non-technical and job-hunting is stressful**, so the UI must be **calm, trustworthy, guided, and unambiguous**. A first-time user should reach "we're now searching and applying for you" without reading any documentation. Plain language everywhere; no jargon (say "companies to search," not "board tokens"; "Apply for me automatically" vs "Let me review each one," not `auto_submit`).

### 12.2 Design system
A refined, editorial-professional aesthetic — warm neutral canvas, confident single accent, generous whitespace, strong type hierarchy. **Not** a generic dashboard: avoid Inter/Roboto/system fonts and purple-on-white gradients.

**Typography** — display: **Fraunces** (characterful humanist serif) for headings/wordmark; body/UI: **Hanken Grotesk** (clean, friendly grotesque). Body ≥ 16px; comfortable line-height (1.5–1.6).

**Color tokens** (CSS variables; light default, optional dark):
```css
:root{
  --bg:        #faf7f2;   /* warm paper canvas */
  --surface:   #ffffff;
  --border:    #e7e1d8;
  --text:      #1c1a17;   /* near-black ink */
  --muted:     #6b6459;
  --accent:    #0f766e;   /* deep teal — trust, action */
  --accent-fg: #ffffff;
  --success:   #2f7d4f;
  --warning:   #b8791b;
  --danger:    #b3401f;
  --radius:    14px;
  --shadow:    0 1px 2px rgba(28,26,23,.05), 0 8px 24px rgba(28,26,23,.06);
  --space:     8px; /* base unit; use multiples */
}
```
Status colors map to badges: SUBMITTED→success, NEEDS_REVIEW→accent, FAILED→danger, FILTERED_OUT/SKIPPED→muted, in-progress→warning.

**Motion** — restrained: one staggered reveal on page load; smooth wizard step transitions; subtle hover lift on cards. Respect `prefers-reduced-motion`.

**Accessibility (required)** — WCAG 2.1 AA: full keyboard navigation, visible focus rings, semantic HTML + ARIA via Radix/shadcn, ≥4.5:1 text contrast, 44px min touch targets, labelled form fields with inline validation. Critical given the audience.

**Responsive** — desktop-first layouts that collapse gracefully to a single column on tablet/mobile web.

### 12.3 Information architecture

```mermaid
flowchart LR
    L[Sign in] --> O{Onboarding done?}
    O -->|no| W[Onboarding Wizard]
    O -->|yes| D[Dashboard]
    W --> D
    D --> J[Job Matches]
    D --> RV[Review Queue]
    J --> JR[Job Review / detail]
    RV --> JR
    D --> AP[Applications Tracker]
    D --> RH[Run History]
    D --> ST[Settings]
```

### 12.4 Onboarding wizard
The most important flow. A 6-step wizard with a progress stepper, "Back/Continue," autosave, and the ability to resume later. Friendly, one decision per step.

```mermaid
flowchart TD
    S1[1 · Upload résumé<br/>drag-drop PDF/DOCX] --> S2[2 · Confirm your profile<br/>editable parsed fields]
    S2 --> S3[3 · Target roles & locations<br/>titles, exclude, remote]
    S3 --> S4[4 · Where to search<br/>add companies + 'broad search' toggle]
    S4 --> S5[5 · Application answers<br/>work auth, sponsorship, salary, notice, relocate]
    S5 --> S6[6 · How should we apply?<br/>Auto-apply  /  Review each first]
    S6 --> DONE[All set — we'll start searching]
```

Step details:
1. **Upload résumé** — drag-and-drop or browse; show parsing progress; accept PDF/DOCX; validate type/size.
2. **Confirm your profile** — show the parsed `Profile` in editable fields (name, contact, summary, skills, each experience/education). User fixes any parse errors. This is also the source of truth for the truthfulness guardrail, so editing here is encouraged.
3. **Target roles & locations** — title chips (add/remove), exclude chips, locations + a "Remote only" toggle.
4. **Where to search** — a search box to **add companies by name** (resolved to ATS boards behind the scenes), shown as a list of chips; plus a single **"Also do a broad search across job boards"** toggle (enables Adzuna, queue-only). Never expose tokens.
5. **Application answers** — friendly form: authorized to work in (country select), need sponsorship (yes/no), salary expectation, notice period, willing to relocate, optional EEO/voluntary fields. Stored to `standard_answers`.
6. **How should we apply?** — two clear cards: **"Apply for me automatically"** (auto-submit on supported channels) vs **"Let me review each application first"** (everything goes to the review queue). Note under auto-apply that restricted sites like LinkedIn always go to review regardless.

On finish → set `onboarding_complete`, trigger a first run, land on Dashboard.

### 12.5 Pages

| Page | Purpose | Key elements / states |
|---|---|---|
| **Sign in / Sign up** | Invite-based auth | email + password; invite code on signup; forgot-password; clear error states |
| **Dashboard** | At-a-glance home | Summary cards (matches found, tailored, **awaiting your review**, applied this week); prominent "Needs your review (N)" CTA; recent activity feed; "Next search: …" + **Run now** button; weekly applications chart |
| **Job Matches** | Browse ranked jobs | Card/list: company, title, location, **match score meter**, status badge, "why this matched" chips; filters (status, source, score, date); empty/loading/error states |
| **Job Review (detail)** | Approve/skip a queued application | JD summary + match reasons; tabs: **Tailored résumé** (PDF preview), **Cover letter**, **Screening answers** (editable); actions: **Approve & submit**, **Edit answers**, **Skip**; confirm dialog on submit; shows submit method + any CAPTCHA/manual note |
| **Applications Tracker** | Track outcomes | Table or kanban by status (Applied / Awaiting review / Skipped / Failed); search, date range, source filter; export CSV; row → detail/screenshot/audit |
| **Run History** | Transparency | List of runs with counts per status + duration; drill into a run's jobs |
| **Settings** | Manage everything post-onboarding | Sections mirroring the wizard: Profile (re-upload résumé, edit), Search preferences, Companies/sources, Application answers, **Submission mode**, **Schedule** (friendly "How often?": every 6h / daily / weekdays), Notifications (email toggles), Account (password, sign out) |

### 12.6 Key components
`WizardStepper`, `ResumeUpload` (dropzone + progress), `ProfileEditor`, `TitleChips`, `CompanyPicker`, `SubmissionModeCards`, `MatchScore` (radial/meter), `StatusBadge`, `NeedsReviewCard`, `ResumePreview` (PDF), `ConfirmSubmitDialog`, `SummaryCard`, `ActivityFeed`, `EmptyState`, `Toast`. Every async action shows loading + success/error toasts.

### 12.7 Notifications
In-app badge counts plus optional email (per `UserSettings.notifications`): "N applications need your review," "We applied to X jobs this week," "A run failed." No spam; digest-style.

### 12.8 API surface (consumed by the SPA)
REST, cookie-authenticated, all responses user-scoped:
- `POST /auth/signup` (invite), `POST /auth/login`, `POST /auth/logout`, `POST /auth/reset`
- `POST /onboarding/resume` (multipart upload → parse), `GET/PUT /profile`
- `GET/PUT /settings`
- `GET /jobs` (filterable), `GET /jobs/{id}`
- `GET /applications`, `POST /applications/{id}/approve`, `POST /applications/{id}/skip`
- `GET /runs`, `POST /runs/trigger`
- `GET /files/{id}` (auth-gated résumé/PDF download)

---

## 13. Configuration

### 13.1 Operator config (system-level, not user-facing)
`.env` + `llm_config.yaml`, managed by whoever deploys the app:
```
DATABASE_URL=postgresql://...            # <FILL IN>
SESSION_SECRET=<FILL IN>
AI_API_KEY=<FILL IN>
EMBEDDINGS_API_KEY=<FILL IN, if hosted>
ADZUNA_APP_ID=<FILL IN>
ADZUNA_APP_KEY=<FILL IN>
SMTP_URL=<FILL IN, for email notifications>
INVITE_SIGNUPS_ONLY=true
```
```yaml
# llm_config.yaml
provider: anthropic
model: claude-sonnet-4-6
max_tokens: 4096
```

### 13.2 User settings (UI-managed)
Stored in `UserSettings`, edited only through the app (onboarding + Settings). Mirrors the old `config.yaml` end-user fields: `search` (titles, exclude, locations, remote_only), `sources` (companies → resolved tokens, broad_search bool), `standard_answers`, `match_prefs`, `submission_mode` (`auto` | `review`), `schedule_cron`, `notifications`.

---

## 14. User-Supplied Inputs (via the app)

Collected in onboarding, editable in Settings: résumé file; target titles (+ exclusions); locations/remote; companies to search and/or broad-search toggle; application answers (work authorization, sponsorship, salary, notice, relocation, optional EEO); submission mode. Operator supplies system secrets in [§13.1](#131-operator-config-system-level-not-user-facing).

---

## 15. Build Plan

### Phase 0 — Scaffold
Backend + frontend workspaces, Docker compose (api, worker, db, web), `.gitignore` (`.env`, `*.db`, file store, `node_modules`), structlog. **Acceptance:** `docker compose up` boots api + web shells; health check returns 200.

### Phase 1 — Models + Store + Auth
`models.py` (incl. `User`, `UserSettings`), Postgres via SQLModel, repositories with mandatory `user_id` filtering, auth (invite signup, login, sessions, reset), state-transition + idempotency guards. **Acceptance:** a user can sign up via invite and log in; one user cannot read another's rows (authorization test); duplicate `(user_id, source, source_job_id)` rejected.

### Phase 2 — LLM + Embeddings clients
**Acceptance:** `structured(...)` returns a validated object against a mocked/live provider.

### Phase 3 — Resume parsing + profile API
`parse/*`, `POST /onboarding/resume`, `GET/PUT /profile`. **Acceptance:** sample résumé → valid `Profile`; editable via API.

### Phase 4 — Sources + normalize + dedup
Adapters + `normalize.py`; company-name → board-token resolution. HTTP mocked. **Acceptance:** each adapter yields ≥1 normalized `Job` from a fixture; dedup by `content_hash`.

### Phase 5 — Matching
**Acceptance:** filters exclude correctly; deterministic ranking for fixed embeddings; per-user daily cap honored.

### Phase 6 — Tailoring + render + validation
**Acceptance:** truthful tailoring passes validation; PDF rendered; injected fabricated skill → `NEEDS_REVIEW`.

### Phase 7 — Submission
Router, submitters, fieldmap; Playwright vs a local mock form. **Acceptance:** AUTO_SUBMIT + auto mode → `SUBMITTED`; MANUAL_ONLY or review mode → `NEEDS_REVIEW`; CAPTCHA → `NEEDS_REVIEW`; retries respect `max_attempts`.

### Phase 8 — Orchestrator + scheduler (per user)
**Acceptance:** end-to-end fixture run advances the state machine and writes a `Run`; re-run causes zero duplicates; runs are per-user isolated.

### Phase 9 — API completion
All endpoints in [§12.8](#128-api-surface-consumed-by-the-spa), user-scoped, with OpenAPI docs. **Acceptance:** full REST contract passes integration tests.

### Phase 10 — Frontend: foundation + design system
Vite/React/TS, Tailwind token theme ([§12.2](#122-design-system)), shadcn/ui, router, auth screens, TanStack Query, API client. **Acceptance:** login flow works against the API; tokens render; AA contrast + keyboard nav verified.

### Phase 11 — Frontend: onboarding wizard
6-step wizard with autosave/resume, résumé upload + parsed-profile editor. **Acceptance:** a new non-technical user completes onboarding end-to-end and triggers a first run, no docs needed; reload mid-wizard restores progress.

### Phase 12 — Frontend: dashboard, matches, review, applications, settings, run history
All pages in [§12.5](#125-pages) with empty/loading/error states, toasts, confirm dialogs, PDF preview. **Acceptance:** a user can review a queued application, approve it (→ `SUBMITTED`) or skip (→ `SKIPPED`), edit every preference in Settings, and view applications + run history.

### Phase 13 — Notifications + deploy
Email digests; dockerized prod compose with volumes. **Acceptance:** review-needed email fires; `docker compose up` serves SPA + API + worker + db.

---

## 16. End-to-End Flow (sequence)

```mermaid
sequenceDiagram
    participant U as User (SPA)
    participant API as FastAPI
    participant W as Worker/Orchestrator
    participant DB as Store

    U->>API: complete onboarding (settings + résumé)
    API->>DB: save Profile + UserSettings; onboarding_complete
    API->>W: trigger first run (user_id)
    W->>W: source -> normalize/dedup -> rank -> tailor/validate/render
    W->>DB: persist states up to READY
    W->>W: submitter router
    alt auto + AUTO_SUBMIT source
        W->>DB: SUBMITTED
    else review mode / MANUAL_ONLY / CAPTCHA / failed
        W->>DB: NEEDS_REVIEW
    end
    W->>DB: write Run report
    U->>API: open Dashboard
    API-->>U: counts + "needs review" queue
    U->>API: approve application
    API->>W: submit now
    W->>DB: SUBMITTED
    API-->>U: updated status + toast
```

---

## 17. Testing Strategy

- **Backend:** unit (mocked deps; respx for HTTP; fake LLM client), golden tests (parse/tailor/normalize), idempotency (double run → zero dupes), **authorization** (cross-user access denied), safety (fabrication caught; MANUAL_ONLY never auto-submits; CAPTCHA → review; daily cap).
- **Frontend:** component tests (Vitest + Testing Library) for wizard, review actions, settings forms; an end-to-end (Playwright) happy path: signup → onboarding → review → approve.
- **Dry-run default:** CI never performs real submits; live submit gated behind explicit flags and excluded from tests.

---

## 18. Security, Compliance & Operations

- **Auth/session:** Argon2 hashing; httpOnly SameSite cookies; CSRF protection on state-changing routes; invite-only signup; rate-limited login.
- **Per-user isolation:** authorization enforced in repositories; every query filtered by `user_id`; file downloads auth-gated and ownership-checked.
- **Uploads:** validate MIME/type/size; store outside web root; scan/limit; never execute.
- **Secrets:** only in operator `.env`; `.env`, DB, file store, `node_modules` gitignored.
- **PII:** résumé/profile stored per user; redact email/phone in logs; enable disk encryption on the VPS; document data deletion (account delete removes all user rows + files).
- **ToS:** auto-submit restricted to `AUTO_SUBMIT` sources; the router cannot auto-submit `MANUAL_ONLY`; per-source rate limits + backoff.
- **Auditability:** every `Application` stores request/response (+ screenshot for browser submits); every `Run` stores stats.
- **Failure handling:** transient errors retry to `max_attempts`, then `NEEDS_REVIEW` — never a silent drop.

---

## 19. Open Questions / Decisions Deferred to Build Time

1. Embeddings: hosted API vs local `sentence-transformers` (config-switchable; local for zero-cost dev).
2. Résumé render: WeasyPrint (default) vs LaTeX template (optional).
3. Company-name → ATS-board resolution: maintain a small lookup + allow manual board entry as a fallback in Settings.
4. Background jobs: APScheduler (v1) → Celery/RQ if user count or run volume grows.
5. File store: local volume (v1) → S3-compatible later.
6. Light/dark theme: ship light first; dark optional.

---

*End of specification.*
