from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Date,
    DateTime as _SADateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class DateTime(TypeDecorator):
    """Consistent UTC datetime storage across SQLite and PostgreSQL.

    Normalizes any timezone-aware datetime (e.g. Asia/Ho_Chi_Minh +07:00 or UTC)
    to naive UTC before binding to SQLite, and restores tzinfo=timezone.utc on read
    so serialization and comparisons never double-shift by 7 hours.
    """

    impl = _SADateTime
    cache_ok = True

    def __init__(self, timezone: bool = True):
        super().__init__(timezone=timezone)

    def process_bind_param(self, value: Optional[datetime], dialect):
        if value is None:
            return None
        if value.tzinfo is not None:
            value = value.astimezone(timezone.utc)
        return value.replace(tzinfo=None)

    def process_result_value(self, value: Optional[datetime], dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# =============================================================================
# 1. AUTH, USERS, SESSIONS & SEQUENCES (ADM-01, ADM-02)
# =============================================================================

class CodeSequence(Base):
    __tablename__ = "code_sequences"
    prefix: Mapped[str] = mapped_column(String(40), primary_key=True)
    current_value: Mapped[int] = mapped_column(Integer, default=0, nullable=False)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(256), nullable=False)
    roles_csv: Mapped[str] = mapped_column(String(120), nullable=False)  # e.g. "SAL,MGR"
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)  # ACTIVE, LOCKED
    must_change_password: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    failed_login_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    first_failed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    locked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    @property
    def roles(self) -> list[str]:
        return [r.strip() for r in self.roles_csv.split(",") if r.strip()]


class UserSession(Base):
    __tablename__ = "user_sessions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_activity_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship("User")


# =============================================================================
# 2. MASTER DATA, CMS & BUSINESS DOCUMENTS (ADM-03, PUB-01/05, SRS SEC 8)
# =============================================================================

class MasterDataItem(Base):
    __tablename__ = "master_data_items"
    __table_args__ = (UniqueConstraint("category", "code", name="uq_master_cat_code"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)  # VEHICLE_TYPE, COUNT_UNIT, WAREHOUSE_INFO
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class CmsContent(Base):
    __tablename__ = "cms_contents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    page_type: Mapped[str] = mapped_column(String(30), nullable=False)  # HOME, ABOUT, SERVICE, PROCESS, FAQ, CONTACT
    service_type: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)  # TRANSPORT, RENTAL, WAREHOUSE
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    content_html: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="DRAFT", nullable=False)  # DRAFT, PUBLISHED, HIDDEN
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class BusinessDocument(Base):
    """Business documents table storing POL/SOP/TPL/FAQ/GUIDE/ORG with ACTIVE/SUPERSEDED & PUBLIC/INTERNAL (SRS Sec 8)."""
    __tablename__ = "business_documents"
    __table_args__ = (UniqueConstraint("doc_code", "doc_version", name="uq_doc_code_version"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    doc_code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    doc_version: Mapped[str] = mapped_column(String(20), nullable=False)
    doc_type: Mapped[str] = mapped_column(String(20), nullable=False)  # ORG, POL, SOP, TPL, FAQ, GUIDE
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)  # ACTIVE, SUPERSEDED, DRAFT
    visibility: Mapped[str] = mapped_column(String(20), default="INTERNAL", nullable=False)  # PUBLIC, INTERNAL
    allowed_roles_csv: Mapped[str] = mapped_column(String(120), default="SAL,DSP,WHS,FIN,MGR,ADM", nullable=False)
    applies_to: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    content_md: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# =============================================================================
# 3. CUSTOMERS, SERVICE REQUESTS, QUOTES & SERVICE ORDERS (SAL-01..09)
# =============================================================================

class Customer(Base):
    __tablename__ = "customers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    customer_type: Mapped[str] = mapped_column(String(20), nullable=False)  # INDIVIDUAL, COMPANY
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    contact_name: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    phone_normalized: Mapped[str] = mapped_column(String(30), nullable=False, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(200), nullable=True, index=True)
    address: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False)  # ACTIVE, INACTIVE
    duplicate_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class ServiceRequest(Base):
    __tablename__ = "service_requests"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    service_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # TRANSPORT, RENTAL, WAREHOUSE
    source: Mapped[str] = mapped_column(String(20), nullable=False)  # WEBSITE, INTERNAL
    status: Mapped[str] = mapped_column(String(20), default="NEW", nullable=False, index=True)  # NEW, CLARIFYING, QUOTING, CONFIRMED, CLOSED_LOST

    # Initial submitted contact info (immutable original website submission)
    contact_org_name: Mapped[str] = mapped_column(String(200), nullable=False)
    contact_name: Mapped[str] = mapped_column(String(200), nullable=False)
    contact_phone: Mapped[str] = mapped_column(String(30), nullable=False)
    contact_email: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    consent_accepted: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # Immutable original payload + clarified service details JSON
    initial_payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    service_details_json: Mapped[str] = mapped_column(Text, nullable=False)
    clarification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    closed_lost_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    related_request_id: Mapped[Optional[int]] = mapped_column(ForeignKey("service_requests.id"), nullable=True)

    customer_id: Mapped[Optional[int]] = mapped_column(ForeignKey("customers.id"), nullable=True, index=True)
    assigned_sal_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)

    # Public tracking token (hashed only, NFR-03)
    tracking_token_hash: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    tracking_token_revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    tracking_token_issued_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    customer: Mapped[Optional["Customer"]] = relationship("Customer")
    assigned_sal: Mapped[Optional["User"]] = relationship("User")


