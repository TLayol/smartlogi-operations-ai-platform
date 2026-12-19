---
doc_code: TPL-WHS-001
doc_version: 1.0
doc_type: TPL
status: ACTIVE
visibility: INTERNAL
applies_to: WHS-02, WHS-03, WHS-05, WHS-06
srs_adaptation_notes: Ánh xạ đầy đủ cấu trúc pháp lý Mẫu 01-VT & 02-VT sang chứng từ kho trung chuyển điện tử của SmartLogi; bỏ cột Tài khoản Nợ/Có và Đơn giá vốn kế toán do ngoài phạm vi phần mềm vận hành kho trung chuyển theo SRS.
---

# TPL-WHS-001 — Bộ Mẫu Chứng Từ Kho Trung Chuyển (Đối Chiếu Thông Tư 200/2014/TT-BTC)

> **Ghi chú chuyển đổi chuẩn SRS:** Bộ mẫu dưới đây kế thừa đầy đủ cấu trúc kiểm soát số lượng và trách nhiệm ký nhận của **Mẫu số 01-VT (Phiếu nhập kho)** và **Mẫu số 02-VT (Phiếu xuất kho)** ban hành kèm theo Thông tư 200/2014/TT-BTC của Bộ Tài chính, đồng thời lược bỏ các cột định khoản kế toán (`Nợ/Có`) và `Đơn giá vốn/Thành tiền hàng hóa` do Kho trung chuyển SmartLogi quản lý theo số lượng kiểm đếm (`KIEN`/`THUNG`/`PALLET`) của hàng khách gửi, không hạch toán giá vốn tồn kho.

---

## MẪU 1 — PHIẾU NHẬP KHO TRUNG CHUYỂN (`INBOUND` — Đối chiếu Mẫu số 01-VT)
- **Đơn vị quản lý kho:** Công ty TNHH Vận Tải & Kho Bãi SmartLogi — Kho trung chuyển Long Biên (`KHO-HN-01`, Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội).
- **Số phiếu hệ thống:** `WHD-YYYY-XXXX` | **Trạng thái:** `DRAFT` → `POSTED` (Bất biến sau `POST`)
- **Mã lô hàng:** `LOT-YYYY-XXXX` | **Mã đơn dịch vụ:** `ORD-YYYY-XXXX` | **Khách hàng:** `CUS-*`
- **Thời điểm thực nhập:** `…:…` ngày `…/…/20……` (`Asia/Ho_Chi_Minh`)
- **Họ và tên người giao hàng:** ……………………………………… **Biển số xe giao (nếu có):** …………………
- **Ghi chú kiểm đếm / Lý do chênh lệch so với dự kiến:** …………………………………………………………………

| STT | Mã hàng | Tên hàng hóa, quy cách đóng gói | Đơn vị tính cố định (`BR-10`) | SL dự kiến lô | SL thực nhập đợt này | Tình trạng bao bì khi nhập |
| :-: | :--- | :--- | :-: | :-: | :-: | :--- |
| 1 | `TP-001` | Hộp gia vị đóng kiện tiêu chuẩn | `KIEN` | 100 | 60 | Nguyên vẹn, khô ráo |
| 2 | `TP-002` | Bao gạo đóng pallet quấn màng PE | `PALLET` | 10 | 10 | Nguyên vẹn, chắc chắn |

- **Lưu ý không gộp tổng khác đơn vị:** Tuyệt đối không cộng `60 Kiện + 10 Pallet` thành một dòng tổng chung.
- **Số chứng từ / Tệp bằng chứng đính kèm (`PDF`/`JPG`/`PNG <= 5 MB`):** ………………………………………
- **Quy trình luân chuyển (bản in 03 liên khi cần ký tay):** Liên 1 lưu hồ sơ điều hành kho; Liên 2 lưu đối chiếu chứng từ điện tử trên hệ thống; Liên 3 giao Khách hàng / Người giao hàng.
- **Xác nhận chữ ký:** Người lập phiếu (`WHS`) | Người giao hàng | Thủ kho xác nhận `POSTED` (`WHS`).

---

## MẪU 2 — PHIẾU XUẤT KHO TRUNG CHUYỂN (`OUTBOUND` — Đối chiếu Mẫu số 02-VT)
- **Số phiếu hệ thống:** `WHD-YYYY-XXXX` | **Trạng thái:** `DRAFT` → `POSTED` (Bất biến sau `POST`)
- **Mã lô hàng:** `LOT-YYYY-XXXX` | **Mã đơn kho:** `ORD-YYYY-XXXX`
- **Mã đơn vận tải liên kết (tùy chọn — `WHS-04`):** `ORD-YYYY-XXXX` *(Phải cùng khách hàng, chưa `CANCELLED`, điểm lấy tại Kho Long Biên)*
- **Thời điểm thực xuất:** `…:…` ngày `…/…/20……` (`Asia/Ho_Chi_Minh`)
- **Họ và tên người nhận hàng / Đơn vị nhận:** ……………………………………… **Biển số xe nhận:** …………………
- **Địa điểm nhận / Ghi chú xuất hàng:** ……………………………………………………………………………………

| STT | Mã hàng | Tên hàng hóa | Đơn vị tính cố định (`BR-10`) | Tồn khả dụng trước xuất | SL thực xuất (`<= Tồn`) | Tình trạng bàn giao |
| :-: | :--- | :--- | :-: | :-: | :-: | :--- |
| 1 | `TP-001` | Hộp gia vị đóng kiện tiêu chuẩn | `KIEN` | 60 | 25 | Nguyên vẹn |

- **Tệp bằng chứng đính kèm (`<= 5 MB`):** Bản chụp phiếu xuất ký nhận hoặc ảnh bàn giao lên xe.
- **Xác nhận chữ ký:** Người lập phiếu (`WHS`) | Người nhận hàng / Tài xế | Thủ kho xác nhận `POSTED` (`WHS`).

---

## MẪU 3 — PHIẾU ĐỀ NGHỊ & PHÊ DUYỆT ĐIỀU CHỈNH CHỨNG TỪ KHO (`WHA-*` — `WHS-05`, `BR-12`)
- **Mã phiếu điều chỉnh:** `WHA-YYYY-XXXX` | **Trạng thái:** `PENDING` → `APPROVED` (`POSTED`) / `REJECTED`
- **Mã lô & Đơn kho (bắt buộc `IN_PROGRESS`):** `LOT-YYYY-XXXX` / `ORD-YYYY-XXXX`
- **Mã phiếu chứng từ nguồn bị ghi thừa (`POSTED`):** `WHD-YYYY-XXXX` (`INBOUND` hoặc `OUTBOUND`)
- **Loại điều chỉnh:** `REDUCE_INBOUND` (Giảm số lượng nhập ghi thừa) / `REDUCE_OUTBOUND` (Hoàn số lượng xuất ghi thừa)
- **Dòng hàng điều chỉnh:** Mã hàng / Tên hàng / Đơn vị tính cố định | **Số lượng điều chỉnh (nguyên dương):** `……`
- **Lý do sai lệch kiểm đếm chi tiết (bắt buộc):** ………………………………………………………………………
- **Tệp bằng chứng kiểm kê (`PDF`/`JPG`/`PNG <= 5 MB`):** ………………………………………………………………
- **Người đề nghị (`WHS`):** Họ tên, thời điểm | **Quyết định phê duyệt của Quản lý (`MGR`):** `APPROVED` / `REJECTED`, lý do, thời điểm duyệt *(Hệ thống tự kiểm tra không vượt phiếu nguồn và không làm tồn kho âm ngay tại lúc duyệt)*.
