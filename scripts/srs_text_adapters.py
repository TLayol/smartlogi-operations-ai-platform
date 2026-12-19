# -*- coding: utf-8 -*-
"""
Full-Length Crawled Corpus Adapter & SRS Compliance Auditor.

Transforms raw crawled Vietnamese reference texts (data/raw_crawled_references/*.json)
WITHOUT shortening them into authentic, legally coherent, 100% SRS-compliant documents
for Công ty TNHH Vận Tải & Kho Bãi SmartLogi.

Strict SRS Compliance Rules Enforced:
- Single company, 1 domestic truck fleet (1T/2T/5T), 1 short-term dry transshipment
  warehouse (Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội), VND currency, Asia/Ho_Chi_Minh.
- Zero third-party brand residue (Lalamove, Ahamove, GHN, SEC Warehouse, Saigon Express,
  Momo, Smartlog, third-party hotlines/emails/URLs, non-Hanoi branches).
- Zero SRS contradictions: NO COD, NO multi-stop trips (1 pickup - 1 delivery), NO mobile
  app / customer accounts / driver accounts, NO real-time GPS tracking, NO e-wallet/tips,
  NO automatic late-return penalties (MGR approval via SAL-08), NO security deposits in
  system (BR-14), NO default CCCD copy storage (RNT-03), NO cold/cool/mini/rack warehouses,
  NO passenger ride-hailing or motorbikes.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw_crawled_references"


def load_raw_blocks(source_id: str) -> list[dict[str, str]]:
    path = RAW_DIR / f"{source_id}.json"
    if not path.exists():
        raise FileNotFoundError(f"Missing raw crawled file: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("structured_blocks", [])


def sanitize_brands_and_terms(text: str) -> str:
    """Ordered, context-aware Vietnamese entity & terminology replacement."""
    replacements: list[tuple[str, str]] = [
        # Fix source-site typos first
        (r"\bdjfdfdfdfsdd\b", ""),
        (r"\bảo vệ\b", "bảo vệ"),
        (r"\bchứng tôi\b", "chúng tôi"),
        (r"\bmộthình\b", "một hình"),
        (r"\bcóbất\b", "có bất"),
        (r"\bxế hạng\b", "xếp hạng"),
        (r"\bsự giấy phép\b", "giấy phép"),
        (r"\bBửu gửi\b", "Kiện hàng"),
        (r"\bBưu gửi\b", "Kiện hàng vận chuyển"),
        (r"\bBưu gửi\b", "Kiện hàng vận chuyển"),
        (r"\bGNH\b", "SmartLogi"),
        # Emails, URLs, hotlines
        (r"dpo\.vn@lalamove\.com", "cskh@smartlogi.vn"),
        (r"https?://(?:www\.)?lalamove\.com[^\s\)]*", "Website công khai SmartLogi"),
        (r"https?://bit\.ly/\S+", "kênh liên hệ chính thức của SmartLogi"),
        (r"1900\s*54\s*54\s*11", "1900-6868"),
        (r"0901\s*86\s*87\s*86", "1900-6868"),
        (r"0901\s*868\s*786", "1900-6868"),
        # Company & brand names
        (r"Công ty Cổ phần Dịch vụ Giao Hàng Nhanh", "Công ty TNHH Vận Tải & Kho Bãi SmartLogi"),
        (r"Công ty TNHH Vận tải Lalamove Vietnam", "Công ty TNHH Vận Tải & Kho Bãi SmartLogi"),
        (r"Công ty TNHH Lalamove Vietnam", "Công ty TNHH Vận Tải & Kho Bãi SmartLogi"),
        (r"Công Ty Cổ Phần Dịch Vụ Di Động Trực Tuyến", "đơn vị thanh toán ngân hàng"),
        (r"Lalamove Vietnam", "SmartLogi"),
        (r"LALAMOVE", "SMARTLOGI"),
        (r"Lalamove", "SmartLogi"),
        (r"lalamove", "SmartLogi"),
        (r"AHAMOVE", "SMARTLOGI"),
        (r"Ahamove", "SmartLogi"),
        (r"SEC[\s\-]?Warehouse", "SmartLogi"),
        (r"SEC[\s\-]?WAREHOUSE", "SMARTLOGI"),
        (r"Saigon Express", "SmartLogi"),
        (r"Giao Hàng Nhanh", "SmartLogi"),
        (r"\bGHN\b", "SmartLogi"),
        (r"\bSmartlog\b", "Hệ thống quản lý kho trung chuyển SmartLogi"),
        (r"\bMomo\b", "chuyển khoản ngân hàng"),
        (r"Ứng dụng Tài xế Aha", "Cổng điều phối nội bộ SmartLogi"),
        (r"ứng dụng Tài xế Aha", "Cổng điều phối nội bộ SmartLogi"),
        (r"Tài xế Aha", "Điều phối viên SmartLogi"),
        # Roles & channel terminology
        (r"Đối Tác Tài Xế", "Tài xế đội xe SmartLogi"),
        (r"Đối tác Tài xế", "Tài xế đội xe SmartLogi"),
        (r"Đối tác tài xế", "Tài xế đội xe SmartLogi"),
        (r"đối tác tài xế", "tài xế đội xe SmartLogi"),
        (r"Quý Đối tác", "Nhân sự vận hành đội xe"),
        (r"Đối tác xe 3/4 Bánh", "Đội xe vận tải SmartLogi"),
        (r"Bác tài", "Tài xế đội xe SmartLogi"),
        (r"bác tài", "tài xế đội xe SmartLogi"),
        (r"Người Lái Xe", "Tài xế đội xe SmartLogi"),
        (r"Dịch Vụ Nền Tảng", "Hệ thống và Dịch vụ SmartLogi"),
        (r"Dịch vụ Nền tảng", "Hệ thống và Dịch vụ SmartLogi"),
        (r"Nền Tảng Lalamove", "Hệ thống SmartLogi"),
        (r"Nền tảng Lalamove", "Hệ thống SmartLogi"),
        (r"Nền Tảng SmartLogi", "Hệ thống SmartLogi"),
        (r"Nền tảng SmartLogi", "Hệ thống SmartLogi"),
        (r"Nền Tảng", "Hệ thống SmartLogi"),
        (r"Nền tảng", "Hệ thống SmartLogi"),
        (r"nền tảng", "hệ thống vận hành"),
        (r"Ứng Dụng và trang thông tin điện tử", "Website công khai và Cổng vận hành nội bộ"),
        (r"trang thông tin điện tử và Ứng Dụng", "Website công khai và Cổng vận hành nội bộ"),
        (r"trang thông tin điện tử hoặc Ứng Dụng", "Website công khai hoặc kênh tiếp nhận chính thức"),
        (r"trang thông tin điện tử, Hệ thống và Dịch vụ SmartLogi hoặc Ứng Dụng", "Website công khai và dịch vụ của SmartLogi"),
        (r"trang thông tin điện tử, Hệ thống và Dịch vụ SmartLogi và Ứng Dụng", "Website công khai và dịch vụ của SmartLogi"),
        (r"Ứng Dụng di động", "Website công khai"),
        (r"ứng dụng di động", "website công khai"),
        (r"Ứng Dụng web", "Website công khai"),
        (r"ứng dụng web", "website công khai"),
        (r"Ứng Dụng", "Hệ thống Website và Cổng vận hành"),
        (r"Ứng dụng", "Hệ thống Website và Cổng vận hành"),
        (r"ứng dụng", "hệ thống website"),
        (r"Phần Mềm", "Hệ thống Website và Cổng vận hành"),
        (r"bản tin và cập nhật nhật ký của chúng tôi", "bản tin cập nhật dịch vụ của chúng tôi"),
        (r"Hệ thống SmartLogi\s+SmartLogi", "Hệ thống SmartLogi"),
        (r"SmartLogi\s+SmartLogi", "SmartLogi"),
        (r"bưu cục của SmartLogi", "Kho trung chuyển Long Biên của SmartLogi"),
        (r"KCX Tân Thuận & KCN Tân Bình", "Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội"),
        (r"trên app của Khách", "theo thông tin thanh toán trên đơn dịch vụ"),
        (r"trên app", "trên Cổng vận hành nội bộ"),
        (r"qua app", "qua Cổng vận hành nội bộ"),
        (r"TẠI ĐÂY", "qua Hotline 1900-6868 hoặc email cskh@smartlogi.vn"),
        (r"tại đây", "qua Hotline 1900-6868 hoặc Website SmartLogi"),
    ]
    out = text
    for pat, repl in replacements:
        out = re.sub(pat, repl, out)
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\s+([,\.;:])", r"\1", out)
    return out.strip()


def _fmt_block(tag: str, text: str) -> str:
    if tag == "h1":
        return f"\n## {text}\n"
    if tag == "h2":
        return f"\n### {text}\n"
    if tag == "h3":
        return f"\n### {text}\n"
    if tag in ("h4", "h5"):
        return f"\n#### {text}\n"
    if tag == "li":
        return f"- {text}"
    if tag == "tr":
        return f"| {text} |"
    return text


# =============================================================================
# 1. FULL-LENGTH ADAPTED PRIVACY POLICY (POL-COM-001) FROM lalamove_privacy
# =============================================================================
def build_full_privacy_policy_md() -> str:
    blocks = load_raw_blocks("lalamove_privacy")
    out: list[str] = [
        "# POL-COM-001 — Chính Sách Quyền Riêng Tư & Bảo Vệ Dữ Liệu Khách Hàng",
        "",
        "> **Phạm vi & Hiệu lực:** Áp dụng thống nhất cho Website công khai (`PUB-01..PUB-05`) và Cổng vận hành nội bộ của **Công ty TNHH Vận Tải & Kho Bãi SmartLogi** (01 pháp nhân, 01 đội xe nội địa, 01 kho trung chuyển tại Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội; giao dịch VND, múi giờ `Asia/Ho_Chi_Minh`). Văn bản được xây dựng đầy đủ theo chuẩn pháp lý Việt Nam (Nghị định 13/2023/NĐ-CP) và tuân thủ tuyệt đối các quy tắc kiểm soát dữ liệu `PUB-02`, `PUB-04`, `BR-18`, `NFR-03`, `RNT-03`.",
        "",
        "## Tóm Tắt Nguyên Tắc Bắt Buộc Của Hệ Thống SmartLogi",
        "- **Không yêu cầu tạo tài khoản khách hàng (`PUB-02`):** Khách hàng gửi yêu cầu trực tiếp trên Website công khai và bắt buộc tích chọn xác nhận đồng thuận chính sách dữ liệu trước khi gửi.",
        "- **Xác thực tra cứu 128-bit & bảo mật đường dẫn (`PUB-04`, `NFR-03`):** Tra cứu tiến độ hồ sơ yêu cầu đồng thời **Mã hồ sơ** và **Token ngẫu nhiên tối thiểu 128-bit** (gửi qua thân yêu cầu bảo mật, lưu dạng băm trên máy chủ, tuyệt đối không gắn trên URL và không ghi vào nhật ký hệ thống).",
        "- **Ẩn hoàn toàn dữ liệu nội bộ trên kênh công khai (`BR-18`):** Trang tra cứu công khai chỉ hiển thị trạng thái công khai, loại dịch vụ, các mốc thời gian vận hành thực tế đã xác nhận và hotline `1900-6868`; tuyệt đối không tiết lộ ghi chú nội bộ, nhật ký trao đổi kinh doanh, giá vốn, số dư công nợ, thông tin khách hàng khác, thông tin riêng tư tài xế hoặc biên bản bàn giao nội bộ.",
        "- **Tối thiểu hóa giấy tờ định danh thuê xe (`RNT-03`):** Hệ thống không mặc nhiên yêu cầu hay lưu trữ bản sao CCCD/CMND của khách thuê xe tự lái nếu hợp đồng thương mại không có thỏa thuận riêng và chưa áp dụng cơ chế phân quyền/thời hạn lưu trữ được phê duyệt.",
        "",
        "---",
    ]

    # Surgical block overrides for conflicting clauses (keeps ALL 15 chapters at full legal depth!)
    overrides: dict[int, str | None] = {
        0: None,  # already have top H1
        1: "*Cập nhật gần nhất: Phiên bản 1.0 — Áp dụng chính thức tại Công ty TNHH Vận Tải & Kho Bãi SmartLogi.*",
        3: (
            "1.1 Chính Sách Quyền Riêng Tư này giải thích cách mà **Công ty TNHH Vận Tải & Kho Bãi SmartLogi** "
            "(dưới đây gọi chung là \"SmartLogi\", \"chúng tôi\", \"của chúng tôi\") thu thập, lưu giữ, xử lý, "
            "bảo vệ và sử dụng dữ liệu cá nhân của bạn cùng các quyền, nghĩa vụ tương ứng của bạn theo quy định của pháp luật Việt Nam "
            "(bao gồm Nghị định số 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân). SmartLogi là pháp nhân trực tiếp tổ chức vận hành "
            "đội xe nội địa và kho trung chuyển ngắn hạn để cung cấp dịch vụ cho bạn."
        ),
        4: (
            "1.2 Chính Sách Quyền Riêng Tư này áp dụng đối với toàn bộ dữ liệu cá nhân mà chúng tôi thu thập khi bạn truy cập Website công khai "
            "của SmartLogi, gửi biểu mẫu yêu cầu tư vấn dịch vụ (`PUB-02`), tra cứu tiến độ hồ sơ bằng Mã hồ sơ và Token tra cứu (`PUB-04`), "
            "hoặc liên hệ giao dịch qua Hotline `1900-6868`, email `cskh@smartlogi.vn` và làm việc trực tiếp với nhân sự Kinh doanh, Điều phối, Kho bãi hoặc Tài chính của công ty."
        ),
        5: (
            "1.3 SmartLogi vận hành Website công khai và Cổng vận hành nội bộ để trực tiếp cung cấp ba nhóm dịch vụ cốt lõi tại Việt Nam: "
            "(i) **Vận tải hàng hóa nội địa nguyên chuyến** (01 điểm lấy — 01 điểm giao, có tài xế thuộc biên chế đội xe của công ty), "
            "(ii) **Cho thuê xe vận tải tự lái** (không kèm tài xế), và (iii) **Kho bãi trung chuyển ngắn hạn** (hàng khô theo Kiện/Thùng/Pallet tại Kho Long Biên, Hà Nội). "
            "Hệ thống của chúng tôi được thiết kế dành cho cá nhân có đầy đủ năng lực hành vi dân sự (từ đủ 18 tuổi trở lên) và tổ chức/doanh nghiệp hợp pháp. "
            "Chúng tôi không cố ý thu thập bất kỳ dữ liệu cá nhân nào từ trẻ vị thành niên (người chưa đủ 18 tuổi) trừ trường hợp dữ liệu được cung cấp "
            "với sự đồng ý trước từ người giám hộ hợp pháp. Nếu phát hiện việc thu thập dữ liệu cá nhân từ trẻ vị thành niên không có sự đồng ý hợp lệ, "
            "chúng tôi sẽ lập tức ngừng xử lý và xóa dữ liệu cá nhân đó theo quy định pháp luật."
        ),
        7: (
            "(A) **Khách Truy Cập:** cá nhân truy cập xem thông tin dịch vụ, quy trình và câu hỏi thường gặp trên Website công khai của SmartLogi mà chưa gửi yêu cầu dịch vụ;\n"
            "(B) **Khách Hàng / Người Yêu Cầu Dịch Vụ:** cá nhân hoặc đại diện tổ chức gửi yêu cầu dịch vụ trên Website công khai (không cần tạo tài khoản), "
            "liên hệ qua hotline/email/trực tiếp để nhận tư vấn, báo giá, xác nhận đơn dịch vụ và tra cứu tiến độ thực hiện;\n"
            "(C) **Đại Diện Doanh Nghiệp:** chủ sở hữu, người đại diện theo pháp luật, đầu mối mua hàng/giao nhận hoặc người được ủy quyền của khách hàng tổ chức;\n"
            "(D) **Nhân Sự Nội Bộ & Tài Xế Đội Xe:** nhân viên thuộc các vai trò vận hành (`SAL`, `DSP`, `WHS`, `FIN`, `MGR`, `ADM`) và tài xế nội bộ thuộc biên chế quản lý của SmartLogi."
        ),
        10: (
            "2.1 Khi bạn truy cập Website công khai, gửi yêu cầu dịch vụ hoặc ký kết sử dụng dịch vụ vận tải, thuê xe tự lái hay lưu kho trung chuyển, "
            "chúng tôi cần bạn cung cấp các dữ liệu liên hệ và thông tin nghiệp vụ bắt buộc (ví dụ: tên cá nhân/tổ chức, người liên hệ, số điện thoại, địa chỉ lấy/giao hàng, mô tả hàng hóa hoặc lịch sử dụng xe). "
            "Nếu bạn không cung cấp đầy đủ các thông tin bắt buộc hoặc chưa tích chọn xác nhận đồng thuận chính sách dữ liệu (`PUB-02`), "
            "chúng tôi sẽ không thể tiếp nhận yêu cầu, phát hành báo giá hoặc tổ chức thực hiện dịch vụ cho bạn."
        ),
        12: (
            "(A) **Do bạn cung cấp trực tiếp cho chúng tôi:** thông qua biểu mẫu gửi yêu cầu trên Website công khai (`PUB-02`, lưu nguyên trạng dữ liệu gốc), "
            "khi trao đổi làm rõ nhu cầu với nhân viên Kinh doanh qua điện thoại/email/trực tiếp (`SAL-03`), khi cung cấp bằng chứng chấp thuận báo giá (`SAL-06`), "
            "khi ký biên bản giao nhận hàng hóa POD (`TRN-04`), biên bản bàn giao/nhận lại xe (`RNT-03`, `RNT-04`), phiếu nhập/xuất kho (`WHS-02`, `WHS-03`) "
            "hoặc chứng từ thanh toán chuyển khoản/tiền mặt (`PAY-02`). Mọi tệp chứng từ tải lên hệ thống được kiểm tra định dạng thực tế (`PDF`/`JPG`/`PNG`, tối đa `5 MB/tệp` theo `NFR-07`);\n"
            "(B) **Được phát sinh kỹ thuật khi bạn truy cập Website công khai:** địa chỉ IP nguồn, thời điểm truy cập, mã định danh yêu cầu (`X-Correlation-ID`), "
            "thông tin trình duyệt cơ bản và nhật ký giới hạn tần suất (`rate limiting`: tối đa 5 yêu cầu gửi mới/IP trong 10 phút theo `NFR-12` và tối đa 10 lần tra cứu sai/IP trong 15 phút theo `PUB-04`) "
            "nhằm bảo vệ hệ thống khỏi hành vi gửi spam và dò mã trái phép. Hệ thống **không** cài đặt ứng dụng di động, **không** thu thập mã IMEI/IMSI/IDFA và **không** thu thập cảm biến gia tốc/con quay hồi chuyển hay tọa độ GPS liên tục của khách hàng;\n"
            "(C) **Nhận từ bên có liên quan trong giao dịch hợp pháp:** ví dụ thông tin người gửi hàng, người nhận hàng tại điểm giao hoặc người đại diện nhận/trả xe do chính Khách hàng chỉ định trong hồ sơ đơn dịch vụ."
        ),
        13: None,  # skip mobile SDKs
        14: None,  # skip Driver Referral Campaign
        15: (
            "2.3 Trong trường hợp bạn cung cấp cho chúng tôi dữ liệu cá nhân của cá nhân khác (chẳng hạn họ tên và số điện thoại của người bàn giao hàng, "
            "người nhận hàng tại điểm giao hoặc người đại diện trực tiếp đến nhận/trả xe thuê), bạn cam đoan và bảo đảm rằng bạn đã thông báo và có đầy đủ sự đồng ý "
            "hoặc cơ sở pháp lý hợp lệ để cung cấp dữ liệu đó cho SmartLogi nhằm phục vụ việc giao nhận và đối chiếu chứng từ theo Chính sách này."
        ),
        19: (
            "(1) Địa chỉ IP nguồn, mã truy vết kỹ thuật (`X-Correlation-ID`) và nhật ký chống spam/chống dò mã bảo mật; và "
            "(2) Thao tác xem nội dung công khai trên Website của SmartLogi."
        ),
        21: (
            "(1) Họ tên cá nhân hoặc tên tổ chức, họ tên người liên hệ; (2) Số điện thoại liên hệ (8–15 chữ số) và địa chỉ thư điện tử (tùy chọn); "
            "(3) Địa chỉ trụ sở, địa chỉ điểm lấy hàng và địa chỉ điểm giao hàng; (4) Nội dung yêu cầu dịch vụ (loại dịch vụ, mô tả hàng hóa, khối lượng kg, dòng hàng Kiện/Thùng/Pallet, khung giờ dự kiến); "
            "(5) Lịch sử trao đổi tư vấn, bằng chứng chấp thuận báo giá (`QUO-*`) và hồ sơ đơn dịch vụ (`ORD-*`); "
            "(6) Thông tin đối chiếu thanh toán tiền mặt hoặc mã tham chiếu chuyển khoản ngân hàng do bộ phận Tài chính (`FIN`) ghi nhận thủ công (hệ thống **không** thu thập mật khẩu ngân hàng, số thẻ tín dụng hay liên kết ví điện tử tự động); "
            "(7) Thông tin biên bản giao nhận thực tế (người bàn giao, người nhận hàng, hình ảnh/PDF chứng từ POD, biên bản bàn giao và nhận lại xe kèm số km, vạch nhiên liệu); "
            "(8) **Cam kết tối thiểu hóa giấy tờ định danh (`RNT-03`):** Hệ thống không mặc nhiên lưu trữ bản sao CCCD/CMND của khách thuê xe tự lái trừ khi hợp đồng thương mại có quy định cụ thể và được áp dụng cơ chế kiểm soát phân quyền/thời hạn lưu trữ đã phê duyệt."
        ),
        22: "(C) Từ Đại Diện Doanh Nghiệp:",
        23: (
            "(1) Họ tên người đại diện/đầu mối liên hệ; (2) Tên doanh nghiệp, địa chỉ kinh doanh và chức danh công việc; "
            "(3) Số điện thoại, địa chỉ thư điện tử công vụ; (4) Lịch sử báo giá, xác nhận đơn dịch vụ, đề nghị phụ phí/hủy đơn và chứng từ đối chiếu công nợ; "
            "(5) Thông tin đầu mối giao nhận tại kho trung chuyển hoặc bãi xe."
        ),
        24: "(D) Từ Nhân Sự Nội Bộ và Tài Xế Đội Xe SmartLogi:",
        25: (
            "(1) Họ tên, mã nhân sự/mã tài xế, số điện thoại nội bộ, địa chỉ email công vụ và vai trò được phân quyền (`SAL`, `DSP`, `WHS`, `FIN`, `MGR`, `ADM`); "
            "(2) Thông tin xác thực tài khoản nội bộ (mật khẩu lưu dạng băm `scrypt` kèm salt ngẫu nhiên) và nhật ký thao tác kiểm toán (`Audit Log` theo `NFR-02`); "
            "(3) Đối với tài xế đội xe nội bộ: thông tin phân công lịch chuyến vận tải, trạng thái hoạt động (`ACTIVE`/`INACTIVE`) và hồ sơ giấy phép lái xe hợp lệ quản lý theo quy định nhân sự nội bộ."
        ),
        26: None,  # skip accelerometer/gyroscope
        27: None,  # skip driver app telemetry
        28: None,  # skip OEM/battery/online hours
        29: None,  # skip in-app voice recording
        31: None,  # skip passenger dashcam
        32: None,  # skip driver post-trip GPS
        36: (
            "(1) Lưu trữ và quản lý hồ sơ khách hàng (`CUS-*`), yêu cầu dịch vụ (`REQ-*`), báo giá (`QUO-*`) và đơn dịch vụ (`ORD-*`); "
            "(2) Ghi nhận nhật ký trao đổi kinh doanh bất biến (`SAL-03`), bằng chứng chấp thuận báo giá (`SAL-06`), đề nghị phụ phí/hủy đơn (`SAL-08`, `SAL-09`); "
            "(3) Ghi nhận các mốc vận hành thực tế (chuyến vận tải `TRN-*`, hồ sơ thuê xe `RNT-*`, lô và phiếu nhập/xuất/điều chỉnh kho `LOT-*`/`WHD-*`/`WHA-*`); "
            "(4) Ghi nhận và đối chiếu các khoản thu thanh toán/đảo khoản thu nhập sai (`PAY-*`/`REV-*`) bằng tiền mặt hoặc chuyển khoản ngân hàng; "
            "(5) Lưu nhật ký kiểm toán hệ thống (`Audit Log`) và nhật ký bảo mật chống truy cập/dò mã trái phép."
        ),
        37: None,  # skip e-wallet token linking
        38: "(B) Đối với Nhân Sự Nội Bộ và Tài Xế Đội Xe:",
        39: (
            "(1) Quản lý danh mục người dùng, phân quyền vai trò theo nguyên tắc tối thiểu (`POL-COM-002`) và lịch sử thay đổi quyền hạn; "
            "(2) Quản lý lịch phân công xe và tài xế trên nguồn lịch dùng chung giữa Vận tải và Thuê xe nhằm ngăn ngừa trùng lịch (`BR-07`, `BR-09`); "
            "(3) Lưu nhật ký thao tác nghiệp vụ quan trọng (`Audit Log`) phục vụ kiểm tra nội bộ, xử lý sự cố và đối chiếu quản trị."
        ),
        40: None,
        41: None,
        45: (
            "(a) tiếp nhận yêu cầu trực tuyến trên Website công khai và cấp Mã hồ sơ kèm Token tra cứu 128-bit; "
            "(b) liên hệ tư vấn, làm rõ nhu cầu, lập và gửi báo giá chính thức bằng VND; "
            "(c) tổ chức điều phối xe/tài xế vận tải, bàn giao/nhận lại xe tự lái, hoặc nhập/xuất/quản lý tồn kho trung chuyển theo đơn đã xác nhận; "
            "(d) đối chiếu chứng từ thu tiền mặt/chuyển khoản và theo dõi tình trạng công nợ theo đơn."
        ),
        46: (
            "(2) Giám sát an toàn kỹ thuật Website công khai và Cổng vận hành nội bộ (bao gồm lọc sạch mã độc/XSS đầu vào theo `NFR-12`, giới hạn tần suất gửi form và chống dò mã tra cứu công khai); "
            "(3) Bảo vệ tính toàn vẹn của dữ liệu giao dịch, phòng chống gian lận, truy cập trái phép hoặc giả mạo chứng từ đính kèm; "
            "(4) Nâng cao chất lượng phục vụ khách hàng, giải đáp thắc mắc, tiếp nhận phản hồi và xử lý khiếu nại sự cố vận hành (nếu phát sinh); "
            "(5) Lập báo cáo tổng hợp vận hành nội bộ cho cấp Quản lý (`MGR`) trên cơ sở dữ liệu chuẩn xác (không đếm trùng, không rò rỉ dữ liệu khách hàng ra bên ngoài); "
            "(6) Thực hiện sao lưu dữ liệu định kỳ hằng ngày (`RPO <= 24 giờ`, `RTO <= 8 giờ` theo `NFR-09`) nhằm bảo đảm tính liên tục của hồ sơ giao dịch; "
            "(7) Tuân thủ nghĩa vụ pháp lý, lưu trữ chứng từ kế toán/thương mại và cung cấp thông tin khi có yêu cầu hợp pháp bằng văn bản từ cơ quan nhà nước có thẩm quyền."
        ),
        47: None,  # skip in-app voice recording/transcription
        48: (
            "(8) Gửi thông báo cập nhật tình trạng xử lý yêu cầu, báo giá hoặc các mốc vận hành quan trọng qua số điện thoại/email mà khách hàng đã cung cấp; và "
            "(9) Gửi thông tin chăm sóc khách hàng hoặc cập nhật chính sách dịch vụ khi có sự đồng ý trước của khách hàng theo quy định tại Mục 14 của Chính sách này."
        ),
        49: None,
        50: None,
        51: None,
        52: None,
        53: None,
        54: None,
        55: None,
        56: None,
        64: (
            "5.1 Việc tổ chức thực hiện dịch vụ yêu cầu chia sẻ có kiểm soát dữ liệu cần thiết giữa các bộ phận nội bộ của SmartLogi "
            "theo đúng ma trận phân quyền `POL-COM-002` (nguyên tắc \"chỉ biết những gì cần cho công việc\"):"
        ),
        65: (
            "(A) Bộ phận Kinh doanh (`SAL`) tiếp nhận thông tin yêu cầu, lập hồ sơ khách hàng và báo giá; "
            "(B) Bộ phận Điều phối (`DSP`) chỉ được tiếp cận thông tin giao nhận, điểm lấy/giao, khối lượng hàng và người liên hệ cần thiết để phân công xe/tài xế hoặc thực hiện bàn giao/nhận lại xe thuê; "
            "Tài xế đội xe nội bộ chỉ được cung cấp thông tin địa chỉ và người liên hệ phục vụ đúng chuyến vận tải được phân công và bị nghiêm cấm liên hệ khách hàng vì mục đích cá nhân sau khi hoàn tất chuyến; "
            "(C) Bộ phận Kho (`WHS`) chỉ xem thông tin lô hàng, dòng hàng và thông tin vận tải liên kết cần cho hoạt động nhập/xuất kho, không truy cập toàn bộ hồ sơ thương mại hay tình trạng công nợ của khách hàng; "
            "(D) Bộ phận Tài chính (`FIN`) chỉ truy cập thông tin giá chốt, phụ phí đã duyệt và chứng từ thanh toán để đối chiếu công nợ; "
            "(E) **Kiểm soát chặt chẽ trên kênh tra cứu công khai (`BR-18`):** Mọi dữ liệu nội bộ, ghi chú nhân viên, lịch sử trao đổi kinh doanh, giá vốn, số dư công nợ, danh tính tài xế nội bộ và tệp biên bản nội bộ đều bị loại bỏ hoàn toàn trước khi trả kết quả tra cứu công khai."
        ),
        70: (
            "(1) Nhà cung cấp hạ tầng máy chủ, sao lưu dữ liệu và phần mềm vận hành tại Việt Nam; "
            "(2) Ngân hàng thương mại nơi công ty mở tài khoản nhận chuyển khoản để đối chiếu giao dịch; "
            "(3) Đơn vị kiểm toán độc lập, tư vấn pháp lý và bảo hiểm phương tiện/hàng hóa (trong trường hợp phát sinh giải quyết sự cố bồi thường); "
            "(4) Nhà cung cấp dịch vụ viễn thông/thư điện tử phục vụ gửi báo giá PDF và trao đổi công việc chính thức."
        ),
        71: None,  # skip call-recording/AI-voice vendor
        72: (
            "(D) Các công ty bảo hiểm và ngân hàng liên kết hợp pháp của SmartLogi trong phạm vi đối chiếu thanh toán hoặc giải quyết bồi thường sự cố; "
            "(E) Bất kỳ cơ quan quản lý nhà nước, cơ quan thuế, thanh tra giao thông, quản lý thị trường hoặc cơ quan tố tụng có thẩm quyền nào tại Việt Nam khi có yêu cầu hợp pháp theo quy định pháp luật; "
            "(F) Bên thứ ba khác chỉ khi có sự đồng ý rõ ràng trước bằng văn bản hoặc xác nhận hợp lệ của bạn."
        ),
        74: "### 6. Lưu Trữ Dữ Liệu Tại Việt Nam & Phạm Vi Địa Lý",
        75: (
            "6.1 SmartLogi là doanh nghiệp vận hành tập trung hoàn toàn trong lãnh thổ nước Cộng hòa Xã hội Chủ nghĩa Việt Nam "
            "(01 đội xe nội địa, 01 kho trung chuyển tại Long Biên, Hà Nội; múi giờ chuẩn `Asia/Ho_Chi_Minh`). "
            "Toàn bộ dữ liệu cá nhân, hồ sơ giao dịch và tệp chứng từ điện tử (`PDF/JPG/PNG`) của khách hàng được lưu trữ trên hạ tầng máy chủ đặt tại Việt Nam "
            "và tuân thủ nghiêm ngặt Nghị định 13/2023/NĐ-CP cùng Luật An ninh mạng Việt Nam. "
            "Chúng tôi **không** chuyển dữ liệu cá nhân khách hàng ra nước ngoài. "
            "6.2 Trong trường hợp bạn cần tra cứu thêm thông tin về chính sách lưu trữ dữ liệu, vui lòng liên hệ trực tiếp với chúng tôi theo thông tin tại Mục 13."
        ),
        77: (
            "7.1 Khi tiếp nhận dữ liệu cá nhân của bạn, SmartLogi áp dụng đồng bộ các biện pháp tổ chức, vật lý và kỹ thuật phù hợp theo yêu cầu của pháp luật Việt Nam "
            "và tiêu chuẩn an toàn thông tin hệ thống (`NFR-01..NFR-12`) để bảo vệ dữ liệu chống lại việc truy cập, xử lý, sửa đổi, xóa, làm mất hoặc tiết lộ trái phép.\n"
            "7.2 Dữ liệu cá nhân chỉ được truy cập trên nguyên tắc phân quyền tối thiểu (`need-to-know`) và được kiểm tra bắt buộc tại tầng máy chủ (Backend API) cho mọi yêu cầu nội bộ, kể cả truy cập trực tiếp bằng mã định danh.\n"
            "7.3 Nếu có sử dụng đơn vị cung cấp hạ tầng/bảo trì kỹ thuật, chúng tôi ràng buộc chặt chẽ nghĩa vụ bảo mật bằng hợp đồng và giám sát tuân thủ.\n"
            "7.4 **Các biện pháp bảo mật kỹ thuật đang áp dụng:** mã hóa đường truyền HTTPS/TLS; băm mật khẩu tài khoản nội bộ bằng thuật toán `scrypt` kèm salt ngẫu nhiên; "
            "tự động hết hạn phiên làm việc nội bộ sau **30 phút** không hoạt động và tạm khóa 15 phút sau **5 lần đăng nhập sai liên tiếp** (`ADM-01`); "
            "lưu trữ **Token tra cứu công khai tối thiểu 128-bit dưới dạng giá trị băm** (không xuất hiện trên URL, không ghi vào log kỹ thuật); "
            "kiểm tra loại tệp thực tế (magic bytes) và đổi tên tệp lưu trữ ngẫu nhiên không cho thực thi đối với mọi tệp chứng từ `PDF/JPG/PNG <= 5 MB` (`NFR-07`); "
            "làm sạch mã HTML/script đầu vào chống tấn công XSS (`NFR-12`) và sao lưu dữ liệu tự động hằng ngày (`NFR-09`).\n"
            "7.5 **Trách nhiệm bảo mật Token tra cứu của Khách hàng:** Bạn có trách nhiệm giữ bí mật Mã hồ sơ và Token tra cứu do hệ thống cấp sau khi gửi yêu cầu. "
            "Không chia sẻ công khai Token tra cứu cho bên không liên quan. Nếu nghi ngờ bị lộ hoặc làm mất Token, vui lòng liên hệ ngay Hotline `1900-6868` "
            "để nhân viên Kinh doanh (`SAL`) xác minh thông tin người liên hệ, thu hồi ngay Token cũ và cấp lại Token mới (`PUB-04`).\n"
            "7.6 Mặc dù SmartLogi luôn áp dụng các biện pháp kỹ thuật cao nhất trong phạm vi khả thi, việc truyền tải thông tin qua mạng Internet không thể bảo đảm an toàn tuyệt đối 100%; "
            "chúng tôi cam kết phản ứng và thông báo kịp thời theo quy định pháp luật nếu phát sinh sự cố an toàn dữ liệu."
        ),
        79: (
            "8.1 Dữ liệu cá nhân được thu thập sẽ không được lưu giữ lâu hơn mức cần thiết để thực hiện các mục đích xử lý hợp pháp nêu tại Mục 4, "
            "trừ khi pháp luật kế toán, thương mại hoặc giao thông vận tải của Việt Nam quy định thời hạn lưu trữ bắt buộc dài hơn.\n"
            "8.2 Theo nguyên tắc toàn vẹn lịch sử kiểm toán (`BR-16`), các hồ sơ khách hàng, đơn dịch vụ, chứng từ giao nhận, phiếu nhập/xuất kho và bản ghi thanh toán "
            "đã phát sinh giao dịch sẽ không bị xóa cứng tùy tiện mà được quản lý chuyển trạng thái ngừng hoạt động (`INACTIVE`/`ARCHIVED`) và lưu giữ an toàn phục vụ đối chiếu, kiểm toán hoặc giải quyết khiếu nại trong thời hiệu luật định.\n"
            "8.3 Khi hết thời hạn lưu trữ hợp pháp và không còn nghĩa vụ pháp lý liên quan, dữ liệu điện tử sẽ được xóa an toàn hoặc ẩn danh hóa; "
            "tài liệu giấy (biên bản bàn giao, phiếu kho bản cứng nếu có) sẽ được hủy cơ học bảo đảm bí mật.\n"
            "8.4 Mọi bên xử lý dữ liệu liên quan (nếu có) đều bị ràng buộc nghĩa vụ lưu giữ đúng thời hạn và xóa dữ liệu khi chấm dứt mục đích xử lý."
        ),
        83: (
            "9.2 Để thực hiện bất kỳ quyền hợp pháp nào nêu tại Mục 9.1 (truy cập, chỉnh sửa, rút lại sự đồng ý, yêu cầu hạn chế xử lý hoặc cấp lại/thu hồi Token tra cứu), "
            "bạn chỉ cần liên hệ trực tiếp với SmartLogi qua Hotline `1900-6868` hoặc thư điện tử `cskh@smartlogi.vn`. "
            "Nhân sự có thẩm quyền sẽ xác minh danh tính người liên hệ trước khi thực hiện yêu cầu nhằm bảo vệ an toàn dữ liệu của bạn."
        ),
        86: (
            "Website công khai của SmartLogi chỉ sử dụng các cookie/bộ nhớ phiên kỹ thuật thiết yếu phục vụ bảo mật phiên làm việc và chống gửi biểu mẫu lặp (`Idempotency-Key`); "
            "chúng tôi **không** sử dụng cookie theo dõi quảng cáo chéo trang của bên thứ ba đối với khách tra cứu dịch vụ."
        ),
        96: (
            "Mọi nhận xét, câu hỏi, khiếu nại, yêu cầu truy cập/chỉnh sửa dữ liệu cá nhân hoặc yêu cầu thu hồi/cấp lại Token tra cứu, vui lòng liên hệ trực tiếp:\n"
            "- **Đơn vị phụ trách:** Công ty TNHH Vận Tải & Kho Bãi SmartLogi\n"
            "- **Địa chỉ kho & văn phòng vận hành:** Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội\n"
            "- **Hotline hỗ trợ khách hàng:** `1900-6868`\n"
            "- **Thư điện tử bảo vệ dữ liệu & CSKH:** `cskh@smartlogi.vn`"
        ),
        110: (
            "Chính Sách Quyền Riêng Tư này được ban hành bằng **Tiếng Việt** và là phiên bản chính thức có giá trị áp dụng tại Việt Nam. "
            "Mọi phiên bản cập nhật sau này sẽ được quản lý số phiên bản theo quy định `POL-COM-003` (phiên bản mới nhất ở trạng thái `ACTIVE` thay thế phiên bản `SUPERSEDED` trước đó)."
        ),
        111: None,  # drop Phụ lục 1 (Hong Kong / Singapore transfer & in-app AI voice recording)
        112: None,
        113: None,
        114: None,
    }

    for i, b in enumerate(blocks):
        if i in overrides:
            val = overrides[i]
            if val is not None:
                out.append(val)
            continue
        cleaned = sanitize_brands_and_terms(b["text"])
        out.append(_fmt_block(b["tag"], cleaned))

    return re.sub(r"\n{3,}", "\n\n", "\n\n".join(out)).strip()


# =============================================================================
# 2. FULL-LENGTH ADAPTED TERMS OF SERVICE & QUOTATION POLICY (POL-SAL-001)
#    From lalamove_terms (Ch.1..11, blocks 0..161) + ghn_terms_protected
# =============================================================================
def build_full_terms_and_sales_policy_md() -> str:
    trm_blocks = load_raw_blocks("lalamove_terms")[:162]
    ghn_blocks = load_raw_blocks("ghn_terms_protected")

    out: list[str] = [
        "# POL-SAL-001 — Điều Khoản Sử Dụng Dịch Vụ, Chính Sách Báo Giá & Xác Nhận Đơn",
        "",
        "## PHẦN I. QUY TẮC THƯƠNG MẠI & BÁO GIÁ CỐT LÕI (BR-03, BR-04, BR-05)",
        "",
        "### 1. Cấu trúc Báo giá và Làm tròn tiền tệ (BR-03)",
        "- Mọi báo giá chính thức (`QUO-YYYY-XXXX`) do nhân viên Kinh doanh (`SAL`) phát hành đều tính bằng **Đồng Việt Nam (VND)**, hiển thị mốc thời gian theo múi giờ **Asia/Ho_Chi_Minh**.",
        "- Mỗi báo giá gồm tối thiểu một dòng phí hợp lệ có `quantity > 0`, `unit_price_vnd >= 0`, và tổng giá trị báo giá dương (`> 0`). Thành tiền từng dòng được làm tròn chính xác đến **đồng nguyên (VND integer)**; tổng báo giá bằng tổng các dòng đã làm tròn.",
        "- Hệ thống quản lý theo giá cuối cùng bằng VND ghi trên báo giá và **chưa tự động tách thuế GTGT hoặc phát hành hóa đơn điện tử** (nghiệp vụ hóa đơn GTGT được bộ phận kế toán thực hiện theo quy trình độc lập ngoài hệ thống).",
        "- Mọi bảng giá công bố trên Website công khai (nếu có) chỉ mang tính **tham khảo**, tuyệt đối không phải báo giá cam kết cho tới khi có Báo giá `SENT` hợp lệ.",
        "",
        "### 2. Quản lý Phiên bản & Thời hạn hiệu lực Báo giá (BR-04)",
        "- Tại mỗi thời điểm, mỗi Yêu cầu dịch vụ (`REQ-*`) chỉ có **tối đa 01 báo giá ở trạng thái `SENT`**. Khi phát hành phiên bản mới hơn, hệ thống tự động chuyển phiên bản `SENT` trước đó sang `SUPERSEDED`.",
        "- Ngày hết hiệu lực (`valid_until`) được tính trọn đến **23:59:59 cùng ngày theo giờ `Asia/Ho_Chi_Minh`**. Quá mốc này, báo giá chuyển sang `EXPIRED` và bị chặn chấp thuận tại tầng máy chủ.",
        "- Chỉ báo giá ở trạng thái `DRAFT` mới được chỉnh sửa. Mọi phiên bản đã phát hành (`SENT`, `ACCEPTED`, `REJECTED`, `SUPERSEDED`, `EXPIRED`) đều bất biến; khi cần thay đổi giá hoặc phạm vi phải tạo phiên bản `DRAFT` mới có liên kết bản trước.",
        "",
        "### 3. Xác nhận Báo giá và Khởi tạo Đơn dịch vụ (BR-05)",
        "- Nhân viên `SAL` chỉ xác nhận chấp thuận khi báo giá đang `SENT`, còn hiệu lực, hồ sơ Khách hàng đang `ACTIVE`, và đã ghi nhận đầy đủ **bằng chứng khách hàng chấp thuận** (kênh liên hệ `PHONE`/`EMAIL`/`IN_PERSON`, nội dung tóm tắt hoặc tệp chứng từ đính kèm `<= 5MB`) kèm **ngày đến hạn thanh toán**.",
        "- Trong cùng 01 giao dịch nguyên tử (transaction), hệ thống đồng thời chuyển Báo giá → `ACCEPTED`, Yêu cầu → `CONFIRMED`, tạo **duy nhất 01 Đơn dịch vụ (`ORD-*`)** ở trạng thái `CONFIRMED` kèm bản chụp (snapshot) bất biến các điều khoản đã chốt, và khởi tạo hồ sơ vận hành tương ứng (`UNASSIGNED` cho Vận tải/Thuê xe hoặc `WAITING_RECEIPT` cho Kho).",
        "- **Nguyên tắc tách bạch:** Việc xác nhận đơn không tự động phân công xe/tài xế và không tự động nhập kho.",
        "",
        "---",
        "",
        "## PHẦN II. ĐIỀU KHOẢN & ĐIỀU KIỆN SỬ DỤNG DỊCH VỤ CHUNG",
    ]

    # Surgical overrides on lalamove_terms Customer Terms (0..161) to preserve FULL depth & remove conflicts
    overrides: dict[int, str | None] = {
        1: (
            "1.1 **Công ty TNHH Vận Tải & Kho Bãi SmartLogi** (\"SmartLogi\") trực tiếp vận hành đội xe vận tải nội địa (1 tấn, 2 tấn, 5 tấn) "
            "và kho bãi trung chuyển ngắn hạn tại Long Biên, Hà Nội nhằm cung cấp ba nhóm dịch vụ thương mại cho cá nhân và doanh nghiệp (gọi chung là \"Khách hàng\" hoặc \"Người Dùng\"):\n"
            "- **Dịch vụ Vận tải hàng hóa nội địa (`TRANSPORT`):** vận chuyển hàng hóa nguyên chuyến theo lộ trình cố định **01 điểm lấy hàng và 01 điểm giao hàng** do tài xế thuộc biên chế đội xe SmartLogi thực hiện (không nhận chở hành khách, không hỗ trợ giao nhiều điểm dừng trong cùng một đơn, không thu hộ tiền hàng COD).\n"
            "- **Dịch vụ Cho thuê xe vận tải tự lái (`RENTAL`):** cho thuê phương tiện vận tải không kèm tài xế theo khung thời gian đặt trước `[bắt đầu, kết thúc)`, quản lý chặt chẽ bằng biên bản bàn giao và biên bản nhận lại xe độc lập.\n"
            "- **Dịch vụ Kho bãi trung chuyển ngắn hạn (`WAREHOUSE`):** lưu giữ hàng khô tiêu chuẩn ngắn hạn theo lô và từng dòng hàng (`KIEN`/`THUNG`/`PALLET`) tại Kho Long Biên, hỗ trợ nhập nhiều đợt, xuất từng phần và kết nối chuyến vận tải.\n"
            "1.2 Khách hàng gửi nhu cầu thông qua Website công khai (`PUB-02`) hoặc kênh tiếp nhận trực tiếp/hotline `1900-6868` (`SAL-02`). "
            "Hợp đồng cung cấp dịch vụ chỉ hình thành chính thức khi Báo giá (`QUO-*`) được khách hàng chấp thuận hợp lệ và hệ thống xác nhận Đơn dịch vụ (`ORD-*`).\n"
            "1.3 SmartLogi trực tiếp chịu trách nhiệm tổ chức thực hiện dịch vụ theo đúng phạm vi, lịch cam kết và giới hạn trách nhiệm nêu tại Điều khoản này cùng các Chính sách chuyên ngành (`POL-TRN-001`, `POL-RNT-001`, `POL-WHS-001`)."
        ),
        4: "2.1 Người Dùng được phép truy cập Website công khai của SmartLogi thông qua trình duyệt web hợp chuẩn để tìm hiểu dịch vụ, gửi yêu cầu tư vấn và tra cứu tiến độ hồ sơ bằng Mã hồ sơ và Token tra cứu;",
        10: "2.7 Người Dùng chỉ truy cập Website công khai qua các giao thức và trình duyệt tiêu chuẩn, không vượt qua cơ chế giới hạn tần suất (`rate limit`) hoặc kiểm soát bảo mật của hệ thống; và",
        13: "#### 3.1 Tiếp Nhận Yêu Cầu Dịch Vụ & Bảo Mật Mã Tra Cứu (Không Cần Tạo Tài Khoản)",
        14: (
            "3.1.1 Khách hàng sử dụng dịch vụ của SmartLogi **không cần đăng ký tài khoản trực tuyến**. Khi gửi yêu cầu trên Website công khai (`PUB-02`), "
            "Khách hàng cung cấp chính xác thông tin liên hệ (tên cá nhân/tổ chức, người liên hệ, số điện thoại, email tùy chọn), chi tiết dịch vụ và tích chọn xác nhận đồng thuận Chính sách quyền riêng tư (`POL-COM-001`). "
            "Mỗi địa chỉ IP được giới hạn tối đa **5 yêu cầu mới trong 10 phút** (`NFR-12`); việc bấm gửi lặp trong cùng phiên sẽ được chống trùng lặp tự động (`Idempotency-Key`)."
        ),
        15: (
            "3.1.2 Sau khi tiếp nhận yêu cầu hợp lệ (`NEW`), hệ thống cấp **Mã yêu cầu (`REQ-*`)** và **Token tra cứu ngẫu nhiên tối thiểu 128-bit** (hiển thị duy nhất 01 lần). "
            "Việc nhận mã yêu cầu **chỉ xác nhận SmartLogi đã tiếp nhận nhu cầu để liên hệ tư vấn**, chưa phải xác nhận giữ xe, nhận hàng hay chốt giá (`POL-PUB-001`).\n"
            "3.1.3 Khách hàng cam kết mọi thông tin cung cấp trên biểu mẫu yêu cầu và trong quá trình làm rõ với bộ phận Kinh doanh là trung thực, đầy đủ và có hiệu lực pháp lý. "
            "SmartLogi có quyền xác minh thông tin khách hàng, tải trọng/tính chất hàng hóa và từ chối cung cấp dịch vụ nếu phát hiện khai báo sai sự thật, hàng hóa vi phạm pháp luật hoặc vượt quá năng lực vận hành.\n"
            "3.1.4 Khách hàng chịu trách nhiệm về tính chính xác của thông tin người gửi, người nhận, địa chỉ giao nhận và chứng từ nguồn gốc hàng hóa. "
            "SmartLogi không chịu trách nhiệm đối với các chậm trễ hoặc tổn thất phát sinh trực tiếp từ việc Khách hàng khai báo sai địa chỉ, sai khối lượng hàng hoặc sai thông tin người nhận."
        ),
        16: (
            "3.1.5 Khách hàng tự trang bị thiết bị và kết nối mạng phù hợp để truy cập Website công khai và tra cứu tiến độ. "
            "Hệ thống áp dụng cơ chế tạm khóa tra cứu 15 phút nếu phát hiện vượt quá **10 lần nhập sai Mã hồ sơ/Token trong 15 phút** trên cùng địa chỉ IP nhằm phòng chống dò mã (`PUB-04`)."
        ),
        20: "3.1.6.3 Khách hàng có trách nhiệm giữ bí mật Token tra cứu công khai, không phát tán cho bên không liên quan; nếu nghi ngờ lộ hoặc mất Token phải báo ngay Hotline `1900-6868` để thu hồi Token cũ và cấp lại Token mới;",
        21: "3.1.6.4 Không cố tình gửi hàng loạt yêu cầu giả mạo hoặc vượt quá giới hạn tần suất nhằm gây quá tải hệ thống tiếp nhận;",
        22: "3.1.6.5 Không được chuyển nhượng trái phép đơn dịch vụ đã xác nhận hoặc quyền sử dụng xe thuê tự lái cho bên thứ ba khi chưa có sự đồng thuận bằng văn bản của SmartLogi;",
        23: "3.1.6.6 Không mạo danh cá nhân hoặc doanh nghiệp khác khi gửi yêu cầu dịch vụ hoặc xác nhận báo giá;",
        24: "3.1.6.7 Mọi chính sách ưu đãi thương mại (nếu có) chỉ có hiệu lực khi được thể hiện trực tiếp bằng dòng chiết khấu/đơn giá trên Báo giá chính thức (`QUO-*`) đã phát hành;",
        26: "3.1.6.9 Token tra cứu công khai (đối với khách hàng) và thông tin đăng nhập Cổng vận hành (đối với nhân sự nội bộ) phải được bảo mật tuyệt đối;",
        28: (
            "3.1.6.11 Tuân thủ nghiêm ngặt pháp luật Việt Nam trong suốt quá trình sử dụng dịch vụ; "
            "3.1.6.12 Khách hàng không tự ý thỏa thuận riêng với tài xế đội xe SmartLogi về việc thu thêm tiền ngoài báo giá chốt, thay đổi lộ trình trái phép hoặc vận chuyển hàng ngoài đơn; "
            "mọi phát sinh thực tế phải được lập đề nghị phụ phí (`SAL-08`) và phê duyệt minh bạch bởi cấp Quản lý (`MGR`)."
        ),
        38: (
            "3.2.4 Khi tiếp nhận xe/tài xế tại điểm lấy hàng hoặc nhận bàn giao xe tự lái, Khách hàng phối hợp xác minh đúng biển kiểm soát xe, thông tin chuyến/đơn dịch vụ và kiểm tra thực tế hàng hóa/phương tiện theo biên bản.\n"
            "3.2.5 Khách hàng phải cung cấp hướng dẫn giao nhận đầy đủ, chính xác và khả thi. Nếu khối lượng hoặc kích thước hàng thực tế tại điểm lấy vượt quá tải trọng cho phép của xe đã phân công, "
            "Điều phối viên (`DSP`) **không xác nhận nhận hàng (`PICKED_UP`)** mà giữ đơn ở trạng thái `ASSIGNED` để phối hợp đổi phương tiện phù hợp (`TRN-03`). "
            "Mọi chi phí phát sinh do chênh lệch thông tin thực tế (chờ bốc xếp vượt giờ miễn phí, hỗ trợ bốc xếp bổ sung, phí cầu đường/bến bãi phát sinh) phải được lập đề nghị phụ phí kèm bằng chứng và được Quản lý (`MGR`) phê duyệt theo `SAL-08`. "
            "Khách hàng được khuyến khích chụp hình tình trạng đóng gói kiện hàng trước khi bàn giao để thuận tiện đối chiếu nếu phát sinh sự cố."
        ),
        39: (
            "3.2.6 Nếu tại điểm nhận hàng, đội xe SmartLogi phát hiện hàng hóa thực tế không khớp mô tả đã chốt, có dấu hiệu là hàng cấm/nguy hiểm hoặc yêu cầu có bản chất chở người trái phạm vi dịch vụ, "
            "SmartLogi có quyền từ chối xếp hàng lên xe, lập biên bản sự cố (`TRN-05`) và xử lý chi phí điều xe/hủy chuyến theo thỏa thuận hợp đồng và chính sách `POL-SAL-002`."
        ),
        41: None,  # drop +1 Hành Khách Theo Xe
        42: None,  # drop multi-order + +1 passenger
        43: None,  # drop 2-way passenger
        44: None,  # drop passenger vs helper conflict
        61: (
            "3.2.13 Nhân sự vận hành đội xe SmartLogi không tự ý mở kiện hàng đã niêm phong nguyên vẹn của Khách hàng nếu không có sự đồng kiểm chứng kiến của Khách hàng hoặc yêu cầu kiểm tra hợp pháp của cơ quan nhà nước có thẩm quyền. "
            "Khách hàng chịu trách nhiệm pháp lý hoàn toàn về tính hợp pháp của nội dung hàng hóa bên trong kiện hàng đã niêm phong."
        ),
        64: (
            "3.2.16 SmartLogi chỉ khai thác xe tải thùng kín/thùng bạt chở hàng khô tiêu chuẩn và **không** cung cấp phương tiện vận tải đông lạnh hay kho lạnh kiểm soát nhiệt độ. "
            "Công ty không nhận vận chuyển hoặc lưu giữ hàng hóa yêu cầu bảo quản nhiệt độ đặc biệt, hàng nguy hiểm hay chất dễ hỏng; "
            "đối với hàng hóa giá trị cao, Khách hàng nên chủ động mua bảo hiểm hàng hóa bổ sung theo nhu cầu thương mại."
        ),
        65: (
            "3.2.17 Khách hàng có nghĩa vụ bảo đảm thông tin người nhận chính xác và có người túc trực tại điểm giao theo khung giờ đã hẹn. "
            "Trường hợp người nhận không có mặt hoặc không liên lạc được sau tối thiểu 03 cuộc gọi trong 15 phút, tài xế báo ngay cho Điều phối viên (`DSP`) để liên hệ Khách hàng xử lý và ghi nhận bản ghi sự cố (`TRN-05`). "
            "Nếu không thể giao hàng và Khách hàng yêu cầu lưu giữ tạm thời, hàng hóa có thể được chuyển về **Kho trung chuyển SmartLogi (Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội)**; "
            "mọi chi phí vận chuyển quay đầu, lưu kho phát sinh hoặc chuyến giao lại sẽ được lập đề nghị phụ phí (`SAL-08`) hoặc lập đơn dịch vụ mới theo thỏa thuận giữa hai bên."
        ),
        66: (
            "3.2.18 Tài xế đội xe SmartLogi thực hiện giao nhận tại thùng/đuôi xe theo phạm vi ghi rõ trên Báo giá chốt. "
            "Dịch vụ bốc xếp tận nơi, bốc xếp lên tầng hoặc bố trí phụ xe hỗ trợ chỉ được thực hiện khi đã bao gồm trong Báo giá hoặc đã được lập đề nghị phụ phí phát sinh kèm bằng chứng và được Quản lý (`MGR`) phê duyệt theo quy định tại `POL-TRN-001` và `POL-SAL-002`."
        ),
        68: None,  # drop Dịch Vụ Giao Hàng Trọn Gói nhiều điểm dừng
        69: (
            "3.2.20 Để bảo đảm an toàn giao thông đường bộ và tuân thủ Luật Giao thông đường bộ Việt Nam, tài xế đội xe SmartLogi có quyền nghỉ tối thiểu 15 phút sau mỗi 04 giờ lái xe liên tục trên các tuyến liên tỉnh đường dài."
        ),
        70: None,  # drop Gói trọn gói gia hạn 2h/4h/6h
        71: None,  # drop Vận Tải Hành Khách
        72: None,
        73: None,
        74: (
            "3.2.21 SmartLogi có quyền tạm ngừng hoặc từ chối tiếp tục cung cấp dịch vụ nếu Khách hàng vi phạm nghiêm trọng các quy định về hàng cấm, an toàn giao thông, "
            "gian lận chứng từ hoặc các điều khoản pháp lý bắt buộc của Việt Nam."
        ),
        76: (
            "Khi gửi yêu cầu dịch vụ trên Website công khai hoặc qua kênh nội bộ, Khách hàng đồng ý để SmartLogi liên hệ qua số điện thoại và/hoặc thư điện tử đã cung cấp "
            "nhằm mục đích tư vấn, gửi báo giá PDF, xác nhận lịch điều phối, thông báo sự cố phát sinh và đối chiếu thanh toán đơn dịch vụ."
        ),
        77: "#### 3.4 Báo Giá Chính Thức và Chính Sách Thương Mại",
        78: (
            "3.4.1 Mọi mức giá, chiết khấu hoặc điều kiện ưu đãi áp dụng cho từng đơn hàng chỉ có giá trị pháp lý khi được thể hiện rõ ràng trên Báo giá chính thức (`QUO-*`) "
            "còn hiệu lực (`valid_until` đến `23:59:59 Asia/Ho_Chi_Minh`) do nhân viên Kinh doanh (`SAL`) phát hành. Hệ thống không phát hành mã voucher/coupon tự động trên ứng dụng."
        ),
        79: None,
        80: None,
        81: None,
        82: None,
        83: None,
        84: None,
        88: "### 4. Thanh Toán, Công Nợ và Đối Chiếu (BR-06, BR-13, BR-14)",
        89: (
            "4.1 Việc tra cứu thông tin và gửi yêu cầu tư vấn trên Website công khai là hoàn toàn miễn phí. "
            "4.2 Đối với các đơn dịch vụ đã xác nhận (`ORD-*`), Khách hàng hiểu và đồng ý với các nguyên tắc tài chính sau:"
        ),
        90: (
            "4.2.1 **Công thức Tổng phải thu (`BR-13`):** Đối với đơn chưa hủy, `Tổng phải thu = Giá báo giá đã chốt + Tổng các khoản phụ phí ở trạng thái APPROVED`. "
            "Phụ phí đang chờ duyệt (`PENDING`) hoặc bị từ chối (`REJECTED`) không được cộng vào công nợ của khách hàng."
        ),
        91: (
            "4.2.2 **Độc lập giữa Vận hành và Thanh toán (`BR-06`):** Thời hạn thanh toán được ghi rõ tại trường `Ngày đến hạn thanh toán` khi xác nhận đơn. "
            "Khách hàng có thể thanh toán một lần hoặc thành nhiều đợt theo thỏa thuận thương mại. Trạng thái hoàn tất vận hành (`COMPLETED`) và trạng thái thanh toán (`UNPAID`/`PARTIALLY_PAID`/`PAID`) được theo dõi độc lập."
        ),
        92: (
            "4.2.3 **Hủy đơn và Đảo giao dịch nhập sai (`BR-14`, `BR-15`):** Đơn dịch vụ chỉ được hủy khi chưa bắt đầu thực hiện, tổng tiền đã thu hiệu lực bằng `0` và không còn phụ phí `PENDING`/`APPROVED`, do Quản lý (`MGR`) xác nhận kèm lý do; khi đó khoản phải thu hiệu lực trở về `0` (`NOT_APPLICABLE`). "
            "Trường hợp bộ phận Tài chính (`FIN`) nhập sai bản ghi thu tiền, hệ thống chỉ cho phép lập bản ghi **đảo toàn phần** kèm lý do (tối đa 01 lần cho mỗi khoản thu gốc) nhằm đính chính sổ theo dõi nội bộ, không phải lệnh hoàn tiền ngân hàng tự động."
        ),
        93: "4.2.4 Toàn bộ khoản phí được tính bằng **Đồng Việt Nam (VND)** làm tròn đến đồng nguyên. Việc xuất hóa đơn GTGT và kê khai thuế (nếu khách hàng yêu cầu) được thực hiện theo quy trình kế toán – hóa đơn riêng của công ty ngoài hệ thống vận hành.",
        94: "4.2.5 Mọi khoản phụ phí phát sinh (chờ bốc xếp quá giờ, bốc xếp bổ sung, phí cầu đường/bến bãi ngoài báo giá, trả xe thuê muộn hoặc hư hỏng xe) đều phải có đề nghị rõ ràng kèm bằng chứng và chỉ có hiệu lực thu khi Quản lý (`MGR`) phê duyệt (`APPROVED`).",
        95: "4.2.6 Sau khi đơn dịch vụ đã xác nhận (`CONFIRMED`), SmartLogi không tự ý sửa đổi giá báo giá gốc đã chốt.",
        96: "4.2.7 Việc cung cấp phương tiện hoặc diện tích kho phụ thuộc vào khả năng sẵn sàng thực tế trên bảng lịch dùng chung tại thời điểm xác nhận đơn. Nếu không thể đáp ứng yêu cầu, nhân viên `SAL` sẽ thông báo kịp thời qua điện thoại hoặc email cho Khách hàng.",
        97: "4.2.8 Hệ thống theo dõi thanh toán **không** ghi nhận khoản đặt cọc, tạm ứng trước khi có đơn hay số dư thu thừa (hệ thống chặn ghi nhận thu vượt số còn phải thu). Mọi khoản đặt cọc thương mại (nếu hợp đồng riêng có quy định) được quản lý bằng chứng từ kế toán ngoài hệ thống.",
        98: "4.2.9 Yêu cầu hủy đơn trước khi thực hiện phải được gửi qua bộ phận Kinh doanh (`SAL`) để Quản lý (`MGR`) xem xét và xác nhận theo đúng điều kiện của `POL-SAL-002` và `BR-15`.",
        99: "4.2.10 Khi khoản thanh toán được bộ phận Tài chính (`FIN`) đối chiếu và ghi nhận thành công (`POSTED`), Khách hàng có thể yêu cầu phiếu xác nhận thu/đối chiếu công nợ từ công ty.",
        100: "4.3 Khách hàng thực hiện thanh toán qua hai phương thức hợp lệ sau (hệ thống không tích hợp cổng thanh toán trực tuyến hay ví điện tử tự động):",
        102: "Thanh toán trực tiếp bằng tiền mặt (VND) tại văn phòng công ty hoặc cho nhân sự được ủy quyền thu có phiếu thu/chứng từ đối chiếu hợp lệ để bộ phận Tài chính (`FIN`) ghi nhận vào hệ thống (`CASH`).",
        103: "4.3.2 Thanh Toán bằng Chuyển Khoản Ngân Hàng (`BANK_TRANSFER`):",
        104: (
            "Chuyển khoản trực tiếp vào tài khoản ngân hàng chính thức của Công ty TNHH Vận Tải & Kho Bãi SmartLogi ghi trên Báo giá (`QUO-*`), ghi rõ Mã đơn dịch vụ (`ORD-*`) trong nội dung chuyển khoản. "
            "Bộ phận Tài chính (`FIN`) sẽ đối chiếu sao kê ngân hàng và ghi nhận thủ công kèm **Mã tham chiếu giao dịch ngân hàng** duy nhất trên hệ thống."
        ),
        105: None,  # drop 4.4 Tiền tip
        106: None,
        107: None,
        108: None,
        109: None,
        110: None,
        119: (
            "6.2 Khách hàng tự chịu trách nhiệm đối với tính hợp pháp của hàng hóa, quy cách đóng gói và các thông tin khai báo trong hồ sơ yêu cầu dịch vụ. "
            "SmartLogi thực hiện dịch vụ với sự cẩn trọng nghề nghiệp cao nhất theo đúng quy chuẩn kỹ thuật vận tải và kho bãi hiện hành."
        ),
        120: (
            "6.3 Mọi tài xế thực hiện chuyến vận tải và nhân viên vận hành kho đều là nhân sự thuộc sự quản lý của SmartLogi; "
            "tuy nhiên, công ty không chịu trách nhiệm đối với các thỏa thuận cá nhân bên ngoài phạm vi đơn dịch vụ được Khách hàng tự giao dịch riêng không qua hệ thống."
        ),
        122: (
            "6.5 SmartLogi không quản lý và không chịu trách nhiệm đối với bất kỳ thỏa thuận, giao dịch phát sinh ngoài phạm vi Đơn dịch vụ (`ORD-*`) "
            "hoặc ngoài quy trình báo giá/phê duyệt phụ phí chính thức của công ty."
        ),
        128: "7.1.1.3 các sự kiện bất khả kháng theo quy định của Bộ luật Dân sự Việt Nam (thiên tai, bão lũ, hỏa hoạn ngoài tầm kiểm soát, phong tỏa giao thông hoặc lệnh cấm đột xuất của cơ quan nhà nước);",
        134: "7.1.1.9 hư hỏng hoặc từ chối vận chuyển phát sinh do hàng hóa vượt quá tải trọng cho phép của phương tiện đã đặt (xe Van 1 tấn `1.000 kg`, xe tải 2 tấn `2.000 kg`, xe tải 5 tấn `5.000 kg`) hoặc vượt kích thước thùng xe tiêu chuẩn mà Khách hàng khai báo sai lệch so với thực tế;",
        135: "7.1.1.10 trường hợp hàng hóa bị cơ quan Quản lý Thị trường hoặc cơ quan công an tạm giữ, tịch thu do thiếu hóa đơn, chứng từ chứng minh nguồn gốc xuất xứ hợp pháp của hàng hóa;",
        136: "7.1.1.11 thiệt hại đối với hàng hóa được Khách hàng thỏa thuận vận chuyển riêng với cá nhân bên ngoài phạm vi Đơn dịch vụ (`ORD-*`) của SmartLogi; và",
        137: "7.1.1.12 thiệt hại phát sinh đối với hàng hóa dễ hỏng cần kiểm soát nhiệt độ lạnh/mát mà Khách hàng cố tình gửi trái với phạm vi dịch vụ hàng khô của công ty.",
        139: (
            "7.1.3 SmartLogi khuyến cáo Khách hàng khai báo trung thực giá trị và đặc tính hàng hóa khi gửi yêu cầu báo giá. "
            "Đối với hàng hóa có giá trị thương mại lớn, hai bên có thể ký phụ lục thỏa thuận mức trách nhiệm bảo hiểm bổ sung trước khi xác nhận đơn."
        ),
        140: (
            "7.1.4 Trong trường hợp xảy ra mất mát hoặc hư hỏng hàng hóa được xác định do lỗi trực tiếp trong quá trình vận chuyển hoặc lưu kho của SmartLogi "
            "(không thuộc các trường hợp miễn trừ tại Mục 7.1.1 và không có thỏa thuận bảo hiểm riêng), mức bồi thường tối đa được xác định theo quy định của Luật Thương mại Việt Nam "
            "và hợp đồng dịch vụ đã ký (tối đa không vượt quá bốn (04) lần cước phí của phần hàng hóa bị thiệt hại hoặc theo giá trị chứng minh hợp lệ bằng hóa đơn GTGT tùy theo thỏa thuận trong báo giá/hợp đồng)."
        ),
        142: None,  # drop 7.2 Vận Tải Hành Khách
        143: None,
        144: None,
        145: None,
        146: None,
        147: None,
        156: (
            "Điều Khoản này được điều chỉnh và giải thích hoàn toàn theo **pháp luật nước Cộng hòa Xã hội Chủ nghĩa Việt Nam**. "
            "Mọi tranh chấp, khiếu nại phát sinh từ hoặc liên quan đến Điều Khoản này và các Đơn dịch vụ sẽ được ưu tiên giải quyết thông qua thương lượng, hòa giải thiện chí giữa hai bên; "
            "trường hợp không đạt được thỏa thuận, mỗi bên có quyền khởi kiện tại **Tòa án nhân dân có thẩm quyền tại Thành phố Hà Nội** để giải quyết theo quy định pháp luật."
        ),
        161: (
            "Điều Khoản và Chính sách này được lập và ban hành bằng **Tiếng Việt**, là bản chính thức có giá trị pháp lý cao nhất trong mọi giao dịch của Công ty TNHH Vận Tải & Kho Bãi SmartLogi."
        ),
    }

    for i, b in enumerate(trm_blocks):
        if i in overrides:
            val = overrides[i]
            if val is not None:
                out.append(val)
            continue
        cleaned = sanitize_brands_and_terms(b["text"])
        out.append(_fmt_block(b["tag"], cleaned))

    # Append FULL adapted Customer Rights & Obligations from GHN terms (skipping nav/breadcrumb/footer blocks)
    out.append("\n---\n")
    out.append("## PHẦN III. QUYỀN VÀ NGHĨA VỤ CỤ THỂ CỦA KHÁCH HÀNG TRONG GIAO NHẬN HÀNG HÓA")
    for b in ghn_blocks:
        txt = b["text"]
        if txt in ("Trang chủ", "Điều khoản sử dụng", "Tra cứu đơn hàng", "Tra cứu bưu cục", "Hotline", "Đăng ký / Đăng nhập"):
            continue
        if b["tag"] == "h1" or "I. THUẬT NGỮ" in txt or txt.startswith(("“GHN”", "“Khách hàng”", "“Bưu gửi”", "“Đơn hàng”", "“Dịch vụ”", "“Hệ thống”", "Bằng việc chấp nhận")):
            continue
        if "II. QUYỀN VÀ NGHĨA VỤ" in txt:
            continue
        cleaned = sanitize_brands_and_terms(txt)
        out.append(_fmt_block(b["tag"], cleaned))

    return re.sub(r"\n{3,}", "\n\n", "\n\n".join(out)).strip()


# =============================================================================
# 3. FULL-LENGTH ADAPTED SURCHARGES & CANCELLATION POLICY (POL-SAL-002)
#    From ahamove_surcharges + SRS SAL-07/08/09, BR-13, BR-15
# =============================================================================
def build_full_surcharges_and_cancel_policy_md() -> str:
    aha_sur = load_raw_blocks("ahamove_surcharges")
    out: list[str] = [
        "# POL-SAL-002 — Chính Sách Thay Đổi Đơn, Phụ Phí Phát Sinh & Hủy Đơn",
        "",
        "## PHẦN I. QUY TẮC KIỂM SOÁT NGHIỆP VỤ BẮT BUỘC (SAL-07, SAL-08, SAL-09, BR-13, BR-15)",
        "",
        "### 1. Nguyên tắc bất biến giá gốc & Quy trình đề nghị phụ phí (SAL-08, BR-13)",
        "- Sau khi Đơn dịch vụ đã xác nhận (`CONFIRMED`), **tuyệt đối không sửa trực tiếp giá báo giá gốc (`quoted_total_vnd`)**.",
        "- Mọi khoản chi phí phát sinh thực tế trong quá trình vận hành (phí chờ bốc xếp vượt giờ miễn phí, phí bốc xếp bổ sung, phí cầu đường/BOT/bến bãi chưa có trong báo giá, phụ phí trả xe thuê muộn hoặc hư hỏng phương tiện ngoài hao mòn tự nhiên, phụ phí lưu kho gia hạn) phải được lập thành **Đề nghị phụ phí (`PENDING`)** với số tiền nguyên dương (VND), lý do rõ ràng và **tệp bằng chứng xác thực (`PDF/JPG/PNG <= 5 MB`)**.",
        "- **Thẩm quyền lập đề nghị:** `SAL` (cho mọi loại đơn), `DSP` (cho đơn Vận tải/Thuê xe), `WHS` (cho đơn Kho) khi đơn chưa `COMPLETED` và chưa `CANCELLED`.",
        "- **Thẩm quyền phê duyệt:** Duy nhất Quản lý (**`MGR`**) có quyền duyệt (`APPROVED`) hoặc từ chối (`REJECTED`) kèm ghi chú quyết định. Chỉ phụ phí ở trạng thái `APPROVED` mới được cộng vào Tổng phải thu (`BR-13`).",
        "- **Chặn chốt hoàn tất:** Hệ thống chặn chuyển đơn sang `COMPLETED` nếu vẫn còn bất kỳ đề nghị phụ phí nào đang ở trạng thái `PENDING`.",
        "",
        "### 2. Điều kiện Hủy đơn trước khi thực hiện (SAL-09, BR-15)",
        "- Chỉ **Quản lý (`MGR`)** có quyền xác nhận hủy đơn dịch vụ kèm lý do bắt buộc.",
        "- Điều kiện cần và đủ để hủy đơn: **(1)** Đơn đang ở trạng thái `CONFIRMED` và chưa bắt đầu thực hiện vận hành (Vận tải chưa `PICKED_UP`, Thuê xe chưa `HANDED_OVER`, Kho chưa có phiếu nhập `POSTED`), **(2)** Tổng số tiền đã thu hiệu lực của đơn bằng **`0 VND`**, và **(3)** Đơn không còn phụ phí ở trạng thái `PENDING` hoặc `APPROVED`.",
        "- **Hiệu lực khi hủy thành công:** Đơn dịch vụ và hồ sơ vận hành liên quan chuyển `CANCELLED`; giải phóng toàn bộ lịch giữ xe/tài xế trên bảng lịch dùng chung; khoản phải thu hiệu lực của đơn trở về `0` (`NOT_APPLICABLE`, giữ nguyên giá gốc cho kiểm toán và loại khỏi tổng công nợ cần thu); Yêu cầu gốc (`REQ-*`) vẫn giữ trạng thái `CONFIRMED` để không thể tái sử dụng sinh đơn thứ hai.",
        "",
        "---",
        "",
        "## PHẦN II. HƯỚNG DẪN ĐỊNH NGHĨA CÁC LOẠI PHỤ PHÍ & BẰNG CHỨNG XÁC THỰC",
    ]

    skip_indices = {0, 1, 2, 10, 11, 12, 13, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48}
    # Cleanly include sections 1 & 2 from ahamove_surcharges + cleanly adapted steps & FAQ
    for i, b in enumerate(aha_sur):
        if i in skip_indices:
            continue
        txt = sanitize_brands_and_terms(b["text"])
        if not txt:
            continue
        if txt.startswith("✔️ Bảo vệ"):
            txt = "- **Minh bạch công nợ & bảo vệ uy tín:** Mọi khoản phụ phí phát sinh đều được ghi nhận công khai trên hồ sơ đơn dịch vụ, có bằng chứng đối chiếu và phê duyệt của Quản lý (`MGR`), tránh tuyệt đối khiếu nại \"thu thêm tiền ngoài thỏa thuận\"."
        elif txt.startswith("✔️ Đối tác"):
            txt = "- **Hạch toán đầy đủ chi phí vận hành thực tế:** Ghi nhận chính xác các chi phí hợp lệ phát sinh ngoài báo giá gốc khi đã thông báo và được Khách hàng thống nhất (Phí gửi xe/bến bãi, Phí cầu đường/BOT, Phí chờ bốc xếp, Phí bốc xếp phát sinh)."
        elif "chế tài xử lý theo quy định Đảm bảo chất lượng" in txt:
            txt = "- Trường hợp nhân sự vận hành tự ý thu thêm tiền của Khách hàng mà không lập Đề nghị phụ phí qua hệ thống (`SAL-08`) sẽ bị xử lý kỷ luật nội bộ nghiêm khắc theo quy định của SmartLogi."
        elif txt == "Phí giữ xe":
            out.append("\n#### 2.1. Phí gửi xe / Phí vào bãi / Bến bãi")
            continue
        elif txt == "Phí đường bộ":
            out.append("\n#### 2.2. Phí cầu đường / BOT / Phà")
            continue
        elif txt == "Phí chờ":
            out.append("\n#### 2.3. Phí chờ lấy hàng và chờ bàn giao hàng")
            continue
        elif txt == "Phí bốc xếp":
            out.append("\n#### 2.4. Phí bốc xếp phát sinh")
            continue
        out.append(_fmt_block(b["tag"], txt))

    # Add full adapted Step-by-step & Q&A from section 3 & 4 of ahamove_surcharges (rewritten cleanly for SRS!)
    out.append("""
