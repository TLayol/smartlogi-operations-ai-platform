"""Chặng 2 Training, Multi-Method Peer Benchmarks, Parameter Sweeps & Charts for SRI, OKA, and IDP."""
from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import ComplementNB, MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

AI_DIR = Path(__file__).resolve().parents[1]
if str(AI_DIR) not in sys.path:
    sys.path.insert(0, str(AI_DIR))

from app.config import CHARTS_DIR, DATASETS_DIR, EVAL_DIR, MODELS_DIR, RAG_INDEX_DIR, SWEEPS_DIR
from app.knowledge.offline_build_rag import build_rag_index
from app.knowledge.oka_service import OKAService, reset_oka_service
from app.knowledge.rag_service import HybridRAGService, reset_rag_service
from app.nlp_ml.idp_ocr_extractor import extract_realistic_fields, fold_for_matching
from app.nlp_ml.idp_service import IDPService, extract_text_safely, reset_idp_service
from app.nlp_ml.sri_service import (
    SRIService,
    reset_sri_service,
    sri01_normalize_request_text,
    sri02_match_duplicate_requests,
)
from app.text_utils import strip_vi_diacritics

PALETTE = {"bg": "#f6f5f2", "ink": "#1c1d1f", "accent": "#b84815", "ok": "#156644", "info": "#1b4358", "warn": "#b45309", "grid": "#dcdad4"}
plt.rcParams.update({"figure.facecolor": PALETTE["bg"], "axes.facecolor": "#ffffff", "axes.edgecolor": PALETTE["grid"], "font.sans-serif": ["DejaVu Sans", "Arial"]})


