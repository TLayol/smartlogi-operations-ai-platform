"""IDP-01..04 Intelligent Document Processing: Safe Ingestion, OCR/Classifier, Cross-Check, Checklist & Summary."""
from __future__ import annotations

import io
import math
import re
from pathlib import Path
from typing import Any

import joblib
from PIL import Image
from pypdf import PdfReader

from app.config import MODELS_DIR
from app.gateway.guardrails import gate0_inspect_input
from app.nlp_ml.idp_ocr_extractor import (
    ensure_tesseract_binary,
    extract_pdf_with_ocr_fallback,
    extract_realistic_fields,
    fold_for_matching,
    inspect_image_quality_cv,
    ocr_image_bytes,
    score_doc_type_keywords,
)
from app.text_utils import strip_vi_diacritics

MAX_IDP_BYTES = 5 * 1024 * 1024  # 5 MB per NFR-07
ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}

WORKFLOW_DOC_RULES: dict[tuple[str, str], list[str]] = {
    ("TRANSPORT", "CONFIRMED"): ["QUOTE_ACCEPTED"],
    ("TRANSPORT", "IN_PROGRESS"): ["QUOTE_ACCEPTED", "TRANSPORT_DISPATCH"],
    ("TRANSPORT", "PICKED_UP"): ["QUOTE_ACCEPTED", "TRANSPORT_DISPATCH"],
    ("TRANSPORT", "IN_TRANSIT"): ["QUOTE_ACCEPTED", "TRANSPORT_DISPATCH"],
    ("TRANSPORT", "DELIVERED"): ["QUOTE_ACCEPTED", "POD_DELIVERY"],
    ("TRANSPORT", "COMPLETED"): ["QUOTE_ACCEPTED", "POD_DELIVERY"],
    ("RENTAL", "CONFIRMED"): ["QUOTE_ACCEPTED"],
    ("RENTAL", "IN_PROGRESS"): ["QUOTE_ACCEPTED", "RENTAL_HANDOVER"],
    ("RENTAL", "HANDED_OVER"): ["QUOTE_ACCEPTED", "RENTAL_HANDOVER"],
    ("RENTAL", "RETURNED"): ["RENTAL_HANDOVER", "RENTAL_RETURN"],
    ("RENTAL", "COMPLETED"): ["RENTAL_HANDOVER", "RENTAL_RETURN"],
    ("WAREHOUSE", "CONFIRMED"): ["QUOTE_ACCEPTED"],
    ("WAREHOUSE", "IN_PROGRESS"): ["WAREHOUSE_SLIP"],
    ("WAREHOUSE", "IN_STORAGE"): ["WAREHOUSE_SLIP"],
    ("WAREHOUSE", "COMPLETED"): ["WAREHOUSE_SLIP"],
}

_DOC_TYPE_ALIASES: dict[str, str] = {
    "DISPATCH_SHEET": "TRANSPORT_DISPATCH",
    "POD": "POD_DELIVERY",
    "HANDOVER": "RENTAL_HANDOVER",
    "RETURN": "RENTAL_RETURN",
}


def _parse_vnd_amount(raw_v: str) -> int | None:
    s = re.sub(r"\s+", "", str(raw_v or "").strip())
    if not s:
        return None
    # Trailing decimal cents (.00 or .5 or ,00) rather than thousands (.000 / ,000)
    m_dec = re.match(r"^([0-9.,]+)([.,])(\d{1,2})$", s)
    if m_dec:
        head_digits = re.sub(r"[^\d]", "", m_dec.group(1))
        frac = m_dec.group(3)
        if head_digits:
            return int(round(float(f"{head_digits}.{frac}")))
    digits = re.sub(r"[^\d]", "", s)
    return int(digits) if digits else None


def _to_float_num(v: Any) -> float | None:
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        f = float(v)
        return f if math.isfinite(f) else None
    if isinstance(v, str):
        parsed = _parse_vnd_amount(v)
        if parsed is not None:
            return float(parsed)
        try:
            f = float(v.strip())
            return f if math.isfinite(f) else None
        except ValueError:
            return None
    return None


