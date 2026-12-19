# -*- coding: utf-8 -*-
"""
Full-Length SRS-Aligned Knowledge Base Builder, Compliance Auditor & DB/CMS Syncer.

Transforms ALL openly crawled Vietnamese logistics, truck-loading, surcharge,
privacy, terms, FAQ, and warehousing texts (WITHOUT shortening them) together with
Vietnamese legal templates (Bộ luật Dân sự 2015 / Luật Đường bộ / Thông tư 200/2014/TT-BTC)
into the complete 39-document Business Knowledge Base (34 ACTIVE + 5 SUPERSEDED)
matching EVERY document code in Stage 1_ SRS (files 00..08), with strict automated
verification against BR-01..BR-18, NFR-01..NFR-12, and zero third-party brand leaks.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
SCRIPTS_DIR = ROOT_DIR / "scripts"
BACKEND_DIR = ROOT_DIR / "backend"
for p in (str(SCRIPTS_DIR), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from srs_text_adapters import (  # noqa: E402
    audit_documents,
    build_full_freight_faq_md,
    build_full_freight_policy_md,
    build_full_freight_sop_md,
    build_full_privacy_policy_md,
    build_full_public_faq_md,
    build_full_surcharges_and_cancel_policy_md,
    build_full_terms_and_sales_policy_md,
    build_full_warehouse_policy_md,
)

RAW_DIR = ROOT_DIR / "data" / "raw_crawled_references"
KB_DIR = ROOT_DIR / "data" / "knowledge_base"
MD_DIR = KB_DIR / "markdown"
MD_DIR.mkdir(parents=True, exist_ok=True)


def _load_crawl_provenance() -> dict[str, dict]:
    summary_path = RAW_DIR / "crawl_summary.json"
    if not summary_path.exists():
        return {}
    data = json.loads(summary_path.read_text(encoding="utf-8"))
    return {r["id"]: r for r in data.get("results", [])}


def build_documents() -> list[dict]:
    crawl_map = _load_crawl_provenance()

    def _ref(*ids: str, extra: list[str] | None = None) -> list[str]:
        refs: list[str] = []
        for i in ids:
            r = crawl_map.get(i)
            if r:
                refs.append(f"{r['provider']} ({r['url']}) [{r['outcome']}, {r.get('char_count', 0)} chars]")
        if extra:
            refs.extend(extra)
        return refs

    docs = [
        # =====================================================================
        # 00_Overall_SRS — COMMON DOCS (5 records: 4 ACTIVE + 1 SUPERSEDED)
        # =====================================================================
        {
            "doc_code": "ORG-COM-001", "doc_version": "1.0", "doc_type": "ORG",
            "title": "Hồ sơ công ty và danh mục ba dịch vụ — SmartLogi",
            "status": "ACTIVE", "visibility": "PUBLIC",
            "allowed_roles": ["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"],
            "applies_to": "PUB-01, Toàn hệ thống",
            "reference_sources": _ref("lalamove_terms", "sec_warehouse_services"),
            "srs_adaptation_notes": "Giới hạn đúng 01 công ty, 01 đội xe nội địa (1T/2T/5T), 01 kho trung chuyển Long Biên Hà Nội, giao dịch VND, múi giờ Asia/Ho_Chi_Minh.",
            "content_md": """# ORG-COM-001 — Hồ Sơ Công Ty TNHH Vận Tải & Kho Bãi SmartLogi

## 1. Thông tin pháp nhân và Phạm vi vận hành
- **Tên đầy đủ:** Công ty TNHH Vận Tải & Kho Bãi SmartLogi (**SmartLogi**).
- **Trụ sở vận hành & Kho bãi trung chuyển:** Lô CN2, KCN Sài Đồng B, Quận Long Biên, Thành phố Hà Nội (`KHO-HN-01`).
- **Kênh liên hệ chính thức:** Hotline CSKH `1900-6868` | Hotline Kho `024-3868-9999` | Email `cskh@smartlogi.vn`.
- **Phạm vi mô hình:** Doanh nghiệp vận hành tập trung theo mô hình **01 công ty — 01 đội xe vận tải nội địa — 01 kho bãi trung chuyển ngắn hạn**. Toàn bộ giao dịch thương mại và theo dõi công nợ tính bằng **Đồng Việt Nam (VND)**; toàn bộ mốc thời gian vận hành và hiệu lực báo giá tuân theo múi giờ chuẩn **`Asia/Ho_Chi_Minh`**.

## 2. Danh mục ba nhóm dịch vụ cốt lõi
1. **Vận tải hàng hóa nội địa (`TRANSPORT`):**
   - Vận chuyển hàng khô nguyên chuyến theo lộ trình cố định **01 điểm lấy hàng — 01 điểm giao hàng** tại Hà Nội và tuyến liên tỉnh toàn quốc.
   - Do tài xế thuộc biên chế đội xe của công ty trực tiếp điều khiển với 03 nhóm phương tiện tiêu chuẩn: Xe tải Van 1 tấn (`VAN_1T`), Xe tải thùng kín 2 tấn (`TRUCK_2T`) và Xe tải 5 tấn (`TRUCK_5T`).
   - Kiểm soát minh bạch qua các mốc thực tế (`ASSIGNED → PICKED_UP → IN_TRANSIT → DELIVERED → COMPLETED`) và tệp bằng chứng giao nhận điện tử POD (`PDF`/`JPG`/`PNG <= 5 MB`).
2. **Cho thuê xe vận tải tự lái (`RENTAL`):**
   - Cung cấp phương tiện vận tải **không kèm tài xế** cho cá nhân/doanh nghiệp theo khung thời gian đặt trước nửa mở `[bắt đầu, kết thúc)`.
   - Quản lý lịch giữ xe trên cùng nguồn dữ liệu dùng chung với phân hệ Vận tải (`BR-07`) và đối chiếu tình trạng phương tiện chặt chẽ bằng **Biên bản bàn giao (`RNT-03`)** và **Biên bản nhận lại xe độc lập (`RNT-04`)** (số công-tơ-mét, mức nhiên liệu, ngoại quan, phụ kiện kèm ảnh/PDF).
3. **Kho bãi trung chuyển ngắn hạn (`WAREHOUSE`):**
   - Lưu giữ hàng khô tiêu chuẩn ngắn hạn tại Kho Long Biên theo từng **Lô hàng (`LOT-*`)** và từng dòng hàng gắn cố định đơn vị kiểm đếm (`KIEN` — Kiện, `THUNG` — Thùng, `PALLET` — Pallet).
   - Hỗ trợ nhập kho nhiều đợt, xuất kho từng phần, điều chỉnh sai lệch có phê duyệt của Quản lý (`MGR`) và liên kết điều phối trực tiếp với đơn vận tải cùng khách hàng (`WHS-04`).

## 3. Ranh giới ngoài phạm vi (Out of Scope)
SmartLogi công khai minh bạch các dịch vụ và tính năng **chưa thuộc phạm vi cung cấp** của hệ thống hiện tại: không nhận thu hộ tiền hàng (COD), không vận chuyển hành khách, không giao nhiều điểm dừng trong cùng 01 đơn vận tải, không cung cấp kho lạnh/kho mát kiểm soát nhiệt độ hay lưu trữ hàng nguy hiểm, không tích hợp bản đồ định vị GPS thời gian thực cho khách hàng, không tích hợp cổng thanh toán trực tuyến/ví điện tử và không tự động xuất hóa đơn GTGT ngay trên cổng vận hành.

## 4. Lưu ý hiệu lực tài liệu
Hồ sơ này chỉ dùng để giới thiệu năng lực và phạm vi hoạt động chung. **Tuyệt đối không sử dụng tài liệu này để suy ra giá chốt, lịch xe còn trống hay số lượng tồn kho hiện thời** — mọi dữ liệu giao dịch thời gian thực luôn được lấy trực tiếp từ hệ thống vận hành.""",
        },
        {
            "doc_code": "POL-COM-001", "doc_version": "1.0", "doc_type": "POL",
            "title": "Chính sách Quyền riêng tư và Bảo vệ thông tin khách hàng (Toàn văn)",
            "status": "ACTIVE", "visibility": "PUBLIC",
            "allowed_roles": ["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"],
            "applies_to": "PUB-02, PUB-04, BR-18, NFR-03, RNT-03",
            "reference_sources": _ref("lalamove_privacy", "viettelpost_privacy_spa"),
            "srs_adaptation_notes": "Chuyển đổi toàn văn 15 chương Chính sách Quyền riêng tư (không rút ngắn) theo Nghị định 13/2023/NĐ-CP và chuẩn SRS: không tài khoản khách, token 128-bit băm, BR-18 ẩn dữ liệu nội bộ, RNT-03 không mặc nhiên lưu CCCD, lưu trữ dữ liệu 100% tại Việt Nam.",
            "content_md": build_full_privacy_policy_md(),
        },
        {
            "doc_code": "POL-COM-002", "doc_version": "1.0", "doc_type": "POL",
            "title": "Chính sách truy cập, phân quyền vai trò (RBAC) và chia sẻ thông tin nội bộ",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"],
            "applies_to": "BR-17, BR-18, NFR-01, NFR-02, ADM-02",
            "reference_sources": _ref("lalamove_privacy"),
            "srs_adaptation_notes": "Thiết kế chặt cho 06 vai trò nội bộ SAL/DSP/WHS/FIN/MGR/ADM, hỗ trợ nhân viên kiêm nhiệm nhiều vai trò, và nguyên tắc không mặc nhiên cấp quyền giao dịch cho ADM.",
            "content_md": """# POL-COM-002 — Chính Sách Truy Cập & Chia Sẻ Thông Tin Nội Bộ (RBAC)

## 1. Nguyên tắc phân tách trách nhiệm (Segregation of Duties)
Mọi nhân sự truy cập Cổng vận hành nội bộ SmartLogi phải sử dụng tài khoản cá nhân riêng biệt (cấm dùng chung tài khoản) và chỉ được cấp tập vai trò tối thiểu tương ứng vị trí công việc. Một nhân sự có thể được gán đồng thời nhiều vai trò khi có quyết định phân công (ví dụ kiêm nhiệm `SAL + DSP`), khi đó quyền hiệu lực bằng hợp các vai trò được cấp.

## 2. Ma trận quyền hạn chi tiết 06 vai trò nội bộ
| Vai trò | Phạm vi được phép thực hiện | Giới hạn nghiêm cấm (Separation Guardrails) |
| :--- | :--- | :--- |
| **`SAL` (Kinh doanh)** | Quản lý hồ sơ Khách hàng (`CUS-*`), tiếp nhận/làm rõ Yêu cầu (`REQ-*`), lập/phát hành/chốt Báo giá (`QUO-*`), tạo Đơn (`ORD-*`), cấp lại Token tra cứu, đề nghị phụ phí (`SAL-08`), xem tiến độ và số dư công nợ. | **Không** phân công xe/tài xế, không xác nhận giao nhận chuyến (`TRN-*`), không bàn giao/nhận lại xe thuê (`RNT-*`), không lập/xác nhận phiếu kho (`WHD-*`), không ghi nhận/đảo thu tiền (`PAY-*`), không tự duyệt phụ phí hay hủy đơn. |
| **`DSP` (Điều phối)** | Quản lý danh mục Xe và Tài xế, tra cứu và giữ lịch trên nguồn lịch dùng chung, phân công & cập nhật các mốc Vận tải (`TRN-01..05`), giữ/bàn giao/nhận lại/hoàn tất Thuê xe (`RNT-01..05`), lập đề nghị phụ phí đơn Vận tải/Thuê xe. | **Không** sửa báo giá đã chốt, không tạo/sửa hồ sơ khách hàng, không xác nhận nhập/xuất kho, không ghi nhận hay đảo khoản thu thanh toán, không duyệt phụ phí hoặc hủy đơn. |
| **`WHS` (Nhân viên kho)** | Quản lý Lô hàng (`LOT-*`), lập và xác nhận (`POST`) phiếu Nhập kho/Xuất kho (`WHD-*`), liên kết phiếu xuất tới đơn vận tải hợp lệ (`WHS-04`), lập đề nghị điều chỉnh kho (`WHS-05`), lập đề nghị phụ phí đơn kho, chốt hoàn tất lô (`WHS-06`). | Chỉ xem thông tin vận tải liên kết cần thiết cho giao nhận; **không** xem toàn bộ hồ sơ thương mại khách hàng hay bảng công nợ tài chính; không tự duyệt phiếu điều chỉnh kho (`WHA-*`) và không can thiệp lịch xe/thu tiền. |
| **`FIN` (Theo dõi thanh toán)** | Xem giá chốt đơn dịch vụ và danh sách phụ phí `APPROVED`, ghi nhận khoản thu tiền mặt/chuyển khoản (`PAY-02`), lập bản ghi đảo toàn phần khi nhập sai (`PAY-03`), tra cứu và theo dõi danh sách công nợ quá hạn (`PAY-04`). | **Không** sửa báo giá/đơn dịch vụ, không can thiệp phân công xe, biên bản giao nhận hay phiếu nhập/xuất kho, không tự duyệt phụ phí hay hủy đơn. |
| **`MGR` (Quản lý)** | Xem toàn công ty (yêu cầu, đơn, vận hành, công nợ), xem Dashboard tổng hợp (`ADM-05`), xuất báo cáo CSV (`ADM-06`), xem Nhật ký kiểm toán (`Audit Log`), **duyệt/từ chối phụ phí (`SAL-08`)**, **xác nhận hủy đơn (`SAL-09`/`BR-15`)**, và **duyệt/từ chối điều chỉnh kho (`WHS-05`/`BR-12`)**. | Không tự thay thế các thao tác tác nghiệp hàng ngày của `SAL`/`DSP`/`WHS`/`FIN` (như tạo báo giá, xác nhận `POST` phiếu kho, ghi thu tiền) nếu tài khoản chưa được gán thêm vai trò tương ứng. |
| **`ADM` (Quản trị hệ thống)** | Quản trị tài khoản người dùng, gán/thu hồi vai trò, khóa/mở khóa và đặt lại mật khẩu (`ADM-02`), quản lý danh mục hệ thống (`ADM-03`: loại xe, đơn vị đếm, thông tin kho), quản trị nội dung Website CMS (`PUB-05`) và sổ đăng ký tài liệu nghiệp vụ (`ADM-04`). | **Không mặc nhiên có quyền** tạo/sửa giao dịch kinh doanh, phân xe, xuất kho, ghi thu tiền hay duyệt phụ phí/hủy đơn; **không** được tự khóa hoặc tước quyền của tài khoản `ADM` hoạt động cuối cùng. |

## 3. Kiểm soát kỹ thuật bắt buộc (NFR-01, NFR-02, BR-18)
1. **Thực thi tại Backend (`NFR-01`):** Mọi endpoint API nội bộ bắt buộc kiểm tra đồng thời xác thực phiên (JWT/session còn hiệu lực, tài khoản chưa bị khóa, vai trò chưa bị thu hồi) và quyền theo vai trò ngay tại máy chủ — bao gồm cả truy cập trực tiếp bằng ID đối tượng (chống IDOR). Ẩn nút trên giao diện người dùng **không** được coi là biện pháp kiểm soát quyền.
2. **Hiệu lực tức thời (`ADM-02`):** Ngay khi `ADM` khóa tài khoản, thu hồi vai trò hoặc đặt lại mật khẩu, phiên làm việc cũ bị từ chối ngay trên request kế tiếp.
3. **Truy vết Kiểm toán (`NFR-02`):** Mọi hành động thay đổi trạng thái trọng yếu (phát hành/chấp thuận báo giá, duyệt phụ phí, hủy đơn, phân xe/đổi xe, nhận/giao hàng, bàn giao/nhận lại xe, `POST` phiếu kho, duyệt điều chỉnh kho, ghi thu/đảo khoản thu, thay đổi phân quyền, cấp lại token, xuất CSV) đều tự động ghi vào `Audit Log` bất biến gồm: người thực hiện, vai trò, thời điểm, mã đối tượng, dữ liệu trước/sau và lý do.""",
        },
        {
            "doc_code": "POL-COM-003", "doc_version": "1.0", "doc_type": "POL",
            "title": "Quy định quản lý tài liệu nghiệp vụ (Phiên bản lịch sử 1.0)",
            "status": "SUPERSEDED", "visibility": "INTERNAL",
            "allowed_roles": ["MGR", "ADM"],
            "applies_to": "Lịch sử kiểm toán (Đã bị thay thế bởi v1.1)",
            "reference_sources": [],
            "srs_adaptation_notes": "Bản SUPERSEDED bắt buộc giữ theo File 08 Mục 8.2 để kiểm thử lọc phiên bản.",
            "content_md": """# [SUPERSEDED] POL-COM-003 v1.0 — Quy Định Quản Lý Tài Liệu Nghiệp Vụ
> **CẢNH BÁO HIỆU LỰC:** Tài liệu này đã chuyển sang trạng thái **`SUPERSEDED`** và bị thay thế hoàn toàn bởi **`POL-COM-003 v1.1 (ACTIVE)`**. Tuyệt đối không sử dụng làm căn cứ vận hành, kiểm thử chấp nhận hay nguồn truy xuất tri thức hiện hành.

Bản 1.0 ban hành ở giai đoạn khởi tạo trước đây chưa phân tách rạch ròi phạm vi hiển thị `PUBLIC` vs `INTERNAL`, chưa chuẩn hóa thứ bậc hiệu lực giữa 04 nhóm tài liệu (`POL > SOP > TPL > FAQ/GUIDE/ORG`) và chưa bắt buộc quy trình lưu vết trạng thái `SUPERSEDED` khi cập nhật quy định mới.""",
        },
        {
            "doc_code": "POL-COM-003", "doc_version": "1.1", "doc_type": "POL",
            "title": "Quy định quản lý, phân loại và kiểm soát phiên bản tài liệu nghiệp vụ",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"],
            "applies_to": "ADM-04, BR-17, Toàn bộ 39 tài liệu nghiệp vụ",
            "reference_sources": [],
            "srs_adaptation_notes": "Bản ACTIVE chính thức theo SRS 00 Mục 8 & File 08 Mục 8.2.",
            "content_md": """# POL-COM-003 v1.1 (ACTIVE) — Quy Định Quản Lý Tài Liệu Nghiệp Vụ

## 1. Thứ bậc hiệu lực của 04 nhóm tài liệu
Khi có sự khác biệt cách hiểu giữa các tài liệu đang ở trạng thái `ACTIVE`, thứ bậc ưu tiên áp dụng bắt buộc như sau:
1. **Chính sách (`POL-*`):** Nguồn quy tắc, ngưỡng giới hạn và điều kiện kiểm soát cao nhất; mọi quy trình vận hành, biểu mẫu và tiêu chí chấp nhận không được trái với `POL-*` đang `ACTIVE`.
2. **Quy trình vận hành chuẩn (`SOP-*`):** Quy định chi tiết trình tự các bước chuyển trạng thái, đầu vào/đầu ra và ranh giới bàn giao giữa các vai trò (`SAL`, `DSP`, `WHS`, `FIN`, `MGR`, `ADM`).
3. **Biểu mẫu chứng từ (`TPL-*`):** Chuẩn hóa tập trường dữ liệu bắt buộc và yêu cầu bằng chứng đính kèm; **mẫu trống tuyệt đối không có giá trị chứng từ giao dịch** và không thay thế thẩm quyền phê duyệt trên hệ thống.
4. **Câu hỏi thường gặp & Tài liệu giới thiệu (`FAQ-*`, `GUIDE-*`, `ORG-*`):** Phục vụ truyền thông công khai và giải đáp nhanh; **tuyệt đối không dùng FAQ/Guide để nới lỏng quy định của Policy** hay suy diễn giá chốt, lịch xe trống hoặc số tồn kho thực tế.

## 2. Quy tắc quản lý phiên bản ACTIVE và SUPERSEDED
- Mỗi mã tài liệu (`doc_code`) tại một thời điểm chỉ có **duy nhất 01 phiên bản `ACTIVE`**.
- Khi ban hành phiên bản mới (ví dụ nâng `POL-TRN-001` từ `v1.1` lên `v2.0`), phiên bản cũ bắt buộc chuyển sang trạng thái **`SUPERSEDED`** và vẫn được lưu trữ toàn vẹn để phục vụ đối chiếu lịch sử kiểm toán (tuân thủ `BR-16`, không xóa cứng).
- Mọi thao tác nghiệp vụ, kịch bản kiểm thử chấp nhận (UAT) và hệ thống trợ lý tri thức RAG giai đoạn 2 **chỉ được phép sử dụng các phiên bản `ACTIVE`**.

