---
doc_code: FAQ-PAY-001
doc_version: 1.0
doc_type: FAQ
status: ACTIVE
visibility: PUBLIC
applies_to: PAY-01 đến PAY-04
srs_adaptation_notes: Giải thích rõ chuyển khoản/tiền mặt, thanh toán nhiều đợt, không thu hộ COD, không tích hợp cổng thanh toán/ví điện tử.
---

# FAQ-PAY-001 — Câu Hỏi Thường Gặp Về Thanh Toán Dịch Vụ

### 1. Hệ thống có hỗ trợ thanh toán trực tuyến bằng thẻ ngân hàng hoặc ví điện tử trên website không?
**Không.** Hiện tại Khách hàng thanh toán bằng **Chuyển khoản ngân hàng** theo thông tin tài khoản công ty ghi trên Báo giá chính thức (`QUO-*`) hoặc bằng **Tiền mặt (VND)** có chứng từ xác nhận. Bộ phận Tài chính (`FIN`) đối chiếu chứng từ thực tế và cập nhật tình trạng thanh toán của đơn.

### 2. Tôi có thể thanh toán giá trị đơn dịch vụ thành nhiều đợt được không?
**Có.** Hệ thống hỗ trợ ghi nhận từng đợt thanh toán (ví dụ thanh toán 50% khi xác nhận và 50% theo ngày đến hạn thanh toán trên đơn) cho tới khi hoàn tất 100% tổng phải thu.

### 3. Khi chuyển khoản thanh toán tôi cần ghi nội dung như thế nào để được đối chiếu nhanh?
Quý khách vui lòng ghi rõ **Mã đơn dịch vụ (`ORD-YYYY-XXXX`)** và tên người/đơn vị thanh toán trong phần nội dung chuyển khoản để bộ phận Tài chính (`FIN`) đối chiếu chính xác mã giao dịch ngân hàng.

### 4. Công ty có hỗ trợ thu hộ tiền hàng (COD) từ người nhận hàng không?
**Không.** SmartLogi không cung cấp dịch vụ thu hộ tiền hàng (COD). Mọi khoản cước vận tải, thuê xe hoặc lưu kho được thanh toán trực tiếp giữa Khách hàng đặt dịch vụ và Công ty theo Đơn dịch vụ đã xác nhận.
