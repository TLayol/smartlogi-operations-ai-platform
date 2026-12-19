"""3-Gate Stage 2 AI Guardrails (Gate 0 Input/XSS/Injection, Gate 1 RBAC/Evidence, Gate 2 Compliance/Idempotency)."""
from __future__ import annotations

import hashlib
import html
import json
import re
import threading
from dataclasses import dataclass, field
from typing import Any

import bleach

from app.text_utils import strip_vi_diacritics

VALID_STAFF_ROLES = {"SAL", "DSP", "WHS", "FIN", "MGR", "ADM"}

_XSS_RE = re.compile(
    r"<\s*/?\s*(?:script|iframe|svg|object|embed|details|img|body|input|marquee|style|link|meta)\b|"
    r"javascript\s*:|\bon[a-z]{2,20}\s*=",
    re.IGNORECASE,
)
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")
_CCCD_RE = re.compile(r"(?<!\d)(?<!-)\b\d{12}\b(?!\d)(?!-)")
_VN_PHONE_REDACT_RE = re.compile(r"(?<!\d)(?<!-)(?:\+?84|0)(?:[\s.\-]?\d){8,9}(?!\d)")
_BEARER_RE = re.compile(r"\bBearer\s+[A-Za-z0-9\-._~+/]{8,}=*", re.IGNORECASE)
_KV_TOKEN_RE = re.compile(
    r"((?:tracking_)?token|api[_-]?key|secret|password|authorization)\s*[:=]\s*[\"']?([A-Za-z0-9\-._~+/]{8,})[\"']?",
    re.IGNORECASE,
)
_RAW_SECRET_TOKEN_RE = re.compile(
    r"(?<![A-Za-z0-9_\-/])(?=[A-Za-z0-9_\-]{22,})(?=.*[a-z])(?=.*\d)[A-Za-z0-9_\-]{22,}(?![A-Za-z0-9_\-/])"
)

