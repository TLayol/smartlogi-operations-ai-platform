from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
import threading
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Callable, Iterable, Optional

import bleach
from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import (
    PUBLIC_LOOKUP_FAIL_LIMIT,
    PUBLIC_LOOKUP_WINDOW_MINUTES,
    PUBLIC_SUBMIT_LIMIT,
    PUBLIC_SUBMIT_WINDOW_MINUTES,
    SECRET_PEPPER,
    SESSION_IDLE_MINUTES,
    SESSION_MAX_MINUTES,
)
from app.database import get_db
from app.models import User, UserSession, utcnow

VALID_ROLES = {"SAL", "DSP", "WHS", "FIN", "MGR", "ADM"}

ALLOWED_CMS_TAGS = [
    "p", "br", "strong", "em", "u", "ul", "ol", "li", "h1", "h2", "h3", "h4",
    "blockquote", "table", "thead", "tbody", "tr", "th", "td", "a", "span", "div", "hr",
]
ALLOWED_CMS_ATTRS = {
    "a": ["href", "title", "target", "rel"],
    "span": ["class"],
    "div": ["class"],
}


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt.encode("utf-8"), n=16384, r=8, p=1, dklen=32)
    return f"scrypt${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, salt, expected_hex = stored_hash.split("$", 2)
        if algo != "scrypt":
            return False
        dk = hashlib.scrypt(password.encode("utf-8"), salt=salt.encode("utf-8"), n=16384, r=8, p=1, dklen=32)
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def generate_secure_token(num_bytes: int = 24) -> str:
    """Generates >= 192-bit URL-safe token (exceeds NFR-03 128-bit requirement)."""
    return secrets.token_urlsafe(num_bytes)


def hash_token(raw_token: str) -> str:
    return hmac.new(SECRET_PEPPER.encode("utf-8"), raw_token.encode("utf-8"), hashlib.sha256).hexdigest()


def normalize_phone(phone: str) -> str:
    cleaned = re.sub(r"[\s\-\.\(\)]+", "", phone.strip())
    if cleaned.startswith("+84"):
        cleaned = "0" + cleaned[3:]
    elif cleaned.startswith("84") and len(cleaned) == 11:
        cleaned = "0" + cleaned[2:]
    if not re.fullmatch(r"0\d{9}", cleaned):
        raise ValueError("Số điện thoại không hợp lệ (cần đúng 10 chữ số, bắt đầu bằng 0 hoặc +84).")
    return cleaned


def normalize_plate(plate: str) -> str:
    cleaned = re.sub(r"[\s\-\.\_]+", "", plate.strip().upper())
    if len(cleaned) < 5 or len(cleaned) > 20:
        raise ValueError("Biển số xe không hợp lệ.")
    return cleaned


def sanitize_cms_html(html: str) -> str:
    return bleach.clean(
        html or "",
        tags=ALLOWED_CMS_TAGS,
        attributes=ALLOWED_CMS_ATTRS,
        protocols=["http", "https", "mailto", "tel"],
        strip=True,
    )


def sanitize_plain_text(text: Optional[str]) -> Optional[str]:
    if text is None:
        return None
    cleaned = bleach.clean(text.strip(), tags=[], attributes={}, strip=True)
    return cleaned


def csv_safe_cell(value: object) -> str:
    s = "" if value is None else str(value)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


# =============================================================================
# SLIDING-WINDOW RATE LIMITER (PUB-02 NFR-12, PUB-04 NFR-03)
# =============================================================================

class SlidingWindowRateLimiter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._events: dict[str, deque[datetime]] = defaultdict(deque)

    def _prune(self, key: str, window_minutes: int, now: datetime) -> deque[datetime]:
        cutoff = now - timedelta(minutes=window_minutes)
        q = self._events[key]
        while q and q[0] < cutoff:
            q.popleft()
        return q

    def check_and_record(self, key: str, limit: int, window_minutes: int) -> tuple[bool, int]:
        now = utcnow()
        with self._lock:
            q = self._prune(key, window_minutes, now)
            if len(q) >= limit:
                retry_after = max(1, int((q[0] + timedelta(minutes=window_minutes) - now).total_seconds()))
                return False, retry_after
            q.append(now)
            return True, 0

    def is_blocked(self, key: str, limit: int, window_minutes: int) -> tuple[bool, int]:
        now = utcnow()
        with self._lock:
            q = self._prune(key, window_minutes, now)
            if len(q) >= limit:
                retry_after = max(1, int((q[0] + timedelta(minutes=window_minutes) - now).total_seconds()))
                return True, retry_after
            return False, 0

    def record_event(self, key: str, window_minutes: int) -> None:
        now = utcnow()
        with self._lock:
            self._prune(key, window_minutes, now)
            self._events[key].append(now)

    def clear_key(self, key: str) -> None:
        with self._lock:
            self._events.pop(key, None)

    def reset_all(self) -> None:
        with self._lock:
            self._events.clear()


