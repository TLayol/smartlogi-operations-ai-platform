"""Dedicated SQLite WAL Database for AI Service Operations (`ai_ops.db`), isolated from Web `logistics.db`."""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import AI_DB_PATH


class Base(DeclarativeBase):
    pass


_ENGINE_LOCK = threading.RLock()
_engine = None
_SessionLocal = None
_current_db_path: Path | None = None


def _configure_sqlite(dbapi_conn, _conn_rec) -> None:
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA journal_mode=WAL;")
    cur.execute("PRAGMA synchronous=NORMAL;")
    cur.execute("PRAGMA busy_timeout=5000;")
    cur.execute("PRAGMA foreign_keys=ON;")
    cur.close()


def init_ai_db(db_path: Path | None = None) -> None:
    """Initialize or rebind `ai_ops.db` SQLAlchemy engine and create tables."""
    global _engine, _SessionLocal, _current_db_path
    target = Path(db_path) if db_path else AI_DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    with _ENGINE_LOCK:
        if _engine is not None and _current_db_path == target:
            Base.metadata.create_all(bind=_engine)
            return
        if _engine is not None:
            _engine.dispose()
        url = f"sqlite:///{target.as_posix()}"
        _engine = create_engine(url, connect_args={"check_same_thread": False}, future=True)
        event.listen(_engine, "connect", _configure_sqlite)
        _SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False, expire_on_commit=False)
        _current_db_path = target
        import app.observability.models  # noqa: F401
        Base.metadata.create_all(bind=_engine)


def ensure_ai_db_initialized() -> None:
    """Initialize default DB only if no engine (e.g. pytest tmp_path DB) is already bound."""
    if _engine is None:
        init_ai_db()


def get_ai_session() -> Session:
    if _SessionLocal is None:
        init_ai_db()
    assert _SessionLocal is not None
    return _SessionLocal()


def get_ai_db() -> Generator[Session, None, None]:
    db = get_ai_session()
    try:
        yield db
    finally:
        db.close()