### 3. Quy trình khai báo và phê duyệt phụ phí trên Cổng vận hành nội bộ
- **Bước 1 — Thông báo và thống nhất với Khách hàng:** Ngay khi phát sinh tình huống vượt phạm vi báo giá gốc (chờ quá thời gian miễn phí, khách yêu cầu bốc xếp bổ sung, phát sinh vé cầu đường/bến bãi hoặc trả xe thuê muộn), nhân sự vận hành (`DSP`/`WHS`/`SAL`) chủ động thông báo rõ căn cứ chi phí cho Khách hàng; tuyệt đối không ép buộc hay tự thu tiền mặt không có chứng từ.
- **Bước 2 — Lập Đề nghị phụ phí (`PENDING`) trước khi hoàn tất đơn:** Nhân sự có quyền mở chi tiết Đơn dịch vụ (`ORD-*`) trên Cổng vận hành, chọn *Đề nghị phụ phí*, nhập số tiền nguyên dương (VND), mô tả chi tiết nguyên nhân và tải lên bằng chứng hợp lệ (`PDF`/`JPG`/`PNG <= 5 MB`: ảnh vé cầu đường/bến bãi, ảnh/nhật ký xác nhận thời điểm đến – rời điểm giao nhận, tin nhắn/email xác nhận của khách hàng hoặc biên bản nhận lại xe quá giờ).
- **Bước 3 — Quản lý (`MGR`) thẩm định và phê duyệt:** Quản lý đối chiếu bằng chứng, phạm vi báo giá gốc và bấm **`APPROVED`** (chấp thuận cộng vào Tổng phải thu) hoặc **`REJECTED`** (từ chối kèm lý do).
- **Bước 4 — Hoàn tất đơn & Đối chiếu thu tiền (`FIN`):** Chỉ sau khi toàn bộ đề nghị phụ phí `PENDING` đã được giải quyết, đơn mới đủ điều kiện chốt `COMPLETED`; bộ phận Tài chính (`FIN`) thu đúng tổng phải thu mới bao gồm các phụ phí `APPROVED`.

