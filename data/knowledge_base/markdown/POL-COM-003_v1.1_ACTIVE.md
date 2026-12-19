---
doc_code: POL-COM-003
doc_version: 1.1
doc_type: POL
status: ACTIVE
visibility: INTERNAL
applies_to: ADM-04, BR-17, Toàn bộ 39 tài liệu nghiệp vụ
srs_adaptation_notes: Bản ACTIVE chính thức theo SRS 00 Mục 8 & File 08 Mục 8.2.
---

# POL-COM-003 v1.1 (ACTIVE) — Quy Định Quản Lý Tài Liệu Nghiệp Vụ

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
- **`INTERNAL`:** Tài liệu chỉ dành cho nhân sự nội bộ theo đúng danh sách vai trò được phép (`allowed_roles`); tuyệt đối không lộ trên giao diện hoặc API công khai (`BR-18`).
