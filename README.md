# ScopeGuard

Minimal single-feature MVP that analyzes Arabic and English freelance job offers or contracts for scope-creep risks, clarifying questions, and a copy-ready reply draft.

## Architecture & Data Flow

```mermaid
flowchart LR
    U[User Browser] -->|1. POST /api/analyze| API[FastAPI Backend]
    API -->|2. 32KB Limit + Pydantic| VAL{Valid?}
    VAL -- No --> E4XX[413 / 422]
    VAL -- Yes --> RL[In-Memory Rate Limiter]
    RL -- Exceeded --> E429[429 Too Many Requests]
    RL -- Allowed --> LLM[Gemini API + XML Escaped Input]
    LLM -->|Structured JSON| API
    API -->|XSS-Safe textContent| U
    UR[UptimeRobot / Better Stack] -->|GET /health| H["/health -> 200 OK"]
```

## Local Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Set GEMINI_API_KEY in .env
uvicorn app.main:app --reload --port 8000
```

## Tests

```bash
pytest -q
```

## Deploy on Render

- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- Health check path: `/health`
- Environment variables: `GEMINI_API_KEY` (required), `GEMINI_MODEL` (optional, default `gemini-2.5-flash`), `RATE_LIMIT_PER_MINUTE` (optional, default `10`), `TRUSTED_PROXY_HOPS` (default `1`)
