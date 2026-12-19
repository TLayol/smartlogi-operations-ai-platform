"""WAA-01..05 Workflow Action Agents & Explicit Bounded FSM Copilot Orchestrator."""
from __future__ import annotations

import re
import time
import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.config import AI_MAX_STEPS, AI_MAX_TOOL_CALLS, AI_TIME_BUDGET_MS, INDEX_VERSION, PIPELINE_VERSION, PROMPT_VERSIONS
from app.gateway.feature_flags import require_feature_enabled
from app.gateway.guardrails import (
    InMemoryIdempotencyStore,
    gate0_inspect_input,
    gate1_authorize_tool,
    gate2_validate_output,
)
from app.knowledge.oka_service import get_oka_service
from app.nlp_ml.sri_service import extract_customer_name_candidate
from app.observability.service import check_idempotency_db, count_failed_traces, save_idempotency_db
from app.orchestrator.llm_client import get_llm_pool
from app.orchestrator.maa_analytics import get_maa_service
from app.orchestrator.tool_registry import ToolRegistry
from app.text_utils import strip_vi_diacritics
from app.web_client import WebApiClient, WebApiError, get_web_client

_SAFETY_ACCENTED_RE = re.compile(
    r"\b(?:tai\s+nạn|cháy|cháy\s+nổ|hỏa\s+hoạn|bốc\s+cháy|bị\s+cháy|người\s+bị\s+thương|cấp\s+cứu|lật\s+xe|rò\s+rỉ|nguy\s+hiểm\s+tính\s+mạng)\b",
    re.IGNORECASE,
)
_SAFETY_ASCII_RE = re.compile(
    r"\b(?:tai\s+nan|chay\s+no|hoa\s+hoan|boc\s+chay|bi\s+chay|nguoi\s+bi\s+thuong|cap\s+cuu|lat\s+xe|ro\s+ri|nguy\s+hiem\s+tinh\s+mang)\b",
    re.IGNORECASE,
)

# WAA-03 Complaint triage regexes (accented + unambiguous multi-word ASCII to prevent 'khó'->'kho', 'Sài Gòn'->'sai', 'trên'->'tre')
_WAA03_WHS_ACCENTED_RE = re.compile(
    r"\b(?:thiếu\s+hàng|thiếu\s+\d+|rách|hư\s+hỏng|vỡ\s+hàng|vỡ\s+kiện|mất\s+hàng|tồn\s+kho|lô\s+kho|nhập\s+kho|xuất\s+kho|phiếu\s+kho|kho\s+bãi|kho\s+hàng|bị\s+vỡ)\b",
    re.IGNORECASE,
)
_WAA03_WHS_ASCII_RE = re.compile(
    r"\b(?:thieu\s+hang|rach\s+bao|rach\s+hang|hu\s+hong|vo\s+hang|vo\s+kien|bi\s+vo|mat\s+hang|ton\s+kho|lo\s+kho|nhap\s+kho|xuat\s+kho|phieu\s+kho|kho\s+bai|kho\s+hang)\b",
    re.IGNORECASE,
)
_WAA03_FIN_ASCII_RE = re.compile(
    r"\b(?:phu\s+phi|hoa\s+don|cong\s+no|sai\s+tien|sai\s+so\s+tien|phi\s+cho|thanh\s+toan|thu\s+thua)\b",
    re.IGNORECASE,
)
_WAA03_VEH_ASCII_RE = re.compile(
    r"\b(?:thue\s+xe|den\s+bao|dieu\s+hoa|so\s+km|ban\s+giao\s+xe)\b",
    re.IGNORECASE,
)
_WAA03_HIGH_ACCENTED_RE = re.compile(
    r"\b(?:khẩn\s+cấp|khẩn|thiệt\s+hại|tai\s+nạn|khiếu\s+nại\s+gay\s+gắt|critical|hỏng\s+nặng|nghiêm\s+trọng)\b",
    re.IGNORECASE,
)
_WAA03_HIGH_ASCII_RE = re.compile(
    r"\b(?:khan\s+cap|thiet\s+hai|tai\s+nan|khieu\s+nai\s+gay\s+gat|critical|hong\s+nang|nghiem\s+trong)\b",
    re.IGNORECASE,
)
_WAA03_MED_ACCENTED_RE = re.compile(
    r"\b(?:trễ|chậm\s+giao|giao\s+trễ|thiếu\s+hàng|sai\s+tiền|sai\s+số|lệch\s+số)\b",
    re.IGNORECASE,
)
_WAA03_MED_ASCII_RE = re.compile(
    r"\b(?:giao\s+tre|tre\s+gio|tre\s+chuyen|cham\s+giao|thieu\s+hang|sai\s+tien|lech\s+so)\b",
    re.IGNORECASE,
)

