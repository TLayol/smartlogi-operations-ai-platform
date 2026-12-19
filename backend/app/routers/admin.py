from __future__ import annotations

import csv
import io
import json
from datetime import date, datetime, time, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.config import BASE_DIR, DATA_DIR, VN_TZ
from app.database import get_db
from app.models import (
    AuditLog,
    BusinessDocument,
    CmsContent,
    MasterDataItem,
    Payment,
    RentalRecord,
    ResourceBooking,
    ServiceOrder,
    ServiceRequest,
    TransportTrip,
    User,
    UserSession,
    Vehicle,
    WarehouseLot,
    WarehouseLotLine,
    utcnow,
)
from app.schemas import (
    BusinessDocumentCreateIn,
    BusinessDocumentUpdateIn,
    CmsContentIn,
    CmsContentUpdateIn,
    MasterDataIn,
    MasterDataUpdateIn,
    ResetPasswordIn,
    UserCreateIn,
    UserUpdateIn,
)
from app.security import (
    VALID_ROLES,
    csv_safe_cell,
    get_current_user,
    has_any_role,
    hash_password,
    require_roles,
    sanitize_cms_html,
)
from app.services.audit import log_audit
from app.services.common import check_version, compute_lot_line_stocks, compute_order_financials, ensure_utc, vn_now

router = APIRouter(prefix="/api/v1/admin", tags=["Admin, CMS, Audit & Dashboard (ADM-02..06, PUB-05)"])


def _count_active_admins(db: Session, exclude_user_id: Optional[int] = None) -> int:
    users = db.execute(select(User).where(User.status == "ACTIVE")).scalars().all()
    cnt = 0
    for u in users:
        if exclude_user_id and u.id == exclude_user_id:
            continue
        if "ADM" in u.roles:
            cnt += 1
    return cnt


# =============================================================================
# USERS & ROLES (ADM-02)
# =============================================================================

@router.get("/users")
def list_users(
    user: User = Depends(require_roles("ADM", "MGR", "SAL")),
    db: Session = Depends(get_db),
):
    q = select(User).order_by(User.id)
    users = db.execute(q).scalars().all()
    # SAL only needs ACTIVE SAL list for assignment; ADM/MGR see all
    if not has_any_role(user, ["ADM", "MGR"]):
        users = [u for u in users if u.status == "ACTIVE" and "SAL" in u.roles]
    return {
        "items": [
            {
                "id": u.id,
                "username": u.username,
                "display_name": u.display_name,
                "email": u.email,
                "roles": u.roles,
                "status": u.status,
                "must_change_password": u.must_change_password,
                "version": u.version,
                "created_at": ensure_utc(u.created_at).isoformat(),
            }
            for u in users
        ]
    }


@router.post("/users", status_code=201)
def create_user(
    payload: UserCreateIn,
    admin: User = Depends(require_roles("ADM")),
    db: Session = Depends(get_db),
):
    roles_clean = sorted({r.strip().upper() for r in payload.roles})
    if not roles_clean or not set(roles_clean).issubset(VALID_ROLES):
        raise HTTPException(status_code=422, detail={"error_code": "INVALID_ROLES", "message": "Danh sách vai trò không hợp lệ."})

    uname = payload.username.strip()
    if db.execute(select(User).where(User.username == uname)).scalar_one_or_none():
        raise HTTPException(status_code=409, detail={"error_code": "DUPLICATE_USERNAME", "message": "Tên đăng nhập đã tồn tại."})

    u = User(
        username=uname,
        display_name=payload.display_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        roles_csv=",".join(roles_clean),
        status="ACTIVE",
        must_change_password=payload.must_change_password,
    )
    db.add(u)
    db.flush()
    log_audit(db, actor=admin, entity_type="User", entity_id=u.id, action="CREATE_USER", after={"username": u.username, "roles": roles_clean})
    db.commit()
    return {"id": u.id, "username": u.username, "display_name": u.display_name, "roles": u.roles, "status": u.status, "version": u.version}


@router.patch("/users/{user_id}")
def update_user(
    user_id: int,
    payload: UserUpdateIn,
    admin: User = Depends(require_roles("ADM")),
    db: Session = Depends(get_db),
):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy tài khoản."})
    check_version(u.version, payload.version, "Tài khoản")

    before = {"display_name": u.display_name, "roles": u.roles, "status": u.status}

    new_roles = u.roles
    if payload.roles is not None:
        new_roles = sorted({r.strip().upper() for r in payload.roles})
        if not new_roles or not set(new_roles).issubset(VALID_ROLES):
            raise HTTPException(status_code=422, detail={"error_code": "INVALID_ROLES", "message": "Danh sách vai trò không hợp lệ."})

    new_status = payload.status if payload.status is not None else u.status

    # ADM-02 / NEG-22: Never lock or strip ADM role from the last active ADM
    was_active_adm = u.status == "ACTIVE" and "ADM" in u.roles
    will_be_active_adm = new_status == "ACTIVE" and "ADM" in new_roles
    if was_active_adm and not will_be_active_adm:
        if _count_active_admins(db, exclude_user_id=u.id) == 0:
            raise HTTPException(
                status_code=409,
                detail={"error_code": "LAST_ADMIN_PROTECTED", "message": "Không được khóa hoặc bỏ quyền của tài khoản ADM hoạt động cuối cùng (ADM-02)."},
            )

    if payload.display_name is not None:
        u.display_name = payload.display_name
    if payload.email is not None:
        u.email = payload.email
    u.roles_csv = ",".join(new_roles)
    u.status = new_status
    u.version += 1

    # Locking immediately revokes all active sessions (NEG-22)
    if u.status != "ACTIVE":
        db.execute(update(UserSession).where(UserSession.user_id == u.id).values(revoked=True))

    log_audit(
        db,
        actor=admin,
        entity_type="User",
        entity_id=u.id,
        action="UPDATE_USER",
        before=before,
        after={"display_name": u.display_name, "roles": u.roles, "status": u.status},
        reason=payload.reason,
    )
    db.commit()
    return {"id": u.id, "username": u.username, "display_name": u.display_name, "roles": u.roles, "status": u.status, "version": u.version}


