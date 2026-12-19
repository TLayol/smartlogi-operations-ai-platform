"""FastAPI Entrypoint for Decoupled Stage 2 AI Service (:8001)."""
from __future__ import annotations

import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from app.bootstrap_deps import ensure_requirements

ensure_requirements(
    Path(__file__).resolve().parents[1] / "requirements.txt",
    optional_packages={"faiss-cpu", "pytesseract", "google-genai"},
    service_label="Stage 2 AI",
)

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import AI_SERVICE_VERSION, CORS_ORIGINS
from app.gateway.feature_flags import ensure_default_flags
from app.observability.db import ensure_ai_db_initialized, get_ai_session
from app.observability.service import record_trace
from app.routers.ai_routes import router as ai_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_ai_db_initialized()
    db = get_ai_session()
    try:
        ensure_default_flags(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="SmartLogi Stage 2 AI Service",
    description=(
        "Standalone Decoupled AI Service (:8001) implementing Stage 2 SRS: "
        "SRI-01..05, OKA-01..04, IDP-01..04, PAD-01..05, WAA-01..05, MAA-01..05 & AI-NFR-01..10."
    ),
    version=AI_SERVICE_VERSION,
    lifespan=lifespan,
)


@app.exception_handler(Exception)
async def unhandled_ai_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Record unhandled 5xx crashes to ai_traces so MAA-05 never has an error blind spot."""
    trace_id = f"TRC-ERR-{uuid.uuid4().hex[:10].upper()}"
    db = get_ai_session()
    try:
        record_trace(
            db,
            trace_id=trace_id,
            use_case="SYSTEM-5XX",
            user={"id": None, "username": "system", "roles": []},
            input_reference=str(request.url.path)[:120],
            status="ERROR",
            latency_ms=0.0,
            error_code=type(exc).__name__,
            summary_text=f"{type(exc).__name__}: {exc}"[:400],
        )
    except Exception:
        pass
    finally:
        db.close()
    return JSONResponse(
        status_code=500,
        content={
            "detail": {
                "error_code": "INTERNAL_SERVER_ERROR",
                "trace_id": trace_id,
                "message": "Lỗi hệ thống AI nội bộ đã được ghi nhận vào MAA-05.",
            }
        },
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)

app.include_router(ai_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8001")),
    )
