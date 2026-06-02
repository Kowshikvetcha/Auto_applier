# Configuration & API Environment Settings

This document details all configuration options, environment variables (defined in `.env`), and API keys needed to run the Auto-Apply Job Agent.

---

## 1. Environment Variables (`.env` File)

Create a `.env` file in the project root directory. You can use `.env.example` as a starting template.

| Environment Variable | Type | Default Value | Description |
|---|---|---|---|
| **`DATABASE_URL`** | String | `sqlite+aiosqlite:///./jobagent.db` | Connection string. Use async sqlite locally, or postgres `postgresql+asyncpg://user:pass@host:5432/db` for production. |
| **`SESSION_SECRET`** | String | *Auto-generated* | Cryptographic key used to sign session cookies. Generate using: `python -c "import secrets; print(secrets.token_hex(32))"`. |
| **`SESSION_MAX_AGE`** | Integer | `604800` (7 days) | Session duration in seconds. |
| **`AI_PROVIDER`** | Enum | `anthropic` | LLM backend client. Allowed: `anthropic`, `openai`, `openrouter`. |
| **`AI_API_KEY`** | String | *None (Required)* | Authentication key for your selected LLM provider. |
| **`AI_MODEL`** | String | `claude-sonnet-4-6` | LLM model name (e.g. `claude-3-5-sonnet-20241022` or `gpt-4o`). |
| **`EMBEDDINGS_PROVIDER`** | Enum | `local` | Semantic match engine. Options: `local` (uses local CPU sentence-transformers) or `openai`. |
| **`EMBEDDINGS_MODEL`** | String | `all-MiniLM-L6-v2` | Embedding model (e.g. local `all-MiniLM-L6-v2` or `text-embedding-3-small`). |
| **`EMBEDDINGS_API_KEY`** | String | *None* | Key needed if `EMBEDDINGS_PROVIDER` is set to `openai`. |
| **`ADZUNA_APP_ID`** | String | *None (Optional)* | App ID for the Adzuna API (required for broad job searches). |
| **`ADZUNA_APP_KEY`** | String | *None (Optional)* | API Key for the Adzuna API. |
| **`ADZUNA_COUNTRY`** | String | `gb` | Country code for Adzuna job listings (e.g., `us`, `gb`, `ca`). |
| **`SMTP_URL`** | String | *None (Optional)* | SMTP connection URL: `smtp://user:pass@smtp.mailtrap.io:2525` or `smtps://host:465`. If empty, email outputs are redirected to system logs. |
| **`SMTP_FROM`** | String | `noreply@jobagent.local` | The email address from which notifications are sent. |
| **`INVITE_SIGNUPS_ONLY`** | Boolean | `true` | When active, signups require a valid code from `INVITE_CODES`. |
| **`INVITE_CODES`** | String | *None (Required)* | Comma-separated signup tokens (e.g., `invite-001,invite-002`). |
| **`FILE_STORE_PATH`** | Path | `./file_store` | Location where user resumes, tailored resumes, and screenshots are saved. |
| **`MAX_UPLOAD_BYTES`** | Integer | `10485760` (10MB) | Maximum file size for uploading resumes. |
| **`APP_ENV`** | Enum | `development` | Environment mode: `development` (enables docs and console logging) or `production`. |
| **`LOG_LEVEL`** | String | `INFO` | Level of logging output (e.g., `DEBUG`, `INFO`, `WARNING`, `ERROR`). |
| **`CORS_ORIGINS`** | String | `http://localhost:3000` | Comma-separated allowed CORS origins for API routing. |

---

## 2. API Key Dependencies

### LLM Integration (Anthropic / OpenAI)
- **Anthropic API Key**: In production, the system relies on Anthropic's Claude 3.5 Sonnet model for parsing resumes, answering screening questions, and tailoring resumes. You must generate an API key on the Anthropic Console.
- **OpenAI/OpenRouter Keys**: If you change `AI_PROVIDER` to `openai` or `openrouter`, configure `AI_API_KEY` with the corresponding platform token.

### Sourcing Integration (Adzuna)
- Sourcing Greenhouse, Lever, and Ashby boards does not require any credentials. They are fetched via public board tokens.
- Sourcing from the Adzuna job index (broad search) requires a developer App ID and App Key. These are free to generate on Adzuna's Developer Portal.

### Email Integration (SMTP Server)
The email notifier supports two SMTP layouts in `SMTP_URL`:
- **Standard (TLS / STARTTLS)**: `smtp://username:password@smtp.mailgun.org:587` (initiates connection and calls STARTTLS).
- **Secure SSL/TLS**: `smtps://username:password@smtp.gmail.com:465` (secure connection from boot).
