---
doc_code: POL-ADM-001
doc_version: 1.0
doc_type: POL
status: ACTIVE
visibility: INTERNAL
applies_to: ADM-01, ADM-02, NFR-01, NFR-02, NFR-07
srs_adaptation_notes: Áp dụng cứng ADM-01 (scrypt, khóa 5 lần/15p, idle 30p), ADM-02 (bảo vệ ADM cuối cùng), NFR-07 (PDF/JPG/PNG <= 5MB magic bytes).
---

# POL-ADM-001 — Quy Định An Toàn Tài Khoản, Phiên Đăng Nhập & Tệp Đính Kèm

## 1. Quản lý mật khẩu và Bảo vệ đăng nhập (`ADM-01`)
- Mọi mật khẩu tài khoản nội bộ được băm bằng thuật toán mật mã mạnh **`scrypt`** kèm giá trị `salt` ngẫu nhiên riêng biệt; tuyệt đối không lưu mật khẩu dạng văn bản rõ hay ghi mật khẩu vào nhật ký log.
- Mật khẩu đạt yêu cầu độ phức tạp tối thiểu (tối thiểu 8 ký tự gồm chữ hoa, chữ thường, chữ số và ký tự đặc biệt). Trên môi trường vận hành chính thức (production), tuyệt đối không sử dụng tài khoản mặc định với mật khẩu công khai; tài khoản mới tạo hoặc đặt lại mật khẩu phải đổi mật khẩu ở lần đăng nhập kế tiếp (`must_change_password`).
- **Chống dò mật khẩu:** Đăng nhập sai liên tiếp **05 lần trong vòng 15 phút** sẽ tự động tạm khóa đăng nhập tài khoản trong **15 phút** và ghi nhật ký sự kiện bảo mật.
- **Thời gian phiên không hoạt động (`Idle Timeout`):** Phiên làm việc nội bộ tự động hết hiệu lực sau **30 phút** không phát sinh thao tác, yêu cầu nhân sự đăng nhập lại.

## 2. Quản trị vòng đời tài khoản & Bảo vệ Quản trị viên cuối cùng (`ADM-02`)
- Quản trị viên (`ADM`) có quyền tạo mới tài khoản nhân sự, gán hoặc thu hồi vai trò (`SAL`, `DSP`, `WHS`, `FIN`, `MGR`, `ADM`), khóa/mở khóa tài khoản và đặt lại mật khẩu.
- **Hiệu lực tức thời:** Thao tác khóa tài khoản, thu hồi vai trò hoặc đặt lại mật khẩu phải có hiệu lực ngay trên yêu cầu API tiếp theo (thu hồi phiên cũ ngay lập tức).
- **Quy tắc bảo vệ hệ thống:** Hệ thống **nghiêm cấm khóa hoặc tước vai trò `ADM` của tài khoản Quản trị viên đang hoạt động cuối cùng** để tránh mất hoàn toàn quyền quản trị hệ thống.

## 3. Kiểm soát an toàn tệp chứng từ đính kèm (`NFR-07`)
- Các tệp đính kèm nghiệp vụ (chứng từ chấp thuận báo giá, bằng chứng phụ phí, POD vận tải, biên bản bàn giao/nhận lại xe, chứng từ nhập/xuất/điều chỉnh kho, chứng từ thu tiền) chỉ chấp nhận **03 định dạng chuẩn: `PDF`, `JPG`, `PNG`** với dung lượng tối đa **`5 MB / tệp`**.
- Máy chủ bắt buộc kiểm tra **định dạng tệp thực tế (magic bytes)** chứ không tin vào phần mở rộng tên tệp do trình duyệt gửi lên.
- Mọi tệp hợp lệ được lưu ngoài thư mục thực thi web với **tên ngẫu nhiên (UUID)**, thiết lập quyền chỉ đọc dữ liệu, và mọi yêu cầu tải xuống đều phải đi qua API kiểm tra xác thực & phân quyền vai trò tại Backend (`NFR-01`).
