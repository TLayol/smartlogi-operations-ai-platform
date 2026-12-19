---
doc_code: TPL-SAL-002
doc_version: 1.0
doc_type: TPL
status: ACTIVE
visibility: INTERNAL
applies_to: SAL-02, SAL-03, SAL-07, SAL-08, SAL-09
srs_adaptation_notes: Chuẩn hóa toàn bộ trường dữ liệu trao đổi kinh doanh, đề nghị phụ phí và hủy đơn kèm bằng chứng.
---

# TPL-SAL-002 — Bộ Mẫu Ghi Nhận Trao Đổi, Đề Nghị Phụ Phí & Hủy Đơn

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
- **Xác nhận phê duyệt của Quản lý (`MGR`):** Tài khoản `MGR`, thời điểm hủy (tự động giải phóng lịch xe/tài xế và đặt phải thu hiệu lực về `0` — `NOT_APPLICABLE`).
