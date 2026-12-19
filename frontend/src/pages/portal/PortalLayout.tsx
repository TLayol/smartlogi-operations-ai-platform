import React, { useState } from "react";
import { Link, NavLink, Navigate, Outlet, useNavigate } from "react-router-dom";
import {
  BarChart3,
  BookOpen,
  Bot,
  Briefcase,
  CreditCard,
  Globe,
  KeyRound,
  LogOut,
  Settings,
  Truck,
  Warehouse,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { PortalAICopilotDrawer } from "../../components/PortalAICopilotDrawer";
import { BrandMark } from "../public/PublicLayout";

export const PortalLayout: React.FC = () => {
  const { user, loading, logout, hasAnyRole } = useAuth();
  const navigate = useNavigate();
  const [aiOpen, setAiOpen] = useState(false);

  if (loading) {
    return <div style={{ padding: 48, textAlign: "center", color: "var(--p-muted)" }}>Đang kiểm tra phiên đăng nhập...</div>;
  }
  if (!user) {
    return <Navigate to="/portal/login" replace />;
  }

  const handleLogout = async () => {
    await logout();
    navigate("/portal/login");
  };

  return (
    <div className="portal-shell">
      <aside className="portal-sidebar no-print">
        <div className="portal-brand-box">
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <BrandMark />
            <span style={{ fontFamily: "var(--font-display)", fontSize: 21, fontWeight: 500, color: "var(--p-ink)" }}>
              SmartLogi
            </span>
          </div>
          <div className="mono" style={{ fontSize: 11.5, color: "var(--p-muted)", marginTop: 6 }}>
            OPERATIONS PORTAL · STAGE 1
          </div>
        </div>

        <nav style={{ flex: 1 }} aria-label="Phân hệ nội bộ">
          <NavLink to="/portal/dashboard" className="portal-nav-link">
            <BarChart3 size={17} /> Tổng quan Dashboard
          </NavLink>

          {hasAnyRole(["SAL", "MGR"]) && (
            <NavLink to="/portal/sales" className="portal-nav-link">
              <Briefcase size={17} /> Kinh doanh &amp; Đơn hàng
            </NavLink>
          )}

          {hasAnyRole(["DSP", "SAL", "MGR"]) && (
            <NavLink to="/portal/transport" className="portal-nav-link">
              <Truck size={17} /> Vận tải &amp; Đội xe
            </NavLink>
          )}

          {hasAnyRole(["DSP", "SAL", "MGR"]) && (
            <NavLink to="/portal/rental" className="portal-nav-link">
              <KeyRound size={17} /> Cho thuê xe tự lái
            </NavLink>
          )}

          {hasAnyRole(["WHS", "SAL", "DSP", "FIN", "MGR"]) && (
            <NavLink to="/portal/warehouse" className="portal-nav-link">
              <Warehouse size={17} /> Kho trung chuyển
            </NavLink>
          )}

          {hasAnyRole(["FIN", "SAL", "MGR"]) && (
            <NavLink to="/portal/payments" className="portal-nav-link">
              <CreditCard size={17} /> Theo dõi thanh toán
            </NavLink>
          )}

          <NavLink to="/portal/documents" className="portal-nav-link">
            <BookOpen size={17} /> Tài liệu &amp; Quy định
          </NavLink>

          {hasAnyRole(["ADM", "MGR"]) && (
            <NavLink to="/portal/admin" className="portal-nav-link">
              <Settings size={17} /> Quản trị &amp; Audit
            </NavLink>
          )}
        </nav>

        <div style={{ borderTop: "1px solid var(--line-strong)", paddingTop: 14 }}>
          <Link to="/" className="portal-nav-link">
            <Globe size={16} /> Xem Public Website
          </Link>
        </div>
      </aside>

      <div className="portal-main">
        <header className="portal-topbar no-print">
          <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
            <strong style={{ fontSize: 15 }}>{user.display_name}</strong>
            {user.roles.map((r) => (
              <span key={r} className="badge badge-gray">{r}</span>
            ))}
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <button
              type="button"
              className="btn btn-primary btn-sm"
              onClick={() => setAiOpen(true)}
              aria-label="Mở Trợ lý AI"
            >
              <Bot size={15} /> Trợ lý AI
            </button>
            <button type="button" className="btn btn-outline btn-sm" onClick={handleLogout}>
              <LogOut size={15} /> Đăng xuất
            </button>
          </div>
        </header>

        <main className="portal-content">
          <Outlet />
        </main>
      </div>
      <PortalAICopilotDrawer open={aiOpen} onClose={() => setAiOpen(false)} />
    </div>
  );
};
