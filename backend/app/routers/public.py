from __future__ import annotations

import hmac
import json
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import PUBLIC_LOOKUP_WINDOW_MINUTES
from app.database import get_db
from app.models import (
    BusinessDocument,
    CmsContent,
    MasterDataItem,
    RentalRecord,
    ServiceOrder,
    ServiceRequest,
    TransportTrip,
    WarehouseLot,
    utcnow,
)
from app.schemas import PublicRequestCreateIn, PublicTrackingLookupIn
from app.security import (
    check_lookup_blocked,
    enforce_public_submit_rate_limit,
    generate_secure_token,
    hash_token,
    rate_limiter,
    sanitize_plain_text,
)
from app.services.audit import log_audit
from app.services.common import ensure_utc, next_code, vn_now
from app.services.idempotency import get_idempotent_response, save_idempotent_response

router = APIRouter(prefix="/api/v1/public", tags=["Public Website (PUB-01..04)"])


@router.get("/contents")
def list_public_contents(page_type: Optional[str] = None, db: Session = Depends(get_db)):
    """PUB-01: Returns ONLY PUBLISHED public website contents."""
    q = select(CmsContent).where(CmsContent.status == "PUBLISHED").order_by(CmsContent.display_order, CmsContent.id)
    if page_type:
        q = q.where(CmsContent.page_type == page_type.upper())
    items = db.execute(q).scalars().all()
    return {
        "items": [
            {
                "slug": c.slug,
                "page_type": c.page_type,
                "service_type": c.service_type,
                "title": c.title,
                "summary": c.summary,
                "content_html": c.content_html,
                "updated_at": c.updated_at.isoformat(),
            }
            for c in items
        ]
    }


@router.get("/contents/{slug}")
def get_public_content(slug: str, db: Session = Depends(get_db)):
    """PUB-01 / NEG-23: Direct access to DRAFT or HIDDEN content must return 404."""
    c = db.execute(
        select(CmsContent).where(CmsContent.slug == slug, CmsContent.status == "PUBLISHED")
    ).scalar_one_or_none()
    if not c:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Nội dung không tồn tại hoặc chưa công bố."})
    return {
        "slug": c.slug,
        "page_type": c.page_type,
        "service_type": c.service_type,
        "title": c.title,
        "summary": c.summary,
        "content_html": c.content_html,
        "updated_at": c.updated_at.isoformat(),
    }


@router.get("/catalogs")
def get_public_catalogs(db: Session = Depends(get_db)):
    """Reference vehicle types, count units, and warehouse info for PUB-01/PUB-02 forms."""
    items = db.execute(
        select(MasterDataItem).where(MasterDataItem.is_active == True).order_by(MasterDataItem.category, MasterDataItem.code)  # noqa: E712
    ).scalars().all()
    grouped: dict[str, list[dict]] = {"VEHICLE_TYPE": [], "COUNT_UNIT": [], "WAREHOUSE_INFO": []}
    for it in items:
        grouped.setdefault(it.category, []).append({"code": it.code, "name": it.name, "description": it.description})
    return grouped


