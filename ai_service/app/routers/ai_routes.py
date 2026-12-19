"""API Endpoints (/ai/v1/*) for Stage 2 AI Service: SRI, OKA, IDP, PAD, WAA, MAA, HITL & Kill Switches."""
from __future__ import annotations

import json
import re
import time
import uuid
from datetime import timezone
from typing import Any

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import AI_SERVICE_VERSION, INDEX_VERSION, MODELS_DIR, PIPELINE_VERSION, RAG_INDEX_DIR
from app.gateway.auth import AuthenticatedPrincipal, get_current_principal, require_ai_roles
from app.gateway.budget import check_user_budget
from app.gateway.feature_flags import ensure_default_flags, require_feature_enabled, set_feature_flag
from app.gateway.guardrails import gate0_inspect_input, gate1_authorize_tool, redact_for_trace, sanitize_dict_for_trace
from app.knowledge.offline_build_rag import build_rag_index
from app.knowledge.oka_service import get_oka_service, reset_oka_service
from app.knowledge.rag_service import reset_rag_service
from app.nlp_ml.idp_service import get_idp_service
from app.nlp_ml.pad_service import get_pad_service
from app.nlp_ml.sri_service import extract_customer_name_candidate, get_sri_service, sri02_match_duplicate_requests
from app.observability.db import get_ai_db
from app.observability.models import AIPendingAction, utcnow
from app.observability.service import (
    decide_pending_action,
    list_idp_revisions,
    list_oka_impact_decisions,
    list_pending_actions,
    record_feedback,
    record_trace,
    save_idp_revision,
    serialize_pending_action,
    trace_exists,
    upsert_oka_impact_decision,
    upsert_pad_alert_dismissal,
)
from app.orchestrator.llm_client import get_llm_pool
from app.orchestrator.maa_analytics import get_maa_service
from app.orchestrator.waa_agents import get_waa_orchestrator
from app.web_client import WebApiError, get_web_client

router = APIRouter(prefix="/ai/v1", tags=["Stage 2 AI Service"])


def _user_dict(p: AuthenticatedPrincipal) -> dict[str, Any]:
    return {"id": p.user_id, "username": p.username, "roles": p.roles}


def _raise_for_web_err(exc: WebApiError) -> None:
    raise HTTPException(
        status_code=exc.status_code if exc.status_code in {401, 403, 404, 503} else 502,
        detail={"error_code": exc.error_code, "message": str(exc)},
    ) from exc


def _sanitize_nested_gate0(value: Any, *, max_length: int = 300) -> Any:
    """Recursively inspect dict keys/values, lists, and strings with Gate 0."""
    if isinstance(value, str):
        if not value:
            return value
        g0 = gate0_inspect_input(value, max_length=max_length)
        if not g0.allowed:
            raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0.blocked_reason})
        return g0.sanitized_text
    if isinstance(value, list):
        return [_sanitize_nested_gate0(v, max_length=max_length) for v in value]
    if isinstance(value, dict):
        cleaned: dict[str, Any] = {}
        for k, v in value.items():
            ks = str(k)
            if ks:
                g0_k = gate0_inspect_input(ks, max_length=80)
                if not g0_k.allowed:
                    raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0_k.blocked_reason})
                ks = g0_k.sanitized_text
            cleaned[ks] = _sanitize_nested_gate0(v, max_length=max_length)
        return cleaned
    return value


# ---------------------------------------------------------------------------
# Health, Readiness & Runtime Status
# ---------------------------------------------------------------------------
@router.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "service": "smartlogi-ai-service",
        "version": AI_SERVICE_VERSION,
        "pipeline_version": PIPELINE_VERSION,
    }


@router.get("/ready")
def readiness() -> dict[str, Any]:
    rag_ok = (RAG_INDEX_DIR / "corpus_manifest.json").exists() and (
        (RAG_INDEX_DIR / "faiss_dense.index").exists() or (RAG_INDEX_DIR / "embeddings.npy").exists()
    )
    ml_files = [
        "sri_service_clf.joblib",
        "idp_doc_classifier.joblib",
        "pad01_delay_classifier.joblib",
        "pad02_demand_forecaster.joblib",
        "pad03_overdue_classifier.joblib",
        "pad04_whs_anomaly.joblib",
    ]
    models_ok = all((MODELS_DIR / f).exists() for f in ml_files)
    return {
        "ready": bool(rag_ok and models_ok),
        "rag_index_ready": rag_ok,
        "ml_artifacts_ready": models_ok,
        "index_version": INDEX_VERSION,
        "gemini_keys_configured": get_llm_pool().key_count(),
    }


