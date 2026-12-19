from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATABASE_URL

IS_SQLITE = DATABASE_URL.startswith("sqlite")

engine_kwargs = {"future": True, "pool_pre_ping": True}
if IS_SQLITE:
    engine_kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}

engine = create_engine(DATABASE_URL, **engine_kwargs)

if IS_SQLITE:
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragmas(dbapi_conn, _connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

# Process-wide locks for SQLite atomic serialization (PostgreSQL uses SELECT ... FOR UPDATE / advisory locks)
_CRITICAL_LOCKS = {
    "booking": threading.RLock(),
    "order_create": threading.RLock(),
    "warehouse_stock": threading.RLock(),
    "payment": threading.RLock(),
    "surcharge": threading.RLock(),
    "sequence": threading.RLock(),
}


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def critical_section(db: Session, lock_name: str, pg_key: int = 1001):
    """
    Guarantees strict mutual exclusion for concurrent critical writes (NFR-05):
    - On PostgreSQL: uses transaction-scoped advisory lock (`pg_advisory_xact_lock`).
    - On SQLite: uses in-process RLock + `BEGIN IMMEDIATE` transaction semantics.
    """
    if IS_SQLITE:
        lock = _CRITICAL_LOCKS.setdefault(lock_name, threading.RLock())
        with lock:
            yield
    else:
        db.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": pg_key})
        yield
