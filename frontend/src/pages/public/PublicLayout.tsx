import React, { useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { Menu, X } from "lucide-react";

export const ArrowGlyph: React.FC = () => (
  <svg className="m-arrow" viewBox="0 0 12 12" aria-hidden="true">
    <path className="m-arrow__stem" d="M1 6h8" />
    <path className="m-arrow__head" d="M4.5 2.5 8 6l-3.5 3.5" />
  </svg>
);

export const BrandMark: React.FC = () => (
  <span className="ts-mark" aria-hidden="true">
    <span />
    <span />
    <span />
  </span>
);

export const PublicLayout: React.FC = () => {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();
  const isRequestPage = location.pathname === "/request";

  return (
    <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <header className="ts-nav no-print">
        <div className="wrap ts-nav__bar">
          <a className="skip-link" href="#top">Chuyển tới nội dung chính</a>

          <Link to="/" className="ts-nav__logo" onClick={() => setMenuOpen(false)}>
            <BrandMark />
            <span>SmartLogi</span>
          </Link>

          <nav className="ts-nav__links" aria-label="Điều hướng chính">
            <NavLink to="/" end className={({ isActive }) => `ts-nav__link${isActive ? " active" : ""}`}>
              Trang chủ
            </NavLink>
            <NavLink to="/services" className={({ isActive }) => `ts-nav__link${isActive ? " active" : ""}`}>
              Dịch vụ
            </NavLink>
            <NavLink to="/request" className={({ isActive }) => `ts-nav__link${isActive ? " active" : ""}`}>
              Báo giá
            </NavLink>
            <NavLink to="/tracking" className={({ isActive }) => `ts-nav__link${isActive ? " active" : ""}`}>
              Tra cứu
            </NavLink>
            <NavLink to="/policies" className={({ isActive }) => `ts-nav__link${isActive ? " active" : ""}`}>
              Chính sách
            </NavLink>
            <NavLink to="/faq" className={({ isActive }) => `ts-nav__link${isActive ? " active" : ""}`}>
              FAQ
            </NavLink>
          </nav>

          <div className="ts-nav__actions">
            <Link to="/portal/login" className="ts-nav__portal-link">
              Cổng nội bộ
            </Link>
            {!isRequestPage && (
              <Link to="/request" className="btn btn--primary btn-sm">
                Gửi yêu cầu
                <ArrowGlyph />
              </Link>
            )}
            <button
              type="button"
              className="mobile-menu-btn"
              onClick={() => setMenuOpen((o) => !o)}
              aria-expanded={menuOpen}
              aria-label={menuOpen ? "Đóng menu" : "Mở menu"}
            >
              {menuOpen ? <X size={19} /> : <Menu size={19} />}
            </button>
          </div>
        </div>
      </header>

      <div className={`mobile-nav-drawer no-print ${menuOpen ? "open" : ""}`}>
        <NavLink to="/" end onClick={() => setMenuOpen(false)}>Trang chủ</NavLink>
        <NavLink to="/services" onClick={() => setMenuOpen(false)}>Dịch vụ</NavLink>
        <NavLink to="/request" onClick={() => setMenuOpen(false)}>Gửi yêu cầu báo giá</NavLink>
        <NavLink to="/tracking" onClick={() => setMenuOpen(false)}>Tra cứu tiến độ</NavLink>
        <NavLink to="/policies" onClick={() => setMenuOpen(false)}>Chính sách &amp; Tài liệu</NavLink>
        <NavLink to="/faq" onClick={() => setMenuOpen(false)}>FAQ &amp; Liên hệ</NavLink>
        <div style={{ marginTop: 22, display: "flex", flexDirection: "column", gap: 10 }}>
          <Link to="/request" className="btn btn--primary" onClick={() => setMenuOpen(false)}>
            Gửi yêu cầu báo giá <ArrowGlyph />
          </Link>
          <Link to="/portal/login" className="btn btn-outline" onClick={() => setMenuOpen(false)}>
            Đăng nhập Cổng nội bộ
          </Link>
        </div>
      </div>

      <main id="top" className="pub-main-offset">
        <Outlet />
      </main>

      <footer className="ts-footer-dark no-print" aria-labelledby="close-h">
        <div className="wrap">
          <div className="ts-close-type">
            <div>
              <h2 id="close-h">Gửi nhu cầu vận hành ngay hôm nay</h2>
              <p>
                Không cần tạo tài khoản. Nhận mã hồ sơ và token tra cứu bảo mật ngay sau khi gửi yêu cầu.
              </p>
            </div>
            <Link to="/request" className="btn btn--primary btn--xl">
              Gửi yêu cầu báo giá
              <ArrowGlyph />
            </Link>
          </div>

          <div className="ts-footer-dir">
            <div>
              <Link to="/" className="ts-footer-brand">
                <BrandMark />
                <span>SmartLogi</span>
              </Link>
              <p style={{ color: "var(--p-inv-muted)", fontSize: 14, maxWidth: "36ch", margin: 0, lineHeight: 1.6 }}>
                Công ty TNHH Vận Tải &amp; Kho Bãi SmartLogi. Một đội xe chủ động, một kho trung chuyển tại Long Biên, Hà Nội. Giao dịch VND, múi giờ Asia/Ho_Chi_Minh.
              </p>
            </div>

            <div className="ts-footer-col">
              <h3>Dịch vụ</h3>
              <ul>
                <li><Link to="/request?service=TRANSPORT">Vận tải nội địa</Link></li>
                <li><Link to="/request?service=RENTAL">Cho thuê xe tự lái</Link></li>
                <li><Link to="/request?service=WAREHOUSE">Kho trung chuyển</Link></li>
                <li><Link to="/tracking">Tra cứu tiến độ</Link></li>
              </ul>
            </div>

            <div className="ts-footer-col">
              <h3>Chính sách công khai</h3>
              <ul>
                <li><Link to="/policies/POL-COM-001">Bảo mật &amp; Quyền riêng tư (POL-COM-001)</Link></li>
                <li><Link to="/policies/POL-PUB-001">Tiếp nhận yêu cầu (POL-PUB-001)</Link></li>
                <li><Link to="/policies/POL-PUB-002">Tra cứu tiến độ (POL-PUB-002)</Link></li>
                <li><Link to="/faq">Câu hỏi thường gặp (FAQ)</Link></li>
              </ul>
            </div>

            <div className="ts-footer-col">
              <h3>Liên hệ</h3>
              <ul>
                <li><a href="tel:19006868">Hotline 1900-6868</a></li>
                <li><a href="mailto:cskh@smartlogi.vn">cskh@smartlogi.vn</a></li>
                <li><span style={{ color: "var(--p-inv-muted)", fontSize: 14 }}>KCN Sài Đồng B, Long Biên, Hà Nội</span></li>
                <li><Link to="/portal/login">Cổng nội bộ nhân viên</Link></li>
              </ul>
            </div>
          </div>

          <div className="ts-footer-legal">
            <span>&copy; 2026 SmartLogi Logistics Operations</span>
            <details className="ts-credits">
              <summary>Nguồn hình ảnh: Wikimedia Commons &amp; ảnh minh họa SmartLogi</summary>
              <p>Ảnh xe tải thùng kín Isuzu NPR-HD: Elise240SX (CC BY-SA 4.0, Wikimedia Commons); ảnh trung tâm kho vận, tuyến vận tải và kho trung chuyển được tạo riêng cho môi trường thử nghiệm SmartLogi.</p>
            </details>
          </div>
        </div>
      </footer>
    </div>
  );
};
