---
doc_code: POL-PUB-001
doc_version: 1.0
doc_type: POL
status: ACTIVE
visibility: PUBLIC
applies_to: PUB-02, PUB-03, NFR-05, NFR-12
srs_adaptation_notes: Bám sát PUB-02/03: lưu nguyên trạng initial_payload, không tự tạo khách/đơn/giữ xe, giới hạn 5 req/IP/10 phút, idempotent, làm sạch XSS.
---

# POL-PUB-001 — Chính Sách Tiếp Nhận Yêu Cầu Dịch Vụ Trực Tuyến

## 1. Dữ liệu bắt buộc theo từng nhóm dịch vụ (`PUB-02`)
Để bảo đảm bộ phận Kinh doanh (`SAL`) có đủ căn cứ tư vấn và lập báo giá chính xác, biểu mẫu trực tuyến bắt buộc các trường sau:
- **Thông tin liên hệ chung:** Tên cá nhân/tổ chức, họ tên người liên hệ, số điện thoại hợp lệ (`10 chữ số`), địa chỉ email (tùy chọn), ghi chú bổ sung và **tích chọn xác nhận đồng ý Chính sách bảo vệ thông tin khách hàng (`POL-COM-001`)**.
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
- **Làm sạch dữ liệu đầu vào (`Sanitization`):** Toàn bộ chuỗi văn bản tự do đều được lọc sạch mã HTML/JavaScript nguy hại ngay tại máy chủ trước khi lưu trữ và hiển thị.
