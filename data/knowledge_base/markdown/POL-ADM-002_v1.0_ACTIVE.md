---
doc_code: POL-ADM-002
doc_version: 1.0
doc_type: POL
status: ACTIVE
visibility: INTERNAL
applies_to: ADM-05, ADM-06, PAY-04, BR-06, BR-10, BR-13
srs_adaptation_notes: Phân biệt cứng Snapshot vs Phát sinh theo kỳ, tính trọn ngày kết thúc Asia/Ho_Chi_Minh, chống đếm đôi đơn nhiều dòng phí, bảo vệ CSV Formula Injection.
---

# POL-ADM-002 — Quy Định Chỉ Số Dashboard & Nguyên Tắc Đối Chiếu Báo Cáo

## 1. Phân biệt bắt buộc: Chỉ số Hiện trạng (Snapshot) vs Chỉ số Phát sinh theo kỳ
1. **Chỉ số Hiện trạng (`Snapshot` — luôn phản ánh đúng thực tại lúc xem, KHÔNG bị cắt ngầm theo khoảng ngày lọc):**
   - Số lượng Yêu cầu mới (`NEW`) và yêu cầu chưa có nhân viên Kinh doanh phụ trách;
   - Số lượng Phương tiện theo trạng thái (`ACTIVE`, đang thực hiện `IN_USE`, bảo dưỡng `MAINTENANCE`, ngừng dùng `INACTIVE`);
   - Số lượng Lô kho đang lưu trữ (`IN_STORAGE`) và tổng tồn kho tách riêng từng đơn vị đếm (`KIEN`, `THUNG`, `PALLET`);
   - Tổng số tiền **Còn phải thu** toàn công ty và số lượng **Đơn quá hạn thanh toán** tại ngày hiện tại.
2. **Chỉ số Phát sinh theo kỳ (`Period Metrics` — lọc trọn vẹn từ `00:00:00` ngày bắt đầu đến `23:59:59` ngày kết thúc theo múi giờ `Asia/Ho_Chi_Minh`):**
   - Số yêu cầu mới phát sinh: tính theo **ngày tạo yêu cầu (`created_at`)**;
   - Số đơn dịch vụ mới xác nhận: tính theo **ngày xác nhận đơn (`confirmed_at`)**;
   - Số đơn hoàn tất: tính theo **ngày hoàn tất vận hành (`completed_at`)**;
   - Tổng số tiền đã thu thực tế trong kỳ: tính theo **ngày thu thực tế (`paid_at`)** của các khoản thu `POSTED` trừ đi các bản ghi đảo `REVERSAL` trong kỳ.

## 2. Nguyên tắc đối chiếu chống sai lệch số liệu
- **Chống đếm trùng (`Anti-Double-Counting`):** Khi thống kê số đơn hoặc tổng giá trị đơn dịch vụ, tuyệt đối không để phép nối bảng nhiều dòng báo giá (`QuoteLine`), nhiều phụ phí (`Surcharge`) hoặc nhiều đợt thanh toán (`Payment`) làm nhân đôi giá trị hoặc số lượng đơn.
- **Loại trừ đơn đã hủy (`CANCELLED`):** Đơn `CANCELLED` không được cộng vào doanh số phải thu hiệu lực hay tổng công nợ còn phải thu.
- **Không gộp đơn vị tồn kho (`BR-10`):** Báo cáo kho luôn hiển thị riêng từng đơn vị `Kiện`, `Thùng`, `Pallet`.
- **Thuật ngữ tài chính chính xác:** Tổng giá trị các đơn `COMPLETED` hoặc tổng tiền đã thu là chỉ số **doanh thu/thu tiền vận hành theo đơn**, **tuyệt đối không gắn nhãn là "Lợi nhuận kế toán"** (do hệ thống chưa quản lý chi phí nhiên liệu, lương, khấu hao và kế toán thuế).

## 3. Quy định xuất tệp báo cáo CSV (`ADM-06`)
- Chức năng xuất CSV chỉ cấp cho vai trò được phép (`MGR`, `FIN`, `SAL` theo đúng phạm vi dữ liệu được xem), xuất đúng tập bản ghi theo bộ lọc đang áp dụng.
- **Chống tấn công CSV Formula Injection:** Mọi ô dữ liệu văn bản bắt đầu bằng các ký tự nguy hiểm (`=`, `+`, `-`, `@`, `	`, ``) bắt buộc được chèn tiền tố an toàn (`'`) trước khi ghi ra tệp CSV.
- Mỗi lần xuất CSV đều phải được ghi vào **Nhật ký kiểm toán (`Audit Log`)** gồm người xuất, thời điểm và tham số lọc.
