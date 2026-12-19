"""Decoupled HTTP Client to Stage 1 Web API (:8000) with Retry, Timeout, and Circuit Breaker (AI-NFR-02)."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import CB_FAILURE_THRESHOLD, CB_RECOVERY_TIMEOUT_S, WEB_API_BASE_URL, WEB_MAX_RETRIES, WEB_TIMEOUT_S


class WebApiError(RuntimeError):
    def __init__(self, message: str, *, status_code: int = 502, error_code: str = "WEB_API_ERROR") -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code


class CircuitOpenError(WebApiError):
    def __init__(self, message: str) -> None:
        super().__init__(message, status_code=503, error_code="WEB_CIRCUIT_OPEN")


@dataclass
class CircuitBreakerState:
    state: str = "CLOSED"  # CLOSED | OPEN | HALF_OPEN
    failure_count: int = 0
    opened_at: float = 0.0


class CircuitBreaker:
    """Thread-safe Circuit Breaker preventing cascading failures when Web API (:8000) degrades."""

    def __init__(self, *, failure_threshold: int = CB_FAILURE_THRESHOLD, recovery_timeout_s: float = CB_RECOVERY_TIMEOUT_S) -> None:
        self.failure_threshold = max(1, int(failure_threshold))
        self.recovery_timeout_s = max(0.5, float(recovery_timeout_s))
        self._lock = threading.Lock()
        self._st = CircuitBreakerState()

    def allow_request(self) -> bool:
        with self._lock:
            if self._st.state == "CLOSED":
                return True
            if self._st.state == "OPEN":
                if (time.monotonic() - self._st.opened_at) >= self.recovery_timeout_s:
                    self._st.state = "HALF_OPEN"
                    return True
                return False
            return True

    def record_success(self) -> None:
        with self._lock:
            self._st.state = "CLOSED"
            self._st.failure_count = 0
            self._st.opened_at = 0.0

    def record_failure(self) -> None:
        with self._lock:
            if self._st.state == "HALF_OPEN":
                self._st.state = "OPEN"
                self._st.opened_at = time.monotonic()
                return
            self._st.failure_count += 1
            if self._st.failure_count >= self.failure_threshold:
                self._st.state = "OPEN"
                self._st.opened_at = time.monotonic()

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "state": self._st.state,
                "failure_count": self._st.failure_count,
                "failure_threshold": self.failure_threshold,
                "recovery_timeout_s": self.recovery_timeout_s,
            }


class WebApiClient:
    """Stateless HTTP adapter forwarding user's Bearer JWT to Stage 1 Web REST endpoints."""

    def __init__(
        self,
        *,
        base_url: str = WEB_API_BASE_URL,
        timeout_s: float = WEB_TIMEOUT_S,
        max_retries: int = WEB_MAX_RETRIES,
        transport: httpx.BaseTransport | None = None,
        circuit_breaker: CircuitBreaker | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_s = float(timeout_s)
        self.max_retries = max(0, int(max_retries))
        self.transport = transport
        self.cb = circuit_breaker or CircuitBreaker()

    def _build_client(self) -> httpx.Client:
        kwargs: dict[str, Any] = {"base_url": self.base_url, "timeout": self.timeout_s}
        if self.transport is not None:
            kwargs["transport"] = self.transport
        return httpx.Client(**kwargs)

    def request_json(
        self,
        method: str,
        path: str,
        *,
        token: str | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        if not self.cb.allow_request():
            raise CircuitOpenError(
                "Kết nối tới Web API (:8000) tạm mở Circuit Breaker do lỗi liên tiếp (AI-NFR-02). "
                "Người dùng vẫn tiếp tục thao tác thủ công trên Web bình thường."
            )

        headers: dict[str, str] = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"

        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                with self._build_client() as client:
                    resp = client.request(method, path, headers=headers, params=params)
                if resp.status_code >= 500:
                    self.cb.record_failure()
                    last_exc = WebApiError(
                        f"Web API trả lỗi {resp.status_code} tại {path}",
                        status_code=resp.status_code,
                        error_code="WEB_UPSTREAM_5XX",
                    )
                    if attempt < self.max_retries:
                        time.sleep(0.05 * (attempt + 1))
                        continue
                    raise last_exc

                self.cb.record_success()
                if resp.status_code == 401:
                    raise WebApiError("Phiên đăng nhập Web hết hạn hoặc không hợp lệ.", status_code=401, error_code="UNAUTHORIZED")
                if resp.status_code == 403:
                    raise WebApiError(f"Vai trò hiện tại không có quyền gọi {path}.", status_code=403, error_code="FORBIDDEN")
                if resp.status_code == 404:
                    raise WebApiError(f"Không tìm thấy dữ liệu tại {path}.", status_code=404, error_code="NOT_FOUND")
                if resp.status_code >= 400:
                    raise WebApiError(f"Lỗi Web API ({resp.status_code}) tại {path}.", status_code=resp.status_code)
                return resp.json()
            except WebApiError as werr:
                if werr.status_code < 500:
                    raise
                last_exc = werr
            except (httpx.TimeoutException, httpx.TransportError) as exc:
                self.cb.record_failure()
                last_exc = exc
                if attempt < self.max_retries:
                    time.sleep(0.05 * (attempt + 1))
                    continue
                raise WebApiError(
                    f"Không kết nối được Web API ({type(exc).__name__}). Hãy đảm bảo Web :8000 đang chạy.",
                    status_code=503,
                    error_code="WEB_UNREACHABLE",
                ) from exc

        raise WebApiError(f"Web API lỗi không xác định: {last_exc}", status_code=503)

    def get_me(self, token: str) -> dict[str, Any]:
        return self.request_json("GET", "/api/v1/auth/me", token=token)

    def get_public_contents(self) -> list[dict[str, Any]]:
        return self.request_json("GET", "/api/v1/public/contents").get("items", [])

    def list_business_documents(self, token: str) -> list[dict[str, Any]]:
        return self.request_json("GET", "/api/v1/admin/business-documents", token=token).get("items", [])

    def list_customers(self, token: str, search: str = "") -> list[dict[str, Any]]:
        params = {"search": search} if search else None
        return self.request_json("GET", "/api/v1/sales/customers", token=token, params=params).get("items", [])

    def list_requests(self, token: str, search: str = "") -> list[dict[str, Any]]:
        params = {"search": search} if search else None
        return self.request_json("GET", "/api/v1/sales/requests", token=token, params=params).get("items", [])

    def get_request_interactions(self, token: str, request_id: int) -> list[dict[str, Any]]:
        return self.request_json("GET", f"/api/v1/sales/requests/{request_id}/interactions", token=token).get("items", [])

    def list_orders(self, token: str, search: str = "", page_size: int = 100) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"page_size": max(1, min(100, int(page_size)))}
        if search:
            params["search"] = search.strip()
        return self.request_json("GET", "/api/v1/sales/orders", token=token, params=params).get("items", [])

    def get_order(self, token: str, order_id: int) -> dict[str, Any]:
        return self.request_json("GET", f"/api/v1/sales/orders/{order_id}", token=token)

    def list_vehicles(self, token: str) -> list[dict[str, Any]]:
        return self.request_json("GET", "/api/v1/transport/vehicles", token=token).get("items", [])

    def list_drivers(self, token: str) -> list[dict[str, Any]]:
        return self.request_json("GET", "/api/v1/transport/drivers", token=token).get("items", [])

    def get_schedule(self, token: str) -> dict[str, Any]:
        return self.request_json("GET", "/api/v1/transport/schedule", token=token)

    def list_trips(self, token: str) -> list[dict[str, Any]]:
        return self.request_json("GET", "/api/v1/transport/trips", token=token).get("items", [])

    def get_trip(self, token: str, trip_id: int) -> dict[str, Any]:
        return self.request_json("GET", f"/api/v1/transport/trips/{trip_id}", token=token)

    def list_rentals(self, token: str) -> list[dict[str, Any]]:
        return self.request_json("GET", "/api/v1/rental/records", token=token).get("items", [])

    def list_available_rental_vehicles(self, token: str, start_at: str, end_at: str) -> dict[str, Any]:
        return self.request_json(
            "GET",
            "/api/v1/rental/available-vehicles",
            token=token,
            params={"start_time": start_at, "end_time": end_at},
        )

    def list_warehouse_lots(self, token: str) -> list[dict[str, Any]]:
        return self.request_json("GET", "/api/v1/warehouse/lots", token=token).get("items", [])

    def get_warehouse_lot(self, token: str, lot_id: int) -> dict[str, Any]:
        return self.request_json("GET", f"/api/v1/warehouse/lots/{lot_id}", token=token)

    def get_receivables(self, token: str, *, overdue_only: bool = False, service_type: str | None = None) -> dict[str, Any]:
        params: dict[str, Any] = {}
        if overdue_only:
            params["overdue_only"] = "true"
        if service_type:
            params["service_type"] = service_type
        return self.request_json("GET", "/api/v1/payments/receivables", token=token, params=params or None)

    def get_dashboard(self, token: str) -> dict[str, Any]:
        return self.request_json("GET", "/api/v1/admin/dashboard", token=token)

    def list_audit_logs(self, token: str, limit: int = 100) -> list[dict[str, Any]]:
        return self.request_json(
            "GET",
            "/api/v1/admin/audit-logs",
            token=token,
            params={"page_size": max(1, min(200, int(limit)))},
        ).get("items", [])


_DEFAULT_CLIENT: WebApiClient | None = None
_CLIENT_LOCK = threading.Lock()


def get_web_client() -> WebApiClient:
    global _DEFAULT_CLIENT
    with _CLIENT_LOCK:
        if _DEFAULT_CLIENT is None:
            _DEFAULT_CLIENT = WebApiClient()
        return _DEFAULT_CLIENT


def set_web_client(client: WebApiClient | None) -> None:
    """Allow test harnesses to inject a mock-transport WebApiClient cleanly."""
    global _DEFAULT_CLIENT
    with _CLIENT_LOCK:
        _DEFAULT_CLIENT = client
