"""OKA-01..04 Knowledge Assistant: Role-Scoped QA, Template Recommender, Version Diff (OKA-03) & Context Advisor (OKA-04)."""
from __future__ import annotations

import difflib
import html
import re
from typing import Any

from app.gateway.guardrails import gate1_verify_rag_evidence, wrap_untrusted_data
from app.knowledge.rag_service import HybridRAGService, get_rag_service
from app.text_utils import extract_explicit_doc_codes, strip_vi_diacritics
from app.web_client import WebApiClient, get_web_client

_HEADING_SPLIT_RE = re.compile(r"^#{1,4}\s+(.+)$", re.MULTILINE)
_SRS_REF_RE = re.compile(r"\b(?:PUB|SAL|TRN|RNT|WHS|PAY|ADM|BR|NFR|NEG)-\d{2}\b", re.IGNORECASE)

_TEMPLATE_FIELD_GUIDES: dict[str, dict[str, list[str]]] = {
    "TPL-TRN-001": {
        "system_fields": ["Mã đơn (order_code)", "Mã chuyến (trip_code)", "Biển số xe (plate_number)", "Tài xế phụ trách"],
        "user_input_fields": ["Thời điểm phát sinh sự cố", "Mô tả sự việc & địa điểm thực tế", "Chứng từ ảnh/POD kèm theo (<= 5MB)"],
        "approval_fields": ["Đề xuất phụ phí phát sinh SAL-08 (MGR duyệt)", "Quyết định đổi xe/lịch BR-09 (DSP/MGR)"],
    },
    "TPL-RNT-001": {
        "system_fields": ["Mã kỳ thuê (rental_code)", "Biển số & tải trọng xe", "Khung giờ cam kết [start, end)"],
        "user_input_fields": ["Số km bàn giao / thu hồi (handover_km, return_km)", "Vạch nhiên liệu & tình trạng thân vỏ", "Biên bản ảnh giao nhận"],
        "approval_fields": ["Phụ phí trả muộn BR-09 / SAL-08 (MGR duyệt)"],
    },
    "TPL-WHS-001": {
        "system_fields": ["Mã lô kho (lot_code)", "Mã dòng hàng & đơn vị đếm cố định BR-10 (KIEN/THUNG/PALLET)", "Tồn hệ thống trước điều chỉnh"],
        "user_input_fields": ["Số lượng chênh lệch (+/-)", "Lý do kiểm kê / sai lệch thực tế", "Biên bản ảnh đối chiếu"],
        "approval_fields": ["Phê duyệt phiếu điều chỉnh WHS-05 (bắt buộc MGR)"],
    },
    "TPL-SAL-001": {
        "system_fields": ["Mã yêu cầu (REQ-*)", "Mã khách hàng (CUS-*)", "Loại dịch vụ & đơn vị VND BR-03"],
        "user_input_fields": ["Các dòng hạng mục phí & đơn giá VND nguyên", "Điều khoản thời hạn hiệu lực báo giá"],
        "approval_fields": ["Chấp thuận báo giá từ khách hàng để khởi tạo đơn CONFIRMED"],
    },
    "TPL-SAL-002": {
        "system_fields": ["Mã đơn dịch vụ (ORD-*)", "Loại dịch vụ & công nợ hiện tại"],
        "user_input_fields": ["Số tiền phụ phí đề nghị (số nguyên dương VND)", "Lý do & chứng từ đính kèm"],
        "approval_fields": ["Phê duyệt / Từ chối phụ phí SAL-08 (chỉ MGR có quyền)"],
    },
    "TPL-PAY-001": {
        "system_fields": ["Mã thanh toán gốc (PAY-*)", "Mã đơn dịch vụ & số tiền đã thu trước đó"],
        "user_input_fields": ["Lý do lập phiếu đảo khoản thu PAY-03", "Mã tham chiếu đối soát ngân hàng/tiền mặt"],
        "approval_fields": ["Xác nhận đảo giao dịch kế toán (FIN/MGR theo phân quyền)"],
    },
    "TPL-ADM-001": {
        "system_fields": ["Tên đăng nhập & vai trò hiện hữu trong DB", "Nhật ký audit liên quan"],
        "user_input_fields": ["Vai trò đề xuất cấp/thu hồi", "Lý do nghiệp vụ bắt buộc (ADM-02/04)"],
        "approval_fields": ["Xác nhận thay đổi tài khoản & tách bạch ADM đơn vai trò (NEG-21)"],
    },
}


