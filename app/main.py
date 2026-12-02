import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.analyzer import AnalyzerConfigError, AnalyzerUpstreamError, analyze_contract
from app.rate_limit import SlidingWindowRateLimiter, extract_client_ip
from app.schemas import AnalysisReport, AnalyzeRequest

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"

rate_limit_rpm = int(os.getenv("RATE_LIMIT_PER_MINUTE", "10"))
rate_limiter = SlidingWindowRateLimiter(max_requests=rate_limit_rpm, window_seconds=60)

app = FastAPI(title="ScopeGuard", version="0.2.0")


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.get("/health")
def health_check():
    """Lightweight liveness check for Render and external uptime monitors."""
    return {"status": "ok"}


@app.post("/api/analyze", response_model=AnalysisReport)
async def analyze_endpoint(payload: AnalyzeRequest, request: Request, response: Response):
    """Analyze untrusted contract/offer text with rate limiting and strict validation."""
    client_ip = extract_client_ip(request)
    allowed, remaining, retry_after = rate_limiter.check(client_ip)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded. Please wait before sending another analysis request.",
            headers={"Retry-After": str(retry_after)},
        )

    response.headers["X-RateLimit-Remaining"] = str(remaining)

    try:
        return await analyze_contract(payload.text, payload.role)
    except AnalyzerConfigError:
        raise HTTPException(
            status_code=503,
            detail="Analysis service is temporarily unconfigured.",
        )
    except AnalyzerUpstreamError:
        raise HTTPException(
            status_code=502,
            detail="Could not complete analysis right now. Please try again shortly.",
        )


@app.get("/")
def serve_index():
    """Serve the single-page frontend."""
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
