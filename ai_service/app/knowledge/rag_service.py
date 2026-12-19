"""Online Hybrid RAG Retriever (BM25 + Dense SVD/FAISS RRF) with Strict ACTIVE & RBAC Pre-filter."""
from __future__ import annotations

import json
import re
import threading
from pathlib import Path
from typing import Any

try:
    import faiss
except ImportError:
    faiss = None  # type: ignore[assignment]
import joblib
import numpy as np

from app.config import RAG_INDEX_DIR
from app.knowledge.offline_build_rag import build_rag_index
from app.knowledge.rag_utils import rewrite_logistics_query
from app.text_utils import extract_explicit_doc_codes, extract_substantive_tokens, strip_vi_diacritics, tokenize_vi_dual

_DOMAIN_OUT_OF_SCOPE_PATTERNS: tuple[re.Pattern[str], ...] = (
    # Non-SmartLogi freight modes explicitly outside domestic road/rental/warehouse Stage 1-2 scope
    re.compile(r"\b(?:tau\s*bien|duong\s*bien|container\s*quoc\s*te|xuat\s*khau|nhap\s*khau|thong\s*quan|hai\s*quan)\b", re.IGNORECASE),
    re.compile(r"\b(?:duong\s*thuy|sa\s*lan|tau\s*thuy|cang\s*bien|van\s*tai\s*bien)\b", re.IGNORECASE),
    re.compile(r"\b(?:hang\s*khong|ve\s*may\s*bay|vietjet|vietnam\s*airlines|bamboo\s*airways|drone|may\s*bay\s*khong\s*nguoi\s*lai)\b", re.IGNORECASE),
    re.compile(r"\b(?:tau\s*hoa|duong\s*sat|ve\s*tau)\b", re.IGNORECASE),
    # Traffic law penalties, personal vehicles, financial retail banking products, weather & unrelated software advice
    re.compile(r"\b(?:nong\s*do\s*con|luat\s*giao\s*thong|phat\s*nguoi|xe\s*may|bang\s*lai\s*xe\s*may|giay\s*phep\s*lai\s*xe)\b", re.IGNORECASE),
    re.compile(r"\b(?:du\s*bao\s*thoi\s*tiet|nhiet\s*do\s*ngoai\s*troi)\b", re.IGNORECASE),
    re.compile(r"\b(?:co\s*phieu|chung\s*khoan|bitcoin|vn30|crypto|vang\s*sjc|vang\s*mieng|ty\s*gia|ngoai\s*te)\b", re.IGNORECASE),
    re.compile(
        r"\b(?:vay\s*tin\s*chap|vay\s*von|the\s*tin\s*dung|thue\s*thu\s*nhap|"
        r"lai\s*suat\s*(?:tiet\s*kiem|ngan\s*hang|vay)|mo\s*tai\s*khoan\s*ngan\s*hang|gui\s*tiet\s*kiem)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\b(?:ket\s*hon|ly\s*hon|khai\s*sinh|khai\s*tu|ho\s*tich|ubnd|uy\s*ban\s*nhan\s*dan|cong\s*chung|so\s*do|dat\s*dai|ho\s*chieu)\b", re.IGNORECASE),
    re.compile(r"\b(?:bao\s*hiem\s*(?:nhan\s*tho|xa\s*hoi|y\s*te|that\s*nghiep)|manulife|prudential|dai[\s-]*ichi|rut\s*tien\s*truoc\s*han)\b", re.IGNORECASE),
    re.compile(r"\b(?:xin\s*visa|schengen|react\s*useeffect|typescript|kubernetes|helm\s*chart|cam\s*cum|phac\s*do\s*dieu\s*tri|ngoai\s*hang\s*anh|lich\s*thi\s*dau|bong\s*da|cau\s*sql)\b", re.IGNORECASE),
)