@router.get("/status")
def runtime_status(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    flags = ensure_default_flags(db)
    return {
        "user": _user_dict(principal),
        "web_circuit_breaker": get_web_client().cb.snapshot(),
        "feature_flags": flags,
        "gemini_keys_configured": get_llm_pool().key_count(),
    }


# ---------------------------------------------------------------------------
# Request Schemas
# ---------------------------------------------------------------------------
class CopilotBody(BaseModel):
    query: str = Field(..., min_length=1, max_length=4000)
    mode_hint: str | None = None
    entity_type: str | None = None
    entity_id: int | None = None
    client_snapshot: dict[str, Any] | None = None


class SRIProcessBody(BaseModel):
    raw_text: str = Field(..., min_length=1, max_length=4000)
    service_hint: str | None = None
    request_code: str | None = None
    customer_name: str | None = None
    phone: str | None = None
    check_live_duplicates: bool = True


class OKAQABody(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=5, ge=1, le=10)


class OKATemplateBody(BaseModel):
    situation: str = Field(..., min_length=1, max_length=2000)
    top_k: int = Field(default=3, ge=1, le=5)


class OKADiffBody(BaseModel):
    doc_code: str = Field(..., min_length=3, max_length=40)
    version_a: str | None = None
    version_b: str | None = None


class OKAImpactDecisionBody(BaseModel):
    doc_code: str = Field(..., min_length=3, max_length=40)
    version_a: str
    version_b: str
    item_id: str = Field(..., min_length=2, max_length=80)
    decision: str  # ACCEPTED | REJECTED
    reason: str | None = Field(default=None, max_length=400)


class IDPRevisionBody(BaseModel):
    trace_id: str = Field(..., min_length=4, max_length=64)
    filename: str = Field(..., min_length=1, max_length=255)
    doc_type: str = Field(..., min_length=2, max_length=64)
    original_fields: dict[str, Any] = Field(default_factory=dict)
    corrected_fields: dict[str, Any] = Field(default_factory=dict)
    notes: str | None = Field(default=None, max_length=400)


class PADDismissBody(BaseModel):
    status: str = "DISMISSED"
    reason: str = Field(..., min_length=3, max_length=400)


class OKAContextBody(BaseModel):
    entity_type: str
    entity_id: int
    client_snapshot: dict[str, Any] | None = None


class IDPCrosscheckBody(BaseModel):
    extracted_doc: dict[str, Any]
    order_snapshot: dict[str, Any]


class IDPChecklistBody(BaseModel):
    service_type: str
    status: str
    order_code: str
    attached_docs: list[str | dict[str, Any]] = Field(default_factory=list)


class IDPSummarizeBody(BaseModel):
    source_text: str = Field(..., min_length=5, max_length=10000)
    doc_code: str = "DOC-REF"


class PADDelayBody(BaseModel):
    payload: dict[str, Any]


class PADDemandBody(BaseModel):
    items: list[dict[str, Any]] = Field(..., min_length=1)
    horizon_weeks: int = Field(default=1, ge=1, le=8)


class WAAExecuteBody(BaseModel):
    workflow_code: str
    payload: dict[str, Any] = Field(default_factory=dict)


class MAANLQBody(BaseModel):
    query: str = Field(..., min_length=2, max_length=2000)


class MAAPeriodBody(BaseModel):
    current_metrics: dict[str, float]
    previous_metrics: dict[str, float]
    period_a_label: str = "Kỳ trước"
    period_b_label: str = "Kỳ hiện tại"


class MAAClusterLabelBody(BaseModel):
    cluster_key: str
    label_vi: str = Field(..., min_length=2, max_length=160)
    notes: str | None = Field(default=None, max_length=400)


class PendingDecisionBody(BaseModel):
    decision: str  # APPROVE | CONFIRMED | REJECT | REJECTED | EDIT
    reason: str | None = Field(default=None, max_length=400)
    edited_preview_after: dict[str, Any] | None = None


class FeedbackBody(BaseModel):
    trace_id: str
    use_case: str
    result_version: str = PIPELINE_VERSION
    decision: str  # ACCEPT | EDIT | REJECT
    corrected_payload: dict[str, Any] | None = None
    reason: str | None = Field(default=None, max_length=400)


class FlagUpdateBody(BaseModel):
    enabled: bool | None = None
    pinned_version: str | None = None
    reason: str = Field(default="", max_length=300)


# ---------------------------------------------------------------------------
# Unified Copilot & OKA Routes
# ---------------------------------------------------------------------------
@router.post("/copilot")
def copilot_turn(
    body: CopilotBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    if body.mode_hint:
        hint_grp = body.mode_hint.strip().upper()
        if hint_grp in {"SRI", "OKA", "IDP", "PAD", "WAA", "MAA"}:
            require_feature_enabled(db, hint_grp)
    check_user_budget(db, user_id=principal.user_id)
    user = _user_dict(principal)
    t0 = time.perf_counter()
    try:
        orch = get_waa_orchestrator()
        orch.web_client = get_web_client()
        orch.registry.web_client = get_web_client()
        res = orch.run_copilot(
            query=body.query,
            user=user,
            token=principal.token,
            db=db,
            mode_hint=body.mode_hint,
            entity_type=body.entity_type,
            entity_id=body.entity_id,
            client_snapshot=body.client_snapshot,
        )
        record_trace(
            db,
            trace_id=res["trace_id"],
            use_case=res.get("route", "OKA-01"),
            user=user,
            input_reference=body.query[:100],
            status=res["terminal_state"],
            latency_ms=res["latency_ms"],
            est_tokens=int(res.get("est_tokens", 0)),
            used_live_llm=bool(res.get("used_live_llm", False)),
            tools_invoked=[res.get("route", "COPILOT")],
            summary_text=res.get("answer_vi", ""),
        )
        return res
    except PermissionError as exc:
        record_trace(
            db,
            trace_id=f"TRC-COP-{uuid.uuid4().hex[:10].upper()}",
            use_case="COPILOT",
            user=user,
            input_reference=body.query[:100],
            status="DENIED",
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            error_code="FORBIDDEN",
            summary_text=str(exc),
        )
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": str(exc)}) from exc
    except WebApiError as exc:
        _raise_for_web_err(exc)


@router.post("/oka/qa")
def oka_qa(
    body: OKAQABody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "OKA")
    check_user_budget(db, user_id=principal.user_id)
    g0 = gate0_inspect_input(body.query)
    if not g0.allowed:
        raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0.blocked_reason})
    t0 = time.perf_counter()
    trace_id = f"TRC-OKA-{uuid.uuid4().hex[:10].upper()}"
    res = get_oka_service().answer_qa(query=g0.sanitized_text, user_roles=principal.roles, top_k=body.top_k)
    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="OKA-01",
        user=_user_dict(principal),
        input_reference=g0.sanitized_text[:100],
        status="ABSTAINED" if res["abstained"] else "OK",
        latency_ms=lat,
        est_tokens=max(1, len(res["answer_vi"]) // 4),
        tools_invoked=["oka_rag_search"],
        summary_text=res["answer_vi"],
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


@router.post("/oka/templates")
def oka_templates(
    body: OKATemplateBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "OKA")
    check_user_budget(db, user_id=principal.user_id)
    g0 = gate0_inspect_input(body.situation)
    if not g0.allowed:
        raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0.blocked_reason})
    t0 = time.perf_counter()
    trace_id = f"TRC-TPL-{uuid.uuid4().hex[:10].upper()}"
    res = get_oka_service().recommend_templates(situation=g0.sanitized_text, user_roles=principal.roles, top_k=body.top_k)
    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="OKA-02",
        user=_user_dict(principal),
        input_reference=g0.sanitized_text[:100],
        status="OK",
        latency_ms=lat,
        tools_invoked=["oka_rag_search"],
        summary_text=f"Suggested {len(res['recommendations'])} templates",
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


