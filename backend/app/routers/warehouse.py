from __future__ import annotations

from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import critical_section, get_db
from app.models import (
    MasterDataItem,
    ServiceOrder,
    Surcharge,
    TransportTrip,
    User,
    WarehouseDocument,
    WarehouseDocumentLine,
    WarehouseLot,
    WarehouseLotLine,
    utcnow,
)
from app.schemas import (
    LotLineCreateIn,
    LotLineUpdateIn,
    WarehouseAdjustmentDecisionIn,
    WarehouseAdjustmentProposeIn,
    WarehouseCloseIn,
    WarehouseDocCreateIn,
)
from app.security import require_roles, sanitize_plain_text
from app.services.audit import log_audit
from app.services.common import compute_lot_line_stocks, ensure_utc, next_code, vn_now, vn_today

router = APIRouter(prefix="/api/v1/warehouse", tags=["Transshipment Warehouse (WHS-01..06)"])


def _serialize_lot(db: Session, lot: WarehouseLot) -> dict:
    order = db.get(ServiceOrder, lot.order_id)
    stocks = compute_lot_line_stocks(db, lot.id)
    lines_out = list(stocks.values())
    has_stock = any(l["current_stock"] > 0 for l in lines_out)
    age_days: Optional[int] = None
    if lot.first_inbound_at and has_stock:
        first_date = ensure_utc(lot.first_inbound_at).date()
        age_days = max(0, (vn_today() - first_date).days)

    docs = db.execute(select(WarehouseDocument).where(WarehouseDocument.lot_id == lot.id).order_by(WarehouseDocument.id.desc())).scalars().all()
    return {
        "id": lot.id,
        "code": lot.code,
        "order_id": lot.order_id,
        "order_code": order.code if order else None,
        "order_status": order.status if order else None,
        "customer_id": lot.customer_id,
        "status": lot.status,
        "storage_notes": lot.storage_notes,
        "first_inbound_at": ensure_utc(lot.first_inbound_at).isoformat() if lot.first_inbound_at else None,
        "lot_age_days": age_days,
        "lot_age_disclaimer": "Tuổi lô tính theo ngày lịch từ phiếu nhập đầu tiên (không phải tuổi từng kiện hay cơ sở tự tính phí FIFO)." if age_days is not None else None,
        "closed_at": ensure_utc(lot.closed_at).isoformat() if lot.closed_at else None,
        "lines": lines_out,
        "documents": [
            {
                "id": d.id,
                "code": d.code,
                "doc_type": d.doc_type,
                "status": d.status,
                "occurred_at": ensure_utc(d.occurred_at).isoformat(),
                "counterparty_name": d.counterparty_name,
                "destination_or_note": d.destination_or_note,
                "discrepancy_reason": d.discrepancy_reason,
                "linked_transport_order_id": d.linked_transport_order_id,
                "source_document_id": d.source_document_id,
                "approval_note": d.approval_note,
                "lines": [{"lot_line_id": dl.lot_line_id, "quantity": dl.quantity, "condition_note": dl.condition_note} for dl in d.lines],
            }
            for d in docs
        ],
        "version": lot.version,
    }


@router.get("/lots")
def list_lots(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    _user: User = Depends(require_roles("WHS", "SAL", "DSP", "FIN", "MGR")),
    db: Session = Depends(get_db),
):
    q = select(WarehouseLot).order_by(WarehouseLot.id.desc())
    if status_filter:
        q = q.where(WarehouseLot.status == status_filter.upper())
    lots = db.execute(q).scalars().all()
    return {"items": [_serialize_lot(db, lot) for lot in lots]}


@router.get("/lots/{lot_id}")
def get_lot(
    lot_id: int,
    _user: User = Depends(require_roles("WHS", "SAL", "DSP", "FIN", "MGR")),
    db: Session = Depends(get_db),
):
    lot = db.get(WarehouseLot, lot_id)
    if not lot:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy lô hàng."})
    return _serialize_lot(db, lot)


# =============================================================================
# WHS-01: MANAGE LOT LINES
# =============================================================================