## 3. Phân quyền phạm vi PUBLIC và INTERNAL
- **`PUBLIC`:** Tài liệu được phép cung cấp cho khách truy cập trên Website công khai và các kênh tư vấn khách hàng (`ORG-COM-001`, `POL-COM-001`, `GUIDE-PUB-001`, `POL-PUB-001`, `POL-PUB-002`, `FAQ-PUB-001`, `FAQ-TRN-001`, `FAQ-RNT-001`, `FAQ-WHS-001`, `FAQ-PAY-001`).
- **`INTERNAL`:** Tài liệu chỉ dành cho nhân sự nội bộ theo đúng danh sách vai trò được phép (`allowed_roles`); tuyệt đối không lộ trên giao diện hoặc API công khai (`BR-18`).""",
        },

        # =====================================================================
        # 01_Public_Website (4 records: 4 ACTIVE, all PUBLIC)
        # =====================================================================
        {
            "doc_code": "GUIDE-PUB-001", "doc_version": "1.0", "doc_type": "GUIDE",
            "title": "Hướng dẫn nội dung giới thiệu ba dịch vụ công khai & Khung tham khảo",
            "status": "ACTIVE", "visibility": "PUBLIC",
            "allowed_roles": ["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"],
            "applies_to": "PUB-01, PUB-05",
            "reference_sources": _ref("lalamove_pricing_truck", "ahamove_truck_pricing", "sec_warehouse_services", "sec_warehouse_pricing"),
            "srs_adaptation_notes": "Tổng hợp chuẩn thông số đội xe 1T/2T/5T tại Hà Nội và dịch vụ kho chung Long Biên; gắn nhãn bắt buộc 'Giá tham khảo, không phải báo giá cam kết' theo PUB-01.",
            "content_md": """# GUIDE-PUB-001 — Nội Dung Giới Thiệu Ba Dịch Vụ Công Khai (Chuẩn CMS Website)

> **Tuyên bố bắt buộc hiển thị trên Website (`PUB-01`):** Mọi mức cước hiển thị trên các trang giới thiệu dịch vụ **chỉ là mức giá tham khảo định hướng, không phải báo giá cam kết**. Giá dịch vụ chính thức luôn được xác lập thông qua Báo giá (`QUO-*`) bằng VND do nhân viên Kinh doanh (`SAL`) phát hành.

## 1. Dịch vụ Vận tải hàng hóa nội địa (`TRANSPORT`)
- **Mô hình thực hiện:** Vận chuyển nguyên chuyến theo lộ trình **01 điểm lấy hàng — 01 điểm giao hàng** tại Hà Nội và tuyến liên tỉnh, có tài xế thuộc đội xe SmartLogi phụ trách và lưu trữ đầy đủ bằng chứng giao nhận điện tử (POD).
- **Thông số đội xe tiêu chuẩn:**
  - **Xe tải Van 1 tấn (`VAN_1T`):** Tải trọng tối đa `1.000 kg` | Kích thước thùng tham khảo `210 × 130 × 130 cm` (~4 CBM) | Giá tham khảo nội thành từ `800.000 VND/chuyến`.
  - **Xe tải thùng kín 2 tấn (`TRUCK_2T`):** Tải trọng tối đa `2.000 kg` | Kích thước thùng tham khảo `400 × 170 × 170 cm` (~10 CBM) | Giá tham khảo nội thành từ `1.200.000 VND/chuyến`.
  - **Xe tải 5 tấn (`TRUCK_5T`):** Tải trọng tối đa `5.000 kg` | Kích thước thùng tham khảo `600 × 220 × 220 cm` (~29 CBM) | Giá tham khảo theo tuyến từ `2.500.000 VND/chuyến`.
- **Dịch vụ hỗ trợ bốc xếp:** Cung cấp tùy chọn 09 cấp độ bốc xếp rõ ràng (tại đuôi xe, cách 20 m, lên 1 lầu, cách 50 m, có phụ xe) theo thỏa thuận trên Báo giá; thời gian chờ miễn phí tiêu chuẩn `30 – 45 phút`.

## 2. Dịch vụ Cho thuê xe vận tải tự lái (`RENTAL`)
- **Mô hình thực hiện:** Cho thuê xe vận tải **không kèm tài xế** theo khung thời gian đặt trước `[bắt đầu, kết thúc)`, mỗi đơn gắn cố định 01 biển kiểm soát xe.
- **Quy trình bàn giao minh bạch:** Nhận và trả xe trực tiếp tại bãi xe Long Biên với 02 biên bản độc lập (**Biên bản bàn giao** & **Biên bản nhận lại xe**) ghi rõ chỉ số công-tơ-mét (km), mức nhiên liệu, tình trạng thân vỏ, nội thất, lốp và phụ kiện đi kèm.
- **Mức giá tham khảo:** Từ `1.200.000 VND/ngày` đối với xe tải thùng kín 2 tấn *(chỉ mang tính tham khảo, không phải báo giá cam kết)*.

## 3. Dịch vụ Kho bãi trung chuyển ngắn hạn (`WAREHOUSE`)
- **Vị trí kho duy nhất:** Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội (`KHO-HN-01`) — sàn chịu lực, xe tải `1T`/`2T`/`5T` ra vào tận cửa kho, hệ thống PCCC tự động, bảo vệ & camera `24/24`, tiêu chuẩn vệ sinh 5S và xử lý mối mọt định kỳ hàng tháng.
- **Quản lý tồn kho minh bạch:** Kiểm đếm chặt chẽ theo từng **Lô hàng** và từng **Dòng hàng** với đơn vị cố định (`KIEN`, `THUNG`, `PALLET`), không gộp khác đơn vị, hỗ trợ nhập nhiều đợt, xuất từng phần và kết nối trực tiếp chuyến vận tải lấy hàng tại kho.
- **Mức giá tham khảo:** Từ `15.000 VND/pallet/ngày` đối với hàng khô tiêu chuẩn *(chỉ mang tính tham khảo, không phải báo giá cam kết)*. Không tiếp nhận hàng cần kho lạnh/kho mát hay hàng nguy hiểm.""",
        },
        {
            "doc_code": "POL-PUB-001", "doc_version": "1.0", "doc_type": "POL",
            "title": "Chính sách tiếp nhận yêu cầu dịch vụ trực tuyến trên Website",
            "status": "ACTIVE", "visibility": "PUBLIC",
            "allowed_roles": ["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"],
            "applies_to": "PUB-02, PUB-03, NFR-05, NFR-12",
            "reference_sources": _ref("lalamove_terms", "ghn_terms_protected"),
            "srs_adaptation_notes": "Bám sát PUB-02/03: lưu nguyên trạng initial_payload, không tự tạo khách/đơn/giữ xe, giới hạn 5 req/IP/10 phút, idempotent, làm sạch XSS.",
            "content_md": """# POL-PUB-001 — Chính Sách Tiếp Nhận Yêu Cầu Dịch Vụ Trực Tuyến

## 1. Dữ liệu bắt buộc theo từng nhóm dịch vụ (`PUB-02`)
Để bảo đảm bộ phận Kinh doanh (`SAL`) có đủ căn cứ tư vấn và lập báo giá chính xác, biểu mẫu trực tuyến bắt buộc các trường sau:
- **Thông tin liên hệ chung:** Tên cá nhân/tổ chức, họ tên người liên hệ, số điện thoại hợp lệ (`8–15 chữ số`), địa chỉ email (tùy chọn), ghi chú bổ sung và **tích chọn xác nhận đồng ý Chính sách bảo vệ thông tin khách hàng (`POL-COM-001`)**.
- **Nhóm Vận tải hàng hóa (`TRANSPORT`):** Địa chỉ điểm lấy hàng, địa chỉ điểm giao hàng, mô tả hàng hóa, khối lượng ước tính (`weight_kg > 0`), và thời điểm dự kiến lấy hàng (không nằm trong quá khứ).
- **Nhóm Cho thuê xe tự lái (`RENTAL`):** Loại xe hoặc tải trọng mong muốn (`VAN_1T`/`TRUCK_2T`/`TRUCK_5T`), khung thời gian thuê hợp lệ (`planned_start < planned_end`, không đặt khung quá khứ), và mục đích sử dụng xe.
- **Nhóm Kho bãi trung chuyển (`WAREHOUSE`):** Mô tả hàng hóa, danh sách tối thiểu **01 dòng hàng** có mã/tên hàng, đơn vị kiểm đếm hợp lệ (`KIEN`, `THUNG` hoặc `PALLET`) và số lượng nguyên dương, kèm thời điểm nhập/xuất dự kiến hợp lệ.

## 2. Giá trị pháp lý và Trạng thái ngay sau khi gửi (`PUB-03`)
- Khi biểu mẫu hợp lệ, hệ thống khởi tạo hồ sơ Yêu cầu dịch vụ ở trạng thái **`NEW`** (nguồn **`WEBSITE`**), lưu nguyên trạng bản sao dữ liệu khách hàng gửi ban đầu (`initial_payload_json`) không bị ghi đè khi nhân viên Kinh doanh làm rõ về sau.
- Hệ thống hiển thị duy nhất 01 lần **Mã yêu cầu (`REQ-YYYY-XXXX`)** và **Token tra cứu ngẫu nhiên tối thiểu 128-bit** để khách hàng lưu lại theo dõi tiến độ.
- **Lưu ý quan trọng:** Việc tiếp nhận thành công chỉ xác nhận SmartLogi đã ghi nhận nhu cầu để liên hệ tư vấn và báo giá; **chưa tự động tạo hồ sơ khách hàng chính thức, chưa tạo Đơn dịch vụ, chưa chốt giá và chưa giữ trước xe hay diện tích kho**.

## 3. Chống gửi trùng lặp & Bảo vệ an toàn biểu mẫu (`NFR-05`, `NFR-12`)
- **Chống gửi đúp (`Idempotency-Key`):** Trường hợp khách hàng bấm nút gửi lặp lại nhiều lần trong cùng một phiên do mạng chậm, hệ thống nhận diện khóa idempotency và chỉ tạo duy nhất 01 hồ sơ yêu cầu.
- **Giới hạn tần suất (`Rate Limiting`):** Mỗi địa chỉ IP nguồn chỉ được gửi tối đa **05 yêu cầu dịch vụ mới trong vòng 10 phút** nhằm ngăn chặn spam tự động.
- **Làm sạch dữ liệu đầu vào (`Sanitization`):** Toàn bộ chuỗi văn bản tự do đều được lọc sạch mã HTML/JavaScript nguy hại ngay tại máy chủ trước khi lưu trữ và hiển thị.""",
        },
        {
            "doc_code": "POL-PUB-002", "doc_version": "1.0", "doc_type": "POL",
            "title": "Chính sách tra cứu tiến độ hồ sơ công khai & Cấp lại Token",
            "status": "ACTIVE", "visibility": "PUBLIC",
            "allowed_roles": ["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"],
            "applies_to": "PUB-04, BR-18, NFR-03",
            "reference_sources": _ref("lalamove_privacy", "viettelpost_privacy_spa"),
            "srs_adaptation_notes": "Bắt buộc gửi mã + token qua POST body (không đưa lên URL/log), khóa 10 lần sai/IP/15 phút, thông báo lỗi đồng nhất, ẩn 100% dữ liệu nội bộ.",
            "content_md": """# POL-PUB-002 — Chính Sách Tra Cứu Tiến Độ Hồ Sơ Công Khai

## 1. Cơ chế xác thực tra cứu công khai (`NFR-03`)
- Khách hàng tra cứu tiến độ bằng cách nhập đồng thời **Mã hồ sơ** (`REQ-*` hoặc `ORD-*` sau khi đơn được xác nhận) và **Token tra cứu tương ứng** trên biểu mẫu tra cứu công khai.
- Mã và Token được gửi bảo mật qua thân yêu cầu (`POST` JSON body), **tuyệt đối không gắn trên đường dẫn URL (`query string`)** và **không ghi nguyên văn Token vào nhật ký kỹ thuật hay nhật ký kiểm toán**. Trên cơ sở dữ liệu, hệ thống chỉ lưu giá trị băm mật mã của Token.

## 2. Cơ chế chống dò mã & Phản hồi lỗi đồng nhất (`PUB-04`)
- Mọi trường hợp nhập sai Mã hồ sơ, sai Token, Token đã hết hiệu lực hoặc Token đã bị thu hồi đều nhận về **duy nhất một thông báo lỗi chung**, không tiết lộ Mã hồ sơ có tồn tại trong hệ thống hay không (chống liệt kê mã hồ sơ).
- Nếu cùng một địa chỉ IP thực hiện quá **10 lần tra cứu thất bại liên tiếp trong vòng 15 phút**, hệ thống tự động tạm khóa chức năng tra cứu từ địa chỉ IP đó trong **15 phút**. Việc tạm khóa chỉ áp dụng cho API tra cứu tiến độ và không ảnh hưởng tới khả năng xem các trang giới thiệu dịch vụ khác.

## 3. Phạm vi dữ liệu công khai được phép hiển thị (`BR-18`)
- **Được phép hiển thị:** Mã hồ sơ, loại dịch vụ (`TRANSPORT`/`RENTAL`/`WAREHOUSE`), trạng thái công khai hiện tại, dòng thời gian các mốc vận hành thực tế đã được nhân sự công ty xác nhận, và thông tin hotline hỗ trợ (`1900-6868`).
- **Tuyệt đối ẩn khỏi kết quả công khai:** Ghi chú nội bộ của nhân viên, nhật ký trao đổi kinh doanh (`SAL-03`), giá vốn/báo giá chi tiết nội bộ, số dư công nợ và lịch sử thanh toán, thông tin cá nhân/SĐT tài xế nội bộ, tệp biên bản bàn giao xe/POD nội bộ và bất kỳ dữ liệu nào của khách hàng khác. Hệ thống không hiển thị bản đồ GPS thời gian thực hay dữ liệu mô phỏng.

## 4. Quy trình xử lý khi Khách hàng làm mất Token
Khi làm mất hoặc nghi ngờ lộ Token tra cứu, Khách hàng gọi **Hotline `1900-6868`**. Nhân viên Kinh doanh (`SAL`) tiến hành xác minh thủ công đúng người liên hệ/SĐT đăng ký trên hồ sơ, thực hiện thao tác **Cấp lại Token** trên hệ thống: Token cũ bị **thu hồi hiệu lực ngay lập tức**, Token 128-bit mới được sinh và hiển thị duy nhất 01 lần để chuyển cho Khách hàng, đồng thời ghi đầy đủ vết kiểm toán (`Audit Log`).""",
        },
        {
            "doc_code": "FAQ-PUB-001", "doc_version": "1.0", "doc_type": "FAQ",
            "title": "Câu hỏi thường gặp về Website, Gửi yêu cầu & Tra cứu tiến độ (Toàn văn)",
            "status": "ACTIVE", "visibility": "PUBLIC",
            "allowed_roles": ["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"],
            "applies_to": "PUB-01, PUB-02, PUB-04, PUB-05",
            "reference_sources": _ref("lalamove_faq", "ahamove_truck_handbook"),
            "srs_adaptation_notes": "Tổng hợp và chuyển đổi 16 nhóm câu hỏi thường gặp từ bộ FAQ thực tế sang quy trình chuẩn SRS của SmartLogi (không tài khoản khách, không GPS, không COD, không tự xuất VAT trên cổng).",
            "content_md": build_full_public_faq_md(),
        },

        # =====================================================================
        # 02_Sales_and_Service_Orders (5 records: 5 ACTIVE, INTERNAL)
        # =====================================================================
        {
            "doc_code": "POL-SAL-001", "doc_version": "1.0", "doc_type": "POL",
            "title": "Điều khoản sử dụng dịch vụ, Chính sách báo giá và Xác nhận đơn (Toàn văn)",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["SAL", "MGR", "FIN"],
            "applies_to": "SAL-04, SAL-05, SAL-06, BR-03, BR-04, BR-05",
            "reference_sources": _ref("lalamove_terms", "ghn_terms_protected"),
            "srs_adaptation_notes": "Chuyển đổi toàn văn 11 chương Điều khoản dịch vụ + Quyền & Nghĩa vụ khách hàng (không rút ngắn), lồng ghép cứng BR-03/04/05, danh mục 15 nhóm hàng cấm, loại bỏ xe máy/hành khách/ví điện tử/tiền tip/nhiều điểm dừng.",
            "content_md": build_full_terms_and_sales_policy_md(),
        },
        {
            "doc_code": "POL-SAL-002", "doc_version": "1.0", "doc_type": "POL",
            "title": "Chính sách thay đổi đơn, Phụ phí phát sinh và Hủy đơn (Toàn văn)",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["SAL", "DSP", "WHS", "FIN", "MGR"],
            "applies_to": "SAL-07, SAL-08, SAL-09, BR-13, BR-15",
            "reference_sources": _ref("ahamove_surcharges", "lalamove_terms"),
            "srs_adaptation_notes": "Chuyển đổi toàn văn hướng dẫn định nghĩa & bằng chứng phụ phí phát sinh (gửi xe, cầu đường BOT, phí chờ, bốc xếp) sang luồng bắt buộc đề nghị PENDING -> MGR duyệt APPROVED (SAL-08) và điều kiện hủy cứng BR-15.",
            "content_md": build_full_surcharges_and_cancel_policy_md(),
        },
        {
            "doc_code": "SOP-SAL-001", "doc_version": "1.0", "doc_type": "SOP",
            "title": "Quy trình kinh doanh chuẩn từ Tiếp nhận nhu cầu tới Bàn giao vận hành",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["SAL", "MGR"],
            "applies_to": "SAL-01 đến SAL-07, SAL-09, E2E-01..03",
            "reference_sources": _ref("ghn_terms_protected", "lalamove_terms"),
            "srs_adaptation_notes": "Luồng tác nghiệp chuẩn SAL -> DSP/WHS -> FIN theo 02_Sales_and_Service_Orders.pdf.",
            "content_md": """# SOP-SAL-001 — Quy Trình Kinh Doanh Từ Tiếp Nhận Nhu Cầu Tới Bàn Giao Vận Hành

## 1. Bước 1 — Tiếp nhận & Phân công Yêu cầu (`NEW`, `SAL-02`, `SAL-03`)
- **Nguồn Website (`WEBSITE`):** Yêu cầu từ khách gửi trực tuyến tự động xuất hiện trong hàng đợi `NEW` kèm nguyên trạng `initial_payload_json` bất biến.
- **Nguồn Nội bộ (`INTERNAL`):** Khi khách liên hệ qua Hotline `1900-6868`, email hoặc trực tiếp, nhân viên `SAL` tạo mới yêu cầu trên Cổng vận hành (cho phép gắn ngay khách hàng `ACTIVE` nếu đã có).
- Nhân viên `SAL` bấm nhận phụ trách yêu cầu và chuyển sang bước làm rõ (`CLARIFYING`).

## 2. Bước 2 — Đối chiếu hồ sơ Khách hàng & Ghi nhật ký trao đổi (`SAL-01`, `SAL-03`)
- Trước khi tạo mới khách hàng, `SAL` bắt buộc tra cứu theo **số điện thoại chuẩn hóa** và **email**.
- Nếu hệ thống cảnh báo trùng số điện thoại/email với hồ sơ đang có: `SAL` chọn gắn vào hồ sơ khách hàng hiện có (`ACTIVE`), hoặc nếu là pháp nhân/đầu mối riêng biệt thì phải ghi rõ **lý do tạo hồ sơ tách biệt (`duplicate_note`)** — hệ thống **không tự động gộp khách hàng**.
- Không được gắn yêu cầu hoặc phát hành báo giá cho hồ sơ khách hàng ở trạng thái `INACTIVE`.
- Mọi cuộc gọi, email hay trao đổi trực tiếp làm rõ nhu cầu được ghi vào **Nhật ký trao đổi (`RequestLog`)** — các bản ghi nhật ký này **bất biến** sau khi lưu (không sửa, không xóa).

## 3. Bước 3 — Lập, Quản lý phiên bản & Phát hành Báo giá (`QUOTING`, `SAL-04`, `SAL-05`)
- `SAL` tạo Báo giá nháp (`DRAFT`, `v1`), nhập đầy đủ các dòng phí (`quantity > 0`, `unit_price_vnd >= 0`, tổng dương), kiểm tra làm tròn VND nguyên (`BR-03`) và chọn ngày hết hiệu lực `valid_until` (hiệu lực đến `23:59:59 Asia/Ho_Chi_Minh`).
- Bấm **Phát hành (`SENT`)**: phiên bản trở nên bất biến; nếu trước đó đã có bản `SENT` khác cho cùng yêu cầu thì bản cũ tự động chuyển `SUPERSEDED` (`BR-04`).
- Tải file **PDF Báo giá chuẩn (`GET /api/v1/sales/quotes/{id}/pdf`)** và gửi cho khách hàng qua kênh liên hệ chính thức. Nếu khách yêu cầu điều chỉnh giá/phạm vi, tạo phiên bản `DRAFT` mới (`v2, v3...`) kế thừa liên kết từ bản trước.