@router.get("/documents")
def list_public_documents(
    doc_type: Optional[str] = None,
    q: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """
    PUB-01 / PUB-02 / BR-18 / POL-COM-003:
    Returns ONLY PUBLIC + ACTIVE business documents (Policies, Public FAQs, Service Guides, Org Profile).
    NEVER exposes INTERNAL documents or SUPERSEDED historical versions to the public website.
    """
    stmt = (
        select(BusinessDocument)
        .where(BusinessDocument.visibility == "PUBLIC", BusinessDocument.status == "ACTIVE")
        .order_by(BusinessDocument.doc_type, BusinessDocument.doc_code)
    )
    if doc_type:
        stmt = stmt.where(BusinessDocument.doc_type == doc_type.strip().upper())
    docs = db.execute(stmt).scalars().all()

    kw = q.strip().lower() if q and q.strip() else None
    results = []
    for d in docs:
        if kw and kw not in d.doc_code.lower() and kw not in d.title.lower() and kw not in d.content_md.lower():
            continue
        results.append(
            {
                "doc_code": d.doc_code,
                "doc_version": d.doc_version,
                "doc_type": d.doc_type,
                "title": d.title,
                "applies_to": d.applies_to,
                "char_count": len(d.content_md),
                "word_count": len(d.content_md.split()),
                "created_at": ensure_utc(d.created_at).isoformat(),
            }
        )
    return {"total": len(results), "items": results}


@router.get("/documents/{doc_code}")
def get_public_document(doc_code: str, db: Session = Depends(get_db)):
    """
    PUB-02 / BR-18 / POL-COM-003:
    Fetches full text of a single PUBLIC + ACTIVE document (e.g. POL-COM-001, POL-PUB-001, FAQ-TRN-001).
    Direct access to INTERNAL or SUPERSEDED doc_code strictly returns 404 without leaking existence.
    """
    code = doc_code.strip().upper()
    doc = db.execute(
        select(BusinessDocument).where(
            BusinessDocument.doc_code == code,
            BusinessDocument.visibility == "PUBLIC",
            BusinessDocument.status == "ACTIVE",
        )
    ).scalar_one_or_none()
    if not doc:
        raise HTTPException(
            status_code=404,
            detail={"error_code": "DOCUMENT_NOT_FOUND", "message": "Tài liệu công khai không tồn tại hoặc chưa được công bố."},
        )
    return {
        "doc_code": doc.doc_code,
        "doc_version": doc.doc_version,
        "doc_type": doc.doc_type,
        "title": doc.title,
        "status": doc.status,
        "visibility": doc.visibility,
        "applies_to": doc.applies_to,
        "content_md": doc.content_md,
        "char_count": len(doc.content_md),
        "word_count": len(doc.content_md.split()),
        "created_at": ensure_utc(doc.created_at).isoformat(),
    }


def _validate_service_fields(payload: PublicRequestCreateIn, db: Session) -> dict:
    errors: dict[str, str] = {}
    now_utc = ensure_utc(vn_now())

    if not payload.consent_accepted:
        errors["consent_accepted"] = "Bạn phải xác nhận đã đọc chính sách sử dụng thông tin liên hệ (POL-COM-001)."

    details: dict = {}
    if payload.service_type == "TRANSPORT":
        if not payload.pickup_address or not payload.pickup_address.strip():
            errors["pickup_address"] = "Vui lòng nhập điểm lấy hàng."
        if not payload.delivery_address or not payload.delivery_address.strip():
            errors["delivery_address"] = "Vui lòng nhập điểm giao hàng."
        if not payload.cargo_description or not payload.cargo_description.strip():
            errors["cargo_description"] = "Vui lòng nhập tên hoặc mô tả hàng hóa."
        if payload.weight_kg is None or payload.weight_kg <= 0:
            errors["weight_kg"] = "Khối lượng ước tính (kg) phải là số dương."
        if payload.planned_pickup_at is None:
            errors["planned_pickup_at"] = "Vui lòng chọn thời gian lấy hàng dự kiến."
        elif ensure_utc(payload.planned_pickup_at) < now_utc:
            errors["planned_pickup_at"] = "Thời gian lấy hàng dự kiến không được ở quá khứ."
        details = {
            "pickup_address": sanitize_plain_text(payload.pickup_address),
            "delivery_address": sanitize_plain_text(payload.delivery_address),
            "cargo_description": sanitize_plain_text(payload.cargo_description),
            "weight_kg": payload.weight_kg,
            "planned_pickup_at": ensure_utc(payload.planned_pickup_at).isoformat() if payload.planned_pickup_at else None,
            "volume_m3": payload.volume_m3,
            "storage_requirement": sanitize_plain_text(payload.storage_requirement),
        }

    elif payload.service_type == "RENTAL":
        if not payload.vehicle_type_code and (payload.desired_capacity_kg is None or payload.desired_capacity_kg <= 0):
            errors["vehicle_type_code"] = "Vui lòng chọn loại xe hoặc tải trọng mong muốn."
        if payload.desired_capacity_kg is not None and payload.desired_capacity_kg <= 0:
            errors["desired_capacity_kg"] = "Tải trọng mong muốn phải là số dương."
        if payload.rental_start_at is None:
            errors["rental_start_at"] = "Vui lòng chọn thời điểm bắt đầu thuê dự kiến."
        elif ensure_utc(payload.rental_start_at) < now_utc:
            errors["rental_start_at"] = "Thời điểm bắt đầu thuê dự kiến phải ở hiện tại hoặc tương lai."
        if payload.rental_end_at is None:
            errors["rental_end_at"] = "Vui lòng chọn thời điểm kết thúc thuê dự kiến."
        elif payload.rental_start_at and ensure_utc(payload.rental_end_at) <= ensure_utc(payload.rental_start_at):
            errors["rental_end_at"] = "Thời điểm kết thúc thuê phải lớn hơn thời điểm bắt đầu."
        if not payload.rental_purpose or not payload.rental_purpose.strip():
            errors["rental_purpose"] = "Vui lòng nhập mục đích sử dụng xe."
        details = {
            "vehicle_type_code": sanitize_plain_text(payload.vehicle_type_code),
            "desired_capacity_kg": payload.desired_capacity_kg,
            "rental_start_at": ensure_utc(payload.rental_start_at).isoformat() if payload.rental_start_at else None,
            "rental_end_at": ensure_utc(payload.rental_end_at).isoformat() if payload.rental_end_at else None,
            "rental_purpose": sanitize_plain_text(payload.rental_purpose),
        }

    elif payload.service_type == "WAREHOUSE":
        if not payload.cargo_description or not payload.cargo_description.strip():
            errors["cargo_description"] = "Vui lòng nhập tên hoặc mô tả hàng gửi kho."
        if not payload.warehouse_lines or len(payload.warehouse_lines) < 1:
            errors["warehouse_lines"] = "Cần ít nhất một dòng hàng với số lượng nguyên dương và đơn vị đếm."
        else:
            active_units = {
                m.code
                for m in db.execute(
                    select(MasterDataItem).where(
                        MasterDataItem.category == "COUNT_UNIT", MasterDataItem.is_active == True  # noqa: E712
                    )
                ).scalars().all()
            }
            for idx, ln in enumerate(payload.warehouse_lines):
                if active_units and ln.unit_code not in active_units:
                    errors[f"warehouse_lines[{idx}].unit_code"] = f"Đơn vị đếm '{ln.unit_code}' không hợp lệ hoặc đã ngừng sử dụng."
        if payload.planned_inbound_at is None:
            errors["planned_inbound_at"] = "Vui lòng chọn thời gian nhập kho dự kiến."
        elif ensure_utc(payload.planned_inbound_at) < now_utc:
            errors["planned_inbound_at"] = "Thời gian nhập kho dự kiến phải ở hiện tại hoặc tương lai."
        if payload.planned_outbound_at is None:
            errors["planned_outbound_at"] = "Vui lòng chọn thời gian xuất kho dự kiến."
        elif payload.planned_inbound_at and ensure_utc(payload.planned_outbound_at) <= ensure_utc(payload.planned_inbound_at):
            errors["planned_outbound_at"] = "Thời gian xuất kho dự kiến phải lớn hơn thời gian nhập kho."
        if payload.weight_kg is not None and payload.weight_kg <= 0:
            errors["weight_kg"] = "Khối lượng tùy chọn (kg) phải là số dương."
        details = {
            "cargo_description": sanitize_plain_text(payload.cargo_description),
            "warehouse_lines": [ln.model_dump() for ln in (payload.warehouse_lines or [])],
            "planned_inbound_at": ensure_utc(payload.planned_inbound_at).isoformat() if payload.planned_inbound_at else None,
            "planned_outbound_at": ensure_utc(payload.planned_outbound_at).isoformat() if payload.planned_outbound_at else None,
            "weight_kg": payload.weight_kg,
        }

    if errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error_code": "VALIDATION_ERROR", "message": "Dữ liệu yêu cầu chưa hợp lệ.", "field_errors": errors},
        )
    return details


