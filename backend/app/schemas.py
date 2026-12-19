from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field, field_validator, model_validator

from app.security import normalize_phone, sanitize_plain_text

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_name(v: str) -> str:
    s = sanitize_plain_text(v) or ""
    if not (1 <= len(s) <= 200):
        raise ValueError("Tên phải từ 1 đến 200 ký tự.")
    return s


def _validate_note(v: Optional[str]) -> Optional[str]:
    if v is None:
        return None
    s = sanitize_plain_text(v)
    if s is not None and len(s) > 2000:
        raise ValueError("Ghi chú tối đa 2.000 ký tự.")
    return s


def _validate_email(v: Optional[str]) -> Optional[str]:
    if v is None or not v.strip():
        return None
    s = v.strip()
    if len(s) > 200 or not EMAIL_RE.match(s):
        raise ValueError("Email không đúng định dạng.")
    return s


# =============================================================================
# AUTH & ADMIN SCHEMAS
# =============================================================================

class LoginIn(BaseModel):
    username: str = Field(..., min_length=1, max_length=80)
    password: str = Field(..., min_length=1, max_length=200)
    remember_me: bool = False


class ChangePasswordIn(BaseModel):
    old_password: str = Field(..., min_length=1, max_length=200)
    new_password: str = Field(..., min_length=8, max_length=200)


class UserCreateIn(BaseModel):
    username: str = Field(..., min_length=3, max_length=80)
    display_name: str
    email: Optional[str] = None
    password: str = Field(..., min_length=8, max_length=200)
    roles: list[str] = Field(..., min_length=1)
    must_change_password: bool = True

    @field_validator("display_name")
    @classmethod
    def check_dn(cls, v: str) -> str:
        return _validate_name(v)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: Optional[str]) -> Optional[str]:
        return _validate_email(v)


class UserUpdateIn(BaseModel):
    display_name: Optional[str] = None
    email: Optional[str] = None
    roles: Optional[list[str]] = None
    status: Optional[Literal["ACTIVE", "LOCKED"]] = None
    reason: Optional[str] = None
    version: Optional[int] = None

    @field_validator("display_name")
    @classmethod
    def check_dn(cls, v: Optional[str]) -> Optional[str]:
        return _validate_name(v) if v is not None else None

    @field_validator("email")
    @classmethod
    def check_email(cls, v: Optional[str]) -> Optional[str]:
        return _validate_email(v)

    @field_validator("reason")
    @classmethod
    def check_reason(cls, v: Optional[str]) -> Optional[str]:
        return _validate_note(v)


class ResetPasswordIn(BaseModel):
    new_password: str = Field(..., min_length=8, max_length=200)
    must_change_password: bool = True
    reason: Optional[str] = None


class MasterDataIn(BaseModel):
    category: Literal["VEHICLE_TYPE", "COUNT_UNIT", "WAREHOUSE_INFO"]
    code: str = Field(..., min_length=1, max_length=50)
    name: str
    description: Optional[str] = None
    metadata_json: Optional[str] = None
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        return _validate_name(v)


