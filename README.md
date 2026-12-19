# SmartLogi Operations Platform — Decoupled Stage 1 Web + Stage 2 AI (`FMP_Group9`)

Hệ thống vận hành **SmartLogi** quản lý 3 dịch vụ lõi (`TRANSPORT`, `RENTAL`, `WAREHOUSE`) và công nợ (`FINANCE`), được xây dựng theo **kiến trúc tách 2 dịch vụ độc lập** bám sát Stage 1 Software SRS (`00_Overall_SRS.pdf`..`08_Acceptance_and_Traceability.pdf`) và Stage 2 AI SRS (`00_Overall_Proposal.pdf`, `01_AI_Requirements.pdf`).

> [!WARNING]
> **Môi trường Demo / UAT:** Các tài khoản mặc định bên dưới (`admin / Admin@12345`, `manager / Manager@123`, v.v.) và bộ dữ liệu `ai_service/data/datasets/` chỉ dùng cho trình diễn và kiểm thử cục bộ. Khi triển khai staging/production, bắt buộc đổi toàn bộ mật khẩu, cấu hình `SECRET_PEPPER` ngẫu nhiên và dùng PostgreSQL 16.

---

## 👥 Nhóm Thực Hiện — Group 9 (FPT Software Academy · `HN26_CPL_FU.AI_01`)

- **Nguyễn Thành Trung**
- **Nguyễn Anh Minh**
- **Đào Anh Quân**
- **Nguyễn Hoàng Anh**
- **Bùi Tùng Lâm**

---

## 🏗️ Kiến Trúc Hệ Thống

- **Stage 1 Web Service (`backend/`, cổng `8000`):** FastAPI + SQLAlchemy 2 (`logistics.db` / PostgreSQL 16), **0 phụ thuộc thư viện AI/ML**, chạy độc lập được bằng `--web-only` (`AI-NFR-02`).
- **Stage 2 AI Service (`ai_service/`, cổng `8001`):** Microservice FastAPI riêng biệt (`ai_service/data/ai_ops.db`), giao tiếp với `:8000` qua HTTP REST (`WebApiClient` + `CircuitBreaker`, chuyển tiếp `Bearer JWT`). Triển khai đầy đủ `SRI-01..05`, `OKA-01..04`, `IDP-01..04`, `PAD-01..05`, `WAA-01..05`, `MAA-01..05`, 3 chốt Guardrails (`Gate 0/1/2`) và `AI-NFR-01..10`.
- **Frontend SPA (`frontend/`, Dev `5173` / Nginx `8080`):** React + Vite + TypeScript; **Public Website giữ nguyên 0 widget AI**, Cổng nội bộ tích hợp Copilot Drawer, tra cứu trích dẫn `?code=...`, đồng bộ RAG và bảng `AI Ops & Kill Switch` cho `ADM/MGR`.

---

## 📊 Tóm Tắt Kết Quả Kiểm Chứng (Verified Live Metrics)

| Hạng Mục | Kết Quả Đo Thực Tế |
| :--- | :--- |
| **Stage 1 Web Pytest** (`backend/tests`) | **13/13 PASSED** |
| **Stage 2 AI Pytest** (`ai_service/tests`) | **21/21 PASSED** (bao gồm kiểm tra `0` chunk tiêu đề rỗng & hồi quy RBAC/IDP/LLM) |
| **Stage 5 Live Integration E2E** | **37/37 PASS** (`p50 = 225.56 ms`, `p95 = 1345.45 ms <= 8000 ms`) |
| **OKA Hybrid RAG (`39` docs, `366` chunks, `0` heading-only)** | `Recall@5 = 1.00`, `Template Top-3 = 1.00`, `OOD Abstention = 1.00`, `Version Conflict = 1.00`, `0` ca rò `SUPERSEDED` |
| **PAD ML (Chronological Split)** | `PAD-01` `ROC-AUC = 0.7413` · `PAD-02` `MAE = 2.7600` (`WAPE = 0.4047`) · `PAD-03` `ROC-AUC = 0.7859` (`Lift = 2.667x`) · `PAD-04` `Recall = 1.00` |
| **WAA FSM (`32` kịch bản) & MAA-01 (`64` NLQ)** | `1.00` tuân thủ toàn bộ 5 tiêu chí an toàn; `64/64 = 100%` NLQ (chặn `ADM / NEG-21`) |

Chi tiết bảng đối chứng, ablation và 14 biểu đồ xem tại [docs/REPORT.md](docs/REPORT.md).

---

## 🗂️ Cấu Trúc Thư Mục

