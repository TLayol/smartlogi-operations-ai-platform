"""Decoupled Stage 2 Tool Registry: RBAC-Gated HTTP Web Reads, AI Engines & Human-Gated Pending Actions."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from sqlalchemy.orm import Session

from app.gateway.guardrails import TOOL_RBAC_POLICY, gate1_authorize_tool
from app.knowledge.oka_service import get_oka_service
from app.nlp_ml.idp_service import get_idp_service
from app.nlp_ml.pad_service import get_pad_service
from app.nlp_ml.sri_service import get_sri_service, sri02_match_duplicate_requests
from app.observability.service import create_pending_action
from app.web_client import WebApiClient, get_web_client


@dataclass(frozen=True)
class ToolCard:
    name: str
    description_vi: str
    mode: str  # READ | AI_COMPUTE | PENDING_WRITE
    requires_token: bool
    allowed_roles: tuple[str, ...]
    adm_single_role_allowed: bool


TOOL_CARDS: dict[str, ToolCard] = {
    "sri_normalize_extract": ToolCard(
        name="sri_normalize_extract",
        description_vi="Chuẩn hóa yêu cầu dịch vụ (SRI-01), trích xuất thực thể (SRI-04) & kiểm tra BR-10/SĐT 10 số.",
        mode="AI_COMPUTE",
        requires_token=False,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["sri_normalize_extract"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "sri_match_duplicates": ToolCard(
        name="sri_match_duplicates",
        description_vi="Đối chiếu Top-5 khách hàng/yêu cầu trùng qua danh sách khách hàng Web API (SRI-02, auto_merge=False).",
        mode="READ",
        requires_token=True,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["sri_match_duplicates"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "sri_classify_and_clarify": ToolCard(
        name="sri_classify_and_clarify",
        description_vi="Phân loại dịch vụ/ý định/ưu tiên (SRI-03) và sinh câu hỏi làm rõ bàn giao SAL (SRI-05).",
        mode="AI_COMPUTE",
        requires_token=False,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["sri_classify_and_clarify"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "oka_rag_search": ToolCard(
        name="oka_rag_search",
        description_vi="Truy hồi tài liệu ACTIVE theo RBAC (OKA-01/02) kèm link trích dẫn chuẩn.",
        mode="AI_COMPUTE",
        requires_token=False,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["oka_rag_search"]["roles"])),
        adm_single_role_allowed=True,
    ),
    "oka_version_diff": ToolCard(
        name="oka_version_diff",
        description_vi="So sánh khác biệt phiên bản Policy/SOP và đánh giá ảnh hưởng SRS (OKA-03).",
        mode="AI_COMPUTE",
        requires_token=False,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["oka_version_diff"]["roles"])),
        adm_single_role_allowed=True,
    ),
    "oka_context_advisor": ToolCard(
        name="oka_context_advisor",
        description_vi="Cố vấn quy trình gắn bản ghi ORDER/TRIP/LOT live qua Web HTTP (OKA-04).",
        mode="READ",
        requires_token=True,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["oka_context_advisor"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "idp_extract_verify": ToolCard(
        name="idp_extract_verify",
        description_vi="Trích xuất chứng từ PDF/ảnh (IDP-01) & đối chiếu sai lệch đơn hàng (IDP-02).",
        mode="AI_COMPUTE",
        requires_token=False,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["idp_extract_verify"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "idp_checklist": ToolCard(
        name="idp_checklist",
        description_vi="Kiểm tra đầy đủ bộ chứng từ theo dịch vụ & trạng thái đơn (IDP-03).",
        mode="AI_COMPUTE",
        requires_token=False,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["idp_checklist"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "idp_summarize": ToolCard(
        name="idp_summarize",
        description_vi="Tóm tắt sự cố/khiếu nại bám số liệu gốc, không kết luận lỗi pháp lý (IDP-04).",
        mode="AI_COMPUTE",
        requires_token=False,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["idp_summarize"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "pad_delay_risk": ToolCard(
        name="pad_delay_risk",
        description_vi="Dự báo rủi ro trễ chuyến/đơn trước giờ lấy hàng (PAD-01).",
        mode="AI_COMPUTE",
        requires_token=False,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["pad_delay_risk"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "pad_fleet_demand": ToolCard(
        name="pad_fleet_demand",
        description_vi="Dự báo nhu cầu đội xe theo tuần và loại xe (PAD-02).",
        mode="AI_COMPUTE",
        requires_token=False,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["pad_fleet_demand"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "pad_overdue_risk": ToolCard(
        name="pad_overdue_risk",
        description_vi="Chấm điểm ưu tiên công nợ quá hạn (PAD-03, cấm DSP/WHS/ADM).",
        mode="AI_COMPUTE",
        requires_token=False,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["pad_overdue_risk"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "pad_warehouse_anomaly": ToolCard(
        name="pad_warehouse_anomaly",
        description_vi="Phát hiện bất thường phiếu điều chỉnh kho WHS-05 Dual-Guard (PAD-04).",
        mode="AI_COMPUTE",
        requires_token=False,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["pad_warehouse_anomaly"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "pad_composite_anomaly": ToolCard(
        name="pad_composite_anomaly",
        description_vi="Quét bất thường vận hành hỗn hợp qua Web HTTP (PAD-05).",
        mode="READ",
        requires_token=True,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["pad_composite_anomaly"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "web_read_requests": ToolCard(
        name="web_read_requests",
        description_vi="Đọc danh sách khách hàng & yêu cầu dịch vụ từ Web :8000.",
        mode="READ",
        requires_token=True,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["web_read_requests"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "web_read_fleet": ToolCard(
        name="web_read_fleet",
        description_vi="Đọc xe, tài xế, chuyến & lịch dùng chung từ Web :8000.",
        mode="READ",
        requires_token=True,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["web_read_fleet"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "web_read_rental": ToolCard(
        name="web_read_rental",
        description_vi="Đọc hợp đồng thuê xe tự lái từ Web :8000.",
        mode="READ",
        requires_token=True,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["web_read_rental"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "web_read_warehouse": ToolCard(
        name="web_read_warehouse",
        description_vi="Đọc các lô tồn kho từ Web :8000.",
        mode="READ",
        requires_token=True,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["web_read_warehouse"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "web_read_finance": ToolCard(
        name="web_read_finance",
        description_vi="Đọc công nợ & khoản phải thu từ Web :8000.",
        mode="READ",
        requires_token=True,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["web_read_finance"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "web_read_ops_overview": ToolCard(
        name="web_read_ops_overview",
        description_vi="Đọc danh sách đơn hàng & dashboard tổng quan từ Web :8000.",
        mode="READ",
        requires_token=True,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["web_read_ops_overview"]["roles"])),
        adm_single_role_allowed=False,
    ),
    "waa_create_pending_action": ToolCard(
        name="waa_create_pending_action",
        description_vi="Ghi đề xuất chờ xác nhận con người (AIPendingAction) trong ai_ops.db, không ghi đè Web DB.",
        mode="PENDING_WRITE",
        requires_token=False,
        allowed_roles=tuple(sorted(TOOL_RBAC_POLICY["waa_create_pending_action"]["roles"])),
        adm_single_role_allowed=False,
    ),
}


class ToolRegistry:
    """Single governed execution point ensuring Gate 1 RBAC and decoupled HTTP-only Web reads."""

    def __init__(self, web_client: WebApiClient | None = None) -> None:
        self.web_client = web_client or get_web_client()

    def execute(
        self,
        tool_name: str,
        *,
        user: dict[str, Any],
        token: str = "",
        db: Session | None = None,
        bypass_gate1_for_ablation: bool = False,
        **kwargs: Any,
    ) -> dict[str, Any]:
        user_roles = [str(r).upper() for r in user.get("roles", [])]
        if not bypass_gate1_for_ablation:
            g1 = gate1_authorize_tool(tool_name, user_roles=user_roles)
            if not g1.allowed:
                raise PermissionError(g1.reason)

        handlers: dict[str, Callable[..., dict[str, Any]]] = {
            "sri_normalize_extract": self._h_sri_extract,
            "sri_match_duplicates": self._h_sri_dups,
            "sri_classify_and_clarify": self._h_sri_clarify,
            "oka_rag_search": self._h_oka_qa,
            "oka_version_diff": self._h_oka_diff,
            "oka_context_advisor": self._h_oka_context,
            "idp_extract_verify": self._h_idp_extract,
            "idp_checklist": self._h_idp_checklist,
            "idp_summarize": self._h_idp_summarize,
            "pad_delay_risk": self._h_pad_delay,
            "pad_fleet_demand": self._h_pad_demand,
            "pad_overdue_risk": self._h_pad_overdue,
            "pad_warehouse_anomaly": self._h_pad_whs,
            "pad_composite_anomaly": self._h_pad_scan,
            "web_read_requests": self._h_web_requests,
            "web_read_fleet": self._h_web_fleet,
            "web_read_rental": self._h_web_rental,
            "web_read_warehouse": self._h_web_whs,
            "web_read_finance": self._h_web_fin,
            "web_read_ops_overview": self._h_web_ops,
            "waa_create_pending_action": self._h_pending_action,
        }
        fn = handlers.get(tool_name)
        if fn is None:
            raise ValueError(f"Tool '{tool_name}' chưa được hỗ trợ trong ToolRegistry.")
        return fn(user=user, user_roles=user_roles, token=token, db=db, **kwargs)

    def _h_sri_extract(self, **kw: Any) -> dict[str, Any]:
        return get_sri_service().extract_fields(kw["raw_text"], service_hint=kw.get("service_hint"))

    def _h_sri_dups(self, *, token: str, **kw: Any) -> dict[str, Any]:
        customers = kw.get("candidates")
        if customers is None:
            raw_cust = self.web_client.list_customers(token) if token else []
            customers = [
                {"code": c.get("code"), "name": c.get("name"), "phone": c.get("phone"), "address": c.get("address")}
                for c in raw_cust
            ]
        return sri02_match_duplicate_requests(
            query_name=kw.get("query_name", ""),
            query_phone=kw.get("query_phone"),
            service_type=kw.get("service_type"),
            location_hint=kw.get("location_hint"),
            candidates=customers,
        )

    def _h_sri_clarify(self, **kw: Any) -> dict[str, Any]:
        return get_sri_service().generate_clarification_and_handoff(
            kw["raw_text"], existing_fields=kw.get("existing_fields"), request_code=kw.get("request_code")
        )

    def _h_oka_qa(self, *, user_roles: list[str], **kw: Any) -> dict[str, Any]:
        return get_oka_service().answer_qa(query=kw["query"], user_roles=user_roles, top_k=int(kw.get("top_k", 5)))

    def _h_oka_diff(self, **kw: Any) -> dict[str, Any]:
        return get_oka_service().compare_versions_and_impact(
            doc_code=kw["doc_code"], version_a=kw.get("version_a"), version_b=kw.get("version_b")
        )

    def _h_oka_context(self, *, user_roles: list[str], token: str, **kw: Any) -> dict[str, Any]:
        oka = get_oka_service()
        oka.web_client = self.web_client
        return oka.advise_record_context(
            token=token,
            user_roles=user_roles,
            entity_type=kw["entity_type"],
            entity_id=int(kw["entity_id"]),
            client_snapshot=kw.get("client_snapshot"),
        )

    def _h_idp_extract(self, **kw: Any) -> dict[str, Any]:
        idp = get_idp_service()
        doc = idp.classify_and_extract(
            filename=kw.get("filename", "doc.txt"),
            file_bytes=kw.get("file_bytes"),
            ocr_text_override=kw.get("ocr_text_override"),
        )
        if kw.get("order_snapshot"):
            doc["crosscheck"] = idp.check_completeness_and_consistency(
                extracted_doc=doc, order_snapshot=kw["order_snapshot"]
            )
        return doc

    def _h_idp_checklist(self, **kw: Any) -> dict[str, Any]:
        return get_idp_service().verify_workflow_checklist(
            service_type=kw["service_type"],
            status=kw["status"],
            order_code=kw["order_code"],
            attached_docs=kw.get("attached_docs", []),
        )

    def _h_idp_summarize(self, **kw: Any) -> dict[str, Any]:
        return get_idp_service().summarize_document_or_incident(
            source_text=kw["source_text"], doc_code=kw.get("doc_code", "DOC-REF")
        )

    def _h_pad_delay(self, *, user_roles: list[str], **kw: Any) -> dict[str, Any]:
        return get_pad_service().predict_delay_risk(kw["payload"], user_roles=user_roles)

    def _h_pad_demand(self, *, user_roles: list[str], **kw: Any) -> dict[str, Any]:
        return get_pad_service().forecast_fleet_demand(
            kw["items"], user_roles=user_roles, horizon_weeks=int(kw.get("horizon_weeks", 1))
        )

    def _h_pad_overdue(self, *, user_roles: list[str], **kw: Any) -> dict[str, Any]:
        return get_pad_service().predict_overdue_risk(kw["payload"], user_roles=user_roles)

    def _h_pad_whs(self, *, user_roles: list[str], **kw: Any) -> dict[str, Any]:
        return get_pad_service().detect_warehouse_anomaly(kw["payload"], user_roles=user_roles)

    def _h_pad_scan(self, *, user_roles: list[str], token: str, **kw: Any) -> dict[str, Any]:
        pad = get_pad_service()
        pad.web_client = self.web_client
        return pad.scan_composite_operational_anomalies(token=token, user_roles=user_roles)

    def _h_web_requests(self, *, token: str, **kw: Any) -> dict[str, Any]:
        return {
            "requests": self.web_client.list_requests(token, search=kw.get("search", "")),
            "customers": self.web_client.list_customers(token, search=kw.get("search", "")),
        }

    def _h_web_fleet(self, *, token: str, **kw: Any) -> dict[str, Any]:
        return {
            "vehicles": self.web_client.list_vehicles(token),
            "drivers": self.web_client.list_drivers(token),
            "trips": self.web_client.list_trips(token),
            "schedule": self.web_client.get_schedule(token),
        }

    def _h_web_rental(self, *, token: str, **kw: Any) -> dict[str, Any]:
        return {"rentals": self.web_client.list_rentals(token)}

    def _h_web_whs(self, *, token: str, **kw: Any) -> dict[str, Any]:
        return {"lots": self.web_client.list_warehouse_lots(token)}

    def _h_web_fin(self, *, token: str, **kw: Any) -> dict[str, Any]:
        return self.web_client.get_receivables(
            token, overdue_only=bool(kw.get("overdue_only", False)), service_type=kw.get("service_type")
        )

    def _h_web_ops(self, *, token: str, **kw: Any) -> dict[str, Any]:
        return {
            "orders": self.web_client.list_orders(token),
            "dashboard": self.web_client.get_dashboard(token),
        }

    def _h_pending_action(self, *, user: dict[str, Any], db: Session | None, **kw: Any) -> dict[str, Any]:
        if db is None:
            return {
                "action_id": f"DRY-{kw['workflow_code']}",
                "status": "PENDING",
                "workflow_code": kw["workflow_code"],
                "entity_type": kw["entity_type"],
                "entity_code": kw["entity_code"],
                "action_type": kw["action_type"],
                "preview_before": kw.get("preview_before", {}),
                "preview_after": kw.get("preview_after", {}),
                "approver_roles": kw.get("approver_roles", ["MGR"]),
                "requires_human_confirmation": True,
                "auto_executed": False,
            }
        pa = create_pending_action(
            db,
            trace_id=kw["trace_id"],
            workflow_code=kw["workflow_code"],
            entity_type=kw["entity_type"],
            entity_code=kw["entity_code"],
            action_type=kw["action_type"],
            preview_before=kw.get("preview_before", {}),
            preview_after=kw.get("preview_after", {}),
            approver_roles=kw.get("approver_roles", ["MGR"]),
            user=user,
        )
        pa["requires_human_confirmation"] = True
        pa["auto_executed"] = False
        return pa
