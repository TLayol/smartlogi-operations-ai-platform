---
doc_code: POL-WHS-001
doc_version: 1.0
doc_type: POL
status: ACTIVE
visibility: INTERNAL
applies_to: WHS-01 đến WHS-04, WHS-06, BR-10
srs_adaptation_notes: Chuyển đổi toàn văn mô tả kho phân phối/kho chung, hạ tầng 5S/PCCC/côn trùng, tham chiếu tiện ích kho và toàn văn 06 nhóm quy chuẩn đóng gói – bảo quản – hàng cấm lưu kho; loại bỏ hoàn toàn kho lạnh, kho mát, kho mini tự quản, ô kệ chi tiết và các chi nhánh ngoài Hà Nội.
---

# POL-WHS-001 — Chính Sách Kho Bãi Trung Chuyển Ngắn Hạn, Hạ Tầng & Quy Chuẩn Đóng Gói

## PHẦN I. PHẠM VI VẬN HÀNH KHO & ĐƠN VỊ KIỂM ĐẾM BẮT BUỘC (WHS-01..WHS-06, BR-10)

### 1. Hạ tầng và Phạm vi Kho trung chuyển SmartLogi

- **Địa điểm duy nhất:** Kho trung chuyển SmartLogi — **Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội** (`KHO-HN-01`, hotline kho `024-3868-9999`, CSKH `1900-6868`).

- **Mô hình khai thác:** Kho chung trung chuyển ngắn hạn dành cho **hàng khô tiêu chuẩn** của khách hàng doanh nghiệp và cá nhân (phù hợp gom hàng phân phối, trung chuyển nối tuyến vận tải nội địa, lưu giữ tạm thời chờ giao nhận).

- **Tiêu chuẩn hạ tầng & an toàn kho bãi:**

  - Sàn kho chịu lực, trần cao thông thoáng, sân bãi rộng cho xe tải `1T`, `2T`, `5T` vào tận cửa xuất nhập hàng nhanh chóng.

  - Hệ thống phòng cháy chữa cháy (PCCC) tự động đạt chuẩn quy định pháp luật; tuân thủ khoảng cách an toàn tối thiểu `0,5 m` giữa kiện hàng và hệ thống đèn chiếu sáng/nguồn nhiệt.

  - Hệ thống camera giám sát an ninh và lực lượng bảo vệ trực `24/24`.

  - Vận hành theo tiêu chuẩn vệ sinh kho **5S** định kỳ, thực hiện phun phòng ngừa và xử lý mối mọt, côn trùng hàng tháng.

  - Hỗ trợ các dịch vụ tiện ích đi kèm theo báo giá: bốc xếp nhập/xuất hàng, kiểm đếm, phân loại, dán nhãn, quấn màng PE và cung cấp pallet tiêu chuẩn.

- **Ngoài phạm vi phục vụ hiện tại:** Kho **không** cung cấp kho lạnh đông lạnh (`-10°C..10°C`), kho mát điều hòa nhiệt độ (`18°C..25°C`), kho mini tự quản chìa khóa riêng, quản lý chi tiết từng ô/kệ (`rack/bin/slot`), hay quản lý lô theo hạn sử dụng/FIFO tự động.

### 2. Quy định Đơn vị kiểm đếm cố định (BR-10)

- Mỗi Đơn kho đã xác nhận (`ORD-*`) khởi tạo duy nhất **01 Lô hàng (`LOT-*`)** gồm một hoặc nhiều dòng hàng.

- Mỗi dòng hàng gắn cố định **01 đơn vị đếm chuẩn** từ danh mục hệ thống: **`KIEN` (Kiện)**, **`THUNG` (Thùng carton)** hoặc **`PALLET` (Pallet đã quấn màng co)**, với số lượng là **số nguyên dương**.

- **Nghiêm cấm gộp và quy đổi:** Tuyệt đối không cộng gộp số lượng của các dòng hàng có đơn vị đếm khác nhau (ví dụ `60 Kiện` và `10 Pallet` phải hiển thị tách biệt, không gộp thành `70`), và không tự động quy đổi giữa Kiện, Thùng, Pallet. Khối lượng ước tính (kg) được lưu riêng phục vụ phối hợp điều xe vận tải.

- **Bất biến danh mục dòng hàng:** Sau khi một dòng hàng đã phát sinh phiếu nhập/xuất xác nhận (`POSTED`), hệ thống **chặn sửa mã hàng và đơn vị đếm** của dòng hàng đó.