@router.post("/lots/{lot_id}/lines", status_code=201)
def add_lot_line(
    lot_id: int,
    payload: LotLineCreateIn,
    user: User = Depends(require_roles("WHS")),
    db: Session = Depends(get_db),
):
    lot = db.get(WarehouseLot, lot_id)
    if not lot:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy lô hàng."})
    if lot.status in ("COMPLETED", "CANCELLED"):
        raise HTTPException(status_code=409, detail={"error_code": "LOT_CLOSED", "message": "Lô đã kết thúc hoặc hủy, không thể thêm dòng hàng."})

    unit = db.execute(
        select(MasterDataItem).where(
            MasterDataItem.category == "COUNT_UNIT",
            MasterDataItem.code == payload.unit_code.strip().upper(),
            MasterDataItem.is_active == True,  # noqa: E712
        )
    ).scalar_one_or_none()
    if not unit:
        raise HTTPException(status_code=422, detail={"error_code": "INVALID_UNIT", "message": "Đơn vị đếm không tồn tại hoặc đã ngừng sử dụng."})

    icode = payload.item_code.strip().upper()
    if db.execute(select(WarehouseLotLine).where(WarehouseLotLine.lot_id == lot.id, WarehouseLotLine.item_code == icode)).scalar_one_or_none():
        raise HTTPException(status_code=409, detail={"error_code": "DUPLICATE_ITEM_CODE", "message": "Mã hàng đã tồn tại trong lô."})

    ll = WarehouseLotLine(
        lot_id=lot.id,
        item_code=icode,
        item_name=payload.item_name,
        unit_code=unit.code,
        unit_name_snapshot=unit.name,
        expected_qty=payload.expected_qty,
        weight_kg=payload.weight_kg,
    )
    db.add(ll)
    db.flush()
    log_audit(db, actor=user, entity_type="WarehouseLot", entity_id=lot.code, action="ADD_LINE", after={"item_code": ll.item_code, "unit_code": ll.unit_code, "expected_qty": ll.expected_qty})
    db.commit()
    return _serialize_lot(db, lot)


@router.patch("/lots/{lot_id}/lines/{line_id}")
def update_lot_line(
    lot_id: int,
    line_id: int,
    payload: LotLineUpdateIn,
    user: User = Depends(require_roles("WHS")),
    db: Session = Depends(get_db),
):
    """WHS-01 / NEG-14: After first POSTED transaction on a line, cannot change item_code or unit_code."""
    lot = db.get(WarehouseLot, lot_id)
    ll = db.get(WarehouseLotLine, line_id)
    if not lot or not ll or ll.lot_id != lot.id:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy dòng hàng trong lô."})

    stocks = compute_lot_line_stocks(db, lot.id)
    has_txn = stocks[ll.id]["has_posted_txn"]
    if has_txn and (
        (payload.item_code is not None and payload.item_code.strip().upper() != ll.item_code)
        or (payload.unit_code is not None and payload.unit_code.strip().upper() != ll.unit_code)
    ):
        raise HTTPException(
            status_code=409,
            detail={"error_code": "LINE_LOCKED_AFTER_TXN", "message": "Sau khi phát sinh giao dịch kho, không được đổi mã hàng hoặc đơn vị đếm của dòng đã dùng (WHS-01/NEG-14)."},
        )

    if payload.item_code is not None:
        ll.item_code = payload.item_code.strip().upper()
    if payload.item_name is not None:
        ll.item_name = payload.item_name.strip()
    if payload.unit_code is not None:
        unit = db.execute(select(MasterDataItem).where(MasterDataItem.category == "COUNT_UNIT", MasterDataItem.code == payload.unit_code.strip().upper(), MasterDataItem.is_active == True)).scalar_one_or_none()  # noqa: E712
        if not unit:
            raise HTTPException(status_code=422, detail={"error_code": "INVALID_UNIT", "message": "Đơn vị đếm không hợp lệ."})
        ll.unit_code = unit.code
        ll.unit_name_snapshot = unit.name
    if payload.expected_qty is not None:
        ll.expected_qty = payload.expected_qty
    if payload.weight_kg is not None:
        ll.weight_kg = payload.weight_kg

    log_audit(db, actor=user, entity_type="WarehouseLot", entity_id=lot.code, action="UPDATE_LINE", after={"line_id": ll.id})
    db.commit()
    return _serialize_lot(db, lot)


# =============================================================================
# WHS-02 & WHS-03 & WHS-04: INBOUND & OUTBOUND DOCUMENTS
# =============================================================================

