---
doc_code: POL-SAL-001
doc_version: 1.0
doc_type: POL
status: ACTIVE
visibility: INTERNAL
applies_to: SAL-04, SAL-05, SAL-06, BR-03, BR-04, BR-05
srs_adaptation_notes: Chuyển đổi toàn văn 11 chương Điều khoản dịch vụ + Quyền & Nghĩa vụ khách hàng (không rút ngắn), lồng ghép cứng BR-03/04/05, danh mục 15 nhóm hàng cấm, loại bỏ xe máy/hành khách/ví điện tử/tiền tip/nhiều điểm dừng.
---

# POL-SAL-001 — Điều Khoản Sử Dụng Dịch Vụ, Chính Sách Báo Giá & Xác Nhận Đơn

## PHẦN I. QUY TẮC THƯƠNG MẠI & BÁO GIÁ CỐT LÕI (BR-03, BR-04, BR-05)

### 1. Cấu trúc Báo giá và Làm tròn tiền tệ (BR-03)

- Mọi báo giá chính thức (`QUO-YYYY-XXXX`) do nhân viên Kinh doanh (`SAL`) phát hành đều tính bằng **Đồng Việt Nam (VND)**, hiển thị mốc thời gian theo múi giờ **Asia/Ho_Chi_Minh**.

- Mỗi báo giá gồm tối thiểu một dòng phí hợp lệ có `quantity > 0`, `unit_price_vnd >= 0`, và tổng giá trị báo giá dương (`> 0`). Thành tiền từng dòng được làm tròn chính xác đến **đồng nguyên (VND integer)**; tổng báo giá bằng tổng các dòng đã làm tròn.

- Hệ thống quản lý theo giá cuối cùng bằng VND ghi trên báo giá và **chưa tự động tách thuế GTGT hoặc phát hành hóa đơn điện tử** (nghiệp vụ hóa đơn GTGT được bộ phận kế toán thực hiện theo quy trình độc lập ngoài hệ thống).

- Mọi bảng giá công bố trên Website công khai (nếu có) chỉ mang tính **tham khảo**, tuyệt đối không phải báo giá cam kết cho tới khi có Báo giá `SENT` hợp lệ.

### 2. Quản lý Phiên bản & Thời hạn hiệu lực Báo giá (BR-04)

- Tại mỗi thời điểm, mỗi Yêu cầu dịch vụ (`REQ-*`) chỉ có **tối đa 01 báo giá ở trạng thái `SENT`**. Khi phát hành phiên bản mới hơn, hệ thống tự động chuyển phiên bản `SENT` trước đó sang `SUPERSEDED`.

- Ngày hết hiệu lực (`valid_until`) được tính trọn đến **23:59:59 cùng ngày theo giờ `Asia/Ho_Chi_Minh`**. Quá mốc này, báo giá chuyển sang `EXPIRED` và bị chặn chấp thuận tại tầng máy chủ.

- Chỉ báo giá ở trạng thái `DRAFT` mới được chỉnh sửa. Mọi phiên bản đã phát hành (`SENT`, `ACCEPTED`, `REJECTED`, `SUPERSEDED`, `EXPIRED`) đều bất biến; khi cần thay đổi giá hoặc phạm vi phải tạo phiên bản `DRAFT` mới có liên kết bản trước.

### 3. Xác nhận Báo giá và Khởi tạo Đơn dịch vụ (BR-05)

- Nhân viên `SAL` chỉ xác nhận chấp thuận khi báo giá đang `SENT`, còn hiệu lực, hồ sơ Khách hàng đang `ACTIVE`, và đã ghi nhận đầy đủ **bằng chứng khách hàng chấp thuận** (kênh liên hệ `PHONE`/`EMAIL`/`IN_PERSON`, nội dung tóm tắt hoặc tệp chứng từ đính kèm `<= 5MB`) kèm **ngày đến hạn thanh toán**.

- Trong cùng 01 giao dịch nguyên tử (transaction), hệ thống đồng thời chuyển Báo giá → `ACCEPTED`, Yêu cầu → `CONFIRMED`, tạo **duy nhất 01 Đơn dịch vụ (`ORD-*`)** ở trạng thái `CONFIRMED` kèm bản chụp (snapshot) bất biến các điều khoản đã chốt, và khởi tạo hồ sơ vận hành tương ứng (`UNASSIGNED` cho Vận tải/Thuê xe hoặc `WAITING_RECEIPT` cho Kho).

- **Nguyên tắc tách bạch:** Việc xác nhận đơn không tự động phân công xe/tài xế và không tự động nhập kho.

---

## PHẦN II. ĐIỀU KHOẢN & ĐIỀU KIỆN SỬ DỤNG DỊCH VỤ CHUNG

### 1. Dịch Vụ Của Chúng Tôi

1.1 **Công ty TNHH Vận Tải & Kho Bãi SmartLogi** ("SmartLogi") trực tiếp vận hành đội xe vận tải nội địa (1 tấn, 2 tấn, 5 tấn) và kho bãi trung chuyển ngắn hạn tại Long Biên, Hà Nội nhằm cung cấp ba nhóm dịch vụ thương mại cho cá nhân và doanh nghiệp (gọi chung là "Khách hàng" hoặc "Người Dùng"):
- **Dịch vụ Vận tải hàng hóa nội địa (`TRANSPORT`):** vận chuyển hàng hóa nguyên chuyến theo lộ trình cố định **01 điểm lấy hàng và 01 điểm giao hàng** do tài xế thuộc biên chế đội xe SmartLogi thực hiện (không nhận chở hành khách, không hỗ trợ giao nhiều điểm dừng trong cùng một đơn, không thu hộ tiền hàng COD).
- **Dịch vụ Cho thuê xe vận tải tự lái (`RENTAL`):** cho thuê phương tiện vận tải không kèm tài xế theo khung thời gian đặt trước `[bắt đầu, kết thúc)`, quản lý chặt chẽ bằng biên bản bàn giao và biên bản nhận lại xe độc lập.
- **Dịch vụ Kho bãi trung chuyển ngắn hạn (`WAREHOUSE`):** lưu giữ hàng khô tiêu chuẩn ngắn hạn theo lô và từng dòng hàng (`KIEN`/`THUNG`/`PALLET`) tại Kho Long Biên, hỗ trợ nhập nhiều đợt, xuất từng phần và kết nối chuyến vận tải.
1.2 Khách hàng gửi nhu cầu thông qua Website công khai (`PUB-02`) hoặc kênh tiếp nhận trực tiếp/hotline `1900-6868` (`SAL-02`). Hợp đồng cung cấp dịch vụ chỉ hình thành chính thức khi Báo giá (`QUO-*`) được khách hàng chấp thuận hợp lệ và hệ thống xác nhận Đơn dịch vụ (`ORD-*`).
1.3 SmartLogi trực tiếp chịu trách nhiệm tổ chức thực hiện dịch vụ theo đúng phạm vi, lịch cam kết và giới hạn trách nhiệm nêu tại Điều khoản này cùng các Chính sách chuyên ngành (`POL-TRN-001`, `POL-RNT-001`, `POL-WHS-001`).

### 2. Sử dụng Hệ thống Website và Cổng vận hành

Khi sử dụng phần mềm được cung cấp bởi SmartLogi (Sau đây gọi là “Hệ thống Website và Cổng vận hành”), Người Dùng đồng ý rằng:

2.1 Người Dùng được phép truy cập Website công khai của SmartLogi thông qua trình duyệt web hợp chuẩn để tìm hiểu dịch vụ, gửi yêu cầu tư vấn và tra cứu tiến độ hồ sơ bằng Mã hồ sơ và Token tra cứu;

2.2 Người Dùng không được phép thuê, cho thuê, cho thuê lại, phân phối hoặc chuyển nhượng các bản sao của Hệ thống Website và Cổng vận hành hoặc giấy phép để sử dụng Hệ thống Website và Cổng vận hành cho bất kỳ bên thứ ba nào;

2.3 Người Dùng không được thăm dò, quét, hoặc kiểm tra lỗ hổng của Hệ thống SmartLogi hoặc bất kỳ mạng nào được kết nối với Hệ thống SmartLogi và không được vi phạm các biện pháp bảo mật hoặc xác thực trên Hệ thống SmartLogi hoặc bất kỳ mạng nào được kết nối với Hệ thống SmartLogi;

