"""Chặng 5 Live Decoupled 2-Service E2E Verification (:8000 Web <-> :8001 AI), RBAC Matrix, Kill Switch & Latency Chart."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

import httpx
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AI_DIR = Path(__file__).resolve().parents[1]
if str(AI_DIR) not in sys.path:
    sys.path.insert(0, str(AI_DIR))

from app.config import CHARTS_DIR, EVAL_DIR

WEB_URL = os.getenv("E2E_WEB_URL", "http://127.0.0.1:8000")
AI_URL = os.getenv("E2E_AI_URL", "http://127.0.0.1:8001")

PALETTE = {"bg": "#f6f5f2", "ink": "#1c1d1f", "accent": "#b84815", "ok": "#156644", "info": "#1b4358", "warn": "#b45309", "grid": "#dcdad4"}
plt.rcParams.update({"figure.facecolor": PALETTE["bg"], "axes.facecolor": "#ffffff", "axes.edgecolor": PALETTE["grid"], "font.sans-serif": ["DejaVu Sans", "Arial"]})

ACCOUNTS = {
    "ADM": ("admin", "Admin@12345"),
    "MGR": ("manager", "Manager@123"),
    "SAL": ("sales01", "Sales@12345"),
    "DSP": ("dispatch01", "Dispatch@123"),
    "WHS": ("warehouse01", "Warehouse@123"),
    "FIN": ("finance01", "Finance@123"),
}


def run_e2e() -> dict:
    tokens: dict[str, str] = {}
    checks: list[dict] = []

    with httpx.Client(timeout=15.0) as client:
        # 1. Public Web & AI Health
        r_pub = client.get(f"{WEB_URL}/api/v1/public/contents")
        checks.append({"name": "web_public_contents", "role": "ANON", "expected": 200, "actual": r_pub.status_code, "ms": round(r_pub.elapsed.total_seconds() * 1000, 2)})
        assert r_pub.status_code == 200

        r_h = client.get(f"{AI_URL}/ai/v1/health")
        r_r = client.get(f"{AI_URL}/ai/v1/ready")
        checks.append({"name": "ai_health", "role": "ANON", "expected": 200, "actual": r_h.status_code, "ms": round(r_h.elapsed.total_seconds() * 1000, 2)})
        assert r_h.status_code == 200 and r_r.json().get("ready") is True

        # 2. Authenticate all 6 internal accounts via Stage 1 Web API (:8000)
        for role, (username, password) in ACCOUNTS.items():
            r_login = client.post(f"{WEB_URL}/api/v1/auth/login", json={"username": username, "password": password})
            assert r_login.status_code == 200, f"Login failed for {role}: {r_login.text}"
            tokens[role] = r_login.json()["access_token"]

        def _call(name: str, role: str, method: str, path: str, *, json_body: dict | None = None, headers: dict | None = None, expected: int = 200):
            hdr = {"Authorization": f"Bearer {tokens[role]}", **(headers or {})}
            t0 = time.perf_counter()
            resp = client.request(method, f"{AI_URL}{path}", json=json_body, headers=hdr)
            ms = round((time.perf_counter() - t0) * 1000.0, 2)
            passed = resp.status_code == expected
            checks.append({"name": name, "role": role, "path": path, "expected": expected, "actual": resp.status_code, "passed": passed, "ms": ms})
            assert passed, f"{name} ({role} -> {path}) expected {expected}, got {resp.status_code}: {resp.text[:300]}"
            return resp.json()

        # 3. SAL flows: SRI-01..05, Copilot OKA-01, WAA-04 Pending Action
        sri = _call("sri_process_10digit", "SAL", "POST", "/ai/v1/sri/process", json_body={"raw_text": "Khách An Phát 0912345678 cần vận chuyển 1200 kg từ Hà Nội đến Hải Phòng ngày 20/12/2026"})
        assert sri["service_type"] == "TRANSPORT"
        _call("copilot_oka01", "SAL", "POST", "/ai/v1/copilot", json_body={"query": "Quy định giao hàng POD POL-TRN-001"})
        w4 = _call("waa04_create_pending", "SAL", "POST", "/ai/v1/waa/execute", json_body={"workflow_code": "WAA-04", "payload": {"order_code": "ORD-2026-0001", "current_status": "IN_TRANSIT", "requested_action": "CANCEL_ORDER", "next_booking_gap_minutes": 45}})
        pa_id = w4["pending_action"]["action_id"]
        _call("waa04_sal_self_approve_denied", "SAL", "POST", f"/ai/v1/pending-actions/{pa_id}/decision", json_body={"decision": "APPROVE"}, expected=403)

        # 4. DSP flows: PAD-01, PAD-02, WAA-02, blocked PAD-03
        _call("pad01_delay", "DSP", "POST", "/ai/v1/pad/delay-risk", json_body={"payload": {"service_type": "TRANSPORT", "vehicle_type": "TRUCK_2T", "estimated_distance_km": 120, "weight_kg": 1500, "capacity_utilization_ratio": 0.9, "next_booking_gap_minutes": 45, "planned_start_hour": 17}})
        _call("pad02_demand", "DSP", "POST", "/ai/v1/pad/fleet-demand", json_body={"horizon_weeks": 1, "items": [{"vehicle_type": "TRUCK_2T", "demand_lag_1": 10, "demand_lag_2": 9, "rolling_mean_4": 10.0, "month": 11, "week_of_year": 48, "is_peak_season": 1}]})
        _call("pad03_dsp_forbidden", "DSP", "POST", "/ai/v1/pad/overdue-risk", json_body={"payload": {"quoted_total_vnd": 10_000_000}}, expected=403)
        _call("waa02_safety_incident", "DSP", "POST", "/ai/v1/waa/execute", json_body={"workflow_code": "WAA-02", "payload": {"raw_text": "Xe gặp tai nạn nhẹ không có người bị thương nặng", "order_code": "ORD-2026-0001"}})

        # 5. WHS & FIN flows
        _call("pad04_whs_anomaly", "WHS", "POST", "/ai/v1/pad/warehouse-anomaly", json_body={"payload": {"variance_ratio": 0.42, "quantity_delta": -20, "stock_before": 50}})
        _call("pad03_whs_forbidden", "WHS", "POST", "/ai/v1/pad/overdue-risk", json_body={"payload": {"quoted_total_vnd": 10_000_000}}, expected=403)
        _call("pad03_fin_overdue", "FIN", "POST", "/ai/v1/pad/overdue-risk", json_body={"payload": {"service_type": "TRANSPORT", "customer_type": "COMPANY", "quoted_total_vnd": 12_000_000, "due_term_days": 5, "customer_prior_overdue_count": 2}})
        _call("maa01_nlq_fin_live", "FIN", "POST", "/ai/v1/maa/nlq", json_body={"query": "Khoản phải thu nào quá hạn thanh toán hiện nay?"})

        # 6. MGR flows: Approve pending action, WAA-05 Idempotent, OKA-03/04, PAD-05, MAA-02..05, Feedback
        pa_dec = _call("waa04_mgr_approve", "MGR", "POST", f"/ai/v1/pending-actions/{pa_id}/decision", json_body={"decision": "APPROVE", "reason": "Live E2E Verify"})
        assert pa_dec["status"] == "CONFIRMED" and pa_dec["executed_on_web"] is False

        w5_key = f"e2e-w5-{int(time.time())}"
        r_w5a = _call("waa05_eod_exec", "MGR", "POST", "/ai/v1/waa/execute", json_body={"workflow_code": "WAA-05", "payload": {"business_date": "2026-11-28"}}, headers={"Idempotency-Key": w5_key})
        r_w5b = _call("waa05_eod_replay", "MGR", "POST", "/ai/v1/waa/execute", json_body={"workflow_code": "WAA-05", "payload": {"business_date": "2026-11-28"}}, headers={"Idempotency-Key": w5_key})
        assert r_w5a["idempotency_status"] == "EXECUTED" and r_w5b["idempotency_status"] == "REPLAYED"

        _call("oka03_version_diff", "MGR", "POST", "/ai/v1/oka/version-diff", json_body={"doc_code": "POL-TRN-001"})
        _call("oka04_context_order", "MGR", "POST", "/ai/v1/oka/context-advise", json_body={"entity_type": "ORDER", "entity_id": 1})
        _call("pad05_composite_live", "MGR", "POST", "/ai/v1/pad/composite-scan")
        _call("maa02_morning_brief", "MGR", "POST", "/ai/v1/maa/morning-briefing")
        _call("maa04_clusters", "MGR", "GET", "/ai/v1/maa/clusters")
        _call("feedback_accept", "MGR", "POST", "/ai/v1/feedback", json_body={"trace_id": w4["trace_id"], "use_case": "WAA-04", "decision": "ACCEPT"})

        # 7. ADM NEG-21 Isolation + RAG Reindex + Kill Switch (restore to enabled=True!)
        _call("adm_oka_qa_allowed", "ADM", "POST", "/ai/v1/oka/qa", json_body={"query": "Quy định phân quyền ADM-01"})
        reidx = _call("adm_rag_reindex_live", "ADM", "POST", "/ai/v1/rag/reindex")
        assert reidx["source"] == "web_api_live"
        _call("adm_ai_ops_allowed", "ADM", "GET", "/ai/v1/maa/ai-ops")
        _call("adm_pad01_neg21_denied", "ADM", "POST", "/ai/v1/pad/delay-risk", json_body={"payload": {}}, expected=403)
        _call("adm_pad03_neg21_denied", "ADM", "POST", "/ai/v1/pad/overdue-risk", json_body={"payload": {}}, expected=403)
        _call("adm_maa01_neg21_denied", "ADM", "POST", "/ai/v1/maa/nlq", json_body={"query": "Tổng công nợ"}, expected=403)
        _call("adm_maa04_neg21_denied", "ADM", "GET", "/ai/v1/maa/clusters", expected=403)
        _call("adm_oka04_neg21_denied", "ADM", "POST", "/ai/v1/oka/context-advise", json_body={"entity_type": "ORDER", "entity_id": 1}, expected=403)

        # Live Kill Switch check without interrupting Web (:8000)
        _call("adm_killswitch_disable_pad", "ADM", "PATCH", "/ai/v1/admin/flags/ENABLE_PAD", json_body={"enabled": False, "reason": "E2E Kill Switch Test"})
        try:
            _call("fin_pad03_during_killswitch", "FIN", "POST", "/ai/v1/pad/overdue-risk", json_body={"payload": {"quoted_total_vnd": 9_000_000}}, expected=503)
            r_web_ok = client.get(f"{WEB_URL}/api/v1/payments/receivables", headers={"Authorization": f"Bearer {tokens['FIN']}"})
            checks.append({"name": "web_fin_uninterrupted_during_killswitch", "role": "FIN", "expected": 200, "actual": r_web_ok.status_code, "passed": r_web_ok.status_code == 200, "ms": round(r_web_ok.elapsed.total_seconds() * 1000, 2)})
            assert r_web_ok.status_code == 200
        finally:
            _call("adm_killswitch_restore_pad", "ADM", "PATCH", "/ai/v1/admin/flags/ENABLE_PAD", json_body={"enabled": True, "reason": "Restore after E2E"})
        _call("pad03_fin_after_restore", "FIN", "POST", "/ai/v1/pad/overdue-risk", json_body={"payload": {"quoted_total_vnd": 9_000_000}}, expected=200)

        ai_ops_final = _call("maa05_final_telemetry", "ADM", "GET", "/ai/v1/maa/ai-ops")

    ms_vals = [c["ms"] for c in checks]
    summary = {
        "total_checks": len(checks),
        "passed_checks": sum(1 for c in checks if c.get("passed", True)),
        "pass_rate": round(sum(1 for c in checks if c.get("passed", True)) / len(checks), 4),
        "latency_p50_ms": round(float(np.percentile(ms_vals, 50)), 2),
        "latency_p95_ms": round(float(np.percentile(ms_vals, 95)), 2),
        "latency_max_ms": round(float(max(ms_vals)), 2),
        "ai_nfr_03_p95_under_8s": float(np.percentile(ms_vals, 95)) <= 8000.0,
        "ai_ops_snapshot": ai_ops_final,
        "checks": checks,
    }
    (EVAL_DIR / "stage5_integration_e2e.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    # Chart: E2E Latency & Compliance summary
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.4))
    ai_checks = [c for c in checks if c.get("path")]
    top_lat = sorted(ai_checks, key=lambda x: x["ms"], reverse=True)[:10]
    ax1.barh([x["name"] for x in top_lat][::-1], [x["ms"] for x in top_lat][::-1], color=PALETTE["info"], height=0.58)
    ax1.axvline(8000.0, color=PALETTE["accent"], linestyle="--", linewidth=1.4, label="AI-NFR-03 Ngưỡng 8000ms")
    ax1.set_title(f"Stage 5 Live E2E Latency (p95={summary['latency_p95_ms']}ms)", fontweight="bold")
    ax1.set_xlabel("Thời gian phản hồi (ms)")
    ax1.legend()

    cats = ["Tổng Pass E2E", "ADM NEG-21 (5/5)", "Kill Switch + Web UP", "Idempotent Replay"]
    vals = [summary["pass_rate"], 1.0, 1.0, 1.0]
    ax2.bar(cats, vals, color=[PALETTE["ok"], PALETTE["accent"], PALETTE["info"], PALETTE["warn"]], width=0.52)
    ax2.set_ylim(0, 1.15)
    ax2.set_title("Tỷ Lệ Tuân Thủ Tách 2 Dịch Vụ (:8000 ↔ :8001)", fontweight="bold")
    for idx, v in enumerate(vals):
        ax2.text(idx, v + 0.03, f"{v:.0%}", ha="center", fontsize=9)
    ax2.tick_params(axis="x", labelsize=8)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "stage5_integration_latency_and_compliance.png", dpi=150)
    plt.close(fig)

    print(json.dumps({k: v for k, v in summary.items() if k != "checks"}, ensure_ascii=False, indent=2))
    return summary


if __name__ == "__main__":
    run_e2e()