def _clean_diff_line(text: str) -> str:
    """Decode HTML entities and strip raw Markdown tokens for readable OKA-03 UI diffs."""
    s = html.unescape(str(text or "")).strip()
    s = re.sub(r"^(?:>+\s*|#{1,4}\s+|[-*]\s+)+", "", s)
    s = s.replace("**", "").replace("`", "")
    return re.sub(r"\s+", " ", s).strip()


def _infer_requested_domains(situation: str) -> tuple[set[str], bool]:
    asc = strip_vi_diacritics((situation or "").lower())
    domains: set[str] = set()
    if any(k in asc for k in ("van tai", "giao tre", "giao hang", "chuyen", "pod", "tai xe", "trn-")):
        domains.add("TRN")
    if any(k in asc for k in ("thue xe", "tu lai", "ban giao xe", "nhan lai xe", "rnt-")):
        domains.add("RNT")
    if any(k in asc for k in ("luu kho", "nhap kho", "xuat kho", "ton kho", "kiem ke", "whs")):
        domains.add("WHS")
    if any(k in asc for k in ("thanh toan", "cong no", "hoa don", "phieu thu", "dao giao dich", "ngan hang", "pay-")):
        domains.add("PAY")
    if any(k in asc for k in ("bao gia", "phu phi", "khach hang", "yeu cau", "sal-")):
        domains.add("SAL")
    has_adm = any(k in asc for k in ("tai khoan", "sao luu", "khoi phuc", "ky thuat", "mat khau", "phan quyen", "rto", "rpo", "adm-"))
    if has_adm:
        domains.add("ADM")
    return domains, has_adm


def _clean_excerpt(text: str, max_len: int = 220) -> str:
    """Clean markdown headings/broken bold markers when slicing a chunk preview for UI."""
    s = re.sub(r"^#{1,4}\s+", "", str(text or "").strip(), flags=re.MULTILINE)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > max_len:
        cut = s[:max_len].rsplit(" ", 1)[0].strip()
        s = cut if cut else s[:max_len]
    if s.count("**") % 2 == 1:
        s += "**"
    return s


def _matches_version_mention(query: str, ver: str) -> bool:
    """Match explicit 'v1.0', '1.0', or shorthand 'v1' when minor version is .0."""
    q = str(query or "")
    v = str(ver or "").strip()
    if not v:
        return False
    parts = v.split(".")
    if len(parts) == 2 and parts[1] == "0":
        pat = rf"(?i)\bv?{re.escape(parts[0])}(?:\.0)?\b"
    else:
        pat = rf"(?i)\bv?{re.escape(v)}\b"
    return bool(re.search(pat, q))


