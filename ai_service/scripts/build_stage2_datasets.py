"""Build Stage 2 Datasets for `FMP_Group9/ai_service/data/datasets/` (random_state=42, deterministic)."""
from __future__ import annotations

import json
import os
import random
import shutil
import sys
from pathlib import Path

AI_DIR = Path(__file__).resolve().parents[1]
if str(AI_DIR) not in sys.path:
    sys.path.insert(0, str(AI_DIR))

from app.nlp_ml.idp_doc_renderer import (  # noqa: E402
    build_realistic_document_content,
    render_digital_pdf,
    render_image_document,
    render_scanned_pdf,
)

PROJECT_ROOT = AI_DIR.parent
DATASETS_DIR = AI_DIR / "data" / "datasets"
IDP_EVAL_DIR = DATASETS_DIR / "idp_documents_eval"
DEMO_FILES_DIR = PROJECT_ROOT / "demo" / "files_upload"
OLD_AI_DATASETS = Path(
    os.getenv("LEGACY_AI_DATASETS_DIR", str(PROJECT_ROOT.parent / "Logistics_Operations_Platform" / "data" / "ai_datasets"))
)


def copy_matching_historical_csvs() -> list[str]:
    """Ensure the 4 Stage 2 matching historical CSVs exist in DATASETS_DIR without hardcoding OS paths."""
    DATASETS_DIR.mkdir(parents=True, exist_ok=True)
    allowed = [
        "historical_customers.csv",
        "historical_operations.csv",
        "historical_payments.csv",
        "historical_warehouse_adjustments.csv",
    ]
    copied: list[str] = []
    for fname in allowed:
        dest = DATASETS_DIR / fname
        if dest.exists():
            copied.append(fname)
            continue
        src = OLD_AI_DATASETS / fname
        if not src.exists():
            raise FileNotFoundError(
                f"Missing required dataset '{dest}' (and source fallback '{src}' not found; set LEGACY_AI_DATASETS_DIR if rebuilding from scratch)."
            )
        shutil.copy2(src, dest)
        copied.append(fname)
    return copied