@router.post("/oka/version-diff")
def oka_version_diff(
    body: OKADiffBody,
    principal: AuthenticatedPrincipal = Depends(require_ai_roles("MGR", "ADM")),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "OKA")
    check_user_budget(db, user_id=principal.user_id)
    t0 = time.perf_counter()
    trace_id = f"TRC-VER-{uuid.uuid4().hex[:10].upper()}"
    try:
        res = get_oka_service().compare_versions_and_impact(
            doc_code=body.doc_code, version_a=body.version_a, version_b=body.version_b
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error_code": "VERSION_DIFF_INVALID", "message": str(exc)}) from exc
    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    saved_dec = list_oka_impact_decisions(db, doc_code=res["doc_code"], version_a=res["version_a"], version_b=res["version_b"])
    for it in res.get("impact_draft", {}).get("impact_items", []):
        st_ov = saved_dec.get(it["item_id"])
        it["decision"] = st_ov["decision"] if st_ov else "PENDING"
        it["decided_by"] = st_ov["decided_by"] if st_ov else None
        it["decision_reason"] = st_ov["reason"] if st_ov else None
    record_trace(
        db,
        trace_id=trace_id,
        use_case="OKA-03",
        user=_user_dict(principal),
        input_reference=body.doc_code,
        status="OK",
        latency_ms=lat,
        tools_invoked=["oka_version_diff"],
        summary_text=f"{body.doc_code}: {res['version_a']} -> {res['version_b']}",
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


@router.post("/oka/version-diff/decision")
def oka_version_diff_decision(
    body: OKAImpactDecisionBody,
    principal: AuthenticatedPrincipal = Depends(require_ai_roles("MGR", "ADM")),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "OKA")
    g0_dc = gate0_inspect_input(body.doc_code, max_length=40)
    g0_va = gate0_inspect_input(body.version_a, max_length=24)
    g0_vb = gate0_inspect_input(body.version_b, max_length=24)
    g0_item = gate0_inspect_input(body.item_id, max_length=80)
    g0_dec = gate0_inspect_input(body.decision, max_length=24)
    for g0_chk in (g0_dc, g0_va, g0_vb, g0_item, g0_dec):
        if not g0_chk.allowed:
            raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0_chk.blocked_reason})
    clean_reason = body.reason
    if body.reason:
        g0_r = gate0_inspect_input(body.reason, max_length=400)
        if not g0_r.allowed:
            raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0_r.blocked_reason})
        clean_reason = g0_r.sanitized_text
    try:
        diff_res = get_oka_service().compare_versions_and_impact(
            doc_code=g0_dc.sanitized_text,
            version_a=g0_va.sanitized_text,
            version_b=g0_vb.sanitized_text,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail={"error_code": "DOC_OR_VERSION_NOT_FOUND", "message": str(exc)}) from exc
    item_id_clean = g0_item.sanitized_text.strip()
    valid_items = {str(it.get("item_id", "")).strip() for it in diff_res.get("impact_draft", {}).get("impact_items", [])}
    if item_id_clean not in valid_items:
        raise HTTPException(
            status_code=404,
            detail={"error_code": "IMPACT_ITEM_NOT_FOUND", "message": f"Không tìm thấy mục tác động '{item_id_clean}' trong kết quả diff."},
        )
    try:
        return upsert_oka_impact_decision(
            db,
            doc_code=diff_res["doc_code"],
            version_a=diff_res["version_a"],
            version_b=diff_res["version_b"],
            item_id=item_id_clean,
            decision=g0_dec.sanitized_text,
            decided_by=principal.username,
            reason=clean_reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_DECISION", "message": str(exc)}) from exc


@router.post("/oka/context-advise")
def oka_context_advise(
    body: OKAContextBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "OKA")
    check_user_budget(db, user_id=principal.user_id)
    g1 = gate1_authorize_tool("oka_context_advisor", user_roles=principal.roles)
    if not g1.allowed:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": g1.reason})
    t0 = time.perf_counter()
    trace_id = f"TRC-CTX-{uuid.uuid4().hex[:10].upper()}"
    try:
        oka = get_oka_service()
        oka.web_client = get_web_client()
        res = oka.advise_record_context(
            token=principal.token,
            user_roles=principal.roles,
            entity_type=body.entity_type,
            entity_id=body.entity_id,
            client_snapshot=body.client_snapshot,
        )
    except WebApiError as exc:
        _raise_for_web_err(exc)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_ENTITY", "message": str(exc)}) from exc
    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="OKA-04",
        user=_user_dict(principal),
        input_reference=f"{body.entity_type}:{body.entity_id}",
        status="STALE" if res.get("stale_context_detected") else "OK",
        latency_ms=lat,
        tools_invoked=["oka_context_advisor"],
        summary_text=res.get("live_status", ""),
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


# ---------------------------------------------------------------------------
# SRI-01..05 Routes
# ---------------------------------------------------------------------------
@router.post("/sri/process")
def sri_process(
    body: SRIProcessBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "SRI")
    check_user_budget(db, user_id=principal.user_id)
    g1 = gate1_authorize_tool("sri_normalize_extract", user_roles=principal.roles)
    if not g1.allowed:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": g1.reason})
    g0 = gate0_inspect_input(body.raw_text)
    if not g0.allowed:
        raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0.blocked_reason})

    t0 = time.perf_counter()
    trace_id = f"TRC-SRI-{uuid.uuid4().hex[:10].upper()}"
    sri = get_sri_service()
    clar = sri.generate_clarification_and_handoff(
        g0.sanitized_text,
        existing_fields={"service_type": body.service_hint} if body.service_hint else None,
        request_code=body.request_code,
    )
    fmap = {f["field"]: f["value"] for f in clar["extraction"]["extracted_fields"] if f["valid"]}
    phone_q = body.phone or fmap.get("contact_phone")
    name_q = body.customer_name or extract_customer_name_candidate(g0.sanitized_text)

    dup_out: dict[str, Any] = {"matches": [], "auto_merge": False}
    if body.check_live_duplicates:
        try:
            customers = get_web_client().list_customers(principal.token)
            cands = [{"code": c.get("code"), "name": c.get("name"), "phone": c.get("phone"), "address": c.get("address")} for c in customers]
            dup_out = sri02_match_duplicate_requests(
                query_name=name_q, query_phone=phone_q, service_type=clar["service_type"], candidates=cands
            )
        except WebApiError as exc:
            dup_out = {"matches": [], "auto_merge": False, "warning": str(exc)}

    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="SRI-01..05",
        user=_user_dict(principal),
        input_reference=g0.sanitized_text[:100],
        status="OK",
        latency_ms=lat,
        model_version="v2.0-tfidf-clf",
        tools_invoked=["sri_normalize_extract", "sri_match_duplicates", "sri_classify_and_clarify"],
        summary_text=f"{clar['service_type']} missing={len(clar['missing_fields'])}",
    )
    return {
        "trace_id": trace_id,
        "latency_ms": lat,
        "service_type": clar["service_type"],
        "normalization": clar["extraction"]["normalization"],
        "classification": clar["extraction"]["classification"],
        "extracted_fields": clar["extraction"]["extracted_fields"],
        "validation_conflicts": clar["extraction"]["validation_conflicts"],
        "duplicates": dup_out,
        "missing_fields": clar["missing_fields"],
        "clarification_questions": clar["clarification_questions"],
        "handoff_summary": clar["handoff_summary"],
    }


