from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import critical_section
from app.models import Driver, ResourceBooking, ServiceOrder, Vehicle
from app.services.common import ensure_utc


def _overlaps(a_start: datetime, a_end: datetime, b_start: datetime, b_end: datetime) -> bool:
    """BR-07: Half-open intervals [start, end) overlap iff startA < endB and startB < endA."""
    a_s, a_e = ensure_utc(a_start), ensure_utc(a_end)
    b_s, b_e = ensure_utc(b_start), ensure_utc(b_end)
    return a_s < b_e and b_s < a_e


def find_conflicting_bookings(
    db: Session,
    *,
    vehicle_id: Optional[int],
    driver_id: Optional[int],
    start_time: datetime,
    end_time: datetime,
    exclude_booking_id: Optional[int] = None,
) -> list[dict[str, Any]]:
    active_statuses = ("HELD", "IN_USE")
    conflicts: list[dict[str, Any]] = []
    seen_ids: set[int] = set()

    if vehicle_id is not None:
        v_bookings = db.execute(
            select(ResourceBooking).where(
                ResourceBooking.vehicle_id == vehicle_id,
                ResourceBooking.status.in_(active_statuses),
            )
        ).scalars().all()
        for b in v_bookings:
            if exclude_booking_id and b.id == exclude_booking_id:
                continue
            if _overlaps(start_time, end_time, b.start_time, b.end_time):
                if b.id not in seen_ids:
                    seen_ids.add(b.id)
                    order = db.get(ServiceOrder, b.order_id)
                    conflicts.append({
                        "booking_id": b.id,
                        "conflict_on": "VEHICLE",
                        "source_type": b.source_type,
                        "order_code": order.code if order else str(b.order_id),
                        "start_time": ensure_utc(b.start_time).isoformat(),
                        "end_time": ensure_utc(b.end_time).isoformat(),
                        "status": b.status,
                    })

    if driver_id is not None:
        d_bookings = db.execute(
            select(ResourceBooking).where(
                ResourceBooking.driver_id == driver_id,
                ResourceBooking.status.in_(active_statuses),
            )
        ).scalars().all()
        for b in d_bookings:
            if exclude_booking_id and b.id == exclude_booking_id:
                continue
            if _overlaps(start_time, end_time, b.start_time, b.end_time):
                if b.id not in seen_ids:
                    seen_ids.add(b.id)
                    order = db.get(ServiceOrder, b.order_id)
                    conflicts.append({
                        "booking_id": b.id,
                        "conflict_on": "DRIVER",
                        "source_type": b.source_type,
                        "order_code": order.code if order else str(b.order_id),
                        "start_time": ensure_utc(b.start_time).isoformat(),
                        "end_time": ensure_utc(b.end_time).isoformat(),
                        "status": b.status,
                    })
    return conflicts


def check_resource_in_use_elsewhere(
    db: Session,
    *,
    vehicle_id: int,
    driver_id: Optional[int],
    current_booking_id: int,
) -> list[dict[str, Any]]:
    """BR-09: Block starting a trip/rental if vehicle or driver still has an un-released IN_USE booking."""
    blockers: list[dict[str, Any]] = []
    v_in_use = db.execute(
        select(ResourceBooking).where(
            ResourceBooking.vehicle_id == vehicle_id,
            ResourceBooking.status == "IN_USE",
            ResourceBooking.id != current_booking_id,
        )
    ).scalars().all()
    for b in v_in_use:
        order = db.get(ServiceOrder, b.order_id)
        blockers.append({
            "booking_id": b.id,
            "resource": "VEHICLE",
            "source_type": b.source_type,
            "order_code": order.code if order else str(b.order_id),
            "planned_end": ensure_utc(b.end_time).isoformat(),
        })

    if driver_id is not None:
        d_in_use = db.execute(
            select(ResourceBooking).where(
                ResourceBooking.driver_id == driver_id,
                ResourceBooking.status == "IN_USE",
                ResourceBooking.id != current_booking_id,
            )
        ).scalars().all()
        for b in d_in_use:
            order = db.get(ServiceOrder, b.order_id)
            blockers.append({
                "booking_id": b.id,
                "resource": "DRIVER",
                "source_type": b.source_type,
                "order_code": order.code if order else str(b.order_id),
                "planned_end": ensure_utc(b.end_time).isoformat(),
            })
    return blockers


def reserve_resources(
    db: Session,
    *,
    vehicle_id: int,
    driver_id: Optional[int],
    source_type: str,
    source_id: int,
    order_id: int,
    start_time: datetime,
    end_time: datetime,
    required_capacity_kg: Optional[float] = None,
    replace_booking_id: Optional[int] = None,
) -> ResourceBooking:
    """Atomically validates BR-07/BR-08 and creates/replaces a booking under mutual exclusion."""
    s_utc = ensure_utc(start_time)
    e_utc = ensure_utc(end_time)
    if e_utc <= s_utc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error_code": "INVALID_TIME_RANGE", "message": "Thời điểm kết thúc phải lớn hơn thời điểm bắt đầu (BR-07)."},
        )

    with critical_section(db, "booking", pg_key=2001):
        vehicle = db.get(Vehicle, vehicle_id)
        if not vehicle or vehicle.status != "ACTIVE":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error_code": "VEHICLE_UNAVAILABLE", "message": "Xe không tồn tại hoặc không ở trạng thái ACTIVE (BR-08)."},
            )
        if required_capacity_kg is not None and vehicle.capacity_kg < required_capacity_kg:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "error_code": "INSUFFICIENT_CAPACITY",
                    "message": f"Tải trọng xe ({vehicle.capacity_kg:g} kg) nhỏ hơn khối lượng yêu cầu ({required_capacity_kg:g} kg).",
                },
            )

        if driver_id is not None:
            driver = db.get(Driver, driver_id)
            if not driver or driver.status != "ACTIVE":
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail={"error_code": "DRIVER_UNAVAILABLE", "message": "Tài xế không tồn tại hoặc không ở trạng thái ACTIVE (BR-08)."},
                )

        conflicts = find_conflicting_bookings(
            db,
            vehicle_id=vehicle_id,
            driver_id=driver_id,
            start_time=s_utc,
            end_time=e_utc,
            exclude_booking_id=replace_booking_id,
        )
        if conflicts:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error_code": "BOOKING_CONFLICT",
                    "message": "Xe hoặc tài xế đã có lịch trùng trong khoảng thời gian yêu cầu. Vui lòng kiểm tra lại lịch.",
                    "conflicts": conflicts,
                },
            )

        # Release old booking atomically ONLY after new check succeeds (TRN-02, RNT-02, NEG-08)
        if replace_booking_id:
            old_b = db.get(ResourceBooking, replace_booking_id)
            if old_b and old_b.status == "HELD":
                old_b.status = "CANCELLED"

        booking = ResourceBooking(
            vehicle_id=vehicle_id,
            driver_id=driver_id,
            source_type=source_type,
            source_id=source_id,
            order_id=order_id,
            start_time=s_utc,
            end_time=e_utc,
            status="HELD",
        )
        db.add(booking)
        db.flush()
        return booking