### 4. Giải đáp nghiệp vụ về Phụ phí phát sinh
1. **Khi nào cần lập đề nghị phụ phí?**
   Ngay khi có chi phí phát sinh thực tế nằm ngoài các dòng phí đã chốt trên Báo giá (`QUO-*`) và có bằng chứng đối chiếu rõ ràng với Khách hàng.
2. **Nhân sự vận hành có được thu tiền phụ phí trước khi Quản lý duyệt không?**
   Không. Mọi phụ phí chỉ có hiệu lực cộng vào công nợ đơn dịch vụ sau khi Quản lý (`MGR`) bấm `APPROVED`. Việc thu tiền thực hiện qua quy trình thanh toán chính thức và được bộ phận Tài chính (`FIN`) ghi nhận (`PAY-02`).
3. **Có thể lập đề nghị phụ phí sau khi Đơn dịch vụ đã chuyển sang trạng thái `COMPLETED` hoặc `CANCELLED` không?**
   Không. Theo quy định kiểm soát hệ thống (`SAL-08`), mọi đề nghị phụ phí phải được lập và phê duyệt **trước khi chốt hoàn tất (`COMPLETED`)** đơn dịch vụ.
4. **Nếu phát sinh trả xe thuê tự lái muộn giờ hẹn thì hệ thống có tự cộng tiền phạt không?**
   Không. Hệ thống chỉ hiển thị số phút trả muộn trên Biên bản nhận lại xe (`RNT-04`) để đối chiếu; Điều phối viên (`DSP`) phải lập Đề nghị phụ phí theo thỏa thuận hợp đồng và trình Quản lý (`MGR`) phê duyệt.
