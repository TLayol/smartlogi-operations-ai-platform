from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import critical_section, get_db
from app.models import (
    Attachment,
    RentalRecord,
    ResourceBooking,
    ServiceOrder,
    Surcharge,
    User,
    Vehicle,
    utcnow,
)
from app.schemas import (
    RentalHandoverIn,
    RentalReserveIn,
    RentalReturnIn,
    RentalUnreserveIn,
)
from app.security import require_roles, sanitize_plain_text
from app.services.audit import log_audit
from app.services.booking_engine import (
    check_resource_in_use_elsewhere,
    find_conflicting_bookings,
    reserve_resources,
)
from app.services.common import ensure_utc

router = APIRouter(prefix="/api/v1/rental", tags=["Vehicle Rental (RNT-01..05)"])


def _serialize_rental(db: Session, r: RentalRecord) -> dict:
    order = db.get(ServiceOrder, r.order_id)
    v = db.get(Vehicle, r.vehicle_id) if r.vehicle_id else None
    now_utc = utcnow()
    is_overdue = bool(r.status == "HANDED_OVER" and r.planned_end and ensure_utc(r.planned_end) < now_utc)
    return {
        "id": r.id,
        "code": r.code,
        "order_id": r.order_id,
        "order_code": order.code if order else None,
        "order_status": order.status if order else None,
        "status": r.status,
        "is_overdue": is_overdue,
        "requested_vehicle_type": r.requested_vehicle_type,
        "requested_min_capacity_kg": r.requested_min_capacity_kg,
        "purpose": r.purpose,
        "planned_start": ensure_utc(r.planned_start).isoformat() if r.planned_start else None,
        "planned_end": ensure_utc(r.planned_end).isoformat() if r.planned_end else None,
        "vehicle": {"id": v.id, "plate_number": v.plate_number, "capacity_kg": v.capacity_kg, "status": v.status} if v else None,
        "handover": {
            "at": ensure_utc(r.handover_at).isoformat() if r.handover_at else None,
            "receiver_name": r.handover_receiver_name,
            "km": r.handover_km,
            "fuel_note": r.handover_fuel_note,
            "body_condition": r.handover_body_condition,
            "accessories": r.handover_accessories,
            "attachment_ids": [int(x) for x in (r.handover_attachment_ids_csv or "").split(",") if x.strip()],
        } if r.handover_at else None,
        "return_report": {
            "at": ensure_utc(r.return_at).isoformat() if r.return_at else None,
            "return_person_name": r.return_person_name,
            "km": r.return_km,
            "fuel_note": r.return_fuel_note,
            "body_condition": r.return_body_condition,
            "accessories": r.return_accessories,
            "attachment_ids": [int(x) for x in (r.return_attachment_ids_csv or "").split(",") if x.strip()],
            "late_minutes": r.late_minutes,
        } if r.return_at else None,
        "completed_at": ensure_utc(r.completed_at).isoformat() if r.completed_at else None,
        "version": r.version,
    }


@router.get("/records")
def list_rentals(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    _user: User = Depends(require_roles("DSP", "SAL", "MGR")),
    db: Session = Depends(get_db),
):
    q = select(RentalRecord).order_by(RentalRecord.id.desc())
    if status_filter:
        q = q.where(RentalRecord.status == status_filter.upper())
    items = db.execute(q).scalars().all()
    return {"items": [_serialize_rental(db, r) for r in items]}


