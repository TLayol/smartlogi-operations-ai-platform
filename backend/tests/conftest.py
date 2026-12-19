from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Use isolated temporary test DB & upload dir (never pollute repo data/ directory)
_TEST_DB_DIR = Path(tempfile.mkdtemp(prefix="smartlogi_backend_test_"))
TEST_DB = _TEST_DB_DIR / "test_logistics.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["UPLOAD_DIR"] = str(_TEST_DB_DIR / "uploads")
os.environ["SEED_UAT_DATA"] = "true"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, SessionLocal, engine
from app.main import app
from app.security import rate_limiter
from app.seed import seed_uat_data


def pytest_sessionfinish(session, exitstatus):
    engine.dispose()
    shutil.rmtree(_TEST_DB_DIR, ignore_errors=True)


@pytest.fixture(scope="function")
def client():
    rate_limiter.reset_all()
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_uat_data(db)
    finally:
        db.close()

    with TestClient(app) as c:
        yield c
    rate_limiter.reset_all()
