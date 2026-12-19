SMARTLOGI GROUP 9 (FMP_Group9) - THU MUC HUONG DAN DEMO & KIEM THU
=====================================================================

1. LENH BAT HE THONG (chay tai thu muc goc FMP_Group9):
   python start.py                  # Chay du Web (:8000) + AI (:8001) + Vite (:5173)
   python start.py --web-only       # Chi chay Stage 1 Web (:8000) khi khong bat AI (:8001)
   python start.py --lan            # Mo LAN 0.0.0.0 de thiet bi khac truy cap

   Diem truy cap:
   - Web Public (0 widget AI):  http://127.0.0.1:8000/        (hoac :5173/)
   - Cong noi bo (Portal Auth): http://127.0.0.1:8000/portal/login

2. DANG NHAP NHANH THEO VAI TRO (TREN /portal/login):
   Tren man hinh /portal/login da co san danh sach "Tai khoan UAT mau (bam de dien nhanh)":
   bam vao tung dong role la tu dien ten dang nhap + mat khau, chi can bam "Dang nhap":
   - admin        / Admin@12345      (ADM - Quan tri, RAG Reindex, Kill Switch & AI Ops)
   - manager      / Manager@123      (MGR - Du 6/6 tab AI, PAD-01..05, duyet HITL)
   - sales01      / Sales@12345      (SAL - SRI-01..05, WAA-01/03/04 Maker)
   - dispatch01   / Dispatch@123     (DSP - PAD-01/02, OKA-02/04, WAA-02)
   - warehouse01  / Warehouse@123    (WHS - PAD-04 ton am BR-11, IDP-03/04)
   - finance01    / Finance@123      (FIN - IDP-01/02 OCR & PDF, PAD-03, OKA-01)
   - dual_sal_dsp / DualRole@123     (SAL+DSP - Tai khoan kiem 2 vai tro UAT)

3. CAC FILE TRONG THU MUC demo/:
   - 01_COPY_PASTE_DEMO.md      : Kich ban kiem thu & copy-paste du 6 vai tro + ca bay tich cuc/tieu cuc
   - 02_DU_LIEU_DB_DE_DOC.md    : Tong hop du lieu UAT duoc seed vao logistics.db (de doi chieu nhanh)
   - 03_BAN_DO_CODE_AI.md       : Ban do file code + ham + so dong thuc te trong ai_service/ (Stage 2)
   - 04_TONG_HOP_CONG_NGHE_AI.md: Bang doi chieu ML / NLP / OpenCV-Tesseract OCR / RAG / LLM / Agent
   - files_upload\              : 5 tep mau da nang cap cho IDP-01..02:
       * 01_bien_lai_thu_tien_MAU.pdf    (Digital PDF - pypdf)
       * 02_bien_ban_giao_hang_POD_MAU.pdf (Scanned PDF - PyMuPDF + OpenCV + Tesseract)
       * 03_anh_POD_giao_hang_MAU.jpg    (Anh chup nghieng/bong do - OpenCV deskew + OCR)
       * 04_anh_ban_giao_thue_xe_MAU.jpg (Anh ban giao xe - trich bien so 29H-558.12 & km)
       * 05_anh_mo_nhoe_TEST_BLUR.jpg    (Anh cuc mo de test quality gate -> UNKNOWN/Review)