def inspect_image_quality(img_bytes: bytes) -> dict[str, Any]:
    """Check resolution, sharpness (scale-normalized Laplacian variance), illumination, and skew."""
    try:
        with Image.open(io.BytesIO(img_bytes)) as opened:
            opened.load()
    except Exception as exc:
        raise ValueError(f"Tệp ảnh bị hỏng hoặc sai định dạng ({type(exc).__name__}).") from exc
    cv_info = inspect_image_quality_cv(img_bytes)
    return {
        "width": cv_info.get("width", 0),
        "height": cv_info.get("height", 0),
        "edge_variance": cv_info.get("edge_variance", 0.0),
        "mean_luminance": cv_info.get("mean_luma", 0.0),
        "skew_deg": cv_info.get("skew_deg", 0.0),
        "is_blurry_or_low_quality": bool(cv_info.get("is_blurry", True)),
    }


def extract_text_safely(filename: str, file_bytes: bytes) -> tuple[str, dict[str, Any]]:
    """Safe PDF/Image text extraction with PyMuPDF scanned-PDF OCR & OpenCV preprocessing fallback."""
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Định dạng file '{ext}' không được hỗ trợ (chỉ nhận PDF, JPG, PNG).")
    if len(file_bytes) == 0:
        raise ValueError("File rỗng (0 bytes).")
    if len(file_bytes) > MAX_IDP_BYTES:
        raise ValueError("Dung lượng file vượt quá giới hạn 5 MB (NFR-07).")

    if ext == ".pdf":
        if not file_bytes.lstrip().startswith(b"%PDF"):
            raise ValueError("Tệp PDF không hợp lệ (sai chữ ký header %PDF).")
        try:
            reader = PdfReader(io.BytesIO(file_bytes))
            if len(reader.pages) == 0:
                raise ValueError("Tệp PDF không có trang nào.")
            joined, pdf_meta = extract_pdf_with_ocr_fallback(file_bytes)
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Tệp PDF bị hỏng hoặc không giải mã được ({type(exc).__name__}).") from exc
        warn = None
        if pdf_meta.get("source_kind") == "SCANNED_PDF":
            if pdf_meta.get("is_blurry") or len(joined.strip()) < 25:
                warn = "PDF scan mờ/thiếu chữ -> yêu cầu nhân sự kiểm tra trực tiếp chứng từ gốc."
        return joined.strip(), {**pdf_meta, "quality_warning": warn}

    img_info = inspect_image_quality(file_bytes)
    has_tesseract = ensure_tesseract_binary() is not None
    extracted = ""
    ocr_meta: dict[str, Any] = {}
    if has_tesseract and not img_info["is_blurry_or_low_quality"]:
        extracted, ocr_meta = ocr_image_bytes(file_bytes)

    warn = None
    ocr_conf = float(ocr_meta.get("ocr_mean_conf", 0.0)) if ocr_meta else 0.0
    if not has_tesseract:
        warn = "Máy chủ chưa cài binary tesseract-ocr -> đánh dấu cần review ảnh trực tiếp cạnh form."
    elif img_info["is_blurry_or_low_quality"] or len(extracted.strip()) < 25 or ocr_conf < 0.55:
        warn = "Ảnh mờ/thiếu sáng hoặc độ tin cậy OCR thấp -> yêu cầu nhân sự kiểm tra trực tiếp trên ảnh gốc."

    return extracted.strip(), {
        "source_kind": "IMAGE_SCAN",
        "image_quality": img_info,
        "skew_deg": ocr_meta.get("skew_deg", img_info.get("skew_deg", 0.0)),
        "ocr_engine": ocr_meta.get("ocr_engine", "cv_quality_gate_only" if has_tesseract else "quality_guard_only"),
        "ocr_mean_conf": ocr_conf,
        "is_blurry": bool(img_info["is_blurry_or_low_quality"]),
        "quality_warning": warn,
    }


def _heuristic_doc_type(text: str) -> str:
    scores = score_doc_type_keywords(text or "")
    best_cls, best_val = max(scores.items(), key=lambda kv: kv[1])
    return best_cls if best_val >= 1.5 else "UNKNOWN"


