"""Multi-Key Gemini LLM Client with Strict Timeout, Quota Cooldown & Grounded Deterministic Fallback."""
from __future__ import annotations

import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from typing import Any

from app.config import LLM_TIMEOUT_S


class GeminiKeyPool:
    """Thread-safe key pool rotating multiple free/tier keys without exposing secrets in logs."""

    def __init__(self, timeout_s: float = LLM_TIMEOUT_S) -> None:
        self.timeout_s = float(timeout_s)
        self.model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
        self._lock = threading.Lock()
        self._keys: list[str] = self._discover_keys()
        self._idx = 0
        self._cooldown_until: dict[int, float] = {}

    @staticmethod
    def _discover_keys() -> list[str]:
        if os.getenv("PYTEST_CURRENT_TEST"):
            return []
        candidates: list[str] = []

        def _add(val: str) -> None:
            k = (val or "").strip()
            if k and k not in candidates:
                candidates.append(k)

        _add(os.getenv("GEMINI_API_KEY", ""))
        csv_keys = os.getenv("GEMINI_API_KEYS", "")
        if csv_keys:
            for part in csv_keys.replace(";", ",").replace("\n", ",").split(","):
                _add(part)
        for i in range(1, 21):
            _add(os.getenv(f"GEMINI_API_KEY_{i}", ""))
        return candidates

    def key_count(self) -> int:
        return len(self._keys)

    def _next_available_key(self) -> tuple[int, str] | None:
        now = time.monotonic()
        with self._lock:
            n = len(self._keys)
            if n == 0:
                return None
            for step in range(n):
                idx = (self._idx + step) % n
                if now >= self._cooldown_until.get(idx, 0.0):
                    self._idx = (idx + 1) % n
                    return idx, self._keys[idx]
            return None

    def _mark_cooldown(self, idx: int, seconds: float = 60.0) -> None:
        with self._lock:
            self._cooldown_until[idx] = time.monotonic() + seconds

    def generate_grounded_text(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        fallback_text: str,
        max_retries: int = 1,
    ) -> dict[str, Any]:
        """Call Gemini under bounded timeout & retry; degrade cleanly to grounded deterministic output."""
        t0 = time.perf_counter()
        if not self._keys:
            return {
                "text": fallback_text,
                "used_live_llm": False,
                "provider": "deterministic-grounded-fallback",
                "est_tokens": max(1, (len(system_instruction) + len(user_prompt) + len(fallback_text)) // 4),
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "fallback_reason": "NO_API_KEY_CONFIGURED",
            }

        try:
            from google import genai
            from google.genai import types
        except ImportError:
            return {
                "text": fallback_text,
                "used_live_llm": False,
                "provider": "deterministic-grounded-fallback",
                "est_tokens": max(1, (len(system_instruction) + len(user_prompt) + len(fallback_text)) // 4),
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "fallback_reason": "GENAI_SDK_NOT_INSTALLED",
            }

        last_err = ""
        attempts = min(max(1, max_retries + 1), len(self._keys))
        for _ in range(attempts):
            picked = self._next_available_key()
            if not picked:
                last_err = "ALL_KEYS_IN_COOLDOWN"
                break
            k_idx, api_key = picked
            try:
                client = genai.Client(api_key=api_key)

                def _call() -> Any:
                    return client.models.generate_content(
                        model=self.model_name,
                        contents=user_prompt,
                        config=types.GenerateContentConfig(
                            system_instruction=system_instruction,
                            temperature=0.1,
                            max_output_tokens=700,
                        ),
                    )

                pool = ThreadPoolExecutor(max_workers=1)
                fut = pool.submit(_call)
                try:
                    resp = fut.result(timeout=self.timeout_s)
                finally:
                    pool.shutdown(wait=False, cancel_futures=True)
                txt = (getattr(resp, "text", None) or "").strip()
                if txt:
                    usage = getattr(resp, "usage_metadata", None)
                    toks = int(getattr(usage, "total_token_count", 0) or (len(user_prompt) + len(txt)) // 4)
                    return {
                        "text": txt,
                        "used_live_llm": True,
                        "provider": self.model_name,
                        "est_tokens": toks,
                        "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                        "fallback_reason": None,
                    }
            except FuturesTimeoutError:
                self._mark_cooldown(k_idx, seconds=30.0)
                last_err = "LLM_TIMEOUT"
            except Exception as exc:
                msg = str(exc).lower()
                if "429" in msg or "quota" in msg or "resource_exhausted" in msg:
                    self._mark_cooldown(k_idx, seconds=120.0)
                    last_err = "QUOTA_EXCEEDED"
                else:
                    self._mark_cooldown(k_idx, seconds=45.0)
                    last_err = type(exc).__name__

        return {
            "text": fallback_text,
            "used_live_llm": False,
            "provider": "deterministic-grounded-fallback",
            "est_tokens": max(1, (len(system_instruction) + len(user_prompt) + len(fallback_text)) // 4),
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "fallback_reason": last_err or "LLM_UNAVAILABLE",
        }


_DEFAULT_POOL: GeminiKeyPool | None = None


def get_llm_pool() -> GeminiKeyPool:
    global _DEFAULT_POOL
    if _DEFAULT_POOL is None:
        _DEFAULT_POOL = GeminiKeyPool()
    return _DEFAULT_POOL
