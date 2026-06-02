# Auto-Apply Job Agent

A self-hosted, multi-user web application designed to automate the end-to-end job search and application process. Users upload resumes, customize search target tags, define EEO standard answers, and configure target ATS boards. The background orchestrator then automatically matches, structures, validates, and submits applications on their behalf.

---

## 🚀 Navigation Guide

For deep-dive documentation on specific areas of the project, check out:

* **[AI Assistant Handover (`agent.md`)](file:///e:/kowshik/projects/Auto_applier/agent.md)**: Bootstrapping manual and coding rules for developers and AI agents.
* **[Codebase File Structure](file:///e:/kowshik/projects/Auto_applier/documents/file_structure.md)**: Module definitions and file-by-file explanations.
* **[Configuration & APIs Guide](file:///e:/kowshik/projects/Auto_applier/documents/configuration.md)**: Explains `.env` settings, credentials, and email options.
* **[User Operational Manual](file:///e:/kowshik/projects/Auto_applier/documents/user_guide.md)**: Explains user onboarding, review workflows, and submission policies.

---

## 🛠️ Technology Stack

* **Backend API & Service**: FastAPI (Python 3.12) + SQLModel (SQLAlchemy ORM) + SQLite (Local Dev) / PostgreSQL (Prod).
* **LLM Engine**: Anthropic Claude 3.5 Sonnet (Provider-agnostic structure).
* **Semantic Matcher**: Local SentenceTransformers (`all-MiniLM-L6-v2`) / OpenAI Embeddings.
* **Forms Submitter & Automator**: Direct API payloads + Playwright (Headless Browser Automation).
* **Scheduling**: APScheduler (Per-user scheduled cron triggers).
* **Frontend SPA**: Vite + React 18 + TypeScript + Tailwind CSS (using fluid HSL design variables).
* **Email dispatch**: standard SMTP (via `smtplib` async threads).

---

## 🏃 Local Setup (Quickstart)

Ensure you have **Python 3.12** and **Node.js (v18+)** installed.

### 1. Clone the Repository
Clone the repository using Git and navigate to the project directory:
```powershell
git clone <your-repository-url>
cd Auto_applier
```

### 2. Configure the Environment
Copy the example configuration to your working `.env` file:
```powershell
cp .env.example .env
```
Open `.env` and fill in:
* `AI_API_KEY`: Your Anthropic API Key (required for resume parser and tailoring).
* `SESSION_SECRET`: Set a secure secret key.
* `INVITE_CODES`: Comma-separated list of login signup codes (e.g. `invite-dev-001`).

### 3. Set Up the Backend
1. Initialize the virtual environment and activate it:
   ```powershell
   cd backend
   python -m venv .venv
   .venv\Scripts\activate
   ```
2. Install the required dependencies:
   ```powershell
   pip install -r requirements.txt
   pip install -r requirements-optional.txt
   pip install -e .
   ```
3. Install browser instances for Playwright automation:
   ```powershell
   playwright install chromium
   ```
4. Boot the FastAPI API application:
   ```powershell
   uvicorn main:app --reload
   ```
   The interactive Swagger documentation is available at `http://localhost:8000/docs`.

### 4. Set Up the Frontend
1. Open a new terminal in the frontend directory:
   ```powershell
   cd frontend
   npm install
   ```
2. Launch the Vite development server:
   ```powershell
   npm run dev
   ```
   Open `http://localhost:5173` in your browser. Use an invite code from your `.env` to sign up!

---

## 🐳 Docker Deployment (Production Compose)

To build and run the entire multi-container service (SPA + API + PostgreSQL Database + Worker scheduler) using Docker Compose:

1. Ensure your `.env` variables are correctly filled.
2. Build and boot the stack:
   ```powershell
   docker compose up --build -d
   ```
* **Frontend SPA**: Runs at `http://localhost:3000`
* **API Documentation**: Runs at `http://localhost:8000/docs`
* **PostgreSQL Engine**: Listens internally on port `5432`

---

## 🧪 Testing Suite

We use `pytest` with `pytest-asyncio` for unit and integration testing.

```powershell
cd backend
.venv\Scripts\pytest tests/ -v
```

Tests cover:
- User signup and login authentication.
- Scoped data access and database repo boundary limits.
- Submitter safety filters (verifying that `MANUAL_ONLY` sources are never auto-submitted).
- Anti-fabrication validations (catching LLM-fabricated resume achievements).
- Email digest scheduling and log routing.
