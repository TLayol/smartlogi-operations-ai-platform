"""Observability persistence helpers for traces, feedback, pending actions, and cluster labels."""
from __future__ import annotations

import json
import uuid
from datetime import timedelta, timezone
from typing import Any

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.config import INDEX_VERSION, MODEL_VERSIONS, PIPELINE_VERSION, PROMPT_VERSIONS
from app.gateway.guardrails import redact_for_trace, sanitize_dict_for_trace
from app.observability.models import (
    AIClusterLabel,
    AIFeedbackRecord,
    AIIdempotencyRecord,
    AIIdpRevision,
    AIOkaImpactDecision,
    AIPadAlertDismissal,
    AIPendingAction,
    AITraceRecord,
    utcnow,
)


def estimate_cost_usd(est_tokens: int, used_live_llm: bool) -> float:
    if not used_live_llm or est_tokens <= 0:
        return 0.0
    # Blended reference cost ($0.30 / 1M tokens for lightweight flash tier)
    return round((est_tokens / 1_000_000.0) * 0.30, 6)


def record_trace(
    db: Session,
    *,
    trace_id: str,
    use_case: str,
    user: dict[str, Any] | None,
    input_reference: str,
    status: str,
    latency_ms: float,
    est_tokens: int = 0,
    used_live_llm: bool = False,
    model_version: str | None = None,
    tools_invoked: list[str] | None = None,
    summary_text: str = "",
    error_code: str | None = None,
) -> AITraceRecord:
    """Persist one AI-NFR-01 trace entry without raw secrets or full sensitive PII."""
    group_key = use_case.split("-")[0].upper() if "-" in use_case else use_case.upper()
    prompt_ver = PROMPT_VERSIONS.get(group_key, "v2.0")
    resolved_model = model_version or MODEL_VERSIONS.get(group_key.lower(), "rule-hybrid-v2.0")
    roles_csv = ",".join(sorted(str(r) for r in (user or {}).get("roles", []))) or "UNKNOWN"

    row = AITraceRecord(
        trace_id=trace_id,
        use_case=use_case.upper(),
        user_id=(user or {}).get("id"),
        username=str((user or {}).get("username") or "system"),
        roles_csv=roles_csv,
        pipeline_version=PIPELINE_VERSION,
        prompt_version=prompt_ver,
        model_version=resolved_model,
        index_version=INDEX_VERSION,
        input_reference=redact_for_trace(input_reference)[:120],
        status=status.upper(),
        latency_ms=round(float(latency_ms), 2),
        est_tokens=max(0, int(est_tokens)),
        est_cost_usd=estimate_cost_usd(est_tokens, used_live_llm),
        tools_invoked_json=json.dumps(tools_invoked or [], ensure_ascii=False),
        summary_redacted=redact_for_trace(summary_text)[:1200],
        error_code=error_code,
    )
    db.add(row)
    db.commit()
    return row


