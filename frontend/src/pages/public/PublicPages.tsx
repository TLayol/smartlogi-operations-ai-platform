import React, { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { BookOpen, CheckCircle2, ClipboardCopy, Package, Plus, Search, Trash2, X } from "lucide-react";
import { ApiError, apiFetch, formatDateTimeVn, newIdempotencyKey } from "../../api/client";
import { MarkdownViewer } from "../../components/MarkdownViewer";
import { SERVICE_LABELS, StatusBadge } from "../../components/StatusBadge";
import { ArrowGlyph } from "./PublicLayout";

interface CmsItem {
  slug: string;
  page_type: string;
  service_type?: string | null;
  title: string;
  summary?: string;
  content_html: string;
}

const SERVICE_PHOTOS: Record<string, { src: string; alt: string; num: string; tag: string }> = {
  TRANSPORT: {
    src: "/images/service-transport.jpg",
    alt: "Xe tải thùng kín 5 tấn vận chuyển hàng hóa nguyên chuyến trên tuyến đường khu công nghiệp",
    num: "01",
    tag: "Vận tải nguyên chuyến",
  },
  RENTAL: {
    src: "/images/service-rental.jpg",
    alt: "Đội xe tải 1 tấn, 2 tấn và 5 tấn xếp hàng sẵn sàng bàn giao cho thuê tự lái tại bãi xe",
    num: "02",
    tag: "Thuê xe không tài xế",
  },
  WAREHOUSE: {
    src: "/images/service-warehouse.jpg",
    alt: "Bên trong kho trung chuyển hàng khô với các kiện và pallet sắp xếp gọn gàng theo làn an toàn",
    num: "03",
    tag: "Lưu kho theo lô",
  },
};

const FALLBACK_CHAPTERS = [
  {
    service_type: "TRANSPORT",
    title: "Vận tải hàng hóa nội địa",
    summary: "Chuyển hàng nguyên chuyến một điểm lấy và một điểm giao, tài xế trực thuộc công ty và biên bản giao nhận POD điện tử.",
  },
  {
    service_type: "RENTAL",
    title: "Cho thuê xe vận tải tự lái",
    summary: "Đặt trước theo khung giờ cố định trên lịch đội xe dùng chung, bàn giao kèm biên bản tình trạng và chỉ số km minh bạch.",
  },
  {
    service_type: "WAREHOUSE",
    title: "Kho bãi trung chuyển ngắn hạn",
    summary: "Quản lý tồn kho chính xác theo từng lô và đơn vị đếm cố định (Kiện, Thùng, Pallet), hỗ trợ nhập xuất từng phần.",
  },
];

const PROCESS_STEPS = [
  { num: "01", title: "Gửi nhu cầu trực tuyến", desc: "Điền thông tin theo đúng loại dịch vụ trên website và nhận ngay mã hồ sơ cùng token tra cứu bảo mật." },
  { num: "02", title: "Tư vấn & phát hành báo giá", desc: "Bộ phận Kinh doanh xác minh nhu cầu và gửi báo giá VND có phiên bản và thời hạn hiệu lực rõ ràng." },
  { num: "03", title: "Xác nhận & khởi tạo đơn", desc: "Khi khách hàng chấp thuận báo giá, hệ thống sinh đơn dịch vụ và mở lệnh điều phối xe hoặc lô kho." },
  { num: "04", title: "Thực hiện & cập nhật mốc", desc: "Điều phối và thủ kho cập nhật từng mốc thực tế kèm chứng từ bàn giao, POD hoặc phiếu nhập xuất." },
  { num: "05", title: "Hoàn tất & đối chiếu thanh toán", desc: "Tài chính ghi nhận các khoản thu hợp lệ theo đơn, minh bạch số dư còn phải thu đến khi hoàn tất." },
];

export const PublicHomePage: React.FC = () => {
  const navigate = useNavigate();
  const [contents, setContents] = useState<CmsItem[]>([]);
  const [catalogs, setCatalogs] = useState<any>({ VEHICLE_TYPE: [], COUNT_UNIT: [], WAREHOUSE_INFO: [] });
  const [quickCode, setQuickCode] = useState("");
  const [activeChapter, setActiveChapter] = useState<number>(0);

  useEffect(() => {
    apiFetch<{ items: CmsItem[] }>("/api/v1/public/contents").then((r) => setContents(r.items)).catch(() => {});
    apiFetch("/api/v1/public/catalogs").then(setCatalogs).catch(() => {});
  }, []);

  const home = contents.find((c) => c.page_type === "HOME");
  const cmsServices = contents.filter((c) => c.page_type === "SERVICE");
  const chapters = (cmsServices.length >= 3 ? cmsServices : FALLBACK_CHAPTERS).map((s) => {
    const key = (s.service_type || "TRANSPORT").toUpperCase();
    const meta = SERVICE_PHOTOS[key] || SERVICE_PHOTOS.TRANSPORT;
    return {
      key,
      title: s.title,
      summary: s.summary || "",
      ...meta,
    };
  });

  const handleQuickTrack = (e: React.FormEvent) => {
    e.preventDefault();
    navigate("/tracking", { state: { prefillCode: quickCode.trim() } });
  };

  return (
    <>
      {/* SCREEN 1: Cinema Frame Hero (dealt: hero-film) */}
      <section className="ts-hero-film" aria-labelledby="hero-h">
        <div className="wrap">
          <div className="ts-film-frame">
            <img
              src="/images/hero-logistics.jpg"
              alt="Hai xe tải thùng kín trắng đỗ ngay ngắn tại cửa xuất nhập bê tông của trung tâm kho vận SmartLogi"
              fetchPriority="high"
            />
            <div className="ts-film-overlay">
              <div className="ts-film-card">
                <h1 id="hero-h">
                  {home?.title || "Vận tải nội địa, thuê xe tải và kho trung chuyển"}
                </h1>
                <p className="ts-film-lead">
                  {home?.summary || "Một đội xe chủ động từ 1 đến 5 tấn, một kho trung chuyển tại Long Biên, báo giá VND minh bạch và tra cứu tiến độ bằng mã bảo mật."}
                </p>
                <div className="ts-film-actions">
                  <Link to="/request" className="btn btn--primary">
                    Gửi yêu cầu báo giá
                    <ArrowGlyph />
                  </Link>
                  <Link to="/services" className="btn btn--text-inv">
                    Xem chi tiết dịch vụ
                  </Link>
                </div>
              </div>

              <div className="ts-film-dock">
                <form onSubmit={handleQuickTrack}>
                  <label className="ts-film-dock__label" htmlFor="hero-quick-code">
                    Tra cứu nhanh hồ sơ / mã đơn
                  </label>
                  <div className="ts-film-dock__form">
                    <input
                      id="hero-quick-code"
                      className="ts-film-dock__input"
                      value={quickCode}
                      onChange={(e) => setQuickCode(e.target.value)}
                      placeholder="REQ-2026-0001"
                    />
                    <button type="submit" className="btn btn--primary btn-sm" aria-label="Tra cứu ngay">
                      <Search size={15} />
                    </button>
                  </div>
                </form>
                <div className="ts-film-dock__facts">
                  <span>Đội xe 1T–5T</span>
                  <span>Kho Long Biên</span>
                  <span>VND</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* SCREEN 2: Interactive Pinned Chapters for 3 Core Services (dealt: pinned-chapters + surface-pairs) */}
      <section className="ts-band-surface" aria-labelledby="services-h">
        <div className="wrap">
          <div className="ts-section-head">
            <h2 id="services-h">
              Ba dịch vụ vận hành cốt lõi.{" "}
              <span className="muted">Một đội xe chủ động, một lịch dùng chung.</span>
            </h2>
            <p>
              Chọn từng phân hệ để xem phạm vi phục vụ thực tế trước khi gửi yêu cầu báo giá chính thức.
            </p>
          </div>

          <div className="ts-chapters-grid">
            <ol className="ts-chapter-list">
              {chapters.map((ch, idx) => {
                const isActive = idx === activeChapter;
                return (
                  <li key={ch.key} className={`ts-chapter-item ${isActive ? "is-active" : ""}`}>
                    <button
                      type="button"
                      className="ts-chapter-btn"
                      onClick={() => setActiveChapter(idx)}
                      aria-expanded={isActive}
                    >
                      <div className="ts-chapter-head">
                        <span className="ts-chapter-num">{ch.num}</span>
                        <span className="ts-chapter-title">{ch.title}</span>
                        <span className="ts-chapter-tag">{ch.tag}</span>
                      </div>
                    </button>
                    {isActive && (
                      <div className="ts-chapter-body">
                        <p>{ch.summary}</p>
                        <div style={{ display: "flex", gap: 18, alignItems: "center", flexWrap: "wrap" }}>
                          <Link to={`/request?service=${ch.key}`} className="btn btn--primary btn-sm">
                            Yêu cầu dịch vụ này
                            <ArrowGlyph />
                          </Link>
                          <Link to="/services" className="ts-link">
                            Xem quy cách
                            <ArrowGlyph />
                          </Link>
                        </div>
                      </div>
                    )}
                  </li>
                );
              })}
            </ol>

            <div className="ts-chapter-stage">
              {chapters.map((ch, idx) => (
                <img
                  key={ch.key}
                  src={ch.src}
                  alt={ch.alt}
                  className={idx === activeChapter ? "is-active" : ""}
                  loading={idx === 0 ? "eager" : "lazy"}
                />
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* SCREEN 3: Reference Fleet Ledger & 5-Step Process Split */}
      <section className="ts-band-base" aria-labelledby="capacity-h">
        <div className="wrap ts-split-12">
          <div className="ts-col-6">
            <div className="ts-section-head" style={{ marginBottom: 32 }}>
              <h2 id="capacity-h">
                Năng lực đội xe và kho bãi.{" "}
                <span className="muted">Dữ liệu tham khảo trước khi chốt giá.</span>
              </h2>
            </div>

            <ul className="ts-rows">
              {(catalogs.VEHICLE_TYPE || []).map((v: any) => (
                <li key={v.code}>
                  <span className="ts-rows__name">
                    {v.name}
                    <small>{v.description}</small>
                  </span>
                  <span className="ts-rows__val">{v.code}</span>
                </li>
              ))}
              {(catalogs.WAREHOUSE_INFO || []).map((w: any) => (
                <li key={w.code}>
                  <span className="ts-rows__name">
                    {w.name}
                    <small>{w.description}</small>
                  </span>
                  <span className="ts-rows__val">LONG BIÊN</span>
                </li>
              ))}
            </ul>

            <p style={{ fontSize: 14, color: "var(--p-muted)", marginTop: 18, maxWidth: "52ch" }}>
              Thông tin đội xe và giá niêm yết trên website chỉ mang tính tham khảo, không thay thế báo giá đã phê duyệt hoặc xác nhận còn xe trống.
            </p>
          </div>

          <div className="ts-start-8">
            <div className="ts-section-head" style={{ marginBottom: 32 }}>
              <h2>Quy trình năm bước</h2>
              <p>Rõ trách nhiệm từng bộ phận từ lúc tiếp nhận tới khi hoàn tất công nợ.</p>
            </div>

            <ol className="ts-step-list">
              {PROCESS_STEPS.map((st) => (
                <li key={st.num}>
                  <span className="ts-step-idx">{st.num}</span>
                  <div>
                    <strong>{st.title}</strong>
                    <p>{st.desc}</p>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        </div>
      </section>
    </>
  );
};

export const PublicServicesPage: React.FC = () => {
  const [items, setItems] = useState<CmsItem[]>([]);
  useEffect(() => {
    apiFetch<{ items: CmsItem[] }>("/api/v1/public/contents?page_type=SERVICE").then((r) => setItems(r.items)).catch(() => {});
  }, []);

  return (
    <div className="wrap section">
      <div className="ts-section-head" style={{ marginBottom: 28 }}>
        <h1>Dịch vụ vận hành SmartLogi</h1>
        <p>
          Mọi mức giá hiển thị trên website chỉ mang tính tham khảo; giá cam kết chính thức được lập theo báo giá phê duyệt (SAL-04).
        </p>
      </div>

      <div>
        {items.map((s) => {
          const svcKey = (s.service_type || "TRANSPORT").toUpperCase();
          const photo = SERVICE_PHOTOS[svcKey] || SERVICE_PHOTOS.TRANSPORT;
          const faqCode =
            svcKey === "TRANSPORT" ? "FAQ-TRN-001" : svcKey === "RENTAL" ? "FAQ-RNT-001" : "FAQ-WHS-001";
          return (
            <article key={s.slug} className="ts-service-row">
              <div>
                <div style={{ display: "flex", alignItems: "center", gap: 10, marginBottom: 12 }}>
                  <span className="mono" style={{ color: "var(--p-accent-text)", fontWeight: 600, fontSize: 13 }}>{photo.num}</span>
                  <span className="badge badge-gray">{svcKey}</span>
                </div>
                <h2 style={{ marginBottom: 14 }}>{s.title}</h2>
                <div className="cms-prose" dangerouslySetInnerHTML={{ __html: s.content_html }} />
                <div style={{ display: "flex", gap: 16, flexWrap: "wrap", alignItems: "center", marginTop: 22 }}>
                  <Link to={`/request?service=${svcKey}`} className="btn btn--primary btn-sm">
                    Gửi yêu cầu {SERVICE_LABELS[svcKey] || ""}
                    <ArrowGlyph />
                  </Link>
                  <Link to={`/policies/${faqCode}`} className="ts-link">
                    <BookOpen size={15} /> Xem FAQ chi tiết ({faqCode})
                  </Link>
                </div>
              </div>
              <div className="ts-service-photo">
                <img src={photo.src} alt={photo.alt} loading="lazy" />
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
};

export const PublicRequestPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const initialSvc = (searchParams.get("service") || "TRANSPORT").toUpperCase();
  const [serviceType, setServiceType] = useState<"TRANSPORT" | "RENTAL" | "WAREHOUSE">(
    (["TRANSPORT", "RENTAL", "WAREHOUSE"].includes(initialSvc) ? initialSvc : "TRANSPORT") as any
  );
  const [catalogs, setCatalogs] = useState<any>({ VEHICLE_TYPE: [], COUNT_UNIT: [] });

  // Common inputs
  const [contactOrgName, setContactOrgName] = useState("");
  const [contactName, setContactName] = useState("");
  const [contactPhone, setContactPhone] = useState("");
  const [contactEmail, setContactEmail] = useState("");
  const [note, setNote] = useState("");
  const [consent, setConsent] = useState(false);

  // Transport
  const [pickupAddress, setPickupAddress] = useState("");
  const [deliveryAddress, setDeliveryAddress] = useState("");
  const [cargoDescription, setCargoDescription] = useState("");
  const [weightKg, setWeightKg] = useState("1000");
  const [plannedPickupAt, setPlannedPickupAt] = useState("");

  // Rental
  const [vehicleTypeCode, setVehicleTypeCode] = useState("TRUCK_2T");
  const [desiredCap, setDesiredCap] = useState("2000");
  const [rentalStartAt, setRentalStartAt] = useState("");
  const [rentalEndAt, setRentalEndAt] = useState("");
  const [rentalPurpose, setRentalPurpose] = useState("");

  // Warehouse
  const [whsInboundAt, setWhsInboundAt] = useState("");
  const [whsOutboundAt, setWhsOutboundAt] = useState("");
  const [whsLines, setWhsLines] = useState<{ item_name: string; unit_code: string; expected_qty: number; raw_qty: string }[]>([
    { item_name: "", unit_code: "KIEN", expected_qty: 10, raw_qty: "10" },
  ]);

  // Submission state with idempotency key per intentional submission attempt (PUB-02)
  const [idemKey, setIdemKey] = useState(() => newIdempotencyKey("pub-req"));
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({});
  const [receipt, setReceipt] = useState<any | null>(null);
  const [copied, setCopied] = useState(false);
  const [privacyModalOpen, setPrivacyModalOpen] = useState(false);
  const [privacyDoc, setPrivacyDoc] = useState<{ title: string; doc_version: string; content_md: string } | null>(null);

  const openPrivacyPolicyModal = () => {
    setPrivacyModalOpen(true);
    if (!privacyDoc) {
      apiFetch<{ title: string; doc_version: string; content_md: string }>("/api/v1/public/documents/POL-COM-001")
        .then(setPrivacyDoc)
        .catch(() => {});
    }
  };

  useEffect(() => {
    apiFetch("/api/v1/public/catalogs").then(setCatalogs).catch(() => {});
  }, []);

  const getBr10LineError = (rawQty: string): string | null => {
    const trimmed = String(rawQty ?? "").trim();
    if (!trimmed) return "Vi phạm BR-10: Vui lòng nhập số lượng nguyên dương (>= 1).";
    if (!/^[1-9]\d*$/.test(trimmed)) {
      return `Vi phạm BR-10: '${trimmed}' không hợp lệ — số lượng lưu kho phải là số nguyên dương (>= 1), không chấp nhận số thập phân hay <= 0.`;
    }
    return null;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const normalizedPhone = contactPhone.replace(/[\s\-\.\(\)]+/g, "");
    const phoneCheck = normalizedPhone.startsWith("+84")
      ? `0${normalizedPhone.slice(3)}`
      : normalizedPhone.startsWith("84") && normalizedPhone.length === 11
      ? `0${normalizedPhone.slice(2)}`
      : normalizedPhone;
    if (!/^0\d{9}$/.test(phoneCheck)) {
      setError("Số điện thoại không hợp lệ (cần đúng 10 chữ số, bắt đầu bằng 0 hoặc +84).");
      return;
    }
    if (serviceType === "WAREHOUSE") {
      const firstErr = whsLines.map((l) => getBr10LineError(l.raw_qty)).find(Boolean);
      if (firstErr) {
        setError(firstErr);
        return;
      }
    }
    setSubmitting(true);
    setError(null);
    setFieldErrors({});

    const body: any = {
      service_type: serviceType,
      contact_org_name: contactOrgName,
      contact_name: contactName,
      contact_phone: contactPhone,
      contact_email: contactEmail || null,
      note: note || null,
      consent_accepted: consent,
    };

    if (serviceType === "TRANSPORT") {
      body.pickup_address = pickupAddress;
      body.delivery_address = deliveryAddress;
      body.cargo_description = cargoDescription;
      body.weight_kg = Number(weightKg);
      body.planned_pickup_at = plannedPickupAt ? new Date(plannedPickupAt).toISOString() : null;
    } else if (serviceType === "RENTAL") {
      body.vehicle_type_code = vehicleTypeCode;
      body.desired_capacity_kg = desiredCap ? Number(desiredCap) : null;
      body.rental_start_at = rentalStartAt ? new Date(rentalStartAt).toISOString() : null;
      body.rental_end_at = rentalEndAt ? new Date(rentalEndAt).toISOString() : null;
      body.rental_purpose = rentalPurpose;
    } else {
      body.cargo_description = cargoDescription;
      body.warehouse_lines = whsLines.map(({ raw_qty, ...rest }) => ({
        ...rest,
        expected_qty: Number(raw_qty),
      }));
      body.planned_inbound_at = whsInboundAt ? new Date(whsInboundAt).toISOString() : null;
      body.planned_outbound_at = whsOutboundAt ? new Date(whsOutboundAt).toISOString() : null;
      if (weightKg) body.weight_kg = Number(weightKg);
    }

    try {
      const res = await apiFetch("/api/v1/public/requests", {
        method: "POST",
        body,
        idempotencyKey: idemKey,
      });
      setReceipt(res);
    } catch (err: any) {
      if (err instanceof ApiError) {
        setError(err.message);
        if (err.fieldErrors) setFieldErrors(err.fieldErrors);
      } else {
        setError("Không thể kết nối máy chủ. Vui lòng thử lại.");
      }
      window.scrollTo({ top: 0, behavior: "smooth" });
    } finally {
      setSubmitting(false);
    }
  };

  const resetForNew = () => {
    setReceipt(null);
    setIdemKey(newIdempotencyKey("pub-req"));
    setError(null);
    setFieldErrors({});
  };

  if (receipt) {
    return (
      <div className="wrap section" style={{ maxWidth: 820 }}>
        <div className="card">
          <div style={{ display: "flex", alignItems: "center", gap: 10, color: "var(--ok-solid)" }}>
            <CheckCircle2 size={28} />
            <h1 style={{ fontSize: 30, margin: 0 }}>Đã tiếp nhận yêu cầu dịch vụ</h1>
          </div>

          <div className="alert alert-warning" style={{ marginTop: 18 }}>
            <strong>Lưu ý quan trọng:</strong> {receipt.confirmation_notice}
          </div>

          <div className="grid-2" style={{ marginTop: 18 }}>
            <div className="kpi-card">
              <div className="kpi-label">Mã hồ sơ yêu cầu</div>
              <div className="kpi-val mono">{receipt.request_code}</div>
            </div>
            <div className="kpi-card" style={{ borderColor: "var(--p-ink)", background: "var(--p-bg)" }}>
              <div className="kpi-label">Token tra cứu bảo mật (Chỉ hiển thị 1 lần)</div>
              <div className="mono" style={{ fontWeight: 600, wordBreak: "break-all", marginTop: 8, fontSize: 15 }}>
                {receipt.tracking_token}
              </div>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                style={{ marginTop: 12 }}
                onClick={() => {
                  navigator.clipboard?.writeText(`${receipt.request_code} | ${receipt.tracking_token}`);
                  setCopied(true);
                }}
              >
                <ClipboardCopy size={14} /> {copied ? "Đã sao chép" : "Sao chép Mã & Token"}
              </button>
            </div>
          </div>

          <p style={{ fontSize: 14, color: "var(--p-muted)", marginTop: 18 }}>
            {receipt.token_notice} · Thời điểm tiếp nhận: <strong>{formatDateTimeVn(receipt.submitted_at)}</strong>
          </p>
          <p style={{ fontSize: 14, color: "var(--p-muted)" }}>
            Hỗ trợ: <strong>{receipt.support_contact.hotline}</strong> · {receipt.support_contact.email}
          </p>

          <div style={{ display: "flex", gap: 12, marginTop: 22, flexWrap: "wrap" }}>
            <Link
              to="/tracking"
              state={{ prefillCode: receipt.request_code, prefillToken: receipt.tracking_token }}
              className="btn btn--primary"
            >
              Tra cứu tiến độ hồ sơ này ngay
              <ArrowGlyph />
            </Link>
            <button type="button" className="btn btn-outline" onClick={resetForNew}>Gửi yêu cầu mới</button>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="wrap section" style={{ maxWidth: 920 }}>
      <div className="ts-section-head" style={{ marginBottom: 28 }}>
        <h1>Gửi yêu cầu tư vấn &amp; báo giá (PUB-02)</h1>
        <p>Không cần tạo tài khoản. Chọn đúng loại dịch vụ để nhập thông tin yêu cầu.</p>
      </div>

      <div className="tabs">
        {(["TRANSPORT", "RENTAL", "WAREHOUSE"] as const).map((svc) => (
          <button
            key={svc}
            type="button"
            className={`tab-btn ${serviceType === svc ? "active" : ""}`}
            onClick={() => setServiceType(svc)}
          >
            {SERVICE_LABELS[svc]}
          </button>
        ))}
      </div>

      {error && (
        <div className="alert alert-error">
          <strong>{error}</strong>
          {Object.keys(fieldErrors).length > 0 && (
            <ul style={{ margin: "6px 0 0", paddingLeft: 18 }}>
              {Object.entries(fieldErrors).map(([k, v]) => (
                <li key={k}>{v}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      <form className="card" onSubmit={handleSubmit}>
        <h2 className="form-section-title">1. Thông tin liên hệ</h2>
        <div className="grid-2">
          <div className="form-group">
            <label className="form-label" htmlFor="req-org">Tên khách hàng / Tổ chức *</label>
            <input id="req-org" className="form-control" required value={contactOrgName} onChange={(e) => setContactOrgName(e.target.value)} placeholder="VD: Công ty TNHH Minh Long" />
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="req-name">Người liên hệ *</label>
            <input id="req-name" className="form-control" required value={contactName} onChange={(e) => setContactName(e.target.value)} placeholder="VD: Nguyễn Văn An" />
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="req-phone">Số điện thoại * (10 chữ số)</label>
            <input
              id="req-phone"
              className="form-control"
              required
              type="tel"
              inputMode="tel"
              maxLength={14}
              title="Nhập đúng 10 chữ số (VD: 0912345678 hoặc +84912345678)"
              value={contactPhone}
              onChange={(e) => setContactPhone(e.target.value)}
              placeholder="0912345678"
            />
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="req-email">Email (tùy chọn)</label>
            <input id="req-email" className="form-control" type="email" value={contactEmail} onChange={(e) => setContactEmail(e.target.value)} placeholder="ten@congty.vn" />
          </div>
        </div>

        <hr className="form-divider" />
        <h2 className="form-section-title">2. Thông tin dịch vụ: {SERVICE_LABELS[serviceType]}</h2>

        {serviceType === "TRANSPORT" && (
          <div className="grid-2">
            <div className="form-group">
              <label className="form-label" htmlFor="trn-pickup">Điểm lấy hàng *</label>
              <input id="trn-pickup" className="form-control" required value={pickupAddress} onChange={(e) => setPickupAddress(e.target.value)} placeholder="Địa chỉ nhận hàng" />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="trn-delivery">Điểm giao hàng *</label>
              <input id="trn-delivery" className="form-control" required value={deliveryAddress} onChange={(e) => setDeliveryAddress(e.target.value)} placeholder="Địa chỉ giao hàng" />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="trn-cargo">Mô tả hàng hóa *</label>
              <input id="trn-cargo" className="form-control" required value={cargoDescription} onChange={(e) => setCargoDescription(e.target.value)} placeholder="VD: Linh kiện đóng thùng" />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="trn-weight">Khối lượng ước tính (kg) *</label>
              <input id="trn-weight" className="form-control" type="number" min="1" step="any" required value={weightKg} onChange={(e) => setWeightKg(e.target.value)} />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="trn-time">Thời gian lấy hàng dự kiến *</label>
              <input id="trn-time" className="form-control" type="datetime-local" required value={plannedPickupAt} onChange={(e) => setPlannedPickupAt(e.target.value)} />
            </div>
          </div>
        )}

        {serviceType === "RENTAL" && (
          <div className="grid-2">
            <div className="form-group">
              <label className="form-label" htmlFor="rnt-type">Loại xe mong muốn *</label>
              <select id="rnt-type" className="form-control" value={vehicleTypeCode} onChange={(e) => setVehicleTypeCode(e.target.value)}>
                {(catalogs.VEHICLE_TYPE || []).map((v: any) => (
                  <option key={v.code} value={v.code}>{v.name}</option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="rnt-cap">Tải trọng mong muốn (kg)</label>
              <input id="rnt-cap" className="form-control" type="number" min="1" value={desiredCap} onChange={(e) => setDesiredCap(e.target.value)} />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="rnt-start">Thời điểm bắt đầu thuê dự kiến *</label>
              <input id="rnt-start" className="form-control" type="datetime-local" required value={rentalStartAt} onChange={(e) => setRentalStartAt(e.target.value)} />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="rnt-end">Thời điểm kết thúc thuê dự kiến *</label>
              <input id="rnt-end" className="form-control" type="datetime-local" required value={rentalEndAt} onChange={(e) => setRentalEndAt(e.target.value)} />
            </div>
            <div className="form-group" style={{ gridColumn: "1 / -1" }}>
              <label className="form-label" htmlFor="rnt-purpose">Mục đích sử dụng xe *</label>
              <input id="rnt-purpose" className="form-control" required value={rentalPurpose} onChange={(e) => setRentalPurpose(e.target.value)} placeholder="VD: Tự vận chuyển hàng triển lãm nội thành" />
            </div>
          </div>
        )}

        {serviceType === "WAREHOUSE" && (
          <>
            <div className="grid-2">
              <div className="form-group">
                <label className="form-label" htmlFor="whs-cargo">Mô tả hàng gửi kho *</label>
                <input id="whs-cargo" className="form-control" required value={cargoDescription} onChange={(e) => setCargoDescription(e.target.value)} placeholder="Hàng tiêu dùng khô" />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="whs-weight">Tổng khối lượng ước tính (kg - tùy chọn)</label>
                <input id="whs-weight" className="form-control" type="number" min="1" value={weightKg} onChange={(e) => setWeightKg(e.target.value)} />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="whs-in">Thời gian nhập kho dự kiến *</label>
                <input id="whs-in" className="form-control" type="datetime-local" required value={whsInboundAt} onChange={(e) => setWhsInboundAt(e.target.value)} />
              </div>
              <div className="form-group">
                <label className="form-label" htmlFor="whs-out">Thời gian xuất kho dự kiến *</label>
                <input id="whs-out" className="form-control" type="datetime-local" required value={whsOutboundAt} onChange={(e) => setWhsOutboundAt(e.target.value)} />
              </div>
            </div>
            <div className="form-group">
              <label className="form-label">Danh sách dòng hàng theo đơn vị đếm cố định (BR-10) *</label>
              {whsLines.map((ln, idx) => {
                const lineErr = getBr10LineError(ln.raw_qty);
                return (
                  <div key={idx} style={{ marginBottom: 10 }}>
                    <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr 1fr auto", gap: 8 }}>
                      <input className="form-control" required placeholder="Tên dòng hàng" aria-label={`Tên dòng hàng ${idx + 1}`} value={ln.item_name} onChange={(e) => setWhsLines(whsLines.map((x, i) => (i === idx ? { ...x, item_name: e.target.value } : x)))} />
                      <select className="form-control" aria-label={`Đơn vị dòng hàng ${idx + 1}`} value={ln.unit_code} onChange={(e) => setWhsLines(whsLines.map((x, i) => (i === idx ? { ...x, unit_code: e.target.value } : x)))}>
                        {(catalogs.COUNT_UNIT || [{ code: "KIEN", name: "Kiện" }, { code: "THUNG", name: "Thùng" }, { code: "PALLET", name: "Pallet" }]).map((u: any) => (
                          <option key={u.code} value={u.code}>{u.name}</option>
                        ))}
                      </select>
                      <input
                        className="form-control"
                        type="text"
                        inputMode="numeric"
                        required
                        aria-label={`Số lượng dòng hàng ${idx + 1}`}
                        aria-invalid={Boolean(lineErr)}
                        style={lineErr ? { borderColor: "var(--err-solid)", background: "var(--err-bg)" } : undefined}
                        value={ln.raw_qty}
                        onChange={(e) => {
                          const rawVal = e.target.value;
                          const numVal = Number(rawVal);
                          setWhsLines(
                            whsLines.map((x, i) =>
                              i === idx ? { ...x, raw_qty: rawVal, expected_qty: Number.isFinite(numVal) ? numVal : 0 } : x
                            )
                          );
                        }}
                      />
                      {whsLines.length > 1 && (
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          aria-label={`Xóa dòng hàng ${idx + 1}`}
                          onClick={() => setWhsLines(whsLines.filter((_, i) => i !== idx))}
                        >
                          <Trash2 size={15} />
                        </button>
                      )}
                    </div>
                    {lineErr && (
                      <div role="alert" style={{ color: "var(--err-ink)", fontSize: 13, marginTop: 4, fontWeight: 500 }}>
                        {lineErr}
                      </div>
                    )}
                  </div>
                );
              })}
              <button type="button" className="btn btn-outline btn-sm" onClick={() => setWhsLines([...whsLines, { item_name: "", unit_code: "PALLET", expected_qty: 1, raw_qty: "1" }])}>
                <Plus size={14} /> Thêm dòng hàng
              </button>
            </div>
          </>
        )}

        <div className="form-group">
          <label className="form-label" htmlFor="req-note">Ghi chú bổ sung (tối đa 2.000 ký tự)</label>
          <textarea id="req-note" className="form-control" rows={3} value={note} onChange={(e) => setNote(e.target.value)} />
        </div>

        <div className="consent-block">
          <label style={{ display: "flex", alignItems: "flex-start", gap: 10, cursor: "pointer" }}>
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} style={{ marginTop: 4 }} />
            <span>
              Tôi xác nhận đã đọc và đồng ý với{" "}
              <button
                type="button"
                onClick={openPrivacyPolicyModal}
                style={{ background: "none", border: "none", padding: 0, color: "var(--p-accent-text)", fontWeight: 600, textDecoration: "underline", cursor: "pointer", fontSize: "inherit", fontFamily: "inherit" }}
              >
                Chính sách Quyền riêng tư &amp; Bảo vệ thông tin khách hàng (POL-COM-001)
              </button>{" "}
              và{" "}
              <Link to="/policies/POL-PUB-001" target="_blank" rel="noreferrer" style={{ color: "var(--p-accent-text)", fontWeight: 600, textDecoration: "underline" }}>
                Quy định tiếp nhận yêu cầu (POL-PUB-001)
              </Link>
              . Thông tin liên hệ chỉ phục vụ tư vấn, báo giá và điều phối dịch vụ tại SmartLogi (Hotline: 1900-6868).
            </span>
          </label>
        </div>

        <button type="submit" className="btn btn--primary" disabled={submitting}>
          {submitting ? "Đang gửi yêu cầu..." : "Gửi yêu cầu tư vấn"}
          <ArrowGlyph />
        </button>
      </form>

      {privacyModalOpen && (
        <div className="modal-backdrop" onClick={() => setPrivacyModalOpen(false)}>
          <div className="modal-card" style={{ maxWidth: 860 }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, marginBottom: 14 }}>
              <div>
                <span className="badge badge-gray">POL-COM-001 · v{privacyDoc?.doc_version || "1.0"} · ACTIVE</span>
                <h2 style={{ margin: "8px 0 0", fontSize: 24 }}>{privacyDoc?.title || "Chính sách Quyền riêng tư & Bảo vệ thông tin khách hàng"}</h2>
              </div>
              <button type="button" className="btn btn-outline btn-sm" onClick={() => setPrivacyModalOpen(false)}>
                <X size={15} /> Đóng
              </button>
            </div>
            <div style={{ maxHeight: "65vh", overflowY: "auto", paddingRight: 8 }}>
              {privacyDoc ? (
                <MarkdownViewer content={privacyDoc.content_md} />
              ) : (
                <p style={{ color: "var(--p-muted)" }}>Đang tải toàn văn chính sách POL-COM-001...</p>
              )}
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 18, paddingTop: 14, borderTop: "1px solid var(--line)", flexWrap: "wrap", gap: 8 }}>
              <Link to="/policies/POL-COM-001" target="_blank" rel="noreferrer" className="btn btn-outline btn-sm">
                Mở toàn trang trong tab mới
              </Link>
              <button
                type="button"
                className="btn btn--primary btn-sm"
                onClick={() => {
                  setConsent(true);
                  setPrivacyModalOpen(false);
                }}
              >
                Tôi đã đọc &amp; Đồng ý
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export const PublicTrackingPage: React.FC = () => {
  const location = useLocation();
  const prefill = (location.state as any) || {};
  const [code, setCode] = useState(() => String(prefill.prefillCode || ""));
  const [token, setToken] = useState(() => String(prefill.prefillToken || ""));
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<any | null>(null);

  const handleLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await apiFetch("/api/v1/public/tracking/lookup", {
        method: "POST",
        body: { code, token },
      });
      setResult(res);
    } catch (err: any) {
      setError(err.message || "Không tìm thấy hồ sơ.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="wrap section" style={{ maxWidth: 800 }}>
      <div className="ts-section-head" style={{ marginBottom: 28 }}>
        <h1>Tra cứu tiến độ hồ sơ (PUB-04)</h1>
        <p>
          Nhập Mã yêu cầu hoặc Mã đơn dịch vụ cùng Token bảo mật được cấp sau khi gửi yêu cầu. Hệ thống chỉ hiển thị thông tin công khai theo <strong>BR-18</strong> ·{" "}
          <Link to="/policies/POL-PUB-002" style={{ color: "var(--p-accent-text)", textDecoration: "underline" }}>Chính sách tra cứu (POL-PUB-002)</Link>.
        </p>
      </div>

      <form className="card" onSubmit={handleLookup}>
        <div className="grid-2">
          <div className="form-group">
            <label className="form-label" htmlFor="trk-code">Mã yêu cầu hoặc Mã đơn *</label>
            <input id="trk-code" className="form-control mono" required value={code} onChange={(e) => setCode(e.target.value)} placeholder="REQ-2026-0001 hoặc ORD-2026-0001" />
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="trk-token">Token tra cứu *</label>
            <input id="trk-token" className="form-control mono" required type="password" value={token} onChange={(e) => setToken(e.target.value)} placeholder="Nhập token bảo mật" />
          </div>
        </div>
        <button className="btn btn--primary" disabled={loading}>
          <Search size={16} /> {loading ? "Đang kiểm tra..." : "Tra cứu ngay"}
        </button>
      </form>

      {error && <div className="alert alert-error" style={{ marginTop: 18 }}>{error}</div>}

      {result && (
        <div className="card" style={{ marginTop: 22 }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
            <div>
              <div className="mono" style={{ fontSize: 13.5, color: "var(--p-muted)" }}>
                Hồ sơ: <strong style={{ color: "var(--p-ink)" }}>{result.request_code}</strong> {result.order_code ? `→ Đơn: ${result.order_code}` : ""}
              </div>
              <h2 style={{ margin: "6px 0 0", fontSize: 26 }}>{SERVICE_LABELS[result.service_type] || result.service_type}</h2>
            </div>
            <StatusBadge value={result.service_status} />
          </div>

          <h3 style={{ marginTop: 24, marginBottom: 12, fontSize: 18 }}>Các mốc thời gian thực tế đã ghi nhận</h3>
          <ul className="ts-rows">
            {(result.milestones || []).map((m: any, idx: number) => (
              <li key={idx}>
                <span className="ts-rows__name" style={{ display: "inline-flex", alignItems: "center", gap: 10 }}>
                  <Package size={16} color="var(--p-accent)" />
                  {m.step}
                </span>
                <span className="ts-rows__val">{formatDateTimeVn(m.at)}</span>
              </li>
            ))}
          </ul>

          <div style={{ marginTop: 18, fontSize: 14, color: "var(--p-muted)" }}>
            Cần hỗ trợ thêm? Gọi <strong>{result.support_contact.hotline}</strong> hoặc email <strong>{result.support_contact.email}</strong>.
          </div>
        </div>
      )}
    </div>
  );
};

export const PublicFaqPage: React.FC = () => {
  const [items, setItems] = useState<CmsItem[]>([]);
  useEffect(() => {
    apiFetch<{ items: CmsItem[] }>("/api/v1/public/contents")
      .then((r) => setItems(r.items.filter((x) => ["FAQ", "CONTACT", "ABOUT"].includes(x.page_type))))
      .catch(() => {});
  }, []);

  return (
    <div className="wrap section" style={{ maxWidth: 940 }}>
      <div className="ts-section-head" style={{ marginBottom: 28 }}>
        <h1>Giới thiệu, FAQ &amp; Liên hệ</h1>
        <p>Giải đáp trực tiếp về gửi yêu cầu, báo giá, vận tải, thuê xe, lưu kho và tra cứu tiến độ.</p>
      </div>

      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", paddingBottom: 26, marginBottom: 28, borderBottom: "1px solid var(--line-strong)" }}>
        <Link to="/policies/FAQ-PUB-001" className="btn btn-outline btn-sm">FAQ Website</Link>
        <Link to="/policies/FAQ-TRN-001" className="btn btn-outline btn-sm">FAQ Vận tải</Link>
        <Link to="/policies/FAQ-RNT-001" className="btn btn-outline btn-sm">FAQ Thuê xe</Link>
        <Link to="/policies/FAQ-WHS-001" className="btn btn-outline btn-sm">FAQ Kho bãi</Link>
        <Link to="/policies/FAQ-PAY-001" className="btn btn-outline btn-sm">FAQ Thanh toán</Link>
        <Link to="/policies/POL-COM-001" className="btn btn--primary btn-sm">Chính sách Bảo mật (POL-COM-001)</Link>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 36 }}>
        {items.map((it) => (
          <section key={it.slug} style={{ paddingBottom: 32, borderBottom: "1px solid var(--line)" }}>
            <h2 style={{ marginBottom: 14 }}>{it.title}</h2>
            <div className="cms-prose" dangerouslySetInnerHTML={{ __html: it.content_html.replace(/<(\/?)h4\b/gi, "<$1h3") }} />
          </section>
        ))}
      </div>
    </div>
  );
};
