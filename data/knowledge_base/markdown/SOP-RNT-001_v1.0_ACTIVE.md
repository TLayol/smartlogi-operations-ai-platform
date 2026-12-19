---
doc_code: SOP-RNT-001
doc_version: 1.0
doc_type: SOP
status: ACTIVE
visibility: INTERNAL
applies_to: RNT-01 đến RNT-05, E2E-02
srs_adaptation_notes: Luồng FSM cứng UNASSIGNED -> RESERVED -> HANDED_OVER -> RETURNED -> COMPLETED với khóa vật lý BR-09 và phụ phí SAL-08.
---

# SOP-RNT-001 — Quy Trình Vận Hành Cho Thuê Xe Vận Tải Tự Lái

## 1. Bước 1 — Tiếp nhận & Tra cứu xe khả dụng (`UNASSIGNED`, `RNT-01`)
- Ngay khi `SAL` xác nhận đơn dịch vụ `RENTAL`, hệ thống tạo hồ sơ `RNT-*` ở trạng thái `UNASSIGNED` kèm loại xe/tải trọng yêu cầu và khung giờ `[planned_start, planned_end)`.
- `DSP` mở màn hình tra cứu xe trống lịch trên **nguồn lịch dùng chung**: hệ thống chỉ gợi ý các xe `ACTIVE` đáp ứng tải trọng và không giao nhau với bất kỳ lịch Vận tải hay Thuê xe nào khác.

## 2. Bước 2 — Giữ xe (`UNASSIGNED → RESERVED`, `RNT-02`)
- `DSP` chọn xe phù hợp và bấm **Giữ xe**; hệ thống ghi nhận booking khóa khung giờ `[planned_start, planned_end)` dưới cơ chế khóa chống đặt trùng đồng thời (`BR-07`).
- Trước khi bàn giao thực tế, `DSP` có thể đổi xe, điều chỉnh lịch (kiểm tra lại trùng lịch) hoặc gỡ giữ xe về `UNASSIGNED` kèm lý do (không tự hủy đơn).

## 3. Bước 3 — Bàn giao xe cho Khách hàng (`RESERVED → HANDED_OVER`, Đơn → `IN_PROGRESS`, `RNT-03`)
- Hệ thống tự động kiểm tra **khóa vật lý (`BR-09`)**: chặn bàn giao nếu xe vẫn đang `IN_USE` (chưa hoàn tất chuyến vận tải trước hoặc chưa `RETURNED` từ đơn thuê trước).
- `DSP` cùng người đại diện Khách hàng kiểm tra trực tiếp phương tiện tại bãi xe (đối chiếu GPLX hợp lệ, không mặc nhiên sao lưu CCCD), điền đầy đủ thông số **Biên bản bàn giao (`TPL-RNT-001` Phần A)**: thời điểm giao, người nhận, `handover_km >= 0`, mức nhiên liệu, ngoại quan, phụ kiện, và tải lên tối thiểu 01 ảnh/PDF biên bản (`<= 5 MB`).
- Sau khi xác nhận `HANDED_OVER`, dữ liệu Biên bản bàn giao trở nên **bất biến**.

## 4. Bước 4 — Nhận lại xe & Giải phóng tài nguyên (`HANDED_OVER → RETURNED`, `RNT-04`)
- Khi Khách hàng trả xe, `DSP` kiểm tra đối chiếu trực tiếp so với Phần A và lập **Biên bản nhận lại xe độc lập (`TPL-RNT-001` Phần B)**: thời điểm trả thực tế (`>= thời điểm giao` và `<= hiện tại`), người trả, `return_km >= handover_km`, mức nhiên liệu trả, tình trạng thân vỏ/phụ kiện và tối thiểu 01 ảnh/PDF biên bản nhận lại (`<= 5 MB`).
- Hệ thống tính hiển thị số phút trả muộn (nếu có — không tự tính phạt) và **giải phóng booking thực tế** của xe tại thời điểm nhận lại.
- Nếu phát hiện xe hư hỏng cần đưa đi sửa chữa: `DSP` kiểm tra và điều chuyển toàn bộ lịch giữ tương lai của xe đó trước khi chuyển trạng thái xe sang `MAINTENANCE` (`BR-08`).

## 5. Bước 5 — Xử lý phụ phí & Chốt hoàn tất (`RETURNED → COMPLETED`, `RNT-05`)
- Nếu có phát sinh trả muộn, thiếu nhiên liệu hoặc hư hỏng ngoài hao mòn thông thường, `DSP` lập **Đề nghị phụ phí (`SAL-08`)** kèm bằng chứng gửi `MGR` duyệt (`APPROVED`/`REJECTED`).
- Sau khi đủ 02 biên bản độc lập và không còn phụ phí `PENDING`, `DSP` bấm **Hoàn tất (`COMPLETED`)**. Hệ thống giữ độc lập trạng thái thanh toán để `FIN` tiếp tục theo dõi thu công nợ (`BR-06`).
