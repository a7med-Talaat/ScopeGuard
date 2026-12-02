# Implementation Plan — ScopeGuard (`tasks.md`)

## Milestone 1: Foundation, Health Check & Project Skeleton
- [x] Task 1.1: Create `requirements.txt` (`fastapi`, `uvicorn[standard]`, `pydantic`, `python-dotenv`, `google-genai`, `pytest`, `httpx`) and `render.yaml` / start command.
- [x] Task 1.2: Create FastAPI app (`app/main.py`) with `GET /health` returning `{"status": "ok"}` and HTTP `200`.
- [x] Task 1.3: Serve minimal static frontend shell (`static/index.html`).
- Verification: `pytest` test for `/health` passes; local server starts cleanly.

## Milestone 2: Core Backend Logic, Validation, Rate Limit & Gemini Integration
- [x] Task 2.1: Define Pydantic schemas (`app/schemas.py`) for request (`text`: 30..6000 chars, optional `role`) and structured response (`red_flags`, `clarifying_questions`, `reply_draft`, `detected_language`).
- [x] Task 2.2: Implement In-Memory Sliding Window Rate Limiter (`app/rate_limit.py`) supporting `X-Forwarded-For` and returning `429` with `Retry-After`.
- [x] Task 2.3: Implement Gemini analyzer service (`app/analyzer.py`) with `<untrusted_contract>` XML isolation, Arabic/English auto-reply support, and strict structured JSON output.
- [x] Task 2.4: Wire `POST /api/analyze` in `app/main.py` with clean error handling (never leaking internal exceptions or keys).
- Verification: `pytest` covers validation (422), rate limiting (429), mocked Gemini success (200), and upstream failure handling (502).

## Milestone 3: Clean Minimal Frontend & End-to-End Verification
- [x] Task 3.1: Build minimal clean RTL/LTR-aware UI (`static/index.html`, `static/styles.css`, `static/app.js`) with sample contract presets (Arabic & English), loading state, error banner, and safe `textContent` rendering.
- [x] Task 3.2: Add one-click Copy button for the reply draft and clarifying questions.
- Verification: Manual test in browser + check DevTools Console & Network.

## Milestone 4: Security Audit, GitHub Push, Vercel Deploy & Monitoring
- [x] Task 4.1: Run Security Audit review (check XSS, Prompt Injection, Rate Limit bypass, Secret exposure, Input limits) and fix any findings.
- [ ] Task 4.2: Push clean repo to GitHub (`git status` free of `.env`), deploy on Vercel, and configure optional env vars.
- [ ] Task 4.3: Manually test live Vercel URL + connect UptimeRobot / Better Stack to `/health` with Telegram/Discord/Email alert.
