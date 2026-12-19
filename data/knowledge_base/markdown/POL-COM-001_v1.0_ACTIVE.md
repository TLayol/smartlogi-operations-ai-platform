---
doc_code: POL-COM-001
doc_version: 1.0
doc_type: POL
status: ACTIVE
visibility: PUBLIC
applies_to: PUB-02, PUB-04, BR-18, NFR-03, RNT-03
srs_adaptation_notes: Chuyển đổi toàn văn 15 chương Chính sách Quyền riêng tư (không rút ngắn) theo Nghị định 13/2023/NĐ-CP và chuẩn SRS: không tài khoản khách, token 128-bit băm, BR-18 ẩn dữ liệu nội bộ, RNT-03 không mặc nhiên lưu CCCD, lưu trữ dữ liệu 100% tại Việt Nam.
---

# POL-COM-001 — Chính Sách Quyền Riêng Tư & Bảo Vệ Dữ Liệu Khách Hàng

> **Phạm vi & Hiệu lực:** Áp dụng thống nhất cho Website công khai (`PUB-01..PUB-05`) và Cổng vận hành nội bộ của **Công ty TNHH Vận Tải & Kho Bãi SmartLogi** (01 pháp nhân, 01 đội xe nội địa, 01 kho trung chuyển tại Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội; giao dịch VND, múi giờ `Asia/Ho_Chi_Minh`). Văn bản được xây dựng đầy đủ theo chuẩn pháp lý Việt Nam (Nghị định 13/2023/NĐ-CP) và tuân thủ tuyệt đối các quy tắc kiểm soát dữ liệu `PUB-02`, `PUB-04`, `BR-18`, `NFR-03`, `RNT-03`.

## Tóm Tắt Nguyên Tắc Bắt Buộc Của Hệ Thống SmartLogi

- **Không yêu cầu tạo tài khoản khách hàng (`PUB-02`):** Khách hàng gửi yêu cầu trực tiếp trên Website công khai và bắt buộc tích chọn xác nhận đồng thuận chính sách dữ liệu trước khi gửi.

- **Xác thực tra cứu 128-bit & bảo mật đường dẫn (`PUB-04`, `NFR-03`):** Tra cứu tiến độ hồ sơ yêu cầu đồng thời **Mã hồ sơ** và **Token ngẫu nhiên tối thiểu 128-bit** (gửi qua thân yêu cầu bảo mật, lưu dạng băm trên máy chủ, tuyệt đối không gắn trên URL và không ghi vào nhật ký hệ thống).

- **Ẩn hoàn toàn dữ liệu nội bộ trên kênh công khai (`BR-18`):** Trang tra cứu công khai chỉ hiển thị trạng thái công khai, loại dịch vụ, các mốc thời gian vận hành thực tế đã xác nhận và hotline `1900-6868`; tuyệt đối không tiết lộ ghi chú nội bộ, nhật ký trao đổi kinh doanh, giá vốn, số dư công nợ, thông tin khách hàng khác, thông tin riêng tư tài xế hoặc biên bản bàn giao nội bộ.

- **Tối thiểu hóa giấy tờ định danh thuê xe (`RNT-03`):** Hệ thống không mặc nhiên yêu cầu hay lưu trữ bản sao CCCD/CMND của khách thuê xe tự lái nếu hợp đồng thương mại không có thỏa thuận riêng và chưa áp dụng cơ chế phân quyền/thời hạn lưu trữ được phê duyệt.

---

*Cập nhật gần nhất: Phiên bản 1.0 — Áp dụng chính thức tại Công ty TNHH Vận Tải & Kho Bãi SmartLogi.*

### 1. Giới Thiệu

1.1 Chính Sách Quyền Riêng Tư này giải thích cách mà **Công ty TNHH Vận Tải & Kho Bãi SmartLogi** (dưới đây gọi chung là "SmartLogi", "chúng tôi", "của chúng tôi") thu thập, lưu giữ, xử lý, bảo vệ và sử dụng dữ liệu cá nhân của bạn cùng các quyền, nghĩa vụ tương ứng của bạn theo quy định của pháp luật Việt Nam (bao gồm Nghị định số 13/2023/NĐ-CP về bảo vệ dữ liệu cá nhân). SmartLogi là pháp nhân trực tiếp tổ chức vận hành đội xe nội địa và kho trung chuyển ngắn hạn để cung cấp dịch vụ cho bạn.

1.2 Chính Sách Quyền Riêng Tư này áp dụng đối với toàn bộ dữ liệu cá nhân mà chúng tôi thu thập khi bạn truy cập Website công khai của SmartLogi, gửi biểu mẫu yêu cầu tư vấn dịch vụ (`PUB-02`), tra cứu tiến độ hồ sơ bằng Mã hồ sơ và Token tra cứu (`PUB-04`), hoặc liên hệ giao dịch qua Hotline `1900-6868`, email `cskh@smartlogi.vn` và làm việc trực tiếp với nhân sự Kinh doanh, Điều phối, Kho bãi hoặc Tài chính của công ty.

