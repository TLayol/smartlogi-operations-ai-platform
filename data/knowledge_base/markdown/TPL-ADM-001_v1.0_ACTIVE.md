---
doc_code: TPL-ADM-001
doc_version: 1.0
doc_type: TPL
status: ACTIVE
visibility: INTERNAL
applies_to: ADM-04, NFR-08, NFR-09, NFR-11
srs_adaptation_notes: Cấm ghi secret, mật khẩu, chuỗi kết nối CSDL hoặc Token tra cứu vào phiếu sự cố.
---

# TPL-ADM-001 — Mẫu Phiếu Sự Cố Kỹ Thuật & Biên Bản Diễn Tập Khôi Phục

> **Cảnh báo bảo mật bắt buộc:** Tuyệt đối **không** ghi mật khẩu, khóa bí mật (JWT secret), chuỗi kết nối có mật khẩu hay Token tra cứu khách hàng vào các biên bản dưới đây.

## Phần A — Phiếu ghi nhận & đóng Sự cố kỹ thuật (`NFR-08`)
- **Mã sự cố:** `INC-YYYY-XXXX` | **Mức độ:** `Sev-1` / `Sev-2` / `Sev-3` / `Sev-4`
- **Thời điểm phát hiện:** `DD/MM/YYYY HH:mm` | **Thời điểm khắc phục xong:** `DD/MM/YYYY HH:mm`
- **Mã truy vết kỹ thuật (`X-Correlation-ID`):** `………………………………`
- **Mô tả hiện tượng & Các bước tái hiện:** `………………………………………………………`
- **Phân tích nguyên nhân gốc (Root Cause Analysis):** `……………………………………………`
- **Biện pháp khắc phục / Phương án Rollback đã áp dụng:** `……………………………………`
- **Hành động phòng ngừa tái diễn & Xác nhận đóng (`ADM` / `MGR`):** `…………………………`

## Phần B — Biên bản kiểm tra diễn tập khôi phục bản sao lưu (`NFR-09`)
- **Ngày diễn tập:** `DD/MM/YYYY` | **Môi trường thử nghiệm tách biệt:** `………………………`
- **Tên tệp sao lưu CSDL & Tệp đính kèm sử dụng:** `………………………………………………`
- **Thời gian khôi phục thực tế:** `…… giờ …… phút` *(Đánh giá so với mục tiêu `RTO <= 8 giờ`: `[ ] Đạt` / `[ ] Không đạt`)*
- **Bảng đối chiếu toàn vẹn dữ liệu tối thiểu 03 dịch vụ:**
  1. Đơn Vận tải (`ORD-*` / `TRN-*`) + tải mở thành công tệp POD: `[ ] Đạt` (Mã đơn: `…………`)
  2. Đơn Thuê xe (`ORD-*` / `RNT-*`) + tải mở thành công 02 biên bản giao/nhận: `[ ] Đạt` (Mã đơn: `…………`)
  3. Đơn Kho bãi (`ORD-*` / `LOT-*`) + đối chiếu tồn theo `KIEN`/`THUNG`/`PALLET` & chứng từ kho: `[ ] Đạt` (Mã đơn: `…………`)
- **Kết luận & Chữ ký xác nhận:** Quản trị hệ thống (`ADM`) & Quản lý vận hành (`MGR`).
