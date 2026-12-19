import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { apiFetch, formatDateTimeVn, formatVnd, newIdempotencyKey } from "../../api/client";
import { StatusBadge } from "../../components/StatusBadge";
import { useAuth } from "../../context/AuthContext";

export const WarehousePage: React.FC = () => {
  const { hasAnyRole } = useAuth();
  const isWhs = hasAnyRole(["WHS"]);
  const isMgr = hasAnyRole(["MGR"]);
  const [lots, setLots] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  const load = async () => {
    try {
      const res = await apiFetch("/api/v1/warehouse/lots");
      setLots(res.items || []);
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  useEffect(() => {
    load();
  }, []);

  const createDraftDoc = async (lot: any, docType: "INBOUND" | "OUTBOUND", lineId: number) => {
    const qty = window.prompt(`Nhập số lượng ${docType} (nguyên dương):`, "10");
    if (qty === null) return;
    const trimmedQty = qty.trim();
    if (!/^[1-9]\d*$/.test(trimmedQty)) {
      setMsg({ type: "error", text: `Vi phạm BR-10: '${trimmedQty}' không hợp lệ — số lượng kho phải là số nguyên dương (>= 1).` });
      return;
    }
    const person = window.prompt("Tên người giao/nhận:", "Đại diện khách hàng");
    if (!person || !person.trim()) return;
    setMsg(null);
    try {
      await apiFetch(`/api/v1/warehouse/lots/${lot.id}/documents`, {
        method: "POST",
        body: {
          doc_type: docType,
          occurred_at: new Date().toISOString(),
          counterparty_name: person.trim(),
          lines: [{ lot_line_id: lineId, quantity: Number(trimmedQty) }],
        },
      });
      setMsg({ type: "success", text: `Đã lập phiếu ${docType} ở trạng thái DRAFT (chưa đổi tồn kho).` });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const postDoc = async (docId: number) => {
    setMsg(null);
    try {
      await apiFetch(`/api/v1/warehouse/documents/${docId}/post`, { method: "POST" });
      setMsg({ type: "success", text: "Đã xác nhận phiếu (POSTED) và cập nhật tồn kho." });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const cancelDoc = async (docId: number) => {
    try {
      await apiFetch(`/api/v1/warehouse/documents/${docId}/cancel`, { method: "POST" });
      setMsg({ type: "success", text: "Đã hủy phiếu nháp." });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const decideAdj = async (docId: number, decision: "APPROVED" | "REJECTED") => {
    const promptTitle =
      decision === "APPROVED"
        ? "Ghi chú duyệt điều chỉnh tồn kho (MGR):"
        : "Nhập lý do TỪ CHỐI điều chỉnh tồn kho (MGR, bắt buộc):";
    const defaultNote = decision === "APPROVED" ? "Đã kiểm tra thực tế" : "";
    const note = window.prompt(promptTitle, defaultNote);
    if (note === null) return;
    const trimmedNote = note.trim();
    if (trimmedNote.length < 3) {
      setMsg({ type: "error", text: "Vui lòng nhập ghi chú/lý do hợp lệ (tối thiểu 3 ký tự)." });
      return;
    }
    try {
      await apiFetch(`/api/v1/warehouse/adjustments/${docId}/decide`, {
        method: "POST",
        body: { decision, approval_note: trimmedNote },
      });
      setMsg({ type: "success", text: `Đã ${decision === "APPROVED" ? "duyệt (APPROVED)" : "từ chối (REJECTED)"} phiếu điều chỉnh tồn kho.` });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const closeLot = async (lotId: number) => {
    if (!window.confirm("Xác nhận không còn đợt nhận hàng tiếp theo và đóng đơn kho COMPLETED (WHS-06)?")) return;
    try {
      await apiFetch(`/api/v1/warehouse/lots/${lotId}/close`, {
        method: "POST",
        body: { confirm_no_more_inbound: true },
      });
      setMsg({ type: "success", text: "Đã chốt hoàn tất dịch vụ kho (COMPLETED)." });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Kho bãi trung chuyển (WHS-01 → WHS-06)</h1>
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}
      <div className="alert alert-info" style={{ fontSize: "0.85rem" }}>
        <strong>Quy tắc BR-10 & BR-11:</strong> Tồn theo từng dòng hàng riêng biệt (không cộng gộp Kiện với Pallet). Bản DRAFT chưa trừ tồn; tồn về 0 không tự động đóng đơn.
      </div>

      {lots.map((lot) => (
        <div key={lot.id} className="card" style={{ marginBottom: 18 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
            <div>
              <h3 style={{ margin: 0 }}>{lot.code} <span style={{ color: "#64748b", fontWeight: 500 }}>({lot.order_code})</span></h3>
              <div style={{ fontSize: "0.82rem", color: "#475569" }}>
                {lot.lot_age_days !== null ? `Tuổi lô: ${lot.lot_age_days} ngày lịch` : "Chưa nhập kho hoặc đã hết tồn"}
              </div>
            </div>
            <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
              <StatusBadge value={lot.status} />
              {isWhs && lot.status === "IN_STORAGE" && (
                <button className="btn btn-success btn-sm" onClick={() => closeLot(lot.id)}>Kết thúc dịch vụ kho (WHS-06)</button>
              )}
            </div>
          </div>

          <h4 style={{ marginBottom: 6 }}>Dòng hàng & Tồn kho theo đơn vị</h4>
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th>Mã hàng</th><th>Tên hàng</th><th>Đơn vị</th><th>Dự kiến</th><th>Tổng nhập</th><th>Tổng xuất</th><th>Tồn hiện tại</th><th>Thao tác WHS</th></tr></thead>
              <tbody>
                {(lot.lines || []).map((ln: any) => (
                  <tr key={ln.lot_line_id}>
                    <td><strong>{ln.item_code}</strong></td>
                    <td>{ln.item_name}</td>
                    <td><span className="badge badge-gray">{ln.unit_name}</span></td>
                    <td>{ln.expected_qty}</td>
                    <td>{ln.total_in}</td>
                    <td>{ln.total_out}</td>
                    <td><strong>{ln.current_stock} {ln.unit_name}</strong></td>
                    <td>
                      <div className="td-actions">
                        {isWhs && !["COMPLETED", "CANCELLED"].includes(lot.status) && (
                          <>
                            <button className="btn btn-primary btn-sm" onClick={() => createDraftDoc(lot, "INBOUND", ln.lot_line_id)}>+ Nhập DRAFT</button>
                            <button className="btn btn-outline btn-sm" onClick={() => createDraftDoc(lot, "OUTBOUND", ln.lot_line_id)}>- Xuất DRAFT</button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h4 style={{ marginBottom: 6 }}>Chứng từ nhập / xuất / điều chỉnh</h4>
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th>Mã phiếu</th><th>Loại</th><th>Thời điểm</th><th>Chi tiết SL</th><th>Trạng thái</th><th>Hành động</th></tr></thead>
              <tbody>
                {(lot.documents || []).map((d: any) => (
                  <tr key={d.id}>
                    <td><strong>{d.code}</strong></td>
                    <td>{d.doc_type}</td>
                    <td>{formatDateTimeVn(d.occurred_at)}</td>
                    <td>
                      {d.lines
                        .map((x: any) => {
                          const matched = (lot.lines || []).find((l: any) => l.lot_line_id === x.lot_line_id);
                          return matched
                            ? `${matched.item_code}: ${x.quantity} ${matched.unit_name}`
                            : `Line#${x.lot_line_id}: ${x.quantity}`;
                        })
                        .join(", ")}
                    </td>
                    <td><StatusBadge value={d.status} /></td>
                    <td>
                      <div className="td-actions">
                        {isWhs && d.status === "DRAFT" && (
                          <>
                            <button className="btn btn-success btn-sm" onClick={() => postDoc(d.id)}>Xác nhận POST</button>
                            <button className="btn btn-danger btn-sm" onClick={() => cancelDoc(d.id)}>Hủy DRAFT</button>
                          </>
                        )}
                        {isMgr && d.status === "PENDING_APPROVAL" && (
                          <>
                            <button className="btn btn-success btn-sm" onClick={() => decideAdj(d.id, "APPROVED")}>Duyệt</button>
                            <button className="btn btn-danger btn-sm" onClick={() => decideAdj(d.id, "REJECTED")}>Từ chối</button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ))}
    </div>
  );
};

export const PaymentsPage: React.FC = () => {
  const { hasAnyRole } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const isFin = hasAnyRole(["FIN"]);
  const [data, setData] = useState<any>({ summary: {}, items: [] });
  const [overdueOnly, setOverdueOnly] = useState(() => searchParams.get("overdue_only") === "true");
  const [msg, setMsg] = useState<{ type: "error" | "success" | "warning"; text: string } | null>(null);

  useEffect(() => {
    const qsOverdue = searchParams.get("overdue_only");
    if (qsOverdue === null) return;
    setOverdueOnly(qsOverdue === "true");
  }, [searchParams]);

  const load = async () => {
    try {
      const res = await apiFetch(`/api/v1/payments/receivables?overdue_only=${overdueOnly}`);
      setData(res);
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  useEffect(() => {
    load();
  }, [overdueOnly]);

  const recordReceipt = async (orderId: number, remaining: number) => {
    const amt = window.prompt(`Số tiền thu (VND, tối đa ${remaining.toLocaleString("vi-VN")}):`, String(remaining));
    if (amt === null) return;
    const cleanedAmt = amt.trim().replace(/[.,\s]/g, "");
    if (!/^[1-9]\d*$/.test(cleanedAmt)) {
      setMsg({ type: "error", text: `Số tiền '${amt}' không hợp lệ. Vui lòng nhập số nguyên dương VND (> 0).` });
      return;
    }
    const parsedAmt = Number(cleanedAmt);
    const method = window.confirm("Bấm OK cho CHUYỂN KHOẢN (BANK_TRANSFER), Cancel cho TIỀN MẶT (CASH)") ? "BANK_TRANSFER" : "CASH";
    let bankRef: string | null = null;
    if (method === "BANK_TRANSFER") {
      const rawRef = window.prompt("Nhập mã tham chiếu chuyển khoản (bắt buộc):", `FT-${Date.now()}`);
      if (rawRef === null) return;
      bankRef = rawRef.trim();
      if (!bankRef) {
        setMsg({ type: "error", text: "Chuyển khoản (BANK_TRANSFER) bắt buộc nhập mã tham chiếu." });
        return;
      }
    }
    try {
      await apiFetch("/api/v1/payments/receipts", {
        method: "POST",
        idempotencyKey: newIdempotencyKey(`pay-${orderId}`),
        body: {
          order_id: orderId,
          amount_vnd: parsedAmt,
          paid_at: new Date().toISOString(),
          method,
          bank_reference: bankRef,
        },
      });
      setMsg({ type: "success", text: "Đã ghi nhận giao dịch thu tiền (POSTED)." });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const reverseReceipt = async (payId: number) => {
    const reason = window.prompt("Nhập lý do đảo khoản thu nhập sai (PAY-03, tối thiểu 3 ký tự):", "Nhập sai số tiền / sai đơn");
    if (reason === null) return;
    const trimmedReason = reason.trim();
    if (trimmedReason.length < 3) {
      setMsg({ type: "error", text: "Lý do đảo khoản thu phải có ít nhất 3 ký tự hợp lệ (không được để trống hoặc toàn khoảng trắng)." });
      return;
    }
    try {
      await apiFetch(`/api/v1/payments/receipts/${payId}/reverse`, { method: "POST", body: { reason: trimmedReason } });
      setMsg({ type: "success", text: "Đã đảo toàn phần khoản thu và cập nhật số dư." });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
        <h1 style={{ marginTop: 0 }}>Theo dõi thanh toán & Công nợ (PAY-01 → PAY-04)</h1>
        <label style={{ fontSize: "0.9rem", fontWeight: 600 }}>
          <input
            type="checkbox"
            checked={overdueOnly}
            onChange={(e) => {
              const next = e.target.checked;
              setOverdueOnly(next);
              setSearchParams(next ? { overdue_only: "true" } : {}, { replace: true });
            }}
          />{" "}
          Chỉ hiện đơn quá hạn
        </label>
      </div>
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      <div className="grid-3" style={{ marginBottom: 16 }}>
        <div className="kpi-card"><div className="kpi-label">Tổng phải thu (theo bộ lọc)</div><div className="kpi-val">{formatVnd(data.summary?.total_receivable_vnd)}</div></div>
        <div className="kpi-card"><div className="kpi-label">Tổng đã thu hợp lệ</div><div className="kpi-val" style={{ color: "#059669" }}>{formatVnd(data.summary?.total_collected_vnd)}</div></div>
        <div className="kpi-card"><div className="kpi-label">Tổng còn phải thu</div><div className="kpi-val" style={{ color: "#0284c7" }}>{formatVnd(data.summary?.total_remaining_vnd)}</div></div>
      </div>

      <div className="card table-wrap">
        <table className="data-table">
          <thead><tr><th>Đơn & Khách</th><th>Trạng thái đơn</th><th>Hạn TT</th><th>Phải thu / Đã thu / Còn</th><th>Lịch sử thu & đảo</th><th>Thao tác FIN</th></tr></thead>
          <tbody>
            {(data.items || []).map((row: any) => (
              <tr key={row.order_id}>
                <td><strong>{row.order_code}</strong><div>{row.customer_name} ({row.service_type})</div></td>
                <td><StatusBadge value={row.order_status} /></td>
                <td>{row.financials.payment_due_date} {row.financials.is_overdue && <span className="badge badge-red">QUÁ HẠN</span>}</td>
                <td>
                  <div>Phải thu: <strong>{formatVnd(row.financials.total_receivable_vnd)}</strong></div>
                  <div style={{ color: "#059669" }}>Đã thu: {formatVnd(row.financials.total_collected_vnd)}</div>
                  <div>Còn lại: <strong>{formatVnd(row.financials.remaining_vnd)}</strong> <StatusBadge value={row.financials.payment_status} /></div>
                </td>
                <td>
                  {(row.payments || []).map((p: any) => (
                    <div key={p.id} style={{ fontSize: "0.8rem", marginBottom: 4 }}>
                      <strong>{p.code}</strong> ({p.record_type}): {formatVnd(p.amount_vnd)} [{p.method}] <StatusBadge value={p.status} />
                      {isFin && p.record_type === "RECEIPT" && p.status === "POSTED" && (
                        <button className="btn btn-danger btn-sm" style={{ marginLeft: 6, padding: "2px 6px", fontSize: "0.72rem" }} onClick={() => reverseReceipt(p.id)}>Đảo thu</button>
                      )}
                    </div>
                  ))}
                </td>
                <td>
                  {isFin && row.financials.remaining_vnd > 0 && row.order_status !== "CANCELLED" && (
                    <button className="btn btn-primary btn-sm" onClick={() => recordReceipt(row.order_id, row.financials.remaining_vnd)}>+ Ghi thu tiền</button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