### 3. Quy định Liên kết Xuất kho với Đơn Vận tải (WHS-04)

- Nhân viên kho (`WHS`) có thể gắn Mã đơn vận tải (`ORD-*`) vào Phiếu xuất kho (`OUTBOUND`) với điều kiện bắt buộc: **(a)** Đơn vận tải thuộc **cùng Khách hàng**, **(b)** Đơn vận tải chưa ở trạng thái `CANCELLED`, và **(c)** Có điểm lấy hàng tại Kho trung chuyển SmartLogi.

- Liên kết chỉ phục vụ phối hợp giao nhận giữa `WHS` và `DSP`; hai đơn giữ nguyên trạng thái vận hành và công nợ độc lập (không tự động hoàn tất lẫn nhau và không cộng chung khoản phải thu).

---

## PHẦN II. THAM CHIẾU PHÍ LƯU KHO & DỊCH VỤ TIỆN ÍCH KHO TRUNG CHUYỂN

> **Lưu ý bắt buộc (`PUB-01`):** Các mức phí dưới đây chỉ là **mức giá tham khảo tại Kho Long Biên, không phải báo giá cam kết**. Giá lưu kho chính thức của từng lô hàng được chốt duy nhất trên Báo giá (`QUO-*`) đã phê duyệt bằng VND.

| Hạng mục dịch vụ kho (Tham khảo) | Đơn vị tính tham khảo | Mức giá tham khảo (VND) | Ghi chú áp dụng |

| :--- | :---: | :---: | :--- |

| Lưu kho ngắn hạn hàng khô theo Pallet | Pallet / ngày | Từ 15.000 VND | Áp dụng cho hàng khô đóng pallet tiêu chuẩn |

| Lưu kho ngắn hạn theo Thùng / Kiện | Thùng hoặc Kiện / ngày | Theo báo giá lô | Phụ thuộc kích thước, tải trọng và thời gian lưu dự kiến |

| Bốc xếp nhập/xuất hàng xe tải | Lô / chuyến | Từ 50.000 VND/m³ hoặc trọn gói lô | Thống nhất trước trong báo giá `QUO-*` |

| Quấn màng PE gia cố pallet | Pallet / lần | Theo báo giá / miễn phí gói lô | Đã bao gồm vật tư màng PE công nghiệp |

| Thuê pallet kê hàng ngắn hạn | Pallet | 10.000 – 20.000 VND/pallet | Miễn phí đối với các lô có gói lưu kho trọn gói |

| Kiểm đếm, phân loại, dán nhãn theo yêu cầu | Lô hàng | Thỏa thuận trên báo giá | Ghi rõ quy cách tại mô tả lô hàng |

---

## PHẦN III. QUY CHUẨN ĐÓNG GÓI, BẢO QUẢN HÀNG HÓA & HÀNG CẤM LƯU KHO

Đóng gói hàng hóa đúng quy cách ngay từ trước khi nhập kho là yêu cầu bắt buộc giúp rút ngắn thời gian kiểm đếm, bảo vệ nguyên vẹn kiện hàng trong suốt thời gian lưu trung chuyển và phòng ngừa rủi ro hư hỏng hoặc côn trùng.

Khách hàng nên sử dụng vật liệu đóng gói đạt chuẩn như xốp nổ, màng PE, thùng carton cứng đa lớp kết hợp chèn lót chống sốc trước khi bàn giao nhập kho tại Kho Long Biên.

### 1. Đồ nội thất

- Đừng di chuyển các tủ áo quần trong khi chúng đang chứa đầy đồ, bạn có thể làm hỏng chúng. Hãy đặt các tủ đồ vào đúng vị trí trong nhà kho sau đó mới cho đồ đạc vào bên trong tủ.

- Áo quần và những thứ cá nhân nên được đóng gói trong những thùng carton bảo đảm an toàn

- Các tấm nệm nên được bao bọc bằng nhựa

- Nếu có thể, bạn nên tháo chân của các đồ đạc nội thất như bàn, giường…để tránh hư hỏng và tiết kiệm thêm không gian

- Dùng máy hút bụi hút sạch các mẩu thức ăn thừa trên các đồ đạc như sofa, ghế nệm để tránh các loại côn trùng

- Đồ đạc nội thất không nên đặt trực tiếp lên sàn, sử dụng nhựa hoặc nệm để lót lên trước.

- Xếp chồng ghế lên nhau nhưng nhớ dùng áo quần hoặc giấy để ngăn cách chúng.

