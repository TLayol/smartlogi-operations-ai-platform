---
doc_code: SOP-ADM-001
doc_version: 1.1
doc_type: SOP
status: ACTIVE
visibility: INTERNAL
applies_to: ADM-04, NFR-08, NFR-09, NFR-11
srs_adaptation_notes: Bản ACTIVE v1.1 — RPO <= 24h, RTO <= 8h, đối chiếu tối thiểu 01 đơn mỗi dịch vụ khi diễn tập khôi phục.
---

# SOP-ADM-001 v1.1 (ACTIVE) — Quy Trình Xử Lý Sự Cố, Sao Lưu & Khôi Phục

## 1. Giám sát, Phân loại và Truy vết sự cố kỹ thuật (`NFR-08`)
- Mọi request đến máy chủ API đều gắn mã truy vết duy nhất **`X-Correlation-ID`** để liên kết nhật ký kỹ thuật khi điều tra lỗi.
- Phản hồi lỗi gửi về trình duyệt khách hàng hoặc nhân sự **tuyệt đối không để lộ stack trace, truy vấn SQL, chuỗi kết nối CSDL, mật khẩu hay Token tra cứu**.
- Tách bạch rạch ròi **Log kỹ thuật (application/access log)** với **Audit Log nghiệp vụ (`NFR-02`)**.
- Phân cấp mức độ xử lý: `Sev-1` (Gián đoạn toàn hệ thống — phản ứng ngay trong 15 phút), `Sev-2` (Lỗi luồng chốt đơn/xuất kho/thu tiền — xử lý trong 2 giờ), `Sev-3` (Lỗi hiển thị hoặc lọc không mất dữ liệu), `Sev-4` (Yêu cầu cải tiến).

## 2. Chế độ Sao lưu tự động hằng ngày (`NFR-09`)
- Thực hiện sao lưu tự động **hằng ngày** (khung giờ thấp điểm 02:00 `Asia/Ho_Chi_Minh`) đồng thời cả:
  1. **Cơ sở dữ liệu giao dịch** (PostgreSQL `pg_dump` nén & kiểm tra checksum);
  2. **Thư mục tệp chứng từ đính kèm** (`data/uploads/` chứa POD, biên bản bàn giao/nhận lại xe, phiếu kho, chứng từ thu tiền).
- Bản sao lưu được lưu tách biệt khỏi máy chủ ứng dụng chính. Mục tiêu cam kết khôi phục: **`RPO <= 24 giờ`** (mất dữ liệu tối đa không quá 01 ngày) và **`RTO <= 8 giờ`** (khôi phục hoàn toàn hệ thống trong vòng 8 giờ).

## 3. Diễn tập kiểm thử khôi phục định kỳ
- Bắt buộc thực hiện trước khi đưa hệ thống vào vận hành chính thức (go-live) và định kỳ tối thiểu **01 lần/năm**.
- Khôi phục bản sao lưu lên môi trường tách biệt (staging/sandbox), ghi nhận thời gian khôi phục thực tế so với ngưỡng `RTO 8 giờ`, và kiểm tra toàn vẹn ít nhất **01 đơn của mỗi dịch vụ** (`TRANSPORT`, `RENTAL`, `WAREHOUSE`) cùng toàn bộ tệp chứng từ đính kèm tải xuống mở được bình thường, lập biên bản theo `TPL-ADM-001`.

## 4. Quy trình triển khai phát hành & Quay lui (`NFR-11`)
- Mỗi bản phát hành sử dụng thẻ phiên bản (`release tag` / `git commit`) bất biến và script di trú cơ sở dữ liệu có đánh số phiên bản (Alembic).
- Trước khi mở lưu lượng người dùng, bắt buộc kiểm tra điểm cuối sức khỏe `GET /api/v1/health` (xác nhận ứng dụng + kết nối CSDL sẵn sàng); chuẩn bị sẵn kế hoạch quay lui (`rollback`) về bản phát hành ổn định gần nhất nếu phát hiện lỗi nghiêm trọng.
