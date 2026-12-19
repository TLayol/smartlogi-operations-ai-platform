import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch, aiApiFetch, formatDateTimeVn } from "../../api/client";
import { MarkdownViewer } from "../../components/MarkdownViewer";
import { StatusBadge } from "../../components/StatusBadge";
import { useAuth } from "../../context/AuthContext";

export const AdminPage: React.FC = () => {
  const { hasAnyRole } = useAuth();
  const isAdm = hasAnyRole(["ADM"]);
  const canSeeAiOps = hasAnyRole(["ADM", "MGR"]);
  const [tab, setTab] = useState<"users" | "cms" | "master" | "docs" | "storage" | "audit" | "ai_ops">("users");
  const [users, setUsers] = useState<any[]>([]);
  const [cms, setCms] = useState<any[]>([]);
  const [master, setMaster] = useState<any[]>([]);
  const [docs, setDocs] = useState<any[]>([]);
  const [audits, setAudits] = useState<any[]>([]);
  const [storageInfo, setStorageInfo] = useState<any | null>(null);
  const [aiOpsInfo, setAiOpsInfo] = useState<any | null>(null);
  const [aiFlags, setAiFlags] = useState<Record<string, any> | null>(null);
  const [aiOffline, setAiOffline] = useState(false);
  const [rawPreview, setRawPreview] = useState<any | null>(null);
  const [loadingRaw, setLoadingRaw] = useState(false);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  const loadAiControlPlane = async () => {
    const [opsRes, flagsRes] = await Promise.allSettled([
      aiApiFetch("/ai/v1/maa/ai-ops"),
      aiApiFetch("/ai/v1/admin/flags"),
    ]);
    let anyOk = false;
    if (opsRes.status === "fulfilled") {
      setAiOpsInfo(opsRes.value);
      anyOk = true;
    }
    if (flagsRes.status === "fulfilled") {
      setAiFlags(flagsRes.value?.flags || null);
      anyOk = true;
    } else if (opsRes.status === "fulfilled") {
      setAiFlags(opsRes.value?.feature_flags || null);
    }
    setAiOffline(!anyOk);
  };

  const load = async () => {
    try {
      const [u, c, m, d, a] = await Promise.all([
        apiFetch("/api/v1/admin/users"),
        apiFetch("/api/v1/admin/cms"),
        apiFetch("/api/v1/admin/master-data"),
        apiFetch("/api/v1/admin/business-documents"),
        apiFetch("/api/v1/admin/audit-logs?page_size=50"),
      ]);
      setUsers(u.items || []);
      setCms(c.items || []);
      setMaster(m.items || []);
      setDocs(d.items || []);
      setAudits(a.items || []);
      if (isAdm) {
        apiFetch("/api/v1/admin/storage-and-archive").then(setStorageInfo).catch(() => {});
      }
      if (canSeeAiOps) {
        await loadAiControlPlane();
      }
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const openRawArchive = async (archiveId: string) => {
    setLoadingRaw(true);
    try {
      const detail = await apiFetch(`/api/v1/admin/raw-archives/${archiveId}`);
      setRawPreview(detail);
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    } finally {
      setLoadingRaw(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const toggleUserStatus = async (u: any) => {
    const next = u.status === "ACTIVE" ? "LOCKED" : "ACTIVE";
    try {
      await apiFetch(`/api/v1/admin/users/${u.id}`, {
        method: "PATCH",
        body: { status: next, version: u.version, reason: `Chuyển trạng thái sang ${next}` },
      });
      setMsg({ type: "success", text: `Đã cập nhật trạng thái tài khoản ${u.username} → ${next}.` });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const toggleCmsStatus = async (item: any, status: "DRAFT" | "PUBLISHED" | "HIDDEN") => {
    try {
      await apiFetch(`/api/v1/admin/cms/${item.id}`, {
        method: "PATCH",
        body: { status, version: item.version },
      });
      setMsg({ type: "success", text: `Đã cập nhật trang '${item.slug}' → ${status}.` });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const toggleAiFlag = async (flagKey: string, currentEnabled: boolean) => {
    try {
      await aiApiFetch(`/ai/v1/admin/flags/${flagKey}`, {
        method: "PATCH",
        body: { enabled: !currentEnabled, reason: `Cập nhật trên Admin Console` },
      });
      setMsg({ type: "success", text: `Đã cập nhật Kill Switch ${flagKey} → ${!currentEnabled ? "BẬT" : "TẮT"}.` });
      await loadAiControlPlane();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message || "Không thể cập nhật feature flag AI." });
    }
  };

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Quản trị hệ thống, CMS, Tài liệu & Audit (ADM-02..04, PUB-05)</h1>
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      <div className="tabs">
        <button className={`tab-btn ${tab === "users" ? "active" : ""}`} onClick={() => setTab("users")}>Tài khoản ({users.length})</button>
        <button className={`tab-btn ${tab === "cms" ? "active" : ""}`} onClick={() => setTab("cms")}>CMS Website ({cms.length})</button>
        <button className={`tab-btn ${tab === "master" ? "active" : ""}`} onClick={() => setTab("master")}>Danh mục ({master.length})</button>
        <button className={`tab-btn ${tab === "docs" ? "active" : ""}`} onClick={() => setTab("docs")}>Kho Policy/SOP ({docs.length})</button>
        {isAdm && (
          <button className={`tab-btn ${tab === "storage" ? "active" : ""}`} onClick={() => setTab("storage")}>
            Tư liệu gốc &amp; Dung lượng ({storageInfo ? `${storageInfo.total_project_mb} MB` : "..."})
          </button>
        )}
        <button className={`tab-btn ${tab === "audit" ? "active" : ""}`} onClick={() => setTab("audit")}>Audit Log ({audits.length})</button>
        {canSeeAiOps && (
          <button className={`tab-btn ${tab === "ai_ops" ? "active" : ""}`} onClick={() => setTab("ai_ops")}>
            AI Ops &amp; Kill Switch
          </button>
        )}
      </div>

      {tab === "users" && (
        <div className="card table-wrap">
          <table className="data-table">
            <thead><tr><th>Username</th><th>Tên hiển thị</th><th>Vai trò</th><th>Trạng thái</th><th>Thao tác ADM</th></tr></thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.id}>
                  <td><strong>{u.username}</strong></td>
                  <td>{u.display_name}</td>
                  <td>{u.roles.map((r: string) => <span key={r} className="badge badge-blue" style={{ marginRight: 4 }}>{r}</span>)}</td>
                  <td><StatusBadge value={u.status} /></td>
                  <td>
                    {isAdm && (
                      <button className={`btn btn-sm ${u.status === "ACTIVE" ? "btn-danger" : "btn-success"}`} onClick={() => toggleUserStatus(u)}>
                        {u.status === "ACTIVE" ? "Khóa ngay" : "Mở khóa"}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "cms" && (
        <div className="card table-wrap">
          <table className="data-table">
            <thead><tr><th>Slug</th><th>Loại trang</th><th>Tiêu đề</th><th>Trạng thái</th><th>Thao tác ADM</th></tr></thead>
            <tbody>
              {cms.map((c) => (
                <tr key={c.id}>
                  <td><code>{c.slug}</code></td>
                  <td>{c.page_type} {c.service_type ? `(${c.service_type})` : ""}</td>
                  <td>{c.title}</td>
                  <td><StatusBadge value={c.status} /></td>
                  <td>
                    <div className="td-actions">
                      {isAdm && c.status !== "PUBLISHED" && <button className="btn btn-success btn-sm" onClick={() => toggleCmsStatus(c, "PUBLISHED")}>Xuất bản</button>}
                      {isAdm && c.status === "PUBLISHED" && <button className="btn btn-outline btn-sm" onClick={() => toggleCmsStatus(c, "HIDDEN")}>Ẩn</button>}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "master" && (
        <div className="card table-wrap">
          <table className="data-table">
            <thead><tr><th>Nhóm</th><th>Mã</th><th>Tên</th><th>Mô tả</th><th>Trạng thái</th></tr></thead>
            <tbody>
              {master.map((m) => (
                <tr key={m.id}>
                  <td><strong>{m.category}</strong></td>
                  <td><code>{m.code}</code></td>
                  <td>{m.name}</td>
                  <td>{m.description}</td>
                  <td><StatusBadge value={m.is_active ? "ACTIVE" : "INACTIVE"} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "docs" && (
        <div className="card table-wrap">
          <div className="alert alert-info" style={{ fontSize: "0.85rem", display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10 }}>
            <div>
              <strong>Sổ đăng ký Tài liệu Nghiệp vụ (ADM-04 &amp; POL-COM-003):</strong> Lưu đầy đủ bản <code>ACTIVE</code> và bản lịch sử <code>SUPERSEDED</code> kèm phạm vi <code>PUBLIC / INTERNAL</code>.
            </div>
            <Link to="/portal/documents" className="btn btn-primary btn-sm">Mở Thư viện &amp; Trình quản trị toàn văn</Link>
          </div>
          <table className="data-table">
            <thead><tr><th>Mã tài liệu</th><th>Version</th><th>Loại</th><th>Phạm vi</th><th>Trạng thái</th><th>Tiêu đề</th><th>Độ dài</th><th>Xem</th></tr></thead>
            <tbody>
              {docs.map((d) => (
                <tr key={d.id}>
                  <td><strong>{d.doc_code}</strong></td>
                  <td>v{d.doc_version}</td>
                  <td>{d.doc_type}</td>
                  <td><StatusBadge value={d.visibility === "PUBLIC" ? "PUBLISHED" : "DRAFT"} /> {d.visibility}</td>
                  <td><StatusBadge value={d.status} /></td>
                  <td>{d.title}</td>
                  <td style={{ whiteSpace: "nowrap", fontSize: "0.8rem", color: "#64748b" }}>{(d.word_count || 0).toLocaleString("vi-VN")} từ</td>
                  <td>
                    <Link to={`/portal/documents?doc=${d.id}`} className="btn btn-outline btn-sm">Đọc</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "storage" && isAdm && storageInfo && (
        <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
          <div className="grid-4">
            <div className="kpi-card">
              <div className="kpi-label">Tổng dung lượng toàn dự án</div>
              <div className="kpi-val">{storageInfo.total_project_mb} MB</div>
              <div style={{ fontSize: "0.78rem", color: "#64748b" }}>({storageInfo.total_project_gb} GB — gồm node_modules)</div>
            </div>
            <div className="kpi-card" style={{ borderColor: "var(--brand-600)", background: "var(--brand-50)" }}>
              <div className="kpi-label">Code + Web Build + DB + Toàn bộ tài liệu</div>
              <div className="kpi-val">{storageInfo.without_node_modules_mb} MB</div>
              <div style={{ fontSize: "0.78rem", color: "var(--brand-700)" }}>({storageInfo.without_node_modules_gb} GB — không tính node_modules)</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Tài liệu SRS trong DB</div>
              <div className="kpi-val">{storageInfo.db_business_documents} tài liệu</div>
              <div style={{ fontSize: "0.78rem", color: "#64748b" }}>+ {storageInfo.db_cms_pages} trang CMS Website</div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Kho tư liệu gốc lưu trữ (cả phần chưa dùng)</div>
              <div className="kpi-val">{storageInfo.raw_archives?.length || 0} tệp</div>
              <div style={{ fontSize: "0.78rem", color: "#64748b" }}>Chỉ hiển thị riêng cho ADM (tách biệt ACTIVE)</div>
            </div>
          </div>

          <div className="card table-wrap">
            <h3 style={{ marginTop: 0 }}>Phân bổ dung lượng từng thành phần trên ổ cứng</h3>
            <table className="data-table">
              <thead><tr><th>Thành phần</th><th>Dung lượng (MB)</th><th>Dung lượng (GB)</th><th>Kích thước (Bytes)</th></tr></thead>
              <tbody>
                {(storageInfo.breakdown || []).map((b: any) => (
                  <tr key={b.key}>
                    <td><strong>{b.label}</strong></td>
                    <td>{b.mb.toFixed(2)} MB</td>
                    <td>{b.gb.toFixed(5)} GB</td>
                    <td style={{ color: "#64748b", fontFamily: "monospace" }}>{b.bytes.toLocaleString("vi-VN")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card table-wrap">
            <div className="alert alert-warning" style={{ fontSize: "0.84rem" }}>
              <strong>Kho lưu trữ tư liệu gốc (Raw Reference Archive — Chỉ dành cho ADM):</strong> Chứa toàn bộ 12 tệp văn bản gốc đã cào (bao gồm cả các mục ngoài phạm vi SRS chưa cần dùng ở Stage 1) để tiện đo dung lượng &amp; tham chiếu; <strong>tuyệt đối tách biệt</strong> khỏi bảng <code>business_documents</code> (<code>ACTIVE</code>) nhằm đảm bảo tuân thủ <code>BR-18</code> &amp; <code>POL-COM-003</code>.
            </div>
            <table className="data-table">
              <thead><tr><th>Mã tệp gốc</th><th>Nguồn tham chiếu</th><th>Số khối</th><th>Số ký tự</th><th>Kích thước</th><th>Xem toàn văn gốc</th></tr></thead>
              <tbody>
                {(storageInfo.raw_archives || []).map((a: any) => (
                  <tr key={a.id}>
                    <td><code>{a.id}.json</code></td>
                    <td><strong>{a.provider}</strong><div style={{ fontSize: "0.76rem", color: "#64748b" }}>{a.title}</div></td>
                    <td>{a.block_count}</td>
                    <td>{(a.char_count || 0).toLocaleString("vi-VN")}</td>
                    <td>{(a.file_bytes / 1024).toFixed(1)} KB</td>
                    <td><button className="btn btn-outline btn-sm" onClick={() => openRawArchive(a.id)}>Xem</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {loadingRaw && <div className="card">Đang tải tư liệu gốc...</div>}
          {rawPreview && !loadingRaw && (
            <div className="card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 10, marginBottom: 12 }}>
                <div>
                  <span className="badge badge-amber">RAW ARCHIVE (CHỈ THAM KHẢO — KHÔNG DÙNG LÀM POLICY ACTIVE)</span>
                  <h3 style={{ margin: "6px 0 0" }}>{rawPreview.id} — {rawPreview.provider} ({(rawPreview.char_count || 0).toLocaleString("vi-VN")} ký tự)</h3>
                </div>
                <button className="btn btn-outline btn-sm" onClick={() => setRawPreview(null)}>Đóng xem trước</button>
              </div>
              <div style={{ maxHeight: 460, overflowY: "auto", border: "1px solid #e2e8f0", borderRadius: 8, padding: 14 }}>
                <MarkdownViewer content={rawPreview.full_markdown || ""} />
              </div>
            </div>
          )}
        </div>
      )}

      {tab === "audit" && (
        <div className="card table-wrap">
          <table className="data-table">
            <thead><tr><th>Thời gian</th><th>Người thực hiện</th><th>Đối tượng</th><th>Hành động</th><th>Lý do / Thay đổi</th></tr></thead>
            <tbody>
              {audits.map((a) => (
                <tr key={a.id}>
                  <td style={{ whiteSpace: "nowrap", fontSize: "0.8rem" }}>{formatDateTimeVn(a.created_at)}</td>
                  <td><strong>{a.actor_username}</strong></td>
                  <td>{a.entity_type} · <code>{a.entity_id}</code></td>
                  <td><span className="badge badge-gray">{a.action}</span></td>
                  <td style={{ fontSize: "0.78rem", maxWidth: 360, wordBreak: "break-word" }}>
                    {a.reason && <div><em>Lý do: {a.reason}</em></div>}
                    {a.after_json && <code>{a.after_json}</code>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "ai_ops" && canSeeAiOps && (
        <div>
          {aiOffline || (!aiOpsInfo && !aiFlags) ? (
            <div className="alert alert-warning">
              Dịch vụ AI (<code>:8001</code>) hiện đang tắt hoặc chưa phản hồi. Hệ thống Web Stage 1 vẫn vận hành độc lập hoàn toàn bình thường (<code>AI-NFR-02</code>).
            </div>
          ) : (
            <>
              {aiOpsInfo && (
                <>
                  <div className="kpi-grid" style={{ marginBottom: 16 }}>
                    <div className="kpi-card">
                      <div className="kpi-label">Tổng lượt gọi AI</div>
                      <div className="kpi-val">{aiOpsInfo.total_calls}</div>
                      <div style={{ fontSize: "0.78rem", color: "var(--p-muted)" }}>Lỗi: {aiOpsInfo.error_count} · Bị chặn: {aiOpsInfo.blocked_count}</div>
                    </div>
                    <div className="kpi-card">
                      <div className="kpi-label">Độ trễ p50 / p95</div>
                      <div className="kpi-val">{aiOpsInfo.latency_p95_ms} ms</div>
                      <div style={{ fontSize: "0.78rem", color: "var(--p-muted)" }}>p50: {aiOpsInfo.latency_p50_ms} ms (Ngưỡng &lt;= 8000 ms)</div>
                    </div>
                    <div className="kpi-card">
                      <div className="kpi-label">Tỷ lệ Accept Feedback</div>
                      <div className="kpi-val">{((aiOpsInfo.feedback_summary?.accept_rate || 0) * 100).toFixed(1)}%</div>
                      <div style={{ fontSize: "0.78rem", color: "var(--p-muted)" }}>Tổng phản hồi: {aiOpsInfo.feedback_summary?.total || 0}</div>
                    </div>
                    <div className="kpi-card">
                      <div className="kpi-label">Đề xuất Pending HITL</div>
                      <div className="kpi-val">{aiOpsInfo.pending_actions_summary?.pending || 0}</div>
                      <div style={{ fontSize: "0.78rem", color: "var(--p-muted)" }}>
                        Duyệt: {aiOpsInfo.pending_actions_summary?.confirmed || 0} · Từ chối: {aiOpsInfo.pending_actions_summary?.rejected || 0} · Hết hạn: {aiOpsInfo.pending_actions_summary?.expired || 0}
                      </div>
                    </div>
                  </div>

                  {aiOpsInfo.threshold_alerts?.length > 0 && (
                    <div className="alert alert-warning" style={{ marginBottom: 14 }}>
                      {(aiOpsInfo.threshold_alerts || []).map((al: any) => (
                        <div key={al.code}><strong>[{al.severity}] {al.code}:</strong> {al.detail}</div>
                      ))}
                    </div>
                  )}

                  {aiOpsInfo.by_use_case && Object.keys(aiOpsInfo.by_use_case).length > 0 && (
                    <div className="card table-wrap" style={{ marginBottom: 16 }}>
                      <h3 style={{ marginTop: 0 }}>Phân tách AI Ops theo Use Case &amp; Phiên bản (MAA-05)</h3>
                      <table className="data-table">
                        <thead>
                          <tr>
                            <th>Use Case</th>
                            <th>Lượt gọi</th>
                            <th>Lỗi</th>
                            <th>Bị chặn</th>
                            <th>p50 / p95 (ms)</th>
                            <th>Tokens</th>
                            <th>Phiên bản</th>
                          </tr>
                        </thead>
                        <tbody>
                          {Object.entries(aiOpsInfo.by_use_case).map(([uc, stat]: [string, any]) => (
                            <tr key={uc}>
                              <td><code>{uc}</code></td>
                              <td>{stat.calls}</td>
                              <td>{stat.errors}</td>
                              <td>{stat.blocked}</td>
                              <td>{stat.latency_p50_ms} / {stat.latency_p95_ms}</td>
                              <td>{stat.est_tokens}</td>
                              <td><code>{(stat.versions || []).join(", ") || "v2.0"}</code></td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </>
              )}

              <div className="card table-wrap">
                <h3 style={{ marginTop: 0 }}>Kill Switch từng nhóm AI (AI-NFR-07 · Tắt mở độc lập không gián đoạn Web)</h3>
                <table className="data-table">
                  <thead><tr><th>Feature Flag</th><th>Phiên bản gắn</th><th>Cập nhật bởi</th><th>Trạng thái</th><th>Thao tác ADM</th></tr></thead>
                  <tbody>
                    {Object.values(aiFlags || aiOpsInfo?.feature_flags || {}).map((fl: any) => (
                      <tr key={fl.flag_key}>
                        <td><code>{fl.flag_key}</code></td>
                        <td><code>{fl.pinned_version}</code></td>
                        <td>{fl.updated_by}</td>
                        <td><span className={`badge ${fl.enabled ? "badge-green" : "badge-red"}`}>{fl.enabled ? "ENABLED" : "DISABLED"}</span></td>
                        <td>
                          {isAdm ? (
                            <button
                              type="button"
                              className={`btn btn-sm ${fl.enabled ? "btn-outline" : "btn-primary"}`}
                              onClick={() => toggleAiFlag(fl.flag_key, Boolean(fl.enabled))}
                            >
                              {fl.enabled ? "Tạm tắt" : "Bật lại"}
                            </button>
                          ) : (
                            <span style={{ fontSize: "0.8rem", color: "var(--p-muted)" }}>Chỉ ADM chỉnh</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
};
