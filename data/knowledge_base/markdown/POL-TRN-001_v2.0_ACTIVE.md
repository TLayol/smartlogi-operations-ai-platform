---
doc_code: POL-TRN-001
doc_version: 2.0
doc_type: POL
status: ACTIVE
visibility: INTERNAL
applies_to: TRN-02, TRN-03, TRN-04, TRN-05, BR-07, BR-08, BR-09
srs_adaptation_notes: Chuyển đổi toàn văn 09 cấp độ bốc xếp, thông số xe tải Hà Nội 1T/2T/5T, quy định liên lạc 3 cuộc/15 phút, niêm phong thùng xe và Quy tắc an toàn vận hành đội xe; loại bỏ hoàn toàn xe máy, hành khách, COD, giao nhiều điểm và ép mọi phụ phí qua duyệt MGR (SAL-08).
---

# POL-TRN-001 v2.0 (ACTIVE) — Chính Sách Vận Tải Hàng Hóa Nội Địa, Quy Chuẩn Bốc Xếp & An Toàn Đội Xe

## PHẦN I. QUY TẮC ĐIỀU PHỐI & PHẠM VI VẬN TẢI BẮT BUỘC (TRN-01..TRN-05, BR-07, BR-08, BR-09)

### 1. Phạm vi chuyến vận tải & Hàng hóa không tiếp nhận

- Mỗi Đơn vận tải (`ORD-*` → `TRN-*`) tương ứng duy nhất **01 chuyến vận tải nguyên chuyến** gồm **01 điểm lấy hàng và 01 điểm giao hàng** trong lãnh thổ Việt Nam (trung tâm điều phối tại Hà Nội & đi các tỉnh lân cận/toàn quốc).

- **Ngoài phạm vi dịch vụ:** Không hỗ trợ giao nhiều điểm dừng (multi-stop) trong cùng 01 đơn, không hỗ trợ thu hộ tiền hàng (COD), không vận chuyển hành khách, không vận chuyển xe máy/hàng rời ghép đơn, và không cung cấp xe đông lạnh kiểm soát nhiệt độ.

- **Hàng hóa tuyệt đối từ chối vận chuyển:** tiền mặt/kim loại quý, chất ma túy/tiền chất, vũ khí/đạn dược, chất dễ cháy nổ/hóa chất độc hại/phóng xạ, động vật sống hoặc xác động vật, hàng lậu/hàng cấm lưu thông, hàng kinh doanh có điều kiện thiếu hóa đơn chứng từ hợp pháp (xem danh mục chi tiết 15 nhóm tại `POL-SAL-001` Mục 3.2.12).

### 2. Phân xe theo tải trọng & Chống trùng lịch dùng chung (BR-07, BR-08, BR-09)

- Chỉ được phân công phương tiện ở trạng thái **`ACTIVE`** có tải trọng thiết kế `capacity_kg >= khối lượng hàng hóa` và tài xế thuộc biên chế ở trạng thái **`ACTIVE`**.

- Hệ thống kiểm tra chống trùng lịch nửa mở `[start, end)` trên **nguồn dữ liệu lịch dùng chung giữa phân hệ Vận tải (`TRANSPORT`) và Cho thuê xe tự lái (`RENTAL`)** (`BR-07`).

- **Kiểm soát quá tải tại điểm nhận hàng (`TRN-03`):** Nếu khi đến điểm nhận hàng phát hiện khối lượng thực tế vượt quá tải trọng cho phép của xe đã phân công, Điều phối viên (`DSP`) **tuyệt đối không xác nhận `PICKED_UP`** mà giữ hồ sơ ở trạng thái `ASSIGNED` để đổi sang xe đủ tải trọng hơn (và phối hợp `SAL` xử lý chênh lệch thương mại nếu có).

- **Khóa vật lý tài nguyên (`BR-09`):** Nếu xe hoặc tài xế đang bận ở chuyến vận tải chưa `COMPLETED` hoặc xe đang giao thuê tự lái chưa nhận lại thực tế (`RETURNED`), hệ thống **chặn cứng** việc bắt đầu `PICKED_UP` cho chuyến tiếp theo, kể cả khi đã qua giờ kết thúc dự kiến của công việc trước.

### 3. Bằng chứng giao hàng (POD) & Chốt hoàn tất chuyến (TRN-04, BR-06)

- Để chuyển chuyến sang `DELIVERED`, bắt buộc phải nhập thời điểm giao thực tế (`>= thời điểm nhận hàng`), họ tên người nhận hàng, kết quả giao và đính kèm **tối thiểu 01 tệp bằng chứng giao hàng POD (`PDF`/`JPG`/`PNG`, tối đa `5 MB`)** đáp ứng quy chuẩn ảnh xác thực tại `SOP-TRN-001`.

- Chỉ được chuyển sang `COMPLETED` sau khi chuyến đã `DELIVERED`, đủ tệp POD và **không còn bất kỳ đề nghị phụ phí nào đang ở trạng thái `PENDING`**. Hoàn tất vận hành tự động ghi nhận thời điểm giải phóng xe/tài xế thực tế và hoàn toàn độc lập với trạng thái thanh toán (`BR-06`).

---

## PHẦN II. THÔNG SỐ KỸ THUẬT ĐỘI XE & THAM CHIẾU PHỤ PHÍ CHỜ (KHU VỰC HÀ NỘI & NỘI ĐỊA)

> **Lưu ý bắt buộc (`PUB-01`):** Mọi mức cước và phụ phí nêu dưới đây **chỉ là thông số kỹ thuật và mức tham khảo định hướng, không phải báo giá cam kết**. Giá cước chính thức của từng chuyến luôn căn cứ theo Báo giá (`QUO-*`) do nhân viên Kinh doanh (`SAL`) phát hành.

| Mã nhóm xe (`Master Data`) | Tên loại phương tiện | Tải trọng tối đa (`capacity_kg`) | Kích thước thùng tham khảo (D × R × C) | Thể tích tham khảo | Phạm vi vận hành phù hợp |

| :--- | :--- | :---: | :---: | :---: | :--- |

| `VAN_1T` | Xe tải Van 1 tấn | 1.000 kg | 210 cm × 130 cm × 130 cm | ~4 CBM | Giao hàng nội thành Hà Nội (linh hoạt khung giờ) & khu vực lân cận |

| `TRUCK_2T` | Xe tải thùng kín 2 tấn | 2.000 kg | 400 cm × 170 cm × 170 cm | ~10 CBM | Vận chuyển hàng khô nội thành (ngoài giờ cấm tải) & KCN Bắc Ninh, Hưng Yên, Hải Phòng |

| `TRUCK_5T` | Xe tải 5 tấn | 5.000 kg | 600 cm × 220 cm × 220 cm | ~29 CBM | Vận chuyển hàng công nghiệp, hàng pallet khối lượng lớn tuyến liên tỉnh |

### Quy định khung giờ cấm tải & Thời gian chờ tiêu chuẩn

- **Khung giờ cấm tải:** Đối với các dòng xe tải `TRUCK_2T` và `TRUCK_5T`, lịch lấy/giao hàng tại khu vực nội đô Hà Nội phải tuân thủ nghiêm ngặt quy định phân luồng và khung giờ cấm tải hiện hành của cơ quan chức năng; Điều phối viên (`DSP`) và Kinh doanh (`SAL`) có trách nhiệm tư vấn lịch trình phù hợp trước khi chốt báo giá.

- **Thời gian chờ miễn phí tiêu chuẩn:** Tham chiếu thông lệ khai thác xe tải tại Hà Nội & các tỉnh lân cận, thời gian chờ miễn phí tại điểm lấy hàng và điểm giao hàng là **30 – 45 phút** tính từ thời điểm xe có mặt theo lịch hẹn (không tính thời gian bốc xếp đã thỏa thuận).

