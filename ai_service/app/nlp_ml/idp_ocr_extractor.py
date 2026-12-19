"""Computer-vision preprocessing, PyMuPDF scanned-PDF OCR fallback, and layout/table-aware
Vietnamese logistics field extraction for SmartLogi IDP.
"""
from __future__ import annotations

import io
import re
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any

import cv2
import numpy as np
import pypdf
import pymupdf
import pytesseract
from PIL import Image, ImageOps


_OCR_LANG_CACHE: str | None = None
_TESS_BIN_CONFIGURED = False


def ensure_tesseract_binary() -> str | None:
    """Locate Tesseract binary across PATH and default Windows installation directories."""
    global _TESS_BIN_CONFIGURED
    found = shutil.which("tesseract")
    if not found:
        for cand in (
            Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
            Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        ):
            if cand.is_file():
                found = str(cand)
                break
    if found and not _TESS_BIN_CONFIGURED:
        pytesseract.pytesseract.tesseract_cmd = found
        _TESS_BIN_CONFIGURED = True
    return found

_VI_FOLD_MAP = str.maketrans(
    {
        "đ": "d",
        "Đ": "D",
        "₫": "d",
    }
)

_UNIT_CANON = {
    "thung": "THÙNG",
    "kien": "KIỆN",
    "pallet": "PALLET",
    "palet": "PALLET",
    "ngay": "NGÀY",
    "chuyen": "CHUYẾN",
    "lo": "LÔ",
    "tan": "TẤN",
    "bao": "BAO",
    "hop": "HỘP",
    "cuon": "CUỘN",
    "kg": "KG",
}

_PRIMARY_UNITS_RE = r"(?:thung|kien|pallet|palet|ngay|chuyen|lo|tan|bao|hop|cuon)"


def fold_for_matching(text: str) -> str:
    """Normalize Unicode, fold đ/Đ and strip Vietnamese diacritics + collapse whitespace for resilient OCR matching."""
    if not text:
        return ""
    s = unicodedata.normalize("NFD", text.translate(_VI_FOLD_MAP))
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"[ \t]+", " ", s).strip()


def resolve_tesseract_lang() -> str:
    """Pick 'vie+eng' when Vietnamese traineddata is installed, else gracefully fall back to 'eng'."""
    global _OCR_LANG_CACHE
    ensure_tesseract_binary()
    if _OCR_LANG_CACHE is not None:
        return _OCR_LANG_CACHE
    try:
        langs = set(pytesseract.get_languages(config=""))
        _OCR_LANG_CACHE = "vie+eng" if "vie" in langs else "eng"
    except Exception:
        _OCR_LANG_CACHE = "eng"
    return _OCR_LANG_CACHE


def _open_exif_rgb(img_bytes: bytes) -> Image.Image:
    return ImageOps.exif_transpose(Image.open(io.BytesIO(img_bytes))).convert("RGB")