class RequestInteraction(Base):
    __tablename__ = "request_interactions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("service_requests.id"), nullable=False, index=True)
    channel: Mapped[str] = mapped_column(String(30), nullable=False)  # PHONE, EMAIL, IN_PERSON, CORRECTION
    content: Mapped[str] = mapped_column(Text, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    next_action: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    parent_interaction_id: Mapped[Optional[int]] = mapped_column(ForeignKey("request_interactions.id"), nullable=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class Quote(Base):
    __tablename__ = "quotes"
    __table_args__ = (UniqueConstraint("request_id", "version_number", name="uq_quote_req_ver"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("service_requests.id"), nullable=False, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False)
    service_type: Mapped[str] = mapped_column(String(20), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    previous_quote_id: Mapped[Optional[int]] = mapped_column(ForeignKey("quotes.id"), nullable=True)
    planned_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    planned_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_until: Mapped[date] = mapped_column(Date, nullable=False)
    terms: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    total_amount_vnd: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="DRAFT", nullable=False, index=True)  # DRAFT, SENT, ACCEPTED, REJECTED, SUPERSEDED

    # Customer response evidence (SAL-05/06)
    response_channel: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    response_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    response_evidence_attachment_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    responded_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)

    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    lines: Mapped[list["QuoteLine"]] = relationship("QuoteLine", back_populates="quote", cascade="all, delete-orphan")


class QuoteLine(Base):
    __tablename__ = "quote_lines"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    quote_id: Mapped[int] = mapped_column(ForeignKey("quotes.id", ondelete="CASCADE"), nullable=False, index=True)
    description: Mapped[str] = mapped_column(String(300), nullable=False)
    quantity: Mapped[float] = mapped_column(Float, nullable=False)
    unit_label: Mapped[str] = mapped_column(String(50), default="lần", nullable=False)
    unit_price_vnd: Mapped[int] = mapped_column(BigInteger, nullable=False)
    line_total_vnd: Mapped[int] = mapped_column(BigInteger, nullable=False)

    quote: Mapped["Quote"] = relationship("Quote", back_populates="lines")


class ServiceOrder(Base):
    __tablename__ = "service_orders"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("service_requests.id"), unique=True, nullable=False, index=True)  # BR-05
    quote_id: Mapped[int] = mapped_column(ForeignKey("quotes.id"), unique=True, nullable=False)
    quote_version: Mapped[int] = mapped_column(Integer, nullable=False)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    service_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)  # TRANSPORT, RENTAL, WAREHOUSE

    # General status (SRS Sec 4.2): CONFIRMED, IN_PROGRESS, COMPLETED, CANCELLED
    status: Mapped[str] = mapped_column(String(20), default="CONFIRMED", nullable=False, index=True)
    quoted_total_vnd: Mapped[int] = mapped_column(BigInteger, nullable=False)
    payment_due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    committed_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    committed_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    # Immutable snapshot of customer/quote/service details at confirmation (SAL-01/06)
    snapshot_json: Mapped[str] = mapped_column(Text, nullable=False)
    contact_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cancel_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cancelled_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    cancelled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    confirmed_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    customer: Mapped["Customer"] = relationship("Customer")
    request: Mapped["ServiceRequest"] = relationship("ServiceRequest")


class Surcharge(Base):
    __tablename__ = "surcharges"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("service_orders.id"), nullable=False, index=True)
    amount_vnd: Mapped[int] = mapped_column(BigInteger, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_attachment_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="PENDING", nullable=False, index=True)  # PENDING, APPROVED, REJECTED
    proposed_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    decision_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    decision_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# =============================================================================
# 4. FLEET, DRIVERS & SHARED RESOURCE BOOKING (TRN-01, BR-07..09)
# =============================================================================

