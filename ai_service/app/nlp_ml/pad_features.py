"""Leak-Free Feature Transformers Embedded Directly Inside `.joblib` Pipelines for PAD-01..04."""
from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

from app.text_utils import strip_vi_diacritics

PAD01_RAW_COLUMNS = [
    "service_type",
    "vehicle_type",
    "vehicle_capacity_kg",
    "route_zone",
    "estimated_distance_km",
    "weight_kg",
    "capacity_utilization_ratio",
    "rental_days",
    "planned_start_dow",
    "planned_start_hour",
    "planned_month",
    "is_peak_season",
    "customer_prior_late_rate",
    "committed_duration_hours",
    "next_booking_gap_minutes",
    "cargo_description_vi",
    "request_notes_vi",
]

PAD02_RAW_COLUMNS = [
    "vehicle_type",
    "demand_lag_1",
    "demand_lag_2",
    "rolling_mean_4",
    "month",
    "week_of_year",
    "is_peak_season",
    "horizon_weeks",
]

PAD03_RAW_COLUMNS = [
    "service_type",
    "customer_type",
    "customer_prior_orders",
    "customer_prior_overdue_count",
    "quoted_total_vnd",
    "due_term_days",
    "is_peak_season",
]

PAD04_RAW_COLUMNS = ["variance_ratio", "quantity_delta", "stock_before"]

_BULKY_RE = re.compile(r"\b(?:cong kenh|may moc|hang nang|pallet|boc xep)\b", re.IGNORECASE)
_URGENT_RE = re.compile(r"\b(?:gap|khan cap|hen gio|uu tien|hoa toc)\b", re.IGNORECASE)


class LogisticsOpsFeaturizer(BaseEstimator, TransformerMixin):
    """Deterministic feature extractor for PAD-01 Transport Delay Risk (no GPS/future columns)."""

    def fit(self, X: pd.DataFrame, y: Any = None) -> "LogisticsOpsFeaturizer":
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        df = pd.DataFrame(X).copy()
        text = (df.get("cargo_description_vi", "").fillna("").astype(str) + " " + df.get("request_notes_vi", "").fillna("").astype(str)).map(
            lambda s: strip_vi_diacritics(s.lower())
        )
        util = pd.to_numeric(df.get("capacity_utilization_ratio"), errors="coerce").fillna(0.5)
        gap = pd.to_numeric(df.get("next_booking_gap_minutes"), errors="coerce").fillna(240.0)
        dur = pd.to_numeric(df.get("committed_duration_hours"), errors="coerce").fillna(4.0)
        prior_late = pd.to_numeric(df.get("customer_prior_late_rate"), errors="coerce").fillna(0.0)
        hr = pd.to_numeric(df.get("planned_start_hour"), errors="coerce").fillna(9)

        out = pd.DataFrame(index=df.index)
        out["service_type"] = df.get("service_type", "TRANSPORT").fillna("TRANSPORT").astype(str)
        out["vehicle_type"] = df.get("vehicle_type", "TRUCK_2T").fillna("TRUCK_2T").astype(str)
        out["route_zone"] = df.get("route_zone", "LIEN_TINH_BAC_BO").fillna("LIEN_TINH_BAC_BO").astype(str)
        out["estimated_distance_km"] = pd.to_numeric(df.get("estimated_distance_km"), errors="coerce").fillna(0.0)
        out["weight_kg"] = pd.to_numeric(df.get("weight_kg"), errors="coerce").fillna(0.0)
        out["capacity_utilization_ratio"] = util
        out["is_tight_gap_br09"] = (gap <= 90).astype(float)
        out["inv_gap_hours"] = 60.0 / np.maximum(15.0, gap)
        out["committed_duration_hours"] = dur
        out["customer_prior_late_rate"] = prior_late
        out["is_rush_hour"] = hr.isin([7, 8, 9, 16, 17, 18]).astype(float)
        out["is_peak_season"] = pd.to_numeric(df.get("is_peak_season"), errors="coerce").fillna(0.0)
        out["has_bulky_signal"] = text.map(lambda s: 1.0 if _BULKY_RE.search(s) else 0.0)
        out["has_urgent_signal"] = text.map(lambda s: 1.0 if _URGENT_RE.search(s) else 0.0)
        out["ops_text"] = text
        return out


