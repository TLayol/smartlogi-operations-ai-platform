# Bản Đồ Kiến Trúc & Mã Nguồn Phần AI (`ai_service/`)

> Tài liệu đối chiếu nhanh các tệp thuộc **Dịch vụ AI (`:8001`)** trên phiên bản hiện tại của `FMP_Group9`: mỗi thành phần nêu rõ tệp mã nguồn, chức năng chính và vị trí hàm/class thực tế.

---

## Tổng quan luồng đi của một yêu cầu AI
`UI (PortalAICopilotDrawer.tsx)` → `ai_routes.py` → `guardrails.py (Gate 0/1/2)` → `OKA / SRI / IDP / PAD / WAA / MAA` → *(đọc live `:8000` qua `web_client.py` nếu cần)* → `observability/service.py` lưu vào `ai_ops.db`.

---

## 1. Tầng Khởi động, Cấu hình & Giao tiếp Web `:8000`

| Tệp | Mục đích chính | Hàm / Class & Dòng code |
| :--- | :--- | :--- |
| `ai_service/app/main.py` | Khởi tạo FastAPI `:8001`, nạp sẵn RAG/ML/DB khi start | `lifespan()` (`L29`), `unhandled_ai_exception_handler()` (`L51`) |
| `ai_service/app/config.py` | Đọc `.env`, đặt ngân sách token (`AI_DAILY_TOKEN_BUDGET` = `250000` tại `L45`), timeout/step budget & Kill Switch mặc định | `DEFAULT_FEATURE_FLAGS` (`L57`) |
| `ai_service/app/web_client.py` | Cầu nối **chỉ đọc (`GET`)** từ AI `:8001` sang Web `:8000` | `CircuitBreaker` (`L33`), `WebApiClient.request_json()` (`L104`), các hàm `get_*`/`list_*` (`L167-245`) |
| `ai_service/app/routers/ai_routes.py` | Điểm vào HTTP API cho toàn bộ `OKA`, `SRI`, `IDP`, `PAD`, `WAA`, `MAA`, `Kill Switch`, `RAG Reindex` | `/copilot` (`L272`), `/oka/*` (`L330-519`), `/sri/process` (`L522`), `/idp/*` (`L591-844`), `/pad/*` (`L898-1012`), `/waa/execute` (`L1016`), `/pending-actions/{action_id}/decision` (`L1094`), `/maa/*` (`L1150-1332`), `/feedback` (`L1335`), `/rag/reindex` (`L1359`), `/admin/flags/{flag_key}` (`L1401`) |

---

## 2. Tầng An toàn & Kiểm soát 3 Cổng (`guardrails.py`)

| Tệp | Mục đích chính | Hàm / Class & Dòng code |
| :--- | :--- | :--- |
| `ai_service/app/gateway/guardrails.py` | Kiểm soát đầu vào, phân quyền công cụ và đầu ra | • **Gate 0:** `gate0_inspect_input()` (`L234`) chặn Prompt Injection & che PII (CCCD, email, SĐT)<br>• **Gate 1:** `TOOL_RBAC_POLICY` (`L148`), `gate1_authorize_tool()` (`L305`), `gate1_verify_rag_evidence()` (`L343`)<br>• **Gate 2:** `gate2_validate_output()` (`L392`), `_filter_citation()` (`L436`) lọc trích dẫn & chặn khẳng định sai quy định<br>• **Idempotency:** `InMemoryIdempotencyStore` (`L463`) |

---

## 3. Nhóm OKA & Hybrid RAG (Tri thức & Quy định)

| Tệp | Mục đích chính | Hàm / Class & Dòng code |
| :--- | :--- | :--- |
| `ai_service/app/knowledge/rag_service.py` | Chỉ mục lai **BM25 + Dense SVD 192d (FAISS)** trên `39` tài liệu (`34 ACTIVE`, `5 SUPERSEDED`, `366` chunks, `0` heading-only) | • `HybridRAGService.reload()` (`L165`)<br>• `_filter_indices()` (`L193`): lọc trước theo `ACTIVE` và RBAC<br>• `retrieve()` (`L207`)<br>• `assess_evidence_sufficiency()` (`L61`): kích hoạt từ chối `ABSTAINED` khi thiếu bằng chứng |
| `ai_service/app/knowledge/oka_service.py` | 4 tác vụ tri thức nội bộ | • `answer_qa()` (`L116`): **OKA-01** hỏi đáp kèm Source Jump (lọc RBAC cả `superseded_warning`)<br>• `recommend_templates()` (`L236`): **OKA-02** gợi ý mẫu & tách trường hệ thống/nhân sự<br>• `compare_versions_and_impact()` (`L337`): **OKA-03** so sánh v1 vs v2 và rule bị ảnh hưởng<br>• `advise_record_context()` (`L442`): **OKA-04** kiểm tra bản ghi live từ `:8000` |