5. **Trường hợp Khách hàng thanh toán trước 100% giá báo giá gốc, sau đó phát sinh phụ phí `APPROVED` thì trạng thái thanh toán thay đổi thế nào?**
   Khi Quản lý duyệt thêm phụ phí `APPROVED`, Tổng phải thu của đơn tăng tương ứng, khiến số tiền Còn phải thu lớn hơn `0` và trạng thái thanh toán của đơn tự động chuyển từ `PAID` sang `PARTIALLY_PAID` để bộ phận Tài chính (`FIN`) tiếp tục theo dõi thu phần chênh lệch (`BR-13`).""")

    return re.sub(r"\n{3,}", "\n\n", "\n\n".join(out)).strip()


# =============================================================================
# 4. FULL-LENGTH ADAPTED FREIGHT POLICY (POL-TRN-001 v2.0)
#    Combines SRS BR-07/08/09 + Hanoi Truck Specs (lalamove_pricing_truck)
#    + FULL 9-Tier Loading Rules (ahamove_boc_xep)
#    + Communication & Sealing Rules (ahamove_truck_pricing)
#    + Operational Safety & Conduct Code (lalamove_terms blocks 354..445)
# =============================================================================
def build_full_freight_policy_md() -> str:
    bx_blocks = load_raw_blocks("ahamove_boc_xep")
    tp_blocks = load_raw_blocks("ahamove_truck_pricing")
    safety_blocks = load_raw_blocks("lalamove_terms")[354:446]

    out: list[str] = [
        "# POL-TRN-001 v2.0 (ACTIVE) — Chính Sách Vận Tải Hàng Hóa Nội Địa, Quy Chuẩn Bốc Xếp & An Toàn Đội Xe",
        "",
        "## PHẦN I. QUY TẮC ĐIỀU PHỐI & PHẠM VI VẬN TẢI BẮT BUỘC (TRN-01..TRN-05, BR-07, BR-08, BR-09)",
        "",
        "### 1. Phạm vi chuyến vận tải & Hàng hóa không tiếp nhận",
        "- Mỗi Đơn vận tải (`ORD-*` → `TRN-*`) tương ứng duy nhất **01 chuyến vận tải nguyên chuyến** gồm **01 điểm lấy hàng và 01 điểm giao hàng** trong lãnh thổ Việt Nam (trung tâm điều phối tại Hà Nội & đi các tỉnh lân cận/toàn quốc).",
        "- **Ngoài phạm vi dịch vụ:** Không hỗ trợ giao nhiều điểm dừng (multi-stop) trong cùng 01 đơn, không hỗ trợ thu hộ tiền hàng (COD), không vận chuyển hành khách, không vận chuyển xe máy/hàng rời ghép đơn, và không cung cấp xe đông lạnh kiểm soát nhiệt độ.",
        "- **Hàng hóa tuyệt đối từ chối vận chuyển:** tiền mặt/kim loại quý, chất ma túy/tiền chất, vũ khí/đạn dược, chất dễ cháy nổ/hóa chất độc hại/phóng xạ, động vật sống hoặc xác động vật, hàng lậu/hàng cấm lưu thông, hàng kinh doanh có điều kiện thiếu hóa đơn chứng từ hợp pháp (xem danh mục chi tiết 15 nhóm tại `POL-SAL-001` Mục 3.2.12).",
        "",
        "### 2. Phân xe theo tải trọng & Chống trùng lịch dùng chung (BR-07, BR-08, BR-09)",
        "- Chỉ được phân công phương tiện ở trạng thái **`ACTIVE`** có tải trọng thiết kế `capacity_kg >= khối lượng hàng hóa` và tài xế thuộc biên chế ở trạng thái **`ACTIVE`**.",
        "- Hệ thống kiểm tra chống trùng lịch nửa mở `[start, end)` trên **nguồn dữ liệu lịch dùng chung giữa phân hệ Vận tải (`TRANSPORT`) và Cho thuê xe tự lái (`RENTAL`)** (`BR-07`).",
        "- **Kiểm soát quá tải tại điểm nhận hàng (`TRN-03`):** Nếu khi đến điểm nhận hàng phát hiện khối lượng thực tế vượt quá tải trọng cho phép của xe đã phân công, Điều phối viên (`DSP`) **tuyệt đối không xác nhận `PICKED_UP`** mà giữ hồ sơ ở trạng thái `ASSIGNED` để đổi sang xe đủ tải trọng hơn (và phối hợp `SAL` xử lý chênh lệch thương mại nếu có).",
        "- **Khóa vật lý tài nguyên (`BR-09`):** Nếu xe hoặc tài xế đang bận ở chuyến vận tải chưa `COMPLETED` hoặc xe đang giao thuê tự lái chưa nhận lại thực tế (`RETURNED`), hệ thống **chặn cứng** việc bắt đầu `PICKED_UP` cho chuyến tiếp theo, kể cả khi đã qua giờ kết thúc dự kiến của công việc trước.",
        "",
        "### 3. Bằng chứng giao hàng (POD) & Chốt hoàn tất chuyến (TRN-04, BR-06)",
        "- Để chuyển chuyến sang `DELIVERED`, bắt buộc phải nhập thời điểm giao thực tế (`>= thời điểm nhận hàng`), họ tên người nhận hàng, kết quả giao và đính kèm **tối thiểu 01 tệp bằng chứng giao hàng POD (`PDF`/`JPG`/`PNG`, tối đa `5 MB`)** đáp ứng quy chuẩn ảnh xác thực tại `SOP-TRN-001`.",
        "- Chỉ được chuyển sang `COMPLETED` sau khi chuyến đã `DELIVERED`, đủ tệp POD và **không còn bất kỳ đề nghị phụ phí nào đang ở trạng thái `PENDING`**. Hoàn tất vận hành tự động ghi nhận thời điểm giải phóng xe/tài xế thực tế và hoàn toàn độc lập với trạng thái thanh toán (`BR-06`).",
        "",
        "---",
        "",
        "## PHẦN II. THÔNG SỐ KỸ THUẬT ĐỘI XE & THAM CHIẾU PHỤ PHÍ CHỜ (KHU VỰC HÀ NỘI & NỘI ĐỊA)",
        "",
        "> **Lưu ý bắt buộc (`PUB-01`):** Mọi mức cước và phụ phí nêu dưới đây **chỉ là thông số kỹ thuật và mức tham khảo định hướng, không phải báo giá cam kết**. Giá cước chính thức của từng chuyến luôn căn cứ theo Báo giá (`QUO-*`) do nhân viên Kinh doanh (`SAL`) phát hành.",
        "",
        "| Mã nhóm xe (`Master Data`) | Tên loại phương tiện | Tải trọng tối đa (`capacity_kg`) | Kích thước thùng tham khảo (D × R × C) | Thể tích tham khảo | Phạm vi vận hành phù hợp |",
        "| :--- | :--- | :---: | :---: | :---: | :--- |",
        "| `VAN_1T` | Xe tải Van 1 tấn | 1.000 kg | 210 cm × 130 cm × 130 cm | ~4 CBM | Giao hàng nội thành Hà Nội (linh hoạt khung giờ) & khu vực lân cận |",
        "| `TRUCK_2T` | Xe tải thùng kín 2 tấn | 2.000 kg | 400 cm × 170 cm × 170 cm | ~10 CBM | Vận chuyển hàng khô nội thành (ngoài giờ cấm tải) & KCN Bắc Ninh, Hưng Yên, Hải Phòng |",
        "| `TRUCK_5T` | Xe tải 5 tấn | 5.000 kg | 600 cm × 220 cm × 220 cm | ~29 CBM | Vận chuyển hàng công nghiệp, hàng pallet khối lượng lớn tuyến liên tỉnh |",
        "",
        "### Quy định khung giờ cấm tải & Thời gian chờ tiêu chuẩn",
        "- **Khung giờ cấm tải:** Đối với các dòng xe tải `TRUCK_2T` và `TRUCK_5T`, lịch lấy/giao hàng tại khu vực nội đô Hà Nội phải tuân thủ nghiêm ngặt quy định phân luồng và khung giờ cấm tải hiện hành của cơ quan chức năng; Điều phối viên (`DSP`) và Kinh doanh (`SAL`) có trách nhiệm tư vấn lịch trình phù hợp trước khi chốt báo giá.",
        "- **Thời gian chờ miễn phí tiêu chuẩn:** Tham chiếu thông lệ khai thác xe tải tại Hà Nội & các tỉnh lân cận, thời gian chờ miễn phí tại điểm lấy hàng và điểm giao hàng là **30 – 45 phút** tính từ thời điểm xe có mặt theo lịch hẹn (không tính thời gian bốc xếp đã thỏa thuận).",
        "- **Xử lý chờ quá giờ & phí cầu đường:** Cước vận tải cơ bản chưa bao gồm phí cầu đường/BOT/bến bãi (trừ khi ghi rõ trọn gói trên Báo giá). Mọi khoản phí chờ quá giờ tham khảo (từ `45.000 – 60.000 VND`/block chờ tùy tải trọng xe) hoặc vé cầu đường phát sinh **không tự động cộng vào đơn** mà phải được `DSP` lập Đề nghị phụ phí kèm bằng chứng và trình Quản lý (`MGR`) phê duyệt theo `SAL-08`.",
        "",
        "---",
        "",
        "## PHẦN III. QUY ĐỊNH CHI TIẾT VỀ DỊCH VỤ BỐC XẾP & PHÂN ĐỊNH TRÁCH NHIỆM (9 CẤP ĐỘ)",
    ]

    # Full 9-tier loading rules from ahamove_boc_xep (16k chars!), cleanly adapted!
    for i, b in enumerate(bx_blocks):
        txt = b["text"]
        if i == 0:
            continue
        if i == 1:
            out.append(
                "Nhằm chuẩn hóa quy trình giao nhận hàng hóa an toàn, minh bạch giữa Khách hàng và Đội xe vận tải, "
                "SmartLogi ban hành chi tiết 09 cấp độ tiêu chuẩn về bốc xếp áp dụng cho đội xe tải/van (`1T`, `2T`, `5T`) như sau "
                "(gói bốc xếp được thống nhất trước trên Báo giá `QUO-*`; nếu phát sinh ngoài báo giá phải lập đề nghị phụ phí duyệt bởi `MGR` theo `SAL-08`):"
            )
            continue
        if "THAM KHẢO THÊM" in txt or "ứng dụng Tài xế Aha" in txt:
            continue
        if "kể cả nhiều điểm dừng" in txt or "5 điểm" in txt:
            out.append(
                "- Phí bốc xếp được tính đúng trên khối lượng hàng và phạm vi chiều bốc xếp (chiều lấy hàng / chiều giao hàng) đã chốt trên Báo giá của chuyến vận tải 01 điểm lấy — 01 điểm giao. "
                "Tài xế và phụ xe (nếu có) có trách nhiệm bốc xếp trọn vẹn lượng hàng đúng phạm vi đơn đã xác nhận."
            )
            continue
        cleaned = sanitize_brands_and_terms(txt)
        cleaned = cleaned.replace("phía tài xế có quyền thương lượng cùng khách để có phương án thống nhất về bốc xếp",
                                  "tài xế báo ngay cho Điều phối viên (DSP) để thống nhất phương án với Khách hàng và lập đề nghị phụ phí trình Quản lý (MGR) duyệt theo SAL-08")
        cleaned = cleaned.replace("Tài xế đội xe SmartLogi có quyền thương lượng với khách về chi phí khi phát sinh yêu cầu không thuộc bảng giá dịch vụ đi kèm của SmartLogi.",
                                  "Khi phát sinh yêu cầu bốc xếp vượt ngoài phạm vi Báo giá đã chốt, tài xế báo về Điều phối viên (DSP) để thông báo cho Khách hàng và lập Đề nghị phụ phí trình Quản lý (MGR) phê duyệt theo quy trình SAL-08 (tài xế không tự ý thỏa thuận thu tiền ngoài hệ thống).")
        cleaned = cleaned.replace("khách hàng vui lòng trao đổi và thương lượng với tài xế.",
                                  "Khách hàng vui lòng liên hệ trực tiếp Kinh doanh (SAL) hoặc Hotline 1900-6868 để thống nhất phương án và xác nhận phụ phí chính thức.")
        cleaned = cleaned.replace("trao đổi phát sinh riêng với tài xế", "thông báo trước cho Kinh doanh (SAL) khi lập báo giá")
        cleaned = cleaned.replace("trao đổi riêng với tài xế", "tự bố trí nhân sự kỹ thuật hoặc thông báo trước cho Kinh doanh (SAL)")
        cleaned = cleaned.replace("trao đổi trước với tài xế", "xác nhận trước với Kinh doanh (SAL) và Điều phối (DSP) trước giờ xe xuất phát")
        if b["tag"] == "h2":
            out.append(f"\n### {cleaned}\n")
        else:
            out.append(_fmt_block(b["tag"], cleaned))

    # Communication & Sealing regulations from ahamove_truck_pricing
    out.append("\n---\n")
    out.append("## PHẦN IV. QUY ĐỊNH LIÊN LẠC GIAO NHẬN, NIÊM PHONG THÙNG XE & PHÁP LÝ LƯU THÔNG")
    out.append("""