@router.post("/users/{user_id}/reset-password")
def reset_user_password(
    user_id: int,
    payload: ResetPasswordIn,
    admin: User = Depends(require_roles("ADM")),
    db: Session = Depends(get_db),
):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy tài khoản."})
    u.password_hash = hash_password(payload.new_password)
    u.must_change_password = payload.must_change_password
    u.locked_until = None
    u.failed_login_count = 0
    u.version += 1
    # ADM-02 / NEG-22: Resetting password revokes all existing sessions immediately
    db.execute(update(UserSession).where(UserSession.user_id == u.id).values(revoked=True))
    log_audit(db, actor=admin, entity_type="User", entity_id=u.id, action="RESET_PASSWORD", reason=payload.reason)
    db.commit()
    return {"ok": True, "message": "Đã đặt lại mật khẩu và vô hiệu hóa toàn bộ phiên cũ."}


# =============================================================================
# MASTER DATA (ADM-03)
# =============================================================================

@router.get("/master-data")
def list_master_data(
    category: Optional[str] = None,
    active_only: bool = False,
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = select(MasterDataItem).order_by(MasterDataItem.category, MasterDataItem.code)
    if category:
        q = q.where(MasterDataItem.category == category.upper())
    if active_only:
        q = q.where(MasterDataItem.is_active == True)  # noqa: E712
    items = db.execute(q).scalars().all()
    return {
        "items": [
            {
                "id": i.id,
                "category": i.category,
                "code": i.code,
                "name": i.name,
                "description": i.description,
                "is_active": i.is_active,
                "version": i.version,
            }
            for i in items
        ]
    }


@router.post("/master-data", status_code=201)
def create_master_data(
    payload: MasterDataIn,
    admin: User = Depends(require_roles("ADM")),
    db: Session = Depends(get_db),
):
    code = payload.code.strip().upper()
    exists = db.execute(
        select(MasterDataItem).where(MasterDataItem.category == payload.category, MasterDataItem.code == code)
    ).scalar_one_or_none()
    if exists:
        raise HTTPException(status_code=409, detail={"error_code": "DUPLICATE_CODE", "message": "Mã danh mục đã tồn tại."})
    item = MasterDataItem(
        category=payload.category,
        code=code,
        name=payload.name,
        description=payload.description,
        metadata_json=payload.metadata_json,
        is_active=payload.is_active,
    )
    db.add(item)
    db.flush()
    log_audit(db, actor=admin, entity_type="MasterData", entity_id=f"{item.category}:{item.code}", action="CREATE", after={"name": item.name})
    db.commit()
    return {"id": item.id, "category": item.category, "code": item.code, "name": item.name, "is_active": item.is_active, "version": item.version}


@router.patch("/master-data/{item_id}")
def update_master_data(
    item_id: int,
    payload: MasterDataUpdateIn,
    admin: User = Depends(require_roles("ADM")),
    db: Session = Depends(get_db),
):
    item = db.get(MasterDataItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy danh mục."})
    check_version(item.version, payload.version, "Danh mục")

    # ADM-03 / NEG-14: Prevent renaming a COUNT_UNIT already referenced by warehouse lines
    if item.category == "COUNT_UNIT" and payload.name is not None and payload.name.strip() != item.name:
        used = db.execute(select(WarehouseLotLine).where(WarehouseLotLine.unit_code == item.code).limit(1)).scalar_one_or_none()
        if used:
            raise HTTPException(
                status_code=409,
                detail={"error_code": "UNIT_IN_USE", "message": "Không đổi tên/ý nghĩa đơn vị đếm đã phát sinh giao dịch kho; hãy tạo mã đơn vị mới (ADM-03)."},
            )

    before = {"name": item.name, "is_active": item.is_active}
    if payload.name is not None:
        item.name = payload.name.strip()
    if payload.description is not None:
        item.description = payload.description
    if payload.metadata_json is not None:
        item.metadata_json = payload.metadata_json
    if payload.is_active is not None:
        item.is_active = payload.is_active
    item.version += 1
    log_audit(db, actor=admin, entity_type="MasterData", entity_id=f"{item.category}:{item.code}", action="UPDATE", before=before, after={"name": item.name, "is_active": item.is_active})
    db.commit()
    return {"id": item.id, "category": item.category, "code": item.code, "name": item.name, "is_active": item.is_active, "version": item.version}


# =============================================================================
# CMS CONTENT MANAGEMENT (PUB-05)
# =============================================================================

@router.get("/cms")
def list_cms_admin(
    _admin: User = Depends(require_roles("ADM", "MGR")),
    db: Session = Depends(get_db),
):
    items = db.execute(select(CmsContent).order_by(CmsContent.display_order, CmsContent.id)).scalars().all()
    return {
        "items": [
            {
                "id": c.id,
                "slug": c.slug,
                "page_type": c.page_type,
                "service_type": c.service_type,
                "title": c.title,
                "summary": c.summary,
                "content_html": c.content_html,
                "status": c.status,
                "display_order": c.display_order,
                "version": c.version,
                "updated_at": c.updated_at.isoformat(),
            }
            for c in items
        ]
    }


@router.post("/cms", status_code=201)
def create_cms_content(
    payload: CmsContentIn,
    admin: User = Depends(require_roles("ADM")),
    db: Session = Depends(get_db),
):
    slug = payload.slug.strip().lower()
    if db.execute(select(CmsContent).where(CmsContent.slug == slug)).scalar_one_or_none():
        raise HTTPException(status_code=409, detail={"error_code": "DUPLICATE_SLUG", "message": "Slug đã tồn tại."})
    item = CmsContent(
        slug=slug,
        page_type=payload.page_type,
        service_type=payload.service_type,
        title=payload.title,
        summary=payload.summary,
        content_html=sanitize_cms_html(payload.content_html),
        status=payload.status,
        display_order=payload.display_order,
        updated_by_id=admin.id,
    )
    db.add(item)
    db.flush()
    log_audit(db, actor=admin, entity_type="CmsContent", entity_id=item.slug, action="CREATE", after={"status": item.status, "title": item.title})
    db.commit()
    return {"id": item.id, "slug": item.slug, "status": item.status, "content_html": item.content_html, "version": item.version}


@router.patch("/cms/{cms_id}")
def update_cms_content(
    cms_id: int,
    payload: CmsContentUpdateIn,
    admin: User = Depends(require_roles("ADM")),
    db: Session = Depends(get_db),
):
    item = db.get(CmsContent, cms_id)
    if not item:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy nội dung CMS."})
    check_version(item.version, payload.version, "Nội dung CMS")

    new_status = payload.status if payload.status is not None else item.status
    # PUB-05: Prevent hiding last published SERVICE page or last CONTACT page
    if item.status == "PUBLISHED" and new_status != "PUBLISHED":
        if item.page_type == "SERVICE":
            other_services = db.execute(
                select(func.count(CmsContent.id)).where(
                    CmsContent.page_type == "SERVICE", CmsContent.status == "PUBLISHED", CmsContent.id != item.id
                )
            ).scalar_one()
            if other_services == 0:
                raise HTTPException(status_code=409, detail={"error_code": "LAST_SERVICE_PAGE", "message": "Không cho phép ẩn cả ba trang dịch vụ khi website đang phục vụ khách hàng (PUB-05)."})
        if item.page_type == "CONTACT":
            other_contacts = db.execute(
                select(func.count(CmsContent.id)).where(
                    CmsContent.page_type == "CONTACT", CmsContent.status == "PUBLISHED", CmsContent.id != item.id
                )
            ).scalar_one()
            if other_contacts == 0:
                raise HTTPException(status_code=409, detail={"error_code": "LAST_CONTACT_PAGE", "message": "Không cho phép ẩn phương thức liên hệ cuối cùng (PUB-05)."})

    before = {"title": item.title, "status": item.status}
    if payload.title is not None:
        item.title = payload.title
    if payload.summary is not None:
        item.summary = payload.summary
    if payload.content_html is not None:
        item.content_html = sanitize_cms_html(payload.content_html)
    item.status = new_status
    if payload.display_order is not None:
        item.display_order = payload.display_order
    item.updated_by_id = admin.id
    item.version += 1
    log_audit(db, actor=admin, entity_type="CmsContent", entity_id=item.slug, action="UPDATE", before=before, after={"title": item.title, "status": item.status})
    db.commit()
    return {"id": item.id, "slug": item.slug, "status": item.status, "content_html": item.content_html, "version": item.version}


# =============================================================================
# BUSINESS DOCUMENTS REGISTRY & INTERNAL LIBRARY (ADM-04, POL-COM-002, POL-COM-003)
# =============================================================================

def _can_access_business_doc(user: User, d: BusinessDocument) -> bool:
    user_roles = set(user.roles)
    is_governance = bool(user_roles.intersection({"MGR", "ADM"}))
    # POL-COM-003 v1.1: Operational roles (SAL/DSP/WHS/FIN) MUST ONLY see ACTIVE documents
    if d.status != "ACTIVE" and not is_governance:
        return False
    if is_governance or d.visibility == "PUBLIC":
        return True
    allowed = {r.strip().upper() for r in d.allowed_roles_csv.split(",") if r.strip()}
    return bool(user_roles.intersection(allowed))


def _serialize_business_doc(d: BusinessDocument, include_content: bool = True) -> dict:
    payload = {
        "id": d.id,
        "doc_code": d.doc_code,
        "doc_version": d.doc_version,
        "doc_type": d.doc_type,
        "title": d.title,
        "status": d.status,
        "visibility": d.visibility,
        "allowed_roles": [r.strip() for r in d.allowed_roles_csv.split(",") if r.strip()],
        "applies_to": d.applies_to,
        "char_count": len(d.content_md),
        "word_count": len(d.content_md.split()),
        "created_at": ensure_utc(d.created_at).isoformat(),
    }
    if include_content:
        payload["content_md"] = d.content_md
    return payload


@router.get("/business-documents")
def list_business_documents(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    visibility: Optional[str] = None,
    doc_type: Optional[str] = None,
    q: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = select(BusinessDocument).order_by(BusinessDocument.doc_code, BusinessDocument.doc_version.desc())
    if status_filter:
        stmt = stmt.where(BusinessDocument.status == status_filter.strip().upper())
    if visibility:
        stmt = stmt.where(BusinessDocument.visibility == visibility.strip().upper())
    if doc_type:
        stmt = stmt.where(BusinessDocument.doc_type == doc_type.strip().upper())
    docs = db.execute(stmt).scalars().all()

    kw = q.strip().lower() if q and q.strip() else None
    visible = []
    for d in docs:
        if not _can_access_business_doc(user, d):
            continue
        if kw and kw not in d.doc_code.lower() and kw not in d.title.lower() and kw not in d.applies_to.lower() and kw not in d.content_md.lower():
            continue
        visible.append(_serialize_business_doc(d, include_content=True))
    return {"total": len(visible), "items": visible}


@router.get("/business-documents/{doc_id}")
def get_business_document(
    doc_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """NFR-01 / POL-COM-002 / POL-COM-003: Direct ID access strictly enforces role & ACTIVE-only guards."""
    d = db.get(BusinessDocument, doc_id)
    if not d:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy tài liệu nghiệp vụ."})
    if not _can_access_business_doc(user, d):
        raise HTTPException(status_code=403, detail={"error_code": "FORBIDDEN", "message": "Bạn không có quyền xem tài liệu hoặc phiên bản lịch sử này (POL-COM-002/003)."})
    return _serialize_business_doc(d, include_content=True)


@router.post("/business-documents", status_code=201)
def create_business_document(
    payload: BusinessDocumentCreateIn,
    admin: User = Depends(require_roles("ADM")),
    db: Session = Depends(get_db),
):
    """ADM-04 / POL-COM-003: Publish a new document or new version; auto-supersedes previous ACTIVE version."""
    roles_clean = sorted({r.strip().upper() for r in payload.allowed_roles})
    if not roles_clean or not set(roles_clean).issubset(VALID_ROLES):
        raise HTTPException(status_code=422, detail={"error_code": "INVALID_ROLES", "message": "Danh sách vai trò được xem không hợp lệ."})

    exists = db.execute(
        select(BusinessDocument).where(
            BusinessDocument.doc_code == payload.doc_code,
            BusinessDocument.doc_version == payload.doc_version.strip(),
        )
    ).scalar_one_or_none()
    if exists:
        raise HTTPException(
            status_code=409,
            detail={"error_code": "DUPLICATE_DOC_VERSION", "message": f"Tài liệu {payload.doc_code} phiên bản v{payload.doc_version} đã tồn tại."},
        )

    superseded_versions: list[str] = []
    if payload.status == "ACTIVE":
        prev_actives = db.execute(
            select(BusinessDocument).where(
                BusinessDocument.doc_code == payload.doc_code,
                BusinessDocument.status == "ACTIVE",
            )
        ).scalars().all()
        for prev in prev_actives:
            prev.status = "SUPERSEDED"
            superseded_versions.append(prev.doc_version)

    doc = BusinessDocument(
        doc_code=payload.doc_code,
        doc_version=payload.doc_version.strip(),
        doc_type=payload.doc_type,
        title=payload.title,
        status=payload.status,
        visibility=payload.visibility,
        allowed_roles_csv=",".join(roles_clean),
        applies_to=payload.applies_to.strip(),
        content_md=payload.content_md.strip(),
    )
    db.add(doc)
    db.flush()

    log_audit(
        db,
        actor=admin,
        entity_type="BusinessDocument",
        entity_id=f"{doc.doc_code}:v{doc.doc_version}",
        action="CREATE_DOCUMENT",
        after={
            "status": doc.status,
            "visibility": doc.visibility,
            "allowed_roles": roles_clean,
            "auto_superseded_versions": superseded_versions,
        },
        reason=payload.reason or "Ban hành tài liệu nghiệp vụ mới",
    )
    db.commit()
    return _serialize_business_doc(doc, include_content=True)


@router.patch("/business-documents/{doc_id}")
def update_business_document(
    doc_id: int,
    payload: BusinessDocumentUpdateIn,
    admin: User = Depends(require_roles("ADM")),
    db: Session = Depends(get_db),
):
    """ADM-04 / POL-COM-003: Update metadata/content/status of a business document with mandatory audit reason."""
    doc = db.get(BusinessDocument, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy tài liệu nghiệp vụ."})

    before = {
        "title": doc.title,
        "status": doc.status,
        "visibility": doc.visibility,
        "allowed_roles": doc.allowed_roles_csv,
    }
    superseded_versions: list[str] = []

    if payload.allowed_roles is not None:
        roles_clean = sorted({r.strip().upper() for r in payload.allowed_roles})
        if not roles_clean or not set(roles_clean).issubset(VALID_ROLES):
            raise HTTPException(status_code=422, detail={"error_code": "INVALID_ROLES", "message": "Danh sách vai trò được xem không hợp lệ."})
        doc.allowed_roles_csv = ",".join(roles_clean)

    if payload.status is not None:
        if payload.status == "ACTIVE" and doc.status != "ACTIVE":
            prev_actives = db.execute(
                select(BusinessDocument).where(
                    BusinessDocument.doc_code == doc.doc_code,
                    BusinessDocument.status == "ACTIVE",
                    BusinessDocument.id != doc.id,
                )
            ).scalars().all()
            for prev in prev_actives:
                prev.status = "SUPERSEDED"
                superseded_versions.append(prev.doc_version)
        doc.status = payload.status

    if payload.title is not None:
        doc.title = payload.title.strip()
    if payload.visibility is not None:
        doc.visibility = payload.visibility
    if payload.applies_to is not None:
        doc.applies_to = payload.applies_to.strip()
    if payload.content_md is not None:
        doc.content_md = payload.content_md.strip()

    log_audit(
        db,
        actor=admin,
        entity_type="BusinessDocument",
        entity_id=f"{doc.doc_code}:v{doc.doc_version}",
        action="UPDATE_DOCUMENT",
        before=before,
        after={
            "title": doc.title,
            "status": doc.status,
            "visibility": doc.visibility,
            "allowed_roles": doc.allowed_roles_csv,
            "auto_superseded_versions": superseded_versions,
        },
        reason=payload.reason,
    )
    db.commit()
    return _serialize_business_doc(doc, include_content=True)


# =============================================================================
# AUDIT LOG (ADM-04) — READ-ONLY, IMMUTABLE
# =============================================================================

@router.get("/audit-logs")
def list_audit_logs(
    entity_type: Optional[str] = None,
    entity_id: Optional[str] = None,
    actor_username: Optional[str] = None,
    action: Optional[str] = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=200),
    _user: User = Depends(require_roles("MGR", "ADM")),
    db: Session = Depends(get_db),
):
    q = select(AuditLog)
    if entity_type:
        q = q.where(AuditLog.entity_type == entity_type)
    if entity_id:
        q = q.where(AuditLog.entity_id.ilike(f"%{entity_id.strip()}%"))
    if actor_username:
        q = q.where(AuditLog.actor_username.ilike(f"%{actor_username.strip()}%"))
    if action:
        q = q.where(AuditLog.action == action.upper())

    total = db.execute(select(func.count()).select_from(q.subquery())).scalar_one()
    items = db.execute(q.order_by(AuditLog.id.desc()).offset((page - 1) * page_size).limit(page_size)).scalars().all()
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": [
            {
                "id": a.id,
                "correlation_id": a.correlation_id,
                "actor_username": a.actor_username,
                "actor_type": a.actor_type,
                "entity_type": a.entity_type,
                "entity_id": a.entity_id,
                "action": a.action,
                "before_json": a.before_json,
                "after_json": a.after_json,
                "reason": a.reason,
                "created_at": ensure_utc(a.created_at).isoformat(),
            }
            for a in items
        ],
    }


# =============================================================================
# ROLE-SCOPED DASHBOARD (ADM-05)
# =============================================================================

@router.get("/dashboard")
def get_dashboard(
    date_from: Optional[date] = None,
    date_to: Optional[date] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """ADM-05: Role-filtered live snapshot metrics + optional VN-timezone date-range flow metrics."""
    roles = set(user.roles)
    now_utc = utcnow()
    snapshot: dict = {"as_of": now_utc.isoformat(), "roles": user.roles}

    # Sales metrics
    if roles.intersection({"SAL", "MGR"}):
        new_reqs = db.execute(select(func.count(ServiceRequest.id)).where(ServiceRequest.status == "NEW")).scalar_one()
        unassigned_reqs = db.execute(
            select(func.count(ServiceRequest.id)).where(
                ServiceRequest.assigned_sal_id.is_(None), ServiceRequest.status.in_(("NEW", "CLARIFYING"))
            )
        ).scalar_one()
        snapshot["sales"] = {"requests_new": new_reqs, "requests_unassigned": unassigned_reqs}

    # Orders summary (scoped by role)
    all_orders = db.execute(select(ServiceOrder)).scalars().all()
    if roles.intersection({"SAL", "DSP", "WHS", "FIN", "MGR"}):
        by_service: dict[str, dict[str, int]] = {
            "TRANSPORT": {"CONFIRMED": 0, "IN_PROGRESS": 0, "COMPLETED": 0, "CANCELLED": 0},
            "RENTAL": {"CONFIRMED": 0, "IN_PROGRESS": 0, "COMPLETED": 0, "CANCELLED": 0},
            "WAREHOUSE": {"CONFIRMED": 0, "IN_PROGRESS": 0, "COMPLETED": 0, "CANCELLED": 0},
        }
        for o in all_orders:
            if o.service_type == "TRANSPORT" and not roles.intersection({"DSP", "SAL", "FIN", "MGR"}):
                continue
            if o.service_type == "RENTAL" and not roles.intersection({"DSP", "SAL", "FIN", "MGR"}):
                continue
            if o.service_type == "WAREHOUSE" and not roles.intersection({"WHS", "SAL", "FIN", "MGR"}):
                continue
            by_service[o.service_type][o.status] = by_service[o.service_type].get(o.status, 0) + 1
        snapshot["orders_by_service"] = by_service

    # Fleet & Dispatch metrics
    if roles.intersection({"DSP", "MGR"}):
        vehicles = db.execute(select(Vehicle)).scalars().all()
        in_use_vehicle_ids = set(
            db.execute(select(ResourceBooking.vehicle_id).where(ResourceBooking.status == "IN_USE")).scalars().all()
        )
        trips = db.execute(select(TransportTrip)).scalars().all()
        trips_in_progress = sum(1 for t in trips if t.status in ("PICKED_UP", "IN_TRANSIT", "DELIVERED"))
        trips_overdue = sum(
            1
            for t in trips
            if t.planned_end and ensure_utc(t.planned_end) < now_utc and t.status not in ("DELIVERED", "COMPLETED", "CANCELLED")
        )
        rentals = db.execute(select(RentalRecord)).scalars().all()
        rentals_in_progress = sum(1 for r in rentals if r.status in ("HANDED_OVER", "RETURNED"))
        rentals_overdue = sum(
            1 for r in rentals if r.status == "HANDED_OVER" and r.planned_end and ensure_utc(r.planned_end) < now_utc
        )
        snapshot["operations_fleet"] = {
            "vehicles_total": len(vehicles),
            "vehicles_in_use": len(in_use_vehicle_ids),
            "vehicles_maintenance": sum(1 for v in vehicles if v.status == "MAINTENANCE"),
            "trips_in_progress": trips_in_progress,
            "trips_overdue": trips_overdue,
            "rentals_in_progress": rentals_in_progress,
            "rentals_overdue": rentals_overdue,
        }

    # Warehouse snapshot (does NOT sum across different units per BR-10 / ADM-05)
    if roles.intersection({"WHS", "MGR"}):
        lots = db.execute(select(WarehouseLot).where(WarehouseLot.status == "IN_STORAGE")).scalars().all()
        lots_with_stock = 0
        for lot in lots:
            stocks = compute_lot_line_stocks(db, lot.id)
            if any(s["current_stock"] > 0 for s in stocks.values()):
                lots_with_stock += 1
        snapshot["warehouse"] = {
            "lots_in_storage": len(lots),
            "lots_with_positive_stock": lots_with_stock,
        }

    # Finance snapshot (ONLY FIN, MGR, SAL — never leaked to DSP/WHS/ADM-only per ADM-05)
    if roles.intersection({"FIN", "MGR", "SAL"}):
        total_receivable = 0
        total_collected = 0
        total_remaining = 0
        overdue_orders_count = 0
        for o in all_orders:
            if o.status == "CANCELLED":
                continue
            fin = compute_order_financials(db, o)
            total_receivable += fin["total_receivable_vnd"]
            total_collected += fin["total_collected_vnd"]
            total_remaining += fin["remaining_vnd"]
            if fin["is_overdue"]:
                overdue_orders_count += 1
        snapshot["finance"] = {
            "total_receivable_vnd": total_receivable,
            "total_collected_vnd": total_collected,
            "total_remaining_vnd": total_remaining,
            "overdue_payment_orders": overdue_orders_count,
        }

    # System administration & governance snapshot (ADM & MGR only — zero business/finance leakage per NEG-21)
    if roles.intersection({"ADM", "MGR"}):
        all_users = db.execute(select(User)).scalars().all()
        cms_items = db.execute(select(CmsContent)).scalars().all()
        md_items = db.execute(select(MasterDataItem)).scalars().all()
        biz_docs = db.execute(select(BusinessDocument)).scalars().all()
        audit_total = db.execute(select(func.count(AuditLog.id))).scalar_one()
        snapshot["system_admin"] = {
            "users_total": len(all_users),
            "users_active": sum(1 for u in all_users if u.status == "ACTIVE"),
            "users_locked": sum(1 for u in all_users if u.status == "LOCKED"),
            "active_admins": sum(1 for u in all_users if u.status == "ACTIVE" and "ADM" in (u.roles or [])),
            "cms_published": sum(1 for c in cms_items if c.status == "PUBLISHED"),
            "cms_draft": sum(1 for c in cms_items if c.status == "DRAFT"),
            "cms_hidden": sum(1 for c in cms_items if c.status == "HIDDEN"),
            "master_data_active": sum(1 for m in md_items if bool(m.is_active)),
            "master_data_inactive": sum(1 for m in md_items if not bool(m.is_active)),
            "docs_active": sum(1 for d in biz_docs if d.status == "ACTIVE"),
            "docs_superseded": sum(1 for d in biz_docs if d.status == "SUPERSEDED"),
            "audit_logs_total": int(audit_total),
        }

    # Optional flow metrics within [date_from 00:00:00 VN, date_to 23:59:59 VN]
    if date_from and date_to:
        start_utc = datetime.combine(date_from, time(0, 0, 0), tzinfo=VN_TZ).astimezone(timezone.utc)
        end_utc = datetime.combine(date_to, time(23, 59, 59, 999999), tzinfo=VN_TZ).astimezone(timezone.utc)
        flow: dict = {"date_from": date_from.isoformat(), "date_to": date_to.isoformat()}
        if roles.intersection({"SAL", "MGR"}):
            flow["new_requests_created"] = db.execute(
                select(func.count(ServiceRequest.id)).where(
                    ServiceRequest.created_at >= start_utc, ServiceRequest.created_at <= end_utc
                )
            ).scalar_one()
        if roles.intersection({"SAL", "DSP", "WHS", "FIN", "MGR"}):
            flow["orders_confirmed"] = db.execute(
                select(func.count(ServiceOrder.id)).where(
                    ServiceOrder.created_at >= start_utc, ServiceOrder.created_at <= end_utc
                )
            ).scalar_one()
            flow["orders_completed"] = db.execute(
                select(func.count(ServiceOrder.id)).where(
                    ServiceOrder.completed_at.is_not(None),
                    ServiceOrder.completed_at >= start_utc,
                    ServiceOrder.completed_at <= end_utc,
                )
            ).scalar_one()
        if roles.intersection({"FIN", "MGR"}):
            receipts = db.execute(
                select(func.coalesce(func.sum(Payment.amount_vnd), 0)).where(
                    Payment.record_type == "RECEIPT", Payment.paid_at >= start_utc, Payment.paid_at <= end_utc
                )
            ).scalar_one()
            reversals = db.execute(
                select(func.coalesce(func.sum(Payment.amount_vnd), 0)).where(
                    Payment.record_type == "REVERSAL", Payment.paid_at >= start_utc, Payment.paid_at <= end_utc
                )
            ).scalar_one()
            flow["net_collected_vnd"] = int(receipts) - int(reversals)
        if roles.intersection({"ADM", "MGR"}):
            flow["audit_logs_in_period"] = int(
                db.execute(
                    select(func.count(AuditLog.id)).where(
                        AuditLog.created_at >= start_utc, AuditLog.created_at <= end_utc
                    )
                ).scalar_one()
            )
        snapshot["period_flow"] = flow

    return snapshot


# =============================================================================
# CSV EXPORT WITH FORMULA INJECTION PROTECTION (ADM-06)
# =============================================================================

@router.get("/reports/export")
def export_csv_report(
    report_type: str = Query(..., pattern="^(orders|debts)$"),
    user: User = Depends(require_roles("MGR", "FIN", "SAL")),
    db: Session = Depends(get_db),
):
    buf = io.StringIO()
    writer = csv.writer(buf)
    now_str = vn_now().strftime("%Y-%m-%d %H:%M:%S %Z")
    orders = db.execute(select(ServiceOrder).order_by(ServiceOrder.id.desc())).scalars().all()

    if report_type == "orders":
        writer.writerow(["MaDon", "LoaiDichVu", "TrangThai", "NgayTao", "GiaBaoGiaVND", "PhaiThuVND", "DaThuVND", "ConLaiVND", "TrangThaiThanhToan", "XuatLuc"])
        for o in orders:
            fin = compute_order_financials(db, o)
            writer.writerow([
                csv_safe_cell(o.code),
                csv_safe_cell(o.service_type),
                csv_safe_cell(o.status),
                csv_safe_cell(o.created_at.date().isoformat()),
                fin["quoted_total_vnd"],
                fin["total_receivable_vnd"],
                fin["total_collected_vnd"],
                fin["remaining_vnd"],
                csv_safe_cell(fin["payment_status"]),
                now_str,
            ])
    else:
        writer.writerow(["MaDon", "LoaiDichVu", "HanThanhToan", "QuaHan", "TongPhaiThuVND", "DaThuVND", "ConPhaiThuVND", "TrangThaiThanhToan"])
        for o in orders:
            if o.status == "CANCELLED":
                continue
            fin = compute_order_financials(db, o)
            writer.writerow([
                csv_safe_cell(o.code),
                csv_safe_cell(o.service_type),
                fin["payment_due_date"],
                "YES" if fin["is_overdue"] else "NO",
                fin["total_receivable_vnd"],
                fin["total_collected_vnd"],
                fin["remaining_vnd"],
                csv_safe_cell(fin["payment_status"]),
            ])

    log_audit(db, actor=user, entity_type="ReportExport", entity_id=report_type, action="EXPORT_CSV", after={"rows": len(orders)})
    db.commit()
    buf.seek(0)
    filename = f"report_{report_type}_{vn_now().strftime('%Y%m%d_%H%M%S')}.csv"
    return StreamingResponse(
        iter(["\ufeff" + buf.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# =============================================================================
# STORAGE FOOTPRINT & RAW CRAWLED ARCHIVE INSPECTOR (ADM-ONLY)
# =============================================================================

def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    if path.is_file():
        return path.stat().st_size
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


@router.get("/storage-and-archive")
def get_storage_and_raw_archive(
    _admin: User = Depends(require_roles("ADM")),
    db: Session = Depends(get_db),
):
    """ADM-only live disk footprint telemetry + catalog of all raw crawled reference archives (including unused parts)."""
    sections = [
        ("backend_code", "Mã nguồn Backend (FastAPI + Tests)", BASE_DIR / "backend" / "app"),
        ("frontend_src", "Mã nguồn Frontend (React + TS)", BASE_DIR / "frontend" / "src"),
        ("frontend_dist", "Bản build Web Production (frontend/dist)", BASE_DIR / "frontend" / "dist"),
        ("frontend_node_modules", "Thư viện dev Node.js (frontend/node_modules)", BASE_DIR / "frontend" / "node_modules"),
        ("database_sqlite", "Cơ sở dữ liệu SQLite (data/logistics.db)", DATA_DIR / "logistics.db"),
        ("knowledge_base", "Bộ 39 tài liệu SRS đã chuẩn hóa (data/knowledge_base)", DATA_DIR / "knowledge_base"),
        ("raw_crawled_references", "Kho 12 tệp cào toàn văn gốc + phần lưu trữ (data/raw_crawled_references)", DATA_DIR / "raw_crawled_references"),
        ("uploads", "Tệp chứng từ đính kèm (data/uploads)", DATA_DIR / "uploads"),
        ("scripts_and_docs", "Kịch bản cào/xử lý & Kế hoạch dự án (scripts + docs)", BASE_DIR / "scripts"),
    ]

    breakdown = []
    for key, label, path in sections:
        size_b = _dir_size_bytes(path)
        if key == "scripts_and_docs":
            size_b += _dir_size_bytes(BASE_DIR / "docs")
        breakdown.append({
            "key": key,
            "label": label,
            "bytes": size_b,
            "mb": round(size_b / (1024 * 1024), 4),
            "gb": round(size_b / (1024 * 1024 * 1024), 6),
        })

    total_all = _dir_size_bytes(BASE_DIR)
    node_mod_bytes = _dir_size_bytes(BASE_DIR / "frontend" / "node_modules")
    total_without_node = max(0, total_all - node_mod_bytes)

    raw_dir = DATA_DIR / "raw_crawled_references"
    raw_archives = []
    if raw_dir.exists():
        for jf in sorted(raw_dir.glob("*.json")):
            if jf.name == "crawl_summary.json":
                continue
            try:
                data = json.loads(jf.read_text(encoding="utf-8"))
                raw_archives.append({
                    "id": data.get("id", jf.stem),
                    "provider": data.get("provider", ""),
                    "domain_group": data.get("domain_group", ""),
                    "srs_mapping": data.get("srs_mapping", []),
                    "source_url": data.get("source_url", ""),
                    "title": data.get("title", ""),
                    "block_count": data.get("block_count", 0),
                    "char_count": data.get("char_count", 0),
                    "file_bytes": jf.stat().st_size,
                })
            except Exception:
                continue

    db_doc_count = db.execute(select(func.count(BusinessDocument.id))).scalar_one()
    db_cms_count = db.execute(select(func.count(CmsContent.id))).scalar_one()

    return {
        "total_project_bytes": total_all,
        "total_project_mb": round(total_all / (1024 * 1024), 2),
        "total_project_gb": round(total_all / (1024 * 1024 * 1024), 4),
        "without_node_modules_bytes": total_without_node,
        "without_node_modules_mb": round(total_without_node / (1024 * 1024), 2),
        "without_node_modules_gb": round(total_without_node / (1024 * 1024 * 1024), 5),
        "db_business_documents": db_doc_count,
        "db_cms_pages": db_cms_count,
        "breakdown": breakdown,
        "raw_archives": raw_archives,
    }


@router.get("/raw-archives/{archive_id}")
def get_raw_archive_detail(
    archive_id: str,
    _admin: User = Depends(require_roles("ADM")),
):
    """ADM-only raw crawled reference viewer (explicitly separated from ACTIVE SRS Business Documents)."""
    safe_id = archive_id.strip()
    if not safe_id.replace("_", "").replace("-", "").isalnum():
        raise HTTPException(status_code=400, detail={"error_code": "INVALID_ID", "message": "Mã kho lưu trữ không hợp lệ."})
    path = DATA_DIR / "raw_crawled_references" / f"{safe_id}.json"
    if not path.exists():
        raise HTTPException(status_code=404, detail={"error_code": "NOT_FOUND", "message": "Không tìm thấy tệp tư liệu gốc."})
    data = json.loads(path.read_text(encoding="utf-8"))
    return {
        "id": data.get("id", safe_id),
        "provider": data.get("provider", ""),
        "source_url": data.get("source_url", ""),
        "title": data.get("title", ""),
        "char_count": data.get("char_count", 0),
        "block_count": data.get("block_count", 0),
        "srs_mapping": data.get("srs_mapping", []),
        "full_markdown": data.get("full_markdown", ""),
    }