def estimate_skew_angle(gray: np.ndarray) -> float:
    """Estimate document tilt angle (-8..+8 deg) by maximizing horizontal foreground projection variance."""
    h, w = gray.shape[:2]
    if w < 120 or h < 120:
        return 0.0
    scale = min(1.0, 620.0 / float(w))
    small = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    _, th = cv2.threshold(small, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    sh, sw = th.shape
    center = (sw / 2.0, sh / 2.0)

    def _score(deg: float) -> float:
        mat = cv2.getRotationMatrix2D(center, deg, 1.0)
        rot = cv2.warpAffine(th, mat, (sw, sh), flags=cv2.INTER_NEAREST)
        return float(np.var(np.sum(rot > 0, axis=1)))

    best_deg, best_sc = 0.0, _score(0.0)
    for deg in np.arange(-8.0, 8.2, 0.5):
        sc = _score(float(deg))
        if sc > best_sc:
            best_sc, best_deg = sc, float(deg)
    for deg in np.arange(best_deg - 0.5, best_deg + 0.55, 0.1):
        sc = _score(float(deg))
        if sc > best_sc:
            best_sc, best_deg = sc, float(deg)
    return round(best_deg, 2)


def inspect_image_quality_cv(img_bytes: bytes) -> dict[str, Any]:
    """Assess sharpness (scale-normalized Laplacian variance), contrast, exposure, and skew angle."""
    try:
        pil = _open_exif_rgb(img_bytes)
        rgb = np.array(pil)
        h, w = rgb.shape[:2]
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        scale_q = 1000.0 / max(1, w)
        g_norm = cv2.resize(gray, None, fx=scale_q, fy=scale_q, interpolation=cv2.INTER_AREA)
        lap_var = float(cv2.Laplacian(g_norm, cv2.CV_64F).var())
        mean_luma = float(np.mean(gray))
        std_luma = float(np.std(gray))
        skew_deg = estimate_skew_angle(gray)
        # Normal documents render lap_var 600..1200; Gaussian/motion blur falls below 65
        is_blurry = bool(lap_var < 65.0 or std_luma < 14.0 or mean_luma < 45.0 or min(w, h) < 220)
        return {
            "width": int(w),
            "height": int(h),
            "edge_variance": round(lap_var, 2),
            "mean_luma": round(mean_luma, 1),
            "std_luma": round(std_luma, 1),
            "skew_deg": skew_deg,
            "is_blurry": is_blurry,
        }
    except Exception as exc:
        return {"width": 0, "height": 0, "edge_variance": 0.0, "skew_deg": 0.0, "is_blurry": True, "error": str(exc)}


def _deskew_and_normalize(rgb: np.ndarray, skew_deg: float) -> tuple[Image.Image, Image.Image]:
    """Upscale narrow images, deskew, flatten uneven illumination, and return (norm_gray, adaptive_bin)."""
    h, w = rgb.shape[:2]
    if w < 1200:
        scale = 1480.0 / max(1, w)
        rgb = cv2.resize(rgb, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        h, w = rgb.shape[:2]

    if abs(skew_deg) >= 0.25:
        mat = cv2.getRotationMatrix2D((w / 2.0, h / 2.0), float(skew_deg), 1.0)
        rgb = cv2.warpAffine(rgb, mat, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)

    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    bg = cv2.GaussianBlur(gray, (51, 51), 0)
    norm_gray = cv2.divide(gray, np.maximum(bg, 1), scale=255)

    smooth = cv2.bilateralFilter(norm_gray, 5, 45, 45)
    adaptive_bin = cv2.adaptiveThreshold(
        smooth, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 35, 11
    )
    return Image.fromarray(norm_gray), Image.fromarray(adaptive_bin)


def _run_tesseract_with_conf(pil_img: Image.Image, lang: str, psm: int = 6) -> tuple[str, float]:
    cfg = f"--oem 3 --psm {psm}"
    data = pytesseract.image_to_data(pil_img, lang=lang, config=cfg, output_type=pytesseract.Output.DICT)
    confs = [float(c) for c in data.get("conf", []) if str(c) != "-1" and float(c) >= 0]
    mean_conf = (sum(confs) / len(confs) / 100.0) if confs else 0.0

    # Rebuild readable lines preserving visual order
    lines_map: dict[tuple[int, int, int], list[str]] = {}
    n_tok = len(data.get("text", []))
    for i in range(n_tok):
        tok = (data["text"][i] or "").strip()
        if not tok:
            continue
        key = (int(data["block_num"][i]), int(data["par_num"][i]), int(data["line_num"][i]))
        lines_map.setdefault(key, []).append(tok)
    rebuilt = "\n".join(" ".join(words) for words in lines_map.values())
    if len(rebuilt.strip()) < 25:
        rebuilt = pytesseract.image_to_string(pil_img, lang=lang, config=cfg)
    return rebuilt, round(mean_conf, 4)


def ocr_image_bytes(img_bytes: bytes) -> tuple[str, dict[str, Any]]:
    """Run quality check, CV deskew/illumination cleanup, and confidence-scored Tesseract OCR."""
    qual = inspect_image_quality_cv(img_bytes)
    meta: dict[str, Any] = {"source_kind": "IMAGE_SCAN", **qual}

    if qual.get("is_blurry"):
        meta["ocr_engine"] = "cv_quality_gate_rejected"
        meta["ocr_mean_conf"] = 0.0
        return "", meta

    try:
        rgb = np.array(_open_exif_rgb(img_bytes))
        norm_img, bin_img = _deskew_and_normalize(rgb, float(qual.get("skew_deg", 0.0)))
        lang = resolve_tesseract_lang()
        text_norm, conf_norm = _run_tesseract_with_conf(norm_img, lang=lang, psm=6)
        best_text, best_conf, pass_used = text_norm, conf_norm, "norm_psm6"

        if conf_norm < 0.62 or len(text_norm.strip()) < 80:
            text_bin, conf_bin = _run_tesseract_with_conf(bin_img, lang=lang, psm=6)
            if conf_bin > best_conf or (len(text_bin.strip()) > len(best_text.strip()) * 1.25 and conf_bin >= 0.45):
                best_text, best_conf, pass_used = text_bin, conf_bin, "adaptive_bin_psm6"

        meta["ocr_engine"] = f"tesseract_{lang}:{pass_used}"
        meta["ocr_mean_conf"] = best_conf
        return best_text, meta
    except Exception as exc:
        meta["ocr_engine"] = "tesseract_error"
        meta["ocr_mean_conf"] = 0.0
        meta["ocr_error"] = str(exc)
        return "", meta


def extract_pdf_with_ocr_fallback(file_bytes: bytes, *, max_ocr_pages: int = 5) -> tuple[str, dict[str, Any]]:
    """Extract embedded text via pypdf; fall back to PyMuPDF + CV/Tesseract OCR on image-only scanned PDFs."""
    reader = pypdf.PdfReader(io.BytesIO(file_bytes))
    n_pages = len(reader.pages)
    pages_txt = [(pg.extract_text() or "") for pg in reader.pages]
    joined = "\n".join(pages_txt)
    non_ws = len(re.sub(r"\s+", "", joined))

    if non_ws >= 40:
        return joined, {
            "extractor": "pypdf",
            "source_kind": "DIGITAL_PDF",
            "pages": n_pages,
            "ocr_pages": 0,
            "ocr_mean_conf": 1.0,
            "is_blurry": False,
        }

    # Image-only / scanned PDF -> rasterize via PyMuPDF and pass through CV + Tesseract OCR
    doc = pymupdf.open(stream=file_bytes, filetype="pdf")
    ocr_texts: list[str] = []
    confs: list[float] = []
    skews: list[float] = []
    any_blurry = False
    pages_to_scan = min(len(doc), max_ocr_pages)
    try:
        mat = pymupdf.Matrix(200.0 / 72.0, 200.0 / 72.0)
        for p_idx in range(pages_to_scan):
            pix = doc[p_idx].get_pixmap(matrix=mat, alpha=False)
            pg_txt, pg_meta = ocr_image_bytes(pix.tobytes("png"))
            if pg_txt.strip():
                ocr_texts.append(pg_txt)
            confs.append(float(pg_meta.get("ocr_mean_conf", 0.0)))
            skews.append(float(pg_meta.get("skew_deg", 0.0)))
            if pg_meta.get("is_blurry"):
                any_blurry = True
    finally:
        doc.close()

    mean_c = round(sum(confs) / len(confs), 4) if confs else 0.0
    avg_skew = round(sum(skews) / len(skews), 2) if skews else 0.0
    return "\n".join(ocr_texts), {
        "extractor": "pymupdf+tesseract",
        "source_kind": "SCANNED_PDF",
        "pages": n_pages,
        "ocr_pages": pages_to_scan,
        "ocr_mean_conf": mean_c,
        "skew_deg": avg_skew,
        "is_blurry": any_blurry and not ocr_texts,
    }


def normalize_date_value(raw: str) -> str | None:
    """Normalize DD/MM/YYYY, DD-MM-YYYY, prose 'Ngày DD tháng MM năm YYYY', and ISO YYYY-MM-DD."""
    s = fold_for_matching(raw).strip()
    m_prose = re.search(r"ngay\s+(\d{1,2})\s+thang\s+(\d{1,2})\s+n[a-z]{1,4}\s+(20\d{2})", s, re.I)
    if m_prose:
        dd, mm, yyyy = int(m_prose.group(1)), int(m_prose.group(2)), int(m_prose.group(3))
        try:
            datetime(yyyy, mm, dd)
            return f"{dd:02d}/{mm:02d}/{yyyy}"
        except ValueError:
            return None
    m_iso = re.match(r"^(20\d{2})[-/](\d{1,2})[-/](\d{1,2})$", s)
    if m_iso:
        yyyy, mm, dd = int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3))
        try:
            datetime(yyyy, mm, dd)
            return f"{yyyy}-{mm:02d}-{dd:02d}"
        except ValueError:
            return None
    m_dmy = re.match(r"^(\d{1,2})[-/](\d{1,2})[-/](20\d{2})$", s)
    if m_dmy:
        dd, mm, yyyy = int(m_dmy.group(1)), int(m_dmy.group(2)), int(m_dmy.group(3))
        try:
            datetime(yyyy, mm, dd)
            return f"{dd:02d}/{mm:02d}/{yyyy}"
        except ValueError:
            return None
    return None