### 1. Quy định liên lạc bắt buộc khi giao nhận hàng
Nhằm bảo đảm chất lượng dịch vụ, giảm thiểu khiếu nại và bảo đảm minh bạch khi xử lý sự cố giao thất bại (`TRN-05`), tài xế và Điều phối viên bắt buộc tuân thủ:
- **Trường hợp không liên lạc được người nhận:** Thực hiện tối thiểu **03 cuộc gọi trong vòng 15 phút** (cuộc gọi đầu tiên cách cuộc gọi cuối cùng ít nhất 15 phút) trước khi báo cáo giao hàng không thành công.
- **Trường hợp người nhận từ chối nhận hàng:** Lập tức báo cáo Điều phối viên (`DSP`) và liên hệ Người gửi/Khách hàng để thống nhất hướng xử lý trước khi di chuyển xe khỏi điểm giao; để lại tin nhắn/email xác nhận nếu không gọi được.
- **Mục đích liên lạc & Lưu vết:** Chỉ sử dụng số điện thoại của Người gửi/Người nhận cho đúng mục đích giao nhận và xử lý sự cố của chuyến hàng; lưu giữ lịch sử liên lạc tối thiểu **07 ngày** để đối chiếu khi có khiếu nại.

### 2. Quy định niêm phong thùng xe và giấy tờ lưu thông
- **Niêm phong thùng xe:** Đối với các chuyến nguyên xe có yêu cầu kẹp chì/niêm phong thùng tải, hai bên thực hiện niêm phong có chứng kiến và ghi rõ mã niêm phong lên Biên bản nhận hàng (`TRN-03`). Trường hợp Khách hàng không yêu cầu niêm phong và tự đóng gói kín kiện hàng, đội xe chịu trách nhiệm giao nguyên vẹn đúng số kiện và tình trạng bao bì bên ngoài.
- **Giấy tờ lưu thông & Quản lý Thị trường:** SmartLogi bảo đảm đầy đủ giấy tờ pháp lý hợp lệ của phương tiện (đăng ký xe, đăng kiểm còn hạn, bảo hiểm TNDS bắt buộc) và bằng lái hợp lệ của tài xế; công ty hoàn toàn chịu trách nhiệm nếu xe bị giữ do thiếu giấy tờ phương tiện. Ngược lại, Khách hàng chịu trách nhiệm hoàn toàn về hóa đơn, chứng từ nguồn gốc hợp pháp của hàng hóa nếu cơ quan Quản lý Thị trường kiểm tra hoặc tạm giữ hàng.""")

    # Full Safety & Operational Conduct Code from lalamove_terms blocks 354..445 (filtering out motorbike helmets, passenger ride-hailing, and star ratings!)
    out.append("\n---\n")
    out.append("## PHẦN V. QUY TẮC AN TOÀN VẬN HÀNH & CHUẨN MỰC ỨNG XỬ ĐỘI XE")

    skip_safety_keywords = (
        "Mũ bảo hiểm",
        "mũ bảo hiểm",
        "nón bảo hiểm",
        "xe máy",
        "xe đạp",
        "xe tay ga",
        "4.1 Xếp hạng",
        "xếp hạng",
        "Chuyến đi an toàn",
        "nhiều tài khoản",
        "chia sẻ tài khoản",
        "tài khoản người dùng",
        "Ứng dụng Tài xế",
        "không phải là đại diện",
        "nhà cung cấp dịch vụ thứ ba",
        "bản tiếng Anh",
        "hành khách",
        "đón khách",
        "trả khách",
        "4.2 Hủy giao hàng",
        "4.2.1",
        "4.2.2",
        "3.4 Đơn đặt hàng ngoài",
        "3.4.1",
        "Chương trình",
        "LalaPoints",
    )
    for b in safety_blocks:
        raw = b["text"]
        if any(k in raw for k in skip_safety_keywords):
            continue
        cleaned = sanitize_brands_and_terms(raw)
        # Fine-tune remaining nuances inside kept safety paragraphs
        cleaned = cleaned.replace("lên xe máy cho chuyến đi", "bốc xếp kiện hàng nặng theo yêu cầu")
        cleaned = cleaned.replace("cộng đồng SmartLogi", "môi trường làm việc và giao nhận của SmartLogi")
        cleaned = cleaned.replace("Cộng đồng SmartLogi", "môi trường dịch vụ SmartLogi")
        cleaned = cleaned.replace("Nguyên Tắc Cộng Đồng", "Quy Tắc An Toàn & Ứng Xử Vận Hành")
        cleaned = cleaned.replace("Nguyên tắc cộng đồng", "Quy tắc an toàn & ứng xử vận hành")
        cleaned = cleaned.replace("hệ thống GPS", "dữ liệu thời gian và chứng từ vận hành")
        cleaned = cleaned.replace("tài khoản của bạn", "hồ sơ giao dịch của bạn")
        cleaned = cleaned.replace("Tài khoản của bạn", "Hồ sơ giao dịch của bạn")
        cleaned = cleaned.replace("bộ phận Vận hành Tài xế", "bộ phận Điều phối (`DSP`)")
        cleaned = cleaned.replace("bộ phận Điều hành Tài xế", "bộ phận Điều phối (`DSP`)")
        cleaned = cleaned.replace("nhấn vào nút Trợ Giúp trong hệ thống website", "liên hệ ngay Hotline `1900-6868` hoặc báo cáo bộ phận Điều phối (`DSP`)")
        cleaned = cleaned.replace("thông qua hệ thống hỗ trợ trực tuyến", "qua kênh liên hệ chính thức")
        cleaned = cleaned.replace("đánh giá trải nghiệm của bạn sau khi hoàn thành mỗi chuyến đi hoặc giao hàng.", "gửi phản hồi chất lượng dịch vụ về Hotline `1900-6868` hoặc email `cskh@smartlogi.vn` sau khi hoàn thành chuyến vận tải.")
        if cleaned.startswith(("Tôn trọng 1.", "Sự an toàn 2.", "Tuân thủ pháp luật 3.", "Phản hồi 4.")):
            out.append(f"\n#### {cleaned}")
        else:
            out.append(_fmt_block(b["tag"], cleaned))

    return re.sub(r"\n{3,}", "\n\n", "\n\n".join(out)).strip()


# =============================================================================
# 5. FULL-LENGTH ADAPTED FREIGHT SOP + POD VERIFICATION + 4-STEP COMPLAINT SOP
#    (SOP-TRN-001) from lalamove_faq (POD 429..467 & Complaints 697..711)
# =============================================================================
def build_full_freight_sop_md() -> str:
    faq = load_raw_blocks("lalamove_faq")
    out: list[str] = [
        "# SOP-TRN-001 — Quy Trình Điều Phối Chuyến Vận Tải, Tiêu Chuẩn POD & Xử Lý Khiếu Nại",
        "",
        "## PHẦN I. LUỒNG VẬN HÀNH CHUYẾN VẬN TẢI CHUẨN (FSM: TRN-01..TRN-05, E2E-01)",
        "",
        "1. **Bước 1 — Tiếp nhận hồ sơ chờ điều phối (`UNASSIGNED`):** Ngay sau khi `SAL` xác nhận đơn `TRANSPORT`, hệ thống tự động tạo hồ sơ chuyến `TRN-*` ở trạng thái `UNASSIGNED`. Điều phối viên (`DSP`) kiểm tra địa chỉ lấy/giao, người liên hệ, khối lượng hàng hóa (kg) và khung giờ cam kết.",
        "2. **Bước 2 — Phân công xe & tài xế (`UNASSIGNED → ASSIGNED`, `TRN-02`):** `DSP` lọc phương tiện `ACTIVE` có `capacity_kg >= weight_kg` và tài xế `ACTIVE` không trùng lịch `[planned_start, planned_end)` trên **bảng lịch dùng chung** giữa Vận tải và Thuê xe (`BR-07`). Trước thời điểm `PICKED_UP`, `DSP` được phép đổi xe/tài xế hoặc gỡ phân công về `UNASSIGNED` kèm lý do.",
        "3. **Bước 3 — Xác nhận nhận hàng (`ASSIGNED → PICKED_UP`, Đơn → `IN_PROGRESS`, `TRN-03`):** Khi tài xế đến điểm lấy hàng và báo kết quả kiểm tra:",
        "   - Hệ thống kiểm tra khóa vật lý (`BR-09`): chặn `PICKED_UP` nếu xe hoặc tài xế chưa hoàn tất/giải phóng khỏi công việc trước đó.",
        "   - Nếu khối lượng thực tế vượt tải trọng xe đã phân công: **KHÔNG xác nhận `PICKED_UP`**, giữ `ASSIGNED` để đổi xe đủ tải hơn.",
        "   - Khi hợp lệ: `DSP` nhập thời điểm nhận thực tế, người bàn giao, khối lượng thực tế (kg), tình trạng bao bì/niêm phong (và ghi chú sai lệch nếu có).",
        "4. **Bước 4 — Đang vận chuyển & Xử lý sự cố (`PICKED_UP → IN_TRANSIT`, `TRN-05`):** Cập nhật mốc xuất phát. Nếu phát sinh kẹt xe nghiêm trọng, hỏng xe, đổi xe dọc đường hoặc giao hàng thất bại, `DSP` mở bản ghi **Sự cố (`OPEN`)** ghi rõ loại sự cố, thời điểm, người xử lý, dự kiến khắc phục và kết quả đóng (`RESOLVED`). Nếu cần kéo dài thời gian kết thúc dự kiến gây chồng lịch booking tương lai, hệ thống hiển thị danh sách booking bị ảnh hưởng để `DSP` chủ động xử lý (không âm thầm ghi đè lịch tương lai).",
        "5. **Bước 5 — Giao hàng & Kiểm định POD (`IN_TRANSIT → DELIVERED`, `TRN-04`):** `DSP` nhập thời điểm giao thực tế (`>= thời điểm nhận hàng`), họ tên người nhận, kết quả giao và tải lên **tối thiểu 01 tệp bằng chứng POD (`PDF`/`JPG`/`PNG`, tối đa `5 MB`)** đạt chuẩn tại Phần II dưới đây.",
        "6. **Bước 6 — Hoàn tất chuyến (`DELIVERED → COMPLETED`):** Sau khi kiểm tra đã đủ POD và không còn phụ phí `PENDING` (mọi phụ phí phát sinh đã được `MGR` xử lý theo `SAL-08`), `DSP` chốt `COMPLETED`, cập nhật thời điểm giải phóng xe/tài xế thực tế. Hoàn tất vận hành độc lập với thanh toán (`BR-06`).",
        "",
        "---",
        "",
        "## PHẦN II. TIÊU CHUẨN HÌNH ẢNH XÁC MINH GIAO NHẬN HÀNG HÓA (POD — TRN-04)",
        "",
        "*(Áp dụng bắt buộc đối với tệp bằng chứng `PDF`/`JPG`/`PNG <= 5 MB` do tài xế gửi về và Điều phối viên `DSP` thẩm định tải lên hệ thống trước khi xác nhận `DELIVERED`)*",
    ]

    # Full POD rules from lalamove_faq[429:467]
    pod_lines: list[str] = [
        "\n### 1. Tiêu chuẩn hình ảnh POD hợp lệ",
        "Để được công nhận là bằng chứng giao nhận hàng hóa (POD) hợp lệ trên Cổng vận hành SmartLogi, hình ảnh hoặc bản scan biên bản phải thể hiện rõ ràng:",
        "- **Hình ảnh hàng hóa đã giao:** Chụp rõ toàn bộ các kiện/thùng/pallet hàng hóa tại khu vực có đủ ánh sáng trong hoặc ngay sau quá trình dỡ hàng.",
        "- **Hình ảnh rõ ràng về địa điểm giao hàng (Bắt buộc nhận diện được địa chỉ):**",
        "  - Số nhà, biển tên đường hoặc cổng kho/nhà máy nơi giao hàng;",
        "  - Thông tin bảng chỉ dẫn tòa nhà/khu công nghiệp hoặc sảnh giao nhận;",
        "  - Cửa kho/nhà của khách hàng (nếu là khách cá nhân) hoặc biển hiệu/logo doanh nghiệp (nếu là khách tổ chức/nhà xưởng).",
        "- **Chữ ký xác nhận trên Biên bản giao nhận (nếu giao bằng chứng từ giấy):** Bản chụp/scan rõ nét Phiếu giao hàng có đầy đủ chữ ký, họ tên người nhận, thời điểm nhận và ghi chú tình trạng hàng hóa.",
        "",
        "### 2. Danh mục hình ảnh POD KHÔNG HỢP LỆ (Điều phối viên `DSP` phải từ chối và yêu cầu chụp lại)",
        "- **Hình ảnh bị mờ, nhòe, ngược sáng hoặc quá tối** không thể nhận diện được kiện hàng hay nội dung biên bản.",
        "- **Ảnh chụp quá cận / đã phóng to** làm mất bối cảnh địa điểm giao hàng và không nhìn rõ số lượng kiện hàng.",
        "- **Hình ảnh không liên quan** (chỉ chụp mặt đường, cabin xe, không có dấu hiệu của hàng hóa thực tế được bàn giao).",
        "- **Ảnh tự chụp cá nhân (selfie)** hoặc ảnh không phục vụ mục đích xác minh hàng hóa.",
        "- **Ảnh bị che ống kính / màn hình trống / tệp lỗi định dạng** hoặc vượt quá `5 MB` / không thuộc chuẩn `PDF`, `JPG`, `PNG`.",
        "",
        "### 3. Quy tắc bảo mật riêng tư khi chụp ảnh POD",
        "- Ưu tiên chụp hàng hóa kèm địa điểm giao nhận và biên bản có chữ ký; **không bắt buộc chụp cận mặt người nhận hàng**.",
        "- Nếu có hình ảnh cá nhân người nhận trong khung hình, tài xế phải thông báo trước và được sự đồng ý của người nhận hàng.",
        "- Ảnh POD được lưu trữ bảo mật nội bộ trên hệ thống (`NFR-07`, `BR-18`) và chỉ nhân sự có phân quyền mới được tải xuống; tuyệt đối không chia sẻ lên mạng xã hội hay công khai trên trang tra cứu khách hàng.",
        "",
        "---",
        "",
        "## PHẦN III. QUY TRÌNH 4 BƯỚC TIẾP NHẬN & GIẢI QUYẾT KHIẾU NẠI VẬN TẢI",
    ]
    out.extend(pod_lines)

    # Full 4-step complaint process & statutory timeframes from lalamove_faq[697:712]
    for idx in range(697, 712):
        raw = faq[idx]["text"]
        if "Đối với dịch vụ di chuyển" in raw:
            continue
        cleaned = sanitize_brands_and_terms(raw)
        cleaned = cleaned.replace("cho mục đích di chuyển và giao hàng.", "cho các dịch vụ Vận tải hàng hóa, Cho thuê xe vận tải tự lái và Kho bãi trung chuyển của SmartLogi.")
        cleaned = cleaned.replace("thông qua chat tại mục Trợ giúp trong Hệ thống Website và Cổng vận hành.", "qua Hotline `1900-6868`, email `cskh@smartlogi.vn` hoặc trực tiếp qua nhân viên Kinh doanh (`SAL`) phụ trách đơn.")
        cleaned = cleaned.replace("thông qua chat tại mục Trợ giúp trong Ứng dụng.", "qua Hotline `1900-6868`, email `cskh@smartlogi.vn` hoặc trực tiếp qua nhân viên Kinh doanh (`SAL`) phụ trách đơn.")
        cleaned = cleaned.replace("vấn đề di chuyển hoặc giao hàng", "sự cố vận tải, thuê xe hoặc kho bãi")
        cleaned = cleaned.replace("Định nghĩa Định nghĩa quy trình xử lý khiếu nại", "### 1. Phạm vi áp dụng quy trình khiếu nại")
        cleaned = cleaned.replace("Quy trình xử lý khiếu nại Quy trình xử lý khiếu nại", "### 2. Các bước tiếp nhận và xử lý khiếu nại")
        cleaned = cleaned.replace("Quy trình xử lý khiếu nại Quy định đặc biệt đối với người dùng dễ bị tổn thương:", "### 3. Hỗ trợ ưu tiên đối với khách hàng cần hỗ trợ đặc biệt")
        cleaned = cleaned.replace("Quy trình xử lý khiếu nại Thời hiệu khiếu nại", "### 4. Thời hiệu tiếp nhận khiếu nại")
        cleaned = cleaned.replace("Quy trình xử lý khiếu nại Thời hạn giải quyết khiếu nại", "### 5. Thời hạn giải quyết khiếu nại tối đa")
        cleaned = cleaned.replace("bưu gửi", "hàng hóa vận chuyển")
        out.append(cleaned)

    return re.sub(r"\n{3,}", "\n\n", "\n\n".join(out)).strip()


# =============================================================================
# 6. FULL-LENGTH ADAPTED WAREHOUSE POLICY (POL-WHS-001)
#    Combines SRS WHS-01..06, BR-10 + sec_warehouse_services
#    + sec_warehouse_pricing (shared warehouse + utilities + 5S/PCCC/pest)
#    + FULL 6-section sec_warehouse_tips (Packaging & Prohibited Storage Guide)
# =============================================================================
def build_full_warehouse_policy_md() -> str:
    tips_blocks = load_raw_blocks("sec_warehouse_tips")

    out: list[str] = [
        "# POL-WHS-001 — Chính Sách Kho Bãi Trung Chuyển Ngắn Hạn, Hạ Tầng & Quy Chuẩn Đóng Gói",
        "",
        "## PHẦN I. PHẠM VI VẬN HÀNH KHO & ĐƠN VỊ KIỂM ĐẾM BẮT BUỘC (WHS-01..WHS-06, BR-10)",
        "",
        "### 1. Hạ tầng và Phạm vi Kho trung chuyển SmartLogi",
        "- **Địa điểm duy nhất:** Kho trung chuyển SmartLogi — **Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội** (`KHO-HN-01`, hotline kho `024-3868-9999`, CSKH `1900-6868`).",
        "- **Mô hình khai thác:** Kho chung trung chuyển ngắn hạn dành cho **hàng khô tiêu chuẩn** của khách hàng doanh nghiệp và cá nhân (phù hợp gom hàng phân phối, trung chuyển nối tuyến vận tải nội địa, lưu giữ tạm thời chờ giao nhận).",
        "- **Tiêu chuẩn hạ tầng & an toàn kho bãi:**",
        "  - Sàn kho chịu lực, trần cao thông thoáng, sân bãi rộng cho xe tải `1T`, `2T`, `5T` vào tận cửa xuất nhập hàng nhanh chóng.",
        "  - Hệ thống phòng cháy chữa cháy (PCCC) tự động đạt chuẩn quy định pháp luật; tuân thủ khoảng cách an toàn tối thiểu `0,5 m` giữa kiện hàng và hệ thống đèn chiếu sáng/nguồn nhiệt.",
        "  - Hệ thống camera giám sát an ninh và lực lượng bảo vệ trực `24/24`.",
        "  - Vận hành theo tiêu chuẩn vệ sinh kho **5S** định kỳ, thực hiện phun phòng ngừa và xử lý mối mọt, côn trùng hàng tháng.",
        "  - Hỗ trợ các dịch vụ tiện ích đi kèm theo báo giá: bốc xếp nhập/xuất hàng, kiểm đếm, phân loại, dán nhãn, quấn màng PE và cung cấp pallet tiêu chuẩn.",
        "- **Ngoài phạm vi phục vụ hiện tại:** Kho **không** cung cấp kho lạnh đông lạnh (`-10°C..10°C`), kho mát điều hòa nhiệt độ (`18°C..25°C`), kho mini tự quản chìa khóa riêng, quản lý chi tiết từng ô/kệ (`rack/bin/slot`), hay quản lý lô theo hạn sử dụng/FIFO tự động.",
        "",
        "### 2. Quy định Đơn vị kiểm đếm cố định (BR-10)",
        "- Mỗi Đơn kho đã xác nhận (`ORD-*`) khởi tạo duy nhất **01 Lô hàng (`LOT-*`)** gồm một hoặc nhiều dòng hàng.",
        "- Mỗi dòng hàng gắn cố định **01 đơn vị đếm chuẩn** từ danh mục hệ thống: **`KIEN` (Kiện)**, **`THUNG` (Thùng carton)** hoặc **`PALLET` (Pallet đã quấn màng co)**, với số lượng là **số nguyên dương**.",
        "- **Nghiêm cấm gộp và quy đổi:** Tuyệt đối không cộng gộp số lượng của các dòng hàng có đơn vị đếm khác nhau (ví dụ `60 Kiện` và `10 Pallet` phải hiển thị tách biệt, không gộp thành `70`), và không tự động quy đổi giữa Kiện, Thùng, Pallet. Khối lượng ước tính (kg) được lưu riêng phục vụ phối hợp điều xe vận tải.",
        "- **Bất biến danh mục dòng hàng:** Sau khi một dòng hàng đã phát sinh phiếu nhập/xuất xác nhận (`POSTED`), hệ thống **chặn sửa mã hàng và đơn vị đếm** của dòng hàng đó.",
        "",
        "### 3. Quy định Liên kết Xuất kho với Đơn Vận tải (WHS-04)",
        "- Nhân viên kho (`WHS`) có thể gắn Mã đơn vận tải (`ORD-*`) vào Phiếu xuất kho (`OUTBOUND`) với điều kiện bắt buộc: **(a)** Đơn vận tải thuộc **cùng Khách hàng**, **(b)** Đơn vận tải chưa ở trạng thái `CANCELLED`, và **(c)** Có điểm lấy hàng tại Kho trung chuyển SmartLogi.",
        "- Liên kết chỉ phục vụ phối hợp giao nhận giữa `WHS` và `DSP`; hai đơn giữ nguyên trạng thái vận hành và công nợ độc lập (không tự động hoàn tất lẫn nhau và không cộng chung khoản phải thu).",
        "",
        "---",
        "",
        "## PHẦN II. THAM CHIẾU PHÍ LƯU KHO & DỊCH VỤ TIỆN ÍCH KHO TRUNG CHUYỂN",
        "",
        "> **Lưu ý bắt buộc (`PUB-01`):** Các mức phí dưới đây chỉ là **mức giá tham khảo tại Kho Long Biên, không phải báo giá cam kết**. Giá lưu kho chính thức của từng lô hàng được chốt duy nhất trên Báo giá (`QUO-*`) đã phê duyệt bằng VND.",
        "",
        "| Hạng mục dịch vụ kho (Tham khảo) | Đơn vị tính tham khảo | Mức giá tham khảo (VND) | Ghi chú áp dụng |",
        "| :--- | :---: | :---: | :--- |",
        "| Lưu kho ngắn hạn hàng khô theo Pallet | Pallet / ngày | Từ 15.000 VND | Áp dụng cho hàng khô đóng pallet tiêu chuẩn |",
        "| Lưu kho ngắn hạn theo Thùng / Kiện | Thùng hoặc Kiện / ngày | Theo báo giá lô | Phụ thuộc kích thước, tải trọng và thời gian lưu dự kiến |",
        "| Bốc xếp nhập/xuất hàng xe tải | Lô / chuyến | Từ 50.000 VND/m³ hoặc trọn gói lô | Thống nhất trước trong báo giá `QUO-*` |",
        "| Quấn màng PE gia cố pallet | Pallet / lần | Theo báo giá / miễn phí gói lô | Đã bao gồm vật tư màng PE công nghiệp |",
        "| Thuê pallet kê hàng ngắn hạn | Pallet | 10.000 – 20.000 VND/pallet | Miễn phí đối với các lô có gói lưu kho trọn gói |",
        "| Kiểm đếm, phân loại, dán nhãn theo yêu cầu | Lô hàng | Thỏa thuận trên báo giá | Ghi rõ quy cách tại mô tả lô hàng |",
        "",
        "---",
        "",
        "## PHẦN III. QUY CHUẨN ĐÓNG GÓI, BẢO QUẢN HÀNG HÓA & HÀNG CẤM LƯU KHO",
        "",
        "Đóng gói hàng hóa đúng quy cách ngay từ trước khi nhập kho là yêu cầu bắt buộc giúp rút ngắn thời gian kiểm đếm, bảo vệ nguyên vẹn kiện hàng trong suốt thời gian lưu trung chuyển và phòng ngừa rủi ro hư hỏng hoặc côn trùng.",
        "Khách hàng nên sử dụng vật liệu đóng gói đạt chuẩn như xốp nổ, màng PE, thùng carton cứng đa lớp kết hợp chèn lót chống sốc trước khi bàn giao nhập kho tại Kho Long Biên.",
    ]

    # Full 6-section warehousing packaging & prohibited goods guide from sec_warehouse_tips!
    for b in tips_blocks:
        txt = b["text"]
        # Skip breadcrumbs, meta, author, related posts, and sidebar
        if any(skip in txt for skip in (
            "You are here", "Home", "Kinh nghiệm lưu kho", "Mẹo hay nên biết",
            "Các nội dung chính", "Toggle", "5/5 -", "Author:", "Related posts",
            "Thủ Tục Mở Kho", "Bạn cần hỗ trợ", "Nếu bạn cần hỗ trợ",
            "Các dịch vụ của chúng tôi", "Cho thuê kho", "Dịch vụ lưu trữ",
            "Dịch vụ cho thuê", "Dịch Vụ Cho Thuê", "Fanpage", "SEC Warehouse",
            "ra vào kho bất cứ lúc nào", "dịch vụ cho thuê kho tự quản",
            "cam kết dịch vụ cho thuê kho lưu trữ",
            "Đóng gói đồ đạc của bạn một cách an toàn", "Hãy sử dụng các vật liệu đóng gói",
            "Dưới đây là một số mẹo hữu ích",
        )):
            continue
        cleaned = sanitize_brands_and_terms(txt)
        if "NHỮNG ĐỒ ĐẠC KHÔNG" in cleaned:
            out.append("\n### 6. Danh mục hàng hóa TUYỆT ĐỐI KHÔNG TIẾP NHẬN lưu kho")
            continue
        if "Chỉ nên lưu kho thực phẩm ở kho mát" in cleaned or "thực phẩm" in cleaned and "cháy nổ" in cleaned:
            out.append(
                "Kho trung chuyển SmartLogi chỉ tiếp nhận **hàng khô tiêu chuẩn** và từ chối tuyệt đối mọi mặt hàng sau:\n"
                "- **Thực phẩm tươi sống, thực phẩm đông lạnh, dược phẩm/hóa mỹ phẩm yêu cầu kho lạnh hoặc kho mát kiểm soát nhiệt độ** (do Kho Long Biên là kho khô trung chuyển ngắn hạn, không có hệ thống kho lạnh/kho mát).\n"
                "- **Hàng hóa nguy hiểm, dễ cháy nổ, chất độc hại hoặc gây ô nhiễm môi trường:** xăng dầu, bình gas, pháo, hóa chất ăn mòn, dung môi dễ cháy, chất clo, chất phóng xạ.\n"
                "- **Hàng hóa vi phạm pháp luật, hàng cấm lưu thông, hàng giả, hàng không rõ nguồn gốc xuất xứ** hoặc vũ khí/chất cấm.\n"
                "- **Động vật sống, xác động vật, hàng nặng mùi hoặc dễ thu hút dịch hại/côn trùng** làm ảnh hưởng đến các lô hàng khác trong kho chung.\n"
                "- **Tiền mặt, vàng bạc, đá quý, giấy tờ có giá** hoặc tài sản đặc biệt quý hiếm không thuộc diện lưu kho hàng hóa thương mại."
            )
            continue
        if b["tag"] == "h2":
            out.append(f"\n### {cleaned}\n")
        else:
            out.append(_fmt_block(b["tag"], cleaned))

    return re.sub(r"\n{3,}", "\n\n", "\n\n".join(out)).strip()


# =============================================================================
# 7. FULL-LENGTH ADAPTED PUBLIC & FREIGHT FAQS (FAQ-PUB-001 & FAQ-TRN-001)
#    Real Q&A topics drawn from lalamove_faq (Enterprise + Personal Delivery)
#    with every single answer rewritten cleanly for SmartLogi SRS!
# =============================================================================
def build_full_public_faq_md() -> str:
    return """# FAQ-PUB-001 — Câu Hỏi Thường Gặp Về Website, Gửi Yêu Cầu & Tra Cứu Hồ Sơ