## 4. Bước 4 — Xác nhận chấp thuận & Khởi tạo Đơn dịch vụ (`CONFIRMED`, `SAL-06`, `BR-05`)
- Khi khách hàng chấp thuận báo giá `SENT` còn hiệu lực, `SAL` nhập **bằng chứng chấp thuận** (kênh `PHONE`/`EMAIL`/`IN_PERSON`, nội dung tóm tắt tối thiểu 3 ký tự, đính kèm tệp chứng từ nếu có) và **ngày đến hạn thanh toán (`payment_due_date`)**.
- Trong 01 transaction nguyên tử, hệ thống đồng thời: chuyển Báo giá → `ACCEPTED`, Yêu cầu → `CONFIRMED`, tạo duy nhất 01 Đơn dịch vụ (`ORD-*`, `CONFIRMED`) kèm snapshot bất biến, và khởi tạo 01 hồ sơ vận hành (`TRN-*` `UNASSIGNED`, `RNT-*` `UNASSIGNED`, hoặc `LOT-*` `WAITING_RECEIPT`).

## 5. Bước 5 — Bàn giao vận hành, Theo dõi phụ phí & Xử lý hủy đơn (`SAL-07..09`)
- Bộ phận Điều phối (`DSP`) tiếp nhận đơn Vận tải/Thuê xe; Bộ phận Kho (`WHS`) tiếp nhận Lô kho; Bộ phận Tài chính (`FIN`) tự động nhìn thấy khoản phải thu mới phát sinh.
- Khi đơn đang thực hiện có phát sinh chi phí, `SAL`/`DSP`/`WHS` lập Đề nghị phụ phí (`SAL-08`) gửi `MGR` duyệt. Nếu khách đề nghị hủy trước khi vận hành và đủ điều kiện `BR-15`, `SAL` chuyển đề xuất để `MGR` xác nhận hủy (`SAL-09`).""",
        },
        {
            "doc_code": "TPL-SAL-001", "doc_version": "1.0", "doc_type": "TPL",
            "title": "Mẫu Báo giá dịch vụ chuẩn (Quotation PDF Template)",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["SAL", "MGR", "FIN"],
            "applies_to": "SAL-04, SAL-05, SAL-06, BR-03, BR-04",
            "reference_sources": [],
            "srs_adaptation_notes": "Tập trường bắt buộc cho file PDF xuất trực tiếp tại GET /api/v1/sales/quotes/{id}/pdf.",
            "content_md": """# TPL-SAL-001 — Mẫu Báo Giá Dịch Vụ Chính Thức (Quotation Template)

> **Lưu ý hiệu lực:** Mẫu trống không có giá trị cam kết giao dịch. Báo giá chỉ có hiệu lực thương mại khi ở trạng thái `SENT` trên hệ thống, còn trong thời hạn `valid_until` (`23:59:59 Asia/Ho_Chi_Minh`) và được gắn với khách hàng `ACTIVE`.

## 1. Thông tin định danh đầu trang
- **Đơn vị phát hành:** Công ty TNHH Vận Tải & Kho Bãi SmartLogi — Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội | Hotline: `1900-6868` | Email: `cskh@smartlogi.vn`.
- **Mã báo giá:** `QUO-YYYY-XXXX` | **Số phiên bản:** `v1` (ghi rõ liên kết bản cũ nếu thay thế `SUPERSEDED`).
- **Mã yêu cầu gốc:** `REQ-YYYY-XXXX` | **Loại dịch vụ:** `TRANSPORT` / `RENTAL` / `WAREHOUSE`.
- **Khách hàng:** Tên khách hàng (`CUS-*`, bắt buộc `ACTIVE`), Người liên hệ, Số điện thoại, Email.
- **Thời hạn hiệu lực:** Đến `23:59:59` ngày `DD/MM/YYYY` (giờ Việt Nam `Asia/Ho_Chi_Minh`).

## 2. Bảng chi tiết dòng phí (VND nguyên — BR-03)
| STT | Mô tả hạng mục dịch vụ | Số lượng (`> 0`) | Đơn vị tính | Đơn giá (`VND >= 0`) | Thành tiền (Làm tròn VND) |
| :-: | :--- | :-: | :-: | --: | --: |
| 1 | *(Ví dụ: Cước vận tải nguyên chuyến xe tải 2 tấn Hà Nội – Bắc Ninh)* | 1 | chuyến | 2.000.000 | 2.000.000 |
| 2 | *(Ví dụ: Gói hỗ trợ bốc xếp đuôi xe 1 chiều)* | 1 | gói | 300.000 | 300.000 |
| | **TỔNG CỘNG BÁO GIÁ (VND)** | | | | **2.300.000 VND** |

## 3. Điều khoản thương mại & Thông tin thanh toán kèm theo
- Giá trên là **giá cuối cùng theo báo giá bằng VND** (hệ thống chưa tự tách thuế GTGT; nếu cần hóa đơn GTGT vui lòng thông báo để kế toán phát hành theo quy định).
- **Phương thức thanh toán:** Chuyển khoản ngân hàng (ghi rõ `Mã đơn ORD-*`) hoặc Tiền mặt có phiếu thu xác nhận.
- **Phạm vi loại trừ:** Không bao gồm các chi phí phát sinh ngoài phạm vi mô tả (chờ quá giờ tiêu chuẩn, cầu đường BOT chưa liệt kê, bốc xếp phát sinh); mọi phát sinh phải qua đề nghị phụ phí có bằng chứng và phê duyệt của Quản lý (`MGR`).
- **Người lập báo giá (`SAL`):** Họ tên, ngày phát hành, và trạng thái bất biến sau khi `SENT`.""",
        },
        {
            "doc_code": "TPL-SAL-002", "doc_version": "1.0", "doc_type": "TPL",
            "title": "Mẫu Phiếu làm rõ nhu cầu, Đề nghị phụ phí & Đề nghị hủy đơn",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["SAL", "DSP", "WHS", "MGR"],
            "applies_to": "SAL-02, SAL-03, SAL-07, SAL-08, SAL-09",
            "reference_sources": _ref("ahamove_surcharges"),
            "srs_adaptation_notes": "Chuẩn hóa toàn bộ trường dữ liệu trao đổi kinh doanh, đề nghị phụ phí và hủy đơn kèm bằng chứng.",
            "content_md": """# TPL-SAL-002 — Bộ Mẫu Ghi Nhận Trao Đổi, Đề Nghị Phụ Phí & Hủy Đơn

> **Lưu ý hiệu lực:** Mẫu biểu chỉ chuẩn hóa trường thông tin đầu vào; **không thay thế quyền phê duyệt thực thi trên hệ thống** (phụ phí và hủy đơn chỉ có hiệu lực khi `MGR` xác nhận trực tiếp trên Cổng vận hành).

## Phần A — Nhật ký trao đổi làm rõ nhu cầu (Bất biến sau khi lưu — `SAL-03`)
- **Mã yêu cầu:** `REQ-YYYY-XXXX`
- **Kênh liên hệ:** `PHONE` (Điện thoại) / `EMAIL` / `IN_PERSON` (Gặp trực tiếp)
- **Thời điểm trao đổi thực tế:** `DD/MM/YYYY HH:mm` (`Asia/Ho_Chi_Minh`)
- **Người ghi nhận (`SAL`):** Họ tên và tài khoản
- **Tóm tắt nội dung trao đổi:** Làm rõ địa điểm, tải trọng/kích thước thực tế, khung giờ cấm tải, yêu cầu bốc xếp hoặc quy cách lưu kho
- **Việc cần thực hiện tiếp theo:** Ngày hẹn gửi báo giá / cập nhật phiên bản

## Phần B — Phiếu Đề nghị phụ phí phát sinh (`SAL-08`, `BR-13`)
- **Mã đơn dịch vụ:** `ORD-YYYY-XXXX` (bắt buộc chưa `COMPLETED` và chưa `CANCELLED`)
- **Người đề nghị (`SAL` / `DSP` / `WHS`):** Họ tên, vai trò, thời điểm đề nghị
- **Phân loại phụ phí:** Phí chờ bốc xếp quá giờ / Phí bốc xếp phát sinh / Phí cầu đường BOT – bến bãi / Phụ phí trả xe thuê muộn – nhiên liệu – hư hỏng / Phụ phí kho gia hạn
- **Số tiền đề nghị:** Số nguyên dương (VND)
- **Lý do chi tiết & Căn cứ thỏa thuận với khách hàng:** *(bắt buộc)*
- **Tệp bằng chứng đính kèm (`PDF`/`JPG`/`PNG <= 5 MB`):** Ảnh vé cầu đường/bến bãi, biên bản nhận lại xe quá giờ, hoặc xác nhận khách hàng
- **Quyết định của Quản lý (`MGR`):** `APPROVED` / `REJECTED` + Ghi chú lý do + Thời điểm duyệt

## Phần C — Phiếu Đề nghị & Xác nhận Hủy đơn trước thực hiện (`SAL-09`, `BR-15`)
- **Mã đơn dịch vụ:** `ORD-YYYY-XXXX` | **Trạng thái hiện tại:** Bắt buộc `CONFIRMED`
- **Kiểm tra 03 điều kiện tiên quyết (`BR-15`):**
  1. Chưa bắt đầu thực hiện vận hành (chưa `PICKED_UP` / chưa `HANDED_OVER` / chưa có phiếu nhập kho `POSTED`): `[ ] Đạt`
  2. Tổng tiền đã thu hiệu lực bằng `0 VND`: `[ ] Đạt`
  3. Không còn đề nghị phụ phí ở trạng thái `PENDING` hoặc `APPROVED`: `[ ] Đạt`
- **Lý do hủy đơn bắt buộc:** *(ghi rõ nguyên nhân từ phía khách hàng hoặc điều kiện vận hành)*
- **Xác nhận phê duyệt của Quản lý (`MGR`):** Tài khoản `MGR`, thời điểm hủy (tự động giải phóng lịch xe/tài xế và đặt phải thu hiệu lực về `0` — `NOT_APPLICABLE`).""",
        },

        # =====================================================================
        # 03_Freight_Transportation (6 records: 4 ACTIVE + 2 SUPERSEDED)
        # =====================================================================
        {
            "doc_code": "POL-TRN-001", "doc_version": "1.0", "doc_type": "POL",
            "title": "Chính sách vận tải hàng hóa (Phiên bản lịch sử 1.0)",
            "status": "SUPERSEDED", "visibility": "INTERNAL",
            "allowed_roles": ["DSP", "MGR", "ADM"],
            "applies_to": "Lịch sử kiểm toán (Đã thay thế bởi v2.0)",
            "reference_sources": [],
            "srs_adaptation_notes": "Bản SUPERSEDED theo File 08 Mục 8.2.",
            "content_md": """# [SUPERSEDED] POL-TRN-001 v1.0 — Chính Sách Vận Tải Hàng Hóa Nội Địa
> **CẢNH BÁO HIỆU LỰC:** Phiên bản này đã chuyển sang **`SUPERSEDED`** và bị thay thế bởi **`POL-TRN-001 v2.0 (ACTIVE)`**. Tuyệt đối không sử dụng làm căn cứ vận hành hoặc kiểm thử hiện hành.

Phiên bản 1.0 ban hành giai đoạn đầu trước đây cho phép xác nhận giao hàng (`DELIVERED`) chỉ bằng ghi chú văn bản mà chưa bắt buộc tải lên tệp bằng chứng giao nhận điện tử POD (`PDF/JPG/PNG <= 5 MB`), và chưa có bộ quy chuẩn 09 cấp độ bốc xếp chi tiết.""",
        },
        {
            "doc_code": "POL-TRN-001", "doc_version": "1.1", "doc_type": "POL",
            "title": "Chính sách vận tải hàng hóa (Phiên bản lịch sử 1.1)",
            "status": "SUPERSEDED", "visibility": "INTERNAL",
            "allowed_roles": ["DSP", "MGR", "ADM"],
            "applies_to": "Lịch sử kiểm toán (Đã thay thế bởi v2.0)",
            "reference_sources": [],
            "srs_adaptation_notes": "Bản SUPERSEDED theo File 08 Mục 8.2.",
            "content_md": """# [SUPERSEDED] POL-TRN-001 v1.1 — Chính Sách Vận Tải Hàng Hóa Nội Địa
> **CẢNH BÁO HIỆU LỰC:** Phiên bản này đã chuyển sang **`SUPERSEDED`** và bị thay thế bởi **`POL-TRN-001 v2.0 (ACTIVE)`**. Tuyệt đối không sử dụng làm căn cứ vận hành hoặc kiểm thử hiện hành.

Phiên bản 1.1 trước đây đã bổ sung yêu cầu POD điện tử nhưng chưa áp dụng cơ chế **khóa vật lý tài nguyên (`BR-09`)** chặn bắt đầu chuyến mới khi xe hoặc tài xế chưa hoàn tất giải phóng thực tế khỏi chuyến vận tải hoặc đơn thuê xe quá giờ trước đó.""",
        },
        {
            "doc_code": "POL-TRN-001", "doc_version": "2.0", "doc_type": "POL",
            "title": "Chính sách vận tải hàng hóa nội địa, Quy chuẩn bốc xếp & An toàn đội xe (Toàn văn)",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["DSP", "SAL", "MGR"],
            "applies_to": "TRN-02, TRN-03, TRN-04, TRN-05, BR-07, BR-08, BR-09",
            "reference_sources": _ref("lalamove_pricing_truck", "ahamove_boc_xep", "ahamove_truck_pricing", "lalamove_terms"),
            "srs_adaptation_notes": "Chuyển đổi toàn văn 09 cấp độ bốc xếp, thông số xe tải Hà Nội 1T/2T/5T, quy định liên lạc 3 cuộc/15 phút, niêm phong thùng xe và Quy tắc an toàn vận hành đội xe; loại bỏ hoàn toàn xe máy, hành khách, COD, giao nhiều điểm và ép mọi phụ phí qua duyệt MGR (SAL-08).",
            "content_md": build_full_freight_policy_md(),
        },
        {
            "doc_code": "SOP-TRN-001", "doc_version": "1.0", "doc_type": "SOP",
            "title": "Quy trình điều phối chuyến vận tải, Tiêu chuẩn POD & Xử lý khiếu nại (Toàn văn)",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["DSP", "SAL", "MGR"],
            "applies_to": "TRN-01 đến TRN-05, E2E-01",
            "reference_sources": _ref("lalamove_faq", "ahamove_truck_handbook"),
            "srs_adaptation_notes": "Kết hợp luồng FSM cứng của SRS với toàn văn Tiêu chuẩn ảnh xác minh giao nhận POD (hợp lệ vs bị từ chối) và Quy trình 4 bước giải quyết khiếu nại vận tải.",
            "content_md": build_full_freight_sop_md(),
        },
        {
            "doc_code": "TPL-TRN-001", "doc_version": "1.0", "doc_type": "TPL",
            "title": "Mẫu Biên bản giao nhận hàng hóa (POD) & Phiếu ghi nhận sự cố chuyến",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["DSP", "SAL", "MGR"],
            "applies_to": "TRN-03, TRN-04, TRN-05",
            "reference_sources": _ref("ghn_terms_protected", "lalamove_faq"),
            "srs_adaptation_notes": "Khớp đầy đủ trường bắt buộc của TRN-03 (nhận hàng), TRN-04 (giao hàng & POD <= 5MB) và TRN-05 (sự cố).",
            "content_md": """# TPL-TRN-001 — Mẫu Biên Bản Giao Nhận Hàng Hóa (POD) & Phiếu Sự Cố Chuyến

## Phần A — Xác nhận nhận hàng tại điểm lấy (`TRN-03` — Chuyển `PICKED_UP`)
- **Mã chuyến vận tải:** `TRN-YYYY-XXXX` | **Mã đơn dịch vụ:** `ORD-YYYY-XXXX`
- **Biển kiểm soát xe:** `...` (Tải trọng cho phép: `... kg`) | **Tài xế phụ trách:** `...`
- **Thời điểm nhận hàng thực tế:** `DD/MM/YYYY HH:mm` (`Asia/Ho_Chi_Minh`)
- **Họ tên người bàn giao hàng & SĐT:** `...`
- **Khối lượng thực tế kiểm tra:** `... kg` *(Bắt buộc `<= capacity_kg`; nếu vượt tải trọng thì KHÔNG xác nhận nhận hàng mà giữ `ASSIGNED` để đổi xe)*
- **Số lượng kiện/thùng/pallet & Mã kẹp chì niêm phong (nếu có):** `...`
- **Tình trạng bao bì khi nhận:** `[ ] Nguyên vẹn` | `[ ] Có dấu hiệu móp/rách (ghi rõ chi tiết & chụp ảnh đối chiếu)`
- **Ghi chú sai lệch so với mô tả ban đầu:** `...`

## Phần B — Biên bản giao hàng & Chứng từ POD (`TRN-04` — Chuyển `DELIVERED`)
- **Thời điểm giao hàng thực tế:** `DD/MM/YYYY HH:mm` *(Bắt buộc `>= thời điểm nhận hàng`)*
- **Họ tên người nhận hàng & Chức vụ/Đơn vị:** `...`
- **Kết quả kiểm đếm & Tình trạng giao nhận:** `[ ] Giao đủ, nguyên vẹn` | `[ ] Giao có ghi chú sai lệch/hư hỏng (lập biên bản sự cố kèm theo)`
- **Tệp đính kèm POD bắt buộc (`PDF`/`JPG`/`PNG <= 5 MB`):** Tối thiểu 01 tệp chụp rõ hàng hóa + số nhà/biển công ty điểm giao hoặc bản scan Biên bản giao nhận có chữ ký người nhận (tuân thủ quy chuẩn ảnh POD tại `SOP-TRN-001`).
- **Xác nhận chữ ký:** Đại diện bên giao (Tài xế đội xe SmartLogi) & Đại diện bên nhận hàng.

## Phần C — Phiếu ghi nhận & đóng Sự cố vận tải (`TRN-05`)
- **Mã chuyến:** `TRN-YYYY-XXXX` | **Trạng thái sự cố:** `OPEN` → `RESOLVED`
- **Phân loại sự cố:** Hỏng xe dọc đường / Kẹt xe nghiêm trọng quá ETA / Sai lệch khối lượng – quá tải / Không liên lạc được người nhận (sau tối thiểu 03 cuộc gọi trong 15 phút) / Hư hỏng – rách bao bì / Khác
- **Thời điểm phát sinh & Mô tả chi tiết hiện trường:** `...`
- **Đánh giá ảnh hưởng lịch xe tương lai:** Liệt kê danh sách booking kế tiếp bị ảnh hưởng (nếu kéo dài thời gian dự kiến kết thúc) để `DSP` chủ động điều chỉnh.
- **Nhân sự xử lý (`DSP`), Phương án khắc phục & Kết quả đóng sự cố (`RESOLVED`):** `...`""",
        },
        {
            "doc_code": "FAQ-TRN-001", "doc_version": "1.0", "doc_type": "FAQ",
            "title": "Câu hỏi thường gặp về Dịch vụ vận tải hàng hóa nội địa (Toàn văn)",
            "status": "ACTIVE", "visibility": "PUBLIC",
            "allowed_roles": ["DSP", "SAL", "MGR"],
            "applies_to": "TRN-01 đến TRN-05",
            "reference_sources": _ref("lalamove_faq", "ahamove_boc_xep", "ahamove_surcharges"),
            "srs_adaptation_notes": "Tổng hợp 13 câu hỏi chuyên sâu về đội xe 1T/2T/5T, thùng kín/bạt, 1 điểm lấy-1 điểm giao, hàng cấm, quá tải, phí chờ, BOT, bốc xếp, POD và quy trình khiếu nại.",
            "content_md": build_full_freight_faq_md(),
        },

        # =====================================================================
        # 04_Vehicle_Rental (4 records: 4 ACTIVE, 3 INTERNAL + 1 PUBLIC)
        # =====================================================================
        {
            "doc_code": "POL-RNT-001", "doc_version": "1.0", "doc_type": "POL",
            "title": "Chính sách cho thuê xe vận tải tự lái không kèm tài xế (Toàn văn)",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["DSP", "SAL", "MGR"],
            "applies_to": "RNT-01 đến RNT-05, BR-07, BR-08, BR-09, BR-14",
            "reference_sources": _ref("mioto_policies_spa", extra=[
                "Bộ luật Dân sự số 91/2015/QH13 & Luật Đường bộ Việt Nam (Quy định điều kiện người điều khiển xe thuê tự lái & cấm bố trí tài xế kèm theo)",
                "Thông lệ chuẩn ngành cho thuê xe tự lái Việt Nam (bàn giao km, nhiên liệu, ngoại quan, xử lý trả quá giờ)"
            ]),
            "srs_adaptation_notes": "Quy định đầy đủ chuẩn pháp lý & vận hành cho thuê xe tải tự lái tại Việt Nam; tuyệt đối không tự động tính phạt trả muộn (DSP đề nghị SAL-08 trình MGR duyệt), không quản lý đặt cọc trên hệ thống (BR-14), và không mặc nhiên lưu bản sao CCCD (RNT-03).",
            "content_md": """# POL-RNT-001 — Chính Sách Cho Thuê Xe Vận Tải Tự Lái (Không Kèm Tài Xế)