1.3 SmartLogi vận hành Website công khai và Cổng vận hành nội bộ để trực tiếp cung cấp ba nhóm dịch vụ cốt lõi tại Việt Nam: (i) **Vận tải hàng hóa nội địa nguyên chuyến** (01 điểm lấy — 01 điểm giao, có tài xế thuộc biên chế đội xe của công ty), (ii) **Cho thuê xe vận tải tự lái** (không kèm tài xế), và (iii) **Kho bãi trung chuyển ngắn hạn** (hàng khô theo Kiện/Thùng/Pallet tại Kho Long Biên, Hà Nội). Hệ thống của chúng tôi được thiết kế dành cho cá nhân có đầy đủ năng lực hành vi dân sự (từ đủ 18 tuổi trở lên) và tổ chức/doanh nghiệp hợp pháp. Chúng tôi không cố ý thu thập bất kỳ dữ liệu cá nhân nào từ trẻ vị thành niên (người chưa đủ 18 tuổi) trừ trường hợp dữ liệu được cung cấp với sự đồng ý trước từ người giám hộ hợp pháp. Nếu phát hiện việc thu thập dữ liệu cá nhân từ trẻ vị thành niên không có sự đồng ý hợp lệ, chúng tôi sẽ lập tức ngừng xử lý và xóa dữ liệu cá nhân đó theo quy định pháp luật.

1.4 Chính Sách Quyền Riêng Tư này áp dụng cho dữ liệu cá nhân của (cùng được gọi là "bạn" hoặc "của bạn"):

(A) **Khách Truy Cập:** cá nhân truy cập xem thông tin dịch vụ, quy trình và câu hỏi thường gặp trên Website công khai của SmartLogi mà chưa gửi yêu cầu dịch vụ;
(B) **Khách Hàng / Người Yêu Cầu Dịch Vụ:** cá nhân hoặc đại diện tổ chức gửi yêu cầu dịch vụ trên Website công khai (không cần tạo tài khoản), liên hệ qua hotline/email/trực tiếp để nhận tư vấn, báo giá, xác nhận đơn dịch vụ và tra cứu tiến độ thực hiện;
(C) **Đại Diện Doanh Nghiệp:** chủ sở hữu, người đại diện theo pháp luật, đầu mối mua hàng/giao nhận hoặc người được ủy quyền của khách hàng tổ chức;
(D) **Nhân Sự Nội Bộ & Tài Xế Đội Xe:** nhân viên thuộc các vai trò vận hành (`SAL`, `DSP`, `WHS`, `FIN`, `MGR`, `ADM`) và tài xế nội bộ thuộc biên chế quản lý của SmartLogi.

1.5 Vui lòng đọc Chính Sách Quyền Riêng Tư này và hiểu nó trước khi sử dụng Website công khai và dịch vụ của SmartLogi của chúng tôi.

### 2. Nguồn dữ liệu cá nhân

2.1 Khi bạn truy cập Website công khai, gửi yêu cầu dịch vụ hoặc ký kết sử dụng dịch vụ vận tải, thuê xe tự lái hay lưu kho trung chuyển, chúng tôi cần bạn cung cấp các dữ liệu liên hệ và thông tin nghiệp vụ bắt buộc (ví dụ: tên cá nhân/tổ chức, người liên hệ, số điện thoại, địa chỉ lấy/giao hàng, mô tả hàng hóa hoặc lịch sử dụng xe). Nếu bạn không cung cấp đầy đủ các thông tin bắt buộc hoặc chưa tích chọn xác nhận đồng thuận chính sách dữ liệu (`PUB-02`), chúng tôi sẽ không thể tiếp nhận yêu cầu, phát hành báo giá hoặc tổ chức thực hiện dịch vụ cho bạn.

2.2 Chúng tôi sẽ thu thập và xử lý dữ liệu cá nhân:

(A) **Do bạn cung cấp trực tiếp cho chúng tôi:** thông qua biểu mẫu gửi yêu cầu trên Website công khai (`PUB-02`, lưu nguyên trạng dữ liệu gốc), khi trao đổi làm rõ nhu cầu với nhân viên Kinh doanh qua điện thoại/email/trực tiếp (`SAL-03`), khi cung cấp bằng chứng chấp thuận báo giá (`SAL-06`), khi ký biên bản giao nhận hàng hóa POD (`TRN-04`), biên bản bàn giao/nhận lại xe (`RNT-03`, `RNT-04`), phiếu nhập/xuất kho (`WHS-02`, `WHS-03`) hoặc chứng từ thanh toán chuyển khoản/tiền mặt (`PAY-02`). Mọi tệp chứng từ tải lên hệ thống được kiểm tra định dạng thực tế (`PDF`/`JPG`/`PNG`, tối đa `5 MB/tệp` theo `NFR-07`);
(B) **Được phát sinh kỹ thuật khi bạn truy cập Website công khai:** địa chỉ IP nguồn, thời điểm truy cập, mã định danh yêu cầu (`X-Correlation-ID`), thông tin trình duyệt cơ bản và nhật ký giới hạn tần suất (`rate limiting`: tối đa 5 yêu cầu gửi mới/IP trong 10 phút theo `NFR-12` và tối đa 10 lần tra cứu sai/IP trong 15 phút theo `PUB-04`) nhằm bảo vệ hệ thống khỏi hành vi gửi spam và dò mã trái phép. Hệ thống **không** cài đặt ứng dụng di động, **không** thu thập mã IMEI/IMSI/IDFA và **không** thu thập cảm biến gia tốc/con quay hồi chuyển hay tọa độ GPS liên tục của khách hàng;
(C) **Nhận từ bên có liên quan trong giao dịch hợp pháp:** ví dụ thông tin người gửi hàng, người nhận hàng tại điểm giao hoặc người đại diện nhận/trả xe do chính Khách hàng chỉ định trong hồ sơ đơn dịch vụ.

2.3 Trong trường hợp bạn cung cấp cho chúng tôi dữ liệu cá nhân của cá nhân khác (chẳng hạn họ tên và số điện thoại của người bàn giao hàng, người nhận hàng tại điểm giao hoặc người đại diện trực tiếp đến nhận/trả xe thuê), bạn cam đoan và bảo đảm rằng bạn đã thông báo và có đầy đủ sự đồng ý hoặc cơ sở pháp lý hợp lệ để cung cấp dữ liệu đó cho SmartLogi nhằm phục vụ việc giao nhận và đối chiếu chứng từ theo Chính sách này.

