"""
FastAPI app entry point.
"""
import logging
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from db.database import init_db
from routers import scan, market, journal, portfolio, intelligence

# Load .env if present (local development convenience)
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="SwingScanner API", version="1.0.0")

# CORS — configure via CORS_ORIGINS env var (comma-separated)
_raw = os.environ.get("CORS_ORIGINS", "http://localhost:5173")
_origins = [o.strip() for o in _raw.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(scan.router)
app.include_router(market.router)
app.include_router(journal.router)
app.include_router(portfolio.router)
app.include_router(intelligence.router)


@app.on_event("startup")
def startup():
    init_db()

    if os.environ.get("SCAN_SCHEDULE_ENABLED", "false").lower() == "true":
        try:
            from services.scheduler import start_scheduler
            start_scheduler()
        except Exception as exc:
            logging.getLogger(__name__).warning("Scheduler failed to start: %s", exc)


@app.on_event("shutdown")
def shutdown():
    try:
        from services.scheduler import stop_scheduler
        stop_scheduler()
    except Exception:
        pass


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/notify/test")
def test_notification():
    """Send a test notification to verify email/SMS config."""
    try:
        from services.notifications import send_test_notification
        return send_test_notification()
    except Exception as exc:
        return {"error": str(exc), "configured": False}


# ── Serve React SPA (production build embedded via Docker) ────────────────────
_STATIC = Path(__file__).parent / "static"

if _STATIC.exists():
    _assets = _STATIC / "assets"
    if _assets.exists():
        app.mount("/assets", StaticFiles(directory=str(_assets)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        # Serve actual files (favicon.ico, vite.svg, etc.) if they exist
        candidate = _STATIC / full_path
        if candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        # Everything else → index.html (React Router handles client-side routing)
        return FileResponse(str(_STATIC / "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