- **Xử lý chờ quá giờ & phí cầu đường:** Cước vận tải cơ bản chưa bao gồm phí cầu đường/BOT/bến bãi (trừ khi ghi rõ trọn gói trên Báo giá). Mọi khoản phí chờ quá giờ tham khảo (từ `45.000 – 60.000 VND`/block chờ tùy tải trọng xe) hoặc vé cầu đường phát sinh **không tự động cộng vào đơn** mà phải được `DSP` lập Đề nghị phụ phí kèm bằng chứng và trình Quản lý (`MGR`) phê duyệt theo `SAL-08`.

---

## PHẦN III. QUY ĐỊNH CHI TIẾT VỀ DỊCH VỤ BỐC XẾP & PHÂN ĐỊNH TRÁCH NHIỆM (9 CẤP ĐỘ)

Nhằm chuẩn hóa quy trình giao nhận hàng hóa an toàn, minh bạch giữa Khách hàng và Đội xe vận tải, SmartLogi ban hành chi tiết 09 cấp độ tiêu chuẩn về bốc xếp áp dụng cho đội xe tải/van (`1T`, `2T`, `5T`) như sau (gói bốc xếp được thống nhất trước trên Báo giá `QUO-*`; nếu phát sinh ngoài báo giá phải lập đề nghị phụ phí duyệt bởi `MGR` theo `SAL-08`):

### Mục 1 | Đơn hàng không chọn dịch vụ bốc xếp

#### a. Điều kiện hàng hóa:

Khi hàng hóa thỏa mãn cả 2 điều kiện sau:

(1) Khối lượng mỗi kiện hàng hoá dưới 30 Kg

(2) Kích thước 3 chiều mỗi kiện hàng không có 1 chiều nào trên 120cm

LƯU Ý THÊM VỀ LOẠI HÌNH BỐC XẾP

- Trường hợp hàng hóa vượt quá bất kỳ điều kiện hàng hóa nào, khách hàng có trách nhiệm hỗ trợ cùng tài xế trong việc bốc xếp hàng hóa lên hoặc (và) xuống thùng xe cũng như sắp xếp hàng hóa trên thùng xe.

- Trường hợp hàng hóa vượt điều kiện và khách không có khả năng hỗ trợ cùng tài xế thì khách hàng vui lòng chọn dịch vụ Bốc xếp có thêm người hỗ trợ (mục 3, mục 5, mục 7)

#### b. Khoảng cách tối đa từ vị trí lấy hàng đến phương tiện: 0.5m

Hàng hóa tiếp nhận và bàn giao trong thùng xe tại vị trí đuôi xe hoặc (và) hông xe.

#### c. Trách nhiệm của khách hàng:

- Hướng dẫn vị trí dừng xe hoặc đậu xe.

- Khách tự di chuyển, bàn giao và nhận hàng hóa trong thùng xe tại vị trí đuôi xe.

#### d. Trách nhiệm của Tài xế đội xe SmartLogi:

- Tiếp nhận hoặc (và) bàn giao hàng hóa trong thùng xe, tại vị trí đuôi xe.

- Sắp xếp hàng hóa trong thùng xe

### Mục 2 | Bốc xếp tại đuôi xe (1 chiều):

#### a. Điều kiện hàng hóa:

Khi hàng hóa thỏa mãn cả 2 điều kiện sau:

(1) Khối lượng mỗi kiện hàng hoá dưới 30 Kg

(2) Kích thước 3 chiều không có 1 chiều nào trên 120 cm.

LƯU Ý THÊM VỀ LOẠI HÌNH BỐC XẾP

- Trường hợp hàng hóa vượt quá bất kỳ điều kiện hàng hóa nào, khách hàng có trách nhiệm hỗ trợ cùng tài xế trong việc bốc xếp hàng hóa lên hoặc (và) xuống thùng xe cũng như sắp xếp hàng hóa trên thùng xe.

- Trường hợp hàng hóa vượt điều kiện và khách không có khả năng hỗ trợ cùng tài xế thì khách hàng vui lòng chọn dịch vụ Bốc xếp có thêm người hỗ trợ (mục 3)

#### b. Phạm vi hỗ trợ tính từ đuôi xe: 0.5m

Hàng hóa tiếp nhận và bàn giao tại đuôi xe hoặc (và) hông xe.

#### c. Trách nhiệm của khách hàng:

- Hướng dẫn vị trí dừng xe hoặc đậu xe.

- Khách tự di chuyển, bàn giao và nhận hàng hóa tại vị trí đất liền ngay đuôi xe hoặc hông xe

#### d. Trách nhiệm của Tài xế đội xe SmartLogi:

- Tài xế hoặc phụ xe của tài xế tiếp nhận hàng hóa từ dưới đất lên thùng xe hoặc (và) bàn giao hàng hóa từ thùng xe xuống đất

- Sắp xếp hàng hóa trong thùng xe

### Mục 3 | Bốc xếp đuôi xe có phụ xe (1 chiều)

#### a. Điều kiện hàng hóa:

Khi hàng hóa thỏa mãn cả 2 điều kiện sau:

(1) Khối lượng mỗi kiện hàng hoá dưới 60 Kg

(2) Tổng lượng hàng không vượt quá kích thước thùng xe

LƯU Ý THÊM VỀ LOẠI HÌNH BỐC XẾP

- Trường hợp hàng hóa vượt quá bất kỳ điều kiện hàng hóa nào, khách hàng có trách nhiệm hỗ trợ cùng tài xế và phụ xe trong việc bốc xếp hàng hóa lên hoặc (và) xuống thùng xe cũng như sắp xếp hàng hóa trên thùng xe.

- Trường hợp hàng hóa vượt điều kiện và khách không có khả năng hỗ trợ cùng tài xế và phụ xe, tài xế báo ngay cho Điều phối viên (DSP) để thống nhất phương án với Khách hàng và lập đề nghị phụ phí trình Quản lý (MGR) duyệt theo SAL-08.

#### b. Khoảng cách tối đa từ vị trí lấy hàng đến phương tiện: 0.5m

Hàng hóa tiếp nhận và bàn giao tại đuôi xe và (hoặc) hông xe.

#### c. Trách nhiệm của khách hàng:

- Hướng dẫn vị trí dừng xe hoặc đậu xe

- Khách tự di chuyển, bàn giao và nhận hàng hóa tại vị trí đất liền ngay đuôi xe hoặc hông xe.

#### d. Trách nhiệm của Tài xế đội xe SmartLogi:

- Tài xế và phụ xe của tài xế tiếp nhận hàng hóa từ dưới đất lên thùng xe hoặc (và) bàn giao hàng hóa từ thùng xe xuống đất

- Sắp xếp hàng hóa trong thùng xe

### Mục 4 | Bốc xếp cách đuôi xe 20m (1 chiều)

#### a. Điều kiện hàng hóa:

Khi hàng hóa thỏa mãn cả 2 điều kiện sau:

(1) Khối lượng mỗi kiện hàng hoá dưới 30 Kg

(2) Kích thước 3 chiều không có 1 chiều nào trên 120 cm.

LƯU Ý THÊM VỀ LOẠI HÌNH BỐC XẾP

- Trường hợp hàng hóa vượt quá bất kỳ điều kiện hàng hóa nào, khách hàng có trách nhiệm hỗ trợ cùng tài xế trong việc bốc xếp hàng hóa từ điểm chỉ định lên thùng xe hoặc (và) từ trong thùng xe đến điểm chỉ định cũng như sắp xếp hàng hóa trên thùng xe.

- Trường hợp hàng hóa vượt điều kiện và khách không có khả năng hỗ trợ cùng tài xế thì khách hàng vui lòng chọn dịch vụ Bốc xếp có thêm người hỗ trợ (mục 5)

#### b. Khoảng cách tối đa từ vị trí lấy hàng đến phương tiện: 20m

Tính từ đuôi xe đến vị trí tiếp nhận hoặc bàn giao theo chỉ định của khách hàng.

#### c. Trách nhiệm của khách hàng:

- Hướng dẫn vị trí dừng xe hoặc đậu xe.

- Khách tự di chuyển, bàn giao và nhận hàng hóa tại vị trí chỉ định cách đuôi xe hoặc hông xe trong khoảng quy định của dịch vụ