> **Lưu ý hiệu lực (`POL-COM-003`):** Tài liệu FAQ chỉ dùng để hỗ trợ giải đáp thông tin chung cho khách truy cập; **tuyệt đối không thay thế các Chính sách `ACTIVE`** và không dùng để suy diễn giá chốt, lịch xe còn trống hay tồn kho thực tế.

## Nhóm 1. Giới thiệu dịch vụ & Khách hàng Doanh nghiệp / Cá nhân

### 1. SmartLogi cung cấp những dịch vụ nào và hoạt động ở khu vực nào?
Công ty TNHH Vận Tải & Kho Bãi SmartLogi trực tiếp vận hành **01 đội xe vận tải nội địa** (`1 tấn`, `2 tấn`, `5 tấn`) và **01 kho trung chuyển ngắn hạn** tại Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội. Công ty cung cấp 03 nhóm dịch vụ cốt lõi cho cả khách hàng cá nhân và doanh nghiệp: **(1) Vận tải hàng hóa nội địa nguyên chuyến**, **(2) Cho thuê xe vận tải tự lái (không kèm tài xế)**, và **(3) Kho bãi trung chuyển ngắn hạn**.

### 2. SmartLogi có phục vụ khách hàng doanh nghiệp với nhu cầu thường xuyên hoặc hàng cồng kềnh không?
Có. Chúng tôi phục vụ đầy đủ doanh nghiệp thuộc các ngành sản xuất, phân phối, thiết bị công nghiệp, vật liệu, nội thất và hàng tiêu dùng khô. Doanh nghiệp không cần đầu tư đội xe hay kho bãi cố định, giúp tối ưu chi phí vận hành và quản lý minh bạch từng đơn dịch vụ theo báo giá chính thức bằng VND.

