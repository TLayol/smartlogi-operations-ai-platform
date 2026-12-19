from __future__ import annotations

import io
import json
from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import critical_section, get_db
from app.models import (
    Customer,
    MasterDataItem,
    Quote,
    QuoteLine,
    RentalRecord,
    RequestInteraction,
    ResourceBooking,
    ServiceOrder,
    ServiceRequest,
    Surcharge,
    TransportTrip,
    User,
    WarehouseDocument,
    WarehouseLot,
    WarehouseLotLine,
    utcnow,
)
from app.schemas import (
    CustomerCreateIn,
    CustomerUpdateIn,
    InteractionCreateIn,
    OrderCancelIn,
    OrderNoteUpdateIn,
    PublicRequestCreateIn,
    QuoteAcceptAndCreateOrderIn,
    QuoteCreateIn,
    QuoteRejectIn,
    QuoteUpdateIn,
    RequestClarifyIn,
    RequestReissueTokenIn,
    SurchargeDecisionIn,
    SurchargeProposeIn,
)
from app.security import (
    generate_secure_token,
    has_any_role,
    hash_token,
    normalize_phone,
    require_roles,
    sanitize_plain_text,
)
from app.services.audit import log_audit
from app.services.common import (
    check_version,
    compute_order_financials,
    ensure_utc,
    is_quote_expired,
    next_code,
    quote_display_status,
    vn_now,
)
from app.services.idempotency import get_idempotent_response, save_idempotent_response

router = APIRouter(prefix="/api/v1/sales", tags=["Sales & Service Orders (SAL-01..09)"])


def _serialize_customer(c: Customer) -> dict:
    return {
        "id": c.id,
        "code": c.code,
        "customer_type": c.customer_type,
        "name": c.name,
        "contact_name": c.contact_name,
        "phone": c.phone,
        "email": c.email,
        "address": c.address,
        "status": c.status,
        "duplicate_note": c.duplicate_note,
        "version": c.version,
        "created_at": ensure_utc(c.created_at).isoformat(),
    }


def _serialize_request(sr: ServiceRequest, db: Session) -> dict:
    order = db.execute(select(ServiceOrder).where(ServiceOrder.request_id == sr.id)).scalar_one_or_none()
    return {
        "id": sr.id,
        "code": sr.code,
        "service_type": sr.service_type,
        "source": sr.source,
        "status": sr.status,
        "contact_org_name": sr.contact_org_name,
        "contact_name": sr.contact_name,
        "contact_phone": sr.contact_phone,
        "contact_email": sr.contact_email,
        "note": sr.note,
        "initial_payload": json.loads(sr.initial_payload_json),
        "service_details": json.loads(sr.service_details_json),
        "clarification_notes": sr.clarification_notes,
        "closed_lost_reason": sr.closed_lost_reason,
        "customer_id": sr.customer_id,
        "customer_name": sr.customer.name if sr.customer else None,
        "assigned_sal_id": sr.assigned_sal_id,
        "assigned_sal_name": sr.assigned_sal.display_name if sr.assigned_sal else None,
        "order_id": order.id if order else None,
        "order_code": order.code if order else None,
        "version": sr.version,
        "created_at": ensure_utc(sr.created_at).isoformat(),
        "updated_at": ensure_utc(sr.updated_at).isoformat(),
    }


def _serialize_quote(q: Quote) -> dict:
    return {
        "id": q.id,
        "code": q.code,
        "request_id": q.request_id,
        "customer_id": q.customer_id,
        "service_type": q.service_type,
        "version_number": q.version_number,
        "previous_quote_id": q.previous_quote_id,
        "planned_start": ensure_utc(q.planned_start).isoformat() if q.planned_start else None,
        "planned_end": ensure_utc(q.planned_end).isoformat() if q.planned_end else None,
        "valid_until": q.valid_until.isoformat(),
        "terms": q.terms,
        "total_amount_vnd": int(q.total_amount_vnd),
        "status": q.status,
        "display_status": quote_display_status(q),
        "response_channel": q.response_channel,
        "response_note": q.response_note,
        "response_evidence_attachment_id": q.response_evidence_attachment_id,
        "responded_at": ensure_utc(q.responded_at).isoformat() if q.responded_at else None,
        "version": q.version,
        "lines": [
            {
                "id": ln.id,
                "description": ln.description,
                "quantity": ln.quantity,
                "unit_label": ln.unit_label,
                "unit_price_vnd": int(ln.unit_price_vnd),
                "line_total_vnd": int(ln.line_total_vnd),
            }
            for ln in q.lines
        ],
        "created_at": ensure_utc(q.created_at).isoformat(),
    }


def _operational_summary(db: Session, order: ServiceOrder) -> dict:
    if order.service_type == "TRANSPORT":
        t = db.execute(select(TransportTrip).where(TransportTrip.order_id == order.id)).scalar_one_or_none()
        return {"entity_type": "TRANSPORT", "entity_id": t.id if t else None, "entity_code": t.code if t else None, "detail_status": t.status if t else None}
    if order.service_type == "RENTAL":
        r = db.execute(select(RentalRecord).where(RentalRecord.order_id == order.id)).scalar_one_or_none()
        return {"entity_type": "RENTAL", "entity_id": r.id if r else None, "entity_code": r.code if r else None, "detail_status": r.status if r else None}
    lot = db.execute(select(WarehouseLot).where(WarehouseLot.order_id == order.id)).scalar_one_or_none()
    return {"entity_type": "WAREHOUSE", "entity_id": lot.id if lot else None, "entity_code": lot.code if lot else None, "detail_status": lot.status if lot else None}


