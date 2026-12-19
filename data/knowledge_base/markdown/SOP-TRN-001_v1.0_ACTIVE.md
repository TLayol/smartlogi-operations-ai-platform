---
doc_code: SOP-TRN-001
doc_version: 1.0
doc_type: SOP
status: ACTIVE
visibility: INTERNAL
applies_to: TRN-01 đến TRN-05, E2E-01
srs_adaptation_notes: Kết hợp luồng FSM cứng của SRS với toàn văn Tiêu chuẩn ảnh xác minh giao nhận POD (hợp lệ vs bị từ chối) và Quy trình 4 bước giải quyết khiếu nại vận tải.
---

# SOP-TRN-001 — Quy Trình Điều Phối Chuyến Vận Tải, Tiêu Chuẩn POD & Xử Lý Khiếu Nại

## PHẦN I. LUỒNG VẬN HÀNH CHUYẾN VẬN TẢI CHUẨN (FSM: TRN-01..TRN-05, E2E-01)

1. **Bước 1 — Tiếp nhận hồ sơ chờ điều phối (`UNASSIGNED`):** Ngay sau khi `SAL` xác nhận đơn `TRANSPORT`, hệ thống tự động tạo hồ sơ chuyến `TRN-*` ở trạng thái `UNASSIGNED`. Điều phối viên (`DSP`) kiểm tra địa chỉ lấy/giao, người liên hệ, khối lượng hàng hóa (kg) và khung giờ cam kết.

2. **Bước 2 — Phân công xe & tài xế (`UNASSIGNED → ASSIGNED`, `TRN-02`):** `DSP` lọc phương tiện `ACTIVE` có `capacity_kg >= weight_kg` và tài xế `ACTIVE` không trùng lịch `[planned_start, planned_end)` trên **bảng lịch dùng chung** giữa Vận tải và Thuê xe (`BR-07`). Trước thời điểm `PICKED_UP`, `DSP` được phép đổi xe/tài xế hoặc gỡ phân công về `UNASSIGNED` kèm lý do.

3. **Bước 3 — Xác nhận nhận hàng (`ASSIGNED → PICKED_UP`, Đơn → `IN_PROGRESS`, `TRN-03`):** Khi tài xế đến điểm lấy hàng và báo kết quả kiểm tra:

   - Hệ thống kiểm tra khóa vật lý (`BR-09`): chặn `PICKED_UP` nếu xe hoặc tài xế chưa hoàn tất/giải phóng khỏi công việc trước đó.

   - Nếu khối lượng thực tế vượt tải trọng xe đã phân công: **KHÔNG xác nhận `PICKED_UP`**, giữ `ASSIGNED` để đổi xe đủ tải hơn.

   - Khi hợp lệ: `DSP` nhập thời điểm nhận thực tế, người bàn giao, khối lượng thực tế (kg), tình trạng bao bì/niêm phong (và ghi chú sai lệch nếu có).

4. **Bước 4 — Đang vận chuyển & Xử lý sự cố (`PICKED_UP → IN_TRANSIT`, `TRN-05`):** Cập nhật mốc xuất phát. Nếu phát sinh kẹt xe nghiêm trọng, hỏng xe, đổi xe dọc đường hoặc giao hàng thất bại, `DSP` mở bản ghi **Sự cố (`OPEN`)** ghi rõ loại sự cố, thời điểm, người xử lý, dự kiến khắc phục và kết quả đóng (`RESOLVED`). Nếu cần kéo dài thời gian kết thúc dự kiến gây chồng lịch booking tương lai, hệ thống hiển thị danh sách booking bị ảnh hưởng để `DSP` chủ động xử lý (không âm thầm ghi đè lịch tương lai).

5. **Bước 5 — Giao hàng & Kiểm định POD (`IN_TRANSIT → DELIVERED`, `TRN-04`):** `DSP` nhập thời điểm giao thực tế (`>= thời điểm nhận hàng`), họ tên người nhận, kết quả giao và tải lên **tối thiểu 01 tệp bằng chứng POD (`PDF`/`JPG`/`PNG`, tối đa `5 MB`)** đạt chuẩn tại Phần II dưới đây.