class MasterDataUpdateIn(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    metadata_json: Optional[str] = None
    is_active: Optional[bool] = None
    version: Optional[int] = None

    @field_validator("name")
    @classmethod
    def check_name(cls, v: Optional[str]) -> Optional[str]:
        return _validate_name(v) if v is not None else None

    @field_validator("description")
    @classmethod
    def check_description(cls, v: Optional[str]) -> Optional[str]:
        return _validate_note(v)


class CmsContentIn(BaseModel):
    slug: str = Field(..., min_length=2, max_length=100)
    page_type: Literal["HOME", "ABOUT", "SERVICE", "PROCESS", "FAQ", "CONTACT"]
    service_type: Optional[Literal["TRANSPORT", "RENTAL", "WAREHOUSE"]] = None
    title: str
    summary: Optional[str] = None
    content_html: str
    status: Literal["DRAFT", "PUBLISHED", "HIDDEN"] = "DRAFT"
    display_order: int = 0

    @field_validator("title")
    @classmethod
    def check_title(cls, v: str) -> str:
        return _validate_name(v)


class CmsContentUpdateIn(BaseModel):
    title: Optional[str] = None
    summary: Optional[str] = None
    content_html: Optional[str] = None
    status: Optional[Literal["DRAFT", "PUBLISHED", "HIDDEN"]] = None
    display_order: Optional[int] = None
    version: Optional[int] = None

    @field_validator("title")
    @classmethod
    def check_title(cls, v: Optional[str]) -> Optional[str]:
        return _validate_name(v) if v is not None else None

    @field_validator("summary")
    @classmethod
    def check_summary(cls, v: Optional[str]) -> Optional[str]:
        return _validate_note(v)


class BusinessDocumentCreateIn(BaseModel):
    doc_code: str = Field(..., min_length=3, max_length=40)
    doc_version: str = Field(..., min_length=1, max_length=20)
    doc_type: Literal["ORG", "POL", "SOP", "TPL", "FAQ", "GUIDE"]
    title: str = Field(..., min_length=3, max_length=250)
    status: Literal["ACTIVE", "SUPERSEDED", "DRAFT"] = "ACTIVE"
    visibility: Literal["PUBLIC", "INTERNAL"] = "INTERNAL"
    allowed_roles: list[str] = Field(default_factory=lambda: ["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"])
    applies_to: str = Field(default="", max_length=200)
    content_md: str = Field(..., min_length=10)
    reason: Optional[str] = Field(default=None, max_length=500)

    @field_validator("doc_code")
    @classmethod
    def check_doc_code(cls, v: str) -> str:
        s = v.strip().upper()
        if not re.match(r"^[A-Z0-9\-_]+$", s):
            raise ValueError("Mã tài liệu chỉ gồm chữ in hoa, số và dấu gạch ngang.")
        return s

    @field_validator("title")
    @classmethod
    def check_doc_title(cls, v: str) -> str:
        s = sanitize_plain_text(v) or ""
        if len(s) < 3 or len(s) > 250:
            raise ValueError("Tiêu đề tài liệu phải từ 3 đến 250 ký tự.")
        return s


class BusinessDocumentUpdateIn(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=250)
    status: Optional[Literal["ACTIVE", "SUPERSEDED", "DRAFT"]] = None
    visibility: Optional[Literal["PUBLIC", "INTERNAL"]] = None
    allowed_roles: Optional[list[str]] = None
    applies_to: Optional[str] = Field(default=None, max_length=200)
    content_md: Optional[str] = Field(default=None, min_length=10)
    reason: str = Field(..., min_length=3, max_length=500)

    @field_validator("title")
    @classmethod
    def check_doc_title(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = sanitize_plain_text(v) or ""
        if len(s) < 3 or len(s) > 250:
            raise ValueError("Tiêu đề tài liệu phải từ 3 đến 250 ký tự.")
        return s

    @field_validator("reason")
    @classmethod
    def check_reason(cls, v: str) -> str:
        s = sanitize_plain_text(v) or ""
        if len(s) < 3:
            raise ValueError("Lý do cập nhật phải từ 3 ký tự trở lên.")
        return s


# =============================================================================
# PUBLIC WEBSITE SCHEMAS (PUB-02, PUB-04)
# =============================================================================

class WarehouseRequestLineIn(BaseModel):
    item_name: str
    unit_code: str = Field(..., min_length=1, max_length=40)
    expected_qty: int = Field(..., gt=0)

    @field_validator("item_name")
    @classmethod
    def check_item(cls, v: str) -> str:
        return _validate_name(v)


class PublicRequestCreateIn(BaseModel):
    service_type: Literal["TRANSPORT", "RENTAL", "WAREHOUSE"]
    contact_org_name: str
    contact_name: str
    contact_phone: str
    contact_email: Optional[str] = None
    note: Optional[str] = None
    consent_accepted: bool = False

    # Transport fields
    pickup_address: Optional[str] = None
    delivery_address: Optional[str] = None
    cargo_description: Optional[str] = None
    weight_kg: Optional[float] = None
    planned_pickup_at: Optional[datetime] = None
    volume_m3: Optional[float] = None
    storage_requirement: Optional[str] = None

    # Rental fields
    vehicle_type_code: Optional[str] = None
    desired_capacity_kg: Optional[float] = None
    rental_start_at: Optional[datetime] = None
    rental_end_at: Optional[datetime] = None
    rental_purpose: Optional[str] = None

    # Warehouse fields
    warehouse_lines: Optional[list[WarehouseRequestLineIn]] = None
    planned_inbound_at: Optional[datetime] = None
    planned_outbound_at: Optional[datetime] = None

    @field_validator("contact_org_name", "contact_name")
    @classmethod
    def check_names(cls, v: str) -> str:
        return _validate_name(v)

    @field_validator("contact_phone")
    @classmethod
    def check_phone(cls, v: str) -> str:
        return normalize_phone(v)

    @field_validator("contact_email")
    @classmethod
    def check_email(cls, v: Optional[str]) -> Optional[str]:
        return _validate_email(v)

    @field_validator("note")
    @classmethod
    def check_note(cls, v: Optional[str]) -> Optional[str]:
        return _validate_note(v)


class PublicTrackingLookupIn(BaseModel):
    code: str = Field(..., min_length=3, max_length=40)
    token: str = Field(..., min_length=10, max_length=200)


# =============================================================================
# SALES & SERVICE ORDERS SCHEMAS (SAL-01..09)
# =============================================================================

class CustomerCreateIn(BaseModel):
    customer_type: Literal["INDIVIDUAL", "COMPANY"]
    name: str
    contact_name: str
    phone: str
    email: Optional[str] = None
    address: Optional[str] = None
    confirm_duplicate: bool = False
    duplicate_note: Optional[str] = None

    @field_validator("name", "contact_name")
    @classmethod
    def check_names(cls, v: str) -> str:
        return _validate_name(v)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str) -> str:
        return normalize_phone(v)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: Optional[str]) -> Optional[str]:
        return _validate_email(v)


