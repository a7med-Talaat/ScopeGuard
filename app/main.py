import os
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

from app.analyzer import (
    AnalyzerAuthError,
    AnalyzerConfigError,
    AnalyzerUpstreamError,
    analyze_contract,
)
from app.rate_limit import SlidingWindowRateLimiter, extract_client_ip
from app.schemas import AnalysisReport, AnalyzeRequest

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
MAX_BODY_BYTES = 32 * 1024  # 32 KB hard ceiling before JSON parsing
MAX_API_KEY_LEN = 256

try:
    rate_limit_rpm = max(1, min(1000, int(os.getenv("RATE_LIMIT_PER_MINUTE", "10"))))
except ValueError:
    rate_limit_rpm = 10

rate_limiter = SlidingWindowRateLimiter(max_requests=rate_limit_rpm, window_seconds=60)

enable_docs = os.getenv("ENABLE_DOCS", "false").lower() == "true"
app = FastAPI(
    title="ScopeGuard",
    version="0.6.0",
    docs_url="/docs" if enable_docs else None,
    redoc_url="/redoc" if enable_docs else None,
    openapi_url="/openapi.json" if enable_docs else None,
)

CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "connect-src 'self'; "
    "img-src 'self'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


def _sanitize_user_api_key(raw_key: str | None) -> str | None:
    if not raw_key:
        return None
    cleaned = raw_key.strip()
    if not cleaned:
        return None
    if len(cleaned) > MAX_API_KEY_LEN or any(ord(ch) < 33 or ord(ch) > 126 for ch in cleaned):
        raise HTTPException(status_code=400, detail="Invalid API key format.")
    return cleaned


@app.middleware("http")
async def enforce_body_limit_and_headers(request: Request, call_next):
    if request.method in ("POST", "PUT", "PATCH"):
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > MAX_BODY_BYTES:
                    return JSONResponse(
                        status_code=413,
                        content={"detail": "Request payload is too large."},
                    )
            except ValueError:
                return JSONResponse(
                    status_code=400,
                    content={"detail": "Invalid Content-Length header."},
                )
        body = await request.body()
        if len(body) > MAX_BODY_BYTES:
            return JSONResponse(
                status_code=413,
                content={"detail": "Request payload is too large."},
            )

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["Content-Security-Policy"] = CSP_POLICY
    if request.headers.get("x-forwarded-proto") == "https" or request.url.scheme == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.get("/health")
def health_check():
    """Lightweight liveness check for Render and external uptime monitors."""
    return {"status": "ok"}


@app.get("/api/config")
def public_config():
    """Expose only boolean availability of server-side keys (never secret values)."""
    return {
        "server_keys": {
            "groq": bool(os.getenv("GROQ_API_KEY", "").strip()),
            "gemini": bool(os.getenv("GEMINI_API_KEY", "").strip()),
        }
    }


@app.post("/api/analyze", response_model=AnalysisReport)
async def analyze_endpoint(
    payload: AnalyzeRequest,
    request: Request,
    response: Response,
    x_api_key: str | None = Header(default=None, alias="X-Api-Key"),
):
    """Analyze untrusted contract/offer text using Groq or Gemini (BYOK or server env)."""
    client_ip = extract_client_ip(request)
    allowed, remaining, retry_after = rate_limiter.check(client_ip)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please wait before sending another analysis request.",
            headers={"Retry-After": str(retry_after)},
        )

    response.headers["X-RateLimit-Remaining"] = str(remaining)
    response.headers["Cache-Control"] = "no-store"

    clean_key = _sanitize_user_api_key(x_api_key)

    try:
        return await analyze_contract(
            contract_text=payload.text,
            role=payload.role,
            provider=payload.provider,
            model=payload.model,
            user_api_key=clean_key,
        )
    except AnalyzerConfigError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except AnalyzerAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc))
    except AnalyzerUpstreamError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@app.get("/")
def serve_index():
    """Serve the single-page frontend."""
    return FileResponse(STATIC_DIR / "index.html")


if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
