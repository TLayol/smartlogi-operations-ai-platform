import React, { useEffect, useState } from "react";
import { ClipboardCopy, FileDown, UserPlus } from "lucide-react";
import { ApiError, apiFetch, formatDateTimeVn, formatVnd, getStoredToken, newIdempotencyKey } from "../../api/client";
import { SERVICE_LABELS, StatusBadge } from "../../components/StatusBadge";
import { useAuth } from "../../context/AuthContext";

export const SalesPage: React.FC = () => {
  const { hasAnyRole } = useAuth();
  const isSal = hasAnyRole(["SAL"]);
  const isMgr = hasAnyRole(["MGR"]);

  const [tab, setTab] = useState<"requests" | "customers" | "quotes" | "orders">("requests");
  const [requests, setRequests] = useState<any[]>([]);
  const [customers, setCustomers] = useState<any[]>([]);
  const [quotes, setQuotes] = useState<any[]>([]);
  const [orders, setOrders] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "error" | "success" | "warning"; text: string } | null>(null);
  const [reissuedToken, setReissuedToken] = useState<{ code: string; token: string } | null>(null);
  const [tokenCopied, setTokenCopied] = useState(false);
  const [highlightOrderCode, setHighlightOrderCode] = useState<string | null>(null);

  // Customer form
  const [custForm, setCustForm] = useState({ customer_type: "COMPANY", name: "", contact_name: "", phone: "", email: "", address: "", confirm_duplicate: false, duplicate_note: "" });
  const [dupWarning, setDupWarning] = useState<any[] | null>(null);

  // Quote form
  const [quoteReqId, setQuoteReqId] = useState("");
  const [quoteValidUntil, setQuoteValidUntil] = useState(() => new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10));
  const [quoteDesc, setQuoteDesc] = useState("Phí dịch vụ trọn gói");
  const [quotePrice, setQuotePrice] = useState("2000000");

  const loadAll = async () => {
    try {
      const [r, c, q, o] = await Promise.all([
        apiFetch("/api/v1/sales/requests"),
        apiFetch("/api/v1/sales/customers"),
        apiFetch("/api/v1/sales/quotes"),
        apiFetch("/api/v1/sales/orders"),
      ]);
      setRequests(r.items || []);
      setCustomers(c.items || []);
      setQuotes(q.items || []);
      setOrders(o.items || []);
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleCreateCustomer = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    setDupWarning(null);
    try {
      await apiFetch("/api/v1/sales/customers", { method: "POST", body: custForm });
      setMsg({ type: "success", text: "Đã tạo hồ sơ khách hàng mới." });
      setCustForm({ customer_type: "COMPANY", name: "", contact_name: "", phone: "", email: "", address: "", confirm_duplicate: false, duplicate_note: "" });
      loadAll();
    } catch (err: any) {
      if (err instanceof ApiError && err.errorCode === "DUPLICATE_CONTACT_WARNING") {
        setDupWarning(err.detail?.duplicates || []);
        setMsg({ type: "warning", text: err.message });
      } else {
        setMsg({ type: "error", text: err.message });
      }
    }
  };

  const attachCustomerToRequest = async (reqId: number, customerId: number) => {
    setMsg(null);
    try {
      await apiFetch(`/api/v1/sales/requests/${reqId}`, {
        method: "PATCH",
        body: { customer_id: customerId, status: "CLARIFYING" },
      });
      setMsg({ type: "success", text: "Đã gắn khách hàng và chuyển yêu cầu sang CLARIFYING." });
      loadAll();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleReissueToken = async (reqId: number) => {
    const method = window.prompt("Nhập cách xác minh người liên hệ (VD: Gọi xác minh qua SĐT đăng ký):", "Gọi xác minh qua SĐT đăng ký");
    if (method === null) return;
    const reason = window.prompt("Nhập lý do cấp lại token:", "Khách báo mất token tra cứu");
    if (reason === null) return;
    if (method.trim().length < 3 || reason.trim().length < 3) {
      setMsg({ type: "error", text: "Cách xác minh và lý do cấp lại token phải có ít nhất 3 ký tự hợp lệ." });
      return;
    }
    try {
      const res = await apiFetch(`/api/v1/sales/requests/${reqId}/reissue-token`, {
        method: "POST",
        body: { verification_method: method.trim(), reason: reason.trim() },
      });
      setReissuedToken({ code: res.request_code, token: res.tracking_token });
      setTokenCopied(false);
      setMsg({ type: "success", text: `Đã cấp lại token cho ${res.request_code}. Token cũ đã vô hiệu — sao chép ngay ở khung bên dưới.` });
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleCreateQuote = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/api/v1/sales/quotes", {
        method: "POST",
        body: {
          request_id: Number(quoteReqId),
          valid_until: quoteValidUntil,
          lines: [{ description: quoteDesc, quantity: 1, unit_label: "gói", unit_price_vnd: Number(quotePrice) }],
        },
      });
      setMsg({ type: "success", text: "Đã tạo báo giá DRAFT." });
      loadAll();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleSendQuote = async (id: number) => {
    setMsg(null);
    try {
      await apiFetch(`/api/v1/sales/quotes/${id}/send`, { method: "POST" });
      setMsg({ type: "success", text: "Đã phát hành báo giá (SENT). Các bản SENT cũ của yêu cầu (nếu có) đã chuyển SUPERSEDED." });
      loadAll();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleAcceptQuote = async (id: number) => {
    const due = window.prompt("Nhập ngày đến hạn thanh toán (YYYY-MM-DD):", new Date(Date.now() + 7 * 86400000).toISOString().slice(0, 10));
    if (!due) return;
    const note = window.prompt("Ghi nhận bằng chứng khách chấp thuận (kênh & nội dung):", "Khách xác nhận đồng ý báo giá qua email");
    if (!note) return;
    try {
      const ord = await apiFetch(`/api/v1/sales/quotes/${id}/accept`, {
        method: "POST",
        idempotencyKey: newIdempotencyKey(`acc-${id}`),
        body: { response_channel: "EMAIL", response_note: note.trim(), payment_due_date: due.trim() },
      });
      setHighlightOrderCode(ord.code);
      setTab("orders");
      setMsg({ type: "success", text: `Đã chốt báo giá và sinh đơn dịch vụ ${ord.code} (CONFIRMED) — đã tự động chuyển sang tab Đơn dịch vụ.` });
      loadAll();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const downloadPdf = async (id: number, code: string) => {
    const res = await fetch(`/api/v1/sales/quotes/${id}/pdf`, {
      headers: { Authorization: `Bearer ${getStoredToken()}` },
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${code}.pdf`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleProposeSurcharge = async (orderId: number) => {
    const amt = window.prompt("Số tiền phụ phí đề nghị (VND):", "300000");
    if (amt === null) return;
    const cleanedAmt = amt.trim().replace(/[.,\s]/g, "");
    if (!/^[1-9]\d*$/.test(cleanedAmt)) {
      setMsg({ type: "error", text: `Số tiền phụ phí '${amt}' không hợp lệ (phải là số nguyên dương VND).` });
      return;
    }
    const reason = window.prompt("Lý do phát sinh phụ phí:", "Phát sinh chờ bốc xếp / trả xe muộn");
    if (reason === null || reason.trim().length < 3) {
      setMsg({ type: "error", text: "Vui lòng nhập lý do phát sinh phụ phí hợp lệ (tối thiểu 3 ký tự)." });
      return;
    }
    try {
      await apiFetch(`/api/v1/sales/orders/${orderId}/surcharges`, {
        method: "POST",
        body: { amount_vnd: Number(cleanedAmt), reason: reason.trim() },
      });
      setMsg({ type: "success", text: "Đã tạo đề nghị phụ phí (PENDING) chờ MGR duyệt." });
      loadAll();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleDecideSurcharge = async (surId: number, decision: "APPROVED" | "REJECTED") => {
    const note = window.prompt(`Ghi chú quyết định ${decision}:`, decision === "APPROVED" ? "Đồng ý duyệt phụ phí" : "");
    if (note === null || note.trim().length < 3) {
      setMsg({ type: "error", text: "Vui lòng nhập ghi chú quyết định (tối thiểu 3 ký tự)." });
      return;
    }
    try {
      await apiFetch(`/api/v1/sales/surcharges/${surId}/decide`, {
        method: "POST",
        body: { decision, decision_note: note.trim() },
      });
      setMsg({ type: "success", text: `Đã ${decision} phụ phí.` });
      loadAll();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleCancelOrder = async (orderId: number) => {
    const reason = window.prompt("Nhập lý do hủy đơn (MGR xác nhận theo BR-15):", "Khách hủy đơn trước khi vận hành");
    if (reason === null || reason.trim().length < 3) {
      setMsg({ type: "error", text: "Vui lòng nhập lý do hủy đơn hợp lệ (tối thiểu 3 ký tự)." });
      return;
    }
    try {
      await apiFetch(`/api/v1/sales/orders/${orderId}/cancel`, { method: "POST", body: { reason: reason.trim() } });
      setMsg({ type: "success", text: "Đã hủy đơn và giải phóng lịch giữ (nếu có)." });
      loadAll();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const activeCustomers = customers.filter((c) => c.status === "ACTIVE");

  const quickPrefillCustomerFromRequest = (r: any) => {
    setCustForm({
      customer_type: "COMPANY",
      name: r.contact_org_name || "",
      contact_name: r.contact_name || "",
      phone: r.contact_phone || "",
      email: r.contact_email || "",
      address: "",
      confirm_duplicate: false,
      duplicate_note: "",
    });
    setDupWarning(null);
    setTab("customers");
    setMsg({
      type: "warning",
      text: `Đã điền sẵn thông tin khách từ ${r.code} sang form Tạo hồ sơ khách hàng. Kiểm tra và bấm Tạo hồ sơ, sau đó quay lại tab Yêu cầu để gắn.`,
    });
  };

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Kinh doanh & Đơn dịch vụ (SAL-01 → SAL-09)</h1>
      {isMgr && !isSal && (
        <div className="alert alert-info" style={{ fontSize: "0.85rem" }}>
          <strong>Chế độ giám sát (MGR):</strong> Xử lý yêu cầu mới, lập &amp; chốt báo giá thuộc vai trò <strong>SAL</strong>. Vai trò <strong>MGR</strong> thực hiện duyệt ngoại lệ tại tab <strong>Đơn dịch vụ</strong> (<em>Duyệt/Từ chối Phụ phí SAL-08</em>, <em>Hủy đơn BR-15</em>) và tại <strong>Kho trung chuyển</strong> (<em>Duyệt điều chỉnh kho WHS-05</em>).
        </div>
      )}
      {reissuedToken && (
        <div className="card" style={{ marginBottom: 14, borderColor: "#0284c7", background: "#f0f9ff" }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 12, flexWrap: "wrap" }}>
            <div style={{ flex: 1, minWidth: 240 }}>
              <div style={{ fontWeight: 700, color: "#0369a1", marginBottom: 4 }}>
                Token tra cứu mới cho {reissuedToken.code} (Chỉ hiển thị 1 lần theo NFR-03)
              </div>
              <div style={{ fontSize: "0.84rem", marginBottom: 6 }}>
                Mã hồ sơ: <strong>{reissuedToken.code}</strong>
              </div>
              <code
                style={{
                  display: "inline-block",
                  padding: "6px 10px",
                  background: "#fff",
                  border: "1px solid #bae6fd",
                  borderRadius: 6,
                  fontSize: "0.88rem",
                  fontWeight: 700,
                  userSelect: "all",
                  wordBreak: "break-all",
                }}
              >
                {reissuedToken.token}
              </code>
            </div>
            <div className="td-actions">
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={() => {
                  navigator.clipboard?.writeText(reissuedToken.token);
                  setTokenCopied(true);
                }}
              >
                <ClipboardCopy size={14} /> {tokenCopied ? "Đã sao chép Token!" : "Sao chép Token"}
              </button>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={() => {
                  navigator.clipboard?.writeText(`${reissuedToken.code} | ${reissuedToken.token}`);
                  setTokenCopied(true);
                }}
              >
                Copy Mã + Token
              </button>
              <button type="button" className="btn btn-outline btn-sm" onClick={() => setReissuedToken(null)}>
                Đã lưu &amp; Ẩn
              </button>
            </div>
          </div>
        </div>
      )}
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      <div className="tabs">
        <button className={`tab-btn ${tab === "requests" ? "active" : ""}`} onClick={() => setTab("requests")}>Yêu cầu ({requests.length})</button>
        <button className={`tab-btn ${tab === "customers" ? "active" : ""}`} onClick={() => setTab("customers")}>Khách hàng ({customers.length})</button>
        <button className={`tab-btn ${tab === "quotes" ? "active" : ""}`} onClick={() => setTab("quotes")}>Báo giá ({quotes.length})</button>
        <button className={`tab-btn ${tab === "orders" ? "active" : ""}`} onClick={() => setTab("orders")}>Đơn dịch vụ ({orders.length})</button>
      </div>

      {tab === "requests" && (
        <div className="card table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Mã YC</th>
                <th>Nguồn</th>
                <th>Dịch vụ</th>
                <th>Liên hệ</th>
                <th>Khách hàng</th>
                <th>Trạng thái</th>
                <th>Thao tác SAL</th>
              </tr>
            </thead>
            <tbody>
              {requests.map((r) => (
                <tr key={r.id}>
                  <td><strong>{r.code}</strong><div style={{ fontSize: "0.75rem", color: "#64748b" }}>{formatDateTimeVn(r.created_at)}</div></td>
                  <td><StatusBadge value={r.source} /></td>
                  <td>{SERVICE_LABELS[r.service_type]}</td>
                  <td><strong>{r.contact_org_name}</strong><div>{r.contact_name} · {r.contact_phone}</div></td>
                  <td>
                    {r.customer_name || (
                      isSal && r.status !== "CONFIRMED" ? (
                        <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                          <select className="form-control" style={{ padding: "4px 6px", fontSize: "0.8rem" }} defaultValue="" onChange={(e) => e.target.value && attachCustomerToRequest(r.id, Number(e.target.value))}>
                            <option value="">-- Gắn khách ACTIVE --</option>
                            {activeCustomers.map((c) => <option key={c.id} value={c.id}>{c.code} - {c.name}</option>)}
                          </select>
                          <button
                            type="button"
                            className="btn btn-outline btn-sm"
                            style={{ fontSize: "0.74rem", padding: "3px 6px" }}
                            onClick={() => quickPrefillCustomerFromRequest(r)}
                          >
                            <UserPlus size={12} /> Tạo nhanh KH từ YC này
                          </button>
                        </div>
                      ) : "Chưa gắn"
                    )}
                  </td>
                  <td><StatusBadge value={r.status} />{r.order_code && <div style={{ fontSize: "0.76rem" }}>→ {r.order_code}</div>}</td>
                  <td>
                    {isSal && (
                      <button className="btn btn-outline btn-sm" onClick={() => handleReissueToken(r.id)}>Cấp lại Token</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "customers" && (
        <div className="grid-2">
          {isSal && (
            <form className="card" onSubmit={handleCreateCustomer}>
              <h3 style={{ marginTop: 0 }}>Tạo hồ sơ khách hàng (SAL-01)</h3>
              <div className="form-group">
                <label className="form-label">Loại khách</label>
                <select className="form-control" value={custForm.customer_type} onChange={(e) => setCustForm({ ...custForm, customer_type: e.target.value })}>
                  <option value="COMPANY">Doanh nghiệp</option>
                  <option value="INDIVIDUAL">Cá nhân</option>
                </select>
              </div>
              <div className="form-group"><label className="form-label">Tên khách hàng / Công ty *</label><input className="form-control" required value={custForm.name} onChange={(e) => setCustForm({ ...custForm, name: e.target.value })} /></div>
              <div className="form-group"><label className="form-label">Người liên hệ *</label><input className="form-control" required value={custForm.contact_name} onChange={(e) => setCustForm({ ...custForm, contact_name: e.target.value })} /></div>
              <div className="form-group"><label className="form-label">Điện thoại * (10 chữ số)</label><input className="form-control" type="tel" inputMode="tel" maxLength={14} placeholder="0912345678" required value={custForm.phone} onChange={(e) => setCustForm({ ...custForm, phone: e.target.value })} /></div>
              <div className="form-group"><label className="form-label">Email</label><input className="form-control" value={custForm.email} onChange={(e) => setCustForm({ ...custForm, email: e.target.value })} /></div>
              {dupWarning && (
                <div className="alert alert-warning">
                  <div><strong>Cảnh báo trùng liên hệ:</strong> {dupWarning.map((d) => `${d.code} (${d.name})`).join(", ")}</div>
                  <label style={{ display: "block", marginTop: 6 }}>
                    <input type="checkbox" checked={custForm.confirm_duplicate} onChange={(e) => setCustForm({ ...custForm, confirm_duplicate: e.target.checked })} /> Xác nhận tạo hồ sơ riêng (không tự gộp)
                  </label>
                  <input className="form-control" style={{ marginTop: 6 }} placeholder="Nhập lý do tạo riêng *" value={custForm.duplicate_note} onChange={(e) => setCustForm({ ...custForm, duplicate_note: e.target.value })} />
                </div>
              )}
              <button className="btn btn-primary">Lưu khách hàng</button>
            </form>
          )}
          <div className="card table-wrap" style={{ gridColumn: isSal ? undefined : "1 / -1" }}>
            <h3 style={{ marginTop: 0 }}>Danh sách khách hàng</h3>
            <table className="data-table">
              <thead><tr><th>Mã</th><th>Tên & Liên hệ</th><th>SĐT</th><th>Trạng thái</th></tr></thead>
              <tbody>
                {customers.map((c) => (
                  <tr key={c.id}>
                    <td><strong>{c.code}</strong></td>
                    <td>{c.name}<div style={{ fontSize: "0.78rem", color: "#64748b" }}>{c.contact_name}</div></td>
                    <td>{c.phone}</td>
                    <td><StatusBadge value={c.status} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "quotes" && (
        <div>
          {isSal && (
            <form className="card" style={{ marginBottom: 16 }} onSubmit={handleCreateQuote}>
              <h3 style={{ marginTop: 0 }}>Lập báo giá DRAFT mới (SAL-04)</h3>
              <div className="grid-4">
                <div className="form-group">
                  <label className="form-label">Chọn Yêu cầu đã gắn khách *</label>
                  <select className="form-control" required value={quoteReqId} onChange={(e) => setQuoteReqId(e.target.value)}>
                    <option value="">-- Chọn yêu cầu --</option>
                    {requests.filter((r) => r.customer_id && !["CONFIRMED", "CLOSED_LOST"].includes(r.status)).map((r) => (
                      <option key={r.id} value={r.id}>{r.code} ({r.service_type} - {r.customer_name})</option>
                    ))}
                  </select>
                </div>
                <div className="form-group"><label className="form-label">Hạn hiệu lực *</label><input className="form-control" type="date" required value={quoteValidUntil} onChange={(e) => setQuoteValidUntil(e.target.value)} /></div>
                <div className="form-group"><label className="form-label">Nội dung dòng phí *</label><input className="form-control" required value={quoteDesc} onChange={(e) => setQuoteDesc(e.target.value)} /></div>
                <div className="form-group"><label className="form-label">Đơn giá (VND) *</label><input className="form-control" type="number" min="1000" required value={quotePrice} onChange={(e) => setQuotePrice(e.target.value)} /></div>
              </div>
              <button className="btn btn-primary btn-sm">Tạo báo giá DRAFT</button>
            </form>
          )}
          <div className="card table-wrap">
            <table className="data-table">
              <thead><tr><th>Mã BG (Ver)</th><th>Dịch vụ</th><th>Tổng tiền (VND)</th><th>Hiệu lực</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
              <tbody>
                {quotes.map((q) => (
                  <tr key={q.id}>
                    <td><strong>{q.code}</strong> <span className="badge badge-gray">v{q.version_number}</span></td>
                    <td>{q.service_type}</td>
                    <td><strong>{formatVnd(q.total_amount_vnd)}</strong></td>
                    <td>{q.valid_until}</td>
                    <td><StatusBadge value={q.display_status} /></td>
                    <td>
                      <div className="td-actions">
                        <button className="btn btn-outline btn-sm" onClick={() => downloadPdf(q.id, q.code)}><FileDown size={14} /> PDF</button>
                        {isSal && q.status === "DRAFT" && <button className="btn btn-primary btn-sm" onClick={() => handleSendQuote(q.id)}>Phát hành (SENT)</button>}
                        {isSal && q.display_status === "SENT" && <button className="btn btn-success btn-sm" onClick={() => handleAcceptQuote(q.id)}>Khách chốt → Tạo Đơn</button>}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "orders" && (
        <div className="card table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Mã Đơn</th>
                <th>Khách hàng</th>
                <th>Dịch vụ</th>
                <th>Trạng thái chung / chi tiết</th>
                <th>Phải thu / Đã thu</th>
                <th>Phụ phí (SAL-08)</th>
                <th>Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {orders.map((o) => (
                <tr key={o.id} style={highlightOrderCode === o.code ? { background: "#ecfdf5" } : undefined}>
                  <td><strong>{o.code}</strong><div style={{ fontSize: "0.75rem", color: "#64748b" }}>{o.operational?.entity_code}</div></td>
                  <td>{o.customer_name}</td>
                  <td>{o.service_type}</td>
                  <td><StatusBadge value={o.status} /> <StatusBadge value={o.operational?.detail_status} /></td>
                  <td>
                    {o.financials ? (
                      <>
                        <div><strong>{formatVnd(o.financials.total_receivable_vnd)}</strong></div>
                        <div style={{ fontSize: "0.78rem", color: "#059669" }}>Thu: {formatVnd(o.financials.total_collected_vnd)}</div>
                        <StatusBadge value={o.financials.payment_status} />
                      </>
                    ) : "—"}
                  </td>
                  <td>
                    {(o.surcharges || []).map((s: any) => (
                      <div key={s.id} style={{ marginBottom: 4, fontSize: "0.8rem" }}>
                        {s.code}: <strong>{formatVnd(s.amount_vnd)}</strong> <StatusBadge value={s.status} />
                        {isMgr && s.status === "PENDING" && (
                          <span style={{ marginLeft: 4 }}>
                            <button className="btn btn-success btn-sm" style={{ padding: "2px 6px", fontSize: "0.72rem" }} onClick={() => handleDecideSurcharge(s.id, "APPROVED")}>Duyệt</button>{" "}
                            <button className="btn btn-danger btn-sm" style={{ padding: "2px 6px", fontSize: "0.72rem" }} onClick={() => handleDecideSurcharge(s.id, "REJECTED")}>Từ chối</button>
                          </span>
                        )}
                      </div>
                    ))}
                  </td>
                  <td>
                    <div className="td-actions">
                      {isSal && !["COMPLETED", "CANCELLED"].includes(o.status) && (
                        <button className="btn btn-outline btn-sm" onClick={() => handleProposeSurcharge(o.id)}>+ Phụ phí</button>
                      )}
                      {isMgr && o.status === "CONFIRMED" && (
                        <button className="btn btn-danger btn-sm" onClick={() => handleCancelOrder(o.id)}>Hủy đơn (BR-15)</button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};
