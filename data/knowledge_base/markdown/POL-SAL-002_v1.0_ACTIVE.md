---
doc_code: POL-SAL-002
doc_version: 1.0
doc_type: POL
status: ACTIVE
visibility: INTERNAL
applies_to: SAL-07, SAL-08, SAL-09, BR-13, BR-15
srs_adaptation_notes: Chuyển đổi toàn văn hướng dẫn định nghĩa & bằng chứng phụ phí phát sinh (gửi xe, cầu đường BOT, phí chờ, bốc xếp) sang luồng bắt buộc đề nghị PENDING -> MGR duyệt APPROVED (SAL-08) và điều kiện hủy cứng BR-15.
---

# POL-SAL-002 — Chính Sách Thay Đổi Đơn, Phụ Phí Phát Sinh & Hủy Đơn

## PHẦN I. QUY TẮC KIỂM SOÁT NGHIỆP VỤ BẮT BUỘC (SAL-07, SAL-08, SAL-09, BR-13, BR-15)

### 1. Nguyên tắc bất biến giá gốc & Quy trình đề nghị phụ phí (SAL-08, BR-13)

- Sau khi Đơn dịch vụ đã xác nhận (`CONFIRMED`), **tuyệt đối không sửa trực tiếp giá báo giá gốc (`quoted_total_vnd`)**.

- Mọi khoản chi phí phát sinh thực tế trong quá trình vận hành (phí chờ bốc xếp vượt giờ miễn phí, phí bốc xếp bổ sung, phí cầu đường/BOT/bến bãi chưa có trong báo giá, phụ phí trả xe thuê muộn hoặc hư hỏng phương tiện ngoài hao mòn tự nhiên, phụ phí lưu kho gia hạn) phải được lập thành **Đề nghị phụ phí (`PENDING`)** với số tiền nguyên dương (VND), lý do rõ ràng và **tệp bằng chứng xác thực (`PDF/JPG/PNG <= 5 MB`)**.

- **Thẩm quyền lập đề nghị:** `SAL` (cho mọi loại đơn), `DSP` (cho đơn Vận tải/Thuê xe), `WHS` (cho đơn Kho) khi đơn chưa `COMPLETED` và chưa `CANCELLED`.

- **Thẩm quyền phê duyệt:** Duy nhất Quản lý (**`MGR`**) có quyền duyệt (`APPROVED`) hoặc từ chối (`REJECTED`) kèm ghi chú quyết định. Chỉ phụ phí ở trạng thái `APPROVED` mới được cộng vào Tổng phải thu (`BR-13`).

- **Chặn chốt hoàn tất:** Hệ thống chặn chuyển đơn sang `COMPLETED` nếu vẫn còn bất kỳ đề nghị phụ phí nào đang ở trạng thái `PENDING`.

### 2. Điều kiện Hủy đơn trước khi thực hiện (SAL-09, BR-15)

- Chỉ **Quản lý (`MGR`)** có quyền xác nhận hủy đơn dịch vụ kèm lý do bắt buộc.

- Điều kiện cần và đủ để hủy đơn: **(1)** Đơn đang ở trạng thái `CONFIRMED` và chưa bắt đầu thực hiện vận hành (Vận tải chưa `PICKED_UP`, Thuê xe chưa `HANDED_OVER`, Kho chưa có phiếu nhập `POSTED`), **(2)** Tổng số tiền đã thu hiệu lực của đơn bằng **`0 VND`**, và **(3)** Đơn không còn phụ phí ở trạng thái `PENDING` hoặc `APPROVED`.

- **Hiệu lực khi hủy thành công:** Đơn dịch vụ và hồ sơ vận hành liên quan chuyển `CANCELLED`; giải phóng toàn bộ lịch giữ xe/tài xế trên bảng lịch dùng chung; khoản phải thu hiệu lực của đơn trở về `0` (`NOT_APPLICABLE`, giữ nguyên giá gốc cho kiểm toán và loại khỏi tổng công nợ cần thu); Yêu cầu gốc (`REQ-*`) vẫn giữ trạng thái `CONFIRMED` để không thể tái sử dụng sinh đơn thứ hai.

---

## PHẦN II. HƯỚNG DẪN ĐỊNH NGHĨA CÁC LOẠI PHỤ PHÍ & BẰNG CHỨNG XÁC THỰC

## 1. Lợi ích khi Khai báo phụ phí

- **Minh bạch công nợ & bảo vệ uy tín:** Mọi khoản phụ phí phát sinh đều được ghi nhận công khai trên hồ sơ đơn dịch vụ, có bằng chứng đối chiếu và phê duyệt của Quản lý (`MGR`), tránh tuyệt đối khiếu nại "thu thêm tiền ngoài thỏa thuận".

- **Hạch toán đầy đủ chi phí vận hành thực tế:** Ghi nhận chính xác các chi phí hợp lệ phát sinh ngoài báo giá gốc khi đã thông báo và được Khách hàng thống nhất (Phí gửi xe/bến bãi, Phí cầu đường/BOT, Phí chờ bốc xếp, Phí bốc xếp phát sinh).

#### LƯU Ý QUAN TRỌNG:

- Đối tác có thể chủ động thông báo và thương lượng với khách hàng về các dịch vụ phát sinh/phụ phí đi kèm, tuy nhiên không được thúc ép khách hàng phải thanh toán dưới mọi hình thức.

- Khai báo rõ ràng và trung thực với SmartLogi về các khoản phụ phí trên đơn hàng.

- Chụp ảnh và cung cấp bằng chứng xác thực theo quy định (tại mục 2)

#### Bằng chứng

#### 2.1. Phí gửi xe / Phí vào bãi / Bến bãi

