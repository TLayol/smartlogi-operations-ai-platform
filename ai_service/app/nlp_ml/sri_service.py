"""SRI-01..05 Service Request Intelligence: Normalization, Top-5 Duplicate Matching, Classifier, Extractor & Clarification."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.config import MODELS_DIR
from app.text_utils import strip_vi_diacritics

VN_PHONE_RE = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.\-]?\d){8,10}(?!\d)")
VN_PHONE_CANDIDATE_RE = re.compile(r"(?<!\d)(?:\+?84|0)(?:[\s.\-]?\d){7,13}(?!\d)", re.IGNORECASE)
_NON_PHONE_ID_PREFIX_RE = re.compile(
    r"(?:\bcccd\b|\bcmnd\b|can\s*cuoc(?:\s+cong\s+dan)?|so\s+dinh\s+danh|ma\s+so\s+thue|\bmst\b|tai\s+khoan\s+ngan\s+hang|\bstk\b)\s*(?:so\s*)?[:=\-]?\s*$",
    re.IGNORECASE,
)
WEIGHT_TON_RE = re.compile(r"(?<![A-Za-z0-9_])(-?\d+(?:[.,]\d+)?)\s*(?:tấn|tan|t\b)", re.IGNORECASE)
WEIGHT_KG_RE = re.compile(r"(?<![A-Za-z0-9_])(-?\d+(?:[.,]\d+)?)\s*(?:kg|kí|ký|ki\b)", re.IGNORECASE)
DAYS_RE = re.compile(r"(?<![A-Za-z0-9_])(-?\d+)\s*(?:ngày|ngay|hôm|hom)\b", re.IGNORECASE)
WHS_QTY_RE = re.compile(r"(?<![A-Za-z0-9_])(-?\d+(?:[.,]\d+)?)\s*(kiện|kien|thùng|thung|pallet)\b", re.IGNORECASE)
DATE_DMY_RE = re.compile(r"(?<!\d)(\d{1,2})[/\-](\d{1,2})[/\-](20\d{2})(?!\d)")
DATE_ISO_RE = re.compile(r"(?<!\d)(20\d{2})-(\d{1,2})-(\d{1,2})(?!\d)")
VN_TZ = timezone(timedelta(hours=7))
RELATIVE_DATE_RE = re.compile(
    r"\b("
    r"(?:hôm|hom|sáng|sang|trưa|trua|chiều|chieu|tối|toi)\s+nay|"
    r"(?:ngày|ngay|sáng|sang|trưa|trua|chiều|chieu|tối|toi)\s+mai|"
    r"(?:ngày|ngay|sáng|sang|trưa|trua|chiều|chieu|tối|toi)\s+(?:kia|mốt|mot)"
    r")\b",
    re.IGNORECASE,
)
TIME_HM_RE = re.compile(
    r"(?<!\d)([01]?\d|2[0-3])\s*(?:h|:|giờ|gio)\s*([0-5]\d)?\b",
    re.IGNORECASE,
)
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")

FROM_TO_RE = re.compile(
    r"(?:từ|tu|điểm lấy(?:\s*hàng)?(?:\s*(?:ở|tại))?|lấy(?:\s*hàng)?(?:\s*(?:ở|tại))?)\s+"
    r"([^\n;?!]{3,90}?)\s+(?:đến|den|tới|toi|đi|di|->|sang|về|ve)\s+"
    r"([^\n;?!]{3,90}?)"
    r"(?=\s+(?:lúc|luc|ngay|ngày|sdt|sđt|lh|từ|tu|email|gấp|gap|khi|với|voi|"
    r"(?:sáng|sang|trưa|trua|chiều|chieu|tối|toi)\s+(?:nay|mai|kia|mốt|mot)|"
    r"hôm\s+nay|hom\s+nay|ngày\s+mai|ngay\s+mai|ngày\s+kia|ngay\s+kia|ngày\s+mốt|ngay\s+mot|"
    r"\d{1,2}\s*(?:h\d{0,2}|giờ|gio))\b"
    r"|\.(?:\s+(?:sđt|sdt|lh|liên\s*hệ|lien\s*he|email|gấp|gap)\b|\s*$)|[\n;?!]|$)",
    re.IGNORECASE,
)
PICKUP_ONLY_RE = re.compile(
    r"(?:điểm\s*lấy(?:\s*hàng)?(?:\s*(?:ở|tại))?|lấy(?:\s*hàng)?(?:\s*(?:ở|tại)))\s+([^\n,;?!]{3,90})",
    re.IGNORECASE,
)
DELIVERY_ONLY_RE = re.compile(
    r"(?:điểm\s*giao(?:\s*hàng)?(?:\s*(?:ở|tại|đến|tới))?|giao(?:\s*hàng)?(?:\s*(?:ở|tại|đến|tới)))\s+([^\n,;?!]{3,90})",
    re.IGNORECASE,
)

_VEHICLE_TON_PREFIX_RE = re.compile(r"\b(?:xe(?:\s+(?:tai|van|cho))?|thue\s+xe|loai\s+xe|tai\s+trong)\s*$", re.IGNORECASE)
_DOMAIN_SIGNAL_KEYWORDS = (
    "van chuyen", "van tai", "cho hang", "giao hang", "diem lay", "diem giao", "gui hang", "chuyen hang",
    "kg", "tan", "thue xe", "tu lai", "khong tai xe", "ngay thue", "ban giao xe", "xe tai", "xe van",
    "luu kho", "nhap kho", "xuat kho", "ton kho", "kien", "thung", "pallet", "kho bai", "whs",
)

AMBIGUITY_RE = re.compile(
    r"(?:\b(?:hoặc|hoac|tùy|tuy|khoảng|khoang|tầm|tam)\b|\d+\s*[-–]\s*\d+\s*(?:chuyến|chuyen|xe|ngày|ngay|tấn|tan))",
    re.IGNORECASE,
)

_CORP_REPLACEMENTS = (
    (re.compile(r"\b(?:ctcp|cty\s*cp|c\.t\.c\.p)\b", re.IGNORECASE), "công ty cổ phần"),
    (re.compile(r"\b(?:cty\s*tnhh)\b", re.IGNORECASE), "công ty tnhh"),
    (re.compile(r"\b(?:cty|c\.ty|công ty|cong ty)\b", re.IGNORECASE), "công ty"),
    (re.compile(r"\b(?:trách nhiệm hữu hạn|trach nhiem huu han|t\.n\.h\.h)\b", re.IGNORECASE), "tnhh"),
    (re.compile(r"\b(?:cổ phần|co phan|c\.p)\b", re.IGNORECASE), "cổ phần"),
    (re.compile(r"\b(?:tm\s*&\s*dv|tm\s*dv|tmdv)\b", re.IGNORECASE), "thương mại dịch vụ"),
)

_SAFE_VI_ABBREV = (
    (re.compile(r"\bsdt\b", re.IGNORECASE), "SĐT"),
    (re.compile(r"\blh\b", re.IGNORECASE), "liên hệ"),
)

REQUIRED_FIELDS_BY_SERVICE: dict[str, list[tuple[str, str]]] = {
    "TRANSPORT": [
        ("contact_phone", "Số điện thoại liên hệ (10 chữ số)"),
        ("pickup_address", "Điểm lấy hàng"),
        ("delivery_address", "Điểm giao hàng"),
        ("weight_kg", "Khối lượng hàng ước tính (kg)"),
        ("planned_date", "Thời gian lấy hàng dự kiến"),
    ],
    "RENTAL": [
        ("contact_phone", "Số điện thoại liên hệ (10 chữ số)"),
        ("vehicle_type_code", "Loại xe / tải trọng cần thuê (VAN_1T / TRUCK_2T / TRUCK_5T)"),
        ("rental_days", "Số ngày / khung thời gian thuê"),
        ("planned_date", "Thời điểm bắt đầu thuê"),
    ],
    "WAREHOUSE": [
        ("contact_phone", "Số điện thoại liên hệ (10 chữ số)"),
        ("warehouse_unit", "Đơn vị đếm lưu kho (KIEN / THUNG / PALLET)"),
        ("warehouse_qty", "Số lượng nguyên dương hợp lệ theo BR-10"),
        ("planned_date", "Thời gian dự kiến nhập kho"),
    ],
}


def _is_non_phone_id_context(text: str, start: int) -> bool:
    """Return True when a numeric token immediately follows CCCD/CMND/MST/STK labels rather than phone."""
    prefix = strip_vi_diacritics((text[max(0, start - 36) : start] or "").lower())
    return bool(_NON_PHONE_ID_PREFIX_RE.search(prefix))


def normalize_vn_phone_strict(raw: str | None) -> tuple[str | None, str | None]:
    """Normalize phone to 10-digit Vietnamese `0xxxxxxxxx`; return (normalized, error_msg)."""
    if not raw:
        return None, None
    cleaned = re.sub(r"[\s\-\.\(\)]+", "", str(raw).strip())
    if cleaned.startswith("+84"):
        cleaned = "0" + cleaned[3:]
    elif cleaned.startswith("84") and len(cleaned) == 11:
        cleaned = "0" + cleaned[2:]
    if re.fullmatch(r"0\d{9}", cleaned):
        return cleaned, None
    return None, f"Số điện thoại '{raw}' không hợp lệ (cần đúng 10 chữ số bắt đầu bằng 0 hoặc +84)."


def normalize_entity_name(name: str | None) -> str:
    """Clean Vietnamese company names into canonical accent-folded form for fuzzy matching."""
    raw = strip_vi_diacritics((name or "").strip().lower())
    for pat, repl in _CORP_REPLACEMENTS:
        raw = pat.sub(strip_vi_diacritics(repl.lower()), raw)
    cleaned = re.sub(r"[^a-z0-9]+", " ", raw)
    return re.sub(r"\s+", " ", cleaned).strip()


def extract_customer_name_candidate(raw_text: str) -> str:
    """Extract organization/customer segment before service/action verbs for SRI-02 duplicate check."""
    text = re.sub(r"\s+", " ", str(raw_text or "")).strip()
    if not text:
        return ""
    m = re.search(
        r"(?:Công\s*ty(?:\s+(?:TNHH|CP|Cổ\s*phần|TM\s*&\s*DV))?|Cty(?:\s+(?:TNHH|CP))?|CTCP|Doanh\s*nghiệp|Khách\s*hàng|Khách)\s+"
        r"([^,;:\n]+?)(?=\s+(?:cần|muốn|đăng\s*ký|yêu\s*cầu|gửi|vận\s*chuyển|thuê|lưu\s*kho|nhập\s*kho|sđt|sdt|điện\s*thoại|tel|0\d{8}|\+84)|$)",
        text,
        re.IGNORECASE,
    )
    if m:
        return m.group(0).strip(" ,.;:-")
    head = re.split(
        r"\s+(?:cần|muốn|yêu\s*cầu|đặt|gửi|vận\s*chuyển|thuê|lưu\s*kho|nhập\s*kho|sđt|sdt)\b",
        text,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]
    head = re.sub(r"(?:\+?84|0)(?:[\s.\-]?\d){8,13}", "", head).strip(" ,.;:-")
    return head[:90] if head else text[:80]


def sri01_normalize_request_text(raw_text: str) -> dict[str, Any]:
    """SRI-01: Keep raw_text intact, produce normalized_text, diff spans, and ambiguity warnings."""
    raw = str(raw_text or "")
    normalized = re.sub(r"\s+", " ", raw).strip()
    diffs: list[dict[str, str]] = []
    warnings: list[str] = []

    if raw != normalized:
        diffs.append({"type": "WHITESPACE", "original": "khoảng trắng dư", "normalized": "chuẩn 1 dấu cách"})

    def _repl_weight_ton(m: re.Match[str]) -> str:
        prefix = strip_vi_diacritics(normalized[max(0, m.start() - 24) : m.start()].lower())
        if _VEHICLE_TON_PREFIX_RE.search(prefix) or "thue xe" in prefix:
            return m.group(0)
        val_f = float(m.group(1).replace(",", "."))
        if val_f <= 0:
            return m.group(0)
        kg_val = int(round(val_f * 1000))
        out = f"{kg_val} kg"
        diffs.append({"type": "UNIT_TON_TO_KG", "original": m.group(0), "normalized": out})
        return out

    normalized = WEIGHT_TON_RE.sub(_repl_weight_ton, normalized)

    def _repl_phone(m: re.Match[str]) -> str:
        if _is_non_phone_id_context(normalized, m.start()):
            return m.group(0)
        norm_p, err = normalize_vn_phone_strict(m.group(0))
        if norm_p:
            if m.group(0) != norm_p:
                diffs.append({"type": "PHONE_10_DIGITS", "original": m.group(0), "normalized": norm_p})
            return norm_p
        warnings.append(err or f"Giữ nguyên chuỗi số '{m.group(0)}' do chưa đủ 10 chữ số hợp lệ.")
        return m.group(0)

    normalized = VN_PHONE_CANDIDATE_RE.sub(_repl_phone, normalized)

    def _repl_iso_date(m: re.Match[str]) -> str:
        out = f"{int(m.group(3)):02d}/{int(m.group(2)):02d}/{m.group(1)}"
        diffs.append({"type": "DATE_FORMAT", "original": m.group(0), "normalized": out})
        return out

    normalized = DATE_ISO_RE.sub(_repl_iso_date, normalized)

    for pat, repl in _SAFE_VI_ABBREV:
        def _abbr(m: re.Match[str], r_val: str = repl) -> str:
            if m.group(0) != r_val:
                diffs.append({"type": "ABBREV", "original": m.group(0), "normalized": r_val})
            return r_val
        normalized = pat.sub(_abbr, normalized)

    for amb_m in AMBIGUITY_RE.finditer(raw):
        warnings.append(f"Phát hiện cách hiểu mơ hồ '{amb_m.group(0)}' — giữ nguyên đoạn gốc để SAL xác nhận.")

    return {
        "raw_text": raw,
        "normalized_text": normalized,
        "changed": len(diffs) > 0,
        "diffs": diffs,
        "warnings": warnings,
        "requires_sal_confirmation": True,
    }


def sri02_match_duplicate_requests(
    *,
    query_name: str,
    query_phone: str | None = None,
    service_type: str | None = None,
    location_hint: str | None = None,
    candidates: list[dict[str, Any]],
    top_k: int = 5,
    similarity_threshold: float = 0.74,
    char_weight: float = 0.60,
    method: str = "hybrid_tfidf_jaccard",
) -> dict[str, Any]:
    """SRI-02: Return at most 5 candidate duplicates with explicit match reasons (auto_merge=False)."""
    from difflib import SequenceMatcher

    top_k = max(1, min(5, int(top_k)))
    q_phone, _ = normalize_vn_phone_strict(query_phone)
    q_norm = normalize_entity_name(query_name)
    q_tokens = set(q_norm.split())
    q_loc = strip_vi_diacritics((location_hint or "").lower())
    cand_names = [normalize_entity_name(c.get("name") or c.get("contact_org_name") or "") for c in candidates]

    tfidf_sims = np.zeros(len(candidates), dtype=float)
    if method == "hybrid_tfidf_jaccard" and q_norm and any(cand_names):
        corpus = [q_norm] + cand_names
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True)
        mat = vec.fit_transform(corpus)
        tfidf_sims = cosine_similarity(mat[0:1], mat[1:]).ravel()

    scored: list[dict[str, Any]] = []
    for idx, c in enumerate(candidates):
        c_name_raw = str(c.get("name") or c.get("contact_org_name") or "")
        c_norm = cand_names[idx]
        c_phone, _ = normalize_vn_phone_strict(c.get("phone") or c.get("contact_phone") or "")
        reasons: list[str] = []

        if method == "exact":
            name_sim = 1.0 if (q_norm and q_norm == c_norm) else 0.0
        elif method == "sequence":
            name_sim = SequenceMatcher(None, q_norm, c_norm).ratio() if (q_norm and c_norm) else 0.0
        else:
            c_tokens = set(c_norm.split())
            jaccard = len(q_tokens & c_tokens) / max(1, len(q_tokens | c_tokens)) if (q_tokens or c_tokens) else 0.0
            name_sim = char_weight * float(tfidf_sims[idx]) + (1.0 - char_weight) * jaccard
            if q_norm and c_norm and len(c_norm) >= 6:
                if c_norm in q_norm or q_norm in c_norm or (len(c_tokens) >= 2 and c_tokens.issubset(q_tokens)):
                    name_sim = max(name_sim, 0.90)

        phone_match = bool(q_phone and c_phone and q_phone == c_phone)
        if phone_match:
            reasons.append(f"Trùng SĐT 10 chữ số ({q_phone})")
        if name_sim >= 0.72:
            reasons.append(f"Tên khách hàng/tổ chức tương đồng ({int(round(name_sim * 100))}%)")

        svc_bonus = 0.0
        c_svc = str(c.get("service_type") or "").upper()
        if service_type and c_svc and service_type.upper() == c_svc:
            svc_bonus = 0.08
            reasons.append(f"Cùng loại dịch vụ ({c_svc})")

        loc_bonus = 0.0
        c_loc = strip_vi_diacritics(str(c.get("address") or c.get("pickup_address") or "").lower())
        if q_loc and c_loc:
            q_loc_toks = {t for t in re.findall(r"[a-z0-9]+", q_loc) if len(t) >= 3}
            c_loc_toks = {t for t in re.findall(r"[a-z0-9]+", c_loc) if len(t) >= 3}
            if len(q_loc_toks & c_loc_toks) >= 2:
                loc_bonus = 0.07
                reasons.append("Cùng khu vực/địa điểm")

        final_score = min(1.0, max(name_sim, 0.92 if phone_match else 0.0) + (0.08 if phone_match and name_sim >= 0.6 else 0.0) + svc_bonus + loc_bonus)
        if phone_match or final_score >= similarity_threshold:
            if not reasons:
                reasons.append(f"Điểm khớp tổng hợp {int(round(final_score * 100))}%")
            scored.append(
                {
                    "code": c.get("code") or f"REC-{idx+1}",
                    "name": c_name_raw,
                    "phone": c_phone or c.get("phone"),
                    "service_type": c_svc or None,
                    "similarity_score": round(float(final_score), 4),
                    "phone_match": phone_match,
                    "match_reasons": reasons,
                }
            )

    scored.sort(key=lambda x: (-float(x["similarity_score"]), str(x["code"])))
    return {
        "auto_merge": False,
        "max_candidates": 5,
        "matches": scored[:top_k],
    }


def _heuristic_service_scores(text: str) -> dict[str, float]:
    low = strip_vi_diacritics((text or "").lower())
    s_trn = sum(1.0 for kw in ("van chuyen", "van tai", "cho hang", "diem lay", "diem giao", "giao hang", "kg", "tan") if kw in low)
    s_rnt = sum(1.0 for kw in ("thue xe", "tu lai", "khong tai xe", "ngay thue", "ban giao xe", "xe 2 tan", "xe 5 tan", "van 1 tan") if kw in low)
    s_whs = sum(1.0 for kw in ("luu kho", "nhap kho", "xuat kho", "ton kho", "kien", "thung", "pallet", "kho bai", "whs") if kw in low)
    total = s_trn + s_rnt + s_whs
    if total == 0:
        return {"TRANSPORT": 0.34, "RENTAL": 0.33, "WAREHOUSE": 0.33}
    return {
        "TRANSPORT": round(s_trn / total, 4),
        "RENTAL": round(s_rnt / total, 4),
        "WAREHOUSE": round(s_whs / total, 4),
    }


class SRIService:
    """Service Request Intelligence runtime serving SRI-01..05."""

    def __init__(self, models_dir: Path | None = None) -> None:
        self.models_dir = models_dir or MODELS_DIR
        self.svc_model: Any = None
        self.intent_model: Any = None
        self.load_models()

    def load_models(self) -> None:
        svc_p = self.models_dir / "sri_service_clf.joblib"
        int_p = self.models_dir / "sri_intent_clf.joblib"
        self.svc_model = joblib.load(svc_p) if svc_p.exists() else None
        self.intent_model = joblib.load(int_p) if int_p.exists() else None

    def classify_request(self, text: str, *, min_confidence: float = 0.42) -> dict[str, Any]:
        """SRI-03: Predict service_type, intent, and rule-transparent priority."""
        clean = (text or "").strip()
        ascii_low = strip_vi_diacritics(clean.lower())
        signals: list[str] = []

        if self.svc_model is not None and len(ascii_low) >= 6:
            probs = self.svc_model.predict_proba([ascii_low])[0]
            classes = list(self.svc_model.classes_)
            svc_probs = {str(c): round(float(p), 4) for c, p in zip(classes, probs)}
        else:
            svc_probs = _heuristic_service_scores(clean)

        best_svc = max(svc_probs, key=lambda k: svc_probs[k])
        svc_conf = svc_probs[best_svc]
        has_domain_cue = any(kw in ascii_low for kw in _DOMAIN_SIGNAL_KEYWORDS)
        if svc_conf < min_confidence or len(clean) < 8 or not has_domain_cue:
            predicted_svc = "INSUFFICIENT_INFO"
            signals.append("Thiếu tín hiệu dịch vụ rõ ràng hoặc độ tin cậy dưới ngưỡng -> đề xuất SAL xác nhận thêm")
        else:
            predicted_svc = best_svc
            signals.append(f"Loại dịch vụ khớp tín hiệu chính '{best_svc}' ({svc_conf:.2%})")

        if self.intent_model is not None and len(ascii_low) >= 6:
            ip = self.intent_model.predict_proba([ascii_low])[0]
            ic = list(self.intent_model.classes_)
            intent_probs = {str(c): round(float(p), 4) for c, p in zip(ic, ip)}
            best_intent = max(intent_probs, key=lambda k: intent_probs[k])
            intent_conf = intent_probs[best_intent]
        else:
            best_intent, intent_conf = "QUOTE_REQUEST", 0.5
            intent_probs = {"QUOTE_REQUEST": 0.5}

        # Transparent priority rules (no sensitive customer attributes)
        if any(k in ascii_low for k in ("khieu nai", "su co", "phan anh", "mat hang", "hong hang")):
            priority, prio_reason = "HIGH", "Rule ưu tiên: Khiếu nại / Sự cố cần phản hồi gấp"
        elif any(k in ascii_low for k in ("gap", "trong ngay", "hoa toc", "khan cap")):
            priority, prio_reason = "HIGH", "Rule ưu tiên: Yêu cầu giao/xử lý gấp"
        elif best_intent == "CHANGE_REQUEST" or any(k in ascii_low for k in ("thay doi", "doi gio", "gia han")):
            priority, prio_reason = "MEDIUM", "Rule ưu tiên: Đề nghị thay đổi lịch/thời gian đơn hiện hữu"
        else:
            priority, prio_reason = "NORMAL", "Rule ưu tiên: Yêu cầu tư vấn/báo giá tiêu chuẩn"
        signals.append(prio_reason)

        return {
            "service_type": predicted_svc,
            "service_confidence": round(float(svc_conf), 4),
            "service_probabilities": svc_probs,
            "intent": best_intent,
            "intent_confidence": round(float(intent_conf), 4),
            "intent_probabilities": intent_probs,
            "priority": priority,
            "priority_rule_reason": prio_reason,
            "signals": signals,
            "requires_sal_confirmation": True,
        }

    def extract_fields(
        self,
        raw_text: str,
        *,
        service_hint: str | None = None,
        conf_threshold: float = 0.70,
    ) -> dict[str, Any]:
        """SRI-04: Extract business fields with [start, end] source spans, confidence & Stage 1 checks."""
        norm_out = sri01_normalize_request_text(raw_text)
        cls_out = self.classify_request(norm_out["normalized_text"])
        svc = service_hint.upper() if service_hint else cls_out["service_type"]
        src = raw_text or ""
        fields: list[dict[str, Any]] = []
        conflicts: list[str] = []

        def _add_field(
            name: str,
            val: Any,
            m: re.Match[str] | None,
            conf: float,
            *,
            valid: bool = True,
            err: str | None = None,
            span: list[int] | None = None,
            source_text: str | None = None,
        ) -> None:
            resolved_span = span if span is not None else ([m.start(), m.end()] if m else None)
            resolved_src = source_text if source_text is not None else (m.group(0) if m else None)
            fields.append(
                {
                    "field": name,
                    "value": val if (conf >= conf_threshold and valid) else (None if not valid else val),
                    "raw_candidate": val,
                    "source_span": resolved_span,
                    "source_text": resolved_src,
                    "confidence": round(float(conf), 3),
                    "state": "extracted" if valid else "conflict",
                    "auto_save_allowed": bool(conf >= conf_threshold and valid),
                    "valid": valid,
                    "validation_error": err,
                }
            )
            if err:
                conflicts.append(err)

        # Contact phone (skip non-phone ID prefixes like CCCD/CMND, prefer valid 10-digit candidate else flag first conflict)
        phone_matches = [m for m in VN_PHONE_CANDIDATE_RE.finditer(src) if not _is_non_phone_id_context(src, m.start())]
        if not phone_matches:
            phone_matches = [m for m in VN_PHONE_RE.finditer(src) if not _is_non_phone_id_context(src, m.start())]
        if phone_matches:
            chosen_m = phone_matches[0]
            chosen_norm, chosen_err = normalize_vn_phone_strict(chosen_m.group(0))
            for cand_m in phone_matches:
                c_norm, c_err = normalize_vn_phone_strict(cand_m.group(0))
                if c_norm and not c_err:
                    chosen_m, chosen_norm, chosen_err = cand_m, c_norm, None
                    break
            _add_field("contact_phone", chosen_norm or chosen_m.group(0), chosen_m, 0.96 if chosen_norm else 0.45, valid=(chosen_err is None), err=chosen_err)

        em = EMAIL_RE.search(src)
        if em:
            _add_field("contact_email", em.group(0), em, 0.98)

        dm = DATE_DMY_RE.search(src) or DATE_ISO_RE.search(src)
        if dm:
            if len(dm.group(1)) == 4:
                year_i, month_i, day_i = int(dm.group(1)), int(dm.group(2)), int(dm.group(3))
            else:
                day_i, month_i, year_i = int(dm.group(1)), int(dm.group(2)), int(dm.group(3))
            date_val = f"{day_i:02d}/{month_i:02d}/{year_i}"
            try:
                datetime(year_i, month_i, day_i)
                _add_field("planned_date", date_val, dm, 0.94)
            except ValueError:
                _add_field(
                    "planned_date",
                    date_val,
                    dm,
                    0.40,
                    valid=False,
                    err=f"Ngày dự kiến '{dm.group(0)}' không hợp lệ theo lịch dương.",
                )
        else:
            rel_m = RELATIVE_DATE_RE.search(src)
            if rel_m:
                rel_ascii = strip_vi_diacritics(rel_m.group(1).lower())
                offset_days = 0 if "nay" in rel_ascii else (1 if "mai" in rel_ascii else 2)
                target_dt = datetime.now(VN_TZ) + timedelta(days=offset_days)
                date_val = target_dt.strftime("%d/%m/%Y")
                _add_field("planned_date", date_val, rel_m, 0.82)
                norm_out["warnings"].append(
                    f"Đã tạm quy đổi mốc tương đối '{rel_m.group(0)}' thành {date_val} (giờ VN) — SAL xác nhận lại trước khi chốt."
                )

        tm = TIME_HM_RE.search(src)
        if tm:
            hh, mm = int(tm.group(1)), int(tm.group(2) or 0)
            _add_field("planned_time", f"{hh:02d}:{mm:02d}", tm, 0.88)

        if svc == "TRANSPORT":
            ft = FROM_TO_RE.search(src)
            if ft:
                p_str = ft.group(1).strip()
                d_str = ft.group(2).strip()
                _add_field("pickup_address", p_str, ft, 0.86, span=[ft.start(1), ft.end(1)], source_text=p_str)
                _add_field("delivery_address", d_str, ft, 0.86, span=[ft.start(2), ft.end(2)], source_text=d_str)
            else:
                pm_addr = PICKUP_ONLY_RE.search(src)
                dm_addr = DELIVERY_ONLY_RE.search(src)
                if pm_addr:
                    p_str = pm_addr.group(1).strip()
                    _add_field("pickup_address", p_str, pm_addr, 0.85, span=[pm_addr.start(1), pm_addr.end(1)], source_text=p_str)
                if dm_addr:
                    d_str = dm_addr.group(1).strip()
                    _add_field("delivery_address", d_str, dm_addr, 0.85, span=[dm_addr.start(1), dm_addr.end(1)], source_text=d_str)

            wt_m = None
            for _m_wt in WEIGHT_TON_RE.finditer(src):
                _pfx = strip_vi_diacritics(src[max(0, _m_wt.start() - 24) : _m_wt.start()].lower())
                if _VEHICLE_TON_PREFIX_RE.search(_pfx) or "thue xe" in _pfx:
                    continue
                wt_m = _m_wt
                break
            wk_m = WEIGHT_KG_RE.search(src)
            if wt_m and not wk_m:
                kg = int(round(float(wt_m.group(1).replace(",", ".")) * 1000))
                _add_field("weight_kg", kg, wt_m, 0.95 if kg > 0 else 0.40, valid=(kg > 0), err=None if kg > 0 else f"Khối lượng '{wt_m.group(0)}' phải > 0 kg.")
            elif wk_m:
                kg_f = float(wk_m.group(1).replace(",", "."))
                kg = int(round(kg_f))
                _add_field("weight_kg", kg, wk_m, 0.95 if kg > 0 else 0.40, valid=(kg > 0), err=None if kg > 0 else f"Khối lượng '{wk_m.group(0)}' phải > 0 kg.")

        elif svc == "RENTAL":
            ascii_src = strip_vi_diacritics(src.lower())
            veh_map = [("xe van 1 tan", "VAN_1T"), ("van 1 tan", "VAN_1T"), ("xe 2 tan", "TRUCK_2T"), ("2 tan", "TRUCK_2T"), ("xe 5 tan", "TRUCK_5T"), ("5 tan", "TRUCK_5T")]
            for kw, code in veh_map:
                m_veh = re.search(rf"(?<!\d)\b{re.escape(kw)}\b", ascii_src)
                if m_veh:
                    _add_field("vehicle_type_code", code, m_veh, 0.92, source_text=src[m_veh.start():m_veh.end()])
                    break
            d_m = DAYS_RE.search(src)
            if d_m:
                d_val = int(d_m.group(1))
                _add_field(
                    "rental_days",
                    d_val,
                    d_m,
                    0.94 if d_val >= 1 else 0.40,
                    valid=(d_val >= 1),
                    err=None if d_val >= 1 else f"Số ngày thuê '{d_m.group(0)}' phải >= 1.",
                )

        elif svc == "WAREHOUSE":
            wm = WHS_QTY_RE.search(src)
            if wm:
                raw_qty = wm.group(1).replace(",", ".")
                u_ascii = strip_vi_diacritics(wm.group(2).lower())
                u_code = "PALLET" if "pallet" in u_ascii else ("THUNG" if "thung" in u_ascii else "KIEN")
                _add_field("warehouse_unit", u_code, wm, 0.96)
                is_pos_int = bool(re.fullmatch(r"[1-9]\d*", wm.group(1).strip()))
                qty_val = int(wm.group(1)) if is_pos_int else float(raw_qty)
                err_br10 = None if is_pos_int else f"Vi phạm BR-10: số lượng '{wm.group(1)}' phải là số nguyên dương (>= 1)."
                _add_field("warehouse_qty", qty_val if is_pos_int else None, wm, 0.95 if is_pos_int else 0.40, valid=is_pos_int, err=err_br10)

        return {
            "service_type": svc,
            "normalization": norm_out,
            "classification": cls_out,
            "extracted_fields": fields,
            "validation_conflicts": conflicts,
        }

    def generate_clarification_and_handoff(
        self,
        raw_text: str,
        *,
        existing_fields: dict[str, Any] | None = None,
        request_code: str | None = None,
    ) -> dict[str, Any]:
        """SRI-05: Ask ONLY for missing/conflicting required fields; never promise price/schedule."""
        ext = self.extract_fields(raw_text, service_hint=(existing_fields or {}).get("service_type"))
        svc = ext["service_type"]
        confirmed: dict[str, Any] = dict(existing_fields or {})
        for f in ext["extracted_fields"]:
            if f["valid"] and f.get("auto_save_allowed", True) and f["value"] is not None and not confirmed.get(f["field"]):
                confirmed[f["field"]] = f["value"]

        missing: list[dict[str, str]] = []
        questions: list[str] = []
        if svc == "INSUFFICIENT_INFO":
            missing.append({"field": "service_type", "label": "Loại dịch vụ (Vận tải / Thuê xe tự lái / Kho bãi)"})
            questions.append("Anh/chị đang cần dịch vụ **Vận tải hàng hóa**, **Thuê xe tự lái** hay **Lưu kho trung chuyển** ạ?")
            if not confirmed.get("contact_phone"):
                missing.append({"field": "contact_phone", "label": "Số điện thoại liên hệ (10 chữ số)"})
                questions.append("Anh/chị vui lòng cung cấp **Số điện thoại liên hệ (10 chữ số)** để SAL tư vấn chi tiết.")
        else:
            for key, label in REQUIRED_FIELDS_BY_SERVICE.get(svc, []):
                val = confirmed.get(key)
                if val is None or val == "":
                    missing.append({"field": key, "label": label})
                    questions.append(f"Anh/chị vui lòng cung cấp rõ thêm **{label}** để SmartLogi tiếp nhận đủ thông tin lập báo giá.")

        for c_err in ext["validation_conflicts"]:
            questions.append(f"Vui lòng xác nhận lại dữ liệu chưa khớp quy tắc hệ thống: {c_err}")

        handoff_summary = {
            "request_code": request_code or "NEW-DRAFT",
            "service_type": svc,
            "priority": ext["classification"]["priority"],
            "confirmed_data": confirmed,
            "missing_or_unclear": [m["label"] for m in missing] + ext["validation_conflicts"],
            "deadline_reference": confirmed.get("planned_date") or "Cần SAL xác nhận lịch hẹn",
            "sal_editable_draft": True,
            "auto_send_blocked": True,
        }
        return {
            "service_type": svc,
            "missing_fields": missing,
            "clarification_questions": questions,
            "handoff_summary": handoff_summary,
            "extraction": ext,
        }


_DEFAULT_SRI: SRIService | None = None


def get_sri_service() -> SRIService:
    global _DEFAULT_SRI
    if _DEFAULT_SRI is None:
        _DEFAULT_SRI = SRIService()
    return _DEFAULT_SRI


def reset_sri_service() -> None:
    global _DEFAULT_SRI
    _DEFAULT_SRI = None
