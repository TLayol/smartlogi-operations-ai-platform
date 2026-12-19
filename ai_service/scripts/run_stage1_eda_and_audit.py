"""Chặng 1 Dataset Audit & EDA Plots (`stage1_dataset_audit.json` + 3 PNG charts)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

AI_DIR = Path(__file__).resolve().parents[1]
if str(AI_DIR) not in sys.path:
    sys.path.insert(0, str(AI_DIR))

from app.config import CHARTS_DIR, DATASETS_DIR, EVAL_DIR

PALETTE = {
    "bg": "#f6f5f2",
    "ink": "#1c1d1f",
    "muted": "#54565a",
    "accent": "#b84815",
    "ok": "#156644",
    "info": "#1b4358",
    "warn": "#b45309",
    "grid": "#dcdad4",
}

plt.rcParams.update({
    "figure.facecolor": PALETTE["bg"],
    "axes.facecolor": "#ffffff",
    "axes.edgecolor": PALETTE["grid"],
    "axes.labelcolor": PALETTE["ink"],
    "xtick.color": PALETTE["ink"],
    "ytick.color": PALETTE["ink"],
    "text.color": PALETTE["ink"],
    "font.sans-serif": ["DejaVu Sans", "Arial"],
})


def main() -> None:
    ops = pd.read_csv(DATASETS_DIR / "historical_operations.csv")
    pay = pd.read_csv(DATASETS_DIR / "historical_payments.csv")
    whs = pd.read_csv(DATASETS_DIR / "historical_warehouse_adjustments.csv")
    cus = pd.read_csv(DATASETS_DIR / "historical_customers.csv")

    sri = json.loads((DATASETS_DIR / "sri_requests_eval.json").read_text(encoding="utf-8"))
    oka = json.loads((DATASETS_DIR / "oka_qa_eval.json").read_text(encoding="utf-8"))
    idp = json.loads((DATASETS_DIR / "idp_documents_eval" / "manifest.json").read_text(encoding="utf-8"))
    inc = json.loads((DATASETS_DIR / "incidents_complaints_eval.json").read_text(encoding="utf-8"))
    nlq = json.loads((DATASETS_DIR / "maa_nlq_eval.json").read_text(encoding="utf-8"))

    # Verify excluded files from old scope are truly absent
    excluded_present = (DATASETS_DIR / "historical_quotes_orders.csv").exists()

    ops_dt = pd.to_datetime(ops["committed_start_at"], errors="coerce")
    pay_dt = pd.to_datetime(pay["payment_due_date"], errors="coerce")
    pay_active = pay[pay["order_status"] != "CANCELLED"].copy()
    whs_adj = whs[whs["doc_type"] == "ADJUSTMENT"].copy()

    audit = {
        "stage2_scope_clean": not excluded_present,
        "historical_tables": {
            "historical_customers.csv": {"rows": int(len(cus))},
            "historical_operations.csv": {
                "rows": int(len(ops)),
                "delay_positive_rate": round(float(ops["is_delayed_vs_committed"].mean()), 4),
                "date_min": str(ops_dt.min().date()),
                "date_max": str(ops_dt.max().date()),
            },
            "historical_payments.csv": {
                "rows": int(len(pay)),
                "non_cancelled_rows": int(len(pay_active)),
                "overdue_positive_rate": round(float(pay_active["is_overdue_payment"].mean()), 4),
                "date_min": str(pay_dt.min().date()),
                "date_max": str(pay_dt.max().date()),
            },
            "historical_warehouse_adjustments.csv": {
                "rows": int(len(whs)),
                "adjustment_rows": int(len(whs_adj)),
                "anomaly_positive_rate": round(float(whs_adj["is_whs_anomaly_ground_truth"].mean()), 4),
            },
        },
        "stage2_eval_sets": {
            "sri_requests_eval.json": len(sri),
            "oka_qa_eval.json": len(oka),
            "idp_documents_eval": len(idp["documents"]),
            "idp_checklists": len(idp["checklists"]),
            "idp_summaries": len(idp["summaries"]),
            "incidents_complaints_eval.json": len(inc),
            "maa_nlq_eval.json": len(nlq),
        },
    }
    (EVAL_DIR / "stage1_dataset_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")

    # Chart 1: Stage 2 Dataset Inventory (Historical + Eval Sets)
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    labels = [
        "historical_payments", "historical_operations", "historical_whs",
        "historical_customers", "sri_requests", "idp_documents", "oka_qa", "maa_nlq", "incidents"
    ]
    counts = [len(pay), len(ops), len(whs), len(cus), len(sri), len(idp["documents"]), len(oka), len(nlq), len(inc)]
    colors = [PALETTE["info"]] * 4 + [PALETTE["accent"]] * 5
    bars = ax.barh(labels[::-1], counts[::-1], color=colors[::-1], height=0.62)
    for bar, v in zip(bars, counts[::-1]):
        ax.text(v + 25, bar.get_y() + bar.get_height() / 2, f"{v}", va="center", fontsize=9)
    ax.set_title("Chặng 1 — Tổng Quan Tập Dữ Liệu Stage 2 (Historical ML + Eval Sets)", fontsize=12, fontweight="bold")
    ax.set_xlabel("Số bản ghi / ca kiểm thử")
    ax.set_xlim(0, max(counts) * 1.15)
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "stage1_dataset_inventory.png", dpi=150)
    plt.close(fig)

    # Chart 2: Imbalance Rates for PAD-01, PAD-03, PAD-04
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 3.8))
    specs = [
        (axes[0], "PAD-01 Delay (Ops)", ops["is_delayed_vs_committed"].value_counts().sort_index(), ["Đúng giờ (0)", "Trễ (1)"]),
        (axes[1], "PAD-03 Overdue (Payments)", pay_active["is_overdue_payment"].value_counts().sort_index(), ["Đúng hạn (0)", "Quá hạn (1)"]),
        (axes[2], "PAD-04 WHS Adjustment Anomaly", whs_adj["is_whs_anomaly_ground_truth"].value_counts().sort_index(), ["Bình thường (0)", "Bất thường (1)"]),
    ]
    for ax_i, title, vc, tick_labels in specs:
        vals = [int(vc.get(0, 0)), int(vc.get(1, 0))]
        total = max(1, sum(vals))
        b = ax_i.bar(tick_labels, vals, color=[PALETTE["info"], PALETTE["accent"]], width=0.55)
        for rect, val in zip(b, vals):
            ax_i.text(rect.get_x() + rect.get_width() / 2, val + total * 0.02, f"{val}\n({val/total*100:.1f}%)", ha="center", va="bottom", fontsize=8.5)
        ax_i.set_title(title, fontsize=10, fontweight="bold")
        ax_i.set_ylim(0, max(vals) * 1.24)
        ax_i.grid(axis="y", linestyle="--", alpha=0.45)
    fig.suptitle("Chặng 1 — Phân Bố Nhãn & Mức Mất Cân Bằng Cho Mô Hình Dự Báo PAD", fontsize=12, fontweight="bold")
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "stage1_class_distributions.png", dpi=150)
    plt.close(fig)

    # Chart 3: Chronological Distribution Ready for Time-Based Backtest
    fig, ax = plt.subplots(figsize=(9.5, 4.2))
    ops_monthly = ops_dt.dt.to_period("M").value_counts().sort_index()
    pay_monthly = pay_dt.dt.to_period("M").value_counts().sort_index()
    all_months = sorted(set(ops_monthly.index.astype(str)) | set(pay_monthly.index.astype(str)))
    x = range(len(all_months))
    y_ops = [int(ops_monthly.get(pd.Period(m, freq="M"), 0)) for m in all_months]
    y_pay = [int(pay_monthly.get(pd.Period(m, freq="M"), 0)) for m in all_months]
    ax.plot(x, y_ops, marker="o", linewidth=2.2, color=PALETTE["accent"], label="Vận tải/Thuê xe (committed_start_at)")
    ax.plot(x, y_pay, marker="s", linewidth=2.2, color=PALETTE["ok"], label="Khoản phải thu (payment_due_date)")
    ax.set_xticks(list(x))
    ax.set_xticklabels(all_months, rotation=25)
    ax.set_title("Chặng 1 — Phân Bố Theo Thời Gian Phục Vụ Time-Based Split (Chống Rò Rỉ Tương Lai)", fontsize=11.5, fontweight="bold")
    ax.set_ylabel("Số bản ghi theo tháng")
    ax.legend()
    ax.grid(True, linestyle="--", alpha=0.45)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "stage1_chronological_timeline.png", dpi=150)
    plt.close(fig)

    print("Chặng 1 audit & charts written cleanly:", json.dumps(audit["stage2_eval_sets"], ensure_ascii=False))


if __name__ == "__main__":
    main()
