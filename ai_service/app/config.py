"""Configuration, Budgets, Versions & Feature Flags for Standalone Stage 2 AI Service (:8001)."""
from __future__ import annotations

import os
from datetime import timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

AI_SERVICE_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = AI_SERVICE_DIR.parent

load_dotenv(AI_SERVICE_DIR / ".env", override=False)
load_dotenv(PROJECT_ROOT / ".env", override=False)

AI_DATA_DIR = AI_SERVICE_DIR / "data"
DATASETS_DIR = AI_DATA_DIR / "datasets"
ARTIFACTS_DIR = AI_DATA_DIR / "artifacts"
MODELS_DIR = ARTIFACTS_DIR / "models"
RAG_INDEX_DIR = ARTIFACTS_DIR / "rag_index"
SWEEPS_DIR = ARTIFACTS_DIR / "sweeps"
EVAL_DIR = ARTIFACTS_DIR / "eval"
CHARTS_DIR = ARTIFACTS_DIR / "charts"
AI_DB_PATH = Path(os.getenv("AI_DB_PATH", str(AI_DATA_DIR / "ai_ops.db")))

for _d in (AI_DATA_DIR, DATASETS_DIR, ARTIFACTS_DIR, MODELS_DIR, RAG_INDEX_DIR, SWEEPS_DIR, EVAL_DIR, CHARTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)
AI_DB_PATH.parent.mkdir(parents=True, exist_ok=True)

APP_ENV = os.getenv("APP_ENV", "development")
AI_SERVICE_VERSION = os.getenv("AI_SERVICE_VERSION", "2.0.0")
WEB_API_BASE_URL = os.getenv("WEB_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
try:
    VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
except ZoneInfoNotFoundError:
    VN_TZ = timezone(timedelta(hours=7))

WEB_TIMEOUT_S = float(os.getenv("WEB_TIMEOUT_S", "5.0"))
WEB_MAX_RETRIES = int(os.getenv("WEB_MAX_RETRIES", "2"))
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "7.0"))

# AI-NFR-06 Rate, Token, Step & Cost Budgets
AI_RATE_LIMIT_PER_MIN = int(os.getenv("AI_RATE_LIMIT_PER_MIN", "60"))
AI_DAILY_TOKEN_BUDGET = int(os.getenv("AI_DAILY_TOKEN_BUDGET", "250000"))
AI_DAILY_COST_USD_BUDGET = float(os.getenv("AI_DAILY_COST_USD_BUDGET", "2.0"))
AI_MAX_STEPS = int(os.getenv("AI_MAX_STEPS", "14"))
AI_MAX_TOOL_CALLS = int(os.getenv("AI_MAX_TOOL_CALLS", "8"))
AI_TIME_BUDGET_MS = int(os.getenv("AI_TIME_BUDGET_MS", "7500"))
AI_AUTH_CACHE_TTL_S = int(os.getenv("AI_AUTH_CACHE_TTL_S", "0"))

# Circuit breaker settings (AI-NFR-02)
CB_FAILURE_THRESHOLD = int(os.getenv("CB_FAILURE_THRESHOLD", "3"))
CB_RECOVERY_TIMEOUT_S = float(os.getenv("CB_RECOVERY_TIMEOUT_S", "15.0"))

# Env-level feature flag defaults (AI-NFR-07)
DEFAULT_FEATURE_FLAGS: dict[str, bool] = {
    "ENABLE_SRI": os.getenv("ENABLE_SRI", "true").lower() == "true",
    "ENABLE_OKA": os.getenv("ENABLE_OKA", "true").lower() == "true",
    "ENABLE_IDP": os.getenv("ENABLE_IDP", "true").lower() == "true",
    "ENABLE_PAD": os.getenv("ENABLE_PAD", "true").lower() == "true",
    "ENABLE_WAA": os.getenv("ENABLE_WAA", "true").lower() == "true",
    "ENABLE_MAA": os.getenv("ENABLE_MAA", "true").lower() == "true",
}

PIPELINE_VERSION = "stage2-v2.0"
INDEX_VERSION = "oka-hybrid-v2.0"
PROMPT_VERSIONS: dict[str, str] = {
    "SRI": "v2.0-sri",
    "OKA": "v2.0-oka",
    "IDP": "v2.0-idp",
    "PAD": "v2.0-pad",
    "WAA": "v2.0-waa",
    "MAA": "v2.0-maa",
}
MODEL_VERSIONS: dict[str, str] = {
    "sri_classifier": "v2.0-tfidf-clf",
    "idp_classifier": "v2.0-doc-clf",
    "pad_delay": "v2.0-time-split",
    "pad_demand": "v2.0-time-split",
    "pad_overdue": "v2.0-time-split",
    "pad_warehouse": "v2.0-dual-guard",
    "maa_clustering": "v2.0-root-cause",
}
_DEFAULT_LOCAL_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
]
_env_origins = [
    o.strip()
    for o in (os.getenv("AI_CORS_ORIGINS") or os.getenv("CORS_ORIGINS", "")).split(",")
    if o.strip()
]
CORS_ORIGINS = _env_origins if _env_origins else list(_DEFAULT_LOCAL_ORIGINS)
