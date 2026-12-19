"""ORM Models for Stage 2 AI Operations (`ai_ops.db`) per `00_Overall_Proposal.pdf` & `01_AI_Requirements.pdf`."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.observability.db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AITraceRecord(Base):
    """AI-NFR-01: Audit-safe inference trace with versions, latency, cost, without secrets/raw PII."""

    __tablename__ = "ai_traces"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    trace_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    use_case: Mapped[str] = mapped_column(String(40), nullable=False, index=True)  # SRI-01..MAA-05
    user_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, index=True)
    username: Mapped[str] = mapped_column(String(80), nullable=False)
    roles_csv: Mapped[str] = mapped_column(String(80), nullable=False)
    pipeline_version: Mapped[str] = mapped_column(String(40), nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(40), nullable=False)
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    index_version: Mapped[str] = mapped_column(String(64), nullable=False)
    input_reference: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # OK, BLOCKED, FALLBACK, ERROR
    latency_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    est_tokens: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    est_cost_usd: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    tools_invoked_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    summary_redacted: Mapped[str] = mapped_column(Text, nullable=False, default="")
    error_code: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class AIFeedbackRecord(Base):
    """AI-NFR-04: Closed-loop Accept / Edit / Reject & rating linked to result version."""

    __tablename__ = "ai_feedback_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    trace_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    use_case: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    result_version: Mapped[str] = mapped_column(String(64), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    roles_csv: Mapped[str] = mapped_column(String(80), nullable=False)
    decision: Mapped[str] = mapped_column(String(24), nullable=False, index=True)  # ACCEPT, EDIT, REJECT, THUMBS_UP, THUMBS_DOWN
    corrected_payload_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reason_redacted: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class AIPendingAction(Base):
    """01_AI_Requirements.pdf Agent Contract: Human-approval gated `pending_action` with before/after preview & expiry."""

    __tablename__ = "ai_pending_actions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    action_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    trace_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    workflow_code: Mapped[str] = mapped_column(String(32), nullable=False)  # WAA-01..WAA-05
    entity_type: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_code: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    action_type: Mapped[str] = mapped_column(String(64), nullable=False)
    preview_before_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    preview_after_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    approver_roles_csv: Mapped[str] = mapped_column(String(80), nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="PENDING", index=True)  # PENDING, CONFIRMED, REJECTED, EXPIRED
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_by_user_id: Mapped[int] = mapped_column(Integer, nullable=False)
    created_by_username: Mapped[str] = mapped_column(String(80), nullable=False)
    decided_by_user_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    decided_by_username: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    decision_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class AIFeatureFlag(Base):
    """AI-NFR-07: Per-feature Kill Switch & independent prompt/model/index version rollback."""

    __tablename__ = "ai_feature_flags"

    flag_key: Mapped[str] = mapped_column(String(40), primary_key=True)  # ENABLE_SRI, ENABLE_OKA, ...
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    pinned_version: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    updated_by: Mapped[str] = mapped_column(String(80), nullable=False, default="system")
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class AIClusterLabel(Base):
    """MAA-04: Process Owner confirmed topic labels for incident/complaint root-cause clusters."""

    __tablename__ = "ai_cluster_labels"

    cluster_key: Mapped[str] = mapped_column(String(64), primary_key=True)
    label_vi: Mapped[str] = mapped_column(String(160), nullable=False)
    confirmed_by: Mapped[str] = mapped_column(String(80), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class AIIdempotencyRecord(Base):
    """User- and workflow-scoped persistent Idempotency cache preventing duplicate WAA actions."""

    __tablename__ = "ai_idempotency_keys"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scope_key: Mapped[str] = mapped_column(String(180), unique=True, nullable=False, index=True)
    payload_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    response_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AIOkaImpactDecision(Base):
    """OKA-03: Persisted human accept/reject decision per version diff impact item."""

    __tablename__ = "ai_oka_impact_decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    doc_code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    version_a: Mapped[str] = mapped_column(String(24), nullable=False)
    version_b: Mapped[str] = mapped_column(String(24), nullable=False)
    item_id: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    decision: Mapped[str] = mapped_column(String(24), nullable=False)  # ACCEPTED | REJECTED
    decided_by: Mapped[str] = mapped_column(String(80), nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class AIIdpRevision(Base):
    """IDP-01: Human-edited document fields persisted separately from original immutable AI output."""

    __tablename__ = "ai_idp_revisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    trace_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    doc_type: Mapped[str] = mapped_column(String(64), nullable=False)
    original_fields_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    corrected_fields_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    edited_by: Mapped[str] = mapped_column(String(80), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AIPadAlertDismissal(Base):
    """PAD-05: Review / dismissal record with mandatory audit reason per alert."""

    __tablename__ = "ai_pad_alert_dismissals"

    alert_id: Mapped[str] = mapped_column(String(100), primary_key=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="DISMISSED")  # REVIEWED | DISMISSED
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    dismissed_by: Mapped[str] = mapped_column(String(80), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
