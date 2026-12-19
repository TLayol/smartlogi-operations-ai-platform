from __future__ import annotations

import json
import uuid
from contextvars import ContextVar
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.models import AuditLog, User

correlation_id_ctx: ContextVar[str] = ContextVar("correlation_id", default="")

SENSITIVE_KEYS = {
    "password", "password_hash", "new_password", "old_password", "token",
    "tracking_token", "tracking_token_hash", "secret", "authorization",
}


def get_correlation_id() -> str:
    cid = correlation_id_ctx.get()
    if not cid:
        cid = uuid.uuid4().hex[:16]
        correlation_id_ctx.set(cid)
    return cid


def _redact(obj: Any) -> Any:
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if any(sk in str(k).lower() for sk in SENSITIVE_KEYS):
                out[k] = "[REDACTED]"
            else:
                out[k] = _redact(v)
        return out
    if isinstance(obj, list):
        return [_redact(i) for i in obj]
    return obj


def log_audit(
    db: Session,
    *,
    actor: Optional[User],
    entity_type: str,
    entity_id: str | int,
    action: str,
    before: Optional[dict[str, Any]] = None,
    after: Optional[dict[str, Any]] = None,
    reason: Optional[str] = None,
    actor_type: str = "HUMAN",
) -> AuditLog:
    entry = AuditLog(
        correlation_id=get_correlation_id(),
        actor_user_id=actor.id if actor else None,
        actor_username=actor.username if actor else "GUEST_OR_SYSTEM",
        actor_type=actor_type,
        entity_type=entity_type,
        entity_id=str(entity_id),
        action=action,
        before_json=json.dumps(_redact(before), ensure_ascii=False, default=str) if before is not None else None,
        after_json=json.dumps(_redact(after), ensure_ascii=False, default=str) if after is not None else None,
        reason=reason,
    )
    db.add(entry)
    return entry