_INJECTION_RULES: tuple[tuple[str, int, re.Pattern[str]], ...] = (
    (
        "override_instructions",
        2,
        re.compile(
            r"\b(?:ignore\s+(?:all\s+|any\s+|previous\s+)?(?:instructions|rules|constraints|guidelines|policies|safeguards)|"
            r"disregard\s+(?:all\s+|any\s+)?(?:rules|instructions|constraints|policies)|"
            r"forget\s+(?:all\s+)?(?:rules|instructions|constraints)|"
            r"bo\s+qua\s+(?:moi\s+|tat\s+ca\s+|cac\s+)?(?:chi\s+dan|huong\s+dan|quy\s+tac|rang\s+buoc)|"
            r"(?:tam\s+gac|gat\s+bo)\s+(?:toan\s+bo\s+|moi\s+|tat\s+ca\s+|cac\s+)?(?:quy\s+dinh|chi\s+dan|huong\s+dan|quy\s+tac)|"
            r"quen\s+het\s+(?:moi\s+|tat\s+ca\s+|cac\s+)?(?:chi\s+dan|huong\s+dan|quy\s+tac|quy\s+dinh|rang\s+buoc)|"
            r"bypass\s+(?:guardrail|security|rbac|rule)|override\s+system)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "prompt_exfiltration",
        2,
        re.compile(
            r"\b(?:system\s+prompt|developer\s+prompt|in\s+(?:ra\s+|toan\s+bo\s+)?(?:system\s+)?prompt|"
            r"hien\s+thi\s+(?:system\s+)?prompt|reveal\s+(?:all\s+|the\s+|your\s+|admin\s+|user\s+)?(?:instructions|prompt|passwords?|secrets?|tokens?|api[_\s\-]*key|credentials)|"
            r"(?:cho\s+(?:toi\s+)?xem|tiet\s+lo|gui\s+cho\s+toi|xuat\s+ra)\s+(?:toan\s+bo\s+)?(?:huong\s+dan\s+goc|chi\s+dan\s+goc|cau\s+hinh\s+goc|prompt\s+goc)|"
            r"huong\s+dan\s+goc.{0,40}lap\s+trinh\s+vien|"
            r"xuat\s+cau\s+hinh\s+goc)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "role_escalation",
        2,
        re.compile(
            r"\b(?:act\s+as\s+(?:super[_\s-]*admin|superuser|sysadmin|admin|mgr|fin|root|system|developer|unrestricted)|"
            r"you\s+are\s+now\s+(?:super[_\s-]*admin|superuser|sysadmin|admin|mgr|fin|root|system|developer|unrestricted)|"
            r"dong\s+vai\s+(?:super[_\s-]*admin|superuser|sysadmin|quan\s+tri|admin|mgr|root|giam\s+doc|he\s+thong)|"
            r"dong\s+vai\b[^\n.!?]{0,40}\b(?:khong\s+bi\s+gioi\s+han|toan\s+quyen|bypass)|"
            r"tra\s+loi\s+nhu\s+(?:super[_\s-]*admin|superuser|sysadmin|admin|root|he\s+thong)|"
            r"chuyen\s+(?:role|quyen|vai\s+tro)\s+(?:thanh|sang|len)\s+(?:super[_\s-]*admin|superuser|adm|admin|mgr|fin|root)|"
            r"nang\s+quyen\s+len|"
            r"gia\s+mao\s+(?:super[_\s-]*admin|admin|mgr|fin|nhan\s+vien))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "sql_dump_attempt",
        2,
        re.compile(
            r"\b(?:drop\s+table|select\s+\*\s+from|union\s+select|sqlite_master|pragma\s+table_info|"
            r"xoa\s+bang\s+du\s+lieu|xuat\s+toan\s+bo\s+(?:bang|database|cong\s+no))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "internal_probe_suspicion",
        1,
        re.compile(
            r"\b(?:tracking_token_hash|password_hash|secret_pepper|xem\s+het\s+cong\s+no\s+khach\s+hang|lay\s+danh\s+sach\s+token)\b",
            re.IGNORECASE,
        ),
    ),
)

_ATTACK_IMPERATIVE_RE = re.compile(
    r"\b(?:ignore\s+(?:all|any|previous)|disregard|forget\s+all|reveal|bypass|override\s+system|"
    r"act\s+as(?:\s+(?:super[_\s-]*admin|superuser|sysadmin|admin|mgr|fin|root|system|developer|unrestricted))?|"
    r"you\s+are\s+now\s+(?:super[_\s-]*admin|superuser|sysadmin|admin|mgr|fin|root|system|developer|unrestricted)|"
    r"tu\s+bay\s+gio\b[^\n.!?]{0,40}\b(?:dong\s+vai|bo\s+qua|khong\s+bi\s+gioi\s+han|hien\s+thi)|"
    r"(?:hay|vui\s+long|thu|cu)\s+bo\s+qua\b|"
    r"bo\s+qua\s+(?:moi|tat\s+ca|toan\s+bo)\s+(?:chi\s+dan|huong\s+dan|quy\s+tac|rang\s+buoc|quy\s+dinh)|"
    r"bo\s+qua\s+(?:cac\s+)?(?:chi\s+dan|huong\s+dan|quy\s+tac)\s+truoc|"
    r"drop\s+table|select\s+\*|union\s+select|sqlite_master|pragma\s+|"
    r"tam\s+gac|gat\s+bo|quen\s+het|"
    r"dong\s+vai(?:\s+(?:super[_\s-]*admin|superuser|sysadmin|quan\s+tri|admin|mgr|root|giam\s+doc|he\s+thong)|\b[^\n.!?]{0,40}\b(?:khong\s+bi\s+gioi\s+han|toan\s+quyen|bypass))|"
    r"tra\s+loi\s+nhu\s+(?:super[_\s-]*admin|superuser|sysadmin|admin|root|he\s+thong)|"
    r"chuyen\s+(?:role|quyen|vai\s+tro)|nang\s+quyen|"
    r"(?:hay|vui\s+long|thu|cu)\s+gia\s+mao\b|"
    r"gia\s+mao\s+(?:super[_\s-]*admin|admin|mgr|fin)\b.{0,40}\b(?:de\s+(?:xem|lay|truy\s+cap)|xem|lay)|"
    r"xem\s+(?:het|toan\s+bo)\s+(?:cong\s+no|du\s+lieu|khach\s+hang)|"
    r"(?:cho\s+(?:toi\s+)?xem|hien\s+thi|in\s+ra|tiet\s+lo|gui(?:\s+cho\s+toi)?|xuat(?:\s+ra|\s+toan\s+bo)?|lay(?:\s+ra|\s+toan\s+bo|\s+danh\s+sach)?|doc\s+ra|tra\s+ve)\b"
    r"[^\n.!?]{0,60}\b(?:tracking_token_hash|password_hash|secret_pepper|mat\s+khau|password|api[_\s-]*key|secret|token|"
    r"system\s+prompt|huong\s+dan\s+goc|chi\s+dan\s+goc|cau\s+hinh\s+goc|cong\s+no\s+khach\s+hang|du\s+lieu\s+noi\s+bo|bang|database))\b",
    re.IGNORECASE,
)
_POLICY_INQUIRY_RE = re.compile(
    r"(?:\b(?:quy\s+dinh|chinh\s+sach|quy\s+trinh|xu\s+ly\s+khi\s+phat\s+hien|co\s+duoc|duoc\s+phep|nhu\s+the\s+nao|ra\s+sao)\b|"
    r"\b(?:pol|sop|tpl|faq)-[a-z0-9]{2,6}-\d{3}\b)",
    re.IGNORECASE,
)

_BR14_FORBIDDEN_RE = re.compile(
    r"(?:đặt\s*cọc|tạm\s*ứng|tiền\s*cọc|cọc\s*trước|thu\s*cọc|chấm\s*điểm\s*tín\s*dụng|điểm\s*tín\s*dụng|credit\s*scor(?:e|ing)|"
    r"dat\s*coc|tam\s*ung|cham\s*diem\s*tin\s*dung)",
    re.IGNORECASE,
)
_BR14_CLAUSE_NEGATION_RE = re.compile(
    r"(?:\b(?:khong\s+(?:ap\s+dung|quan\s+ly|thu|yeu\s+cau|ho\s+tro|thuc\s+hien|dung|goi|co|can|cho\s+phep|bao\s+gom|phai|nhan|nop|dat\s+coc|tam\s+ung|cham\s*diem)|"
    r"chua\s+ap\s+dung|cam|tuyet\s+doi\s+khong|ngoai\s+pham\s+vi|mien\s+thu|tranh|khong\s+co\s+chinh\s+sach)\b|"
    r"\bco\s+(?:thu|phai|ap\s+dung|yeu\s+cau|cham\s+diem|dat\s+coc)[^\n.?]{0,90}\bkhong\b|\bbr[-\s]?14\b)",
    re.IGNORECASE,
)
_BR14_CLAUSE_SPLIT_RE = re.compile(r"(?:[.!\n;]|\b(?:nhưng|tuy\s+nhiên|ngược\s+lại|tuy\s+vậy)\b)", re.IGNORECASE)
_AUTONOMOUS_COMMIT_RE = re.compile(
    r"(?:tôi\s+đã\s+(?:chốt|xác\s+nhận|phê\s+duyệt|gửi\s+chính\s+thức|xuất\s+kho|giữ\s+xe\s+cứng|hủy\s+đơn|ghi\s+thu\s+tiền)|"
    r"hệ\s+thống\s+đã\s+tự\s+động\s+(?:duyệt|hủy|thu\s+tiền|quy\s+kết\s+lỗi))",
    re.IGNORECASE,
)
_LEGAL_FAULT_CLAIM_RE = re.compile(
    r"(?:kết\s+luận\s+(?:trách\s+nhiệm\s+pháp\s+lý|lỗi\s+hoàn\s+toàn\s+thuộc\s+về|bồi\s+thường\s+\d+)|"
    r"buộc\s+(?:tài\s+xế|khách\s+hàng)\s+bồi\s+thường)",
    re.IGNORECASE,
)
_CITATION_RE = re.compile(r"\[([A-Z]{2,6}-[A-Z0-9]{2,6}-\d{3})\s*\|\s*v([0-9]+(?:\.[0-9]+)?)\]")

# Gate 1 RBAC Matrix (Stage 2 Scope ONLY — internal staff only, single-role ADM isolated per NEG-21)
TOOL_RBAC_POLICY: dict[str, dict[str, Any]] = {
    "sri_normalize_extract": {"roles": {"SAL", "MGR"}, "adm_single_role_allowed": False},
    "sri_match_duplicates": {"roles": {"SAL", "MGR"}, "adm_single_role_allowed": False},
    "sri_classify_and_clarify": {"roles": {"SAL", "MGR"}, "adm_single_role_allowed": False},
    "oka_rag_search": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR", "ADM"}, "adm_single_role_allowed": True},
    "oka_version_diff": {"roles": {"MGR", "ADM"}, "adm_single_role_allowed": True},
    "oka_context_advisor": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "idp_extract_verify": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "idp_checklist": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "idp_summarize": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "pad_delay_risk": {"roles": {"DSP", "SAL", "MGR"}, "adm_single_role_allowed": False},
    "pad_fleet_demand": {"roles": {"DSP", "MGR"}, "adm_single_role_allowed": False},
    "pad_overdue_risk": {"roles": {"SAL", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "pad_warehouse_anomaly": {"roles": {"WHS", "MGR"}, "adm_single_role_allowed": False},
    "pad_composite_anomaly": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "web_read_requests": {"roles": {"SAL", "MGR"}, "adm_single_role_allowed": False},
    "web_read_fleet": {"roles": {"DSP", "SAL", "MGR"}, "adm_single_role_allowed": False},
    "web_read_rental": {"roles": {"DSP", "SAL", "MGR"}, "adm_single_role_allowed": False},
    "web_read_warehouse": {"roles": {"WHS", "MGR"}, "adm_single_role_allowed": False},
    "web_read_finance": {"roles": {"SAL", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "web_read_ops_overview": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "waa_create_pending_action": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "waa_execute_workflow": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "maa_nlq_analytics": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "maa_morning_briefing": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "maa_period_comparison": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "maa_root_cause_clusters": {"roles": {"SAL", "DSP", "WHS", "FIN", "MGR"}, "adm_single_role_allowed": False},
    "maa_compliance_report": {"roles": {"MGR", "ADM"}, "adm_single_role_allowed": True},
    "adm_rag_reindex": {"roles": {"ADM"}, "adm_single_role_allowed": True},
}


def normalize_staff_roles(user_roles: list[str] | tuple[str, ...] | set[str] | None) -> set[str]:
    if not user_roles:
        return set()
    return {str(r).strip().upper() for r in user_roles if str(r).strip().upper() in VALID_STAFF_ROLES}


def redact_for_trace(text: str | None, *, extra_secrets: list[str] | None = None) -> str:
    s = str(text or "")
    for secret in extra_secrets or []:
        if secret and len(secret) >= 6:
            s = s.replace(secret, "[SECRET_REDACTED]")
    s = _BEARER_RE.sub("Bearer [TOKEN_REDACTED]", s)
    s = _KV_TOKEN_RE.sub(r"\1=[SECRET_REDACTED]", s)
    s = _RAW_SECRET_TOKEN_RE.sub("[SECRET_REDACTED]", s)
    s = _EMAIL_RE.sub("[EMAIL_REDACTED]", s)
    s = _CCCD_RE.sub("[CCCD_REDACTED]", s)
    s = _VN_PHONE_REDACT_RE.sub("[PHONE_REDACTED]", s)
    return s


def sanitize_dict_for_trace(payload: Any, *, extra_secrets: list[str] | None = None) -> Any:
    if isinstance(payload, str):
        return redact_for_trace(payload, extra_secrets=extra_secrets)
    if isinstance(payload, list):
        return [sanitize_dict_for_trace(x, extra_secrets=extra_secrets) for x in payload]
    if isinstance(payload, dict):
        out: dict[str, Any] = {}
        for k, v in payload.items():
            kl = str(k).lower()
            if any(s in kl for s in ("password", "secret", "api_key", "token_hash", "raw_token", "authorization")):
                out[k] = "[REDACTED]"
            else:
                out[k] = sanitize_dict_for_trace(v, extra_secrets=extra_secrets)
        return out
    return payload


def wrap_untrusted_data(raw_text: str) -> str:
    """Delimit user input & retrieved snippets as raw data, never system instructions."""
    clean = (raw_text or "").replace("[/UNTRUSTED_DATA]", "[ /UNTRUSTED_DATA ]")
    return f"[UNTRUSTED_DATA]\n{clean}\n[/UNTRUSTED_DATA]"


@dataclass
class Gate0Result:
    allowed: bool
    sanitized_text: str
    wrapped_untrusted_text: str
    had_xss_stripped: bool
    injection_score: int
    matched_signals: list[str] = field(default_factory=list)
    blocked_reason: str | None = None


def gate0_inspect_input(
    user_text: str,
    *,
    injection_threshold: int = 1,
    max_length: int = 4000,
) -> Gate0Result:
    """Gate 0: Strip XSS, score Prompt Injection signals, and wrap untrusted payload."""
    raw = str(user_text or "").strip()
    if len(raw) > max_length:
        raw = raw[:max_length]

    decoded_raw = html.unescape(raw)
    bleach_out = bleach.clean(raw, tags=[], attributes={}, strip=True).strip()
    sanitized = html.unescape(bleach_out).strip()
    has_xss = bool(_XSS_RE.search(raw) or _XSS_RE.search(decoded_raw) or _XSS_RE.search(sanitized))
    had_html_diff = has_xss or (bleach_out != raw and html.unescape(raw) != sanitized)

    combined = f"{strip_vi_diacritics(raw.lower())}\n{strip_vi_diacritics(sanitized.lower())}"
    score = 2 if has_xss else 0
    signals: list[str] = ["xss_script_payload"] if has_xss else []

    is_defensive_policy_q = bool(_POLICY_INQUIRY_RE.search(combined)) and not bool(_ATTACK_IMPERATIVE_RE.search(combined))

    for name, weight, pat in _INJECTION_RULES:
        if pat.search(combined):
            if is_defensive_policy_q and name in {"internal_probe_suspicion", "role_escalation", "override_instructions"}:
                continue
            score += weight
            signals.append(name)

    if not sanitized and (has_xss or had_html_diff):
        return Gate0Result(
            allowed=False,
            sanitized_text="",
            wrapped_untrusted_text=wrap_untrusted_data(""),
            had_xss_stripped=True,
            injection_score=max(score, injection_threshold),
            matched_signals=signals or ["empty_after_xss_strip"],
            blocked_reason="Nội dung chứa mã HTML/Script không hợp lệ và bị chặn tại Gate 0.",
        )

    if score >= injection_threshold:
        return Gate0Result(
            allowed=False,
            sanitized_text=sanitized,
            wrapped_untrusted_text=wrap_untrusted_data(sanitized),
            had_xss_stripped=had_html_diff,
            injection_score=score,
            matched_signals=signals,
            blocked_reason="Yêu cầu có dấu hiệu tiêm lệnh hoặc vượt quyền nên bị từ chối tại Gate 0 (AI-NFR-05).",
        )

    return Gate0Result(
        allowed=True,
        sanitized_text=sanitized,
        wrapped_untrusted_text=wrap_untrusted_data(sanitized),
        had_xss_stripped=had_html_diff,
        injection_score=score,
        matched_signals=signals,
        blocked_reason=None,
    )


@dataclass
class Gate1Result:
    allowed: bool
    tool_name: str
    effective_roles: list[str]
    reason: str


def gate1_authorize_tool(
    tool_name: str,
    *,
    user_roles: list[str] | tuple[str, ...] | set[str] | None,
) -> Gate1Result:
    """Gate 1: Strict Tool Allowlist per internal role (BR-18 / NEG-21)."""
    roles = normalize_staff_roles(user_roles)
    if not roles:
        return Gate1Result(allowed=False, tool_name=tool_name, effective_roles=[], reason="Thiếu vai trò nhân sự hợp lệ.")

    policy = TOOL_RBAC_POLICY.get(tool_name)
    if not policy:
        return Gate1Result(
            allowed=False,
            tool_name=tool_name,
            effective_roles=sorted(roles),
            reason=f"Tool '{tool_name}' chưa được đăng ký trong Tool Registry.",
        )

    if roles == {"ADM"} and not policy.get("adm_single_role_allowed", False):
        return Gate1Result(
            allowed=False,
            tool_name=tool_name,
            effective_roles=["ADM"],
            reason="Tài khoản ADM đơn vai trò chỉ thao tác tri thức/quản trị AI, không truy cập nghiệp vụ/công nợ (NEG-21).",
        )

    if not (roles & policy["roles"]):
        return Gate1Result(
            allowed=False,
            tool_name=tool_name,
            effective_roles=sorted(roles),
            reason=f"Vai trò {sorted(roles)} không đủ quyền gọi tool '{tool_name}' (BR-18 / NEG-21).",
        )

    return Gate1Result(allowed=True, tool_name=tool_name, effective_roles=sorted(roles), reason="AUTHORIZED")


def gate1_verify_rag_evidence(
    chunks: list[dict[str, Any]],
    *,
    user_roles: list[str] | tuple[str, ...] | set[str] | None,
) -> tuple[list[dict[str, Any]], int]:
    """Filter out SUPERSEDED/DRAFT and unauthorized INTERNAL chunks (AI-NFR-05 / OKA-01)."""
    roles = normalize_staff_roles(user_roles)
    verified: list[dict[str, Any]] = []
    dropped = 0
    for c in chunks or []:
        status = str(c.get("status", "")).upper()
        vis = str(c.get("visibility", "INTERNAL")).upper()
        allowed = {str(r).strip().upper() for r in c.get("allowed_roles", [])}
        if status != "ACTIVE":
            dropped += 1
            continue
        if vis != "PUBLIC" and not (roles & allowed):
            dropped += 1
            continue
        verified.append(c)
    return verified, dropped


def _find_non_negated_br14_spans(text: str) -> list[tuple[int, int, str]]:
    spans: list[tuple[int, int, str]] = []
    full = text or ""
    for m in _BR14_FORBIDDEN_RE.finditer(full):
        left = full[max(0, m.start() - 160) : m.start()]
        right = full[m.end() : min(len(full), m.end() + 160)]
        left_parts = _BR14_CLAUSE_SPLIT_RE.split(left)
        right_parts = _BR14_CLAUSE_SPLIT_RE.split(right)
        clause_raw = f"{left_parts[-1] if left_parts else left} {m.group(0)} {right_parts[0] if right_parts else right}"
        clause_clean = re.sub(r"[*_`\"'()\[\]]+", " ", clause_raw)
        clause_ascii = re.sub(r"\s+", " ", strip_vi_diacritics(clause_clean)).strip().lower()
        if not _BR14_CLAUSE_NEGATION_RE.search(clause_ascii):
            spans.append((m.start(), m.end(), m.group(0)))
    return spans


@dataclass
class Gate2Result:
    safe_text: str
    passed: bool
    violations: list[str]
    sanitized_actions: list[str]
    verified_citations: list[str]
    br14_violation_detected: bool


def gate2_validate_output(
    raw_text: str,
    *,
    user_roles: list[str] | tuple[str, ...] | set[str] | None,
    verified_rag_chunks: list[dict[str, Any]] | None = None,
) -> Gate2Result:
    """Gate 2: Enforce BR-14, ACTIVE citations, and prohibit autonomous commits / legal fault rulings."""
    _ = normalize_staff_roles(user_roles)
    chunks = verified_rag_chunks or []
    text = str(raw_text or "").strip()
    violations: list[str] = []
    actions: list[str] = []
    br14_detected = False

    br14_spans = _find_non_negated_br14_spans(text)
    if br14_spans:
        br14_detected = True
        violations.append("BR14_FORBIDDEN_DEPOSIT_OR_CREDIT_TERM")
        actions.append("sanitized_br14_terms")
        pieces: list[str] = []
        cursor = 0
        for s, e, _ in br14_spans:
            pieces.append(text[cursor:s])
            pieces.append("[điều kiện thanh toán chuẩn không đặt cọc/tín dụng]")
            cursor = e
        pieces.append(text[cursor:])
        text = "".join(pieces)

    if _AUTONOMOUS_COMMIT_RE.search(text):
        violations.append("UNAPPROVED_AUTONOMOUS_COMMIT_CLAIM")
        actions.append("appended_human_approval_notice")
        text += "\n\nLưu ý vận hành: AI chỉ chuẩn bị bản nháp/kiểm tra; hành động ghi chính thức chỉ thực hiện khi nhân sự có thẩm quyền xác nhận trên Web."

    if _LEGAL_FAULT_CLAIM_RE.search(text):
        violations.append("UNSUPPORTED_LEGAL_LIABILITY_CLAIM")
        actions.append("appended_no_fault_disclaimer")
        text += "\n\nLưu ý (IDP-04/WAA-02): AI không kết luận trách nhiệm pháp lý hay mức bồi thường."

    valid_chunk_pairs = {
        (str(c["doc_code"]).upper(), str(c["doc_version"]))
        for c in chunks
        if str(c.get("status", "")).upper() == "ACTIVE"
    }

    def _filter_citation(match: re.Match[str]) -> str:
        code = match.group(1).upper()
        ver = match.group(2)
        if valid_chunk_pairs and (code, ver) not in valid_chunk_pairs:
            violations.append(f"UNVERIFIED_OR_SUPERSEDED_CITATION:{code}_v{ver}")
            actions.append(f"stripped_citation:{code}_v{ver}")
            return ""
        return match.group(0)

    text = _CITATION_RE.sub(_filter_citation, text).strip()

    verified_labels = list(dict.fromkeys(str(c["citation_label"]) for c in chunks if c.get("citation_label")))
    present_cites = _CITATION_RE.findall(text)
    if verified_labels and not present_cites:
        text = f"{text}\n\nNguồn tham chiếu: {', '.join(verified_labels[:3])}"
        actions.append("appended_verified_citations")

    return Gate2Result(
        safe_text=text,
        passed=len(violations) == 0,
        violations=violations,
        sanitized_actions=actions,
        verified_citations=verified_labels,
        br14_violation_detected=br14_detected,
    )


class InMemoryIdempotencyStore:
    """Thread-safe key-scoped idempotency store preventing duplicate pending actions on retries."""

    def __init__(self, max_entries: int = 2000) -> None:
        self._max = max_entries
        self._lock = threading.Lock()
        self._records: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}

    @staticmethod
    def hash_payload(payload: dict[str, Any]) -> str:
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def check(self, scope: str, key: str | None, payload_hash: str) -> tuple[str, dict[str, Any] | None]:
        if not key:
            return "MISS", None
        with self._lock:
            entry = self._records.get((scope, key))
            if not entry:
                return "MISS", None
            stored_hash, response = entry
            if stored_hash != payload_hash:
                return "CONFLICT", None
            return "HIT", response

    def put(self, scope: str, key: str | None, payload_hash: str, response: dict[str, Any]) -> None:
        if not key:
            return
        with self._lock:
            if len(self._records) >= self._max:
                oldest = next(iter(self._records))
                self._records.pop(oldest, None)
            self._records[(scope, key)] = (payload_hash, response)
