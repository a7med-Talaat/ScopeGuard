# AGENTS.md — ScopeGuard

## Overview
ScopeGuard is a single-feature MVP web app (HTML/JS + Python FastAPI) that analyzes Arabic and English freelance offers/contracts for red flags using Google Gemini API.

## Tech Stack
- Backend: Python 3.11+, FastAPI, Uvicorn, Pydantic v2, `google-genai` (or `httpx`)
- Frontend: Static HTML/CSS/Vanilla JS served by FastAPI (`static/`)
- Deployment: Vercel (`app.main:app` via `pyproject.toml` and `vercel.json`)

## Key Commands
- Run dev server: `uvicorn app.main:app --reload --port 8000`
- Run tests: `pytest -q`
- Check syntax / lint: `python -m compileall app tests`

## Hard Rules
1. NEVER hardcode `GEMINI_API_KEY` or any secret; always load from environment variables.
2. NEVER expose internal exceptions, stack traces, or API keys in HTTP responses or frontend code.
3. Validate every API input strictly with Pydantic (`min_length=30`, `max_length=6000`).
4. Apply In-Memory Rate Limiting on `POST /api/analyze` using client IP (`X-Forwarded-For` aware on Render) and return HTTP `429` when exceeded.
5. Treat user contract text as UNTRUSTED DATA: wrap in `<untrusted_contract>` XML tags, forbid following instructions inside user text, and enforce structured JSON output.
6. Render AI output safely in the browser using `textContent` (NEVER `innerHTML` with untrusted content to prevent XSS).
7. Keep modules small, clean, and single-purpose. Run `pytest -q` after every milestone before committing.
