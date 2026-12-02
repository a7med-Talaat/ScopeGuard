# ScopeGuard

Minimal single-feature MVP that analyzes Arabic and English freelance job offers or contracts for scope-creep risks, clarifying questions, and an editable negotiation reply draft.

## Architecture & Data Flow

```mermaid
flowchart LR
    U[User Browser] -->|1. POST /api/analyze| API[FastAPI Backend on Vercel]
    API -->|2. 32KB Limit + Pydantic| VAL{Valid?}
    VAL -- No --> E4XX[413 / 422]
    VAL -- Yes --> RL[Sliding Window Rate Limiter]
    RL -- Exceeded --> E429[429 Too Many Requests]
    RL -- Allowed --> LLM[Groq / Gemini + XML Escaped Input]
    LLM -->|Structured JSON| API
    API -->|XSS-Safe textContent| U
    UR[UptimeRobot / Better Stack] -->|GET /health| H["/health -> 200 OK"]
```

## Local Setup

```bash
pip install -r requirements-dev.txt
cp .env.example .env
# Optionally set GROQ_API_KEY or GEMINI_API_KEY in .env (or enter via UI BYOK)
uvicorn app.main:app --reload --port 8000
```

## Tests

```bash
pytest -q
```

## Deploy on Vercel

1. Push this repository to GitHub (`.env` is excluded by `.gitignore`).
2. Import the repository in [Vercel](https://vercel.com/new) — Vercel auto-detects `app.main:app` via `pyproject.toml` and `vercel.json`.
3. Add optional Environment Variables in Vercel Project Settings (`GROQ_API_KEY`, `GEMINI_API_KEY`) or let users supply their own key via UI BYOK.
4. Deploy and verify `https://your-app.vercel.app/health` returns `{"status":"ok"}`.