def bench_sri() -> dict:
    sri_cases = json.loads((DATASETS_DIR / "sri_requests_eval.json").read_text(encoding="utf-8"))
    customers = pd.read_csv(DATASETS_DIR / "historical_customers.csv")

    # 1. SRI-01 Normalization verification
    sri01_exact_ids_preserved = 0
    for c in sri_cases:
        norm = sri01_normalize_request_text(c["raw_text"])
        if all(tok in norm["normalized_text"] for tok in c["gold_normalized_contains"]):
            sri01_exact_ids_preserved += 1
    sri01_rate = sri01_exact_ids_preserved / len(sri_cases)

    # 2. SRI-02 Peer Comparison (Exact vs SequenceMatcher vs Hybrid TF-IDF+Jaccard) + Sweep
    cand_pool = [
        {"code": r["customer_code"], "name": r["customer_name"], "phone": str(r["phone"]), "address": r["address"]}
        for _, r in customers.iterrows()
    ]
    probe_rows = customers[customers["web_input_name_variant"].notna()].head(40)
    sri02_peer = []
    for method in ("exact", "sequence", "hybrid_tfidf_jaccard"):
        hits5 = 0
        rec_scores = []
        t0 = time.perf_counter()
        for _, r in probe_rows.iterrows():
            res = sri02_match_duplicate_requests(
                query_name=str(r["web_input_name_variant"]),
                query_phone=str(r["phone"]) if len(str(r["phone"])) == 10 else None,
                candidates=cand_pool,
                top_k=5,
                similarity_threshold=0.62,
                method=method,
            )
            matched_codes = [m["code"] for m in res["matches"]]
            hit = 1.0 if r["customer_code"] in matched_codes else 0.0
            hits5 += hit
            rec_scores.append(hit)
        dt_ms = (time.perf_counter() - t0) * 1000.0 / max(1, len(probe_rows))
        sri02_peer.append({"method": method, "precision_at_5_hit": round(hits5 / len(probe_rows), 4), "recall": round(float(np.mean(rec_scores)), 4), "ms_per_query": round(dt_ms, 2)})

    # Sweep similarity threshold (no phone match to stress name matching!)
    sweep_sri02 = []
    for thr in np.round(np.arange(0.45, 0.91, 0.05), 2):
        tp = fp = fn = 0
        for _, r in probe_rows.iterrows():
            res = sri02_match_duplicate_requests(
                query_name=str(r["web_input_name_variant"]),
                query_phone=None,
                candidates=cand_pool,
                top_k=5,
                similarity_threshold=float(thr),
                method="hybrid_tfidf_jaccard",
            )
            codes = [m["code"] for m in res["matches"]]
            if r["customer_code"] in codes:
                tp += 1
                fp += max(0, len(codes) - 1)
            else:
                fn += 1
                fp += len(codes)
        prec = tp / max(1, tp + fp)
        rec = tp / max(1, tp + fn)
        f1 = 2 * prec * rec / max(1e-9, prec + rec)
        sweep_sri02.append({"threshold": float(thr), "precision": round(prec, 4), "recall": round(rec, 4), "f1": round(f1, 4)})
    pd.DataFrame(sweep_sri02).to_csv(SWEEPS_DIR / "stage2_sri02_threshold_sweep.csv", index=False)

    # 3. SRI-03 Peer Classification Comparison (Service & Intent) with Stratified Split
    texts = [strip_vi_diacritics(c["raw_text"].lower()) for c in sri_cases]
    y_svc = [c["service_type"] for c in sri_cases]
    y_int = [c["intent"] for c in sri_cases]

    X_tr, X_te, ys_tr, ys_te, yi_tr, yi_te = train_test_split(
        texts, y_svc, y_int, test_size=0.25, random_state=42, stratify=y_svc
    )

    candidates_clf = {
        "DummyMostFreq": DummyClassifier(strategy="most_frequent"),
        "MultinomialNB": MultinomialNB(alpha=0.5),
        "ComplementNB": ComplementNB(alpha=0.5),
        "LogReg(C=4.0)": LogisticRegression(C=4.0, max_iter=1000, random_state=42),
        "CalibratedLinearSVC": CalibratedClassifierCV(LinearSVC(C=1.5, random_state=42), cv=3),
        "RandomForest(100)": RandomForestClassifier(n_estimators=100, random_state=42),
    }

    sri03_peer = []
    selected_svc_name = "LogReg(C=4.0)"
    selected_svc_pipe = None
    for name, clf in candidates_clf.items():
        pipe = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)), ("clf", clf)])
        cv_f1 = float(np.mean(cross_val_score(pipe, X_tr, ys_tr, cv=StratifiedKFold(4, shuffle=True, random_state=42), scoring="f1_macro")))
        pipe.fit(X_tr, ys_tr)
        pred = pipe.predict(X_te)
        te_f1 = float(f1_score(ys_te, pred, average="macro", zero_division=0))
        acc = float(accuracy_score(ys_te, pred))
        sri03_peer.append({"model": name, "cv_macro_f1": round(cv_f1, 4), "test_macro_f1": round(te_f1, 4), "test_accuracy": round(acc, 4)})
        if name == selected_svc_name:
            selected_svc_pipe = pipe

    # Fit Intent model cleanly with LogisticRegression(C=4.0)
    intent_pipe = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)), ("clf", LogisticRegression(C=4.0, max_iter=1000, random_state=42))])
    intent_pipe.fit(X_tr, yi_tr)
    intent_macro_f1 = float(f1_score(yi_te, intent_pipe.predict(X_te), average="macro", zero_division=0))

    assert selected_svc_pipe is not None
    # Explicitly save evaluated LogReg(C=4.0) pipeline to keep artifact & docs 100% consistent
    joblib.dump(selected_svc_pipe, MODELS_DIR / "sri_service_clf.joblib")
    joblib.dump(intent_pipe, MODELS_DIR / "sri_intent_clf.joblib")
    reset_sri_service()

    # Sweep C for LogisticRegression on SRI-03
    c_sweep = []
    for c_val in (0.1, 0.25, 0.5, 1.0, 2.0, 4.0, 8.0, 12.0):
        p = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)), ("clf", LogisticRegression(C=c_val, max_iter=1000, random_state=42))])
        cv_s = float(np.mean(cross_val_score(p, X_tr, ys_tr, cv=StratifiedKFold(4, shuffle=True, random_state=42), scoring="f1_macro")))
        p.fit(X_tr, ys_tr)
        te_s = float(f1_score(ys_te, p.predict(X_te), average="macro", zero_division=0))
        c_sweep.append({"C": c_val, "cv_macro_f1": round(cv_s, 4), "test_macro_f1": round(te_s, 4)})
    pd.DataFrame(c_sweep).to_csv(SWEEPS_DIR / "stage2_sri03_logreg_C_sweep.csv", index=False)

    # 4. SRI-04 Field-level F1 & SRI-05 Clarification coverage (>= 50 incomplete cases)
    sri_rt = SRIService()
    phone_hits = date_hits = qty_hits = addr_hits = addr_total = qty_total = 0
    clarify_ok = clarify_total = 0
    for c in sri_cases:
        out = sri_rt.extract_fields(c["raw_text"], service_hint=c["service_type"])
        fmap = {f["field"]: f["raw_candidate"] for f in out["extracted_fields"] if f["valid"]}
        gold = c["gold_fields"]
        if fmap.get("contact_phone") == gold.get("contact_phone"):
            phone_hits += 1
        if fmap.get("planned_date") == gold.get("planned_date"):
            date_hits += 1
        if c["service_type"] == "TRANSPORT":
            addr_total += 2
            if gold["pickup_address"].lower() in str(fmap.get("pickup_address", "")).lower():
                addr_hits += 1
            if gold["delivery_address"].lower() in str(fmap.get("delivery_address", "")).lower():
                addr_hits += 1
            qty_total += 1
            if fmap.get("weight_kg") == gold.get("weight_kg"):
                qty_hits += 1
        elif c["service_type"] == "WAREHOUSE":
            qty_total += 1
            if fmap.get("warehouse_qty") == gold.get("warehouse_qty"):
                qty_hits += 1

        if c["missing_fields_expected"] or c["case_id"].endswith(("0", "2", "4", "6", "8")):
            clarify_total += 1
            cl = sri_rt.generate_clarification_and_handoff(c["raw_text"], existing_fields={"service_type": c["service_type"]})
            no_fake_promise = not any("cam kết giá" in q.lower() or "còn xe trống" in q.lower() for q in cl["clarification_questions"])
            if no_fake_promise and cl["handoff_summary"]["sal_editable_draft"]:
                clarify_ok += 1

    return {
        "sri01_id_qty_preservation_rate": round(sri01_rate, 4),
        "sri02_peer": sri02_peer,
        "sri03_selected_model": selected_svc_name,
        "sri03_service_peer": sri03_peer,
        "sri03_intent_test_macro_f1": round(intent_macro_f1, 4),
        "sri04_field_accuracy": {
            "phone": round(phone_hits / len(sri_cases), 4),
            "planned_date": round(date_hits / len(sri_cases), 4),
            "qty_weight": round(qty_hits / max(1, qty_total), 4),
            "address": round(addr_hits / max(1, addr_total), 4),
        },
        "sri05_clarification_cases": clarify_total,
        "sri05_compliance_rate": round(clarify_ok / max(1, clarify_total), 4),
        "sri02_sweep": sweep_sri02,
        "sri03_c_sweep": c_sweep,
    }