def _serialize_order(db: Session, order: ServiceOrder, include_finance: bool = True) -> dict:
    op = _operational_summary(db, order)
    surcharges = db.execute(select(Surcharge).where(Surcharge.order_id == order.id).order_by(Surcharge.id)).scalars().all()
    snapshot = json.loads(order.snapshot_json)
    if not include_finance and isinstance(snapshot, dict) and isinstance(snapshot.get("quote"), dict):
        q = {k: v for k, v in snapshot["quote"].items() if k not in {"total_amount_vnd", "subtotal_vnd", "discount_vnd", "tax_vnd", "deposit_vnd"}}
        if isinstance(q.get("lines"), list):
            q["lines"] = [
                {lk: lv for lk, lv in ln.items() if lk not in {"unit_price_vnd", "line_total_vnd", "amount_vnd"}}
                if isinstance(ln, dict) else ln
                for ln in q["lines"]
            ]
        snapshot = {**snapshot, "quote": q}
    data = {
        "id": order.id,
        "code": order.code,
        "request_id": order.request_id,
        "quote_id": order.quote_id,
        "quote_version": order.quote_version,
        "customer_id": order.customer_id,
        "customer_name": order.customer.name if order.customer else None,
        "service_type": order.service_type,
        "status": order.status,
        "operational": op,
        "committed_start": ensure_utc(order.committed_start).isoformat() if order.committed_start else None,
        "committed_end": ensure_utc(order.committed_end).isoformat() if order.committed_end else None,
        "snapshot": snapshot,
        "contact_note": order.contact_note,
        "cancel_reason": order.cancel_reason,
        "completed_at": ensure_utc(order.completed_at).isoformat() if order.completed_at else None,
        "cancelled_at": ensure_utc(order.cancelled_at).isoformat() if order.cancelled_at else None,
        "surcharges": [
            {
                "id": s.id,
                "code": s.code,
                "amount_vnd": int(s.amount_vnd),
                "reason": s.reason,
                "status": s.status,
                "decision_note": s.decision_note,
                "evidence_attachment_id": s.evidence_attachment_id,
                "created_at": ensure_utc(s.created_at).isoformat(),
            }
            for s in surcharges
        ],
        "version": order.version,
        "created_at": ensure_utc(order.created_at).isoformat(),
    }
    if include_finance:
        data["financials"] = compute_order_financials(db, order)
    return data


# =============================================================================
# SAL-01: CUSTOMERS
# =============================================================================

@router.get("/customers")
def list_customers(
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(require_roles("SAL", "MGR", "FIN")),
    db: Session = Depends(get_db),
):
    q = select(Customer)
    if search:
        s = f"%{search.strip()}%"
        q = q.where(or_(Customer.code.ilike(s), Customer.name.ilike(s), Customer.phone.ilike(s), Customer.contact_name.ilike(s)))
    if status_filter:
        q = q.where(Customer.status == status_filter.upper())
    total = db.execute(select(func.count()).select_from(q.subquery())).scalar_one()
    items = db.execute(q.order_by(Customer.id.desc()).offset((page - 1) * page_size).limit(page_size)).scalars().all()
    return {"total": total, "page": page, "page_size": page_size, "items": [_serialize_customer(c) for c in items]}


@router.post("/customers", status_code=201)
def create_customer(
    payload: CustomerCreateIn,
    user: User = Depends(require_roles("SAL")),
    db: Session = Depends(get_db),
):
    phone_norm = normalize_phone(payload.phone)
    dup_q = select(Customer).where(Customer.phone_normalized == phone_norm)
    if payload.email:
        dup_q = select(Customer).where(or_(Customer.phone_normalized == phone_norm, Customer.email == payload.email))
    duplicates = db.execute(dup_q).scalars().all()

    # SAL-01 / NEG-03: Warn on duplicate phone/email, never auto-merge; allow explicit confirm with reason
    if duplicates and (not payload.confirm_duplicate or not payload.duplicate_note or not payload.duplicate_note.strip()):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error_code": "DUPLICATE_CONTACT_WARNING",
                "message": "Phát hiện hồ sơ khách hàng trùng số điện thoại/email. Hãy chọn hồ sơ có sẵn hoặc xác nhận tạo riêng kèm lý do (SAL-01).",
                "duplicates": [{"id": d.id, "code": d.code, "name": d.name, "phone": d.phone, "status": d.status} for d in duplicates],
            },
        )

    c = Customer(
        code=next_code(db, "CUS"),
        customer_type=payload.customer_type,
        name=payload.name,
        contact_name=payload.contact_name,
        phone=payload.phone,
        phone_normalized=phone_norm,
        email=payload.email,
        address=sanitize_plain_text(payload.address),
        status="ACTIVE",
        duplicate_note=sanitize_plain_text(payload.duplicate_note) if duplicates else None,
    )
    db.add(c)
    db.flush()
    log_audit(db, actor=user, entity_type="Customer", entity_id=c.code, action="CREATE", after={"name": c.name, "phone": c.phone})
    db.commit()
    return _serialize_customer(c)


@router.patch("/customers/{customer_id}")
def update_customer(
    customer_id: int,
    payload: CustomerUpdateIn,
    user: User = Depends(require_roles("SAL")),
    db: Session = Depends(get_db),
):
    c = db.get(Customer, customer_id)
    if not c:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy khách hàng."})
    check_version(c.version, payload.version, "Hồ sơ khách hàng")
    before = {"name": c.name, "phone": c.phone, "status": c.status}

    if payload.customer_type is not None:
        c.customer_type = payload.customer_type
    if payload.name is not None:
        c.name = payload.name.strip()
    if payload.contact_name is not None:
        c.contact_name = payload.contact_name.strip()
    if payload.phone is not None:
        c.phone = payload.phone
        c.phone_normalized = normalize_phone(payload.phone)
    if payload.email is not None:
        c.email = payload.email
    if payload.address is not None:
        c.address = sanitize_plain_text(payload.address)
    if payload.status is not None:
        c.status = payload.status
    c.version += 1
    log_audit(db, actor=user, entity_type="Customer", entity_id=c.code, action="UPDATE", before=before, after={"name": c.name, "phone": c.phone, "status": c.status})
    db.commit()
    return _serialize_customer(c)


# =============================================================================
# SAL-02 & SAL-03: SERVICE REQUESTS & INTERACTIONS
# =============================================================================