@router.get("/available-vehicles")
def find_available_vehicles(
    start_time: datetime,
    end_time: datetime,
    vehicle_type_code: Optional[str] = None,
    min_capacity_kg: Optional[float] = None,
    _user: User = Depends(require_roles("DSP", "SAL", "MGR")),
    db: Session = Depends(get_db),
):
    """RNT-01: Search ACTIVE vehicles that satisfy capacity/type and have NO overlapping Transport/Rental bookings."""
    q = select(Vehicle).where(Vehicle.status == "ACTIVE")
    if vehicle_type_code:
        q = q.where(Vehicle.vehicle_type_code == vehicle_type_code.strip().upper())
    if min_capacity_kg:
        q = q.where(Vehicle.capacity_kg >= min_capacity_kg)
    candidates = db.execute(q.order_by(Vehicle.capacity_kg.asc())).scalars().all()
    available = []
    for v in candidates:
        conflicts = find_conflicting_bookings(db, vehicle_id=v.id, driver_id=None, start_time=start_time, end_time=end_time)
        if not conflicts:
            available.append({
                "id": v.id,
                "plate_number": v.plate_number,
                "vehicle_type_code": v.vehicle_type_code,
                "capacity_kg": v.capacity_kg,
                "description": v.description,
            })
    return {"items": available}