# ---------------------------------------------------------------------------
# IDP-01..04 Routes
# ---------------------------------------------------------------------------
@router.post("/idp/extract")
async def idp_extract(
    request: Request,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "IDP")
    check_user_budget(db, user_id=principal.user_id)
    g1 = gate1_authorize_tool("idp_extract_verify", user_roles=principal.roles)
    if not g1.allowed:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": g1.reason})

    ct = (request.headers.get("content-type") or "").lower()
    file_bytes: bytes | None = None
    filename = "document.txt"
    ocr_override: str | None = None
    if "multipart/form-data" in ct:
        form = await request.form()
        up = form.get("file")
        if up is not None and hasattr(up, "read"):
            filename = getattr(up, "filename", "upload.bin") or "upload.bin"
            max_upload = 5 * 1024 * 1024
            file_bytes = await up.read(max_upload + 1)
            if len(file_bytes) > max_upload:
                raise HTTPException(
                    status_code=413,
                    detail={"error_code": "FILE_TOO_LARGE", "message": "Tệp chứng từ vượt giới hạn 5MB."},
                )
        if form.get("ocr_text_override"):
            ocr_override = str(form.get("ocr_text_override"))
        if form.get("filename"):
            filename = str(form.get("filename"))
    else:
        try:
            payload = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=400, detail={"error_code": "INVALID_JSON", "message": "Dữ liệu JSON không hợp lệ."}) from exc
        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail={"error_code": "INVALID_JSON", "message": "Payload JSON phải là object (dict)."})
        filename = str(payload.get("filename", "document.txt"))
        ocr_override = payload.get("ocr_text_override") or payload.get("raw_text")

    g0_name = gate0_inspect_input(filename, max_length=255)
    if not g0_name.allowed:
        raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0_name.blocked_reason})
    filename = g0_name.sanitized_text or "document.txt"

    if ocr_override is not None:
        if not isinstance(ocr_override, str):
            raise HTTPException(status_code=400, detail={"error_code": "INVALID_INPUT", "message": "ocr_text_override phải là chuỗi văn bản."})
        if ocr_override.strip():
            g0_ocr = gate0_inspect_input(ocr_override, max_length=15000)
            if not g0_ocr.allowed:
                raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0_ocr.blocked_reason})
            ocr_override = g0_ocr.sanitized_text

    if file_bytes is None and not ocr_override:
        raise HTTPException(status_code=400, detail={"error_code": "MISSING_DOCUMENT", "message": "Cần tải file PDF/ảnh hoặc nhập văn bản chứng từ."})

    t0 = time.perf_counter()
    trace_id = f"TRC-IDP-{uuid.uuid4().hex[:10].upper()}"
    try:
        res = get_idp_service().classify_and_extract(
            filename=filename, file_bytes=file_bytes, ocr_text_override=ocr_override
        )
    except ValueError as exc:
        msg = str(exc)
        if "GATE0_BLOCKED" in msg:
            record_trace(
                db,
                trace_id=trace_id,
                use_case="IDP-01",
                user=_user_dict(principal),
                input_reference=filename,
                status="BLOCKED",
                latency_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                error_code="GATE0_BLOCKED",
                summary_text=msg,
            )
            raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": msg}) from exc
        raise HTTPException(status_code=400, detail={"error_code": "IDP_INVALID_INPUT", "message": msg}) from exc

    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="IDP-01",
        user=_user_dict(principal),
        input_reference=filename,
        status="OK",
        latency_ms=lat,
        model_version="v2.0-doc-clf",
        tools_invoked=["idp_extract_verify"],
        summary_text=f"doc_type={res.get('doc_type')}",
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


