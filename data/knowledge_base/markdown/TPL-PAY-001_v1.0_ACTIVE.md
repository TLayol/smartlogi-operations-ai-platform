---
doc_code: TPL-PAY-001
doc_version: 1.0
doc_type: TPL
status: ACTIVE
visibility: INTERNAL
applies_to: PAY-02, PAY-03, PAY-04
srs_adaptation_notes: Ghi rõ không phải hóa đơn GTGT hay lệnh hoàn tiền ngân hàng.
---

# TPL-PAY-001 — Mẫu Phiếu Ghi Nhận Thu & Đính Chính Thanh Toán Nội Bộ

> **Lưu ý pháp lý:** Các chứng từ theo dõi dưới đây phục vụ quản trị công nợ nội bộ trên hệ thống SmartLogi; **không thay thế Hóa đơn GTGT điện tử** và **không phải lệnh hoàn tiền qua ngân hàng**.

## Phần A — Phiếu ghi nhận khoản thu (`PAY-*` — `RECEIPT POSTED`)
- **Mã giao dịch thu:** `PAY-YYYY-XXXX` | **Mã đơn dịch vụ:** `ORD-YYYY-XXXX` | **Khách hàng:** `CUS-*`
- **Số tiền thu (VND nguyên dương, `<= Còn phải thu`):** `…………………… VND`
- **Thời điểm thu thực tế:** `DD/MM/YYYY HH:mm` (`Asia/Ho_Chi_Minh`)
- **Phương thức thu:** `[ ] CASH (Tiền mặt)` | `[ ] BANK_TRANSFER (Chuyển khoản ngân hàng)`
- **Mã tham chiếu giao dịch ngân hàng (bắt buộc khi `BANK_TRANSFER`, chống trùng trên đơn):** `……………………`
- **Tệp chứng từ đối chiếu đính kèm (`PDF`/`JPG`/`PNG <= 5 MB`):** Ủy nhiệm chi / ảnh biên lai / phiếu thu
- **Ghi chú & Nhân viên Tài chính ghi nhận (`FIN`):** Họ tên, thời điểm ghi sổ.

## Phần B — Phiếu đính chính / Đảo toàn phần khoản thu (`REV-*` — `REVERSAL POSTED`)
- **Mã bản ghi đảo:** `REV-YYYY-XXXX` | **Liên kết Mã khoản thu gốc:** `PAY-YYYY-XXXX` *(chưa từng bị đảo)*
- **Số tiền đảo (toàn phần 100% khoản thu gốc):** `…………………… VND`
- **Lý do sai sót chi tiết (bắt buộc):** *(ghi rõ nhập nhầm đơn / nhầm số tiền / nhầm phương thức)*
- **Nhân viên Tài chính thực hiện (`FIN`):** Họ tên, thời điểm lập bản ghi đảo.