def parse_vnd_integer(raw: str) -> int | None:
    """Parse Vietnamese formatted money tokens (1.500.000, 1,500,000, 1.500.000,00) to int VND."""
    if not raw:
        return None
    s = raw.strip().lower()
    s = re.sub(r"(?:vnd|vnđ|dong|đ|\bd\b)$", "", s).strip()
    # Handle trailing decimal ,00 or .00
    s = re.sub(r"[.,]00$", "", s)
    if re.fullmatch(r"\d{1,3}(?:[.,\s]\d{3})+", s):
        digits = re.sub(r"\D", "", s)
        return int(digits) if digits and len(digits) <= 12 else None
    if re.fullmatch(r"\d{4,12}", s):
        return int(s)
    return None


def score_doc_type_keywords(text: str) -> dict[str, float]:
    """Compute heuristic scores across 4 logistics document classes (supports OCR accent noise)."""
    f = fold_for_matching(text).lower()
    scores = {"POD_DELIVERY": 0.0, "RENTAL_HANDOVER": 0.0, "WAREHOUSE_SLIP": 0.0, "PAYMENT_RECEIPT": 0.0}

    if any(k in f for k in ("bien ban giao nhan", "hoan tat van chuyen", "pod_delivery", "pod_return", "sl-pod")):
        scores["POD_DELIVERY"] += 3.5
    if any(k in f for k in ("da giao hang", "nguoi giao hang", "thuc giao", "bien ban pod", "pod-")):
        scores["POD_DELIVERY"] += 1.6

    if any(k in f for k in ("ban giao xe", "thue xe", "tu lai", "rental_handover", "rental_return", "sl-fleet")):
        scores["RENTAL_HANDOVER"] += 3.5
    if any(k in f for k in ("cong-to-met", "odo", "nhien lieu", "dang kiem", "bgx-", "bao hiem than vo")):
        scores["RENTAL_HANDOVER"] += 1.8

    if any(k in f for k in ("nhap kho", "xuat kho", "phieu kho", "warehouse_slip", "02-vt", "da kiem kho")):
        scores["WAREHOUSE_SLIP"] += 3.5
    if any(k in f for k in ("thu kho", "pnk-", "pxk-", "luu tru", "o ke", "ton kho", "xep pallet")):
        scores["WAREHOUSE_SLIP"] += 1.8

    if any(k in f for k in ("phieu thu", "bien lai", "giay bao co", "xac nhan thanh toan", "payment_receipt", "01-tt", "gbc-")):
        scores["PAYMENT_RECEIPT"] += 3.5
    if any(k in f for k in ("da thu du tien", "thu quy", "ke toan thanh toan", "don vi nop tien", "pt-")):
        scores["PAYMENT_RECEIPT"] += 1.8

    return scores


