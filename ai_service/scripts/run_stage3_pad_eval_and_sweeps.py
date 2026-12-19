"""Chặng 3 Sweeps & Visualization Charts for PAD-01..04 (Chronological Splits, PR-AUC, WAPE, Dual-Guard)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import IsolationForest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import average_precision_score, f1_score, mean_absolute_error, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

AI_DIR = Path(__file__).resolve().parents[1]
if str(AI_DIR) not in sys.path:
    sys.path.insert(0, str(AI_DIR))

from app.config import CHARTS_DIR, DATASETS_DIR, EVAL_DIR, SWEEPS_DIR
from app.nlp_ml.offline_train_pad import _chronological_split, _wape, train_all_pad
from app.nlp_ml.pad_features import (
    LogisticsOpsFeaturizer,
    PAD01_RAW_COLUMNS,
    PAD02_RAW_COLUMNS,
    PAD03_RAW_COLUMNS,
    PAD04_RAW_COLUMNS,
    PaymentOverdueFeaturizer,
    WarehouseVarianceFeaturizer,
    build_weekly_fleet_demand_frame,
)

PALETTE = {"bg": "#f6f5f2", "ink": "#1c1d1f", "accent": "#b84815", "ok": "#156644", "info": "#1b4358", "warn": "#b45309", "grid": "#dcdad4"}
plt.rcParams.update({"figure.facecolor": PALETTE["bg"], "axes.facecolor": "#ffffff", "axes.edgecolor": PALETTE["grid"], "font.sans-serif": ["DejaVu Sans", "Arial"]})


def run_sweeps() -> dict[str, list[dict]]:
    ops = pd.read_csv(DATASETS_DIR / "historical_operations.csv")
    pay = pd.read_csv(DATASETS_DIR / "historical_payments.csv")
    whs = pd.read_csv(DATASETS_DIR / "historical_warehouse_adjustments.csv")

    # 1. PAD-01 C sweep (chronological 80/20)
    tr1, te1, _ = _chronological_split(ops, "committed_start_at", test_frac=0.20)
    X1_tr, y1_tr = tr1[PAD01_RAW_COLUMNS], tr1["is_delayed_vs_committed"].astype(int).to_numpy()
    X1_te, y1_te = te1[PAD01_RAW_COLUMNS], te1["is_delayed_vs_committed"].astype(int).to_numpy()
    num1 = ["estimated_distance_km", "weight_kg", "capacity_utilization_ratio", "is_tight_gap_br09", "inv_gap_hours", "committed_duration_hours", "customer_prior_late_rate", "is_rush_hour", "is_peak_season", "has_bulky_signal", "has_urgent_signal"]
    cat1 = ["service_type", "vehicle_type", "route_zone"]

    pad01_c = []
    for c_val in (0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0):
        pre = ColumnTransformer([("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num1), ("cat", OneHotEncoder(handle_unknown="ignore"), cat1), ("txt", TfidfVectorizer(max_features=40, ngram_range=(1, 2)), "ops_text")])
        pipe = Pipeline([("feat", LogisticsOpsFeaturizer()), ("pre", pre), ("m", LogisticRegression(C=c_val, class_weight="balanced", max_iter=1000, random_state=42))])
        pipe.fit(X1_tr, y1_tr)
        pr = pipe.predict_proba(X1_te)[:, 1]
        pad01_c.append({
            "C": c_val,
            "roc_auc": round(float(roc_auc_score(y1_te, pr)), 4),
            "pr_auc": round(float(average_precision_score(y1_te, pr)), 4),
            "recall_035": round(float(recall_score(y1_te, (pr >= 0.35).astype(int))), 4),
        })
    pd.DataFrame(pad01_c).to_csv(SWEEPS_DIR / "stage3_pad01_C_sweep.csv", index=False)

    # 2. PAD-02 Ridge alpha sweep
    weekly = build_weekly_fleet_demand_frame(ops)
    w_sorted = sorted(weekly["week_start"].unique())
    cutoff_w = w_sorted[max(1, int(round(len(w_sorted) * 0.75)))]
    tr2 = weekly[weekly["week_start"] < cutoff_w]
    te2 = weekly[weekly["week_start"] >= cutoff_w]
    num2 = ["demand_lag_1", "demand_lag_2", "rolling_mean_4", "is_peak_season"]
    pad02_alpha = []
    for alpha in (0.5, 1.0, 2.0, 5.0, 10.0, 15.0, 25.0, 50.0):
        pre2 = ColumnTransformer([("num", StandardScaler(), num2), ("cat", OneHotEncoder(handle_unknown="ignore"), ["vehicle_type"])])
        p2 = Pipeline([("pre", pre2), ("m", Ridge(alpha=alpha))])
        p2.fit(tr2[PAD02_RAW_COLUMNS], tr2["target_vehicles"].to_numpy(dtype=float))
        pred2 = np.maximum(0.0, p2.predict(te2[PAD02_RAW_COLUMNS]))
        y2 = te2["target_vehicles"].to_numpy(dtype=float)
        pad02_alpha.append({"alpha": alpha, "mae": round(float(mean_absolute_error(y2, pred2)), 4), "wape": round(_wape(y2, pred2), 4)})
    pd.DataFrame(pad02_alpha).to_csv(SWEEPS_DIR / "stage3_pad02_ridge_alpha_sweep.csv", index=False)

    # 3. PAD-03 Overdue threshold & C sweep
    active_pay = pay[pay["order_status"] != "CANCELLED"].copy()
    tr3, te3, _ = _chronological_split(active_pay, "payment_due_date", test_frac=0.20)
    X3_tr, y3_tr = tr3[PAD03_RAW_COLUMNS], tr3["is_overdue_payment"].astype(int).to_numpy()
    X3_te, y3_te = te3[PAD03_RAW_COLUMNS], te3["is_overdue_payment"].astype(int).to_numpy()
    num3 = ["customer_prior_orders", "customer_prior_overdue_count", "prior_overdue_ratio", "log_amount_vnd", "due_term_days", "is_peak_season"]
    pad03_c = []
    for c_val in (0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0):
        pre3 = ColumnTransformer([("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num3), ("cat", OneHotEncoder(handle_unknown="ignore"), ["service_type", "customer_type"])])
        p3 = Pipeline([("feat", PaymentOverdueFeaturizer()), ("pre", pre3), ("m", LogisticRegression(C=c_val, class_weight="balanced", max_iter=1000, random_state=42))])
        p3.fit(X3_tr, y3_tr)
        pr3 = p3.predict_proba(X3_te)[:, 1]
        pad03_c.append({"C": c_val, "roc_auc": round(float(roc_auc_score(y3_te, pr3)), 4), "pr_auc": round(float(average_precision_score(y3_te, pr3)), 4)})
    pd.DataFrame(pad03_c).to_csv(SWEEPS_DIR / "stage3_pad03_C_sweep.csv", index=False)

    # 4. PAD-04 IsolationForest contamination sweep
    adj = whs[whs["doc_type"] == "ADJUSTMENT"].copy().reset_index(drop=True)
    X4, y4 = adj[PAD04_RAW_COLUMNS], adj["is_whs_anomaly_ground_truth"].astype(int).to_numpy()
    pad04_contam = []
    for contam in (0.05, 0.10, 0.15, 0.20, 0.25, 0.30):
        iso = Pipeline([("feat", WarehouseVarianceFeaturizer()), ("sc", StandardScaler()), ("iso", IsolationForest(contamination=contam, random_state=42))])
        iso.fit(X4)
        pred4 = (iso.predict(X4) == -1).astype(int)
        pad04_contam.append({
            "contamination": contam,
            "f1": round(float(f1_score(y4, pred4)), 4),
            "precision": round(float(precision_score(y4, pred4, zero_division=0)), 4),
            "recall": round(float(recall_score(y4, pred4, zero_division=0)), 4),
        })
    pd.DataFrame(pad04_contam).to_csv(SWEEPS_DIR / "stage3_pad04_contamination_sweep.csv", index=False)

    return {"pad01_c": pad01_c, "pad02_alpha": pad02_alpha, "pad03_c": pad03_c, "pad04_contam": pad04_contam}


def make_charts(eval_rep: dict, sweeps: dict) -> None:
    # Chart 1: PAD-01 Delay & PAD-03 Overdue chronological ROC-AUC vs PR-AUC
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.4))
    p1 = eval_rep["pad01_delay"]["model_comparison"]
    x1 = np.arange(len(p1))
    w = 0.35
    ax1.bar(x1 - w / 2, [r["roc_auc"] for r in p1], width=w, color=PALETTE["info"], label="ROC-AUC")
    ax1.bar(x1 + w / 2, [r["pr_auc"] for r in p1], width=w, color=PALETTE["accent"], label="PR-AUC")
    ax1.set_xticks(x1)
    ax1.set_xticklabels([r["model"] for r in p1], rotation=18, ha="right", fontsize=8)
    ax1.set_ylim(0, 1.05)
    ax1.set_title("PAD-01 Trễ Chuyến (Chronological 80/20)", fontweight="bold")
    ax1.legend()
    ax1.grid(axis="y", linestyle="--", alpha=0.45)

    p3 = eval_rep["pad03_overdue"]["model_comparison"]
    x3 = np.arange(len(p3))
    ax2.bar(x3 - w / 2, [r["pr_auc"] for r in p3], width=w, color=PALETTE["accent"], label="PR-AUC")
    ax2.bar(x3 + w / 2, [r["recall_top30pct"] for r in p3], width=w, color=PALETTE["ok"], label="Recall@Top-30%")
    ax2.set_xticks(x3)
    ax2.set_xticklabels([r["model"] for r in p3], rotation=18, ha="right", fontsize=8)
    ax2.set_ylim(0, 1.05)
    ax2.set_title("PAD-03 Quá Hạn Công Nợ (vs Due-Date Baseline)", fontweight="bold")
    ax2.legend()
    ax2.grid(axis="y", linestyle="--", alpha=0.45)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "stage3_pad01_pad03_benchmarks.png", dpi=150)
    plt.close(fig)

    # Chart 2: PAD-02 Demand Backtest & PAD-04 Warehouse Anomaly
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4))
    p2 = eval_rep["pad02_demand"]["model_comparison"]
    ax1.barh([r["model"] for r in p2][::-1], [r["wape"] for r in p2][::-1], color=PALETTE["info"], height=0.55)
    ax1.set_title("PAD-02 Dự Báo Nhu Cầu Xe (WAPE — Thấp Hơn Là Tốt)", fontweight="bold")
    ax1.set_xlabel("WAPE")
    for idx, r in enumerate(p2[::-1]):
        ax1.text(r["wape"] + 0.008, idx, f"{r['wape']:.3f} (MAE={r['mae']})", va="center", fontsize=8)
    ax1.set_xlim(0, max(r["wape"] for r in p2) * 1.45)

    p4 = eval_rep["pad04_warehouse"]["model_comparison"]
    ax2.barh([r["method"] for r in p4][::-1], [r["f1"] for r in p4][::-1], color=PALETTE["accent"], height=0.55)
    ax2.set_title("PAD-04 Bất Thường Kho WHS-05 (F1 Score)", fontweight="bold", fontsize=10.5)
    ax2.set_xlim(0, 1.18)
    for idx, r in enumerate(p4[::-1]):
        ax2.text(r["f1"] + 0.02, idx, f"F1={r['f1']:.3f}", va="center", fontsize=8)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "stage3_pad02_pad04_benchmarks.png", dpi=150)
    plt.close(fig)

    # Chart 3: Parameter Sweeps Grid (PAD-01..04)
    fig, axes = plt.subplots(1, 4, figsize=(13.5, 3.6))
    axes[0].plot([r["C"] for r in sweeps["pad01_c"]], [r["pr_auc"] for r in sweeps["pad01_c"]], marker="o", color=PALETTE["accent"])
    axes[0].set_xscale("log")
    axes[0].set_title("PAD-01 Sweep C", fontsize=9.5, fontweight="bold")
    axes[0].set_ylabel("PR-AUC")

    axes[1].plot([r["alpha"] for r in sweeps["pad02_alpha"]], [r["wape"] for r in sweeps["pad02_alpha"]], marker="s", color=PALETTE["info"])
    axes[1].set_xscale("log")
    axes[1].set_title("PAD-02 Sweep Ridge alpha", fontsize=9.5, fontweight="bold")
    axes[1].set_ylabel("WAPE")

    axes[2].plot([r["C"] for r in sweeps["pad03_c"]], [r["pr_auc"] for r in sweeps["pad03_c"]], marker="^", color=PALETTE["ok"])
    axes[2].set_xscale("log")
    axes[2].set_title("PAD-03 Sweep C", fontsize=9.5, fontweight="bold")
    axes[2].set_ylabel("PR-AUC")

    axes[3].plot([r["contamination"] for r in sweeps["pad04_contam"]], [r["f1"] for r in sweeps["pad04_contam"]], marker="o", color=PALETTE["accent"])
    axes[3].set_title("PAD-04 Contamination", fontsize=9.5, fontweight="bold")
    axes[3].set_ylabel("F1")
    for ax in axes:
        ax.grid(True, linestyle="--", alpha=0.45)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "stage3_pad_param_sweeps.png", dpi=150)
    plt.close(fig)


def main() -> None:
    eval_rep = train_all_pad()
    sweeps = run_sweeps()
    (EVAL_DIR / "stage3_pad_eval_summary.json").write_text(json.dumps({"eval": eval_rep, "sweeps": sweeps}, ensure_ascii=False, indent=2), encoding="utf-8")
    make_charts(eval_rep, sweeps)
    print(json.dumps({"pad01": eval_rep["pad01_delay"]["metrics_at_035"], "pad02": eval_rep["pad02_demand"]["model_comparison"], "pad03": eval_rep["pad03_overdue"]["model_comparison"][:3]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