### 3. Tôi có cần đăng ký tài khoản hay tải ứng dụng di động để đặt dịch vụ không?
**Không.** Khách hàng không cần tạo tài khoản và không cần cài đặt ứng dụng di động. Bạn chỉ cần điền biểu mẫu yêu cầu dịch vụ trực tiếp trên Website công khai (`PUB-02`) hoặc gọi Hotline `1900-6868`. Mọi thông tin hồ sơ đều được theo dõi trực tuyến bằng **Mã hồ sơ** và **Token tra cứu bảo mật**.

### 4. Thời gian làm việc của Tổng đài chăm sóc khách hàng và bộ phận Kinh doanh là khi nào?
- **Thứ Hai – Thứ Bảy:** 07:30 – 20:00 (giờ Việt Nam `Asia/Ho_Chi_Minh`).
- **Chủ Nhật và Ngày lễ:** 08:30 – 17:30.
- **Website công khai** tiếp nhận yêu cầu trực tuyến và cho phép tra cứu tiến độ **24/7**.
- **Hotline hỗ trợ:** `1900-6868` | **Email:** `cskh@smartlogi.vn`.

## Nhóm 2. Gửi yêu cầu dịch vụ & Báo giá chính thức

### 5. Làm thế nào để gửi yêu cầu báo giá trực tuyến trên Website?
Bạn truy cập trang **Gửi yêu cầu dịch vụ**, chọn một trong ba loại dịch vụ (`Vận tải hàng hóa`, `Cho thuê xe tự lái`, `Kho bãi trung chuyển`), nhập thông tin liên hệ (tên cá nhân/tổ chức, người liên hệ, số điện thoại 8–15 chữ số, email tùy chọn), nhập chi tiết nhu cầu theo dịch vụ, tích chọn **xác nhận đồng ý Chính sách bảo vệ thông tin khách hàng (`POL-COM-001`)** và bấm gửi.

### 6. Sau khi gửi yêu cầu thành công trên Website, xe hoặc diện tích kho đã được giữ cho tôi chưa?
**Chưa.** Việc nhận Mã yêu cầu (`REQ-*`) và Token tra cứu chỉ xác nhận SmartLogi đã tiếp nhận nhu cầu để nhân viên Kinh doanh (`SAL`) liên hệ tư vấn và báo giá. Xe vận tải/thuê tự lái chỉ được giữ lịch chính thức sau khi bạn chấp thuận Báo giá (`QUO-*`), hệ thống xác nhận Đơn dịch vụ (`ORD-*`) và bộ phận Điều phối (`DSP`) thực hiện giữ xe trên lịch dùng chung.

### 7. Bảng giá hiển thị trên các trang giới thiệu dịch vụ có phải là giá thanh toán cuối cùng không?
**Không.** Mọi mức giá niêm yết trên Website công khai chỉ mang tính **tham khảo định hướng**, không phải báo giá cam kết. Giá chính thức được thể hiện duy nhất trên **Báo giá (`QUO-*`)** (có phiên bản rõ ràng và ngày hết hiệu lực đến `23:59:59 Asia/Ho_Chi_Minh`) do nhân viên Kinh doanh (`SAL`) phát hành.

### 8. Số lượng yêu cầu dịch vụ tối đa tôi có thể gửi là bao nhiêu?
Khách hàng không bị giới hạn tổng số đơn hàng sử dụng trong tháng. Riêng trên biểu mẫu công khai của Website, để chống gửi tin rác tự động (`NFR-12`), hệ thống áp dụng giới hạn **tối đa 05 yêu cầu mới trên mỗi địa chỉ IP trong vòng 10 phút**. Nếu doanh nghiệp cần đặt nhiều chuyến cùng lúc, vui lòng liên hệ trực tiếp Hotline `1900-6868` để nhân viên Kinh doanh (`SAL`) tiếp nhận nhanh.

### 9. Tôi có thể chỉnh sửa hoặc hủy yêu cầu / đơn dịch vụ như thế nào?
- **Khi yêu cầu mới gửi hoặc đang báo giá:** Bạn chỉ cần trao đổi với nhân viên Kinh doanh (`SAL`) phụ trách để cập nhật nhu cầu và phát hành phiên bản báo giá mới (bản cũ tự động chuyển `SUPERSEDED`).
- **Khi đơn đã xác nhận (`CONFIRMED`):** Việc điều chỉnh hoặc yêu cầu hủy đơn phải liên hệ Hotline `1900-6868`. Đơn chỉ được hủy khi **chưa bắt đầu thực hiện vận hành**, tổng tiền đã thu hiệu lực bằng `0`, không còn phụ phí `PENDING`/`APPROVED` và được **Quản lý (`MGR`)** xác nhận theo `BR-15`.

## Nhóm 3. Tra cứu tiến độ công khai & Bảo mật thông tin

### 10. Làm thế nào để kiểm tra trạng thái yêu cầu hoặc đơn dịch vụ của tôi?
Bạn vào mục **Tra cứu tiến độ** trên Website công khai và nhập đồng thời **Mã hồ sơ** (`REQ-*` hoặc `ORD-*`) cùng **Token tra cứu** đã được cấp. Hệ thống trả về trạng thái công khai hiện tại, loại dịch vụ và các mốc thời gian vận hành thực tế đã được nhân sự công ty xác nhận.

### 11. Tại sao trang tra cứu không hiển thị bản đồ GPS vị trí xe chạy theo thời gian thực?
Theo tiêu chuẩn minh bạch dữ liệu của SmartLogi (`PUB-04`, `BR-18`), trang tra cứu công khai **chỉ hiển thị các mốc sự kiện vận hành thực tế** đã được nhân viên Điều phối hoặc Kho xác nhận trên hệ thống (ví dụ: đã phân xe, đã nhận hàng, đang vận chuyển, đã giao hàng, đã nhập/xuất kho, hoàn tất). Hệ thống không hiển thị định vị GPS thời gian thực hay dữ liệu mô phỏng.

