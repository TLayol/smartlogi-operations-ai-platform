import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import { ArrowGlyph, BrandMark } from "../public/PublicLayout";

const UAT_ACCOUNTS = [
  { role: "ADM", user: "admin", pass: "Admin@12345", desc: "Tài khoản, CMS, danh mục, Kill Switch" },
  { role: "MGR", user: "manager", pass: "Manager@123", desc: "Dashboard, duyệt HITL, đủ 6/6 tab AI" },
  { role: "SAL", user: "sales01", pass: "Sales@12345", desc: "Khách hàng, yêu cầu, SRI, WAA Maker" },
  { role: "DSP", user: "dispatch01", pass: "Dispatch@123", desc: "Đội xe, điều phối, OKA-02/04, PAD-01/02" },
  { role: "WHS", user: "warehouse01", pass: "Warehouse@123", desc: "Lô kho, nhập/xuất, PAD-04, IDP-03/04" },
  { role: "FIN", user: "finance01", pass: "Finance@123", desc: "Công nợ, IDP-01/02 PDF/OCR, PAD-03" },
  { role: "SAL+DSP", user: "dual_sal_dsp", pass: "DualRole@123", desc: "Tài khoản kiêm 2 vai trò (UAT)" },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await login(username, password, rememberMe);
      navigate("/portal/dashboard");
    } catch (err: any) {
      setError(err.message || "Đăng nhập thất bại.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="ts-login-split">
      <div className="ts-login-visual">
        <img
          src="/images/hero-logistics.jpg"
          alt="Khu vực bốc xếp đội xe tải thùng kín SmartLogi"
        />
        <Link to="/" className="ts-login-brand">
          <BrandMark />
          <span>SmartLogi</span>
        </Link>

        <div className="ts-login-plaque">
          <h2>Cổng vận hành nội bộ</h2>
          <p>
            Điều phối một đội xe dùng chung, quản lý lô kho theo đơn vị đếm cố định và kiểm soát công nợ VND theo phân quyền 6 vai trò (ADM-01).
          </p>
        </div>
      </div>

      <main className="ts-login-pane">
        <div style={{ marginBottom: 28 }}>
          <div className="mono" style={{ fontSize: 12.5, color: "var(--p-accent-text)", fontWeight: 600, marginBottom: 8 }}>
            SMARTLOGI · PORTAL AUTH
          </div>
          <h1 style={{ fontSize: 38, marginBottom: 8 }}>Đăng nhập hệ thống</h1>
          <p style={{ margin: 0, color: "var(--p-muted)", fontSize: 15 }}>
            Sử dụng tài khoản nội bộ được cấp để truy cập đúng phân hệ theo vai trò.
          </p>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label" htmlFor="login-username">Tên đăng nhập</label>
            <input
              id="login-username"
              className="form-control"
              required
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="VD: manager"
              autoFocus
            />
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="login-password">Mật khẩu</label>
            <input
              id="login-password"
              className="form-control"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Nhập mật khẩu"
            />
          </div>
          <div className="form-group" style={{ marginBottom: 18 }}>
            <label
              htmlFor="login-remember"
              style={{ display: "flex", alignItems: "flex-start", gap: 10, cursor: "pointer", userSelect: "none" }}
            >
              <input
                id="login-remember"
                type="checkbox"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
                style={{ width: 17, height: 17, marginTop: 2, accentColor: "var(--p-accent)", cursor: "pointer" }}
              />
              <span style={{ fontSize: 13.5, lineHeight: 1.45, color: "var(--p-ink)" }}>
                <strong>Ghi nhớ đăng nhập (tối đa 1 giờ)</strong>
                <span style={{ display: "block", fontSize: 12.5, color: "var(--p-muted)", marginTop: 2 }}>
                  Giữ phiên khi mở tab mới trong vòng 1 giờ kể từ lúc đăng nhập đầu tiên (dùng tab ẩn danh khi cần đăng nhập song song vai trò khác để demo).
                </span>
              </span>
            </label>
          </div>
          <button className="btn btn--primary" style={{ width: "100%" }} disabled={loading}>
            {loading ? "Đang xác thực..." : "Đăng nhập cổng nội bộ"}
            <ArrowGlyph />
          </button>
        </form>

        <div style={{ marginTop: 18 }}>
          <Link to="/" className="ts-link">
            ← Quay về Public Website
          </Link>
        </div>

        <div className="ts-uat-list">
          <div style={{ fontSize: 13, fontWeight: 600, color: "var(--p-muted)", marginBottom: 10 }}>
            Tài khoản UAT mẫu (bấm để điền nhanh)
          </div>
          <div>
            {UAT_ACCOUNTS.map((a) => (
              <button
                key={a.user}
                type="button"
                className="ts-uat-row"
                onClick={() => {
                  setUsername(a.user);
                  setPassword(a.pass);
                  setError(null);
                }}
              >
                <span style={{ display: "inline-flex", alignItems: "center", gap: 8 }}>
                  <span className="badge badge-gray">{a.role}</span>
                  <strong className="mono" style={{ fontSize: 13.5 }}>{a.user}</strong>
                </span>
                <span style={{ fontSize: 13, color: "var(--p-muted)", textAlign: "right" }}>{a.desc}</span>
              </button>
            ))}
          </div>
        </div>
      </main>
    </div>
  );
};