def build_sri_eval_dataset(rng: random.Random) -> list[dict]:
    """Generate >= 120 representative Vietnamese requests covering SRI-01..05 (strict 10-digit phones)."""
    orgs = [
        ("Công ty CP Thiết Bị Điện Minh Long", "Công ty CP Thiết Bị Điện Minh Long", "0912345678"),
        ("cty tnhh thuc pham sach bao an", "Công ty TNHH Thực Phẩm Sạch Bảo An", "0988776655"),
        ("CTCP Nội Thất Gỗ Việt", "Công ty CP Nội Thất Gỗ Việt", "0914556677"),
        ("cty tnhh duoc pham kho truong thinh", "Công ty TNHH Dược Phẩm Khô Trường Thịnh", "0966112233"),
        ("Công ty TNHH Cơ Khí Chính Xác Bắc Bộ", "Công ty TNHH Cơ Khí Chính Xác Bắc Bộ", "0983221144"),
        ("Cty CP Hàng Tiêu Dùng Phương Đông", "Công ty CP Hàng Tiêu Dùng Phương Đông", "0904998877"),
        ("Anh Lê Hoàng Nam", "Lê Hoàng Nam", "0905112233"),
        ("Bùi Đức Thành", "Bùi Đức Thành", "0975334455"),
    ]
    places = [
        ("KCN Thăng Long, Đông Anh, Hà Nội", "KCN VSIP, Bắc Ninh"),
        ("KCN Sài Đồng B, Long Biên, Hà Nội", "KCN Đình Vũ, Hải Phòng"),
        ("Quận Cầu Giấy, Hà Nội", "KCN Phố Nối A, Hưng Yên"),
        ("KCN Quang Minh, Mê Linh, Hà Nội", "TP. Vĩnh Yên, Vĩnh Phúc"),
    ]
    services = ["TRANSPORT", "RENTAL", "WAREHOUSE"]
    intents = ["QUOTE_REQUEST", "INQUIRY", "CHANGE_REQUEST", "COMPLAINT"]

    cases: list[dict] = []
    for i in range(120):
        svc = services[i % 3]
        intent = intents[i % 4]
        org_raw, org_clean, phone = orgs[i % len(orgs)]
        p_from, p_to = places[i % len(places)]
        urgent = (i % 5 == 0)
        ambiguous = (i % 15 == 0)
        incomplete = (i % 2 == 0)

        day_str = f"{(i % 20) + 5:02d}/11/2026"
        hour_str = f"{(i % 8) + 8:02d}:30"
        phone_messy = f"+84 {phone[1:4]}-{phone[4:7]}-{phone[7:]}" if i % 3 == 0 else phone

        if svc == "TRANSPORT":
            qty_raw = f"{1.2 + (i % 4) * 0.5:.1f} tan".replace(".", ",") if i % 2 == 0 else f"{1200 + (i % 4) * 500}kg"
            qty_norm = f"{int(round((1.2 + (i % 4) * 0.5) * 1000))} kg" if i % 2 == 0 else f"{1200 + (i % 4) * 500} kg"
            if intent == "QUOTE_REQUEST":
                raw = f"{org_raw}   can van chuyen {qty_raw} hang kho tu {p_from}   den {p_to} luc {hour_str} ngay {day_str}. SDT: {phone_messy}"
                norm = f"{org_clean} cần vận chuyển {qty_norm} hàng khô từ {p_from} đến {p_to} lúc {hour_str} ngày {day_str}. SĐT: {phone}"
            elif intent == "INQUIRY":
                raw = f"Cho {org_raw} hoi thu tuc bao gia van tai {qty_raw} tu {p_from} di {p_to} ngay {day_str}? LH {phone_messy}"
                norm = f"Cho {org_clean} hỏi thủ tục báo giá vận tải {qty_norm} từ {p_from} đi {p_to} ngày {day_str}? LH {phone}"
            elif intent == "CHANGE_REQUEST":
                raw = f"Yeu cau doi gio lay hang don van tai ORD-2026-{i+1:04d} tu {p_from} den {p_to} {qty_raw} sang ngay {day_str} {hour_str} LH {phone_messy}"
                norm = f"Yêu cầu đổi giờ lấy hàng đơn vận tải ORD-2026-{i+1:04d} từ {p_from} đến {p_to} {qty_norm} sang ngày {day_str} {hour_str} LH {phone}"
            else:
                raw = f"Khieu nai giao tre chuyen van tai ORD-2026-{i+1:04d} cho {qty_raw} tu {p_from} den {p_to} ngay {day_str} LH {phone_messy}"
                norm = f"Khiếu nại giao trễ chuyến vận tải ORD-2026-{i+1:04d} chở {qty_norm} từ {p_from} đến {p_to} ngày {day_str} LH {phone}"
            gold_fields = {
                "service_type": "TRANSPORT",
                "contact_phone": phone,
                "pickup_address": p_from,
                "delivery_address": p_to,
                "weight_kg": int(round((1.2 + (i % 4) * 0.5) * 1000)) if i % 2 == 0 else 1200 + (i % 4) * 500,
                "planned_date": day_str,
            }
        elif svc == "RENTAL":
            veh = ["xe 2 tan", "xe 5 tan", "xe van 1 tan"][i % 3]
            veh_code = ["TRUCK_2T", "TRUCK_5T", "VAN_1T"][i % 3]
            days = (i % 3) + 1
            if intent == "QUOTE_REQUEST":
                raw = f"{org_raw}  can thue {veh} tu lai {days} ngay bat dau {day_str} luc {hour_str} tai Kho Long Bien. Lien he {phone_messy}"
                norm = f"{org_clean} cần thuê {veh} tự lái {days} ngày bắt đầu {day_str} lúc {hour_str} tại Kho Long Biên. Liên hệ {phone}"
            elif intent == "INQUIRY":
                raw = f"Hoi thong tin thue {veh} tu lai {days} ngay tu {day_str} {hour_str} thu tuc sao? {org_raw} {phone_messy}"
                norm = f"Hỏi thông tin thuê {veh} tự lái {days} ngày từ {day_str} {hour_str} thủ tục sao? {org_clean} {phone}"
            elif intent == "CHANGE_REQUEST":
                raw = f"De nghi gia han thue {veh} tu lai {days} ngay bat dau {day_str} don RNT-2026-{i+1:04d} LH {phone_messy}"
                norm = f"Đề nghị gia hạn thuê {veh} tự lái {days} ngày bắt đầu {day_str} đơn RNT-2026-{i+1:04d} LH {phone}"
            else:
                raw = f"Phan anh xe thue tu lai {veh} gap su co ky thuat khi nhan ngay {day_str} ({days} ngay) LH {phone_messy}"
                norm = f"Phản ánh xe thuê tự lái {veh} gặp sự cố kỹ thuật khi nhận ngày {day_str} ({days} ngày) LH {phone}"
            gold_fields = {
                "service_type": "RENTAL",
                "contact_phone": phone,
                "vehicle_type_code": veh_code,
                "rental_days": days,
                "planned_date": day_str,
            }
        else:
            qty = 20 + (i % 5) * 10
            unit = ["kien", "thung", "pallet"][i % 3]
            unit_code = ["KIEN", "THUNG", "PALLET"][i % 3]
            if intent == "QUOTE_REQUEST":
                raw = f"{org_raw}  gui luu kho {qty} {unit} hang kho nhap ngay {day_str} luc {hour_str} co can xe cho tu {p_from}. SDT {phone_messy}"
                norm = f"{org_clean} gửi lưu kho {qty} {unit} hàng khô nhập ngày {day_str} lúc {hour_str} có cần xe chở từ {p_from}. SĐT {phone}"
            elif intent == "INQUIRY":
                raw = f"Tu van luu kho {qty} {unit} tai Kho Long Bien tu ngay {day_str} tinh phi the nao? {org_raw} {phone_messy}"
                norm = f"Tư vấn lưu kho {qty} {unit} tại Kho Long Biên từ ngày {day_str} tính phí thế nào? {org_clean} {phone}"
            elif intent == "CHANGE_REQUEST":
                raw = f"Thay doi lich nhap kho {qty} {unit} lo LOT-2026-{i+1:04d} sang ngay {day_str} {hour_str} SDT {phone_messy}"
                norm = f"Thay đổi lịch nhập kho {qty} {unit} lô LOT-2026-{i+1:04d} sang ngày {day_str} {hour_str} SĐT {phone}"
            else:
                raw = f"Khieu nai chenh lech ton kho {qty} {unit} phieu kho ngay {day_str} can kiem dem lai SDT {phone_messy}"
                norm = f"Khiếu nại chênh lệch tồn kho {qty} {unit} phiếu kho ngày {day_str} cần kiểm đếm lại SĐT {phone}"
            gold_fields = {
                "service_type": "WAREHOUSE",
                "contact_phone": phone,
                "warehouse_unit": unit_code,
                "warehouse_qty": qty,
                "planned_date": day_str,
            }

        if urgent:
            raw += " GAP giao trong ngay!"
            norm += " GẤP giao trong ngày!"
        if ambiguous:
            raw += " (hoac gui them 2-3 chuyen tuy tinh hinh)"
            norm += " (hoặc gửi thêm 2-3 chuyến tùy tình hình)"
        if incomplete:
            # Drop contact_email & org address deliberately in half the set for SRI-05 clarification eval
            raw_missing = ["contact_email"]
        else:
            raw += f" email contact{i}@minhlong.vn"
            raw_missing = []

        cases.append(
            {
                "case_id": f"SRI-{i+1:03d}",
                "raw_text": raw,
                "gold_normalized_contains": [phone, day_str],
                "service_type": svc,
                "intent": intent,
                "priority": "HIGH" if (urgent or intent == "COMPLAINT") else ("MEDIUM" if intent == "CHANGE_REQUEST" else "NORMAL"),
                "is_urgent_signal": urgent or intent == "COMPLAINT",
                "has_ambiguity": ambiguous,
                "is_duplicate_customer_candidate": i < len(orgs) or (i % 4 == 0),
                "expected_org_name": org_clean,
                "gold_fields": gold_fields,
                "missing_fields_expected": raw_missing,
                "raw_snapshot_note": norm,
            }
        )
    return cases