class CustomerUpdateIn(BaseModel):
    customer_type: Optional[Literal["INDIVIDUAL", "COMPANY"]] = None
    name: Optional[str] = None
    contact_name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    status: Optional[Literal["ACTIVE", "INACTIVE"]] = None
    version: Optional[int] = None

    @field_validator("name", "contact_name")
    @classmethod
    def check_names(cls, v: Optional[str]) -> Optional[str]:
        return _validate_name(v) if v is not None else None

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: Optional[str]) -> Optional[str]:
        return normalize_phone(v) if v is not None else None

    @field_validator("email")
    @classmethod
    def check_email(cls, v: Optional[str]) -> Optional[str]:
        return _validate_email(v)

    @field_validator("address")
    @classmethod
    def check_address(cls, v: Optional[str]) -> Optional[str]:
        return _validate_note(v)


class RequestClarifyIn(BaseModel):
    customer_id: Optional[int] = None
    assigned_sal_id: Optional[int] = None
    status: Optional[Literal["NEW", "CLARIFYING", "CLOSED_LOST"]] = None
    clarification_notes: Optional[str] = None
    service_details: Optional[dict[str, Any]] = None
    closed_lost_reason: Optional[str] = None
    version: Optional[int] = None


class RequestReissueTokenIn(BaseModel):
    verification_method: str = Field(..., min_length=3, max_length=200)
    reason: str = Field(..., min_length=3, max_length=500)

    @field_validator("verification_method", "reason")
    @classmethod
    def check_reissue_text(cls, v: str) -> str:
        cleaned = (v or "").strip()
        if len(cleaned) < 3:
            raise ValueError("Trường này phải có ít nhất 3 ký tự hợp lệ (không được chỉ gồm khoảng trắng).")
        return cleaned


class InteractionCreateIn(BaseModel):
    channel: Literal["PHONE", "EMAIL", "IN_PERSON", "CORRECTION"]
    content: str
    occurred_at: datetime
    next_action: Optional[str] = None
    parent_interaction_id: Optional[int] = None

    @field_validator("content")
    @classmethod
    def check_content(cls, v: str) -> str:
        s = _validate_note(v) or ""
        if not s:
            raise ValueError("Nội dung trao đổi không được trống.")
        return s


class QuoteLineIn(BaseModel):
    description: str
    quantity: float = Field(..., gt=0)
    unit_label: str = Field(default="lần", min_length=1, max_length=50)
    unit_price_vnd: int = Field(..., ge=0)

    @field_validator("description")
    @classmethod
    def check_desc(cls, v: str) -> str:
        return _validate_name(v)


class QuoteCreateIn(BaseModel):
    request_id: int
    valid_until: date
    planned_start: Optional[datetime] = None
    planned_end: Optional[datetime] = None
    terms: Optional[str] = None
    lines: list[QuoteLineIn] = Field(..., min_length=1)
    previous_quote_id: Optional[int] = None


class QuoteUpdateIn(BaseModel):
    valid_until: Optional[date] = None
    planned_start: Optional[datetime] = None
    planned_end: Optional[datetime] = None
    terms: Optional[str] = None
    lines: Optional[list[QuoteLineIn]] = None
    version: Optional[int] = None