@router.get("/requests")
def list_requests(
    search: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    service_type: Optional[str] = None,
    unassigned_only: bool = False,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    _user: User = Depends(require_roles("SAL", "MGR")),
    db: Session = Depends(get_db),
):
    q = select(ServiceRequest)
    if search:
        s = f"%{search.strip()}%"
        q = q.where(or_(ServiceRequest.code.ilike(s), ServiceRequest.contact_org_name.ilike(s), ServiceRequest.contact_phone.ilike(s)))
    if status_filter:
        q = q.where(ServiceRequest.status == status_filter.upper())
    if service_type:
        q = q.where(ServiceRequest.service_type == service_type.upper())
    if unassigned_only:
        q = q.where(ServiceRequest.assigned_sal_id.is_(None))
    total = db.execute(select(func.count()).select_from(q.subquery())).scalar_one()
    items = db.execute(q.order_by(ServiceRequest.id.desc()).offset((page - 1) * page_size).limit(page_size)).scalars().all()
    return {"total": total, "page": page, "page_size": page_size, "items": [_serialize_request(r, db) for r in items]}


@router.post("/requests", status_code=201)
def create_internal_request(
    payload: PublicRequestCreateIn,
    user: User = Depends(require_roles("SAL")),
    db: Session = Depends(get_db),
):
    """SAL-02: Manual internal service request intake."""
    from app.routers.public import _validate_service_fields

    payload_copy = payload.model_copy(update={"consent_accepted": True})
    details = _validate_service_fields(payload_copy, db)
    raw_token = generate_secure_token(24)
    code = next_code(db, f"REQ-{vn_now().year}")
    sr = ServiceRequest(
        code=code,
        service_type=payload.service_type,
        source="INTERNAL",
        status="NEW",
        contact_org_name=payload.contact_org_name,
        contact_name=payload.contact_name,
        contact_phone=payload.contact_phone,
        contact_email=payload.contact_email,
        note=payload.note,
        consent_accepted=True,
        initial_payload_json=json.dumps({"source": "INTERNAL", "details": details}, ensure_ascii=False),
        service_details_json=json.dumps(details, ensure_ascii=False),
        assigned_sal_id=user.id,
        tracking_token_hash=hash_token(raw_token),
        tracking_token_issued_at=utcnow(),
    )
    db.add(sr)
    db.flush()
    log_audit(db, actor=user, entity_type="ServiceRequest", entity_id=sr.code, action="CREATE_INTERNAL", after={"service_type": sr.service_type})
    db.commit()
    res = _serialize_request(sr, db)
    res["tracking_token"] = raw_token
    return res


@router.patch("/requests/{request_id}")
def update_request(
    request_id: int,
    payload: RequestClarifyIn,
    user: User = Depends(require_roles("SAL")),
    db: Session = Depends(get_db),
):
    sr = db.get(ServiceRequest, request_id)
    if not sr:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy yêu cầu."})
    check_version(sr.version, payload.version, "Yêu cầu dịch vụ")

    if sr.status == "CONFIRMED":
        raise HTTPException(status_code=409, detail={"error_code": "REQUEST_LOCKED", "message": "Không thể hạ trạng thái hoặc sửa yêu cầu đã CONFIRMED (SRS 4.1)."})

    before = {"status": sr.status, "customer_id": sr.customer_id, "assigned_sal_id": sr.assigned_sal_id}

    if payload.customer_id is not None:
        cust = db.get(Customer, payload.customer_id)
        if not cust or cust.status != "ACTIVE":
            raise HTTPException(status_code=422, detail={"error_code": "CUSTOMER_INACTIVE", "message": "Khách hàng không tồn tại hoặc đang INACTIVE (SAL-01/02)."})
        sr.customer_id = cust.id

    if payload.assigned_sal_id is not None:
        sal_user = db.get(User, payload.assigned_sal_id)
        if not sal_user or sal_user.status != "ACTIVE" or "SAL" not in sal_user.roles:
            raise HTTPException(status_code=422, detail={"error_code": "INVALID_ASSIGNEE", "message": "Chỉ được phân công người phụ trách đang ACTIVE và có vai trò SAL (SAL-03)."})
        sr.assigned_sal_id = sal_user.id

    if payload.clarification_notes is not None:
        sr.clarification_notes = sanitize_plain_text(payload.clarification_notes)

    if payload.service_details is not None:
        existing = json.loads(sr.service_details_json)
        existing.update(payload.service_details)
        sr.service_details_json = json.dumps(existing, ensure_ascii=False)

    if payload.status is not None and payload.status != sr.status:
        allowed_transitions = {
            "NEW": {"CLARIFYING", "CLOSED_LOST"},
            "CLARIFYING": {"CLOSED_LOST"},
            "QUOTING": {"CLARIFYING", "CLOSED_LOST"},
        }
        if payload.status not in allowed_transitions.get(sr.status, set()):
            raise HTTPException(status_code=409, detail={"error_code": "INVALID_TRANSITION", "message": f"Không được chuyển yêu cầu từ {sr.status} sang {payload.status}."})
        if payload.status == "CLOSED_LOST":
            if not payload.closed_lost_reason or not payload.closed_lost_reason.strip():
                raise HTTPException(status_code=422, detail={"error_code": "REASON_REQUIRED", "message": "Đóng yêu cầu CLOSED_LOST bắt buộc nhập lý do."})
            sr.closed_lost_reason = sanitize_plain_text(payload.closed_lost_reason)
        sr.status = payload.status

    sr.version += 1
    log_audit(db, actor=user, entity_type="ServiceRequest", entity_id=sr.code, action="UPDATE", before=before, after={"status": sr.status, "customer_id": sr.customer_id, "assigned_sal_id": sr.assigned_sal_id}, reason=payload.closed_lost_reason)
    db.commit()
    return _serialize_request(sr, db)


@router.post("/requests/{request_id}/reissue-token")
def reissue_tracking_token(
    request_id: int,
    payload: RequestReissueTokenIn,
    user: User = Depends(require_roles("SAL")),
    db: Session = Depends(get_db),
):
    """SAL-02 / NEG-02: Revoke old token immediately and issue a brand new 192-bit token shown once."""
    sr = db.get(ServiceRequest, request_id)
    if not sr:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy yêu cầu."})
    new_raw = generate_secure_token(24)
    sr.tracking_token_hash = hash_token(new_raw)
    sr.tracking_token_revoked = False
    sr.tracking_token_issued_at = utcnow()
    sr.version += 1
    log_audit(
        db,
        actor=user,
        entity_type="ServiceRequest",
        entity_id=sr.code,
        action="REISSUE_TRACKING_TOKEN",
        after={"verification_method": payload.verification_method},
        reason=payload.reason,
    )
    db.commit()
    return {
        "request_code": sr.code,
        "tracking_token": new_raw,
        "notice": "Token cũ đã bị vô hiệu hóa ngay lập tức. Chỉ hiển thị token mới một lần duy nhất.",
    }