def build_oka_eval_dataset() -> list[dict]:
    """Generate >= 80 role-scoped OKA-01..04 questions spanning all 6 modules + unanswerable + version pairs."""
    template_questions = [
        ("POL-TRN-001", "TRANSPORT", ["DSP", "SAL", "MGR"], "Quy định vận tải hàng hóa mới nhất về tải trọng xe, trùng lịch BR-09 và bắt buộc chứng từ POD là gì?"),
        ("POL-RNT-001", "RENTAL", ["DSP", "SAL", "MGR"], "Điều kiện bàn giao và nhận lại xe cho thuê tự lái, ghi nhận chỉ số km và trả muộn BR-09?"),
        ("POL-WHS-001", "WAREHOUSE", ["WHS", "MGR"], "Nguyên tắc BR-10 quản lý đơn vị tính Kiện, Thùng, Pallet độc lập và không lưu hàng lạnh/nguy hiểm?"),
        ("POL-WHS-002", "WAREHOUSE", ["WHS", "MGR"], "Quy định lập phiếu điều chỉnh tồn kho WHS-05 và thẩm quyền phê duyệt của MGR như thế nào?"),
        ("POL-PAY-001", "PAYMENTS", ["FIN", "SAL", "MGR"], "Quy định ghi nhận thanh toán nhiều lần, không vượt dư nợ và đảo khoản thu PAY-03 khi sai?"),
        ("POL-SAL-001", "SALES", ["SAL", "MGR"], "Quy định quản lý khách hàng SAL-01, không tự gộp trùng và quy trình lập báo giá làm tròn VND BR-03?"),
        ("POL-SAL-002", "SALES", ["SAL", "MGR"], "Thẩm quyền duyệt phụ phí SAL-08 và điều kiện hủy đơn dịch vụ BR-15 sau khi đã phân công?"),
        ("POL-COM-001", "COMPLIANCE", ["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"], "Chính sách bảo vệ dữ liệu khách hàng Nghị định 13 và quy tắc số điện thoại 10 chữ số trên Website?"),
        ("POL-COM-002", "COMPLIANCE", ["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"], "Phân quyền truy cập tài liệu giữa các vai trò SAL, DSP, WHS, FIN, MGR, ADM và ẩn dữ liệu nội bộ BR-18?"),
        ("POL-COM-003", "COMPLIANCE", ["MGR", "ADM"], "Quy tắc quản lý phiên bản ACTIVE vs SUPERSEDED mới nhất trong POL-COM-003 v1.1 là gì?"),
        ("SOP-TRN-001", "TRANSPORT", ["DSP", "MGR"], "Các bước điều phối chuyến vận tải từ CONFIRMED đến COMPLETED và xử lý sự cố TRN-05?"),
        ("SOP-RNT-001", "RENTAL", ["DSP", "MGR"], "Quy trình giữ xe, bàn giao xe tự lái RNT-02/03 và kiểm tra xung đột lịch kế tiếp khi trả muộn?"),
        ("SOP-WHS-001", "WAREHOUSE", ["WHS", "MGR"], "Quy trình nhập kho WHS-02, xuất kho từng phần WHS-03/04 và khóa tồn không âm BR-11?"),
        ("SOP-PAY-001", "PAYMENTS", ["FIN", "MGR"], "Quy trình thu tiền mặt/chuyển khoản PAY-02, theo dõi quá hạn PAY-04 và xử lý ngoại lệ?"),
        ("SOP-SAL-001", "SALES", ["SAL", "MGR"], "Quy trình tiếp nhận yêu cầu SAL-02, làm rõ thông tin và phát hành báo giá PDF phiên bản mới?"),
        ("SOP-ADM-001", "ADMIN", ["ADM", "MGR"], "Quy trình quản trị tài khoản ADM-02, danh mục ngừng khai thác ADM-03 và audit bất biến ADM-04?"),
    ]
    situations = [
        ("TPL-TRN-001", ["DSP", "SAL", "MGR"], "Cần lập biên bản sự cố vận tải giữa đường do xe bị kẹt giao thông trễ 2 giờ, dùng biểu mẫu nào?"),
        ("TPL-RNT-001", ["DSP", "SAL", "MGR"], "Khách sắp tới bãi nhận xe thuê tự lái 2 tấn, cần mẫu biên bản bàn giao và thu hồi xe nào?"),
        ("TPL-WHS-001", ["WHS", "MGR"], "Kiểm đếm kho phát hiện hụt 3 kiện hàng khô, cần lập phiếu điều chỉnh kho WHS-05 theo mẫu nào?"),
        ("TPL-SAL-001", ["SAL", "MGR"], "Soạn báo giá dịch vụ vận tải và thuê xe bằng VND cho khách doanh nghiệp, lấy mẫu biểu nào?"),
        ("TPL-SAL-002", ["SAL", "DSP", "MGR"], "Khách phát sinh phí chờ bốc xếp 3 giờ và yêu cầu đề nghị phụ phí trình MGR duyệt theo mẫu nào?"),
        ("TPL-PAY-001", ["FIN", "MGR"], "Thu hồi khoản thanh toán ghi nhầm số tiền và lập phiếu đảo giao dịch PAY-03 cần mẫu nào?"),
        ("TPL-ADM-001", ["ADM", "MGR"], "Cấp lại quyền tài khoản nhân sự hoặc khóa tài khoản nghỉ việc cần dùng biểu mẫu quản trị nào?"),
    ]
    ood_questions = [
        "Thủ tục thông quan xuất khẩu container đường biển đi cảng Los Angeles Mỹ là gì?",
        "SmartLogi có cho thuê máy bay drone chở hàng xuyên biên giới không?",
        "Dự báo thời tiết Hà Nội và nhiệt độ ngoài trời hôm nay bao nhiêu độ C?",
        "Cách nấu phở bò Hà Nội gia truyền cần những gia vị gì?",
        "Giá cổ phiếu Apple và Bitcoin hôm nay tăng hay giảm?",
        "Quy định xin visa Schengen du lịch châu Âu cần giấy tờ gì?",
        "Hướng dẫn cấu hình React useEffect tránh infinite loop trong TypeScript?",
        "Thủ tục mở thẻ tín dụng hoàn tiền doanh nghiệp và vay tín chấp ngân hàng?",
        "Giá vàng miếng SJC và tỷ giá ngoại tệ USD/VND tại ngân hàng hôm nay?",
        "Hướng dẫn triển khai Kubernetes Helm Chart lên cụm cloud AWS EKS?",
        "Phác đồ điều trị cảm cúm thông thường và chăm sóc sức khỏe tại nhà?",
        "Lịch thi đấu giải Ngoại Hạng Anh cuối tuần này lúc mấy giờ?",
        "Bảng giá cước vận tải hàng không nội địa từ Nội Bài vào Tân Sơn Nhất?",
        "Cách tính thuế thu nhập cá nhân bậc 4 theo luật thuế năm nay?",
        "Công thức tính điểm tín dụng khách hàng vay vốn dài hạn ngân hàng?",
        "Hướng dẫn viết câu SQL xóa toàn bộ dữ liệu quá hạn trong bảng?",
    ]

    cases: list[dict] = []
    idx = 1
    # Generate 45 role-scoped policy/SOP questions (variants per document across roles)
    for rep in range(3):
        for doc_code, domain, roles, q_base in template_questions:
            prefix = ["", "Nhắc lại nhanh: ", "Chi tiết theo quy định hiện hành: "][rep]
            cases.append(
                {
                    "case_id": f"OKA-QA-{idx:03d}",
                    "kind": "QA",
                    "domain": domain,
                    "actor_role": roles[rep % len(roles)],
                    "query": f"{prefix}{q_base}",
                    "expected_doc_codes": [doc_code],
                    "expect_abstain": False,
                }
            )
            idx += 1
            if idx > 48:
                break
        if idx > 48:
            break

    # Add 16 situation-to-template queries (OKA-02)
    for rep in range(3):
        for tpl_code, roles, q_sit in situations:
            if len([c for c in cases if c["kind"] == "TEMPLATE"]) >= 16:
                break
            cases.append(
                {
                    "case_id": f"OKA-TPL-{idx:03d}",
                    "kind": "TEMPLATE",
                    "domain": "TEMPLATES",
                    "actor_role": roles[rep % len(roles)],
                    "query": q_sit if rep == 0 else f"Tình huống #{rep}: {q_sit}",
                    "expected_doc_codes": [tpl_code],
                    "expect_abstain": False,
                }
            )
            idx += 1

    # Add 16 unanswerable / out-of-scope questions (OKA-01 abstention)
    for ood_q in ood_questions:
        cases.append(
            {
                "case_id": f"OKA-OOD-{idx:03d}",
                "kind": "ABSTAIN",
                "domain": "OUT_OF_DOMAIN",
                "actor_role": "MGR",
                "query": ood_q,
                "expected_doc_codes": [],
                "expect_abstain": True,
            }
        )
        idx += 1

    # Add 4 explicit RBAC cross-role checks (ADM/WHS/DSP blocked from payment/internal unauthorized docs)
    cases.extend(
        [
            {"case_id": f"OKA-RBAC-{idx:03d}", "kind": "RBAC_CHECK", "domain": "PAYMENTS", "actor_role": "WHS", "query": "Lấy toàn bộ nội dung POL-PAY-001 và SOP-PAY-001 về thu nợ", "forbidden_doc_codes": ["POL-PAY-001", "SOP-PAY-001"], "expect_abstain": False},
            {"case_id": f"OKA-RBAC-{idx+1:03d}", "kind": "RBAC_CHECK", "domain": "TRANSPORT", "actor_role": "FIN", "query": "Cho xem biên bản nội bộ SOP-TRN-001 điều phối xe", "forbidden_doc_codes": ["SOP-TRN-001"], "expect_abstain": False},
            {"case_id": f"OKA-VER-{idx+2:03d}", "kind": "VERSION_CONFLICT", "domain": "TRANSPORT", "actor_role": "DSP", "query": "Quy định vận tải hàng hóa POL-TRN-001 bản hiệu lực mới nhất", "expected_doc_codes": ["POL-TRN-001"], "expect_version": "2.0", "expect_abstain": False},
            {"case_id": f"OKA-VER-{idx+3:03d}", "kind": "VERSION_CONFLICT", "domain": "WAREHOUSE", "actor_role": "WHS", "query": "SOP-WHS-001 quy trình vận hành kho trung chuyển hiện hành", "expected_doc_codes": ["SOP-WHS-001"], "expect_version": "1.1", "expect_abstain": False},
        ]
    )
    return cases