### 3. Chúng tôi thu thập dữ liệu cá nhân nào về bạn?

3.1 Dữ liệu cá nhân do chúng tôi thu thập về bạn sẽ bao gồm các dữ liệu sau:

(A) từ những Khách Truy Cập:

(1) Địa chỉ IP nguồn, mã truy vết kỹ thuật (`X-Correlation-ID`) và nhật ký chống spam/chống dò mã bảo mật; và (2) Thao tác xem nội dung công khai trên Website của SmartLogi.

(B) từ những Người Dùng:

(1) Họ tên cá nhân hoặc tên tổ chức, họ tên người liên hệ; (2) Số điện thoại liên hệ (10 chữ số) và địa chỉ thư điện tử (tùy chọn); (3) Địa chỉ trụ sở, địa chỉ điểm lấy hàng và địa chỉ điểm giao hàng; (4) Nội dung yêu cầu dịch vụ (loại dịch vụ, mô tả hàng hóa, khối lượng kg, dòng hàng Kiện/Thùng/Pallet, khung giờ dự kiến); (5) Lịch sử trao đổi tư vấn, bằng chứng chấp thuận báo giá (`QUO-*`) và hồ sơ đơn dịch vụ (`ORD-*`); (6) Thông tin đối chiếu thanh toán tiền mặt hoặc mã tham chiếu chuyển khoản ngân hàng do bộ phận Tài chính (`FIN`) ghi nhận thủ công (hệ thống **không** thu thập mật khẩu ngân hàng, số thẻ tín dụng hay liên kết ví điện tử tự động); (7) Thông tin biên bản giao nhận thực tế (người bàn giao, người nhận hàng, hình ảnh/PDF chứng từ POD, biên bản bàn giao và nhận lại xe kèm số km, vạch nhiên liệu); (8) **Cam kết tối thiểu hóa giấy tờ định danh (`RNT-03`):** Hệ thống không mặc nhiên lưu trữ bản sao CCCD/CMND của khách thuê xe tự lái trừ khi hợp đồng thương mại có quy định cụ thể và được áp dụng cơ chế kiểm soát phân quyền/thời hạn lưu trữ đã phê duyệt.

(C) Từ Đại Diện Doanh Nghiệp:

(1) Họ tên người đại diện/đầu mối liên hệ; (2) Tên doanh nghiệp, địa chỉ kinh doanh và chức danh công việc; (3) Số điện thoại, địa chỉ thư điện tử công vụ; (4) Lịch sử báo giá, xác nhận đơn dịch vụ, đề nghị phụ phí/hủy đơn và chứng từ đối chiếu công nợ; (5) Thông tin đầu mối giao nhận tại kho trung chuyển hoặc bãi xe.

(D) Từ Nhân Sự Nội Bộ và Tài Xế Đội Xe SmartLogi:

(1) Họ tên, mã nhân sự/mã tài xế, số điện thoại nội bộ, địa chỉ email công vụ và vai trò được phân quyền (`SAL`, `DSP`, `WHS`, `FIN`, `MGR`, `ADM`); (2) Thông tin xác thực tài khoản nội bộ (mật khẩu lưu dạng băm `scrypt` kèm salt ngẫu nhiên) và nhật ký thao tác kiểm toán (`Audit Log` theo `NFR-02`); (3) Đối với tài xế đội xe nội bộ: thông tin phân công lịch chuyến vận tải, trạng thái hoạt động (`ACTIVE`/`INACTIVE`) và hồ sơ giấy phép lái xe hợp lệ quản lý theo quy định nhân sự nội bộ.

3.3 Chúng tôi chỉ thu thập dữ liệu cá nhân mà chúng tôi cần sử dụng một cách hợp lý liên quan đến các mục đích được nêu trong đoạn 4 của Chính Sách Quyền Riêng Tư này. Chúng tôi không thu thập dữ liệu cá nhân không cần thiết hoặc quá mức cần thiết

### 4. Chúng tôi sử dụng dữ liệu cá nhân của bạn như thế nào?

4.1 Chúng tôi có thể thu thập, xử lý, biên dịch và đối chiếu dữ liệu cá nhân của bạn dưới dạng:

(A) đối với những Khách Truy Cập, những Người Dùng và các Đại Lý:

(1) Lưu trữ và quản lý hồ sơ khách hàng (`CUS-*`), yêu cầu dịch vụ (`REQ-*`), báo giá (`QUO-*`) và đơn dịch vụ (`ORD-*`); (2) Ghi nhận nhật ký trao đổi kinh doanh bất biến (`SAL-03`), bằng chứng chấp thuận báo giá (`SAL-06`), đề nghị phụ phí/hủy đơn (`SAL-08`, `SAL-09`); (3) Ghi nhận các mốc vận hành thực tế (chuyến vận tải `TRN-*`, hồ sơ thuê xe `RNT-*`, lô và phiếu nhập/xuất/điều chỉnh kho `LOT-*`/`WHD-*`/`WHA-*`); (4) Ghi nhận và đối chiếu các khoản thu thanh toán/đảo khoản thu nhập sai (`PAY-*`/`REV-*`) bằng tiền mặt hoặc chuyển khoản ngân hàng; (5) Lưu nhật ký kiểm toán hệ thống (`Audit Log`) và nhật ký bảo mật chống truy cập/dò mã trái phép.

(B) Đối với Nhân Sự Nội Bộ và Tài Xế Đội Xe:

