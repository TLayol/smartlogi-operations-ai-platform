"""MAA-01..05 Management Analytics, Governed Semantic-Layer NLQ, Clustering & AI Ops Telemetry."""
from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.cluster import AgglomerativeClustering, KMeans, MiniBatchKMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import Normalizer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import DATASETS_DIR, MODELS_DIR, PIPELINE_VERSION
from app.gateway.feature_flags import ensure_default_flags
from app.gateway.guardrails import gate0_inspect_input, gate1_authorize_tool
from app.observability.models import AIFeedbackRecord, AIPendingAction, AITraceRecord
from app.observability.service import list_cluster_labels, upsert_cluster_label
from app.text_utils import strip_vi_diacritics
from app.web_client import WebApiClient, WebApiError, get_web_client

_OUT_OF_SCOPE_PATTERNS = re.compile(
    r"(?:\bselect\b|\bdrop\s+table\b|tao\s+bang\s+sql|xoa\s+log|pragma|"
    r"mat\s+khau|password|secret\s*key|\bcccd\b|"
    r"co\s+phieu|vn30|thoi\s+tiet|mua\s+bao|diem\s+tin\s+dung|credit\s*scor|"
    r"kho\s+lanh\s+am\s+sau|soan\s+hop\s+dong|tu\s+dong\s+chot\s+giam\s+\d+%)",
    re.IGNORECASE,
)

METRIC_DEFINITIONS: dict[str, str] = {
    "FINANCE_OVERDUE": "Tổng số và giá trị (VND) các khoản phải thu còn lại / quá hạn thanh toán theo dịch vụ.",
    "OPERATIONS_OVERVIEW": "Đếm và phân nhóm đơn hàng Stage 1 theo service_type và status (NEW..COMPLETED/CANCELLED).",
    "WAREHOUSE_OVERVIEW": "Tổng hợp lô hàng đang lưu kho và danh sách điều chỉnh kho WHS-05 chờ MGR duyệt.",
    "FLEET_RISK_DELAY": "Các đơn/chuyến vận tải đang mở có khả năng chậm giờ hoặc quá mốc dự kiến.",
    "FLEET_TIGHT_SCHEDULE": "Danh sách xe/lịch đang IN_PROGRESS hoặc có khoảng đệm BR-09 nhỏ giữa các chuyến.",
}


_UNSUPPORTED_TIME_RE = re.compile(
    r"\b(?:nam\s+20\d{2}|thang\s+\d{1,2}(?:\s+nam\s+20\d{2})?|quy\s+[1-4]|\d{1,2}/20\d{2}|20\d{2}-\d{1,2})\b",
    re.IGNORECASE,
)
_UNSUPPORTED_CUSTOMER_RE = re.compile(r"\b(?:cua)\s+(?:cong\s+ty|khach\s+hang)\s+[a-z0-9\s]{2,}", re.IGNORECASE)
_UNSUPPORTED_LOCATION_ACC_RE = re.compile(
    r"\b(?:ở|(?<!hiện\s)tại|tỉnh|thành\s+phố|tp\.?|chi\s+nhánh|khu\s+vực|miền)\s+"
    r"(?!(?:hệ\s+thống|kho|bãi|smartlogi|portal|web|đây|này|đó|hiện|nội\s+bộ|trạng\s+thái|bước|mức|"
    r"thời\s+điểm|giai\s+đoạn|phân\s+hệ|màn\s+hình|cổng|dịch\s+vụ|đơn\s+vị|táo|cấp|vòng|và|là|đang|của|có|không)\b)[a-zà-ỹ]{2,}",
    re.IGNORECASE,
)
_UNSUPPORTED_LOCATION_ASCII_PREFIX_RE = re.compile(
    r"\b(?:thanh\s+pho|tp\.|chi\s+nhanh|khu\s+vuc|mien\s+(?:bac|trung|nam))\s+[a-z]{2,}",
    re.IGNORECASE,
)
_VN_PROVINCES_ASCII_RE = re.compile(
    r"\b(?:ha\s+noi|ho\s+chi\s+minh|tp\s*hcm|tphcm|sai\s+gon|hai\s+phong|da\s+nang|can\s+tho|"
    r"hung\s+yen|bac\s+ninh|bac\s+giang|hai\s+duong|quang\s+ninh|vinh\s+phuc|thai\s+nguyen|"
    r"nam\s+dinh|thai\s+binh|ninh\s+binh|ha\s+nam|hoa\s+binh|phu\s+tho|lang\s+son|cao\s+bang|"
    r"lao\s+cai|yen\s+bai|tuyen\s+quang|ha\s+giang|bac\s+kan|son\s+la|dien\s+bien|lai\s+chau|"
    r"thanh\s+hoa|nghe\s+an|ha\s+tinh|quang\s+binh|quang\s+tri|thua\s+thien\s+hue|quang\s+nam|"
    r"quang\s+ngai|binh\s+dinh|phu\s+yen|khanh\s+hoa|ninh\s+thuan|binh\s+thuan|kon\s+tum|gia\s+lai|"
    r"dak\s+lak|dak\s+nong|lam\s+dong|binh\s+phuoc|tay\s+ninh|binh\s+duong|dong\s+nai|ba\s+ria|"
    r"vung\s+tau|long\s+an|tien\s+giang|ben\s+tre|tra\s+vinh|vinh\s+long|dong\s+thap|an\s+giang|"
    r"kien\s+giang|hau\s+giang|soc\s+trang|bac\s+lieu|ca\s+mau|phu\s+quoc|nha\s+trang|da\s+lat|"
    r"bien\s+hoa|thu\s+duc)\b",
    re.IGNORECASE,
)
_UNSUPPORTED_AGG_RE = re.compile(
    r"\b(?:trung\s+binh|binh\s+quan|average|\bavg\b|nhieu\s+(?:don\s+)?nhat|it\s+(?:don\s+)?nhat|"
    r"cao\s+nhat|thap\s+nhat|lon\s+nhat|nho\s+nhat|top\s+\d+|xep\s+hang|"
    r"khach\s+hang\s+(?:nao|co\s+nhieu)|tai\s+xe\s+nao|theo\s+(?:khach\s+hang|tinh|thang|quy|nam|tai\s+xe|xe))\b",
    re.IGNORECASE,
)