class IDPService:
    """Intelligent Document Processing service implementing IDP-01..04."""

    def __init__(self, models_dir: Path | None = None) -> None:
        self.models_dir = Path(models_dir or MODELS_DIR)
        self.clf_model: Any = None
        self.load_model()

    def load_model(self) -> None:
        p = self.models_dir / "idp_doc_classifier.joblib"
        self.clf_model = joblib.load(p) if p.exists() else None

    def classify_and_extract(
        self,
        *,
        filename: str,
        file_bytes: bytes | None = None,
        ocr_text_override: str | None = None,
        conf_threshold: float = 0.72,
    ) -> dict[str, Any]:
        """IDP-01: Safe ingestion, CV/OCR fallback, doc classification, and layout-aware field extraction."""
        meta: dict[str, Any] = {"source_kind": "TEXT_PAYLOAD", "ocr_mean_conf": 1.0, "is_blurry": False, "quality_warning": None}
        if file_bytes is not None:
            raw_text, meta = extract_text_safely(filename, file_bytes)
            if not raw_text and ocr_text_override:
                raw_text = ocr_text_override
        else:
            raw_text = str(ocr_text_override or "").strip()

        clean = raw_text.strip()
        if clean:
            g0 = gate0_inspect_input(clean, max_length=15000)
            if not g0.allowed:
                raise ValueError(f"GATE0_BLOCKED: {g0.blocked_reason}")
            clean = g0.sanitized_text

        is_blurry = bool(meta.get("is_blurry") or (meta.get("image_quality") or {}).get("is_blurry_or_low_quality"))
        noisy = bool(meta.get("quality_warning"))

        if is_blurry or not clean:
            doc_type = "UNKNOWN"
            doc_conf = 0.0
            prob_map: dict[str, float] = {"UNKNOWN": 1.0}
        elif self.clf_model is not None and len(clean) >= 20:
            probs = self.clf_model.predict_proba([fold_for_matching(clean).lower()])[0]
            classes = list(self.clf_model.classes_)
            prob_map = {str(c): round(float(p), 4) for c, p in zip(classes, probs)}
            doc_type = max(prob_map, key=lambda k: prob_map[k])
            doc_conf = prob_map[doc_type]
            # Hybrid safeguard for concise manual text overrides or terse slips
            if doc_conf < 0.65:
                heur = _heuristic_doc_type(clean)
                if heur != "UNKNOWN":
                    doc_type = heur
                    doc_conf = max(doc_conf, 0.85)
        else:
            doc_type = _heuristic_doc_type(clean)
            doc_conf = 0.90 if doc_type != "UNKNOWN" else 0.35
            prob_map = {doc_type: doc_conf}

        fields = extract_realistic_fields(
            raw_text=clean,
            doc_type=doc_type,
            source_meta=meta,
            conf_threshold=conf_threshold,
        )

        low_conf_fields = [k for k, v in fields.items() if v.get("needs_review")]
        return {
            "filename": filename,
            "doc_type": doc_type,
            "doc_type_confidence": round(float(doc_conf), 4),
            "doc_type_probabilities": prob_map,
            "source_text_excerpt": clean[:800],
            "source_meta": meta,
            "fields": fields,
            "low_confidence_fields": low_conf_fields,
            "requires_human_review": bool(noisy or len(low_conf_fields) > 0),
            "auto_post_blocked": True,
        }

    def check_completeness_and_consistency(
        self,
        *,
        extracted_doc: dict[str, Any],
        order_snapshot: dict[str, Any],
        qty_tolerance: int = 0,
        amount_tolerance_pct: float = 0.01,
    ) -> dict[str, Any]:
        """IDP-02: Validate mandatory fields & cross-check against order snapshot with explicit tolerances."""
        fields = extracted_doc.get("fields", {})
        doc_type = str(extracted_doc.get("doc_type") or "").upper()
        blocking: list[dict[str, Any]] = []
        warnings: list[dict[str, Any]] = []
        optional: list[dict[str, Any]] = []

        if doc_type == "PAYMENT_RECEIPT":
            req_fields = ("order_code", "date", "amount_vnd")
        else:
            req_fields = ("order_code", "date", "quantity")

        for req_k in req_fields:
            f_val = fields.get(req_k, {}).get("raw_candidate") or fields.get(req_k, {}).get("value")
            if f_val is None or f_val == "":
                blocking.append({"code": "MISSING_REQUIRED_FIELD", "field": req_k, "rule": "Template ACTIVE bắt buộc", "doc_value": None, "order_value": order_snapshot.get(req_k)})

        doc_ord = fields.get("order_code", {}).get("raw_candidate") or fields.get("order_code", {}).get("value")
        exp_ord = order_snapshot.get("order_code")
        if doc_ord and exp_ord and str(doc_ord).upper() != str(exp_ord).upper():
            blocking.append({"code": "ORDER_CODE_MISMATCH", "field": "order_code", "rule": "Khớp mã đơn gốc", "doc_value": doc_ord, "order_value": exp_ord})

        doc_qty = _to_float_num(fields.get("quantity", {}).get("raw_candidate") if fields.get("quantity", {}).get("raw_candidate") is not None else fields.get("quantity", {}).get("value"))
        exp_qty = _to_float_num(order_snapshot.get("quantity"))
        if doc_qty is None and exp_qty is not None and "quantity" not in req_fields:
            blocking.append({"code": "MISSING_REQUIRED_FIELD", "field": "quantity", "rule": "Đối chiếu số lượng bắt buộc với đơn gốc", "doc_value": None, "order_value": exp_qty})
        elif doc_qty is not None and exp_qty is not None:
            if abs(doc_qty - exp_qty) > qty_tolerance:
                blocking.append({"code": "QTY_OUT_OF_TOLERANCE", "field": "quantity", "rule": f"Chênh lệch vượt tolerance (±{qty_tolerance})", "doc_value": doc_qty, "order_value": exp_qty})

        doc_amt = _to_float_num(fields.get("amount_vnd", {}).get("raw_candidate") if fields.get("amount_vnd", {}).get("raw_candidate") is not None else fields.get("amount_vnd", {}).get("value"))
        exp_amt = _to_float_num(order_snapshot.get("amount_vnd"))
        if doc_amt is not None and exp_amt is not None and exp_amt > 0:
            diff_pct = abs(doc_amt - exp_amt) / exp_amt
            if diff_pct > amount_tolerance_pct:
                blocking.append({"code": "AMOUNT_OUT_OF_TOLERANCE", "field": "amount_vnd", "rule": f"Sai lệch tiền > {amount_tolerance_pct:.1%}", "doc_value": doc_amt, "order_value": exp_amt})

        doc_plate = fields.get("plate", {}).get("raw_candidate") or fields.get("plate", {}).get("value")
        exp_plate = order_snapshot.get("plate")
        if doc_plate and exp_plate and re.sub(r"[\s.\-]", "", str(doc_plate).upper()) != re.sub(r"[\s.\-]", "", str(exp_plate).upper()):
            warnings.append({"code": "PLATE_DIFF_WARNING", "field": "plate", "rule": "Đối chiếu biển số xe", "doc_value": doc_plate, "order_value": exp_plate})

        if not (fields.get("ref_code", {}).get("raw_candidate") or fields.get("ref_code", {}).get("value")):
            optional.append({"code": "OPTIONAL_REF_MISSING", "field": "ref_code", "rule": "Thông tin tham chiếu bổ sung", "doc_value": None, "order_value": None})

        return {
            "ready_to_confirm": len(blocking) == 0,
            "blocking_errors": blocking,
            "warnings": warnings,
            "optional_info": optional,
        }

    def verify_workflow_checklist(
        self,
        *,
        service_type: str,
        status: str,
        order_code: str,
        attached_docs: list[str | dict[str, Any]],
    ) -> dict[str, Any]:
        """IDP-03: Check required documents per Stage-1 service & status; flag duplicates/wrong-order files."""
        svc = service_type.strip().upper()
        st = status.strip().upper()
        if st == "CANCELLED":
            required: list[str] = []
        else:
            required = WORKFLOW_DOC_RULES.get((svc, st), ["QUOTE_ACCEPTED"])

        matched_by_type: dict[str, list[dict[str, Any]]] = {}
        wrong_order_docs: list[dict[str, Any]] = []
        duplicate_docs: list[dict[str, Any]] = []

        for item in attached_docs or []:
            if isinstance(item, str):
                raw_type = item.strip().upper()
                d = {"doc_type": _DOC_TYPE_ALIASES.get(raw_type, raw_type), "order_code": order_code}
            elif isinstance(item, dict):
                raw_type = str(item.get("doc_type") or "UNKNOWN").strip().upper()
                d = {**item, "doc_type": _DOC_TYPE_ALIASES.get(raw_type, raw_type)}
            else:
                continue
            d_ord = str(d.get("order_code") or "").upper()
            d_type = str(d.get("doc_type") or "UNKNOWN").upper()
            if d_ord and d_ord != order_code.upper():
                wrong_order_docs.append({**d, "issue": f"Thuộc hồ sơ khác ({d_ord} != {order_code}) — KHÔNG tự ghép"})
                continue
            bucket = matched_by_type.setdefault(d_type, [])
            if bucket:
                duplicate_docs.append({**d, "issue": f"Bản trùng/bản cũ của loại {d_type}"})
            bucket.append(d)

        missing_docs = [req for req in required if req not in matched_by_type]
        return {
            "order_code": order_code,
            "service_type": svc,
            "status": st,
            "required_docs": required,
            "missing_docs": missing_docs,
            "missing_items": missing_docs,
            "wrong_order_docs": wrong_order_docs,
            "duplicate_docs": duplicate_docs,
            "sufficient_for_review": len(missing_docs) == 0 and len(wrong_order_docs) == 0,
            "auto_complete_blocked": True,
        }

    def summarize_document_or_incident(self, *, source_text: str, doc_code: str = "INCIDENT-NOTE") -> dict[str, Any]:
        """IDP-04: Traceable event summary linked to source spans, never concluding legal fault or compensation."""
        text = str(source_text or "").strip()
        orders = list(dict.fromkeys(re.findall(r"\bORD-\d{4}-\d{1,6}\b", text, re.IGNORECASE)))
        plates = list(dict.fromkeys(re.findall(r"\b\d{2}[A-Z]{1,2}[-\s.]?\d{3}(?:[.\-]?\d{2})?\b", text, re.IGNORECASE)))
        amounts = []
        for m in re.finditer(r"(\d[\d.,]*)\s*(?:VNĐ|VND|vnđ|vnd|đồng|dong|triệu|trieu|tr\b|đ\b)", text, re.IGNORECASE):
            amounts.append({"raw": m.group(0), "span": [m.start(), m.end()]})

        actions: list[str] = []
        low = strip_vi_diacritics(text.lower())
        if "tre" in low or "cham" in low:
            actions.append("Kiểm tra lịch kế tiếp theo BR-09 và xác nhận với điểm giao.")
        if "chi phi" in low or "phu phi" in low:
            actions.append("Chuyển đề nghị phụ phí SAL-08 (PENDING) để MGR xem xét nếu có đủ chứng từ.")
        if not actions:
            actions.append("Đối chiếu chứng từ gốc trên hồ sơ và lưu ghi chú nội bộ.")

        summary_text = (
            f"Tóm tắt hồ sơ {doc_code}: Liên quan đơn {', '.join(orders) if orders else 'chưa ghi mã đơn'}; "
            f"biển số {', '.join(plates) if plates else 'không nêu'}; "
            f"số liệu tiền ghi nhận {len(amounts)} mục khớp nguyên văn nguồn. "
            "Lưu ý: đây là tóm tắt sự kiện để nhân sự rà soát, không kết luận trách nhiệm pháp lý hay duyệt bồi thường."
        )
        return {
            "summary_text": summary_text,
            "parties_and_refs": {"orders": orders, "plates": plates},
            "grounded_numbers": amounts,
            "suggested_actions": actions,
            "legal_liability_ruled_out": True,
            "editable_internal_note": True,
        }


_DEFAULT_IDP: IDPService | None = None


def get_idp_service() -> IDPService:
    global _DEFAULT_IDP
    if _DEFAULT_IDP is None:
        _DEFAULT_IDP = IDPService()
    return _DEFAULT_IDP


def reset_idp_service() -> None:
    global _DEFAULT_IDP
    _DEFAULT_IDP = None