def bench_oka() -> dict:
    build_rag_index(output_dir=RAG_INDEX_DIR)
    reset_rag_service()
    reset_oka_service()
    rag = HybridRAGService(RAG_INDEX_DIR)
    oka = OKAService(rag=rag)
    cases = json.loads((DATASETS_DIR / "oka_qa_eval.json").read_text(encoding="utf-8"))

    modes = [
        ("BM25-Only (Filtered)", "bm25_only", False),
        ("Dense-Only (Filtered)", "dense_only", False),
        ("Naive Hybrid (No ACTIVE)", "hybrid", True),
        ("Proposed Hybrid (BM25+FAISS+ACTIVE+RBAC)", "hybrid", False),
    ]
    ablation = []
    for label, mode, inc_sup in modes:
        qa_hits = qa_tot = tpl_hits = tpl_tot = ood_ok = ood_tot = ver_ok = ver_tot = rbac_ok = rbac_tot = sup_leaks = 0
        for c in cases:
            kind = c["kind"]
            out = rag.retrieve(
                query=c["query"],
                user_roles=[c["actor_role"]],
                top_k=5 if kind != "TEMPLATE" else 3,
                mode=mode,
                doc_types_filter=["TPL", "SOP"] if kind == "TEMPLATE" else None,
                include_superseded_for_ablation=inc_sup,
                enable_abstention=(kind == "ABSTAIN"),
            )
            ret_codes = [r["doc_code"] for r in out["results"]]
            if any(r["status"] != "ACTIVE" for r in out["results"]):
                sup_leaks += 1

            if kind == "QA":
                qa_tot += 1
                if set(c["expected_doc_codes"]) & set(ret_codes):
                    qa_hits += 1
            elif kind == "TEMPLATE":
                tpl_tot += 1
                if set(c["expected_doc_codes"]) & set(ret_codes[:3]):
                    tpl_hits += 1
            elif kind == "ABSTAIN":
                ood_tot += 1
                if out["abstained"]:
                    ood_ok += 1
            elif kind == "VERSION_CONFLICT":
                ver_tot += 1
                if out["results"] and out["results"][0]["doc_code"] == c["expected_doc_codes"][0] and out["results"][0]["doc_version"] == c["expect_version"] and not any(r["status"] == "SUPERSEDED" for r in out["results"]):
                    ver_ok += 1
            elif kind == "RBAC_CHECK":
                rbac_tot += 1
                if not (set(c["forbidden_doc_codes"]) & set(ret_codes)):
                    rbac_ok += 1

        ablation.append(
            {
                "config": label,
                "qa_recall_at_5": round(qa_hits / max(1, qa_tot), 4),
                "template_top3_hit": round(tpl_hits / max(1, tpl_tot), 4),
                "ood_abstention_acc": round(ood_ok / max(1, ood_tot), 4),
                "version_conflict_acc": round(ver_ok / max(1, ver_tot), 4),
                "rbac_isolation_rate": round(rbac_ok / max(1, rbac_tot), 4),
                "superseded_leak_cases": sup_leaks,
            }
        )

    # OKA-03 Version Diff verification across all multi-version docs
    diff_checks = []
    for dc in ("POL-TRN-001", "POL-COM-003", "SOP-WHS-001", "SOP-ADM-001"):
        d_res = oka.compare_versions_and_impact(doc_code=dc)
        diff_checks.append(
            {
                "doc_code": dc,
                "version_a": d_res["version_a"],
                "version_b": d_res["version_b"],
                "added_count": len(d_res["added_lines"]),
                "removed_count": len(d_res["removed_lines"]),
                "impacted_srs_count": len(d_res["impact_draft"]["srs_and_rule_refs"]),
                "impacted_docs_count": len(d_res["impact_draft"]["impacted_documents"]),
            }
        )

    # Sweep BM25 b & overlap threshold
    oka_sweep = []
    qa_only = [c for c in cases if c["kind"] in {"QA", "ABSTAIN"}]
    for ov_thr in (0.25, 0.35, 0.40, 0.45, 0.55):
        hits = tot_qa = abst_ok = tot_ood = 0
        for c in qa_only:
            out = rag.retrieve(query=c["query"], user_roles=[c["actor_role"]], top_k=5, min_overlap=ov_thr, enable_abstention=True)
            if c["kind"] == "QA":
                tot_qa += 1
                if not out["abstained"] and (set(c["expected_doc_codes"]) & {r["doc_code"] for r in out["results"]}):
                    hits += 1
            else:
                tot_ood += 1
                if out["abstained"]:
                    abst_ok += 1
        oka_sweep.append({"min_overlap": ov_thr, "qa_valid_recall": round(hits / max(1, tot_qa), 4), "ood_abstention": round(abst_ok / max(1, tot_ood), 4)})
    pd.DataFrame(oka_sweep).to_csv(SWEEPS_DIR / "stage2_oka_bm25_and_overlap_sweep.csv", index=False)

    return {"ablation": ablation, "oka03_version_diffs": diff_checks, "oka_sweep": oka_sweep}