| Phí gửi xe phát sinh tại các điểm có thu phí gửi xe trong quá trình thực hiện đơn hàng. |

#### 2.2. Phí cầu đường / BOT / Phà

| Phí mua vé lưu thông đường bộ, phà hoặc loại hình đường bộ khác liên quan trong quá trình thực hiện đơn. |

Ảnh chụp phiếu thu đường bộ (điện tử)

Ảnh chụp phiếu thu đường bộ (vật lý)

#### 2.3. Phí chờ lấy hàng và chờ bàn giao hàng

Phí chờ cho tổng thời gian chờ lấy hàng và chờ bàn giao hàng:

- Thời gian chờ lấy hàng: thời gian tính từ thời điểm xe có mặt tại điểm lấy hàng đến khi hoàn thành bàn giao hàng tại điểm lấy (không tính thời gian bốc xếp).

- Thời gian chờ bàn giao hàng: thời gian tính từ thời điểm xe có mặt tại điểm giao hàng đến khi hoàn thành bàn giao hàng tại điểm giao (không tính thời gian bốc xếp).

#### 2.4. Phí bốc xếp phát sinh

| Phí bốc xếp hàng hóa phát sinh trong quá trình bàn giao hàng. (Tham khảo thêm qui định dịch vụ bốc xếp ở cuối bài viết này) |

### 3. Quy trình khai báo và phê duyệt phụ phí trên Cổng vận hành nội bộ
- **Bước 1 — Thông báo và thống nhất với Khách hàng:** Ngay khi phát sinh tình huống vượt phạm vi báo giá gốc (chờ quá thời gian miễn phí, khách yêu cầu bốc xếp bổ sung, phát sinh vé cầu đường/bến bãi hoặc trả xe thuê muộn), nhân sự vận hành (`DSP`/`WHS`/`SAL`) chủ động thông báo rõ căn cứ chi phí cho Khách hàng; tuyệt đối không ép buộc hay tự thu tiền mặt không có chứng từ.
- **Bước 2 — Lập Đề nghị phụ phí (`PENDING`) trước khi hoàn tất đơn:** Nhân sự có quyền mở chi tiết Đơn dịch vụ (`ORD-*`) trên Cổng vận hành, chọn *Đề nghị phụ phí*, nhập số tiền nguyên dương (VND), mô tả chi tiết nguyên nhân và tải lên bằng chứng hợp lệ (`PDF`/`JPG`/`PNG <= 5 MB`: ảnh vé cầu đường/bến bãi, ảnh/nhật ký xác nhận thời điểm đến – rời điểm giao nhận, tin nhắn/email xác nhận của khách hàng hoặc biên bản nhận lại xe quá giờ).
- **Bước 3 — Quản lý (`MGR`) thẩm định và phê duyệt:** Quản lý đối chiếu bằng chứng, phạm vi báo giá gốc và bấm **`APPROVED`** (chấp thuận cộng vào Tổng phải thu) hoặc **`REJECTED`** (từ chối kèm lý do).
- **Bước 4 — Hoàn tất đơn & Đối chiếu thu tiền (`FIN`):** Chỉ sau khi toàn bộ đề nghị phụ phí `PENDING` đã được giải quyết, đơn mới đủ điều kiện chốt `COMPLETED`; bộ phận Tài chính (`FIN`) thu đúng tổng phải thu mới bao gồm các phụ phí `APPROVED`.

### 4. Giải đáp nghiệp vụ về Phụ phí phát sinh
1. **Khi nào cần lập đề nghị phụ phí?**
   Ngay khi có chi phí phát sinh thực tế nằm ngoài các dòng phí đã chốt trên Báo giá (`QUO-*`) và có bằng chứng đối chiếu rõ ràng với Khách hàng.
2. **Nhân sự vận hành có được thu tiền phụ phí trước khi Quản lý duyệt không?**
   Không. Mọi phụ phí chỉ có hiệu lực cộng vào công nợ đơn dịch vụ sau khi Quản lý (`MGR`) bấm `APPROVED`. Việc thu tiền thực hiện qua quy trình thanh toán chính thức và được bộ phận Tài chính (`FIN`) ghi nhận (`PAY-02`).
3. **Có thể lập đề nghị phụ phí sau khi Đơn dịch vụ đã chuyển sang trạng thái `COMPLETED` hoặc `CANCELLED` không?**
   Không. Theo quy định kiểm soát hệ thống (`SAL-08`), mọi đề nghị phụ phí phải được lập và phê duyệt **trước khi chốt hoàn tất (`COMPLETED`)** đơn dịch vụ.
4. **Nếu phát sinh trả xe thuê tự lái muộn giờ hẹn thì hệ thống có tự cộng tiền phạt không?**
   Không. Hệ thống chỉ hiển thị số phút trả muộn trên Biên bản nhận lại xe (`RNT-04`) để đối chiếu; Điều phối viên (`DSP`) phải lập Đề nghị phụ phí theo thỏa thuận hợp đồng và trình Quản lý (`MGR`) phê duyệt.
5. **Trường hợp Khách hàng thanh toán trước 100% giá báo giá gốc, sau đó phát sinh phụ phí `APPROVED` thì trạng thái thanh toán thay đổi thế nào?**
   Khi Quản lý duyệt thêm phụ phí `APPROVED`, Tổng phải thu của đơn tăng tương ứng, khiến số tiền Còn phải thu lớn hơn `0` và trạng thái thanh toán của đơn tự động chuyển từ `PAID` sang `PARTIALLY_PAID` để bộ phận Tài chính (`FIN`) tiếp tục theo dõi thu phần chênh lệch (`BR-13`).