## 1. Phạm vi dịch vụ & Tuân thủ quy định pháp luật đường bộ
- Dịch vụ Cho thuê xe vận tải (`RENTAL`) cung cấp phương tiện vận tải **không kèm tài xế** cho khách hàng cá nhân hoặc doanh nghiệp tự tổ chức điều khiển phục vụ nhu cầu chở hàng hợp pháp.
- Tuân thủ Luật Đường bộ Việt Nam: SmartLogi **tuyệt đối không bố trí tài xế đi kèm** trong đơn thuê tự lái (nếu khách hàng cần tài xế của công ty, bắt buộc sử dụng dịch vụ Vận tải hàng hóa `TRANSPORT`).
- Người trực tiếp điều khiển phương tiện thuê do Khách hàng bố trí phải có **Giấy phép lái xe (GPLX) đúng hạng tải trọng xe, còn hiệu lực và đủ điều kiện lưu thông** theo quy định pháp luật; Khách hàng chịu trách nhiệm hoàn toàn về mọi vi phạm luật giao thông (kể cả phạt nguội) và an toàn phương tiện trong thời gian quản lý sử dụng xe.

## 2. Nguyên tắc giữ xe & Nguồn lịch dùng chung (RNT-01, RNT-02, BR-07, BR-08)
- Mỗi Đơn thuê xe đã xác nhận (`ORD-*` → `RNT-*`) gắn cố định duy nhất **01 phương tiện (`Vehicle`)** trong khung thời gian đặt trước nửa mở `[planned_start, planned_end)`.
- **Chỉ giữ xe cho đơn `CONFIRMED`:** Hệ thống tuyệt đối không cho phép giữ xe trực tiếp từ Yêu cầu website (`NEW`/`CLARIFYING`) hay Báo giá nháp (`DRAFT`).
- **Kiểm soát trùng lịch dùng chung (`BR-07`):** Mọi thao tác giữ xe đều kiểm tra chồng lịch đồng thời trên **tất cả chuyến Vận tải và tất cả đơn Thuê xe khác** của cùng biển kiểm soát xe. Chỉ xe ở trạng thái `ACTIVE` đủ loại/tải trọng và hoàn toàn trống lịch mới được giữ (`RESERVED`).
- **Thay đổi hoặc bỏ giữ xe trước bàn giao:** Khi hồ sơ còn ở trạng thái `RESERVED` (chưa bàn giao thực tế), Điều phối viên (`DSP`) được phép đổi sang xe khác phù hợp hoặc bỏ giữ xe đưa về `UNASSIGNED` kèm lý do trao đổi với Khách hàng. Việc bỏ giữ xe **không tự động hủy Đơn dịch vụ**.
- **Bảo dưỡng phương tiện (`BR-08`):** Không được chuyển xe sang trạng thái `MAINTENANCE` hoặc `INACTIVE` khi xe đang có lịch giữ/chuyến tương lai chưa được điều chỉnh xử lý.

## 3. Kiểm tra giao nhận xe — Công-tơ-mét, Nhiên liệu, Ngoại quan & Giấy tờ (RNT-03, RNT-04)
- Hai bên bắt buộc kiểm tra thực tế phương tiện tại bãi xe Long Biên và lập **02 biên bản hoàn toàn độc lập** theo mẫu `TPL-RNT-001`:
  1. **Biên bản Bàn giao xe (`HANDED_OVER` — Bất biến sau xác nhận):** Ghi nhận thời điểm giao thực tế, người đại diện nhận xe, chỉ số công-tơ-mét giao (`handover_km >= 0`), vạch nhiên liệu (thang 8 vạch / phần trăm), tình trạng thân vỏ/kính/đèn/lốp/thùng hàng/nội thất cabin, danh sách phụ kiện & giấy tờ xe hợp pháp đi kèm (bản sao chứng thực Giấy đăng ký xe, Giấy chứng nhận kiểm định còn hạn, Bảo hiểm TNDS bắt buộc), kèm **tối thiểu 01 ảnh chụp/PDF biên bản (`<= 5 MB`)**.
  2. **Biên bản Nhận lại xe (`RETURNED` — Lưu độc lập, cấm ghi đè biên bản bàn giao):** Ghi nhận thời điểm trả thực tế (`>= thời điểm giao` và `<= hiện tại`), người trả xe, chỉ số công-tơ-mét trả (`return_km >= handover_km`), vạch nhiên liệu lúc trả, đối chiếu tình trạng hư hỏng/trầy xước mới phát sinh, tình trạng vệ sinh thùng/cabin và **tối thiểu 01 ảnh chụp/PDF biên bản nhận lại (`<= 5 MB`)**.
- **Quy định về bảo vệ giấy tờ định danh (`RNT-03`):** Hệ thống **không mặc nhiên lưu trữ bản sao CCCD/CMND** của khách hàng thuê xe nếu hợp đồng thương mại không yêu cầu riêng và chưa có quy trình phân quyền/thời hạn lưu trữ được phê duyệt. Nhân viên chỉ đối chiếu trực tiếp bản gốc GPLX/giấy tờ ủy quyền tại thời điểm bàn giao.
- **Nguyên tắc nhiên liệu & vệ sinh:** Khách hàng nhận xe ở mức nhiên liệu nào cần hoàn trả ở mức nhiên liệu tương đương theo ghi nhận trên Biên bản bàn giao, và giữ gìn vệ sinh thùng hàng/cabin sạch sẽ (không chở hàng nặng mùi, hóa chất ăn mòn, hàng cấm).

## 4. Khóa vật lý khi quá hạn trả xe & Xử lý phụ phí phát sinh (BR-09, RNT-04, SAL-08, BR-14)
- **Khóa vật lý tài nguyên (`BR-09`):** Khi đã quá thời điểm hẹn trả (`planned_end`) mà xe chưa được xác nhận nhận lại thực tế (`RETURNED`), hệ thống tự động bật cờ **Quá hạn trả xe** và **chặn cứng mọi thao tác bàn giao (`HANDED_OVER`) hoặc nhận hàng vận tải (`PICKED_UP`) đối với biển kiểm soát xe đó** cho bất kỳ đơn kế tiếp nào.
- **Thông báo sớm khi phát sinh chậm trễ:** Nếu gặp tình huống bất khả kháng dẫn đến trả xe muộn giờ hẹn, Khách hàng có nghĩa vụ liên hệ sớm Hotline `1900-6868` hoặc Điều phối viên (`DSP`) để đánh giá ảnh hưởng tới các lịch thuê kế tiếp.
- **Không tự động tính tiền phạt trả muộn (`RNT-04`):** Khi nhận lại xe muộn, hệ thống tự động tính và hiển thị **số phút trả muộn** để hai bên đối chiếu minh bạch, nhưng **tuyệt đối không tự động tính tiền phạt hay tự cộng tiền vào công nợ**.
- **Quy trình phụ phí phát sinh (`SAL-08`):** Mọi khoản phụ phí phát sinh thực tế (quá giờ hẹn trả, chênh lệch thiếu nhiên liệu, vượt định mức km theo hợp đồng riêng nếu có, vệ sinh thùng xe đặc biệt hoặc bồi thường hư hỏng/mất phụ kiện ngoài hao mòn tự nhiên) đều phải được `DSP` lập **Đề nghị phụ phí (`PENDING`)** kèm ảnh đối chiếu 02 biên bản và chỉ có hiệu lực cộng vào Tổng phải thu khi **Quản lý (`MGR`) phê duyệt (`APPROVED`)**.
- **Quản lý đặt cọc thương mại (`BR-14`):** Phân hệ theo dõi thanh toán của hệ thống không ghi nhận các khoản đặt cọc hay tạm ứng thuê xe; nếu hợp đồng thương mại có thỏa thuận đặt cọc đảm bảo tài sản thì được quản lý bằng chứng từ kế toán/thủ quỹ độc lập ngoài hệ thống.

## 5. Hoàn tất hồ sơ thuê xe (RNT-05, BR-06)
- Chỉ được chuyển hồ sơ thuê xe sang `COMPLETED` khi xe đã `RETURNED`, có đầy đủ cả Biên bản bàn giao lẫn Biên bản nhận lại kèm tệp chứng từ hợp lệ, và **không còn bất kỳ đề nghị phụ phí nào ở trạng thái `PENDING`**. Hoàn tất vận hành độc lập với tình trạng thanh toán công nợ (`BR-06`).""",
        },
        {
            "doc_code": "SOP-RNT-001", "doc_version": "1.0", "doc_type": "SOP",
            "title": "Quy trình giữ xe, bàn giao, nhận lại và hoàn tất cho thuê xe tự lái",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["DSP", "SAL", "MGR"],
            "applies_to": "RNT-01 đến RNT-05, E2E-02",
            "reference_sources": _ref("mioto_policies_spa"),
            "srs_adaptation_notes": "Luồng FSM cứng UNASSIGNED -> RESERVED -> HANDED_OVER -> RETURNED -> COMPLETED với khóa vật lý BR-09 và phụ phí SAL-08.",
            "content_md": """# SOP-RNT-001 — Quy Trình Vận Hành Cho Thuê Xe Vận Tải Tự Lái

## 1. Bước 1 — Tiếp nhận & Tra cứu xe khả dụng (`UNASSIGNED`, `RNT-01`)
- Ngay khi `SAL` xác nhận đơn dịch vụ `RENTAL`, hệ thống tạo hồ sơ `RNT-*` ở trạng thái `UNASSIGNED` kèm loại xe/tải trọng yêu cầu và khung giờ `[planned_start, planned_end)`.
- `DSP` mở màn hình tra cứu xe trống lịch trên **nguồn lịch dùng chung**: hệ thống chỉ gợi ý các xe `ACTIVE` đáp ứng tải trọng và không giao nhau với bất kỳ lịch Vận tải hay Thuê xe nào khác.

## 2. Bước 2 — Giữ xe (`UNASSIGNED → RESERVED`, `RNT-02`)
- `DSP` chọn xe phù hợp và bấm **Giữ xe**; hệ thống ghi nhận booking khóa khung giờ `[planned_start, planned_end)` dưới cơ chế khóa chống đặt trùng đồng thời (`BR-07`).
- Trước khi bàn giao thực tế, `DSP` có thể đổi xe, điều chỉnh lịch (kiểm tra lại trùng lịch) hoặc gỡ giữ xe về `UNASSIGNED` kèm lý do (không tự hủy đơn).

## 3. Bước 3 — Bàn giao xe cho Khách hàng (`RESERVED → HANDED_OVER`, Đơn → `IN_PROGRESS`, `RNT-03`)
- Hệ thống tự động kiểm tra **khóa vật lý (`BR-09`)**: chặn bàn giao nếu xe vẫn đang `IN_USE` (chưa hoàn tất chuyến vận tải trước hoặc chưa `RETURNED` từ đơn thuê trước).
- `DSP` cùng người đại diện Khách hàng kiểm tra trực tiếp phương tiện tại bãi xe (đối chiếu GPLX hợp lệ, không mặc nhiên sao lưu CCCD), điền đầy đủ thông số **Biên bản bàn giao (`TPL-RNT-001` Phần A)**: thời điểm giao, người nhận, `handover_km >= 0`, mức nhiên liệu, ngoại quan, phụ kiện, và tải lên tối thiểu 01 ảnh/PDF biên bản (`<= 5 MB`).
- Sau khi xác nhận `HANDED_OVER`, dữ liệu Biên bản bàn giao trở nên **bất biến**.

## 4. Bước 4 — Nhận lại xe & Giải phóng tài nguyên (`HANDED_OVER → RETURNED`, `RNT-04`)
- Khi Khách hàng trả xe, `DSP` kiểm tra đối chiếu trực tiếp so với Phần A và lập **Biên bản nhận lại xe độc lập (`TPL-RNT-001` Phần B)**: thời điểm trả thực tế (`>= thời điểm giao` và `<= hiện tại`), người trả, `return_km >= handover_km`, mức nhiên liệu trả, tình trạng thân vỏ/phụ kiện và tối thiểu 01 ảnh/PDF biên bản nhận lại (`<= 5 MB`).
- Hệ thống tính hiển thị số phút trả muộn (nếu có — không tự tính phạt) và **giải phóng booking thực tế** của xe tại thời điểm nhận lại.
- Nếu phát hiện xe hư hỏng cần đưa đi sửa chữa: `DSP` kiểm tra và điều chuyển toàn bộ lịch giữ tương lai của xe đó trước khi chuyển trạng thái xe sang `MAINTENANCE` (`BR-08`).

## 5. Bước 5 — Xử lý phụ phí & Chốt hoàn tất (`RETURNED → COMPLETED`, `RNT-05`)
- Nếu có phát sinh trả muộn, thiếu nhiên liệu hoặc hư hỏng ngoài hao mòn thông thường, `DSP` lập **Đề nghị phụ phí (`SAL-08`)** kèm bằng chứng gửi `MGR` duyệt (`APPROVED`/`REJECTED`).
- Sau khi đủ 02 biên bản độc lập và không còn phụ phí `PENDING`, `DSP` bấm **Hoàn tất (`COMPLETED`)**. Hệ thống giữ độc lập trạng thái thanh toán để `FIN` tiếp tục theo dõi thu công nợ (`BR-06`).""",
        },
        {
            "doc_code": "TPL-RNT-001", "doc_version": "1.0", "doc_type": "TPL",
            "title": "Mẫu Biên bản bàn giao và Biên bản nhận lại xe vận tải tự lái (Chuẩn pháp lý)",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["DSP", "SAL", "MGR"],
            "applies_to": "RNT-03, RNT-04, RNT-05",
            "reference_sources": _ref("mioto_policies_spa", extra=[
                "Mẫu Biên bản bàn giao xe ô tô chuẩn pháp lý Việt Nam (Căn cứ Bộ luật Dân sự số 91/2015/QH13)"
            ]),
            "srs_adaptation_notes": "Mẫu biên bản đầy đủ 02 phần độc lập (Phần A Bàn giao bất biến RNT-03 & Phần B Nhận lại RNT-04), bỏ mục bắt buộc lưu bản sao CCCD để tuân thủ RNT-03.",
            "content_md": """# TPL-RNT-001 — Mẫu Biên Bản Bàn Giao & Biên Bản Nhận Lại Xe Vận Tải Tự Lái

> **Nguyên tắc chứng từ hệ thống (`RNT-03`, `RNT-04`):** Phần A (Bàn giao) và Phần B (Nhận lại) được lưu trữ thành **02 bản ghi chứng từ độc lập**, tuyệt đối không ghi đè dữ liệu bàn giao gốc. Mỗi phần bắt buộc đính kèm tối thiểu **01 tệp ảnh chụp hoặc bản scan PDF (`<= 5 MB`)**.

---

### CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM
**Độc lập – Tự do – Hạnh phúc**

## PHẦN A — BIÊN BẢN BÀN GIAO XE VẬN TẢI TỰ LÁI (Bất biến sau xác nhận `RNT-03`)
*Số: ……/BB-BGX | Mã hồ sơ thuê: `RNT-YYYY-XXXX` | Mã đơn dịch vụ: `ORD-YYYY-XXXX`*

- *Căn cứ Bộ luật Dân sự số 91/2015/QH13 của Quốc hội nước CHXHCN Việt Nam;*
- *Căn cứ Báo giá đã chấp thuận số `QUO-YYYY-XXXX` và Đơn dịch vụ số `ORD-YYYY-XXXX` giữa hai bên;*
- *Hôm nay, vào lúc …… giờ ……, ngày …… tháng …… năm 20……, tại Bãi xe Công ty TNHH Vận Tải & Kho Bãi SmartLogi (Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội), chúng tôi gồm:*

**1. BÊN GIAO XE (SMARTLOGI):**
- Đơn vị: Công ty TNHH Vận Tải & Kho Bãi SmartLogi | Hotline: `1900-6868`
- Nhân viên Điều phối bàn giao (`DSP`): Ông/Bà ……………………………… Chức vụ: Điều phối viên

**2. BÊN NHẬN XE (KHÁCH HÀNG):**
- Tên cá nhân / Doanh nghiệp (`CUS-*`): …………………………………………………………
- Người đại diện trực tiếp nhận xe: Ông/Bà ……………………………… SĐT: ……………………
- Kiểm tra trực tiếp GPLX phù hợp hạng xe (không lưu bản sao CCCD nếu hợp đồng không yêu cầu theo `RNT-03`): `[ ] Đã đối chiếu hợp lệ`

**I. Thông tin phương tiện & Thông số kỹ thuật tại thời điểm bàn giao:**
- Biển kiểm soát: `……………` | Loại xe / Tải trọng: `VAN_1T` / `TRUCK_2T` / `TRUCK_5T` (`……… kg`)
- Khung thời gian thuê đã chốt: Từ `…/…/…… …:…` đến `…/…/…… …:…` (`Asia/Ho_Chi_Minh`)
- **Chỉ số công-tơ-mét lúc giao (`handover_km >= 0`):** `………………… km`
- **Mức nhiên liệu lúc giao:** `……… / 8 vạch` (hoặc `……… %`)

**II. Bảng kiểm tra tình trạng thực tế phương tiện lúc bàn giao:**
| STT | Hạng mục kiểm tra | Tình trạng thực tế (Tốt / Trầy xước / Ghi chú vị trí cụ thể) | Bên giao | Bên nhận |
| :-: | :--- | :--- | :-: | :-: |
| 1 | Thân vỏ cabin, gương chiếu hậu, kính chắn gió, đèn pha/hậu/xi-nhan | | `[ ]` | `[ ]` |
| 2 | Thùng hàng (khóa cửa thùng, bản lề, sàn thùng, bạt/vách kín) | | `[ ]` | `[ ]` |
| 3 | Lốp xe và mâm xe (4/6 lốp chính + 01 lốp dự phòng, độ mòn, áp suất) | | `[ ]` | `[ ]` |
| 4 | Nội thất cabin (ghế ngồi, vô lăng, dây an toàn, điều hòa, thảm sàn) | | `[ ]` | `[ ]` |
| 5 | Hệ thống điện, còi, gạt nước, đồng hồ táp-lô, động cơ khởi động | | `[ ]` | `[ ]` |

**III. Phụ kiện & Hồ sơ giấy tờ xe bàn giao kèm theo:**
- **Phụ kiện:** Chìa khóa chính (`01`), Bộ đồ nghề & kích nâng thay lốp (`01`), Bình chữa cháy mini (`01`), Thiết bị giám sát hành trình/camera hành trình (nếu trang bị), Thẻ thu phí tự động ETC (ghi rõ số dư nếu có).
- **Giấy tờ xe hợp pháp đi kèm:** Bản sao chứng thực Giấy đăng ký xe (`[ ]`), Giấy chứng nhận kiểm định ATKT & BVMT còn hạn (`[ ]`), Giấy chứng nhận bảo hiểm TNDS bắt buộc còn hạn (`[ ]`).
- **Tệp đính kèm bắt buộc (`<= 5 MB`):** Ảnh chụp 4 góc xe, đồng hồ km + nhiên liệu và bản biên bản có chữ ký 02 bên.

**IV. Cam kết khi nhận xe:** Bên nhận xác nhận đã kiểm tra và nhận đủ phương tiện, phụ kiện, giấy tờ đúng hiện trạng trên; cam kết tự quản lý, không giao cho người không đủ GPLX điều khiển, không chở hàng cấm/quá tải và chịu trách nhiệm hoàn toàn về an toàn giao thông trong thời gian thuê.

| **ĐẠI DIỆN BÊN GIAO (`DSP`)** *(Ký, ghi rõ họ tên)* | **ĐẠI DIỆN BÊN NHẬN XE** *(Ký, ghi rõ họ tên)* |
| :---: | :---: |
| | |

---

## PHẦN B — BIÊN BẢN NHẬN LẠI XE VẬN TẢI TỰ LÁI (Độc lập — `RNT-04`)
*Số: ……/BB-NLX | Mã hồ sơ thuê: `RNT-YYYY-XXXX` | Liên kết Biên bản bàn giao số: ……/BB-BGX*

- **Thời điểm nhận lại xe thực tế:** `…:…` ngày `…/…/20……` *(Bắt buộc `>= thời điểm bàn giao` và `<= hiện tại`)*
- **Người đại diện trả xe:** Ông/Bà …………………………… | **Điều phối viên nhận lại (`DSP`):** Ông/Bà ……………………………
- **Đối chiếu thông số kỹ thuật:**
  - **Chỉ số công-tơ-mét lúc trả (`return_km >= handover_km`):** `………………… km` *(Quãng đường đã đi: `return_km − handover_km` km)*
  - **Mức nhiên liệu lúc trả:** `……… / 8 vạch` *(Chênh lệch so với lúc giao: `………`)*
  - **Số phút trả xe muộn so với `planned_end` (hệ thống tự tính hiển thị đối chiếu, KHÔNG tự tính phạt):** `……… phút`