def record_feedback(
    db: Session,
    *,
    trace_id: str,
    use_case: str,
    result_version: str,
    user: dict[str, Any],
    decision: str,
    corrected_payload: dict[str, Any] | None = None,
    reason: str | None = None,
) -> AIFeedbackRecord:
    row = AIFeedbackRecord(
        trace_id=trace_id.strip(),
        use_case=use_case.strip().upper(),
        result_version=result_version.strip(),
        user_id=int(user["id"]),
        roles_csv=",".join(sorted(user.get("roles", []))),
        decision=decision.strip().upper(),
        corrected_payload_json=json.dumps(sanitize_dict_for_trace(corrected_payload), ensure_ascii=False)
        if corrected_payload is not None
        else None,
        reason_redacted=redact_for_trace(reason)[:500] if reason else None,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def create_pending_action(
    db: Session,
    *,
    trace_id: str,
    workflow_code: str,
    entity_type: str,
    entity_code: str,
    action_type: str,
    preview_before: dict[str, Any],
    preview_after: dict[str, Any],
    approver_roles: list[str],
    user: dict[str, Any],
    ttl_hours: int = 24,
) -> dict[str, Any]:
    action_id = f"ACT-{uuid.uuid4().hex[:10].upper()}"
    exp = utcnow() + timedelta(hours=ttl_hours)
    row = AIPendingAction(
        action_id=action_id,
        trace_id=trace_id,
        workflow_code=workflow_code.upper(),
        entity_type=entity_type,
        entity_code=entity_code,
        action_type=action_type,
        preview_before_json=json.dumps(sanitize_dict_for_trace(preview_before), ensure_ascii=False),
        preview_after_json=json.dumps(sanitize_dict_for_trace(preview_after), ensure_ascii=False),
        approver_roles_csv=",".join(sorted({r.upper() for r in approver_roles})),
        status="PENDING",
        expires_at=exp,
        created_by_user_id=int(user["id"]),
        created_by_username=str(user["username"]),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return serialize_pending_action(row)


def serialize_pending_action(row: AIPendingAction) -> dict[str, Any]:
    exp = row.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    now = utcnow()
    eff_status = "EXPIRED" if (row.status == "PENDING" and exp <= now) else row.status
    return {
        "action_id": row.action_id,
        "trace_id": row.trace_id,
        "workflow_code": row.workflow_code,
        "entity_type": row.entity_type,
        "entity_code": row.entity_code,
        "action_type": row.action_type,
        "preview_before": json.loads(row.preview_before_json),
        "preview_after": json.loads(row.preview_after_json),
        "approver_roles": [r for r in row.approver_roles_csv.split(",") if r],
        "status": eff_status,
        "expires_at": exp.isoformat(),
        "created_by": row.created_by_username,
        "decided_by": row.decided_by_username,
        "decision_reason": row.decision_reason,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "decided_at": row.decided_at.isoformat() if row.decided_at else None,
    }


def list_pending_actions(
    db: Session,
    *,
    status: str | None = None,
    limit: int = 50,
    viewer_user_id: int | None = None,
    viewer_roles: list[str] | set[str] | None = None,
) -> list[dict[str, Any]]:
    now = utcnow()
    stmt = select(AIPendingAction)
    if status:
        want = status.strip().upper()
        if want == "PENDING":
            stmt = stmt.where(and_(AIPendingAction.status == "PENDING", AIPendingAction.expires_at > now))
        elif want == "EXPIRED":
            stmt = stmt.where(
                or_(
                    AIPendingAction.status == "EXPIRED",
                    and_(AIPendingAction.status == "PENDING", AIPendingAction.expires_at <= now),
                )
            )
        else:
            stmt = stmt.where(AIPendingAction.status == want)
    stmt = stmt.order_by(AIPendingAction.id.desc())
    # When role-filtering is active, fetch a broader window before filtering so limit is respected accurately
    if viewer_roles is None or "MGR" in {str(r).upper() for r in viewer_roles}:
        stmt = stmt.limit(max(1, int(limit)))
    rows = db.execute(stmt).scalars().all()
    if viewer_roles is not None:
        role_set = {str(r).upper() for r in viewer_roles}
        if "MGR" not in role_set:
            rows = [
                r for r in rows
                if (viewer_user_id is not None and int(r.created_by_user_id) == int(viewer_user_id))
                or bool(role_set & {x.strip().upper() for x in r.approver_roles_csv.split(",") if x.strip()})
            ][: max(1, int(limit))]
    items = [serialize_pending_action(r) for r in rows]
    if status:
        want = status.strip().upper()
        items = [it for it in items if it["status"] == want]
    return items


def decide_pending_action(
    db: Session,
    *,
    action_id: str,
    decision: str,
    user: dict[str, Any],
    reason: str | None = None,
) -> dict[str, Any]:
    row = db.execute(select(AIPendingAction).where(AIPendingAction.action_id == action_id)).scalar_one_or_none()
    if not row:
        raise LookupError(f"Không tìm thấy pending_action '{action_id}'.")
    exp = row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=timezone.utc)
    if row.status != "PENDING":
        raise ValueError(f"pending_action '{action_id}' đang ở trạng thái {row.status}, không thể quyết định lại.")
    if exp <= utcnow():
        row.status = "EXPIRED"
        db.commit()
        raise ValueError(f"pending_action '{action_id}' đã hết hạn xác nhận.")
    if int(row.created_by_user_id) == int(user["id"]):
        raise PermissionError("Nguyên tắc Maker-Checker: Người tạo đề xuất không được tự phê duyệt/từ chối pending_action của chính mình.")
    user_roles = {str(r).upper() for r in user.get("roles", [])}
    allowed = {r for r in row.approver_roles_csv.split(",") if r}
    if not (user_roles & allowed):
        raise PermissionError(f"Vai trò {sorted(user_roles)} không thuộc nhóm phê duyệt {sorted(allowed)}.")
    dec = decision.strip().upper()
    if dec not in {"CONFIRMED", "REJECTED"}:
        raise ValueError("Quyết định phải là CONFIRMED hoặc REJECTED.")
    row.status = dec
    row.decided_by_user_id = int(user["id"])
    row.decided_by_username = str(user["username"])
    row.decision_reason = redact_for_trace(reason)[:400] if reason else None
    row.decided_at = utcnow()
    db.commit()
    db.refresh(row)
    return serialize_pending_action(row)


def trace_exists(db: Session, trace_id: str) -> bool:
    row = db.execute(select(AITraceRecord.id).where(AITraceRecord.trace_id == trace_id.strip())).scalar_one_or_none()
    return row is not None


def check_idempotency_db(db: Session, *, scope_key: str, payload_hash: str) -> tuple[str, dict[str, Any] | None]:
    row = db.execute(select(AIIdempotencyRecord).where(AIIdempotencyRecord.scope_key == scope_key)).scalar_one_or_none()
    if row is None:
        return "MISS", None
    if row.payload_hash != payload_hash:
        return "CONFLICT", None
    return "HIT", json.loads(row.response_json)


def save_idempotency_db(db: Session, *, scope_key: str, payload_hash: str, response: dict[str, Any]) -> None:
    row = db.execute(select(AIIdempotencyRecord).where(AIIdempotencyRecord.scope_key == scope_key)).scalar_one_or_none()
    encoded = json.dumps(response, ensure_ascii=False, default=str)
    if row is None:
        db.add(AIIdempotencyRecord(scope_key=scope_key, payload_hash=payload_hash, response_json=encoded))
    else:
        row.payload_hash = payload_hash
        row.response_json = encoded
    db.commit()


def upsert_cluster_label(db: Session, *, cluster_key: str, label_vi: str, confirmed_by: str, notes: str | None = None) -> dict[str, Any]:
    row = db.get(AIClusterLabel, cluster_key)
    if row is None:
        row = AIClusterLabel(cluster_key=cluster_key, label_vi=label_vi, confirmed_by=confirmed_by, notes=notes)
        db.add(row)
    else:
        row.label_vi = label_vi
        row.confirmed_by = confirmed_by
        row.notes = notes
    db.commit()
    db.refresh(row)
    return {
        "cluster_key": row.cluster_key,
        "label_vi": row.label_vi,
        "confirmed_by": row.confirmed_by,
        "notes": row.notes,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


def list_cluster_labels(db: Session) -> dict[str, dict[str, Any]]:
    rows = db.execute(select(AIClusterLabel)).scalars().all()
    return {
        r.cluster_key: {
            "cluster_key": r.cluster_key,
            "label_vi": r.label_vi,
            "confirmed_by": r.confirmed_by,
            "notes": r.notes,
        }
        for r in rows
    }


def upsert_oka_impact_decision(
    db: Session,
    *,
    doc_code: str,
    version_a: str,
    version_b: str,
    item_id: str,
    decision: str,
    decided_by: str,
    reason: str | None = None,
) -> dict[str, Any]:
    dec = decision.strip().upper()
    if dec not in {"ACCEPTED", "REJECTED"}:
        raise ValueError("decision phải là ACCEPTED hoặc REJECTED.")
    row = db.execute(
        select(AIOkaImpactDecision).where(
            AIOkaImpactDecision.doc_code == doc_code.upper(),
            AIOkaImpactDecision.version_a == str(version_a),
            AIOkaImpactDecision.version_b == str(version_b),
            AIOkaImpactDecision.item_id == item_id.strip(),
        )
    ).scalar_one_or_none()
    if row is None:
        row = AIOkaImpactDecision(
            doc_code=doc_code.upper(),
            version_a=str(version_a),
            version_b=str(version_b),
            item_id=item_id.strip(),
            decision=dec,
            decided_by=decided_by,
            reason=redact_for_trace(reason)[:400] if reason else None,
        )
        db.add(row)
    else:
        row.decision = dec
        row.decided_by = decided_by
        row.reason = redact_for_trace(reason)[:400] if reason else None
    db.commit()
    db.refresh(row)
    return {
        "id": row.id,
        "doc_code": row.doc_code,
        "version_a": row.version_a,
        "version_b": row.version_b,
        "item_id": row.item_id,
        "decision": row.decision,
        "decided_by": row.decided_by,
        "reason": row.reason,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


def list_oka_impact_decisions(
    db: Session, *, doc_code: str, version_a: str, version_b: str
) -> dict[str, dict[str, Any]]:
    rows = (
        db.execute(
            select(AIOkaImpactDecision).where(
                AIOkaImpactDecision.doc_code == doc_code.upper(),
                AIOkaImpactDecision.version_a == str(version_a),
                AIOkaImpactDecision.version_b == str(version_b),
            )
        )
        .scalars()
        .all()
    )
    return {
        r.item_id: {
            "decision": r.decision,
            "decided_by": r.decided_by,
            "reason": r.reason,
            "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        }
        for r in rows
    }


def save_idp_revision(
    db: Session,
    *,
    trace_id: str,
    filename: str,
    doc_type: str,
    original_fields: dict[str, Any],
    corrected_fields: dict[str, Any],
    edited_by: str,
    notes: str | None = None,
) -> dict[str, Any]:
    row = AIIdpRevision(
        trace_id=trace_id.strip(),
        filename=filename.strip()[:255],
        doc_type=doc_type.strip().upper(),
        original_fields_json=json.dumps(sanitize_dict_for_trace(original_fields), ensure_ascii=False, default=str),
        corrected_fields_json=json.dumps(sanitize_dict_for_trace(corrected_fields), ensure_ascii=False, default=str),
        edited_by=edited_by,
        notes=redact_for_trace(notes)[:400] if notes else None,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "revision_id": row.id,
        "trace_id": row.trace_id,
        "filename": row.filename,
        "doc_type": row.doc_type,
        "original_fields": json.loads(row.original_fields_json),
        "corrected_fields": json.loads(row.corrected_fields_json),
        "edited_by": row.edited_by,
        "notes": row.notes,
        "ai_original_immutable": True,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def list_idp_revisions(db: Session, *, trace_id: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
    stmt = select(AIIdpRevision)
    if trace_id:
        stmt = stmt.where(AIIdpRevision.trace_id == trace_id.strip())
    rows = db.execute(stmt.order_by(AIIdpRevision.id.desc()).limit(max(1, min(100, int(limit))))).scalars().all()
    return [
        {
            "revision_id": r.id,
            "trace_id": r.trace_id,
            "filename": r.filename,
            "doc_type": r.doc_type,
            "original_fields": json.loads(r.original_fields_json),
            "corrected_fields": json.loads(r.corrected_fields_json),
            "edited_by": r.edited_by,
            "notes": r.notes,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


def upsert_pad_alert_dismissal(
    db: Session,
    *,
    alert_id: str,
    status: str = "DISMISSED",
    reason: str,
    dismissed_by: str,
) -> dict[str, Any]:
    st = status.strip().upper()
    if st not in {"REVIEWED", "DISMISSED"}:
        raise ValueError("status phải là REVIEWED hoặc DISMISSED.")
    clean_id = alert_id.strip()[:100]
    row = db.get(AIPadAlertDismissal, clean_id)
    clean_reason = redact_for_trace(reason).strip()[:400]
    if len(clean_reason) < 3:
        raise ValueError("Lý do đóng/bỏ qua cảnh báo phải có ít nhất 3 ký tự.")
    if row is None:
        row = AIPadAlertDismissal(
            alert_id=clean_id,
            status=st,
            reason=clean_reason,
            dismissed_by=dismissed_by,
        )
        db.add(row)
    else:
        row.status = st
        row.reason = clean_reason
        row.dismissed_by = dismissed_by
    db.commit()
    db.refresh(row)
    return {
        "alert_id": row.alert_id,
        "status": row.status,
        "reason": row.reason,
        "dismissed_by": row.dismissed_by,
        "updated_at": row.updated_at.isoformat() if row.updated_at else None,
    }


def list_pad_alert_dismissals(db: Session) -> dict[str, dict[str, Any]]:
    rows = db.execute(select(AIPadAlertDismissal)).scalars().all()
    return {
        r.alert_id: {
            "status": r.status,
            "reason": r.reason,
            "dismissed_by": r.dismissed_by,
            "updated_at": r.updated_at.isoformat() if r.updated_at else None,
        }
        for r in rows
    }


def count_failed_traces(db: Session) -> int:
    rows = db.execute(
        select(AITraceRecord.id).where(AITraceRecord.status.in_(("ERROR", "FAILED")))
    ).scalars().all()
    return len(rows)