class QuoteRejectIn(BaseModel):
    response_channel: str = Field(..., min_length=2, max_length=50)
    response_note: str = Field(..., min_length=3, max_length=2000)
    response_evidence_attachment_id: Optional[int] = None


class QuoteAcceptAndCreateOrderIn(BaseModel):
    response_channel: str = Field(..., min_length=2, max_length=50)
    response_note: str = Field(..., min_length=3, max_length=2000)
    response_evidence_attachment_id: Optional[int] = None
    payment_due_date: date
    committed_start: Optional[datetime] = None
    committed_end: Optional[datetime] = None
    sender_contact: Optional[str] = None
    receiver_contact: Optional[str] = None


class OrderNoteUpdateIn(BaseModel):
    contact_note: Optional[str] = None
    version: Optional[int] = None


class SurchargeProposeIn(BaseModel):
    amount_vnd: int = Field(..., gt=0)
    reason: str = Field(..., min_length=3, max_length=2000)
    evidence_attachment_id: Optional[int] = None


class SurchargeDecisionIn(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]
    decision_note: str = Field(..., min_length=2, max_length=2000)


class OrderCancelIn(BaseModel):
    reason: str = Field(..., min_length=3, max_length=2000)


# =============================================================================
# TRANSPORT & RENTAL SCHEMAS (TRN-01..05, RNT-01..05)
# =============================================================================

class VehicleCreateIn(BaseModel):
    plate_number: str = Field(..., min_length=5, max_length=30)
    vehicle_type_code: str = Field(..., min_length=1, max_length=50)
    capacity_kg: float = Field(..., gt=0)
    description: Optional[str] = None
    status: Literal["ACTIVE", "MAINTENANCE", "INACTIVE"] = "ACTIVE"


class VehicleUpdateIn(BaseModel):
    plate_number: Optional[str] = None
    vehicle_type_code: Optional[str] = None
    capacity_kg: Optional[float] = Field(default=None, gt=0)
    description: Optional[str] = None
    status: Optional[Literal["ACTIVE", "MAINTENANCE", "INACTIVE"]] = None
    version: Optional[int] = None


class DriverCreateIn(BaseModel):
    name: str
    phone: str
    status: Literal["ACTIVE", "INACTIVE"] = "ACTIVE"

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        return _validate_name(v)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str) -> str:
        return normalize_phone(v)


class DriverUpdateIn(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[Literal["ACTIVE", "INACTIVE"]] = None
    version: Optional[int] = None

    @field_validator("name")
    @classmethod
    def check_name(cls, v: Optional[str]) -> Optional[str]:
        return _validate_name(v) if v is not None else None

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: Optional[str]) -> Optional[str]:
        return normalize_phone(v) if v is not None else None


class TripAssignIn(BaseModel):
    vehicle_id: int
    driver_id: int
    start_time: datetime
    end_time: datetime
    reason: Optional[str] = None


class TripPickupIn(BaseModel):
    occurred_at: datetime
    handover_person: str
    actual_weight_kg: float = Field(..., gt=0)
    condition_note: Optional[str] = None

    @field_validator("handover_person")
    @classmethod
    def check_person(cls, v: str) -> str:
        return _validate_name(v)


class TripInTransitIn(BaseModel):
    occurred_at: datetime
    note: Optional[str] = None


class TripDeliverIn(BaseModel):
    occurred_at: datetime
    receiver_name: str
    result_note: str
    delivered_success: bool = True
    attachment_ids: list[int] = Field(default_factory=list)


class TripCompleteIn(BaseModel):
    actual_release_at: datetime
    note: Optional[str] = None


class TripIncidentCreateIn(BaseModel):
    incident_type: str = Field(..., min_length=2, max_length=50)
    occurred_at: datetime
    description: str = Field(..., min_length=3, max_length=2000)
    handler_name: str
    expected_resolution_at: Optional[datetime] = None
    new_planned_end: Optional[datetime] = None


class TripIncidentResolveIn(BaseModel):
    resolution_note: str = Field(..., min_length=2, max_length=2000)


class RentalReserveIn(BaseModel):
    vehicle_id: int
    start_time: datetime
    end_time: datetime
    reason: Optional[str] = None


class RentalUnreserveIn(BaseModel):
    reason: str = Field(..., min_length=3, max_length=1000)