- **Đối chiếu tình trạng phương tiện, thùng hàng, phụ kiện & giấy tờ lúc trả:**
  - `[ ]` Đầy đủ giấy tờ, phụ kiện; thân vỏ/lốp/thùng hàng đúng hiện trạng bàn giao (chỉ có hao mòn thông thường).
  - `[ ]` Có phát sinh hư hỏng, thiếu phụ kiện, thiếu nhiên liệu, vệ sinh đặc biệt hoặc trả xe muộn *(Mô tả chi tiết hiện trạng làm căn cứ lập Đề nghị phụ phí `SAL-08` trình Quản lý `MGR` phê duyệt):* ……………………………………………………………………………………………
- **Tệp đính kèm bắt buộc (`<= 5 MB`):** Ảnh chụp thực tế xe lúc trả, đồng hồ km + nhiên liệu và biên bản ký xác nhận 02 bên.

| **ĐẠI DIỆN BÊN TRẢ XE** *(Ký, ghi rõ họ tên)* | **ĐẠI DIỆN BÊN NHẬN LẠI (`DSP`)** *(Ký, ghi rõ họ tên)* |
| :---: | :---: |
| | |""",
        },
        {
            "doc_code": "FAQ-RNT-001", "doc_version": "1.0", "doc_type": "FAQ",
            "title": "Câu hỏi thường gặp về Dịch vụ cho thuê xe vận tải tự lái",
            "status": "ACTIVE", "visibility": "PUBLIC",
            "allowed_roles": ["DSP", "SAL", "MGR"],
            "applies_to": "RNT-01 đến RNT-05",
            "reference_sources": _ref("mioto_policies_spa"),
            "srs_adaptation_notes": "Giải đáp chuẩn không kèm tài xế, kiểm tra km/nhiên liệu, trả muộn qua phê duyệt MGR, đặt cọc ngoài hệ thống và bảo vệ giấy tờ định danh.",
            "content_md": """# FAQ-RNT-001 — Câu Hỏi Thường Gặp Về Cho Thuê Xe Vận Tải Tự Lái

### 1. Dịch vụ thuê xe tải của SmartLogi có kèm tài xế không?
**Không.** Dịch vụ Cho thuê xe (`RENTAL`) chỉ cung cấp phương tiện vận tải tự lái theo đúng quy định Luật Đường bộ. Nếu Quý khách cần xe kèm tài xế của công ty vận chuyển hàng hóa, vui lòng chọn dịch vụ **Vận tải hàng hóa nội địa (`TRANSPORT`)**.

### 2. Cần chuẩn bị giấy tờ gì khi đến nhận bàn giao xe tự lái?
Người trực tiếp điều khiển xe cần xuất trình bản gốc **Giấy phép lái xe (GPLX) đúng hạng tải trọng xe, còn hiệu lực** và thông tin xác nhận đại diện theo Đơn dịch vụ đã chốt (`ORD-*`). Theo chính sách bảo vệ dữ liệu (`RNT-03`, `POL-COM-001`), SmartLogi không mặc nhiên lưu trữ bản sao CCCD/CMND của khách nếu hợp đồng thương mại không có thỏa thuận riêng.

### 3. Thủ tục kiểm tra xe lúc nhận và lúc trả được thực hiện như thế nào?
Tại bãi xe Long Biên, Điều phối viên (`DSP`) và Khách hàng cùng kiểm tra trực tiếp thân vỏ, thùng hàng, lốp xe, nội thất, hệ thống điện, phụ kiện, giấy tờ xe, **chỉ số công-tơ-mét (km)** và **vạch nhiên liệu** rồi ký vào **Biên bản bàn giao** (lúc nhận) và **Biên bản nhận lại xe độc lập** (lúc trả) kèm hình ảnh đối chiếu rõ nét.

### 4. Quy định về nhiên liệu khi hoàn trả xe tự lái ra sao?
Quý khách nhận xe ở mức vạch nhiên liệu nào (được ghi rõ trên Biên bản bàn giao) vui lòng hoàn trả xe ở mức nhiên liệu tương đương. Trường hợp thiếu nhiên liệu hoặc xe quá bẩn cần vệ sinh đặc biệt, hai bên ghi nhận trên Biên bản nhận lại để làm căn cứ đối chiếu chi phí phát sinh minh bạch.

### 5. Nếu tôi gặp kẹt xe hoặc sự cố dẫn đến trả xe muộn hơn giờ hẹn thì tính phí thế nào?
Quý khách vui lòng báo sớm về **Hotline `1900-6868`** ngay khi dự kiến chậm giờ trả để công ty chủ động sắp xếp lịch các đơn kế tiếp. Khi nhận lại xe, hệ thống ghi nhận thời điểm thực tế và hiển thị số phút quá giờ hẹn để đối chiếu — **hệ thống không tự động trừ hay cộng tiền phạt**. Mọi khoản phụ phí quá giờ (nếu áp dụng theo hợp đồng) phải được lập đề nghị kèm biên bản và trình Quản lý (`MGR`) phê duyệt (`SAL-08`).

### 6. SmartLogi có thu tiền đặt cọc trên website khi tôi gửi yêu cầu thuê xe không?
**Không.** Khách hàng không phải nộp bất kỳ khoản tiền đặt cọc nào khi gửi yêu cầu tư vấn trên Website. Các điều kiện thương mại (nếu hợp đồng thuê xe riêng có yêu cầu bảo đảm tài sản) được nhân viên Kinh doanh (`SAL`) trao đổi rõ trước khi xác nhận báo giá và quản lý theo chứng từ kế toán độc lập.""",
        },

        # =====================================================================
        # 05_Transshipment_Warehouse (6 records: 5 ACTIVE + 1 SUPERSEDED)
        # =====================================================================
        {
            "doc_code": "POL-WHS-001", "doc_version": "1.0", "doc_type": "POL",
            "title": "Chính sách dịch vụ kho bãi trung chuyển ngắn hạn, Hạ tầng & Quy chuẩn đóng gói (Toàn văn)",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["WHS", "SAL", "DSP", "MGR"],
            "applies_to": "WHS-01 đến WHS-04, WHS-06, BR-10",
            "reference_sources": _ref("sec_warehouse_services", "sec_warehouse_pricing", "sec_warehouse_tips"),
            "srs_adaptation_notes": "Chuyển đổi toàn văn mô tả kho phân phối/kho chung, hạ tầng 5S/PCCC/côn trùng, tham chiếu tiện ích kho và toàn văn 06 nhóm quy chuẩn đóng gói – bảo quản – hàng cấm lưu kho; loại bỏ hoàn toàn kho lạnh, kho mát, kho mini tự quản, ô kệ chi tiết và các chi nhánh ngoài Hà Nội.",
            "content_md": build_full_warehouse_policy_md(),
        },
        {
            "doc_code": "POL-WHS-002", "doc_version": "1.0", "doc_type": "POL",
            "title": "Quy định tính tồn kho xác định và Điều chỉnh chứng từ kho đã xác nhận",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["WHS", "MGR"],
            "applies_to": "WHS-02, WHS-03, WHS-05, BR-11, BR-12",
            "reference_sources": ["Thông tư 200/2014/TT-BTC (Bộ Tài chính) — Nguyên tắc lập chứng từ và kiểm kê điều chỉnh hàng tồn kho"],
            "srs_adaptation_notes": "Siết chặt BR-11 (công thức tồn kho xác định, chống tồn âm đồng thời, bất biến phiếu POSTED) và BR-12 (điều chỉnh sai số lượng có MGR duyệt, không giảm nhập dưới lượng đã xuất).",
            "content_md": """# POL-WHS-002 — Quy Định Tính Tồn Kho & Điều Chỉnh Chứng Từ Đã Xác Nhận

## 1. Công thức tính tồn kho xác định theo từng dòng hàng (BR-11)
Đối với từng dòng hàng (`WarehouseLotLine`) trong một Lô kho (`LOT-*`), số lượng tồn kho hiện tại luôn được tính xác định theo duy nhất một đơn vị kiểm đếm cố định (`KIEN` / `THUNG` / `PALLET`):

> `Tồn hiện tại = Tổng Nhập (INBOUND POSTED) − Tổng Xuất (OUTBOUND POSTED) − Tổng Điều chỉnh giảm nhập (REDUCE_INBOUND POSTED) + Tổng Điều chỉnh hoàn xuất (REDUCE_OUTBOUND POSTED)`

- **Trạng thái Nháp (`DRAFT`):** Phiếu nhập hoặc phiếu xuất đang ở trạng thái `DRAFT` **tuyệt đối không làm thay đổi tồn kho** và **không giữ chỗ trước số lượng tồn**.
- **Chống tồn kho âm dưới tác vụ đồng thời (`NEG-12`):** Khi bấm `POST` phiếu xuất kho, hệ thống khóa giao dịch và kiểm tra lại số lượng tồn thực tế ngay tại thời điểm ghi sổ; nếu hai nhân viên kho cùng xác nhận xuất vượt quá số tồn hiện có, hệ thống chỉ cho phép giao dịch hợp lệ và chặn giao dịch gây âm tồn.
- **Tính bất biến của chứng từ `POSTED`:** Mọi phiếu nhập kho, phiếu xuất kho và phiếu điều chỉnh sau khi đã xác nhận (`POSTED`) đều **bất biến** — tuyệt đối không được chỉnh sửa nội dung hay xóa khỏi cơ sở dữ liệu (`BR-16`).

## 2. Nguyên tắc điều chỉnh chứng từ sai số lượng (BR-12 & WHS-05)
- **Phạm vi áp dụng duy nhất:** Phiếu điều chỉnh kho (`WHA-*`) chỉ dùng để sửa lỗi **ghi thừa số lượng** trên một phiếu nhập/xuất nguồn đã `POSTED` thuộc Đơn kho đang ở trạng thái **`IN_PROGRESS`**.
- **Các trường hợp KHÔNG ĐƯỢC dùng phiếu điều chỉnh:**
  - Khách nhập thêm hàng thực tế hoặc xuất thêm hàng thực tế → Bắt buộc lập Phiếu Nhập (`INBOUND`) hoặc Phiếu Xuất (`OUTBOUND`) mới.
  - Chuyển hàng hóa giữa hai Lô khác nhau hoặc giữa hai Khách hàng khác nhau → Nghiêm cấm.
  - Đổi mã hàng hoặc đổi đơn vị kiểm đếm của dòng hàng đã phát sinh giao dịch `POSTED` → Nghiêm cấm (`BR-10`).
  - Mở lại hoặc điều chỉnh Đơn kho đã chốt hoàn tất (`COMPLETED`) → Nghiêm cấm.
- **Quy trình 02 cấp kiểm soát (`WHS` đề nghị → `MGR` phê duyệt):**
  1. Nhân viên kho (`WHS`) lập phiếu điều chỉnh (`PENDING`) chọn đúng mã phiếu nguồn `POSTED`, dòng hàng, số lượng cần điều chỉnh (số nguyên dương), ghi rõ lý do sai sót và đính kèm bằng chứng kiểm đếm (`PDF`/`JPG`/`PNG <= 5 MB`).
  2. Duy nhất **Quản lý (`MGR`)** có quyền thẩm định bấm `APPROVED` (tự động ghi sổ `POSTED` cập nhật tồn kho) hoặc `REJECTED` kèm lý do.
  3. **Kiểm tra an toàn kép ngay tại thời điểm `MGR` duyệt:** Hệ thống tự động kiểm tra lại: **(a)** Tổng lượng điều chỉnh cộng dồn trên cùng dòng hàng của phiếu nguồn không vượt quá số lượng đã ghi trên phiếu nguồn, và **(b)** Nếu là điều chỉnh giảm nhập (`REDUCE_INBOUND`), số lượng nhập hiệu lực sau điều chỉnh không được nhỏ hơn tổng lượng hàng đã xuất thực tế (tuyệt đối không tạo ra tồn kho âm).""",
        },
        {
            "doc_code": "SOP-WHS-001", "doc_version": "1.0", "doc_type": "SOP",
            "title": "Quy trình nhập, xuất và đóng lô kho (Phiên bản lịch sử 1.0)",
            "status": "SUPERSEDED", "visibility": "INTERNAL",
            "allowed_roles": ["WHS", "MGR", "ADM"],
            "applies_to": "Lịch sử kiểm toán (Đã thay thế bởi v1.1)",
            "reference_sources": [],
            "srs_adaptation_notes": "Bản SUPERSEDED theo File 08 Mục 8.2.",
            "content_md": """# [SUPERSEDED] SOP-WHS-001 v1.0 — Quy Trình Nhập, Xuất Và Đóng Lô Kho
> **CẢNH BÁO HIỆU LỰC:** Phiên bản này đã chuyển sang **`SUPERSEDED`** và bị thay thế bởi **`SOP-WHS-001 v1.1 (ACTIVE)`**. Tuyệt đối không sử dụng làm căn cứ vận hành hoặc kiểm thử hiện hành.

Phiên bản 1.0 trước đây cho phép hệ thống tự động chốt đóng lô và chuyển đơn kho sang `COMPLETED` ngay khi số lượng tồn kho giảm về `0`, gây lỗi nghiệp vụ đối với các lô hàng nhập thành nhiều đợt (đợt 1 đã xuất hết trong khi đợt 2 đang trên đường về kho).""",
        },
        {
            "doc_code": "SOP-WHS-001", "doc_version": "1.1", "doc_type": "SOP",
            "title": "Quy trình nhập kho nhiều đợt, xuất từng phần và đóng lô trung chuyển",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["WHS", "SAL", "DSP", "MGR"],
            "applies_to": "WHS-01 đến WHS-06, E2E-03",
            "reference_sources": _ref("sec_warehouse_services", "sec_warehouse_tips"),
            "srs_adaptation_notes": "Bản ACTIVE v1.1 — nhấn mạnh tồn kho về 0 KHÔNG tự đóng đơn kho; WHS bắt buộc xác nhận thủ công hết đợt nhập và sạch chứng từ treo.",
            "content_md": """# SOP-WHS-001 v1.1 (ACTIVE) — Quy Trình Nhập, Xuất & Đóng Lô Kho Trung Chuyển

## 1. Bước 1 — Tiếp nhận & Chuẩn bị Lô hàng (`WAITING_RECEIPT`, `WHS-01`)
- Mỗi Đơn dịch vụ Kho (`ORD-*`) ở trạng thái `CONFIRMED` khởi tạo duy nhất **01 Lô hàng (`LOT-*`)** ở trạng thái `WAITING_RECEIPT` kèm danh sách các dòng hàng dự kiến (mã hàng, tên hàng, đơn vị cố định `KIEN`/`THUNG`/`PALLET`, số lượng dự kiến, khối lượng ước tính kg).
- Nhân viên kho (`WHS`) rà soát quy cách bảo quản (`storage_notes`), kiểm tra danh mục hàng cấm lưu kho (`POL-WHS-001`) và chuẩn bị khu vực tiếp nhận khô ráo, tuân thủ PCCC và tiêu chuẩn 5S.

## 2. Bước 2 — Nhập kho nhiều đợt (`WHS-02`)
- Khi xe chở hàng của khách đến Kho Long Biên, `WHS` thực hiện kiểm đếm thực tế, kiểm tra tình trạng bao bì và lập **Phiếu Nhập kho (`INBOUND`)** ở trạng thái `DRAFT` theo `TPL-WHS-001`.
- Trường hợp số lượng thực nhận chênh lệch so với số lượng dự kiến ban đầu, `WHS` ghi rõ lý do chênh lệch và chụp ảnh hiện trạng (nếu có rách/móp bao bì).
- Bấm **Xác nhận (`POST`)**: phiếu chuyển sang bất biến và cộng tồn kho chính xác theo từng dòng hàng. Phiếu nhập `POSTED` đầu tiên tự động chuyển Lô → **`IN_STORAGE`**, Đơn kho → **`IN_PROGRESS`** và bắt đầu ghi nhận thời điểm tính tuổi lưu kho (`first_inbound_at`). Lô có thể tiếp tục nhận thêm nhiều phiếu nhập ở các đợt kế tiếp.

## 3. Bước 3 — Xuất kho từng phần & Liên kết Vận tải (`WHS-03`, `WHS-04`)
- Khi có yêu cầu xuất toàn bộ hoặc xuất từng phần, `WHS` lập **Phiếu Xuất kho (`OUTBOUND`)** dạng `DRAFT`, ghi rõ người nhận/đơn vị nhận và số lượng xuất của từng dòng hàng.
- Nếu khách hàng sử dụng đồng thời chuyến vận tải của SmartLogi lấy hàng tại Kho Long Biên, `WHS` gắn Mã đơn vận tải (`ORD-*`) hợp lệ vào phiếu xuất (hệ thống tự xác thực cùng khách hàng, chưa `CANCELLED` và điểm lấy tại kho).
- Bấm **Xác nhận (`POST`)**: hệ thống kiểm tra chống tồn âm đồng thời (`BR-11`) và trừ tồn kho ngay lập tức. Việc `WHS` xác nhận xuất kho và `DSP` xác nhận nhận hàng lên xe (`PICKED_UP`) được thực hiện độc lập để bảo đảm tách bạch trách nhiệm.

## 4. Bước 4 — Xử lý sai lệch chứng từ (nếu phát sinh — `WHS-05`)
- Nếu phát hiện đã bấm `POST` thừa số lượng trên phiếu nhập/xuất, `WHS` lập Phiếu điều chỉnh (`WHA-*`) kèm lý do/bằng chứng chuyển Quản lý (`MGR`) duyệt theo `POL-WHS-002`.

## 5. Bước 5 — Chủ động đóng Lô và Kết thúc dịch vụ kho (`WHS-06`)
- **Nguyên tắc bắt buộc (cải tiến từ bản v1.0):** Khi tồn kho của tất cả các dòng hàng giảm về **`0`**, hệ thống **TUYỆT ĐỐI KHÔNG tự động đóng lô hay chuyển đơn sang `COMPLETED`** (vì khách có thể còn đợt nhập tiếp theo trong cùng đơn kho).
- Để chốt hoàn tất (`COMPLETED`), nhân viên kho (`WHS`) kiểm tra và thỏa mãn đủ **04 điều kiện**:
  1. Tồn kho hiện tại của mọi dòng hàng đều bằng **`0`**;
  2. Không còn phiếu nhập/xuất nào đang treo ở trạng thái **`DRAFT`**;
  3. Không còn phiếu điều chỉnh kho nào đang ở trạng thái **`PENDING`**;
  4. Không còn đề nghị phụ phí nào của đơn kho ở trạng thái **`PENDING`**.
- `WHS` tích xác nhận *"Không còn đợt nhập hàng tiếp theo"* và bấm **Chốt hoàn tất lô** → Lô và Đơn chuyển `COMPLETED` (độc lập trạng thái thanh toán theo `BR-06`).""",
        },
        {
            "doc_code": "TPL-WHS-001", "doc_version": "1.0", "doc_type": "TPL",
            "title": "Bộ mẫu Phiếu nhập kho (Mẫu 01-VT), Phiếu xuất kho (Mẫu 02-VT) & Phiếu điều chỉnh kho",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["WHS", "MGR"],
            "applies_to": "WHS-02, WHS-03, WHS-05, WHS-06",
            "reference_sources": [
                "Thông tư số 200/2014/TT-BTC ngày 22/12/2014 của Bộ Tài chính (Mẫu số 01-VT Phiếu nhập kho & Mẫu số 02-VT Phiếu xuất kho)"
            ],
            "srs_adaptation_notes": "Ánh xạ đầy đủ cấu trúc pháp lý Mẫu 01-VT & 02-VT sang chứng từ kho trung chuyển điện tử của SmartLogi; bỏ cột Tài khoản Nợ/Có và Đơn giá vốn kế toán do ngoài phạm vi phần mềm vận hành kho trung chuyển theo SRS.",
            "content_md": """# TPL-WHS-001 — Bộ Mẫu Chứng Từ Kho Trung Chuyển (Đối Chiếu Thông Tư 200/2014/TT-BTC)

> **Ghi chú chuyển đổi chuẩn SRS:** Bộ mẫu dưới đây kế thừa đầy đủ cấu trúc kiểm soát số lượng và trách nhiệm ký nhận của **Mẫu số 01-VT (Phiếu nhập kho)** và **Mẫu số 02-VT (Phiếu xuất kho)** ban hành kèm theo Thông tư 200/2014/TT-BTC của Bộ Tài chính, đồng thời lược bỏ các cột định khoản kế toán (`Nợ/Có`) và `Đơn giá vốn/Thành tiền hàng hóa` do Kho trung chuyển SmartLogi quản lý theo số lượng kiểm đếm (`KIEN`/`THUNG`/`PALLET`) của hàng khách gửi, không hạch toán giá vốn tồn kho.