---

## 4. Nhóm SRI (NLP Tiếp nhận & So trùng Khách hàng)

| Tệp | Mục đích chính | Hàm / Class & Dòng code |
| :--- | :--- | :--- |
| `ai_service/app/nlp_ml/sri_service.py` | Chuẩn hóa, phân loại, trích xuất & so trùng yêu cầu khách hàng | • `normalize_vn_phone_strict()` (`L119`), `sri01_normalize_request_text()` (`L165`): **SRI-01** chuẩn hóa & xuất bảng Diff Trước/Sau<br>• `sri02_match_duplicate_requests()` (`L229`): **SRI-02** Top-5 khách trùng (`TF-IDF + Jaccard`, `auto_merge=False`)<br>• `classify_request()` (`L352`): **SRI-03** `LogReg(C=4.0)` phân loại dịch vụ & độ ưu tiên<br>• `extract_fields()` (`L409`): **SRI-04** bóc trường + phát hiện mâu thuẫn (`-3 ngày`, `31/02`)<br>• `generate_clarification_and_handoff()` (`L581`): **SRI-05** tóm tắt bàn giao SAL |

---

## 5. Nhóm IDP (CV/OCR Chứng từ PDF/Ảnh, Đối chiếu & Tóm tắt)

| Tệp | Mục đích chính | Hàm / Class & Dòng code |
| :--- | :--- | :--- |
| `ai_service/app/nlp_ml/idp_ocr_extractor.py` | Tiền xử lý ảnh OpenCV, đọc PDF scan qua PyMuPDF + Tesseract OCR & bóc tách theo bố cục chứng từ | • `ensure_tesseract_binary()` (`L26`), `resolve_tesseract_lang()` (`L78`)<br>• `estimate_skew_angle()` (`L96`), `inspect_image_quality_cv()` (`L124`): đo mờ Laplacian chuẩn hóa theo kích thước ảnh, kiểm tra sáng/lệch góc<br>• `_deskew_and_normalize()` (`L152`): xoay phẳng `-8°..+8°` & khử ánh sáng không đều `51×51`<br>• `ocr_image_bytes()` (`L196`) & `extract_pdf_with_ocr_fallback()` (`L228`): `pypdf` cho PDF số, fallback `PyMuPDF` `200 DPI + OCR` cho PDF scan<br>• `extract_realistic_fields()` (`L397`): bóc tách & đối chiếu chéo bảng hàng và dòng tổng tiền |
| `ai_service/app/nlp_ml/idp_service.py` | Điều phối phân loại chứng từ, đối chiếu đơn, kiểm tra hồ sơ & tóm tắt | • `inspect_image_quality()` (`L89`) & `extract_text_safely()` (`L107`)<br>• `classify_and_extract()` (`L178`): **IDP-01** (`LogReg(C=2.0)` + fallback an toàn khi thiếu Tesseract / ảnh mờ)<br>• `check_completeness_and_consistency()` (`L247`): **IDP-02** bắt lệch tiền/số lượng với snapshot đơn<br>• `verify_workflow_checklist()` (`L307`): **IDP-03** kiểm tra thiếu/trùng/sai mã đơn<br>• `summarize_document_or_incident()` (`L360`): **IDP-04** tóm tắt bám số liệu nguồn, không kết luận lỗi pháp lý |
| `ai_service/app/nlp_ml/idp_doc_renderer.py` | Bộ sinh chứng từ PDF số, PDF scan, ảnh camera & ảnh mờ sát thực tế cho tập đánh giá/demo | `build_realistic_document_content()` (`L231`), `render_digital_pdf()` (`L496`), `render_scanned_pdf()` (`L913`), `render_image_document()` (`L926`) |

---

## 6. Nhóm PAD (Machine Learning Dự báo & Bất thường)

| Tệp | Mục đích chính | Hàm / Class & Dòng code |
| :--- | :--- | :--- |
| `ai_service/app/nlp_ml/pad_features.py` | Pipeline biến đổi đặc trưng thống nhất giữa lúc huấn luyện và chạy thật | `LogisticsOpsFeaturizer` (`L60`), `PaymentOverdueFeaturizer` (`L96`), `WarehouseVarianceFeaturizer` (`L121`), `build_weekly_fleet_demand_frame()` (`L136`) |
| `ai_service/app/nlp_ml/pad_service.py` | 4 mô hình dự báo/phát hiện bất thường & quét hệ thống live | • `predict_delay_risk()` (`L132`): **PAD-01**<br>• `forecast_fleet_demand()` (`L172`): **PAD-02**<br>• `predict_overdue_risk()` (`L212`): **PAD-03**<br>• `detect_warehouse_anomaly()` (`L246`): **PAD-04** (`IsolationForest` + luật cứng `BR-11`)<br>• `scan_composite_operational_anomalies()` (`L297`): **PAD-05** |

---

## 7. Nhóm WAA, MAA & LLM

| Tệp | Mục đích chính | Hàm / Class & Dòng code |
| :--- | :--- | :--- |
| `ai_service/app/orchestrator/tool_registry.py` | Kho **21 ToolCards** kiểm soát quyền gọi công cụ & đọc dữ liệu live từ `:8000` | `ToolCard` (`L19`), `TOOL_CARDS` (`L28`), `ToolRegistry.execute()` (`L206`), các handler `_h_*` (`L250-398`) |
| `ai_service/app/orchestrator/waa_agents.py` | Bộ điều phối Agent FSM (`max 14 bước`, `8 tool`, `7.500ms`) & Copilot Router | `execute_workflow()` (`L122`: **WAA-01..05** luôn dừng ở `PENDING`), `run_copilot()` (`L575`) |
| `ai_service/app/orchestrator/maa_analytics.py` | Semantic BI (không tự sinh SQL) & gom cụm sự cố | `_parse_nlq_intent()` (`L107`), `run_semantic_nlq()` (`L237`: **MAA-01**), `morning_briefing()` (`L408`: **MAA-02**), `period_comparison()` (`L479`: **MAA-03**), `train_and_benchmark_clusters()` (`L529`: **MAA-04**), `get_ai_ops_report()` (`L698`: **MAA-05**) |
| `ai_service/app/orchestrator/llm_client.py` | Pool xoay vòng nhiều Gemini API key, giới hạn timeout & nhánh dự phòng | `GeminiKeyPool` (`L13`), `generate_grounded_text()` (`L64`) |

---

## 8. Tầng Lưu vết, HITL & Giao diện AI

| Tệp | Mục đích chính | Hàm / Class & Dòng code |
| :--- | :--- | :--- |
| `ai_service/app/observability/models.py` | **9 bảng SQLite riêng** trong `ai_service/data/ai_ops.db` | `AITraceRecord` (`L17`), `AIFeedbackRecord` (`L43`), `AIPendingAction` (`L60`), `AIFeatureFlag` (`L86`), `AIClusterLabel` (`L99`), `AIIdempotencyRecord` (`L111`), `AIOkaImpactDecision` (`L123`), `AIIdpRevision` (`L139`), `AIPadAlertDismissal` (`L155`) |
| `ai_service/app/observability/service.py` | Lưu trace, feedback `Accept/Edit/Reject`, duyệt **Maker-Checker** & Idempotency | `record_trace()` (`L34`), `record_feedback()` (`L80`), `create_pending_action()` (`L109`), `decide_pending_action()` (`L215`), `check_idempotency_db()` (`L257`), `save_idp_revision()` (`L387`) |
| `frontend/src/pages/portal/LoginPage.tsx` | Trang đăng nhập cổng nội bộ kèm danh sách bấm điền nhanh 7 tài khoản UAT | `UAT_ACCOUNTS` (`L6-14`), khối `.ts-uat-list` (`L129-151`) |
| `frontend/src/components/PortalAICopilotDrawer.tsx` | Ngăn kéo **Trợ lý AI** 6 tab theo phân quyền vai trò | Phân quyền tab (`L34-55`), `OKA` (`L298-569`), `SRI` (`L570-661`), `IDP` (`L662-909`), `PAD` (`L910-1250`), `WAA & HITL` (`L1251-1384`), `MAA` (`L1385-1616`) |