2.4 Người Dùng không được sửa đổi, điều chỉnh, phân tích ngược, chuyển đổi mã, tháo dỡ, chuyển dịch Hệ thống Website và Cổng vận hành, hoặc tạo các sản phẩm phái sinh dựa trên Hệ thống Website và Cổng vận hành;

2.5 Người Dùng không được làm gián đoạn hoạt động bình thường của Hệ thống Website và Cổng vận hành, hoặc sử dụng bất kỳ phương pháp nào để xuất hoặc sửa đổi mã nguồn của Hệ thống Website và Cổng vận hành;

2.6 Người Dùng không được tải lên hoặc cài đặt vào Phần mềm bất kỳ loại vi rút máy tính, sâu máy tính, phần mềm độc hại, hoặc mã độc hại nào;

2.7 Người Dùng chỉ truy cập Website công khai qua các giao thức và trình duyệt tiêu chuẩn, không vượt qua cơ chế giới hạn tần suất (`rate limit`) hoặc kiểm soát bảo mật của hệ thống; và

2.8 ngoài giấy phép sử dụng Hệ thống Website và Cổng vận hành được cấp theo đây, không có giấy phép hoặc quyền nào khác được cấp cho Người Dùng; quyền sở hữu Hệ thống Website và Cổng vận hành cũng như tất cả các quyền khác được bảo lưu cho SmartLogi và các nhà cung cấp của SmartLogi.

### 3. Sử dụng Hệ thống SmartLogi và Hệ thống và Dịch vụ SmartLogi

#### 3.1 Tiếp Nhận Yêu Cầu Dịch Vụ & Bảo Mật Mã Tra Cứu (Không Cần Tạo Tài Khoản)

3.1.1 Khách hàng sử dụng dịch vụ của SmartLogi **không cần đăng ký tài khoản trực tuyến**. Khi gửi yêu cầu trên Website công khai (`PUB-02`), Khách hàng cung cấp chính xác thông tin liên hệ (tên cá nhân/tổ chức, người liên hệ, số điện thoại, email tùy chọn), chi tiết dịch vụ và tích chọn xác nhận đồng thuận Chính sách quyền riêng tư (`POL-COM-001`). Mỗi địa chỉ IP được giới hạn tối đa **5 yêu cầu mới trong 10 phút** (`NFR-12`); việc bấm gửi lặp trong cùng phiên sẽ được chống trùng lặp tự động (`Idempotency-Key`).

3.1.2 Sau khi tiếp nhận yêu cầu hợp lệ (`NEW`), hệ thống cấp **Mã yêu cầu (`REQ-*`)** và **Token tra cứu ngẫu nhiên tối thiểu 128-bit** (hiển thị duy nhất 01 lần). Việc nhận mã yêu cầu **chỉ xác nhận SmartLogi đã tiếp nhận nhu cầu để liên hệ tư vấn**, chưa phải xác nhận giữ xe, nhận hàng hay chốt giá (`POL-PUB-001`).
3.1.3 Khách hàng cam kết mọi thông tin cung cấp trên biểu mẫu yêu cầu và trong quá trình làm rõ với bộ phận Kinh doanh là trung thực, đầy đủ và có hiệu lực pháp lý. SmartLogi có quyền xác minh thông tin khách hàng, tải trọng/tính chất hàng hóa và từ chối cung cấp dịch vụ nếu phát hiện khai báo sai sự thật, hàng hóa vi phạm pháp luật hoặc vượt quá năng lực vận hành.
3.1.4 Khách hàng chịu trách nhiệm về tính chính xác của thông tin người gửi, người nhận, địa chỉ giao nhận và chứng từ nguồn gốc hàng hóa. SmartLogi không chịu trách nhiệm đối với các chậm trễ hoặc tổn thất phát sinh trực tiếp từ việc Khách hàng khai báo sai địa chỉ, sai khối lượng hàng hoặc sai thông tin người nhận.

3.1.5 Khách hàng tự trang bị thiết bị và kết nối mạng phù hợp để truy cập Website công khai và tra cứu tiến độ. Hệ thống áp dụng cơ chế tạm khóa tra cứu 15 phút nếu phát hiện vượt quá **10 lần nhập sai Mã hồ sơ/Token trong 15 phút** trên cùng địa chỉ IP nhằm phòng chống dò mã (`PUB-04`).

3.1.6 Trong khi sử dụng Hệ thống và Dịch vụ SmartLogi, Người Dùng đồng ý rằng:

3.1.6.1 Người Dùng sẽ chỉ truy cập Dịch Vụ bằng các phương tiện được SmartLogi cho phép rõ ràng;

3.1.6.2 Hệ thống SmartLogi và Dịch Vụ được cung cấp sẽ chỉ được sử dụng bởi Người Dùng, cho mục đích cá nhân của Người Dùng và sẽ không được bán lại cho bất kỳ bên thứ ba nào;

3.1.6.3 Khách hàng có trách nhiệm giữ bí mật Token tra cứu công khai, không phát tán cho bên không liên quan; nếu nghi ngờ lộ hoặc mất Token phải báo ngay Hotline `1900-6868` để thu hồi Token cũ và cấp lại Token mới;

3.1.6.4 Không cố tình gửi hàng loạt yêu cầu giả mạo hoặc vượt quá giới hạn tần suất nhằm gây quá tải hệ thống tiếp nhận;

3.1.6.5 Không được chuyển nhượng trái phép đơn dịch vụ đã xác nhận hoặc quyền sử dụng xe thuê tự lái cho bên thứ ba khi chưa có sự đồng thuận bằng văn bản của SmartLogi;

3.1.6.6 Không mạo danh cá nhân hoặc doanh nghiệp khác khi gửi yêu cầu dịch vụ hoặc xác nhận báo giá;

3.1.6.7 Mọi chính sách ưu đãi thương mại (nếu có) chỉ có hiệu lực khi được thể hiện trực tiếp bằng dòng chiết khấu/đơn giá trên Báo giá chính thức (`QUO-*`) đã phát hành;

3.1.6.8 Hệ thống và Dịch vụ SmartLogi không thể được sử dụng cho các mục đích bất hợp pháp, bao gồm nhưng không giới hạn bởi (i) vi phạm Luật Áp Dụng; (ii) lưu trữ hoặc gửi đi bất kỳ tài liệu bất hợp pháp nào; (iii) chia sẻ thông tin cá nhân nhạy cảm của người khác mà không có sự đồng ý của họ; (iv) cố ý gây tổn hại, phiền toái, bất tiện hoặc khó chịu; (v) làm suy giảm hoặc làm tổn hại đến hoạt động bình thường của Hệ thống và Dịch vụ SmartLogi; (vi) thể hiện giọng điệu mạo danh người khác; hoặc (vii) sao chép hoặc phân phối Hệ thống và Dịch vụ SmartLogi mà không có sự cho phép của SmartLogi;

3.1.6.9 Token tra cứu công khai (đối với khách hàng) và thông tin đăng nhập Cổng vận hành (đối với nhân sự nội bộ) phải được bảo mật tuyệt đối;

3.1.6.10 Bằng chứng nhận dạng hoặc các tài liệu khác cần được gửi ngay lập tức nếu SmartLogi yêu cầu;

3.1.6.11 Tuân thủ nghiêm ngặt pháp luật Việt Nam trong suốt quá trình sử dụng dịch vụ; 3.1.6.12 Khách hàng không tự ý thỏa thuận riêng với tài xế đội xe SmartLogi về việc thu thêm tiền ngoài báo giá chốt, thay đổi lộ trình trái phép hoặc vận chuyển hàng ngoài đơn; mọi phát sinh thực tế phải được lập đề nghị phụ phí (`SAL-08`) và phê duyệt minh bạch bởi cấp Quản lý (`MGR`).