---

## MẪU 1 — PHIẾU NHẬP KHO TRUNG CHUYỂN (`INBOUND` — Đối chiếu Mẫu số 01-VT)
- **Đơn vị quản lý kho:** Công ty TNHH Vận Tải & Kho Bãi SmartLogi — Kho trung chuyển Long Biên (`KHO-HN-01`, Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội).
- **Số phiếu hệ thống:** `WHD-YYYY-XXXX` | **Trạng thái:** `DRAFT` → `POSTED` (Bất biến sau `POST`)
- **Mã lô hàng:** `LOT-YYYY-XXXX` | **Mã đơn dịch vụ:** `ORD-YYYY-XXXX` | **Khách hàng:** `CUS-*`
- **Thời điểm thực nhập:** `…:…` ngày `…/…/20……` (`Asia/Ho_Chi_Minh`)
- **Họ và tên người giao hàng:** ……………………………………… **Biển số xe giao (nếu có):** …………………
- **Ghi chú kiểm đếm / Lý do chênh lệch so với dự kiến:** …………………………………………………………………

| STT | Mã hàng | Tên hàng hóa, quy cách đóng gói | Đơn vị tính cố định (`BR-10`) | SL dự kiến lô | SL thực nhập đợt này | Tình trạng bao bì khi nhập |
| :-: | :--- | :--- | :-: | :-: | :-: | :--- |
| 1 | `TP-001` | Hộp gia vị đóng kiện tiêu chuẩn | `KIEN` | 100 | 60 | Nguyên vẹn, khô ráo |
| 2 | `TP-002` | Bao gạo đóng pallet quấn màng PE | `PALLET` | 10 | 10 | Nguyên vẹn, chắc chắn |

- **Lưu ý không gộp tổng khác đơn vị:** Tuyệt đối không cộng `60 Kiện + 10 Pallet` thành một dòng tổng chung.
- **Số chứng từ / Tệp bằng chứng đính kèm (`PDF`/`JPG`/`PNG <= 5 MB`):** ………………………………………
- **Quy trình luân chuyển (bản in 03 liên khi cần ký tay):** Liên 1 lưu hồ sơ điều hành kho; Liên 2 lưu đối chiếu chứng từ điện tử trên hệ thống; Liên 3 giao Khách hàng / Người giao hàng.
- **Xác nhận chữ ký:** Người lập phiếu (`WHS`) | Người giao hàng | Thủ kho xác nhận `POSTED` (`WHS`).

---

## MẪU 2 — PHIẾU XUẤT KHO TRUNG CHUYỂN (`OUTBOUND` — Đối chiếu Mẫu số 02-VT)
- **Số phiếu hệ thống:** `WHD-YYYY-XXXX` | **Trạng thái:** `DRAFT` → `POSTED` (Bất biến sau `POST`)
- **Mã lô hàng:** `LOT-YYYY-XXXX` | **Mã đơn kho:** `ORD-YYYY-XXXX`
- **Mã đơn vận tải liên kết (tùy chọn — `WHS-04`):** `ORD-YYYY-XXXX` *(Phải cùng khách hàng, chưa `CANCELLED`, điểm lấy tại Kho Long Biên)*
- **Thời điểm thực xuất:** `…:…` ngày `…/…/20……` (`Asia/Ho_Chi_Minh`)
- **Họ và tên người nhận hàng / Đơn vị nhận:** ……………………………………… **Biển số xe nhận:** …………………
- **Địa điểm nhận / Ghi chú xuất hàng:** ……………………………………………………………………………………

| STT | Mã hàng | Tên hàng hóa | Đơn vị tính cố định (`BR-10`) | Tồn khả dụng trước xuất | SL thực xuất (`<= Tồn`) | Tình trạng bàn giao |
| :-: | :--- | :--- | :-: | :-: | :-: | :--- |
| 1 | `TP-001` | Hộp gia vị đóng kiện tiêu chuẩn | `KIEN` | 60 | 25 | Nguyên vẹn |

- **Tệp bằng chứng đính kèm (`<= 5 MB`):** Bản chụp phiếu xuất ký nhận hoặc ảnh bàn giao lên xe.
- **Xác nhận chữ ký:** Người lập phiếu (`WHS`) | Người nhận hàng / Tài xế | Thủ kho xác nhận `POSTED` (`WHS`).

---

## MẪU 3 — PHIẾU ĐỀ NGHỊ & PHÊ DUYỆT ĐIỀU CHỈNH CHỨNG TỪ KHO (`WHA-*` — `WHS-05`, `BR-12`)
- **Mã phiếu điều chỉnh:** `WHA-YYYY-XXXX` | **Trạng thái:** `PENDING` → `APPROVED` (`POSTED`) / `REJECTED`
- **Mã lô & Đơn kho (bắt buộc `IN_PROGRESS`):** `LOT-YYYY-XXXX` / `ORD-YYYY-XXXX`
- **Mã phiếu chứng từ nguồn bị ghi thừa (`POSTED`):** `WHD-YYYY-XXXX` (`INBOUND` hoặc `OUTBOUND`)
- **Loại điều chỉnh:** `REDUCE_INBOUND` (Giảm số lượng nhập ghi thừa) / `REDUCE_OUTBOUND` (Hoàn số lượng xuất ghi thừa)
- **Dòng hàng điều chỉnh:** Mã hàng / Tên hàng / Đơn vị tính cố định | **Số lượng điều chỉnh (nguyên dương):** `……`
- **Lý do sai lệch kiểm đếm chi tiết (bắt buộc):** ………………………………………………………………………
- **Tệp bằng chứng kiểm kê (`PDF`/`JPG`/`PNG <= 5 MB`):** ………………………………………………………………
- **Người đề nghị (`WHS`):** Họ tên, thời điểm | **Quyết định phê duyệt của Quản lý (`MGR`):** `APPROVED` / `REJECTED`, lý do, thời điểm duyệt *(Hệ thống tự kiểm tra không vượt phiếu nguồn và không làm tồn kho âm ngay tại lúc duyệt)*.""",
        },
        {
            "doc_code": "FAQ-WHS-001", "doc_version": "1.0", "doc_type": "FAQ",
            "title": "Câu hỏi thường gặp về Dịch vụ kho bãi trung chuyển ngắn hạn",
            "status": "ACTIVE", "visibility": "PUBLIC",
            "allowed_roles": ["WHS", "SAL", "DSP", "MGR"],
            "applies_to": "WHS-01 đến WHS-04, WHS-06",
            "reference_sources": _ref("sec_warehouse_services", "sec_warehouse_pricing", "sec_warehouse_tips"),
            "srs_adaptation_notes": "Giải đáp rõ kho khô trung chuyển tại Long Biên, không kho lạnh/kho mát/kho mini tự quản, không quy đổi đơn vị và cơ chế nhập nhiều đợt/xuất từng phần.",
            "content_md": """# FAQ-WHS-001 — Câu Hỏi Thường Gặp Về Kho Bãi Trung Chuyển Ngắn Hạn

### 1. Kho trung chuyển của SmartLogi đặt ở đâu và có đáp ứng xe tải lớn vào tận cửa không?
Kho trung chuyển duy nhất của SmartLogi đặt tại **Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội (`KHO-HN-01`)**. Kho có sàn chịu lực, sân bãi rộng cho xe tải `1 tấn`, `2 tấn`, `5 tấn` ra vào bốc xếp tận cửa, trang bị PCCC tự động, camera an ninh bảo vệ `24/24` và xử lý mối mọt định kỳ hàng tháng.

### 2. Kho SmartLogi có nhận lưu thực phẩm đông lạnh, mỹ phẩm cần kho mát hay hóa chất không?
**Không.** Kho Long Biên là **kho khô trung chuyển ngắn hạn**; hiện tại công ty không cung cấp dịch vụ kho lạnh (`-10°C..10°C`), kho mát điều hòa (`18°C..25°C`), kho mini tự quản chìa khóa riêng, và tuyệt đối từ chối lưu trữ hóa chất độc hại, chất dễ cháy nổ, động vật sống hoặc hàng cấm lưu thông.

### 3. Hàng hóa của tôi có thể gửi nhập kho thành nhiều đợt và rút xuất lẻ từng phần không?
**Có.** Mỗi Đơn kho đã xác nhận tạo 01 Lô hàng (`LOT-*`) hỗ trợ nhập kho thành nhiều đợt và xuất kho từng phần linh hoạt. Mỗi lần nhập hoặc xuất đều có phiếu xác nhận (`WHD-*`) cập nhật số tồn kho chính xác theo từng dòng hàng.

### 4. Tại sao Kho không gộp chung số Kiện và số Pallet thành một tổng số lượng duy nhất?
Theo nguyên tắc quản lý tồn kho minh bạch (`BR-10`), mỗi dòng hàng gắn cố định một đơn vị đếm chuẩn (`KIEN`, `THUNG`, hoặc `PALLET`). Hệ thống **không gộp khác đơn vị và không tự động quy đổi** nhằm bảo đảm tính chính xác tuyệt đối khi kiểm đếm xuất nhập và đối chiếu chứng từ với khách hàng.

### 5. Tôi có thể nhờ xe vận tải của SmartLogi lấy hàng trực tiếp từ Kho Long Biên đi giao cho đối tác không?
**Có.** Khi Quý khách đặt đơn dịch vụ Vận tải (`TRANSPORT`) có điểm lấy hàng tại Kho Long Biên, nhân viên kho (`WHS`) có thể liên kết trực tiếp Phiếu xuất kho với Đơn vận tải cùng khách hàng (`WHS-04`) giúp phối hợp giao nhận nhanh chóng, trong khi hai đơn vẫn giữ công nợ và chứng từ minh bạch độc lập.

### 6. Khi tôi đã rút hết toàn bộ hàng trong lô (tồn bằng 0) thì đơn kho có tự động đóng ngay không?
**Không tự động đóng.** Nếu Quý khách còn dự kiến gửi thêm đợt hàng mới trong cùng đơn kho thì lô vẫn mở để tiếp nhận. Chỉ khi Quý khách xác nhận đã kết thúc nhu cầu lưu kho (không còn đợt nhập tiếp theo), tồn mọi dòng về `0` và không còn chứng từ/phụ phí treo, nhân viên kho (`WHS`) mới chủ động chốt hoàn tất đơn (`WHS-06`).""",
        },

        # =====================================================================
        # 06_Payment_Tracking (4 records: 4 ACTIVE, 3 INTERNAL + 1 PUBLIC)
        # =====================================================================
        {
            "doc_code": "POL-PAY-001", "doc_version": "1.0", "doc_type": "POL",
            "title": "Chính sách quản lý khoản phải thu, ghi nhận thanh toán và đảo giao dịch",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["FIN", "SAL", "MGR"],
            "applies_to": "PAY-01 đến PAY-04, BR-06, BR-13, BR-14",
            "reference_sources": _ref("lalamove_terms"),
            "srs_adaptation_notes": "Bám sát 100% BR-06, BR-13, BR-14 (không tích hợp ngân hàng tự động, không đặt cọc/tạm ứng, cấm thu vượt sinh số dư âm, đảo toàn phần tối đa 01 lần).",
            "content_md": """# POL-PAY-001 — Chính Sách Quản Lý Khoản Phải Thu & Đối Chiếu Thanh Toán

## 1. Công thức tính Phải thu & Độc lập với tiến độ vận hành (BR-06, BR-13)
- **Đối với Đơn dịch vụ chưa hủy (`CONFIRMED` / `IN_PROGRESS` / `COMPLETED`):**
  - `Tổng phải thu = Giá báo giá đã chốt (quoted_total_vnd) + Tổng các khoản phụ phí ở trạng thái APPROVED`
  - `Tổng đã thu hiệu lực = Tổng các khoản thu (RECEIPT POSTED) − Tổng các bản ghi đảo (REVERSAL POSTED)`
  - `Còn phải thu = Tổng phải thu − Tổng đã thu hiệu lực`
  - Phụ phí đang chờ duyệt (`PENDING`) hoặc bị từ chối (`REJECTED`) **không** được tính vào Tổng phải thu.
- **Đối với Đơn đã hủy hợp lệ (`CANCELLED` theo `BR-15`):** Khoản phải thu hiệu lực tự động về **`0 VND`** (trạng thái thanh toán `NOT_APPLICABLE`), giữ nguyên giá báo giá gốc cho mục đích kiểm toán lịch sử và loại hoàn toàn khỏi báo cáo tổng công nợ cần thu.
- **Độc lập Vận hành – Tài chính (`BR-06`):** Đơn vận tải, thuê xe hoặc kho hoàn toàn có thể chốt `COMPLETED` khi khách chưa thanh toán đủ (công nợ trả sau theo `payment_due_date`), và ngược lại khách có thể thanh toán trước 100% trong khi đơn đang thực hiện. Nếu sau khi đã `PAID` phát sinh thêm phụ phí `APPROVED`, trạng thái thanh toán tự động chuyển về `PARTIALLY_PAID` để tiếp tục thu phần phát sinh.

## 2. Quy định ghi nhận thanh toán thủ công & Chống thu vượt (BR-14, PAY-02)
- Phân hệ theo dõi thanh toán **không tích hợp cổng thanh toán trực tuyến, ví điện tử hay tự động đồng bộ sao kê ngân hàng**; bộ phận Tài chính (`FIN`) chủ động đối chiếu chứng từ thu thực tế (phiếu thu tiền mặt hoặc sao kê ngân hàng) rồi ghi nhận thủ công lên hệ thống.
- **Phương thức hợp lệ:**
  - `CASH` (Tiền mặt VND);
  - `BANK_TRANSFER` (Chuyển khoản ngân hàng — **bắt buộc nhập `Mã tham chiếu giao dịch ngân hàng`**, hệ thống chặn trùng mã tham chiếu trên cùng một đơn dịch vụ).
- **Cấm thu vượt số còn phải thu (Chống số dư âm):** Hệ thống kiểm tra khóa đồng thời ngay tại thời điểm ghi sổ, tuyệt đối chặn mọi giao dịch khiến `Tổng đã thu hiệu lực > Tổng phải thu` (kể cả khi 02 nhân viên `FIN` cùng thao tác đồng thời).
- **Không theo dõi đặt cọc/tạm ứng trên hệ thống:** Hệ thống chỉ ghi nhận thanh toán cho Đơn dịch vụ đã xác nhận (`ORD-*`), không lưu tiền cọc trước khi có đơn hay giữ tiền thừa của khách.

## 3. Quy định Đảo khoản thu nhập sai (BR-14, PAY-03)
- Mọi bản ghi thu tiền đã xác nhận (`POSTED`) đều **bất biến** — không được sửa số tiền hay xóa bản ghi.
- Khi phát hiện sai sót nhập liệu (nhập nhầm đơn, nhầm số tiền hoặc nhầm phương thức), nhân viên `FIN` lập **Bản ghi đảo toàn phần (`REVERSAL`)** liên kết trực tiếp tới khoản thu gốc kèm **lý do chi tiết bắt buộc**.
- **Ràng buộc chống đảo lặp:** Mỗi khoản thu gốc chỉ được đảo **tối đa 01 lần** và **không được đảo một bản ghi đảo**. Nếu cần ghi lại số tiền đúng sau khi đảo, nhân viên `FIN` tạo một khoản thu mới hợp lệ.
- **Lưu ý nghiệp vụ:** Bản ghi đảo là thao tác đính chính sổ theo dõi thanh toán nội bộ, **không phải lệnh hoàn tiền qua ngân hàng** và không thay thế biên bản điều chỉnh hóa đơn GTGT.

## 4. Quy định Cờ quá hạn thanh toán (PAY-04)
- Một đơn dịch vụ bị đánh dấu **Quá hạn thanh toán (`is_overdue = true`)** khi và chỉ khi: Đơn chưa bị `CANCELLED`, `Còn phải thu > 0`, và **`Ngày hiện tại (theo Asia/Ho_Chi_Minh) > payment_due_date`**.
- Đúng ngày đến hạn (`today == payment_due_date`) **chưa** tính là quá hạn.""",
        },
        {
            "doc_code": "SOP-PAY-001", "doc_version": "1.0", "doc_type": "SOP",
            "title": "Quy trình ghi nhận thu tiền, đảo giao dịch nhập sai và đối chiếu công nợ",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["FIN", "MGR"],
            "applies_to": "PAY-01 đến PAY-04",
            "reference_sources": [],
            "srs_adaptation_notes": "Bao gồm ví dụ đối chiếu số liệu chuẩn theo 06_Payment_Tracking.pdf.",
            "content_md": """# SOP-PAY-001 — Quy Trình Ghi Nhận Thu, Đảo Giao Dịch & Đối Chiếu Công Nợ

## 1. Bước 1 — Kiểm tra hồ sơ công nợ đơn dịch vụ (`PAY-01`)
- Nhân viên Tài chính (`FIN`) mở danh sách công nợ theo Đơn dịch vụ (`CONFIRMED`/`IN_PROGRESS`/`COMPLETED`), rà soát giá báo giá đã chốt, danh sách phụ phí `APPROVED` (bỏ qua `PENDING`/`REJECTED`), ngày đến hạn thanh toán và số tiền còn phải thu.

## 2. Bước 2 — Ghi nhận khoản thu (`PAY-02`)
- Sau khi nhận được tiền mặt có phiếu thu hoặc đối chiếu tiền về sao kê tài khoản ngân hàng công ty, `FIN` bấm **Ghi nhận thu tiền**:
  - Nhập số tiền nguyên dương (VND `<= Còn phải thu`), thời điểm thu thực tế (`<= hiện tại`), phương thức (`CASH` hoặc `BANK_TRANSFER`).
  - Nếu là `BANK_TRANSFER`, bắt buộc nhập **Mã tham chiếu giao dịch ngân hàng** (ví dụ mã bút toán sao kê `VCB-...`) và tải lên ảnh/PDF ủy nhiệm chi nếu có (`<= 5 MB`).
- Hệ thống tự cập nhật `Đã thu`, `Còn phải thu` và trạng thái thanh toán (`UNPAID` → `PARTIALLY_PAID` → `PAID`).

## 3. Bước 3 — Xử lý đính chính khi nhập sai bằng Bản ghi đảo (`PAY-03`)
- Nếu phát hiện nhập nhầm khoản thu `POSTED`, `FIN` mở đúng khoản thu gốc (chưa từng bị đảo), chọn **Đảo toàn phần**, nhập lý do sai sót cụ thể và xác nhận.
- Hệ thống sinh bản ghi `REV-*` tương ứng toàn bộ số tiền của khoản thu gốc, hoàn lại số dư `Còn phải thu` và cập nhật lại trạng thái thanh toán.

## 4. Bước 4 — Theo dõi đơn quá hạn thanh toán (`PAY-04`)
- Hằng ngày (sau 00:00 giờ `Asia/Ho_Chi_Minh`), `FIN` lọc bộ lọc **Quá hạn thanh toán** để phối hợp nhân viên Kinh doanh (`SAL`) nhắc đối chiếu công nợ với Khách hàng.

## 5. Ví dụ đối chiếu chuẩn (Kiểm tra tính nhất quán `BR-13`, `BR-14`)
- Đơn dịch vụ `ORD-2026-0001` chốt Báo giá = `2.000.000 VND`.
- Phát sinh 01 phụ phí chờ xe `200.000 VND` đã được `MGR` duyệt (`APPROVED`) và 01 phụ phí bốc xếp `100.000 VND` đang chờ duyệt (`PENDING`).
  - ⇒ `Tổng phải thu` = `2.000.000 + 200.000` = **`2.200.000 VND`** *(không cộng `100.000 VND` đang `PENDING`)*.
- `FIN` ghi nhận thu đợt 1 (`PAY-1`) = `1.000.000 VND` (`BANK_TRANSFER`, mã `VCB-001`).
  - ⇒ `Đã thu` = `1.000.000 VND` | `Còn phải thu` = `1.200.000 VND` | Trạng thái: **`PARTIALLY_PAID`**.
- Phát hiện nhập nhầm đơn, `FIN` đảo toàn phần `PAY-1` (sinh `REV-1` = `1.000.000 VND`).
  - ⇒ `Đã thu` = `0 VND` | `Còn phải thu` = `2.200.000 VND` | Trạng thái: **`UNPAID`**.""",
        },
        {
            "doc_code": "TPL-PAY-001", "doc_version": "1.0", "doc_type": "TPL",
            "title": "Mẫu Phiếu ghi nhận thu tiền và Phiếu đính chính (đảo khoản thu)",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["FIN", "MGR"],
            "applies_to": "PAY-02, PAY-03, PAY-04",
            "reference_sources": [],
            "srs_adaptation_notes": "Ghi rõ không phải hóa đơn GTGT hay lệnh hoàn tiền ngân hàng.",
            "content_md": """# TPL-PAY-001 — Mẫu Phiếu Ghi Nhận Thu & Đính Chính Thanh Toán Nội Bộ

