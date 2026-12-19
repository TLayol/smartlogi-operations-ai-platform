"""Offline & API-Synchronized Hybrid RAG Index Builder (BM25 + TF-IDF SVD + FAISS IndexFlatIP)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    import faiss
except ImportError:
    faiss = None  # type: ignore[assignment]
import joblib
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import Normalizer

from app.config import PROJECT_ROOT, RAG_INDEX_DIR
from app.knowledge.rag_utils import OkapiBM25Index, chunk_markdown_document
from app.text_utils import tokenize_vi_dual

DEFAULT_KB_JSON = PROJECT_ROOT / "data" / "knowledge_base" / "documents.json"


def load_documents_from_kb_json(path: Path | None = None) -> list[dict[str, Any]]:
    target = path or DEFAULT_KB_JSON
    raw = json.loads(target.read_text(encoding="utf-8"))
    return list(raw.get("documents", []))


def build_rag_index(
    docs: list[dict[str, Any]] | None = None,
    *,
    output_dir: Path | None = None,
    k1: float = 1.5,
    b: float = 0.75,
) -> dict[str, Any]:
    """Validate document metadata, chunk cleanly, and build serialized BM25 + FAISS index."""
    out_dir = Path(output_dir or RAG_INDEX_DIR)
    out_dir.mkdir(parents=True, exist_ok=True)

    source_docs = docs if docs is not None else load_documents_from_kb_json()
    if not source_docs:
        raise ValueError("Validation Gate: danh sách tài liệu rỗng, từ chối cập nhật index.")

    active_docs = [d for d in source_docs if str(d.get("status", "")).upper() == "ACTIVE"]
    if not active_docs:
        raise ValueError("Validation Gate: không có tài liệu ACTIVE nào, giữ nguyên index cũ.")

    all_chunks: list[dict[str, Any]] = []
    for doc in source_docs:
        all_chunks.extend(chunk_markdown_document(doc, max_chars=1100, overlap_chars=120))
    if not all_chunks:
        raise ValueError("Validation Gate: không tạo được chunk nào.")

    corpus_texts = [
        f"{c['doc_code']} v{c['doc_version']} {c['title']} {c['section_title']} {c['applies_to']} {c['text']}"
        for c in all_chunks
    ]
    tokenized_docs = [tokenize_vi_dual(t) for t in corpus_texts]
    bm25 = OkapiBM25Index(k1=k1, b=b).fit(tokenized_docs)

    n_components = min(192, max(2, len(all_chunks) - 1))
    dense_encoder = Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    tokenizer=tokenize_vi_dual,
                    token_pattern=None,
                    lowercase=False,
                    ngram_range=(1, 2),
                    sublinear_tf=True,
                    max_features=8000,
                ),
            ),
            ("svd", TruncatedSVD(n_components=n_components, random_state=42)),
            ("norm", Normalizer(norm="l2")),
        ]
    )
    embeddings = np.ascontiguousarray(dense_encoder.fit_transform(corpus_texts), dtype=np.float32)

    if faiss is not None:
        faiss_index = faiss.IndexFlatIP(int(embeddings.shape[1]))
        faiss_index.add(embeddings)

        # Write FAISS via write_bytes to prevent Windows path ABI errors
        (out_dir / "faiss_dense.index").write_bytes(bytes(faiss.serialize_index(faiss_index)))
    np.save(out_dir / "embeddings.npy", embeddings)
    joblib.dump(bm25, out_dir / "bm25_index.joblib")
    joblib.dump(dense_encoder, out_dir / "dense_encoder.joblib")
    (out_dir / "chunks_metadata.json").write_text(
        json.dumps(all_chunks, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    # Persist full document registry snapshot for OKA-03 version diff & conflict checks
    (out_dir / "documents_snapshot.json").write_text(
        json.dumps(source_docs, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    superseded_docs = [d for d in source_docs if str(d.get("status", "")).upper() == "SUPERSEDED"]
    manifest = {
        "index_version": "oka-hybrid-v2.0",
        "built_at": datetime.now(timezone.utc).isoformat(),
        "total_docs": len(source_docs),
        "active_docs": len(active_docs),
        "superseded_docs": len(superseded_docs),
        "total_chunks": len(all_chunks),
        "active_chunks": sum(1 for c in all_chunks if c["status"] == "ACTIVE"),
        "superseded_chunks": sum(1 for c in all_chunks if c["status"] == "SUPERSEDED"),
        "embedding_dim": int(embeddings.shape[1]),
        "bm25_k1": k1,
        "bm25_b": b,
        "validation_passed": True,
    }
    (out_dir / "corpus_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    print(json.dumps(build_rag_index(), ensure_ascii=False, indent=2))
