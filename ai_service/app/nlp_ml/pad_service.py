"""PAD-01..05 Predictive & Anomaly Detection Service with Hard RBAC & Model Cards."""
from __future__ import annotations

import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.config import MODELS_DIR
from app.nlp_ml.pad_features import PAD01_RAW_COLUMNS, PAD02_RAW_COLUMNS, PAD03_RAW_COLUMNS, PAD04_RAW_COLUMNS
from app.observability.service import list_pad_alert_dismissals
from app.web_client import WebApiClient, WebApiError, get_web_client

PAD01_NUMERIC_COLUMNS: tuple[str, ...] = (
    "vehicle_capacity_kg",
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
)
PAD02_NUMERIC_COLUMNS: tuple[str, ...] = (
    "demand_lag_1",
    "demand_lag_2",
    "rolling_mean_4",
    "month",
    "week_of_year",
    "is_peak_season",
    "horizon_weeks",
)
PAD03_NUMERIC_COLUMNS: tuple[str, ...] = (
    "customer_prior_orders",
    "customer_prior_overdue_count",
    "quoted_total_vnd",
    "due_term_days",
    "is_peak_season",
)

PAD01_ROLES = {"DSP", "SAL", "MGR"}
PAD02_ROLES = {"DSP", "MGR"}
PAD03_ROLES = {"SAL", "FIN", "MGR"}
PAD04_ROLES = {"WHS", "MGR"}


def _req_float(payload: dict[str, Any], key: str, default: float | None = None) -> float | None:
    if key not in payload or payload[key] is None or payload[key] == "":
        return default
    raw = payload[key]
    if isinstance(raw, bool):
        raise ValueError(f"Trường '{key}' phải là số hợp lệ, không nhận kiểu boolean.")
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Trường '{key}' có giá trị '{raw}' không phải số hợp lệ.") from exc
    if not math.isfinite(val):
        raise ValueError(f"Trường '{key}' phải là số hữu hạn.")
    return val


def _req_int(payload: dict[str, Any], key: str, default: int | None = None) -> int | None:
    val = _req_float(payload, key, None if default is None else float(default))
    return int(round(val)) if val is not None else None


def _build_validated_row(payload: dict[str, Any], raw_cols: list[str], num_cols: tuple[str, ...]) -> dict[str, Any]:
    num_set = set(num_cols)
    row: dict[str, Any] = {}
    for c in raw_cols:
        if c in num_set:
            fval = _req_float(payload, c, None)
            row[c] = np.nan if fval is None else fval
        else:
            v = payload.get(c)
            row[c] = np.nan if (v is None or v == "") else str(v)
    return row


def _risk_band(prob: float) -> str:
    if prob >= 0.65:
        return "HIGH"
    if prob >= 0.35:
        return "MEDIUM"
    return "LOW"


def _norm_roles(roles: list[str] | set[str] | None) -> set[str]:
    return {str(r).strip().upper() for r in (roles or []) if str(r).strip()}