> **Lưu ý pháp lý:** Các chứng từ theo dõi dưới đây phục vụ quản trị công nợ nội bộ trên hệ thống SmartLogi; **không thay thế Hóa đơn GTGT điện tử** và **không phải lệnh hoàn tiền qua ngân hàng**.

## Phần A — Phiếu ghi nhận khoản thu (`PAY-*` — `RECEIPT POSTED`)
- **Mã giao dịch thu:** `PAY-YYYY-XXXX` | **Mã đơn dịch vụ:** `ORD-YYYY-XXXX` | **Khách hàng:** `CUS-*`
- **Số tiền thu (VND nguyên dương, `<= Còn phải thu`):** `…………………… VND`
- **Thời điểm thu thực tế:** `DD/MM/YYYY HH:mm` (`Asia/Ho_Chi_Minh`)
- **Phương thức thu:** `[ ] CASH (Tiền mặt)` | `[ ] BANK_TRANSFER (Chuyển khoản ngân hàng)`
- **Mã tham chiếu giao dịch ngân hàng (bắt buộc khi `BANK_TRANSFER`, chống trùng trên đơn):** `……………………`
- **Tệp chứng từ đối chiếu đính kèm (`PDF`/`JPG`/`PNG <= 5 MB`):** Ủy nhiệm chi / ảnh biên lai / phiếu thu
- **Ghi chú & Nhân viên Tài chính ghi nhận (`FIN`):** Họ tên, thời điểm ghi sổ.

## Phần B — Phiếu đính chính / Đảo toàn phần khoản thu (`REV-*` — `REVERSAL POSTED`)
- **Mã bản ghi đảo:** `REV-YYYY-XXXX` | **Liên kết Mã khoản thu gốc:** `PAY-YYYY-XXXX` *(chưa từng bị đảo)*
- **Số tiền đảo (toàn phần 100% khoản thu gốc):** `…………………… VND`
- **Lý do sai sót chi tiết (bắt buộc):** *(ghi rõ nhập nhầm đơn / nhầm số tiền / nhầm phương thức)*
- **Nhân viên Tài chính thực hiện (`FIN`):** Họ tên, thời điểm lập bản ghi đảo.""",
        },
        {
            "doc_code": "FAQ-PAY-001", "doc_version": "1.0", "doc_type": "FAQ",
            "title": "Câu hỏi thường gặp về Thanh toán và Công nợ dịch vụ",
            "status": "ACTIVE", "visibility": "PUBLIC",
            "allowed_roles": ["FIN", "SAL", "MGR"],
            "applies_to": "PAY-01 đến PAY-04",
            "reference_sources": [],
            "srs_adaptation_notes": "Giải thích rõ chuyển khoản/tiền mặt, thanh toán nhiều đợt, không thu hộ COD, không tích hợp cổng thanh toán/ví điện tử.",
            "content_md": """# FAQ-PAY-001 — Câu Hỏi Thường Gặp Về Thanh Toán Dịch Vụ

### 1. Hệ thống có hỗ trợ thanh toán trực tuyến bằng thẻ ngân hàng hoặc ví điện tử trên website không?
**Không.** Hiện tại Khách hàng thanh toán bằng **Chuyển khoản ngân hàng** theo thông tin tài khoản công ty ghi trên Báo giá chính thức (`QUO-*`) hoặc bằng **Tiền mặt (VND)** có chứng từ xác nhận. Bộ phận Tài chính (`FIN`) đối chiếu chứng từ thực tế và cập nhật tình trạng thanh toán của đơn.

### 2. Tôi có thể thanh toán giá trị đơn dịch vụ thành nhiều đợt được không?
**Có.** Hệ thống hỗ trợ ghi nhận từng đợt thanh toán (ví dụ thanh toán 50% khi xác nhận và 50% theo ngày đến hạn thanh toán trên đơn) cho tới khi hoàn tất 100% tổng phải thu.

### 3. Khi chuyển khoản thanh toán tôi cần ghi nội dung như thế nào để được đối chiếu nhanh?
Quý khách vui lòng ghi rõ **Mã đơn dịch vụ (`ORD-YYYY-XXXX`)** và tên người/đơn vị thanh toán trong phần nội dung chuyển khoản để bộ phận Tài chính (`FIN`) đối chiếu chính xác mã giao dịch ngân hàng.

### 4. Công ty có hỗ trợ thu hộ tiền hàng (COD) từ người nhận hàng không?
**Không.** SmartLogi không cung cấp dịch vụ thu hộ tiền hàng (COD). Mọi khoản cước vận tải, thuê xe hoặc lưu kho được thanh toán trực tiếp giữa Khách hàng đặt dịch vụ và Công ty theo Đơn dịch vụ đã xác nhận.""",
        },

        # =====================================================================
        # 07_Administration_and_Reporting (5 records: 4 ACTIVE + 1 SUPERSEDED)
        # =====================================================================
        {
            "doc_code": "POL-ADM-001", "doc_version": "1.0", "doc_type": "POL",
            "title": "Quy định an toàn tài khoản nội bộ, phiên đăng nhập và tệp đính kèm",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["ADM", "MGR"],
            "applies_to": "ADM-01, ADM-02, NFR-01, NFR-02, NFR-07",
            "reference_sources": _ref("lalamove_privacy"),
            "srs_adaptation_notes": "Áp dụng cứng ADM-01 (scrypt, khóa 5 lần/15p, idle 30p), ADM-02 (bảo vệ ADM cuối cùng), NFR-07 (PDF/JPG/PNG <= 5MB magic bytes).",
            "content_md": """# POL-ADM-001 — Quy Định An Toàn Tài Khoản, Phiên Đăng Nhập & Tệp Đính Kèm

## 1. Quản lý mật khẩu và Bảo vệ đăng nhập (`ADM-01`)
- Mọi mật khẩu tài khoản nội bộ được băm bằng thuật toán mật mã mạnh **`scrypt`** kèm giá trị `salt` ngẫu nhiên riêng biệt; tuyệt đối không lưu mật khẩu dạng văn bản rõ hay ghi mật khẩu vào nhật ký log.
- Mật khẩu đạt yêu cầu độ phức tạp tối thiểu (tối thiểu 8 ký tự gồm chữ hoa, chữ thường, chữ số và ký tự đặc biệt). Trên môi trường vận hành chính thức (production), tuyệt đối không sử dụng tài khoản mặc định với mật khẩu công khai; tài khoản mới tạo hoặc đặt lại mật khẩu phải đổi mật khẩu ở lần đăng nhập kế tiếp (`must_change_password`).
- **Chống dò mật khẩu:** Đăng nhập sai liên tiếp **05 lần trong vòng 15 phút** sẽ tự động tạm khóa đăng nhập tài khoản trong **15 phút** và ghi nhật ký sự kiện bảo mật.
- **Thời gian phiên không hoạt động (`Idle Timeout`):** Phiên làm việc nội bộ tự động hết hiệu lực sau **30 phút** không phát sinh thao tác, yêu cầu nhân sự đăng nhập lại.

## 2. Quản trị vòng đời tài khoản & Bảo vệ Quản trị viên cuối cùng (`ADM-02`)
- Quản trị viên (`ADM`) có quyền tạo mới tài khoản nhân sự, gán hoặc thu hồi vai trò (`SAL`, `DSP`, `WHS`, `FIN`, `MGR`, `ADM`), khóa/mở khóa tài khoản và đặt lại mật khẩu.
- **Hiệu lực tức thời:** Thao tác khóa tài khoản, thu hồi vai trò hoặc đặt lại mật khẩu phải có hiệu lực ngay trên yêu cầu API tiếp theo (thu hồi phiên cũ ngay lập tức).
- **Quy tắc bảo vệ hệ thống:** Hệ thống **nghiêm cấm khóa hoặc tước vai trò `ADM` của tài khoản Quản trị viên đang hoạt động cuối cùng** để tránh mất hoàn toàn quyền quản trị hệ thống.

## 3. Kiểm soát an toàn tệp chứng từ đính kèm (`NFR-07`)
- Các tệp đính kèm nghiệp vụ (chứng từ chấp thuận báo giá, bằng chứng phụ phí, POD vận tải, biên bản bàn giao/nhận lại xe, chứng từ nhập/xuất/điều chỉnh kho, chứng từ thu tiền) chỉ chấp nhận **03 định dạng chuẩn: `PDF`, `JPG`, `PNG`** với dung lượng tối đa **`5 MB / tệp`**.
- Máy chủ bắt buộc kiểm tra **định dạng tệp thực tế (magic bytes)** chứ không tin vào phần mở rộng tên tệp do trình duyệt gửi lên.
- Mọi tệp hợp lệ được lưu ngoài thư mục thực thi web với **tên ngẫu nhiên (UUID)**, thiết lập quyền chỉ đọc dữ liệu, và mọi yêu cầu tải xuống đều phải đi qua API kiểm tra xác thực & phân quyền vai trò tại Backend (`NFR-01`).""",
        },
        {
            "doc_code": "POL-ADM-002", "doc_version": "1.0", "doc_type": "POL",
            "title": "Quy định định nghĩa chỉ số Dashboard và nguyên tắc đối chiếu báo cáo",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["MGR", "FIN", "SAL", "ADM"],
            "applies_to": "ADM-05, ADM-06, PAY-04, BR-06, BR-10, BR-13",
            "reference_sources": [],
            "srs_adaptation_notes": "Phân biệt cứng Snapshot vs Phát sinh theo kỳ, tính trọn ngày kết thúc Asia/Ho_Chi_Minh, chống đếm đôi đơn nhiều dòng phí, bảo vệ CSV Formula Injection.",
            "content_md": """# POL-ADM-002 — Quy Định Chỉ Số Dashboard & Nguyên Tắc Đối Chiếu Báo Cáo

## 1. Phân biệt bắt buộc: Chỉ số Hiện trạng (Snapshot) vs Chỉ số Phát sinh theo kỳ
1. **Chỉ số Hiện trạng (`Snapshot` — luôn phản ánh đúng thực tại lúc xem, KHÔNG bị cắt ngầm theo khoảng ngày lọc):**
   - Số lượng Yêu cầu mới (`NEW`) và yêu cầu chưa có nhân viên Kinh doanh phụ trách;
   - Số lượng Phương tiện theo trạng thái (`ACTIVE`, đang thực hiện `IN_USE`, bảo dưỡng `MAINTENANCE`, ngừng dùng `INACTIVE`);
   - Số lượng Lô kho đang lưu trữ (`IN_STORAGE`) và tổng tồn kho tách riêng từng đơn vị đếm (`KIEN`, `THUNG`, `PALLET`);
   - Tổng số tiền **Còn phải thu** toàn công ty và số lượng **Đơn quá hạn thanh toán** tại ngày hiện tại.
2. **Chỉ số Phát sinh theo kỳ (`Period Metrics` — lọc trọn vẹn từ `00:00:00` ngày bắt đầu đến `23:59:59` ngày kết thúc theo múi giờ `Asia/Ho_Chi_Minh`):**
   - Số yêu cầu mới phát sinh: tính theo **ngày tạo yêu cầu (`created_at`)**;
   - Số đơn dịch vụ mới xác nhận: tính theo **ngày xác nhận đơn (`confirmed_at`)**;
   - Số đơn hoàn tất: tính theo **ngày hoàn tất vận hành (`completed_at`)**;
   - Tổng số tiền đã thu thực tế trong kỳ: tính theo **ngày thu thực tế (`paid_at`)** của các khoản thu `POSTED` trừ đi các bản ghi đảo `REVERSAL` trong kỳ.

## 2. Nguyên tắc đối chiếu chống sai lệch số liệu
- **Chống đếm trùng (`Anti-Double-Counting`):** Khi thống kê số đơn hoặc tổng giá trị đơn dịch vụ, tuyệt đối không để phép nối bảng nhiều dòng báo giá (`QuoteLine`), nhiều phụ phí (`Surcharge`) hoặc nhiều đợt thanh toán (`Payment`) làm nhân đôi giá trị hoặc số lượng đơn.
- **Loại trừ đơn đã hủy (`CANCELLED`):** Đơn `CANCELLED` không được cộng vào doanh số phải thu hiệu lực hay tổng công nợ còn phải thu.
- **Không gộp đơn vị tồn kho (`BR-10`):** Báo cáo kho luôn hiển thị riêng từng đơn vị `Kiện`, `Thùng`, `Pallet`.
- **Thuật ngữ tài chính chính xác:** Tổng giá trị các đơn `COMPLETED` hoặc tổng tiền đã thu là chỉ số **doanh thu/thu tiền vận hành theo đơn**, **tuyệt đối không gắn nhãn là "Lợi nhuận kế toán"** (do hệ thống chưa quản lý chi phí nhiên liệu, lương, khấu hao và kế toán thuế).

## 3. Quy định xuất tệp báo cáo CSV (`ADM-06`)
- Chức năng xuất CSV chỉ cấp cho vai trò được phép (`MGR`, `FIN`, `SAL` theo đúng phạm vi dữ liệu được xem), xuất đúng tập bản ghi theo bộ lọc đang áp dụng.
- **Chống tấn công CSV Formula Injection:** Mọi ô dữ liệu văn bản bắt đầu bằng các ký tự nguy hiểm (`=`, `+`, `-`, `@`, `\t`, `\r`) bắt buộc được chèn tiền tố an toàn (`'`) trước khi ghi ra tệp CSV.
- Mỗi lần xuất CSV đều phải được ghi vào **Nhật ký kiểm toán (`Audit Log`)** gồm người xuất, thời điểm và tham số lọc.""",
        },
        {
            "doc_code": "SOP-ADM-001", "doc_version": "1.0", "doc_type": "SOP",
            "title": "Quy trình xử lý sự cố và sao lưu khôi phục (Phiên bản lịch sử 1.0)",
            "status": "SUPERSEDED", "visibility": "INTERNAL",
            "allowed_roles": ["ADM", "MGR"],
            "applies_to": "Lịch sử kiểm toán (Đã thay thế bởi v1.1)",
            "reference_sources": [],
            "srs_adaptation_notes": "Bản SUPERSEDED theo File 08 Mục 8.2.",
            "content_md": """# [SUPERSEDED] SOP-ADM-001 v1.0 — Quy Trình Xử Lý Sự Cố & Sao Lưu Khôi Phục
> **CẢNH BÁO HIỆU LỰC:** Phiên bản này đã chuyển sang **`SUPERSEDED`** và bị thay thế bởi **`SOP-ADM-001 v1.1 (ACTIVE)`**. Tuyệt đối không sử dụng làm căn cứ vận hành hiện hành.

Phiên bản 1.0 trước đây chỉ thực hiện sao lưu cơ sở dữ liệu định kỳ hàng tuần (`RPO = 7 ngày`) và chưa có quy trình diễn tập khôi phục đối chiếu cả 03 dịch vụ kèm thư mục tệp chứng từ đính kèm, không đáp ứng yêu cầu `NFR-09`.""",
        },
        {
            "doc_code": "SOP-ADM-001", "doc_version": "1.1", "doc_type": "SOP",
            "title": "Quy trình xử lý sự cố kỹ thuật, sao lưu hằng ngày và diễn tập khôi phục",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["ADM", "MGR"],
            "applies_to": "ADM-04, NFR-08, NFR-09, NFR-11",
            "reference_sources": [],
            "srs_adaptation_notes": "Bản ACTIVE v1.1 — RPO <= 24h, RTO <= 8h, đối chiếu tối thiểu 01 đơn mỗi dịch vụ khi diễn tập khôi phục.",
            "content_md": """# SOP-ADM-001 v1.1 (ACTIVE) — Quy Trình Xử Lý Sự Cố, Sao Lưu & Khôi Phục

## 1. Giám sát, Phân loại và Truy vết sự cố kỹ thuật (`NFR-08`)
- Mọi request đến máy chủ API đều gắn mã truy vết duy nhất **`X-Correlation-ID`** để liên kết nhật ký kỹ thuật khi điều tra lỗi.
- Phản hồi lỗi gửi về trình duyệt khách hàng hoặc nhân sự **tuyệt đối không để lộ stack trace, truy vấn SQL, chuỗi kết nối CSDL, mật khẩu hay Token tra cứu**.
- Tách bạch rạch ròi **Log kỹ thuật (application/access log)** với **Audit Log nghiệp vụ (`NFR-02`)**.
- Phân cấp mức độ xử lý: `Sev-1` (Gián đoạn toàn hệ thống — phản ứng ngay trong 15 phút), `Sev-2` (Lỗi luồng chốt đơn/xuất kho/thu tiền — xử lý trong 2 giờ), `Sev-3` (Lỗi hiển thị hoặc lọc không mất dữ liệu), `Sev-4` (Yêu cầu cải tiến).

## 2. Chế độ Sao lưu tự động hằng ngày (`NFR-09`)
- Thực hiện sao lưu tự động **hằng ngày** (khung giờ thấp điểm 02:00 `Asia/Ho_Chi_Minh`) đồng thời cả:
  1. **Cơ sở dữ liệu giao dịch** (PostgreSQL `pg_dump` nén & kiểm tra checksum);
  2. **Thư mục tệp chứng từ đính kèm** (`data/uploads/` chứa POD, biên bản bàn giao/nhận lại xe, phiếu kho, chứng từ thu tiền).
- Bản sao lưu được lưu tách biệt khỏi máy chủ ứng dụng chính. Mục tiêu cam kết khôi phục: **`RPO <= 24 giờ`** (mất dữ liệu tối đa không quá 01 ngày) và **`RTO <= 8 giờ`** (khôi phục hoàn toàn hệ thống trong vòng 8 giờ).

## 3. Diễn tập kiểm thử khôi phục định kỳ
- Bắt buộc thực hiện trước khi đưa hệ thống vào vận hành chính thức (go-live) và định kỳ tối thiểu **01 lần/năm**.
- Khôi phục bản sao lưu lên môi trường tách biệt (staging/sandbox), ghi nhận thời gian khôi phục thực tế so với ngưỡng `RTO 8 giờ`, và kiểm tra toàn vẹn ít nhất **01 đơn của mỗi dịch vụ** (`TRANSPORT`, `RENTAL`, `WAREHOUSE`) cùng toàn bộ tệp chứng từ đính kèm tải xuống mở được bình thường, lập biên bản theo `TPL-ADM-001`.

## 4. Quy trình triển khai phát hành & Quay lui (`NFR-11`)
- Mỗi bản phát hành sử dụng thẻ phiên bản (`release tag` / `git commit`) bất biến và script di trú cơ sở dữ liệu có đánh số phiên bản (Alembic).
- Trước khi mở lưu lượng người dùng, bắt buộc kiểm tra điểm cuối sức khỏe `GET /api/v1/health` (xác nhận ứng dụng + kết nối CSDL sẵn sàng); chuẩn bị sẵn kế hoạch quay lui (`rollback`) về bản phát hành ổn định gần nhất nếu phát hiện lỗi nghiêm trọng.""",
        },
        {
            "doc_code": "TPL-ADM-001", "doc_version": "1.0", "doc_type": "TPL",
            "title": "Mẫu Phiếu ghi nhận sự cố kỹ thuật và Biên bản kiểm tra khôi phục sao lưu",
            "status": "ACTIVE", "visibility": "INTERNAL",
            "allowed_roles": ["ADM", "MGR"],
            "applies_to": "ADM-04, NFR-08, NFR-09, NFR-11",
            "reference_sources": [],
            "srs_adaptation_notes": "Cấm ghi secret, mật khẩu, chuỗi kết nối CSDL hoặc Token tra cứu vào phiếu sự cố.",
            "content_md": """# TPL-ADM-001 — Mẫu Phiếu Sự Cố Kỹ Thuật & Biên Bản Diễn Tập Khôi Phục

> **Cảnh báo bảo mật bắt buộc:** Tuyệt đối **không** ghi mật khẩu, khóa bí mật (JWT secret), chuỗi kết nối có mật khẩu hay Token tra cứu khách hàng vào các biên bản dưới đây.

## Phần A — Phiếu ghi nhận & đóng Sự cố kỹ thuật (`NFR-08`)
- **Mã sự cố:** `INC-YYYY-XXXX` | **Mức độ:** `Sev-1` / `Sev-2` / `Sev-3` / `Sev-4`
- **Thời điểm phát hiện:** `DD/MM/YYYY HH:mm` | **Thời điểm khắc phục xong:** `DD/MM/YYYY HH:mm`
- **Mã truy vết kỹ thuật (`X-Correlation-ID`):** `………………………………`
- **Mô tả hiện tượng & Các bước tái hiện:** `………………………………………………………`
- **Phân tích nguyên nhân gốc (Root Cause Analysis):** `……………………………………………`
- **Biện pháp khắc phục / Phương án Rollback đã áp dụng:** `……………………………………`
- **Hành động phòng ngừa tái diễn & Xác nhận đóng (`ADM` / `MGR`):** `…………………………`