@router.post("/records/{rental_id}/reserve")
def reserve_rental_vehicle(
    rental_id: int,
    payload: RentalReserveIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    """RNT-01 / RNT-02 / NEG-06/07/08: Reserve or change reserved vehicle before handover."""
    r = db.get(RentalRecord, rental_id)
    if not r:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy hồ sơ thuê xe."})
    if r.status not in ("UNASSIGNED", "RESERVED"):
        raise HTTPException(status_code=409, detail={"error_code": "INVALID_STATE", "message": f"Chỉ được giữ hoặc đổi xe trước bàn giao (hiện tại: {r.status})."})
    if r.status == "RESERVED" and (not payload.reason or not payload.reason.strip()):
        raise HTTPException(status_code=422, detail={"error_code": "REASON_REQUIRED", "message": "Đổi xe/khung giờ thuê cần nhập lý do và ghi chú trao đổi với khách (RNT-02)."})

    booking = reserve_resources(
        db,
        vehicle_id=payload.vehicle_id,
        driver_id=None,
        source_type="RENTAL",
        source_id=r.id,
        order_id=r.order_id,
        start_time=payload.start_time,
        end_time=payload.end_time,
        required_capacity_kg=r.requested_min_capacity_kg,
        replace_booking_id=r.active_booking_id,
    )
    before = {"status": r.status, "vehicle_id": r.vehicle_id}
    r.vehicle_id = payload.vehicle_id
    r.planned_start = booking.start_time
    r.planned_end = booking.end_time
    r.active_booking_id = booking.id
    r.status = "RESERVED"
    r.version += 1
    log_audit(db, actor=user, entity_type="RentalRecord", entity_id=r.code, action="RESERVE", before=before, after={"status": "RESERVED", "vehicle_id": r.vehicle_id, "booking_id": booking.id}, reason=payload.reason)
    db.commit()
    return _serialize_rental(db, r)


@router.post("/records/{rental_id}/unreserve")
def unreserve_rental_vehicle(
    rental_id: int,
    payload: RentalUnreserveIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    """RNT-02: Release reservation back to UNASSIGNED (does NOT cancel order)."""
    r = db.get(RentalRecord, rental_id)
    if not r:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy hồ sơ thuê xe."})
    if r.status != "RESERVED":
        raise HTTPException(status_code=409, detail={"error_code": "INVALID_STATE", "message": "Chỉ bỏ giữ xe khi ở trạng thái RESERVED."})
    if r.active_booking_id:
        b = db.get(ResourceBooking, r.active_booking_id)
        if b and b.status == "HELD":
            b.status = "CANCELLED"
    r.vehicle_id = None
    r.active_booking_id = None
    r.status = "UNASSIGNED"
    r.version += 1
    log_audit(db, actor=user, entity_type="RentalRecord", entity_id=r.code, action="UNRESERVE", reason=payload.reason)
    db.commit()
    return _serialize_rental(db, r)


@router.post("/records/{rental_id}/handover")
def handover_vehicle(
    rental_id: int,
    payload: RentalHandoverIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    """RNT-03 / BR-09 / E2E-02: Handover vehicle with evidence; blocks if vehicle is still IN_USE elsewhere."""
    with critical_section(db, "booking", pg_key=2001):
        r = db.get(RentalRecord, rental_id)
        if not r:
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy hồ sơ thuê xe."})
        if r.status == "HANDED_OVER":
            return _serialize_rental(db, r)  # Idempotent repeat (RNT-03)
        if r.status != "RESERVED" or not r.vehicle_id or not r.active_booking_id:
            raise HTTPException(status_code=409, detail={"error_code": "INVALID_TRANSITION", "message": "Chỉ hồ sơ RESERVED mới được lập biên bản bàn giao (RNT-03)."})

        occ = ensure_utc(payload.occurred_at)
        if occ > utcnow() + timedelta(minutes=2):
            raise HTTPException(status_code=422, detail={"error_code": "FUTURE_TIMESTAMP", "message": "Thời gian bàn giao không được ở tương lai."})

        # BR-09 / E2E-02: Block handover if vehicle is physically still IN_USE by another rental/trip!
        blockers = check_resource_in_use_elsewhere(
            db, vehicle_id=r.vehicle_id, driver_id=None, current_booking_id=r.active_booking_id
        )
        if blockers:
            raise HTTPException(
                status_code=409,
                detail={"error_code": "VEHICLE_STILL_IN_USE", "message": "Xe chưa được trả/giải phóng thực tế từ hợp đồng/chuyến trước, không thể bàn giao (BR-09).", "blockers": blockers},
            )

        for aid in payload.attachment_ids:
            if not db.get(Attachment, aid):
                raise HTTPException(status_code=422, detail={"error_code": "ATTACHMENT_NOT_FOUND", "message": f"Không tìm thấy tệp biên bản ID {aid}."})

        b = db.get(ResourceBooking, r.active_booking_id)
        b.status = "IN_USE"
        b.actual_start_time = occ

        r.status = "HANDED_OVER"
        r.handover_at = occ
        r.handover_logged_at = utcnow()
        r.handover_receiver_name = sanitize_plain_text(payload.receiver_name)
        r.handover_km = payload.handover_km
        r.handover_fuel_note = sanitize_plain_text(payload.fuel_note)
        r.handover_body_condition = sanitize_plain_text(payload.body_condition)
        r.handover_accessories = sanitize_plain_text(payload.accessories)
        r.handover_attachment_ids_csv = ",".join(str(x) for x in payload.attachment_ids)
        r.handover_by_id = user.id
        r.version += 1

        order = db.get(ServiceOrder, r.order_id)
        order.status = "IN_PROGRESS"
        order.version += 1

        log_audit(db, actor=user, entity_type="RentalRecord", entity_id=r.code, action="HANDOVER", after={"handover_at": occ.isoformat(), "handover_km": r.handover_km})
        db.commit()
        return _serialize_rental(db, r)


@router.post("/records/{rental_id}/return")
def return_vehicle(
    rental_id: int,
    payload: RentalReturnIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    """RNT-04 / NEG-11 / E2E-02: Return vehicle, validate km & timestamp, compute late minutes (no auto-penalty), release vehicle."""
    with critical_section(db, "booking", pg_key=2001):
        r = db.get(RentalRecord, rental_id)
        if not r:
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy hồ sơ thuê xe."})
        if r.status != "HANDED_OVER":
            raise HTTPException(status_code=409, detail={"error_code": "INVALID_TRANSITION", "message": "Chỉ hồ sơ HANDED_OVER mới được ghi nhận trả xe (RNT-04)."})

        occ = ensure_utc(payload.occurred_at)
        if occ > utcnow() + timedelta(minutes=2):
            raise HTTPException(status_code=422, detail={"error_code": "FUTURE_TIMESTAMP", "message": "Thời điểm trả xe không được ở tương lai (RNT-04)."})
        if r.handover_at and occ < ensure_utc(r.handover_at):
            raise HTTPException(status_code=422, detail={"error_code": "BEFORE_HANDOVER", "message": "Thời điểm trả xe không được trước thời điểm bàn giao (NEG-11)."})
        if r.handover_km is not None and payload.return_km < r.handover_km:
            raise HTTPException(status_code=422, detail={"error_code": "INVALID_KM", "message": f"Số kilomet trả ({payload.return_km:g}) không được nhỏ hơn số kilomet giao ({r.handover_km:g}) (NEG-11)."})

        for aid in payload.attachment_ids:
            if not db.get(Attachment, aid):
                raise HTTPException(status_code=422, detail={"error_code": "ATTACHMENT_NOT_FOUND", "message": f"Không tìm thấy tệp bằng chứng ID {aid}."})

        late_min = 0
        if r.planned_end and occ > ensure_utc(r.planned_end):
            late_min = int((occ - ensure_utc(r.planned_end)).total_seconds() // 60)

        if r.active_booking_id:
            b = db.get(ResourceBooking, r.active_booking_id)
            if b:
                b.status = "RELEASED"
                b.actual_release_time = occ

        r.status = "RETURNED"
        r.return_at = occ
        r.return_logged_at = utcnow()
        r.return_person_name = sanitize_plain_text(payload.return_person_name)
        r.return_km = payload.return_km
        r.return_fuel_note = sanitize_plain_text(payload.fuel_note)
        r.return_body_condition = sanitize_plain_text(payload.body_condition)
        r.return_accessories = sanitize_plain_text(payload.accessories)
        r.return_attachment_ids_csv = ",".join(str(x) for x in payload.attachment_ids)
        r.return_by_id = user.id
        r.late_minutes = late_min
        r.version += 1

        maintenance_warning = None
        if payload.mark_maintenance and r.vehicle_id:
            future_b = db.execute(
                select(ResourceBooking).where(ResourceBooking.vehicle_id == r.vehicle_id, ResourceBooking.status == "HELD")
            ).scalars().all()
            if future_b:
                maintenance_warning = "Xe còn lịch tương lai nên chưa chuyển MAINTENANCE tự động; hãy xử lý lịch trước theo TRN-01."
            else:
                v = db.get(Vehicle, r.vehicle_id)
                if v:
                    v.status = "MAINTENANCE"

        log_audit(db, actor=user, entity_type="RentalRecord", entity_id=r.code, action="RETURNED", after={"return_at": occ.isoformat(), "return_km": r.return_km, "late_minutes": late_min})
        db.commit()
        res = _serialize_rental(db, r)
        res["maintenance_warning"] = maintenance_warning
        return res


@router.post("/records/{rental_id}/complete")
def complete_rental(
    rental_id: int,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    """RNT-05 / E2E-02: RETURNED -> COMPLETED after both reports exist and ZERO PENDING surcharges."""
    r = db.get(RentalRecord, rental_id)
    if not r:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy hồ sơ thuê xe."})
    if r.status == "COMPLETED":
        return _serialize_rental(db, r)
    if r.status != "RETURNED":
        raise HTTPException(status_code=409, detail={"error_code": "INVALID_TRANSITION", "message": "Chỉ hồ sơ RETURNED mới được hoàn tất (RNT-05)."})
    if not r.handover_at or not r.return_at:
        raise HTTPException(status_code=422, detail={"error_code": "REPORTS_INCOMPLETE", "message": "Phải có đủ biên bản bàn giao và biên bản nhận lại xe."})

    pending_sur = db.execute(select(Surcharge).where(Surcharge.order_id == r.order_id, Surcharge.status == "PENDING")).scalars().all()
    if pending_sur:
        raise HTTPException(status_code=409, detail={"error_code": "PENDING_SURCHARGES", "message": "Còn đề nghị phụ phí PENDING chưa được MGR duyệt/từ chối (RNT-05/SAL-08)."})

    now = utcnow()
    r.status = "COMPLETED"
    r.completed_at = now
    r.version += 1

    order = db.get(ServiceOrder, r.order_id)
    order.status = "COMPLETED"
    order.completed_at = now
    order.version += 1

    log_audit(db, actor=user, entity_type="RentalRecord", entity_id=r.code, action="COMPLETED")
    db.commit()
    return _serialize_rental(db, r)