```text
FMP_Group9/
├── start.py               # Trình khởi chạy cục bộ (Web :8000 + AI :8001 + Vite :5173)
├── run_local.bat          # Windows: chạy đầy đủ Web + AI + Frontend
├── run_web_only.bat       # Windows: chỉ chạy Stage 1 Web (:8000) khi AI tắt
├── requirements.txt       # Thư viện Stage 1 Web (không chứa AI/ML)
├── docker-compose.yml     # db (Postgres 16) + backend (:8000) + ai_service (:8001) + frontend (:8080)
├── pytest.ini             # Cấu hình pytest mặc định
├── backend/               # Stage 1 Web API (:8000) + backend/tests (13 tests)
├── ai_service/            # Stage 2 AI (:8001), datasets, artifacts, scripts + ai_service/tests (21 tests)
├── frontend/              # React + Vite + TypeScript SPA (cần `npm install && npm run build`)
├── data/                  # Knowledge Base SRS & tài liệu tham khảo đã chuẩn hóa
├── demo/                  # Kịch bản UAT copy-paste & 5 tệp PDF/Ảnh mẫu cho IDP-01..02
├── scripts/               # Công cụ xây dựng knowledge base SRS
└── docs/
    └── REPORT.md          # Báo cáo kỹ thuật GitHub-first (kèm 14 biểu đồ)
```

---

## 🚀 Hướng Dẫn Cài Đặt & Kiểm Thử (Fresh Clone)

### 1. Chạy Kiểm Thử Tự Động
> **Lưu ý quan trọng:** Do `backend/app` và `ai_service/app` đều dùng tên package gốc `app`, hãy chạy hai lệnh `pytest` **tách riêng**:

```bash
# Windows PowerShell
$env:SMARTLOGI_SKIP_AUTO_INSTALL="1"
python -m pytest backend/tests -v
python -m pytest ai_service/tests -v

# Linux / macOS
SMARTLOGI_SKIP_AUTO_INSTALL=1 python -m pytest backend/tests -v
SMARTLOGI_SKIP_AUTO_INSTALL=1 python -m pytest ai_service/tests -v
```

### 2. Chạy Cục Bộ Hoặc Docker
```bash
# Cài frontend dependencies (nếu muốn chạy Vite dev server :5173 hoặc build production)
cd frontend && npm install && npm run build && cd ..

# Chạy đầy đủ Web (:8000) + AI (:8001) + Vite (:5173)
python start.py

# Hoặc chỉ chạy Stage 1 Web (:8000) để kiểm chứng AI-NFR-02
python start.py --web-only

# Hoặc triển khai bằng Docker Compose (PostgreSQL 16 + Backend + AI + Nginx Frontend)
docker compose up --build
```

*(Tùy chọn) Sao chép `.env.example` → `.env` và điền `GEMINI_API_KEYS` nếu muốn bật Live Gemini; khi để trống hệ thống tự chạy `deterministic-grounded-fallback`.*

### 3. Điểm Truy Cập & Tài Khoản UAT Mẫu (`PORTAL`)
- **Web Public (0 widget AI):** `http://localhost:5173` (hoặc `http://127.0.0.1:8000`)
- **Cổng nội bộ:** `http://localhost:5173/portal/login` (hoặc `http://127.0.0.1:8000/portal/login`)
- **Swagger OpenAPI:** `http://127.0.0.1:8000/docs` (Web) · `http://127.0.0.1:8001/docs` (AI)

| Vai trò | Username | Password | Ghi chú phân quyền (`BR-18 / NEG-21`) |
| :--- | :--- | :--- | :--- |
| `ADM` | `admin` | `Admin@12345` | Quản trị tài khoản, CMS, RAG Reindex, Kill Switch & `MAA-05` (bị khóa khỏi `PAD`, `MAA-01..04`, `OKA-04`) |
| `MGR` | `manager` | `Manager@123` | Dashboard, duyệt Pending Actions (`HITL`), `PAD-01..05`, `WAA-01..05`, `MAA-01..05` |
| `SAL` | `sales01` | `Sales@12345` | `SRI-01..05`, `OKA`, `IDP`, `PAD-01/03/05`, `WAA-01..04`, `MAA-01..04` |
| `DSP` | `dispatch01` | `Dispatch@123` | Điều phối, `PAD-01/02/05` (ẩn `PAD-03`), `WAA-02..05` |
| `WHS` | `warehouse01` | `Warehouse@123` | Kho `BR-10/11`, `PAD-04/05`, `WAA-03..05` |
| `FIN` | `finance01` | `Finance@123` | Công nợ `PAD-03/05`, `MAA-01..03`, `WAA-03..05` |

---

## 📄 Tài Liệu Tham Khảo Trong Repo
- [docs/REPORT.md](docs/REPORT.md) — Báo cáo kỹ thuật đầy đủ, bảng thực nghiệm & 14 biểu đồ
- [demo/01_COPY_PASTE_DEMO.md](demo/01_COPY_PASTE_DEMO.md) — Kịch bản kiểm thử theo 6 vai trò & các tệp upload mẫu IDP
- [demo/03_BAN_DO_CODE_AI.md](demo/03_BAN_DO_CODE_AI.md) — Bản đồ mã nguồn chi tiết trong `ai_service/`
