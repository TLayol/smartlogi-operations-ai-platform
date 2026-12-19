from __future__ import annotations

import json
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import IdempotencyRecord


def get_idempotent_response(db: Session, scope: str, idem_key: Optional[str]) -> Optional[tuple[int, Any]]:
    if not idem_key:
        return None
    rec = db.execute(
        select(IdempotencyRecord).where(
            IdempotencyRecord.scope == scope,
            IdempotencyRecord.idem_key == idem_key.strip()[:128],
        )
    ).scalar_one_or_none()
    if not rec:
        return None
    return rec.status_code, json.loads(rec.response_json)


def save_idempotent_response(
    db: Session, scope: str, idem_key: Optional[str], status_code: int, payload: Any
) -> None:
    if not idem_key:
        return
    clean_key = idem_key.strip()[:128]
    existing = db.execute(
        select(IdempotencyRecord).where(
            IdempotencyRecord.scope == scope,
            IdempotencyRecord.idem_key == clean_key,
        )
    ).scalar_one_or_none()
    if existing:
        return
    db.add(
        IdempotencyRecord(
            scope=scope,
            idem_key=clean_key,
            status_code=status_code,
            response_json=json.dumps(payload, ensure_ascii=False, default=str),
        )
    )
