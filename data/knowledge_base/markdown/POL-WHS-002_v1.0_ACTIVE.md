---
doc_code: POL-WHS-002
doc_version: 1.0
doc_type: POL
status: ACTIVE
visibility: INTERNAL
applies_to: WHS-02, WHS-03, WHS-05, BR-11, BR-12
srs_adaptation_notes: Siết chặt BR-11 (công thức tồn kho xác định, chống tồn âm đồng thời, bất biến phiếu POSTED) và BR-12 (điều chỉnh sai số lượng có MGR duyệt, không giảm nhập dưới lượng đã xuất).
---

# POL-WHS-002 — Quy Định Tính Tồn Kho & Điều Chỉnh Chứng Từ Đã Xác Nhận

## 1. Công thức tính tồn kho xác định theo từng dòng hàng (BR-11)
Đối với từng dòng hàng (`WarehouseLotLine`) trong một Lô kho (`LOT-*`), số lượng tồn kho hiện tại luôn được tính xác định theo duy nhất một đơn vị kiểm đếm cố định (`KIEN` / `THUNG` / `PALLET`):

> `Tồn hiện tại = Tổng Nhập (INBOUND POSTED) − Tổng Xuất (OUTBOUND POSTED) − Tổng Điều chỉnh giảm nhập (REDUCE_INBOUND POSTED) + Tổng Điều chỉnh hoàn xuất (REDUCE_OUTBOUND POSTED)`

- **Trạng thái Nháp (`DRAFT`):** Phiếu nhập hoặc phiếu xuất đang ở trạng thái `DRAFT` **tuyệt đối không làm thay đổi tồn kho** và **không giữ chỗ trước số lượng tồn**.
- **Chống tồn kho âm dưới tác vụ đồng thời (`NEG-12`):** Khi bấm `POST` phiếu xuất kho, hệ thống khóa giao dịch và kiểm tra lại số lượng tồn thực tế ngay tại thời điểm ghi sổ; nếu hai nhân viên kho cùng xác nhận xuất vượt quá số tồn hiện có, hệ thống chỉ cho phép giao dịch hợp lệ và chặn giao dịch gây âm tồn.
- **Tính bất biến của chứng từ `POSTED`:** Mọi phiếu nhập kho, phiếu xuất kho và phiếu điều chỉnh sau khi đã xác nhận (`POSTED`) đều **bất biến** — tuyệt đối không được chỉnh sửa nội dung hay xóa khỏi cơ sở dữ liệu (`BR-16`).

## 2. Nguyên tắc điều chỉnh chứng từ sai số lượng (BR-12 & WHS-05)
- **Phạm vi áp dụng duy nhất:** Phiếu điều chỉnh kho (`WHA-*`) chỉ dùng để sửa lỗi **ghi thừa số lượng** trên một phiếu nhập/xuất nguồn đã `POSTED` thuộc Đơn kho đang ở trạng thái **`IN_PROGRESS`**.
- **Các trường hợp KHÔNG ĐƯỢC dùng phiếu điều chỉnh:**
  - Khách nhập thêm hàng thực tế hoặc xuất thêm hàng thực tế → Bắt buộc lập Phiếu Nhập (`INBOUND`) hoặc Phiếu Xuất (`OUTBOUND`) mới.
  - Chuyển hàng hóa giữa hai Lô khác nhau hoặc giữa hai Khách hàng khác nhau → Nghiêm cấm.
  - Đổi mã hàng hoặc đổi đơn vị kiểm đếm của dòng hàng đã phát sinh giao dịch `POSTED` → Nghiêm cấm (`BR-10`).
  - Mở lại hoặc điều chỉnh Đơn kho đã chốt hoàn tất (`COMPLETED`) → Nghiêm cấm.
- **Quy trình 02 cấp kiểm soát (`WHS` đề nghị → `MGR` phê duyệt):**
  1. Nhân viên kho (`WHS`) lập phiếu điều chỉnh (`PENDING`) chọn đúng mã phiếu nguồn `POSTED`, dòng hàng, số lượng cần điều chỉnh (số nguyên dương), ghi rõ lý do sai sót và đính kèm bằng chứng kiểm đếm (`PDF`/`JPG`/`PNG <= 5 MB`).
  2. Duy nhất **Quản lý (`MGR`)** có quyền thẩm định bấm `APPROVED` (tự động ghi sổ `POSTED` cập nhật tồn kho) hoặc `REJECTED` kèm lý do.
  3. **Kiểm tra an toàn kép ngay tại thời điểm `MGR` duyệt:** Hệ thống tự động kiểm tra lại: **(a)** Tổng lượng điều chỉnh cộng dồn trên cùng dòng hàng của phiếu nguồn không vượt quá số lượng đã ghi trên phiếu nguồn, và **(b)** Nếu là điều chỉnh giảm nhập (`REDUCE_INBOUND`), số lượng nhập hiệu lực sau điều chỉnh không được nhỏ hơn tổng lượng hàng đã xuất thực tế (tuyệt đối không tạo ra tồn kho âm).