3.1.6.13 Người Dùng không được sử dụng bất kỳ "liên kết sâu", "phần mềm trích xuất trang", "rô bốt", "phần mềm gián điệp" hoặc thiết bị tự động, chương trình, thuật toán hoặc phương pháp khác, hoặc bất kỳ quy trình tương tự hoặc tương đương nào, để truy cập, thu thập, sao chép hoặc giám sát bất kỳ phần nào của Hệ thống SmartLogi hoặc bất kỳ nội dung nào, hoặc bằng bất kỳ cách nào sao chép hoặc phá vỡ cấu trúc điều hướng hoặc cách trình bày của Hệ thống SmartLogi hoặc bất kỳ nội dung nào, để lấy hoặc cố gắng lấy bất kỳ vật liệu, tài liệu hoặc thông tin nào thông qua bất kỳ phương tiện nào không được cung cấp một cách có chủ đích thông qua Hệ thống SmartLogi. SmartLogi có quyền ngăn chặn bất kỳ hoạt động nào như vậy;

3.1.6.14 Người Dùng không được thử can thiệp, xâm phạm tính toàn vẹn hoặc bảo mật của hệ thống hoặc giải mã bất kỳ đường truyền nào đến hoặc từ các máy chủ chạy Hệ thống SmartLogi;

3.1.6.15 Người Dùng sẽ không thu thập hoặc thu hoạch bất kỳ thông tin nhận dạng cá nhân nào, bao gồm cả tên tài khoản, từ Hệ thống SmartLogi;

3.1.6.16 Người Dùng sẽ không tham gia vào các hành vi đe dọa, quấy rối, phân biệt đối xử (dựa trên chủng tộc, giới tính, tuổi tác, tình trạng khuyết tật hoặc bất kỳ sự phân loại được bảo vệ nào khác) hoặc bất kỳ hành vi nào khác mà SmartLogi cho là không phù hợp khi sử dụng Hệ thống và Dịch vụ SmartLogi; và

3.1.6.17 Người Dùng đồng ý cấp cho SmartLogi quyền chia sẻ thông tin của Người Dùng và / hoặc thông tin được phép, với bất kỳ bên thứ ba nào theo Chính Sách Quyền Riêng Tư của SmartLogi.

#### 3.2 Quy Tắc Sử Dụng:

3.2.1 Người Dùng đảm bảo rằng Người Dùng là chủ sở hữu hoặc bên được ủy quyền hợp pháp của chủ sở hữu đối với hàng hóa và vật liệu được yêu cầu giao hàng, và Người Dùng được ủy quyền hợp pháp (nếu có) để đặt đơn vận chuyển hàng hóa và cung cấp các hướng dẫn giao hàng.

3.2.2 Người Dùng đảm bảo rằng Người Dùng đồng thuận với việc áp dụng và tính hiệu lực của Điều Khoản này, không chỉ đối với chính Người Dùng mà còn với tư cách (các) đại diện và thay mặt cho chủ sở hữu (nếu có) của hàng hóa và kiện hàng.

3.2.3 Người Dùng hiểu rằng Tài xế đội xe SmartLogi sẽ được điều hướng bởi hướng dẫn của Người Dùng để vận chuyển các kiện hàng đến địa điểm được Người Dùng chỉ định. Người Dùng đồng ý rằng cả Tài xế đội xe SmartLogi và SmartLogi đều không có quyền sở hữu hoặc bất kỳ quyền về tài sản nào đối với kiện hàng mà Người Dùng yêu cầu giao hàng thông qua Hệ thống và Dịch vụ SmartLogi.

3.2.4 Khi tiếp nhận xe/tài xế tại điểm lấy hàng hoặc nhận bàn giao xe tự lái, Khách hàng phối hợp xác minh đúng biển kiểm soát xe, thông tin chuyến/đơn dịch vụ và kiểm tra thực tế hàng hóa/phương tiện theo biên bản.
3.2.5 Khách hàng phải cung cấp hướng dẫn giao nhận đầy đủ, chính xác và khả thi. Nếu khối lượng hoặc kích thước hàng thực tế tại điểm lấy vượt quá tải trọng cho phép của xe đã phân công, Điều phối viên (`DSP`) **không xác nhận nhận hàng (`PICKED_UP`)** mà giữ đơn ở trạng thái `ASSIGNED` để phối hợp đổi phương tiện phù hợp (`TRN-03`). Mọi chi phí phát sinh do chênh lệch thông tin thực tế (chờ bốc xếp vượt giờ miễn phí, hỗ trợ bốc xếp bổ sung, phí cầu đường/bến bãi phát sinh) phải được lập đề nghị phụ phí kèm bằng chứng và được Quản lý (`MGR`) phê duyệt theo `SAL-08`. Khách hàng được khuyến khích chụp hình tình trạng đóng gói kiện hàng trước khi bàn giao để thuận tiện đối chiếu nếu phát sinh sự cố.

3.2.6 Nếu tại điểm nhận hàng, đội xe SmartLogi phát hiện hàng hóa thực tế không khớp mô tả đã chốt, có dấu hiệu là hàng cấm/nguy hiểm hoặc yêu cầu có bản chất chở người trái phạm vi dịch vụ, SmartLogi có quyền từ chối xếp hàng lên xe, lập biên bản sự cố (`TRN-05`) và xử lý chi phí điều xe/hủy chuyến theo thỏa thuận hợp đồng và chính sách `POL-SAL-002`.

3.2.7 Người Dùng đảm bảo rằng Người Dùng tuân thủ tất cả các Luật Áp Dụng và quy định liên quan đến tính chất, điều kiện, đóng gói, việc xử lý, lưu trữ, và vận chuyển hàng hóa và nguyên vật liệu trong các đơn hàng. Người Dùng không được gửi (và Tài xế đội xe SmartLogi có quyền từ chối vận chuyển) bất kỳ vật phẩm nào bị cấm theo quy định pháp luật, vật liệu nguy hiểm hoặc độc hại, chất dễ hỏng và chất phóng xạ. Người Dùng phải chịu trách nhiệm về bất kỳ tổn thất hoặc thiệt hại nào (bao gồm thiệt hại vật chất, doanh thu bị mất, thương tích cá nhân, thiệt hại hoặc tổn thất về tài chính, hoặc bất kỳ tổn thất hoặc thiệt hại nào khác) mà bất kỳ bên nào (bao gồm cả SmartLogi và Tài xế đội xe SmartLogi) phải gánh chịu do Người Dùng vi phạm các Điều Khoản này.

3.2.12 Các loại kiện hàng bị cấm vận chuyển theo quy định của Pháp Luật Việt Nam hoặc các quy định khác Tài xế đội xe SmartLogi có thể từ chối vận chuyển, bao gồm nhưng không giới hạn:

Bất cứ loại tiền nào

Chất gây nghiện, tiền chất gây nghiện, chất kích thích hệ thần kinh.

Vũ khí, đạn dược, thiết bị kỹ thuật quân sự (ví dụ nhưng không giới hạn trong súng, dao, kiếm, kéo, huy hiệu,…)

Vật liệu dễ nổ, chất dễ cháy, nguy hiểm, mất vệ sinh, có hại cho môi trường.

Các loại hóa chất cấm, tiền chất của các loại hóa chất đó.

Các loại hàng hóa, tài liệu vi phạm quy định của Nhà Nước về hàng hóa cấm gửi, xuất khẩu.

Động vật sống hoặc xác động vật.

Hàng hóa / bưu kiện khác được xác nhận tại thời điểm bán hoặc vận chuyển.

Hàng hóa có thể gây nguy hiểm cho nhân viên vận hành / người vận chuyển, phương tiện giao thông và các loại khác.

Các loại vật phẩm, hàng hóa Nhà Nước cấm lưu thông, buôn bán, xuất khẩu, nhập khẩu (bao gồm nhưng không giới hạn trong khiêu dâm, lật đổ, mê tín dị đoan,…).

Đồ chơi nguy hiểm, đồ chơi có tác dụng giáo dục nhân cách, sức khỏe trẻ em hoặc an ninh, trật tự, an toàn xã hội (kể cả chương trình trò chơi điện tử).

Các loại thuốc chữa bệnh cho người, vắc xin, sinh phẩm y tế, mỹ phẩm, hóa chất, thuốc trừ sâu, sản phẩm tiệt trùng gia đình và y tế chưa được phép sử dụng tại Việt Nam.