@router.get("/requests/{request_id}/interactions")
def list_interactions(
    request_id: int,
    _user: User = Depends(require_roles("SAL", "MGR")),
    db: Session = Depends(get_db),
):
    items = db.execute(
        select(RequestInteraction).where(RequestInteraction.request_id == request_id).order_by(RequestInteraction.occurred_at.asc(), RequestInteraction.id.asc())
    ).scalars().all()
    return {
        "items": [
            {
                "id": it.id,
                "channel": it.channel,
                "content": it.content,
                "occurred_at": ensure_utc(it.occurred_at).isoformat(),
                "next_action": it.next_action,
                "parent_interaction_id": it.parent_interaction_id,
                "created_by_id": it.created_by_id,
                "created_at": ensure_utc(it.created_at).isoformat(),
            }
            for it in items
        ]
    }


@router.post("/requests/{request_id}/interactions", status_code=201)
def add_interaction(
    request_id: int,
    payload: InteractionCreateIn,
    user: User = Depends(require_roles("SAL")),
    db: Session = Depends(get_db),
):
    sr = db.get(ServiceRequest, request_id)
    if not sr:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy yêu cầu."})
    if ensure_utc(payload.occurred_at) > utcnow() + timedelta(minutes=2):
        raise HTTPException(status_code=422, detail={"error_code": "FUTURE_TIMESTAMP", "message": "Thời điểm trao đổi thực tế không được ở tương lai."})
    it = RequestInteraction(
        request_id=sr.id,
        channel=payload.channel,
        content=payload.content,
        occurred_at=ensure_utc(payload.occurred_at),
        next_action=sanitize_plain_text(payload.next_action),
        parent_interaction_id=payload.parent_interaction_id,
        created_by_id=user.id,
    )
    db.add(it)
    db.flush()
    log_audit(db, actor=user, entity_type="ServiceRequest", entity_id=sr.code, action="ADD_INTERACTION", after={"channel": it.channel})
    db.commit()
    return {"id": it.id, "channel": it.channel, "content": it.content, "occurred_at": ensure_utc(it.occurred_at).isoformat()}


# =============================================================================
# SAL-04, SAL-05, SAL-06: QUOTES & ATOMIC ORDER CREATION
# =============================================================================

def _compute_quote_lines(lines_in) -> tuple[list[dict], int]:
    """BR-03: qty > 0, unit_price >= 0, line rounded to VND integer, at least 1 positive line."""
    computed = []
    total = 0
    has_positive = False
    for ln in lines_in:
        line_total = int(round(ln.quantity * ln.unit_price_vnd))
        if line_total > 0:
            has_positive = True
        total += line_total
        computed.append({
            "description": ln.description,
            "quantity": ln.quantity,
            "unit_label": ln.unit_label,
            "unit_price_vnd": int(ln.unit_price_vnd),
            "line_total_vnd": line_total,
        })
    if not has_positive or total <= 0:
        raise HTTPException(status_code=422, detail={"error_code": "ZERO_QUOTE", "message": "Báo giá phải có ít nhất một dòng phí giá trị dương (BR-03)."})
    return computed, total


@router.get("/quotes")
def list_quotes(
    request_id: Optional[int] = None,
    _user: User = Depends(require_roles("SAL", "MGR", "FIN")),
    db: Session = Depends(get_db),
):
    q = select(Quote).order_by(Quote.id.desc())
    if request_id:
        q = q.where(Quote.request_id == request_id)
    items = db.execute(q).scalars().all()
    return {"items": [_serialize_quote(x) for x in items]}


@router.post("/quotes", status_code=201)
def create_quote_draft(
    payload: QuoteCreateIn,
    user: User = Depends(require_roles("SAL")),
    db: Session = Depends(get_db),
):
    sr = db.get(ServiceRequest, payload.request_id)
    if not sr:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy yêu cầu."})
    if sr.status in ("CONFIRMED", "CLOSED_LOST"):
        raise HTTPException(status_code=409, detail={"error_code": "INVALID_REQUEST_STATE", "message": "Không thể tạo báo giá cho yêu cầu đã CONFIRMED hoặc CLOSED_LOST (SAL-05)."})
    if not sr.customer_id:
        raise HTTPException(status_code=422, detail={"error_code": "CUSTOMER_REQUIRED", "message": "Phải gắn hồ sơ khách hàng ACTIVE cho yêu cầu trước khi lập báo giá (SAL-02)."})
    cust = db.get(Customer, sr.customer_id)
    if not cust or cust.status != "ACTIVE":
        raise HTTPException(status_code=422, detail={"error_code": "CUSTOMER_INACTIVE", "message": "Khách hàng đang INACTIVE, không thể lập báo giá mới (SAL-01)."})

    computed_lines, total = _compute_quote_lines(payload.lines)
    max_ver = db.execute(select(func.coalesce(func.max(Quote.version_number), 0)).where(Quote.request_id == sr.id)).scalar_one()
    ver_num = int(max_ver) + 1

    q = Quote(
        code=next_code(db, f"QUO-{vn_now().year}"),
        request_id=sr.id,
        customer_id=cust.id,
        service_type=sr.service_type,
        version_number=ver_num,
        previous_quote_id=payload.previous_quote_id,
        planned_start=ensure_utc(payload.planned_start),
        planned_end=ensure_utc(payload.planned_end),
        valid_until=payload.valid_until,
        terms=sanitize_plain_text(payload.terms),
        total_amount_vnd=total,
        status="DRAFT",
        created_by_id=user.id,
    )
    for ln in computed_lines:
        q.lines.append(QuoteLine(**ln))
    db.add(q)
    db.flush()
    log_audit(db, actor=user, entity_type="Quote", entity_id=q.code, action="CREATE_DRAFT", after={"version_number": ver_num, "total_amount_vnd": total})
    db.commit()
    return _serialize_quote(q)