@router.post("/idp/revisions")
def idp_save_revision(
    body: IDPRevisionBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "IDP")
    g1 = gate1_authorize_tool("idp_extract_verify", user_roles=principal.roles)
    if not g1.allowed:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": g1.reason})
    g0_tr = gate0_inspect_input(body.trace_id, max_length=80)
    g0_fn = gate0_inspect_input(body.filename, max_length=255)
    g0_dt = gate0_inspect_input(body.doc_type, max_length=64)
    for g0_chk in (g0_tr, g0_fn, g0_dt):
        if not g0_chk.allowed:
            raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0_chk.blocked_reason})
    doc_type_norm = g0_dt.sanitized_text.strip().upper()
    if not re.fullmatch(r"[A-Z0-9_-]{2,40}", doc_type_norm):
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_DOC_TYPE", "message": "doc_type không hợp lệ."})
    clean_notes = body.notes
    if body.notes:
        g0_n = gate0_inspect_input(body.notes, max_length=400)
        if not g0_n.allowed:
            raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0_n.blocked_reason})
        clean_notes = g0_n.sanitized_text
    cleaned_orig = _sanitize_nested_gate0(body.original_fields or {}, max_length=300)
    cleaned_corr = _sanitize_nested_gate0(body.corrected_fields or {}, max_length=300)
    trace_clean = g0_tr.sanitized_text.strip()
    if not trace_exists(db, trace_clean):
        raise HTTPException(
            status_code=404,
            detail={"error_code": "TRACE_NOT_FOUND", "message": f"Không tìm thấy trace_id '{trace_clean}' trong lịch sử IDP."},
        )
    return save_idp_revision(
        db,
        trace_id=trace_clean,
        filename=g0_fn.sanitized_text or "document.txt",
        doc_type=doc_type_norm,
        original_fields=cleaned_orig,
        corrected_fields=cleaned_corr,
        edited_by=principal.username,
        notes=clean_notes,
    )


@router.get("/idp/revisions")
def idp_list_revisions(
    trace_id: str | None = None,
    limit: int = 20,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "IDP")
    g1 = gate1_authorize_tool("idp_extract_verify", user_roles=principal.roles)
    if not g1.allowed:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": g1.reason})
    return {"items": list_idp_revisions(db, trace_id=trace_id, limit=limit)}


@router.post("/idp/crosscheck")
def idp_crosscheck(
    body: IDPCrosscheckBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "IDP")
    check_user_budget(db, user_id=principal.user_id)
    g1 = gate1_authorize_tool("idp_extract_verify", user_roles=principal.roles)
    if not g1.allowed:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": g1.reason})
    t0 = time.perf_counter()
    trace_id = f"TRC-CHK-{uuid.uuid4().hex[:10].upper()}"
    res = get_idp_service().check_completeness_and_consistency(
        extracted_doc=body.extracted_doc, order_snapshot=body.order_snapshot
    )
    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="IDP-02",
        user=_user_dict(principal),
        input_reference=str(body.order_snapshot.get("code", "ORD-CHK")),
        status="OK",
        latency_ms=lat,
        tools_invoked=["idp_extract_verify"],
        summary_text=f"ready={res['ready_to_confirm']}",
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


@router.post("/idp/checklist")
def idp_checklist(
    body: IDPChecklistBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "IDP")
    check_user_budget(db, user_id=principal.user_id)
    g1 = gate1_authorize_tool("idp_checklist", user_roles=principal.roles)
    if not g1.allowed:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": g1.reason})
    t0 = time.perf_counter()
    trace_id = f"TRC-CKL-{uuid.uuid4().hex[:10].upper()}"
    res = get_idp_service().verify_workflow_checklist(
        service_type=body.service_type,
        status=body.status,
        order_code=body.order_code,
        attached_docs=body.attached_docs,
    )
    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="IDP-03",
        user=_user_dict(principal),
        input_reference=body.order_code,
        status="OK",
        latency_ms=lat,
        tools_invoked=["idp_checklist"],
        summary_text=f"sufficient={res['sufficient_for_review']}",
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


@router.post("/idp/summarize")
def idp_summarize(
    body: IDPSummarizeBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "IDP")
    check_user_budget(db, user_id=principal.user_id)
    g1 = gate1_authorize_tool("idp_summarize", user_roles=principal.roles)
    if not g1.allowed:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": g1.reason})
    g0 = gate0_inspect_input(body.source_text)
    if not g0.allowed:
        raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0.blocked_reason})
    t0 = time.perf_counter()
    trace_id = f"TRC-SUM-{uuid.uuid4().hex[:10].upper()}"
    res = get_idp_service().summarize_document_or_incident(source_text=g0.sanitized_text, doc_code=body.doc_code)
    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="IDP-04",
        user=_user_dict(principal),
        input_reference=body.doc_code,
        status="OK",
        latency_ms=lat,
        tools_invoked=["idp_summarize"],
        summary_text=res["summary_text"],
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