#### d. Trách nhiệm của Tài xế đội xe SmartLogi:

- Tài xế hoặc phụ xe của tài xế tiếp nhận hàng hóa từ vị trí chỉ định lên thùng xe hoặc (và) bàn giao hàng hóa từ thùng xe đến vị trí chỉ định.

- Sắp xếp hàng hóa trong thùng xe

### Mục 5 | Bốc xếp cách đuôi xe 20m có phụ xe (1 chiều)

#### a. Điều kiện hàng hóa:

Khi hàng hóa thỏa mãn cả 2 điều kiện sau:

(1) Khối lượng mỗi kiện hàng hoá dưới 60 Kg

(2) Tổng lượng hàng không vượt quá kích thước thùng xe

LƯU Ý THÊM VỀ LOẠI HÌNH BỐC XẾP

- Trường hợp hàng hóa vượt quá bất kỳ điều kiện hàng hóa nào, khách hàng có trách nhiệm hỗ trợ cùng tài xế và phụ xe trong việc bốc xếp hàng hóa từ điểm chỉ định lên thùng xe hoặc (và) từ trong thùng xe đến điểm chỉ định cũng như sắp xếp hàng hóa trên thùng xe

- Trường hợp hàng hóa vượt điều kiện và khách không có khả năng hỗ trợ cùng tài xế và phụ xe, tài xế báo ngay cho Điều phối viên (DSP) để thống nhất phương án với Khách hàng và lập đề nghị phụ phí trình Quản lý (MGR) duyệt theo SAL-08

#### b. Khoảng cách tối đa từ vị trí lấy hàng đến phương tiện: 20m

Tính từ đuôi xe đến vị trí tiếp nhận hoặc bàn giao theo chỉ định của khách hàng.

#### c. Trách nhiệm của khách hàng:

- Hướng dẫn vị trí dừng xe hoặc đậu xe

- Khách tự di chuyển, bàn giao và nhận hàng hóa tại vị trí chỉ định cách đuôi xe hoặc hông xe trong khoảng quy định của dịch vụ

#### d. Trách nhiệm của Tài xế đội xe SmartLogi:

- Tài xế và phụ xe của tài xế tiếp nhận hàng hóa từ vị trí chỉ định lên thùng xe hoặc (và) bàn giao hàng hóa từ thùng xe đến vị trí chỉ định

- Sắp xếp hàng hóa trong thùng xe

### Mục 6 | Bốc xếp cách đuôi xe 20m lên 1 lầu (1 chiều)

#### a. Điều kiện hàng hóa:

Khi hàng hóa thỏa mãn cả 2 điều kiện sau:

(1) Khối lượng mỗi kiện hàng hoá dưới 30 Kg

(2) Kích thước 3 chiều không có 1 chiều nào trên 120 cm.

LƯU Ý THÊM VỀ LOẠI HÌNH BỐC XẾP

- Trường hợp hàng hóa vượt quá bất kỳ điều kiện hàng hóa nào, khách hàng có trách nhiệm hỗ trợ cùng tài xế trong việc bốc xếp hàng hóa từ điểm chỉ định lên thùng xe hoặc (và) từ trong thùng xe đến điểm chỉ định cũng như sắp xếp hàng hóa trên thùng xe.

- Trường hợp hàng hóa vượt điều kiện và khách không có khả năng hỗ trợ cùng tài xế thì khách hàng vui lòng chọn dịch vụ Bốc xếp có thêm người hỗ trợ (mục 5)

#### b. Khoảng cách tối đa từ vị trí lấy hàng đến phương tiện: 20m

Tính từ đuôi xe đến vị trí chỉ định (tiếp nhận hoặc (và) bàn giao hàng) của khách hàng mà phải lên lầu hoặc xuống hầm (chỉ lên bằng thang máy hoặc 1 lầu thang bộ).