Các loại vật phẩm có chất lượng cao như kim loại quý (bao gồm nhưng không giới hạn trong vàng, bạc, bạch kim,…), đá quý hoặc các sản phẩm khác được sản xuất từ ​​kim loại quý, đá quý, v.v..

Thuốc lá điếu, xì gà và các dạng thuốc lá điếu nhập lậu vào Việt Nam.

Thư tín theo quy định của Luật Áp Dụng, bản gốc của tài liệu điện tử, bản vẽ, tài liệu, hồ sơ hoặc hóa đơn không được sao chép, ghi lại hoặc lưu trữ.

3.2.13 Nhân sự vận hành đội xe SmartLogi không tự ý mở kiện hàng đã niêm phong nguyên vẹn của Khách hàng nếu không có sự đồng kiểm chứng kiến của Khách hàng hoặc yêu cầu kiểm tra hợp pháp của cơ quan nhà nước có thẩm quyền. Khách hàng chịu trách nhiệm pháp lý hoàn toàn về tính hợp pháp của nội dung hàng hóa bên trong kiện hàng đã niêm phong.

3.2.14 Người Dùng phải đảm bảo rằng các kiện hàng được đóng gói theo phương pháp nhằm tránh trường hợp kiện hàng bị hư hỏng trong quá trình vận chuyển, trường hợp bất kỳ phần nào của kiện hàng có thể bị tháo rời khỏi vỏ, trường hợp bao gói hoặc thùng chứa bị rách hoặc vỡ, trường hợp niêm phong bị vỡ, hoặc trường hợp hai bề mặt kết dính với nhau bị tách ra.

3.2.15 Người Dùng đảm bảo rằng các kiện hàng được đóng gói đúng cách để tránh bị hư hỏng trong quá trình vận chuyển, và đặc biệt, trong trường hợp kiện hàng có tính chất dễ vỡ hoặc dễ bị hư hỏng khi gập lại (bao gồm những không giới hạn pin năng lượng mặt trời, bánh kem, hoa tươi, cây kiểng, các mặt hàng gốm sứ, các loại màn hình TV, máy tính, thùng/chai chứa chất lỏng...), kiện hàng đó sẽ được đóng gói trong một bao hoặc thùng chứa có đủ độ bền và độ chắc chắn, và phải được bao bọc hoặc bao quanh bởi vật liệu bảo vệ thích hợp, và bên trong bao hoặc thùng chứa đó cũng phải chứa các vật liệu bảo vệ thích hợp, sao cho kiện hàng không bị biến dạng, được bảo vệ chống lại thiệt hại bất kỳ do lực, áp lực, hoặc va đập mà các mặt hàng vận chuyển thường phải chịu trong quá trình vận chuyển; đồng thời, các kiện hàng dễ vỡ đó phải có các ký hiệu cụ thể chỉ ra rằng bên trong chứa các mặt hàng dễ vỡ, và phải được hiển thị trên mặt của hộp, bao gói, hoặc thùng chứa, và ký hiệu phải ở vị trí phía trên địa chỉ của người nhận.

3.2.16 SmartLogi chỉ khai thác xe tải thùng kín/thùng bạt chở hàng khô tiêu chuẩn và **không** cung cấp phương tiện vận tải đông lạnh hay kho lạnh kiểm soát nhiệt độ. Công ty không nhận vận chuyển hoặc lưu giữ hàng hóa yêu cầu bảo quản nhiệt độ đặc biệt, hàng nguy hiểm hay chất dễ hỏng; đối với hàng hóa giá trị cao, Khách hàng nên chủ động mua bảo hiểm hàng hóa bổ sung theo nhu cầu thương mại.

3.2.17 Khách hàng có nghĩa vụ bảo đảm thông tin người nhận chính xác và có người túc trực tại điểm giao theo khung giờ đã hẹn. Trường hợp người nhận không có mặt hoặc không liên lạc được sau tối thiểu 03 cuộc gọi trong 15 phút, tài xế báo ngay cho Điều phối viên (`DSP`) để liên hệ Khách hàng xử lý và ghi nhận bản ghi sự cố (`TRN-05`). Nếu không thể giao hàng và Khách hàng yêu cầu lưu giữ tạm thời, hàng hóa có thể được chuyển về **Kho trung chuyển SmartLogi (Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội)**; mọi chi phí vận chuyển quay đầu, lưu kho phát sinh hoặc chuyến giao lại sẽ được lập đề nghị phụ phí (`SAL-08`) hoặc lập đơn dịch vụ mới theo thỏa thuận giữa hai bên.

3.2.18 Tài xế đội xe SmartLogi thực hiện giao nhận tại thùng/đuôi xe theo phạm vi ghi rõ trên Báo giá chốt. Dịch vụ bốc xếp tận nơi, bốc xếp lên tầng hoặc bố trí phụ xe hỗ trợ chỉ được thực hiện khi đã bao gồm trong Báo giá hoặc đã được lập đề nghị phụ phí phát sinh kèm bằng chứng và được Quản lý (`MGR`) phê duyệt theo quy định tại `POL-TRN-001` và `POL-SAL-002`.

3.2.19 SmartLogi không chịu trách nhiệm cho bất kỳ thiệt hại, mất mát hoặc chậm trễ nào phát sinh do điều kiện thời tiết bất lợi trong quá trình vận chuyển. Người dùng nên thực hiện các biện pháp phòng ngừa thích hợp để bảo vệ hàng hóa của mình khỏi hư hỏng do thời tiết, bao gồm nhưng không giới hạn ở việc bảo vệ hàng hóa bằng bạt hoặc lớp phủ chống thấm nước. Người dùng có trách nhiệm bảo đảm rằng hàng hóa của Người Dùng có trách nhiệm đảm bảo rằng hàng hóa của họ được đóng gói và bảo vệ đầy đủ để chịu được điều kiện khắc nghiệt của quá trình vận chuyển. SmartLogi sẽ không chịu trách nhiệm về bất kỳ thiệt hại nào do đóng gói không đúng quy cách hoặc bảo vệ hàng hóa không tốt.

3.2.20 Để bảo đảm an toàn giao thông đường bộ và tuân thủ Luật Giao thông đường bộ Việt Nam, tài xế đội xe SmartLogi có quyền nghỉ tối thiểu 15 phút sau mỗi 04 giờ lái xe liên tục trên các tuyến liên tỉnh đường dài.

3.2.21 SmartLogi có quyền tạm ngừng hoặc từ chối tiếp tục cung cấp dịch vụ nếu Khách hàng vi phạm nghiêm trọng các quy định về hàng cấm, an toàn giao thông, gian lận chứng từ hoặc các điều khoản pháp lý bắt buộc của Việt Nam.

#### 3.3 Liên Lạc

Khi gửi yêu cầu dịch vụ trên Website công khai hoặc qua kênh nội bộ, Khách hàng đồng ý để SmartLogi liên hệ qua số điện thoại và/hoặc thư điện tử đã cung cấp nhằm mục đích tư vấn, gửi báo giá PDF, xác nhận lịch điều phối, thông báo sự cố phát sinh và đối chiếu thanh toán đơn dịch vụ.

#### 3.4 Báo Giá Chính Thức và Chính Sách Thương Mại

3.4.1 Mọi mức giá, chiết khấu hoặc điều kiện ưu đãi áp dụng cho từng đơn hàng chỉ có giá trị pháp lý khi được thể hiện rõ ràng trên Báo giá chính thức (`QUO-*`) còn hiệu lực (`valid_until` đến `23:59:59 Asia/Ho_Chi_Minh`) do nhân viên Kinh doanh (`SAL`) phát hành. Hệ thống không phát hành mã voucher/coupon tự động trên ứng dụng.

#### 3.5 Tương Tác Với Bên Thứ Ba Khác

