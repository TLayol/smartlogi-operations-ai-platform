"""Chặng 2 Tests: SRI-01..05, OKA-01..04 (Version Diff & Stale Context), and IDP-01..04."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import httpx
import pytest

AI_DIR = Path(__file__).resolve().parents[1]
if str(AI_DIR) not in sys.path:
    sys.path.insert(0, str(AI_DIR))

from app.config import DATASETS_DIR
from app.knowledge.oka_service import OKAService
from app.knowledge.rag_service import get_rag_service
from app.nlp_ml.idp_service import get_idp_service
from app.nlp_ml.sri_service import get_sri_service, sri01_normalize_request_text, sri02_match_duplicate_requests
from app.web_client import WebApiClient


def test_sri01_to_sri05_workflow():
    raw = "cty tnhh thuc pham sach bao an   can van chuyen 1,5 tan hang kho tu KCN VSIP den KCN Dinh Vu luc 08:30 ngay 15/11/2026. sdt +84 988-776-655 GAP!"
    sri = get_sri_service()

    # SRI-01: keeps raw_text untouched, normalizes phone to 10 digits & weight to kg
    norm = sri01_normalize_request_text(raw)
    assert norm["raw_text"] == raw
    assert "0988776655" in norm["normalized_text"]
    assert "1500 kg" in norm["normalized_text"]

    # Ambiguity warning rather than silent guess
    amb = sri01_normalize_request_text("Can gui 2-3 chuyen hoac 1,5 tan tu Ha Noi den Hai Phong sdt 09123456")
    assert len(amb["warnings"]) >= 1

    # SRI-02: up to Top-5 matches, auto_merge=False, explicit match_reasons
    dup = sri02_match_duplicate_requests(
        query_name="cty tnhh thuc pham sach bao an",
        query_phone="0988776655",
        service_type="TRANSPORT",
        candidates=[
            {"code": "CUS-002", "name": "Công ty TNHH Thực Phẩm Sạch Bảo An", "phone": "0988776655", "service_type": "TRANSPORT"},
            {"code": "CUS-009", "name": "Công ty TNHH Cơ Khí Bắc Bộ", "phone": "0983221144", "service_type": "RENTAL"},
        ],
    )
    assert dup["auto_merge"] is False
    assert dup["max_candidates"] == 5
    assert dup["matches"][0]["code"] == "CUS-002"
    assert any("10 chữ số" in r for r in dup["matches"][0]["match_reasons"])

    # SRI-03..05: classification + extracted spans + missing clarification
    clar = sri.generate_clarification_and_handoff(raw)
    assert clar["service_type"] == "TRANSPORT"
    assert clar["extraction"]["classification"]["priority"] == "HIGH"
    fmap = {f["field"]: f for f in clar["extraction"]["extracted_fields"]}
    assert fmap["contact_phone"]["value"] == "0988776655"
    assert fmap["weight_kg"]["value"] == 1500
    assert fmap["weight_kg"]["source_span"] is not None

    # BR-10 decimal warehouse rejection in SRI-04
    whs_bad = sri.extract_fields("Can luu kho 2.5 thung hang kho ngay 20/11/2026 sdt 0912345678", service_hint="WAREHOUSE")
    assert len(whs_bad["validation_conflicts"]) >= 1


def test_oka01_to_oka04_qa_template_diff_and_stale_context():
    rag = get_rag_service()
    oka = OKAService(rag=rag)

    # OKA-01: Policy/Rule first + clickable source jump + SUPERSEDED awareness
    qa = oka.answer_qa(query="Quy định vận tải hàng hóa POL-TRN-001 v1.0 mới nhất và POD", user_roles=["DSP"])
    assert qa["abstained"] is False
    assert all(c["doc_version"] == "2.0" for c in qa["citations"] if c["doc_code"] == "POL-TRN-001")
    assert qa["superseded_warning"] is not None
    assert qa["source_jumps"][0]["web_url"].startswith("/portal/documents?code=")

    # OKA-01: Abstain cleanly on OOD
    ood = oka.answer_qa(query="Thủ tục thông quan xuất khẩu container đường biển đi cảng Los Angeles", user_roles=["MGR"])
    assert ood["abstained"] is True
    assert "Chưa đủ căn cứ" in ood["answer_vi"]

    # OKA-01: RBAC blocks WHS from payment policy
    whs_pay = oka.answer_qa(query="POL-PAY-001 quy định thu tiền", user_roles=["WHS"])
    assert not any(c["doc_code"] == "POL-PAY-001" for c in whs_pay["citations"])

    # OKA-02: Template recommender distinguishes system vs user vs approval fields
    tpl = oka.recommend_templates(situation="Cần lập phiếu điều chỉnh tồn kho WHS-05 do lệch 3 thùng", user_roles=["WHS"])
    assert any(r["doc_code"] == "TPL-WHS-001" for r in tpl["recommendations"])
    assert tpl["recommendations"][0]["auto_fill_missing_blocked"] is True

    # OKA-03: Real version diff & impact draft
    diff = oka.compare_versions_and_impact(doc_code="POL-TRN-001")
    assert diff["version_a"] != diff["version_b"]
    assert diff["impact_draft"]["auto_modify_srs_blocked"] is True
    assert len(diff["impact_draft"]["srs_and_rule_refs"]) >= 1

    # OKA-04: Context advisor via HTTP mock + stale context check
    def _handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/sales/orders/1":
            return httpx.Response(200, json={"id": 1, "code": "ORD-2026-0001", "status": "COMPLETED", "service_type": "TRANSPORT", "version": 4})
        return httpx.Response(404, json={})

    oka_ctx = OKAService(rag=rag, web_client=WebApiClient(base_url="http://mock-web", max_retries=0, transport=httpx.MockTransport(_handler)))
    stale = oka_ctx.advise_record_context(
        token="tok", user_roles=["FIN"], entity_type="ORDER", entity_id=1, client_snapshot={"status": "IN_PROGRESS", "version": 3}
    )
    assert stale["stale_context_detected"] is True
    assert stale["requires_reload"] is True

    fresh = oka_ctx.advise_record_context(
        token="tok", user_roles=["FIN"], entity_type="ORDER", entity_id=1, client_snapshot={"status": "COMPLETED", "version": 4}
    )
    assert fresh["stale_context_detected"] is False
    assert fresh["read_only"] is True
    assert len(fresh["hard_system_rules"]) >= 1


def test_idp01_to_idp04_pdf_mismatch_checklist_and_summary():
    idp = get_idp_service()
    manifest = json.loads((DATASETS_DIR / "idp_documents_eval" / "manifest.json").read_text(encoding="utf-8"))
    pdf_case = next(d for d in manifest["documents"] if d["file_rel_path"].endswith(".pdf") and d["has_mismatch"])
    fpath = DATASETS_DIR / pdf_case["file_rel_path"]

    out = idp.classify_and_extract(filename=fpath.name, file_bytes=fpath.read_bytes())
    assert out["doc_type"] == pdf_case["expected_doc_type"]
    assert out["auto_post_blocked"] is True
    assert out["fields"]["order_code"]["value"] == pdf_case["expected_order_code"]

    # Bad extension & oversize blocked
    with pytest.raises(ValueError):
        idp.classify_and_extract(filename="evil.exe", file_bytes=b"MZ")

    # IDP-02 catches quantity mismatch against snapshot
    chk = idp.check_completeness_and_consistency(extracted_doc=out, order_snapshot=pdf_case["expected_order_snapshot"])
    assert chk["ready_to_confirm"] is False
    assert len(chk["blocking_errors"]) >= 1

    # IDP-03 rejects wrong-order file & incomplete workflow
    wf = idp.verify_workflow_checklist(
        service_type="TRANSPORT",
        status="COMPLETED",
        order_code="ORD-2026-0001",
        attached_docs=[{"doc_type": "QUOTE_ACCEPTED", "order_code": "ORD-2026-0001"}, {"doc_type": "POD_DELIVERY", "order_code": "ORD-2026-9999"}],
    )
    assert wf["sufficient_for_review"] is False
    assert len(wf["wrong_order_docs"]) == 1
    assert "POD_DELIVERY" in wf["missing_docs"]

    # IDP-04 grounded summary with zero legal fault claims
    sm = idp.summarize_document_or_incident(
        source_text="Sự cố đơn ORD-2026-0001 xe 29C-102.45 trễ 60 phút, chi phí chờ dự kiến 450000 VND.",
        doc_code="INC-01",
    )
    assert sm["legal_liability_ruled_out"] is True
    assert "ORD-2026-0001" in sm["summary_text"]
    assert len(sm["grounded_numbers"]) == 1


def test_idp_scanned_pdf_camera_ocr_and_blur_guard():
    idp = get_idp_service()
    manifest = json.loads((DATASETS_DIR / "idp_documents_eval" / "manifest.json").read_text(encoding="utf-8"))
    docs = manifest["documents"]

    # 1. Realistic Digital PDF (no DOC_TYPE cheat tags)
    dig_case = next(d for d in docs if d.get("media_kind") == "DIGITAL_PDF" and not d.get("has_missing_required"))
    r_dig = idp.classify_and_extract(filename=Path(dig_case["file_rel_path"]).name, file_bytes=(DATASETS_DIR / dig_case["file_rel_path"]).read_bytes())
    assert "DOC_TYPE:" not in r_dig["source_text_excerpt"]
    assert r_dig["source_meta"]["source_kind"] == "DIGITAL_PDF"
    assert r_dig["doc_type"] == dig_case["expected_doc_type"]
    assert r_dig["fields"]["order_code"]["value"] == dig_case["expected_order_code"]
    assert r_dig["fields"]["amount_vnd"]["value"] == dig_case["expected_amount_vnd"]
    assert r_dig["fields"]["quantity"]["value"] == dig_case["expected_qty"]

    # 2. Scanned image-only PDF -> auto PyMuPDF + OpenCV + Tesseract fallback
    scan_case = next(d for d in docs if d.get("media_kind") == "SCANNED_PDF" and not d.get("has_missing_required"))
    r_scan = idp.classify_and_extract(filename=Path(scan_case["file_rel_path"]).name, file_bytes=(DATASETS_DIR / scan_case["file_rel_path"]).read_bytes())
    assert r_scan["source_meta"]["source_kind"] == "SCANNED_PDF"
    assert r_scan["source_meta"]["ocr_pages"] == 1
    assert r_scan["doc_type"] == scan_case["expected_doc_type"]
    assert r_scan["fields"]["order_code"]["value"] == scan_case["expected_order_code"]
    assert r_scan["fields"]["amount_vnd"]["value"] == scan_case["expected_amount_vnd"]

    # 3. Skewed & shadowed camera image photo -> OpenCV deskew + illumination cleanup + layout extraction
    cam_case = next(d for d in docs if d.get("media_kind") == "CAMERA_NOISY_IMAGE" and not d.get("has_missing_required"))
    r_cam = idp.classify_and_extract(filename=Path(cam_case["file_rel_path"]).name, file_bytes=(DATASETS_DIR / cam_case["file_rel_path"]).read_bytes())
    assert r_cam["source_meta"]["source_kind"] == "IMAGE_SCAN"
    assert abs(float(r_cam["source_meta"]["skew_deg"])) >= 1.5
    assert r_cam["doc_type"] == cam_case["expected_doc_type"]
    assert r_cam["fields"]["order_code"]["value"] == cam_case["expected_order_code"]
    assert r_cam["fields"]["amount_vnd"]["value"] == cam_case["expected_amount_vnd"]

    # 4. Severely blurry image rejected by quality gate instead of hallucinating fields
    blur_case = next(d for d in docs if d.get("is_blurry_extreme"))
    p_blur = DATASETS_DIR / blur_case["file_rel_path"]
    r_blur = idp.classify_and_extract(filename=p_blur.name, file_bytes=p_blur.read_bytes())
    assert r_blur["requires_human_review"] is True
    assert r_blur["doc_type"] == "UNKNOWN"
    assert r_blur["fields"]["order_code"]["value"] is None

    # 5. Verify demo/files_upload samples for manual instructor testing
    demo_dir = DATASETS_DIR.parents[2] / "demo" / "files_upload"
    if demo_dir.is_dir():
        p04 = demo_dir / "04_anh_ban_giao_thue_xe_MAU.jpg"
        r04 = idp.classify_and_extract(filename=p04.name, file_bytes=p04.read_bytes())
        assert r04["doc_type"] == "RENTAL_HANDOVER"
        assert r04["fields"]["plate"]["value"] == "29H-558.12"
        assert r04["fields"]["km_index"]["value"] == 14250

        p05 = demo_dir / "05_anh_mo_nhoe_TEST_BLUR.jpg"
        r05 = idp.classify_and_extract(filename=p05.name, file_bytes=p05.read_bytes())
        assert r05["requires_human_review"] is True
        assert r05["doc_type"] == "UNKNOWN"


def test_chunk_markdown_skips_heading_only_sections():
    from app.knowledge.rag_utils import chunk_markdown_document

    doc = {
        "doc_code": "POL-TEST-001",
        "doc_version": "1.0",
        "title": "Test Policy",
        "status": "ACTIVE",
        "visibility": "INTERNAL",
        "allowed_roles": ["MGR"],
        "content_md": "# Root Heading\n\n## Empty Subheading\n\n### Actual Section\nNội dung chính sách hợp lệ có dữ liệu đầy đủ.\n",
    }
    chunks = chunk_markdown_document(doc)
    assert len(chunks) == 1
    assert chunks[0]["section_title"] == "Actual Section"
    assert "Nội dung chính sách hợp lệ" in chunks[0]["text"]
