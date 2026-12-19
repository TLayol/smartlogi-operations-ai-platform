---
doc_code: POL-RNT-001
doc_version: 1.0
doc_type: POL
status: ACTIVE
visibility: INTERNAL
applies_to: RNT-01 đến RNT-05, BR-07, BR-08, BR-09, BR-14
srs_adaptation_notes: Quy định đầy đủ chuẩn pháp lý & vận hành cho thuê xe tải tự lái tại Việt Nam; tuyệt đối không tự động tính phạt trả muộn (DSP đề nghị SAL-08 trình MGR duyệt), không quản lý đặt cọc trên hệ thống (BR-14), và không mặc nhiên lưu bản sao CCCD (RNT-03).
---

# POL-RNT-001 — Chính Sách Cho Thuê Xe Vận Tải Tự Lái (Không Kèm Tài Xế)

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
- Chỉ được chuyển hồ sơ thuê xe sang `COMPLETED` khi xe đã `RETURNED`, có đầy đủ cả Biên bản bàn giao lẫn Biên bản nhận lại kèm tệp chứng từ hợp lệ, và **không còn bất kỳ đề nghị phụ phí nào ở trạng thái `PENDING`**. Hoàn tất vận hành độc lập với tình trạng thanh toán công nợ (`BR-06`).