rate_limiter = SlidingWindowRateLimiter()


def get_client_ip(request: Request) -> str:
    if os.getenv("TRUST_PROXY_HEADERS", "false").strip().lower() in ("1", "true", "yes"):
        real_ip = request.headers.get("X-Real-IP")
        if real_ip and real_ip.strip():
            return real_ip.strip()
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "127.0.0.1"


def enforce_public_submit_rate_limit(request: Request) -> None:
    ip = get_client_ip(request)
    allowed, retry = rate_limiter.check_and_record(
        f"pub_submit:{ip}", PUBLIC_SUBMIT_LIMIT, PUBLIC_SUBMIT_WINDOW_MINUTES
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error_code": "RATE_LIMIT_EXCEEDED",
                "message": f"Bạn gửi yêu cầu quá nhanh. Vui lòng thử lại sau {retry} giây.",
                "retry_after_seconds": retry,
            },
        )


def check_lookup_blocked(request: Request) -> str:
    ip = get_client_ip(request)
    key = f"pub_lookup_fail:{ip}"
    blocked, retry = rate_limiter.is_blocked(key, PUBLIC_LOOKUP_FAIL_LIMIT, PUBLIC_LOOKUP_WINDOW_MINUTES)
    if blocked:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error_code": "LOOKUP_TEMP_BLOCKED",
                "message": "Tra cứu tạm thời bị khóa do nhập sai nhiều lần. Vui lòng thử lại sau.",
                "retry_after_seconds": retry,
            },
        )
    return key


# =============================================================================
# AUTHENTICATION & RBAC DEPENDENCIES (ADM-01, ADM-02, NFR-01, NFR-02)
# =============================================================================

def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def get_current_session_and_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> tuple[UserSession, User]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error_code": "AUTH_REQUIRED", "message": "Vui lòng đăng nhập để truy cập."},
        )
    raw_token = authorization.split(" ", 1)[1].strip()
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error_code": "AUTH_REQUIRED", "message": "Token đăng nhập không hợp lệ."},
        )

    th = hash_token(raw_token)
    sess = db.execute(select(UserSession).where(UserSession.token_hash == th)).scalar_one_or_none()
    if not sess or sess.revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error_code": "SESSION_INVALID", "message": "Phiên đăng nhập không hợp lệ hoặc đã đăng xuất."},
        )

    now = utcnow()
    if now - _as_utc(sess.created_at) > timedelta(minutes=SESSION_MAX_MINUTES):
        sess.revoked = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "error_code": "SESSION_EXPIRED",
                "message": f"Phiên đăng nhập đã hết hiệu lực tối đa {SESSION_MAX_MINUTES} phút kể từ lúc đăng nhập đầu tiên.",
            },
        )

    if now - _as_utc(sess.last_activity_at) > timedelta(minutes=SESSION_IDLE_MINUTES):
        sess.revoked = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error_code": "SESSION_EXPIRED", "message": f"Phiên đăng nhập đã hết hạn do không hoạt động quá {SESSION_IDLE_MINUTES} phút."},
        )

    user = db.get(User, sess.user_id)
    if not user or user.status != "ACTIVE":
        sess.revoked = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error_code": "ACCOUNT_LOCKED", "message": "Tài khoản đã bị khóa hoặc ngừng hoạt động."},
        )

    sess.last_activity_at = now
    db.commit()
    return sess, user


def get_current_user(pair: tuple[UserSession, User] = Depends(get_current_session_and_user)) -> User:
    return pair[1]


def require_roles(*allowed_roles: str) -> Callable:
    allowed = set(allowed_roles)

    def _checker(user: User = Depends(get_current_user)) -> User:
        user_roles = set(user.roles)
        if not user_roles.intersection(allowed):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error_code": "FORBIDDEN",
                    "message": "Tài khoản không có quyền thực hiện thao tác này.",
                },
            )
        return user

    return _checker


def has_any_role(user: User, roles: Iterable[str]) -> bool:
    return bool(set(user.roles).intersection(set(roles)))