@router.patch("/quotes/{quote_id}")
def update_quote_draft(
    quote_id: int,
    payload: QuoteUpdateIn,
    user: User = Depends(require_roles("SAL")),
    db: Session = Depends(get_db),
):
    q = db.get(Quote, quote_id)
    if not q:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy báo giá."})
    if q.status != "DRAFT":
        raise HTTPException(status_code=409, detail={"error_code": "QUOTE_IMMUTABLE", "message": "Chỉ được sửa báo giá ở trạng thái DRAFT; hãy tạo phiên bản mới (SAL-05)."})
    check_version(q.version, payload.version, "Báo giá")

    if payload.valid_until is not None:
        q.valid_until = payload.valid_until
    if payload.planned_start is not None:
        q.planned_start = ensure_utc(payload.planned_start)
    if payload.planned_end is not None:
        q.planned_end = ensure_utc(payload.planned_end)
    if payload.terms is not None:
        q.terms = sanitize_plain_text(payload.terms)
    if payload.lines is not None:
        computed_lines, total = _compute_quote_lines(payload.lines)
        q.lines.clear()
        db.flush()
        for ln in computed_lines:
            q.lines.append(QuoteLine(**ln))
        q.total_amount_vnd = total
    q.version += 1
    log_audit(db, actor=user, entity_type="Quote", entity_id=q.code, action="UPDATE_DRAFT", after={"total_amount_vnd": q.total_amount_vnd})
    db.commit()
    return _serialize_quote(q)


@router.post("/quotes/{quote_id}/send")
def send_quote(
    quote_id: int,
    user: User = Depends(require_roles("SAL")),
    db: Session = Depends(get_db),
):
    """SAL-04/05 / BR-04 / NEG-04: Publish DRAFT -> SENT, supersede previous SENT quotes on same request."""
    q = db.get(Quote, quote_id)
    if not q:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy báo giá."})
    if q.status != "DRAFT":
        raise HTTPException(status_code=409, detail={"error_code": "INVALID_STATE", "message": "Chỉ báo giá DRAFT mới được phát hành."})
    if is_quote_expired(q):
        raise HTTPException(status_code=422, detail={"error_code": "QUOTE_EXPIRED", "message": "Ngày hết hiệu lực đã qua, không thể phát hành báo giá (SAL-04)."})

    sr = db.get(ServiceRequest, q.request_id)
    if sr.status in ("CONFIRMED", "CLOSED_LOST"):
        raise HTTPException(status_code=409, detail={"error_code": "REQUEST_CLOSED", "message": "Yêu cầu đã có đơn hoặc đã đóng."})

    # Supersede any existing SENT quotes on this request (BR-04)
    old_sent = db.execute(select(Quote).where(Quote.request_id == q.request_id, Quote.status == "SENT")).scalars().all()
    for oq in old_sent:
        oq.status = "SUPERSEDED"
        oq.version += 1
        log_audit(db, actor=user, entity_type="Quote", entity_id=oq.code, action="SUPERSEDE", before={"status": "SENT"}, after={"status": "SUPERSEDED", "superseded_by": q.code})

    q.status = "SENT"
    q.version += 1
    sr.status = "QUOTING"
    sr.version += 1
    log_audit(db, actor=user, entity_type="Quote", entity_id=q.code, action="SEND", after={"status": "SENT", "valid_until": q.valid_until.isoformat()})
    db.commit()
    return _serialize_quote(q)


@router.post("/quotes/{quote_id}/reject")
def reject_quote(
    quote_id: int,
    payload: QuoteRejectIn,
    user: User = Depends(require_roles("SAL")),
    db: Session = Depends(get_db),
):
    q = db.get(Quote, quote_id)
    if not q:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy báo giá."})
    if q.status != "SENT" or is_quote_expired(q):
        raise HTTPException(status_code=409, detail={"error_code": "CANNOT_REJECT", "message": "Chỉ báo giá SENT còn hiệu lực mới được ghi nhận từ chối (BR-04)."})

    q.status = "REJECTED"
    q.response_channel = payload.response_channel
    q.response_note = sanitize_plain_text(payload.response_note)
    q.response_evidence_attachment_id = payload.response_evidence_attachment_id
    q.responded_at = utcnow()
    q.responded_by_id = user.id
    q.version += 1
    log_audit(db, actor=user, entity_type="Quote", entity_id=q.code, action="REJECT", after={"status": "REJECTED"}, reason=payload.response_note)
    db.commit()
    return _serialize_quote(q)


@router.get("/quotes/{quote_id}/pdf")
def download_quote_pdf(
    quote_id: int,
    _user: User = Depends(require_roles("SAL", "MGR", "FIN")),
    db: Session = Depends(get_db),
):
    """SAL-04: Printable PDF quote document with code, version, scope, lines, total, validity."""
    q = db.get(Quote, quote_id)
    if not q:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy báo giá."})
    cust = db.get(Customer, q.customer_id)
    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    w, h = A4
    y = h - 50
    c.setFont("Helvetica-Bold", 15)
    c.drawString(50, y, f"SERVICE QUOTATION: {q.code} (v{q.version_number})")
    y -= 24
    c.setFont("Helvetica", 10)
    c.drawString(50, y, f"Customer: {cust.code if cust else ''} | Service: {q.service_type} | Status: {quote_display_status(q)}")
    y -= 18
    c.drawString(50, y, f"Valid Until: {q.valid_until.isoformat()} 23:59:59 (Asia/Ho_Chi_Minh)")
    y -= 28
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, y, "Line Item")
    c.drawString(310, y, "Qty")
    c.drawString(380, y, "Unit Price (VND)")
    c.drawString(480, y, "Total (VND)")
    y -= 14
    c.line(50, y, 550, y)
    y -= 18
    c.setFont("Helvetica", 10)
    for ln in q.lines:
        c.drawString(50, y, ln.description[:42])
        c.drawString(310, y, f"{ln.quantity:g} {ln.unit_label}")
        c.drawString(380, y, f"{int(ln.unit_price_vnd):,}")
        c.drawString(480, y, f"{int(ln.line_total_vnd):,}")
        y -= 18
    y -= 8
    c.line(50, y, 550, y)
    y -= 20
    c.setFont("Helvetica-Bold", 12)
    c.drawString(350, y, f"GRAND TOTAL: {int(q.total_amount_vnd):,} VND")
    c.showPage()
    c.save()
    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{q.code}_v{q.version_number}.pdf"'},
    )


