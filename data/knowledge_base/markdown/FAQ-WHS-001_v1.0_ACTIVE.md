---
doc_code: FAQ-WHS-001
doc_version: 1.0
doc_type: FAQ
status: ACTIVE
visibility: PUBLIC
applies_to: WHS-01 đến WHS-04, WHS-06
srs_adaptation_notes: Giải đáp rõ kho khô trung chuyển tại Long Biên, không kho lạnh/kho mát/kho mini tự quản, không quy đổi đơn vị và cơ chế nhập nhiều đợt/xuất từng phần.
---

# FAQ-WHS-001 — Câu Hỏi Thường Gặp Về Kho Bãi Trung Chuyển Ngắn Hạn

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
**Không tự động đóng.** Nếu Quý khách còn dự kiến gửi thêm đợt hàng mới trong cùng đơn kho thì lô vẫn mở để tiếp nhận. Chỉ khi Quý khách xác nhận đã kết thúc nhu cầu lưu kho (không còn đợt nhập tiếp theo), tồn mọi dòng về `0` và không còn chứng từ/phụ phí treo, nhân viên kho (`WHS`) mới chủ động chốt hoàn tất đơn (`WHS-06`).