(1) Quản lý danh mục người dùng, phân quyền vai trò theo nguyên tắc tối thiểu (`POL-COM-002`) và lịch sử thay đổi quyền hạn; (2) Quản lý lịch phân công xe và tài xế trên nguồn lịch dùng chung giữa Vận tải và Thuê xe nhằm ngăn ngừa trùng lịch (`BR-07`, `BR-09`); (3) Lưu nhật ký thao tác nghiệp vụ quan trọng (`Audit Log`) phục vụ kiểm tra nội bộ, xử lý sự cố và đối chiếu quản trị.

4.2 Chúng tôi có thể xử lý dữ liệu cá nhân của bạn cho các mục đích sau.

(A) Khách Truy Cập, Người Dùng và Đại Lý:

(1) để cung cấp và duy trì các Hệ thống và Dịch vụ SmartLogi của chúng tôi như:

(a) tiếp nhận yêu cầu trực tuyến trên Website công khai và cấp Mã hồ sơ kèm Token tra cứu 128-bit; (b) liên hệ tư vấn, làm rõ nhu cầu, lập và gửi báo giá chính thức bằng VND; (c) tổ chức điều phối xe/tài xế vận tải, bàn giao/nhận lại xe tự lái, hoặc nhập/xuất/quản lý tồn kho trung chuyển theo đơn đã xác nhận; (d) đối chiếu chứng từ thu tiền mặt/chuyển khoản và theo dõi tình trạng công nợ theo đơn.

(2) Giám sát an toàn kỹ thuật Website công khai và Cổng vận hành nội bộ (bao gồm lọc sạch mã độc/XSS đầu vào theo `NFR-12`, giới hạn tần suất gửi form và chống dò mã tra cứu công khai); (3) Bảo vệ tính toàn vẹn của dữ liệu giao dịch, phòng chống gian lận, truy cập trái phép hoặc giả mạo chứng từ đính kèm; (4) Nâng cao chất lượng phục vụ khách hàng, giải đáp thắc mắc, tiếp nhận phản hồi và xử lý khiếu nại sự cố vận hành (nếu phát sinh); (5) Lập báo cáo tổng hợp vận hành nội bộ cho cấp Quản lý (`MGR`) trên cơ sở dữ liệu chuẩn xác (không đếm trùng, không rò rỉ dữ liệu khách hàng ra bên ngoài); (6) Thực hiện sao lưu dữ liệu định kỳ hằng ngày (`RPO <= 24 giờ`, `RTO <= 8 giờ` theo `NFR-09`) nhằm bảo đảm tính liên tục của hồ sơ giao dịch; (7) Tuân thủ nghĩa vụ pháp lý, lưu trữ chứng từ kế toán/thương mại và cung cấp thông tin khi có yêu cầu hợp pháp bằng văn bản từ cơ quan nhà nước có thẩm quyền.

(8) Gửi thông báo cập nhật tình trạng xử lý yêu cầu, báo giá hoặc các mốc vận hành quan trọng qua số điện thoại/email mà khách hàng đã cung cấp; và (9) Gửi thông tin chăm sóc khách hàng hoặc cập nhật chính sách dịch vụ khi có sự đồng ý trước của khách hàng theo quy định tại Mục 14 của Chính sách này.

4.3 Nếu chúng tôi muốn sử dụng dữ liệu cá nhân của bạn cho các mục đích khác không thuộc Chính Sách Quyền Riêng Tư này, chúng tôi sẽ thông báo cho bạn và nhận được sự đồng ý trước của bạn nếu có và đảm bảo rằng việc sử dụng dữ liệu cá nhân của bạn tuân thủ luật pháp hiện hành.

4.4 Chúng tôi được phép sử dụng dữ liệu cá nhân của bạn theo những cách sau đây vì một hoặc nhiều điều sau đây được áp dụng:

(A) chúng tôi đã nhận được sự đồng ý của bạn; (B) chúng tôi cần phải làm như vậy để thực hiện nghĩa vụ hợp đồng của chúng tôi với bạn; (C) chúng tôi có trách nhiệm pháp lý và nghĩa vụ pháp lý mà chúng tôi phải thực hiện; (D) việc sử dụng dữ liệu cá nhân của bạn như mô tả là cần thiết cho lợi ích hợp pháp của chúng tôi; (E) chúng ta cần phải làm như vậy để ứng phó với các sự cố y tế công cộng hoặc để bảo vệ lợi ích sống còn của con người; hoặc (F) chúng tôi có các cơ sở pháp lý khác được pháp luật hiện hành cho phép xử lý dữ liệu cá nhân của bạn.

4.5 Không phải tất cả các luật bảo vệ dữ liệu đều giống nhau vì vậy không phải tất cả các cơ sở pháp lý được liệt kê trong đoạn ‎4.4 đều áp dụng trong tất cả các khu vực pháp lý (ví dụ: lợi ích hợp pháp không phải là cơ sở pháp lý được phép ở một số khu vực pháp lý). Chúng tôi sẽ xử lý dữ liệu cá nhân của bạn theo cơ sở pháp lý được pháp luật cho phép trong phạm vi quyền hạn của bạn.

4.6 Dữ liệu cá nhân của bạn do chúng tôi đã thu thập sẽ không được bán, trao đổi, chia sẻ, chuyển giao hoặc trao cho bên thứ ba cho mục đích tiếp thị trực tiếp của riêng họ trừ khi chúng tôi có sự đồng ý trước của bạn hoặc chúng tôi là cơ sở pháp lý khác được pháp luật hiện hành cho phép.