class Vehicle(Base):
    __tablename__ = "vehicles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    plate_number: Mapped[str] = mapped_column(String(30), nullable=False)
    plate_normalized: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    vehicle_type_code: Mapped[str] = mapped_column(String(50), nullable=False)
    capacity_kg: Mapped[float] = mapped_column(Float, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False, index=True)  # ACTIVE, MAINTENANCE, INACTIVE
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Driver(Base):
    __tablename__ = "drivers"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    phone: Mapped[str] = mapped_column(String(30), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="ACTIVE", nullable=False, index=True)  # ACTIVE, INACTIVE
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class ResourceBooking(Base):
    __tablename__ = "resource_bookings"
    __table_args__ = (Index("ix_booking_vehicle_status", "vehicle_id", "status"), Index("ix_booking_driver_status", "driver_id", "status"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    vehicle_id: Mapped[int] = mapped_column(ForeignKey("vehicles.id"), nullable=False, index=True)
    driver_id: Mapped[Optional[int]] = mapped_column(ForeignKey("drivers.id"), nullable=True, index=True)
    source_type: Mapped[str] = mapped_column(String(20), nullable=False)  # TRANSPORT, RENTAL
    source_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("service_orders.id"), nullable=False, index=True)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="HELD", nullable=False, index=True)  # HELD, IN_USE, RELEASED, CANCELLED
    actual_start_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    actual_release_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


# =============================================================================
# 5. FREIGHT TRANSPORTATION (TRN-02..05)
# =============================================================================

class TransportTrip(Base):
    __tablename__ = "transport_trips"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("service_orders.id"), unique=True, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), default="UNASSIGNED", nullable=False, index=True)  # UNASSIGNED, ASSIGNED, PICKED_UP, IN_TRANSIT, DELIVERED, COMPLETED, CANCELLED

    pickup_address: Mapped[str] = mapped_column(String(500), nullable=False)
    delivery_address: Mapped[str] = mapped_column(String(500), nullable=False)
    sender_contact: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    receiver_contact: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    cargo_description: Mapped[str] = mapped_column(Text, nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    actual_weight_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    planned_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    planned_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    vehicle_id: Mapped[Optional[int]] = mapped_column(ForeignKey("vehicles.id"), nullable=True)
    driver_id: Mapped[Optional[int]] = mapped_column(ForeignKey("drivers.id"), nullable=True)
    active_booking_id: Mapped[Optional[int]] = mapped_column(ForeignKey("resource_bookings.id"), nullable=True)

    # Actual operational milestones
    picked_up_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    picked_up_logged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    pickup_handover_person: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    pickup_condition_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    in_transit_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    in_transit_logged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    delivered_logged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    delivery_receiver_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    delivery_result_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    pod_attachment_ids_csv: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    actual_release_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class TripIncident(Base):
    __tablename__ = "trip_incidents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("transport_trips.id"), nullable=False, index=True)
    incident_type: Mapped[str] = mapped_column(String(50), nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    handler_name: Mapped[str] = mapped_column(String(200), nullable=False)
    expected_resolution_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="OPEN", nullable=False)  # OPEN, RESOLVED
    resolution_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# =============================================================================
# 6. VEHICLE RENTAL (RNT-01..05)
# =============================================================================

class RentalRecord(Base):
    __tablename__ = "rental_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("service_orders.id"), unique=True, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), default="UNASSIGNED", nullable=False, index=True)  # UNASSIGNED, RESERVED, HANDED_OVER, RETURNED, COMPLETED, CANCELLED

    requested_vehicle_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    requested_min_capacity_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    purpose: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    planned_start: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    planned_end: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    vehicle_id: Mapped[Optional[int]] = mapped_column(ForeignKey("vehicles.id"), nullable=True)
    active_booking_id: Mapped[Optional[int]] = mapped_column(ForeignKey("resource_bookings.id"), nullable=True)

    # Handover report (immutable once set, RNT-03)
    handover_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    handover_logged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    handover_receiver_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    handover_km: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    handover_fuel_note: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    handover_body_condition: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    handover_accessories: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    handover_attachment_ids_csv: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    handover_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)

    # Return report (separate fields, never overwrites handover, RNT-04)
    return_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    return_logged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    return_person_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    return_km: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    return_fuel_note: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    return_body_condition: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    return_accessories: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    return_attachment_ids_csv: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    return_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    late_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    extra_notes_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


# =============================================================================
# 7. TRANSSHIPMENT WAREHOUSE (WHS-01..06, BR-10..12)
# =============================================================================

