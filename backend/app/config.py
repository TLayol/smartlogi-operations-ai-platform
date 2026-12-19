from __future__ import annotations

import os
from datetime import timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env", override=False)
DATA_DIR = BASE_DIR / "data"
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", str(DATA_DIR / "uploads")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

APP_ENV = os.getenv("APP_ENV", "development")
APP_VERSION = os.getenv("APP_VERSION", "1.0.0-rc1")
_raw_db_url = os.getenv("DATABASE_URL", f"sqlite:///{(DATA_DIR / 'logistics.db').as_posix()}")
if _raw_db_url.startswith("sqlite:///./"):
    _rel_db = _raw_db_url[len("sqlite:///./"):]
    DATABASE_URL = f"sqlite:///{(BASE_DIR / _rel_db).as_posix()}"
else:
    DATABASE_URL = _raw_db_url
SECRET_PEPPER = os.getenv("SECRET_PEPPER", "dev-local-pepper-change-in-prod")
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://127.0.0.1:8000,http://localhost:8000,http://localhost:8080,http://localhost:3000",
    ).split(",")
    if o.strip()
]

try:
    VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
except ZoneInfoNotFoundError:
    VN_TZ = timezone(timedelta(hours=7))
SESSION_IDLE_MINUTES = int(os.getenv("SESSION_IDLE_MINUTES", "30"))
SESSION_MAX_MINUTES = int(os.getenv("SESSION_MAX_MINUTES", "60"))
LOGIN_MAX_FAILS = int(os.getenv("LOGIN_MAX_FAILS", "5"))
LOGIN_LOCK_MINUTES = int(os.getenv("LOGIN_LOCK_MINUTES", "15"))
PUBLIC_SUBMIT_LIMIT = int(os.getenv("PUBLIC_SUBMIT_LIMIT", "5"))
PUBLIC_SUBMIT_WINDOW_MINUTES = int(os.getenv("PUBLIC_SUBMIT_WINDOW_MINUTES", "10"))
PUBLIC_LOOKUP_FAIL_LIMIT = int(os.getenv("PUBLIC_LOOKUP_FAIL_LIMIT", "10"))
PUBLIC_LOOKUP_WINDOW_MINUTES = int(os.getenv("PUBLIC_LOOKUP_WINDOW_MINUTES", "15"))
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB (NFR-07)
ALLOWED_UPLOAD_MIMES = {"application/pdf", "image/jpeg", "image/png"}