6. **Bước 6 — Hoàn tất chuyến (`DELIVERED → COMPLETED`):** Sau khi kiểm tra đã đủ POD và không còn phụ phí `PENDING` (mọi phụ phí phát sinh đã được `MGR` xử lý theo `SAL-08`), `DSP` chốt `COMPLETED`, cập nhật thời điểm giải phóng xe/tài xế thực tế. Hoàn tất vận hành độc lập với thanh toán (`BR-06`).

---

## PHẦN II. TIÊU CHUẨN HÌNH ẢNH XÁC MINH GIAO NHẬN HÀNG HÓA (POD — TRN-04)

*(Áp dụng bắt buộc đối với tệp bằng chứng `PDF`/`JPG`/`PNG <= 5 MB` do tài xế gửi về và Điều phối viên `DSP` thẩm định tải lên hệ thống trước khi xác nhận `DELIVERED`)*

### 1. Tiêu chuẩn hình ảnh POD hợp lệ

Để được công nhận là bằng chứng giao nhận hàng hóa (POD) hợp lệ trên Cổng vận hành SmartLogi, hình ảnh hoặc bản scan biên bản phải thể hiện rõ ràng:

- **Hình ảnh hàng hóa đã giao:** Chụp rõ toàn bộ các kiện/thùng/pallet hàng hóa tại khu vực có đủ ánh sáng trong hoặc ngay sau quá trình dỡ hàng.

- **Hình ảnh rõ ràng về địa điểm giao hàng (Bắt buộc nhận diện được địa chỉ):**

  - Số nhà, biển tên đường hoặc cổng kho/nhà máy nơi giao hàng;

  - Thông tin bảng chỉ dẫn tòa nhà/khu công nghiệp hoặc sảnh giao nhận;

  - Cửa kho/nhà của khách hàng (nếu là khách cá nhân) hoặc biển hiệu/logo doanh nghiệp (nếu là khách tổ chức/nhà xưởng).

- **Chữ ký xác nhận trên Biên bản giao nhận (nếu giao bằng chứng từ giấy):** Bản chụp/scan rõ nét Phiếu giao hàng có đầy đủ chữ ký, họ tên người nhận, thời điểm nhận và ghi chú tình trạng hàng hóa.

### 2. Danh mục hình ảnh POD KHÔNG HỢP LỆ (Điều phối viên `DSP` phải từ chối và yêu cầu chụp lại)

- **Hình ảnh bị mờ, nhòe, ngược sáng hoặc quá tối** không thể nhận diện được kiện hàng hay nội dung biên bản.

- **Ảnh chụp quá cận / đã phóng to** làm mất bối cảnh địa điểm giao hàng và không nhìn rõ số lượng kiện hàng.

- **Hình ảnh không liên quan** (chỉ chụp mặt đường, cabin xe, không có dấu hiệu của hàng hóa thực tế được bàn giao).

- **Ảnh tự chụp cá nhân (selfie)** hoặc ảnh không phục vụ mục đích xác minh hàng hóa.

- **Ảnh bị che ống kính / màn hình trống / tệp lỗi định dạng** hoặc vượt quá `5 MB` / không thuộc chuẩn `PDF`, `JPG`, `PNG`.

### 3. Quy tắc bảo mật riêng tư khi chụp ảnh POD

- Ưu tiên chụp hàng hóa kèm địa điểm giao nhận và biên bản có chữ ký; **không bắt buộc chụp cận mặt người nhận hàng**.

- Nếu có hình ảnh cá nhân người nhận trong khung hình, tài xế phải thông báo trước và được sự đồng ý của người nhận hàng.

- Ảnh POD được lưu trữ bảo mật nội bộ trên hệ thống (`NFR-07`, `BR-18`) và chỉ nhân sự có phân quyền mới được tải xuống; tuyệt đối không chia sẻ lên mạng xã hội hay công khai trên trang tra cứu khách hàng.