class RentalHandoverIn(BaseModel):
    occurred_at: datetime
    receiver_name: str
    handover_km: float = Field(..., ge=0)
    fuel_note: str = Field(..., min_length=1, max_length=200)
    body_condition: str = Field(..., min_length=2, max_length=2000)
    accessories: str = Field(..., min_length=1, max_length=1000)
    attachment_ids: list[int] = Field(..., min_length=1)


class RentalReturnIn(BaseModel):
    occurred_at: datetime
    return_person_name: str
    return_km: float = Field(..., ge=0)
    fuel_note: str = Field(..., min_length=1, max_length=200)
    body_condition: str = Field(..., min_length=2, max_length=2000)
    accessories: str = Field(..., min_length=1, max_length=1000)
    attachment_ids: list[int] = Field(..., min_length=1)
    mark_maintenance: bool = False


# =============================================================================
# WAREHOUSE SCHEMAS (WHS-01..06)
# =============================================================================

class LotLineCreateIn(BaseModel):
    item_code: str = Field(..., min_length=1, max_length=60)
    item_name: str
    unit_code: str = Field(..., min_length=1, max_length=40)
    expected_qty: int = Field(..., gt=0)
    weight_kg: Optional[float] = Field(default=None, gt=0)

    @field_validator("item_name")
    @classmethod
    def check_name(cls, v: str) -> str:
        return _validate_name(v)


class LotLineUpdateIn(BaseModel):
    item_code: Optional[str] = None
    item_name: Optional[str] = None
    unit_code: Optional[str] = None
    expected_qty: Optional[int] = Field(default=None, gt=0)
    weight_kg: Optional[float] = Field(default=None, gt=0)


class WarehouseDocLineIn(BaseModel):
    lot_line_id: int
    quantity: int = Field(..., gt=0)
    condition_note: Optional[str] = None


class WarehouseDocCreateIn(BaseModel):
    doc_type: Literal["INBOUND", "OUTBOUND"]
    occurred_at: datetime
    counterparty_name: str
    destination_or_note: Optional[str] = None
    discrepancy_reason: Optional[str] = None
    linked_transport_order_id: Optional[int] = None
    evidence_attachment_id: Optional[int] = None
    lines: list[WarehouseDocLineIn] = Field(..., min_length=1)


class WarehouseAdjustmentProposeIn(BaseModel):
    source_document_id: int
    lot_line_id: int
    quantity: int = Field(..., gt=0)
    reason: str = Field(..., min_length=3, max_length=2000)
    evidence_attachment_id: Optional[int] = None


class WarehouseAdjustmentDecisionIn(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]
    approval_note: str = Field(..., min_length=2, max_length=2000)


class WarehouseCloseIn(BaseModel):
    confirm_no_more_inbound: bool = False
    note: Optional[str] = None


# =============================================================================
# PAYMENT SCHEMAS (PAY-01..04)
# =============================================================================

class PaymentCreateIn(BaseModel):
    order_id: int
    amount_vnd: int = Field(..., gt=0)
    paid_at: datetime
    method: Literal["CASH", "BANK_TRANSFER"]
    bank_reference: Optional[str] = None
    note: Optional[str] = None
    evidence_attachment_id: Optional[int] = None

    @model_validator(mode="after")
    def check_bank_ref(self) -> "PaymentCreateIn":
        if self.method == "BANK_TRANSFER" and (not self.bank_reference or not self.bank_reference.strip()):
            raise ValueError("Chuyển khoản (BANK_TRANSFER) bắt buộc nhập mã tham chiếu chứng từ.")
        return self


class PaymentReverseIn(BaseModel):
    reason: str = Field(..., min_length=3, max_length=2000)

    @field_validator("reason")
    @classmethod
    def check_reverse_reason(cls, v: str) -> str:
        cleaned = (v or "").strip()
        if len(cleaned) < 3:
            raise ValueError("Lý do đảo khoản thu phải có ít nhất 3 ký tự hợp lệ (không được chỉ gồm khoảng trắng).")
        return cleaned


class OrderDueDateUpdateIn(BaseModel):
    payment_due_date: date
    reason: str = Field(..., min_length=3, max_length=1000)

    @field_validator("reason")
    @classmethod
    def check_due_date_reason(cls, v: str) -> str:
        cleaned = (v or "").strip()
        if len(cleaned) < 3:
            raise ValueError("Lý do đổi hạn thanh toán phải có ít nhất 3 ký tự hợp lệ.")
        return cleaned
