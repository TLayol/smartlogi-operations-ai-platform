---
doc_code: FAQ-TRN-001
doc_version: 1.0
doc_type: FAQ
status: ACTIVE
visibility: PUBLIC
applies_to: TRN-01 đến TRN-05
srs_adaptation_notes: Tổng hợp 13 câu hỏi chuyên sâu về đội xe 1T/2T/5T, thùng kín/bạt, 1 điểm lấy-1 điểm giao, hàng cấm, quá tải, phí chờ, BOT, bốc xếp, POD và quy trình khiếu nại.
---

# FAQ-TRN-001 — Câu Hỏi Thường Gặp Về Dịch Vụ Vận Tải Hàng Hóa Nội Địa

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
- Nếu hàng hóa bị hư hỏng hoặc thất lạc, Khách hàng vui lòng giữ nguyên hiện trạng/hình ảnh, hóa đơn chứng từ chứng minh giá trị hàng và liên hệ ngay **Hotline `1900-6868`** hoặc `cskh@smartlogi.vn`. Bộ phận CSKH phản hồi tính hợp lệ trong **03 ngày làm việc** và thông báo kết quả xử lý trong **10 – 15 ngày làm việc** theo `SOP-TRN-001`.