---

## PHẦN III. QUY TRÌNH 4 BƯỚC TIẾP NHẬN & GIẢI QUYẾT KHIẾU NẠI VẬN TẢI

### 1. Phạm vi áp dụng quy trình khiếu nại

Quy trình này áp dụng cho Người dùng của SmartLogi, bao gồm khách hàng cá nhân và doanh nghiệp sử dụng hệ thống website của công ty cho các dịch vụ Vận tải hàng hóa, Cho thuê xe vận tải tự lái và Kho bãi trung chuyển của SmartLogi.

### 2. Các bước tiếp nhận và xử lý khiếu nại

Bước 1: Tiếp nhận Khiếu nại 1. Người dùng có thể gửi khiếu nại tới SmartLogi qua Hotline `1900-6868`, email `cskh@smartlogi.vn` hoặc trực tiếp qua nhân viên Kinh doanh (`SAL`) phụ trách đơn. 2. Người dùng cần cung cấp mã đơn hàng và các tài liệu hỗ trợ liên quan đến khiếu nại. 3. Sau khi người dùng cung cấp đầy đủ bằng chứng và tài liệu cần thiết, nhân viên chăm sóc khách hàng sẽ xác nhận khiếu nại và chuyển đến bộ phận liên quan sớm nhất có thể.

Bước 2: Xử lý Khiếu nại Trong vòng 3 ngày làm việc kể từ khi nhận được khiếu nại, nhân viên xử lý khiếu nại của SmartLogi sẽ thông báo cho người dùng nếu khiếu nại hợp lệ để xử lý. Nếu khiếu nại không hợp lệ, chúng tôi sẽ gửi thông báo đến email đăng ký của người dùng.

Bước 3: Điều tra Khiếu nại SmartLogi có thể liên hệ với người dùng qua điện thoại hoặc email để yêu cầu thêm thông tin, bao gồm chi tiết về sự cố vận tải, thuê xe hoặc kho bãi và các bằng chứng hỗ trợ. Người dùng được khuyến khích cung cấp thông tin này kịp thời để hỗ trợ quy trình xử lý khiếu nại theo đúng Điều khoản và Điều kiện chính thức của công ty.

Bước 4: Giải quyết và Thông báo SmartLogi sẽ cung cấp kết quả xử lý cho người dùng trong vòng 10 đến 15 ngày làm việc kể từ ngày tiếp nhận khiếu nại. SmartLogi cam kết luôn minh bạch và tuân thủ tất cả các luật hiện hành về bảo vệ người dùng.

### 3. Hỗ trợ ưu tiên đối với khách hàng cần hỗ trợ đặc biệt

- Trong trường hợp người dùng được xác định là dễ bị tổn thương theo luật hiện hành (ví dụ: do tuổi tác, khuyết tật hoặc hoàn cảnh đặc biệt), người dùng cần cung cấp chứng từ về tình trạng của mình ngay từ đầu để được hưởng quyền ưu tiên theo Luật Bảo vệ Người dùng. - Sau khi nhận được chứng từ hợp lệ, SmartLogi sẽ ưu tiên xử lý khiếu nại và đẩy nhanh quy trình trên thời gian tiêu chuẩn.

### 4. Thời hiệu tiếp nhận khiếu nại

Đối với dịch vụ giao hàng:

- Sáu (06) tháng, kể từ ngày hoàn tất đơn hàng vận chuyển đối với khiếu nại về việc mất hàng hóa vận chuyển, chuyển phát hàng hóa vận chuyển chậm so với thời gian toàn trình đã công bố; - Một (01) tháng, kể từ ngày hàng hóa vận chuyển được phát cho người nhận đối với khiếu nại về việc hàng hóa vận chuyển bị suy suyển, hư hỏng, về giá cước và các nội dung khác có liên quan trực tiếp đến hàng hóa vận chuyển.

### 5. Thời hạn giải quyết khiếu nại tối đa

Không quá hai (02) tháng, kể từ ngày nhận được khiếu nại.