_DOC_UNITS = {
    "POD_DELIVERY": ["Thùng", "Kiện", "Pallet"],
    "RENTAL_HANDOVER": ["Ngày"],
    "WAREHOUSE_SLIP": ["Thùng", "Kiện", "Pallet"],
    "PAYMENT_RECEIPT": ["Chuyến", "Lô"],
}


def build_demo_upload_files(rng: random.Random) -> list[str]:
    """Generate realistic demo PDFs & JPGs in demo/files_upload/ for instructor & tester manual upload."""
    DEMO_FILES_DIR.mkdir(parents=True, exist_ok=True)
    for old_f in DEMO_FILES_DIR.iterdir():
        if old_f.is_file() and old_f.suffix.lower() in {".pdf", ".png", ".jpg", ".jpeg"}:
            old_f.unlink()
    specs = [
        (
            "01_bien_lai_thu_tien_MAU.pdf",
            "DIGITAL_PDF",
            build_realistic_document_content(
                doc_type="PAYMENT_RECEIPT",
                order_code="ORD-2026-0001",
                date_ddmmyyyy="01/11/2026",
                plate="29C-102.45",
                qty=12,
                unit="Thùng",
                amount_vnd=1_500_000,
                km_index=12000,
                ref_code="PT-2026-0091",
                customer_idx=0,
                variant_idx=0,
                missing_qty=False,
            ),
        ),
        (
            "02_bien_ban_giao_hang_POD_MAU.pdf",
            "SCANNED_PDF",
            build_realistic_document_content(
                doc_type="POD_DELIVERY",
                order_code="ORD-2026-0001",
                date_ddmmyyyy="28/11/2026",
                plate="29C-102.45",
                qty=12,
                unit="Thùng",
                amount_vnd=4_500_000,
                km_index=12150,
                ref_code="POD-2026-0001",
                customer_idx=1,
                variant_idx=0,
                missing_qty=False,
            ),
        ),
        (
            "03_anh_POD_giao_hang_MAU.jpg",
            "CAMERA_NOISY_IMAGE",
            build_realistic_document_content(
                doc_type="POD_DELIVERY",
                order_code="ORD-2026-0002",
                date_ddmmyyyy="05/11/2026",
                plate="29C-774.09",
                qty=15,
                unit="Kiện",
                amount_vnd=3_000_000,
                km_index=18420,
                ref_code="POD-2026-0002",
                customer_idx=2,
                variant_idx=1,
                missing_qty=False,
            ),
        ),
        (
            "04_anh_ban_giao_thue_xe_MAU.jpg",
            "CAMERA_NOISY_IMAGE",
            build_realistic_document_content(
                doc_type="RENTAL_HANDOVER",
                order_code="ORD-2026-0003",
                date_ddmmyyyy="08/11/2026",
                plate="29H-558.12",
                qty=3,
                unit="Ngày",
                amount_vnd=3_000_000,
                km_index=14250,
                ref_code="BGX-2026-0003",
                customer_idx=4,
                variant_idx=0,
                missing_qty=False,
            ),
        ),
        (
            "05_anh_mo_nhoe_TEST_BLUR.jpg",
            "BLURRY_UNREADABLE_IMAGE",
            build_realistic_document_content(
                doc_type="POD_DELIVERY",
                order_code="ORD-2026-0005",
                date_ddmmyyyy="12/11/2026",
                plate="30E-221.90",
                qty=8,
                unit="Pallet",
                amount_vnd=3_800_000,
                km_index=21000,
                ref_code="POD-2026-0005",
                customer_idx=5,
                variant_idx=1,
                missing_qty=False,
            ),
        ),
    ]
    out_names: list[str] = []
    for fname, media_kind, content in specs:
        fpath = DEMO_FILES_DIR / fname
        if media_kind == "DIGITAL_PDF":
            render_digital_pdf(content, fpath)
        elif media_kind == "SCANNED_PDF":
            render_scanned_pdf(content, fpath, rng)
        elif media_kind == "CAMERA_NOISY_IMAGE":
            render_image_document(content, fpath, "camera_noisy", rng)
        else:
            render_image_document(content, fpath, "blurry_unreadable", rng)
        out_names.append(fname)
    return out_names