- Đặt một lớp bao bọc lên tất cả đồ nội thất, đặc biệt là sofa hoặc các đồ đạc giá trị lớn

### 2. Thiết bị gia dụng

- Hãy chắc chắn các thiết bị như tủ lạnh, máy giặt đều rỗng, sạch và khô trước khi lưu kho

- Để cửa của các thiết bị này hở một chút để tránh nấm mốc phát triển bên trong

- Đặt một hộp hút ẩm, khử mùi bên trong tủ lạnh để tránh nấm mốc

- Nếu bạn để các đồ khác bên trong tủ lạnh, nên tháo các kệ trong tủ lạnh ra để tránh hư hỏng, tốt nhất là để trống tủ lạnh để giữ an toàn

- Hãy giữ đồ gia dụng và các vật đi kèm với chung bên cạnh nhau (như ốc vít, dây điện, nắp đậy,…)

### 3. Đồ thủy tinh dễ vỡ

- Bao gói tất cả đồ đạc dễ vỡ riêng rẻ bằng giấy hoặc hộp và đảm bảo chúng được dán nhãn “đồ dễ vỡ”

- Đóng gói những đồ đạc dễ vỡ bên trong những thùng cứng

- Đặt thêm các tấm bảo vệ phía trên và dưới các thùng carton để gia cố thêm

- Đặt các tô, đĩa theo tư thế tự nhiên của chúng để tránh hư hỏng

- Nếu thùng đồ còn không gian trống thì nên nhét các giấy mềm vào

- Đảm bảo bạn không xếp chồng các đồ đạc nặng lên các thùng chứa đồ thủy tinh dễ vỡ

- Tranh ảnh và gương nên được bao gói bằng các tấm bảo vệ hoặc bìa carton

### 4. Thiết bị điện tử

- Bạn nên sử dụng lại các thùng giấy đựng các thiết bị điện tử lúc bạn mua về nhà

- Nếu không có các thùng giấy này, hãy nói chuyện với chúng tôi về kích thước các thùng đặc biệt để đựng các thiết bị điện tử

- Đảm bảo mọi thiết bị điện tử sạch sẽ và khô ráo trước khi lưu kho

- Đảm bảo các đồ đạc xếp ở phía trên các thiết bị điện tử sẽ không rơi xuống vào chúng

- Nếu lưu kho tủ lạnh, hãy chắc chắn rằng thiết bị này hoàn toàn khô ráo và sạch sẽ để ngăn ngừa ẩm mốc và vi khuẩn làm hại đến các tài sản giá trị khác của bạn

### 5. Đồ kim loại

- Để hạn chế rỉ sét cho các đồ đạc bằng kim loại, lau chúng với một ít dầu trước khi lưu kho

- Đóng gói những đồ đạc này cách xa những thứ có thể bị dính rỉ sét như đồ nội thất

- Bao gói các đồ bằng bạc trong giấy không chứa acid hoặc các túi nhựa có thể giúp hạn chế hiện tượng xỉn màu. Lau các đồ đạc bằng sắt hoặc crôm bằng một ít dầu máy để làm chậm quá trình hen rỉ.

### 6. Danh mục hàng hóa TUYỆT ĐỐI KHÔNG TIẾP NHẬN lưu kho

Kho trung chuyển SmartLogi chỉ tiếp nhận **hàng khô tiêu chuẩn** và từ chối tuyệt đối mọi mặt hàng sau:
- **Thực phẩm tươi sống, thực phẩm đông lạnh, dược phẩm/hóa mỹ phẩm yêu cầu kho lạnh hoặc kho mát kiểm soát nhiệt độ** (do Kho Long Biên là kho khô trung chuyển ngắn hạn, không có hệ thống kho lạnh/kho mát).
- **Hàng hóa nguy hiểm, dễ cháy nổ, chất độc hại hoặc gây ô nhiễm môi trường:** xăng dầu, bình gas, pháo, hóa chất ăn mòn, dung môi dễ cháy, chất clo, chất phóng xạ.
- **Hàng hóa vi phạm pháp luật, hàng cấm lưu thông, hàng giả, hàng không rõ nguồn gốc xuất xứ** hoặc vũ khí/chất cấm.
- **Động vật sống, xác động vật, hàng nặng mùi hoặc dễ thu hút dịch hại/côn trùng** làm ảnh hưởng đến các lô hàng khác trong kho chung.
- **Tiền mặt, vàng bạc, đá quý, giấy tờ có giá** hoặc tài sản đặc biệt quý hiếm không thuộc diện lưu kho hàng hóa thương mại.