@router.post("/lots/{lot_id}/documents", status_code=201)
def create_warehouse_doc_draft(
    lot_id: int,
    payload: WarehouseDocCreateIn,
    user: User = Depends(require_roles("WHS")),
    db: Session = Depends(get_db),
):
    """WHS-02/03/04: Create DRAFT inbound or outbound document (does NOT alter stock until POSTED)."""
    lot = db.get(WarehouseLot, lot_id)
    if not lot:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy lô hàng."})
    if lot.status in ("COMPLETED", "CANCELLED"):
        raise HTTPException(status_code=409, detail={"error_code": "LOT_CLOSED", "message": "Không lập phiếu cho đơn kho đã COMPLETED hoặc CANCELLED."})

    occ = ensure_utc(payload.occurred_at)
    if occ > utcnow() + timedelta(minutes=2):
        raise HTTPException(status_code=422, detail={"error_code": "FUTURE_TIMESTAMP", "message": "Thời điểm chứng từ không được ở tương lai."})

    # Validate lines belong to THIS lot (WHS-03) and prevent duplicate lot_line_id
    valid_line_ids = {ll.id for ll in lot.lines}
    seen_line_ids: set[int] = set()
    for ln in payload.lines:
        if ln.lot_line_id not in valid_line_ids:
            raise HTTPException(status_code=422, detail={"error_code": "CROSS_LOT_LINE_FORBIDDEN", "message": f"Dòng hàng ID {ln.lot_line_id} không thuộc lô {lot.code} (WHS-03)."})
        if ln.lot_line_id in seen_line_ids:
            raise HTTPException(status_code=422, detail={"error_code": "DUPLICATE_LOT_LINE", "message": f"Dòng hàng ID {ln.lot_line_id} bị lặp trong cùng một phiếu kho. Hãy gộp số lượng vào một dòng duy nhất."})
        seen_line_ids.add(ln.lot_line_id)

    # Validate optional linked transport order on OUTBOUND (WHS-04 / NEG-14)
    linked_tid = None
    if payload.linked_transport_order_id is not None:
        if payload.doc_type != "OUTBOUND":
            raise HTTPException(status_code=422, detail={"error_code": "INVALID_LINK", "message": "Chỉ phiếu xuất kho mới liên kết với đơn vận tải."})
        t_order = db.get(ServiceOrder, payload.linked_transport_order_id)
        if not t_order or t_order.service_type != "TRANSPORT" or t_order.status == "CANCELLED":
            raise HTTPException(status_code=422, detail={"error_code": "INVALID_TRANSPORT_ORDER", "message": "Đơn vận tải liên kết không hợp lệ hoặc đã hủy (WHS-04)."})
        if t_order.customer_id != lot.customer_id:
            raise HTTPException(status_code=409, detail={"error_code": "CUSTOMER_MISMATCH", "message": "Không được gắn phiếu xuất với đơn vận tải của khách hàng khác (WHS-04/NEG-14)."})
        trip = db.execute(select(TransportTrip).where(TransportTrip.order_id == t_order.id)).scalar_one_or_none()
        if not trip or ("kho" not in trip.pickup_address.lower() and "warehouse" not in trip.pickup_address.lower()):
            raise HTTPException(status_code=422, detail={"error_code": "PICKUP_NOT_WAREHOUSE", "message": "Đơn vận tải liên kết phải có điểm lấy hàng tại kho trung chuyển (WHS-04)."})
        linked_tid = t_order.id

    doc = WarehouseDocument(
        code=next_code(db, f"WHD-{vn_now().year}"),
        lot_id=lot.id,
        doc_type=payload.doc_type,
        status="DRAFT",
        occurred_at=occ,
        counterparty_name=sanitize_plain_text(payload.counterparty_name) or "",
        destination_or_note=sanitize_plain_text(payload.destination_or_note),
        discrepancy_reason=sanitize_plain_text(payload.discrepancy_reason),
        linked_transport_order_id=linked_tid,
        evidence_attachment_id=payload.evidence_attachment_id,
        created_by_id=user.id,
    )
    for ln in payload.lines:
        doc.lines.append(WarehouseDocumentLine(lot_line_id=ln.lot_line_id, quantity=ln.quantity, condition_note=sanitize_plain_text(ln.condition_note)))

    db.add(doc)
    db.flush()
    log_audit(db, actor=user, entity_type="WarehouseDocument", entity_id=doc.code, action="CREATE_DRAFT", after={"doc_type": doc.doc_type, "lot_code": lot.code})
    db.commit()
    return _serialize_lot(db, lot)


