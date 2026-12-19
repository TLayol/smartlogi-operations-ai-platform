---
doc_code: SOP-PAY-001
doc_version: 1.0
doc_type: SOP
status: ACTIVE
visibility: INTERNAL
applies_to: PAY-01 đến PAY-04
srs_adaptation_notes: Bao gồm ví dụ đối chiếu số liệu chuẩn theo 06_Payment_Tracking.pdf.
---

# SOP-PAY-001 — Quy Trình Ghi Nhận Thu, Đảo Giao Dịch & Đối Chiếu Công Nợ

## 1. Bước 1 — Kiểm tra hồ sơ công nợ đơn dịch vụ (`PAY-01`)
- Nhân viên Tài chính (`FIN`) mở danh sách công nợ theo Đơn dịch vụ (`CONFIRMED`/`IN_PROGRESS`/`COMPLETED`), rà soát giá báo giá đã chốt, danh sách phụ phí `APPROVED` (bỏ qua `PENDING`/`REJECTED`), ngày đến hạn thanh toán và số tiền còn phải thu.

## 2. Bước 2 — Ghi nhận khoản thu (`PAY-02`)
- Sau khi nhận được tiền mặt có phiếu thu hoặc đối chiếu tiền về sao kê tài khoản ngân hàng công ty, `FIN` bấm **Ghi nhận thu tiền**:
  - Nhập số tiền nguyên dương (VND `<= Còn phải thu`), thời điểm thu thực tế (`<= hiện tại`), phương thức (`CASH` hoặc `BANK_TRANSFER`).
  - Nếu là `BANK_TRANSFER`, bắt buộc nhập **Mã tham chiếu giao dịch ngân hàng** (ví dụ mã bút toán sao kê `VCB-...`) và tải lên ảnh/PDF ủy nhiệm chi nếu có (`<= 5 MB`).
- Hệ thống tự cập nhật `Đã thu`, `Còn phải thu` và trạng thái thanh toán (`UNPAID` → `PARTIALLY_PAID` → `PAID`).

## 3. Bước 3 — Xử lý đính chính khi nhập sai bằng Bản ghi đảo (`PAY-03`)
- Nếu phát hiện nhập nhầm khoản thu `POSTED`, `FIN` mở đúng khoản thu gốc (chưa từng bị đảo), chọn **Đảo toàn phần**, nhập lý do sai sót cụ thể và xác nhận.
- Hệ thống sinh bản ghi `REV-*` tương ứng toàn bộ số tiền của khoản thu gốc, hoàn lại số dư `Còn phải thu` và cập nhật lại trạng thái thanh toán.

## 4. Bước 4 — Theo dõi đơn quá hạn thanh toán (`PAY-04`)
- Hằng ngày (sau 00:00 giờ `Asia/Ho_Chi_Minh`), `FIN` lọc bộ lọc **Quá hạn thanh toán** để phối hợp nhân viên Kinh doanh (`SAL`) nhắc đối chiếu công nợ với Khách hàng.

## 5. Ví dụ đối chiếu chuẩn (Kiểm tra tính nhất quán `BR-13`, `BR-14`)
- Đơn dịch vụ `ORD-2026-0001` chốt Báo giá = `2.000.000 VND`.
- Phát sinh 01 phụ phí chờ xe `200.000 VND` đã được `MGR` duyệt (`APPROVED`) và 01 phụ phí bốc xếp `100.000 VND` đang chờ duyệt (`PENDING`).
  - ⇒ `Tổng phải thu` = `2.000.000 + 200.000` = **`2.200.000 VND`** *(không cộng `100.000 VND` đang `PENDING`)*.
- `FIN` ghi nhận thu đợt 1 (`PAY-1`) = `1.000.000 VND` (`BANK_TRANSFER`, mã `VCB-001`).
  - ⇒ `Đã thu` = `1.000.000 VND` | `Còn phải thu` = `1.200.000 VND` | Trạng thái: **`PARTIALLY_PAID`**.
- Phát hiện nhập nhầm đơn, `FIN` đảo toàn phần `PAY-1` (sinh `REV-1` = `1.000.000 VND`).
  - ⇒ `Đã thu` = `0 VND` | `Còn phải thu` = `2.200.000 VND` | Trạng thái: **`UNPAID`**.