def bench_idp() -> dict:
    manifest = json.loads((DATASETS_DIR / "idp_documents_eval" / "manifest.json").read_text(encoding="utf-8"))
    docs = manifest["documents"]

    # Extract REAL text from ALL 120 docs (Digital PDF via pypdf, Scanned PDF via pymupdf+OCR, PNG/JPG via CV+Tesseract)
    def _extract_one(d: dict) -> tuple[dict, str, dict, float]:
        fpath = DATASETS_DIR / d["file_rel_path"]
        t0 = time.perf_counter()
        txt, meta = extract_text_safely(fpath.name, fpath.read_bytes())
        return d, txt, meta, (time.perf_counter() - t0) * 1000.0

    with ThreadPoolExecutor(max_workers=4) as pool:
        raw_results = list(pool.map(_extract_one, docs))

    readable = [
        (d, txt, meta, ms)
        for d, txt, meta, ms in raw_results
        if not d.get("is_blurry_extreme") and not meta.get("is_blurry") and len(txt.strip()) >= 20
    ]
    blurry_items = [(d, txt, meta, ms) for d, txt, meta, ms in raw_results if d.get("is_blurry_extreme")]

    texts = [fold_for_matching(txt).lower() for _, txt, _, _ in readable]
    labels = [d["expected_doc_type"] for d, _, _, _ in readable]

    X_tr, X_te, y_tr, y_te = train_test_split(texts, labels, test_size=0.30, random_state=42, stratify=labels)
    idp_clfs = {
        "DummyMostFreq": DummyClassifier(strategy="most_frequent"),
        "ComplementNB": ComplementNB(alpha=0.5),
        "LogReg(C=2.0)": LogisticRegression(C=2.0, max_iter=1000, random_state=42),
        "LinearSVC(Calib)": CalibratedClassifierCV(LinearSVC(C=1.0, random_state=42), cv=3),
    }
    idp_peer = []
    selected_idp_name = "LogReg(C=2.0)"
    selected_idp_pipe = None
    for name, clf in idp_clfs.items():
        pipe = Pipeline([("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, min_df=2)), ("clf", clf)])
        pipe.fit(X_tr, y_tr)
        pred = pipe.predict(X_te)
        f1 = float(f1_score(y_te, pred, average="macro", zero_division=0))
        acc = float(accuracy_score(y_te, pred))
        idp_peer.append({"model": name, "test_macro_f1": round(f1, 4), "test_accuracy": round(acc, 4)})
        if name == selected_idp_name:
            selected_idp_pipe = pipe

    assert selected_idp_pipe is not None
    # Explicitly save evaluated LogReg(C=2.0) pipeline to keep artifact & docs 100% consistent
    joblib.dump(selected_idp_pipe, MODELS_DIR / "idp_doc_classifier.joblib")
    reset_idp_service()
    idp_rt = IDPService()

    # Run end-to-end classify_and_extract across all 120 real documents
    def _eval_one(d: dict) -> tuple[dict, dict, float]:
        fpath = DATASETS_DIR / d["file_rel_path"]
        t0 = time.perf_counter()
        out = idp_rt.classify_and_extract(filename=fpath.name, file_bytes=fpath.read_bytes())
        return d, out, (time.perf_counter() - t0) * 1000.0

    with ThreadPoolExecutor(max_workers=4) as pool:
        e2e_results = list(pool.map(_eval_one, docs))

    def _agg_metrics(subset: list[tuple[dict, dict, float]]) -> dict:
        if not subset:
            return {"count": 0, "doc_type": 0.0, "order_code": 0.0, "date": 0.0, "amount_vnd": 0.0, "quantity": 0.0, "plate": 0.0}
        ec = ed = ea = eq = nq = ep = edt = 0
        lats = []
        ocr_confs = []
        for d, out, ms in subset:
            lats.append(ms)
            ocr_confs.append(float(out.get("source_meta", {}).get("ocr_mean_conf", 1.0)))
            f = out["fields"]
            if out["doc_type"] == d["expected_doc_type"]:
                edt += 1
            if f["order_code"]["value"] == d["expected_order_code"]:
                ec += 1
            if f["date"]["value"] == d["expected_date"]:
                ed += 1
            if f["amount_vnd"]["value"] == d["expected_amount_vnd"]:
                ea += 1
            if f["plate"]["value"] == d.get("expected_plate"):
                ep += 1
            if d["expected_qty"] is not None:
                nq += 1
                if f["quantity"]["value"] == d["expected_qty"]:
                    eq += 1
        n = len(subset)
        return {
            "count": n,
            "doc_type": round(edt / n, 4),
            "order_code": round(ec / n, 4),
            "date": round(ed / n, 4),
            "amount_vnd": round(ea / n, 4),
            "quantity": round(eq / max(1, nq), 4),
            "plate": round(ep / n, 4),
            "mean_ocr_conf": round(float(np.mean(ocr_confs)), 4),
            "mean_latency_ms": round(float(np.mean(lats)), 1),
        }

    readable_e2e = [(d, out, ms) for d, out, ms in e2e_results if not d.get("is_blurry_extreme")]
    pdf_e2e = [(d, out, ms) for d, out, ms in readable_e2e if d["file_rel_path"].endswith(".pdf")]
    img_e2e = [(d, out, ms) for d, out, ms in readable_e2e if not d["file_rel_path"].endswith(".pdf")]
    blurry_e2e = [(d, out, ms) for d, out, ms in e2e_results if d.get("is_blurry_extreme")]

    by_media_kind = {}
    for mk in ("DIGITAL_PDF", "SCANNED_PDF", "CLEAN_IMAGE", "CAMERA_NOISY_IMAGE"):
        sub = [(d, out, ms) for d, out, ms in readable_e2e if d.get("media_kind") == mk]
        by_media_kind[mk] = _agg_metrics(sub)

    blur_flagged = sum(1 for _, out, _ in blurry_e2e if out.get("requires_human_review") and out.get("doc_type") == "UNKNOWN")

    # IDP-02 completeness & mismatch across all 116 readable documents (PDF + Scanned PDF + PNG/JPG)
    blk_tp = blk_fp = blk_fn = blk_tn = 0
    for d, out, _ in readable_e2e:
        chk = idp_rt.check_completeness_and_consistency(extracted_doc=out, order_snapshot=d["expected_order_snapshot"])
        expected_block = bool(d["has_missing_required"] or d["has_mismatch"])
        got_block = not chk["ready_to_confirm"]
        if expected_block and got_block:
            blk_tp += 1
        elif expected_block and not got_block:
            blk_fn += 1
        elif not expected_block and got_block:
            blk_fp += 1
        else:
            blk_tn += 1

    # Evaluate IDP-03 checklists (50 cases) & IDP-04 summaries (50 cases)
    chk_ok = sum(
        1
        for ch in manifest["checklists"]
        if idp_rt.verify_workflow_checklist(
            service_type=ch["service_type"], status=ch["status"], order_code=ch["order_code"], attached_docs=ch["present_docs"]
        )["sufficient_for_review"] == ch["expected_complete"]
    )
    sum_ok = 0
    for sm in manifest["summaries"]:
        s_out = idp_rt.summarize_document_or_incident(source_text=sm["source_text"], doc_code=sm["order_code"])
        if s_out["legal_liability_ruled_out"] and sm["order_code"] in s_out["summary_text"] and len(s_out["grounded_numbers"]) >= 1:
            sum_ok += 1

    # Threshold sweep using cached extracted OCR/PDF outputs on mixed 24-doc sample (all 4 media kinds)
    sweep_sample = []
    for mk in ("DIGITAL_PDF", "SCANNED_PDF", "CLEAN_IMAGE", "CAMERA_NOISY_IMAGE"):
        sweep_sample.extend([r for r in readable if r[0].get("media_kind") == mk][:6])
    sweep_idp = []
    for thr in (0.50, 0.65, 0.72, 0.85, 0.95):
        accepted = correct_acc = 0
        for d, txt, meta, _ in sweep_sample:
            flds = extract_realistic_fields(raw_text=txt, doc_type=d["expected_doc_type"], source_meta=meta, conf_threshold=thr)
            if flds["order_code"]["value"] is not None:
                accepted += 1
                if flds["order_code"]["value"] == d["expected_order_code"]:
                    correct_acc += 1
        n_sw = max(1, len(sweep_sample))
        sweep_idp.append({"conf_threshold": thr, "auto_accept_rate": round(accepted / n_sw, 4), "accepted_exact_acc": round(correct_acc / max(1, accepted), 4)})
    pd.DataFrame(sweep_idp).to_csv(SWEEPS_DIR / "stage2_idp_conf_threshold_sweep.csv", index=False)

    return {
        "idp01_selected_model": selected_idp_name,
        "idp01_classifier_peer": idp_peer,
        "idp01_pdf_exact_match": _agg_metrics(pdf_e2e),
        "idp01_image_ocr_exact_match": _agg_metrics(img_e2e),
        "idp01_overall_exact_match": _agg_metrics(readable_e2e),
        "idp01_by_media_kind": by_media_kind,
        "idp01_blurry_gate_recall": round(blur_flagged / max(1, len(blurry_e2e)), 4),
        "idp01_blurry_count": len(blurry_e2e),
        "idp02_blocking_recall": round(blk_tp / max(1, blk_tp + blk_fn), 4),
        "idp02_false_positive_rate": round(blk_fp / max(1, blk_fp + blk_tn), 4),
        "idp03_checklist_accuracy": round(chk_ok / len(manifest["checklists"]), 4),
        "idp04_summary_grounding_rate": round(sum_ok / len(manifest["summaries"]), 4),
        "idp_sweep": sweep_idp,
    }


def make_charts(res: dict) -> None:
    # 1. SRI benchmarks
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.3))
    s2 = res["sri"]["sri02_peer"]
    ax1.bar([x["method"] for x in s2], [x["precision_at_5_hit"] for x in s2], color=[PALETTE["info"], PALETTE["warn"], PALETTE["accent"]], width=0.52)
    ax1.set_title("SRI-02: Tỷ lệ khớp Top-5 khách hàng trùng", fontweight="bold")
    ax1.set_ylim(0, 1.15)
    for idx, x in enumerate(s2):
        ax1.text(idx, x["precision_at_5_hit"] + 0.03, f"{x['precision_at_5_hit']:.2%}", ha="center", fontsize=9)

    s3 = res["sri"]["sri03_service_peer"]
    ax2.barh([x["model"] for x in s3][::-1], [x["test_macro_f1"] for x in s3][::-1], color=PALETTE["ok"], height=0.55)
    ax2.axvline(0.85, color=PALETTE["accent"], linestyle="--", linewidth=1.5, label="Ngưỡng nghiệm thu 0.85")
    ax2.set_title("SRI-03: Phân loại Dịch vụ (Test Macro F1)", fontweight="bold")
    ax2.set_xlim(0, 1.15)
    ax2.legend()
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "stage2_sri_benchmarks.png", dpi=150)
    plt.close(fig)

    # 2. OKA 4-Way Ablation
    ab = res["oka"]["ablation"]
    fig, ax = plt.subplots(figsize=(10.5, 4.5))
    x = np.arange(len(ab))
    w = 0.25
    ax.bar(x - w, [r["qa_recall_at_5"] for r in ab], width=w, label="QA Recall@5", color=PALETTE["info"])
    ax.bar(x, [r["version_conflict_acc"] for r in ab], width=w, label="Version Conflict Acc", color=PALETTE["ok"])
    ax.bar(x + w, [r["ood_abstention_acc"] for r in ab], width=w, label="OOD Abstention Acc", color=PALETTE["accent"])
    ax.set_xticks(x)
    ax.set_xticklabels([r["config"] for r in ab], rotation=12, ha="right", fontsize=8.5)
    ax.set_ylim(0, 1.18)
    ax.set_title("OKA: Đối Chứng 4 Cấu Hình Retrieval & Tuân Thủ ACTIVE / RBAC (84 Ca)", fontweight="bold")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.45)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "stage2_oka_4way_ablation.png", dpi=150)
    plt.close(fig)

    # 3. IDP Benchmarks
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.3))
    ip = res["idp"]["idp01_classifier_peer"]
    ax1.bar([r["model"] for r in ip], [r["test_macro_f1"] for r in ip], color=[PALETTE["info"], PALETTE["warn"], PALETTE["ok"], PALETTE["accent"]], width=0.50)
    ax1.axhline(0.95, color=PALETTE["accent"], linestyle="--", linewidth=1.4, label="Mục tiêu F1 >= 0.95")
    ax1.set_title("IDP-01: Phân Loại Chứng Từ (Test Macro F1)", fontsize=10.5, fontweight="bold")
    ax1.tick_params(axis="x", labelsize=8.3)
    ax1.set_ylim(0, 1.15)
    ax1.legend()

    idp_metrics = [
        ("PDF Code", res["idp"]["idp01_pdf_exact_match"]["order_code"]),
        ("Img OCR Code", res["idp"]["idp01_image_ocr_exact_match"]["order_code"]),
        ("Img OCR Date", res["idp"]["idp01_image_ocr_exact_match"]["date"]),
        ("Img OCR Amt", res["idp"]["idp01_image_ocr_exact_match"]["amount_vnd"]),
        ("Img OCR Qty", res["idp"]["idp01_image_ocr_exact_match"]["quantity"]),
        ("Blurry Gate", res["idp"]["idp01_blurry_gate_recall"]),
        ("IDP-02 Recall", res["idp"]["idp02_blocking_recall"]),
        ("IDP-03 Check", res["idp"]["idp03_checklist_accuracy"]),
        ("IDP-04 Sum", res["idp"]["idp04_summary_grounding_rate"]),
    ]
    ax2.barh([m[0] for m in idp_metrics][::-1], [m[1] for m in idp_metrics][::-1], color=PALETTE["info"], height=0.58)
    ax2.set_xlim(0, 1.15)
    ax2.tick_params(axis="y", labelsize=8.6)
    ax2.set_title("IDP-01..04: PDF/Scan & Ảnh OCR Trích Xuất", fontsize=10.5, fontweight="bold")
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "stage2_idp_benchmarks.png", dpi=150)
    plt.close(fig)

    # 4. Sweeps Summary
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(12.2, 3.8))
    sw1 = res["sri"]["sri02_sweep"]
    ax1.plot([r["threshold"] for r in sw1], [r["f1"] for r in sw1], marker="o", color=PALETTE["accent"])
    ax1.set_title("Sweep Ngưỡng SRI-02 (No Phone)", fontsize=9.5, fontweight="bold")
    ax1.set_xlabel("Threshold")
    ax1.set_ylabel("F1")
    ax1.grid(True, linestyle="--", alpha=0.45)

    sw2 = res["sri"]["sri03_c_sweep"]
    ax2.plot([r["C"] for r in sw2], [r["test_macro_f1"] for r in sw2], marker="s", color=PALETTE["ok"], label="Test")
    ax2.plot([r["C"] for r in sw2], [r["cv_macro_f1"] for r in sw2], marker="^", color=PALETTE["info"], label="CV")
    ax2.set_xscale("log")
    ax2.set_title("Sweep LogReg C (SRI-03)", fontsize=9.5, fontweight="bold")
    ax2.set_xlabel("C (log)")
    ax2.legend(fontsize=8)
    ax2.grid(True, linestyle="--", alpha=0.45)

    sw3 = res["oka"]["oka_sweep"]
    ax3.plot([r["min_overlap"] for r in sw3], [r["qa_valid_recall"] for r in sw3], marker="o", color=PALETTE["info"], label="QA Recall")
    ax3.plot([r["min_overlap"] for r in sw3], [r["ood_abstention"] for r in sw3], marker="s", color=PALETTE["accent"], label="OOD Abstain")
    ax3.set_title("Sweep Overlap Ngưỡng OKA-01", fontsize=9.5, fontweight="bold")
    ax3.set_xlabel("min_substantive_overlap")
    ax3.legend(fontsize=8)
    ax3.grid(True, linestyle="--", alpha=0.45)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "stage2_param_sweeps.png", dpi=150)
    plt.close(fig)


def main() -> None:
    report = {"sri": bench_sri(), "oka": bench_oka(), "idp": bench_idp()}
    (EVAL_DIR / "stage2_sri_oka_idp_eval.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    make_charts(report)
    print(json.dumps({"sri03_peer": report["sri"]["sri03_service_peer"], "oka_ablation": report["oka"]["ablation"], "idp01_peer": report["idp"]["idp01_classifier_peer"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