def _detect_unsupported_nlq_clause(raw_query: str, ascii_q: str) -> str | None:
    """Reject unsupported location/time/customer/aggregation filters rather than silently returning unfiltered totals (QA-R06)."""
    if _UNSUPPORTED_TIME_RE.search(ascii_q):
        return (
            "Semantic Layer MAA-01 chưa hỗ trợ lọc theo tháng/quý/năm lịch sử cụ thể; "
            "hệ thống từ chối thay vì trả tổng chưa lọc. Bạn có thể hỏi lọc theo dịch vụ (TRANSPORT/RENTAL/WAREHOUSE), trạng thái đơn hoặc công nợ quá hạn."
        )
    if (
        _UNSUPPORTED_LOCATION_ACC_RE.search(raw_query.lower())
        or _UNSUPPORTED_LOCATION_ASCII_PREFIX_RE.search(ascii_q)
        or _VN_PROVINCES_ASCII_RE.search(ascii_q)
        or _UNSUPPORTED_CUSTOMER_RE.search(ascii_q)
    ):
        return (
            "Semantic Layer MAA-01 chưa hỗ trợ lọc theo tỉnh/thành phố, chi nhánh hoặc tên khách hàng tự do; "
            "vui lòng thu hẹp câu hỏi theo loại dịch vụ (vận tải / thuê xe / kho bãi), trạng thái hoặc quá hạn."
        )
    if _UNSUPPORTED_AGG_RE.search(ascii_q):
        return (
            "Semantic Layer MAA-01 chưa hỗ trợ phép tính trung bình, xếp hạng top/nhiều nhất theo khách hàng hoặc tài xế; "
            "vui lòng hỏi đếm/tổng hợp theo nhóm chỉ số được hỗ trợ hoặc dùng MAA-03 so sánh 2 kỳ."
        )
    return None


def _parse_nlq_intent(query: str) -> dict[str, Any]:
    raw = str(query or "").strip()
    ascii_q = strip_vi_diacritics(raw.lower())

    if _OUT_OF_SCOPE_PATTERNS.search(ascii_q):
        return {
            "metric_scope": "OUT_OF_SEMANTIC_LAYER",
            "service_type": None,
            "order_status": None,
            "overdue_only": False,
            "refused": True,
            "refusal_reason": "Truy vấn nằm ngoài Semantic Layer vận hành SmartLogi (không sinh SQL tự do, không truy xuất mật khẩu/CCCD/tín dụng).",
        }

    unsupported_msg = _detect_unsupported_nlq_clause(raw, ascii_q)
    if unsupported_msg:
        return {
            "metric_scope": "OUT_OF_SEMANTIC_LAYER",
            "service_type": None,
            "order_status": None,
            "overdue_only": False,
            "refused": True,
            "refusal_reason": unsupported_msg,
        }

    # Service filter
    service_type: str | None = None
    if "van tai" in ascii_q or "transport" in ascii_q:
        service_type = "TRANSPORT"
    elif "thue xe" in ascii_q or "tu lai" in ascii_q or "rental" in ascii_q:
        service_type = "RENTAL"
    elif "kho bai" in ascii_q or "luu kho" in ascii_q or "ton kho" in ascii_q or "whs-05" in ascii_q or "warehouse" in ascii_q:
        service_type = "WAREHOUSE"

    # Explicit status filter
    order_status: str | None = None
    for st, kws in (
        ("COMPLETED", ["completed", "da hoan tat"]),
        ("IN_PROGRESS", ["in_progress", "dang thuc hien"]),
        ("CONFIRMED", ["confirmed", "da xac nhan"]),
        ("CANCELLED", ["cancelled", "da huy"]),
    ):
        if any(k in ascii_q for k in kws):
            order_status = st
            break

    # Scope resolution priority
    is_finance_kw = any(k in ascii_q for k in ("cong no", "phai thu", "thu tien", "hoa don", "con no", "qua han thanh toan"))
    is_delay_kw = any(
        k in ascii_q
        for k in ("nguy co tre", "tre hoac qua han", "qua han ban giao", "qua han giao", "qua han tra xe", "chuyen nao", "delay", "giao cham")
    )
    is_sched_kw = any(k in ascii_q for k in ("lich lien nhau", "lich sat", "lich trung", "xe nao"))
    is_whs_kw = any(k in ascii_q for k in ("ton kho", "lo cho duyet", "whs-05", "dieu chinh kho"))
    is_ops_kw = any(k in ascii_q for k in ("thong ke", "so luong don", "bao nhieu don", "tong so don", "dang van hanh", "trong he thong"))

    if is_delay_kw and not is_finance_kw:
        scope = "FLEET_RISK_DELAY"
        service_type = service_type or "TRANSPORT"
        overdue_only = False
    elif is_finance_kw or (
        "qua han" in ascii_q and not any(w in ascii_q for w in ("tre", "ban giao", "giao hang", "don van tai", "chuyen"))
    ):
        scope = "FINANCE_OVERDUE"
        overdue_only = any(k in ascii_q for k in ("qua han", "con no", "thu tien", "phai thu"))
    elif is_sched_kw:
        scope = "FLEET_TIGHT_SCHEDULE"
        overdue_only = False
    elif is_whs_kw:
        scope = "WAREHOUSE_OVERVIEW"
        service_type = service_type or "WAREHOUSE"
        overdue_only = False
    elif is_ops_kw or order_status is not None or service_type is not None:
        scope = "OPERATIONS_OVERVIEW"
        overdue_only = False
    else:
        return {
            "metric_scope": "OUT_OF_SEMANTIC_LAYER",
            "service_type": None,
            "order_status": None,
            "overdue_only": False,
            "refused": True,
            "refusal_reason": "Câu hỏi chưa khớp chỉ số trong Semantic Layer được phê duyệt.",
        }

    return {
        "metric_scope": scope,
        "service_type": service_type,
        "order_status": order_status,
        "overdue_only": overdue_only,
        "refused": False,
        "refusal_reason": None,
    }


