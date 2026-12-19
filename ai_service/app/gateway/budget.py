"""Rate Limiter & Daily Token/Cost/Step Budget Enforcer (AI-NFR-06)."""
from __future__ import annotations

import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import AI_DAILY_COST_USD_BUDGET, AI_DAILY_TOKEN_BUDGET, AI_RATE_LIMIT_PER_MIN
from app.observability.models import AITraceRecord


class SlidingRateLimiter:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check_and_record(self, key: str, limit: int = AI_RATE_LIMIT_PER_MIN, window_s: int = 60) -> tuple[bool, int]:
        now = time.monotonic()
        cutoff = now - window_s
        with self._lock:
            q = self._hits[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= limit:
                retry = max(1, int(window_s - (now - q[0])))
                return False, retry
            q.append(now)
            return True, 0

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


_rate_limiter = SlidingRateLimiter()


def get_rate_limiter() -> SlidingRateLimiter:
    return _rate_limiter


def check_user_budget(
    db: Session,
    *,
    user_id: int,
    rate_limit_per_min: int = AI_RATE_LIMIT_PER_MIN,
    daily_token_budget: int = AI_DAILY_TOKEN_BUDGET,
    daily_cost_budget_usd: float = AI_DAILY_COST_USD_BUDGET,
) -> dict[str, Any]:
    """Enforce per-minute request cap and per-day token/cost budget (AI-NFR-06)."""
    allowed, retry_s = _rate_limiter.check_and_record(f"ai_user:{user_id}", limit=rate_limit_per_min, window_s=60)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error_code": "AI_RATE_LIMIT_EXCEEDED",
                "message": f"Vượt giới hạn tần suất gọi AI ({rate_limit_per_min}/phút). Thử lại sau {retry_s}s.",
                "retry_after_seconds": retry_s,
            },
        )

    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    row = db.execute(
        select(
            func.coalesce(func.sum(AITraceRecord.est_tokens), 0),
            func.coalesce(func.sum(AITraceRecord.est_cost_usd), 0.0),
        ).where(AITraceRecord.user_id == user_id, AITraceRecord.created_at >= today_start)
    ).one()
    used_tokens = int(row[0] or 0)
    used_cost = float(row[1] or 0.0)

    if used_tokens >= daily_token_budget or used_cost >= daily_cost_budget_usd:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error_code": "AI_BUDGET_EXCEEDED",
                "message": (
                    f"Ngân sách AI ngày đã chạm ngưỡng (tokens: {used_tokens}/{daily_token_budget}, "
                    f"chi phí: ${used_cost:.4f}/${daily_cost_budget_usd:.2f}). Tiếp tục quy trình thủ công trên Web."
                ),
            },
        )
    return {
        "used_tokens_today": used_tokens,
        "daily_token_budget": daily_token_budget,
        "used_cost_usd_today": round(used_cost, 6),
        "daily_cost_budget_usd": daily_cost_budget_usd,
    }