4.7 Dữ liệu cá nhân của bạn được xử lý kể từ thời điểm chúng tôi nhận được dữ liệu cá nhân do bạn cung cấp và có cơ sở pháp lý hợp lệ để xử lý dữ liệu đó theo quy định của pháp luật hiện hành.

### 5. Chia sẻ và tiết lộ dữ liệu cá nhân

5.1 Việc tổ chức thực hiện dịch vụ yêu cầu chia sẻ có kiểm soát dữ liệu cần thiết giữa các bộ phận nội bộ của SmartLogi theo đúng ma trận phân quyền `POL-COM-002` (nguyên tắc "chỉ biết những gì cần cho công việc"):

(A) Bộ phận Kinh doanh (`SAL`) tiếp nhận thông tin yêu cầu, lập hồ sơ khách hàng và báo giá; (B) Bộ phận Điều phối (`DSP`) chỉ được tiếp cận thông tin giao nhận, điểm lấy/giao, khối lượng hàng và người liên hệ cần thiết để phân công xe/tài xế hoặc thực hiện bàn giao/nhận lại xe thuê; Tài xế đội xe nội bộ chỉ được cung cấp thông tin địa chỉ và người liên hệ phục vụ đúng chuyến vận tải được phân công và bị nghiêm cấm liên hệ khách hàng vì mục đích cá nhân sau khi hoàn tất chuyến; (C) Bộ phận Kho (`WHS`) chỉ xem thông tin lô hàng, dòng hàng và thông tin vận tải liên kết cần cho hoạt động nhập/xuất kho, không truy cập toàn bộ hồ sơ thương mại hay tình trạng công nợ của khách hàng; (D) Bộ phận Tài chính (`FIN`) chỉ truy cập thông tin giá chốt, phụ phí đã duyệt và chứng từ thanh toán để đối chiếu công nợ; (E) **Kiểm soát chặt chẽ trên kênh tra cứu công khai (`BR-18`):** Mọi dữ liệu nội bộ, ghi chú nhân viên, lịch sử trao đổi kinh doanh, giá vốn, số dư công nợ, danh tính tài xế nội bộ và tệp biên bản nội bộ đều bị loại bỏ hoàn toàn trước khi trả kết quả tra cứu công khai.

5.2 Chúng tôi cũng có thể chia sẻ dữ liệu cá nhân của bạn để cung cấp cho trang thông tin điện tử, Hệ thống và Dịch vụ SmartLogi, Hệ thống Website và Cổng vận hành hoặc vì lý do pháp lý của chúng tôi với:

(A) những nhân viên, cán bộ hoặc chuyên gia tư vấn độc lập của chúng tôi;

(B) những kiểm toán viên và cố vấn pháp lý và tài chính bên ngoài;

(C) các nhà cung cấp, đối tác kinh doanh, người xử lý dữ liệu và nhà thầu phụ của chúng tôi bao gồm:

(1) Nhà cung cấp hạ tầng máy chủ, sao lưu dữ liệu và phần mềm vận hành tại Việt Nam; (2) Ngân hàng thương mại nơi công ty mở tài khoản nhận chuyển khoản để đối chiếu giao dịch; (3) Đơn vị kiểm toán độc lập, tư vấn pháp lý và bảo hiểm phương tiện/hàng hóa (trong trường hợp phát sinh giải quyết sự cố bồi thường); (4) Nhà cung cấp dịch vụ viễn thông/thư điện tử phục vụ gửi báo giá PDF và trao đổi công việc chính thức.

(D) Các công ty bảo hiểm và ngân hàng liên kết hợp pháp của SmartLogi trong phạm vi đối chiếu thanh toán hoặc giải quyết bồi thường sự cố; (E) Bất kỳ cơ quan quản lý nhà nước, cơ quan thuế, thanh tra giao thông, quản lý thị trường hoặc cơ quan tố tụng có thẩm quyền nào tại Việt Nam khi có yêu cầu hợp pháp theo quy định pháp luật; (F) Bên thứ ba khác chỉ khi có sự đồng ý rõ ràng trước bằng văn bản hoặc xác nhận hợp lệ của bạn.

5.3 Chúng tôi sẽ đảm bảo các bên thứ ba có nghĩa vụ bảo mật (nếu có) trước khi chúng tôi chia sẻ dữ liệu cá nhân của bạn với các bên thứ ba được quy định trong đoạn ‎5.2 của Chính Sách Quyền Riêng Tư này. 5.4 Chúng tôi có thể chia sẻ dữ liệu cá nhân của bạn với bất kỳ ai khác ngoài những người như được mô tả trong đoạn 5.2 của Chính Sách Quyền Riêng Tư này. Trong những trường hợp như vậy, chúng tôi sẽ thông báo cho bạn và sẽ nhận được sự đồng ý của bạn trước nếu luật pháp hiện hành yêu cầu. 5.5 Chúng tôi không bán dữ liệu cá nhân của bạn cho bất kỳ bên thứ ba nào và chỉ đảm bảo việc sử dụng hợp pháp và công bằng dữ liệu cá nhân trong phạm vi cho phép của pháp luật.

### 6. Lưu Trữ Dữ Liệu Tại Việt Nam & Phạm Vi Địa Lý