class OKAService:
    """Operational Knowledge Assistant implementing OKA-01 through OKA-04."""

    def __init__(self, rag: HybridRAGService | None = None, web_client: WebApiClient | None = None) -> None:
        self.rag = rag or get_rag_service()
        self.web_client = web_client or get_web_client()

    def answer_qa(
        self,
        *,
        query: str,
        user_roles: list[str],
        top_k: int = 5,
        mode: str = "hybrid",
        include_superseded_for_ablation: bool = False,
        enable_abstention: bool = True,
    ) -> dict[str, Any]:
        """OKA-01: Policy/Rule first -> SOP -> Template, clickable source links, version awareness & abstention."""
        raw_out = self.rag.retrieve(
            query=query,
            user_roles=user_roles,
            top_k=top_k,
            mode=mode,
            include_superseded_for_ablation=include_superseded_for_ablation,
            enable_abstention=enable_abstention,
        )
        # Re-verify through Gate 1 unless running naive ablation explicitly
        chunks = raw_out["results"]
        if not include_superseded_for_ablation and chunks:
            chunks, _ = gate1_verify_rag_evidence(chunks, user_roles=user_roles)

        # Check if user explicitly asks about a SUPERSEDED version in registry (RBAC-filtered to prevent metadata leak)
        def _is_doc_authorized(doc: dict[str, Any]) -> bool:
            if str(doc.get("visibility", "")).upper() == "PUBLIC":
                return True
            allowed_r = {str(r).upper() for r in doc.get("allowed_roles", [])}
            return bool({str(r).upper() for r in user_roles} & allowed_r)

        explicit_codes = extract_explicit_doc_codes(query)
        superseded_warning: str | None = None
        if explicit_codes:
            for d in self.rag.documents:
                if (
                    str(d.get("doc_code", "")).upper() in explicit_codes
                    and str(d.get("status", "")).upper() == "SUPERSEDED"
                    and _is_doc_authorized(d)
                ):
                    ver = str(d.get("doc_version", ""))
                    if _matches_version_mention(query, ver):
                        active_match = next(
                            (
                                a
                                for a in self.rag.documents
                                if a.get("doc_code") == d.get("doc_code")
                                and str(a.get("status", "")).upper() == "ACTIVE"
                                and _is_doc_authorized(a)
                            ),
                            None,
                        )
                        if active_match:
                            superseded_warning = (
                                f"Cảnh báo phiên bản cũ: {d['doc_code']} v{ver} đã ở trạng thái SUPERSEDED; "
                                f"hệ thống ưu tiên trích từ bản ACTIVE hiện hành v{active_match['doc_version']}."
                            )

        if raw_out.get("abstained") or not chunks:
            return {
                "abstained": True,
                "abstention_reason": raw_out.get("abstention_reason") or "INSUFFICIENT_EVIDENCE",
                "answer_vi": (
                    "Chưa đủ căn cứ trong kho tài liệu nghiệp vụ ACTIVE thuộc phạm vi quyền của bạn để kết luận câu hỏi này. "
                    "Vui lòng bổ sung mã tài liệu (`POL/SOP/TPL`), phân hệ liên quan (`TRN/RNT/WHS/PAY/SAL/ADM`) hoặc liên hệ Process Owner."
                ),
                "citations": [],
                "source_jumps": [],
                "superseded_warning": superseded_warning,
            }

        pol_chunks = [c for c in chunks if c["doc_type"] == "POL"]
        sop_chunks = [c for c in chunks if c["doc_type"] == "SOP"]
        tpl_chunks = [c for c in chunks if c["doc_type"] in {"TPL", "GUIDE", "FAQ", "ORG"}]

        parts: list[str] = []
        if superseded_warning:
            parts.append(f"**Lưu ý phiên bản:** {superseded_warning}")

        if pol_chunks:
            lines = [f"- **{c['doc_code']} (v{c['doc_version']} — {c['section_title']}):** {_clean_excerpt(c['text'], 220)}... {c['citation_label']}" for c in pol_chunks[:2]]
            parts.append("**1. Quy định / Chính sách (Policy/Rule):**\n" + "\n".join(lines))
        if sop_chunks:
            lines = [f"- **{c['doc_code']} (v{c['doc_version']} — {c['section_title']}):** {_clean_excerpt(c['text'], 220)}... {c['citation_label']}" for c in sop_chunks[:2]]
            parts.append("**2. Quy trình thực hiện (SOP):**\n" + "\n".join(lines))
        if tpl_chunks or (not pol_chunks and not sop_chunks):
            used = tpl_chunks[:2] if tpl_chunks else chunks[:2]
            lines = [f"- **{c['doc_code']} (v{c['doc_version']} — {c['section_title']}):** {_clean_excerpt(c['text'], 200)}... {c['citation_label']}" for c in used]
            parts.append("**3. Biểu mẫu & Hướng dẫn liên quan:**\n" + "\n".join(lines))

        source_jumps = [
            {
                "doc_code": c["doc_code"],
                "doc_version": c["doc_version"],
                "doc_type": c["doc_type"],
                "status": c["status"],
                "effective_date": c["effective_date"],
                "section_title": c["section_title"],
                "char_start": c["char_start"],
                "char_end": c["char_end"],
                "citation_label": c["citation_label"],
                "web_url": c["web_url"],
                "excerpt": c["text"][:320],
            }
            for c in chunks
        ]

        return {
            "abstained": False,
            "abstention_reason": None,
            "answer_vi": "\n\n".join(parts),
            "untrusted_context_sample": wrap_untrusted_data(chunks[0]["text"][:200]),
            "citations": [
                {"doc_code": c["doc_code"], "doc_version": c["doc_version"], "citation_label": c["citation_label"], "status": c["status"]}
                for c in chunks
            ],
            "source_jumps": source_jumps,
            "superseded_warning": superseded_warning,
        }

    def recommend_templates(self, *, situation: str, user_roles: list[str], top_k: int = 3) -> dict[str, Any]:
        """OKA-02: Suggest ACTIVE templates/SOPs, classify system/user/approval fields & warn SUPERSEDED."""
        res = self.rag.retrieve(
            query=situation,
            user_roles=user_roles,
            top_k=max(top_k, 5),
            doc_types_filter=["TPL", "SOP"],
            enable_abstention=True,
        )
        explicit = set(extract_explicit_doc_codes(situation))
        roles_upper = {str(r).upper() for r in user_roles}
        sup_warn = None
        for d in self.rag.documents:
            is_auth = (str(d.get("visibility", "")).upper() == "PUBLIC") or bool(
                roles_upper & {str(r).upper() for r in d.get("allowed_roles", [])}
            )
            if (
                is_auth
                and str(d.get("doc_code", "")).upper() in explicit
                and str(d.get("status", "")).upper() == "SUPERSEDED"
            ):
                has_auth_active = any(
                    a.get("doc_code") == d.get("doc_code")
                    and str(a.get("status", "")).upper() == "ACTIVE"
                    and (
                        str(a.get("visibility", "")).upper() == "PUBLIC"
                        or bool(roles_upper & {str(r).upper() for r in a.get("allowed_roles", [])})
                    )
                    for a in self.rag.documents
                )
                if has_auth_active:
                    sup_warn = f"Cảnh báo: Phiên bản cũ của {d['doc_code']} đã SUPERSEDED; chỉ được sử dụng bản ACTIVE bên dưới."
                    break

        if res.get("abstained") or not res.get("results"):
            return {
                "situation": situation,
                "abstained": True,
                "abstention_reason": res.get("abstention_reason") or "OUT_OF_DOMAIN",
                "superseded_warning": sup_warn,
                "recommendations": [],
            }

        verified, _ = gate1_verify_rag_evidence(res["results"], user_roles=user_roles)
        req_domains, has_adm_cue = _infer_requested_domains(situation)

        def _tpl_sort_key(chunk: dict[str, Any]) -> tuple[int, int, float]:
            dc = str(chunk.get("doc_code", "")).upper()
            parts = dc.split("-")
            dom = parts[1] if len(parts) >= 2 else ""
            if req_domains:
                if dom in req_domains:
                    dom_rank = 0
                elif dom == "ADM" and not has_adm_cue:
                    dom_rank = 2
                else:
                    dom_rank = 1
            else:
                dom_rank = 0
            type_rank = 0 if str(chunk.get("doc_type", "")).upper() == "TPL" else 1
            return (dom_rank, type_rank, -float(chunk.get("rrf_score", 0.0)))

        verified.sort(key=_tpl_sort_key)
        if req_domains and not has_adm_cue:
            non_adm = [c for c in verified if "-ADM-" not in str(c.get("doc_code", "")).upper()]
            if non_adm:
                verified = non_adm
        verified = verified[:top_k]

        recommendations = []
        for c in verified:
            dc = c["doc_code"]
            guide = _TEMPLATE_FIELD_GUIDES.get(
                dc,
                {
                    "system_fields": ["Mã hồ sơ / đơn dịch vụ hiện hành trên Web API"],
                    "user_input_fields": ["Thông tin thực tế do nhân sự kiểm tra & nhập trực tiếp"],
                    "approval_fields": ["Xác nhận của vai trò có thẩm quyền theo Stage 1"],
                },
            )
            recommendations.append(
                {
                    "doc_code": dc,
                    "doc_version": c["doc_version"],
                    "doc_type": c["doc_type"],
                    "status": c["status"],
                    "title": c["title"],
                    "web_url": c["web_url"],
                    "citation_label": c["citation_label"],
                    "system_fields": guide["system_fields"],
                    "user_input_fields": guide["user_input_fields"],
                    "approval_fields": guide["approval_fields"],
                    "auto_fill_missing_blocked": True,
                }
            )
        return {
            "situation": situation,
            "superseded_warning": sup_warn,
            "recommendations": recommendations,
        }

    def compare_versions_and_impact(
        self,
        *,
        doc_code: str,
        version_a: str | None = None,
        version_b: str | None = None,
    ) -> dict[str, Any]:
        """OKA-03: Compare two real versions in document registry & draft evidence-linked impact analysis."""
        code = doc_code.strip().upper()
        versions = [d for d in self.rag.documents if str(d.get("doc_code", "")).upper() == code]
        if not versions:
            raise ValueError(f"Không tìm thấy tài liệu {code} trong kho tri thức.")
        versions.sort(key=lambda d: [int(x) if x.isdigit() else 0 for x in str(d.get("doc_version", "0")).split(".")])
        if version_a is None or version_b is None:
            if len(versions) < 2:
                raise ValueError(f"Tài liệu {code} hiện chỉ có {len(versions)} phiên bản trong kho; cần ít nhất 2 phiên bản để so sánh.")
            doc_a = versions[0] if version_a is None else next((d for d in versions if str(d["doc_version"]) == str(version_a)), None)
            doc_b = versions[-1] if version_b is None else next((d for d in versions if str(d["doc_version"]) == str(version_b)), None)
        else:
            doc_a = next((d for d in versions if str(d["doc_version"]) == str(version_a)), None)
            doc_b = next((d for d in versions if str(d["doc_version"]) == str(version_b)), None)
        if doc_a is None:
            raise ValueError(f"Không tìm thấy phiên bản '{version_a}' của tài liệu {code}.")
        if doc_b is None:
            raise ValueError(f"Không tìm thấy phiên bản '{version_b}' của tài liệu {code}.")
        if str(doc_a["doc_version"]) == str(doc_b["doc_version"]):
            raise ValueError(f"Hai phiên bản cần so sánh phải khác nhau (đều là v{doc_a['doc_version']}).")

        lines_a = str(doc_a.get("content_md", "")).splitlines()
        lines_b = str(doc_b.get("content_md", "")).splitlines()
        diff_lines = list(difflib.unified_diff(lines_a, lines_b, fromfile=f"{code} v{doc_a['doc_version']}", tofile=f"{code} v{doc_b['doc_version']}", lineterm="", n=1))

        added = [ln[1:].strip() for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++") and ln[1:].strip()]
        removed = [ln[1:].strip() for ln in diff_lines if ln.startswith("-") and not ln.startswith("---") and ln[1:].strip()]

        refs_a = {m.group(0).upper() for m in _SRS_REF_RE.finditer(f"{doc_a.get('applies_to','')} {doc_a.get('content_md','')}")}
        refs_b = {m.group(0).upper() for m in _SRS_REF_RE.finditer(f"{doc_b.get('applies_to','')} {doc_b.get('content_md','')}")}
        impacted_srs = sorted(refs_a | refs_b)

        # Find other ACTIVE documents referencing same domain prefix or overlapping SRS refs (evidence-based only)
        domain_tag = code.split("-")[1] if "-" in code else ""
        impacted_docs: list[dict[str, Any]] = []
        for other in self.rag.documents:
            o_code = str(other.get("doc_code", "")).upper()
            if o_code == code or str(other.get("status", "")).upper() != "ACTIVE":
                continue
            o_refs = {m.group(0).upper() for m in _SRS_REF_RE.finditer(f"{other.get('applies_to','')} {other.get('content_md','')}")}
            overlap_refs = sorted(impacted_srs_set := (set(impacted_srs) & o_refs))
            if overlap_refs or (domain_tag and f"-{domain_tag}-" in o_code) or (code in str(other.get("content_md", "")).upper()):
                reason_bits = []
                if code in str(other.get("content_md", "")).upper():
                    reason_bits.append(f"Trích dẫn trực tiếp {code}")
                if overlap_refs:
                    reason_bits.append(f"Chung tham chiếu SRS: {', '.join(overlap_refs[:4])}")
                if domain_tag and f"-{domain_tag}-" in o_code:
                    reason_bits.append(f"Cùng phân hệ {domain_tag}")
                impacted_docs.append(
                    {
                        "doc_code": o_code,
                        "doc_version": other.get("doc_version"),
                        "doc_type": other.get("doc_type"),
                        "link_reasons": reason_bits,
                    }
                )

        roles_impacted = sorted(
            {str(r).strip().upper() for r in doc_b.get("allowed_roles", [])}
            | {r.strip().upper() for r in str(doc_b.get("allowed_roles_csv", "")).split(",") if r.strip()}
        )

        impact_items = [
            {"item_id": f"SRS:{ref}", "kind": "SRS_RULE", "label": ref, "detail": f"Tham chiếu quy tắc / yêu cầu {ref}"}
            for ref in impacted_srs[:12]
        ] + [
            {
                "item_id": f"DOC:{d['doc_code']}",
                "kind": "RELATED_DOC",
                "label": f"{d['doc_code']} (v{d['doc_version']})",
                "detail": "; ".join(d.get("link_reasons", [])),
            }
            for d in impacted_docs[:10]
        ]

        return {
            "doc_code": code,
            "version_a": str(doc_a["doc_version"]),
            "status_a": doc_a.get("status"),
            "version_b": str(doc_b["doc_version"]),
            "status_b": doc_b.get("status"),
            "added_lines": added[:12],
            "removed_lines": removed[:12],
            "added_lines_clean": [_clean_diff_line(ln) for ln in added[:12]],
            "removed_lines_clean": [_clean_diff_line(ln) for ln in removed[:12]],
            "diff_excerpt": diff_lines[:36],
            "impact_draft": {
                "draft_only": True,
                "auto_modify_srs_blocked": True,
                "srs_and_rule_refs": impacted_srs,
                "impacted_documents": impacted_docs[:10],
                "impacted_roles": roles_impacted,
                "impact_items": impact_items,
                "suggested_test_focus": [f"Kiểm thử hồi quy {r} sau nâng cấp {code} v{doc_b['doc_version']}" for r in impacted_srs[:5]],
            },
        }

    def advise_record_context(
        self,
        *,
        token: str,
        user_roles: list[str],
        entity_type: str,
        entity_id: int,
        client_snapshot: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """OKA-04: Read live record from Web API, detect stale client context, combine hard SRS rules + ACTIVE SOP."""
        et = entity_type.strip().upper()
        live: dict[str, Any]
        sop_query: str
        hard_rules: list[dict[str, Any]] = []

        if et == "ORDER":
            live = self.web_client.get_order(token, entity_id)
            live_status = str(live.get("status", "")).upper()
            live_code = str(live.get("code", f"ORD-{entity_id}"))
            sop_query = f"trạng thái đơn {live_status} {live.get('service_type')} điều phối thanh toán hủy đơn BR-15"
            if live_status == "CONFIRMED":
                hard_rules.append({"rule": "Stage-1 State Transition", "text": "Đơn đang CONFIRMED: cần phân công xe/tài xế (TRN/RNT) hoặc tạo lô nhập kho (WHS).", "action_url": "/portal/transport"})
            elif live_status == "IN_PROGRESS":
                hard_rules.append({"rule": "Stage-1 Operations", "text": "Đơn đang IN_PROGRESS: cập nhật mốc thực tế kèm chứng từ trước khi COMPLETED.", "action_url": "/portal/transport"})
            elif live_status == "COMPLETED":
                hard_rules.append({"rule": "PAY-01..02", "text": "Đơn đã COMPLETED: đối chiếu công nợ VND và ghi nhận khoản thu hợp lệ (FIN).", "action_url": "/portal/payments"})
            elif live_status == "CANCELLED":
                hard_rules.append({"rule": "BR-15", "text": "Đơn đã CANCELLED: mọi khoản phải thu về 0 VND, nghiêm cấm chuyển tiếp vận hành hoặc thu thêm tiền.", "action_url": "/portal/sales"})
        elif et == "TRIP":
            live = self.web_client.get_trip(token, entity_id)
            live_status = str(live.get("status", "")).upper()
            live_code = str(live.get("code", f"TRP-{entity_id}"))
            sop_query = f"chuyến vận tải trạng thái {live_status} POD TRN-02 TRN-04 TRN-05 BR-09"
            if live_status == "PENDING_ASSIGNMENT":
                hard_rules.append({"rule": "BR-07 / BR-08 / BR-09", "text": "Chọn xe ACTIVE đủ tải trọng và trống lịch [start, end).", "action_url": "/portal/transport"})
            elif live_status == "IN_TRANSIT":
                hard_rules.append({"rule": "POL-TRN-001 v2.0", "text": "Xác nhận DELIVERED bắt buộc upload file POD hợp lệ (PDF/JPG/PNG <= 5MB).", "action_url": "/portal/transport"})
            elif live_status == "DELIVERED":
                hard_rules.append({"rule": "TRN-04", "text": "Chuyến đã DELIVERED kèm POD: có thể đóng hoàn tất COMPLETED.", "action_url": "/portal/transport"})
            else:
                hard_rules.append({"rule": "SOP-TRN-001", "text": f"Chuyến đang ở trạng thái {live_status}.", "action_url": "/portal/transport"})
        elif et == "LOT":
            live = self.web_client.get_warehouse_lot(token, entity_id)
            live_status = str(live.get("status", "")).upper()
            live_code = str(live.get("code", f"LOT-{entity_id}"))
            sop_query = f"lô kho trạng thái {live_status} WHS-02 WHS-03 WHS-05 BR-10 BR-11"
            hard_rules.append({"rule": "BR-10 & BR-11", "text": "Tồn tính riêng từng đơn vị Kiện/Thùng/Pallet (>= 0); phiếu điều chỉnh WHS-05 cần MGR duyệt trước khi POSTED.", "action_url": "/portal/warehouse"})
        else:
            raise ValueError(f"entity_type '{entity_type}' chưa hỗ trợ (dùng ORDER, TRIP hoặc LOT).")

        # Stale context detection
        snap = client_snapshot or {}
        stale_reasons: list[str] = []
        if snap.get("status") and str(snap["status"]).upper() != live_status:
            stale_reasons.append(f"Trạng thái trên màn hình là {snap['status']} nhưng Web hiện tại là {live_status}")
        if snap.get("version") is not None and live.get("version") is not None:
            raw_sv = snap["version"]
            if isinstance(raw_sv, bool) or not isinstance(raw_sv, (int, float, str)):
                raise ValueError("client_snapshot.version phải là số nguyên hợp lệ.")
            try:
                sv_int = int(raw_sv)
            except (TypeError, ValueError) as exc:
                raise ValueError("client_snapshot.version phải là số nguyên hợp lệ.") from exc
            if sv_int != int(live["version"]):
                stale_reasons.append(f"Phiên bản hồ sơ đã đổi ({sv_int} -> {live['version']})")
        if snap.get("updated_at") and live.get("updated_at") and str(snap["updated_at"]) != str(live["updated_at"]):
            stale_reasons.append("Thời điểm cập nhật bản ghi mới hơn dữ liệu đang mở")

        if stale_reasons:
            return {
                "entity_type": et,
                "entity_code": live_code,
                "stale_context_detected": True,
                "requires_reload": True,
                "stale_reasons": stale_reasons,
                "live_status": live_status,
                "answer_vi": "Dữ liệu hồ sơ đã thay đổi sau thời điểm mở màn hình. Vui lòng tải lại (Reload) dữ liệu mới trước khi xem gợi ý bước tiếp theo.",
                "read_only": True,
            }

        qa = self.answer_qa(query=sop_query, user_roles=user_roles, top_k=3, enable_abstention=False)
        return {
            "entity_type": et,
            "entity_code": live_code,
            "live_status": live_status,
            "stale_context_detected": False,
            "requires_reload": False,
            "hard_system_rules": hard_rules,
            "sop_guidelines": qa["source_jumps"],
            "citations": qa["citations"],
            "read_only": True,
        }


_DEFAULT_OKA: OKAService | None = None


def get_oka_service() -> OKAService:
    global _DEFAULT_OKA
    if _DEFAULT_OKA is None:
        _DEFAULT_OKA = OKAService()
    return _DEFAULT_OKA


def reset_oka_service() -> None:
    global _DEFAULT_OKA
    _DEFAULT_OKA = None
