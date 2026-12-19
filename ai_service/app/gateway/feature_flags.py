"""Feature Flags / Kill Switches & Independent Version Pinning (AI-NFR-07)."""
from __future__ import annotations

from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import DEFAULT_FEATURE_FLAGS
from app.observability.models import AIFeatureFlag

GROUP_TO_FLAG = {
    "SRI": "ENABLE_SRI",
    "OKA": "ENABLE_OKA",
    "IDP": "ENABLE_IDP",
    "PAD": "ENABLE_PAD",
    "WAA": "ENABLE_WAA",
    "MAA": "ENABLE_MAA",
}


def ensure_default_flags(db: Session) -> dict[str, dict[str, Any]]:
    existing = {r.flag_key: r for r in db.execute(select(AIFeatureFlag)).scalars().all()}
    changed = False
    for key, default_val in DEFAULT_FEATURE_FLAGS.items():
        if key not in existing:
            row = AIFeatureFlag(
                flag_key=key,
                enabled=default_val,
                pinned_version="v2.0",
                updated_by="system",
                reason="Khởi tạo mặc định Stage 2",
            )
            db.add(row)
            existing[key] = row
            changed = True
    if changed:
        db.commit()
    return {
        k: {
            "flag_key": r.flag_key,
            "enabled": bool(r.enabled),
            "pinned_version": r.pinned_version,
            "updated_by": r.updated_by,
            "reason": r.reason,
            "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        }
        for k, r in sorted(existing.items())
    }


def is_group_enabled(db: Session, group: str) -> bool:
    flag_key = GROUP_TO_FLAG.get(group.upper())
    if not flag_key:
        return True
    flags = ensure_default_flags(db)
    return bool(flags.get(flag_key, {}).get("enabled", True))


def require_feature_enabled(db: Session, group: str) -> None:
    """Enforce kill switch without disrupting core Stage 1 manual Web workflows (AI-NFR-07)."""
    if not is_group_enabled(db, group):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error_code": f"FEATURE_DISABLED_{group.upper()}",
                "message": (
                    f"Tính năng AI nhóm {group.upper()} đang tạm tắt bởi cấu hình Kill Switch (AI-NFR-07). "
                    "Hệ thống Web và quy trình thủ công vẫn hoạt động bình thường."
                ),
            },
        )


def set_feature_flag(
    db: Session,
    *,
    flag_key: str,
    enabled: bool | None = None,
    pinned_version: str | None = None,
    updated_by: str,
    reason: str = "",
) -> dict[str, Any]:
    key = flag_key.strip().upper()
    if key not in DEFAULT_FEATURE_FLAGS:
        raise ValueError(f"Flag '{flag_key}' không hợp lệ. Chỉ chấp nhận {sorted(DEFAULT_FEATURE_FLAGS)}.")
    ensure_default_flags(db)
    row = db.get(AIFeatureFlag, key)
    assert row is not None
    if enabled is not None:
        row.enabled = bool(enabled)
    if pinned_version is not None:
        row.pinned_version = pinned_version.strip()[:64] or row.pinned_version
    row.updated_by = updated_by
    row.reason = reason.strip()[:500] or row.reason
    db.commit()
    db.refresh(row)
    return {
        "flag_key": row.flag_key,
        "enabled": bool(row.enabled),
        "pinned_version": row.pinned_version,
        "updated_by": row.updated_by,
        "reason": row.reason,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }
