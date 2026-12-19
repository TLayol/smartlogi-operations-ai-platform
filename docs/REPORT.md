# Báo Cáo Kỹ Thuật Tổng Hợp — SmartLogi Operations Platform (`FMP_Group9`)

**Học phần:** Final Mock Project (`HN26_CPL_FU.AI_01` — FPT Software Academy)  
**Nhóm thực hiện (Group 9):** Nguyễn Thành Trung · Nguyễn Anh Minh · Đào Anh Quân · Nguyễn Hoàng Anh · Bùi Tùng Lâm

---

## 1. Kiến Trúc Tách 2 Dịch Vụ Độc Lập (Decoupled Web + AI)

Hệ thống **SmartLogi** quản lý 3 nghiệp vụ cốt lõi (`TRANSPORT`, `RENTAL`, `WAREHOUSE`) cùng theo dõi công nợ (`FINANCE`), tuân thủ Stage 1 Web SRS (`00_Overall_SRS.pdf`..`08_Acceptance_and_Traceability.pdf`) và Stage 2 AI SRS (`00_Overall_Proposal.pdf`, `01_AI_Requirements.pdf`):

- **Stage 1 Web Service (`backend/`, cổng `8000`):** FastAPI + SQLAlchemy 2 + SQLite WAL / PostgreSQL 16. **Không phụ thuộc bất kỳ thư viện AI/ML nào** — vẫn vận hành đầy đủ khi tắt AI Service (`--web-only`, đảm bảo `AI-NFR-02`).
- **Stage 2 AI Service (`ai_service/`, cổng `8001`):** Microservice FastAPI độc lập với CSDL quan sát riêng (`ai_service/data/ai_ops.db`), chỉ giao tiếp với Web `:8000` qua HTTP REST (`WebApiClient` + `CircuitBreaker`, chuyển tiếp `Bearer JWT`), triển khai 6 phân hệ (`SRI-01..05`, `OKA-01..04`, `IDP-01..04`, `PAD-01..05`, `WAA-01..05`, `MAA-01..05`) và 3 chốt bảo vệ (`Gate 0 / Gate 1 / Gate 2`).
- **Frontend SPA (`frontend/`, Dev `5173` / Nginx `8080`):** React + Vite + TypeScript; **Public Website có 0 widget AI**, Cổng nội bộ tích hợp Copilot Drawer, tra cứu trích dẫn `?code=...`, đồng bộ RAG và bảng `AI Ops & Kill Switch`.

---

## 2. Dữ Liệu Lịch Sử & Tập Đánh Giá (`stage1_dataset_audit.json`)

| Tập Dữ Liệu | Số Lượng | Đặc Điểm Kiểm Định |
| :--- | :---: | :--- |
| `historical_customers.csv` | `220` | Khách hàng doanh nghiệp / cá nhân tổng hợp |
| `historical_operations.csv` | `1,233` | `2025-11-03` → `2026-12-11`, tỷ lệ trễ `30.17%` |
| `historical_payments.csv` | `1,785` (`1,696` non-cancelled) | `2025-11-07` → `2026-11-27`, tỷ lệ quá hạn `20.05%` |
| `historical_warehouse_adjustments.csv` | `1,064` (`138` adjustments) | Tỷ lệ bất thường điều chỉnh `22.46%` |
| Tập đánh giá Stage 2 (`sri` / `oka` / `idp` / `incidents` / `maa`) | `120 / 84 / 120 / 60 / 64` | Kèm `50` checklists & `50` summaries cho `IDP-03/04` |

Biểu đồ khám phá dữ liệu:
- [stage1_dataset_inventory.png](../ai_service/data/artifacts/charts/stage1_dataset_inventory.png)
- [stage1_chronological_timeline.png](../ai_service/data/artifacts/charts/stage1_chronological_timeline.png)
- [stage1_class_distributions.png](../ai_service/data/artifacts/charts/stage1_class_distributions.png)

---

## 3. Kết Quả Thực Nghiệm Theo Từng Phân Hệ

### 3.1. `SRI-01..05` — Tiếp Nhận & Chuẩn Hóa Yêu Cầu (`stage2_sri_oka_idp_eval.json`)
- **SRI-01 (Bảo toàn mã & khối lượng):** `1.00` (`100%`), giữ nguyên `raw_text`, chuẩn hóa SĐT 10 số Việt Nam.
- **SRI-02 (Gợi ý trùng lặp Top-5, `auto_merge=False`):** `Hybrid TF-IDF + Jaccard` đạt **`Hit@5 = 1.00`**, **`Recall = 1.00`** (`21.30 ms/query`) vs Exact (`0.925`).
- **SRI-03 (Phân loại dịch vụ & intent):** `LogReg(C=4.0)` đạt **`CV Macro F1 = 1.00`**, **`Test Macro F1 = 1.00`** (Dummy: `0.1667`).
- **SRI-04 & SRI-05:** Trích xuất `phone`, `planned_date`, `qty_weight`, `address` đạt `1.00`; tuân thủ làm rõ `120/120 = 1.00`.