@router.post("/requests", status_code=201)
def submit_public_request(
    payload: PublicRequestCreateIn,
    request: Request,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db),
):
    """PUB-02 & PUB-03: Public service request intake with idempotency, rate-limit, and 192-bit token."""
    cached = get_idempotent_response(db, "public_request_create", idempotency_key)
    if cached:
        return cached[1]

    enforce_public_submit_rate_limit(request)
    details = _validate_service_fields(payload, db)

    raw_token = generate_secure_token(24)
    now = utcnow()
    code = next_code(db, f"REQ-{vn_now().year}")

    initial_snapshot = {
        "service_type": payload.service_type,
        "contact_org_name": payload.contact_org_name,
        "contact_name": payload.contact_name,
        "contact_phone": payload.contact_phone,
        "contact_email": payload.contact_email,
        "note": payload.note,
        "details": details,
        "untrusted_source": True,  # External guest-submitted input marker
    }

    sr = ServiceRequest(
        code=code,
        service_type=payload.service_type,
        source="WEBSITE",
        status="NEW",
        contact_org_name=payload.contact_org_name,
        contact_name=payload.contact_name,
        contact_phone=payload.contact_phone,
        contact_email=payload.contact_email,
        note=payload.note,
        consent_accepted=True,
        initial_payload_json=json.dumps(initial_snapshot, ensure_ascii=False),
        service_details_json=json.dumps(details, ensure_ascii=False),
        tracking_token_hash=hash_token(raw_token),
        tracking_token_revoked=False,
        tracking_token_issued_at=now,
    )
    db.add(sr)
    db.flush()

    log_audit(
        db,
        actor=None,
        entity_type="ServiceRequest",
        entity_id=sr.code,
        action="PUBLIC_SUBMIT",
        after={"service_type": sr.service_type, "source": "WEBSITE", "status": "NEW"},
    )

    resp = {
        "request_code": sr.code,
        "service_type": sr.service_type,
        "status": sr.status,
        "submitted_at": now.isoformat(),
        "tracking_token": raw_token,
        "token_notice": "Vui lòng lưu giữ riêng mã tra cứu và token này. Hệ thống không hiển thị lại token và không ghi vào URL.",
        "confirmation_notice": "Yêu cầu của bạn đã được TIẾP NHẬN để nhân viên kinh doanh liên hệ tư vấn. Đây chưa phải xác nhận cung cấp dịch vụ, giữ xe hay chốt giá.",
        "summary": {
            "contact_org_name": sr.contact_org_name,
            "contact_name": sr.contact_name,
            "details": details,
        },
        "support_contact": {
            "company": "Công ty TNHH Vận Tải & Kho Bãi SmartLogi",
            "hotline": "1900-6868",
            "email": "cskh@smartlogi.vn",
        },
    }
    save_idempotent_response(db, "public_request_create", idempotency_key, 201, resp)
    db.commit()
    return resp