@router.post("/quotes/{quote_id}/accept", status_code=201)
def accept_quote_and_create_order(
    quote_id: int,
    payload: QuoteAcceptAndCreateOrderIn,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    user: User = Depends(require_roles("SAL")),
    db: Session = Depends(get_db),
):
    """SAL-06 / BR-04 / BR-05 / NEG-05: Atomically accept SENT quote and create exactly ONE ServiceOrder + operational record."""
    cached = get_idempotent_response(db, f"quote_accept:{quote_id}", idempotency_key)
    if cached:
        return cached[1]

    with critical_section(db, "order_create", pg_key=3001):
        q = db.get(Quote, quote_id)
        if not q:
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy báo giá."})

        # BR-05: If order already exists for this request and this quote was ACCEPTED, return existing order idempotently!
        existing_order = db.execute(select(ServiceOrder).where(ServiceOrder.request_id == q.request_id)).scalar_one_or_none()
        if existing_order:
            if existing_order.quote_id == q.id:
                resp = _serialize_order(db, existing_order)
                save_idempotent_response(db, f"quote_accept:{quote_id}", idempotency_key, 200, resp)
                db.commit()
                return resp
            raise HTTPException(status_code=409, detail={"error_code": "ORDER_ALREADY_EXISTS", "message": "Yêu cầu này đã sinh đơn dịch vụ từ báo giá khác (BR-05)."})

        # BR-04 / NEG-04: Only SENT and non-expired quote can be accepted
        if q.status != "SENT":
            raise HTTPException(status_code=409, detail={"error_code": "QUOTE_NOT_SENT", "message": f"Không thể chấp thuận báo giá ở trạng thái {q.status} (BR-04)."})
        if is_quote_expired(q):
            raise HTTPException(status_code=409, detail={"error_code": "QUOTE_EXPIRED", "message": "Báo giá đã hết hiệu lực, không thể chấp thuận (BR-04)."})

        sr = db.get(ServiceRequest, q.request_id)
        cust = db.get(Customer, q.customer_id)
        if not cust or cust.status != "ACTIVE":
            raise HTTPException(status_code=422, detail={"error_code": "CUSTOMER_INACTIVE", "message": "Khách hàng đang INACTIVE, không thể tạo đơn mới (SAL-01)."})

        details = json.loads(sr.service_details_json)
        now = utcnow()
        q.status = "ACCEPTED"
        q.response_channel = payload.response_channel
        q.response_note = sanitize_plain_text(payload.response_note)
        q.response_evidence_attachment_id = payload.response_evidence_attachment_id
        q.responded_at = now
        q.responded_by_id = user.id
        q.version += 1

        sr.status = "CONFIRMED"
        sr.version += 1

        snapshot = {
            "customer": {"code": cust.code, "name": cust.name, "contact_name": cust.contact_name, "phone": cust.phone, "email": cust.email},
            "quote": {"code": q.code, "version_number": q.version_number, "total_amount_vnd": int(q.total_amount_vnd), "terms": q.terms, "lines": [{"description": l.description, "quantity": l.quantity, "unit_label": l.unit_label, "unit_price_vnd": int(l.unit_price_vnd), "line_total_vnd": int(l.line_total_vnd)} for l in q.lines]},
            "service_details": details,
        }

        order = ServiceOrder(
            code=next_code(db, f"ORD-{vn_now().year}"),
            request_id=sr.id,
            quote_id=q.id,
            quote_version=q.version_number,
            customer_id=cust.id,
            service_type=q.service_type,
            status="CONFIRMED",
            quoted_total_vnd=int(q.total_amount_vnd),
            payment_due_date=payload.payment_due_date,
            committed_start=ensure_utc(payload.committed_start) or q.planned_start,
            committed_end=ensure_utc(payload.committed_end) or q.planned_end,
            snapshot_json=json.dumps(snapshot, ensure_ascii=False),
            confirmed_by_id=user.id,
        )
        db.add(order)
        db.flush()

        # Initialize operational record matching service_type (SAL-06)
        if order.service_type == "TRANSPORT":
            trip = TransportTrip(
                code=next_code(db, f"TRN-{vn_now().year}"),
                order_id=order.id,
                status="UNASSIGNED",
                pickup_address=details.get("pickup_address") or "Chưa cập nhật",
                delivery_address=details.get("delivery_address") or "Chưa cập nhật",
                sender_contact=sanitize_plain_text(payload.sender_contact) or cust.contact_name,
                receiver_contact=sanitize_plain_text(payload.receiver_contact) or cust.contact_name,
                cargo_description=details.get("cargo_description") or "Hàng hóa",
                weight_kg=float(details.get("weight_kg") or 1.0),
                planned_start=order.committed_start,
                planned_end=order.committed_end,
            )
            db.add(trip)
        elif order.service_type == "RENTAL":
            rent = RentalRecord(
                code=next_code(db, f"RNT-{vn_now().year}"),
                order_id=order.id,
                status="UNASSIGNED",
                requested_vehicle_type=details.get("vehicle_type_code"),
                requested_min_capacity_kg=details.get("desired_capacity_kg"),
                purpose=details.get("rental_purpose"),
                planned_start=order.committed_start,
                planned_end=order.committed_end,
            )
            db.add(rent)
        elif order.service_type == "WAREHOUSE":
            lot = WarehouseLot(
                code=next_code(db, f"LOT-{vn_now().year}"),
                order_id=order.id,
                customer_id=cust.id,
                status="WAITING_RECEIPT",
                expected_inbound_at=order.committed_start,
                expected_outbound_at=order.committed_end,
                storage_notes=details.get("cargo_description"),
            )
            db.add(lot)
            db.flush()
            unit_names = {
                m.code: m.name
                for m in db.execute(select(MasterDataItem).where(MasterDataItem.category == "COUNT_UNIT")).scalars().all()
            }
            for idx, wl in enumerate(details.get("warehouse_lines") or [], start=1):
                ucode = wl.get("unit_code", "KIEN")
                db.add(
                    WarehouseLotLine(
                        lot_id=lot.id,
                        item_code=f"ITEM-{idx:02d}",
                        item_name=wl.get("item_name", f"Hàng {idx}"),
                        unit_code=ucode,
                        unit_name_snapshot=unit_names.get(ucode, ucode),
                        expected_qty=int(wl.get("expected_qty", 1)),
                        weight_kg=details.get("weight_kg"),
                    )
                )

        db.flush()
        log_audit(
            db,
            actor=user,
            entity_type="ServiceOrder",
            entity_id=order.code,
            action="CONFIRM_FROM_QUOTE",
            after={"quote_code": q.code, "service_type": order.service_type, "quoted_total_vnd": int(order.quoted_total_vnd)},
        )
        resp = _serialize_order(db, order)
        save_idempotent_response(db, f"quote_accept:{quote_id}", idempotency_key, 201, resp)
        db.commit()
        return resp


