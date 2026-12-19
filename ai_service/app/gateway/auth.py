"""Stateless Auth Context verifying staff Bearer tokens against Web API (:8000)."""
from __future__ import annotations

import hashlib
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable

from fastapi import Depends, Header, HTTPException, status

from app.config import AI_AUTH_CACHE_TTL_S
from app.web_client import WebApiError, get_web_client

STAFF_ROLES = {"SAL", "DSP", "WHS", "FIN", "MGR", "ADM"}


@dataclass
class AuthenticatedPrincipal:
    user: dict[str, Any]
    token: str

    @property
    def user_id(self) -> int:
        return int(self.user["id"])

    @property
    def username(self) -> str:
        return str(self.user["username"])

    @property
    def roles(self) -> list[str]:
        return [str(r).strip().upper() for r in self.user.get("roles", []) if str(r).strip()]


_CACHE_LOCK = threading.Lock()
_TOKEN_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}


def clear_auth_cache() -> None:
    with _CACHE_LOCK:
        _TOKEN_CACHE.clear()


def verify_staff_token(token: str) -> AuthenticatedPrincipal:
    tok = (token or "").strip()
    if not tok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error_code": "UNAUTHORIZED", "message": "Yêu cầu Bearer token đăng nhập cổng nội bộ."},
        )

    digest = hashlib.sha256(tok.encode("utf-8")).hexdigest()
    now = time.monotonic()
    if AI_AUTH_CACHE_TTL_S > 0:
        with _CACHE_LOCK:
            cached = _TOKEN_CACHE.get(digest)
            if cached and (now - cached[0]) < AI_AUTH_CACHE_TTL_S:
                user_data = cached[1]
                return AuthenticatedPrincipal(user=user_data, token=tok)

    try:
        user_data = get_web_client().get_me(tok)
    except WebApiError as exc:
        raise HTTPException(
            status_code=exc.status_code if exc.status_code in {401, 403, 503} else 502,
            detail={"error_code": exc.error_code, "message": str(exc)},
        ) from exc

    roles = {str(r).strip().upper() for r in user_data.get("roles", [])}
    if not (roles & STAFF_ROLES):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error_code": "FORBIDDEN", "message": "AI Service chỉ phục vụ tài khoản nhân sự nội bộ."},
        )

    if AI_AUTH_CACHE_TTL_S > 0:
        with _CACHE_LOCK:
            _TOKEN_CACHE[digest] = (now, user_data)
    return AuthenticatedPrincipal(user=user_data, token=tok)


def get_current_principal(authorization: str | None = Header(default=None)) -> AuthenticatedPrincipal:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"error_code": "UNAUTHORIZED", "message": "Thiếu header Authorization: Bearer <token>."},
        )
    raw_token = authorization.split(" ", 1)[1].strip()
    return verify_staff_token(raw_token)


def require_ai_roles(*allowed_roles: str) -> Callable[[AuthenticatedPrincipal], AuthenticatedPrincipal]:
    want = {r.upper() for r in allowed_roles}

    def _dep(principal: AuthenticatedPrincipal = Depends(get_current_principal)) -> AuthenticatedPrincipal:
        if not (set(principal.roles) & want):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error_code": "FORBIDDEN",
                    "message": f"Vai trò {principal.roles} không được phép truy cập tính năng yêu cầu {sorted(want)}.",
                },
            )
        return principal

    return _dep