# ---------------------------------------------------------------------------
# PAD-01..05 Predictive & Anomaly Routes
# ---------------------------------------------------------------------------
def _run_pad_endpoint(
    *,
    db: Session,
    principal: AuthenticatedPrincipal,
    use_case: str,
    tool_name: str,
    fn: Any,
    input_ref: str,
    model_ver: str,
) -> dict[str, Any]:
    require_feature_enabled(db, "PAD")
    check_user_budget(db, user_id=principal.user_id)
    t0 = time.perf_counter()
    trace_id = f"TRC-PAD-{uuid.uuid4().hex[:10].upper()}"
    try:
        res = fn()
    except PermissionError as exc:
        record_trace(
            db,
            trace_id=trace_id,
            use_case=use_case,
            user=_user_dict(principal),
            input_reference=input_ref,
            status="DENIED",
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            error_code="FORBIDDEN",
            summary_text=str(exc),
        )
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": str(exc)}) from exc
    except (ValueError, TypeError) as exc:
        raise HTTPException(status_code=422, detail={"error_code": "INVALID_INPUT", "message": str(exc)}) from exc
    except WebApiError as exc:
        _raise_for_web_err(exc)

    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case=use_case,
        user=_user_dict(principal),
        input_reference=input_ref,
        status="OK",
        latency_ms=lat,
        model_version=model_ver,
        tools_invoked=[tool_name],
        summary_text=json.dumps({k: v for k, v in res.items() if k in {"model_id", "risk_band", "is_anomaly", "alerts_count"}}, ensure_ascii=False),
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