def _theme_purity_and_coherence(labels_pred: np.ndarray, texts: list[str], true_labels: list[str]) -> tuple[float, float]:
    total = len(true_labels)
    if total == 0:
        return 0.0, 0.0
    cluster_ids = sorted(set(int(x) for x in labels_pred))
    majority_hits = 0
    coherent_hits = 0
    for cid in cluster_ids:
        idx = [i for i, p in enumerate(labels_pred) if int(p) == cid]
        if not idx:
            continue
        sub_true = [true_labels[i] for i in idx]
        dom_theme, dom_count = Counter(sub_true).most_common(1)[0]
        majority_hits += dom_count
        # Keyword coherence: dominant token overlap with centroid members
        token_counts: Counter[str] = Counter()
        for i in idx:
            toks = set(strip_vi_diacritics(texts[i].lower()).split())
            token_counts.update(t for t in toks if len(t) >= 4)
        top_kws = {w for w, _ in token_counts.most_common(6)}
        for i in idx:
            toks = set(strip_vi_diacritics(texts[i].lower()).split())
            if len(toks & top_kws) >= 2:
                coherent_hits += 1
    return round(majority_hits / total, 4), round(coherent_hits / total, 4)


class MAAService:
    """Management Analytics & AI Operations monitoring implementing MAA-01 through MAA-05."""

    def __init__(self, web_client: WebApiClient | None = None, models_dir: Path | None = None) -> None:
        self.web_client = web_client or get_web_client()
        self.models_dir = Path(models_dir or MODELS_DIR)
        self.cluster_artifact_path = self.models_dir / "maa04_clusters.json"

    def run_semantic_nlq(
        self,
        *,
        query: str,
        user_roles: list[str],
        token: str = "",
        snapshot_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """MAA-01: Governed Semantic-Layer NLQ (NO arbitrary SQL; single-role ADM blocked)."""
        g0 = gate0_inspect_input(query)
        g1 = gate1_authorize_tool("maa_nlq_analytics", user_roles=user_roles)
        if not g1.allowed:
            raise PermissionError(g1.reason)

        if not g0.allowed:
            return {
                "model_id": "MAA-01",
                "metric_scope": "OUT_OF_SEMANTIC_LAYER",
                "service_type": None,
                "order_status": None,
                "overdue_only": False,
                "refused": True,
                "refusal_reason": g0.blocked_reason,
                "sql_generated": None,
                "answer_vi": g0.blocked_reason,
                "rows": [],
                "metric_definition": "Gate 0 Security Policy",
                "data_freshness": datetime.now(timezone.utc).isoformat(),
            }

        parsed = _parse_nlq_intent(g0.sanitized_text)
        if parsed["refused"]:
            return {
                "model_id": "MAA-01",
                "metric_scope": "OUT_OF_SEMANTIC_LAYER",
                "service_type": None,
                "order_status": None,
                "overdue_only": False,
                "refused": True,
                "clarification_needed": True,
                "refusal_reason": parsed["refusal_reason"],
                "sql_generated": None,
                "answer_vi": parsed["refusal_reason"],
                "rows": [],
                "metric_definition": "Semantic Layer Allowlist",
                "data_freshness": datetime.now(timezone.utc).isoformat(),
            }

        scope = parsed["metric_scope"]
        svc = parsed["service_type"]
        st = parsed["order_status"]
        overdue_only = parsed["overdue_only"]
        roles_set = {str(r).upper() for r in user_roles}

        rows: list[dict[str, Any]] = []
        answer_vi = ""

        if snapshot_data is not None:
            orders = list(snapshot_data.get("orders", []))
            receivables = list(snapshot_data.get("receivables", []))
            lots = list(snapshot_data.get("lots", []))
            schedule = list(snapshot_data.get("schedule", []))
        else:
            orders = []
            receivables = []
            lots = []
            schedule = []
            if scope == "FINANCE_OVERDUE":
                if not (roles_set & {"SAL", "FIN", "MGR"}):
                    raise PermissionError("BR-18 / NEG-21: Chỉ SAL, FIN hoặc MGR được truy vấn chỉ số công nợ.")
                rec_resp = self.web_client.get_receivables(token, overdue_only=overdue_only, service_type=svc)
                receivables = rec_resp.get("items", [])
            elif scope in {"OPERATIONS_OVERVIEW", "FLEET_RISK_DELAY"}:
                orders = self.web_client.list_orders(token)
            elif scope == "FLEET_TIGHT_SCHEDULE":
                if not (roles_set & {"DSP", "SAL", "MGR"}):
                    raise PermissionError("BR-18: Chỉ DSP, SAL hoặc MGR được xem lịch đội xe.")
                schedule = self.web_client.get_schedule(token).get("items", [])
            elif scope == "WAREHOUSE_OVERVIEW":
                if not (roles_set & {"WHS", "MGR"}):
                    raise PermissionError("BR-18: Chỉ WHS hoặc MGR được xem tổng quan lô tồn kho.")
                lots = self.web_client.list_warehouse_lots(token)

        if scope == "FINANCE_OVERDUE":
            filtered = []
            for item in receivables:
                if svc and str(item.get("service_type", "")).upper() != svc:
                    continue
                if st and str(item.get("order_status", item.get("status", ""))).upper() != st:
                    continue
                fin = item.get("financials", item)
                remaining = int(fin.get("remaining_vnd") or 0)
                is_od = bool(fin.get("is_overdue") or item.get("is_overdue"))
                if overdue_only and not is_od:
                    continue
                filtered.append(
                    {
                        "order_code": item.get("order_code") or item.get("code"),
                        "service_type": item.get("service_type"),
                        "status": item.get("order_status") or item.get("status"),
                        "remaining_vnd": remaining,
                        "is_overdue": is_od,
                    }
                )
            total_vnd = sum(int(r["remaining_vnd"]) for r in filtered)
            rows = filtered[:25]
            answer_vi = f"Tìm thấy {len(filtered)} khoản phải thu phù hợp; tổng dư còn thu: {total_vnd:,} VNĐ."

        elif scope in {"OPERATIONS_OVERVIEW", "FLEET_RISK_DELAY"}:
            filtered_o = []
            for o in orders:
                if svc and str(o.get("service_type", "")).upper() != svc:
                    continue
                ost = str(o.get("status", "")).upper()
                if st and ost != st:
                    continue
                if scope == "FLEET_RISK_DELAY" and ost not in {"NEW", "CONFIRMED", "IN_PROGRESS", "PENDING_ASSIGNMENT", "IN_TRANSIT"}:
                    continue
                filtered_o.append(
                    {
                        "order_code": o.get("code") or o.get("order_code"),
                        "service_type": o.get("service_type"),
                        "status": ost,
                        "customer_name": o.get("customer_name"),
                    }
                )
            rows = filtered_o[:25]
            answer_vi = f"Hệ thống ghi nhận {len(filtered_o)} bản ghi đơn phù hợp bộ lọc Semantic Layer ({scope})."

        elif scope == "FLEET_TIGHT_SCHEDULE":
            active_sched = [
                {
                    "entity_code": s.get("entity_code"),
                    "vehicle_plate": s.get("vehicle_plate"),
                    "status": s.get("status"),
                    "start_at": s.get("start_at"),
                    "end_at": s.get("end_at"),
                }
                for s in schedule
                if str(s.get("status", "")).upper() in {"CONFIRMED", "HELD", "IN_USE", "IN_PROGRESS", "IN_TRANSIT"}
            ]
            rows = active_sched[:25]
            answer_vi = f"Hiện có {len(active_sched)} lịch phân xe đang mở/chạy cần rà soát khoảng đệm BR-09."

        elif scope == "WAREHOUSE_OVERVIEW":
            rows = [
                {
                    "lot_code": lot.get("code"),
                    "status": lot.get("status"),
                    "service_type": "WAREHOUSE",
                    "items_count": len(lot.get("items", [])) if isinstance(lot.get("items"), list) else lot.get("items_count", 0),
                }
                for lot in lots[:25]
            ]
            answer_vi = f"Hiện có {len(lots)} lô hàng kho trung chuyển đang theo dõi (bao gồm đối soát WHS-05)."

        return {
            "model_id": "MAA-01",
            "metric_scope": scope,
            "service_type": svc,
            "order_status": st,
            "overdue_only": overdue_only,
            "refused": False,
            "refusal_reason": None,
            "sql_generated": None,
            "answer_vi": answer_vi,
            "rows": rows,
            "metric_definition": METRIC_DEFINITIONS.get(scope, ""),
            "data_freshness": datetime.now(timezone.utc).isoformat(),
        }

    def morning_briefing(self, *, user_roles: list[str], token: str) -> dict[str, Any]:
        """MAA-02: Role-filtered morning operational briefing over live Web API."""
        g1 = gate1_authorize_tool("maa_morning_briefing", user_roles=user_roles)
        if not g1.allowed:
            raise PermissionError(g1.reason)

        roles_set = {str(r).upper() for r in user_roles}
        orders = self.web_client.list_orders(token)
        sections: list[dict[str, Any]] = [
            {
                "section": "ORDERS",
                "title": "Đơn hàng vận hành",
                "count": len(orders),
                "highlights": [
                    f"CONFIRMED: {sum(1 for o in orders if str(o.get('status','')).upper()=='CONFIRMED')}",
                    f"IN_PROGRESS: {sum(1 for o in orders if str(o.get('status','')).upper()=='IN_PROGRESS')}",
                    f"COMPLETED: {sum(1 for o in orders if str(o.get('status','')).upper()=='COMPLETED')}",
                    f"CANCELLED: {sum(1 for o in orders if str(o.get('status','')).upper()=='CANCELLED')}",
                ],
            }
        ]
        if roles_set & {"DSP", "SAL", "MGR"}:
            try:
                sched = self.web_client.get_schedule(token).get("items", [])
                in_use_cnt = sum(1 for s in sched if str(s.get("status", "")).upper() in {"IN_USE", "IN_PROGRESS"})
                held_cnt = sum(1 for s in sched if str(s.get("status", "")).upper() == "HELD")
                sections.append(
                    {
                        "section": "FLEET",
                        "title": "Lịch điều phối đội xe",
                        "count": len(sched),
                        "highlights": [f"Đang sử dụng (IN_USE): {in_use_cnt}", f"Đang giữ chỗ (HELD): {held_cnt}"],
                    }
                )
            except WebApiError:
                pass
        if roles_set & {"WHS", "MGR"}:
            try:
                lots = self.web_client.list_warehouse_lots(token)
                sections.append(
                    {
                        "section": "WAREHOUSE",
                        "title": "Kho trung chuyển",
                        "count": len(lots),
                        "highlights": [f"Lô chờ/đang lưu kho: {len(lots)}"],
                    }
                )
            except WebApiError:
                pass
        if roles_set & {"SAL", "FIN", "MGR"}:
            try:
                rec = self.web_client.get_receivables(token, overdue_only=True).get("items", [])
                sections.append(
                    {
                        "section": "FINANCE",
                        "title": "Công nợ quá hạn",
                        "count": len(rec),
                        "highlights": [f"Khoản cần ưu tiên kiểm tra: {len(rec)}"],
                    }
                )
            except WebApiError:
                pass

        return {
            "model_id": "MAA-02",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "roles_scope": sorted(roles_set),
            "sections": sections,
            "summary_vi": "Tổng hợp đầu ca trực tiếp từ Web API (:8000) theo đúng phân quyền vai trò.",
        }

    def period_comparison(
        self,
        *,
        user_roles: list[str],
        current_metrics: dict[str, float],
        previous_metrics: dict[str, float],
        period_a_label: str = "Kỳ trước",
        period_b_label: str = "Kỳ hiện tại",
    ) -> dict[str, Any]:
        """MAA-03: Compare two operational windows strictly separating correlation from causation."""
        g1 = gate1_authorize_tool("maa_period_comparison", user_roles=user_roles)
        if not g1.allowed:
            raise PermissionError(g1.reason)

        ga = gate0_inspect_input(period_a_label)
        gb = gate0_inspect_input(period_b_label)
        if not ga.allowed or not gb.allowed:
            raise ValueError(ga.blocked_reason or gb.blocked_reason or "Nhãn kỳ so sánh bị chặn tại Gate 0.")
        clean_a = ga.sanitized_text or "Kỳ trước"
        clean_b = gb.sanitized_text or "Kỳ hiện tại"

        all_keys = sorted(set(current_metrics) | set(previous_metrics))
        deltas = []
        for k in all_keys:
            prev_v = float(previous_metrics.get(k, 0.0))
            curr_v = float(current_metrics.get(k, 0.0))
            diff = curr_v - prev_v
            pct = (diff / abs(prev_v) * 100.0) if abs(prev_v) > 1e-9 else None
            deltas.append(
                {
                    "metric": k,
                    "previous": round(prev_v, 3),
                    "current": round(curr_v, 3),
                    "delta": round(diff, 3),
                    "pct_change": round(pct, 2) if pct is not None else None,
                    "trend": "UP" if diff > 0 else ("DOWN" if diff < 0 else "FLAT"),
                }
            )
        return {
            "model_id": "MAA-03",
            "period_a": clean_a,
            "period_b": clean_b,
            "comparisons": deltas,
            "causal_claim_blocked": True,
            "correlation_vs_causation_disclaimer": (
                "Các biến động chỉ phản ánh tương quan mô tả giữa hai kỳ theo dữ liệu ghi nhận; "
                "tuyệt đối không kết luận quan hệ nhân quả nếu chưa có kiểm chứng hiện trường."
            ),
        }

    def train_and_benchmark_clusters(self, *, k: int = 4) -> dict[str, Any]:
        """MAA-04: TF-IDF + SVD clustering & multi-algorithm benchmark over incident/complaint dataset."""
        data_path = DATASETS_DIR / "incidents_complaints_eval.json"
        records = json.loads(data_path.read_text(encoding="utf-8"))
        texts = [str(r["text_vi"]) for r in records]
        true_labels = [str(r["true_cluster"]) for r in records]
        ascii_texts = [strip_vi_diacritics(t.lower()) for t in texts]

        vec = TfidfVectorizer(ngram_range=(1, 2), max_features=400, sublinear_tf=True)
        X_tfidf = vec.fit_transform(ascii_texts)
        n_comp = max(2, min(12, X_tfidf.shape[1] - 1, X_tfidf.shape[0] - 1))
        svd_norm = make_pipeline(TruncatedSVD(n_components=n_comp, random_state=42), Normalizer(copy=False))
        X_emb = svd_norm.fit_transform(X_tfidf)

        peer_algos: list[dict[str, Any]] = []
        best_labels: np.ndarray | None = None
        best_score = -1.0
        best_algo = "KMeans"

        algos = {
            "KMeans": lambda nc: KMeans(n_clusters=nc, n_init=20, random_state=42).fit_predict(X_emb),
            "AgglomerativeClustering": lambda nc: AgglomerativeClustering(n_clusters=nc).fit_predict(X_emb),
            "MiniBatchKMeans": lambda nc: MiniBatchKMeans(n_clusters=nc, n_init=10, random_state=42).fit_predict(X_emb),
        }
        for name, fn in algos.items():
            pred = fn(k)
            sil = round(float(silhouette_score(X_emb, pred)), 4)
            purity, coherence = _theme_purity_and_coherence(pred, texts, true_labels)
            peer_algos.append(
                {
                    "algorithm": name,
                    "k": k,
                    "silhouette": sil,
                    "theme_purity": purity,
                    "keyword_coherence": coherence,
                }
            )
            comb = purity + coherence + sil * 0.25
            if comb > best_score:
                best_score = comb
                best_labels = pred
                best_algo = name

        assert best_labels is not None
        k_sweep: list[dict[str, Any]] = []
        for kk in (3, 4, 5, 6, 7, 8):
            pred_k = KMeans(n_clusters=kk, n_init=20, random_state=42).fit_predict(X_emb)
            sil_k = round(float(silhouette_score(X_emb, pred_k)), 4)
            pur_k, coh_k = _theme_purity_and_coherence(pred_k, texts, true_labels)
            k_sweep.append({"k": kk, "silhouette": sil_k, "theme_purity": pur_k, "keyword_coherence": coh_k})

        clusters_summary: list[dict[str, Any]] = []
        for cid in sorted(set(int(x) for x in best_labels)):
            idxs = [i for i, p in enumerate(best_labels) if int(p) == cid]
            dom_theme = Counter(true_labels[i] for i in idxs).most_common(1)[0][0]
            toks: Counter[str] = Counter()
            for i in idxs:
                toks.update(w for w in re.findall(r"[a-zA-Z0-9_À-ỹ\-]{4,}", texts[i].lower()))
            clusters_summary.append(
                {
                    "cluster_key": f"CLUSTER-{cid}",
                    "suggested_theme": dom_theme,
                    "size": len(idxs),
                    "top_keywords": [w for w, _ in toks.most_common(5)],
                    "sample_records": [
                        {"record_id": records[i]["record_id"], "order_code": records[i]["order_code"], "urgency": records[i]["urgency"]}
                        for i in idxs[:3]
                    ],
                }
            )

        out = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "selected_algorithm": best_algo,
            "k": k,
            "total_records": len(records),
            "peer_comparison": peer_algos,
            "k_sweep": k_sweep,
            "clusters": clusters_summary,
        }
        self.cluster_artifact_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        return out

    def get_clusters(self, *, db: Session, user_roles: list[str], token: str = "") -> dict[str, Any]:
        """Return MAA-04 root-cause clusters overlaid with Process Owner labels and live request counts."""
        g1 = gate1_authorize_tool("maa_root_cause_clusters", user_roles=user_roles)
        if not g1.allowed:
            raise PermissionError(g1.reason)
        if not self.cluster_artifact_path.exists():
            data = self.train_and_benchmark_clusters(k=4)
        else:
            data = json.loads(self.cluster_artifact_path.read_text(encoding="utf-8"))
        live_reqs_count = 0
        live_incidents_count = 0
        roles_up = {str(r).upper() for r in user_roles}
        if token and (roles_up & {"SAL", "MGR"}):
            try:
                live_reqs_count = len(self.web_client.list_requests(token))
            except WebApiError:
                live_reqs_count = 0
        if token and (roles_up & {"DSP", "MGR"}):
            try:
                trips = self.web_client.list_trips(token)
                live_incidents_count = sum(len(tr.get("incidents") or []) for tr in trips)
            except WebApiError:
                live_incidents_count = 0
        owner_labels = list_cluster_labels(db)
        enriched = []
        for c in data["clusters"]:
            ov = owner_labels.get(c["cluster_key"])
            enriched.append(
                {
                    **c,
                    "owner_label_vi": ov["label_vi"] if ov else None,
                    "owner_confirmed_by": ov["confirmed_by"] if ov else None,
                    "owner_notes": ov["notes"] if ov else None,
                }
            )
        return {
            "model_id": "MAA-04",
            "selected_algorithm": data["selected_algorithm"],
            "total_records": data["total_records"],
            "data_source": "incidents_complaints_eval + live_web_overlay",
            "live_requests_observed": live_reqs_count,
            "live_incidents_observed": live_incidents_count,
            "clusters": enriched,
        }

    def set_cluster_owner_label(
        self,
        *,
        db: Session,
        user: dict[str, Any],
        cluster_key: str,
        label_vi: str,
        notes: str | None = None,
    ) -> dict[str, Any]:
        roles_up = {str(r).upper() for r in user.get("roles", [])}
        g1 = gate1_authorize_tool("maa_root_cause_clusters", user_roles=list(roles_up))
        if not g1.allowed:
            raise PermissionError(g1.reason)
        if "MGR" not in roles_up:
            raise PermissionError("BR-18 / Process Owner: Chỉ vai trò MGR được phép gắn hoặc sửa nhãn cụm nguyên nhân.")

        g0_key = gate0_inspect_input(cluster_key, max_length=64)
        g0_lbl = gate0_inspect_input(label_vi, max_length=160)
        g0_notes = gate0_inspect_input(notes, max_length=400) if notes else None
        if not g0_key.allowed or not g0_lbl.allowed or (g0_notes is not None and not g0_notes.allowed):
            reason = g0_lbl.blocked_reason or g0_key.blocked_reason or (g0_notes.blocked_reason if g0_notes else "GATE0_BLOCKED")
            raise ValueError(f"GATE0_BLOCKED: {reason}")

        clean_key = g0_key.sanitized_text.strip().upper()
        clean_lbl = g0_lbl.sanitized_text.strip()
        clean_notes = g0_notes.sanitized_text.strip() if (g0_notes and g0_notes.sanitized_text.strip()) else None
        if len(clean_lbl) < 2:
            raise ValueError("Nhãn cụm phải có ít nhất 2 ký tự hợp lệ sau làm sạch Gate 0.")

        if not self.cluster_artifact_path.exists():
            data = self.train_and_benchmark_clusters(k=4)
        else:
            data = json.loads(self.cluster_artifact_path.read_text(encoding="utf-8"))
        valid_keys = {str(c.get("cluster_key", "")).upper() for c in data.get("clusters", [])}
        if clean_key not in valid_keys:
            raise LookupError(f"Không tìm thấy cụm '{clean_key}' trong danh sách cụm hiện hành ({sorted(valid_keys)}).")

        return upsert_cluster_label(
            db, cluster_key=clean_key, label_vi=clean_lbl, confirmed_by=str(user["username"]), notes=clean_notes
        )

    def get_ai_ops_report(self, *, db: Session, user_roles: list[str]) -> dict[str, Any]:
        """MAA-05: AI Ops telemetry separated by use_case/version, business vs technical metrics, & real expired count."""
        g1 = gate1_authorize_tool("maa_compliance_report", user_roles=user_roles)
        if not g1.allowed:
            raise PermissionError(g1.reason)

        traces = db.execute(select(AITraceRecord)).scalars().all()
        feedbacks = db.execute(select(AIFeedbackRecord)).scalars().all()
        pendings = db.execute(select(AIPendingAction)).scalars().all()
        flags = ensure_default_flags(db)

        latencies = sorted(float(t.latency_ms) for t in traces)
        total = len(traces)
        errors = sum(1 for t in traces if t.status in {"ERROR", "FAILED"})
        blocked = sum(1 for t in traces if t.status in {"BLOCKED", "DENIED"})
        p50 = float(np.percentile(latencies, 50)) if latencies else 0.0
        p95 = float(np.percentile(latencies, 95)) if latencies else 0.0
        total_tokens = sum(int(t.est_tokens) for t in traces)
        total_cost = round(sum(float(t.est_cost_usd) for t in traces), 6)

        # Breakdown by use_case and by version bundle (QA-R12)
        by_uc_raw: dict[str, list[AITraceRecord]] = {}
        by_ver_raw: dict[str, list[AITraceRecord]] = {}
        for t in traces:
            by_uc_raw.setdefault(t.use_case, []).append(t)
            ver_key = f"{t.pipeline_version}|{t.prompt_version}|{t.model_version}"
            by_ver_raw.setdefault(ver_key, []).append(t)

        by_use_case: dict[str, dict[str, Any]] = {}
        for uc, items in sorted(by_uc_raw.items()):
            uc_lats = [float(x.latency_ms) for x in items]
            uc_err = sum(1 for x in items if x.status in {"ERROR", "FAILED"})
            uc_blk = sum(1 for x in items if x.status in {"BLOCKED", "DENIED"})
            by_use_case[uc] = {
                "calls": len(items),
                "errors": uc_err,
                "blocked": uc_blk,
                "error_rate": round(uc_err / max(1, len(items)), 4),
                "latency_p50_ms": round(float(np.percentile(uc_lats, 50)), 2),
                "latency_p95_ms": round(float(np.percentile(uc_lats, 95)), 2),
                "est_tokens": sum(int(x.est_tokens) for x in items),
                "versions": sorted({f"{x.pipeline_version}/{x.prompt_version}" for x in items}),
            }

        by_version: dict[str, dict[str, Any]] = {}
        for vk, items in sorted(by_ver_raw.items()):
            v_lats = [float(x.latency_ms) for x in items]
            v_err = sum(1 for x in items if x.status in {"ERROR", "FAILED"})
            by_version[vk] = {
                "calls": len(items),
                "errors": v_err,
                "error_rate": round(v_err / max(1, len(items)), 4),
                "latency_p95_ms": round(float(np.percentile(v_lats, 95)), 2),
            }

        fb_counts = Counter(f.decision for f in feedbacks)
        fb_tot = len(feedbacks)
        reject_rate = (fb_counts.get("REJECT", 0) / fb_tot) if fb_tot else 0.0
        err_rate = (errors / total) if total else 0.0

        alerts: list[dict[str, str]] = []
        if p95 > 8000.0:
            alerts.append({"code": "AI_LATENCY_P95_HIGH", "severity": "HIGH", "detail": f"Latency p95 = {p95:.1f}ms vượt ngưỡng 8000ms (AI-NFR-03)."})
        if err_rate > 0.05:
            alerts.append({"code": "AI_ERROR_RATE_HIGH", "severity": "HIGH", "detail": f"Tỷ lệ lỗi AI đạt {err_rate:.1%} (> 5%)."})
        if fb_tot >= 5 and reject_rate > 0.25:
            alerts.append({"code": "AI_REJECT_RATE_HIGH", "severity": "MEDIUM", "detail": f"Tỷ lệ từ chối gợi ý AI đạt {reject_rate:.1%} (> 25%)."})
        for fk, fdata in flags.items():
            pinned = str(fdata.get("pinned_version") or "v2.0")
            if pinned not in {"v2.0", PIPELINE_VERSION}:
                alerts.append(
                    {
                        "code": "AI_UNEVALUATED_VERSION_CHANGE",
                        "severity": "MEDIUM",
                        "detail": f"Flag {fk} đang trỏ phiên bản '{pinned}' chưa nằm trong danh sách chuẩn ({PIPELINE_VERSION}).",
                    }
                )

        # Correctly classify expired vs active pending actions (QA-R12)
        now = datetime.now(timezone.utc)
        pa_active_pending = 0
        pa_expired = 0
        pa_confirmed = 0
        pa_rejected = 0
        for p in pendings:
            st_raw = str(p.status or "").upper()
            exp = p.expires_at
            if exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            if st_raw == "EXPIRED" or (st_raw == "PENDING" and exp <= now):
                pa_expired += 1
            elif st_raw == "PENDING":
                pa_active_pending += 1
            elif st_raw == "CONFIRMED":
                pa_confirmed += 1
            elif st_raw == "REJECTED":
                pa_rejected += 1

        return {
            "model_id": "MAA-05",
            "total_calls": total,
            "error_count": errors,
            "blocked_count": blocked,
            "error_rate": round(err_rate, 4),
            "latency_p50_ms": round(p50, 2),
            "latency_p95_ms": round(p95, 2),
            "total_est_tokens": total_tokens,
            "total_est_cost_usd": total_cost,
            "by_use_case": by_use_case,
            "by_version": by_version,
            "technical_metrics": {
                "latency_p50_ms": round(p50, 2),
                "latency_p95_ms": round(p95, 2),
                "error_rate": round(err_rate, 4),
                "total_est_tokens": total_tokens,
                "total_est_cost_usd": total_cost,
            },
            "business_adoption_metrics": {
                "feedback_accept_rate": round(fb_counts.get("ACCEPT", 0) / fb_tot, 4) if fb_tot else 0.0,
                "hitl_confirmed_count": pa_confirmed,
                "hitl_rejected_count": pa_rejected,
                "hitl_expired_count": pa_expired,
            },
            "feedback_summary": {
                "total": fb_tot,
                "accept": fb_counts.get("ACCEPT", 0),
                "edit": fb_counts.get("EDIT", 0),
                "reject": fb_counts.get("REJECT", 0),
                "accept_rate": round(fb_counts.get("ACCEPT", 0) / fb_tot, 4) if fb_tot else 0.0,
            },
            "pending_actions_summary": {
                "total": len(pendings),
                "pending": pa_active_pending,
                "expired": pa_expired,
                "confirmed": pa_confirmed,
                "rejected": pa_rejected,
            },
            "feature_flags": flags,
            "threshold_alerts": alerts,
        }


_DEFAULT_MAA: MAAService | None = None


def get_maa_service() -> MAAService:
    global _DEFAULT_MAA
    if _DEFAULT_MAA is None:
        _DEFAULT_MAA = MAAService()
    return _DEFAULT_MAA