3.5.1 Trong khi sử dụng hoặc truy cập Hệ thống SmartLogi, Người Dùng có thể sẽ tương tác, mua hàng hóa và/hoặc dịch vụ từ bên thứ ba, hoặc tham gia vào các chương trình khuyến mãi của bên thứ ba, bên quảng cáo hoặc nhà tài trợ thể hiện hàng hóa và/hoặc dịch vụ trên Hệ thống SmartLogi. Bất kỳ hoạt động nào như vậy,và bất kỳ điều khoản, điều kiện, bảo hành, hoặc tuyên bố nào liên quan đến hoạt động đó chỉ là mối quan hệ song phương giữa Người Dùng và bên thứ ba liên quan. SmartLogi và những bên liên kết của SmartLogi sẽ không có trách nhiệm pháp lý, nghĩa vụ hoặc trách nhiệm nào khác đối với bất kỳ tương tác, giao dịch, hoặc khuyến mại nào giữa Người Dùng và bên thứ ba. SmartLogi được miễn trừ mọi trách nhiệm và nghĩa vụ phát sinh từ bất kỳ thỏa thuận nào giữa Người Dùng và những bên thứ ba theo điều khoản này.

3.5.2 SmartLogi có thể cung cấp phần mềm và dịch vụ của bên thứ ba cho Người Dùng thông qua Hệ thống Website và Cổng vận hành như một tiện ích. Phần mềm, dịch vụ và hệ thống website của bên thứ ba không phải là Dịch vụ và Hệ thống Website và Cổng vận hành như được định nghĩa trong các Điều khoản này và việc sử dụng phần mềm và dịch vụ của bên thứ ba đó hoàn toàn là thỏa thuận giữa Người Dùng và bên thứ ba. Bằng cách sử dụng Hệ thống Website và Cổng vận hành, Dịch vụ của chúng tôi và các phần mềm, dịch vụ của bên thứ ba này, Người Dùng sẽ chịu trách nhiệm tuân thủ tất cả các điều khoản và điều kiện áp dụng của bên thứ ba. SmartLogi không có trách nhiệm hoặc nghĩa vụ nào phát sinh từ bất kỳ thỏa thuận nào giữa Người Dùng và các nhà cung cấp bên thứ ba đó.

### 4. Thanh Toán, Công Nợ và Đối Chiếu (BR-06, BR-13, BR-14)

4.1 Việc tra cứu thông tin và gửi yêu cầu tư vấn trên Website công khai là hoàn toàn miễn phí. 4.2 Đối với các đơn dịch vụ đã xác nhận (`ORD-*`), Khách hàng hiểu và đồng ý với các nguyên tắc tài chính sau:

4.2.1 **Công thức Tổng phải thu (`BR-13`):** Đối với đơn chưa hủy, `Tổng phải thu = Giá báo giá đã chốt + Tổng các khoản phụ phí ở trạng thái APPROVED`. Phụ phí đang chờ duyệt (`PENDING`) hoặc bị từ chối (`REJECTED`) không được cộng vào công nợ của khách hàng.

4.2.2 **Độc lập giữa Vận hành và Thanh toán (`BR-06`):** Thời hạn thanh toán được ghi rõ tại trường `Ngày đến hạn thanh toán` khi xác nhận đơn. Khách hàng có thể thanh toán một lần hoặc thành nhiều đợt theo thỏa thuận thương mại. Trạng thái hoàn tất vận hành (`COMPLETED`) và trạng thái thanh toán (`UNPAID`/`PARTIALLY_PAID`/`PAID`) được theo dõi độc lập.

4.2.3 **Hủy đơn và Đảo giao dịch nhập sai (`BR-14`, `BR-15`):** Đơn dịch vụ chỉ được hủy khi chưa bắt đầu thực hiện, tổng tiền đã thu hiệu lực bằng `0` và không còn phụ phí `PENDING`/`APPROVED`, do Quản lý (`MGR`) xác nhận kèm lý do; khi đó khoản phải thu hiệu lực trở về `0` (`NOT_APPLICABLE`). Trường hợp bộ phận Tài chính (`FIN`) nhập sai bản ghi thu tiền, hệ thống chỉ cho phép lập bản ghi **đảo toàn phần** kèm lý do (tối đa 01 lần cho mỗi khoản thu gốc) nhằm đính chính sổ theo dõi nội bộ, không phải lệnh hoàn tiền ngân hàng tự động.

4.2.4 Toàn bộ khoản phí được tính bằng **Đồng Việt Nam (VND)** làm tròn đến đồng nguyên. Việc xuất hóa đơn GTGT và kê khai thuế (nếu khách hàng yêu cầu) được thực hiện theo quy trình kế toán – hóa đơn riêng của công ty ngoài hệ thống vận hành.

4.2.5 Mọi khoản phụ phí phát sinh (chờ bốc xếp quá giờ, bốc xếp bổ sung, phí cầu đường/bến bãi ngoài báo giá, trả xe thuê muộn hoặc hư hỏng xe) đều phải có đề nghị rõ ràng kèm bằng chứng và chỉ có hiệu lực thu khi Quản lý (`MGR`) phê duyệt (`APPROVED`).

4.2.6 Sau khi đơn dịch vụ đã xác nhận (`CONFIRMED`), SmartLogi không tự ý sửa đổi giá báo giá gốc đã chốt.

4.2.7 Việc cung cấp phương tiện hoặc diện tích kho phụ thuộc vào khả năng sẵn sàng thực tế trên bảng lịch dùng chung tại thời điểm xác nhận đơn. Nếu không thể đáp ứng yêu cầu, nhân viên `SAL` sẽ thông báo kịp thời qua điện thoại hoặc email cho Khách hàng.

4.2.8 Hệ thống theo dõi thanh toán **không** ghi nhận khoản đặt cọc, tạm ứng trước khi có đơn hay số dư thu thừa (hệ thống chặn ghi nhận thu vượt số còn phải thu). Mọi khoản đặt cọc thương mại (nếu hợp đồng riêng có quy định) được quản lý bằng chứng từ kế toán ngoài hệ thống.

4.2.9 Yêu cầu hủy đơn trước khi thực hiện phải được gửi qua bộ phận Kinh doanh (`SAL`) để Quản lý (`MGR`) xem xét và xác nhận theo đúng điều kiện của `POL-SAL-002` và `BR-15`.

4.2.10 Khi khoản thanh toán được bộ phận Tài chính (`FIN`) đối chiếu và ghi nhận thành công (`POSTED`), Khách hàng có thể yêu cầu phiếu xác nhận thu/đối chiếu công nợ từ công ty.

4.3 Khách hàng thực hiện thanh toán qua hai phương thức hợp lệ sau (hệ thống không tích hợp cổng thanh toán trực tuyến hay ví điện tử tự động):

4.3.1 Thanh Toán bằng Tiền Mặt:

Thanh toán trực tiếp bằng tiền mặt (VND) tại văn phòng công ty hoặc cho nhân sự được ủy quyền thu có phiếu thu/chứng từ đối chiếu hợp lệ để bộ phận Tài chính (`FIN`) ghi nhận vào hệ thống (`CASH`).

4.3.2 Thanh Toán bằng Chuyển Khoản Ngân Hàng (`BANK_TRANSFER`):

Chuyển khoản trực tiếp vào tài khoản ngân hàng chính thức của Công ty TNHH Vận Tải & Kho Bãi SmartLogi ghi trên Báo giá (`QUO-*`), ghi rõ Mã đơn dịch vụ (`ORD-*`) trong nội dung chuyển khoản. Bộ phận Tài chính (`FIN`) sẽ đối chiếu sao kê ngân hàng và ghi nhận thủ công kèm **Mã tham chiếu giao dịch ngân hàng** duy nhất trên hệ thống.

### 5. Quyền Sở Hữu Trí Tuệ