@router.post("/documents/{doc_id}/post")
def post_warehouse_document(
    doc_id: int,
    user: User = Depends(require_roles("WHS")),
    db: Session = Depends(get_db),
):
    """WHS-02/03 / BR-11 / NEG-12: Atomically post DRAFT doc; concurrent outbound strictly blocks negative stock."""
    with critical_section(db, "warehouse_stock", pg_key=4001):
        doc = db.get(WarehouseDocument, doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy phiếu kho."})
        if doc.doc_type not in ("INBOUND", "OUTBOUND"):
            raise HTTPException(status_code=409, detail={"error_code": "USE_APPROVAL_FLOW", "message": "Phiếu điều chỉnh phải qua bước duyệt của MGR."})

        lot = db.get(WarehouseLot, doc.lot_id)
        if doc.status == "POSTED":
            return _serialize_lot(db, lot)  # Idempotent re-post (NEG-12)
        if doc.status != "DRAFT":
            raise HTTPException(status_code=409, detail={"error_code": "INVALID_STATE", "message": f"Không thể xác nhận phiếu ở trạng thái {doc.status}."})
        if lot.status in ("COMPLETED", "CANCELLED"):
            raise HTTPException(status_code=409, detail={"error_code": "LOT_CLOSED", "message": "Lô đã đóng hoặc hủy."})

        stocks = compute_lot_line_stocks(db, lot.id)

        if doc.doc_type == "OUTBOUND":
            requested_by_line: dict[int, int] = {}
            for dl in doc.lines:
                requested_by_line[dl.lot_line_id] = requested_by_line.get(dl.lot_line_id, 0) + dl.quantity
            for line_id, total_qty in requested_by_line.items():
                avail = stocks[line_id]["current_stock"]
                if total_qty > avail:
                    raise HTTPException(
                        status_code=409,
                        detail={
                            "error_code": "INSUFFICIENT_STOCK",
                            "message": f"Không đủ tồn để xuất dòng {stocks[line_id]['item_code']} (tồn hiện tại: {avail}, yêu cầu xuất: {total_qty}). Phiếu giữ nguyên DRAFT (BR-11/NEG-12).",
                            "available_stock": avail,
                        },
                    )

        now = utcnow()
        doc.status = "POSTED"
        doc.posted_by_id = user.id
        doc.posted_at = now

        if doc.doc_type == "INBOUND":
            if lot.status == "WAITING_RECEIPT":
                lot.status = "IN_STORAGE"
                lot.first_inbound_at = doc.occurred_at
                order = db.get(ServiceOrder, lot.order_id)
                order.status = "IN_PROGRESS"
                order.version += 1

        log_audit(db, actor=user, entity_type="WarehouseDocument", entity_id=doc.code, action="POST", after={"doc_type": doc.doc_type, "lot_code": lot.code})
        db.commit()
        return _serialize_lot(db, lot)


@router.post("/documents/{doc_id}/cancel")
def cancel_warehouse_draft(
    doc_id: int,
    user: User = Depends(require_roles("WHS")),
    db: Session = Depends(get_db),
):
    doc = db.get(WarehouseDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy phiếu kho."})
    if doc.status != "DRAFT":
        raise HTTPException(status_code=409, detail={"error_code": "CANNOT_CANCEL_POSTED", "message": "Chỉ được hủy phiếu ở trạng thái DRAFT; phiếu POSTED phải lập điều chỉnh (BR-11)."})
    doc.status = "CANCELLED"
    log_audit(db, actor=user, entity_type="WarehouseDocument", entity_id=doc.code, action="CANCEL_DRAFT")
    db.commit()
    return _serialize_lot(db, db.get(WarehouseLot, doc.lot_id))


# =============================================================================
# WHS-05: ADJUSTMENT DOCUMENTS (BR-12, NEG-13)
# =============================================================================

@router.post("/lots/{lot_id}/adjustments", status_code=201)
def propose_adjustment(
    lot_id: int,
    payload: WarehouseAdjustmentProposeIn,
    user: User = Depends(require_roles("WHS")),
    db: Session = Depends(get_db),
):
    """WHS-05: Propose reduction on POSTED INBOUND or restoration on POSTED OUTBOUND (pending MGR)."""
    lot = db.get(WarehouseLot, lot_id)
    if not lot:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy lô hàng."})
    order = db.get(ServiceOrder, lot.order_id)
    if order.status != "IN_PROGRESS":
        raise HTTPException(status_code=409, detail={"error_code": "ORDER_NOT_IN_PROGRESS", "message": "Chỉ được điều chỉnh phiếu của đơn kho đang IN_PROGRESS (WHS-05)."})

    src_doc = db.get(WarehouseDocument, payload.source_document_id)
    if not src_doc or src_doc.lot_id != lot.id or src_doc.status != "POSTED" or src_doc.doc_type not in ("INBOUND", "OUTBOUND"):
        raise HTTPException(status_code=422, detail={"error_code": "INVALID_SOURCE_DOC", "message": "Chứng từ nguồn không hợp lệ hoặc chưa POSTED."})

    src_line = next((dl for dl in src_doc.lines if dl.lot_line_id == payload.lot_line_id), None)
    if not src_line:
        raise HTTPException(status_code=422, detail={"error_code": "SOURCE_LINE_NOT_FOUND", "message": "Dòng hàng không tồn tại trên phiếu nguồn."})

    adj_type = "ADJUSTMENT_IN_REDUCE" if src_doc.doc_type == "INBOUND" else "ADJUSTMENT_OUT_RESTORE"
    doc = WarehouseDocument(
        code=next_code(db, f"WHA-{vn_now().year}"),
        lot_id=lot.id,
        doc_type=adj_type,
        status="PENDING_APPROVAL",
        occurred_at=utcnow(),
        counterparty_name=user.display_name,
        discrepancy_reason=sanitize_plain_text(payload.reason),
        source_document_id=src_doc.id,
        evidence_attachment_id=payload.evidence_attachment_id,
        created_by_id=user.id,
    )
    doc.lines.append(WarehouseDocumentLine(lot_line_id=payload.lot_line_id, quantity=payload.quantity))
    db.add(doc)
    db.flush()
    log_audit(db, actor=user, entity_type="WarehouseDocument", entity_id=doc.code, action="PROPOSE_ADJUSTMENT", after={"adj_type": adj_type, "source_doc": src_doc.code, "quantity": payload.quantity}, reason=payload.reason)
    db.commit()
    return _serialize_lot(db, lot)


@router.post("/adjustments/{doc_id}/decide")
def decide_adjustment(
    doc_id: int,
    payload: WarehouseAdjustmentDecisionIn,
    mgr: User = Depends(require_roles("MGR")),
    db: Session = Depends(get_db),
):
    """WHS-05 / BR-12 / NEG-13: MGR approves/rejects adjustment; strictly validates stock & remaining source adjustable qty."""
    with critical_section(db, "warehouse_stock", pg_key=4001):
        doc = db.get(WarehouseDocument, doc_id)
        if not doc or doc.doc_type not in ("ADJUSTMENT_IN_REDUCE", "ADJUSTMENT_OUT_RESTORE"):
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy phiếu điều chỉnh."})
        lot = db.get(WarehouseLot, doc.lot_id)

        if doc.status != "PENDING_APPROVAL":
            if (payload.decision == "APPROVED" and doc.status == "POSTED") or (payload.decision == "REJECTED" and doc.status == "REJECTED"):
                return _serialize_lot(db, lot)  # Idempotent repeat (WHS-05)
            raise HTTPException(status_code=409, detail={"error_code": "ALREADY_DECIDED", "message": f"Phiếu điều chỉnh đã xử lý ({doc.status})."})

        if payload.decision == "REJECTED":
            doc.status = "REJECTED"
            doc.approved_by_id = mgr.id
            doc.approval_note = sanitize_plain_text(payload.approval_note)
            log_audit(db, actor=mgr, entity_type="WarehouseDocument", entity_id=doc.code, action="REJECT_ADJUSTMENT", reason=payload.approval_note)
            db.commit()
            return _serialize_lot(db, lot)

        # APPROVED: Re-check BR-12 constraints
        src_doc = db.get(WarehouseDocument, doc.source_document_id)
        adj_line = doc.lines[0]
        src_line = next(dl for dl in src_doc.lines if dl.lot_line_id == adj_line.lot_line_id)

        already_adjusted = (
            db.execute(
                select(func.coalesce(func.sum(WarehouseDocumentLine.quantity), 0))
                .join(WarehouseDocument, WarehouseDocument.id == WarehouseDocumentLine.document_id)
                .where(
                    WarehouseDocument.source_document_id == src_doc.id,
                    WarehouseDocument.status == "POSTED",
                    WarehouseDocumentLine.lot_line_id == adj_line.lot_line_id,
                )
            ).scalar_one()
            or 0
        )
        remaining_adjustable = src_line.quantity - int(already_adjusted)
        if adj_line.quantity > remaining_adjustable:
            raise HTTPException(
                status_code=409,
                detail={"error_code": "EXCEEDS_SOURCE_QTY", "message": f"Lượng điều chỉnh ({adj_line.quantity}) vượt quá phần còn được điều chỉnh của phiếu nguồn ({remaining_adjustable}) (BR-12)."},
            )

        if doc.doc_type == "ADJUSTMENT_IN_REDUCE":
            stocks = compute_lot_line_stocks(db, lot.id)
            cur_stock = stocks[adj_line.lot_line_id]["current_stock"]
            if adj_line.quantity > cur_stock:
                raise HTTPException(
                    status_code=409,
                    detail={"error_code": "STOCK_BELOW_OUTBOUND", "message": f"Không thể điều chỉnh giảm nhập {adj_line.quantity} khi tồn hiện tại chỉ còn {cur_stock} (không giảm dưới lượng đã xuất - BR-12/NEG-13)."},
                )

        doc.status = "POSTED"
        doc.posted_at = utcnow()
        doc.posted_by_id = mgr.id
        doc.approved_by_id = mgr.id
        doc.approval_note = sanitize_plain_text(payload.approval_note)
        log_audit(db, actor=mgr, entity_type="WarehouseDocument", entity_id=doc.code, action="APPROVE_ADJUSTMENT", after={"quantity": adj_line.quantity}, reason=payload.approval_note)
        db.commit()
        return _serialize_lot(db, lot)


# =============================================================================
# WHS-06: CLOSE WAREHOUSE SERVICE (NEG-15)
# =============================================================================

@router.post("/lots/{lot_id}/close")
def close_warehouse_lot(
    lot_id: int,
    payload: WarehouseCloseIn,
    user: User = Depends(require_roles("WHS")),
    db: Session = Depends(get_db),
):
    """WHS-06 / NEG-15: Close lot/order to COMPLETED ONLY when IN_STORAGE, all stock == 0, no DRAFT/PENDING docs or surcharges."""
    lot = db.get(WarehouseLot, lot_id)
    if not lot:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy lô hàng."})
    if lot.status == "COMPLETED":
        return _serialize_lot(db, lot)
    if lot.status != "IN_STORAGE":
        raise HTTPException(status_code=409, detail={"error_code": "INVALID_STATE", "message": "Chỉ lô IN_STORAGE mới được chốt kết thúc (WHS-06)."})
    if not payload.confirm_no_more_inbound:
        raise HTTPException(status_code=422, detail={"error_code": "CONFIRMATION_REQUIRED", "message": "Nhân viên kho phải xác nhận không còn đợt nhận hàng tiếp theo (WHS-06)."})

    stocks = compute_lot_line_stocks(db, lot.id)
    non_zero = [s["item_code"] for s in stocks.values() if s["current_stock"] != 0]
    if non_zero:
        raise HTTPException(status_code=409, detail={"error_code": "NON_ZERO_STOCK", "message": f"Chưa thể đóng đơn kho vì còn tồn ở các dòng: {', '.join(non_zero)} (WHS-06)."})

    pending_docs = db.execute(
        select(WarehouseDocument).where(WarehouseDocument.lot_id == lot.id, WarehouseDocument.status.in_(("DRAFT", "PENDING_APPROVAL")))
    ).scalars().all()
    if pending_docs:
        raise HTTPException(status_code=409, detail={"error_code": "PENDING_DOCUMENTS", "message": f"Còn {len(pending_docs)} phiếu DRAFT hoặc điều chỉnh chờ duyệt chưa xử lý (WHS-06/NEG-15)."})

    pending_sur = db.execute(select(Surcharge).where(Surcharge.order_id == lot.order_id, Surcharge.status == "PENDING")).scalars().all()
    if pending_sur:
        raise HTTPException(status_code=409, detail={"error_code": "PENDING_SURCHARGES", "message": "Còn đề nghị phụ phí PENDING chưa xử lý (WHS-06/NEG-15)."})

    now = utcnow()
    lot.status = "COMPLETED"
    lot.closed_at = now
    lot.closed_by_id = user.id
    lot.version += 1

    order = db.get(ServiceOrder, lot.order_id)
    order.status = "COMPLETED"
    order.completed_at = now
    order.version += 1

    log_audit(db, actor=user, entity_type="WarehouseLot", entity_id=lot.code, action="CLOSE_LOT", reason=payload.note)
    db.commit()
    return _serialize_lot(db, lot)