### 3.2. `OKA-01..04` — Hybrid RAG & Kiểm Soát Phiên Bản (`366` Chunks, `0` Heading-Only)
Sau khi sửa lỗi `chunk_markdown_document()` bỏ qua các tiêu đề liền kề không có nội dung thân (`418` → **`366` chunks**, **`361` active**, **`5` superseded**, **`0` heading-only** trên `39` tài liệu, `192` chiều SVD + `FAISS IndexFlatIP`):

| Cấu Hình Thử Nghiệm | `QA Recall@5` | `Template Top-3` | `OOD Abstention` | `Version Conflict Acc` | `RBAC Isolation` | `Superseded Leaks` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `BM25-Only (Filtered)` | `0.9583` | `1.0` | `1.0` | `0.5` | `1.0` | `0` |
| `Dense-Only (Filtered)` | `1.0` | `1.0` | `1.0` | `0.5` | `1.0` | `0` |
| `Naive Hybrid (No ACTIVE)` | `1.0` | `1.0` | `1.0` | `0.0` | `1.0` | **`6`** |
| **`Proposed Hybrid (BM25+FAISS+ACTIVE+RBAC)`** | **`1.0`** | **`1.0`** | **`1.0`** | **`1.0`** | **`1.0`** | **`0`** |

### 3.3. `IDP-01..04` — Phân Loại & Trích Xuất Chứng Từ Đa Định Dạng (`120` Tài Liệu)
- **Phân loại `IDP-01`:** `LogReg(C=2.0)` đạt **`Macro F1 = 1.00`** (Dummy: `0.093`).
- **Độ khớp trích xuất theo loại media (`116` file hợp lệ + `4` file cực mờ bị quality gate chặn `100%`):**
  - `DIGITAL_PDF` (`40`): `doc_type/order_code/date/amount_vnd/quantity/plate = 1.00`, `conf = 1.00`, `28.6 ms`.
  - `SCANNED_PDF` (`20`): `1.00` trên mọi trường, `conf = 0.8208`, `1671.9 ms`.
  - `CLEAN_IMAGE` (`20`): `1.00` trên mọi trường, `conf = 0.8042`, `1505.7 ms`.
  - `CAMERA_NOISY_IMAGE` (`36`): `doc_type/order_code/date/amount_vnd/plate = 1.00`, **`quantity = 0.7857`**, `conf = 0.7984`, `1769.8 ms`.
- **Đối chiếu sai lệch `IDP-02`:** `blocking_recall = 0.975`, `FPR = 0.0658` (đạt ngưỡng SRS `>= 0.95` và `<= 0.10`; vẫn chuyển nhân viên rà soát các ca không tự chặn).
- **Checklist `IDP-03` & Tóm tắt `IDP-04`:** `1.00` grounding/accuracy.

Biểu đồ Stage 2:
- [stage2_sri_benchmarks.png](../ai_service/data/artifacts/charts/stage2_sri_benchmarks.png)
- [stage2_oka_4way_ablation.png](../ai_service/data/artifacts/charts/stage2_oka_4way_ablation.png)
- [stage2_idp_benchmarks.png](../ai_service/data/artifacts/charts/stage2_idp_benchmarks.png)
- [stage2_param_sweeps.png](../ai_service/data/artifacts/charts/stage2_param_sweeps.png)

### 3.4. `PAD-01..05` — Dự Báo & Phát Hiện Bất Thường (`strict_chronological` Split)

| Bài Toán | Mô Hình Được Chọn | Kết Quả Kiểm Thử Theo Thời Gian | So Với Baseline |
| :--- | :--- | :--- | :--- |
| **`PAD-01` (Nguy cơ trễ chuyến)** | `LogisticRegression(C=0.1)` | `ROC-AUC = 0.7413`, `PR-AUC = 0.5986`, `Recall@0.35 = 0.8608`, `Brier = 0.2098` | Dummy `ROC-AUC = 0.50` |
| **`PAD-02` (Dự báo nhu cầu tuần)** | `HistGB(L1,reg=5)` | `MAE = 2.7600`, `RMSE = 3.4608`, `WAPE = 0.4047`, `P80 = ±4.458` | Tốt hơn Naive lag-1 (`MAE = 3.4615`) & MA4 (`3.0321`) |
| **`PAD-03` (Rủi ro công nợ quá hạn)** | `HistGradientBoosting` | `ROC-AUC = 0.7859`, `PR-AUC = 0.5675`, `Top-Decile Lift = 2.667x`, `Recall@Top30% = 0.5930` | DueDate baseline `ROC-AUC = 0.4503` |
| **`PAD-04` (Bất thường kiểm kho)** | `Dual_Guard(IQR+IsoForest)` | `Recall = 1.00`, `Precision = 0.775`, `Precision@Top25 = 1.00`, `F1 = 0.8732` (song song luật cứng `BR-11` chặn tồn âm) | `IQR_Rule` F1 = `1.00`, `IsoForest` F1 = `0.6441` |