Tính từ đuôi xe đến vị trí tiếp nhận hoặc bàn giao theo chỉ định của khách hàng mà phải lên lầu hoặc xuống hầm (chỉ lên bằng thang máy hoặc tối đa 1 lầu thang bộ

#### c. Trách nhiệm của khách hàng:

- Hướng dẫn vị trí dừng xe hoặc đậu xe.

- Khách tự di chuyển, bàn giao và nhận hàng hóa tại vị trí chỉ định cách đuôi xe hoặc hông xe trong khoảng quy định của dịch vụ

#### d. Trách nhiệm của Tài xế đội xe SmartLogi:

- Tài xế hoặc phụ xe của tài xế tiếp nhận hàng hóa từ vị trí chỉ định lên thùng xe hoặc (và) bàn giao hàng hóa từ thùng xe đến vị trí chỉ định.

- Sắp xếp hàng hóa trong thùng xe

### Mục 7 | Bốc xếp 20m có phụ xe và lên 1 lầu (1 chiều):

#### a. Điều kiện hàng hóa:

Khi hàng hóa thỏa mãn cả 2 điều kiện sau:

(1) Khối lượng mỗi kiện hàng hoá dưới 60 Kg

(2) Tổng lượng hàng không vượt quá kích thước thùng xe

LƯU Ý THÊM VỀ LOẠI HÌNH BỐC XẾP

- Trường hợp hàng hóa vượt quá bất kỳ điều kiện hàng hóa nào, khách hàng có trách nhiệm hỗ trợ cùng tài xế và phụ xe trong việc bốc xếp hàng hóa từ điểm chỉ định lên thùng xe hoặc (và) từ trong thùng xe đến điểm chỉ định cũng như sắp xếp hàng hóa trên thùng xe

- Trường hợp hàng hóa vượt điều kiện và khách không có khả năng hỗ trợ cùng tài xế và phụ xe, tài xế báo ngay cho Điều phối viên (DSP) để thống nhất phương án với Khách hàng và lập đề nghị phụ phí trình Quản lý (MGR) duyệt theo SAL-08

#### b. Khoảng cách tối đa từ vị trí lấy hàng đến phương tiện: 20m

Tính từ đuôi xe đến vị trí chỉ định (tiếp nhận hoặc (và) bàn giao hàng) của khách hàng mà phải lên lầu hoặc xuống hầm (chỉ lên bằng thang máy hoặc 1 lầu thang bộ).

Tính từ đuôi xe đến vị trí tiếp nhận hoặc bàn giao theo chỉ định của khách hàng mà phải lên lầu hoặc xuống hầm (chỉ lên bằng thang máy hoặc tối đa 1 lầu thang bộ.

#### c. Trách nhiệm của khách hàng:

- Hướng dẫn vị trí dừng xe hoặc đậu xe

- Khách tự di chuyển, bàn giao và nhận hàng hóa tại vị trí chỉ định cách đuôi xe hoặc hông xe trong khoảng quy định của dịch vụ

#### d. Trách nhiệm của Tài xế đội xe SmartLogi:

- Tài xế và phụ xe của tài xế tiếp nhận hàng hóa từ vị trí chỉ định lên thùng xe hoặc (và) bàn giao hàng hóa từ thùng xe đến vị trí chỉ định

- Sắp xếp hàng hóa trong thùng xe

### Mục 8 | Bốc xếp cách đuôi xe 50m (1 chiều)

#### a. Điều kiện hàng hóa:

Khi hàng hóa thỏa mãn cả 2 điều kiện sau:

(1) Khối lượng mỗi kiện hàng hoá dưới 30 Kg

(2) Kích thước 3 chiều không có 1 chiều nào trên 120 cm

LƯU Ý THÊM VỀ LOẠI HÌNH BỐC XẾP

- Trường hợp hàng hóa vượt quá bất kỳ điều kiện hàng hóa nào, khách hàng có trách nhiệm hỗ trợ cùng tài xế trong việc bốc xếp hàng hóa từ điểm chỉ định lên thùng xe hoặc (và) từ trong thùng xe đến điểm chỉ định cũng như sắp xếp hàng hóa trên thùng xe

- Trường hợp hàng hóa vượt điều kiện và khách không có khả năng hỗ trợ cùng tài xế thì khách hàng vui lòng chọn dịch vụ Bốc xếp có thêm người hỗ trợ (mục 7)

#### b. Khoảng cách tối đa từ vị trí lấy hàng đến phương tiện: 50m

Tính từ đuôi xe đến vị trí chỉ định (tiếp nhận hoặc (và) bàn giao hàng) của khách hàng.

Tính từ đuôi xe đến vị trí tiếp nhận hoặc bàn giao theo chỉ định của khách hàng.

#### c. Trách nhiệm của khách hàng:

- Hướng dẫn vị trí dừng xe hoặc đậu xe

- Khách tự di chuyển, bàn giao và nhận hàng hóa tại vị trí chỉ định cách đuôi xe hoặc hông xe trong khoảng quy định của dịch vụ

#### d. Trách nhiệm của Tài xế đội xe SmartLogi:

- Tài xế hoặc phụ xe của tài xế tiếp nhận hàng hóa từ vị trí chỉ định lên thùng xe hoặc (và) bàn giao hàng hóa từ thùng xe đến vị trí chỉ định.

- Sắp xếp hàng hóa trong thùng xe

### Mục 9 | Bốc xếp cách đuôi xe 50m có phụ xe (1 chiều)

#### a. Điều kiện hàng hóa:

Khi hàng hóa thỏa mãn cả 2 điều kiện sau:

(1) Khối lượng mỗi kiện hàng hoá dưới 60 Kg

(2) Tổng lượng hàng không vượt quá kích thước thùng xe

LƯU Ý THÊM VỀ LOẠI HÌNH BỐC XẾP

- Trường hợp hàng hóa vượt quá bất kỳ điều kiện hàng hóa nào, khách hàng có trách nhiệm hỗ trợ cùng tài xế và phụ xe trong việc bốc xếp hàng hóa từ điểm chỉ định lên thùng xe hoặc (và) từ trong thùng xe đến điểm chỉ định cũng như sắp xếp hàng hóa trên thùng xe

- Trường hợp hàng hóa vượt điều kiện và khách không có khả năng hỗ trợ cùng tài xế và phụ xe, tài xế báo ngay cho Điều phối viên (DSP) để thống nhất phương án với Khách hàng và lập đề nghị phụ phí trình Quản lý (MGR) duyệt theo SAL-08

#### b. Khoảng cách tối đa từ vị trí lấy hàng đến phương tiện: 50m

Tính từ đuôi xe đến vị trí chỉ định (tiếp nhận hoặc (và) bàn giao hàng) của khách hàng

#### c. Trách nhiệm của khách hàng:

- Hướng dẫn vị trí dừng xe hoặc đậu xe

- Khách tự di chuyển, bàn giao và nhận hàng hóa tại vị trí chỉ định cách đuôi xe hoặc hông xe trong khoảng quy định của dịch vụ

#### d. Trách nhiệm của Tài xế đội xe SmartLogi:

- Tài xế và phụ xe của tài xế tiếp nhận hàng hóa từ vị trí chỉ định lên thùng xe hoặc (và) bàn giao hàng hóa từ thùng xe đến vị trí chỉ định.

- Sắp xếp hàng hóa trong thùng xe

Các lưu ý liên quan đến dịch vụ Bốc xếp của dịch vụ 4 bánh:

QUY ĐỊNH CHUNG VỀ HÀNG HOÁ

- Tổng kích thước tất cả hàng hóa không vượt kích thước lòng thùng tối đa của dịch vụ

- Tổng khối lượng tất cả hàng hóa không vượt khối lượng chuyên chở tối đa của dịch vụ

- Trường hợp tổng hàng hóa có khối lượng hoặc kích thước vượt kích thước tối đa của loại dịch vụ, khách hàng cần đặt lại dịch vụ phù hợp

NGHĨA VỤ CỦA TÀI XẾ KHI THỰC HIỆN BỐC XẾP

- Đối với những đơn hàng không vi phạm Điều kiện hàng hóa tại mục 1. Không bao gồm bốc xếp của dịch vụ Van 500kg, Tải 500kg, Bán Tải, Ba gác, tài xế đội xe SmartLogi có nghĩa vụ bốc xếp hàng hóa tại vị trí đuôi xe lên thùng xe và từ thùng xe xuống đuôi xe cũng như sắp xếp hàng hóa trong thùng xe cho khách dù phía Khách hàng không đặt bốc xếp.

- Tài xế đội xe SmartLogi có quyền cho phụ xe làm thay thế công việc bốc xếp, miễn là đảm bảo chất lượng công việc.

- Việc sắp xếp hàng hóa trong thùng xe cần đảm bảo không gây hư hỏng hàng hóa cho khách hàng và không gây ảnh hưởng về mặt tài sản xe của tài xế đội xe SmartLogi. Phương thức sắp xếp hàng hóa đến từ sự đồng thuận của cả tài xế và khách hàng. Trường hợp không có sự đồng nhất trong phương thức sắp xếp hàng hóa, tài xế có quyền từ chối đơn hàng để tránh thiệt hại không đáng có.

- Việc sắp xếp hàng hóa cần có cam kết giữa 2 phía tài xế và khách hàng (giấy tờ, ghi âm, quay, chụp,...) để đảm bảo bằng chứng khi có khiếu nại từ bất kỳ phía nào.

- Phạm vi các dịch vụ bốc xếp đoạn ngắn là dưới 20m tính từ đuôi xe hoặc hông xe, không bao gồm lên tầng lầu hoặc tầng lầu có hỗ trợ thang máy, hoặc tầng hầm.

- Phạm vi dịch vụ bốc xếp đoạn dài là dưới 50m tính từ đuôi xe hoặc hông xe nếu không bao gồm lên tầng lầu hoặc tầng lầu có hỗ trợ thang máy, hoặc tầng hầm; trường hợp có phát sinh lên 1 tầng lầu hoặc tầng lầu có hỗ trợ thang máy, hoặc tầng hầm thì phạm vi là dưới 20m tính từ đuôi xe hoặc hông xe.

- Phụ xe là người theo xe, lơ xe của tài xế hoặc người tài xế thuê cho bất kỳ công việc phát sinh nào của tài xế.

- Tài xế đội xe SmartLogi có nghĩa vụ xem xét hàng hóa sau khi tiếp nhận hàng hóa trên xe. Nếu hàng hóa hư hỏng, tài xế cần thông tin cho khách hàng đồng thời có bằng chứng tình trạng hàng hóa tiếp nhận (hình ảnh, video, xác nhận từ phía khách,...) và tài xế có quyền từ chối nếu không có cam kết và cảm thấy rủi ro khi vận chuyến. Đối tác sẽ chịu mọi trách nhiệm nếu bị khiếu nại lúc bàn giao hàng hóa hư hỏng cho khách trong trường hợp không có bằng chứng hư hàng từ đầu hoặc xác nhận từ khách tại điểm tiếp nhận hàng hóa.

- Phí bốc xếp được tính đúng trên khối lượng hàng và phạm vi chiều bốc xếp (chiều lấy hàng / chiều giao hàng) đã chốt trên Báo giá của chuyến vận tải 01 điểm lấy — 01 điểm giao. Tài xế và phụ xe (nếu có) có trách nhiệm bốc xếp trọn vẹn lượng hàng đúng phạm vi đơn đã xác nhận.

- Với các mặt hàng yêu cầu kỹ thuật cao hoặc cần công cụ dụng cụ đặc thù trong sắp xếp hàng hóa. Đối tác thương lượng cùng khách để tránh thiệt hại lớn về mặt tài sản.

- Khi phát sinh yêu cầu bốc xếp vượt ngoài phạm vi Báo giá đã chốt, tài xế báo về Điều phối viên (DSP) để thông báo cho Khách hàng và lập Đề nghị phụ phí trình Quản lý (MGR) phê duyệt theo quy trình SAL-08 (tài xế không tự ý thỏa thuận thu tiền ngoài hệ thống).

NGHĨA VỤ CỦA KHÁCH HÀNG

- Hướng dẫn vị trí dừng xe hoặc đậu xe phù hợp, không gây ảnh hưởng cho phương tiện và không vi phạm luật giao thông đường bộ.

- Khách hàng hướng dẫn tài xế phương thức sắp xếp hàng hóa phù hợp đối với các mặt hàng giá trị cao, các mặt hàng cần kỹ thuật sắp xếp đặc thù để đảm bảo hàng hóa không hư hỏng, thiệt hại và không gây ảnh hưởng phương tiện vận chuyển trong quá trình giao nhận.

- Đối với các mặt hàng cần công cụ, dụng cụ phù hợp để sắp xếp hàng hóa, khách hàng cần tự chuẩn bị và hướng dẫn tài xế làm đúng kỹ thuật. SmartLogi khuyến khích đối tác cùng hỗ trợ tài xế cho các mặt hàng cần kỹ thuật đặc thù để giảm thiểu tối đa việc hư hỏng hàng hóa trước, trong và sau khi vận chuyển.

- SmartLogi không quy định bắt buộc tài xế phải có các trang thiết bị chuyên dụng (áo phản quang, giày bảo hộ, chêm bánh xe,...), khách hàng vui lòng tự chuẩn bị hoặc thông báo trước cho Kinh doanh (SAL) khi lập báo giá.

- Bảng giá vận chuyển và bốc xếp của SmartLogi không bao gồm các chi phí kỹ thuật ( đóng gói, tháo lắp tủ, máy lạnh, thiết bị điện, máy móc,...) và không bắt buộc tài xế có các công cụ dụng cụ kỹ thuật (tua vít, khoan, cưa,...), quý khách vui lòng tự tháo lắp các trang thiết bị hoặc tự bố trí nhân sự kỹ thuật hoặc thông báo trước cho Kinh doanh (SAL).

- SmartLogi không đảm bảo 100% đều có các công cụ hỗ trợ như xe đẩy, xe nâng,... Khách hàng cần lưu ý xác nhận trước với Kinh doanh (SAL) và Điều phối (DSP) trước giờ xe xuất phát.

- Với bất kỳ yêu cầu phát sinh nào không thuộc bảng giá dịch vụ đi kèm, Khách hàng vui lòng liên hệ trực tiếp Kinh doanh (SAL) hoặc Hotline 1900-6868 để thống nhất phương án và xác nhận phụ phí chính thức.

---

## PHẦN IV. QUY ĐỊNH LIÊN LẠC GIAO NHẬN, NIÊM PHONG THÙNG XE & PHÁP LÝ LƯU THÔNG

### 1. Quy định liên lạc bắt buộc khi giao nhận hàng
Nhằm bảo đảm chất lượng dịch vụ, giảm thiểu khiếu nại và bảo đảm minh bạch khi xử lý sự cố giao thất bại (`TRN-05`), tài xế và Điều phối viên bắt buộc tuân thủ:
- **Trường hợp không liên lạc được người nhận:** Thực hiện tối thiểu **03 cuộc gọi trong vòng 15 phút** (cuộc gọi đầu tiên cách cuộc gọi cuối cùng ít nhất 15 phút) trước khi báo cáo giao hàng không thành công.
- **Trường hợp người nhận từ chối nhận hàng:** Lập tức báo cáo Điều phối viên (`DSP`) và liên hệ Người gửi/Khách hàng để thống nhất hướng xử lý trước khi di chuyển xe khỏi điểm giao; để lại tin nhắn/email xác nhận nếu không gọi được.
- **Mục đích liên lạc & Lưu vết:** Chỉ sử dụng số điện thoại của Người gửi/Người nhận cho đúng mục đích giao nhận và xử lý sự cố của chuyến hàng; lưu giữ lịch sử liên lạc tối thiểu **07 ngày** để đối chiếu khi có khiếu nại.

### 2. Quy định niêm phong thùng xe và giấy tờ lưu thông
- **Niêm phong thùng xe:** Đối với các chuyến nguyên xe có yêu cầu kẹp chì/niêm phong thùng tải, hai bên thực hiện niêm phong có chứng kiến và ghi rõ mã niêm phong lên Biên bản nhận hàng (`TRN-03`). Trường hợp Khách hàng không yêu cầu niêm phong và tự đóng gói kín kiện hàng, đội xe chịu trách nhiệm giao nguyên vẹn đúng số kiện và tình trạng bao bì bên ngoài.
- **Giấy tờ lưu thông & Quản lý Thị trường:** SmartLogi bảo đảm đầy đủ giấy tờ pháp lý hợp lệ của phương tiện (đăng ký xe, đăng kiểm còn hạn, bảo hiểm TNDS bắt buộc) và bằng lái hợp lệ của tài xế; công ty hoàn toàn chịu trách nhiệm nếu xe bị giữ do thiếu giấy tờ phương tiện. Ngược lại, Khách hàng chịu trách nhiệm hoàn toàn về hóa đơn, chứng từ nguồn gốc hợp pháp của hàng hóa nếu cơ quan Quản lý Thị trường kiểm tra hoặc tạm giữ hàng.

---

## PHẦN V. QUY TẮC AN TOÀN VẬN HÀNH & CHUẨN MỰC ỨNG XỬ ĐỘI XE

### Nguyên tắc chung

Tất cả những người sử dụng Hệ thống SmartLogi phải tuân thủ Quy Tắc An Toàn & Ứng Xử Vận Hành của SmartLogi.

#### 1. Tôn trọng

Tăng cường giao tiếp và dịch vụ có tính tích cực trong mọi trải nghiệm là mục tiêu chính trong các nguyên tắc và chính sách của chúng tôi.

#### 2. An toàn

Chúng tôi cam kết làm việc không ngừng để làm cho trải nghiệm của bạn khi sử dụng Hệ thống SmartLogi trở nên an toàn hơn. Sự an toàn của người dùng, tài xế là điều quan trọng hàng đầu đối với chúng tôi.

#### 3. Tuân thủ pháp luật

Chúng tôi mong muốn tất cả những người sử dụng Hệ thống SmartLogi sẽ thực hiện bổn phận của mình cho việc tuân thủ nghiêm ngặt pháp luật và các quy định có liên quan được áp dụng.

#### 4. Phản hồi

Chúng tôi đánh giá cao phản hồi của bạn, những suy nghĩ, và những mối quan tâm và hoan nghênh các nhận xét của bạn, miễn là chúng được thể hiện theo cách tôn trọng chúng tôi và cộng đồng của chúng tôi. Đội ngũ nhân sự của chúng tôi đang liên tục cải thiện các nguyên tắc, chính sách của mình và phản hồi của bạn rất quan trọng để giúp chúng tôi thực hiện hành động thích hợp để giữ cho các nguyên tắc của chúng tôi phù hợp với trải nghiệm của bạn trên Hệ thống SmartLogi.

Tôn trọng

Mọi người trong môi trường làm việc và giao nhận của SmartLogi cần cư xử theo cách mà mỗi người mong muốn được đối xử - với sự tôn trọng, lịch sự và lòng trắc ẩn. Cách bạn thực hiện khi sử dụng Hệ thống SmartLogi có thể sẽ để lại những ảnh hưởng nhất định. Đó là lý do tại sao phép lịch sự lại quan trọng và tại sao bạn được kỳ vọng sẽ thực hiện những cư xử tử tế với người khác khi sử dụng Hệ thống SmartLogi và khi tương tác với những người khác trong môi trường làm việc và giao nhận của SmartLogi - giống như cách bạn thực hiện ở bất kỳ nơi công cộng nào.

Giao hàng trễ là một vấn đề đối với cả người nhận và người gửi, do đó, hãy luôn cố gắng đến đúng giờ để nhận hoặc trả hàng. Vì an toàn là ưu tiên hàng đầu của chúng tôi, bạn phải luôn lái xe một cách cẩn thận trong giới hạn tốc độ cho phép và tuân thủ các quy tắc giao thông địa phương. Bạn bị nghiêm cấm liên hệ với người nhận hoặc người gửi sau chuyến đi vì bất kỳ lý do cá nhân nào. Ngay cả khi đang diễn ra tranh chấp, không giải quyết vấn đề theo cách của riêng bạn bằng việc la hét, sử dụng ngôn từ có tính chất lăng mạ hoặc bất hợp tác.

#### Tôn trọng 1.1 Áp bức thể chất hoặc gây Thương tích, Cưỡng bức, Đe dọa và Hành vi sai trái

1.1. Bạn bị nghiêm cấm thực hiện bất kỳ hình thức phạm tội tình dục nào. Bạn không bao giờ được tham gia vào bất kỳ cuộc tấn công tình dục và hành vi sai trái nào liên quan đến thái độ hoặc hành vi tình dục vào bất kỳ lúc nào.

1.1.4.1. Không đặt những câu hỏi mang tính cá nhân vì các câu hỏi cá nhân và việc xâm phạm không gian cá nhân thường được coi là không phù hợp (ví dụ: về tình trạng quan hệ, vấn đề tiền bạc hoặc xu hướng tình dục) 1.1.4.2. Lưu ý rằng hành vi quấy rối là khác nhau tùy theo chuẩn mực xã hội và của mỗi cá nhân - ví dụ: nhận xét về ngoại hình có thể gây khó chịu cho người khác. Điều này bao gồm cả nhận xét xúc phạm hoặc "khen ngợi" 1.1.4.3. Không đưa ra những nhận xét hoặc cử chỉ tục tĩu vì những cử chỉ không lời có thể cấu thành hành vi quấy rối tình dục nếu hành vi đó mang tính chất tình dục và khiến người khác khó chịu (ví dụ: lời nói không rõ ràng, thông điệp hoặc hình ảnh hàm ý khiêu gợi) 1.1.4.4. Không tán tỉnh bất kỳ ai (ví dụ: dù không bằng lời nói, vui đùa hoặc ở quá gần) 1.1.4.5. Không cho phép hiển thị, đưa ra bất kỳ tài liệu có tính chất khiếm nhã (ví dụ: đồ vật hoặc hình ảnh khiêu dâm) 1.1.4.6. Chúng tôi đặc biệt khuyên bạn nên tôn trọng quyền riêng tư và không gian cá nhân của những người dùng khác. Nhắn tin hoặc gọi điện cho người nhận hoặc người gửi ngoài lý do công việc vừa là một hình thức quấy rối vừa vi phạm quyền của họ đối với an ninh cá nhân và bảo vệ dữ liệu cá nhân 1.1.4.7. Không hiển thị hoặc đưa ra những nội dung có tính chất khiêu dâm, liên quan đến bạo lực hoặc tấn công tình dục 1.1.4.8. Luôn tránh các hành vi bạo lực và gây rối vì SmartLogi không bỏ qua cho bất kỳ hình thức bạo lực hoặc gây rối nào. Mọi người không được tham gia vào các hành vi công kích, chẳng hạn như tranh cãi bằng lời nói, sử dụng ngôn từ tục tĩu hoặc ám chỉ, đe dọa hoặc bạo lực thể chất.

#### Tôn trọng 1.2 Đe dọa và hành vi thô lỗ

Nghiêm cấm những hành vi tức giận bộc phát hoặc thô lỗ, gây rối hoặc quấy rối. Tránh sử dụng ngôn từ lăng mạ hoặc cử chỉ dung túng cho mọi hình thức bạo lực, gây hấn, thiếu tôn trọng và không phù hợp. Không chia sẻ hình ảnh phản cảm (khiêu dâm hoặc mô tả bạo lực thể chất) với những người khác trong môi trường làm việc và giao nhận của SmartLogi; điều này bao gồm cả việc chia sẻ hoặc phát tán những hình ảnh đó qua kênh liên hệ chính thức của SmartLogi hoặc liên quan đến trải nghiệm Hệ thống SmartLogi. Mặc dù bạn có thể có những quan niệm hoặc nhận thức khác nhau về các chủ đề như niềm tin tôn giáo và chính trị, nhưng tốt hơn là bạn nên tránh tham gia vào những chủ đề có khả năng gây chia rẽ như vậy. Mọi người không được thể hiện bất kỳ hành vi hung hăng hoặc thô lỗ nào, bao gồm tranh chấp bằng lời nói, thô tục, đe dọa hoặc hành hung thân thể. Trong trường hợp xảy ra tình huống không như ý muốn, đừng bao giờ tự mình giải quyết vấn đề hoặc làm leo thang căng thẳng (tức là quấy rối hoặc đe dọa cho dù chuyến đi đang diễn ra hay đã kết thúc). Luôn chọn thông báo cho Hệ thống SmartLogi càng sớm càng tốt nếu có vấn đề phát sinh. Chúng tôi sẽ phục vụ tất cả các bên một cách công bằng và thực hiện các biện pháp thích hợp.

#### Tôn trọng 1.3 Liên hệ sau chuyến đi

Người dùng, tài xế nên duy trì các phương thức giao tiếp phù hợp và có hiệu quả để tạo điều kiện giao hàng suôn sẻ. Mọi liên lạc và giao tiếp sẽ kết thúc sau khi chuyến đi hoặc việc giao hàng hoàn tất. Liên hệ hoặc theo dõi người dùng sau khi giao hàng thành công vì bất kỳ lý do nào, trực tuyến hoặc trực tiếp đều là một hình thức xâm phạm không gian cá nhân và quyền riêng tư và bạn có thể phải chịu các hậu quả pháp lý bao gồm nhưng không giới hạn trách nhiệm hình sự. SmartLogi sẽ không chịu trách nhiệm hoặc chia sẻ bất kỳ trách nhiệm nào về hành động này của bạn. Đối với bất kỳ trường hợp hoàn trả hoặc thất lạc hàng hóa nào, người dùng có thể liên hệ với SmartLogi qua hệ thống website. Liên lạc không mong muốn, chẳng hạn như nhắn tin, gọi điện, giao tiếp trên mạng xã hội, đến thăm hoặc cố gắng đến gặp trực tiếp ai đó sau khi chuyến đi hoặc việc giao hàng đã hoàn thành, có thể bị coi là hành vi quấy rối. Sự an toàn và bảo mật của mọi người là điều quan trọng đối với chúng tôi, do đó, không chia sẻ bất kỳ thông tin liên hệ không cần thiết nào. Nghiêm cấm tiết lộ trái phép thông tin liên hệ hoặc thông tin cá nhân hoặc chi tiết giao hàng.

#### Tôn trọng 1.4 Phân biệt đối xử

1.4.1. Chúng tôi làm việc để đảm bảo bạn luôn cảm thấy an toàn và được chào đón. Chúng tôi sẽ không chấp nhận cho các hành vi phân biệt đối xử bất hợp pháp hoặc hành vi quấy rối dưới bất kỳ hình thức nào, bao gồm cả đối với bộ phận Dịch vụ Khách hàng và bộ phận Điều phối (`DSP`) của SmartLogi. Ở một số khu vực pháp lý, việc phân biệt đối xử chống lại một người nào đó vì các yếu tố sau là vi phạm pháp luật:

độ tuổi

màu da

khuyết tật

giới tính

tình trạng hôn nhân

nguồn gốc quốc gia

tình trạng thai sản

chủng tộc

tôn giáo hoặc tín ngưỡng

xu hướng tình dục

1.4.2. Sự phân biệt đối xử có thể được nhìn nhận theo những cách sau:

#### Tôn trọng 1.5 Giao hàng an toàn

1.5.1. Người dùng phải hết sức cẩn thận để đảm bảo tài liệu / bưu kiện được đóng gói và bảo vệ trước khi bàn giao cho tài xế đối với dịch vụ chuyển phát. Điều này có thể bao gồm việc bảo vệ gói hàng của bạn khỏi bị hư hại do va đập trong quá trình giao hàng bằng bọc bong bóng hoặc xốp chống di chuyển. Người dùng nên tránh yêu cầu giao hàng bằng cách sử dụng loại dịch vụ không phù hợp với kích thước hàng hóa hoặc giới hạn khả năng vận chuyển. Tài xế có trách nhiệm đảm bảo việc thực hiện yêu cầu không vượt quá trọng lượng hoặc sức chứa của xe và / hoặc gây rủi ro về an toàn. 1.5.2. Trong quá trình giao hàng, tài xế không được phép gây hư hại, mở hoặc tháo bất kỳ bưu kiện hoặc tài liệu nào. Mọi mất mát, hư hỏng sản phẩm (bưu kiện / tài liệu) trong quá trình giao hàng là trách nhiệm của tài xế. Tài xế phải cung cấp hình ảnh xác nhận việc giao hàng bất cứ khi nào được yêu cầu để những người có liên quan trên Hệ thống SmartLogi có thể nhìn thấy. Nếu một cá nhân được chụp trong ảnh, cá nhân đó phải được thông báo và cần sự cho phép của họ.

#### Tôn trọng 1.7 Tạo trải nghiệm tích cực

1.7.1. Khi người dùng không nhận được vật phẩm hoặc nhận sai vật phẩm có thể dẫn đến những trải nghiệm xấu và kém chất lượng. Nhà kinh doanh nên cẩn thận bỏ các mặt hàng chính xác trong đơn đặt hàng của SmartLogi. 1.7.2. Tỷ lệ hủy đặt hàng cao để lại trải nghiệm tiêu cực cho người dùng Hệ thống SmartLogi. 1.7.3. Thực hiện theo các yêu cầu của đơn đặt hàng được đặt thông qua Hệ thống SmartLogi bất cứ khi nào có thể. Nếu có bất kỳ sai lệch nào là cần thiết, hãy đảm bảo việc liên lạc với người dùng được thực hiện.

Sự an toàn

#### Sự an toàn 2.1 Chia sẻ tài khoản

#### Sự an toàn 2.2 Những người dưới độ tuổi hợp pháp

2.2.1. Nếu bạn là cá nhân, bạn phải đủ tuổi hợp pháp trở lên để mở tài khoản SmartLogi. Chủ tài khoản không được phép yêu cầu dịch vụ cho bất kỳ ai dưới độ tuổi hợp pháp, những người sẽ không đi cùng với chủ tài khoản hoặc một người lớn khác trong quá trình đi xe hoặc khi gửi hoặc nhận hàng. Các giới hạn về độ tuổi này được áp dụng trừ khi các nguyên tắc, điều khoản hoặc chính sách khác của chúng tôi thay đổi. 2.2.2. Trong trường hợp bạn chưa đủ tuổi thành niên, theo đây bạn đồng ý rằng bạn sẽ tự chịu rủi ro và trách nhiệm về hậu quả, đồng thời đồng ý bảo vệ, bồi thường và giữ SmartLogi, các bên liên kết, bên chuyển quyền sử dụng (licensor) của SmartLogi và từng cán bộ, giám đốc, người dùng khác, nhân viên, luật sư và đại diện của SmartLogi không bị tổn hại trước bất kỳ và tất cả các khiếu nại, chi phí, thiệt hại, tổn thất, trách nhiệm pháp lý và phí tổn (bao gồm cả phí dịch vụ và chi phí của luật sư) phát sinh từ hoặc liên quan đến bất kỳ hành động nào nhằm mục đích lừa đối, thao túng, che giấu SmartLogi liên quan đến sự thiếu chính xác hoặc vi phạm các tuyên bố của SmartLogi, và/hoặc vi phạm bất kỳ luật nào hoặc bất kỳ quyền nào của bên thứ ba, bao gồm nhưng không giới hạn ở độ tuổi tối thiểu nói trên.

#### Sự an toàn 2.3 Thông tin xe

#### Sự an toàn 2.4 Bảo trì và bảo dưỡng thích hợp

2.4.1. Tài xế phải giữ cho xe của họ hoạt động tốt và an toàn để sử dụng Hệ thống SmartLogi. Bạn không thể an toàn cho dù bạn có lái xe tốt đến đâu trừ khi phương tiện của bạn đang hoạt động tốt. Bạn nên giữ gìn tình trạng của xe bằng cách bảo dưỡng đúng cách. Nếu không, xe của bạn có thể hỏng vào một thời điểm quan trọng. 2.4.2. Đọc kỹ hướng dẫn sử dụng của nhà sản xuất để tìm hiểu về kế hoạch bảo dưỡng và các yêu cầu đối với xe của bạn. Lịch trình bảo dưỡng rất khác nhau giữa các loại xe. 2.4.3. Tiến hành Kiểm tra Xe Toàn diện thường xuyên, bao gồm kiểm tra áp suất chính xác cho lốp xe, làm sạch cửa sổ, đèn pha và gương, rò rỉ chất lỏng và độ mòn của lưỡi gạt nước kính chắn gió khi bạn đi xung quanh xe. Việc đơn giản này sẽ đảm bảo lái xe an toàn và chỉ mất vài phút của bạn.

#### Sự an toàn 2.5 Dây an toàn

Khi dây an toàn được cung cấp, chúng tôi khuyên bạn nên luôn đeo dây an toàn, cho dù bạn ngồi ở ghế trước hay sau, vì đó có thể là cách hiệu quả nhất để cứu người và giảm chấn thương khi va chạm.

#### Sự an toàn 2.7 Sử dụng camera hành trình để ghi lại video và / hoặc âm thanh

Khuyến khích bạn lắp đặt và sử dụng camera hành trình, mà có thể được sử dụng để ghi lại các chuyến đi và cung cấp bằng chứng cho SmartLogi, cơ quan thực thi pháp luật hoặc các công ty bảo hiểm trong trường hợp có sự cố xảy ra trên chuyến đi để giúp xác định nguyên nhân hoặc lỗi. Vui lòng lưu ý những điều sau:

#### Sự an toàn 2.8 Luôn tỉnh táo, nhận thức khi lái xe

Điều khiển phương tiện cơ giới trong lúc buồn ngủ sẽ khiến bạn và những tài xế khác trên đường gặp nguy hiểm. Bạn phải thực hiện các công việc, để giữ an toàn cho bản thân và những người khác, bao gồm quan sát đường đi, nghỉ ngơi đầy đủ, tránh hoạt động trong nhiều giờ, tránh dùng thuốc gây buồn ngủ hoặc uống đồ uống có cồn, để bạn có thể phản ứng nhanh với mọi tình huống.

#### Sự an toàn 2.9 Chia sẻ đường đi

2.9.1. Bạn phải nhận thức được tầm quan trọng của sự an toàn với tư cách là một tài xế an toàn. Tai nạn có thể được giảm đáng kể hoặc thậm chí tránh được nếu bạn hiểu rõ về cách lái xe an toàn. Lái xe an toàn là cách lái xe sử dụng nhiều cách tiếp cận và biện pháp khác nhau để giữ cho bạn an toàn và tránh những khó khăn do những người tham gia giao thông khác gây ra. 2.9.2. Lái xe an toàn đòi hỏi: Kiểm soát tốc độ của bạn Luôn nhìn phía trước và chuẩn bị cho những tình huống bất ngờ Tỉnh táo và không bị phân tâm Sẵn sàng cho mọi hành động và phản ứng của tài xế khác Dự đoán khi những tài xế khác có cách hành động khác với bạn lúc bình thường. Quan sát và tôn trọng những người lái xe khác Giữ khoảng cách an toàn giữa bạn và xe phía trước Lái xe an toàn trong khi cân nhắc (và / hoặc điều chỉnh) điều kiện thời tiết và / hoặc đường xá Để tránh phanh gấp ở giữa khúc cua, hãy điều chỉnh tốc độ trước khi đến gần khúc cua

#### Sự an toàn 2.10 Trường hợp khẩn cấp công cộng

2.10.1. Việc chuẩn bị cho tình huống khẩn cấp cộng đồng chủ yếu dựa vào việc lập kế hoạch. SmartLogi có thể thực hiện các biện pháp bổ sung để cố gắng giảm bớt và duy trì sự an toàn cho hệ thống vận hành của chúng tôi trong các trường hợp khẩn cấp công cộng, bao gồm nhưng không giới hạn đối với các thảm họa thiên nhiên, các trường hợp khẩn cấp về sức khỏe cộng đồng, các tình huống đình công và khủng hoảng công cộng.

Ví dụ: nếu SmartLogi nhận được thông báo từ cơ quan chính phủ rằng bất kỳ ai sử dụng Hệ thống SmartLogi có thể gây nguy hại cho cộng đồng nói chung, chúng tôi có thể tạm thời đình chỉ quyền truy cập của cá nhân đó cho đến khi và trừ khi thấy an toàn hợp lý để cho phép cá nhân đó tiếp tục bằng cách sử dụng Hệ thống SmartLogi. Tương tự, chúng tôi có thể ngăn các cá nhân trong toàn bộ thành phố hoặc khu vực sử dụng một phần hoặc toàn bộ Hệ thống SmartLogi hoặc áp đặt các yêu cầu khác để tuân thủ hướng dẫn của cơ quan chức năng trong thời gian khẩn cấp vì sức khỏe cộng đồng, thiên tai, đình công hoặc tình huống khủng hoảng công cộng khác, hoặc khi Hệ thống SmartLogi liên tục có sẵn có thể gây ra mối đe dọa nghiêm trọng và nguy hiểm cho cộng đồng.

#### Sự an toàn 2.11 Cung cấp không gian an toàn để nhận hàng

Người dùng SmartLogi nên thực hiện việc nhận định và cư xử tốt với tài xế và khiến họ cảm thấy được chào đón. Họ cũng nên cung cấp một vị trí an toàn để nhận đơn đặt hàng; đơn cử với mục đích là để tránh việc xảy ra bạo lực trong phạm vi gây nguy hiểm cho sự an toàn của tài xế.

#### Sự an toàn 2.12 Rượu, ma túy, vũ khí và tất cả các mặt hàng bất hợp pháp đều không được chấp nhận

Chỉ những người dùng SmartLogi đủ tuổi uống rượu hợp pháp trở lên mới có thể đặt và nhận giao đồ uống có cồn. Cấm sử dụng trái phép chất ma tuý, mang theo bình chứa rượu ở trạng thái mở và vũ khí. Vui lòng thông báo cho SmartLogi và các cơ quan chức năng nếu bạn có lý do để nghi ngờ bản chất của nội dung trong bưu kiện của bạn là hàng hóa và / hoặc dịch vụ không phải là sản phẩm được SmartLogi chấp thuận hoặc bị nghi ngờ là hàng hóa bất hợp pháp và / hoặc nguy hiểm.

Tuân thủ pháp luật

Mọi người phải tuân thủ luật và quy định hiện hành cũng như các điều khoản và điều kiện và chính sách của SmartLogi. Đặc biệt nghiêm cấm sử dụng Hệ thống SmartLogi để thực hiện bất kỳ hành vi phạm tội nào, bao gồm buôn bán ma túy, rửa tiền, quấy rối tình dục hoặc vi phạm bất kỳ luật nào khác.

#### Tuân thủ pháp luật 3.1 Ma túy và rượu

Nếu bạn là tài xế, không được uống rượu hoặc sử dụng ma túy khi đang làm việc; bạn không thể lái xe hoặc đi xe khi say rượu. Lái xe hoặc đi xe khi đã sử dụng rượu, ma túy hoặc bất kỳ chất kích thích nào khác gây ảnh hưởng đến khả năng điều khiển phương tiện một cách an toàn của bạn có thể vi phạm pháp luật. Bạn không được phép mang các chất bất hợp pháp, đồ chứa cồn và vũ khí vào xe của bạn. Nếu người dùng hoặc thành viên của cộng đồng tin rằng bạn có thể đang bị ảnh hưởng bởi ma túy hoặc rượu, họ có quyền kết thúc đặt xe ngay lập tức và thông báo cho SmartLogi hoặc các cơ quan chức năng. Không bao giờ được phép sử dụng ma túy và các chai chứa rượu đã mở trong khi sử dụng Hệ thống SmartLogi.

#### Tuân thủ pháp luật 3.2 Cấm súng

Người dùng và người nhận của họ, cũng như tài xế, bị nghiêm cấm mang súng khi sử dụng Hệ thống SmartLogi, trong phạm vi được pháp luật và quy định hiện hành cho phép.

#### Tuân thủ pháp luật 3.3 Gian lận

3.3.1 Sự gian lận có thể làm giảm lòng tin và cũng gây nguy hiểm. Không được phép cố ý làm sai lệch thông tin hoặc giả mạo danh tính của người khác, chẳng hạn như khi đăng nhập hoặc đang kiểm tra bảo mật. Điều quan trọng là phải cung cấp thông tin chính xác khi bạn báo cáo sự cố, tạo và truy cập tài khoản SmartLogi của bạn, tranh chấp về phí hoặc lệ phí, và yêu cầu các khoản tín dụng. Chỉ được phép yêu cầu các khoản phí hoặc tiền hoàn lại mà bạn được hưởng và chỉ sử dụng các ưu đãi và khuyến mãi theo lịch trình. Không cố ý thực hiện các giao dịch không hợp lệ. 3.3.2 Các hành động gian lận cũng có thể bao gồm, nhưng không giới hạn ở:

#### Tuân thủ pháp luật 3.5 Các hành động không được chấp nhận khác

3.5.1 Hành động trộm cắp không chỉ không được dung thứ khi sử dụng Hệ thống SmartLogi; đó cũng là một tội hình sự. Điều này bao gồm, nhưng không giới hạn, cố tình tước đoạt hoặc gây hiểu lầm cho các bên khác trên hệ thống vận hành vì mục đích vật chất hoặc tài chính. 3.5.2 Không sử dụng nhãn hiệu hoặc tài sản trí tuệ của SmartLogi mà không được phép. Khi các quy định của địa phương yêu cầu xuất trình các vật phẩm mang nhãn hiệu SmartLogi, tài xế chỉ được sử dụng các vật phẩm mang nhãn hiệu SmartLogi lấy được từ SmartLogi. Tài xế không nên tự giới thiệu là đang lái xe hoặc giao hàng với SmartLogi nếu họ không có quyền truy cập vào Hệ thống SmartLogi. Tài xế phải trả lại các vật phẩm mang nhãn hiệu SmartLogi (nếu có) cho SmartLogi nếu họ mất quyền truy cập vào Hệ thống SmartLogi. Việc sử dụng các vật phẩm trái phép hoặc các vật phẩm của bên thứ ba, chẳng hạn như đèn, bảng, biển hiệu hoặc các vật phẩm tương tự mang tên hoặc nhãn hiệu của SmartLogi, có thể tạo ra sự nhầm lẫn giữa người dùng.

Phản hồi

Đội ngũ của chúng tôi liên tục cải tiến các nguyên tắc của mình và phản hồi của bạn là rất quan trọng để đảm bảo các nguyên tắc của chúng tôi vẫn phù hợp khi công nghệ của chúng tôi phát triển. Vui lòng gửi phản hồi chất lượng dịch vụ về Hotline `1900-6868` hoặc email `cskh@smartlogi.vn` sau khi hoàn thành chuyến vận tải. Phản hồi trung thực giúp đảm bảo rằng mọi người đều phải chịu trách nhiệm về hành vi của mình. Điều này góp phần xây dựng một môi trường tôn trọng và an toàn.

Nếu có điều gì đó xảy ra, chẳng hạn như va chạm trên đường, bạn có thể báo cáo bằng cách liên hệ ngay Hotline `1900-6868` hoặc báo cáo bộ phận Điều phối (`DSP`) để bộ phận Dịch vụ Khách hàng hoặc bộ phận Điều phối (`DSP`) của chúng tôi có thể điều tra và đưa ra hỗ trợ kịp thời khi cần thiết. Trước khi liên hệ với SmartLogi trong trường hợp khẩn cấp hoặc nếu bạn thấy mình đang gặp nguy hiểm ngay lập tức, hãy liên hệ với chính quyền địa phương hoặc dịch vụ khẩn cấp.

#### Phản hồi 4.3 Cách SmartLogi thực thi các nguyên tắc của chúng tôi
