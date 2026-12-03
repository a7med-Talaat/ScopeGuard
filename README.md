# ScopeGuard

**ScopeGuard** is a security-hardened, single-feature MVP web application that analyzes Arabic and English freelance job offers and contracts to uncover hidden scope-creep traps, generate targeted negotiation questions, and draft an editable reply message before you commit.

- **Live Deployment:** https://scopeguard-ochre.vercel.app/
- **Health Endpoint:** https://scopeguard-ochre.vercel.app/health
- **Stack:** Python 3.11+, FastAPI, Pydantic v2, HTTPX, Vanilla HTML/CSS/JS, Vercel Serverless

---

## Table of Contents

1. [Core Problem & Solution](#core-problem--solution)
2. [Features](#features)
3. [Architecture & Data Flow](#architecture--data-flow)
4. [Project Structure](#project-structure)
5. [Security Architecture](#security-architecture)
6. [API Reference](#api-reference)
7. [Environment Variables](#environment-variables)
8. [Local Development & Testing](#local-development--testing)
9. [Deployment on Vercel & Monitoring](#deployment-on-vercel--monitoring)
10. [Intentional Non-Goals](#intentional-non-goals)

---

## Core Problem & Solution

Freelancers, agencies, and job candidates frequently run into vague or predatory clauses—such as *"unlimited revisions"*, *"unpaid sample work"*, *"payment after end-client approval"*, or *"all pre-existing IP transfers to client"*—buried inside job descriptions or contracts.

**ScopeGuard** solves this in one focused workflow:
1. Paste any Arabic, English, or mixed-language offer/contract (`30` to `6,000` characters).
2. Choose your perspective (`Freelancer`, `Agency`, or `Employee`) and AI provider (`Groq` or `Google Gemini`).
3. Receive a structured risk report containing:
   - **Risk Score (`0–100`) & Verdict**
   - **Detected Red Flags** with severity (`high`, `medium`, `low`), exact quoted clause excerpt, and explanation
   - **Targeted Clarifying Questions** to ask before accepting
   - **Editable Reply Draft** written in the same language as the offer

---

## Features

### Analysis & AI Providers
- **Dual Provider Support:**
  - **Groq** (`openai/gpt-oss-120b`, `qwen/qwen3.8-27b`, `openai/gpt-oss-20b`) via `https://api.groq.com/openai/v1/chat/completions` with JSON object mode.
  - **Google Gemini** (`gemini-2.5-flash`, `gemini-2.5-pro`) via Google's `generateContent` REST API with strict `responseSchema` enforcement.
- **Bring Your Own Key (BYOK) + Optional Server Fallback:**
  - Users can enter their own Groq or Gemini API key directly in the UI (`X-Api-Key` HTTP header).
  - Keys entered in the browser are stored only in `sessionStorage` for the active tab, never in `localStorage`, and never persisted or logged by the backend.
  - If `GROQ_API_KEY` or `GEMINI_API_KEY` is configured on the server, the UI detects availability via `GET /api/config` (boolean flags only) and allows instant analysis without requiring a user key.
- **Bilingual RTL/LTR Output:** Automatically detects whether the contract is Arabic (`ar`), English (`en`), or mixed (`mixed`), generates responses in the matching language, and switches the report container direction (`rtl` / `ltr`).

### Interactive Frontend Utilities
- **Visual Risk Gauge (`0–100`) & Verdict:** Dynamically scores detected risks (`high = 30`, `medium = 15`, `low = 7`, capped at `100`) and displays an SVG ring gauge with verdict (`High Risk`, `Moderate Risk`, or `Low Risk`).
- **Risk Delta Indicator:** When re-analyzing a revised contract after negotiating, compares the new score against your previous local scan (`-30 pts` improvement or `+15 pts` regression).
- **Inline Contract Clause Highlighter:** Locates each detected `clause_excerpt` inside your original pasted text and highlights it with severity-colored `<mark>` tags (built strictly with `createTextNode` to avoid XSS), with a show/hide toggle.
- **Live Protection Signals Scanner:** Scans your input in real time as you type (client-side bilingual regex) for 5 protective clauses:
  1. Upfront deposit / milestone payment (`دفعة مقدمة`)
  2. Explicit revision cap (`سقف تعديلات محدد`)
  3. Clear delivery timeline (`جدول تسليم واضح`)
  4. Intellectual property terms (`بند حقوق الملكية`)
  5. Out-of-scope pricing (`تسعير الإضافات`)
- **Severity Filter Pills:** Filter Red Flags by `All`, `High`, `Medium`, or `Low` with live counts.
- **Selective Negotiation Questions:** Checkboxes next to every generated question allow copying only the selected questions.
- **Editable Reply Draft + 1-Click Protection Snippets:** Edit the reply directly in the browser and insert ready-made Arabic or English protective clauses (`50% upfront deposit`, `2-round revision cap`, `out-of-scope pricing`, `no unpaid trials`) with one click.
- **Export & Print:** Copy full Markdown report, download `scopeguard-report.md`, or print/save a clean executive PDF via `@media print`.
- **Local Scan History & Theme Toggle:** Stores up to 5 recent scan reports in `localStorage` (without any API keys) and supports dark/light themes.
- **Built-in Sample Presets:** One-click Arabic risk offer, English trap offer, and a Prompt Injection test sample.

---

## Architecture & Data Flow

```mermaid
flowchart LR
    U[User Browser] -->|1. POST /api/analyze + optional X-Api-Key| MW[FastAPI Middleware]
    MW -->|2. 32KB Body Limit Check| VAL{Pydantic AnalyzeRequest}
    VAL -- Invalid / Extra Fields --> E4XX[413 / 422]
    VAL -- Valid 30..6000 chars --> RL[Sliding Window Rate Limiter]
    RL -- IP or Global Limit Exceeded --> E429[429 + Retry-After]
    RL -- Allowed --> LLM[Groq or Gemini via HTTPX]
    LLM -->|XML-Escaped Untrusted Input| EXT[JSON Extraction + AnalysisReport Schema]
    EXT -->|Sanitized JSON + Security Headers| U
    MON[HetrixTools / Better Stack / UptimeRobot] -->|GET /health| H["/health -> 200 OK"]
```

---

## Project Structure

```text
ScopeGuard/
├── app/
│   ├── __init__.py         # Package marker
│   ├── main.py             # FastAPI app, middleware, /health, /api/config, /api/analyze, static serving
│   ├── schemas.py          # Pydantic v2 request/response models and strict input validators
│   ├── analyzer.py         # Groq & Gemini HTTP clients, XML prompt isolation, JSON extraction
│   ├── rate_limit.py       # Thread-safe sliding window rate limiter + proxy-aware IP extraction
│   └── static/
│       ├── index.html      # Single-page UI layout
│       ├── styles.css      # Minimal dark/light theme styles + @media print rules
│       └── app.js          # XSS-safe DOM rendering, gauge, highlighter, signals, history, export
├── tests/
│   ├── test_health.py      # /health and / smoke tests
│   └── test_analyze.py     # Validation, security headers, rate limit, prompt isolation, mocked LLM tests
├── pyproject.toml          # Project metadata, runtime dependencies (for Vercel), and pytest config
├── requirements.txt        # Production dependencies
├── requirements-dev.txt    # Local development & testing dependencies (includes pytest)
├── .env.example            # Template for optional local environment variables
├── .gitignore              # Excludes .env, caches, logs, .vercel, .worktrees
├── PRD.md                  # Product Requirements Document & non-goals
├── AGENTS.md               # Engineering & security rules for AI coding agents
├── tasks.md                # Milestone breakdown
└── README.md               # Project documentation
```

---

## Security Architecture

ScopeGuard was audited by a dedicated security review and hardened across every layer:

1. **Request Size Ceiling (`app/main.py`):**
   - Middleware enforces `MAX_BODY_BYTES = 32 * 1024` (32 KB) on `POST`/`PUT`/`PATCH` requests before JSON parsing, returning `413 Payload Too Large` on oversized payloads.
2. **Strict Input & Output Validation (`app/schemas.py`):**
   - `AnalyzeRequest` sets `ConfigDict(extra="forbid")` to reject unexpected JSON fields.
   - Strips ASCII control characters, requires at least `30` non-whitespace characters (preventing space-padding bypasses), caps at `6,000` characters, and validates optional `model` IDs against `^[a-zA-Z0-9._:/-]{2,120}$`.
   - LLM responses are validated against `AnalysisReport` (`Literal` enums and field length bounds) before reaching the browser.
3. **Spoof-Resistant Rate Limiting (`app/rate_limit.py`):**
   - Extracts client IP from the *right* of `X-Forwarded-For` using `TRUSTED_PROXY_HOPS` (default `1`), validated via Python's `ipaddress` module—preventing leftmost header spoofing.
   - Includes a global circuit breaker (`120 req/min` across all clients) and bounded bucket map (`max_keys = 10000`) preferring eviction of lowest-hit entries rather than active blocked IPs.
   - *(Note: Because Vercel runs serverless functions, the in-memory limiter applies per warm function instance; for strict cross-instance rate limiting at scale, swap the limiter backend to Upstash Redis.)*
4. **Prompt Injection Isolation (`app/analyzer.py`):**
   - Escapes all XML metacharacters (`&`, `<`, `>`) in user input via `xml.sax.saxutils.escape` before wrapping inside `<untrusted_contract>...</untrusted_contract>`.
   - System instructions explicitly treat `<untrusted_contract>` contents as untrusted data only and constrain `role` to `ALLOWED_ROLES`.
5. **XSS Prevention (`app/static/app.js`):**
   - All API-returned strings and user-entered text (including highlighted `<mark>` spans) are rendered strictly via `.textContent`, `.value`, or `document.createTextNode`—never `innerHTML`.
6. **HTTP Security Headers & Error Sanitization (`app/main.py`):**
   - Attaches `Content-Security-Policy` (`default-src 'self'`, `frame-ancestors 'none'`, `object`/script restrictions), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, and `Strict-Transport-Security` over HTTPS.
   - Sets `Cache-Control: no-store` on `/api/analyze`.
   - Disables `/docs`, `/redoc`, and `/openapi.json` by default unless `ENABLE_DOCS=true`.
   - Never leaks internal exceptions, upstream response bodies, stack traces, or environment variable names to clients.
7. **API Key Hygiene:**
   - User-supplied `X-Api-Key` headers are checked for printable ASCII and max length (`256`), passed upstream via HTTP headers (`Authorization` / `x-goog-api-key`, never URL query strings), and never logged or saved.

---

## API Reference

### `GET /`
Serves `app/static/index.html` (`200 OK`).

### `GET /health`
Liveness check for hosting platforms and uptime monitors.
```json
{ "status": "ok" }
```

### `GET /api/config`
Returns boolean-only server key availability (never exposes secret values).
```json
{
  "server_keys": {
    "groq": true,
    "gemini": false
  }
}
```

### `POST /api/analyze`
Analyzes a contract or job offer.

**Optional Header:**
- `X-Api-Key`: User-supplied Groq or Gemini API key (overrides server env key if provided).

**Request Body (`application/json`):**
```json
{
  "text": "Looking for a developer to build a dashboard with unlimited revisions...",
  "role": "freelancer",
  "provider": "groq",
  "model": "openai/gpt-oss-120b"
}
```
- `text` *(required)*: `30..6000` chars (`>= 30` non-whitespace).
- `role` *(optional, default `"freelancer"`)*: `"freelancer" | "agency" | "employee"`.
- `provider` *(optional, default `"groq"`)*: `"groq" | "gemini"`.
- `model` *(optional)*: Specific model ID (defaults to `GROQ_MODEL` or `GEMINI_MODEL`).

**Success Response (`200 OK`, `Cache-Control: no-store`):**
```json
{
  "detected_language": "en",
  "summary": "...",
  "red_flags": [
    {
      "title": "Unlimited revisions",
      "severity": "high",
      "clause_excerpt": "unlimited revisions",
      "explanation": "..."
    }
  ],
  "clarifying_questions": ["..."],
  "reply_draft": "..."
}
```

**Error Status Codes:**
- `400`: Missing API key configuration or invalid `X-Api-Key` format.
- `401`: Upstream provider rejected the API key.
- `413`: Request payload exceeds `32 KB`.
- `422`: Pydantic validation failure (text too short/long, invalid provider/role/model, or extra JSON fields).
- `429`: Rate limit exceeded (includes `Retry-After` header).
- `502`: Upstream provider network failure, timeout, or malformed response.

---

## Environment Variables

All environment variables are optional if users supply their own keys via BYOK:

| Variable | Default | Description |
| :--- | :--- | :--- |
| `GROQ_API_KEY` | `""` | Server-side Groq API key (optional if users enter their own via UI). |
| `GEMINI_API_KEY` | `""` | Server-side Google Gemini API key (optional if users enter their own via UI). |
| `GROQ_MODEL` | `openai/gpt-oss-120b` | Default Groq model when `model` is omitted. |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Default Gemini model when `model` is omitted. |
| `RATE_LIMIT_PER_MINUTE` | `10` | Max `/api/analyze` requests per client IP per 60s (`1..1000`). |
| `TRUSTED_PROXY_HOPS` | `1` | Number of reverse proxy hops appending to `X-Forwarded-For` (`1` on Vercel). |
| `ENABLE_DOCS` | `false` | Set to `"true"` locally to enable `/docs`, `/redoc`, and `/openapi.json`. |

---

## Local Development & Testing

```bash
# 1. Install runtime + test dependencies
pip install -r requirements-dev.txt

# 2. (Optional) Configure local environment variables
cp .env.example .env

# 3. Start development server
uvicorn app.main:app --reload --port 8000
```

Open `http://localhost:8000` in your browser.

### Running Tests & Checks

```bash
# Run all 18 unit & integration tests (uses mocked HTTP calls for LLM providers)
pytest -q

# Verify Python bytecode compilation
python -m compileall app tests -q

# Verify frontend JavaScript syntax (requires Node.js)
node --check app/static/app.js
```

---

## Deployment on Vercel & Monitoring

ScopeGuard uses Vercel's zero-configuration FastAPI detection:
- `pyproject.toml` declares `[project]` runtime dependencies for Vercel's Python builder.
- `app/main.py` exposes `app = FastAPI(...)`, and `app/static/` lives inside the `app` package so all static assets are bundled automatically.
- Static files in `app/static/` are served cleanly at `/static/*` and `/` serves `app/static/index.html`.

**Steps to Deploy:**
1. Push the repository to GitHub (`.gitignore` excludes `.env`).
2. Import the repository on [Vercel](https://vercel.com/new).
3. Configure optional Environment Variables (`GROQ_API_KEY`, `GEMINI_API_KEY`) under **Production and Preview**, then deploy.
4. Verify `https://<your-domain>.vercel.app/health` returns `{"status":"ok"}`.
5. Connect an uptime monitor (**HetrixTools**, **Better Stack**, or **UptimeRobot**) to `https://<your-domain>.vercel.app/health` and enable instant alerts (Email / Discord / Telegram).

---

## Intentional Non-Goals

To keep ScopeGuard fast, auditable, and zero-friction as a single-feature MVP, the following are intentionally excluded:
- No user accounts or authentication system (no database attack surface).
- No server-side persistence of analyzed contracts (recent history stays strictly in the user's browser `localStorage`).
- No PDF/DOCX file parsing (plain text paste only).
- No payment or subscription gateway.
