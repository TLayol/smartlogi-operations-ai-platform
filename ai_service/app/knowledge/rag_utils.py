"""BM25 Index, Structure-Aware Markdown Chunker & Logistics Query Rewriter for OKA."""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any

from app.text_utils import strip_vi_diacritics

_HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$", re.MULTILINE)
_SRS_REF_RE = re.compile(r"\b(?:PUB|SAL|TRN|RNT|WHS|PAY|ADM|BR|NFR|NEG)-\d{2}\b", re.IGNORECASE)

_LOGISTICS_SHORTHANDS: dict[str, str] = {
    "bbnl": "biên bản nhận lại xe trả muộn RNT-04 POL-RNT-001",
    "dxpp": "đề nghị phụ phí SAL-08 POL-SAL-002",
    "pod": "chứng từ giao hàng biên bản bàn giao TRN-04 POL-TRN-001",
    "whs-05": "phiếu điều chỉnh kho tồn kho MGR phê duyệt POL-WHS-002 SOP-WHS-001",
    "whs05": "phiếu điều chỉnh kho tồn kho MGR phê duyệt POL-WHS-002 SOP-WHS-001",
    "pay-04": "quá hạn thanh toán công nợ phải thu POL-PAY-001 SOP-PAY-001",
    "pay-03": "đảo khoản thu thu hồi thanh toán nhầm TPL-PAY-001 POL-PAY-001",
    "adm-02": "cấp lại quyền khóa tài khoản quản trị TPL-ADM-001 POL-ADM-002 SOP-ADM-001",
    "tai khoan": "quản trị tài khoản nhân sự TPL-ADM-001 POL-ADM-001",
    "dao giao dich": "phiếu đảo khoản thu TPL-PAY-001 POL-PAY-001",
    "br-09": "xung đột lịch xe trả muộn phụ phí SAL-08 RNT-04",
    "br-10": "đơn vị đếm độc lập kiện thùng pallet không cộng gộp POL-WHS-001",
    "br-15": "hủy đơn hoàn công nợ về 0 POL-SAL-002",
    "giay to chung minh": "chứng từ giao hàng POD biên bản bàn giao TRN-04 POL-TRN-001",
    "chung minh da giao": "chứng từ giao hàng POD biên bản bàn giao TRN-04 POL-TRN-001",
    "mat giay to": "chứng từ giao hàng POD biên bản sự cố TRN-04 POL-TRN-001 SOP-TRN-001",
    "mat chung tu": "chứng từ giao hàng POD biên bản sự cố TRN-04 POL-TRN-001 SOP-TRN-001",
    "bien ban su co": "TPL-TRN-001 sự cố vận tải trễ chuyến POL-TRN-001 SOP-TRN-001",
    "giao nhan xe": "bàn giao xe thuê tự lái RNT-03 RNT-04 POL-RNT-001 SOP-RNT-001",
}


def rewrite_logistics_query(query: str) -> tuple[str, bool, list[str]]:
    raw = str(query or "").strip()
    ascii_full = strip_vi_diacritics(raw.lower())
    ascii_tokens = re.findall(r"[0-9a-z-]+", ascii_full)
    expansions: list[str] = []
    for tok in ascii_tokens:
        if tok in _LOGISTICS_SHORTHANDS:
            expansions.append(_LOGISTICS_SHORTHANDS[tok])
    for phrase, exp in _LOGISTICS_SHORTHANDS.items():
        if " " in phrase and phrase in ascii_full:
            expansions.append(exp)
    if not expansions:
        return raw, False, []
    return f"{raw} {' '.join(dict.fromkeys(expansions))}".strip(), True, list(dict.fromkeys(expansions))