5.1 Chỉ có SmartLogi (và các bên được SmartLogi ủy quyền và cấp phép) có quyền sở hữu mọi quyền và lợi ích, bao gồm tất cả quyền sở hữu trí tuệ liên quan, trong, và đối với Hệ thống SmartLogi và Hệ thống và Dịch vụ SmartLogi. Các Điều Khoản này không cấu thành một giao dịch mua bán và SmartLogi không chuyển nhượng cho Người Dùng bất kỳ quyền nào trong hoặc liên quan đến Hệ thống SmartLogi và Hệ thống và Dịch vụ SmartLogi, hoặc bất kỳ quyền sở hữu trí tuệ nào thuộc sở hữu của SmartLogi. Tên công ty, các lô-gô và tên sản phẩm được liên kết với Hệ thống SmartLogi và Hệ thống và Dịch vụ SmartLogi là các nhãn hiệu và/hoặc tài sản trí tuệ của SmartLogi hoặc các bên thứ ba, và không có quyền hoặc giấy phép nào được cấp cho Người Dùng sử dụng chúng. Người Dùng đồng ý rằng Người Dùng sẽ không loại bỏ, thay đổi hoặc che giấu bất kỳ bản quyền, nhãn hiệu, nhãn dịch vụ hoặc các thông báo về quyền sở hữu nào được tích hợp trong hoặc đi kèm với Hệ thống SmartLogi và Hệ thống và Dịch vụ SmartLogi. 5.2 Bằng việc cung cấp và/hoặc xuất bản nội dung, thông tin hoặc tài liệu (“Nội Dung Người Dùng Cung Cấp”) cho SmartLogi, Người Dùng cấp cho SmartLogi giấy phép toàn cầu, vĩnh viễn, có thể chuyển nhượng, miễn phí bản quyền, có quyền cấp phép lại, sử dụng, sao chép, sửa đổi, tạo các sản phẩm phái sinh, phân phối, trưng bày, sử dụng và khai thác công khai theo bất kỳ cách nào đối với Nội Dung Người Dùng Cung Cấp đó ở tất cả các định dạng và kênh phân phối hiện đã được biết đến hoặc được tạo ra sau này, mà không cần thông báo thêm hoặc nhận được sự đồng ý từ Người Dùng, và Người Dùng sẽ không yêu cầu SmartLogi thanh toán cho Người Dùng hoặc bất kỳ cá nhân hoặc tổ chức nào khác. 5.3 Người Dùng công nhận rằng SmartLogi chỉ đóng vai trò một kênh thụ động để phân phối Nội Dung Người Dùng Cung Cấp và không chịu trách nhiệm hoặc trách nhiệm pháp lý đối với Người Dùng hoặc bất kỳ bên thứ ba nào về nội dung hoặc tính chính xác của Nội Dung Người Dùng. SmartLogi sẽ không liên tục theo dõi Nội Dung Người Dùng Cung Cấp được xuất bản bởi Người Dùng hoặc kiểm duyệt giữa những người dùng và SmartLogi sẽ không có nghĩa vụ phải làm như vậy. Ngoài những điều đã nói ở trên, Người Dùng công nhận và đồng ý rằng mọi nhận xét, ý kiến, đóng góp, đề xuất và thông tin khác được thể hiện hoặc bao gồm trong Nội Dung Người Dùng Cung Cấp không nhất thiết đại diện cho nhận xét, ý kiến của SmartLogi. 5.4 Bất kỳ việc sử dụng nào của Người Dùng đối với Nội Dung Người Dùng Cung Cấp hoàn toàn do Người Dùng tự chịu rủi ro. Người Dùng tuyên bố và đảm bảo rằng bất kỳ Nội Dung Người Dùng Cung Cấp nào được đăng tải và truyền tải bởi Người Dùng đều là nội dung gốc của Người Dùng mà không phải là sản phẩm của việc sao chép hay đạo nhái tác phẩm của bất kỳ bên thứ ba nào hoặc vi phạm bất kỳ quyền sở hữu trí tuệ, quyền riêng tư hoặc quyền cá nhân nào của bên thứ ba và không chứa bất kỳ nội dung phỉ báng hoặc những tuyên bố chê bai nào. Thêm nữa, Người Dùng cam kết và đảm bảo rằng Người Dùng có đủ điều kiện để ủy quyền hoặc sử dụng hoặc công bố theo quy định tại khoản này. 5.5 Người Dùng đồng ý bồi thường và giữ cho SmartLogi, các bên liên kết và người cấp phép của SmartLogi được bồi thường tất cả các chi phí, phí tổn, thiệt hại, tổn thất và trách nhiệm pháp lý mà SmartLogi hoặc các công ty liên kết của SmartLogi phải chịu hoặc phải gánh chịu liên quan đến bất kỳ Nội Dung Người Dùng Cung Cấp nào được đăng hoặc truyền tải bởi Người Dùng hoặc việc sử dụng khác của Người Dùng đối với Website công khai và dịch vụ của SmartLogi. 5.6 SmartLogi bảo lưu quyền quyết định chặn hoặc loại bỏ (toàn bộ hoặc một phần) bất kỳ Nội Dung Người Dùng Cung Cấp nào đã đăng hoặc truyền tải bởi Người Dùng và nội dung mà SmartLogi cho rằng không phù hợp với Điều Khoản này (bao gồm các tài liệu vi phạm hoặc có thể vi phạm quyền sở hữu trí tuệ, quyền riêng tư hoặc quyền cá nhân của bên thứ ba), với Nguyên Tắc Cộng Đồng SmartLogi, với Luật Áp Dụng, hoặc không thể chấp nhận được đối với chúng tôi. 5.7 SmartLogi tôn trọng các quyền của Người Dùng đối với ý tưởng của Người Dùng, vui lòng không gửi bất kỳ ý tưởng, thông tin hoặc đề xuất bí mật nào dưới bất kỳ hình thức nào cho SmartLogi hoặc bất kỳ bên liên kết nào của SmartLogi. Đối với bất kỳ ý tưởng, thông tin hoặc đề xuất nào được Người Dùng gửi, bất kể thông điệp của Người Dùng liên quan đến nội dung được gửi của Người Dùng là gì, Người Dùng hiểu rằng nội dung được gửi của Người Dùng là tự nguyện và các điều khoản sau sẽ áp dụng cho nội dung được gửi của Người Dùng: (i) Việc gửi của Người Dùng và nội dung của ý tưởng, thông tin, hoặc đề xuất bí mật sẽ tự động trở thành tài sản của SmartLogi, mà không phát sinh bất kỳ khoản thanh toán nào cho Người Dùng; (ii) SmartLogi không có nghĩa vụ xem xét các nội dung được gửi của Người Dùng; (iii) SmartLogi có thể thực hiện và phân phối bất kỳ phần nào trong các nội dung được gửi bởi cho bất kỳ mục đích nào theo bất kỳ cách nào, mà không phải trả bất kỳ khoản thanh toán nào cho Người Dùng; và (iv) SmartLogi không có nghĩa vụ giữ bí mật các nội dung được gửi bởi Người Dùng. 5.8 Người Dùng có thể sử dụng thông tin trên Hệ thống SmartLogi do SmartLogi cung cấp cho Người Dùng, với điều kiện Người Dùng:

5.8.1 không xóa bất kỳ ngôn từ nào mang tính thông báo độc quyền và không sửa đổi bất kỳ thông tin nào trong tài liệu, thông tin được SmartLogi cung cấp và bản sao của chúng;

5.8.2 chỉ sử dụng thông tin đó cho mục đích thông tin cá nhân của Người Dùng, phi thương mại và không sao chép hoặc đăng thông tin đó trên bất kỳ máy tính nối mạng nào hoặc phát trên bất kỳ phương tiện truyền thông nào; và

5.8.3 không đưa ra bất kỳ tuyên bố hoặc bảo đảm bổ sung nào liên quan đến thông tin đó.

5.9 Điều khoản này không cấu thành một cuộc mua bán và không chuyển tải cho Người Dùng bất kỳ quyền sở hữu nào trong hoặc liên quan đến trang thông tin điện tử, Hệ thống Website và Cổng vận hành hoặc Hệ thống và Dịch vụ SmartLogi hoặc bất kỳ quyền sở hữu trí tuệ nào thuộc sở hữu của SmartLogi.

### 6. Tuyên Bố Miễn Trừ

6.1 Các Hệ thống và Dịch vụ SmartLogi được cung cấp "nguyên trạng" và “sẵn có". SmartLogi không đưa ra tuyên bố, cam đoan hoặc bảo đảm về độ tin cậy, kịp thời, chất lượng, tính phù hợp hoặc tính khả dụng của Dịch Vụ Giao Hàng hoặc bất kỳ dịch vụ nào được yêu cầu thông qua việc sử dụng Hệ thống và Dịch vụ SmartLogi, và sẽ không đưa ra tuyên bố, cam đoan, hoặc bảo đảm rằng Hệ thống và Dịch vụ SmartLogi sẽ không bị gián đoạn hoặc không có lỗi.