@router.post("/tracking/lookup")
def public_tracking_lookup(
    payload: PublicTrackingLookupIn,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    PUB-04 / BR-18 / NFR-03:
    - Requires code (request_code or order_code) + tracking token in POST body (never URL).
    - Throttles after 10 failures/IP/15 min.
    - Returns ONLY public fields (NO internal notes, NO prices/balances, NO private driver data).
    """
    fail_key = check_lookup_blocked(request)
    code = payload.code.strip().upper()
    token_h = hash_token(payload.token.strip())

    sr = db.execute(select(ServiceRequest).where(ServiceRequest.code == code)).scalar_one_or_none()
    order: Optional[ServiceOrder] = None
    if sr:
        order = db.execute(select(ServiceOrder).where(ServiceOrder.request_id == sr.id)).scalar_one_or_none()
    else:
        order = db.execute(select(ServiceOrder).where(ServiceOrder.code == code)).scalar_one_or_none()
        if order:
            sr = db.get(ServiceRequest, order.request_id)

    generic_fail = HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail={
            "error_code": "TRACKING_NOT_FOUND",
            "message": "Không tìm thấy hồ sơ phù hợp hoặc mã tra cứu/token không hợp lệ, đã hết hiệu lực.",
        },
    )

    if not sr or sr.tracking_token_revoked or not sr.tracking_token_hash or not hmac.compare_digest(sr.tracking_token_hash, token_h):
        rate_limiter.record_event(fail_key, PUBLIC_LOOKUP_WINDOW_MINUTES)
        raise generic_fail

    milestones: list[dict] = [
        {"step": "Đã tiếp nhận yêu cầu", "at": ensure_utc(sr.created_at).isoformat()}
    ]
    public_service_status = sr.status

    if order:
        milestones.append({"step": f"Đã xác nhận đơn dịch vụ ({order.code})", "at": ensure_utc(order.created_at).isoformat()})
        public_service_status = order.status

        if order.service_type == "TRANSPORT":
            trip = db.execute(select(TransportTrip).where(TransportTrip.order_id == order.id)).scalar_one_or_none()
            if trip:
                public_service_status = trip.status
                if trip.picked_up_at:
                    milestones.append({"step": "Đã nhận hàng tại điểm lấy", "at": ensure_utc(trip.picked_up_at).isoformat()})
                if trip.in_transit_at:
                    milestones.append({"step": "Đang vận chuyển", "at": ensure_utc(trip.in_transit_at).isoformat()})
                if trip.delivered_at:
                    milestones.append({"step": "Đã giao hàng tại điểm nhận", "at": ensure_utc(trip.delivered_at).isoformat()})
                if trip.completed_at:
                    milestones.append({"step": "Hoàn tất chuyến vận tải", "at": ensure_utc(trip.completed_at).isoformat()})
        elif order.service_type == "RENTAL":
            rent = db.execute(select(RentalRecord).where(RentalRecord.order_id == order.id)).scalar_one_or_none()
            if rent:
                public_service_status = rent.status
                if rent.handover_at:
                    milestones.append({"step": "Đã bàn giao xe cho khách", "at": ensure_utc(rent.handover_at).isoformat()})
                if rent.return_at:
                    milestones.append({"step": "Đã nhận lại xe", "at": ensure_utc(rent.return_at).isoformat()})
                if rent.completed_at:
                    milestones.append({"step": "Hoàn tất hồ sơ thuê xe", "at": ensure_utc(rent.completed_at).isoformat()})
        elif order.service_type == "WAREHOUSE":
            lot = db.execute(select(WarehouseLot).where(WarehouseLot.order_id == order.id)).scalar_one_or_none()
            if lot:
                public_service_status = lot.status
                if lot.first_inbound_at:
                    milestones.append({"step": "Đã tiếp nhận hàng vào kho trung chuyển", "at": ensure_utc(lot.first_inbound_at).isoformat()})
                if lot.closed_at:
                    milestones.append({"step": "Đã hoàn tất dịch vụ kho bãi", "at": ensure_utc(lot.closed_at).isoformat()})

        if order.status == "CANCELLED" and order.cancelled_at:
            public_service_status = "CANCELLED"
            milestones.append({"step": "Đơn dịch vụ đã hủy", "at": ensure_utc(order.cancelled_at).isoformat()})

    # Strictly BR-18 public payload ONLY
    return {
        "request_code": sr.code,
        "order_code": order.code if order else None,
        "service_type": sr.service_type,
        "request_status": sr.status,
        "order_status": order.status if order else None,
        "service_status": public_service_status,
        "milestones": milestones,
        "support_contact": {
            "company": "Công ty TNHH Vận Tải & Kho Bãi SmartLogi",
            "hotline": "1900-6868",
            "email": "cskh@smartlogi.vn",
        },
    }