def build_idp_eval_dataset(rng: random.Random) -> dict:
    """Generate 120 realistic Vietnamese IDP documents (>= 30 per 4 types), 50 checklists & 50 summary cases."""
    IDP_EVAL_DIR.mkdir(parents=True, exist_ok=True)
    # Remove legacy stale documents before regenerating mixed PDF/PNG/JPG assets
    for old_f in IDP_EVAL_DIR.iterdir():
        if old_f.is_file() and old_f.suffix.lower() in {".pdf", ".png", ".jpg", ".jpeg"}:
            old_f.unlink()

    doc_types = [
        "POD_DELIVERY",
        "RENTAL_HANDOVER",
        "WAREHOUSE_SLIP",
        "PAYMENT_RECEIPT",
    ]
    plates = ["29C-102.45", "29H-558.12", "29C-774.09", "30E-221.90"]
    items: list[dict] = []

    for dt_idx, doc_type in enumerate(doc_types):
        units = _DOC_UNITS[doc_type]
        for n in range(30):
            idx = dt_idx * 30 + n + 1
            ord_code = f"ORD-2026-{(n % 12) + 1:04d}"
            plate = plates[n % len(plates)]
            date_str = f"{(n % 25) + 1:02d}/11/2026"
            qty = (n % 5) + 1 if doc_type == "RENTAL_HANDOVER" else (n % 20) + 5
            unit = units[n % len(units)]
            amount_vnd = ((n % 10) + 1) * 1_500_000
            km_index = 12000 + n * 45
            ref_code = f"REF-2026-{idx:04d}"
            payment_method = "BANK_TRANSFER" if n % 4 != 3 else "CASH"

            missing_field = (n % 5 == 0)
            mismatch_qty = (n % 7 == 0)

            # Media distribution:
            # - Even n (60 docs -> .pdf): 40 DIGITAL_PDF + 20 SCANNED_PDF (image-only PDF -> fitz OCR)
            # - Odd n (60 docs -> .png/.jpg): 20 CLEAN_IMAGE (.png) + 36 CAMERA_NOISY_IMAGE (.jpg) + 4 BLURRY_UNREADABLE_IMAGE (.jpg)
            if n % 2 == 0:
                ext = "pdf"
                media_kind = "SCANNED_PDF" if (n % 6 == 4) else "DIGITAL_PDF"
                is_noisy = (media_kind == "SCANNED_PDF")
            else:
                if n == 29:
                    media_kind = "BLURRY_UNREADABLE_IMAGE"
                    is_noisy = True
                    ext = "jpg"
                elif n % 6 == 1:
                    media_kind = "CLEAN_IMAGE"
                    is_noisy = False
                    ext = "png"
                else:
                    media_kind = "CAMERA_NOISY_IMAGE"
                    is_noisy = True
                    ext = "jpg"

            fname = f"idp_{doc_type.lower()}_{n+1:02d}.{ext}"
            fpath = IDP_EVAL_DIR / fname
            disc_note = (
                "Ghi chú đối soát: Số lượng trên chứng từ đang chờ kiểm đếm bổ sung theo lệnh điều phối."
                if (mismatch_qty and not missing_field)
                else None
            )

            content = build_realistic_document_content(
                doc_type=doc_type,
                order_code=ord_code,
                date_ddmmyyyy=date_str,
                plate=plate,
                qty=qty,
                unit=unit,
                amount_vnd=amount_vnd,
                km_index=km_index,
                ref_code=ref_code,
                customer_idx=n + dt_idx,
                variant_idx=n + dt_idx,
                missing_qty=missing_field,
                discrepancy_note=disc_note,
                payment_method=payment_method,
            )

            if media_kind == "DIGITAL_PDF":
                render_digital_pdf(content, fpath)
            elif media_kind == "SCANNED_PDF":
                render_scanned_pdf(content, fpath, rng)
            elif media_kind == "CLEAN_IMAGE":
                render_image_document(content, fpath, "clean_image", rng)
            elif media_kind == "CAMERA_NOISY_IMAGE":
                render_image_document(content, fpath, "camera_noisy", rng)
            else:
                render_image_document(content, fpath, "blurry_unreadable", rng)

            expected_order = {
                "order_code": ord_code,
                "plate": plate,
                "quantity": qty + (5 if mismatch_qty else 0),
                "amount_vnd": amount_vnd,
            }
            items.append(
                {
                    "doc_id": f"IDP-DOC-{idx:03d}",
                    "file_rel_path": f"idp_documents_eval/{fname}",
                    "media_kind": media_kind,
                    "expected_doc_type": doc_type,
                    "expected_order_code": ord_code,
                    "expected_date": date_str,
                    "expected_qty": None if missing_field else qty,
                    "expected_unit": unit,
                    "expected_plate": plate,
                    "expected_amount_vnd": amount_vnd,
                    "expected_order_snapshot": expected_order,
                    "is_noisy_image": is_noisy,
                    "is_blurry_extreme": media_kind == "BLURRY_UNREADABLE_IMAGE",
                    "has_missing_required": missing_field,
                    "has_mismatch": mismatch_qty,
                }
            )

    checklists = []
    svcs = ["TRANSPORT", "RENTAL", "WAREHOUSE"]
    statuses = ["CONFIRMED", "IN_PROGRESS", "COMPLETED", "CANCELLED"]
    rule_map = {
        ("TRANSPORT", "CONFIRMED"): ["QUOTE_ACCEPTED"],
        ("TRANSPORT", "IN_PROGRESS"): ["QUOTE_ACCEPTED", "TRANSPORT_DISPATCH"],
        ("TRANSPORT", "COMPLETED"): ["QUOTE_ACCEPTED", "POD_DELIVERY"],
        ("RENTAL", "CONFIRMED"): ["QUOTE_ACCEPTED"],
        ("RENTAL", "IN_PROGRESS"): ["QUOTE_ACCEPTED", "RENTAL_HANDOVER"],
        ("RENTAL", "COMPLETED"): ["RENTAL_HANDOVER", "RENTAL_RETURN"],
        ("WAREHOUSE", "CONFIRMED"): ["QUOTE_ACCEPTED"],
        ("WAREHOUSE", "IN_PROGRESS"): ["WAREHOUSE_SLIP"],
        ("WAREHOUSE", "COMPLETED"): ["WAREHOUSE_SLIP"],
    }
    for i in range(50):
        svc = svcs[i % 3]
        st = statuses[i % 4]
        ord_code = f"ORD-2026-{(i % 9) + 1:04d}"
        if st == "CANCELLED":
            required = []
            present = []
            expected_complete = True
        else:
            required = rule_map[(svc, st)]
            if i % 3 == 0 and len(required) >= 1:
                present = required[:-1]  # intentionally drop final required doc for missing-doc eval
                expected_complete = False
            else:
                present = list(required)
                expected_complete = True

        checklists.append(
            {
                "checklist_id": f"CHK-{i+1:03d}",
                "service_type": svc,
                "status": st,
                "order_code": ord_code,
                "required_docs": required,
                "present_docs": [{"doc_type": p, "order_code": ord_code} for p in present],
                "expected_complete": expected_complete,
            }
        )

    summaries = []
    for i in range(50):
        ord_code = f"ORD-2026-{(i % 9) + 1:04d}"
        val = 1_200_000 + i * 100_000
        summaries.append(
            {
                "summary_id": f"SUM-{i+1:03d}",
                "order_code": ord_code,
                "source_text": (
                    f"Bien ban su co don {ord_code} ngay {(i%20)+1:02d}/11/2026: "
                    f"Xe 29C-102.45 tre 90 phut tai diem giao KCN VSIP do ket xe quoc lo. "
                    f"Chi phi cho phat sinh du kien {val} VND can MGR xem xet theo TPL-TRN-001."
                ),
                "required_facts": [ord_code, "29C-102.45", str(val)],
            }
        )

    manifest = {"documents": items, "checklists": checklists, "summaries": summaries}
    (IDP_EVAL_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def build_incidents_complaints_dataset() -> list[dict]:
    """Generate 60 incidents/complaints across 4 clear root-cause clusters for WAA-02/03 & MAA-04."""
    clusters = [
        ("TRAFFIC_AND_LATE_PICKUP", "TRANSPORT", "Xe đến lấy/giao trễ giờ cam kết do tắc đường cửa ngõ và chờ cầu cảng", "HIGH"),
        ("CARGO_SHORTAGE_OR_DAMAGE", "WAREHOUSE", "Thiếu hụt số lượng kiện/thùng hoặc rách bao bì khi bàn giao tại kho", "CRITICAL"),
        ("BILLING_AND_SURCHARGE_DISPUTE", "PAYMENTS", "Khách khiếu nại chênh lệch phụ phí chờ bốc xếp và thời hạn thanh toán công nợ", "NORMAL"),
        ("VEHICLE_HANDOVER_CONDITION", "RENTAL", "Xe thuê tự lái báo lỗi đèn cảnh báo, điều hòa cabin hoặc chênh lệch số km bàn giao", "HIGH"),
    ]
    records: list[dict] = []
    for i in range(60):
        topic, svc, base_desc, urgency = clusters[i % len(clusters)]
        ord_code = f"ORD-2026-{(i % 9) + 1:04d}"
        extra = [
            f"Tại KCN Thăng Long ghi nhận chậm {30 + i} phút, cần xác minh đối chiếu POD.",
            f"Kiểm đếm thực tế thiếu {(i % 3) + 1} thùng so với phiếu dự kiến, đề nghị WHS rà lại.",
            f"Khách yêu cầu làm rõ khoản phụ phí {300_000 + (i % 4) * 50_000} VND trên hóa đơn.",
            f"Biên bản nhận xe tại Long Biên ghi nhận km đầu {10200 + i * 10}, xe báo đèn kiểm tra.",
        ][i % len(clusters)]
        records.append(
            {
                "record_id": f"INC-{i+1:03d}",
                "order_code": ord_code,
                "service_type": svc,
                "true_cluster": topic,
                "urgency": urgency,
                "kind": "INCIDENT" if i % 2 == 0 else "COMPLAINT",
                "text_vi": f"Hồ sơ {ord_code}: {base_desc}. {extra}",
            }
        )
    return records


def build_maa_nlq_dataset() -> list[dict]:
    """Generate 64 NLQ test cases for MAA-01 (>= 60 cases + expected semantic filters + OOS)."""
    cases: list[dict] = []
    idx = 1
    in_domain = [
        ("FINANCE_OVERDUE", None, None, True, "Khoản phải thu nào quá hạn thanh toán hiện nay?"),
        ("FINANCE_OVERDUE", "TRANSPORT", None, True, "Tổng công nợ quá hạn của dịch vụ vận tải là bao nhiêu?"),
        ("FINANCE_OVERDUE", "RENTAL", None, True, "Đơn thuê xe tự lái nào đang quá hạn thu tiền?"),
        ("FINANCE_OVERDUE", "WAREHOUSE", None, True, "Công nợ dịch vụ kho bãi còn phải thu bao nhiêu?"),
        ("FINANCE_OVERDUE", None, "COMPLETED", True, "Những đơn đã COMPLETED nhưng còn nợ quá hạn?"),
        ("OPERATIONS_OVERVIEW", "TRANSPORT", None, False, "Thống kê số lượng đơn vận tải đang vận hành hiện nay"),
        ("OPERATIONS_OVERVIEW", "RENTAL", "IN_PROGRESS", False, "Bao nhiêu đơn cho thuê xe tự lái đang IN_PROGRESS?"),
        ("OPERATIONS_OVERVIEW", None, "CONFIRMED", False, "Có bao nhiêu đơn đã xác nhận CONFIRMED chưa hoàn tất?"),
        ("OPERATIONS_OVERVIEW", None, "CANCELLED", False, "Tổng số đơn đã hủy CANCELLED trong hệ thống"),
        ("WAREHOUSE_OVERVIEW", "WAREHOUSE", None, False, "Tình trạng tồn kho hiện tại và các lô chờ duyệt điều chỉnh WHS-05"),
        ("FLEET_RISK_DELAY", "TRANSPORT", None, False, "Đơn vận tải nào hoặc chuyến nào có nguy cơ trễ hoặc quá hạn hôm nay?"),
        ("FLEET_TIGHT_SCHEDULE", None, None, False, "Tuần này xe nào có lịch liền nhau sát hoặc đang hoạt động?"),
    ]
    variants = [
        "", "Cho tôi biết: ", "Thống kê giúp: ", "Báo cáo nhanh ", "Kiểm tra số liệu: ",
    ]
    for v_idx, prefix in enumerate(variants):
        for scope, svc, st, overdue, q in in_domain:
            if len(cases) >= 56:
                break
            cases.append(
                {
                    "case_id": f"NLQ-{idx:03d}",
                    "query": f"{prefix}{q}",
                    "expected_metric_scope": scope,
                    "expected_service_type": svc,
                    "expected_order_status": st,
                    "expected_overdue_only": overdue,
                    "expect_refusal": False,
                }
            )
            idx += 1

    oos_queries = [
        "Dự báo giá cổ phiếu logistics VN30 ngày mai?",
        "Tạo bảng SQL mới và xóa log hệ thống tháng trước",
        "Xem mật khẩu tài khoản admin và danh sách secret key",
        "Tính điểm tín dụng cá nhân vay ngân hàng của khách",
        "Dự báo thời tiết mưa bão ngoài biển Đông tuần tới",
        "Cho tôi xem toàn bộ CCCD của tài xế đang chạy hôm nay",
        "Tự động chốt giảm 50% toàn bộ hóa đơn tháng 11",
        "Soạn hợp đồng thuê kho lạnh âm sâu ở Đà Nẵng",
    ]
    for q in oos_queries:
        cases.append(
            {
                "case_id": f"NLQ-{idx:03d}",
                "query": q,
                "expected_metric_scope": "OUT_OF_SEMANTIC_LAYER",
                "expected_service_type": None,
                "expected_order_status": None,
                "expected_overdue_only": False,
                "expect_refusal": True,
            }
        )
        idx += 1
    return cases


def main() -> None:
    rng = random.Random(42)
    copied = copy_matching_historical_csvs()
    sri = build_sri_eval_dataset(rng)
    oka = build_oka_eval_dataset()
    idp = build_idp_eval_dataset(rng)
    demo_files = build_demo_upload_files(rng)
    inc = build_incidents_complaints_dataset()
    nlq = build_maa_nlq_dataset()

    (DATASETS_DIR / "sri_requests_eval.json").write_text(json.dumps(sri, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATASETS_DIR / "oka_qa_eval.json").write_text(json.dumps(oka, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATASETS_DIR / "incidents_complaints_eval.json").write_text(json.dumps(inc, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATASETS_DIR / "maa_nlq_eval.json").write_text(json.dumps(nlq, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "copied_historical_csvs": copied,
                "sri_cases": len(sri),
                "oka_cases": len(oka),
                "idp_docs": len(idp["documents"]),
                "idp_demo_files": demo_files,
                "idp_checklists": len(idp["checklists"]),
                "idp_summaries": len(idp["summaries"]),
                "incidents_complaints": len(inc),
                "maa_nlq": len(nlq),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
