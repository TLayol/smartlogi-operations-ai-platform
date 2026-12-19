from __future__ import annotations

from datetime import date, datetime, time, timezone
from typing import Any, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import VN_TZ
from app.database import critical_section
from app.models import (
    CodeSequence,
    Payment,
    Quote,
    ServiceOrder,
    Surcharge,
    WarehouseDocument,
    WarehouseDocumentLine,
    WarehouseLotLine,
)


def ensure_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def vn_now() -> datetime:
    return datetime.now(VN_TZ)


def vn_today() -> date:
    return vn_now().date()


def next_code(db: Session, prefix: str, pad: int = 4) -> str:
    """Generates unique immutable system codes (BR-01)."""
    with critical_section(db, "sequence", pg_key=9001):
        seq = db.get(CodeSequence, prefix)
        if not seq:
            seq = CodeSequence(prefix=prefix, current_value=1)
            db.add(seq)
        else:
            seq.current_value += 1
        db.flush()
        return f"{prefix}-{seq.current_value:0{pad}d}"


def check_version(entity_version: int, provided_version: Optional[int], label: str = "Hồ sơ") -> None:
    if provided_version is not None and entity_version != provided_version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={
                "error_code": "OPTIMISTIC_LOCK_CONFLICT",
                "message": f"{label} đã được người khác cập nhật (phiên bản hiện tại: {entity_version}). Vui lòng tải lại dữ liệu trước khi lưu.",
                "current_version": entity_version,
            },
        )


def is_quote_expired(quote: Quote) -> bool:
    """BR-04: Quote valid_until runs until 23:59:59 Asia/Ho_Chi_Minh."""
    end_of_day_vn = datetime.combine(quote.valid_until, time(23, 59, 59), tzinfo=VN_TZ)
    return vn_now() > end_of_day_vn


def quote_display_status(quote: Quote) -> str:
    if quote.status == "SENT" and is_quote_expired(quote):
        return "EXPIRED"
    return quote.status


def compute_order_financials(db: Session, order: ServiceOrder) -> dict[str, Any]:
    """BR-13, BR-14, PAY-01, PAY-04 deterministic VND calculations."""
    approved_surcharges = (
        db.execute(
            select(func.coalesce(func.sum(Surcharge.amount_vnd), 0)).where(
                Surcharge.order_id == order.id, Surcharge.status == "APPROVED"
            )
        ).scalar_one()
        or 0
    )
    pending_surcharges = (
        db.execute(
            select(func.count(Surcharge.id)).where(
                Surcharge.order_id == order.id, Surcharge.status == "PENDING"
            )
        ).scalar_one()
        or 0
    )

    total_receipts = (
        db.execute(
            select(func.coalesce(func.sum(Payment.amount_vnd), 0)).where(
                Payment.order_id == order.id,
                Payment.record_type == "RECEIPT",
            )
        ).scalar_one()
        or 0
    )
    total_reversals = (
        db.execute(
            select(func.coalesce(func.sum(Payment.amount_vnd), 0)).where(
                Payment.order_id == order.id,
                Payment.record_type == "REVERSAL",
            )
        ).scalar_one()
        or 0
    )

    total_collected = int(total_receipts) - int(total_reversals)
    if order.status == "CANCELLED":
        effective_receivable = 0
        remaining = 0
        payment_status = "NOT_APPLICABLE"
        is_overdue = False
    else:
        effective_receivable = int(order.quoted_total_vnd) + int(approved_surcharges)
        remaining = max(0, effective_receivable - total_collected)
        if total_collected <= 0:
            payment_status = "UNPAID"
        elif total_collected < effective_receivable:
            payment_status = "PARTIALLY_PAID"
        else:
            payment_status = "PAID"
        # NEG-20: overdue strictly when today_vn > payment_due_date and remaining > 0
        is_overdue = (vn_today() > order.payment_due_date) and (remaining > 0)

    return {
        "quoted_total_vnd": int(order.quoted_total_vnd),
        "approved_surcharges_vnd": int(approved_surcharges),
        "pending_surcharges_count": int(pending_surcharges),
        "total_receivable_vnd": int(effective_receivable),
        "total_collected_vnd": int(total_collected),
        "remaining_vnd": int(remaining),
        "payment_status": payment_status,
        "payment_due_date": order.payment_due_date.isoformat(),
        "is_overdue": is_overdue,
    }


def compute_lot_line_stocks(db: Session, lot_id: int) -> dict[int, dict[str, Any]]:
    """BR-11, BR-12: stock = posted_in - posted_out - posted_adj_in_reduce + posted_adj_out_restore."""
    lot_lines = db.execute(select(WarehouseLotLine).where(WarehouseLotLine.lot_id == lot_id)).scalars().all()
    stats: dict[int, dict[str, Any]] = {}
    for ll in lot_lines:
        stats[ll.id] = {
            "lot_line_id": ll.id,
            "item_code": ll.item_code,
            "item_name": ll.item_name,
            "unit_code": ll.unit_code,
            "unit_name": ll.unit_name_snapshot,
            "expected_qty": ll.expected_qty,
            "weight_kg": ll.weight_kg,
            "total_in": 0,
            "total_out": 0,
            "adj_in_reduce": 0,
            "adj_out_restore": 0,
            "current_stock": 0,
            "has_posted_txn": False,
        }

    rows = db.execute(
        select(WarehouseDocument.doc_type, WarehouseDocumentLine.lot_line_id, WarehouseDocumentLine.quantity)
        .join(WarehouseDocumentLine, WarehouseDocumentLine.document_id == WarehouseDocument.id)
        .where(WarehouseDocument.lot_id == lot_id, WarehouseDocument.status == "POSTED")
    ).all()

    for doc_type, lot_line_id, qty in rows:
        if lot_line_id not in stats:
            continue
        s = stats[lot_line_id]
        s["has_posted_txn"] = True
        if doc_type == "INBOUND":
            s["total_in"] += qty
        elif doc_type == "OUTBOUND":
            s["total_out"] += qty
        elif doc_type == "ADJUSTMENT_IN_REDUCE":
            s["adj_in_reduce"] += qty
        elif doc_type == "ADJUSTMENT_OUT_RESTORE":
            s["adj_out_restore"] += qty

    for s in stats.values():
        s["current_stock"] = s["total_in"] - s["total_out"] - s["adj_in_reduce"] + s["adj_out_restore"]
    return stats