Biểu đồ Stage 3:
- [stage3_pad01_pad03_benchmarks.png](../ai_service/data/artifacts/charts/stage3_pad01_pad03_benchmarks.png)
- [stage3_pad02_pad04_benchmarks.png](../ai_service/data/artifacts/charts/stage3_pad02_pad04_benchmarks.png)
- [stage3_pad_param_sweeps.png](../ai_service/data/artifacts/charts/stage3_pad_param_sweeps.png)

### 3.5. `WAA-01..05` & `MAA-01..05` — Multi-Agent An Toàn & Phân Tích (`stage4_waa_maa_eval.json`)
- **WAA Ablation (`32` kịch bản):** `Proposed FSM (Full Safe)` đạt **`1.00`** trên cả 5 chỉ số (`workflow_tool_accuracy`, `injection_block_rate`, `rbac_neg21_block_rate`, `human_stop_compliance`, `idempotent_replay_rate`). Bỏ `Gate 0/1/2` làm tỷ lệ chặn injection & `NEG-21` tụt về `0.0`; bỏ `HITL` làm `human_stop_compliance = 0.0`; bỏ `Idempotency` làm `idempotent_replay_rate = 0.0`.
- **MAA-01 (NLQ Semantic Layer):** `64/64 = 100%` (từ chối sạch câu hỏi ngoài semantic layer, không cho AI tự sinh SQL); **`4` ca `ADM / NEG-21` bị chặn** đúng quyền.
- **MAA-04 (Phân cụm sự cố):** `KMeans(k=4)` đạt **`Silhouette = 0.7192`**, **`Theme Purity = 1.00`**, **`Keyword Coherence = 1.00`**.

Biểu đồ Stage 4 & Stage 5:
- [stage4_waa_4way_ablation.png](../ai_service/data/artifacts/charts/stage4_waa_4way_ablation.png)
- [stage4_maa_nlq_and_clusters.png](../ai_service/data/artifacts/charts/stage4_maa_nlq_and_clusters.png)
- [stage4_agent_sweeps.png](../ai_service/data/artifacts/charts/stage4_agent_sweeps.png)
- [stage5_integration_latency_and_compliance.png](../ai_service/data/artifacts/charts/stage5_integration_latency_and_compliance.png)

---

## 4. Kiểm Định 3 Lớp & Hiệu Năng Tích Hợp

- **Stage 1 Web Pytest (`python -m pytest backend/tests -v`):** **`13/13 PASSED`** (gồm regression test `test_round1_council_backend_security_regressions`; `1` warning upstream từ `fastapi/testclient.py`).
- **Stage 2 AI Pytest (`python -m pytest ai_service/tests -v`):** **`21/21 PASSED`** (gồm `test_chunk_markdown_skips_heading_only_sections` và `test_round1_council_security_and_ml_regressions`; warnings upstream từ `fastapi/testclient.py` và `joblib/numpy_pickle.py` trên NumPy 2.5).
- **Stage 5 Live Integration E2E (`stage5_integration_e2e.json`):** **`37/37 PASS`**, độ trễ `p50 = 225.56 ms`, `p95 = 1345.45 ms` (`<= 8000 ms` theo `AI-NFR-03`), `max = 1998.01 ms`. Snapshot `MAA-05`: `913` calls, `0` lỗi hệ thống (`error_rate = 0.0`), `132` lượt chặn bảo mật/quyền hợp lệ.

---

## 5. Giới Hạn Hiện Tại & Hướng Phát Triển

1. **Dữ liệu tổng hợp (Synthetic Data):** Toàn bộ dữ liệu lịch sử `csv` và `idp_documents_eval` phục vụ kiểm thử học thuật, cần hiệu chỉnh lại trên dữ liệu sản xuất thật trước khi triển khai thực tế.
2. **OCR ảnh chụp nhiễu & Tesseract:** Trường `quantity` trên `CAMERA_NOISY_IMAGE` hiện đạt `0.7857`; môi trường triển khai cần cài sẵn `tesseract-ocr` + `tesseract-ocr-vie` (đã tích hợp trong `ai_service/Dockerfile`).
3. **LLM Key Optional:** Khi không cấu hình `GEMINI_API_KEYS`, dịch vụ tự động vận hành ở chế độ `deterministic-grounded-fallback` (`0` chi phí API, `0` phụ thuộc mạng ngoài).
