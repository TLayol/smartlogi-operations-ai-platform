---
doc_code: TPL-SAL-001
doc_version: 1.0
doc_type: TPL
status: ACTIVE
visibility: INTERNAL
applies_to: SAL-04, SAL-05, SAL-06, BR-03, BR-04
srs_adaptation_notes: Tập trường bắt buộc cho file PDF xuất trực tiếp tại GET /api/v1/sales/quotes/{id}/pdf.
---

# TPL-SAL-001 — Mẫu Báo Giá Dịch Vụ Chính Thức (Quotation Template)

> **Lưu ý hiệu lực:** Mẫu trống không có giá trị cam kết giao dịch. Báo giá chỉ có hiệu lực thương mại khi ở trạng thái `SENT` trên hệ thống, còn trong thời hạn `valid_until` (`23:59:59 Asia/Ho_Chi_Minh`) và được gắn với khách hàng `ACTIVE`.

## 1. Thông tin định danh đầu trang
- **Đơn vị phát hành:** Công ty TNHH Vận Tải & Kho Bãi SmartLogi — Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội | Hotline: `1900-6868` | Email: `cskh@smartlogi.vn`.
- **Mã báo giá:** `QUO-YYYY-XXXX` | **Số phiên bản:** `v1` (ghi rõ liên kết bản cũ nếu thay thế `SUPERSEDED`).
- **Mã yêu cầu gốc:** `REQ-YYYY-XXXX` | **Loại dịch vụ:** `TRANSPORT` / `RENTAL` / `WAREHOUSE`.
- **Khách hàng:** Tên khách hàng (`CUS-*`, bắt buộc `ACTIVE`), Người liên hệ, Số điện thoại, Email.
- **Thời hạn hiệu lực:** Đến `23:59:59` ngày `DD/MM/YYYY` (giờ Việt Nam `Asia/Ho_Chi_Minh`).

## 2. Bảng chi tiết dòng phí (VND nguyên — BR-03)
| STT | Mô tả hạng mục dịch vụ | Số lượng (`> 0`) | Đơn vị tính | Đơn giá (`VND >= 0`) | Thành tiền (Làm tròn VND) |
| :-: | :--- | :-: | :-: | --: | --: |
| 1 | *(Ví dụ: Cước vận tải nguyên chuyến xe tải 2 tấn Hà Nội – Bắc Ninh)* | 1 | chuyến | 2.000.000 | 2.000.000 |
| 2 | *(Ví dụ: Gói hỗ trợ bốc xếp đuôi xe 1 chiều)* | 1 | gói | 300.000 | 300.000 |
| | **TỔNG CỘNG BÁO GIÁ (VND)** | | | | **2.300.000 VND** |

## 3. Điều khoản thương mại & Thông tin thanh toán kèm theo
- Giá trên là **giá cuối cùng theo báo giá bằng VND** (hệ thống chưa tự tách thuế GTGT; nếu cần hóa đơn GTGT vui lòng thông báo để kế toán phát hành theo quy định).
- **Phương thức thanh toán:** Chuyển khoản ngân hàng (ghi rõ `Mã đơn ORD-*`) hoặc Tiền mặt có phiếu thu xác nhận.
- **Phạm vi loại trừ:** Không bao gồm các chi phí phát sinh ngoài phạm vi mô tả (chờ quá giờ tiêu chuẩn, cầu đường BOT chưa liệt kê, bốc xếp phát sinh); mọi phát sinh phải qua đề nghị phụ phí có bằng chứng và phê duyệt của Quản lý (`MGR`).
- **Người lập báo giá (`SAL`):** Họ tên, ngày phát hành, và trạng thái bất biến sau khi `SENT`.
