from __future__ import annotations

from datetime import timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import LOGIN_LOCK_MINUTES, LOGIN_MAX_FAILS, SESSION_MAX_MINUTES
from app.database import get_db
from app.models import User, UserSession, utcnow
from app.schemas import ChangePasswordIn, LoginIn
from app.security import (
    generate_secure_token,
    get_current_session_and_user,
    hash_password,
    hash_token,
    verify_password,
)
from app.services.audit import log_audit

router = APIRouter(prefix="/api/v1/auth", tags=["Auth (ADM-01)"])


def _as_utc(dt):
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


@router.post("/login")
def login(payload: LoginIn, db: Session = Depends(get_db)):
    username = payload.username.strip()
    user = db.execute(select(User).where(User.username == username)).scalar_one_or_none()
    now = utcnow()

    generic_err = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"error_code": "INVALID_CREDENTIALS", "message": "Tên đăng nhập hoặc mật khẩu không đúng."},
    )

    if not user:
        raise generic_err

    if user.status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error_code": "ACCOUNT_LOCKED", "message": "Tài khoản đang bị khóa. Vui lòng liên hệ quản trị hệ thống."},
        )

    # Check 5-fail / 15-min temporary lockout (ADM-01)
    if user.locked_until and _as_utc(user.locked_until) > now:
        remaining_sec = int((_as_utc(user.locked_until) - now).total_seconds())
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error_code": "LOGIN_TEMP_LOCKED",
                "message": f"Tài khoản tạm bị khóa do đăng nhập sai nhiều lần. Thử lại sau {max(1, remaining_sec // 60)} phút hoặc liên hệ quản trị.",
            },
        )

    if not verify_password(payload.password, user.password_hash):
        window_expired = (
            user.first_failed_at is None
            or (now - _as_utc(user.first_failed_at)) > timedelta(minutes=LOGIN_LOCK_MINUTES)
        )
        if window_expired:
            user.failed_login_count = 1
            user.first_failed_at = now
        else:
            user.failed_login_count += 1

        if user.failed_login_count >= LOGIN_MAX_FAILS:
            user.locked_until = now + timedelta(minutes=LOGIN_LOCK_MINUTES)
            user.failed_login_count = 0
            user.first_failed_at = None
        db.commit()
        raise generic_err

    # Login success
    user.failed_login_count = 0
    user.first_failed_at = None
    user.locked_until = None

    raw_token = generate_secure_token(32)
    sess = UserSession(
        token_hash=hash_token(raw_token),
        user_id=user.id,
        revoked=False,
        created_at=now,
        last_activity_at=now,
    )
    db.add(sess)
    log_audit(
        db,
        actor=user,
        entity_type="UserSession",
        entity_id=user.username,
        action="LOGIN",
        after={"remember_me": bool(payload.remember_me), "max_session_minutes": SESSION_MAX_MINUTES},
    )
    db.commit()

    return {
        "access_token": raw_token,
        "token_type": "bearer",
        "expires_in_seconds": SESSION_MAX_MINUTES * 60,
        "expires_at": (now + timedelta(minutes=SESSION_MAX_MINUTES)).isoformat(),
        "remember_me": bool(payload.remember_me),
        "user": {
            "id": user.id,
            "username": user.username,
            "display_name": user.display_name,
            "email": user.email,
            "roles": user.roles,
            "must_change_password": user.must_change_password,
        },
    }


@router.post("/logout")
def logout(
    pair: tuple[UserSession, User] = Depends(get_current_session_and_user),
    db: Session = Depends(get_db),
):
    sess, user = pair
    sess.revoked = True
    log_audit(db, actor=user, entity_type="UserSession", entity_id=user.username, action="LOGOUT")
    db.commit()
    return {"ok": True, "message": "Đã đăng xuất và vô hiệu hóa phiên."}


@router.get("/me")
def me(pair: tuple[UserSession, User] = Depends(get_current_session_and_user)):
    _, user = pair
    return {
        "id": user.id,
        "username": user.username,
        "display_name": user.display_name,
        "email": user.email,
        "roles": user.roles,
        "status": user.status,
        "must_change_password": user.must_change_password,
    }


@router.post("/change-password")
def change_password(
    payload: ChangePasswordIn,
    pair: tuple[UserSession, User] = Depends(get_current_session_and_user),
    db: Session = Depends(get_db),
):
    sess, user = pair
    if not verify_password(payload.old_password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error_code": "WRONG_OLD_PASSWORD", "message": "Mật khẩu hiện tại không đúng."},
        )
    user.password_hash = hash_password(payload.new_password)
    user.must_change_password = False
    # Revoke all other sessions
    db.execute(
        update(UserSession)
        .where(UserSession.user_id == user.id, UserSession.id != sess.id)
        .values(revoked=True)
    )
    log_audit(db, actor=user, entity_type="User", entity_id=user.id, action="CHANGE_PASSWORD")
    db.commit()
    return {"ok": True, "message": "Đổi mật khẩu thành công."}
