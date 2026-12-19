---
doc_code: POL-PUB-002
doc_version: 1.0
doc_type: POL
status: ACTIVE
visibility: PUBLIC
applies_to: PUB-04, BR-18, NFR-03
srs_adaptation_notes: Bắt buộc gửi mã + token qua POST body (không đưa lên URL/log), khóa 10 lần sai/IP/15 phút, thông báo lỗi đồng nhất, ẩn 100% dữ liệu nội bộ.
---

# POL-PUB-002 — Chính Sách Tra Cứu Tiến Độ Hồ Sơ Công Khai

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
Khi làm mất hoặc nghi ngờ lộ Token tra cứu, Khách hàng gọi **Hotline `1900-6868`**. Nhân viên Kinh doanh (`SAL`) tiến hành xác minh thủ công đúng người liên hệ/SĐT đăng ký trên hồ sơ, thực hiện thao tác **Cấp lại Token** trên hệ thống: Token cũ bị **thu hồi hiệu lực ngay lập tức**, Token 128-bit mới được sinh và hiển thị duy nhất 01 lần để chuyển cho Khách hàng, đồng thời ghi đầy đủ vết kiểm toán (`Audit Log`).
