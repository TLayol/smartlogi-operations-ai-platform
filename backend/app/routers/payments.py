from __future__ import annotations

from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import critical_section, get_db
from app.models import Payment, ServiceOrder, User, utcnow
from app.schemas import OrderDueDateUpdateIn, PaymentCreateIn, PaymentReverseIn
from app.security import require_roles, sanitize_plain_text
from app.services.audit import log_audit
from app.services.common import compute_order_financials, ensure_utc, next_code, vn_now
from app.services.idempotency import get_idempotent_response, save_idempotent_response

router = APIRouter(prefix="/api/v1/payments", tags=["Payment Tracking (PAY-01..04)"])


def _serialize_payment(p: Payment) -> dict:
    return {
        "id": p.id,
        "code": p.code,
        "order_id": p.order_id,
        "record_type": p.record_type,
        "status": p.status,
        "amount_vnd": int(p.amount_vnd),
        "paid_at": ensure_utc(p.paid_at).isoformat(),
        "method": p.method,
        "bank_reference": p.bank_reference,
        "note": p.note,
        "reversed_payment_id": p.reversed_payment_id,
        "reversal_reason": p.reversal_reason,
        "created_at": ensure_utc(p.created_at).isoformat(),
    }


@router.get("/receivables")
def list_receivables(
    search: Optional[str] = None,
    service_type: Optional[str] = None,
    payment_status: Optional[str] = None,
    overdue_only: bool = False,
    include_cancelled: bool = False,
    _user: User = Depends(require_roles("FIN", "MGR", "SAL")),
    db: Session = Depends(get_db),
):
    """PAY-01 & PAY-04: Receivable list & exact summary matching active filters (excludes CANCELLED from totals)."""
    q = select(ServiceOrder).order_by(ServiceOrder.id.desc())
    if search:
        q = q.where(ServiceOrder.code.ilike(f"%{search.strip()}%"))
    if service_type:
        q = q.where(ServiceOrder.service_type == service_type.upper())
    if not include_cancelled:
        q = q.where(ServiceOrder.status != "CANCELLED")

    orders = db.execute(q).scalars().all()
    rows = []
    sum_receivable = 0
    sum_collected = 0
    sum_remaining = 0

    for o in orders:
        fin = compute_order_financials(db, o)
        if payment_status and fin["payment_status"] != payment_status.upper():
            continue
        if overdue_only and not fin["is_overdue"]:
            continue
        payments = db.execute(select(Payment).where(Payment.order_id == o.id).order_by(Payment.id.asc())).scalars().all()
        rows.append({
            "order_id": o.id,
            "order_code": o.code,
            "customer_name": o.customer.name if o.customer else None,
            "service_type": o.service_type,
            "order_status": o.status,
            "financials": fin,
            "payments": [_serialize_payment(p) for p in payments],
        })
        if o.status != "CANCELLED":
            sum_receivable += fin["total_receivable_vnd"]
            sum_collected += fin["total_collected_vnd"]
            sum_remaining += fin["remaining_vnd"]

    return {
        "summary": {
            "orders_count": len(rows),
            "total_receivable_vnd": sum_receivable,
            "total_collected_vnd": sum_collected,
            "total_remaining_vnd": sum_remaining,
        },
        "items": rows,
    }


