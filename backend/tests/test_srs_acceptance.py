from __future__ import annotations

from datetime import datetime, timedelta, timezone


def _login(client, username: str, password: str) -> dict:
    r = client.post("/api/v1/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _upload_dummy_png(client, headers: dict, entity_type: str = "TRANSPORT") -> int:
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 128
    r = client.post(
        "/api/v1/attachments/upload",
        headers=headers,
        files={"file": ("pod.png", png_bytes, "image/png")},
        data={"entity_type": entity_type},
    )
    assert r.status_code == 201, r.text
    return r.json()["id"]


def test_health_and_cms_public_and_neg23(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    # PUB-01: Published pages visible, DRAFT page returns 404 (NEG-23)
    r_list = client.get("/api/v1/public/contents")
    assert r_list.status_code == 200
    slugs = [x["slug"] for x in r_list.json()["items"]]
    assert "service-transport" in slugs
    assert "promo-draft-internal" not in slugs

    r_draft = client.get("/api/v1/public/contents/promo-draft-internal")
    assert r_draft.status_code == 404

    # NEG-23: Invalid file type rejected
    dsp_h = _login(client, "dispatch01", "Dispatch@123")
    r_bad = client.post(
        "/api/v1/attachments/upload",
        headers=dsp_h,
        files={"file": ("hack.exe", b"MZ\x90\x00fake-exe", "application/octet-stream")},
    )
    assert r_bad.status_code == 415

    # NEG-23: CMS XSS script sanitized
    adm_h = _login(client, "admin", "Admin@12345")
    r_cms = client.post(
        "/api/v1/admin/cms",
        headers=adm_h,
        json={
            "slug": "xss-check",
            "page_type": "FAQ",
            "title": "Test XSS",
            "content_html": "<p>Safe</p><script>alert(1)</script>",
            "status": "PUBLISHED",
        },
    )
    assert r_cms.status_code == 201
    assert "<script>" not in r_cms.json()["content_html"]


def test_e2e_01_transport_full_lifecycle_and_br18(client):
    """E2E-01: Website -> SAL -> Quote -> Order -> DSP -> POD -> Complete -> FIN 2 receipts -> Public Tracking."""
    now = datetime.now(timezone.utc)
    # 1. Guest submits transport request 1,200 kg (with Idempotency-Key NEG-01)
    req_body = {
        "service_type": "TRANSPORT",
        "contact_org_name": "Công ty TNHH Bình Minh",
        "contact_name": "Nguyễn An",
        "contact_phone": "0912000111",
        "contact_email": "an@binhminh.vn",
        "consent_accepted": True,
        "pickup_address": "KCN Quang Minh, Hà Nội",
        "delivery_address": "KCN Nomura, Hải Phòng",
        "cargo_description": "Thiết bị máy bơm 1200kg",
        "weight_kg": 1200,
        "planned_pickup_at": (now + timedelta(days=1)).isoformat(),
    }
    r1 = client.post("/api/v1/public/requests", json=req_body, headers={"Idempotency-Key": "e2e01-k1"})
    assert r1.status_code == 201, r1.text
    r1_dup = client.post("/api/v1/public/requests", json=req_body, headers={"Idempotency-Key": "e2e01-k1"})
    assert r1_dup.json()["request_code"] == r1.json()["request_code"]
    req_code = r1.json()["request_code"]
    token = r1.json()["tracking_token"]

    sal_h = _login(client, "sales01", "Sales@12345")
    dsp_h = _login(client, "dispatch01", "Dispatch@123")
    fin_h = _login(client, "finance01", "Finance@123")
    mgr_h = _login(client, "manager", "Manager@123")

    # 2. SAL finds request, creates customer, links & logs interaction
    reqs = client.get(f"/api/v1/sales/requests?search={req_code}", headers=sal_h).json()["items"]
    req_id = reqs[0]["id"]
    cust = client.post(
        "/api/v1/sales/customers",
        headers=sal_h,
        json={"customer_type": "COMPANY", "name": "Công ty TNHH Bình Minh", "contact_name": "Nguyễn An", "phone": "0912000111"},
    ).json()
    assert client.patch(
        f"/api/v1/sales/requests/{req_id}",
        headers=sal_h,
        json={"customer_id": cust["id"], "status": "CLARIFYING"},
    ).status_code == 200
    assert client.post(
        f"/api/v1/sales/requests/{req_id}/interactions",
        headers=sal_h,
        json={"channel": "PHONE", "content": "Ghi chú nội bộ mật: khách VIP cần ưu tiên", "occurred_at": (now - timedelta(minutes=5)).isoformat()},
    ).status_code == 201

    # 3. SAL creates & sends quote 2,000,000 VND, then accepts to create order (NEG-05 idempotency)
    q = client.post(
        "/api/v1/sales/quotes",
        headers=sal_h,
        json={
            "request_id": req_id,
            "valid_until": (now.date() + timedelta(days=5)).isoformat(),
            "lines": [{"description": "Vận chuyển 1.2 tấn Hà Nội - Hải Phòng", "quantity": 1, "unit_label": "chuyến", "unit_price_vnd": 2000000}],
        },
    ).json()
    assert client.post(f"/api/v1/sales/quotes/{q['id']}/send", headers=sal_h).status_code == 200

    # Download quote PDF (SAL-04)
    pdf_resp = client.get(f"/api/v1/sales/quotes/{q['id']}/pdf", headers=sal_h)
    assert pdf_resp.status_code == 200 and pdf_resp.content.startswith(b"%PDF-")

    accept_body = {
        "response_channel": "EMAIL",
        "response_note": "Khách đồng ý báo giá",
        "payment_due_date": (now.date() + timedelta(days=7)).isoformat(),
    }
    o1 = client.post(f"/api/v1/sales/quotes/{q['id']}/accept", headers={**sal_h, "Idempotency-Key": "acc-1"}, json=accept_body)
    assert o1.status_code == 201, o1.text
    o1_repeat = client.post(f"/api/v1/sales/quotes/{q['id']}/accept", headers=sal_h, json=accept_body)
    assert o1_repeat.json()["code"] == o1.json()["code"]  # BR-05: still 1 order
    order_id = o1.json()["id"]
    order_code = o1.json()["code"]
    trip_id = o1.json()["operational"]["entity_id"]

    # 4. DSP assigns 2000kg truck + ACTIVE driver
    vehicles = client.get("/api/v1/transport/vehicles?active_only=true", headers=dsp_h).json()["items"]
    v_2t = next(v for v in vehicles if v["capacity_kg"] >= 2000)
    drivers = client.get("/api/v1/transport/drivers?active_only=true", headers=dsp_h).json()["items"]
    drv = drivers[0]
    t_assign = client.post(
        f"/api/v1/transport/trips/{trip_id}/assign",
        headers=dsp_h,
        json={"vehicle_id": v_2t["id"], "driver_id": drv["id"], "start_time": (now + timedelta(hours=1)).isoformat(), "end_time": (now + timedelta(hours=6)).isoformat()},
    )
    assert t_assign.status_code == 200 and t_assign.json()["status"] == "ASSIGNED"

    # 5. Pickup -> In Transit -> Deliver (requires POD!) -> Complete (BEFORE payment!)
    assert client.post(
        f"/api/v1/transport/trips/{trip_id}/pickup",
        headers=dsp_h,
        json={"occurred_at": (now - timedelta(minutes=30)).isoformat(), "handover_person": "Nguyễn An", "actual_weight_kg": 1200},
    ).status_code == 200
    assert client.post(
        f"/api/v1/transport/trips/{trip_id}/in-transit",
        headers=dsp_h,
        json={"occurred_at": (now - timedelta(minutes=20)).isoformat()},
    ).status_code == 200

    # NEG-09: Deliver without POD rejected
    r_no_pod = client.post(
        f"/api/v1/transport/trips/{trip_id}/deliver",
        headers=dsp_h,
        json={"occurred_at": (now - timedelta(minutes=5)).isoformat(), "receiver_name": "Kho Hải Phòng", "result_note": "OK", "attachment_ids": []},
    )
    assert r_no_pod.status_code == 422

    pod_id = _upload_dummy_png(client, dsp_h, "TRANSPORT")
    assert client.post(
        f"/api/v1/transport/trips/{trip_id}/deliver",
        headers=dsp_h,
        json={"occurred_at": (now - timedelta(minutes=5)).isoformat(), "receiver_name": "Kho Hải Phòng", "result_note": "Nguyên vẹn", "attachment_ids": [pod_id]},
    ).status_code == 200
    assert client.post(
        f"/api/v1/transport/trips/{trip_id}/complete",
        headers=dsp_h,
        json={"actual_release_at": (now - timedelta(minutes=1)).isoformat()},
    ).status_code == 200

    # BR-06: Order COMPLETED while still UNPAID!
    ord_check = client.get(f"/api/v1/sales/orders/{order_id}", headers=sal_h).json()
    assert ord_check["status"] == "COMPLETED"
    assert ord_check["financials"]["payment_status"] == "UNPAID"

    # 6. FIN records 1,000,000 + 1,000,000 -> PAID (remaining 0)
    p1 = client.post(
        "/api/v1/payments/receipts",
        headers=fin_h,
        json={"order_id": order_id, "amount_vnd": 1000000, "paid_at": now.isoformat(), "method": "CASH"},
    )
    assert p1.status_code == 201 and p1.json()["financials"]["payment_status"] == "PARTIALLY_PAID"
    p2 = client.post(
        "/api/v1/payments/receipts",
        headers=fin_h,
        json={"order_id": order_id, "amount_vnd": 1000000, "paid_at": now.isoformat(), "method": "BANK_TRANSFER", "bank_reference": "FT-E2E01-02"},
    )
    assert p2.status_code == 201 and p2.json()["financials"]["payment_status"] == "PAID"
    assert p2.json()["financials"]["remaining_vnd"] == 0

    # 7. Public Tracking Lookup (BR-18: NO internal notes, NO financial balance!)
    lk = client.post("/api/v1/public/tracking/lookup", json={"code": order_code, "token": token})
    assert lk.status_code == 200
    lk_data = lk.json()
    assert lk_data["service_status"] == "COMPLETED"
    assert "Ghi chú nội bộ mật" not in str(lk_data)
    assert "2000000" not in str(lk_data)

    # MGR checks Dashboard & Audit Log
    assert client.get("/api/v1/admin/dashboard", headers=mgr_h).status_code == 200
    aud = client.get(f"/api/v1/admin/audit-logs?entity_id={order_code}", headers=mgr_h)
    assert aud.status_code == 200 and aud.json()["total"] >= 1


def test_e2e_02_rental_late_return_br09_and_surcharge(client):
    """E2E-02 + NEG-06/11/16: Rental -> Handover -> Block next handover while IN_USE -> Late Return -> Surcharge -> MGR Approve -> Complete -> Pay 3.3M."""
    now = datetime.now(timezone.utc)
    sal_h = _login(client, "sales01", "Sales@12345")
    dsp_h = _login(client, "dispatch01", "Dispatch@123")
    mgr_h = _login(client, "manager", "Manager@123")
    fin_h = _login(client, "finance01", "Finance@123")

    # Use seeded Rental Order (3,000,000 VND) and create a second rental order to test BR-09 physical lock!
    rentals = client.get("/api/v1/rental/records", headers=dsp_h).json()["items"]
    r1 = rentals[0]
    vehicles = client.get("/api/v1/transport/vehicles?active_only=true", headers=dsp_h).json()["items"]
    v = next(x for x in vehicles if x["capacity_kg"] >= 2000)

    # Reserve r1 for [now-4h, now-2h] (already past planned end!)
    start1 = now - timedelta(hours=4)
    end1 = now - timedelta(hours=2)
    assert client.post(
        f"/api/v1/rental/records/{r1['id']}/reserve",
        headers=dsp_h,
        json={"vehicle_id": v["id"], "start_time": start1.isoformat(), "end_time": end1.isoformat()},
    ).status_code == 200

    att_id = _upload_dummy_png(client, dsp_h, "RENTAL")
    assert client.post(
        f"/api/v1/rental/records/{r1['id']}/handover",
        headers=dsp_h,
        json={"occurred_at": start1.isoformat(), "receiver_name": "Lê Hoàng Nam", "handover_km": 15000, "fuel_note": "Full", "body_condition": "Nguyên vẹn", "accessories": "Đủ", "attachment_ids": [att_id]},
    ).status_code == 200

    # Create a second rental order reserved adjacent [now-2h, now+2h] (allowed by BR-07 half-open [start, end)!)
    cust_id = client.get("/api/v1/sales/customers?status=ACTIVE", headers=sal_h).json()["items"][0]["id"]
    req2 = client.post(
        "/api/v1/sales/requests",
        headers=sal_h,
        json={"service_type": "RENTAL", "contact_org_name": "Test Co", "contact_name": "A", "contact_phone": "0912345678", "vehicle_type_code": "TRUCK_2T", "rental_start_at": (now + timedelta(days=1)).isoformat(), "rental_end_at": (now + timedelta(days=2)).isoformat(), "rental_purpose": "Test"},
    ).json()
    client.patch(f"/api/v1/sales/requests/{req2['id']}", headers=sal_h, json={"customer_id": cust_id})
    q2 = client.post("/api/v1/sales/quotes", headers=sal_h, json={"request_id": req2["id"], "valid_until": (now.date() + timedelta(days=3)).isoformat(), "lines": [{"description": "Thuê xe", "quantity": 1, "unit_price_vnd": 1500000}]}).json()
    client.post(f"/api/v1/sales/quotes/{q2['id']}/send", headers=sal_h)
    o2 = client.post(f"/api/v1/sales/quotes/{q2['id']}/accept", headers=sal_h, json={"response_channel": "PHONE", "response_note": "Khách đồng ý thuê xe", "payment_due_date": (now.date() + timedelta(days=3)).isoformat()}).json()
    r2_id = o2["operational"]["entity_id"]

    # Adjacent booking [end1, now+2h] succeeds (BR-07), BUT handover MUST FAIL while r1 is not returned (BR-09 / E2E-02)!
    assert client.post(
        f"/api/v1/rental/records/{r2_id}/reserve",
        headers=dsp_h,
        json={"vehicle_id": v["id"], "start_time": end1.isoformat(), "end_time": (now + timedelta(hours=2)).isoformat()},
    ).status_code == 200
    r2_handover_blocked = client.post(
        f"/api/v1/rental/records/{r2_id}/handover",
        headers=dsp_h,
        json={"occurred_at": (now - timedelta(minutes=10)).isoformat(), "receiver_name": "Khách B", "handover_km": 15200, "fuel_note": "Full", "body_condition": "Tốt", "accessories": "Đủ", "attachment_ids": [att_id]},
    )
    assert r2_handover_blocked.status_code == 409
    assert r2_handover_blocked.json()["detail"]["error_code"] == "VEHICLE_STILL_IN_USE"

    # NEG-11: Return km < handover km rejected
    bad_ret = client.post(
        f"/api/v1/rental/records/{r1['id']}/return",
        headers=dsp_h,
        json={"occurred_at": (now - timedelta(minutes=5)).isoformat(), "return_person_name": "Lê Hoàng Nam", "return_km": 14900, "fuel_note": "Full", "body_condition": "Tốt", "accessories": "Đủ", "attachment_ids": [att_id]},
    )
    assert bad_ret.status_code == 422

    # Valid late return releases vehicle and records late_minutes > 0
    ok_ret = client.post(
        f"/api/v1/rental/records/{r1['id']}/return",
        headers=dsp_h,
        json={"occurred_at": (now - timedelta(minutes=5)).isoformat(), "return_person_name": "Lê Hoàng Nam", "return_km": 15250, "fuel_note": "Full", "body_condition": "Xước nhẹ", "accessories": "Đủ", "attachment_ids": [att_id]},
    )
    assert ok_ret.status_code == 200 and ok_ret.json()["return_report"]["late_minutes"] > 0

    # DSP proposes surcharge 300,000 VND -> cannot complete while PENDING (NEG-16)
    sur = client.post(
        f"/api/v1/sales/orders/{r1['order_id']}/surcharges",
        headers=dsp_h,
        json={"amount_vnd": 300000, "reason": "Phụ phí trả xe muộn quá giờ hẹn"},
    ).json()
    assert client.post(f"/api/v1/rental/records/{r1['id']}/complete", headers=dsp_h).status_code == 409

    # MGR approves surcharge twice -> only added ONCE (3,300,000 VND)
    d1 = client.post(f"/api/v1/sales/surcharges/{sur['id']}/decide", headers=mgr_h, json={"decision": "APPROVED", "decision_note": "Đồng ý"})
    assert d1.status_code == 200 and d1.json()["financials"]["total_receivable_vnd"] == 3300000
    d2 = client.post(f"/api/v1/sales/surcharges/{sur['id']}/decide", headers=mgr_h, json={"decision": "APPROVED", "decision_note": "Đồng ý"})
    assert d2.json()["financials"]["total_receivable_vnd"] == 3300000

    # Complete rental & pay 3,300,000 VND
    assert client.post(f"/api/v1/rental/records/{r1['id']}/complete", headers=dsp_h).status_code == 200
    pay = client.post("/api/v1/payments/receipts", headers=fin_h, json={"order_id": r1["order_id"], "amount_vnd": 3300000, "paid_at": now.isoformat(), "method": "CASH"})
    assert pay.status_code == 201 and pay.json()["financials"]["payment_status"] == "PAID"


def test_e2e_03_warehouse_stock_adjustments_and_neg12_to_15(client):
    """E2E-03 + NEG-12/13/14/15: Multi-inbound, draft vs posted stock, anti-negative stock, adjustment BR-12, transport link & close."""
    now = datetime.now(timezone.utc)
    whs_h = _login(client, "warehouse01", "Warehouse@123")
    mgr_h = _login(client, "manager", "Manager@123")
    sal_h = _login(client, "sales01", "Sales@12345")

    # Seeded Warehouse Lot has ll1 (60 KIEN posted) and ll2 (10 PALLET posted)
    lot = client.get("/api/v1/warehouse/lots", headers=whs_h).json()["items"][0]
    ll1 = next(l for l in lot["lines"] if l["item_code"] == "TP-001")
    ll2 = next(l for l in lot["lines"] if l["item_code"] == "TP-002")
    assert ll1["current_stock"] == 60 and ll2["current_stock"] == 10

    # Inbound #2: +40 KIEN -> total 100 KIEN
    lot_after_in = client.post(
        f"/api/v1/warehouse/lots/{lot['id']}/documents",
        headers=whs_h,
        json={"doc_type": "INBOUND", "occurred_at": (now - timedelta(hours=2)).isoformat(), "counterparty_name": "Bảo An", "lines": [{"lot_line_id": ll1["lot_line_id"], "quantity": 40}]},
    ).json()
    in_doc2_id = lot_after_in["documents"][0]["id"]
    lot_posted = client.post(f"/api/v1/warehouse/documents/{in_doc2_id}/post", headers=whs_h).json()
    assert next(l for l in lot_posted["lines"] if l["item_code"] == "TP-001")["current_stock"] == 100

    # NEG-12: Two outbound drafts of 7 PALLET each when stock is 10 -> first succeeds (stock 3), second rejected!
    d_out1 = client.post(f"/api/v1/warehouse/lots/{lot['id']}/documents", headers=whs_h, json={"doc_type": "OUTBOUND", "occurred_at": (now - timedelta(hours=1)).isoformat(), "counterparty_name": "Nhận 1", "lines": [{"lot_line_id": ll2["lot_line_id"], "quantity": 7}]}).json()["documents"][0]["id"]
    d_out2 = client.post(f"/api/v1/warehouse/lots/{lot['id']}/documents", headers=whs_h, json={"doc_type": "OUTBOUND", "occurred_at": (now - timedelta(hours=1)).isoformat(), "counterparty_name": "Nhận 2", "lines": [{"lot_line_id": ll2["lot_line_id"], "quantity": 7}]}).json()["documents"][0]["id"]

    # Draft does NOT reduce stock yet
    cur_lot = client.get(f"/api/v1/warehouse/lots/{lot['id']}", headers=whs_h).json()
    assert next(l for l in cur_lot["lines"] if l["item_code"] == "TP-002")["current_stock"] == 10

    assert client.post(f"/api/v1/warehouse/documents/{d_out1}/post", headers=whs_h).status_code == 200
    r_neg = client.post(f"/api/v1/warehouse/documents/{d_out2}/post", headers=whs_h)
    assert r_neg.status_code == 409 and r_neg.json()["detail"]["error_code"] == "INSUFFICIENT_STOCK"

    # Cancel draft d_out2, then test NEG-13 adjustment: out 80 KIEN -> stock 20 -> try reduce inbound by 30 (BLOCKED!), restore 5 outbound (OK -> stock 25)
    assert client.post(f"/api/v1/warehouse/documents/{d_out2}/cancel", headers=whs_h).status_code == 200
    d_out80 = client.post(f"/api/v1/warehouse/lots/{lot['id']}/documents", headers=whs_h, json={"doc_type": "OUTBOUND", "occurred_at": (now - timedelta(minutes=30)).isoformat(), "counterparty_name": "Khách", "lines": [{"lot_line_id": ll1["lot_line_id"], "quantity": 80}]}).json()["documents"][0]["id"]
    assert client.post(f"/api/v1/warehouse/documents/{d_out80}/post", headers=whs_h).status_code == 200

    # Propose inbound reduction of 30 on in_doc2 (40) when stock is only 20 -> MGR approval MUST FAIL (BR-12 / NEG-13)
    adj_bad_id = client.post(f"/api/v1/warehouse/lots/{lot['id']}/adjustments", headers=whs_h, json={"source_document_id": in_doc2_id, "lot_line_id": ll1["lot_line_id"], "quantity": 30, "reason": "Test giảm quá tồn"}).json()["documents"][0]["id"]
    r_adj_bad = client.post(f"/api/v1/warehouse/adjustments/{adj_bad_id}/decide", headers=mgr_h, json={"decision": "APPROVED", "approval_note": "Thử duyệt"})
    assert r_adj_bad.status_code == 409
    assert client.post(f"/api/v1/warehouse/adjustments/{adj_bad_id}/decide", headers=mgr_h, json={"decision": "REJECTED", "approval_note": "Từ chối"}).status_code == 200

    # Propose outbound restoration of 5 on d_out80 -> MGR approves -> stock goes 20 -> 25
    adj_ok_id = client.post(f"/api/v1/warehouse/lots/{lot['id']}/adjustments", headers=whs_h, json={"source_document_id": d_out80, "lot_line_id": ll1["lot_line_id"], "quantity": 5, "reason": "Xuất ghi thừa 5 kiện"}).json()["documents"][0]["id"]
    lot_adj = client.post(f"/api/v1/warehouse/adjustments/{adj_ok_id}/decide", headers=mgr_h, json={"decision": "APPROVED", "approval_note": "Đồng ý hoàn tồn"}).json()
    assert next(l for l in lot_adj["lines"] if l["item_code"] == "TP-001")["current_stock"] == 25

    # NEG-14: Changing unit_code after posted transaction blocked
    assert client.patch(f"/api/v1/warehouse/lots/{lot['id']}/lines/{ll1['lot_line_id']}", headers=whs_h, json={"unit_code": "THUNG"}).status_code == 409

    # Outbound remaining 25 KIEN & 3 PALLET -> stock hits 0, still IN_STORAGE (SOP-WHS-001 v1.1)
    d_final = client.post(f"/api/v1/warehouse/lots/{lot['id']}/documents", headers=whs_h, json={"doc_type": "OUTBOUND", "occurred_at": (now - timedelta(minutes=5)).isoformat(), "counterparty_name": "Cuối", "lines": [{"lot_line_id": ll1["lot_line_id"], "quantity": 25}, {"lot_line_id": ll2["lot_line_id"], "quantity": 3}]}).json()["documents"][0]["id"]
    lot_zero = client.post(f"/api/v1/warehouse/documents/{d_final}/post", headers=whs_h).json()
    assert lot_zero["status"] == "IN_STORAGE"

    # WHS-06: Explicitly close lot -> COMPLETED
    lot_closed = client.post(f"/api/v1/warehouse/lots/{lot['id']}/close", headers=whs_h, json={"confirm_no_more_inbound": True}).json()
    assert lot_closed["status"] == "COMPLETED"
    assert client.get(f"/api/v1/sales/orders/{lot['order_id']}", headers=sal_h).json()["status"] == "COMPLETED"


def test_rbac_security_payments_reversal_and_cancel_neg17_18_19_21_22(client):
    """NEG-17, NEG-18, NEG-19, NEG-21, NEG-22: Strict RBAC, overpayment/reversal, cancel order, instant lockout."""
    now = datetime.now(timezone.utc)
    sal_h = _login(client, "sales01", "Sales@12345")
    whs_h = _login(client, "warehouse01", "Warehouse@123")
    fin_h = _login(client, "finance01", "Finance@123")
    adm_h = _login(client, "admin", "Admin@12345")
    mgr_h = _login(client, "manager", "Manager@123")

    # NEG-21: Cross-role direct API calls MUST be 403 Forbidden (ADM alone cannot collect payments!)
    assert client.post("/api/v1/payments/receipts", headers=adm_h, json={"order_id": 1, "amount_vnd": 1000, "paid_at": now.isoformat(), "method": "CASH"}).status_code == 403
    assert client.post("/api/v1/payments/receipts", headers=whs_h, json={"order_id": 1, "amount_vnd": 1000, "paid_at": now.isoformat(), "method": "CASH"}).status_code == 403
    assert client.post("/api/v1/transport/vehicles", headers=fin_h, json={"plate_number": "29C-888.88", "vehicle_type_code": "TRUCK_2T", "capacity_kg": 2000}).status_code == 403
    assert client.get("/api/v1/admin/audit-logs", headers=sal_h).status_code == 403
    assert client.get("/api/v1/sales/orders").status_code == 401  # GST blocked

    # NEG-17 & NEG-18: Overpayment blocked; Reversal works once and blocks second reversal
    rec = client.get("/api/v1/payments/receivables", headers=fin_h).json()["items"]
    trn_ord = next(x for x in rec if x["service_type"] == "TRANSPORT")
    # Remaining is 1,000,000; paying 1,500,000 must fail 409
    assert client.post("/api/v1/payments/receipts", headers=fin_h, json={"order_id": trn_ord["order_id"], "amount_vnd": 1500000, "paid_at": now.isoformat(), "method": "CASH"}).status_code == 409
    pay_id = trn_ord["payments"][0]["id"]
    rev1 = client.post(f"/api/v1/payments/receipts/{pay_id}/reverse", headers=fin_h, json={"reason": "Nhập nhầm số tiền"})
    assert rev1.status_code == 201 and rev1.json()["financials"]["total_collected_vnd"] == 0
    rev2 = client.post(f"/api/v1/payments/receipts/{pay_id}/reverse", headers=fin_h, json={"reason": "Đảo lần 2"})
    assert rev2.status_code == 409

    # NEG-19: Now that collected == 0 and trip is UNASSIGNED, MGR can cancel order -> NOT_APPLICABLE
    canc = client.post(f"/api/v1/sales/orders/{trn_ord['order_id']}/cancel", headers=mgr_h, json={"reason": "Khách hủy trước vận hành"})
    assert canc.status_code == 200
    assert canc.json()["status"] == "CANCELLED"
    assert canc.json()["financials"]["payment_status"] == "NOT_APPLICABLE"

    # NEG-22: Locking sales01 invalidates existing session IMMEDIATELY on next request; locking last ADM blocked!
    users = client.get("/api/v1/admin/users", headers=adm_h).json()["items"]
    sal_u = next(u for u in users if u["username"] == "sales01")
    adm_u = next(u for u in users if u["username"] == "admin")
    assert client.patch(f"/api/v1/admin/users/{adm_u['id']}", headers=adm_h, json={"status": "LOCKED"}).status_code == 409
    assert client.patch(f"/api/v1/admin/users/{sal_u['id']}", headers=adm_h, json={"status": "LOCKED", "reason": "Test lock"}).status_code == 200
    assert client.get("/api/v1/auth/me", headers=sal_h).status_code == 401


def test_business_documents_public_visibility_rbac_and_versioning(client):
    """PUB-02 / BR-18 / ADM-04 / POL-COM-002 / POL-COM-003: Public policy access, RBAC isolation & auto-supersede versioning."""
    whs_h = _login(client, "warehouse01", "Warehouse@123")
    adm_h = _login(client, "admin", "Admin@12345")
    mgr_h = _login(client, "manager", "Manager@123")

    # 1. Public list returns ONLY PUBLIC + ACTIVE docs (10 docs); NEVER INTERNAL or SUPERSEDED
    r_pub = client.get("/api/v1/public/documents")
    assert r_pub.status_code == 200
    pub_items = r_pub.json()["items"]
    pub_codes = {d["doc_code"] for d in pub_items}
    assert len(pub_items) == 10
    assert "POL-COM-001" in pub_codes
    assert "POL-PUB-001" in pub_codes
    assert "POL-SAL-001" not in pub_codes
    assert "POL-TRN-001" not in pub_codes

    # 2. Public detail serves full POL-COM-001 (>25k chars), blocks INTERNAL docs with 404 (BR-18)
    r_priv = client.get("/api/v1/public/documents/POL-COM-001")
    assert r_priv.status_code == 200
    assert len(r_priv.json()["content_md"]) > 25000
    assert client.get("/api/v1/public/documents/POL-SAL-001").status_code == 404
    assert client.get("/api/v1/public/documents/POL-TRN-001").status_code == 404

    # 3. Operational role WHS sees ONLY ACTIVE docs allowed for WHS (ZERO SUPERSEDED, ZERO Payment-only POL-PAY-001)
    r_whs = client.get("/api/v1/admin/business-documents", headers=whs_h)
    assert r_whs.status_code == 200
    whs_docs = r_whs.json()["items"]
    assert all(d["status"] == "ACTIVE" for d in whs_docs)
    assert any(d["doc_code"] == "POL-WHS-001" for d in whs_docs)
    assert not any(d["doc_code"] == "POL-PAY-001" for d in whs_docs)

    # 4. Direct ID anti-IDOR check (NFR-01): WHS blocked 403 from reading POL-PAY-001 or SUPERSEDED doc by ID
    all_mgr_docs = client.get("/api/v1/admin/business-documents", headers=mgr_h).json()["items"]
    assert len(all_mgr_docs) == 39
    pay_doc = next(d for d in all_mgr_docs if d["doc_code"] == "POL-PAY-001")
    sup_doc = next(d for d in all_mgr_docs if d["status"] == "SUPERSEDED")
    assert client.get(f"/api/v1/admin/business-documents/{pay_doc['id']}", headers=whs_h).status_code == 403
    assert client.get(f"/api/v1/admin/business-documents/{sup_doc['id']}", headers=whs_h).status_code == 403
    assert client.get(f"/api/v1/admin/business-documents/{sup_doc['id']}", headers=mgr_h).status_code == 200

    # 5. ADM-04 & POL-COM-003: Non-ADM cannot publish; ADM publishing v1.2 auto-supersedes previous ACTIVE v1.1
    new_payload = {
        "doc_code": "SOP-WHS-001",
        "doc_version": "1.2",
        "doc_type": "SOP",
        "title": "Quy trình kho trung chuyển v1.2 (Kiểm thử tự động)",
        "status": "ACTIVE",
        "visibility": "INTERNAL",
        "allowed_roles": ["WHS", "MGR"],
        "applies_to": "WHS-01..06",
        "content_md": "# SOP-WHS-001 v1.2\n\nPhiên bản kiểm thử tự động chuyển bản cũ sang SUPERSEDED.",
        "reason": "Cập nhật quy trình kho v1.2",
    }
    assert client.post("/api/v1/admin/business-documents", headers=mgr_h, json=new_payload).status_code == 403
    r_pub_new = client.post("/api/v1/admin/business-documents", headers=adm_h, json=new_payload)
    assert r_pub_new.status_code == 201

    after_docs = client.get("/api/v1/admin/business-documents", headers=adm_h).json()["items"]
    whs_versions = {d["doc_version"]: d["status"] for d in after_docs if d["doc_code"] == "SOP-WHS-001"}
    assert whs_versions["1.2"] == "ACTIVE"
    assert whs_versions["1.1"] == "SUPERSEDED"
    assert whs_versions["1.0"] == "SUPERSEDED"


def test_phone_validation_strict_10_digits(client):
    """Strict 10-digit Vietnamese phone validation (rejects 8 or 12 digits, normalizes +84/0 formats)."""
    sal_h = _login(client, "sales01", "Sales@12345")
    planned_at = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()

    bad_short = {
        "service_type": "TRANSPORT",
        "contact_org_name": "Công ty Test SĐT Ngắn",
        "contact_name": "Nguyễn A",
        "contact_phone": "09123456",
        "pickup_address": "Hà Nội",
        "delivery_address": "Hải Phòng",
        "cargo_description": "Hàng mẫu",
        "weight_kg": 500,
        "planned_pickup_at": planned_at,
        "consent_accepted": True,
    }
    assert client.post("/api/v1/public/requests", json=bad_short).status_code == 422

    bad_long = {**bad_short, "contact_phone": "091234567890"}
    assert client.post("/api/v1/public/requests", json=bad_long).status_code == 422

    ok_plus84 = {**bad_short, "contact_phone": "+84 912-345-678"}
    r_ok = client.post("/api/v1/public/requests", json=ok_plus84)
    assert r_ok.status_code == 201

    reqs = client.get("/api/v1/sales/requests", headers=sal_h).json()["items"]
    matched = next(r for r in reqs if r["code"] == r_ok.json()["request_code"])
    assert matched["contact_phone"] == "0912345678"

    r_cust_bad = client.post(
        "/api/v1/sales/customers",
        headers=sal_h,
        json={
            "customer_type": "INDIVIDUAL",
            "name": "Khách SĐT 8 số",
            "contact_name": "Khách SĐT 8 số",
            "phone": "09123456",
        },
    )
    assert r_cust_bad.status_code == 422


def test_remember_session_and_one_hour_absolute_expiry(client):
    """Remember-me login stays valid across requests within 1h from initial login and obeys ADM-01 30m idle & 60m hard cap."""
    from app.database import SessionLocal
    from app.models import UserSession
    from app.security import hash_token

    r = client.post(
        "/api/v1/auth/login",
        json={"username": "manager", "password": "Manager@123", "remember_me": True},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["remember_me"] is True
    assert body["expires_in_seconds"] == 3600
    hdr = {"Authorization": f"Bearer {body['access_token']}"}
    assert client.get("/api/v1/auth/me", headers=hdr).status_code == 200

    # Active 61 minutes after initial login (last_activity_at is fresh, created_at > 60m) -> MUST expire!
    db = SessionLocal()
    try:
        sess = db.query(UserSession).filter(UserSession.token_hash == hash_token(body["access_token"])).one()
        sess.created_at = datetime.now(timezone.utc) - timedelta(minutes=61)
        sess.last_activity_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()
    finally:
        db.close()

    r_exp = client.get("/api/v1/auth/me", headers=hdr)
    assert r_exp.status_code == 401
    assert r_exp.json()["detail"]["error_code"] == "SESSION_EXPIRED"

    # Idle 31 minutes even within 1h -> ADM-01 idle timeout still rejects!
    r2 = client.post(
        "/api/v1/auth/login",
        json={"username": "sales01", "password": "Sales@12345", "remember_me": True},
    )
    assert r2.status_code == 200
    tok2 = r2.json()["access_token"]
    db = SessionLocal()
    try:
        sess2 = db.query(UserSession).filter(UserSession.token_hash == hash_token(tok2)).one()
        sess2.created_at = datetime.now(timezone.utc) - timedelta(minutes=40)
        sess2.last_activity_at = datetime.now(timezone.utc) - timedelta(minutes=31)
        db.commit()
    finally:
        db.close()

    r_idle = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tok2}"})
    assert r_idle.status_code == 401
    assert r_idle.json()["detail"]["error_code"] == "SESSION_EXPIRED"


def test_round1_council_backend_security_regressions(client, tmp_path):
    """Regressions for Round 1 Council findings: SPA path traversal, order IDOR/price leak, BR-11 dup line, fail-closed attachment, ADM transport isolation."""
    import io
    import json
    from app.database import SessionLocal
    from app.models import ServiceOrder, WarehouseLot

    sal_h = _login(client, "sales01", "Sales@12345")
    dsp_h = _login(client, "dispatch01", "Dispatch@123")
    whs_h = _login(client, "warehouse01", "Warehouse@123")
    adm_h = _login(client, "admin", "Admin@12345")

    # 1. Cross-role IDOR & quote price leak on GET /api/v1/sales/orders/{id}
    db = SessionLocal()
    try:
        whs_order = db.query(ServiceOrder).filter(ServiceOrder.service_type == "WAREHOUSE").first()
        rnt_order = db.query(ServiceOrder).filter(ServiceOrder.service_type == "RENTAL").first()
        trn_order = db.query(ServiceOrder).filter(ServiceOrder.service_type == "TRANSPORT").first()
        lot = db.query(WarehouseLot).filter(WarehouseLot.status == "IN_STORAGE").first()
        lot_id = lot.id if lot else None
        line_id = lot.lines[0].id if (lot and lot.lines) else None
    finally:
        db.close()

    if whs_order:
        assert client.get(f"/api/v1/sales/orders/{whs_order.id}", headers=dsp_h).status_code == 403
    if rnt_order:
        assert client.get(f"/api/v1/sales/orders/{rnt_order.id}", headers=whs_h).status_code == 403
    if trn_order:
        # Inject full API-style quote snapshot dict to confirm prices are stripped for non-finance roles
        db = SessionLocal()
        try:
            o = db.get(ServiceOrder, trn_order.id)
            o.snapshot_json = json.dumps({
                "customer": {"name": "Test Cust"},
                "quote": {
                    "code": "Q-TEST-1",
                    "total_amount_vnd": 15000000,
                    "lines": [{"description": "Vận tải", "quantity": 1, "unit_label": "chuyến", "unit_price_vnd": 15000000, "line_total_vnd": 15000000}],
                },
            }, ensure_ascii=False)
            db.commit()
        finally:
            db.close()

        r_sal_trn = client.get(f"/api/v1/sales/orders/{trn_order.id}", headers=sal_h)
        assert r_sal_trn.status_code == 200
        assert r_sal_trn.json()["snapshot"]["quote"]["total_amount_vnd"] == 15000000

        r_dsp_trn = client.get(f"/api/v1/sales/orders/{trn_order.id}", headers=dsp_h)
        assert r_dsp_trn.status_code == 200
        j_trn = r_dsp_trn.json()
        assert "financials" not in j_trn
        q_snap = (j_trn.get("snapshot") or {}).get("quote") or {}
        assert isinstance(q_snap, dict)
        for k in ("total_amount_vnd", "subtotal_vnd", "discount_vnd", "tax_vnd", "deposit_vnd"):
            assert k not in q_snap
        for ln in q_snap.get("lines") or []:
            assert "unit_price_vnd" not in ln and "line_total_vnd" not in ln

    # 2. BR-11 duplicate lot_line_id blocked with 422 on OUTBOUND draft creation
    if lot_id is not None and line_id is not None:
        r_dup = client.post(
            f"/api/v1/warehouse/lots/{lot_id}/documents",
            json={
                "doc_type": "OUTBOUND",
                "occurred_at": datetime.now(timezone.utc).isoformat(),
                "counterparty_name": "Test Dup",
                "lines": [
                    {"lot_line_id": line_id, "quantity": 1},
                    {"lot_line_id": line_id, "quantity": 1},
                ],
            },
            headers=whs_h,
        )
        assert r_dup.status_code == 422
        assert r_dup.json()["detail"]["error_code"] == "DUPLICATE_LOT_LINE"

    # 3. Fail-closed RBAC on attachment without entity_type
    png_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32
    r_up = client.post(
        "/api/v1/attachments/upload",
        files={"file": ("note.png", io.BytesIO(png_bytes), "image/png")},
        headers=sal_h,
    )
    assert r_up.status_code == 201
    att_id = r_up.json()["id"]
    assert client.get(f"/api/v1/attachments/{att_id}/download", headers=sal_h).status_code == 200
    assert client.get(f"/api/v1/attachments/{att_id}/download", headers=adm_h).status_code == 403
    assert client.get(f"/api/v1/attachments/{att_id}/download", headers=whs_h).status_code == 403

    # 4. ADM isolated from transport vehicles & drivers PII (NEG-21)
    assert client.get("/api/v1/transport/vehicles", headers=adm_h).status_code == 403
    assert client.get("/api/v1/transport/drivers", headers=adm_h).status_code == 403
    assert client.get("/api/v1/transport/vehicles", headers=dsp_h).status_code == 200
    assert client.get("/api/v1/transport/drivers", headers=dsp_h).status_code == 200

    # 5. SPA path traversal containment check (tests real resolve_spa_asset helper)
    from app.main import resolve_spa_asset

    dist_dir = tmp_path / "dist"
    dist_dir.mkdir()
    index_html = (dist_dir / "index.html").resolve()
    index_html.write_text("<html>SPA</html>", encoding="utf-8")
    asset_js = dist_dir / "app.js"
    asset_js.write_text("console.log('ok')", encoding="utf-8")
    secret_file = tmp_path / ".env"
    secret_file.write_text("SECRET=DO_NOT_LEAK", encoding="utf-8")

    assert resolve_spa_asset(dist_dir, "../.env") == index_html
    assert resolve_spa_asset(dist_dir, str(secret_file)) == index_html
    assert resolve_spa_asset(dist_dir, "app.js") == asset_js.resolve()