## Phần B — Biên bản kiểm tra diễn tập khôi phục bản sao lưu (`NFR-09`)
- **Ngày diễn tập:** `DD/MM/YYYY` | **Môi trường thử nghiệm tách biệt:** `………………………`
- **Tên tệp sao lưu CSDL & Tệp đính kèm sử dụng:** `………………………………………………`
- **Thời gian khôi phục thực tế:** `…… giờ …… phút` *(Đánh giá so với mục tiêu `RTO <= 8 giờ`: `[ ] Đạt` / `[ ] Không đạt`)*
- **Bảng đối chiếu toàn vẹn dữ liệu tối thiểu 03 dịch vụ:**
  1. Đơn Vận tải (`ORD-*` / `TRN-*`) + tải mở thành công tệp POD: `[ ] Đạt` (Mã đơn: `…………`)
  2. Đơn Thuê xe (`ORD-*` / `RNT-*`) + tải mở thành công 02 biên bản giao/nhận: `[ ] Đạt` (Mã đơn: `…………`)
  3. Đơn Kho bãi (`ORD-*` / `LOT-*`) + đối chiếu tồn theo `KIEN`/`THUNG`/`PALLET` & chứng từ kho: `[ ] Đạt` (Mã đơn: `…………`)
- **Kết luận & Chữ ký xác nhận:** Quản trị hệ thống (`ADM`) & Quản lý vận hành (`MGR`).""",
        },
    ]
    return docs


def build_enriched_cms_pages() -> list[dict]:
    """Rich, bleach-safe public website HTML pages synced from our adapted KB (PUB-01, PUB-05)."""
    return [
        {
            "slug": "about",
            "title": "Giới thiệu Công ty TNHH Vận Tải & Kho Bãi SmartLogi",
            "summary": "01 đội xe nội địa chủ động (1T/2T/5T) — 01 kho trung chuyển tiêu chuẩn tại Long Biên, Hà Nội — Quy trình vận hành và chứng từ minh bạch.",
            "content_html": (
                "<h3>Phạm vi hoạt động tập trung</h3>"
                "<p><strong>Công ty TNHH Vận Tải &amp; Kho Bãi SmartLogi (SmartLogi)</strong> trực tiếp khai thác "
                "<strong>01 đội xe vận tải hàng hóa nội địa</strong> và <strong>01 kho bãi trung chuyển ngắn hạn</strong> đặt tại "
                "Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội. Toàn bộ báo giá và đối chiếu công nợ được thực hiện bằng "
                "<strong>Đồng Việt Nam (VND)</strong> theo múi giờ chuẩn <code>Asia/Ho_Chi_Minh</code>.</p>"
                "<h3>Ba dịch vụ cốt lõi</h3>"
                "<ul>"
                "<li><strong>Vận tải hàng hóa nội địa:</strong> Chuyển hàng nguyên chuyến 01 điểm lấy — 01 điểm giao với tài xế của công ty và bằng chứng giao nhận điện tử (POD).</li>"
                "<li><strong>Cho thuê xe vận tải tự lái:</strong> Cho thuê xe không kèm tài xế theo khung thời gian đặt trước, bàn giao và nhận lại bằng 02 biên bản độc lập đầy đủ chỉ số km, nhiên liệu và hình ảnh.</li>"
                "<li><strong>Kho bãi trung chuyển ngắn hạn:</strong> Lưu trữ hàng khô ngắn hạn theo Lô và đơn vị đếm cố định (Kiện, Thùng, Pallet), hỗ trợ nhập nhiều đợt, xuất từng phần và nối chuyến vận tải.</li>"
                "</ul>"
                "<h3>Cam kết minh bạch &amp; bảo vệ dữ liệu</h3>"
                "<p>Khách hàng gửi nhu cầu trực tuyến <strong>không cần tạo tài khoản</strong> và tra cứu tiến độ bằng Mã hồ sơ kết hợp Token bảo mật 128-bit. "
                "Mọi thông tin nội bộ và công nợ đều được bảo vệ nghiêm ngặt theo Nghị định 13/2023/NĐ-CP.</p>"
            ),
        },
        {
            "slug": "service-transport",
            "title": "Vận tải hàng hóa nội địa nguyên chuyến",
            "summary": "Đội xe 1 tấn, 2 tấn, 5 tấn trực thuộc công ty — 01 điểm lấy, 01 điểm giao — 09 cấp độ bốc xếp rõ ràng — Chứng từ POD điện tử.",
            "content_html": (
                "<p><em>Lưu ý: Mọi mức giá hiển thị dưới đây chỉ mang tính <strong>tham khảo định hướng, không phải báo giá cam kết</strong>. "
                "Giá chính thức được xác lập trên Báo giá (QUO-*) do nhân viên Kinh doanh phát hành bằng VND.</em></p>"
                "<h3>Thông số đội xe vận tải nội địa</h3>"
                "<ul>"
                "<li><strong>Xe tải Van 1 tấn (1.000 kg):</strong> Kích thước thùng tham khảo 210 × 130 × 130 cm (~4 CBM) — Linh hoạt giao nội thành Hà Nội. Giá tham khảo từ 800.000 VND/chuyến.</li>"
                "<li><strong>Xe tải thùng kín 2 tấn (2.000 kg):</strong> Kích thước thùng tham khảo 400 × 170 × 170 cm (~10 CBM) — Chống mưa nắng tốt cho hàng tiêu dùng, điện tử, thiết bị. Giá tham khảo từ 1.200.000 VND/chuyến.</li>"
                "<li><strong>Xe tải 5 tấn (5.000 kg):</strong> Kích thước thùng tham khảo 600 × 220 × 220 cm (~29 CBM) — Chuyên chở hàng pallet, vật tư công nghiệp liên tỉnh. Giá tham khảo từ 2.500.000 VND/chuyến.</li>"
                "</ul>"
                "<h3>Quy chuẩn giao nhận, Bốc xếp &amp; Thời gian chờ</h3>"
                "<ul>"
                "<li>Mỗi đơn vận tải thực hiện <strong>01 chuyến nguyên xe (01 điểm lấy — 01 điểm giao)</strong>; không hỗ trợ thu hộ COD, không chở hành khách và không nhận hàng đông lạnh/hàng cấm theo pháp luật.</li>"
                "<li>Thời gian chờ bốc xếp miễn phí tiêu chuẩn: <strong>30 – 45 phút</strong> tại điểm lấy/giao. Cung cấp tùy chọn 09 cấp độ hỗ trợ bốc xếp (tại đuôi xe, cách 20 m, lên 1 lầu, cách 50 m, có phụ xe) theo thỏa thuận trên Báo giá.</li>"
                "<li>Mọi chuyến giao thành công đều bắt buộc lưu chứng từ xác minh giao nhận điện tử (POD) sắc nét, đầy đủ địa chỉ/chữ ký người nhận.</li>"
                "</ul>"
            ),
        },
        {
            "slug": "service-rental",
            "title": "Cho thuê xe vận tải tự lái (không kèm tài xế)",
            "summary": "Thuê xe tải 1T/2T/5T không kèm tài xế theo khung thời gian đặt trước — Biên bản bàn giao và nhận lại độc lập minh bạch km, nhiên liệu.",
            "content_html": (
                "<p><em>Lưu ý: Mọi mức giá hiển thị dưới đây chỉ mang tính <strong>tham khảo định hướng, không phải báo giá cam kết</strong>. "
                "Giá thuê chính thức được chốt duy nhất trên Báo giá (QUO-*) đã chấp thuận.</em></p>"
                "<h3>Phạm vi &amp; Điều kiện thuê xe tự lái</h3>"
                "<ul>"
                "<li>Cho thuê xe vận tải <strong>không kèm tài xế</strong> (tuân thủ Luật Đường bộ Việt Nam); mỗi đơn gắn cố định 01 biển kiểm soát xe theo khung thời gian đặt trước <code>[bắt đầu, kết thúc)</code>.</li>"
                "<li>Người điều khiển phương tiện cần có <strong>Giấy phép lái xe (GPLX) đúng hạng tải trọng, còn hiệu lực</strong>. Hệ thống không mặc nhiên lưu trữ bản sao CCCD/CMND nếu hợp đồng thương mại không yêu cầu.</li>"
                "<li>Giá tham khảo từ <strong>1.200.000 VND/ngày</strong> cho xe tải thùng kín 2 tấn (không bao gồm nhiên liệu và phí cầu đường).</li>"
                "</ul>"
                "<h3>Quy trình bàn giao &amp; nhận lại minh bạch</h3>"
                "<ul>"
                "<li>Nhận và trả xe trực tiếp tại Bãi xe Long Biên (Hà Nội) kèm <strong>02 biên bản độc lập</strong> (Biên bản bàn giao và Biên bản nhận lại) ghi nhận số công-tơ-mét (km), vạch nhiên liệu, ngoại quan, thùng hàng, lốp, phụ kiện và giấy tờ xe hợp pháp.</li>"
                "<li>Nguyên tắc nhiên liệu: nhận mức nào trả mức đó. Khi có phát sinh trả xe muộn giờ hẹn, hai bên đối chiếu số phút thực tế và xử lý phụ phí minh bạch theo phê duyệt của công ty (không tự động trừ phạt).</li>"
                "</ul>"
            ),
        },
        {
            "slug": "service-warehouse",
            "title": "Kho bãi trung chuyển ngắn hạn (Kho Long Biên, Hà Nội)",
            "summary": "Kho khô trung chuyển tiêu chuẩn 5S, PCCC tự động, an ninh 24/24 — Quản lý minh bạch theo Kiện, Thùng, Pallet — Hỗ trợ nối chuyến vận tải.",
            "content_html": (
                "<p><em>Lưu ý: Mọi mức phí lưu kho và tiện ích dưới đây chỉ là <strong>mức tham khảo tại Kho Long Biên, không phải báo giá cam kết</strong>.</em></p>"
                "<h3>Hạ tầng &amp; Tiêu chuẩn an toàn Kho Long Biên</h3>"
                "<ul>"
                "<li><strong>Địa điểm:</strong> Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội — sàn chịu lực, sân bãi rộng cho xe tải 1T/2T/5T vào tận cửa xuất nhập hàng nhanh chóng.</li>"
                "<li>Trang bị hệ thống <strong>PCCC tự động đạt chuẩn</strong>, camera và bảo vệ trực <strong>24/24</strong>, vận hành theo chuẩn vệ sinh <strong>5S</strong> và xử lý mối mọt/côn trùng định kỳ hàng tháng.</li>"
                "<li>Hỗ trợ dịch vụ bốc xếp nhập/xuất, kiểm đếm, dán nhãn, quấn màng PE và cung cấp pallet kê hàng theo yêu cầu trên Báo giá.</li>"
                "</ul>"
                "<h3>Quy tắc kiểm đếm &amp; Phạm vi hàng hóa tiếp nhận</h3>"
                "<ul>"
                "<li>Quản lý chặt chẽ theo từng <strong>Lô hàng</strong> và dòng hàng gắn cố định đơn vị đếm (<strong>Kiện / Thùng / Pallet</strong>), tuyệt đối không gộp khác đơn vị và không tự quy đổi. Hỗ trợ nhập nhiều đợt, xuất từng phần và liên kết xuất kho trực tiếp lên đơn vận tải cùng khách hàng.</li>"
                "<li><strong>Giá tham khảo:</strong> Từ <strong>15.000 VND/pallet/ngày</strong> cho hàng khô tiêu chuẩn.</li>"
                "<li><strong>Ngoài phạm vi:</strong> Chỉ tiếp nhận hàng khô đóng gói an toàn; không cung cấp kho lạnh/kho mát kiểm soát nhiệt độ và từ chối tuyệt đối hóa chất, chất dễ cháy nổ, động vật sống hoặc hàng cấm.</li>"
                "</ul>"
            ),
        },
        {
            "slug": "faq",
            "title": "Câu hỏi thường gặp (FAQ)",
            "summary": "Giải đáp đầy đủ về gửi yêu cầu trực tuyến, báo giá, tra cứu tiến độ 128-bit, vận tải, thuê xe tự lái, kho trung chuyển và thanh toán.",
            "content_html": (
                "<h4>1. Tôi có cần đăng ký tài khoản để gửi yêu cầu dịch vụ không?</h4>"
                "<p>Không. Quý khách gửi trực tiếp biểu mẫu trên Website và theo dõi tiến độ bằng <strong>Mã hồ sơ + Token tra cứu bảo mật</strong> (lưu ý giữ kín Token và không chia sẻ công khai).</p>"
                "<h4>2. Gửi yêu cầu thành công trên Website có nghĩa là đã giữ xe hoặc chốt giá chưa?</h4>"
                "<p>Chưa. Yêu cầu gửi thành công xác nhận SmartLogi đã tiếp nhận nhu cầu để nhân viên Kinh doanh liên hệ tư vấn và phát hành Báo giá (QUO-*). Xe chỉ được giữ lịch chính thức sau khi Quý khách chấp thuận báo giá và hệ thống xác nhận Đơn dịch vụ (ORD-*).</p>"
                "<h4>3. Tại sao trang tra cứu tiến độ không hiển thị bản đồ GPS xe chạy trực tiếp?</h4>"
                "<p>Hệ thống chỉ hiển thị các mốc sự kiện vận hành thực tế đã được nhân sự Điều phối hoặc Kho xác nhận (nhận hàng, đang vận chuyển, đã giao hàng, nhập/xuất kho, hoàn tất) để bảo đảm tính chính xác, không hiển thị GPS mô phỏng và luôn ẩn toàn bộ dữ liệu nội bộ/công nợ.</p>"
                "<h4>4. Một đơn vận tải có giao nhiều điểm dừng hoặc thu hộ tiền hàng (COD) không?</h4>"
                "<p>Không. Mỗi đơn vận tải thực hiện 01 chuyến nguyên xe gồm 01 điểm lấy và 01 điểm giao; công ty không hỗ trợ dịch vụ thu hộ COD. Nếu cần giao nhiều địa điểm khác nhau, vui lòng tách thành các yêu cầu riêng.</p>"
                "<h4>5. Kho trung chuyển Long Biên có nhận lưu thực phẩm đông lạnh hoặc hàng cần kho mát không?</h4>"
                "<p>Không. Kho Long Biên chỉ tiếp nhận hàng khô tiêu chuẩn ngắn hạn, quản lý theo Kiện/Thùng/Pallet (không gộp khác đơn vị) và hỗ trợ nhập nhiều đợt, xuất từng phần.</p>"
                "<h4>6. Khi làm mất Token tra cứu hoặc cần hỗ trợ gấp tôi liên hệ ở đâu?</h4>"
                "<p>Vui lòng gọi <strong>Hotline 1900-6868</strong> hoặc gửi email tới <strong>cskh@smartlogi.vn</strong>. Nhân viên Kinh doanh sẽ xác minh thông tin người liên hệ, thu hồi ngay Token cũ và cấp lại Token mới cho Quý khách.</p>"
            ),
        },
    ]


def save_audit_and_sync(docs: list[dict], cms_pages: list[dict]) -> dict:
    # 1. Run automated brand-leak & SRS compliance audit FIRST!
    audit_report = audit_documents(docs)
    audit_path = KB_DIR / "adapted_corpus_audit.json"
    audit_path.write_text(json.dumps(audit_report, ensure_ascii=False, indent=2), encoding="utf-8")

    # 2. Save unified JSON, CMS JSON, and all 39 individual Markdown files (ready for Stage 2 RAG!)
    out_json = KB_DIR / "documents.json"
    out_json.write_text(
        json.dumps(
            {
                "total": len(docs),
                "total_characters": audit_report["total_characters"],
                "total_words": audit_report["total_words"],
                "audit_passed": audit_report["passed_all_checks"],
                "documents": docs,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    cms_json = KB_DIR / "cms_pages.json"
    cms_json.write_text(json.dumps({"total": len(cms_pages), "pages": cms_pages}, ensure_ascii=False, indent=2), encoding="utf-8")

    for d in docs:
        md_name = f"{d['doc_code']}_v{d['doc_version']}_{d['status']}.md"
        frontmatter = (
            f"---\n"
            f"doc_code: {d['doc_code']}\n"
            f"doc_version: {d['doc_version']}\n"
            f"doc_type: {d['doc_type']}\n"
            f"status: {d['status']}\n"
            f"visibility: {d['visibility']}\n"
            f"applies_to: {d['applies_to']}\n"
            f"srs_adaptation_notes: {d['srs_adaptation_notes']}\n"
            f"---\n\n"
        )
        (MD_DIR / md_name).write_text(frontmatter + d["content_md"].strip() + "\n", encoding="utf-8")

    # 3. Sync BOTH business_documents AND cms_contents into live Web App DB (data/logistics.db)
    from sqlalchemy import select
    from app.database import Base, SessionLocal, engine
    from app.models import BusinessDocument, CmsContent

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    inserted, updated, cms_updated = 0, 0, 0
    try:
        for d in docs:
            existing = db.execute(
                select(BusinessDocument).where(
                    BusinessDocument.doc_code == d["doc_code"],
                    BusinessDocument.doc_version == d["doc_version"],
                )
            ).scalar_one_or_none()
            roles_csv = ",".join(d["allowed_roles"])
            if existing:
                existing.doc_type = d["doc_type"]
                existing.title = d["title"]
                existing.status = d["status"]
                existing.visibility = d["visibility"]
                existing.allowed_roles_csv = roles_csv
                existing.applies_to = d["applies_to"]
                existing.content_md = d["content_md"].strip()
                updated += 1
            else:
                db.add(
                    BusinessDocument(
                        doc_code=d["doc_code"],
                        doc_version=d["doc_version"],
                        doc_type=d["doc_type"],
                        title=d["title"],
                        status=d["status"],
                        visibility=d["visibility"],
                        allowed_roles_csv=roles_csv,
                        applies_to=d["applies_to"],
                        content_md=d["content_md"].strip(),
                    )
                )
                inserted += 1

        for page in cms_pages:
            existing_cms = db.execute(
                select(CmsContent).where(CmsContent.slug == page["slug"])
            ).scalar_one_or_none()
            if existing_cms:
                existing_cms.title = page["title"]
                existing_cms.summary = page["summary"]
                existing_cms.content_html = page["content_html"]
                cms_updated += 1

        db.commit()
    finally:
        db.close()

    # 4. Print detailed summary & audit status
    print("=" * 90)
    print(
        f"[OK] Built {audit_report['total_documents']} FULL-LENGTH SRS-aligned documents "
        f"({audit_report['active_documents']} ACTIVE, {audit_report['superseded_documents']} SUPERSEDED, "
        f"{audit_report['public_documents']} PUBLIC, {audit_report['internal_documents']} INTERNAL)"
    )
    print(f"[OK] Total Corpus Size : {audit_report['total_characters']:,} chars | {audit_report['total_words']:,} words")
    print(f"[OK] Brand Leaks       : {audit_report['brand_leak_count']}")
    print(f"[OK] SRS Warnings      : {audit_report['srs_negation_warning_count']}")
    print(f"[OK] Saved JSON        : {out_json}")
    print(f"[OK] Saved CMS JSON    : {cms_json}")
    print(f"[OK] Saved Audit JSON  : {audit_path}")
    print(f"[OK] Saved Markdown    : {MD_DIR} ({len(docs)} files)")
    print(f"[OK] Synced to DB      : docs(inserted={inserted}, updated={updated}) | cms(updated={cms_updated})")
    print("=" * 90)

    # Print top 15 largest documents
    top_docs = sorted(audit_report["documents"], key=lambda x: x["char_count"], reverse=True)[:15]
    print("\nTop 15 Full-Length Adapted Documents:")
    for item in top_docs:
        print(
            f"  {item['doc_code']:<14} v{item['doc_version']:<4} [{item['status']:<10}] [{item['visibility']:<8}] "
            f"| {item['char_count']:>6,} chars | {item['word_count']:>5,} words | {item['title'][:58]}"
        )

    if audit_report["brand_leaks"]:
        print("\n[!] BRAND LEAKS FOUND:")
        for lk in audit_report["brand_leaks"][:20]:
            print(f"  - {lk['doc_code']} v{lk['doc_version']} ({lk['rule']}): {lk['snippet']}")

    if audit_report["srs_negation_warnings"]:
        print("\n[!] SRS NEGATION WARNINGS:")
        for w in audit_report["srs_negation_warnings"][:20]:
            print(f"  - {w['doc_code']} v{w['doc_version']} ({w['rule']}): {w['snippet']}")

    if not audit_report["passed_all_checks"]:
        sys.exit(2)

    return audit_report


if __name__ == "__main__":
    save_audit_and_sync(build_documents(), build_enriched_cms_pages())