_GENERIC_QUERY_FRAME = frozenset(
    {"quy", "dinh", "chinh", "sach", "trinh", "smartlogi", "cach", "lam", "gia", "nhieu", "xu", "ly", "huong", "dan", "sao", "nao"}
)

_SMARTLOGI_DOMAIN_CUE_RE = re.compile(
    r"\b(?:smartlogi|van\s*tai|van\s*chuyen|chuyen\s*hang|don\s*hang|yeu\s*cau|khach\s*hang|bao\s*gia|"
    r"phu\s*phi|thue\s*xe|tu\s*lai|doi\s*xe|tai\s*xe|chuyen\s*xe|bien\s*so|dieu\s*phoi|"
    r"kho\s*bai|luu\s*kho|ton\s*kho|nhap\s*kho|xuat\s*kho|kiem\s*ke|dieu\s*chinh\s*kho|lo\s*hang|whs-05|"
    r"cong\s*no|phai\s*thu|thanh\s*toan|hoa\s*don|chuyen\s*khoan|sao\s*ke|doi\s*soat|dat\s*coc|tam\s*ung|tin\s*dung|"
    r"chung\s*tu|pod|bien\s*ban|su\s*co|khieu\s*nai|boi\s*thuong|huy\s*don|doi\s*lich|ban\s*giao|giao\s*hang|lay\s*hang|giao\s*tre|"
    r"hang\s*hoa|van\s*don|tai\s*trong|nhien\s*lieu|lo\s*trinh|"
    r"portal|rbac|phan\s*quyen|tai\s*khoan|vai\s*tro|phe\s*duyet|bieu\s*mau|audit|backup|rto|rpo|kill\s*switch|sla|"
    r"bao\s*mat|du\s*lieu|ro\s*ri|truy\s*cap|giao\s*nhan|xac\s*nhan|"
    r"tracking|tra\s*cuu|ma\s*don|hotline|tong\s*dai|gio\s*lam\s*viec|lien\s*he|dia\s*chi|van\s*phong|"
    r"(?:pol|sop|tpl|faq|guide|org)-[a-z0-9]{2,6}-\d{3}|(?:br|sal|trn|rnt|whs|pay|adm)-\d+)\b",
    re.IGNORECASE,
)