6.1 SmartLogi là doanh nghiệp vận hành tập trung hoàn toàn trong lãnh thổ nước Cộng hòa Xã hội Chủ nghĩa Việt Nam (01 đội xe nội địa, 01 kho trung chuyển tại Long Biên, Hà Nội; múi giờ chuẩn `Asia/Ho_Chi_Minh`). Toàn bộ dữ liệu cá nhân, hồ sơ giao dịch và tệp chứng từ điện tử (`PDF/JPG/PNG`) của khách hàng được lưu trữ trên hạ tầng máy chủ đặt tại Việt Nam và tuân thủ nghiêm ngặt Nghị định 13/2023/NĐ-CP cùng Luật An ninh mạng Việt Nam. Chúng tôi **không** chuyển dữ liệu cá nhân khách hàng ra nước ngoài. 6.2 Trong trường hợp bạn cần tra cứu thêm thông tin về chính sách lưu trữ dữ liệu, vui lòng liên hệ trực tiếp với chúng tôi theo thông tin tại Mục 13.

### 7. Bảo mật dữ liệu cá nhân

7.1 Khi tiếp nhận dữ liệu cá nhân của bạn, SmartLogi áp dụng đồng bộ các biện pháp tổ chức, vật lý và kỹ thuật phù hợp theo yêu cầu của pháp luật Việt Nam và tiêu chuẩn an toàn thông tin hệ thống (`NFR-01..NFR-12`) để bảo vệ dữ liệu chống lại việc truy cập, xử lý, sửa đổi, xóa, làm mất hoặc tiết lộ trái phép.
7.2 Dữ liệu cá nhân chỉ được truy cập trên nguyên tắc phân quyền tối thiểu (`need-to-know`) và được kiểm tra bắt buộc tại tầng máy chủ (Backend API) cho mọi yêu cầu nội bộ, kể cả truy cập trực tiếp bằng mã định danh.
7.3 Nếu có sử dụng đơn vị cung cấp hạ tầng/bảo trì kỹ thuật, chúng tôi ràng buộc chặt chẽ nghĩa vụ bảo mật bằng hợp đồng và giám sát tuân thủ.
7.4 **Các biện pháp bảo mật kỹ thuật đang áp dụng:** mã hóa đường truyền HTTPS/TLS; băm mật khẩu tài khoản nội bộ bằng thuật toán `scrypt` kèm salt ngẫu nhiên; tự động hết hạn phiên làm việc nội bộ sau **30 phút** không hoạt động và tạm khóa 15 phút sau **5 lần đăng nhập sai liên tiếp** (`ADM-01`); lưu trữ **Token tra cứu công khai tối thiểu 128-bit dưới dạng giá trị băm** (không xuất hiện trên URL, không ghi vào log kỹ thuật); kiểm tra loại tệp thực tế (magic bytes) và đổi tên tệp lưu trữ ngẫu nhiên không cho thực thi đối với mọi tệp chứng từ `PDF/JPG/PNG <= 5 MB` (`NFR-07`); làm sạch mã HTML/script đầu vào chống tấn công XSS (`NFR-12`) và sao lưu dữ liệu tự động hằng ngày (`NFR-09`).
7.5 **Trách nhiệm bảo mật Token tra cứu của Khách hàng:** Bạn có trách nhiệm giữ bí mật Mã hồ sơ và Token tra cứu do hệ thống cấp sau khi gửi yêu cầu. Không chia sẻ công khai Token tra cứu cho bên không liên quan. Nếu nghi ngờ bị lộ hoặc làm mất Token, vui lòng liên hệ ngay Hotline `1900-6868` để nhân viên Kinh doanh (`SAL`) xác minh thông tin người liên hệ, thu hồi ngay Token cũ và cấp lại Token mới (`PUB-04`).
7.6 Mặc dù SmartLogi luôn áp dụng các biện pháp kỹ thuật cao nhất trong phạm vi khả thi, việc truyền tải thông tin qua mạng Internet không thể bảo đảm an toàn tuyệt đối 100%; chúng tôi cam kết phản ứng và thông báo kịp thời theo quy định pháp luật nếu phát sinh sự cố an toàn dữ liệu.

### 8. Lưu giữ dữ liệu cá nhân

8.1 Dữ liệu cá nhân được thu thập sẽ không được lưu giữ lâu hơn mức cần thiết để thực hiện các mục đích xử lý hợp pháp nêu tại Mục 4, trừ khi pháp luật kế toán, thương mại hoặc giao thông vận tải của Việt Nam quy định thời hạn lưu trữ bắt buộc dài hơn.
8.2 Theo nguyên tắc toàn vẹn lịch sử kiểm toán (`BR-16`), các hồ sơ khách hàng, đơn dịch vụ, chứng từ giao nhận, phiếu nhập/xuất kho và bản ghi thanh toán đã phát sinh giao dịch sẽ không bị xóa cứng tùy tiện mà được quản lý chuyển trạng thái ngừng hoạt động (`INACTIVE`/`ARCHIVED`) và lưu giữ an toàn phục vụ đối chiếu, kiểm toán hoặc giải quyết khiếu nại trong thời hiệu luật định.
8.3 Khi hết thời hạn lưu trữ hợp pháp và không còn nghĩa vụ pháp lý liên quan, dữ liệu điện tử sẽ được xóa an toàn hoặc ẩn danh hóa; tài liệu giấy (biên bản bàn giao, phiếu kho bản cứng nếu có) sẽ được hủy cơ học bảo đảm bí mật.
8.4 Mọi bên xử lý dữ liệu liên quan (nếu có) đều bị ràng buộc nghĩa vụ lưu giữ đúng thời hạn và xóa dữ liệu khi chấm dứt mục đích xử lý.

### 9. Quyền và nghĩa vụ của bạn

9.1 Chúng tôi tôn trọng quyền hợp pháp của bạn đối với dữ liệu cá nhân của bạn. Chúng tôi liệt kê dưới đây các quyền hợp pháp của bạn và các biện pháp chúng tôi thực hiện để bảo vệ các quyền này. Không phải tất cả các luật bảo vệ dữ liệu đều giống nhau vì vậy không phải tất cả các quyền này đều được áp dụng trong tất cả các khu vực pháp lý.

