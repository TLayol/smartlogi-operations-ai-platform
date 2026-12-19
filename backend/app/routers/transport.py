from __future__ import annotations

from datetime import timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import critical_section, get_db
from app.models import (
    Attachment,
    Driver,
    ResourceBooking,
    ServiceOrder,
    Surcharge,
    TransportTrip,
    TripIncident,
    User,
    Vehicle,
    utcnow,
)
from app.schemas import (
    DriverCreateIn,
    DriverUpdateIn,
    TripAssignIn,
    TripCompleteIn,
    TripDeliverIn,
    TripInTransitIn,
    TripIncidentCreateIn,
    TripIncidentResolveIn,
    TripPickupIn,
    VehicleCreateIn,
    VehicleUpdateIn,
)
from app.security import normalize_phone, normalize_plate, require_roles, sanitize_plain_text
from app.services.audit import log_audit
from app.services.booking_engine import (
    check_resource_in_use_elsewhere,
    find_conflicting_bookings,
    reserve_resources,
)
from app.services.common import check_version, ensure_utc, next_code

router = APIRouter(prefix="/api/v1/transport", tags=["Freight Transportation & Fleet (TRN-01..05)"])


def _serialize_trip(db: Session, t: TransportTrip) -> dict:
    order = db.get(ServiceOrder, t.order_id)
    v = db.get(Vehicle, t.vehicle_id) if t.vehicle_id else None
    d = db.get(Driver, t.driver_id) if t.driver_id else None
    incidents = db.execute(select(TripIncident).where(TripIncident.trip_id == t.id).order_by(TripIncident.id.desc())).scalars().all()
    now_utc = utcnow()
    is_overdue = bool(
        t.planned_end
        and ensure_utc(t.planned_end) < now_utc
        and t.status not in ("DELIVERED", "COMPLETED", "CANCELLED")
    )
    return {
        "id": t.id,
        "code": t.code,
        "order_id": t.order_id,
        "order_code": order.code if order else None,
        "order_status": order.status if order else None,
        "status": t.status,
        "is_overdue": is_overdue,
        "pickup_address": t.pickup_address,
        "delivery_address": t.delivery_address,
        "sender_contact": t.sender_contact,
        "receiver_contact": t.receiver_contact,
        "cargo_description": t.cargo_description,
        "weight_kg": t.weight_kg,
        "actual_weight_kg": t.actual_weight_kg,
        "planned_start": ensure_utc(t.planned_start).isoformat() if t.planned_start else None,
        "planned_end": ensure_utc(t.planned_end).isoformat() if t.planned_end else None,
        "vehicle": {"id": v.id, "plate_number": v.plate_number, "capacity_kg": v.capacity_kg, "status": v.status} if v else None,
        "driver": {"id": d.id, "code": d.code, "name": d.name, "phone": d.phone, "status": d.status} if d else None,
        "picked_up_at": ensure_utc(t.picked_up_at).isoformat() if t.picked_up_at else None,
        "in_transit_at": ensure_utc(t.in_transit_at).isoformat() if t.in_transit_at else None,
        "delivered_at": ensure_utc(t.delivered_at).isoformat() if t.delivered_at else None,
        "completed_at": ensure_utc(t.completed_at).isoformat() if t.completed_at else None,
        "actual_release_at": ensure_utc(t.actual_release_at).isoformat() if t.actual_release_at else None,
        "pod_attachment_ids": [int(x) for x in (t.pod_attachment_ids_csv or "").split(",") if x.strip()],
        "incidents": [
            {
                "id": inc.id,
                "incident_type": inc.incident_type,
                "occurred_at": ensure_utc(inc.occurred_at).isoformat(),
                "description": inc.description,
                "handler_name": inc.handler_name,
                "status": inc.status,
                "resolution_note": inc.resolution_note,
            }
            for inc in incidents
        ],
        "version": t.version,
    }


# =============================================================================
# TRN-01: VEHICLES, DRIVERS & SHARED RESOURCE SCHEDULE
# =============================================================================