class PaymentOverdueFeaturizer(BaseEstimator, TransformerMixin):
    """Pre-due-date feature extractor for PAD-03 Receivables Overdue Risk."""

    def fit(self, X: pd.DataFrame, y: Any = None) -> "PaymentOverdueFeaturizer":
        return self

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        df = pd.DataFrame(X).copy()
        prior_ord = pd.to_numeric(df.get("customer_prior_orders"), errors="coerce").fillna(0.0)
        prior_od = pd.to_numeric(df.get("customer_prior_overdue_count"), errors="coerce").fillna(0.0)
        amt = pd.to_numeric(df.get("quoted_total_vnd"), errors="coerce").fillna(0.0).clip(lower=0.0)
        due_days = pd.to_numeric(df.get("due_term_days"), errors="coerce").fillna(15.0)

        out = pd.DataFrame(index=df.index)
        out["service_type"] = df.get("service_type", "TRANSPORT").fillna("TRANSPORT").astype(str)
        out["customer_type"] = df.get("customer_type", "COMPANY").fillna("COMPANY").astype(str)
        out["customer_prior_orders"] = prior_ord
        out["customer_prior_overdue_count"] = prior_od
        out["prior_overdue_ratio"] = prior_od / np.maximum(1.0, prior_ord)
        out["log_amount_vnd"] = np.log1p(amt)
        out["due_term_days"] = due_days
        out["is_peak_season"] = pd.to_numeric(df.get("is_peak_season"), errors="coerce").fillna(0.0)
        return out


class WarehouseVarianceFeaturizer(BaseEstimator, TransformerMixin):
    """Multi-dimensional numeric features for PAD-04 Warehouse Transaction Anomaly."""

    def fit(self, X: pd.DataFrame, y: Any = None) -> "WarehouseVarianceFeaturizer":
        return self

    def transform(self, X: pd.DataFrame) -> np.ndarray:
        df = pd.DataFrame(X).copy()
        vr = pd.to_numeric(df.get("variance_ratio"), errors="coerce").fillna(0.0).to_numpy(dtype=float)
        delta = pd.to_numeric(df.get("quantity_delta"), errors="coerce").fillna(0.0).to_numpy(dtype=float)
        stock_b = np.maximum(0.0, pd.to_numeric(df.get("stock_before"), errors="coerce").fillna(0.0).to_numpy(dtype=float))
        abs_delta = np.abs(delta)
        return np.column_stack([vr, np.log1p(abs_delta), np.log1p(stock_b), (delta < 0).astype(float)])


def build_weekly_fleet_demand_frame(ops_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate historical operations into causal weekly series per vehicle_type (zero future leakage)."""
    df = ops_df.copy()
    dt = pd.to_datetime(df["committed_start_at"], errors="coerce")
    df = df[dt.notna()].copy()
    df["week_start"] = dt[dt.notna()].dt.to_period("W").apply(lambda p: p.start_time)

    # Full grid up to the latest complete operational week across all active vehicle types.
    # Right-censored horizon tail weeks (where future bookings exist only for subset of vehicle types) are trimmed cleanly.
    all_weeks = pd.date_range(df["week_start"].min(), df["week_start"].max(), freq="W-MON")
    v_types = sorted(df["vehicle_type"].dropna().unique().tolist())
    grouped = df.groupby(["week_start", "vehicle_type"]).size().to_dict()
    complete_weeks = [w for w in all_weeks if all(grouped.get((w, vt), 0) > 0 for vt in v_types)]
    last_complete_week = max(complete_weeks) if complete_weeks else all_weeks.max()
    eval_weeks = [w for w in all_weeks if w <= last_complete_week]

    rows: list[dict[str, Any]] = []
    for vt in v_types:
        series = [int(grouped.get((w, vt), 0)) for w in eval_weeks]
        for idx, w in enumerate(eval_weeks):
            if idx < 4:
                continue  # Need >= 4 causal lag weeks
            lag1 = series[idx - 1]
            lag2 = series[idx - 2]
            roll4 = float(np.mean(series[idx - 4 : idx]))
            rows.append(
                {
                    "week_start": w,
                    "vehicle_type": vt,
                    "demand_lag_1": float(lag1),
                    "demand_lag_2": float(lag2),
                    "rolling_mean_4": roll4,
                    "month": int(w.month),
                    "week_of_year": int(w.isocalendar().week),
                    "is_peak_season": 1 if int(w.month) in (10, 11, 12, 1) else 0,
                    "horizon_weeks": 1,
                    "target_vehicles": int(series[idx]),
                }
            )
    out = pd.DataFrame(rows).sort_values(["week_start", "vehicle_type"]).reset_index(drop=True)
    return out