6.2 Khách hàng tự chịu trách nhiệm đối với tính hợp pháp của hàng hóa, quy cách đóng gói và các thông tin khai báo trong hồ sơ yêu cầu dịch vụ. SmartLogi thực hiện dịch vụ với sự cẩn trọng nghề nghiệp cao nhất theo đúng quy chuẩn kỹ thuật vận tải và kho bãi hiện hành.

6.3 Mọi tài xế thực hiện chuyến vận tải và nhân viên vận hành kho đều là nhân sự thuộc sự quản lý của SmartLogi; tuy nhiên, công ty không chịu trách nhiệm đối với các thỏa thuận cá nhân bên ngoài phạm vi đơn dịch vụ được Khách hàng tự giao dịch riêng không qua hệ thống.

6.4 SmartLogi không kiểm soát, xác nhận hoặc chịu trách nhiệm đối với bất kỳ Nội Dung Người Dùng Cung Cấp hoặc nội dung của bên thứ ba có sẵn trên Hệ thống SmartLogi hoặc được liên kết tới Hệ thống và Dịch vụ SmartLogi. SmartLogi không thể, không tuyên bố, và không đảm bảo rằng các Hệ thống và Dịch vụ SmartLogi hoặc máy chủ không có vi rút hoặc các thành phần có hại khác.

6.5 SmartLogi không quản lý và không chịu trách nhiệm đối với bất kỳ thỏa thuận, giao dịch phát sinh ngoài phạm vi Đơn dịch vụ (`ORD-*`) hoặc ngoài quy trình báo giá/phê duyệt phụ phí chính thức của công ty.

### 7. Giới Hạn Trách Nhiệm

7.1 Dịch Vụ Giao Hàng:

7.1.1 SmartLogi không chịu trách nhiệm và sẽ không có trách nhiệm về:

7.1.1.1 hư hỏng / khuyết tật / thay đổi vật phẩm / tài sản so với tình trạng ban đầu do Người Dùng đóng gói không đạt tiêu chuẩn;

7.1.1.2 vật phẩm / tài sản đã bị hư hỏng / khuyết tật / thay đổi trước khi bắt đầu vận chuyển;

7.1.1.3 các sự kiện bất khả kháng theo quy định của Bộ luật Dân sự Việt Nam (thiên tai, bão lũ, hỏa hoạn ngoài tầm kiểm soát, phong tỏa giao thông hoặc lệnh cấm đột xuất của cơ quan nhà nước);

7.1.1.4 bất kỳ đơn đặt hàng nào không được chấp nhận;

7.1.1.5 bất kỳ thiệt hại nào do việc sử dụng hoặc không thể sử dụng Hệ thống và Dịch vụ SmartLogi, bao gồm các thiệt hại do sử dụng sai Hệ thống và Dịch vụ SmartLogi, không lựa chọn dịch vụ bổ sung phù hợp, lỗi trong số trung tâm cuộc gọi, sự cố mạng, phần mềm độc hại, vi rút hoặc bất kỳ sự không chính xác hoặc không đầy đủ nào;

7.1.1.6 tính phù hợp của thông tin và các cuộc trao đổi qua điện thoại di động, hoặc thư điện tử, hoặc bất kỳ phương tiện liên lạc nào khác. Người Dùng cần báo cáo ngay những sai phạm, nếu có, của thông tin gửi cho Người Dùng liên quan đến việc xác nhận đặt hàng;

7.1.1.7 bất kỳ thiệt hại trực tiếp, thiệt hại gián tiếp, phạt vi phạm, thiệt hại ngẫu nhiên, thiệt hại đặc biệt, hoặc bất kỳ hậu quả nào bao gồm cả lợi ích và thất thoát, theo hợp đồng hoặc ngoài hợp đồng, sơ suất, trách nhiệm nghiêm ngặt, trách nhiệm sản phẩm hoặc tương tự, kể cả khi SmartLogi đã được thông báo về khả năng xảy ra; trừ trường hợp Luật Áp Dụng quy định khác, và

7.1.1.8 bất kỳ đồ vật bị thất lạc nào trong quá trình sử dụng Dịch Vụ mà không phải do lỗi của SmartLogi, SmartLogi sẽ cố gắng tìm các đồ vật đó trên cơ sở "nỗ lực cao nhất" theo quy định pháp luật, nhưng không chịu trách nhiệm về bất kỳ mất mát hoặc hư hỏng nào của các đồ vật đó.

7.1.1.9 hư hỏng hoặc từ chối vận chuyển phát sinh do hàng hóa vượt quá tải trọng cho phép của phương tiện đã đặt (xe Van 1 tấn `1.000 kg`, xe tải 2 tấn `2.000 kg`, xe tải 5 tấn `5.000 kg`) hoặc vượt kích thước thùng xe tiêu chuẩn mà Khách hàng khai báo sai lệch so với thực tế;

7.1.1.10 trường hợp hàng hóa bị cơ quan Quản lý Thị trường hoặc cơ quan công an tạm giữ, tịch thu do thiếu hóa đơn, chứng từ chứng minh nguồn gốc xuất xứ hợp pháp của hàng hóa;

7.1.1.11 thiệt hại đối với hàng hóa được Khách hàng thỏa thuận vận chuyển riêng với cá nhân bên ngoài phạm vi Đơn dịch vụ (`ORD-*`) của SmartLogi; và

7.1.1.12 thiệt hại phát sinh đối với hàng hóa dễ hỏng cần kiểm soát nhiệt độ lạnh/mát mà Khách hàng cố tình gửi trái với phạm vi dịch vụ hàng khô của công ty.

7.1.2 Người Dùng thừa nhận và đồng ý rằng việc truy cập và sử dụng Hệ thống SmartLogi cũng như quản lý cung ứng (procurement) bất kỳ dịch vụ vận tải, logistic và hoặc dịch vụ giao hàng do Người Dùng tự chịu rủi ro, và SmartLogi sẽ không chịu trách nhiệm cho bất kỳ hàng hóa nào bị mất, bị đánh cắp, hư hỏng hoặc phá hủy. Người Dùng đồng ý rằng nếu Người Dùng muốn bảo hiểm hàng hóa của mình, Người Dùng sẽ mua bảo hiểm của riêng mình.

7.1.3 SmartLogi khuyến cáo Khách hàng khai báo trung thực giá trị và đặc tính hàng hóa khi gửi yêu cầu báo giá. Đối với hàng hóa có giá trị thương mại lớn, hai bên có thể ký phụ lục thỏa thuận mức trách nhiệm bảo hiểm bổ sung trước khi xác nhận đơn.

7.1.4 Trong trường hợp xảy ra mất mát hoặc hư hỏng hàng hóa được xác định do lỗi trực tiếp trong quá trình vận chuyển hoặc lưu kho của SmartLogi (không thuộc các trường hợp miễn trừ tại Mục 7.1.1 và không có thỏa thuận bảo hiểm riêng), mức bồi thường tối đa được xác định theo quy định của Luật Thương mại Việt Nam và hợp đồng dịch vụ đã ký (tối đa không vượt quá bốn (04) lần cước phí của phần hàng hóa bị thiệt hại hoặc theo giá trị chứng minh hợp lệ bằng hóa đơn GTGT tùy theo thỏa thuận trong báo giá/hợp đồng).

7.1.5 Quy trình và chính sách bồi thường đối với Dịch Vụ Giao Hàng được thực hiện Điều Khoản này và theo Chính sách bảo vệ hàng hóa của SmartLogi.

7.3 Trong trường hợp SmartLogi đã nỗ lực giải quyết khiếu nại, tranh chấp nhưng sự việc vượt quá khả năng và thẩm quyền, SmartLogi sẽ yêu cầu Người Dùng báo cáo vụ việc tới các cơ quan chức năng có thẩm quyền để cùng giải quyết theo quy định của pháp luật.

7.4 SmartLogi có thể yêu cầu Người Dùng cung cấp các thông tin, bằng chứng liên quan đến giao dịch, sản phẩm (đoạn ghi hình, hình ảnh, hóa đơn VAT...) để xác minh, làm rõ vụ việc và có hướng xử lý thích hợp khi có khiếu nại, tranh chấp. Việc không thể cung cấp các bằng chứng liên quan có thể dẫn đến tình huống kéo dài thời gian xử lý khiếu nại và ảnh hưởng đến kết quả, không đạt được như mong đợi từ phía Người Dùng.