class PADService:
    """Predictive Analytics & Anomaly Detection runtime serving PAD-01 through PAD-05."""

    def __init__(self, models_dir: Path | None = None, web_client: WebApiClient | None = None) -> None:
        self.models_dir = Path(models_dir or MODELS_DIR)
        self.web_client = web_client or get_web_client()
        self.pad01_model: Any = None
        self.pad02_bundle: dict[str, Any] = {}
        self.pad03_model: Any = None
        self.pad04_bundle: dict[str, Any] = {}
        self.model_cards: dict[str, Any] = {}
        self.reload()

    def reload(self) -> None:
        p1 = self.models_dir / "pad01_delay_classifier.joblib"
        p2 = self.models_dir / "pad02_demand_forecaster.joblib"
        p3 = self.models_dir / "pad03_overdue_classifier.joblib"
        p4 = self.models_dir / "pad04_whs_anomaly.joblib"
        mc = self.models_dir / "model_cards.json"
        if not (p1.exists() and p2.exists() and p3.exists() and p4.exists()):
            from app.nlp_ml.offline_train_pad import train_all_pad
            train_all_pad()
        self.pad01_model = joblib.load(p1)
        self.pad02_bundle = joblib.load(p2)
        self.pad03_model = joblib.load(p3)
        self.pad04_bundle = joblib.load(p4)
        if mc.exists():
            self.model_cards = json.loads(mc.read_text(encoding="utf-8"))

    def predict_delay_risk(self, payload: dict[str, Any], *, user_roles: list[str]) -> dict[str, Any]:
        """PAD-01: Predict pre-pickup delay risk; supports DSP priority checks without auto-rescheduling."""
        if not (_norm_roles(user_roles) & PAD01_ROLES):
            raise PermissionError("RBAC từ chối (NEG-21): Chỉ DSP, SAL hoặc MGR được xem PAD-01 dự báo trễ chuyến.")
        gap_min = _req_float(payload, "next_booking_gap_minutes", 240.0)
        cap_ratio = _req_float(payload, "capacity_utilization_ratio", 0.5)
        start_hour = _req_int(payload, "planned_start_hour", 9)
        late_rate = _req_float(payload, "customer_prior_late_rate", 0.0)
        row = _build_validated_row(payload, PAD01_RAW_COLUMNS, PAD01_NUMERIC_COLUMNS)
        df = pd.DataFrame([row], columns=PAD01_RAW_COLUMNS)
        prob = float(self.pad01_model.predict_proba(df)[0, 1])
        band = _risk_band(prob)

        factors = []
        if gap_min is not None and gap_min <= 90:
            factors.append("Khoảng đệm sang booking kế tiếp sát (<= 90 phút — nguy cơ BR-09)")
        if cap_ratio is not None and cap_ratio >= 0.85:
            factors.append("Hệ số tải trọng xe cao (>= 85%)")
        if start_hour is not None and start_hour in {7, 8, 9, 16, 17, 18}:
            factors.append("Khung giờ cao điểm giao thông")
        if late_rate is not None and late_rate >= 0.25:
            factors.append("Lịch sử giao/trả trước đó có tỷ lệ chậm >= 25%")
        if not factors:
            factors.append("Các yếu tố lịch và tải trọng ở mức trung bình")

        svc = str(payload.get("service_type") or "TRANSPORT").upper()
        rag_codes = ["POL-RNT-001", "SOP-RNT-001", "POL-SAL-002"] if svc == "RENTAL" else ["POL-TRN-001", "SOP-TRN-001", "POL-SAL-002"]
        return {
            "model_id": "PAD-01",
            "probability": round(prob, 4),
            "risk_band": band,
            "contributing_factors": factors,
            "features_used": [c for c in PAD01_RAW_COLUMNS if row[c] is not None and not (isinstance(row[c], float) and np.isnan(row[c]))],
            "uses_realtime_gps_or_weather": False,
            "should_trigger_rag": prob >= 0.35,
            "rag_policy_codes": rag_codes if prob >= 0.35 else [],
            "suggested_actions": ["Rà soát khoảng đệm BR-09 trên lịch dùng chung", "Liên hệ xác nhận giờ sẵn sàng tại điểm lấy", "Cân nhắc đổi xe dự phòng nếu gap <= 90 phút"],
            "auto_reschedule_blocked": True,
        }

    def forecast_fleet_demand(self, items: list[dict[str, Any]], *, user_roles: list[str], horizon_weeks: int = 1) -> dict[str, Any]:
        """PAD-02: Weekly vehicle demand forecast per vehicle_type with uncertainty interval."""
        if not (_norm_roles(user_roles) & PAD02_ROLES):
            raise PermissionError("RBAC từ chối: Chỉ DSP hoặc MGR được xem PAD-02 dự báo nhu cầu đội xe.")
        if not items:
            raise ValueError("Danh sách items dự báo nhu cầu đội xe không được để trống.")
        pipe = self.pad02_bundle["pipeline"]
        hw = float(self.pad02_bundle.get("interval_half_width", 4.0)) * max(1.0, float(horizon_weeks) ** 0.5)
        forecasts = []
        for it in items:
            if not isinstance(it, dict):
                raise ValueError("Mỗi phần tử trong items phải là object JSON.")
            row = _build_validated_row(it, PAD02_RAW_COLUMNS, PAD02_NUMERIC_COLUMNS)
            row["horizon_weeks"] = int(horizon_weeks)
            df = pd.DataFrame([row], columns=PAD02_RAW_COLUMNS)
            point = max(0.0, float(pipe.predict(df)[0]))
            low = max(0, int(np.floor(point - hw)))
            high = int(np.ceil(point + hw))
            lag1_opt = _req_float(it, "demand_lag_1", None)
            lag1 = point if lag1_opt is None else lag1_opt
            anomaly = abs(point - lag1) >= max(4.0, 0.35 * max(1.0, lag1))
            forecasts.append(
                {
                    "vehicle_type": it.get("vehicle_type", "TRUCK_2T"),
                    "horizon_weeks": horizon_weeks,
                    "predicted_units": round(point, 2),
                    "interval_low": low,
                    "interval_high": high,
                    "uncertainty_half_width": round(hw, 2),
                    "demand_spike_anomaly": anomaly,
                }
            )
        return {
            "model_id": "PAD-02",
            "selected_model": self.pad02_bundle.get("selected_model"),
            "horizon_weeks": horizon_weeks,
            "forecasts": forecasts,
            "auto_hire_or_reserve_blocked": True,
        }

    def predict_overdue_risk(self, payload: dict[str, Any], *, user_roles: list[str]) -> dict[str, Any]:
        """PAD-03: Receivables overdue risk scoring (STRICTLY SAL/FIN/MGR per BR-18 & NEG-21)."""
        if not (_norm_roles(user_roles) & PAD03_ROLES):
            raise PermissionError("RBAC từ chối (BR-18 / NEG-21): Chỉ SAL, FIN hoặc MGR được xem PAD-03 nguy cơ quá hạn thanh toán.")
        prior_od = _req_int(payload, "customer_prior_overdue_count", 0) or 0
        quoted_vnd = _req_float(payload, "quoted_total_vnd", 0.0) or 0.0
        due_days = _req_int(payload, "due_term_days", 15)
        row = _build_validated_row(payload, PAD03_RAW_COLUMNS, PAD03_NUMERIC_COLUMNS)
        df = pd.DataFrame([row], columns=PAD03_RAW_COLUMNS)
        prob = float(self.pad03_model.predict_proba(df)[0, 1])
        band = _risk_band(prob)

        factors = []
        if prior_od > 0:
            factors.append(f"Khách có {prior_od} kỳ quá hạn trước đây")
        if quoted_vnd >= 8_000_000:
            factors.append("Giá trị khoản phải thu lớn (>= 8 triệu VND)")
        if due_days is not None and due_days <= 7:
            factors.append("Kỳ hạn thanh toán ngắn (<= 7 ngày)")
        if not factors:
            factors.append("Các yếu tố thanh toán ở ngưỡng ổn định")

        check_days = 1 if prob >= 0.65 else (3 if prob >= 0.35 else 7)
        return {
            "model_id": "PAD-03",
            "probability": round(prob, 4),
            "risk_band": band,
            "key_factors": factors,
            "suggested_check_offset_days_before_due": check_days,
            "should_trigger_rag": prob >= 0.35,
            "rag_policy_codes": ["POL-PAY-001", "POL-SAL-002"] if prob >= 0.35 else [],
            "auto_dunning_blocked": True,
        }

    def detect_warehouse_anomaly(self, payload: dict[str, Any], *, user_roles: list[str]) -> dict[str, Any]:
        """PAD-04: Hard Stage-1 BR-11 rule check + Dual-Guard (IQR + IsolationForest) anomaly alert."""
        if not (_norm_roles(user_roles) & PAD04_ROLES):
            raise PermissionError("RBAC từ chối (NEG-21): Chỉ WHS hoặc MGR được xem PAD-04 bất thường giao dịch kho.")
        stock_before = _req_float(payload, "stock_before", 0.0)
        assert stock_before is not None
        delta = _req_float(payload, "quantity_delta", 0.0)
        assert delta is not None
        stock_after = stock_before + delta
        vr_opt = _req_float(payload, "variance_ratio", None)
        if vr_opt is None:
            if stock_before > 0:
                vr = abs(delta) / stock_before
            else:
                vr = 1.0 if abs(delta) > 0 else 0.0
        else:
            vr = vr_opt
        hard_rule_blocked = stock_after < 0

        df_row = {
            "variance_ratio": float(vr),
            "quantity_delta": float(delta),
            "stock_before": float(stock_before),
        }
        df = pd.DataFrame([df_row], columns=PAD04_RAW_COLUMNS)
        iso_pipe = self.pad04_bundle["iso_pipeline"]
        iqr_thr = float(self.pad04_bundle["iqr_threshold"])
        iso_pred = int(iso_pipe.predict(df)[0]) == -1
        iqr_flagged = vr > iqr_thr
        is_anomaly = bool(hard_rule_blocked or iso_pred or iqr_flagged)

        diff_fields = []
        if hard_rule_blocked:
            diff_fields.append(f"BR-11 CHẶN CỨNG: stock_after={stock_after} < 0")
        if iqr_flagged:
            diff_fields.append(f"variance_ratio={vr:.3f} > ngưỡng IQR ({iqr_thr:.3f})")
        if iso_pred:
            diff_fields.append("IsolationForest gắn cờ tổ hợp (variance_ratio, quantity_delta, stock_before) bất thường")

        return {
            "model_id": "PAD-04",
            "hard_rule_blocked": hard_rule_blocked,
            "computed_variance_ratio": round(float(vr), 4),
            "iqr_flagged": iqr_flagged,
            "isolation_forest_flagged": iso_pred,
            "is_anomaly": is_anomaly,
            "anomalous_fields": diff_fields,
            "requires_mgr_approval": True,
            "rag_policy_codes": ["POL-WHS-002", "SOP-WHS-001"] if is_anomaly else [],
        }

    def scan_composite_operational_anomalies(
        self,
        *,
        token: str,
        user_roles: list[str],
        db: Session | None = None,
        stuck_hours_threshold: int = 48,
        surcharge_ratio_threshold: float = 0.25,
        cancel_rate_threshold: float = 0.20,
    ) -> dict[str, Any]:
        """PAD-05: Composite operational anomaly detection across live Web API + stuck states + repeated edits + dismissal overlay."""
        roles = _norm_roles(user_roles)
        if not (roles - {"ADM"}):
            raise PermissionError("RBAC từ chối (NEG-21): Tài khoản ADM đơn vai trò không truy cập cảnh báo vận hành.")

        def _parse_iso(ts_val: Any) -> datetime | None:
            if not ts_val:
                return None
            try:
                s = str(ts_val).strip().replace("Z", "+00:00")
                dt = datetime.fromisoformat(s)
                return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
            except ValueError:
                return None

        now_utc = datetime.now(timezone.utc)
        orders = self.web_client.list_orders(token)
        alerts: list[dict[str, Any]] = []

        # 1. Rolling cancellation rate spike + real stuck_hours_threshold on open orders
        total_ord = len(orders)
        cancelled = [o for o in orders if str(o.get("status", "")).upper() == "CANCELLED"]
        cancel_rate = len(cancelled) / max(1, total_ord)
        if total_ord >= 3 and cancel_rate > cancel_rate_threshold:
            alerts.append(
                {
                    "alert_id": "PAD05-CANCEL-SPIKE",
                    "alert_type": "CANCELLATION_RATE_SPIKE",
                    "severity": "HIGH",
                    "owner_role": "MGR",
                    "playbook": "Kiểm tra nguyên nhân hủy đơn BR-15 trên /portal/sales",
                    "detail": f"Tỷ lệ hủy đơn đạt {cancel_rate:.1%} ({len(cancelled)}/{total_ord}) vượt ngưỡng {cancel_rate_threshold:.0%}.",
                    "can_dismiss_with_reason": "MGR" in roles,
                }
            )

        for o in orders:
            ost = str(o.get("status", "")).upper()
            if ost in {"CONFIRMED", "IN_PROGRESS"}:
                ref_dt = _parse_iso(o.get("committed_end")) or _parse_iso(o.get("created_at"))
                if ref_dt is not None:
                    age_hours = (now_utc - ref_dt).total_seconds() / 3600.0
                    if age_hours >= float(stuck_hours_threshold):
                        alerts.append(
                            {
                                "alert_id": f"PAD05-STUCK-{o.get('code')}",
                                "alert_type": "STUCK_ENTITY_OVER_THRESHOLD",
                                "severity": "HIGH" if age_hours >= stuck_hours_threshold * 1.5 else "MEDIUM",
                                "owner_role": "MGR",
                                "stuck_hours": round(age_hours, 1),
                                "playbook": f"Xử lý hồ sơ bị treo quá ngưỡng {stuck_hours_threshold}h trên /portal/sales",
                                "detail": f"Đơn {o.get('code')} ở trạng thái {ost} đã trễ/treo {age_hours:.1f}h (>= {stuck_hours_threshold}h).",
                                "can_dismiss_with_reason": "MGR" in roles,
                            }
                        )

        # 2. High surcharge ratio (SAL/FIN/MGR)
        if roles & {"SAL", "FIN", "MGR"}:
            recs = self.web_client.get_receivables(token)
            for item in recs.get("items", []):
                fin = item.get("financials", {})
                base = float(fin.get("quoted_total_vnd") or 0)
                sur = float(fin.get("approved_surcharge_vnd") or 0)
                if base > 0 and (sur / base) > surcharge_ratio_threshold:
                    alerts.append(
                        {
                            "alert_id": f"PAD05-SUR-{item.get('order_code')}",
                            "alert_type": "ABNORMAL_SURCHARGE_RATIO",
                            "severity": "MEDIUM",
                            "owner_role": "MGR",
                            "playbook": "Đối chiếu phụ phí SAL-08 & chứng từ sự cố trên /portal/sales",
                            "detail": f"Đơn {item.get('order_code')} có phụ phí {sur:,.0f} VND chiếm {sur/base:.1%} giá gốc.",
                            "can_dismiss_with_reason": "MGR" in roles,
                        }
                    )

        # 3. Late transport / stuck rentals (DSP/SAL/MGR)
        if roles & {"DSP", "SAL", "MGR"}:
            sched = self.web_client.get_schedule(token)
            for b in sched.get("items", []):
                bst = str(b.get("status", "")).upper()
                if bst in {"IN_PROGRESS", "IN_USE"}:
                    end_dt = _parse_iso(b.get("end_at")) or _parse_iso(b.get("start_at"))
                    stuck_h = round((now_utc - end_dt).total_seconds() / 3600.0, 1) if end_dt else 0.0
                    is_stuck = end_dt is not None and stuck_h >= float(stuck_hours_threshold)
                    alerts.append(
                        {
                            "alert_id": f"PAD05-ACTIVE-{b.get('id', 'BOOK')}",
                            "alert_type": "STUCK_RESOURCE_OVER_THRESHOLD" if is_stuck else "ACTIVE_RESOURCE_MONITOR",
                            "severity": "HIGH" if is_stuck else "LOW",
                            "owner_role": "DSP",
                            "stuck_hours": max(0.0, stuck_h),
                            "playbook": f"Theo dõi mốc kết thúc & khoảng đệm {stuck_hours_threshold}h trên /portal/transport",
                            "detail": (
                                f"Tài nguyên {b.get('entity_code', '')} quá mốc {stuck_hours_threshold}h ({stuck_h:.1f}h) — kiểm tra ngay."
                                if is_stuck
                                else f"Tài nguyên {b.get('entity_code', '')} đang IN_PROGRESS — kiểm tra nguy cơ trễ dây chuyền BR-09."
                            ),
                            "can_dismiss_with_reason": "MGR" in roles,
                        }
                    )

        # 4. Repeated abnormal edits from Web Audit Logs (MGR)
        audit_logs_scanned = 0
        if "MGR" in roles and token:
            try:
                logs = self.web_client.list_audit_logs(token, limit=200)
                audit_logs_scanned = len(logs)
                edit_counts: Counter[tuple[str, str]] = Counter()
                for lg in logs:
                    act = str(lg.get("action", "")).upper()
                    if any(k in act for k in ("UPDATE", "EDIT", "PATCH", "CANCEL", "REVERSE", "ADJUST")):
                        edit_counts[(str(lg.get("entity_type", "")), str(lg.get("entity_id", "")))] += 1
                for (et, eid), cnt in edit_counts.items():
                    if cnt >= 3 and eid:
                        alerts.append(
                            {
                                "alert_id": f"PAD05-REEDIT-{et}-{eid}",
                                "alert_type": "REPEATED_ABNORMAL_EDITS",
                                "severity": "HIGH",
                                "owner_role": "MGR",
                                "edit_count": cnt,
                                "playbook": "Rà soát nhật ký Audit Log trên /portal/admin",
                                "detail": f"Hồ sơ {et} '{eid}' có {cnt} lần chỉnh sửa/điều chỉnh liên tiếp bất thường trong Audit Log.",
                                "can_dismiss_with_reason": "MGR" in roles,
                            }
                        )
            except WebApiError:
                audit_logs_scanned = 0

        dismissals = list_pad_alert_dismissals(db) if db is not None else {}
        enriched_alerts: list[dict[str, Any]] = []
        for al in alerts:
            dm = dismissals.get(al["alert_id"])
            enriched_alerts.append(
                {
                    **al,
                    "dismissed": dm is not None,
                    "dismiss_status": dm["status"] if dm else None,
                    "dismiss_reason": dm["reason"] if dm else None,
                    "dismissed_by": dm["dismissed_by"] if dm else None,
                }
            )
        active_cnt = sum(1 for a in enriched_alerts if not a["dismissed"])

        return {
            "model_id": "PAD-05",
            "orders_scanned": total_ord,
            "audit_logs_scanned": audit_logs_scanned,
            "stuck_hours_threshold": stuck_hours_threshold,
            "alerts_count": len(enriched_alerts),
            "active_alerts_count": active_cnt,
            "alerts": enriched_alerts,
        }


_DEFAULT_PAD: PADService | None = None


def get_pad_service() -> PADService:
    global _DEFAULT_PAD
    if _DEFAULT_PAD is None:
        _DEFAULT_PAD = PADService()
    return _DEFAULT_PAD


def reset_pad_service() -> None:
    global _DEFAULT_PAD
    _DEFAULT_PAD = None