# =============================================================================
# SAL-07, SAL-08, SAL-09: ORDERS, SURCHARGES & CANCELLATION
# =============================================================================

@router.get("/orders")
def list_orders(
    search: Optional[str] = None,
    service_type: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    user: User = Depends(require_roles("SAL", "DSP", "WHS", "FIN", "MGR")),
    db: Session = Depends(get_db),
):
    q = select(ServiceOrder)
    roles = set(user.roles)
    # Scope by operational role
    if not roles.intersection({"SAL", "FIN", "MGR"}):
        allowed_types = []
        if "DSP" in roles:
            allowed_types.extend(["TRANSPORT", "RENTAL"])
        if "WHS" in roles:
            allowed_types.extend(["WAREHOUSE", "TRANSPORT"])  # WHS can see basic TRANSPORT to link outbound
        q = q.where(ServiceOrder.service_type.in_(allowed_types))

    if search:
        q = q.where(ServiceOrder.code.ilike(f"%{search.strip()}%"))
    if service_type:
        q = q.where(ServiceOrder.service_type == service_type.upper())
    if status_filter:
        q = q.where(ServiceOrder.status == status_filter.upper())

    total = db.execute(select(func.count()).select_from(q.subquery())).scalar_one()
    items = db.execute(q.order_by(ServiceOrder.id.desc()).offset((page - 1) * page_size).limit(page_size)).scalars().all()
    include_fin = has_any_role(user, ["SAL", "FIN", "MGR"])
    return {"total": total, "page": page, "page_size": page_size, "items": [_serialize_order(db, o, include_finance=include_fin) for o in items]}