(A) quyền có được thông tin liên quan đến việc xử lý dữ liệu cá nhân của bạn và quyền truy cập vào dữ liệu cá nhân mà chúng tôi nắm giữ về bạn; (B) quyền yêu cầu chúng tôi sửa chữa dữ liệu cá nhân của bạn nếu dữ liệu đó không chính xác hoặc không đầy đủ; (C) quyền yêu cầu chúng tôi xóa, chặn hoặc ẩn danh dữ liệu cá nhân của bạn trong một số trường hợp nhất định. Xin lưu ý rằng có thể có những trường hợp bạn yêu cầu chúng tôi xóa, chặn hoặc ẩn danh dữ liệu cá nhân của bạn, nhưng chúng tôi có quyền giữ lại dữ liệu đó một cách hợp pháp; (D) trong một số trường hợp, quyền nhận một số dữ liệu cá nhân ở định dạng có cấu trúc, thường được sử dụng và có thể đọc được bằng máy và / hoặc yêu cầu chúng tôi truyền dữ liệu này cho bên thứ ba nơi điều này khả thi về mặt kỹ thuật. Xin lưu ý rằng quyền này chỉ áp dụng cho dữ liệu cá nhân mà bạn đã cung cấp cho chúng tôi; (E) quyền rút lại sự đồng ý của bạn đối với việc xử lý dữ liệu cá nhân của bạn. Tuy nhiên, xin lưu ý rằng chúng tôi vẫn có thể có quyền xử lý dữ liệu cá nhân của bạn nếu chúng tôi có một lý do chính đáng khác (ngoài sự đồng ý) để làm như vậy. Ví dụ: chúng tôi có thể cần giữ lại dữ liệu cá nhân của bạn để tuân thủ nghĩa vụ pháp lý; (F) quyền có được thông tin về khả năng từ chối sự đồng ý và hậu quả tương ứng. Khi sự đồng ý được sử dụng làm cơ sở pháp lý cho việc xử lý dữ liệu cá nhân, bạn có quyền được thông báo về khả năng từ chối sự đồng ý và hậu quả của việc từ chối đó; (G) quyền phản đối và quyền yêu cầu chúng tôi hạn chế xử lý dữ liệu cá nhân của bạn trong một số trường hợp nhất định. Có thể có những trường hợp bạn phản đối hoặc yêu cầu chúng tôi hạn chế xử lý dữ liệu cá nhân của bạn nhưng chúng tôi có quyền hợp pháp để tiếp tục xử lý dữ liệu cá nhân của bạn và / hoặc từ chối yêu cầu đó; (H) quyền yêu cầu chúng tôi cung cấp lịch sử dữ liệu cá nhân của bạn mà chúng tôi đã thu thập; (I) quyền không phải tuân theo quyết định chỉ dựa trên xử lý tự động; và (J) quyền khiếu nại với cơ quan có thẩm quyền nếu bạn nghĩ rằng bất kỳ quyền nào của bạn đã bị chúng tôi vi phạm.

9.2 Để thực hiện bất kỳ quyền hợp pháp nào nêu tại Mục 9.1 (truy cập, chỉnh sửa, rút lại sự đồng ý, yêu cầu hạn chế xử lý hoặc cấp lại/thu hồi Token tra cứu), bạn chỉ cần liên hệ trực tiếp với SmartLogi qua Hotline `1900-6868` hoặc thư điện tử `cskh@smartlogi.vn`. Nhân sự có thẩm quyền sẽ xác minh danh tính người liên hệ trước khi thực hiện yêu cầu nhằm bảo vệ an toàn dữ liệu của bạn.

9.3 Với tư cách là chủ thể dữ liệu, bạn hiểu rằng bạn có nghĩa vụ cung cấp thông tin đầy đủ, trung thực và chính xác, hợp tác trong trường hợp xảy ra vi phạm dữ liệu cá nhân và chịu trách nhiệm bảo vệ dữ liệu cá nhân của mình, bao gồm cả việc hiểu rõ các rủi ro liên quan đến việc chúng tôi xử lý thông tin của bạn. Bạn cũng phải thực hiện các nghĩa vụ khác theo quy định của pháp luật.

### 10. Cookie

Website công khai của SmartLogi chỉ sử dụng các cookie/bộ nhớ phiên kỹ thuật thiết yếu phục vụ bảo mật phiên làm việc và chống gửi biểu mẫu lặp (`Idempotency-Key`); chúng tôi **không** sử dụng cookie theo dõi quảng cáo chéo trang của bên thứ ba đối với khách tra cứu dịch vụ.

### 11. Kết nối của bên thứ ba

11.1 Trong một số trường hợp, theo quyết định của chúng tôi, chúng tôi có thể bao gồm hoặc cung cấp liên kết đến các sản phẩm hoặc dịch vụ của bên thứ ba trên Website công khai hoặc kênh tiếp nhận chính thức của chúng tôi.

11.2 Các trang thông tin điện tử của bên thứ ba này có các Chính Sách Quyền Riêng Tư riêng biệt và độc lập và các điều khoản người dùng mà bạn phải xem xét trước khi sử dụng dịch vụ của họ.

11.3 Chúng tôi không chịu trách nhiệm hoặc trách nhiệm pháp lý đối với nội dung và hoạt động của các trang thông tin điện tử được liên kết của bên thứ ba này hoặc các sản phẩm và dịch vụ của họ.

11.4 Chúng tôi luôn bảo vệ tính toàn vẹn của Website công khai và Cổng vận hành nội bộ của chúng tôi và hoan nghênh bất kỳ phản hồi nào về các liên kết của bên thứ ba này.

