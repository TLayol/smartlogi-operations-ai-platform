---
doc_code: TPL-TRN-001
doc_version: 1.0
doc_type: TPL
status: ACTIVE
visibility: INTERNAL
applies_to: TRN-03, TRN-04, TRN-05
srs_adaptation_notes: Khớp đầy đủ trường bắt buộc của TRN-03 (nhận hàng), TRN-04 (giao hàng & POD <= 5MB) và TRN-05 (sự cố).
---

# TPL-TRN-001 — Mẫu Biên Bản Giao Nhận Hàng Hóa (POD) & Phiếu Sự Cố Chuyến

## Phần A — Xác nhận nhận hàng tại điểm lấy (`TRN-03` — Chuyển `PICKED_UP`)
- **Mã chuyến vận tải:** `TRN-YYYY-XXXX` | **Mã đơn dịch vụ:** `ORD-YYYY-XXXX`
- **Biển kiểm soát xe:** `...` (Tải trọng cho phép: `... kg`) | **Tài xế phụ trách:** `...`
- **Thời điểm nhận hàng thực tế:** `DD/MM/YYYY HH:mm` (`Asia/Ho_Chi_Minh`)
- **Họ tên người bàn giao hàng & SĐT:** `...`
- **Khối lượng thực tế kiểm tra:** `... kg` *(Bắt buộc `<= capacity_kg`; nếu vượt tải trọng thì KHÔNG xác nhận nhận hàng mà giữ `ASSIGNED` để đổi xe)*
- **Số lượng kiện/thùng/pallet & Mã kẹp chì niêm phong (nếu có):** `...`
- **Tình trạng bao bì khi nhận:** `[ ] Nguyên vẹn` | `[ ] Có dấu hiệu móp/rách (ghi rõ chi tiết & chụp ảnh đối chiếu)`
- **Ghi chú sai lệch so với mô tả ban đầu:** `...`

## Phần B — Biên bản giao hàng & Chứng từ POD (`TRN-04` — Chuyển `DELIVERED`)
- **Thời điểm giao hàng thực tế:** `DD/MM/YYYY HH:mm` *(Bắt buộc `>= thời điểm nhận hàng`)*
- **Họ tên người nhận hàng & Chức vụ/Đơn vị:** `...`
- **Kết quả kiểm đếm & Tình trạng giao nhận:** `[ ] Giao đủ, nguyên vẹn` | `[ ] Giao có ghi chú sai lệch/hư hỏng (lập biên bản sự cố kèm theo)`
- **Tệp đính kèm POD bắt buộc (`PDF`/`JPG`/`PNG <= 5 MB`):** Tối thiểu 01 tệp chụp rõ hàng hóa + số nhà/biển công ty điểm giao hoặc bản scan Biên bản giao nhận có chữ ký người nhận (tuân thủ quy chuẩn ảnh POD tại `SOP-TRN-001`).
- **Xác nhận chữ ký:** Đại diện bên giao (Tài xế đội xe SmartLogi) & Đại diện bên nhận hàng.

## Phần C — Phiếu ghi nhận & đóng Sự cố vận tải (`TRN-05`)
- **Mã chuyến:** `TRN-YYYY-XXXX` | **Trạng thái sự cố:** `OPEN` → `RESOLVED`
- **Phân loại sự cố:** Hỏng xe dọc đường / Kẹt xe nghiêm trọng quá ETA / Sai lệch khối lượng – quá tải / Không liên lạc được người nhận (sau tối thiểu 03 cuộc gọi trong 15 phút) / Hư hỏng – rách bao bì / Khác
- **Thời điểm phát sinh & Mô tả chi tiết hiện trường:** `...`
- **Đánh giá ảnh hưởng lịch xe tương lai:** Liệt kê danh sách booking kế tiếp bị ảnh hưởng (nếu kéo dài thời gian dự kiến kết thúc) để `DSP` chủ động điều chỉnh.
- **Nhân sự xử lý (`DSP`), Phương án khắc phục & Kết quả đóng sự cố (`RESOLVED`):** `...`
