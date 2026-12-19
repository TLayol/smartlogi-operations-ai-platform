---
doc_code: POL-COM-002
doc_version: 1.0
doc_type: POL
status: ACTIVE
visibility: INTERNAL
applies_to: BR-17, BR-18, NFR-01, NFR-02, ADM-02
srs_adaptation_notes: Thiết kế chặt cho 06 vai trò nội bộ SAL/DSP/WHS/FIN/MGR/ADM, hỗ trợ nhân viên kiêm nhiệm nhiều vai trò, và nguyên tắc không mặc nhiên cấp quyền giao dịch cho ADM.
---

# POL-COM-002 — Chính Sách Truy Cập & Chia Sẻ Thông Tin Nội Bộ (RBAC)

## 1. Nguyên tắc phân tách trách nhiệm (Segregation of Duties)
Mọi nhân sự truy cập Cổng vận hành nội bộ SmartLogi phải sử dụng tài khoản cá nhân riêng biệt (cấm dùng chung tài khoản) và chỉ được cấp tập vai trò tối thiểu tương ứng vị trí công việc. Một nhân sự có thể được gán đồng thời nhiều vai trò khi có quyết định phân công (ví dụ kiêm nhiệm `SAL + DSP`), khi đó quyền hiệu lực bằng hợp các vai trò được cấp.

## 2. Ma trận quyền hạn chi tiết 06 vai trò nội bộ
| Vai trò | Phạm vi được phép thực hiện | Giới hạn nghiêm cấm (Separation Guardrails) |
| :--- | :--- | :--- |
| **`SAL` (Kinh doanh)** | Quản lý hồ sơ Khách hàng (`CUS-*`), tiếp nhận/làm rõ Yêu cầu (`REQ-*`), lập/phát hành/chốt Báo giá (`QUO-*`), tạo Đơn (`ORD-*`), cấp lại Token tra cứu, đề nghị phụ phí (`SAL-08`), xem tiến độ và số dư công nợ. | **Không** phân công xe/tài xế, không xác nhận giao nhận chuyến (`TRN-*`), không bàn giao/nhận lại xe thuê (`RNT-*`), không lập/xác nhận phiếu kho (`WHD-*`), không ghi nhận/đảo thu tiền (`PAY-*`), không tự duyệt phụ phí hay hủy đơn. |
| **`DSP` (Điều phối)** | Quản lý danh mục Xe và Tài xế, tra cứu và giữ lịch trên nguồn lịch dùng chung, phân công & cập nhật các mốc Vận tải (`TRN-01..05`), giữ/bàn giao/nhận lại/hoàn tất Thuê xe (`RNT-01..05`), lập đề nghị phụ phí đơn Vận tải/Thuê xe. | **Không** sửa báo giá đã chốt, không tạo/sửa hồ sơ khách hàng, không xác nhận nhập/xuất kho, không ghi nhận hay đảo khoản thu thanh toán, không duyệt phụ phí hoặc hủy đơn. |
| **`WHS` (Nhân viên kho)** | Quản lý Lô hàng (`LOT-*`), lập và xác nhận (`POST`) phiếu Nhập kho/Xuất kho (`WHD-*`), liên kết phiếu xuất tới đơn vận tải hợp lệ (`WHS-04`), lập đề nghị điều chỉnh kho (`WHS-05`), lập đề nghị phụ phí đơn kho, chốt hoàn tất lô (`WHS-06`). | Chỉ xem thông tin vận tải liên kết cần thiết cho giao nhận; **không** xem toàn bộ hồ sơ thương mại khách hàng hay bảng công nợ tài chính; không tự duyệt phiếu điều chỉnh kho (`WHA-*`) và không can thiệp lịch xe/thu tiền. |
| **`FIN` (Theo dõi thanh toán)** | Xem giá chốt đơn dịch vụ và danh sách phụ phí `APPROVED`, ghi nhận khoản thu tiền mặt/chuyển khoản (`PAY-02`), lập bản ghi đảo toàn phần khi nhập sai (`PAY-03`), tra cứu và theo dõi danh sách công nợ quá hạn (`PAY-04`). | **Không** sửa báo giá/đơn dịch vụ, không can thiệp phân công xe, biên bản giao nhận hay phiếu nhập/xuất kho, không tự duyệt phụ phí hay hủy đơn. |
| **`MGR` (Quản lý)** | Xem toàn công ty (yêu cầu, đơn, vận hành, công nợ), xem Dashboard tổng hợp (`ADM-05`), xuất báo cáo CSV (`ADM-06`), xem Nhật ký kiểm toán (`Audit Log`), **duyệt/từ chối phụ phí (`SAL-08`)**, **xác nhận hủy đơn (`SAL-09`/`BR-15`)**, và **duyệt/từ chối điều chỉnh kho (`WHS-05`/`BR-12`)**. | Không tự thay thế các thao tác tác nghiệp hàng ngày của `SAL`/`DSP`/`WHS`/`FIN` (như tạo báo giá, xác nhận `POST` phiếu kho, ghi thu tiền) nếu tài khoản chưa được gán thêm vai trò tương ứng. |
| **`ADM` (Quản trị hệ thống)** | Quản trị tài khoản người dùng, gán/thu hồi vai trò, khóa/mở khóa và đặt lại mật khẩu (`ADM-02`), quản lý danh mục hệ thống (`ADM-03`: loại xe, đơn vị đếm, thông tin kho), quản trị nội dung Website CMS (`PUB-05`) và sổ đăng ký tài liệu nghiệp vụ (`ADM-04`). | **Không mặc nhiên có quyền** tạo/sửa giao dịch kinh doanh, phân xe, xuất kho, ghi thu tiền hay duyệt phụ phí/hủy đơn; **không** được tự khóa hoặc tước quyền của tài khoản `ADM` hoạt động cuối cùng. |

## 3. Kiểm soát kỹ thuật bắt buộc (NFR-01, NFR-02, BR-18)
1. **Thực thi tại Backend (`NFR-01`):** Mọi endpoint API nội bộ bắt buộc kiểm tra đồng thời xác thực phiên (JWT/session còn hiệu lực, tài khoản chưa bị khóa, vai trò chưa bị thu hồi) và quyền theo vai trò ngay tại máy chủ — bao gồm cả truy cập trực tiếp bằng ID đối tượng (chống IDOR). Ẩn nút trên giao diện người dùng **không** được coi là biện pháp kiểm soát quyền.
2. **Hiệu lực tức thời (`ADM-02`):** Ngay khi `ADM` khóa tài khoản, thu hồi vai trò hoặc đặt lại mật khẩu, phiên làm việc cũ bị từ chối ngay trên request kế tiếp.
3. **Truy vết Kiểm toán (`NFR-02`):** Mọi hành động thay đổi trạng thái trọng yếu (phát hành/chấp thuận báo giá, duyệt phụ phí, hủy đơn, phân xe/đổi xe, nhận/giao hàng, bàn giao/nhận lại xe, `POST` phiếu kho, duyệt điều chỉnh kho, ghi thu/đảo khoản thu, thay đổi phân quyền, cấp lại token, xuất CSV) đều tự động ghi vào `Audit Log` bất biến gồm: người thực hiện, vai trò, thời điểm, mã đối tượng, dữ liệu trước/sau và lý do.