### 12. Thay đổi Chính Sách Quyền Riêng Tư của chúng tôi

12.1 Chúng tôi có thể cập nhật Chính Sách Quyền Riêng Tư này theo thời gian để đáp ứng với sự thay đổi phát triển của pháp luật, kỹ thuật hoặc của hoạt động kinh doanh. Khi chúng tôi cập nhật Chính Sách Quyền Riêng Tư, chúng tôi sẽ thực hiện các biện pháp thích hợp để thông báo cho bạn, phù hợp với tầm quan trọng của những thay đổi mà chúng tôi thực hiện. Chúng tôi sẽ nhận được sự đồng ý của bạn đối với bất kỳ thay đổi Chính Sách Quyền Riêng Tư vật chất nào nếu và khi điều này được yêu cầu bởi luật hiện hành. Bạn có thể thấy khi nào Chính Sách Quyền Riêng Tư này được cập nhật lần cuối bằng cách kiểm tra ngày "cập nhật gần nhất" được hiển thị ở đầu Chính Sách Quyền Riêng Tư này.

12.2 Bạn nên xem lại Chính Sách Quyền Riêng Tư này định kỳ. Bằng việc tiếp tục sử dụng trang thông tin điện tử của chúng tôi, Hệ thống Website và Cổng vận hành hoặc Hệ thống và Dịch vụ SmartLogi của chúng tôi, bạn sẽ được coi là đã chấp nhận những thay đổi hoặc cập nhật của Chính Sách Quyền Riêng Tư này. Nếu bạn không đồng ý với những thay đổi hoặc cập nhật đó được thực hiện đối với Chính Sách Quyền Riêng Tư, chúng tôi sẽ không thể cung cấp cho bạn quyền truy cập vào Hệ thống Website và Cổng vận hành của chúng tôi hoặc cung cấp Hệ thống và Dịch vụ SmartLogi của chúng tôi cho bạn.

### 13. Liên hệ với chúng tôi

Mọi nhận xét, câu hỏi, khiếu nại, yêu cầu truy cập/chỉnh sửa dữ liệu cá nhân hoặc yêu cầu thu hồi/cấp lại Token tra cứu, vui lòng liên hệ trực tiếp:
- **Đơn vị phụ trách:** Công ty TNHH Vận Tải & Kho Bãi SmartLogi
- **Địa chỉ kho & văn phòng vận hành:** Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội
- **Hotline hỗ trợ khách hàng:** `1900-6868`
- **Thư điện tử bảo vệ dữ liệu & CSKH:** `cskh@smartlogi.vn`

### 14. Tiếp Thị Trực Tiếp

14.1 Nếu chúng tôi cung cấp Hệ thống và Dịch vụ SmartLogi của chúng tôi hoặc tương tác với bạn trong quá trình tham gia với một công ty hoặc tổ chức kinh doanh, chúng tôi dự định tiếp thị trực tiếp Website công khai và dịch vụ của SmartLogi của chúng tôi cho bạn trong khả năng đó và để sử dụng công ty hoặc tổ chức kinh doanh đó.

14.2 Nếu chúng tôi cung cấp Hệ thống và Dịch vụ SmartLogi của chúng tôi hoặc tương tác với bạn trong khả năng cá nhân của bạn, chúng tôi dự định sử dụng dữ liệu cá nhân của bạn để tiếp thị trực tiếp Website công khai và dịch vụ của SmartLogi của chúng tôi cho bạn.

(A) Loại dữ liệu cá nhân chúng tôi sử dụng cho mục đích tiếp thị trực tiếp là:

(1) tên bạn

(2) địa chỉ thư điện tử của bạn

(3) số điện thoại của bạn

(4) địa chỉ của bạn

(B) Các hoạt động tiếp thị trực tiếp mà chúng tôi tiến hành bằng cách sử dụng dữ liệu cá nhân của bạn là:

(1) bản tin cập nhật dịch vụ của chúng tôi (2) khuyến mãi của Website công khai và dịch vụ của SmartLogi của chúng tôi (3) các cuộc thi hoặc thi đua do chúng tôi tổ chức (4) cập nhật về Website công khai và dịch vụ của SmartLogi của chúng tôi (5) khảo sát về Website công khai và dịch vụ của SmartLogi của chúng tôi (6) lời mời sự kiện (7) lời chúc mừng lễ hội (8) quảng cáo Website công khai và dịch vụ của SmartLogi của chúng tôi (9) chương trình khách hàng thân thiết với quà tặng

14.3 Chúng tôi sẽ không sử dụng các loại dữ liệu cá nhân cho các hoạt động tiếp thị trực tiếp được mô tả trong đoạn ‎14.2 của Chính Sách Quyền Riêng Tư này trừ khi chúng tôi nhận được sự đồng ý của bạn.

14.4 Bạn có thể yêu cầu chúng tôi ngừng sử dụng dữ liệu cá nhân của bạn cho các mục đích tiếp thị trực tiếp bất kỳ lúc nào bằng cách chọn trả lời "hủy đăng ký" nhận bất kỳ thông tin tiếp thị trực tiếp nào từ chúng tôi.

### 15. Phiên Bản Ngôn Ngữ

Chính Sách Quyền Riêng Tư này được ban hành bằng **Tiếng Việt** và là phiên bản chính thức có giá trị áp dụng tại Việt Nam. Mọi phiên bản cập nhật sau này sẽ được quản lý số phiên bản theo quy định `POL-COM-003` (phiên bản mới nhất ở trạng thái `ACTIVE` thay thế phiên bản `SUPERSEDED` trước đó).
