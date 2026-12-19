from __future__ import annotations

import logging
import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from app.bootstrap_deps import ensure_requirements

_ROOT_REQ = Path(__file__).resolve().parents[2] / "requirements.txt"
_WEB_REQ_FILE = _ROOT_REQ if _ROOT_REQ.exists() else (Path(__file__).resolve().parents[1] / "requirements.txt")
ensure_requirements(
    _WEB_REQ_FILE,
    optional_packages={"psycopg2-binary", "alembic"},
    service_label="Stage 1 Web",
)

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from typing import Any
from app.config import APP_ENV, APP_VERSION, BASE_DIR, CORS_ORIGINS
from app.database import Base, SessionLocal, engine
from app.routers import admin, attachments, auth, payments, public, rental, sales, transport, warehouse
from app.seed import seed_uat_data
from app.services.audit import correlation_id_ctx

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("logistics_app")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if os.getenv("SEED_UAT_DATA", "true").lower() == "true":
        db = SessionLocal()
        try:
            seed_uat_data(db)
        finally:
            db.close()
    yield


app = FastAPI(
    title="SmartLogi Operations Platform API",
    description="Hệ thống Quản lý Vận tải, Cho thuê xe vận tải & Kho bãi trung chuyển (Stage 1 Software SRS).",
    version=APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_context_and_security_headers(request: Request, call_next):
    cid = request.headers.get("X-Correlation-ID") or uuid.uuid4().hex[:16]
    token = correlation_id_ctx.set(cid)
    try:
        response = await call_next(request)
        response.headers["X-Correlation-ID"] = cid
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response
    except Exception as exc:
        logger.exception("Unhandled error correlation_id=%s path=%s", cid, request.url.path)
        # NFR-10: Never leak stack trace or secrets to clients
        return JSONResponse(
            status_code=500,
            content={
                "error_code": "INTERNAL_SERVER_ERROR",
                "message": "Đã xảy ra lỗi hệ thống. Vui lòng cung cấp mã tra cứu lỗi cho quản trị viên.",
                "correlation_id": cid,
            },
            headers={"X-Correlation-ID": cid},
        )
    finally:
        correlation_id_ctx.reset(token)


@app.get("/api/v1/health", tags=["System"])
def health_check():
    """NFR-11: Liveness probe verifying DB connectivity."""
    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "env": APP_ENV, "version": APP_VERSION, "database": "connected"}
    finally:
        db.close()


@app.get("/api/v1/ready", tags=["System"])
@app.get("/ready", include_in_schema=False)
def readiness_check():
    """Readiness Probe (NFR-11): checks DB connectivity & BusinessDocument corpus."""
    checks: dict[str, Any] = {}
    ready = True

    db = SessionLocal()
    try:
        db.execute(text("SELECT 1"))
        doc_count = int(db.execute(text("SELECT COUNT(*) FROM business_documents")).scalar() or 0)
        checks["database"] = {"ready": doc_count > 0, "business_documents": doc_count}
        if doc_count <= 0:
            ready = False
    except Exception as exc:
        ready = False
        checks["database"] = {"ready": False, "error": type(exc).__name__}
    finally:
        db.close()

    payload = {"status": "ready" if ready else "not_ready", "env": APP_ENV, "version": APP_VERSION, "checks": checks}
    return JSONResponse(status_code=200 if ready else 503, content=payload)


app.include_router(auth.router)
app.include_router(public.router)
app.include_router(admin.router)
app.include_router(sales.router)
app.include_router(transport.router)
app.include_router(rental.router)
app.include_router(warehouse.router)
app.include_router(payments.router)
app.include_router(attachments.router)

def resolve_spa_asset(dist_dir: Path, full_path: str) -> Path:
    """Safely resolve a SPA asset inside dist_dir; fall back to index.html on traversal or miss."""
    dist_root = dist_dir.resolve()
    if full_path and not Path(full_path).is_absolute():
        candidate = (dist_root / full_path).resolve()
        if candidate.is_relative_to(dist_root) and candidate.is_file():
            return candidate
    return dist_root / "index.html"


# Optional single-port serving of built React SPA (frontend/dist)
_FRONTEND_DIST = BASE_DIR / "frontend" / "dist"
if _FRONTEND_DIST.exists() and (_FRONTEND_DIST / "index.html").exists():
    if (_FRONTEND_DIST / "assets").exists():
        app.mount("/assets", StaticFiles(directory=str(_FRONTEND_DIST / "assets")), name="spa-assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith(("api/", "docs", "redoc", "openapi.json")):
            return JSONResponse(status_code=404, content={"error_code": "NOT_FOUND", "message": "Endpoint không tồn tại."})
        return FileResponse(str(resolve_spa_asset(_FRONTEND_DIST, full_path)))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
    )

