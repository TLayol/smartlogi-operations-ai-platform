from __future__ import annotations

import json
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    BusinessDocument,
    CmsContent,
    Customer,
    Driver,
    MasterDataItem,
    Payment,
    Quote,
    QuoteLine,
    RentalRecord,
    RequestInteraction,
    ResourceBooking,
    ServiceOrder,
    ServiceRequest,
    TransportTrip,
    User,
    Vehicle,
    WarehouseDocument,
    WarehouseDocumentLine,
    WarehouseLot,
    WarehouseLotLine,
    utcnow,
)
from app.security import hash_password, hash_token, normalize_phone, normalize_plate
from app.services.common import next_code, vn_now, vn_today


def seed_uat_data(db: Session) -> None:
    """Idempotent UAT dataset seeding aligned with 08_Acceptance_and_Traceability.pdf Section 2 & 8.2."""
    if db.execute(select(User).limit(1)).scalar_one_or_none():
        return

    # 1. Users (ADM, MGR, SAL, DSP, WHS, FIN, Dual-role SAL+DSP, LOCKED user)
    users_spec = [
        ("admin", "Quản trị Hệ thống (ADM)", "admin@smartlogi.vn", "Admin@12345", "ADM", "ACTIVE"),
        ("manager", "Nguyễn Minh Quân (MGR)", "mgr@smartlogi.vn", "Manager@123", "MGR", "ACTIVE"),
        ("sales01", "Trần Thu Hà (SAL)", "sal01@smartlogi.vn", "Sales@12345", "SAL", "ACTIVE"),
        ("dispatch01", "Lê Văn Hùng (DSP)", "dsp01@smartlogi.vn", "Dispatch@123", "DSP", "ACTIVE"),
        ("warehouse01", "Phạm Quang Huy (WHS)", "whs01@smartlogi.vn", "Warehouse@123", "WHS", "ACTIVE"),
        ("finance01", "Đặng Thị Lan (FIN)", "fin01@smartlogi.vn", "Finance@123", "FIN", "ACTIVE"),
        ("dual_sal_dsp", "Hoàng Đức Anh (SAL+DSP)", "dual@smartlogi.vn", "DualRole@123", "SAL,DSP", "ACTIVE"),
        ("locked_user", "Tài khoản Bị khóa", "locked@smartlogi.vn", "Locked@12345", "SAL", "LOCKED"),
    ]
    user_map: dict[str, User] = {}
    for uname, dname, email, pwd, roles, st in users_spec:
        u = User(
            username=uname,
            display_name=dname,
            email=email,
            password_hash=hash_password(pwd),
            roles_csv=roles,
            status=st,
            must_change_password=False,
        )
        db.add(u)
        db.flush()
        user_map[uname] = u

    # 2. Master Data (ADM-03 — including 1 INACTIVE item to verify historical snapshot preservation)
    master_items = [
        ("VEHICLE_TYPE", "VAN_1T", "Xe tải van 1 tấn", "Phù hợp giao hàng nội thành, tải trọng 1.000 kg", True),
        ("VEHICLE_TYPE", "TRUCK_2T", "Xe tải thùng kín 2 tấn", "Vận chuyển hàng khô nội địa, tải trọng 2.000 kg", True),
        ("VEHICLE_TYPE", "TRUCK_5T", "Xe tải 5 tấn", "Vận chuyển hàng tuyến tỉnh / công nghiệp, tải trọng 5.000 kg", True),
        ("VEHICLE_TYPE", "TRUCK_10T_LEGACY", "Xe tải 10 tấn (Ngừng khai thác)", "Loại xe cũ đã ngừng khai thác — kiểm thử giữ snapshot lịch sử ADM-03", False),
        ("COUNT_UNIT", "KIEN", "Kiện", "Đơn vị kiểm đếm theo kiện tiêu chuẩn", True),
        ("COUNT_UNIT", "THUNG", "Thùng", "Đơn vị kiểm đếm theo thùng carton", True),
        ("COUNT_UNIT", "PALLET", "Pallet", "Đơn vị kiểm đếm theo pallet", True),
        ("WAREHOUSE_INFO", "KHO-HN-01", "Kho trung chuyển SmartLogi — Long Biên, Hà Nội", "Địa chỉ: Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội. Hotline kho: 024-3868-9999", True),
    ]
    for cat, code, name, desc, active in master_items:
        db.add(MasterDataItem(category=cat, code=code, name=name, description=desc, is_active=active))

    # 3. CMS Public Website Content (PUB-01, PUB-05 — Enrich from cms_pages.json if available)
    from app.config import DATA_DIR
    cms_override_map: dict[str, dict] = {}
    cms_json_path = DATA_DIR / "knowledge_base" / "cms_pages.json"
    if cms_json_path.exists():
        for p in json.loads(cms_json_path.read_text(encoding="utf-8")).get("pages", []):
            cms_override_map[p["slug"]] = p

    cms_items = [
        ("home", "HOME", None, "Vận Tải, Cho Thuê Xe & Kho Bãi Trung Chuyển SmartLogi",
         "Giải pháp vận hành Logistics nội địa minh bạch — 1 đội xe chủ động, 1 kho trung chuyển tiêu chuẩn, tra cứu tiến độ trực tuyến.",
         "<p><strong>SmartLogi</strong> cung cấp ba dịch vụ chuyên biệt: Vận tải hàng hóa nội địa nguyên chuyến, Cho thuê xe vận tải tự lái theo lịch, và Kho bãi trung chuyển ngắn hạn.</p><p>Mọi mức giá hiển thị trên website (nếu có) chỉ mang tính <em>tham khảo</em>; giá chốt chính thức được phát hành qua báo giá đã phê duyệt.</p>",
         "PUBLISHED", 1),
        ("about", "ABOUT", None, "Giới thiệu Công ty SmartLogi",
         "Hồ sơ năng lực, phạm vi vận hành và cam kết dịch vụ.",
         "<p>Công ty TNHH Vận Tải & Kho Bãi SmartLogi vận hành một đội xe tải đa tải trọng từ 1 tấn đến 5 tấn cùng hệ thống kho trung chuyển ngắn hạn tại Hà Nội.</p><ul><li>Giao dịch bằng VND, múi giờ chuẩn Asia/Ho_Chi_Minh.</li><li>Kiểm soát lịch xe, tồn kho và chứng từ điện tử minh bạch.</li></ul>",
         "PUBLISHED", 2),
        ("service-transport", "SERVICE", "TRANSPORT", "Vận tải hàng hóa nội địa",
         "Vận chuyển 1 điểm lấy — 1 điểm giao nguyên chuyến với tài xế chuyên nghiệp và biên bản POD.",
         "<h3>Phạm vi dịch vụ</h3><p>Nhận vận chuyển hàng hóa nội địa theo từng chuyến riêng biệt (1 điểm lấy, 1 điểm giao). Tải trọng đội xe tham khảo từ 1.000 kg đến 5.000 kg.</p><h3>Giá tham khảo</h3><p>Từ 800.000 VND/chuyến nội thành (<em>chỉ là mức tham khảo, không phải báo giá cam kết</em>).</p>",
         "PUBLISHED", 3),
        ("service-rental", "SERVICE", "RENTAL", "Cho thuê xe vận tải tự lái",
         "Thuê xe không kèm tài xế theo khung thời gian đặt trước, bàn giao đầy đủ biên bản tình trạng và số km.",
         "<h3>Phạm vi dịch vụ</h3><p>Cho thuê xe tải không kèm tài xế, mỗi đơn gắn cố định một xe theo khoảng thời gian đặt trước [bắt đầu, kết thúc).</p><h3>Giá tham khảo</h3><p>Từ 1.200.000 VND/ngày cho xe 2 tấn (<em>chỉ là mức tham khảo, không phải báo giá cam kết</em>).</p>",
         "PUBLISHED", 4),
        ("service-warehouse", "SERVICE", "WAREHOUSE", "Kho bãi trung chuyển ngắn hạn",
         "Lưu kho ngắn hạn theo lô và dòng hàng (kiện/thùng/pallet), hỗ trợ nhập nhiều đợt, xuất từng phần và kết nối vận tải.",
         "<h3>Phạm vi dịch vụ</h3><p>Quản lý chặt chẽ theo lô và dòng hàng, không gộp đơn vị khác nhau, không lưu hàng nguy hiểm hoặc kho lạnh kiểm soát nhiệt độ.</p><h3>Giá tham khảo</h3><p>Từ 15.000 VND/pallet/ngày (<em>chỉ là mức tham khảo, không phải báo giá cam kết</em>).</p>",
         "PUBLISHED", 5),
        ("process", "PROCESS", None, "Quy trình 5 bước cung cấp dịch vụ",
         "Từ gửi nhu cầu trực tuyến đến hoàn tất và đối chiếu thanh toán.",
         "<ol><li><strong>Gửi nhu cầu trực tuyến:</strong> Khách gửi thông tin trên website và nhận mã hồ sơ + token tra cứu.</li><li><strong>Tư vấn & Báo giá:</strong> Kinh doanh làm rõ nhu cầu và phát hành báo giá có hiệu lực.</li><li><strong>Xác nhận đơn:</strong> Khi khách chấp thuận, hệ thống sinh đơn dịch vụ và khởi tạo điều phối/kho.</li><li><strong>Thực hiện & Cập nhật mốc:</strong> Điều phối/Kho cập nhật các mốc thực tế kèm bằng chứng điện tử.</li><li><strong>Hoàn tất & Thanh toán:</strong> Đối chiếu chứng từ và hoàn tất công nợ theo đơn.</li></ol>",
         "PUBLISHED", 6),
        ("faq", "FAQ", None, "Câu hỏi thường gặp (FAQ)",
         "Giải đáp về tra cứu hồ sơ, báo giá, đặt xe và lưu kho.",
         "<h3>Tôi có cần tạo tài khoản để đặt dịch vụ không?</h3><p>Không. Bạn chỉ cần điền form yêu cầu trên website và lưu lại Mã hồ sơ + Token tra cứu.</p><h3>Gửi yêu cầu xong có nghĩa là đã giữ xe chưa?</h3><p>Chưa. Yêu cầu gửi thành công chỉ xác nhận công ty đã tiếp nhận nhu cầu để liên hệ báo giá.</p><h3>Làm sao tra cứu tiến độ nếu bị mất Token?</h3><p>Vui lòng gọi hotline 1900-6868 để nhân viên Kinh doanh xác minh người liên hệ và cấp lại token mới.</p>",
         "PUBLISHED", 7),
        ("contact", "CONTACT", None, "Liên hệ & Hỗ trợ khách hàng",
         "Hotline 1900-6868 — Email cskh@smartlogi.vn — Kho Long Biên, Hà Nội.",
         "<p><strong>Công ty TNHH Vận Tải & Kho Bãi SmartLogi</strong></p><p>Hotline: <a href='tel:19006868'>1900-6868</a></p><p>Email: <a href='mailto:cskh@smartlogi.vn'>cskh@smartlogi.vn</a></p><p>Địa chỉ kho trung chuyển: Lô CN2, KCN Sài Đồng B, Long Biên, Hà Nội.</p>",
         "PUBLISHED", 8),
        ("promo-draft-internal", "ABOUT", None, "Bản nháp chương trình ưu đãi Q4 (Chưa công bố)",
         "Nội dung nháp dùng để kiểm thử PUB-01 / NEG-23.",
         "<p>Đây là trang ở trạng thái DRAFT, tuyệt đối không được hiển thị công khai.</p>",
         "DRAFT", 99),
        ("old-holiday-notice", "FAQ", None, "Thông báo lịch nghỉ lễ cũ (Đã ẩn)",
         "Nội dung ở trạng thái HIDDEN dùng kiểm thử PUB-01 / NEG-23.",
         "<p>Trang đã ẩn, tuyệt đối không hiển thị công khai.</p>",
         "HIDDEN", 98),
    ]
    for slug, ptype, stype, title, summary, html, st, order_no in cms_items:
        ov = cms_override_map.get(slug)
        db.add(
            CmsContent(
                slug=slug,
                page_type=ptype,
                service_type=stype,
                title=ov["title"] if ov else title,
                summary=ov["summary"] if ov else summary,
                content_html=ov["content_html"] if ov else html,
                status=st,
                display_order=order_no,
                updated_by_id=user_map["admin"].id,
            )
        )

    # 4. Business Documents Registry (SRS Sec 8.2 — Load full 39-doc Knowledge Base if built, else inline minimal set)
    kb_json = DATA_DIR / "knowledge_base" / "documents.json"
    if kb_json.exists():
        kb_docs = json.loads(kb_json.read_text(encoding="utf-8")).get("documents", [])
        for d in kb_docs:
            db.add(
                BusinessDocument(
                    doc_code=d["doc_code"],
                    doc_version=d["doc_version"],
                    doc_type=d["doc_type"],
                    title=d["title"],
                    status=d["status"],
                    visibility=d["visibility"],
                    allowed_roles_csv=",".join(d.get("allowed_roles", [])),
                    applies_to=d.get("applies_to", ""),
                    content_md=d["content_md"].strip(),
                )
            )
    else:
        docs_spec = [
            ("ORG-COM-001", "1.0", "ORG", "Hồ sơ công ty và danh mục ba dịch vụ", "ACTIVE", "PUBLIC", "SAL,DSP,WHS,FIN,MGR,ADM", "PUB-01",
             "Công ty SmartLogi vận hành 1 đội xe nội địa và 1 kho trung chuyển ngắn hạn. Giao dịch VND, múi giờ Asia/Ho_Chi_Minh. Hồ sơ này không dùng để suy ra giá chốt, lịch xe trống hay tồn kho hiện thời."),
            ("POL-TRN-001", "2.0", "POL", "Chính sách vận tải hàng hóa", "ACTIVE", "INTERNAL", "DSP,SAL,MGR", "TRN-02..05",
             "Bắt buộc xe ACTIVE đủ tải trọng, kiểm tra trùng lịch dùng chung [start, end) với thuê xe, chặn bắt đầu nếu xe chưa trả thực tế (BR-09), và bắt buộc tệp POD (PDF/JPG/PNG <= 5MB) khi xác nhận DELIVERED."),
        ]
        for code, ver, dtype, title, st, vis, roles, applies, content in docs_spec:
            db.add(
                BusinessDocument(
                    doc_code=code,
                    doc_version=ver,
                    doc_type=dtype,
                    title=title,
                    status=st,
                    visibility=vis,
                    allowed_roles_csv=roles,
                    applies_to=applies,
                    content_md=content,
                )
            )

    # 5. Customers (10 records aligned with File 08: Individual, Company, Inactive, Duplicate-phone demo)
    cust_spec = [
        ("COMPANY", "Công ty CP Thiết Bị Điện Minh Long", "Nguyễn Văn Minh", "0912345678", "minh@minhlong.vn", "KCN Thăng Long, Đông Anh, Hà Nội", "ACTIVE", None),
        ("COMPANY", "Công ty TNHH Thực Phẩm Sạch Bảo An", "Trần Thị Mai", "0988776655", "mai@baoanfood.vn", "KCN VSIP, Bắc Ninh", "ACTIVE", None),
        ("INDIVIDUAL", "Lê Hoàng Nam", "Lê Hoàng Nam", "0905112233", "nam.le@gmail.com", "Cầu Giấy, Hà Nội", "ACTIVE", None),
        ("COMPANY", "Công ty TNHH Thương Mại Đại Phát (Chi nhánh 2)", "Phạm Quốc Bảo", "0912345678", "cn2@daiphat.vn", "Gia Lâm, Hà Nội", "ACTIVE", "Cùng đầu mối mua hàng với Minh Long nhưng pháp nhân riêng"),
        ("COMPANY", "Công ty TNHH Vật Liệu Cũ Ngừng Giao Dịch", "Vũ Đình Trọng", "0933445566", "old@vatlieu.vn", "Hà Đông, Hà Nội", "INACTIVE", None),
        ("COMPANY", "Công ty CP Nội Thất Gỗ Việt", "Đỗ Mạnh Cường", "0914556677", "cuong@goviet.vn", "KCN Quang Minh, Mê Linh, Hà Nội", "ACTIVE", None),
        ("COMPANY", "Công ty TNHH Dược Phẩm Khô Trường Thịnh", "Ngô Thanh Hương", "0966112233", "huong@truongthinh.vn", "Hoàng Mai, Hà Nội", "ACTIVE", None),
        ("INDIVIDUAL", "Bùi Đức Thành", "Bùi Đức Thành", "0975334455", "thanh.bui@gmail.com", "Long Biên, Hà Nội", "ACTIVE", None),
        ("COMPANY", "Công ty TNHH Cơ Khí Chính Xác Bắc Bộ", "Hoàng Tuấn Kiệt", "0983221144", "kiet@cokhibacbo.vn", "KCN Phố Nối A, Hưng Yên", "ACTIVE", None),
        ("COMPANY", "Công ty CP Hàng Tiêu Dùng Phương Đông", "Lý Minh Trang", "0904998877", "trang@phuongdong.vn", "Thanh Xuân, Hà Nội", "ACTIVE", None),
    ]
    cust_map: list[Customer] = []
    for ctype, name, cname, phone, email, addr, st, dnote in cust_spec:
        c = Customer(
            code=next_code(db, "CUS"),
            customer_type=ctype,
            name=name,
            contact_name=cname,
            phone=phone,
            phone_normalized=normalize_phone(phone),
            email=email,
            address=addr,
            status=st,
            duplicate_note=dnote,
        )
        db.add(c)
        db.flush()
        cust_map.append(c)

    # 6. Vehicles (6 vehicles across 3 capacities, ACTIVE/MAINTENANCE/INACTIVE) & 4 Drivers (1 INACTIVE)
    veh_spec = [
        ("29C-101.11", "VAN_1T", 1000.0, "Xe van 1 tấn giao nội thành", "ACTIVE"),
        ("29C-202.22", "TRUCK_2T", 2000.0, "Xe tải thùng kín 2 tấn #1", "ACTIVE"),
        ("29C-203.33", "TRUCK_2T", 2000.0, "Xe tải thùng kín 2 tấn #2", "ACTIVE"),
        ("29H-504.44", "TRUCK_5T", 5000.0, "Xe tải 5 tấn tuyến tỉnh #1", "ACTIVE"),
        ("29H-505.55", "TRUCK_5T", 5000.0, "Xe tải 5 tấn đang bảo dưỡng định kỳ", "MAINTENANCE"),
        ("29C-999.99", "TRUCK_2T", 2000.0, "Xe cũ đã ngừng vận hành", "INACTIVE"),
    ]
    veh_map: dict[str, Vehicle] = {}
    for plate, vtype, cap, desc, st in veh_spec:
        v = Vehicle(plate_number=plate, plate_normalized=normalize_plate(plate), vehicle_type_code=vtype, capacity_kg=cap, description=desc, status=st)
        db.add(v)
        db.flush()
        veh_map[plate] = v

    drv_spec = [
        ("Nguyễn Văn Tài", "0911000001", "ACTIVE"),
        ("Trần Quốc Việt", "0911000002", "ACTIVE"),
        ("Hoàng Văn Dũng", "0911000003", "ACTIVE"),
        ("Phạm Văn Nghỉ (Đã nghỉ việc)", "0911000004", "INACTIVE"),
    ]
    drv_list: list[Driver] = []
    for dname, dphone, dst in drv_spec:
        d = Driver(code=next_code(db, "DRV", pad=3), name=dname, phone=dphone, status=dst)
        db.add(d)
        db.flush()
        drv_list.append(d)

    # 7. Seed sample Requests + Quotes + Orders + Warehouse Lot + Payments (File 08 Sec 2 UAT Complete)
    now = utcnow()
    yr = vn_now().year
    today = vn_today()

    # Demo Request 1 (NEW from WEBSITE, known demo token for easy UAT lookup test)
    demo_token_1 = "demo-track-token-smartlogi-2026-0001"
    req_new = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="TRANSPORT",
        source="WEBSITE",
        status="NEW",
        contact_org_name="Công ty TNHH Điện Tử Ánh Dương",
        contact_name="Nguyễn Quang Vinh",
        contact_phone="0977889900",
        contact_email="vinh@anhduong.vn",
        note="Cần xe thùng kín chống nước.",
        consent_accepted=True,
        initial_payload_json=json.dumps({"service_type": "TRANSPORT", "pickup_address": "KCN Bắc Thăng Long, Hà Nội", "delivery_address": "Cảng Đình Vũ, Hải Phòng", "weight_kg": 1500}, ensure_ascii=False),
        service_details_json=json.dumps({"pickup_address": "KCN Bắc Thăng Long, Hà Nội", "delivery_address": "Cảng Đình Vũ, Hải Phòng", "cargo_description": "Linh kiện điện tử đóng thùng", "weight_kg": 1500, "planned_pickup_at": (now + timedelta(days=2)).isoformat()}, ensure_ascii=False),
        tracking_token_hash=hash_token(demo_token_1),
        tracking_token_issued_at=now,
    )
    db.add(req_new)

    # -------------------------------------------------------------------------
    # 7A. Additional File 08 UAT Orders (inserted BEFORE primary interactive demo
    # orders so items[0] in DESC queries preserves Stage 1 UAT order semantics)
    # -------------------------------------------------------------------------

    # UAT-TRN-2: TRANSPORT (COMPLETED + PAID + RELEASED past booking)
    req_trn2 = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="TRANSPORT",
        source="INTERNAL",
        status="CONFIRMED",
        contact_org_name=cust_map[5].name,
        contact_name=cust_map[5].contact_name,
        contact_phone=cust_map[5].phone,
        customer_id=cust_map[5].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        initial_payload_json=json.dumps({"source": "INTERNAL"}, ensure_ascii=False),
        service_details_json=json.dumps({"pickup_address": "KCN Quang Minh, Hà Nội", "delivery_address": "KCN Đình Vũ, Hải Phòng", "cargo_description": "Đồ gỗ nội thất xuất khẩu", "weight_kg": 1800}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-ord-uat-trn2"),
        tracking_token_issued_at=now - timedelta(days=6),
    )
    db.add(req_trn2)
    db.flush()
    q_trn2 = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_trn2.id,
        customer_id=cust_map[5].id,
        service_type="TRANSPORT",
        version_number=1,
        valid_until=today,
        total_amount_vnd=2800000,
        status="ACCEPTED",
        response_channel="EMAIL",
        response_note="Khách chốt cước tuyến Hải Phòng",
        responded_at=now - timedelta(days=5),
        responded_by_id=user_map["sales01"].id,
        created_by_id=user_map["sales01"].id,
    )
    q_trn2.lines.append(QuoteLine(description="Vận tải xe 2 tấn Hà Nội – Hải Phòng", quantity=1, unit_label="chuyến", unit_price_vnd=2800000, line_total_vnd=2800000))
    db.add(q_trn2)
    db.flush()
    ord_trn2 = ServiceOrder(
        code=next_code(db, f"ORD-{yr}"),
        request_id=req_trn2.id,
        quote_id=q_trn2.id,
        quote_version=1,
        customer_id=cust_map[5].id,
        service_type="TRANSPORT",
        status="COMPLETED",
        quoted_total_vnd=2800000,
        payment_due_date=today + timedelta(days=3),
        committed_start=now - timedelta(days=5),
        committed_end=now - timedelta(days=4),
        completed_at=now - timedelta(days=4),
        snapshot_json=json.dumps({"customer": cust_map[5].name, "quote": q_trn2.code}, ensure_ascii=False),
        confirmed_by_id=user_map["sales01"].id,
    )
    db.add(ord_trn2)
    db.flush()
    trip_trn2 = TransportTrip(
        code=next_code(db, f"TRN-{yr}"),
        order_id=ord_trn2.id,
        status="COMPLETED",
        pickup_address="KCN Quang Minh, Hà Nội",
        delivery_address="KCN Đình Vũ, Hải Phòng",
        sender_contact="Đỗ Mạnh Cường",
        receiver_contact="Kho Cảng Hải Phòng",
        cargo_description="Đồ gỗ nội thất xuất khẩu",
        weight_kg=1800.0,
        actual_weight_kg=1800.0,
        planned_start=ord_trn2.committed_start,
        planned_end=ord_trn2.committed_end,
        vehicle_id=veh_map["29C-202.22"].id,
        driver_id=drv_list[0].id,
        picked_up_at=now - timedelta(days=5),
        picked_up_logged_at=now - timedelta(days=5),
        pickup_handover_person="Đỗ Mạnh Cường",
        in_transit_at=now - timedelta(days=5) + timedelta(hours=1),
        in_transit_logged_at=now - timedelta(days=5) + timedelta(hours=1),
        delivered_at=now - timedelta(days=4) - timedelta(hours=2),
        delivered_logged_at=now - timedelta(days=4) - timedelta(hours=2),
        delivery_receiver_name="Thủ kho Hải Phòng",
        delivery_result_note="Giao đủ nguyên kiện kèm POD",
        completed_at=now - timedelta(days=4),
        actual_release_at=now - timedelta(days=4),
    )
    db.add(trip_trn2)
    db.flush()
    db.add(
        ResourceBooking(
            vehicle_id=veh_map["29C-202.22"].id,
            driver_id=drv_list[0].id,
            source_type="TRANSPORT",
            source_id=trip_trn2.id,
            order_id=ord_trn2.id,
            start_time=now - timedelta(days=5),
            end_time=now - timedelta(days=4),
            status="RELEASED",
            actual_start_time=now - timedelta(days=5),
            actual_release_time=now - timedelta(days=4),
        )
    )
    db.add(
        Payment(
            code=next_code(db, f"PAY-{yr}"),
            order_id=ord_trn2.id,
            record_type="RECEIPT",
            status="POSTED",
            amount_vnd=2800000,
            paid_at=now - timedelta(days=3),
            method="BANK_TRANSFER",
            bank_reference="VCB-UAT-PAID-002",
            note="Thanh toán đủ 100% đơn hoàn tất",
            created_by_id=user_map["finance01"].id,
        )
    )

    # UAT-TRN-3: TRANSPORT (CANCELLED + PAY-03 REVERSED payment pair)
    req_trn3 = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="TRANSPORT",
        source="INTERNAL",
        status="CONFIRMED",
        contact_org_name=cust_map[6].name,
        contact_name=cust_map[6].contact_name,
        contact_phone=cust_map[6].phone,
        customer_id=cust_map[6].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        initial_payload_json=json.dumps({"source": "INTERNAL"}, ensure_ascii=False),
        service_details_json=json.dumps({"pickup_address": "Hoàng Mai, Hà Nội", "delivery_address": "TP. Nam Định", "cargo_description": "Dược phẩm khô", "weight_kg": 900}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-ord-uat-trn3"),
        tracking_token_issued_at=now - timedelta(days=3),
    )
    db.add(req_trn3)
    db.flush()
    q_trn3 = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_trn3.id,
        customer_id=cust_map[6].id,
        service_type="TRANSPORT",
        version_number=1,
        valid_until=today + timedelta(days=4),
        total_amount_vnd=1600000,
        status="ACCEPTED",
        response_channel="PHONE",
        response_note="Khách chốt trước khi đổi lịch",
        responded_at=now - timedelta(days=3),
        responded_by_id=user_map["sales01"].id,
        created_by_id=user_map["sales01"].id,
    )
    q_trn3.lines.append(QuoteLine(description="Vận chuyển xe van 1 tấn Hà Nội – Nam Định", quantity=1, unit_label="chuyến", unit_price_vnd=1600000, line_total_vnd=1600000))
    db.add(q_trn3)
    db.flush()
    ord_trn3 = ServiceOrder(
        code=next_code(db, f"ORD-{yr}"),
        request_id=req_trn3.id,
        quote_id=q_trn3.id,
        quote_version=1,
        customer_id=cust_map[6].id,
        service_type="TRANSPORT",
        status="CANCELLED",
        quoted_total_vnd=1600000,
        payment_due_date=today + timedelta(days=5),
        committed_start=now + timedelta(days=1),
        committed_end=now + timedelta(days=1, hours=6),
        cancel_reason="Khách hủy chuyến trước khi điều phối xe",
        cancelled_by_id=user_map["manager"].id,
        cancelled_at=now - timedelta(days=2),
        snapshot_json=json.dumps({"customer": cust_map[6].name, "quote": q_trn3.code}, ensure_ascii=False),
        confirmed_by_id=user_map["sales01"].id,
    )
    db.add(ord_trn3)
    db.flush()
    db.add(
        TransportTrip(
            code=next_code(db, f"TRN-{yr}"),
            order_id=ord_trn3.id,
            status="CANCELLED",
            pickup_address="Hoàng Mai, Hà Nội",
            delivery_address="TP. Nam Định",
            sender_contact="Ngô Thanh Hương",
            receiver_contact="Chi nhánh Nam Định",
            cargo_description="Dược phẩm khô",
            weight_kg=900.0,
            planned_start=ord_trn3.committed_start,
            planned_end=ord_trn3.committed_end,
        )
    )
    p_rev_orig = Payment(
        code=next_code(db, f"PAY-{yr}"),
        order_id=ord_trn3.id,
        record_type="RECEIPT",
        status="REVERSED",
        amount_vnd=1600000,
        paid_at=now - timedelta(days=3),
        method="BANK_TRANSFER",
        bank_reference="VCB-UAT-ERR-003",
        note="Thu nhầm chứng từ đơn hủy",
        created_by_id=user_map["finance01"].id,
    )
    db.add(p_rev_orig)
    db.flush()
    db.add(
        Payment(
            code=next_code(db, f"REV-{yr}"),
            order_id=ord_trn3.id,
            record_type="REVERSAL",
            status="POSTED",
            amount_vnd=1600000,
            paid_at=now - timedelta(days=2),
            method="BANK_TRANSFER",
            bank_reference="VCB-UAT-ERR-003",
            reversed_payment_id=p_rev_orig.id,
            reversal_reason="Đảo giao dịch thu nhầm trước khi hủy đơn PAY-03",
            created_by_id=user_map["finance01"].id,
        )
    )

    # UAT-RNT-2: RENTAL (IN_PROGRESS / HANDED_OVER with active IN_USE booking on 29C-203.33 -> live BR-07/BR-09 demo)
    req_rnt2 = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="RENTAL",
        source="INTERNAL",
        status="CONFIRMED",
        contact_org_name=cust_map[3].name,
        contact_name=cust_map[3].contact_name,
        contact_phone=cust_map[3].phone,
        customer_id=cust_map[3].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        initial_payload_json=json.dumps({"source": "INTERNAL"}, ensure_ascii=False),
        service_details_json=json.dumps({"vehicle_type_code": "TRUCK_2T", "desired_capacity_kg": 2000, "rental_purpose": "Giao hàng sự kiện 3 ngày"}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-ord-uat-rnt2"),
        tracking_token_issued_at=now - timedelta(days=2),
    )
    db.add(req_rnt2)
    db.flush()
    q_rnt2 = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_rnt2.id,
        customer_id=cust_map[3].id,
        service_type="RENTAL",
        version_number=1,
        valid_until=today + timedelta(days=5),
        total_amount_vnd=3600000,
        status="ACCEPTED",
        response_channel="PHONE",
        response_note="Khách thuê xe 2 tấn 3 ngày",
        responded_at=now - timedelta(days=2),
        responded_by_id=user_map["sales01"].id,
        created_by_id=user_map["sales01"].id,
    )
    q_rnt2.lines.append(QuoteLine(description="Thuê xe tải 2 tấn tự lái (3 ngày)", quantity=3, unit_label="ngày", unit_price_vnd=1200000, line_total_vnd=3600000))
    db.add(q_rnt2)
    db.flush()
    ord_rnt2 = ServiceOrder(
        code=next_code(db, f"ORD-{yr}"),
        request_id=req_rnt2.id,
        quote_id=q_rnt2.id,
        quote_version=1,
        customer_id=cust_map[3].id,
        service_type="RENTAL",
        status="IN_PROGRESS",
        quoted_total_vnd=3600000,
        payment_due_date=today + timedelta(days=4),
        committed_start=now - timedelta(days=1),
        committed_end=now + timedelta(days=2),
        snapshot_json=json.dumps({"customer": cust_map[3].name, "quote": q_rnt2.code}, ensure_ascii=False),
        confirmed_by_id=user_map["sales01"].id,
    )
    db.add(ord_rnt2)
    db.flush()
    rent2 = RentalRecord(
        code=next_code(db, f"RNT-{yr}"),
        order_id=ord_rnt2.id,
        status="HANDED_OVER",
        requested_vehicle_type="TRUCK_2T",
        requested_min_capacity_kg=2000.0,
        purpose="Giao hàng sự kiện 3 ngày",
        planned_start=ord_rnt2.committed_start,
        planned_end=ord_rnt2.committed_end,
        vehicle_id=veh_map["29C-203.33"].id,
        handover_at=now - timedelta(days=1),
        handover_logged_at=now - timedelta(days=1),
        handover_receiver_name="Phạm Quốc Bảo",
        handover_km=21000.0,
        handover_fuel_note="Đầy bình",
        handover_body_condition="Nguyên vẹn",
        handover_accessories="Đủ đăng kiểm & bảo hiểm",
        handover_by_id=user_map["dispatch01"].id,
    )
    db.add(rent2)
    db.flush()
    bk_rnt2 = ResourceBooking(
        vehicle_id=veh_map["29C-203.33"].id,
        driver_id=None,
        source_type="RENTAL",
        source_id=rent2.id,
        order_id=ord_rnt2.id,
        start_time=ord_rnt2.committed_start,
        end_time=ord_rnt2.committed_end,
        status="IN_USE",
        actual_start_time=now - timedelta(days=1),
    )
    db.add(bk_rnt2)
    db.flush()
    rent2.active_booking_id = bk_rnt2.id
    db.add(
        Payment(
            code=next_code(db, f"PAY-{yr}"),
            order_id=ord_rnt2.id,
            record_type="RECEIPT",
            status="POSTED",
            amount_vnd=1500000,
            paid_at=now - timedelta(hours=12),
            method="CASH",
            note="Thu một phần tiền thuê xe",
            created_by_id=user_map["finance01"].id,
        )
    )

    # UAT-RNT-3: RENTAL (COMPLETED + PARTIALLY_PAID + OVERDUE -> BR-06 demo!)
    req_rnt3 = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="RENTAL",
        source="INTERNAL",
        status="CONFIRMED",
        contact_org_name=cust_map[8].name,
        contact_name=cust_map[8].contact_name,
        contact_phone=cust_map[8].phone,
        customer_id=cust_map[8].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        initial_payload_json=json.dumps({"source": "INTERNAL"}, ensure_ascii=False),
        service_details_json=json.dumps({"vehicle_type_code": "TRUCK_5T", "desired_capacity_kg": 5000, "rental_purpose": "Chuyển máy công nghiệp 2 ngày"}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-ord-uat-rnt3"),
        tracking_token_issued_at=now - timedelta(days=8),
    )
    db.add(req_rnt3)
    db.flush()
    q_rnt3 = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_rnt3.id,
        customer_id=cust_map[8].id,
        service_type="RENTAL",
        version_number=1,
        valid_until=today,
        total_amount_vnd=2400000,
        status="ACCEPTED",
        response_channel="EMAIL",
        response_note="Chốt thuê xe 5 tấn 2 ngày",
        responded_at=now - timedelta(days=8),
        responded_by_id=user_map["sales01"].id,
        created_by_id=user_map["sales01"].id,
    )
    q_rnt3.lines.append(QuoteLine(description="Thuê xe tải 5 tấn tự lái (2 ngày)", quantity=2, unit_label="ngày", unit_price_vnd=1200000, line_total_vnd=2400000))
    db.add(q_rnt3)
    db.flush()
    ord_rnt3 = ServiceOrder(
        code=next_code(db, f"ORD-{yr}"),
        request_id=req_rnt3.id,
        quote_id=q_rnt3.id,
        quote_version=1,
        customer_id=cust_map[8].id,
        service_type="RENTAL",
        status="COMPLETED",
        quoted_total_vnd=2400000,
        payment_due_date=today - timedelta(days=4),
        committed_start=now - timedelta(days=7),
        committed_end=now - timedelta(days=5),
        completed_at=now - timedelta(days=5),
        snapshot_json=json.dumps({"customer": cust_map[8].name, "quote": q_rnt3.code}, ensure_ascii=False),
        confirmed_by_id=user_map["sales01"].id,
    )
    db.add(ord_rnt3)
    db.flush()
    rent3 = RentalRecord(
        code=next_code(db, f"RNT-{yr}"),
        order_id=ord_rnt3.id,
        status="COMPLETED",
        requested_vehicle_type="TRUCK_5T",
        requested_min_capacity_kg=5000.0,
        purpose="Chuyển máy công nghiệp 2 ngày",
        planned_start=ord_rnt3.committed_start,
        planned_end=ord_rnt3.committed_end,
        vehicle_id=veh_map["29H-504.44"].id,
        handover_at=now - timedelta(days=7),
        handover_logged_at=now - timedelta(days=7),
        handover_receiver_name="Hoàng Tuấn Kiệt",
        handover_km=32000.0,
        handover_fuel_note="Đầy bình",
        handover_body_condition="Nguyên vẹn",
        handover_accessories="Đủ phụ kiện",
        handover_by_id=user_map["dispatch01"].id,
        return_at=now - timedelta(days=5),
        return_logged_at=now - timedelta(days=5),
        return_person_name="Hoàng Tuấn Kiệt",
        return_km=32410.0,
        return_fuel_note="Đầy bình",
        return_body_condition="Tốt",
        return_accessories="Đủ phụ kiện",
        return_by_id=user_map["dispatch01"].id,
        late_minutes=0,
        completed_at=now - timedelta(days=5),
    )
    db.add(rent3)
    db.flush()
    db.add(
        ResourceBooking(
            vehicle_id=veh_map["29H-504.44"].id,
            driver_id=None,
            source_type="RENTAL",
            source_id=rent3.id,
            order_id=ord_rnt3.id,
            start_time=now - timedelta(days=7),
            end_time=now - timedelta(days=5),
            status="RELEASED",
            actual_start_time=now - timedelta(days=7),
            actual_release_time=now - timedelta(days=5),
        )
    )
    db.add(
        Payment(
            code=next_code(db, f"PAY-{yr}"),
            order_id=ord_rnt3.id,
            record_type="RECEIPT",
            status="POSTED",
            amount_vnd=1000000,
            paid_at=now - timedelta(days=5),
            method="CASH",
            note="Mới thu 1 triệu, đơn đã COMPLETED nhưng còn nợ quá hạn (BR-06)",
            created_by_id=user_map["finance01"].id,
        )
    )

    # UAT-WHS-2: WAREHOUSE (IN_PROGRESS / IN_STORAGE — Multi-inbound + Partial Outbound + WHS-05 Adjustment)
    req_whs2 = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="WAREHOUSE",
        source="INTERNAL",
        status="CONFIRMED",
        contact_org_name=cust_map[9].name,
        contact_name=cust_map[9].contact_name,
        contact_phone=cust_map[9].phone,
        customer_id=cust_map[9].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        initial_payload_json=json.dumps({"source": "INTERNAL"}, ensure_ascii=False),
        service_details_json=json.dumps({"cargo_description": "Đồ gia dụng đóng thùng nhiều đợt"}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-ord-uat-whs2"),
        tracking_token_issued_at=now - timedelta(days=4),
    )
    db.add(req_whs2)
    db.flush()
    q_whs2 = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_whs2.id,
        customer_id=cust_map[9].id,
        service_type="WAREHOUSE",
        version_number=1,
        valid_until=today + timedelta(days=7),
        total_amount_vnd=3800000,
        status="ACCEPTED",
        response_channel="EMAIL",
        response_note="Chốt lưu kho 80 thùng gia dụng",
        responded_at=now - timedelta(days=4),
        responded_by_id=user_map["sales01"].id,
        created_by_id=user_map["sales01"].id,
    )
    q_whs2.lines.append(QuoteLine(description="Lưu kho trung chuyển 80 thùng gia dụng", quantity=1, unit_label="lô", unit_price_vnd=3800000, line_total_vnd=3800000))
    db.add(q_whs2)
    db.flush()
    ord_whs2 = ServiceOrder(
        code=next_code(db, f"ORD-{yr}"),
        request_id=req_whs2.id,
        quote_id=q_whs2.id,
        quote_version=1,
        customer_id=cust_map[9].id,
        service_type="WAREHOUSE",
        status="IN_PROGRESS",
        quoted_total_vnd=3800000,
        payment_due_date=today + timedelta(days=6),
        committed_start=now - timedelta(days=4),
        committed_end=now + timedelta(days=10),
        snapshot_json=json.dumps({"customer": cust_map[9].name, "quote": q_whs2.code}, ensure_ascii=False),
        confirmed_by_id=user_map["sales01"].id,
    )
    db.add(ord_whs2)
    db.flush()
    lot_whs2 = WarehouseLot(
        code=next_code(db, f"LOT-{yr}"),
        order_id=ord_whs2.id,
        customer_id=cust_map[9].id,
        status="IN_STORAGE",
        first_inbound_at=now - timedelta(days=4),
        storage_notes="Nhập 2 đợt, đã có phiếu điều chỉnh WHS-05.",
    )
    db.add(lot_whs2)
    db.flush()
    ll_whs2 = WarehouseLotLine(lot_id=lot_whs2.id, item_code="GD-001", item_name="Thùng đồ gia dụng inox", unit_code="THUNG", unit_name_snapshot="Thùng", expected_qty=80, weight_kg=640.0)
    db.add(ll_whs2)
    db.flush()
    whs2_in1 = WarehouseDocument(
        code=next_code(db, f"WHD-{yr}"),
        lot_id=lot_whs2.id,
        doc_type="INBOUND",
        status="POSTED",
        occurred_at=now - timedelta(days=4),
        counterparty_name="Lý Minh Trang",
        destination_or_note="Nhập kho đợt 1",
        created_by_id=user_map["warehouse01"].id,
        posted_by_id=user_map["warehouse01"].id,
        posted_at=now - timedelta(days=4),
    )
    whs2_in1.lines.append(WarehouseDocumentLine(lot_line_id=ll_whs2.id, quantity=50, condition_note="Tốt"))
    whs2_in2 = WarehouseDocument(
        code=next_code(db, f"WHD-{yr}"),
        lot_id=lot_whs2.id,
        doc_type="INBOUND",
        status="POSTED",
        occurred_at=now - timedelta(days=3),
        counterparty_name="Lý Minh Trang",
        destination_or_note="Nhập kho đợt 2",
        created_by_id=user_map["warehouse01"].id,
        posted_by_id=user_map["warehouse01"].id,
        posted_at=now - timedelta(days=3),
    )
    whs2_in2.lines.append(WarehouseDocumentLine(lot_line_id=ll_whs2.id, quantity=30, condition_note="Tốt"))
    whs2_out1 = WarehouseDocument(
        code=next_code(db, f"WHD-{yr}"),
        lot_id=lot_whs2.id,
        doc_type="OUTBOUND",
        status="POSTED",
        occurred_at=now - timedelta(days=2),
        counterparty_name="Đại lý Long Biên",
        destination_or_note="Xuất một phần 45 thùng",
        created_by_id=user_map["warehouse01"].id,
        posted_by_id=user_map["warehouse01"].id,
        posted_at=now - timedelta(days=2),
    )
    whs2_out1.lines.append(WarehouseDocumentLine(lot_line_id=ll_whs2.id, quantity=45, condition_note="Nguyên vẹn"))
    db.add_all([whs2_in1, whs2_in2, whs2_out1])
    db.flush()
    whs2_adj_post = WarehouseDocument(
        code=next_code(db, f"WHD-{yr}"),
        lot_id=lot_whs2.id,
        doc_type="ADJUSTMENT_OUT_RESTORE",
        status="POSTED",
        occurred_at=now - timedelta(days=1),
        counterparty_name="Nội bộ kho Long Biên",
        discrepancy_reason="Kiểm đếm lại phát hiện ghi thừa 5 thùng khi xuất kho WHS-05",
        source_document_id=whs2_out1.id,
        created_by_id=user_map["warehouse01"].id,
        posted_by_id=user_map["manager"].id,
        posted_at=now - timedelta(days=1),
        approved_by_id=user_map["manager"].id,
        approval_note="Đã đối chiếu biên bản kiểm kê (tồn hiện tại = 40 thùng)",
    )
    whs2_adj_post.lines.append(WarehouseDocumentLine(lot_line_id=ll_whs2.id, quantity=5, condition_note="Hoàn tồn kiểm kê"))
    whs2_adj_pend = WarehouseDocument(
        code=next_code(db, f"WHD-{yr}"),
        lot_id=lot_whs2.id,
        doc_type="ADJUSTMENT_IN_REDUCE",
        status="PENDING_APPROVAL",
        occurred_at=now - timedelta(hours=3),
        counterparty_name="Nội bộ kho Long Biên",
        discrepancy_reason="Chờ MGR duyệt giảm 8 thùng nhập đợt 2 do kiểm đếm lại WHS-05",
        source_document_id=whs2_in2.id,
        created_by_id=user_map["warehouse01"].id,
    )
    whs2_adj_pend.lines.append(WarehouseDocumentLine(lot_line_id=ll_whs2.id, quantity=8, condition_note="Chờ MGR duyệt"))
    db.add_all([whs2_adj_post, whs2_adj_pend])

    # UAT-WHS-3: WAREHOUSE (IN_PROGRESS / IN_STORAGE with stock == 0 awaiting explicit WHS-06 close + PAID)
    req_whs3 = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="WAREHOUSE",
        source="INTERNAL",
        status="CONFIRMED",
        contact_org_name=cust_map[0].name,
        contact_name=cust_map[0].contact_name,
        contact_phone=cust_map[0].phone,
        customer_id=cust_map[0].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        initial_payload_json=json.dumps({"source": "INTERNAL"}, ensure_ascii=False),
        service_details_json=json.dumps({"cargo_description": "Kiện thiết bị đã xuất hết chờ đóng lô WHS-06"}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-ord-uat-whs3"),
        tracking_token_issued_at=now - timedelta(days=5),
    )
    db.add(req_whs3)
    db.flush()
    q_whs3 = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_whs3.id,
        customer_id=cust_map[0].id,
        service_type="WAREHOUSE",
        version_number=1,
        valid_until=today + timedelta(days=5),
        total_amount_vnd=2200000,
        status="ACCEPTED",
        response_channel="IN_PERSON",
        response_note="Chốt lưu kho 40 kiện thiết bị",
        responded_at=now - timedelta(days=5),
        responded_by_id=user_map["sales01"].id,
        created_by_id=user_map["sales01"].id,
    )
    q_whs3.lines.append(QuoteLine(description="Lưu kho trung chuyển 40 kiện thiết bị điện", quantity=1, unit_label="lô", unit_price_vnd=2200000, line_total_vnd=2200000))
    db.add(q_whs3)
    db.flush()
    ord_whs3 = ServiceOrder(
        code=next_code(db, f"ORD-{yr}"),
        request_id=req_whs3.id,
        quote_id=q_whs3.id,
        quote_version=1,
        customer_id=cust_map[0].id,
        service_type="WAREHOUSE",
        status="IN_PROGRESS",
        quoted_total_vnd=2200000,
        payment_due_date=today + timedelta(days=3),
        committed_start=now - timedelta(days=5),
        committed_end=now + timedelta(days=1),
        snapshot_json=json.dumps({"customer": cust_map[0].name, "quote": q_whs3.code}, ensure_ascii=False),
        confirmed_by_id=user_map["sales01"].id,
    )
    db.add(ord_whs3)
    db.flush()
    lot_whs3 = WarehouseLot(
        code=next_code(db, f"LOT-{yr}"),
        order_id=ord_whs3.id,
        customer_id=cust_map[0].id,
        status="IN_STORAGE",
        first_inbound_at=now - timedelta(days=5),
        storage_notes="Tồn kho đã xuất về 0, chờ thao tác Đóng lô WHS-06 (BR-11).",
    )
    db.add(lot_whs3)
    db.flush()
    ll_whs3 = WarehouseLotLine(lot_id=lot_whs3.id, item_code="TB-001", item_name="Kiện thiết bị đóng gói", unit_code="KIEN", unit_name_snapshot="Kiện", expected_qty=40, weight_kg=400.0)
    db.add(ll_whs3)
    db.flush()
    whs3_in = WarehouseDocument(
        code=next_code(db, f"WHD-{yr}"),
        lot_id=lot_whs3.id,
        doc_type="INBOUND",
        status="POSTED",
        occurred_at=now - timedelta(days=5),
        counterparty_name="Nguyễn Văn Minh",
        destination_or_note="Nhập đủ 40 kiện",
        created_by_id=user_map["warehouse01"].id,
        posted_by_id=user_map["warehouse01"].id,
        posted_at=now - timedelta(days=5),
    )
    whs3_in.lines.append(WarehouseDocumentLine(lot_line_id=ll_whs3.id, quantity=40, condition_note="Tốt"))
    whs3_out = WarehouseDocument(
        code=next_code(db, f"WHD-{yr}"),
        lot_id=lot_whs3.id,
        doc_type="OUTBOUND",
        status="POSTED",
        occurred_at=now - timedelta(days=1),
        counterparty_name="Nhà máy Thăng Long",
        destination_or_note="Xuất hết 40 kiện — tồn về 0 chờ WHS-06 đóng lô",
        created_by_id=user_map["warehouse01"].id,
        posted_by_id=user_map["warehouse01"].id,
        posted_at=now - timedelta(days=1),
    )
    whs3_out.lines.append(WarehouseDocumentLine(lot_line_id=ll_whs3.id, quantity=40, condition_note="Đủ 40 kiện"))
    db.add_all([whs3_in, whs3_out])
    db.add(
        Payment(
            code=next_code(db, f"PAY-{yr}"),
            order_id=ord_whs3.id,
            record_type="RECEIPT",
            status="POSTED",
            amount_vnd=2200000,
            paid_at=now - timedelta(days=1),
            method="BANK_TRANSFER",
            bank_reference="VCB-UAT-WHS-003",
            note="Thanh toán đủ đơn kho chờ đóng lô",
            created_by_id=user_map["finance01"].id,
        )
    )

    # -------------------------------------------------------------------------
    # 7B. Primary Interactive Demo Orders (kept LAST so IDs are highest)
    # -------------------------------------------------------------------------

    # Demo Order 1: TRANSPORT (CONFIRMED, UNASSIGNED, PARTIALLY_PAID)
    req_trn = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="TRANSPORT",
        source="INTERNAL",
        status="CONFIRMED",
        contact_org_name=cust_map[0].name,
        contact_name=cust_map[0].contact_name,
        contact_phone=cust_map[0].phone,
        customer_id=cust_map[0].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        initial_payload_json=json.dumps({"source": "INTERNAL"}, ensure_ascii=False),
        service_details_json=json.dumps({"pickup_address": "KCN Thăng Long, Hà Nội", "delivery_address": "KCN Yên Phong, Bắc Ninh", "cargo_description": "Tủ điện công nghiệp", "weight_kg": 1200}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-ord-0001"),
        tracking_token_issued_at=now,
    )
    db.add(req_trn)
    db.flush()
    q_trn = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_trn.id,
        customer_id=cust_map[0].id,
        service_type="TRANSPORT",
        version_number=1,
        valid_until=today + timedelta(days=7),
        total_amount_vnd=2000000,
        status="ACCEPTED",
        response_channel="EMAIL",
        response_note="Khách xác nhận qua email",
        responded_at=now,
        responded_by_id=user_map["sales01"].id,
        created_by_id=user_map["sales01"].id,
    )
    q_trn.lines.append(QuoteLine(description="Cước vận tải nguyên chuyến xe 2 tấn", quantity=1, unit_label="chuyến", unit_price_vnd=2000000, line_total_vnd=2000000))
    db.add(q_trn)
    db.flush()
    ord_trn = ServiceOrder(
        code=next_code(db, f"ORD-{yr}"),
        request_id=req_trn.id,
        quote_id=q_trn.id,
        quote_version=1,
        customer_id=cust_map[0].id,
        service_type="TRANSPORT",
        status="CONFIRMED",
        quoted_total_vnd=2000000,
        payment_due_date=today + timedelta(days=5),
        committed_start=now + timedelta(hours=6),
        committed_end=now + timedelta(hours=12),
        snapshot_json=json.dumps({"customer": cust_map[0].name, "quote": q_trn.code}, ensure_ascii=False),
        confirmed_by_id=user_map["sales01"].id,
    )
    db.add(ord_trn)
    db.flush()
    db.add(
        TransportTrip(
            code=next_code(db, f"TRN-{yr}"),
            order_id=ord_trn.id,
            status="UNASSIGNED",
            pickup_address="KCN Thăng Long, Hà Nội",
            delivery_address="KCN Yên Phong, Bắc Ninh",
            sender_contact="Nguyễn Văn Minh",
            receiver_contact="Trần Kỹ Thuật",
            cargo_description="Tủ điện công nghiệp",
            weight_kg=1200.0,
            planned_start=ord_trn.committed_start,
            planned_end=ord_trn.committed_end,
        )
    )
    db.add(
        Payment(
            code=next_code(db, f"PAY-{yr}"),
            order_id=ord_trn.id,
            record_type="RECEIPT",
            status="POSTED",
            amount_vnd=1000000,
            paid_at=now - timedelta(hours=1),
            method="BANK_TRANSFER",
            bank_reference="VCB-2026-DEMO-01",
            note="Thu đợt 1 (50%)",
            created_by_id=user_map["finance01"].id,
        )
    )

    # Demo Order 2: RENTAL (CONFIRMED, UNASSIGNED, OVERDUE PAYMENT demo)
    req_rnt = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="RENTAL",
        source="INTERNAL",
        status="CONFIRMED",
        contact_org_name=cust_map[2].name,
        contact_name=cust_map[2].contact_name,
        contact_phone=cust_map[2].phone,
        customer_id=cust_map[2].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        initial_payload_json=json.dumps({"source": "INTERNAL"}, ensure_ascii=False),
        service_details_json=json.dumps({"vehicle_type_code": "TRUCK_2T", "desired_capacity_kg": 2000, "rental_purpose": "Chuyển kho nội bộ 2 ngày"}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-ord-0002"),
        tracking_token_issued_at=now,
    )
    db.add(req_rnt)
    db.flush()
    q_rnt = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_rnt.id,
        customer_id=cust_map[2].id,
        service_type="RENTAL",
        version_number=1,
        valid_until=today + timedelta(days=5),
        total_amount_vnd=3000000,
        status="ACCEPTED",
        response_channel="PHONE",
        response_note="Khách đồng ý thuê tự lái 2 ngày",
        responded_at=now,
        responded_by_id=user_map["sales01"].id,
        created_by_id=user_map["sales01"].id,
    )
    q_rnt.lines.append(QuoteLine(description="Thuê xe tải 2 tấn tự lái (2 ngày)", quantity=2, unit_label="ngày", unit_price_vnd=1500000, line_total_vnd=3000000))
    db.add(q_rnt)
    db.flush()
    ord_rnt = ServiceOrder(
        code=next_code(db, f"ORD-{yr}"),
        request_id=req_rnt.id,
        quote_id=q_rnt.id,
        quote_version=1,
        customer_id=cust_map[2].id,
        service_type="RENTAL",
        status="CONFIRMED",
        quoted_total_vnd=3000000,
        payment_due_date=today - timedelta(days=2),  # Overdue demo!
        committed_start=now + timedelta(days=1),
        committed_end=now + timedelta(days=3),
        snapshot_json=json.dumps({"customer": cust_map[2].name, "quote": q_rnt.code}, ensure_ascii=False),
        confirmed_by_id=user_map["sales01"].id,
    )
    db.add(ord_rnt)
    db.flush()
    db.add(
        RentalRecord(
            code=next_code(db, f"RNT-{yr}"),
            order_id=ord_rnt.id,
            status="UNASSIGNED",
            requested_vehicle_type="TRUCK_2T",
            requested_min_capacity_kg=2000.0,
            purpose="Chuyển kho nội bộ 2 ngày",
            planned_start=ord_rnt.committed_start,
            planned_end=ord_rnt.committed_end,
        )
    )

    # Demo Order 3: WAREHOUSE (IN_PROGRESS, IN_STORAGE with 2 lines of DIFFERENT units: KIEN & PALLET!)
    req_whs = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="WAREHOUSE",
        source="INTERNAL",
        status="CONFIRMED",
        contact_org_name=cust_map[1].name,
        contact_name=cust_map[1].contact_name,
        contact_phone=cust_map[1].phone,
        customer_id=cust_map[1].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        initial_payload_json=json.dumps({"source": "INTERNAL"}, ensure_ascii=False),
        service_details_json=json.dumps({"cargo_description": "Hàng tiêu dùng đóng gói khô"}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-ord-0003"),
        tracking_token_issued_at=now,
    )
    db.add(req_whs)
    db.flush()
    q_whs = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_whs.id,
        customer_id=cust_map[1].id,
        service_type="WAREHOUSE",
        version_number=1,
        valid_until=today + timedelta(days=10),
        total_amount_vnd=4500000,
        status="ACCEPTED",
        response_channel="IN_PERSON",
        response_note="Ký xác nhận lưu kho ngắn hạn",
        responded_at=now - timedelta(days=3),
        responded_by_id=user_map["sales01"].id,
        created_by_id=user_map["sales01"].id,
    )
    q_whs.lines.append(QuoteLine(description="Phí lưu kho trung chuyển ngắn hạn + bốc xếp", quantity=1, unit_label="lô", unit_price_vnd=4500000, line_total_vnd=4500000))
    db.add(q_whs)
    db.flush()
    ord_whs = ServiceOrder(
        code=next_code(db, f"ORD-{yr}"),
        request_id=req_whs.id,
        quote_id=q_whs.id,
        quote_version=1,
        customer_id=cust_map[1].id,
        service_type="WAREHOUSE",
        status="IN_PROGRESS",
        quoted_total_vnd=4500000,
        payment_due_date=today + timedelta(days=7),
        committed_start=now - timedelta(days=3),
        committed_end=now + timedelta(days=10),
        snapshot_json=json.dumps({"customer": cust_map[1].name, "quote": q_whs.code}, ensure_ascii=False),
        confirmed_by_id=user_map["sales01"].id,
    )
    db.add(ord_whs)
    db.flush()
    lot_whs = WarehouseLot(
        code=next_code(db, f"LOT-{yr}"),
        order_id=ord_whs.id,
        customer_id=cust_map[1].id,
        status="IN_STORAGE",
        first_inbound_at=now - timedelta(days=2),
        storage_notes="Hàng khô, tránh ẩm, không xếp chồng quá 3 tầng.",
    )
    db.add(lot_whs)
    db.flush()
    ll1 = WarehouseLotLine(lot_id=lot_whs.id, item_code="TP-001", item_name="Hộp gia vị đóng kiện", unit_code="KIEN", unit_name_snapshot="Kiện", expected_qty=100, weight_kg=800.0)
    ll2 = WarehouseLotLine(lot_id=lot_whs.id, item_code="TP-002", item_name="Bao gạo đóng pallet", unit_code="PALLET", unit_name_snapshot="Pallet", expected_qty=10, weight_kg=2000.0)
    db.add_all([ll1, ll2])
    db.flush()
    in_doc = WarehouseDocument(
        code=next_code(db, f"WHD-{yr}"),
        lot_id=lot_whs.id,
        doc_type="INBOUND",
        status="POSTED",
        occurred_at=now - timedelta(days=2),
        counterparty_name="Trần Thị Mai",
        destination_or_note="Nhập đợt 1 nguyên vẹn",
        created_by_id=user_map["warehouse01"].id,
        posted_by_id=user_map["warehouse01"].id,
        posted_at=now - timedelta(days=2),
    )
    in_doc.lines.append(WarehouseDocumentLine(lot_line_id=ll1.id, quantity=60, condition_note="Tốt"))
    in_doc.lines.append(WarehouseDocumentLine(lot_line_id=ll2.id, quantity=10, condition_note="Tốt"))
    db.add(in_doc)

    # 8. Additional File 08 UAT Requests & Quotes across all lifecycle states (NEW, CLARIFYING, QUOTING, CLOSED_LOST; DRAFT/SENT/SUPERSEDED/EXPIRED/REJECTED)
    req_whs_new = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="WAREHOUSE",
        source="WEBSITE",
        status="NEW",
        contact_org_name="Công ty CP Hàng Tiêu Dùng Phương Đông",
        contact_name="Lý Minh Trang",
        contact_phone="0904998877",
        contact_email="trang@phuongdong.vn",
        note="Cần lưu kho ngắn hạn 15 ngày hàng đồ gia dụng đóng thùng carton.",
        consent_accepted=True,
        initial_payload_json=json.dumps({"service_type": "WAREHOUSE", "cargo_description": "Đồ gia dụng khô đóng thùng", "warehouse_lines": [{"item_name": "Thùng nồi inox", "unit_code": "THUNG", "expected_qty": 80}]}, ensure_ascii=False),
        service_details_json=json.dumps({"cargo_description": "Đồ gia dụng khô đóng thùng", "warehouse_lines": [{"item_name": "Thùng nồi inox", "unit_code": "THUNG", "expected_qty": 80}]}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-smartlogi-2026-0005"),
        tracking_token_issued_at=now,
    )
    req_clarifying = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="TRANSPORT",
        source="INTERNAL",
        status="CLARIFYING",
        contact_org_name=cust_map[5].name,
        contact_name=cust_map[5].contact_name,
        contact_phone=cust_map[5].phone,
        customer_id=cust_map[5].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        clarification_notes="Đang xác nhận kích thước kiện tủ gỗ để chốt chọn xe 2T hay 5T và gói bốc xếp cách 20m.",
        initial_payload_json=json.dumps({"source": "INTERNAL"}, ensure_ascii=False),
        service_details_json=json.dumps({"pickup_address": "KCN Quang Minh, Mê Linh, Hà Nội", "delivery_address": "TP. Bắc Giang", "cargo_description": "Nội thất gỗ đóng kiện", "weight_kg": 1800}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-smartlogi-2026-0006"),
        tracking_token_issued_at=now,
    )
    req_quoting_ver = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="TRANSPORT",
        source="INTERNAL",
        status="QUOTING",
        contact_org_name=cust_map[8].name,
        contact_name=cust_map[8].contact_name,
        contact_phone=cust_map[8].phone,
        customer_id=cust_map[8].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        initial_payload_json=json.dumps({"source": "INTERNAL"}, ensure_ascii=False),
        service_details_json=json.dumps({"pickup_address": "KCN Phố Nối A, Hưng Yên", "delivery_address": "KCN Quế Võ, Bắc Ninh", "cargo_description": "Khuôn thép cơ khí", "weight_kg": 4200}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-smartlogi-2026-0007"),
        tracking_token_issued_at=now,
    )
    req_quoting_exp = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="RENTAL",
        source="WEBSITE",
        status="QUOTING",
        contact_org_name=cust_map[7].name,
        contact_name=cust_map[7].contact_name,
        contact_phone=cust_map[7].phone,
        customer_id=cust_map[7].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        initial_payload_json=json.dumps({"service_type": "RENTAL", "vehicle_type_code": "VAN_1T"}, ensure_ascii=False),
        service_details_json=json.dumps({"vehicle_type_code": "VAN_1T", "desired_capacity_kg": 1000, "rental_purpose": "Tự vận chuyển thiết bị sự kiện"}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-smartlogi-2026-0008"),
        tracking_token_issued_at=now,
    )
    req_closed_lost = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="WAREHOUSE",
        source="INTERNAL",
        status="CLOSED_LOST",
        contact_org_name=cust_map[6].name,
        contact_name=cust_map[6].contact_name,
        contact_phone=cust_map[6].phone,
        customer_id=cust_map[6].id,
        assigned_sal_id=user_map["sales01"].id,
        consent_accepted=True,
        closed_lost_reason="Khách đổi kế hoạch sang lưu tại kho nhà máy đối tác.",
        initial_payload_json=json.dumps({"source": "INTERNAL"}, ensure_ascii=False),
        service_details_json=json.dumps({"cargo_description": "Dược phẩm khô đóng thùng"}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-smartlogi-2026-0009"),
        tracking_token_issued_at=now,
    )
    req_revoked_token = ServiceRequest(
        code=next_code(db, f"REQ-{yr}"),
        service_type="TRANSPORT",
        source="WEBSITE",
        status="CLOSED_LOST",
        contact_org_name="Công ty TNHH Thương Mại Minh Tâm",
        contact_name="Trần Quốc Huy",
        contact_phone="0909111222",
        contact_email="huy@minhtam.vn",
        consent_accepted=True,
        closed_lost_reason="Khách hủy yêu cầu và thu hồi mã tra cứu PUB-04.",
        initial_payload_json=json.dumps({"service_type": "TRANSPORT", "pickup_address": "Long Biên, Hà Nội", "delivery_address": "TP. Bắc Ninh", "weight_kg": 800}, ensure_ascii=False),
        service_details_json=json.dumps({"pickup_address": "Long Biên, Hà Nội", "delivery_address": "TP. Bắc Ninh", "cargo_description": "Bao bì giấy", "weight_kg": 800}, ensure_ascii=False),
        tracking_token_hash=hash_token("demo-track-token-revoked-2026"),
        tracking_token_revoked=True,
        tracking_token_issued_at=now - timedelta(days=3),
    )
    db.add_all([req_whs_new, req_clarifying, req_quoting_ver, req_quoting_exp, req_closed_lost, req_revoked_token])
    db.flush()

    # Sample interactions for req_clarifying (supports SAL-02/03 summary UI)
    db.add_all([
        RequestInteraction(
            request_id=req_clarifying.id,
            channel="PHONE",
            content="Đã gọi anh Cường xác nhận khối lượng 1.800 kg tủ gỗ đóng kiện, cần xe tải 2 tấn có bạt chống mưa.",
            occurred_at=now - timedelta(hours=18),
            next_action="Khảo sát vị trí bốc xếp cách 20m",
            created_by_id=user_map["sales01"].id,
        ),
        RequestInteraction(
            request_id=req_clarifying.id,
            channel="EMAIL",
            content="Khách gửi bổ sung ảnh kích thước kiện và đề nghị giữ khung giờ giao trước 16:00.",
            occurred_at=now - timedelta(hours=6),
            next_action="Hoàn thiện nháp báo giá SAL-04 và gửi khách",
            created_by_id=user_map["sales01"].id,
        ),
    ])

    # Quote v1 SUPERSEDED + Quote v2 SENT for req_quoting_ver (BR-04 demo)
    q_v1_sup = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_quoting_ver.id,
        customer_id=cust_map[8].id,
        service_type="TRANSPORT",
        version_number=1,
        valid_until=today + timedelta(days=5),
        total_amount_vnd=4800000,
        status="SUPERSEDED",
        created_by_id=user_map["sales01"].id,
    )
    q_v1_sup.lines.append(QuoteLine(description="Cước xe tải 5 tấn tuyến Hưng Yên – Bắc Ninh (bản 1)", quantity=1, unit_label="chuyến", unit_price_vnd=4800000, line_total_vnd=4800000))
    db.add(q_v1_sup)
    db.flush()

    q_v2_sent = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_quoting_ver.id,
        customer_id=cust_map[8].id,
        service_type="TRANSPORT",
        version_number=2,
        previous_quote_id=q_v1_sup.id,
        valid_until=today + timedelta(days=7),
        total_amount_vnd=4500000,
        status="SENT",
        created_by_id=user_map["sales01"].id,
    )
    q_v2_sent.lines.append(QuoteLine(description="Cước xe tải 5 tấn tuyến Hưng Yên – Bắc Ninh (đã điều chỉnh)", quantity=1, unit_label="chuyến", unit_price_vnd=4500000, line_total_vnd=4500000))

    # Expired quote demo (valid_until in the past -> EXPIRED)
    q_exp = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_quoting_exp.id,
        customer_id=cust_map[7].id,
        service_type="RENTAL",
        version_number=1,
        valid_until=today - timedelta(days=2),
        total_amount_vnd=1100000,
        status="EXPIRED",
        created_by_id=user_map["sales01"].id,
    )
    q_exp.lines.append(QuoteLine(description="Thuê xe tải Van 1 tấn tự lái (1 ngày)", quantity=1, unit_label="ngày", unit_price_vnd=1100000, line_total_vnd=1100000))

    # Draft quote demo for req_clarifying
    q_draft = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_clarifying.id,
        customer_id=cust_map[5].id,
        service_type="TRANSPORT",
        version_number=1,
        valid_until=today + timedelta(days=5),
        total_amount_vnd=2600000,
        status="DRAFT",
        created_by_id=user_map["sales01"].id,
    )
    q_draft.lines.append(QuoteLine(description="Cước xe tải 2 tấn Mê Linh – Bắc Giang", quantity=1, unit_label="chuyến", unit_price_vnd=2200000, line_total_vnd=2200000))
    q_draft.lines.append(QuoteLine(description="Gói bốc xếp cách đuôi xe 20m (1 chiều)", quantity=1, unit_label="gói", unit_price_vnd=400000, line_total_vnd=400000))

    # Rejected quote demo for req_closed_lost
    q_rej = Quote(
        code=next_code(db, f"QUO-{yr}"),
        request_id=req_closed_lost.id,
        customer_id=cust_map[6].id,
        service_type="WAREHOUSE",
        version_number=1,
        valid_until=today + timedelta(days=3),
        total_amount_vnd=3200000,
        status="REJECTED",
        response_channel="EMAIL",
        response_note="Khách không sử dụng do đổi kho nhà máy",
        responded_at=now - timedelta(days=1),
        responded_by_id=user_map["sales01"].id,
        created_by_id=user_map["sales01"].id,
    )
    q_rej.lines.append(QuoteLine(description="Lưu kho hàng khô 20 ngày tại Kho Long Biên", quantity=1, unit_label="lô", unit_price_vnd=3200000, line_total_vnd=3200000))
    db.add_all([q_v2_sent, q_exp, q_draft, q_rej])

    db.commit()
