---
doc_code: ORG-COM-001
doc_version: 1.0
doc_type: ORG
status: ACTIVE
visibility: PUBLIC
applies_to: PUB-01, Toàn hệ thống
srs_adaptation_notes: Giới hạn đúng 01 công ty, 01 đội xe nội địa (1T/2T/5T), 01 kho trung chuyển Long Biên Hà Nội, giao dịch VND, múi giờ Asia/Ho_Chi_Minh.
---

# ORG-COM-001 — Hồ Sơ Công Ty TNHH Vận Tải & Kho Bãi SmartLogi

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
Hồ sơ này chỉ dùng để giới thiệu năng lực và phạm vi hoạt động chung. **Tuyệt đối không sử dụng tài liệu này để suy ra giá chốt, lịch xe còn trống hay số lượng tồn kho hiện thời** — mọi dữ liệu giao dịch thời gian thực luôn được lấy trực tiếp từ hệ thống vận hành.