@router.get("/vehicles")
def list_vehicles(
    active_only: bool = False,
    _user: User = Depends(require_roles("DSP", "SAL", "MGR")),
    db: Session = Depends(get_db),
):
    q = select(Vehicle).order_by(Vehicle.id)
    if active_only:
        q = q.where(Vehicle.status == "ACTIVE")
    vehicles = db.execute(q).scalars().all()
    return {
        "items": [
            {
                "id": v.id,
                "plate_number": v.plate_number,
                "vehicle_type_code": v.vehicle_type_code,
                "capacity_kg": v.capacity_kg,
                "description": v.description,
                "status": v.status,
                "version": v.version,
            }
            for v in vehicles
        ]
    }


@router.post("/vehicles", status_code=201)
def create_vehicle(
    payload: VehicleCreateIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    norm = normalize_plate(payload.plate_number)
    if db.execute(select(Vehicle).where(Vehicle.plate_normalized == norm)).scalar_one_or_none():
        raise HTTPException(status_code=409, detail={"error_code": "DUPLICATE_PLATE", "message": "Biển số xe đã tồn tại sau chuẩn hóa (TRN-01)."})
    v = Vehicle(
        plate_number=payload.plate_number.strip().upper(),
        plate_normalized=norm,
        vehicle_type_code=payload.vehicle_type_code.strip().upper(),
        capacity_kg=payload.capacity_kg,
        description=sanitize_plain_text(payload.description),
        status=payload.status,
    )
    db.add(v)
    db.flush()
    log_audit(db, actor=user, entity_type="Vehicle", entity_id=v.plate_number, action="CREATE", after={"capacity_kg": v.capacity_kg, "status": v.status})
    db.commit()
    return {"id": v.id, "plate_number": v.plate_number, "vehicle_type_code": v.vehicle_type_code, "capacity_kg": v.capacity_kg, "status": v.status, "version": v.version}


@router.patch("/vehicles/{vehicle_id}")
def update_vehicle(
    vehicle_id: int,
    payload: VehicleUpdateIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    v = db.get(Vehicle, vehicle_id)
    if not v:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy xe."})
    check_version(v.version, payload.version, "Xe")

    # TRN-01 / NEG-08: Prevent changing to MAINTENANCE/INACTIVE while HELD or IN_USE bookings exist
    if payload.status and payload.status != "ACTIVE" and v.status == "ACTIVE":
        active_bookings = db.execute(
            select(ResourceBooking).where(
                ResourceBooking.vehicle_id == v.id,
                ResourceBooking.status.in_(("HELD", "IN_USE")),
            )
        ).scalars().all()
        if active_bookings:
            raise HTTPException(
                status_code=409,
                detail={
                    "error_code": "VEHICLE_HAS_ACTIVE_BOOKINGS",
                    "message": "Xe đang được sử dụng hoặc còn lịch giữ tương lai. Hãy gỡ/đổi phân công trước khi chuyển trạng thái (TRN-01).",
                    "bookings": [{"booking_id": b.id, "source_type": b.source_type, "status": b.status, "start_time": ensure_utc(b.start_time).isoformat(), "end_time": ensure_utc(b.end_time).isoformat()} for b in active_bookings],
                },
            )

    before = {"plate_number": v.plate_number, "capacity_kg": v.capacity_kg, "status": v.status}
    if payload.plate_number is not None:
        norm = normalize_plate(payload.plate_number)
        other = db.execute(select(Vehicle).where(Vehicle.plate_normalized == norm, Vehicle.id != v.id)).scalar_one_or_none()
        if other:
            raise HTTPException(status_code=409, detail={"error_code": "DUPLICATE_PLATE", "message": "Biển số xe bị trùng."})
        v.plate_number = payload.plate_number.strip().upper()
        v.plate_normalized = norm
    if payload.vehicle_type_code is not None:
        v.vehicle_type_code = payload.vehicle_type_code.strip().upper()
    if payload.capacity_kg is not None:
        v.capacity_kg = payload.capacity_kg
    if payload.description is not None:
        v.description = sanitize_plain_text(payload.description)
    if payload.status is not None:
        v.status = payload.status
    v.version += 1
    log_audit(db, actor=user, entity_type="Vehicle", entity_id=v.plate_number, action="UPDATE", before=before, after={"capacity_kg": v.capacity_kg, "status": v.status})
    db.commit()
    return {"id": v.id, "plate_number": v.plate_number, "vehicle_type_code": v.vehicle_type_code, "capacity_kg": v.capacity_kg, "status": v.status, "version": v.version}


@router.get("/drivers")
def list_drivers(
    active_only: bool = False,
    _user: User = Depends(require_roles("DSP", "SAL", "MGR")),
    db: Session = Depends(get_db),
):
    q = select(Driver).order_by(Driver.id)
    if active_only:
        q = q.where(Driver.status == "ACTIVE")
    drivers = db.execute(q).scalars().all()
    return {"items": [{"id": d.id, "code": d.code, "name": d.name, "phone": d.phone, "status": d.status, "version": d.version} for d in drivers]}


@router.post("/drivers", status_code=201)
def create_driver(
    payload: DriverCreateIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    d = Driver(code=next_code(db, "DRV", pad=3), name=payload.name, phone=payload.phone, status=payload.status)
    db.add(d)
    db.flush()
    log_audit(db, actor=user, entity_type="Driver", entity_id=d.code, action="CREATE", after={"name": d.name, "status": d.status})
    db.commit()
    return {"id": d.id, "code": d.code, "name": d.name, "phone": d.phone, "status": d.status, "version": d.version}


@router.patch("/drivers/{driver_id}")
def update_driver(
    driver_id: int,
    payload: DriverUpdateIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    d = db.get(Driver, driver_id)
    if not d:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy tài xế."})
    check_version(d.version, payload.version, "Tài xế")
    if payload.status == "INACTIVE" and d.status == "ACTIVE":
        active_b = db.execute(select(ResourceBooking).where(ResourceBooking.driver_id == d.id, ResourceBooking.status.in_(("HELD", "IN_USE")))).scalars().all()
        if active_b:
            raise HTTPException(status_code=409, detail={"error_code": "DRIVER_HAS_ACTIVE_BOOKINGS", "message": "Tài xế đang có chuyến hoặc lịch tương lai. Hãy đổi tài xế trước khi ngừng hoạt động (TRN-01)."})
    if payload.name is not None:
        d.name = payload.name.strip()
    if payload.phone is not None:
        d.phone = normalize_phone(payload.phone)
    if payload.status is not None:
        d.status = payload.status
    d.version += 1
    log_audit(db, actor=user, entity_type="Driver", entity_id=d.code, action="UPDATE", after={"status": d.status})
    db.commit()
    return {"id": d.id, "code": d.code, "name": d.name, "phone": d.phone, "status": d.status, "version": d.version}


@router.get("/schedule")
def get_resource_schedule(
    vehicle_id: Optional[int] = None,
    driver_id: Optional[int] = None,
    _user: User = Depends(require_roles("DSP", "SAL", "MGR")),
    db: Session = Depends(get_db),
):
    """Unified Transport + Rental schedule list (TRN-02, RNT-01, BR-07)."""
    q = select(ResourceBooking).where(ResourceBooking.status.in_(("HELD", "IN_USE"))).order_by(ResourceBooking.start_time.asc())
    if vehicle_id:
        q = q.where(ResourceBooking.vehicle_id == vehicle_id)
    if driver_id:
        q = q.where(ResourceBooking.driver_id == driver_id)
    rows = db.execute(q).scalars().all()
    items = []
    for b in rows:
        v = db.get(Vehicle, b.vehicle_id)
        d = db.get(Driver, b.driver_id) if b.driver_id else None
        o = db.get(ServiceOrder, b.order_id)
        items.append({
            "booking_id": b.id,
            "source_type": b.source_type,
            "order_code": o.code if o else None,
            "vehicle_id": b.vehicle_id,
            "vehicle_plate": v.plate_number if v else None,
            "driver_id": b.driver_id,
            "driver_name": d.name if d else None,
            "start_time": ensure_utc(b.start_time).isoformat(),
            "end_time": ensure_utc(b.end_time).isoformat(),
            "status": b.status,
        })
    return {"items": items}


# =============================================================================
# TRN-02..05: TRANSPORT TRIPS WORKFLOW
# =============================================================================

@router.get("/trips")
def list_trips(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    _user: User = Depends(require_roles("DSP", "SAL", "MGR", "WHS")),
    db: Session = Depends(get_db),
):
    q = select(TransportTrip).order_by(TransportTrip.id.desc())
    if status_filter:
        q = q.where(TransportTrip.status == status_filter.upper())
    trips = db.execute(q).scalars().all()
    return {"items": [_serialize_trip(db, t) for t in trips]}


@router.get("/trips/{trip_id}")
def get_trip(
    trip_id: int,
    _user: User = Depends(require_roles("DSP", "SAL", "MGR", "WHS")),
    db: Session = Depends(get_db),
):
    t = db.get(TransportTrip, trip_id)
    if not t:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy chuyến vận tải."})
    return _serialize_trip(db, t)


@router.post("/trips/{trip_id}/assign")
def assign_trip(
    trip_id: int,
    payload: TripAssignIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    """TRN-02: Assign or reassign vehicle + driver before PICKED_UP."""
    t = db.get(TransportTrip, trip_id)
    if not t:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy chuyến."})
    if t.status not in ("UNASSIGNED", "ASSIGNED"):
        raise HTTPException(status_code=409, detail={"error_code": "CANNOT_ASSIGN", "message": f"Chỉ được phân công hoặc đổi xe trước PICKED_UP (hiện tại: {t.status})."})

    booking = reserve_resources(
        db,
        vehicle_id=payload.vehicle_id,
        driver_id=payload.driver_id,
        source_type="TRANSPORT",
        source_id=t.id,
        order_id=t.order_id,
        start_time=payload.start_time,
        end_time=payload.end_time,
        required_capacity_kg=t.weight_kg,
        replace_booking_id=t.active_booking_id,
    )
    before = {"status": t.status, "vehicle_id": t.vehicle_id, "driver_id": t.driver_id}
    t.vehicle_id = payload.vehicle_id
    t.driver_id = payload.driver_id
    t.planned_start = booking.start_time
    t.planned_end = booking.end_time
    t.active_booking_id = booking.id
    t.status = "ASSIGNED"
    t.version += 1
    log_audit(db, actor=user, entity_type="TransportTrip", entity_id=t.code, action="ASSIGN", before=before, after={"status": "ASSIGNED", "vehicle_id": t.vehicle_id, "driver_id": t.driver_id, "booking_id": booking.id}, reason=payload.reason)
    db.commit()
    return _serialize_trip(db, t)


@router.post("/trips/{trip_id}/unassign")
def unassign_trip(
    trip_id: int,
    reason: str = Query(..., min_length=3),
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    t = db.get(TransportTrip, trip_id)
    if not t:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy chuyến."})
    if t.status != "ASSIGNED":
        raise HTTPException(status_code=409, detail={"error_code": "INVALID_STATE", "message": "Chỉ gỡ lịch khi chuyến ở trạng thái ASSIGNED."})
    if t.active_booking_id:
        b = db.get(ResourceBooking, t.active_booking_id)
        if b and b.status == "HELD":
            b.status = "CANCELLED"
    t.vehicle_id = None
    t.driver_id = None
    t.active_booking_id = None
    t.status = "UNASSIGNED"
    t.version += 1
    log_audit(db, actor=user, entity_type="TransportTrip", entity_id=t.code, action="UNASSIGN", reason=reason)
    db.commit()
    return _serialize_trip(db, t)


@router.post("/trips/{trip_id}/pickup")
def mark_trip_picked_up(
    trip_id: int,
    payload: TripPickupIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    """TRN-03 / BR-09 / NEG-06/09: Only ASSIGNED -> PICKED_UP, checks vehicle capacity & physical availability."""
    with critical_section(db, "booking", pg_key=2001):
        t = db.get(TransportTrip, trip_id)
        if not t:
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy chuyến."})
        if t.status != "ASSIGNED" or not t.active_booking_id or not t.vehicle_id:
            raise HTTPException(status_code=409, detail={"error_code": "INVALID_TRANSITION", "message": "Chỉ chuyến ASSIGNED mới được ghi nhận nhận hàng (PICKED_UP)."})
        occ = ensure_utc(payload.occurred_at)
        if occ > utcnow() + timedelta(minutes=2):
            raise HTTPException(status_code=422, detail={"error_code": "FUTURE_TIMESTAMP", "message": "Thời điểm nhận hàng thực tế không được ở tương lai."})

        vehicle = db.get(Vehicle, t.vehicle_id)
        if payload.actual_weight_kg > vehicle.capacity_kg:
            raise HTTPException(
                status_code=422,
                detail={"error_code": "OVER_CAPACITY", "message": f"Khối lượng thực tế ({payload.actual_weight_kg:g} kg) vượt tải trọng xe ({vehicle.capacity_kg:g} kg). Giữ ASSIGNED để đổi xe (TRN-03)."},
            )

        blockers = check_resource_in_use_elsewhere(
            db, vehicle_id=t.vehicle_id, driver_id=t.driver_id, current_booking_id=t.active_booking_id
        )
        if blockers:
            raise HTTPException(
                status_code=409,
                detail={"error_code": "RESOURCE_IN_USE", "message": "Xe hoặc tài xế chưa kết thúc/giải phóng khỏi công việc trước đó (BR-09).", "blockers": blockers},
            )

        b = db.get(ResourceBooking, t.active_booking_id)
        b.status = "IN_USE"
        b.actual_start_time = occ

        t.status = "PICKED_UP"
        t.picked_up_at = occ
        t.picked_up_logged_at = utcnow()
        t.pickup_handover_person = payload.handover_person
        t.actual_weight_kg = payload.actual_weight_kg
        t.pickup_condition_note = sanitize_plain_text(payload.condition_note)
        t.version += 1

        order = db.get(ServiceOrder, t.order_id)
        order.status = "IN_PROGRESS"
        order.version += 1
        log_audit(db, actor=user, entity_type="TransportTrip", entity_id=t.code, action="PICKED_UP", after={"picked_up_at": occ.isoformat(), "actual_weight_kg": payload.actual_weight_kg})
        db.commit()
        return _serialize_trip(db, t)


@router.post("/trips/{trip_id}/in-transit")
def mark_trip_in_transit(
    trip_id: int,
    payload: TripInTransitIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    t = db.get(TransportTrip, trip_id)
    if not t:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy chuyến."})
    if t.status != "PICKED_UP":
        raise HTTPException(status_code=409, detail={"error_code": "INVALID_TRANSITION", "message": "Chỉ chuyến PICKED_UP mới chuyển IN_TRANSIT (TRN-03)."})
    occ = ensure_utc(payload.occurred_at)
    if occ > utcnow() + timedelta(minutes=2) or (t.picked_up_at and occ < ensure_utc(t.picked_up_at)):
        raise HTTPException(status_code=422, detail={"error_code": "INVALID_TIMESTAMP", "message": "Thời điểm vận chuyển phải >= thời điểm nhận hàng và không ở tương lai."})
    t.status = "IN_TRANSIT"
    t.in_transit_at = occ
    t.in_transit_logged_at = utcnow()
    t.version += 1
    log_audit(db, actor=user, entity_type="TransportTrip", entity_id=t.code, action="IN_TRANSIT", after={"in_transit_at": occ.isoformat()})
    db.commit()
    return _serialize_trip(db, t)


@router.post("/trips/{trip_id}/deliver")
def mark_trip_delivered(
    trip_id: int,
    payload: TripDeliverIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    """TRN-04 / NEG-09: Only IN_TRANSIT -> DELIVERED, requires >=1 valid attachment and delivered_at >= picked_up_at."""
    t = db.get(TransportTrip, trip_id)
    if not t:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy chuyến."})
    if t.status == "DELIVERED":
        return _serialize_trip(db, t)  # Idempotent repeat
    if t.status != "IN_TRANSIT":
        raise HTTPException(status_code=409, detail={"error_code": "INVALID_TRANSITION", "message": "Chỉ chuyến IN_TRANSIT mới được xác nhận giao hàng (TRN-04)."})

    occ = ensure_utc(payload.occurred_at)
    if occ > utcnow() + timedelta(minutes=2):
        raise HTTPException(status_code=422, detail={"error_code": "FUTURE_TIMESTAMP", "message": "Thời điểm giao hàng không được ở tương lai."})
    if t.picked_up_at and occ < ensure_utc(t.picked_up_at):
        raise HTTPException(status_code=422, detail={"error_code": "BEFORE_PICKUP", "message": "Thời điểm giao hàng không được trước thời điểm nhận hàng (NEG-09)."})

    if not payload.delivered_success:
        # Keep IN_TRANSIT and log incident (TRN-04 / NEG-09)
        inc = TripIncident(
            trip_id=t.id,
            incident_type="DELIVERY_FAILED",
            occurred_at=occ,
            description=sanitize_plain_text(payload.result_note) or "Giao hàng không thành công",
            handler_name=user.display_name,
            status="OPEN",
            created_by_id=user.id,
        )
        db.add(inc)
        log_audit(db, actor=user, entity_type="TransportTrip", entity_id=t.code, action="DELIVERY_FAILED", reason=payload.result_note)
        db.commit()
        return _serialize_trip(db, t)

    if not payload.attachment_ids:
        raise HTTPException(status_code=422, detail={"error_code": "POD_REQUIRED", "message": "Xác nhận giao hàng bắt buộc có ít nhất 1 tệp bằng chứng PDF/JPG/PNG (TRN-04)."})
    for aid in payload.attachment_ids:
        if not db.get(Attachment, aid):
            raise HTTPException(status_code=422, detail={"error_code": "ATTACHMENT_NOT_FOUND", "message": f"Không tìm thấy tệp bằng chứng ID {aid}."})

    t.status = "DELIVERED"
    t.delivered_at = occ
    t.delivered_logged_at = utcnow()
    t.delivery_receiver_name = sanitize_plain_text(payload.receiver_name)
    t.delivery_result_note = sanitize_plain_text(payload.result_note)
    t.pod_attachment_ids_csv = ",".join(str(x) for x in payload.attachment_ids)
    t.version += 1
    log_audit(db, actor=user, entity_type="TransportTrip", entity_id=t.code, action="DELIVERED", after={"delivered_at": occ.isoformat(), "attachments": payload.attachment_ids})
    db.commit()
    return _serialize_trip(db, t)


@router.post("/trips/{trip_id}/complete")
def complete_trip(
    trip_id: int,
    payload: TripCompleteIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    """TRN-04: DELIVERED -> COMPLETED, no PENDING surcharges, releases vehicle/driver booking, updates Order -> COMPLETED."""
    with critical_section(db, "booking", pg_key=2001):
        t = db.get(TransportTrip, trip_id)
        if not t:
            raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy chuyến."})
        if t.status == "COMPLETED":
            return _serialize_trip(db, t)
        if t.status != "DELIVERED":
            raise HTTPException(status_code=409, detail={"error_code": "INVALID_TRANSITION", "message": "Chỉ chuyến DELIVERED mới được chốt COMPLETED (TRN-04)."})

        pending_sur = db.execute(select(Surcharge).where(Surcharge.order_id == t.order_id, Surcharge.status == "PENDING")).scalars().all()
        if pending_sur:
            raise HTTPException(status_code=409, detail={"error_code": "PENDING_SURCHARGES", "message": "Còn đề nghị phụ phí PENDING chưa được MGR xử lý, chưa thể hoàn tất (TRN-04/SAL-08)."})

        rel_at = ensure_utc(payload.actual_release_at)
        if rel_at > utcnow() + timedelta(minutes=2) or (t.delivered_at and rel_at < ensure_utc(t.delivered_at)):
            raise HTTPException(status_code=422, detail={"error_code": "INVALID_RELEASE_TIME", "message": "Thời điểm giải phóng xe phải >= thời điểm giao hàng và không ở tương lai (TRN-04)."})

        if t.active_booking_id:
            b = db.get(ResourceBooking, t.active_booking_id)
            if b:
                b.status = "RELEASED"
                b.actual_release_time = rel_at

        now = utcnow()
        t.status = "COMPLETED"
        t.actual_release_at = rel_at
        t.completed_at = now
        t.version += 1

        order = db.get(ServiceOrder, t.order_id)
        order.status = "COMPLETED"
        order.completed_at = now
        order.version += 1

        log_audit(db, actor=user, entity_type="TransportTrip", entity_id=t.code, action="COMPLETED", after={"actual_release_at": rel_at.isoformat()})
        db.commit()
        return _serialize_trip(db, t)


@router.post("/trips/{trip_id}/incidents", status_code=201)
def report_trip_incident(
    trip_id: int,
    payload: TripIncidentCreateIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    """TRN-05 / NEG-10: Log incident; if extending ETA causes future booking overlap, return warning without overwriting."""
    t = db.get(TransportTrip, trip_id)
    if not t:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy chuyến."})
    if t.status in ("COMPLETED", "CANCELLED"):
        raise HTTPException(status_code=409, detail={"error_code": "TRIP_CLOSED", "message": "Không ghi sự cố cho chuyến đã đóng."})

    inc = TripIncident(
        trip_id=t.id,
        incident_type=payload.incident_type,
        occurred_at=ensure_utc(payload.occurred_at),
        description=sanitize_plain_text(payload.description) or "",
        handler_name=sanitize_plain_text(payload.handler_name) or user.display_name,
        expected_resolution_at=ensure_utc(payload.expected_resolution_at),
        status="OPEN",
        created_by_id=user.id,
    )
    db.add(inc)

    future_conflicts = []
    if payload.new_planned_end and t.vehicle_id and t.planned_start:
        new_end = ensure_utc(payload.new_planned_end)
        future_conflicts = find_conflicting_bookings(
            db,
            vehicle_id=t.vehicle_id,
            driver_id=t.driver_id,
            start_time=t.planned_start,
            end_time=new_end,
            exclude_booking_id=t.active_booking_id,
        )
        t.planned_end = new_end
        # Do NOT silently overwrite future bookings (BR-09 / NEG-10)

    log_audit(db, actor=user, entity_type="TransportTrip", entity_id=t.code, action="REPORT_INCIDENT", after={"incident_type": payload.incident_type, "conflicts_count": len(future_conflicts)})
    db.commit()
    res = _serialize_trip(db, t)
    res["future_conflicts_warning"] = future_conflicts
    return res


@router.post("/incidents/{incident_id}/resolve")
def resolve_trip_incident(
    incident_id: int,
    payload: TripIncidentResolveIn,
    user: User = Depends(require_roles("DSP")),
    db: Session = Depends(get_db),
):
    inc = db.get(TripIncident, incident_id)
    if not inc:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy sự cố."})
    inc.status = "RESOLVED"
    inc.resolution_note = sanitize_plain_text(payload.resolution_note)
    inc.resolved_at = utcnow()
    log_audit(db, actor=user, entity_type="TripIncident", entity_id=inc.id, action="RESOLVE", reason=payload.resolution_note)
    db.commit()
    return {"id": inc.id, "status": inc.status, "resolution_note": inc.resolution_note}