### 8. Bồi Thường

8.1 Bằng việc chấp nhận Điều Khoản này và sử dụng Hệ thống và Dịch vụ SmartLogi, Người Dùng đồng ý rằng Người Dùng sẽ bảo vệ, bồi thường và đảm bảo cho SmartLogi, các bên liên kết, người cấp phép của SmartLogi, và các cán bộ, giám đốc, người dùng khác, nhân viên, luật sư và đại diện của SmartLogi không bị ảnh hưởng bởi bất kỳ khiếu nại, phí tổn, thiệt hại, mất mát, trách nhiệm pháp lý, và chi phí (bao gồm phí luật sư và chi phí khác) phát sinh từ hoặc liên quan đến:

8.1.1 Hành vi vi phạm của Người Dùng đối với bất kỳ điều khoản nào của các Điều Khoản này hoặc bất kỳ Luật Áp Dụng hoặc quy định hiện hành nào khác, bất kể có được dẫn chiếu ở đây hay không;

8.1.2 Việc Người Dùng xâm phạm bất kỳ quyền nào của bất kỳ bên thứ ba nào, bao gồm cả Tài xế đội xe SmartLogi được sắp xếp thông qua Hệ thống SmartLogi; hoặc

8.1.3 Việc Người Dùng sử dụng hoặc sử dụng sai Hệ thống và Dịch vụ SmartLogi.

### 9. Luật Điều Chỉnh

Điều Khoản này được điều chỉnh và giải thích hoàn toàn theo **pháp luật nước Cộng hòa Xã hội Chủ nghĩa Việt Nam**. Mọi tranh chấp, khiếu nại phát sinh từ hoặc liên quan đến Điều Khoản này và các Đơn dịch vụ sẽ được ưu tiên giải quyết thông qua thương lượng, hòa giải thiện chí giữa hai bên; trường hợp không đạt được thỏa thuận, mỗi bên có quyền khởi kiện tại **Tòa án nhân dân có thẩm quyền tại Thành phố Hà Nội** để giải quyết theo quy định pháp luật.

### 10. Điều Khoản Chung

10.1 Điều Khoản này, và bất kỳ quyền và ủy quyền và sự cho phép nào được cấp dựa theo Điều Khoản, không thể được chuyển nhượng hoặc chuyển giao bởi Người Dùng, nhưng có thể được chuyển giao không giới hạn bởi SmartLogi. Bất kỳ nỗ lực chuyển nhượng hoặc chuyển giao nào vi phạm điều này sẽ vô hiệu và được xem là vi phạm Điều Khoản. Điều Khoản này ràng buộc và áp dụng cho các bên và những người kế thừa của bên đó cũng như các trường hợp chuyển giao không vi phạm.

10.2 Nếu bất kỳ điều khoản nào trong Điều Khoản này bị coi là bất hợp pháp, vô hiệu, hoặc không thể thực thi toàn phần hoặc một phần theo bất kỳ luật nào ở bất kỳ khu vực tài phán nào, điều khoản đó hoặc một phần của điều khoản đó sẽ không có hiệu lực trong chừng mực và phạm vi của luật và khu vực tài phán đó, nhưng tính hợp pháp, hiệu lực, và khả năng thực thi của các điều khoản khác trong Điều Khoản này sẽ không bị ảnh hưởng và vẫn có hiệu lực áp dụng. Trong trường hợp đó, các bên sẽ thay thế toàn phần hoặc một phần của điều khoản bất hợp pháp, vô hiệu, hoặc không thể thực thi bằng một điều khoản hợp pháp, hợp lệ và có thể thi hành; khi đó, Điều khoản thay thế, ở mức độ cao nhất có thể, sẽ có hiệu lực và thay thế điều khoản bất hợp pháp, vô hiệu hoặc không thể thực thi, dựa theo nội dung và mục đích của Điều Khoản này.

### 11. Phiên Bản Ngôn Ngữ

Điều Khoản và Chính sách này được lập và ban hành bằng **Tiếng Việt**, là bản chính thức có giá trị pháp lý cao nhất trong mọi giao dịch của Công ty TNHH Vận Tải & Kho Bãi SmartLogi.

---

## PHẦN III. QUYỀN VÀ NGHĨA VỤ CỤ THỂ CỦA KHÁCH HÀNG TRONG GIAO NHẬN HÀNG HÓA

### 1.Quyền của Khách hàng

- Được SmartLogi cung cấp đầy đủ thông tin liên quan đến toàn bộ quy trình cung ứng Dịch vụ.

- Được SmartLogi đảm bảo bí mật thông tin, an toàn đối với Kiện hàng vận chuyển trong toàn quá trình giao hàng theo qui định của pháp luật.

- Được SmartLogi giải quyết khiếu nại, được giải quyết thỏa đáng về Dịch vụ cung ứng đã sử dụng.

- Được SmartLogi bồi thường thiệt hại tùy theo thực tế từng trường hợp.

### 2. Nghĩa vụ của khách hàng

- Thực hiện đối soát cước phí dịch vụ theo đúng thời hạn quy định. Thời điểm đối soát được xác định là thời điểm kết thúc quá trình chuyển phát hoặc theo kỳ đối soát định kỳ đã thỏa thuận giữa các bên.

- Không gửi Kiện hàng vận chuyển chưa được lưu thông trên thị trường, hàng cấm, hàng hạn chế vận chuyển/kinh doanh hoặc hàng kinh doanh có điều kiện nhưng không cung cấp được giấy phép.

- Khách hàng có nghĩa vụ mở hàng và phối hợp với SmartLogi trong việc đồng kiểm cũng như niêm phong hàng hóa khi gửi hàng. Chịu trách nhiệm trước SmartLogi và trước pháp luật về nội dung Kiện hàng vận chuyển, hóa đơn, chứng từ nguồn gốc xuất xứ của Kiện hàng vận chuyển và chứng từ đính kèm.

- Chịu trách nhiệm làm việc, giải quyết với Cơ quan có thẩm quyền khi Kiện hàng vận chuyển tạm giữ hoặc tịch thu.

- Cung cấp đầy đủ hóa đơn, chứng từ của Kiện hàng vận chuyển cho SmartLogi khi gửi Kiện hàng vận chuyển.

- SmartLogi sẽ được miễn trừ trách nhiệm bồi thường trong trường hợp Kiện hàng vận chuyển bị tạm giữ hoặc tịch thu bởi cơ quan có thẩm quyền do Kiện hàng vận chuyển không có hóa đơn, chứng từ hợp pháp đính kèm.

- Đóng gói Kiện hàng vận chuyển theo đúng từng quy cách, kích thước và tính chất của từng mặt hàng, đặc biệt đối với Kiện hàng là các mặt hàng dễ vỡ.

- Cung cấp đầy đủ chỉ dẫn liên quan đến Kiện hàng vận chuyển; thông tin liên quan đến Người gửi, Người nhận trên Kiện hàng vận chuyển.

- Bồi thường thiệt hại thực tế cho SmartLogi và bên thứ 3 có liên quan khi thiệt hại xảy ra có nguồn gốc từ Khách hàng/Người gửi theo quy định của pháp luật.

- Chịu trách nhiệm về mọi thông tin liên quan đến Người nhận mà Khách hàng giao cho SmartLogi. Trường hợp xảy ra sai sót về thông tin Người nhận hoặc Kiện hàng vận chuyển không đúng yêu cầu của Người nhận thì Khách hàng có trách nhiệm tự giải quyết với Người nhận, đồng thời Khách hàng vẫn phải thanh toán Cước phí Dịch vụ đối với Đơn hàng trên dựa trên lộ trình đã thực hiện.

- Bằng chi phí của mình, chịu trách nhiệm giải quyết các vấn đề liên quan đến (i) tranh chấp về quyền sở hữu Kiện hàng vận chuyển, nguồn gốc Kiện hàng vận chuyển với bên thứ ba bất kỳ; hoặc (ii) khiếu nại của Người nhận về việc hàng hóa bị lỗi, không đúng yêu cầu.