class WarehouseLot(Base):
    __tablename__ = "warehouse_lots"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("service_orders.id"), unique=True, nullable=False, index=True)
    customer_id: Mapped[int] = mapped_column(ForeignKey("customers.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(20), default="WAITING_RECEIPT", nullable=False, index=True)  # WAITING_RECEIPT, IN_STORAGE, COMPLETED, CANCELLED
    expected_inbound_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expected_outbound_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    storage_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    first_inbound_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    closed_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    lines: Mapped[list["WarehouseLotLine"]] = relationship("WarehouseLotLine", back_populates="lot", cascade="all, delete-orphan")


class WarehouseLotLine(Base):
    __tablename__ = "warehouse_lot_lines"
    __table_args__ = (UniqueConstraint("lot_id", "item_code", name="uq_lot_item_code"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    lot_id: Mapped[int] = mapped_column(ForeignKey("warehouse_lots.id", ondelete="CASCADE"), nullable=False, index=True)
    item_code: Mapped[str] = mapped_column(String(60), nullable=False)
    item_name: Mapped[str] = mapped_column(String(200), nullable=False)
    unit_code: Mapped[str] = mapped_column(String(40), nullable=False)
    unit_name_snapshot: Mapped[str] = mapped_column(String(100), nullable=False)
    expected_qty: Mapped[int] = mapped_column(Integer, nullable=False)
    weight_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    lot: Mapped["WarehouseLot"] = relationship("WarehouseLot", back_populates="lines")


class WarehouseDocument(Base):
    __tablename__ = "warehouse_documents"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    lot_id: Mapped[int] = mapped_column(ForeignKey("warehouse_lots.id"), nullable=False, index=True)
    doc_type: Mapped[str] = mapped_column(String(30), nullable=False)  # INBOUND, OUTBOUND, ADJUSTMENT_IN_REDUCE, ADJUSTMENT_OUT_RESTORE
    status: Mapped[str] = mapped_column(String(30), default="DRAFT", nullable=False, index=True)  # DRAFT, POSTED, CANCELLED, PENDING_APPROVAL, REJECTED
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    counterparty_name: Mapped[str] = mapped_column(String(200), nullable=False)
    destination_or_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    discrepancy_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    linked_transport_order_id: Mapped[Optional[int]] = mapped_column(ForeignKey("service_orders.id"), nullable=True)
    source_document_id: Mapped[Optional[int]] = mapped_column(ForeignKey("warehouse_documents.id"), nullable=True)
    evidence_attachment_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    posted_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    approved_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True)
    approval_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    lines: Mapped[list["WarehouseDocumentLine"]] = relationship("WarehouseDocumentLine", back_populates="document", cascade="all, delete-orphan")


class WarehouseDocumentLine(Base):
    __tablename__ = "warehouse_document_lines"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(ForeignKey("warehouse_documents.id", ondelete="CASCADE"), nullable=False, index=True)
    lot_line_id: Mapped[int] = mapped_column(ForeignKey("warehouse_lot_lines.id"), nullable=False, index=True)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    condition_note: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    document: Mapped["WarehouseDocument"] = relationship("WarehouseDocument", back_populates="lines")


# =============================================================================
# 8. PAYMENT TRACKING (PAY-01..04, BR-13..14)
# =============================================================================

class Payment(Base):
    __tablename__ = "payments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("service_orders.id"), nullable=False, index=True)
    record_type: Mapped[str] = mapped_column(String(20), default="RECEIPT", nullable=False)  # RECEIPT, REVERSAL
    status: Mapped[str] = mapped_column(String(20), default="POSTED", nullable=False, index=True)  # POSTED, REVERSED
    amount_vnd: Mapped[int] = mapped_column(BigInteger, nullable=False)
    paid_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    method: Mapped[str] = mapped_column(String(30), nullable=False)  # CASH, BANK_TRANSFER
    bank_reference: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reversed_payment_id: Mapped[Optional[int]] = mapped_column(ForeignKey("payments.id"), unique=True, nullable=True)  # max 1 reversal (BR-14)
    reversal_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    evidence_attachment_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# =============================================================================
# 9. ATTACHMENTS, AUDIT LOG & IDEMPOTENCY (NFR-05/07/08, BR-17)
# =============================================================================

class Attachment(Base):
    __tablename__ = "attachments"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_filename: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(80), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    entity_type: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    entity_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    uploaded_by_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    correlation_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    actor_user_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    actor_username: Mapped[str] = mapped_column(String(80), nullable=False)
    actor_type: Mapped[str] = mapped_column(String(20), default="HUMAN", nullable=False)  # HUMAN, AI_ASSISTED, SYSTEM
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    entity_id: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    before_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    after_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class IdempotencyRecord(Base):
    __tablename__ = "idempotency_records"
    __table_args__ = (UniqueConstraint("scope", "idem_key", name="uq_idem_scope_key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    scope: Mapped[str] = mapped_column(String(120), nullable=False)
    idem_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status_code: Mapped[int] = mapped_column(Integer, nullable=False)
    response_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