def _make_field(
    val: Any,
    conf: float,
    span: tuple[int, int] | None,
    line_txt: str,
    conf_threshold: float,
    *,
    required_for_doc: bool = True,
) -> dict[str, Any]:
    kept = val if (val is not None and conf >= conf_threshold) else None
    needs_rev = bool(conf < conf_threshold or val is None) if required_for_doc else bool(val is not None and conf < conf_threshold)
    return {
        "value": kept,
        "raw_candidate": val,
        "confidence": round(conf, 4),
        "source_span": list(span) if span else None,
        "source_line": line_txt,
        "needs_review": needs_rev,
    }


def _find_first_non_empty(lines: list[str], folded_lines: list[str], label_pats: tuple[str, ...]) -> tuple[str | None, str]:
    """Look for 'Label: value' on the same line, or fallback to next line if pypdf splits box cells."""
    for idx, fl in enumerate(folded_lines):
        for pat in label_pats:
            m = re.search(pat + r"\s*[:\-]\s*(.+)$", fl, re.I)
            if m:
                cand = m.group(1).strip(" :-")
                if cand:
                    orig = lines[idx]
                    if ":" in orig:
                        after = orig.split(":", 1)[1].strip(" :-")
                        if after:
                            return after, orig
                    return cand, orig
            # pypdf multi-line cell: line ends with 'Label:' and value is on idx+1
            if re.search(pat + r"\s*:\s*$", fl, re.I) and idx + 1 < len(lines):
                nxt = lines[idx + 1].strip()
                if nxt and not nxt.endswith(":"):
                    return nxt, f"{lines[idx].strip()} {nxt}"
    return None, ""