def chunk_markdown_document(doc: dict[str, Any], *, max_chars: int = 1100, overlap_chars: int = 120) -> list[dict[str, Any]]:
    """Split one BusinessDocument preserving structure, versions, roles, effective_date & char spans."""
    doc_code = str(doc["doc_code"]).upper()
    doc_ver = str(doc["doc_version"])
    doc_type = str(doc.get("doc_type", "POL")).upper()
    title = str(doc.get("title", doc_code))
    status = str(doc.get("status", "ACTIVE")).upper()
    visibility = str(doc.get("visibility", "INTERNAL")).upper()
    allowed_roles = [str(r).strip().upper() for r in doc.get("allowed_roles", []) if str(r).strip()]
    if not allowed_roles and doc.get("allowed_roles_csv"):
        allowed_roles = [r.strip().upper() for r in str(doc["allowed_roles_csv"]).split(",") if r.strip()]
    applies_to = str(doc.get("applies_to", ""))
    effective_date = str(doc.get("effective_date") or doc.get("created_at") or "2026-01-01")[:10]
    md = str(doc.get("content_md") or "").strip()
    srs_refs = sorted({m.group(0).upper() for m in _SRS_REF_RE.finditer(f"{applies_to} {md}")})

    # Partition by markdown headings while tracking char positions
    headings = list(_HEADING_RE.finditer(md))
    sections: list[tuple[str, str, int, int]] = []
    if not headings:
        sections.append((title, md, 0, len(md)))
    else:
        if headings[0].start() > 0:
            intro = md[: headings[0].start()].strip()
            if intro:
                sections.append((title, intro, 0, headings[0].start()))
        for idx, hm in enumerate(headings):
            sec_title = hm.group(2).strip()
            s_start = hm.start()
            s_end = headings[idx + 1].start() if idx + 1 < len(headings) else len(md)
            body_text = md[hm.end() : s_end].strip()
            sec_text = md[s_start:s_end].strip()
            if body_text and sec_text:
                sections.append((sec_title, sec_text, s_start, s_end))

    chunks: list[dict[str, Any]] = []
    for sec_idx, (sec_title, sec_text, s_start, _s_end) in enumerate(sections):
        start = 0
        part = 0
        while start < len(sec_text):
            end = min(len(sec_text), start + max_chars)
            piece = sec_text[start:end].strip()
            if piece:
                chunks.append(
                    {
                        "chunk_id": f"{doc_code}_v{doc_ver}_s{sec_idx}_p{part}",
                        "doc_code": doc_code,
                        "doc_version": doc_ver,
                        "doc_type": doc_type,
                        "title": title,
                        "status": status,
                        "effective_date": effective_date,
                        "visibility": visibility,
                        "allowed_roles": allowed_roles,
                        "applies_to": applies_to,
                        "srs_refs": srs_refs,
                        "section_title": sec_title,
                        "char_start": s_start + start,
                        "char_end": s_start + end,
                        "citation_label": f"[{doc_code} | v{doc_ver}]",
                        "text": piece,
                    }
                )
                part += 1
            if end >= len(sec_text):
                break
            start = max(end - overlap_chars, start + 1)
    return chunks


class OkapiBM25Index:
    """Compact CPU Okapi BM25 retriever with pre-filtered index support."""

    def __init__(self, *, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = float(k1)
        self.b = float(b)
        self.doc_freqs: dict[str, int] = {}
        self.idf: dict[str, float] = {}
        self.doc_len: list[int] = []
        self.avgdl: float = 1.0
        self.tfs: list[Counter[str]] = []
        self.n_docs: int = 0

    def fit(self, corpus_tokens: list[list[str]]) -> "OkapiBM25Index":
        self.n_docs = len(corpus_tokens)
        self.tfs = []
        self.doc_len = []
        df: Counter[str] = Counter()
        for toks in corpus_tokens:
            c = Counter(toks)
            self.tfs.append(c)
            self.doc_len.append(len(toks))
            for term in c:
                df[term] += 1
        self.doc_freqs = dict(df)
        self.avgdl = sum(self.doc_len) / max(1, self.n_docs)
        self.idf = {
            term: math.log(1.0 + (self.n_docs - freq + 0.5) / (freq + 0.5))
            for term, freq in df.items()
        }
        return self

    def score_subset(self, query_tokens: list[str], candidate_indices: list[int]) -> dict[int, float]:
        q_counts = Counter(query_tokens)
        scores: dict[int, float] = {}
        for idx in candidate_indices:
            tf_map = self.tfs[idx]
            dl = self.doc_len[idx]
            denom_base = self.k1 * (1.0 - self.b + self.b * (dl / max(1e-6, self.avgdl)))
            s = 0.0
            for term in q_counts:
                tf = tf_map.get(term, 0)
                if tf <= 0:
                    continue
                idf = self.idf.get(term, 0.0)
                s += idf * ((tf * (self.k1 + 1.0)) / (tf + denom_base))
            scores[idx] = s
        return scores