@router.post("/receipts", status_code=201)
def record_payment_receipt(
    payload: PaymentCreateIn,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    user: User = Depends(require_roles("FIN")),
    db: Session = Depends(get_db),
):
    """PAY-02 / BR-13 / BR-14 / NEG-17: Record positive VND receipt with overpayment lock, bank-ref dedup & idempotency."""
    cached = get_idempotent_response(db, f"pay_receipt:{payload.order_id}", idempotency_key)
    if cached:
        return cached[1]

    with critical_section(db, "payment", pg_key=5001):
        order = db.get(ServiceOrder, payload.order_id)
        if not order:
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy đơn dịch vụ."})
        if order.status == "CANCELLED":
            raise HTTPException(status_code=409, detail={"error_code": "ORDER_CANCELLED", "message": "Không ghi nhận thu tiền cho đơn đã hủy (PAY-02)."})

        paid_at_utc = ensure_utc(payload.paid_at)
        if paid_at_utc > utcnow() + timedelta(minutes=2):
            raise HTTPException(status_code=422, detail={"error_code": "FUTURE_TIMESTAMP", "message": "Thời điểm thu tiền thực tế không được ở tương lai."})

        # Duplicate bank reference check on same order (PAY-02)
        ref_clean = payload.bank_reference.strip() if payload.bank_reference else None
        if ref_clean:
            dup = db.execute(
                select(Payment).where(
                    Payment.order_id == order.id,
                    Payment.record_type == "RECEIPT",
                    Payment.status == "POSTED",
                    Payment.bank_reference == ref_clean,
                )
            ).scalar_one_or_none()
            if dup:
                raise HTTPException(
                    status_code=409,
                    detail={"error_code": "DUPLICATE_BANK_REFERENCE", "message": f"Mã tham chiếu chuyển khoản '{ref_clean}' đã được dùng trên giao dịch {dup.code}.", "existing_payment_code": dup.code},
                )

        fin = compute_order_financials(db, order)
        if payload.amount_vnd > fin["remaining_vnd"]:
            raise HTTPException(
                status_code=409,
                detail={
                    "error_code": "OVERPAYMENT_FORBIDDEN",
                    "message": f"Số tiền thu ({payload.amount_vnd:,} VND) vượt quá số còn phải thu ({fin['remaining_vnd']:,} VND) (BR-13/NEG-17).",
                    "remaining_vnd": fin["remaining_vnd"],
                },
            )

        p = Payment(
            code=next_code(db, f"PAY-{vn_now().year}"),
            order_id=order.id,
            record_type="RECEIPT",
            status="POSTED",
            amount_vnd=int(payload.amount_vnd),
            paid_at=paid_at_utc,
            method=payload.method,
            bank_reference=ref_clean,
            note=sanitize_plain_text(payload.note),
            evidence_attachment_id=payload.evidence_attachment_id,
            created_by_id=user.id,
        )
        db.add(p)
        db.flush()
        new_fin = compute_order_financials(db, order)
        log_audit(db, actor=user, entity_type="Payment", entity_id=p.code, action="RECORD_RECEIPT", after={"order_code": order.code, "amount_vnd": p.amount_vnd, "method": p.method, "payment_status": new_fin["payment_status"]})
        resp = {"payment": _serialize_payment(p), "financials": new_fin}
        save_idempotent_response(db, f"pay_receipt:{payload.order_id}", idempotency_key, 201, resp)
        db.commit()
        return resp


@router.post("/receipts/{payment_id}/reverse", status_code=201)
def reverse_payment_receipt(
    payment_id: int,
    payload: PaymentReverseIn,
    user: User = Depends(require_roles("FIN")),
    db: Session = Depends(get_db),
):
    """PAY-03 / BR-14 / NEG-18: Full reversal of a POSTED receipt max once; never re-opens COMPLETED order."""
    with critical_section(db, "payment", pg_key=5001):
        orig = db.get(Payment, payment_id)
        if not orig:
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy khoản thu."})
        if orig.record_type != "RECEIPT":
            raise HTTPException(status_code=409, detail={"error_code": "CANNOT_REVERSE_REVERSAL", "message": "Không được đảo bản ghi đảo (BR-14)."})
        if orig.status == "REVERSED":
            raise HTTPException(status_code=409, detail={"error_code": "ALREADY_REVERSED", "message": "Khoản thu này đã được đảo trước đó; tối đa một lần đảo mỗi khoản (BR-14/NEG-18)."})

        orig.status = "REVERSED"
        rev = Payment(
            code=next_code(db, f"REV-{vn_now().year}"),
            order_id=orig.order_id,
            record_type="REVERSAL",
            status="POSTED",
            amount_vnd=int(orig.amount_vnd),
            paid_at=utcnow(),
            method=orig.method,
            bank_reference=orig.bank_reference,
            reversed_payment_id=orig.id,
            reversal_reason=sanitize_plain_text(payload.reason),
            created_by_id=user.id,
        )
        db.add(rev)
        db.flush()
        order = db.get(ServiceOrder, orig.order_id)
        new_fin = compute_order_financials(db, order)
        log_audit(
            db,
            actor=user,
            entity_type="Payment",
            entity_id=rev.code,
            action="REVERSE_RECEIPT",
            before={"original_code": orig.code, "status": "POSTED"},
            after={"original_status": "REVERSED", "amount_vnd": int(orig.amount_vnd), "payment_status": new_fin["payment_status"]},
            reason=payload.reason,
        )
        db.commit()
        return {"reversal": _serialize_payment(rev), "order_status": order.status, "financials": new_fin}


@router.patch("/orders/{order_id}/due-date")
def update_order_due_date(
    order_id: int,
    payload: OrderDueDateUpdateIn,
    user: User = Depends(require_roles("SAL", "FIN")),
    db: Session = Depends(get_db),
):
    """PAY-04: SAL or FIN can update payment_due_date with audit reason on non-cancelled orders."""
    order = db.get(ServiceOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy đơn dịch vụ."})
    if order.status == "CANCELLED":
        raise HTTPException(status_code=409, detail={"error_code": "ORDER_CANCELLED", "message": "Không sửa ngày đến hạn cho đơn đã hủy."})
    before = {"payment_due_date": order.payment_due_date.isoformat()}
    order.payment_due_date = payload.payment_due_date
    order.version += 1
    log_audit(db, actor=user, entity_type="ServiceOrder", entity_id=order.code, action="UPDATE_DUE_DATE", before=before, after={"payment_due_date": order.payment_due_date.isoformat()}, reason=payload.reason)
    db.commit()
    return {"order_code": order.code, "financials": compute_order_financials(db, order)}
