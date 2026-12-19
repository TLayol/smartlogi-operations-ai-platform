import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { BookOpen, Download, ShieldCheck } from "lucide-react";
import { apiFetch, formatDateTimeVn, formatVnd, getStoredToken } from "../../api/client";
import { useAuth } from "../../context/AuthContext";

export const DashboardPage: React.FC = () => {
  const { hasAnyRole } = useAuth();
  const [data, setData] = useState<any>(null);
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const load = () => {
    const qs = dateFrom && dateTo ? `?date_from=${dateFrom}&date_to=${dateTo}` : "";
    apiFetch(`/api/v1/admin/dashboard${qs}`).then(setData).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const exportCsv = async (type: "orders" | "debts") => {
    const token = getStoredToken();
    const res = await fetch(`/api/v1/admin/reports/export?report_type=${type}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `report_${type}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!data) return <div>Đang tải chỉ số Dashboard...</div>;

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 12, marginBottom: 18 }}>
        <div>
          <h1 style={{ margin: 0 }}>Dashboard Vận hành & Tài chính (ADM-05)</h1>
          <div style={{ fontSize: "0.84rem", color: "var(--p-muted)" }}>
            Snapshot tại thời điểm: <strong>{formatDateTimeVn(data.as_of)}</strong> (Chỉ hiển thị chỉ số trong phạm vi vai trò)
          </div>
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
          <input type="date" className="form-control" style={{ width: "auto" }} value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
          <input type="date" className="form-control" style={{ width: "auto" }} value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
          <button className="btn btn-outline btn-sm" onClick={load}>Lọc kỳ</button>
          {hasAnyRole(["MGR", "FIN", "SAL"]) && (
            <>
              <button className="btn btn-primary btn-sm" onClick={() => exportCsv("orders")}>
                <Download size={14} /> CSV Đơn hàng
              </button>
              <button className="btn btn-outline btn-sm" onClick={() => exportCsv("debts")}>
                <Download size={14} /> CSV Công nợ
              </button>
            </>
          )}
        </div>
      </div>

      <div className="grid-4" style={{ marginBottom: 18 }}>
        {data.sales && (
          <>
            <div className="kpi-card">
              <div className="kpi-label">Yêu cầu NEW</div>
              <div className="kpi-val">{data.sales.requests_new}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Yêu cầu chưa phân công SAL</div>
              <div className="kpi-val" style={{ color: "var(--warn-ink)" }}>{data.sales.requests_unassigned}</div>
            </div>
          </>
        )}
        {data.operations_fleet && (
          <>
            <div className="kpi-card">
              <div className="kpi-label">Xe đang chạy / Tổng đội xe</div>
              <div className="kpi-val">{data.operations_fleet.vehicles_in_use} / {data.operations_fleet.vehicles_total}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Chuyến & Thuê quá hạn vận hành</div>
              <div className="kpi-val" style={{ color: "var(--err-ink)" }}>
                {data.operations_fleet.trips_overdue + data.operations_fleet.rentals_overdue}
              </div>
            </div>
          </>
        )}
        {data.warehouse && (
          <div className="kpi-card">
            <div className="kpi-label">Lô kho đang lưu còn hàng</div>
            <div className="kpi-val">{data.warehouse.lots_with_positive_stock} / {data.warehouse.lots_in_storage}</div>
          </div>
        )}
        {data.finance && (
          <>
            <div className="kpi-card">
              <div className="kpi-label">Tổng còn phải thu (VND)</div>
              <div className="kpi-val" style={{ color: "var(--brand-700)" }}>{formatVnd(data.finance.total_remaining_vnd)}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Tổng đã thu hợp lệ</div>
              <div className="kpi-val" style={{ color: "var(--signal-green)" }}>{formatVnd(data.finance.total_collected_vnd)}</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Đơn quá hạn thanh toán</div>
              <div className="kpi-val" style={{ color: "var(--signal-red)" }}>{data.finance.overdue_payment_orders}</div>
            </div>
          </>
        )}
        {data.system_admin && (
          <>
            <div className="kpi-card">
              <div className="kpi-label">Tài khoản hoạt động / Tổng (ADM-02)</div>
              <div className="kpi-val">{data.system_admin.users_active} / {data.system_admin.users_total}</div>
              <div className="kpi-sub">
                Đang khóa: {data.system_admin.users_locked} · ADM hoạt động: {data.system_admin.active_admins}
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Trang CMS Website (PUB-05)</div>
              <div className="kpi-val" style={{ color: "var(--signal-green)" }}>{data.system_admin.cms_published} PUBLISHED</div>
              <div className="kpi-sub">
                Nháp: {data.system_admin.cms_draft} · Ẩn: {data.system_admin.cms_hidden}
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Tài liệu nghiệp vụ (POL-COM-003)</div>
              <div className="kpi-val" style={{ color: "var(--brand-700)" }}>{data.system_admin.docs_active} ACTIVE</div>
              <div className="kpi-sub">
                SUPERSEDED: {data.system_admin.docs_superseded} · Danh mục: {data.system_admin.master_data_active}
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Nhật ký kiểm toán Audit (ADM-04)</div>
              <div className="kpi-val" style={{ color: "var(--signal-amber)" }}>{data.system_admin.audit_logs_total}</div>
              <div className="kpi-sub">
                Toàn bộ thao tác hệ thống (bất biến)
              </div>
            </div>
          </>
        )}
      </div>

      {data.system_admin && !data.sales && !data.operations_fleet && !data.warehouse && !data.finance && (
        <div className="card" style={{ marginBottom: 18 }}>
          <h3 style={{ marginTop: 0, display: "flex", alignItems: "center", gap: 8 }}>
            <ShieldCheck size={18} /> Phạm vi Quản trị Hệ thống (ADM đơn vai trò — ADM-02 / ADM-05 / NEG-21)
          </h3>
          <p style={{ marginTop: 6, color: "var(--ink-700)", lineHeight: 1.6, maxWidth: "68ch" }}>
            Theo quy định phân tách quyền <strong>ADM-02 &amp; NEG-21</strong>, tài khoản chỉ có vai trò <code>ADM</code> không hiển thị chỉ số Kinh doanh, Vận hành hay Công nợ tài chính.
            Bạn quản lý tài khoản/vai trò, danh mục dùng chung, nội dung CMS công khai, kho tài liệu chính sách và nhật ký Audit tại các phân hệ sau:
          </p>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 12 }}>
            <Link to="/portal/admin" className="btn btn-primary btn-sm">
              <ShieldCheck size={14} /> Quản trị Tài khoản, Danh mục, CMS &amp; Audit
            </Link>
            <Link to="/portal/documents" className="btn btn-outline btn-sm">
              <BookOpen size={14} /> Kho Tài liệu Nghiệp vụ &amp; Quy định
            </Link>
          </div>
        </div>
      )}

      {data.orders_by_service && (
        <div className="card" style={{ marginBottom: 18 }}>
          <h3 style={{ marginTop: 0 }}>Đơn dịch vụ theo loại & trạng thái (không đếm lặp dòng phí)</h3>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Loại dịch vụ</th>
                  <th>CONFIRMED</th>
                  <th>IN_PROGRESS</th>
                  <th>COMPLETED</th>
                  <th>CANCELLED</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(data.orders_by_service).map(([svc, counts]: any) => (
                  <tr key={svc}>
                    <td><strong>{svc}</strong></td>
                    <td>{counts.CONFIRMED}</td>
                    <td>{counts.IN_PROGRESS}</td>
                    <td>{counts.COMPLETED}</td>
                    <td>{counts.CANCELLED}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {data.period_flow && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Phát sinh trong kỳ ({data.period_flow.date_from} → {data.period_flow.date_to})</h3>
          <div className="grid-4">
            {data.period_flow.new_requests_created !== undefined && (
              <div className="kpi-card">
                <div className="kpi-label">Yêu cầu mới</div>
                <div className="kpi-val">{data.period_flow.new_requests_created}</div>
              </div>
            )}
            {data.period_flow.orders_confirmed !== undefined && (
              <div className="kpi-card">
                <div className="kpi-label">Đơn xác nhận</div>
                <div className="kpi-val">{data.period_flow.orders_confirmed}</div>
              </div>
            )}
            {data.period_flow.orders_completed !== undefined && (
              <div className="kpi-card">
                <div className="kpi-label">Đơn hoàn tất</div>
                <div className="kpi-val" style={{ color: "#059669" }}>{data.period_flow.orders_completed}</div>
              </div>
            )}
            {data.period_flow.net_collected_vnd !== undefined && (
              <div className="kpi-card">
                <div className="kpi-label">Thực thu trong kỳ</div>
                <div className="kpi-val" style={{ color: "#0284c7" }}>{formatVnd(data.period_flow.net_collected_vnd)}</div>
              </div>
            )}
            {data.period_flow.audit_logs_in_period !== undefined && (
              <div className="kpi-card">
                <div className="kpi-label">Bản ghi Audit trong kỳ</div>
                <div className="kpi-val" style={{ color: "#f59e0b" }}>{data.period_flow.audit_logs_in_period}</div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