def assess_evidence_sufficiency(
    query: str,
    results: list[dict[str, Any]],
    *,
    min_bm25: float = 24.5,
    min_dense: float = 0.45,
    min_substantive_overlap: float = 0.40,
    original_query: str | None = None,
    corpus_vocab: set[str] | None = None,
    corpus_bigrams: set[str] | None = None,
) -> dict[str, Any]:
    if not results:
        return {"sufficient": False, "reason": "NO_CANDIDATE_MATCHES", "top_bm25": 0.0, "top_dense": 0.0, "overlap_ratio": 0.0}

    q_raw = original_query if original_query is not None else query
    ascii_q = strip_vi_diacritics((q_raw or "").lower())
    top = results[0]
    top_bm25 = float(top.get("bm25_score", 0.0))
    top_dense = float(top.get("dense_score", 0.0))

    for pat in _DOMAIN_OUT_OF_SCOPE_PATTERNS:
        if pat.search(ascii_q):
            return {"sufficient": False, "reason": "OUT_OF_DOMAIN_TOPIC", "top_bm25": top_bm25, "top_dense": top_dense, "overlap_ratio": 0.0}

    explicit_codes = set(extract_explicit_doc_codes(q_raw))
    returned_codes = {str(r.get("doc_code", "")).upper() for r in results[:3]}
    if explicit_codes and (explicit_codes & returned_codes):
        return {"sufficient": True, "reason": "EXPLICIT_DOC_MATCH", "top_bm25": top_bm25, "top_dense": top_dense, "overlap_ratio": 1.0}

    q_sub = extract_substantive_tokens(q_raw)
    ev_blob = "\n".join(f"{r.get('doc_code','')} {r.get('title','')} {r.get('section_title','')} {r.get('text','')}" for r in results[:3])
    ev_ascii = strip_vi_diacritics(ev_blob.lower())
    ev_tokens = set(re.findall(r"[0-9a-z-]+", ev_ascii))

    if q_sub:
        matched = {tok for tok in q_sub if tok in ev_tokens or (len(tok) >= 4 and tok in ev_ascii)}
        overlap = len(matched) / max(1, len(q_sub))
        specific_toks = [t for t in q_sub if t not in _GENERIC_QUERY_FRAME and not t.isdigit()]
        specific_hits = [t for t in specific_toks if t in ev_tokens or (len(t) >= 4 and t in ev_ascii)]
    else:
        overlap = 0.0
        specific_toks = []
        specific_hits = []

    oov_ratio = 0.0
    if corpus_vocab and specific_toks:
        oov = [t for t in specific_toks if t not in corpus_vocab]
        oov_ratio = len(oov) / max(1, len(specific_toks))

    has_domain_cue = bool(explicit_codes or _SMARTLOGI_DOMAIN_CUE_RE.search(ascii_q))
    if not has_domain_cue:
        q_toks = re.findall(r"[0-9a-z-]+", ascii_q)
        q_bgs = [f"{a} {b}" for a, b in zip(q_toks, q_toks[1:])]
        bg_ratio = (sum(1 for bg in q_bgs if bg in corpus_bigrams) / max(1, len(q_bgs))) if corpus_bigrams else 0.0
        if not (oov_ratio == 0.0 and bg_ratio >= 0.48 and top_dense >= 0.50):
            return {
                "sufficient": False,
                "reason": "OUT_OF_DOMAIN_NO_GROUNDING",
                "top_bm25": round(top_bm25, 4),
                "top_dense": round(top_dense, 4),
                "overlap_ratio": round(float(overlap), 4),
            }

    score_ok = (top_bm25 >= min_bm25) or (top_dense >= min_dense)
    lexical_ok = (len(q_sub) > 0) and (overlap >= min_substantive_overlap) and (len(specific_hits) >= 1 or len(specific_toks) == 0)
    vocab_ok = not (
        (oov_ratio >= 0.35 and top_bm25 < 27.0 and top_dense < min_dense)
        or (top_dense < 0.36 and top_bm25 < 25.5 and oov_ratio > 0.15)
    )
    sufficient = bool(score_ok and lexical_ok and vocab_ok)
    if sufficient:
        reason = "SUFFICIENT"
    elif not score_ok:
        reason = "LOW_RETRIEVAL_SCORE"
    elif not vocab_ok:
        reason = "OUT_OF_CORPUS_VOCABULARY"
    else:
        reason = "LOW_SUBSTANTIVE_OVERLAP"
    return {
        "sufficient": sufficient,
        "reason": reason,
        "top_bm25": round(top_bm25, 4),
        "top_dense": round(top_dense, 4),
        "overlap_ratio": round(float(overlap), 4),
    }