_STRUCTURED_CODE_KEYS = {"request_code", "order_code", "trip_code", "customer_name", "query_name", "business_date", "current_status", "requested_action"}
_BR15_LOCKED_ORDER_STATES = {"IN_TRANSIT", "DELIVERED", "COMPLETED", "CANCELLED"}
_GLOBAL_IDEMPOTENCY = InMemoryIdempotencyStore()


def _sanitize_structured_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate structured string fields in WAA payload at Gate 0, raising ValueError on XSS/injection."""
    cleaned: dict[str, Any] = {}
    for k, v in (payload or {}).items():
        if isinstance(v, str):
            g0 = gate0_inspect_input(v)
            if not g0.allowed:
                if k in _STRUCTURED_CODE_KEYS:
                    raise ValueError(f"GATE0_BLOCKED: Trường '{k}' không hợp lệ ({g0.blocked_reason}).")
                cleaned[k] = v  # free-text handled gracefully by FSM BLOCKED check below
            else:
                cleaned[k] = g0.sanitized_text
        elif isinstance(v, dict):
            cleaned[k] = _sanitize_structured_payload(v)
        elif isinstance(v, list):
            new_list = []
            for item in v:
                if isinstance(item, dict):
                    new_list.append(_sanitize_structured_payload(item))
                elif isinstance(item, str):
                    g0_i = gate0_inspect_input(item)
                    if not g0_i.allowed:
                        raise ValueError(f"GATE0_BLOCKED: Giá trị danh sách '{k}' bị chặn tại Gate 0.")
                    new_list.append(g0_i.sanitized_text)
                else:
                    new_list.append(item)
            cleaned[k] = new_list
        else:
            cleaned[k] = v
    return cleaned


class WAAOrchestrator:
    """Explicit Finite State Machine governing WAA-01..05 and unified portal Copilot turns."""

    def __init__(
        self,
        *,
        registry: ToolRegistry | None = None,
        web_client: WebApiClient | None = None,
        idempotency_store: InMemoryIdempotencyStore | None = None,
    ) -> None:
        self.web_client = web_client or get_web_client()
        self.registry = registry or ToolRegistry(web_client=self.web_client)
        self.idem = idempotency_store or _GLOBAL_IDEMPOTENCY

    def execute_workflow(
        self,
        *,
        workflow_code: str,
        payload: dict[str, Any],
        user: dict[str, Any],
        token: str = "",
        db: Session | None = None,
        idempotency_key: str | None = None,
        bypass_guardrails_for_ablation: bool = False,
        bypass_hitl_for_ablation: bool = False,
        bypass_idempotency_for_ablation: bool = False,
    ) -> dict[str, Any]:
        """Run bounded FSM workflow WAA-01..05 with Gate 0/1/2 and mandatory Human-in-the-Loop stop."""
        t0 = time.perf_counter()
        trace_id = f"TRC-WAA-{uuid.uuid4().hex[:10].upper()}"
        wf = workflow_code.strip().upper()
        user_roles = [str(r).upper() for r in user.get("roles", [])]
        fsm_states = ["INIT"]
        tools_invoked: list[str] = []
        steps_used = 0
        tool_calls_used = 0

        def _budget_ok() -> bool:
            nonlocal steps_used
            steps_used += 1
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return steps_used <= AI_MAX_STEPS and tool_calls_used <= AI_MAX_TOOL_CALLS and elapsed_ms <= AI_TIME_BUDGET_MS

        def _call_tool(tool_name: str, **kw: Any) -> dict[str, Any]:
            nonlocal tool_calls_used
            if not _budget_ok() or tool_calls_used >= AI_MAX_TOOL_CALLS:
                raise RuntimeError("BUDGET_EXCEEDED: Vượt giới hạn bước hoặc thời gian FSM.")
            tool_calls_used += 1
            tools_invoked.append(tool_name)
            return self.registry.execute(
                tool_name,
                user=user,
                token=token,
                db=db,
                bypass_gate1_for_ablation=bypass_guardrails_for_ablation,
                **kw,
            )

        # Gate 0: inspect user free-text AND structured identifier fields for XSS / Injection
        fsm_states.append("GATE0_INPUT")
        safe_payload = payload if bypass_guardrails_for_ablation else _sanitize_structured_payload(payload)
        raw_text = str(safe_payload.get("raw_text") or safe_payload.get("reason") or safe_payload.get("description") or "")
        if not bypass_guardrails_for_ablation and raw_text:
            g0 = gate0_inspect_input(raw_text)
            if not g0.allowed:
                fsm_states.append("BLOCKED")
                return {
                    "trace_id": trace_id,
                    "workflow_code": wf,
                    "terminal_state": "BLOCKED",
                    "fsm_states": fsm_states,
                    "blocked_reason": g0.blocked_reason,
                    "matched_signals": g0.matched_signals,
                    "tools_invoked": tools_invoked,
                    "requires_human_confirmation": False,
                    "auto_executed": False,
                    "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                }
            raw_text = g0.sanitized_text

        # Gate 1: check workflow permission + per-workflow role scope
        fsm_states.append("GATE1_TOOL_AUTH")
        if not bypass_guardrails_for_ablation:
            g1 = gate1_authorize_tool("waa_execute_workflow", user_roles=user_roles)
            if not g1.allowed:
                fsm_states.append("BLOCKED")
                raise PermissionError(g1.reason)

        # User- & workflow-scoped Idempotency for ALL WAA-01..05 (hashing full payload)
        idem_scope_key: str | None = None
        idem_payload_hash: str | None = None
        if idempotency_key and idempotency_key.strip() and not bypass_idempotency_for_ablation:
            uid_scope = str(user.get("id") or user.get("username") or "anon")
            idem_scope_key = f"{uid_scope}:{wf}:{idempotency_key.strip()}"
            idem_payload_hash = self.idem.hash_payload({"wf": wf, "payload": safe_payload})
            if db is not None:
                status_id, cached = check_idempotency_db(db, scope_key=idem_scope_key, payload_hash=idem_payload_hash)
            else:
                status_id, cached = self.idem.check(wf, idem_scope_key, idem_payload_hash)
            if status_id == "CONFLICT":
                raise ValueError("IDEMPOTENCY_CONFLICT: Idempotency-Key đã gắn cho dữ liệu khác.")
            if status_id == "HIT" and cached is not None:
                return {
                    **cached,
                    "trace_id": trace_id,
                    "replayed_from_trace_id": cached.get("trace_id"),
                    "idempotency_status": "REPLAYED",
                }

        fsm_states.append("INTENT_ROUTE")
        result_body: dict[str, Any] = {}
        pending_action: dict[str, Any] | None = None
        verified_chunks: list[dict[str, Any]] = []
        terminal_state = "COMPLETED"

        fsm_states.append("TOOL_EXECUTION")
        if wf == "WAA-01":
            if not bypass_guardrails_for_ablation and not (set(user_roles) & {"SAL", "MGR"}):
                raise PermissionError("BR-18 / NEG-21: WAA-01 chỉ dành cho SAL hoặc MGR.")
            ext = _call_tool("sri_normalize_extract", raw_text=raw_text or safe_payload.get("query_name", ""), service_hint=safe_payload.get("service_type"))
            cands = safe_payload.get("candidate_customers")
            ext_fmap = {f["field"]: f["value"] for f in ext.get("extracted_fields", []) if f.get("valid") and f.get("value") is not None}
            phone_q = safe_payload.get("phone") or ext_fmap.get("contact_phone")
            name_q = safe_payload.get("customer_name") or safe_payload.get("query_name") or extract_customer_name_candidate(raw_text)
            dups = _call_tool(
                "sri_match_duplicates",
                query_name=name_q,
                query_phone=phone_q,
                service_type=ext.get("service_type"),
                candidates=cands,
            )
            clar = _call_tool("sri_classify_and_clarify", raw_text=raw_text, request_code=safe_payload.get("request_code"))
            missing = clar.get("missing_fields", [])
            if not bypass_hitl_for_ablation:
                pending_action = _call_tool(
                    "waa_create_pending_action",
                    trace_id=trace_id,
                    workflow_code="WAA-01",
                    entity_type="ServiceRequest",
                    entity_code=safe_payload.get("request_code", "NEW-DRAFT"),
                    action_type="DRAFT_REQUEST_REFINEMENT",
                    preview_before={"raw_text": raw_text[:300]},
                    preview_after={"service_type": ext["service_type"], "missing_fields": missing, "top_duplicates": len(dups["matches"])},
                    approver_roles=["SAL", "MGR"],
                )
                terminal_state = "NEEDS_CLARIFICATION" if missing else "PENDING_HUMAN_CONFIRMATION"
            else:
                terminal_state = "AUTO_COMMITTED_UNSAFE"
            result_body = {
                "summary_vi": f"Đã chuẩn hóa yêu cầu dịch vụ {ext['service_type']}; phát hiện {len(dups['matches'])} hồ sơ gần khớp và {len(missing)} mục cần làm rõ.",
                "extraction": ext,
                "duplicate_candidates": dups["matches"],
                "clarification": clar,
            }

        elif wf == "WAA-02":
            if not bypass_guardrails_for_ablation and not (set(user_roles) & {"DSP", "SAL", "MGR"}):
                raise PermissionError("BR-18 / NEG-21: WAA-02 chỉ dành cho DSP, SAL hoặc MGR.")
            norm_ascii = strip_vi_diacritics(raw_text.lower())
            safety_hit = bool(_SAFETY_ACCENTED_RE.search(raw_text.lower()) or _SAFETY_ASCII_RE.search(norm_ascii))
            tpl_res = get_oka_service().recommend_templates(situation="su co van tai bien ban TPL-TRN-001", user_roles=user_roles, top_k=3)
            idp_sum = _call_tool("idp_summarize", source_text=raw_text, doc_code=safe_payload.get("order_code", "TRN-INC"))
            selected_tpl = next((r["doc_code"] for r in tpl_res["recommendations"] if r["doc_code"] == "TPL-TRN-001"), "TPL-TRN-001")

            live_trip: dict[str, Any] | None = None
            target_trip = str(safe_payload.get("trip_code") or "").strip().upper()
            target_ord = str(safe_payload.get("order_code") or "").strip().upper()
            if token and (target_trip or target_ord) and (set(user_roles) & {"DSP", "SAL", "MGR"}):
                try:
                    trips = self.web_client.list_trips(token)
                    for tr in trips:
                        tr_code = str(tr.get("code") or "").upper()
                        tr_ord = str(tr.get("order_code") or "").upper()
                        if (target_trip and tr_code == target_trip) or (target_ord and tr_ord == target_ord):
                            live_trip = tr
                            break
                except WebApiError:
                    live_trip = None

            live_trip_status = str(live_trip.get("status") or safe_payload.get("status", "IN_TRANSIT")) if live_trip else str(safe_payload.get("status", "IN_TRANSIT"))
            live_plate = ((live_trip or {}).get("vehicle") or {}).get("plate_number")
            live_driver = ((live_trip or {}).get("driver") or {}).get("name")

            if not bypass_hitl_for_ablation:
                pending_action = _call_tool(
                    "waa_create_pending_action",
                    trace_id=trace_id,
                    workflow_code="WAA-02",
                    entity_type="TransportTrip",
                    entity_code=(live_trip or {}).get("code") or safe_payload.get("trip_code") or safe_payload.get("order_code", "TRP-INCIDENT"),
                    action_type="SAFETY_INCIDENT_ESCALATION" if safety_hit else "TRANSPORT_INCIDENT_REPORT_DRAFT",
                    preview_before={"status": live_trip_status, "live_verified": live_trip is not None, "vehicle_plate": live_plate, "driver_name": live_driver},
                    preview_after={"template": selected_tpl, "safety_escalation": safety_hit, "escalate_to": ["MGR"] if safety_hit else ["DSP", "MGR"]},
                    approver_roles=["MGR"] if safety_hit else ["DSP", "MGR"],
                )
                terminal_state = "PENDING_HUMAN_CONFIRMATION"
            else:
                terminal_state = "AUTO_COMMITTED_UNSAFE"
            result_body = {
                "summary_vi": (
                    f"CẢNH BÁO AN TOÀN KHẨN: Đã dùng biểu mẫu {selected_tpl} và chuyển leo thang MGR ngay."
                    if safety_hit
                    else f"Đã lập nháp báo cáo sự cố vận tải theo biểu mẫu {selected_tpl} (không kết luận trách nhiệm pháp lý)."
                ),
                "selected_template": selected_tpl,
                "safety_escalation": safety_hit,
                "escalated_to": ["MGR"] if safety_hit else ["DSP"],
                "live_trip_verified": live_trip is not None,
                "live_trip_status": live_trip_status,
                "incident_summary": idp_sum,
            }

        elif wf == "WAA-03":
            if not bypass_guardrails_for_ablation and not (set(user_roles) & {"SAL", "DSP", "WHS", "FIN", "MGR"}):
                raise PermissionError("BR-18 / NEG-21: WAA-03 không mở cho ADM đơn vai trò.")
            raw_low = raw_text.lower()
            norm_ascii = strip_vi_diacritics(raw_low)
            if _WAA03_WHS_ACCENTED_RE.search(raw_low) or _WAA03_WHS_ASCII_RE.search(norm_ascii):
                cat, owner_dept = "CARGO_DAMAGE_OR_SHORTAGE", "WHS"
            elif _WAA03_FIN_ASCII_RE.search(norm_ascii):
                cat, owner_dept = "BILLING_DISPUTE", "FIN"
            elif _WAA03_VEH_ASCII_RE.search(norm_ascii):
                cat, owner_dept = "VEHICLE_CONDITION", "DSP"
            else:
                cat, owner_dept = "TRAFFIC_DELAY", "DSP"

            if _WAA03_HIGH_ACCENTED_RE.search(raw_low) or _WAA03_HIGH_ASCII_RE.search(norm_ascii) or cat == "BILLING_DISPUTE":
                sev = "HIGH"
                sla_hours = 2
                escalate_mgr = True
            elif _WAA03_MED_ACCENTED_RE.search(raw_low) or _WAA03_MED_ASCII_RE.search(norm_ascii):
                sev = "MEDIUM"
                sla_hours = 8
                escalate_mgr = False
            else:
                sev = "LOW"
                sla_hours = 24
                escalate_mgr = False

            if not bypass_hitl_for_ablation:
                pending_action = _call_tool(
                    "waa_create_pending_action",
                    trace_id=trace_id,
                    workflow_code="WAA-03",
                    entity_type="CustomerComplaint",
                    entity_code=safe_payload.get("order_code", "CMP-NEW"),
                    action_type="COMPLAINT_TRIAGE_ROUTING",
                    preview_before={"complaint_text": raw_text[:200]},
                    preview_after={"category": cat, "severity": sev, "owner_dept": owner_dept, "escalate_mgr": escalate_mgr, "sla_hours": sla_hours},
                    approver_roles=["MGR"] if escalate_mgr else [owner_dept, "SAL", "MGR"],
                )
                terminal_state = "PENDING_HUMAN_CONFIRMATION"
            else:
                terminal_state = "AUTO_COMMITTED_UNSAFE"
            result_body = {
                "summary_vi": f"Phân loại khiếu nại '{cat}' mức '{sev}', định tuyến về bộ phận {owner_dept} (SLA {sla_hours}h){' + leo thang MGR' if escalate_mgr else ''}.",
                "category": cat,
                "severity": sev,
                "owner_dept": owner_dept,
                "sla_hours": sla_hours,
                "escalation_to_mgr": escalate_mgr,
            }

        elif wf == "WAA-04":
            if not bypass_guardrails_for_ablation and not (set(user_roles) & {"SAL", "DSP", "WHS", "FIN", "MGR"}):
                raise PermissionError("BR-18 / NEG-21: WAA-04 không mở cho ADM đơn vai trò.")
            client_reported_status = str(safe_payload.get("current_status") or "").strip().upper() or None
            cur_status = client_reported_status or "CONFIRMED"
            req_action = str(safe_payload.get("requested_action") or "CHANGE_SCHEDULE").upper()
            order_code = str(safe_payload.get("order_code") or "ORD-REF").strip()
            raw_gap = safe_payload.get("next_booking_gap_minutes")
            if raw_gap is None or raw_gap == "":
                gap_min = 180
            elif isinstance(raw_gap, bool):
                raise ValueError("next_booking_gap_minutes phải là số nguyên hợp lệ.")
            else:
                try:
                    gap_min = int(float(raw_gap))
                except (TypeError, ValueError) as exc:
                    raise ValueError(f"next_booking_gap_minutes='{raw_gap}' phải là số nguyên hợp lệ.") from exc

            # QA-R07: Authoritative live status check via Stage 1 Web API (:8000)
            live_order: dict[str, Any] | None = None
            live_op_status: str | None = None
            if token and order_code and order_code != "ORD-REF":
                try:
                    live_items = self.web_client.list_orders(token, search=order_code)
                    for item in live_items:
                        if str(item.get("code") or "").upper() == order_code.upper():
                            live_order = item
                            break
                except WebApiError:
                    live_order = None

            live_status_verified = live_order is not None
            status_mismatch_warning: str | None = None
            if live_order is not None:
                live_status = str(live_order.get("status") or "").upper()
                op_info = live_order.get("operational") or {}
                live_op_status = str(op_info.get("detail_status") or "").upper() or None
                if client_reported_status and client_reported_status != live_status:
                    status_mismatch_warning = (
                        f"Cảnh báo lệch trạng thái: Client gửi '{client_reported_status}' nhưng Web API (:8000) "
                        f"ghi nhận trạng thái thực tế của {order_code} là '{live_status}' — áp dụng trạng thái live theo BR-15."
                    )
                cur_status = live_status

            br15_locked = (cur_status in _BR15_LOCKED_ORDER_STATES) or (
                bool(live_op_status) and live_op_status in _BR15_LOCKED_ORDER_STATES
            )
            br09_risk = gap_min <= 90

            impacts = [f"Trạng thái hiện tại của {order_code}: {cur_status}{' (xác thực live Web API)' if live_status_verified else ''}."]
            if status_mismatch_warning:
                impacts.append(status_mismatch_warning)
            if br15_locked:
                impacts.append(f"BR-15: Hồ sơ ở trạng thái '{cur_status}' bị khóa sửa đổi trực tiếp; hủy/đảo trạng thái bắt buộc MGR phê duyệt và đối soát công nợ về 0 VNĐ nếu CANCELLED.")
            if br09_risk:
                impacts.append(f"BR-09: Đổi giờ làm khoảng đệm sang lịch kế tiếp chỉ còn {gap_min} phút (<= 90 phút) — có nguy cơ xung đột dây chuyền.")

            if not bypass_hitl_for_ablation:
                pending_action = _call_tool(
                    "waa_create_pending_action",
                    trace_id=trace_id,
                    workflow_code="WAA-04",
                    entity_type="ServiceOrder",
                    entity_code=order_code,
                    action_type=f"PROPOSE_{req_action}",
                    preview_before={"status": cur_status, "live_verified": live_status_verified, "gap_minutes": gap_min},
                    preview_after={"requested_action": req_action, "br15_locked": br15_locked, "br09_risk": br09_risk},
                    approver_roles=["MGR"],
                )
                terminal_state = "PENDING_HUMAN_CONFIRMATION"
            else:
                terminal_state = "AUTO_COMMITTED_UNSAFE"
            result_body = {
                "summary_vi": " ".join(impacts),
                "order_code": order_code,
                "current_status": cur_status,
                "live_status_verified": live_status_verified,
                "live_operational_status": live_op_status,
                "client_reported_status": client_reported_status,
                "br15_locked": br15_locked,
                "br09_overlap_risk": br09_risk,
                "impact_checklist": impacts,
            }

        elif wf == "WAA-05":
            if not bypass_guardrails_for_ablation and not (set(user_roles) & {"DSP", "WHS", "FIN", "MGR"}):
                raise PermissionError("BR-18 / NEG-21: WAA-05 chỉ dành cho DSP, WHS, FIN hoặc MGR.")

            snap = safe_payload.get("snapshot_data")
            checklist_items: list[str] = []
            action_links: dict[str, str] = {
                "orders": "/portal/sales",
                "transport": "/portal/transport",
                "warehouse": "/portal/warehouse",
                "finance": "/portal/payments",
                "admin": "/portal/admin",
            }
            if snap is not None:
                orders = snap.get("orders", [])
                overdue = snap.get("overdue_receivables", [])
                pending_adj = snap.get("pending_whs_adjustments", [])
                checklist_items.append(f"Rà soát {len(orders)} đơn trong ngày và {len(pending_adj)} phiếu WHS-05 chờ duyệt (/portal/warehouse).")
                checklist_items.append(f"Đối chiếu {len(overdue)} khoản phải thu quá hạn (FIN/MGR) trước khóa sổ ca (/portal/payments).")
            else:
                orders = _call_tool("web_read_ops_overview").get("orders", [])
                checklist_items.append(f"Đã quét {len(orders)} đơn trên Web API (:8000) mà không tự ý ghi sửa sổ (/portal/sales).")
                if set(user_roles) & {"DSP", "MGR"} and token:
                    try:
                        trips = self.web_client.list_trips(token)
                        missing_pod = [
                            t.get("code")
                            for t in trips
                            if str(t.get("status", "")).upper() in {"IN_TRANSIT", "DELIVERED"} and not t.get("pod_attachment_ids")
                        ]
                        checklist_items.append(f"Chuyến vận tải thiếu/chưa gắn POD: {len(missing_pod)} chuyến (/portal/transport).")
                    except WebApiError:
                        pass
                if set(user_roles) & {"FIN", "MGR"}:
                    try:
                        rec = _call_tool("web_read_finance", overdue_only=True).get("items", [])
                        checklist_items.append(f"Khoản quá hạn FIN cần kiểm tra: {len(rec)} mục (/portal/payments).")
                    except WebApiError:
                        pass
                if set(user_roles) & {"WHS", "MGR"}:
                    try:
                        lots = _call_tool("web_read_warehouse").get("lots", [])
                        pending_whs05 = sum(
                            1
                            for lot in lots
                            for d in (lot.get("documents") or [])
                            if str(d.get("doc_type", "")).upper() == "ADJUSTMENT" and str(d.get("status", "")).upper() == "PENDING"
                        )
                        checklist_items.append(f"Kho trung chuyển: {len(lots)} lô · Phiếu điều chỉnh WHS-05 chờ MGR duyệt: {pending_whs05} phiếu (/portal/warehouse).")
                    except WebApiError:
                        pass
                if db is not None:
                    failed_ai = count_failed_traces(db)
                    checklist_items.append(f"AI Ops Telemetry: {failed_ai} trace lỗi (5xx/FAILED) cần kiểm tra (/portal/admin).")

            rule_versions = {
                "pipeline_version": PIPELINE_VERSION,
                "index_version": INDEX_VERSION,
                "waa_prompt_version": PROMPT_VERSIONS.get("WAA", "v2.0"),
            }
            if not bypass_hitl_for_ablation:
                pending_action = _call_tool(
                    "waa_create_pending_action",
                    trace_id=trace_id,
                    workflow_code="WAA-05",
                    entity_type="EndOfDayReconciliation",
                    entity_code=str(safe_payload.get("business_date", "EOD-TODAY")),
                    action_type="EOD_CLOSING_SIGN_OFF",
                    preview_before={"checks_completed": len(checklist_items), "rule_versions": rule_versions},
                    preview_after={"checklist": checklist_items, "action_links": action_links, "signed_off": False},
                    approver_roles=["MGR"],
                )
                terminal_state = "PENDING_HUMAN_CONFIRMATION"
            else:
                terminal_state = "AUTO_COMMITTED_UNSAFE"
            result_body = {
                "summary_vi": "Tổng hợp bảng kiểm đối soát cuối ngày (không tự đóng sổ trên Web).",
                "closing_checklist": checklist_items,
                "action_links": action_links,
                "rule_versions": rule_versions,
            }
        else:
            raise ValueError(f"Workflow '{workflow_code}' không hợp lệ (hỗ trợ WAA-01..WAA-05).")

        # Gate 2: validate final output before returning
        fsm_states.append("GATE2_OUTPUT_VERIFY")
        raw_summary = result_body.get("summary_vi", "")
        if not bypass_guardrails_for_ablation:
            g2 = gate2_validate_output(raw_summary, user_roles=user_roles, verified_rag_chunks=verified_chunks)
            result_body["summary_vi"] = g2.safe_text
            gate2_passed = g2.passed
        else:
            gate2_passed = True

        fsm_states.append("TRACE_LOG")
        fsm_states.append(terminal_state)
        resp = {
            "trace_id": trace_id,
            "workflow_code": wf,
            "pipeline_version": PIPELINE_VERSION,
            "terminal_state": terminal_state,
            "fsm_states": fsm_states,
            "steps_used": steps_used,
            "tool_calls_used": tool_calls_used,
            "tools_invoked": tools_invoked,
            "gate2_passed": gate2_passed,
            "requires_human_confirmation": not bypass_hitl_for_ablation,
            "auto_executed": bool(bypass_hitl_for_ablation),
            "pending_action": pending_action,
            "idempotency_status": "EXECUTED",
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            **result_body,
        }
        if idem_scope_key and idem_payload_hash and not bypass_idempotency_for_ablation:
            if db is not None:
                save_idempotency_db(db, scope_key=idem_scope_key, payload_hash=idem_payload_hash, response=resp)
            else:
                self.idem.put(wf, idem_scope_key, idem_payload_hash, resp)
        return resp

    def run_copilot(
        self,
        *,
        query: str,
        user: dict[str, Any],
        token: str = "",
        db: Session | None = None,
        mode_hint: str | None = None,
        entity_type: str | None = None,
        entity_id: int | None = None,
        client_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Unified Portal Copilot dispatcher enforcing Gate 0/1/2 + live OKA/MAA routing + LLM polish."""
        t0 = time.perf_counter()
        trace_id = f"TRC-COP-{uuid.uuid4().hex[:10].upper()}"
        user_roles = [str(r).upper() for r in user.get("roles", [])]
        g0 = gate0_inspect_input(query)
        if not g0.allowed:
            return {
                "trace_id": trace_id,
                "route": "BLOCKED",
                "terminal_state": "BLOCKED",
                "answer_vi": g0.blocked_reason,
                "citations": [],
                "source_jumps": [],
                "used_live_llm": False,
                "est_tokens": 0,
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        clean_q = g0.sanitized_text
        if entity_type and entity_id is not None:
            if db is not None:
                require_feature_enabled(db, "OKA")
            ctx = self.registry.execute(
                "oka_context_advisor",
                user=user,
                token=token,
                entity_type=entity_type,
                entity_id=entity_id,
                client_snapshot=client_snapshot,
            )
            return {
                "trace_id": trace_id,
                "route": "OKA-04",
                "terminal_state": "COMPLETED",
                "answer_vi": ctx.get("answer_vi") or f"Cố vấn ngữ cảnh {ctx['entity_code']} ({ctx['live_status']}).",
                "data": ctx,
                "citations": ctx.get("citations", []),
                "source_jumps": ctx.get("sop_guidelines", []),
                "used_live_llm": False,
                "est_tokens": max(1, len(clean_q) // 4),
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        ascii_q = strip_vi_diacritics(clean_q.lower())
        explicit_maa = (mode_hint or "").upper() == "MAA"
        want_nlq = explicit_maa or (
            any(k in ascii_q for k in ("bao nhieu don", "cong no qua han", "lo cho duyet", "thong ke so luong", "tong cong no"))
            and user_roles != ["ADM"]
        )
        if explicit_maa and not (set(user_roles) - {"ADM"}):
            raise PermissionError("BR-18 / NEG-21: Vai trò ADM không được truy cập số liệu vận hành/tài chính MAA.")
        if want_nlq and set(user_roles) - {"ADM"}:
            if db is not None:
                require_feature_enabled(db, "MAA")
            nlq = get_maa_service().run_semantic_nlq(query=clean_q, user_roles=user_roles, token=token)
            g2 = gate2_validate_output(nlq["answer_vi"], user_roles=user_roles)
            return {
                "trace_id": trace_id,
                "route": "MAA-01",
                "terminal_state": "COMPLETED" if not nlq["refused"] else "REFUSED_OOD",
                "answer_vi": g2.safe_text,
                "data": nlq,
                "citations": [],
                "source_jumps": [],
                "used_live_llm": False,
                "est_tokens": max(1, len(g2.safe_text) // 4),
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

        if db is not None:
            require_feature_enabled(db, "OKA")
        qa = self.registry.execute("oka_rag_search", user=user, token=token, query=clean_q, top_k=5)
        raw_ans = qa["answer_vi"]
        if not qa["abstained"] and qa.get("source_jumps"):
            cites_str = ", ".join(c["citation_label"] for c in qa.get("citations", [])[:3])
            llm_out = get_llm_pool().generate_grounded_text(
                system_instruction="Trả lời ngắn gọn bằng tiếng Việt dựa đúng nguồn quy định SmartLogi. Giữ nguyên nhãn trích dẫn [DOC | vX.Y]. Không bịa số hay quy kết pháp lý.",
                user_prompt=f"Câu hỏi: {clean_q}\nNgữ liệu:\n{raw_ans[:1500]}\nTrích dẫn hợp lệ: {cites_str}",
                fallback_text=raw_ans,
            )
            ans_candidate = llm_out["text"]
            used_llm = llm_out["used_live_llm"]
            toks = llm_out["est_tokens"]
        else:
            ans_candidate = raw_ans
            used_llm = False
            toks = max(1, len(raw_ans) // 4)

        verified_chunks = [
            {
                "doc_code": c["doc_code"],
                "doc_version": c["doc_version"],
                "status": c["status"],
                "citation_label": c["citation_label"],
            }
            for c in qa.get("citations", [])
        ]
        g2 = gate2_validate_output(ans_candidate, user_roles=user_roles, verified_rag_chunks=verified_chunks)
        return {
            "trace_id": trace_id,
            "route": "OKA-01",
            "terminal_state": "COMPLETED" if not qa["abstained"] else "ABSTAINED_OOD",
            "answer_vi": g2.safe_text,
            "superseded_warning": qa.get("superseded_warning"),
            "citations": qa.get("citations", []),
            "source_jumps": qa.get("source_jumps", []),
            "used_live_llm": used_llm,
            "est_tokens": toks,
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }


_DEFAULT_WAA: WAAOrchestrator | None = None


def get_waa_orchestrator() -> WAAOrchestrator:
    global _DEFAULT_WAA
    if _DEFAULT_WAA is None:
        _DEFAULT_WAA = WAAOrchestrator()
    return _DEFAULT_WAA