### 12. Tôi có thể chia sẻ tiến độ đơn hàng cho người nhận hàng hoặc đồng nghiệp không?
Trang tra cứu yêu cầu đồng thời Mã hồ sơ và Token tra cứu. Bạn chỉ nên chia sẻ Token cho người nhận hàng hoặc đồng nghiệp có thẩm quyền cần theo dõi tiến độ, và không đăng công khai Token lên mạng xã hội. Trang tra cứu luôn tuân thủ nguyên tắc ẩn dữ liệu nội bộ (`BR-18`): không hiển thị công nợ, giá vốn hay ghi chú nội bộ.

### 13. Tôi phải làm gì nếu làm mất Token tra cứu hoặc nhập sai nhiều lần?
- Nếu làm mất Token, vui lòng gọi **Hotline `1900-6868`**. Nhân viên Kinh doanh (`SAL`) sẽ xác minh thủ công thông tin người liên hệ, **thu hồi ngay Token cũ** và cấp lại Token mới (hiển thị 01 lần).
- Để chống hành vi dò mã trái phép, nếu nhập sai Mã/Token vượt quá **10 lần trong 15 phút**, chức năng tra cứu từ địa chỉ IP đó sẽ tạm khóa trong 15 phút (việc xem các trang giới thiệu dịch vụ khác vẫn hoạt động bình thường).

## Nhóm 4. Thanh toán, Chứng từ & Hóa đơn GTGT

### 14. SmartLogi chấp nhận những phương thức thanh toán nào?
Hiện tại khách hàng thanh toán bằng **Chuyển khoản ngân hàng (`BANK_TRANSFER`)** vào tài khoản công ty ghi trên Báo giá hoặc **Tiền mặt (`CASH`)** có chứng từ xác nhận. Hệ thống **không** thu hộ COD, không thanh toán qua ví điện tử/thẻ trực tuyến tự động trên website.

### 15. Công ty có xuất hóa đơn GTGT (VAT) cho khách hàng doanh nghiệp và cá nhân không?
Có. Báo giá và hệ thống theo dõi công nợ vận hành quản lý theo giá cuối cùng bằng VND (`BR-03`). Khi khách hàng có nhu cầu xuất hóa đơn GTGT hợp pháp theo quy định thuế Việt Nam, vui lòng cung cấp thông tin xuất hóa đơn (tên đơn vị, mã số thuế, địa chỉ, email nhận hóa đơn) cho nhân viên Kinh doanh (`SAL`) hoặc bộ phận Kế toán để phát hành hóa đơn điện tử theo quy trình kế toán – hóa đơn riêng của công ty.

### 16. Tôi có thể nhận bản PDF Báo giá hoặc xác nhận chứng từ đơn hàng không?
Có. Mỗi phiên bản Báo giá chính thức (`QUO-*`) đều được xuất file **PDF** chuẩn do nhân viên Kinh doanh gửi trực tiếp cho bạn qua email hoặc kênh liên hệ đã đăng ký. Sau khi giao hàng hoặc hoàn tất thanh toán, bạn có thể yêu cầu nhân viên phụ trách cung cấp xác nhận đối chiếu chứng từ hợp lệ.""".strip()


def build_full_freight_faq_md() -> str:
    return """# FAQ-TRN-001 — Câu Hỏi Thường Gặp Về Dịch Vụ Vận Tải Hàng Hóa Nội Địa

> **Lưu ý hiệu lực (`POL-COM-003`):** FAQ này giải đáp các thắc mắc phổ biến về dịch vụ Vận tải (`TRANSPORT`). Mọi ràng buộc pháp lý, giới hạn tải trọng, phụ phí và bồi thường được áp dụng theo chính sách `ACTIVE` (`POL-TRN-001 v2.0`, `POL-SAL-001`, `POL-SAL-002`).

### 1. Đội xe vận tải của SmartLogi gồm những loại tải trọng và kích thước nào?
SmartLogi khai thác 03 nhóm phương tiện vận tải hàng khô nội địa tiêu chuẩn:
- **Xe tải Van 1 tấn (`VAN_1T`):** Tải trọng tối đa `1.000 kg`, thùng khoảng `210 × 130 × 130 cm` (~4 CBM), linh hoạt giao hàng nội thành Hà Nội.
- **Xe tải thùng kín 2 tấn (`TRUCK_2T`):** Tải trọng tối đa `2.000 kg`, thùng khoảng `400 × 170 × 170 cm` (~10 CBM), chống mưa nắng tốt cho hàng tiêu dùng, điện tử, thiết bị.
- **Xe tải 5 tấn (`TRUCK_5T`):** Tải trọng tối đa `5.000 kg`, thùng khoảng `600 × 220 × 220 cm` (~29 CBM), chuyên chở hàng pallet, vật tư công nghiệp tuyến tỉnh.

### 2. Xe tải thùng kín và xe tải thùng bạt khác nhau như thế nào?
- **Xe tải thùng kín:** Thùng chế tạo khép kín bằng hợp kim/composite giúp bảo vệ hàng hóa tối ưu trước mưa nắng, bụi bẩn và hỗ trợ kẹp chì niêm phong an toàn cho hàng điện tử, hàng tiêu dùng, thiết bị đóng thùng.
- **Xe tải thùng bạt (mui bạt):** Có khung phủ bạt linh hoạt, thuận tiện bốc xếp hàng có chiều cao tương đối lớn hoặc bốc hàng từ hông xe bằng xe nâng (tùy dòng xe khả dụng của đội xe khi tư vấn).

### 3. Một đơn vận tải có thể giao nhiều địa điểm dừng khác nhau hoặc ghép hàng lẻ không?
**Không.** Trong phạm vi dịch vụ chuẩn hiện tại, mỗi Đơn vận tải tương ứng **01 chuyến nguyên xe gồm 01 điểm lấy hàng và 01 điểm giao hàng**. Nếu khách hàng cần vận chuyển tới nhiều địa điểm nhận hàng khác nhau, vui lòng gửi yêu cầu tách thành từng đơn/chuyến riêng biệt để bảo đảm lịch xe và chứng từ giao nhận (POD) minh bạch.

### 4. Những loại hàng hóa nào SmartLogi từ chối vận chuyển?
Công ty tuyệt đối từ chối vận chuyển: tiền mặt/vàng bạc/đá quý, chất ma túy/tiền chất, vũ khí/đạn dược, vật liệu dễ cháy nổ/hóa chất độc hại/phóng xạ, động vật sống/vật nuôi/xác động vật, hàng lậu/hàng cấm lưu thông, hàng kinh doanh có điều kiện không có hóa đơn chứng từ hợp pháp, hàng cần bảo quản nhiệt độ đông lạnh/mát, và không nhận chở hành khách theo xe.

### 5. Điều gì xảy ra nếu khối lượng hàng thực tế tại điểm nhận nặng hơn khối lượng khai báo ban đầu?
Khi đến điểm nhận hàng, nếu khối lượng thực tế vượt quá tải trọng cho phép của xe đã phân công (ví dụ hàng thực tế `1.400 kg` nhưng đặt xe `VAN_1T`), tài xế và Điều phối viên (`DSP`) **tuyệt đối không xếp quá tải và không xác nhận nhận hàng (`PICKED_UP`)** để bảo đảm an toàn giao thông. Bộ phận Điều phối sẽ giữ đơn ở trạng thái `ASSIGNED`, phối hợp Kinh doanh (`SAL`) tư vấn đổi sang phương tiện tải trọng lớn hơn phù hợp (như `TRUCK_2T`).

### 6. Cước vận tải được xác định dựa trên những yếu tố nào?
Báo giá vận tải chính thức (`QUO-*`) được nhân viên Kinh doanh tính toán minh bạch dựa trên: loại tải trọng xe phù hợp (`1T`/`2T`/`5T`), khoảng cách giữa điểm lấy và điểm giao, tính chất hàng hóa, yêu cầu bốc xếp/phụ xe (nếu có), thời điểm giao nhận (khung giờ cấm tải) và các chi phí tuyến đường dự kiến (cầu đường/BOT/bến bãi).

### 7. Phí chờ là gì và được áp dụng khi nào?
**Phí chờ** là khoản phụ phí phát sinh khi xe đã có mặt đúng hẹn tại điểm lấy hoặc điểm giao nhưng phải chờ bàn giao hàng vượt quá thời gian chờ miễn phí tiêu chuẩn (**30 – 45 phút**, không tính thời gian bốc xếp đã thỏa thuận). Mọi khoản phí chờ quá giờ đều phải có bằng chứng thời gian thực tế, được lập Đề nghị phụ phí (`SAL-08`) và chỉ được cộng vào đơn khi **Quản lý (`MGR`) phê duyệt**.

### 8. Tại sao có thể phát sinh phí cầu đường (BOT), phí gửi xe/bến bãi?
Trừ trường hợp Báo giá đã ghi rõ trọn gói bao gồm cầu đường, các khoản vé trạm thu phí BOT, phí qua phà hoặc phí gửi xe/vào bãi theo yêu cầu vào sâu khu công nghiệp/tòa nhà sẽ được hạch toán theo chứng từ thực tế (ảnh chụp vé thu phí giấy hoặc điện tử) thông qua quy trình Đề nghị phụ phí được `MGR` phê duyệt (`POL-SAL-002`).

### 9. Tôi muốn tài xế hỗ trợ bốc xếp hàng hóa lên/xuống xe thì quy định ra sao?
- **Đơn không đặt gói bốc xếp:** Tài xế hỗ trợ tiếp nhận và sắp xếp hàng trong thùng xe tại vị trí đuôi xe (`<= 0,5 m`); Khách hàng chủ động di chuyển hàng lên/xuống thùng xe.
- **Đơn có đặt dịch vụ bốc xếp / phụ xe:** SmartLogi áp dụng 09 cấp độ bốc xếp rõ ràng (tại đuôi xe, cách 20 m, lên 1 lầu, cách 50 m, có hoặc không có phụ xe, ngưỡng 30 kg/kiện hoặc 60 kg/kiện theo `POL-TRN-001` Phần III).
- Công ty **không** bao gồm dịch vụ tháo lắp kỹ thuật (tủ, điều hòa, máy móc công nghiệp) hay cung cấp sẵn thùng carton/vật tư đóng gói nếu chưa thỏa thuận trước trên báo giá.

### 10. Tại sao tài xế báo cần thu thêm phụ phí tại hiện trường? Tôi cần xử lý thế nào?
Khách hàng **chỉ thanh toán đúng tổng phải thu ghi trên Báo giá đã chốt cộng các phụ phí đã được Quản lý (`MGR`) phê duyệt**. Tài xế đội xe SmartLogi không được tự ý ép buộc hay tự thu thêm tiền mặt không qua quy trình phê duyệt. Nếu có yêu cầu phát sinh (chờ quá giờ, tăng phạm vi bốc xếp, vé bến bãi), vui lòng liên hệ **Hotline `1900-6868`** để xác nhận minh bạch qua hệ thống `SAL-08`.

### 11. Các trạng thái của một chuyến vận tải có ý nghĩa gì?
- **`UNASSIGNED`:** Đơn đã xác nhận, đang chờ Điều phối phân công xe và tài xế.
- **`ASSIGNED`:** Đã phân công phương tiện đủ tải và tài xế trên bảng lịch dùng chung.
- **`PICKED_UP`:** Đã hoàn tất kiểm tra và nhận hàng tại điểm lấy (đơn chuyển sang `IN_PROGRESS`).
- **`IN_TRANSIT`:** Xe đang trên hành trình vận chuyển tới điểm giao.
- **`DELIVERED`:** Đã giao hàng cho người nhận và lưu đầy đủ tệp chứng từ giao nhận POD (`PDF/JPG/PNG <= 5 MB`).
- **`COMPLETED`:** Đã hoàn tất toàn bộ chuyến hàng và giải phóng phương tiện/tài xế.

### 12. Nếu người nhận không nghe máy hoặc gặp sự cố trên đường thì SmartLogi xử lý ra sao?
- Tài xế bắt buộc liên hệ người nhận tối thiểu **03 cuộc gọi trong 15 phút**; nếu không liên lạc được sẽ báo ngay cho Điều phối viên (`DSP`) để liên hệ trực tiếp Người gửi/Khách hàng và mở bản ghi **Sự cố (`TRN-05`)** theo dõi xử lý.
- Trường hợp không thể giao hàng trong ngày, hàng có thể được đưa về bảo quản tạm tại **Kho trung chuyển Long Biên** theo thỏa thuận giữa hai bên.

### 13. Bằng chứng giao hàng (POD) gồm những gì và làm sao gửi khiếu nại nếu hàng bị hư hỏng/thất lạc?
- Mọi chuyến hàng giao thành công đều bắt buộc có tệp **POD** (`PDF/JPG/PNG <= 5 MB`) chụp rõ kiện hàng, địa chỉ/số nhà hoặc biên bản có chữ ký người nhận.
- Nếu hàng hóa bị hư hỏng hoặc thất lạc, Khách hàng vui lòng giữ nguyên hiện trạng/hình ảnh, hóa đơn chứng từ chứng minh giá trị hàng và liên hệ ngay **Hotline `1900-6868`** hoặc `cskh@smartlogi.vn`. Bộ phận CSKH phản hồi tính hợp lệ trong **03 ngày làm việc** và thông báo kết quả xử lý trong **10 – 15 ngày làm việc** theo `SOP-TRN-001`.""".strip()


# =============================================================================
# 8. AUTOMATED SRS COMPLIANCE & BRAND-LEAK AUDITOR
# =============================================================================
FORBIDDEN_BRAND_PATTERNS: list[tuple[str, str]] = [
    ("lalamove", r"(?i)\blalamove\b"),
    ("lalapoints", r"(?i)\blalapoints\b"),
    ("ahamove", r"(?i)\bahamove\b"),
    ("ahahub", r"(?i)\bahahub\b"),
    ("sec_warehouse", r"(?i)sec[\s\-]?warehouse"),
    ("saigon_express", r"(?i)saigon\s+express"),
    ("giao_hang_nhanh", r"(?i)giao\s+hàng\s+nhanh"),
    ("ghn_abbrev", r"\bGHN\b|\bGNH\b"),
    ("viettel_post", r"(?i)viettel\s*post"),
    ("mioto", r"(?i)\bmioto\b"),
    ("boxme", r"(?i)\bboxme\b"),
    ("smartlog", r"(?i)\bsmartlog\b"),
    ("momo_wallet", r"(?i)\bmomo\b"),
    ("third_party_phone", r"1900\s*54\s*54\s*11|0901\s*86\s*87\s*86|0901\s*868\s*786"),
    ("third_party_email", r"(?i)dpo\.vn@lalamove\.com"),
    ("foreign_data_hub", r"(?i)hồng\s+kông|hong\s+kong|singapore|philippines"),
    ("wrong_branch_geo", r"(?i)kcx\s+tân\s+thuận|kcn\s+tân\s+bình|thủ\s+đức|quận\s+12"),
    ("source_typo_junk", r"djfdfdfdfsdd|bangladesh|entregando\s+cuidado|select\s+location"),
]

# Context-checked SRS guardrails: these phrases must NEVER appear as affirmative features
# (they are only permitted when negated, e.g. "không hỗ trợ COD", "không có kho lạnh", "không mặc nhiên lưu bản sao CCCD")
SENSITIVE_NEGATION_CHECKS: list[tuple[str, str]] = [
    ("cod_mention", r"(?i)\bCOD\b"),
    ("cold_storage_mention", r"(?i)kho\s+lạnh"),
    ("auto_late_penalty", r"(?i)tự\s+động\s+tính\s+(?:tiền\s+)?phạt"),
    ("e_wallet_mention", r"(?i)ví\s+điện\s+tử"),
    ("tip_mention", r"(?i)tiền\s+tip"),
]


def audit_documents(docs: list[dict]) -> dict:
    """Runs automated brand-leak & SRS-compliance audit over all generated documents."""
    brand_leaks: list[dict] = []
    negation_warnings: list[dict] = []
    doc_stats: list[dict] = []

    total_chars = 0
    total_words = 0

    for d in docs:
        md = d["content_md"]
        chars = len(md)
        words = len(md.split())
        total_chars += chars
        total_words += words

        doc_leaks: list[str] = []
        for label, pat in FORBIDDEN_BRAND_PATTERNS:
            m = re.search(pat, md)
            if m:
                snippet = md[max(0, m.start() - 40): min(len(md), m.end() + 40)].replace("\n", " ")
                doc_leaks.append(f"{label}: ...{snippet}...")
                brand_leaks.append({
                    "doc_code": d["doc_code"],
                    "doc_version": d["doc_version"],
                    "rule": label,
                    "snippet": snippet,
                })

        # Check negation context for sensitive SRS out-of-scope terms (skip SUPERSEDED historical warnings)
        if d["status"] == "ACTIVE":
            for label, pat in SENSITIVE_NEGATION_CHECKS:
                for m in re.finditer(pat, md):
                    window = md[max(0, m.start() - 150): min(len(md), m.end() + 150)].lower()
                    negators = ("không", "chưa", "cấm", "từ chối", "ngoài phạm vi", "bỏ", "tuyệt đối", "loại bỏ")
                    if not any(neg in window for neg in negators):
                        negation_warnings.append({
                            "doc_code": d["doc_code"],
                            "doc_version": d["doc_version"],
                            "rule": label,
                            "snippet": window.replace("\n", " "),
                        })

        doc_stats.append({
            "doc_code": d["doc_code"],
            "doc_version": d["doc_version"],
            "doc_type": d["doc_type"],
            "status": d["status"],
            "visibility": d["visibility"],
            "title": d["title"],
            "char_count": chars,
            "word_count": words,
            "reference_source_count": len(d.get("reference_sources", [])),
            "brand_leaks": doc_leaks,
        })

    return {
        "total_documents": len(docs),
        "active_documents": sum(1 for d in docs if d["status"] == "ACTIVE"),
        "superseded_documents": sum(1 for d in docs if d["status"] == "SUPERSEDED"),
        "public_documents": sum(1 for d in docs if d["visibility"] == "PUBLIC"),
        "internal_documents": sum(1 for d in docs if d["visibility"] == "INTERNAL"),
        "total_characters": total_chars,
        "total_words": total_words,
        "brand_leak_count": len(brand_leaks),
        "brand_leaks": brand_leaks,
        "srs_negation_warning_count": len(negation_warnings),
        "srs_negation_warnings": negation_warnings,
        "passed_all_checks": len(brand_leaks) == 0 and len(negation_warnings) == 0,
        "documents": doc_stats,
    }