def extract_realistic_fields(
    *,
    raw_text: str,
    doc_type: str,
    source_meta: dict[str, Any],
    conf_threshold: float = 0.72,
) -> dict[str, dict[str, Any]]:
    """Extract logistics document fields from multi-line layout & tables without raw KEY: VALUE assumptions."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    folded_lines = [fold_for_matching(ln) for ln in lines]
    folded_full = fold_for_matching(raw_text)

    # Quality scaling factor: clean digital PDF/override=1.0; OCR scales modestly by word confidence
    is_ocr = bool(source_meta.get("source_kind") in {"SCANNED_PDF", "IMAGE_SCAN"})
    ocr_conf = float(source_meta.get("ocr_mean_conf", 1.0)) if is_ocr else 1.0
    is_blurry = bool(source_meta.get("is_blurry"))

    def _adj_conf(base: float) -> float:
        if is_blurry or not raw_text.strip():
            return 0.0
        if not is_ocr:
            return min(0.99, base)
        factor = min(1.0, max(0.35, 0.42 + 0.62 * ocr_conf))
        return round(min(0.98, base * factor), 4)

    # 1. ORDER_CODE (supports OCR O/0 confusion in ORD prefix)
    ord_val, ord_span, ord_line, ord_conf = None, None, "", 0.0
    for ln, fl in zip(lines, folded_lines):
        m = re.search(r"\b([O0]RD[-_\s]?(20\d{2})[-_\s]?(\d{4}))\b", fl, re.I)
        if m:
            ord_val = f"ORD-{m.group(2)}-{m.group(3)}"
            base_c = 0.97 if re.search(r"(don|order|hop\s*dong|tham\s*chieu)", fl, re.I) else 0.90
            ord_conf = _adj_conf(base_c)
            ord_line = ln
            pos = raw_text.find(ln)
            if pos >= 0:
                ord_span = (pos, pos + len(ln))
            break

    # 2. DATE (header/body date priority over stamp dates)
    date_val, date_span, date_line, date_conf = None, None, "", 0.0
    best_date_score = -1
    for ln, fl in zip(lines, folded_lines):
        if re.search(r"(mst|hotline|techcombank|190388)", fl, re.I) and "ngay" not in fl.lower():
            continue
        cands = list(
            re.finditer(
                r"(ngay\s+\d{1,2}\s+thang\s+\d{1,2}\s+n[a-z]{1,4}\s+20\d{2}|\b20\d{2}[-/]\d{1,2}[-/]\d{1,2}\b|\b\d{1,2}[-/]\d{1,2}[-/]20\d{2}\b)",
                fl,
                re.I,
            )
        )
        for m in cands:
            norm_d = normalize_date_value(m.group(1))
            if not norm_d:
                continue
            sc = 10
            if re.search(r"(ngay\s+lap|ngay\s+giao|thoi\s*diem|ngay\s+hach\s+toan|date)", fl, re.I):
                sc += 50
            elif "ngay" in fl.lower():
                sc += 25
            elif len(fl.strip()) <= 12:
                # Bare date under rubber stamp
                sc += 2
            if sc > best_date_score:
                best_date_score = sc
                date_val = norm_d
                date_line = ln
                date_conf = _adj_conf(0.96 if sc >= 35 else 0.88)
                pos = raw_text.find(ln)
                if pos >= 0:
                    date_span = (pos, pos + len(ln))

    # 3. VEHICLE PLATE (e.g. 29C-102.45, handles OCR space/comma glitches)
    plate_val, plate_span, plate_line, plate_conf = None, None, "", 0.0
    best_p_sc = -1
    for ln, fl in zip(lines, folded_lines):
        for m in re.finditer(r"\b(\d{2}[A-Z]{1,2})[-\s]?(\d{3})[.,]?(\d{2})\b", fl):
            cand_p = f"{m.group(1)}-{m.group(2)}.{m.group(3)}"
            sc = 40 if re.search(r"(bks|bien\s*(?:so|kiem\s*soat)|vehicle_plate|phuong\s*tien)", fl, re.I) else 20
            if sc > best_p_sc:
                best_p_sc = sc
                plate_val = cand_p
                plate_line = ln
                plate_conf = _adj_conf(0.95 if sc >= 40 else 0.88)
                pos = raw_text.find(ln)
                if pos >= 0:
                    plate_span = (pos, pos + len(ln))

    # 4. QUANTITY & UNIT (Collect Summary & Table-Row candidates, guard prose dates, cross-check!)
    qty_val, unit_val, qty_span, qty_line, qty_conf = None, None, None, "", 0.0
    explicit_missing_qty = any(
        re.search(r"(chua\s+kiem\s+dem|thieu\s+so\s+luong|quantity\s*:\s*$)", fl, re.I) for fl in folded_lines
    )

    sum_cand: tuple[int, str | None, str] | None = None
    row_cand: tuple[int, str | None, str, bool] | None = None

    if not explicit_missing_qty:
        # 4a. Collect Summary / explicit KEY: VALUE candidate
        for idx, (ln, fl) in enumerate(zip(lines, folded_lines)):
            m_sum = re.search(
                rf"(?:tong|teng)\s+(?:so|se)?\s*(?:luong|lueng|sl)[^0-9\n]{{0,40}}?\b(\d{{1,5}})\s*({_PRIMARY_UNITS_RE})\b",
                fl,
                re.I,
            )
            m_kv = re.search(r"\b(?:quantity|so\s*luong)\s*:\s*(\d{1,5})\s*([A-Za-z]+)?\b", fl, re.I)
            m_use = m_sum or m_kv
            if m_use:
                q_c = int(m_use.group(1))
                u_raw = (m_use.group(2) or "").lower()
                sum_cand = (q_c, _UNIT_CANON.get(u_raw, u_raw.upper() if u_raw else None), ln)
                break
            if re.search(r"(?:tong|teng)\s+(?:so|se)?\s*(?:luong|lueng|sl).*:\s*$", fl, re.I) and idx + 1 < len(folded_lines):
                m_nxt = re.match(rf"^(\d{{1,5}})\s*({_PRIMARY_UNITS_RE})\b", folded_lines[idx + 1], re.I)
                if m_nxt:
                    sum_cand = (int(m_nxt.group(1)), _UNIT_CANON.get(m_nxt.group(2).lower()), f"{lines[idx]} {lines[idx + 1]}")
                    break

        # 4b. Collect Bordered Table Row candidate (STRICTLY skip header/prose-date lines!)
        for idx, (ln, fl) in enumerate(zip(lines, folded_lines)):
            if re.search(r"(ngay\s+\d{1,2}\s+thang|thoi\s*diem|ngay\s+lap|ngay\s+giao|ngay\s+hach\s+toan|n[a-z]{1,4}\s+20\d{2})", fl, re.I):
                continue
            m_row = re.search(rf"\b({_PRIMARY_UNITS_RE})\b\s+(\d{{1,4}})(?:\s+(\d{{1,4}}))?\b", fl, re.I)
            if m_row and "___" not in fl:
                q1 = int(m_row.group(2))
                q2 = int(m_row.group(3)) if m_row.group(3) else None
                if 1 <= q1 <= 500:
                    corroborated = bool(q2 is not None and q1 == q2)
                    row_cand = (q1, _UNIT_CANON.get(m_row.group(1).lower()), ln, corroborated)
                    break
            m_uonly = re.fullmatch(rf"({_PRIMARY_UNITS_RE})", fl.strip(), re.I)
            if m_uonly and idx + 1 < len(folded_lines):
                nxt_f = folded_lines[idx + 1].strip()
                if re.fullmatch(r"\d{1,4}", nxt_f):
                    q1 = int(nxt_f)
                    if 1 <= q1 <= 500:
                        q2_match = idx + 2 < len(folded_lines) and folded_lines[idx + 2].strip() == nxt_f
                        row_cand = (q1, _UNIT_CANON.get(m_uonly.group(1).lower()), f"{lines[idx]} {lines[idx + 1]}", bool(q2_match))
                        break

        # 4c. Cross-validate Table Row vs Summary Line (guards OCR '1'->'4' prefix glitches like 12->42 or 13->413)
        if row_cand and sum_cand:
            rq, ru, rln, r_corr = row_cand
            sq, su, sln = sum_cand
            if rq == sq:
                qty_val, unit_val, qty_line, qty_conf = rq, (ru or su), sln, _adj_conf(0.98)
            elif r_corr or (str(sq) == "4" + str(rq)) or (str(rq).startswith("1") and str(sq) == "4" + str(rq)[1:]):
                qty_val, unit_val, qty_line, qty_conf = rq, (ru or su), rln, _adj_conf(0.94)
            else:
                qty_val, unit_val, qty_line, qty_conf = sq, (su or ru), sln, _adj_conf(0.90)
        elif sum_cand:
            qty_val, unit_val, qty_line = sum_cand
            qty_conf = _adj_conf(0.95)
        elif row_cand:
            qty_val, unit_val, qty_line, r_corr = row_cand
            qty_conf = _adj_conf(0.94 if r_corr else 0.91)

    # 4d. Check unit fallback if quantity was found without unit or missing qty has unit in table
    if unit_val is None:
        m_u = re.search(rf"\b({_PRIMARY_UNITS_RE})\b", folded_full, re.I)
        if m_u:
            unit_val = _UNIT_CANON.get(m_u.group(1).lower())

    if qty_line:
        pos = raw_text.find(qty_line.split()[0])
        if pos >= 0:
            qty_span = (pos, pos + min(len(qty_line), 80))

    # 5. AMOUNT_VND (scored across candidates; rejects Bank Account / Tax ID / Phone / ODO km!)
    amt_val, amt_span, amt_line, amt_conf = None, None, "", 0.0
    best_amt_score = -1
    for idx, (ln, fl) in enumerate(zip(lines, folded_lines)):
        if re.search(r"(techcombank|vietcombank|tai\s*khoan|\bstk\b|ma\s*so\s*thue|\bmst\b|hotline|odo|cong-to-met|km\b)", fl, re.I):
            continue
        # Handle pypdf split label: "TỔNG SỐ TIỀN ĐÃ THANH TOÁN:" on idx, "1.500.000 VNĐ" on idx+1
        merged_fl = fl
        merged_ln = ln
        if fl.rstrip().endswith(":") and idx + 1 < len(lines):
            merged_fl = f"{fl} {folded_lines[idx + 1]}"
            merged_ln = f"{ln} {lines[idx + 1]}"

        is_grand_label = bool(
            re.search(
                r"(?:tong|teng)\s+(?:so\s+tien|gia\s+tri|cong|thanh\s+toan|cuoc|thu)|amount_vnd|thanh\s+toan\s*:",
                merged_fl,
                re.I,
            )
        )
        is_sub_label = bool(re.search(r"(cong\s+tien|thanh\s+tien|don\s+gia|cuoc|bao\s+hiem)", merged_fl, re.I))
        for m in re.finditer(r"(\d{1,3}(?:[.,]\d{3})+(?:[.,]00)?|\b\d{5,12}\b)\s*(vnd|vnđ|dong|\bd\b)?", merged_fl, re.I):
            tok_num, tok_cur = m.group(1), m.group(2) or ""
            raw_digits = re.sub(r"\D", "", tok_num)
            has_sep = bool(re.search(r"[.,]", tok_num))
            # Ignore bare 10+ digit phone/bank/tax numbers without thousand separators or currency unit
            if raw_digits.startswith("0") or (not has_sep and not tok_cur and len(raw_digits) >= 10):
                continue
            parsed = parse_vnd_integer(tok_num)
            if parsed is None or parsed < 10_000 or parsed > 999_999_999_999:
                continue
            sc = 10
            if is_grand_label:
                sc += 100
            elif is_sub_label:
                sc += 35
            if tok_cur:
                sc += 25
            if m.end() >= len(merged_fl) - 3:
                sc += 8
            if sc > best_amt_score:
                best_amt_score = sc
                amt_val = parsed
                amt_line = merged_ln
                amt_conf = _adj_conf(0.96 if is_grand_label else (0.90 if tok_cur else 0.78))
                pos = raw_text.find(ln)
                if pos >= 0:
                    amt_span = (pos, pos + len(ln))

    # 6. KM_INDEX (only when ODO/km_index context exists, primarily rental docs)
    km_val, km_line, km_conf = None, "", 0.0
    for ln, fl in zip(lines, folded_lines):
        m_km = re.search(r"(?:odo[^0-9\n]{0,25}|cong-to-met[^0-9\n]{0,25}|km_index\s*:\s*)(\d{1,3}(?:[.,]\d{3})+|\d{3,7})\b", fl, re.I)
        if not m_km:
            m_km = re.search(r"\b(\d{1,3}(?:[.,]\d{3})+|\d{3,7})\s*km\b", fl, re.I)
        if m_km:
            digits = re.sub(r"\D", "", m_km.group(1))
            if digits:
                km_val = int(digits)
                km_line = ln
                km_conf = _adj_conf(0.93)
                break

    # 7. REF_CODE, PAYMENT_METHOD, CUSTOMER
    ref_val, ref_line, ref_conf = None, "", 0.0
    m_ref = re.search(r"\b((?:PT|POD|BGX|PNK|PXK|REF|FT)-\d{4}(?:-\d{4})?|(?:PT|POD|BGX|PNK|PXK)-\d{4})\b", folded_full, re.I)
    if m_ref:
        ref_val = m_ref.group(1).upper()
        ref_conf = _adj_conf(0.93)

    pm_val, pm_conf = None, 0.0
    if re.search(r"(bank_transfer|chuyen\s*khoan|techcombank|vietcombank|\bunc\b)", folded_full, re.I):
        pm_val, pm_conf = "BANK_TRANSFER", _adj_conf(0.95)
    elif re.search(r"(\bcash\b|tien\s*mat)", folded_full, re.I):
        pm_val, pm_conf = "CASH", _adj_conf(0.95)

    cust_val, cust_line = _find_first_non_empty(
        lines,
        folded_lines,
        (
            r"do[rn]?\s*v[ij]\s*(?:nop\s*tien|nhan\s*hang|gui)",
            r"ben\s*thue(?:\s*phuong\s*tien)?",
            r"chu\s*hang\s*/\s*do[rn]?\s*v[ij]\s*gui",
            r"customer",
        ),
    )
    if cust_val:
        # Trim trailing right-column label glued by --psm 6
        m_cut = re.search(r"\s+(?:so\s+(?:phieu|bien\s+ban)|ma\s+(?:don|hop)|\$6\s+|bien\s+ban)", fold_for_matching(cust_val), re.I)
        if m_cut:
            cust_val = cust_val[: m_cut.start()].strip()
    cust_conf = _adj_conf(0.91) if cust_val else 0.0

    # 8. LINE_ITEM description (from explicit LINE_ITEM: or first table item row)
    item_val, item_line, item_conf = None, "", 0.0
    m_item_kv = re.search(r"^(?:LINE_ITEM|Hàng\s*hóa)\s*[:=]\s*(.+)$", raw_text, re.I | re.M)
    if m_item_kv:
        item_val = m_item_kv.group(1).strip()
        item_line = m_item_kv.group(0).strip()
        item_conf = _adj_conf(0.94)
    else:
        for idx, (ln, fl) in enumerate(zip(lines, folded_lines)):
            m_tbl = re.match(rf"^(?:1|41)\s+([A-Za-z].{{4,70}}?)\s+(?:{_PRIMARY_UNITS_RE})\b", fl, re.I)
            if m_tbl:
                # Trim leading row index and stop cleanly before table unit token
                body_no_idx = re.sub(r"^\d+\s+", "", ln)
                fold_body = fold_for_matching(body_no_idx)
                m_u_pos = re.search(rf"\s+(?:{_PRIMARY_UNITS_RE})\b", fold_body, re.I)
                item_val = (body_no_idx[: m_u_pos.start()] if m_u_pos else body_no_idx)[:68].strip()
                item_line = ln
                item_conf = _adj_conf(0.90)
                break
            if re.fullmatch(r"1", fl.strip()) and idx + 1 < len(lines) and len(lines[idx + 1]) > 8:
                item_val = lines[idx + 1].strip()[:65]
                item_line = lines[idx + 1].strip()
                item_conf = _adj_conf(0.91)
                break

    # Low quality safeguard: do NOT confidently populate values when image was flagged blurry
    if is_blurry:
        ord_conf = date_conf = qty_conf = unit_conf = amt_conf = plate_conf = km_conf = ref_conf = pm_conf = cust_conf = item_conf = 0.0
    else:
        unit_conf = qty_conf if qty_val is not None else (_adj_conf(0.70) if unit_val else 0.0)

    dt = (doc_type or "UNKNOWN").upper()
    req_set = {"order_code", "date", "amount_vnd"}
    if dt in {"POD_DELIVERY", "WAREHOUSE_SLIP"}:
        req_set.update({"quantity", "unit", "plate"})
    elif dt in {"RENTAL_HANDOVER", "RENTAL_RETURN"}:
        req_set.update({"plate", "km_index", "quantity"})
    elif dt == "PAYMENT_RECEIPT":
        req_set.update({"payment_method"})
    if explicit_missing_qty:
        req_set.add("quantity")

    return {
        "order_code": _make_field(ord_val, ord_conf, ord_span, ord_line, conf_threshold, required_for_doc=("order_code" in req_set)),
        "date": _make_field(date_val, date_conf, date_span, date_line, conf_threshold, required_for_doc=("date" in req_set)),
        "parties": _make_field(cust_val, cust_conf, None, cust_line, conf_threshold, required_for_doc=False),
        "customer": _make_field(cust_val, cust_conf, None, cust_line, conf_threshold, required_for_doc=False),
        "plate": _make_field(plate_val, plate_conf, plate_span, plate_line, conf_threshold, required_for_doc=("plate" in req_set)),
        "line_item": _make_field(item_val, item_conf, None, item_line, conf_threshold, required_for_doc=False),
        "quantity": _make_field(qty_val, qty_conf, qty_span, qty_line, conf_threshold, required_for_doc=("quantity" in req_set)),
        "unit": _make_field(unit_val, unit_conf, None, qty_line, conf_threshold, required_for_doc=("unit" in req_set)),
        "km_index": _make_field(km_val, km_conf, None, km_line, conf_threshold, required_for_doc=("km_index" in req_set)),
        "amount_vnd": _make_field(amt_val, amt_conf, amt_span, amt_line, conf_threshold, required_for_doc=("amount_vnd" in req_set)),
        "payment_method": _make_field(pm_val, pm_conf, None, "", conf_threshold, required_for_doc=("payment_method" in req_set)),
        "ref_code": _make_field(ref_val, ref_conf, None, ref_line, conf_threshold, required_for_doc=False),
    }
