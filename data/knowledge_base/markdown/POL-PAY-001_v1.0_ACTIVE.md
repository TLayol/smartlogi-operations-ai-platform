---
doc_code: POL-PAY-001
doc_version: 1.0
doc_type: POL
status: ACTIVE
visibility: INTERNAL
applies_to: PAY-01 đến PAY-04, BR-06, BR-13, BR-14
srs_adaptation_notes: Bám sát 100% BR-06, BR-13, BR-14 (không tích hợp ngân hàng tự động, không đặt cọc/tạm ứng, cấm thu vượt sinh số dư âm, đảo toàn phần tối đa 01 lần).
---

# POL-PAY-001 — Chính Sách Quản Lý Khoản Phải Thu & Đối Chiếu Thanh Toán

## 1. Công thức tính Phải thu & Độc lập với tiến độ vận hành (BR-06, BR-13)
- **Đối với Đơn dịch vụ chưa hủy (`CONFIRMED` / `IN_PROGRESS` / `COMPLETED`):**
  - `Tổng phải thu = Giá báo giá đã chốt (quoted_total_vnd) + Tổng các khoản phụ phí ở trạng thái APPROVED`
  - `Tổng đã thu hiệu lực = Tổng các khoản thu (RECEIPT POSTED) − Tổng các bản ghi đảo (REVERSAL POSTED)`
  - `Còn phải thu = Tổng phải thu − Tổng đã thu hiệu lực`
  - Phụ phí đang chờ duyệt (`PENDING`) hoặc bị từ chối (`REJECTED`) **không** được tính vào Tổng phải thu.
- **Đối với Đơn đã hủy hợp lệ (`CANCELLED` theo `BR-15`):** Khoản phải thu hiệu lực tự động về **`0 VND`** (trạng thái thanh toán `NOT_APPLICABLE`), giữ nguyên giá báo giá gốc cho mục đích kiểm toán lịch sử và loại hoàn toàn khỏi báo cáo tổng công nợ cần thu.
- **Độc lập Vận hành – Tài chính (`BR-06`):** Đơn vận tải, thuê xe hoặc kho hoàn toàn có thể chốt `COMPLETED` khi khách chưa thanh toán đủ (công nợ trả sau theo `payment_due_date`), và ngược lại khách có thể thanh toán trước 100% trong khi đơn đang thực hiện. Nếu sau khi đã `PAID` phát sinh thêm phụ phí `APPROVED`, trạng thái thanh toán tự động chuyển về `PARTIALLY_PAID` để tiếp tục thu phần phát sinh.

## 2. Quy định ghi nhận thanh toán thủ công & Chống thu vượt (BR-14, PAY-02)
- Phân hệ theo dõi thanh toán **không tích hợp cổng thanh toán trực tuyến, ví điện tử hay tự động đồng bộ sao kê ngân hàng**; bộ phận Tài chính (`FIN`) chủ động đối chiếu chứng từ thu thực tế (phiếu thu tiền mặt hoặc sao kê ngân hàng) rồi ghi nhận thủ công lên hệ thống.
- **Phương thức hợp lệ:**
  - `CASH` (Tiền mặt VND);
  - `BANK_TRANSFER` (Chuyển khoản ngân hàng — **bắt buộc nhập `Mã tham chiếu giao dịch ngân hàng`**, hệ thống chặn trùng mã tham chiếu trên cùng một đơn dịch vụ).
- **Cấm thu vượt số còn phải thu (Chống số dư âm):** Hệ thống kiểm tra khóa đồng thời ngay tại thời điểm ghi sổ, tuyệt đối chặn mọi giao dịch khiến `Tổng đã thu hiệu lực > Tổng phải thu` (kể cả khi 02 nhân viên `FIN` cùng thao tác đồng thời).
- **Không theo dõi đặt cọc/tạm ứng trên hệ thống:** Hệ thống chỉ ghi nhận thanh toán cho Đơn dịch vụ đã xác nhận (`ORD-*`), không lưu tiền cọc trước khi có đơn hay giữ tiền thừa của khách.

## 3. Quy định Đảo khoản thu nhập sai (BR-14, PAY-03)
- Mọi bản ghi thu tiền đã xác nhận (`POSTED`) đều **bất biến** — không được sửa số tiền hay xóa bản ghi.
- Khi phát hiện sai sót nhập liệu (nhập nhầm đơn, nhầm số tiền hoặc nhầm phương thức), nhân viên `FIN` lập **Bản ghi đảo toàn phần (`REVERSAL`)** liên kết trực tiếp tới khoản thu gốc kèm **lý do chi tiết bắt buộc**.
- **Ràng buộc chống đảo lặp:** Mỗi khoản thu gốc chỉ được đảo **tối đa 01 lần** và **không được đảo một bản ghi đảo**. Nếu cần ghi lại số tiền đúng sau khi đảo, nhân viên `FIN` tạo một khoản thu mới hợp lệ.
- **Lưu ý nghiệp vụ:** Bản ghi đảo là thao tác đính chính sổ theo dõi thanh toán nội bộ, **không phải lệnh hoàn tiền qua ngân hàng** và không thay thế biên bản điều chỉnh hóa đơn GTGT.

## 4. Quy định Cờ quá hạn thanh toán (PAY-04)
- Một đơn dịch vụ bị đánh dấu **Quá hạn thanh toán (`is_overdue = true`)** khi và chỉ khi: Đơn chưa bị `CANCELLED`, `Còn phải thu > 0`, và **`Ngày hiện tại (theo Asia/Ho_Chi_Minh) > payment_due_date`**.
- Đúng ngày đến hạn (`today == payment_due_date`) **chưa** tính là quá hạn.