@router.post("/pad/delay-risk")
def pad_delay_risk(
    body: PADDelayBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    return _run_pad_endpoint(
        db=db,
        principal=principal,
        use_case="PAD-01",
        tool_name="pad_delay_risk",
        fn=lambda: get_pad_service().predict_delay_risk(body.payload, user_roles=principal.roles),
        input_ref=str(body.payload.get("vehicle_type", "TRANSPORT")),
        model_ver="v2.0-time-split",
    )


@router.post("/pad/fleet-demand")
def pad_fleet_demand(
    body: PADDemandBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    return _run_pad_endpoint(
        db=db,
        principal=principal,
        use_case="PAD-02",
        tool_name="pad_fleet_demand",
        fn=lambda: get_pad_service().forecast_fleet_demand(
            body.items, user_roles=principal.roles, horizon_weeks=body.horizon_weeks
        ),
        input_ref=f"horizon={body.horizon_weeks}",
        model_ver="v2.0-time-split",
    )


@router.post("/pad/overdue-risk")
def pad_overdue_risk(
    body: PADDelayBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    return _run_pad_endpoint(
        db=db,
        principal=principal,
        use_case="PAD-03",
        tool_name="pad_overdue_risk",
        fn=lambda: get_pad_service().predict_overdue_risk(body.payload, user_roles=principal.roles),
        input_ref=str(body.payload.get("service_type", "RECEIVABLE")),
        model_ver="v2.0-time-split",
    )


@router.post("/pad/warehouse-anomaly")
def pad_warehouse_anomaly(
    body: PADDelayBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    return _run_pad_endpoint(
        db=db,
        principal=principal,
        use_case="PAD-04",
        tool_name="pad_warehouse_anomaly",
        fn=lambda: get_pad_service().detect_warehouse_anomaly(body.payload, user_roles=principal.roles),
        input_ref="WHS-05",
        model_ver="v2.0-dual-guard",
    )


@router.post("/pad/composite-scan")
def pad_composite_scan(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    pad = get_pad_service()
    pad.web_client = get_web_client()
    return _run_pad_endpoint(
        db=db,
        principal=principal,
        use_case="PAD-05",
        tool_name="pad_composite_anomaly",
        fn=lambda: pad.scan_composite_operational_anomalies(token=principal.token, user_roles=principal.roles, db=db),
        input_ref="COMPOSITE-SCAN",
        model_ver="v2.0-composite",
    )


@router.post("/pad/alerts/{alert_id}/dismiss")
def pad_dismiss_alert(
    alert_id: str,
    body: PADDismissBody,
    principal: AuthenticatedPrincipal = Depends(require_ai_roles("MGR")),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "PAD")
    g0_id = gate0_inspect_input(alert_id, max_length=100)
    g0_rs = gate0_inspect_input(body.reason, max_length=400)
    if not g0_id.allowed or not g0_rs.allowed:
        raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0_rs.blocked_reason or g0_id.blocked_reason})
    alert_id_clean = g0_id.sanitized_text.strip()
    if not re.fullmatch(r"[A-Za-z0-9_.:-]{4,80}", alert_id_clean):
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_ALERT_ID", "message": "Mã cảnh báo không hợp lệ."})
    try:
        return upsert_pad_alert_dismissal(
            db,
            alert_id=alert_id_clean,
            status=body.status,
            reason=g0_rs.sanitized_text,
            dismissed_by=principal.username,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_DISMISSAL", "message": str(exc)}) from exc


# ---------------------------------------------------------------------------
# WAA-01..05 Workflow Action Agent & HITL Routes
# ---------------------------------------------------------------------------
@router.post("/waa/execute")
def waa_execute(
    body: WAAExecuteBody,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "WAA")
    check_user_budget(db, user_id=principal.user_id)
    user = _user_dict(principal)
    t0 = time.perf_counter()
    try:
        orch = get_waa_orchestrator()
        orch.web_client = get_web_client()
        orch.registry.web_client = get_web_client()
        res = orch.execute_workflow(
            workflow_code=body.workflow_code,
            payload=body.payload,
            user=user,
            token=principal.token,
            db=db,
            idempotency_key=idempotency_key,
        )
        record_trace(
            db,
            trace_id=res["trace_id"],
            use_case=res["workflow_code"],
            user=user,
            input_reference=f"{body.workflow_code}:{str(body.payload.get('order_code') or body.payload.get('request_code') or 'DRAFT')}",
            status=res["terminal_state"],
            latency_ms=res["latency_ms"],
            tools_invoked=res.get("tools_invoked", []),
            summary_text=res.get("summary_vi", res.get("blocked_reason", "")),
        )
        return res
    except PermissionError as exc:
        record_trace(
            db,
            trace_id=f"TRC-WAA-{uuid.uuid4().hex[:10].upper()}",
            use_case=body.workflow_code.upper(),
            user=user,
            input_reference=body.workflow_code,
            status="DENIED",
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            error_code="FORBIDDEN",
            summary_text=str(exc),
        )
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": str(exc)}) from exc
    except WebApiError as exc:
        _raise_for_web_err(exc)
    except ValueError as exc:
        msg = str(exc)
        sc = 409 if "IDEMPOTENCY_CONFLICT" in msg else 400
        raise HTTPException(status_code=sc, detail={"error_code": "WAA_VALIDATION_ERROR", "message": msg}) from exc


@router.get("/pending-actions")
def pending_actions_list(
    status_filter: str | None = None,
    limit: int = 50,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "WAA")
    g1 = gate1_authorize_tool("waa_create_pending_action", user_roles=principal.roles)
    if not g1.allowed:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": g1.reason})
    return {
        "items": list_pending_actions(
            db,
            status=status_filter,
            limit=limit,
            viewer_user_id=principal.user_id,
            viewer_roles=principal.roles,
        )
    }


@router.post("/pending-actions/{action_id}/decision")
def pending_action_decision(
    action_id: str,
    body: PendingDecisionBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "WAA")
    user = _user_dict(principal)
    dec = body.decision.strip().upper()
    if dec == "EDIT":
        row = db.query(AIPendingAction).filter(AIPendingAction.action_id == action_id).one_or_none()
        if row is None:
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": f"Không tìm thấy {action_id}."})
        if row.status != "PENDING":
            raise HTTPException(status_code=400, detail={"error_code": "INVALID_STATE", "message": f"Hành động đang ở trạng thái {row.status}."})
        exp = row.expires_at if row.expires_at.tzinfo else row.expires_at.replace(tzinfo=timezone.utc)
        if exp <= utcnow():
            row.status = "EXPIRED"
            db.commit()
            raise HTTPException(status_code=400, detail={"error_code": "EXPIRED", "message": f"Hành động {action_id} đã hết hạn xác nhận."})
        if int(row.created_by_user_id) == principal.user_id:
            raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": "Nguyên tắc Maker-Checker: Người tạo không tự sửa/duyệt đề xuất của mình."})
        if not (set(principal.roles) & {r for r in row.approver_roles_csv.split(",") if r}):
            raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": "Không đủ vai trò chỉnh sửa đề xuất này."})
        if body.edited_preview_after is not None:
            safe_preview = _sanitize_nested_gate0(body.edited_preview_after, max_length=500)
            row.preview_after_json = json.dumps(sanitize_dict_for_trace(safe_preview), ensure_ascii=False)
        if body.reason:
            g0_reason = gate0_inspect_input(body.reason, max_length=400)
            if not g0_reason.allowed:
                raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": g0_reason.blocked_reason})
            row.decision_reason = redact_for_trace(g0_reason.sanitized_text)[:400]
        db.commit()
        db.refresh(row)
        out = serialize_pending_action(row)
        out["edited_pending_confirmation"] = True
        out["executed_on_web"] = False
        return out

    mapped = {"APPROVE": "CONFIRMED", "CONFIRMED": "CONFIRMED", "REJECT": "REJECTED", "REJECTED": "REJECTED"}.get(dec, dec)
    try:
        out = decide_pending_action(db, action_id=action_id, decision=mapped, user=user, reason=body.reason)
        out["executed_on_web"] = False  # AI confirms proposal in ai_ops.db; staff applies via Web form
        return out
    except LookupError as exc:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": str(exc)}) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": str(exc)}) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_DECISION", "message": str(exc)}) from exc


# ---------------------------------------------------------------------------
# MAA-01..05 Analytics & AI Ops Routes
# ---------------------------------------------------------------------------
@router.post("/maa/nlq")
def maa_nlq(
    body: MAANLQBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "MAA")
    check_user_budget(db, user_id=principal.user_id)
    t0 = time.perf_counter()
    trace_id = f"TRC-MAA1-{uuid.uuid4().hex[:10].upper()}"
    try:
        maa = get_maa_service()
        maa.web_client = get_web_client()
        res = maa.run_semantic_nlq(query=body.query, user_roles=principal.roles, token=principal.token)
    except PermissionError as exc:
        record_trace(
            db,
            trace_id=trace_id,
            use_case="MAA-01",
            user=_user_dict(principal),
            input_reference=body.query[:100],
            status="DENIED",
            latency_ms=(time.perf_counter() - t0) * 1000.0,
            error_code="FORBIDDEN",
            summary_text=str(exc),
        )
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": str(exc)}) from exc
    except WebApiError as exc:
        _raise_for_web_err(exc)

    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="MAA-01",
        user=_user_dict(principal),
        input_reference=body.query[:100],
        status="REFUSED_OOD" if res["refused"] else "OK",
        latency_ms=lat,
        tools_invoked=["maa_nlq_analytics"],
        summary_text=res["answer_vi"],
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


@router.post("/maa/morning-briefing")
def maa_morning_briefing(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "MAA")
    check_user_budget(db, user_id=principal.user_id)
    t0 = time.perf_counter()
    trace_id = f"TRC-MAA2-{uuid.uuid4().hex[:10].upper()}"
    try:
        maa = get_maa_service()
        maa.web_client = get_web_client()
        res = maa.morning_briefing(user_roles=principal.roles, token=principal.token)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": str(exc)}) from exc
    except WebApiError as exc:
        _raise_for_web_err(exc)
    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="MAA-02",
        user=_user_dict(principal),
        input_reference="MORNING-BRIEFING",
        status="OK",
        latency_ms=lat,
        tools_invoked=["maa_morning_briefing"],
        summary_text=res["summary_vi"],
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


@router.post("/maa/period-comparison")
def maa_period_comparison(
    body: MAAPeriodBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "MAA")
    check_user_budget(db, user_id=principal.user_id)
    t0 = time.perf_counter()
    trace_id = f"TRC-MAA3-{uuid.uuid4().hex[:10].upper()}"
    try:
        res = get_maa_service().period_comparison(
            user_roles=principal.roles,
            current_metrics=body.current_metrics,
            previous_metrics=body.previous_metrics,
            period_a_label=body.period_a_label,
            period_b_label=body.period_b_label,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": str(exc)}) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error_code": "GATE0_BLOCKED", "message": str(exc)}) from exc
    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="MAA-03",
        user=_user_dict(principal),
        input_reference=f"{res['period_a']} vs {res['period_b']}",
        status="OK",
        latency_ms=lat,
        tools_invoked=["maa_period_comparison"],
        summary_text=res["correlation_vs_causation_disclaimer"],
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


@router.get("/maa/clusters")
def maa_clusters(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "MAA")
    check_user_budget(db, user_id=principal.user_id)
    t0 = time.perf_counter()
    trace_id = f"TRC-MAA4-{uuid.uuid4().hex[:10].upper()}"
    try:
        maa = get_maa_service()
        maa.web_client = get_web_client()
        res = maa.get_clusters(db=db, user_roles=principal.roles, token=principal.token)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": str(exc)}) from exc
    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="MAA-04",
        user=_user_dict(principal),
        input_reference="ROOT_CAUSE_CLUSTERS",
        status="OK",
        latency_ms=lat,
        tools_invoked=["maa_root_cause_clusters"],
        summary_text=f"clusters={len(res['clusters'])}, live_requests={res.get('live_requests_observed', 0)}",
    )
    return {**res, "trace_id": trace_id, "latency_ms": lat}


