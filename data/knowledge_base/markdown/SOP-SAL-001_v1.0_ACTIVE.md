---
doc_code: SOP-SAL-001
doc_version: 1.0
doc_type: SOP
status: ACTIVE
visibility: INTERNAL
applies_to: SAL-01 đến SAL-07, SAL-09, E2E-01..03
srs_adaptation_notes: Luồng tác nghiệp chuẩn SAL -> DSP/WHS -> FIN theo 02_Sales_and_Service_Orders.pdf.
---

# SOP-SAL-001 — Quy Trình Kinh Doanh Từ Tiếp Nhận Nhu Cầu Tới Bàn Giao Vận Hành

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
- Khi đơn đang thực hiện có phát sinh chi phí, `SAL`/`DSP`/`WHS` lập Đề nghị phụ phí (`SAL-08`) gửi `MGR` duyệt. Nếu khách đề nghị hủy trước khi vận hành và đủ điều kiện `BR-15`, `SAL` chuyển đề xuất để `MGR` xác nhận hủy (`SAL-09`).
