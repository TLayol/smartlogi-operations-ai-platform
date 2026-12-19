"""Chặng 3 Tests: PAD-01..05 Predictive ML, Time-Based Splits, Zero Skew, RBAC & Model Cards."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

AI_DIR = Path(__file__).resolve().parents[1]
if str(AI_DIR) not in sys.path:
    sys.path.insert(0, str(AI_DIR))

from app.config import MODELS_DIR
from app.nlp_ml.pad_service import PADService
from app.web_client import WebApiClient


def test_pad01_to_pad04_inference_rbac_and_model_cards():
    pad = PADService()
    assert (MODELS_DIR / "model_cards.json").exists()
    cards = json.loads((MODELS_DIR / "model_cards.json").read_text(encoding="utf-8"))
    assert len(cards["models"]) == 4
    for m in cards["models"]:
        for req_k in ("model_id", "purpose", "data_source", "label", "feature_cutoff", "split", "baseline", "selected_model", "metrics", "limitations", "version"):
            assert req_k in m

    # PAD-01 delay risk (DSP/SAL/MGR allowed, ADM blocked)
    d1 = pad.predict_delay_risk(
        {"service_type": "TRANSPORT", "vehicle_type": "TRUCK_2T", "route_zone": "LIEN_TINH_BAC_BO", "estimated_distance_km": 140, "weight_kg": 1850, "capacity_utilization_ratio": 0.92, "next_booking_gap_minutes": 45, "planned_start_hour": 17, "is_peak_season": 1, "customer_prior_late_rate": 0.4},
        user_roles=["DSP"],
    )
    assert d1["uses_realtime_gps_or_weather"] is False
    assert d1["auto_reschedule_blocked"] is True
    assert 0.0 <= d1["probability"] <= 1.0
    with pytest.raises(PermissionError):
        pad.predict_delay_risk({"service_type": "TRANSPORT"}, user_roles=["ADM"])

    # PAD-02 demand forecast with prediction intervals
    f2 = pad.forecast_fleet_demand(
        [{"vehicle_type": "TRUCK_2T", "demand_lag_1": 12, "demand_lag_2": 10, "rolling_mean_4": 10.5, "month": 11, "week_of_year": 47, "is_peak_season": 1}],
        user_roles=["MGR"],
        horizon_weeks=1,
    )
    assert f2["auto_hire_or_reserve_blocked"] is True
    assert f2["forecasts"][0]["interval_low"] <= f2["forecasts"][0]["predicted_units"] <= f2["forecasts"][0]["interval_high"]

    # PAD-03 overdue strictly blocks DSP, WHS, ADM
    for blocked_role in ("DSP", "WHS", "ADM"):
        with pytest.raises(PermissionError):
            pad.predict_overdue_risk({"service_type": "TRANSPORT", "quoted_total_vnd": 8_000_000, "due_term_days": 5}, user_roles=[blocked_role])
    p3 = pad.predict_overdue_risk({"service_type": "TRANSPORT", "quoted_total_vnd": 12_000_000, "due_term_days": 5, "customer_prior_overdue_count": 2}, user_roles=["FIN"])
    assert p3["auto_dunning_blocked"] is True
    assert 0.0 <= p3["probability"] <= 1.0

    # PAD-04 hard BR-11 rule + Dual-Guard
    w4 = pad.detect_warehouse_anomaly({"variance_ratio": 0.45, "quantity_delta": -45, "stock_before": 30}, user_roles=["WHS"])
    assert w4["hard_rule_blocked"] is True
    assert w4["is_anomaly"] is True
    assert w4["requires_mgr_approval"] is True
    with pytest.raises(PermissionError):
        pad.detect_warehouse_anomaly({"variance_ratio": 0.1, "quantity_delta": 1, "stock_before": 10}, user_roles=["FIN"])


def test_pad05_composite_operational_anomalies_via_http():
    def _handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/sales/orders":
            return httpx.Response(200, json={"items": [{"code": "ORD-1", "status": "CANCELLED"}, {"code": "ORD-2", "status": "CANCELLED"}, {"code": "ORD-3", "status": "CONFIRMED"}]})
        if request.url.path == "/api/v1/payments/receivables":
            return httpx.Response(200, json={"items": [{"order_code": "ORD-3", "financials": {"quoted_total_vnd": 2_000_000, "approved_surcharge_vnd": 900_000}}]})
        if request.url.path == "/api/v1/transport/schedule":
            return httpx.Response(200, json={"items": [{"id": 1, "entity_code": "TRP-1", "status": "IN_PROGRESS"}]})
        return httpx.Response(404, json={})

    pad = PADService(web_client=WebApiClient(base_url="http://mock-web", max_retries=0, transport=httpx.MockTransport(_handler)))
    scan = pad.scan_composite_operational_anomalies(token="tok", user_roles=["MGR"])
    alert_types = {a["alert_type"] for a in scan["alerts"]}
    assert "CANCELLATION_RATE_SPIKE" in alert_types
    assert "ABNORMAL_SURCHARGE_RATIO" in alert_types
    assert "ACTIVE_RESOURCE_MONITOR" in alert_types
    with pytest.raises(PermissionError):
        pad.scan_composite_operational_anomalies(token="tok", user_roles=["ADM"])