@router.post("/maa/clusters/label")
def maa_cluster_label(
    body: MAAClusterLabelBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    require_feature_enabled(db, "MAA")
    check_user_budget(db, user_id=principal.user_id)
    try:
        return get_maa_service().set_cluster_owner_label(
            db=db,
            user=_user_dict(principal),
            cluster_key=body.cluster_key,
            label_vi=body.label_vi,
            notes=body.notes,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": str(exc)}) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail={"error_code": "CLUSTER_NOT_FOUND", "message": str(exc)}) from exc
    except ValueError as exc:
        msg = str(exc)
        code = "GATE0_BLOCKED" if "GATE0_BLOCKED" in msg else "INVALID_INPUT"
        raise HTTPException(status_code=400, detail={"error_code": code, "message": msg}) from exc


@router.get("/maa/ai-ops")
def maa_ai_ops(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    # Control-plane observability & Kill Switch console MUST stay accessible to ADM/MGR even when ENABLE_MAA=False
    try:
        return get_maa_service().get_ai_ops_report(db=db, user_roles=principal.roles)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": str(exc)}) from exc


# ---------------------------------------------------------------------------
# Feedback & ADM Administration Routes
# ---------------------------------------------------------------------------
@router.post("/feedback")
def submit_feedback(
    body: FeedbackBody,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    dec = body.decision.strip().upper()
    if dec not in {"ACCEPT", "EDIT", "REJECT"}:
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_FEEDBACK", "message": "decision phải là ACCEPT, EDIT hoặc REJECT."})
    if not trace_exists(db, body.trace_id):
        raise HTTPException(status_code=404, detail={"error_code": "TRACE_NOT_FOUND", "message": f"Không tìm thấy trace_id '{body.trace_id}'."})
    fb = record_feedback(
        db,
        trace_id=body.trace_id,
        use_case=body.use_case,
        result_version=body.result_version,
        user=_user_dict(principal),
        decision=dec,
        corrected_payload=body.corrected_payload,
        reason=body.reason,
    )
    return {"id": fb.id, "trace_id": fb.trace_id, "decision": fb.decision, "status": "RECORDED"}


@router.post("/rag/reindex")
def admin_rag_reindex(
    principal: AuthenticatedPrincipal = Depends(require_ai_roles("ADM")),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    t0 = time.perf_counter()
    trace_id = f"TRC-ADM-{uuid.uuid4().hex[:10].upper()}"
    docs_payload: list[dict[str, Any]] | None = None
    source_used = "local_snapshot"
    try:
        docs_payload = get_web_client().list_business_documents(principal.token)
        source_used = "web_api_live"
    except WebApiError:
        docs_payload = None

    manifest = build_rag_index(docs=docs_payload)
    reset_rag_service()
    reset_oka_service()
    lat = round((time.perf_counter() - t0) * 1000.0, 2)
    record_trace(
        db,
        trace_id=trace_id,
        use_case="ADM-RAG-REINDEX",
        user=_user_dict(principal),
        input_reference=source_used,
        status="OK",
        latency_ms=lat,
        tools_invoked=["adm_rag_reindex"],
        summary_text=f"Indexed {manifest['active_docs']} ACTIVE docs ({manifest['active_chunks']} chunks)",
    )
    return {"trace_id": trace_id, "source": source_used, "manifest": manifest, "latency_ms": lat}


@router.get("/admin/flags")
def get_admin_flags(
    principal: AuthenticatedPrincipal = Depends(require_ai_roles("ADM", "MGR")),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    _ = principal
    return {"flags": ensure_default_flags(db)}


@router.patch("/admin/flags/{flag_key}")
def patch_admin_flag(
    flag_key: str,
    body: FlagUpdateBody,
    principal: AuthenticatedPrincipal = Depends(require_ai_roles("ADM")),
    db: Session = Depends(get_ai_db),
) -> dict[str, Any]:
    try:
        updated = set_feature_flag(
            db,
            flag_key=flag_key,
            enabled=body.enabled,
            pinned_version=body.pinned_version,
            updated_by=principal.username,
            reason=body.reason,
        )
        return {"flag": updated}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_FLAG", "message": str(exc)}) from exc