class HybridRAGService:
    """Thread-safe Hybrid BM25 + FAISS Retriever enforcing ACTIVE status and RBAC visibility."""

    def __init__(self, index_dir: Path | None = None) -> None:
        self.index_dir = Path(index_dir or RAG_INDEX_DIR)
        self._lock = threading.RLock()
        self.chunks: list[dict[str, Any]] = []
        self.documents: list[dict[str, Any]] = []
        self.manifest: dict[str, Any] = {}
        self.corpus_vocab: set[str] = set()
        self.corpus_bigrams: set[str] = set()
        self.bm25: Any = None
        self.dense_encoder: Any = None
        self.embeddings: np.ndarray | None = None
        self.faiss_index: Any = None
        self.reload()

    def reload(self) -> None:
        with self._lock:
            meta_p = self.index_dir / "chunks_metadata.json"
            if not meta_p.exists():
                build_rag_index(output_dir=self.index_dir)

            self.chunks = json.loads((self.index_dir / "chunks_metadata.json").read_text(encoding="utf-8"))
            snap_p = self.index_dir / "documents_snapshot.json"
            self.documents = json.loads(snap_p.read_text(encoding="utf-8")) if snap_p.exists() else []
            self.bm25 = joblib.load(self.index_dir / "bm25_index.joblib")
            self.dense_encoder = joblib.load(self.index_dir / "dense_encoder.joblib")
            self.embeddings = np.load(self.index_dir / "embeddings.npy")
            man_p = self.index_dir / "corpus_manifest.json"
            self.manifest = json.loads(man_p.read_text(encoding="utf-8")) if man_p.exists() else {}
            faiss_p = self.index_dir / "faiss_dense.index"
            self.faiss_index = faiss.deserialize_index(np.frombuffer(faiss_p.read_bytes(), dtype=np.uint8)) if (faiss is not None and faiss_p.exists()) else None
            vocab: set[str] = set()
            bigrams: set[str] = set()
            for c in self.chunks:
                if str(c.get("status", "")).upper() == "ACTIVE":
                    blob = f"{c.get('doc_code','')} {c.get('title','')} {c.get('section_title','')} {c.get('text','')}"
                    vocab.update(extract_substantive_tokens(blob))
                    toks = re.findall(r"[0-9a-z-]+", strip_vi_diacritics(blob.lower()))
                    for a, b in zip(toks, toks[1:]):
                        bigrams.add(f"{a} {b}")
            self.corpus_vocab = vocab
            self.corpus_bigrams = bigrams

    def _filter_indices(self, user_roles: list[str] | set[str], *, include_superseded_for_ablation: bool = False) -> list[int]:
        roles = {str(r).strip().upper() for r in user_roles if str(r).strip()}
        valid_indices: list[int] = []
        for idx, c in enumerate(self.chunks):
            if not include_superseded_for_ablation and c.get("status") != "ACTIVE":
                continue
            if c.get("visibility") == "PUBLIC":
                valid_indices.append(idx)
                continue
            allowed = {str(r).upper() for r in c.get("allowed_roles", [])}
            if roles & allowed:
                valid_indices.append(idx)
        return valid_indices

    def retrieve(
        self,
        *,
        query: str,
        user_roles: list[str],
        top_k: int = 5,
        mode: str = "hybrid",  # hybrid | bm25_only | dense_only
        rrf_k: int = 60,
        max_chunks_per_doc: int = 1,
        doc_codes_boost: list[str] | None = None,
        doc_types_filter: list[str] | None = None,
        include_superseded_for_ablation: bool = False,
        enable_abstention: bool = True,
        min_overlap: float = 0.40,
    ) -> dict[str, Any]:
        rewritten, was_rewritten, expansions = rewrite_logistics_query(query)
        with self._lock:
            chunks = self.chunks
            bm25 = self.bm25
            dense_encoder = self.dense_encoder
            faiss_index = self.faiss_index
            embeddings = self.embeddings
            corpus_vocab = self.corpus_vocab
            corpus_bigrams = self.corpus_bigrams
            roles = {str(r).upper() for r in user_roles}
            cand_indices = []
            for idx, c in enumerate(chunks):
                if not include_superseded_for_ablation and c.get("status") != "ACTIVE":
                    continue
                if c.get("visibility") == "PUBLIC":
                    cand_indices.append(idx)
                    continue
                allowed = {str(r).upper() for r in c.get("allowed_roles", [])}
                if roles & allowed:
                    cand_indices.append(idx)
        if doc_types_filter:
            allowed_types = {t.upper() for t in doc_types_filter}
            cand_indices = [i for i in cand_indices if chunks[i].get("doc_type") in allowed_types]

        if not cand_indices:
            return {
                "results": [],
                "abstained": True,
                "abstention_reason": "NO_AUTHORIZED_CHUNKS",
                "rewritten": was_rewritten,
                "expansions": expansions,
            }

        q_toks = tokenize_vi_dual(rewritten)
        bm25_scores = bm25.score_subset(q_toks, cand_indices)
        q_emb = np.ascontiguousarray(dense_encoder.transform([rewritten]), dtype=np.float32)
        cand_set = set(cand_indices)
        dense_scores: dict[int, float] = {i: 0.0 for i in cand_indices}
        if faiss is not None and faiss_index is not None and faiss_index.ntotal > 0:
            faiss.normalize_L2(q_emb)
            k_search = int(faiss_index.ntotal)
            dists, idxs = faiss_index.search(q_emb, k_search)
            for sc, r_idx in zip(dists[0].tolist(), idxs[0].tolist()):
                if r_idx in cand_set:
                    dense_scores[int(r_idx)] = float(sc)
        elif embeddings is not None:
            dense_raw = (embeddings[cand_indices] @ q_emb.T).ravel()
            dense_scores = {idx: float(score) for idx, score in zip(cand_indices, dense_raw)}

        bm25_ranked = sorted(cand_indices, key=lambda i: (-bm25_scores.get(i, 0.0), i))
        dense_ranked = sorted(cand_indices, key=lambda i: (-dense_scores.get(i, 0.0), i))
        bm25_rank = {idx: r + 1 for r, idx in enumerate(bm25_ranked)}
        dense_rank = {idx: r + 1 for r, idx in enumerate(dense_ranked)}

        explicit_codes = set(extract_explicit_doc_codes(rewritten)) | {c.upper() for c in (doc_codes_boost or [])}
        scored_items: list[tuple[int, float]] = []
        for idx in cand_indices:
            if mode == "bm25_only":
                s = bm25_scores.get(idx, 0.0)
            elif mode == "dense_only":
                s = dense_scores.get(idx, 0.0)
            else:
                s = (1.0 / (rrf_k + bm25_rank[idx])) + (1.0 / (rrf_k + dense_rank[idx]))
            chunk_code = chunks[idx]["doc_code"]
            if chunk_code in explicit_codes and (bm25_scores.get(idx, 0.0) > 0 or dense_scores.get(idx, 0.0) > 0.15):
                s += 0.05
            scored_items.append((idx, s))

        scored_items.sort(key=lambda x: (-x[1], x[0]))

        selected: list[dict[str, Any]] = []
        per_doc_counts: dict[str, int] = {}
        for idx, fused_score in scored_items:
            c = dict(chunks[idx])
            dc = c["doc_code"]
            if per_doc_counts.get(dc, 0) >= max_chunks_per_doc:
                continue
            per_doc_counts[dc] = per_doc_counts.get(dc, 0) + 1
            c["bm25_score"] = round(bm25_scores.get(idx, 0.0), 4)
            c["dense_score"] = round(dense_scores.get(idx, 0.0), 4)
            c["rrf_score"] = round(fused_score, 5)
            c["web_url"] = f"/portal/documents?code={dc}"
            selected.append(c)
            if len(selected) >= top_k:
                break

        suff = assess_evidence_sufficiency(
            rewritten,
            selected,
            min_substantive_overlap=min_overlap,
            original_query=query,
            corpus_vocab=corpus_vocab,
            corpus_bigrams=corpus_bigrams,
        )
        abstained = bool(enable_abstention and not suff["sufficient"])
        return {
            "results": [] if abstained else selected,
            "abstained": abstained,
            "abstention_reason": None if not abstained else suff["reason"],
            "sufficiency": suff,
            "rewritten": was_rewritten,
            "expansions": expansions,
        }


_DEFAULT_RAG: HybridRAGService | None = None


def get_rag_service() -> HybridRAGService:
    global _DEFAULT_RAG
    if _DEFAULT_RAG is None:
        _DEFAULT_RAG = HybridRAGService()
    return _DEFAULT_RAG


def reset_rag_service() -> None:
    global _DEFAULT_RAG
    _DEFAULT_RAG = None
