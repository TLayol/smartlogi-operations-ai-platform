---
doc_code: SOP-WHS-001
doc_version: 1.1
doc_type: SOP
status: ACTIVE
visibility: INTERNAL
applies_to: WHS-01 đến WHS-06, E2E-03
srs_adaptation_notes: Bản ACTIVE v1.1 — nhấn mạnh tồn kho về 0 KHÔNG tự đóng đơn kho; WHS bắt buộc xác nhận thủ công hết đợt nhập và sạch chứng từ treo.
---

# SOP-WHS-001 v1.1 (ACTIVE) — Quy Trình Nhập, Xuất & Đóng Lô Kho Trung Chuyển

## 1. Bước 1 — Tiếp nhận & Chuẩn bị Lô hàng (`WAITING_RECEIPT`, `WHS-01`)
- Mỗi Đơn dịch vụ Kho (`ORD-*`) ở trạng thái `CONFIRMED` khởi tạo duy nhất **01 Lô hàng (`LOT-*`)** ở trạng thái `WAITING_RECEIPT` kèm danh sách các dòng hàng dự kiến (mã hàng, tên hàng, đơn vị cố định `KIEN`/`THUNG`/`PALLET`, số lượng dự kiến, khối lượng ước tính kg).
- Nhân viên kho (`WHS`) rà soát quy cách bảo quản (`storage_notes`), kiểm tra danh mục hàng cấm lưu kho (`POL-WHS-001`) và chuẩn bị khu vực tiếp nhận khô ráo, tuân thủ PCCC và tiêu chuẩn 5S.

## 2. Bước 2 — Nhập kho nhiều đợt (`WHS-02`)
- Khi xe chở hàng của khách đến Kho Long Biên, `WHS` thực hiện kiểm đếm thực tế, kiểm tra tình trạng bao bì và lập **Phiếu Nhập kho (`INBOUND`)** ở trạng thái `DRAFT` theo `TPL-WHS-001`.
- Trường hợp số lượng thực nhận chênh lệch so với số lượng dự kiến ban đầu, `WHS` ghi rõ lý do chênh lệch và chụp ảnh hiện trạng (nếu có rách/móp bao bì).
- Bấm **Xác nhận (`POST`)**: phiếu chuyển sang bất biến và cộng tồn kho chính xác theo từng dòng hàng. Phiếu nhập `POSTED` đầu tiên tự động chuyển Lô → **`IN_STORAGE`**, Đơn kho → **`IN_PROGRESS`** và bắt đầu ghi nhận thời điểm tính tuổi lưu kho (`first_inbound_at`). Lô có thể tiếp tục nhận thêm nhiều phiếu nhập ở các đợt kế tiếp.

## 3. Bước 3 — Xuất kho từng phần & Liên kết Vận tải (`WHS-03`, `WHS-04`)
- Khi có yêu cầu xuất toàn bộ hoặc xuất từng phần, `WHS` lập **Phiếu Xuất kho (`OUTBOUND`)** dạng `DRAFT`, ghi rõ người nhận/đơn vị nhận và số lượng xuất của từng dòng hàng.
- Nếu khách hàng sử dụng đồng thời chuyến vận tải của SmartLogi lấy hàng tại Kho Long Biên, `WHS` gắn Mã đơn vận tải (`ORD-*`) hợp lệ vào phiếu xuất (hệ thống tự xác thực cùng khách hàng, chưa `CANCELLED` và điểm lấy tại kho).
- Bấm **Xác nhận (`POST`)**: hệ thống kiểm tra chống tồn âm đồng thời (`BR-11`) và trừ tồn kho ngay lập tức. Việc `WHS` xác nhận xuất kho và `DSP` xác nhận nhận hàng lên xe (`PICKED_UP`) được thực hiện độc lập để bảo đảm tách bạch trách nhiệm.

## 4. Bước 4 — Xử lý sai lệch chứng từ (nếu phát sinh — `WHS-05`)
- Nếu phát hiện đã bấm `POST` thừa số lượng trên phiếu nhập/xuất, `WHS` lập Phiếu điều chỉnh (`WHA-*`) kèm lý do/bằng chứng chuyển Quản lý (`MGR`) duyệt theo `POL-WHS-002`.

## 5. Bước 5 — Chủ động đóng Lô và Kết thúc dịch vụ kho (`WHS-06`)
- **Nguyên tắc bắt buộc (cải tiến từ bản v1.0):** Khi tồn kho của tất cả các dòng hàng giảm về **`0`**, hệ thống **TUYỆT ĐỐI KHÔNG tự động đóng lô hay chuyển đơn sang `COMPLETED`** (vì khách có thể còn đợt nhập tiếp theo trong cùng đơn kho).
- Để chốt hoàn tất (`COMPLETED`), nhân viên kho (`WHS`) kiểm tra và thỏa mãn đủ **04 điều kiện**:
  1. Tồn kho hiện tại của mọi dòng hàng đều bằng **`0`**;
  2. Không còn phiếu nhập/xuất nào đang treo ở trạng thái **`DRAFT`**;
  3. Không còn phiếu điều chỉnh kho nào đang ở trạng thái **`PENDING`**;
  4. Không còn đề nghị phụ phí nào của đơn kho ở trạng thái **`PENDING`**.
- `WHS` tích xác nhận *"Không còn đợt nhập hàng tiếp theo"* và bấm **Chốt hoàn tất lô** → Lô và Đơn chuyển `COMPLETED` (độc lập trạng thái thanh toán theo `BR-06`).