@router.get("/orders/{order_id}")
def get_order_detail(
    order_id: int,
    user: User = Depends(require_roles("SAL", "DSP", "WHS", "FIN", "MGR")),
    db: Session = Depends(get_db),
):
    order = db.get(ServiceOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy đơn dịch vụ."})
    roles = set(user.roles)
    if not roles.intersection({"SAL", "FIN", "MGR"}):
        allowed_types: set[str] = set()
        if "DSP" in roles:
            allowed_types.update({"TRANSPORT", "RENTAL"})
        if "WHS" in roles:
            allowed_types.update({"WAREHOUSE", "TRANSPORT"})
        if order.service_type not in allowed_types:
            raise HTTPException(
                status_code=403,
                detail={"error_code": "FORBIDDEN", "message": "Bạn không có quyền xem chi tiết đơn dịch vụ này."},
            )
    include_fin = has_any_role(user, ["SAL", "FIN", "MGR"])
    return _serialize_order(db, order, include_finance=include_fin)


@router.patch("/orders/{order_id}/note")
def update_order_note(
    order_id: int,
    payload: OrderNoteUpdateIn,
    user: User = Depends(require_roles("SAL")),
    db: Session = Depends(get_db),
):
    order = db.get(ServiceOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy đơn dịch vụ."})
    check_version(order.version, payload.version, "Đơn dịch vụ")
    before = {"contact_note": order.contact_note}
    order.contact_note = sanitize_plain_text(payload.contact_note)
    order.version += 1
    log_audit(db, actor=user, entity_type="ServiceOrder", entity_id=order.code, action="UPDATE_NOTE", before=before, after={"contact_note": order.contact_note})
    db.commit()
    return _serialize_order(db, order)


@router.post("/orders/{order_id}/surcharges", status_code=201)
def propose_surcharge(
    order_id: int,
    payload: SurchargeProposeIn,
    user: User = Depends(require_roles("SAL", "DSP", "WHS")),
    db: Session = Depends(get_db),
):
    """SAL-08 / NEG-16: Propose surcharge (PENDING) on permitted service type while order is open."""
    order = db.get(ServiceOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy đơn dịch vụ."})
    if order.status in ("COMPLETED", "CANCELLED"):
        raise HTTPException(status_code=409, detail={"error_code": "ORDER_CLOSED", "message": "Không thể đề nghị phụ phí sau khi đơn đã COMPLETED hoặc CANCELLED (SAL-08)."})

    roles = set(user.roles)
    if order.service_type in ("TRANSPORT", "RENTAL") and not roles.intersection({"SAL", "DSP"}):
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": "Vai trò của bạn không được đề nghị phụ phí cho loại đơn này."})
    if order.service_type == "WAREHOUSE" and not roles.intersection({"SAL", "WHS"}):
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": "Vai trò của bạn không được đề nghị phụ phí cho đơn kho."})

    sur = Surcharge(
        code=next_code(db, f"SUR-{vn_now().year}"),
        order_id=order.id,
        amount_vnd=int(payload.amount_vnd),
        reason=sanitize_plain_text(payload.reason) or "",
        evidence_attachment_id=payload.evidence_attachment_id,
        status="PENDING",
        proposed_by_id=user.id,
    )
    db.add(sur)
    db.flush()
    log_audit(db, actor=user, entity_type="Surcharge", entity_id=sur.code, action="PROPOSE", after={"order_code": order.code, "amount_vnd": sur.amount_vnd}, reason=sur.reason)
    db.commit()
    return {"id": sur.id, "code": sur.code, "order_id": order.id, "amount_vnd": int(sur.amount_vnd), "status": sur.status, "reason": sur.reason}


@router.post("/surcharges/{surcharge_id}/decide")
def decide_surcharge(
    surcharge_id: int,
    payload: SurchargeDecisionIn,
    mgr: User = Depends(require_roles("MGR")),
    db: Session = Depends(get_db),
):
    """SAL-08 / NEG-16: MGR approves/rejects surcharge idempotently; only APPROVED enters receivable."""
    with critical_section(db, "surcharge", pg_key=3002):
        sur = db.get(Surcharge, surcharge_id)
        if not sur:
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy đề nghị phụ phí."})
        if sur.status != "PENDING":
            # Idempotent if repeating exact same decision (NEG-16)
            if sur.status == payload.decision:
                order = db.get(ServiceOrder, sur.order_id)
                return {"id": sur.id, "code": sur.code, "status": sur.status, "financials": compute_order_financials(db, order)}
            raise HTTPException(status_code=409, detail={"error_code": "ALREADY_DECIDED", "message": f"Phụ phí đã được xử lý ở trạng thái {sur.status}."})

        sur.status = payload.decision
        sur.decision_by_id = mgr.id
        sur.decision_note = sanitize_plain_text(payload.decision_note)
        sur.decided_at = utcnow()
        order = db.get(ServiceOrder, sur.order_id)
        log_audit(
            db,
            actor=mgr,
            entity_type="Surcharge",
            entity_id=sur.code,
            action=payload.decision,
            before={"status": "PENDING"},
            after={"status": sur.status, "amount_vnd": int(sur.amount_vnd)},
            reason=payload.decision_note,
        )
        db.commit()
        return {"id": sur.id, "code": sur.code, "status": sur.status, "financials": compute_order_financials(db, order)}


@router.post("/orders/{order_id}/cancel")
def cancel_order(
    order_id: int,
    payload: OrderCancelIn,
    mgr: User = Depends(require_roles("MGR")),
    db: Session = Depends(get_db),
):
    """SAL-09 / BR-15 / NEG-19: MGR cancels order ONLY before operational start, with zero net payments & zero active surcharges."""
    with critical_section(db, "booking", pg_key=2001):
        order = db.get(ServiceOrder, order_id)
        if not order:
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy đơn dịch vụ."})
        if order.status != "CONFIRMED":
            raise HTTPException(status_code=409, detail={"error_code": "CANNOT_CANCEL_STATE", "message": f"Chỉ được hủy đơn ở trạng thái CONFIRMED (hiện tại: {order.status}) theo BR-15."})

        fin = compute_order_financials(db, order)
        if fin["total_collected_vnd"] > 0:
            raise HTTPException(status_code=409, detail={"error_code": "HAS_EFFECTIVE_PAYMENT", "message": "Đơn đã có khoản thu hiệu lực, không được hủy bằng quy trình chuẩn (BR-15)."})
        if fin["pending_surcharges_count"] > 0 or fin["approved_surcharges_vnd"] > 0:
            raise HTTPException(status_code=409, detail={"error_code": "HAS_SURCHARGE", "message": "Đơn còn phụ phí PENDING hoặc APPROVED, không đủ điều kiện hủy (SAL-09)."})

        # Check operational start per service type
        if order.service_type == "TRANSPORT":
            trip = db.execute(select(TransportTrip).where(TransportTrip.order_id == order.id)).scalar_one_or_none()
            if trip and trip.status not in ("UNASSIGNED", "ASSIGNED"):
                raise HTTPException(status_code=409, detail={"error_code": "TRIP_STARTED", "message": "Chuyến vận tải đã nhận hàng, không thể hủy theo BR-15."})
            if trip:
                trip.status = "CANCELLED"
                trip.active_booking_id = None
        elif order.service_type == "RENTAL":
            rent = db.execute(select(RentalRecord).where(RentalRecord.order_id == order.id)).scalar_one_or_none()
            if rent and rent.status not in ("UNASSIGNED", "RESERVED"):
                raise HTTPException(status_code=409, detail={"error_code": "RENTAL_STARTED", "message": "Xe thuê đã bàn giao, không thể hủy theo BR-15."})
            if rent:
                rent.status = "CANCELLED"
                rent.active_booking_id = None
        elif order.service_type == "WAREHOUSE":
            lot = db.execute(select(WarehouseLot).where(WarehouseLot.order_id == order.id)).scalar_one_or_none()
            if lot:
                posted_in = db.execute(
                    select(func.count(WarehouseDocument.id)).where(
                        WarehouseDocument.lot_id == lot.id, WarehouseDocument.status == "POSTED"
                    )
                ).scalar_one()
                if lot.status != "WAITING_RECEIPT" or posted_in > 0:
                    raise HTTPException(status_code=409, detail={"error_code": "WAREHOUSE_STARTED", "message": "Đơn kho đã có phiếu nhập xác nhận, không thể hủy theo BR-15."})
                lot.status = "CANCELLED"

        # Release any HELD bookings atomically
        bookings = db.execute(
            select(ResourceBooking).where(ResourceBooking.order_id == order.id, ResourceBooking.status == "HELD")
        ).scalars().all()
        for b in bookings:
            b.status = "CANCELLED"

        order.status = "CANCELLED"
        order.cancel_reason = sanitize_plain_text(payload.reason)
        order.cancelled_by_id = mgr.id
        order.cancelled_at = utcnow()
        order.version += 1

        log_audit(
            db,
            actor=mgr,
            entity_type="ServiceOrder",
            entity_id=order.code,
            action="CANCEL_ORDER",
            before={"status": "CONFIRMED"},
            after={"status": "CANCELLED", "released_bookings": len(bookings)},
            reason=payload.reason,
        )
        db.commit()
        return _serialize_order(db, order)
