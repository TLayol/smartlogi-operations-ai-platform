# Toàn Bộ Dữ Liệu UAT Mẫu Trong `logistics.db` (Tham Chiếu Kiểm Thử)

> [!TIP]
> Không cần mở SQLite thủ công: khi chạy `python start.py` (hoặc `python start.py --web-only`), [seed.py](../backend/app/seed.py#L36-L270) tự động khởi tạo CSDL tại `FMP_Group9/data/logistics.db` với đầy đủ các bản ghi bên dưới.

---

## 1. Tài khoản nội bộ (`users` — 8 tài khoản)

| ID | Username | Mật khẩu | Tên hiển thị | Vai trò | Trạng thái |
|---:|---|---|---|---|---|
| 1 | `admin` | `Admin@12345` | Quản trị Hệ thống (ADM) | `ADM` | `ACTIVE` |
| 2 | `manager` | `Manager@123` | Nguyễn Minh Quân (MGR) | `MGR` | `ACTIVE` |
| 3 | `sales01` | `Sales@12345` | Trần Thu Hà (SAL) | `SAL` | `ACTIVE` |
| 4 | `dispatch01` | `Dispatch@123` | Lê Văn Hùng (DSP) | `DSP` | `ACTIVE` |
| 5 | `warehouse01` | `Warehouse@123` | Phạm Quang Huy (WHS) | `WHS` | `ACTIVE` |
| 6 | `finance01` | `Finance@123` | Đặng Thị Lan (FIN) | `FIN` | `ACTIVE` |
| 7 | `dual_sal_dsp` | `DualRole@123` | Hoàng Đức Anh (SAL+DSP) | `SAL,DSP` | `ACTIVE` |
| 8 | `locked_user` | — | Tài khoản Bị khóa | `SAL` | `LOCKED` (test negative) |

---

## 2. Khách hàng (`customers` — 10 hồ sơ)

| Mã | Loại | Tên khách hàng / Tổ chức | SĐT |
|---|---|---|---|
| `CUS-0001` | `COMPANY` | Công ty CP Thiết Bị Điện Minh Long | `0912345678` |
| `CUS-0002` | `COMPANY` | Công ty TNHH Thực Phẩm Sạch Bảo An | `0988776655` |
| `CUS-0003` | `INDIVIDUAL` | Lê Hoàng Nam | `0905112233` |
| `CUS-0004` | `COMPANY` | Công ty TNHH Thương Mại Đại Phát (Chi nhánh 2) | `0912345678` |
| `CUS-0005` | `COMPANY` | Công ty TNHH Vật Liệu Cũ Ngừng Giao Dịch | `0933445566` |
| `CUS-0006` | `COMPANY` | Công ty CP Nội Thất Gỗ Việt | `0914556677` |
| `CUS-0007` | `COMPANY` | Công ty TNHH Dược Phẩm Khô Trường Thịnh | `0966112233` |
| `CUS-0008` | `INDIVIDUAL` | Bùi Đức Thành | `0975334455` |
| `CUS-0009` | `COMPANY` | Công ty TNHH Cơ Khí Chính Xác Bắc Bộ | `0983221144` |
| `CUS-0010` | `COMPANY` | Công ty CP Hàng Tiêu Dùng Phương Đông | `0904998877` |

*(Ghi chú: `CUS-0001` và `CUS-0004` dùng chung SĐT `0912345678` để kiểm chứng tính năng `SRI-02` gợi ý khách trùng.)*

---

## 3. Yêu cầu dịch vụ (`service_requests` — 16 hồ sơ) & Token Public (`/tracking`)

- Tổng cộng `16` yêu cầu từ `REQ-2026-0001` đến `REQ-2026-0016` (gồm đủ `NEW`, `CLARIFYING`, `QUOTING`, `CONFIRMED`, `CLOSED_LOST`).
- **Token tra cứu Public từ [seed.py](../backend/app/seed.py#L253-L254):**
  - Mã yêu cầu: `REQ-2026-0001`
  - Token: `demo-track-token-smartlogi-2026-0001`

---

## 4. Báo giá (`quotes` — 14 báo giá)

| Mã | Dịch vụ | Trạng thái | Ghi chú kiểm thử |
|---|---|---|---|
| `QUO-2026-0001` .. `0009` | Đủ 3 dịch vụ | `ACCEPTED` | Đã chuyển thành `ORD-2026-0001..0009` |
| `QUO-2026-0010` | `TRANSPORT` | `SUPERSEDED` | Bản báo giá cũ đã bị thay thế |
| `QUO-2026-0011` | `TRANSPORT` | `SENT` | Có thể chốt thành đơn mới khi đăng nhập `sales01` |
| `QUO-2026-0012` | `RENTAL` | `EXPIRED` | Báo giá hết hạn |
| `QUO-2026-0013` | `TRANSPORT` | `DRAFT` | Có thể phát hành (`SENT`) |
| `QUO-2026-0014` | `WAREHOUSE` | `REJECTED` | Khách từ chối |

---

## 5. Đơn dịch vụ (`service_orders` — 9 đơn)

| ID | Mã đơn | Dịch vụ | Trạng thái | Giá trị (VND) | Ghi chú |
|---:|---|---|---|---:|---|
| 1 | `ORD-2026-0001` | `TRANSPORT` | `COMPLETED` | `2.800.000` | Đơn đã hoàn thành — dùng test bẫy `WAA-04 BR-15` & `IDP` |
| 2 | `ORD-2026-0002` | `TRANSPORT` | `CANCELLED` | `1.600.000` | Có phiếu thu đảo (`REV-2026-0001`) |
| 3 | `ORD-2026-0003` | `RENTAL` | `IN_PROGRESS` | `3.600.000` | Đang thuê xe `RNT-2026-0001` |
| 4 | `ORD-2026-0004` | `RENTAL` | `COMPLETED` | `2.400.000` | Đã trả xe `RNT-2026-0002` |
| 5 | `ORD-2026-0005` | `WAREHOUSE` | `IN_PROGRESS` | `3.800.000` | Gắn với `LOT-2026-0001` |
| 6 | `ORD-2026-0006` | `WAREHOUSE` | `IN_PROGRESS` | `2.200.000` | Gắn với `LOT-2026-0002` |
| 7 | `ORD-2026-0007` | `TRANSPORT` | `CONFIRMED` | `2.000.000` | Chuyến `TRN-2026-0003` chưa phân xe |
| 8 | `ORD-2026-0008` | `RENTAL` | `CONFIRMED` | `3.000.000` | Thuê xe `RNT-2026-0003` chưa gán xe |
| 9 | `ORD-2026-0009` | `WAREHOUSE` | `IN_PROGRESS` | `4.500.000` | Gắn với `LOT-2026-0003` |

---

## 6. Đội xe (`6`), Tài xế (`4`), Chuyến (`3`), Thuê xe (`3`) & Kho (`3` lô / `8` phiếu)

- **Xe:** `29C-101.11` (`VAN_1T`), `29C-202.22` (`TRUCK_2T`), `29C-203.33` (`TRUCK_2T`), `29H-504.44` (`TRUCK_5T`), `29H-505.55` (`MAINTENANCE`), `29C-999.99` (`INACTIVE`).
- **Tài xế:** `DRV-001`, `DRV-002`, `DRV-003` (`ACTIVE`), `DRV-004` (`INACTIVE`).
- **Chuyến vận tải:** `TRN-2026-0001` (`COMPLETED`), `TRN-2026-0002` (`CANCELLED`), **`TRN-2026-0003`** (`UNASSIGNED` — phân/đổi xe khi test `dispatch01`).
- **Thuê xe:** `RNT-2026-0001` (`HANDED_OVER`), `RNT-2026-0002` (`COMPLETED`), **`RNT-2026-0003`** (`UNASSIGNED` — gán xe khi test `dispatch01`).
- **Kho bãi:** `LOT-2026-0001` có **`WHD-2026-0005` (`ADJUSTMENT_IN_REDUCE`, `PENDING_APPROVAL`)** để kiểm thử luồng `manager` duyệt điều chỉnh kho; `LOT-2026-0002` đã xuất hết tồn; `LOT-2026-0003` còn hàng trong kho.
