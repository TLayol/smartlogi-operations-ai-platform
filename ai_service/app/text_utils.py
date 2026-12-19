"""Shared Vietnamese text normalization, tokenization, and SRS document-code regex utilities."""
from __future__ import annotations

import math
import re
import unicodedata

VI_TRANSLATE = str.maketrans("đĐ", "dD")

DOC_CODE_RE = re.compile(r"\b([A-Z]{2,6}-[A-Z0-9]{2,6}-\d{3})\b", re.IGNORECASE)
TOKEN_RE = re.compile(r"[0-9A-Za-zÀ-ỹĐđ]+(?:-[0-9A-Za-zÀ-ỹĐđ]+)*")

VI_STOPWORDS = {
    "la", "va", "cua", "cho", "co", "duoc", "khong", "trong", "khi", "nao", "nhu", "the", "gi",
    "bao", "nhieu", "voi", "ve", "cac", "nhung", "mot", "cac", "nay", "kia", "hay", "hoac",
    "neu", "thi", "ma", "tai", "tu", "den", "theo", "de", "can", "phai", "bi", "bi", "se", "da",
    "dang", "toi", "minh", "ban", "ben", "anh", "chi", "em", "xin", "hoi", "giup", "vui", "long",
}


def strip_vi_diacritics(text: str) -> str:
    """Convert Vietnamese accented text to ASCII lowercase-ready plain characters."""
    if not text:
        return ""
    s = text.translate(VI_TRANSLATE)
    nfd = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def extract_explicit_doc_codes(text: str) -> list[str]:
    """Return unique explicit SRS document codes (e.g. POL-TRN-001, SOP-WHS-001) in order."""
    seen: set[str] = set()
    out: list[str] = []
    for m in DOC_CODE_RE.finditer(text or ""):
        code = m.group(1).upper()
        if code not in seen:
            seen.add(code)
            out.append(code)
    return out


def tokenize_vi_dual(text: str) -> list[str]:
    """Dual-index tokenizer emitting both accented normalized forms and accent-folded tokens."""
    if not text:
        return []
    tokens: list[str] = []
    for m in TOKEN_RE.finditer(text.lower()):
        tok = m.group(0).strip("-")
        if len(tok) < 2:
            continue
        ascii_tok = strip_vi_diacritics(tok)
        tokens.append(tok)
        if ascii_tok and ascii_tok != tok:
            tokens.append(ascii_tok)
        if "-" in ascii_tok:
            for part in ascii_tok.split("-"):
                if len(part) >= 2:
                    tokens.append(part)
    return tokens


def extract_substantive_tokens(text: str) -> list[str]:
    """Extract non-stopword ASCII tokens for evidence overlap verification."""
    ascii_text = strip_vi_diacritics((text or "").lower())
    out: list[str] = []
    seen: set[str] = set()
    for m in re.finditer(r"[0-9a-z]+(?:-[0-9a-z]+)*", ascii_text):
        tok = m.group(0).strip("-")
        if len(tok) < 2 or tok in VI_STOPWORDS:
            continue
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
    return out


def cosine_similarity_dense(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)
