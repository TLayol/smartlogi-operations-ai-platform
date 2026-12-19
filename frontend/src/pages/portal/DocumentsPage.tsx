import React, { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  BookOpen,
  ClipboardCopy,
  Edit3,
  Plus,
  Printer,
  Search,
  ShieldCheck,
  X,
} from "lucide-react";
import { apiFetch, aiApiFetch } from "../../api/client";
import { MarkdownViewer } from "../../components/MarkdownViewer";
import { StatusBadge } from "../../components/StatusBadge";
import { useAuth } from "../../context/AuthContext";

interface InternalDoc {
  id: number;
  doc_code: string;
  doc_version: string;
  doc_type: "ORG" | "POL" | "SOP" | "TPL" | "FAQ" | "GUIDE";
  title: string;
  status: "ACTIVE" | "SUPERSEDED" | "DRAFT";
  visibility: "PUBLIC" | "INTERNAL";
  allowed_roles: string[];
  applies_to: string;
  content_md: string;
  char_count: number;
  word_count: number;
}

const ALL_ROLES = ["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"];
const DOC_TYPES = ["ALL", "POL", "SOP", "TPL", "FAQ", "GUIDE", "ORG"];

export const DocumentsPage: React.FC = () => {
  const { user, hasAnyRole } = useAuth();
  const isAdm = hasAnyRole(["ADM"]);
  const canSeeSuperseded = hasAnyRole(["ADM", "MGR"]);
  const [searchParams, setSearchParams] = useSearchParams();

  const [docs, setDocs] = useState<InternalDoc[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [typeFilter, setTypeFilter] = useState<string>("ALL");
  const [visFilter, setVisFilter] = useState<string>("ALL");
  const [showSuperseded, setShowSuperseded] = useState<boolean>(false);
  const [query, setQuery] = useState<string>("");
  const [loading, setLoading] = useState<boolean>(true);
  const [copied, setCopied] = useState<boolean>(false);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  // ADM-04 Create / Edit modal state
  const [modalMode, setModalMode] = useState<"create" | "edit" | null>(null);
  const [formCode, setFormCode] = useState("");
  const [formVersion, setFormVersion] = useState("1.0");
  const [formType, setFormType] = useState<InternalDoc["doc_type"]>("POL");
  const [formTitle, setFormTitle] = useState("");
  const [formStatus, setFormStatus] = useState<InternalDoc["status"]>("ACTIVE");
  const [formVis, setFormVis] = useState<InternalDoc["visibility"]>("INTERNAL");
  const [formRoles, setFormRoles] = useState<string[]>(["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"]);
  const [formAppliesTo, setFormAppliesTo] = useState("");
  const [formContent, setFormContent] = useState("");
  const [formReason, setFormReason] = useState("");
  const [saving, setSaving] = useState(false);

  const loadDocs = async () => {
    setLoading(true);
    try {
      const res = await apiFetch<{ items: InternalDoc[] }>("/api/v1/admin/business-documents");
      const list = res.items || [];
      setDocs(list);

      const rawDocParam = (searchParams.get("doc") || "").trim();
      const paramId = /^\d+$/.test(rawDocParam) ? Number(rawDocParam) : 0;
      const paramCode = (searchParams.get("code") || (!paramId ? rawDocParam : "")).trim().toUpperCase();
      if (paramId && list.some((d) => d.id === paramId)) {
        const target = list.find((d) => d.id === paramId)!;
        if (target.status !== "ACTIVE" && canSeeSuperseded) setShowSuperseded(true);
        setSelectedId(paramId);
      } else if (paramCode) {
        const target =
          list.find((d) => d.doc_code.toUpperCase() === paramCode && d.status === "ACTIVE") ||
          list.find((d) => d.doc_code.toUpperCase() === paramCode);
        if (target) {
          if (target.status !== "ACTIVE" && canSeeSuperseded) setShowSuperseded(true);
          setSelectedId(target.id);
        }
      } else if (!selectedId && list.length > 0) {
        const firstActive = list.find((d) => d.status === "ACTIVE") || list[0];
        setSelectedId(firstActive.id);
      }
    } catch (e: any) {
      setMsg({ type: "error", text: e.message || "Không thể tải kho tài liệu nghiệp vụ." });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDocs();
  }, []);

  useEffect(() => {
    const paramCode = (searchParams.get("code") || "").trim().toUpperCase();
    if (!paramCode || docs.length === 0) return;
    const target =
      docs.find((d) => d.doc_code.toUpperCase() === paramCode && d.status === "ACTIVE") ||
      docs.find((d) => d.doc_code.toUpperCase() === paramCode);
    if (target) {
      if (target.status !== "ACTIVE" && canSeeSuperseded) setShowSuperseded(true);
      setSelectedId(target.id);
    }
  }, [searchParams, docs]);

  const filteredDocs = useMemo(() => {
    const kw = query.trim().toLowerCase();
    return docs.filter((d) => {
      if (!showSuperseded && d.status !== "ACTIVE") return false;
      if (typeFilter !== "ALL" && d.doc_type !== typeFilter) return false;
      if (visFilter !== "ALL" && d.visibility !== visFilter) return false;
      if (
        kw &&
        !d.doc_code.toLowerCase().includes(kw) &&
        !d.title.toLowerCase().includes(kw) &&
        !d.applies_to.toLowerCase().includes(kw) &&
        !d.content_md.toLowerCase().includes(kw)
      ) {
        return false;
      }
      return true;
    });
  }, [docs, showSuperseded, typeFilter, visFilter, query]);

  const selected = useMemo(() => {
    const found = filteredDocs.find((d) => d.id === selectedId);
    return found || filteredDocs[0] || null;
  }, [filteredDocs, selectedId]);

  const activeCount = docs.filter((d) => d.status === "ACTIVE").length;
  const supersededCount = docs.filter((d) => d.status === "SUPERSEDED").length;

  const openCreateModal = (base?: InternalDoc) => {
    setModalMode("create");
    if (base) {
      const nextNum = (parseFloat(base.doc_version) + 0.1).toFixed(1);
      setFormCode(base.doc_code);
      setFormVersion(isNaN(Number(nextNum)) ? `${base.doc_version}.1` : nextNum);
      setFormType(base.doc_type);
      setFormTitle(base.title);
      setFormStatus("ACTIVE");
      setFormVis(base.visibility);
      setFormRoles(base.allowed_roles.length ? base.allowed_roles : ALL_ROLES);
      setFormAppliesTo(base.applies_to);
      setFormContent(base.content_md);
      setFormReason(`Cập nhật phiên bản mới thay thế v${base.doc_version}`);
    } else {
      setFormCode("");
      setFormVersion("1.0");
      setFormType("POL");
      setFormTitle("");
      setFormStatus("ACTIVE");
      setFormVis("INTERNAL");
      setFormRoles(["SAL", "DSP", "WHS", "FIN", "MGR", "ADM"]);
      setFormAppliesTo("");
      setFormContent("# Tiêu đề tài liệu\n\n## 1. Phạm vi áp dụng\n...");
      setFormReason("Ban hành tài liệu nghiệp vụ mới");
    }
  };

  const openEditModal = (doc: InternalDoc) => {
    setModalMode("edit");
    setFormCode(doc.doc_code);
    setFormVersion(doc.doc_version);
    setFormType(doc.doc_type);
    setFormTitle(doc.title);
    setFormStatus(doc.status);
    setFormVis(doc.visibility);
    setFormRoles(doc.allowed_roles.length ? doc.allowed_roles : ALL_ROLES);
    setFormAppliesTo(doc.applies_to);
    setFormContent(doc.content_md);
    setFormReason("");
  };

  const toggleRole = (r: string) => {
    setFormRoles((prev) => (prev.includes(r) ? prev.filter((x) => x !== r) : [...prev, r]));
  };

  const handleSaveDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMsg(null);
    try {
      if (modalMode === "create") {
        const created = await apiFetch<InternalDoc>("/api/v1/admin/business-documents", {
          method: "POST",
          body: {
            doc_code: formCode,
            doc_version: formVersion,
            doc_type: formType,
            title: formTitle,
            status: formStatus,
            visibility: formVis,
            allowed_roles: formRoles,
            applies_to: formAppliesTo,
            content_md: formContent,
            reason: formReason,
          },
        });
        setMsg({
          type: "success",
          text: `Đã ban hành ${created.doc_code} v${created.doc_version} (${created.status}). Phiên bản ACTIVE cũ (nếu có) đã tự động chuyển sang SUPERSEDED theo POL-COM-003.`,
        });
        setSelectedId(created.id);
      } else if (modalMode === "edit" && selected) {
        const updated = await apiFetch<InternalDoc>(`/api/v1/admin/business-documents/${selected.id}`, {
          method: "PATCH",
          body: {
            title: formTitle,
            status: formStatus,
            visibility: formVis,
            allowed_roles: formRoles,
            applies_to: formAppliesTo,
            content_md: formContent,
            reason: formReason,
          },
        });
        setMsg({ type: "success", text: `Đã cập nhật tài liệu ${updated.doc_code} v${updated.doc_version} và ghi nhận Audit Log.` });
      }
      setModalMode(null);
      await loadDocs();
    } catch (err: any) {
      setMsg({ type: "error", text: err.message || "Không thể lưu tài liệu." });
    } finally {
      setSaving(false);
    }
  };

  return (
    <div>
      <div className="no-print" style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", flexWrap: "wrap", gap: 12, marginBottom: 14 }}>
        <div>
          <h1 style={{ margin: 0, display: "flex", alignItems: "center", gap: 10 }}>
            <BookOpen size={24} color="var(--brand-600)" /> Thư viện Tài liệu Nghiệp vụ (POL · SOP · TPL · FAQ)
          </h1>
          <p className="lead-copy" style={{ fontSize: "0.9rem" }}>
            Đang hiển thị đúng tài liệu được phân quyền cho vai trò <strong>{user?.roles.join(", ")}</strong> theo <code>POL-COM-002</code> &amp; <code>POL-COM-003 v1.1</code> (hiện có <strong>{activeCount}</strong> bản <code>ACTIVE</code>{canSeeSuperseded ? ` và ${supersededCount} bản lịch sử SUPERSEDED` : ""}).
          </p>
        </div>
        {isAdm && (
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={async () => {
                try {
                  const res = await aiApiFetch("/ai/v1/rag/reindex", { method: "POST" });
                  setMsg({
                    type: "success",
                    text: `Đã đồng bộ AI RAG Index: ${res.manifest?.active_docs ?? "?"} tài liệu ACTIVE (${res.manifest?.active_chunks ?? "?"} chunks).`,
                  });
                } catch (e: any) {
                  setMsg({
                    type: "error",
                    text: e?.message || "Dịch vụ AI (:8001) đang ngoại tuyến — tài liệu Web vẫn lưu bình thường.",
                  });
                }
              }}
            >
              <ShieldCheck size={15} /> Đồng bộ AI RAG Index
            </button>
            <button type="button" className="btn btn-primary btn-sm" onClick={() => openCreateModal()}>
              <Plus size={15} /> Ban hành tài liệu mới
            </button>
          </div>
        )}
      </div>

      {msg && <div className={`alert alert-${msg.type} no-print`}>{msg.text}</div>}

      <div className="card no-print" style={{ padding: 14, marginBottom: 16 }}>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center", justifyContent: "space-between" }}>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" }}>
            {DOC_TYPES.map((t) => (
              <button
                key={t}
                type="button"
                className={`btn btn-sm ${typeFilter === t ? "btn-primary" : "btn-outline"}`}
                onClick={() => setTypeFilter(t)}
              >
                {t === "ALL" ? "Tất cả" : t}
              </button>
            ))}
            <select
              className="form-control"
              style={{ width: "auto", padding: "5px 10px", fontSize: "0.82rem" }}
              value={visFilter}
              onChange={(e) => setVisFilter(e.target.value)}
            >
              <option value="ALL">Mọi phạm vi</option>
              <option value="INTERNAL">INTERNAL (Nội bộ)</option>
              <option value="PUBLIC">PUBLIC (Công khai)</option>
            </select>
            {canSeeSuperseded && (
              <label style={{ display: "inline-flex", alignItems: "center", gap: 6, fontSize: "0.82rem", cursor: "pointer", marginLeft: 4 }}>
                <input
                  type="checkbox"
                  checked={showSuperseded}
                  onChange={(e) => setShowSuperseded(e.target.checked)}
                />
                Hiện bản lịch sử <code>SUPERSEDED</code> ({supersededCount})
              </label>
            )}
          </div>

          <div style={{ position: "relative", minWidth: 230, flex: "1 1 230px", maxWidth: 320 }}>
            <Search size={15} style={{ position: "absolute", left: 10, top: 11, color: "#64748b" }} />
            <input
              className="form-control"
              style={{ paddingLeft: 32 }}
              placeholder="Tìm mã (POL-TRN-001, TPL-RNT...) hoặc nội dung..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />
          </div>
        </div>
      </div>

      <div className="doc-split">
        <aside className="doc-list-panel no-print">
          <div style={{ fontSize: "0.78rem", fontWeight: 700, color: "#64748b", marginBottom: 8, textTransform: "uppercase" }}>
            Kết quả ({filteredDocs.length} tài liệu)
          </div>
          {loading && <div style={{ color: "#64748b", fontSize: "0.86rem" }}>Đang tải...</div>}
          {!loading && filteredDocs.length === 0 && (
            <div style={{ color: "#64748b", fontSize: "0.86rem" }}>Không có tài liệu phù hợp bộ lọc.</div>
          )}
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {filteredDocs.map((d) => {
              const isSel = selected?.id === d.id;
              return (
                <button
                  key={d.id}
                  type="button"
                  className={`doc-list-item ${isSel ? "active" : ""}`}
                  onClick={() => {
                    setSelectedId(d.id);
                    setSearchParams({ doc: String(d.id) }, { replace: true });
                    setCopied(false);
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 4 }}>
                    <strong style={{ fontSize: "0.83rem" }}>{d.doc_code} v{d.doc_version}</strong>
                    <span className={`badge ${d.status === "ACTIVE" ? "badge-green" : "badge-amber"}`}>{d.status}</span>
                  </div>
                  <div style={{ fontSize: "0.84rem", marginTop: 4, textAlign: "left", color: "#1e293b" }}>{d.title}</div>
                  <div style={{ display: "flex", gap: 6, marginTop: 5, fontSize: "0.73rem", color: "#64748b" }}>
                    <span>{d.doc_type}</span>
                    <span>·</span>
                    <span>{d.visibility}</span>
                    <span>·</span>
                    <span>{d.word_count.toLocaleString("vi-VN")} từ</span>
                  </div>
                </button>
              );
            })}
          </div>
        </aside>

        <article className="card doc-reader-panel">
          {!selected ? (
            <div style={{ color: "#64748b", padding: 24 }}>Chọn một tài liệu bên trái để xem toàn văn.</div>
          ) : (
            <>
              {selected.status === "SUPERSEDED" && (
                <div className="alert alert-warning" style={{ display: "flex", alignItems: "center", gap: 10 }}>
                  <AlertTriangle size={20} />
                  <div>
                    <strong>PHIÊN BẢN LỊCH SỬ (SUPERSEDED):</strong> Tài liệu này chỉ lưu phục vụ đối chiếu kiểm toán theo <code>POL-COM-003 v1.1</code>. <strong>Không sử dụng</strong> làm quy định vận hành hiện hành hay nguồn trả lời RAG.
                  </div>
                </div>
              )}

              <div className="doc-reader-header">
                <div>
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", marginBottom: 6 }}>
                    <span className="badge badge-blue">{selected.doc_code} · v{selected.doc_version}</span>
                    <StatusBadge value={selected.status} />
                    <span className={`badge ${selected.visibility === "PUBLIC" ? "badge-green" : "badge-gray"}`}>
                      <ShieldCheck size={12} style={{ marginRight: 3 }} /> {selected.visibility}
                    </span>
                    <span className="badge badge-gray">{selected.doc_type}</span>
                  </div>
                  <div style={{ fontSize: "0.8rem", color: "#64748b" }}>
                    Áp dụng: <strong>{selected.applies_to || "Toàn hệ thống"}</strong> · Vai trò xem:{" "}
                    <code>{selected.allowed_roles.join(", ")}</code> · {selected.word_count.toLocaleString("vi-VN")} từ
                  </div>
                </div>

                <div className="no-print" style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    onClick={() => {
                      navigator.clipboard?.writeText(selected.content_md);
                      setCopied(true);
                    }}
                  >
                    <ClipboardCopy size={14} /> {copied ? "Đã sao chép" : "Sao chép"}
                  </button>
                  <button type="button" className="btn btn-outline btn-sm" onClick={() => window.print()}>
                    <Printer size={14} /> In / PDF
                  </button>
                  {isAdm && (
                    <>
                      <button type="button" className="btn btn-outline btn-sm" onClick={() => openEditModal(selected)}>
                        <Edit3 size={14} /> Sửa
                      </button>
                      <button type="button" className="btn btn-primary btn-sm" onClick={() => openCreateModal(selected)}>
                        <Plus size={14} /> Ra bản mới
                      </button>
                    </>
                  )}
                </div>
              </div>

              <MarkdownViewer content={selected.content_md} />
            </>
          )}
        </article>
      </div>

      {/* ADM-04 Document Governance Modal */}
      {modalMode && (
        <div className="modal-backdrop no-print" onClick={() => setModalMode(null)}>
          <div className="modal-card" style={{ maxWidth: 820 }} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 14 }}>
              <h2 style={{ margin: 0 }}>
                {modalMode === "create" ? "Ban hành tài liệu / Phiên bản mới (ADM-04)" : `Chỉnh sửa ${formCode} v${formVersion}`}
              </h2>
              <button type="button" className="btn btn-outline btn-sm" onClick={() => setModalMode(null)}>
                <X size={15} />
              </button>
            </div>

            <form onSubmit={handleSaveDoc}>
              <div className="grid-3">
                <div className="form-group">
                  <label className="form-label">Mã tài liệu *</label>
                  <input className="form-control" required disabled={modalMode === "edit"} value={formCode} onChange={(e) => setFormCode(e.target.value.toUpperCase())} placeholder="VD: POL-TRN-001" />
                </div>
                <div className="form-group">
                  <label className="form-label">Phiên bản *</label>
                  <input className="form-control" required disabled={modalMode === "edit"} value={formVersion} onChange={(e) => setFormVersion(e.target.value)} placeholder="VD: 2.1" />
                </div>
                <div className="form-group">
                  <label className="form-label">Loại tài liệu *</label>
                  <select className="form-control" disabled={modalMode === "edit"} value={formType} onChange={(e) => setFormType(e.target.value as any)}>
                    <option value="POL">POL (Chính sách)</option>
                    <option value="SOP">SOP (Quy trình)</option>
                    <option value="TPL">TPL (Biểu mẫu)</option>
                    <option value="FAQ">FAQ (Hỏi đáp)</option>
                    <option value="GUIDE">GUIDE (Hướng dẫn)</option>
                    <option value="ORG">ORG (Hồ sơ)</option>
                  </select>
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Tiêu đề tài liệu *</label>
                <input className="form-control" required value={formTitle} onChange={(e) => setFormTitle(e.target.value)} />
              </div>

              <div className="grid-3">
                <div className="form-group">
                  <label className="form-label">Trạng thái hiệu lực</label>
                  <select className="form-control" value={formStatus} onChange={(e) => setFormStatus(e.target.value as any)}>
                    <option value="ACTIVE">ACTIVE (Tự chuyển bản cũ → SUPERSEDED)</option>
                    <option value="SUPERSEDED">SUPERSEDED (Lịch sử)</option>
                    <option value="DRAFT">DRAFT (Nháp)</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Phạm vi công bố</label>
                  <select className="form-control" value={formVis} onChange={(e) => setFormVis(e.target.value as any)}>
                    <option value="INTERNAL">INTERNAL (Chỉ nội bộ)</option>
                    <option value="PUBLIC">PUBLIC (Hiển thị Public Website)</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Áp dụng cho (User Story / BR)</label>
                  <input className="form-control" value={formAppliesTo} onChange={(e) => setFormAppliesTo(e.target.value)} placeholder="VD: TRN-02..05, BR-07" />
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Vai trò được phép xem (RBAC — POL-COM-002)</label>
                <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
                  {ALL_ROLES.map((r) => (
                    <label key={r} style={{ display: "inline-flex", alignItems: "center", gap: 4, fontSize: "0.86rem", cursor: "pointer" }}>
                      <input type="checkbox" checked={formRoles.includes(r)} onChange={() => toggleRole(r)} />
                      {r}
                    </label>
                  ))}
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Nội dung toàn văn (Markdown) *</label>
                <textarea
                  className="form-control"
                  required
                  rows={12}
                  style={{ fontFamily: "monospace", fontSize: "0.84rem" }}
                  value={formContent}
                  onChange={(e) => setFormContent(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Lý do ban hành / cập nhật (Ghi Audit Log) *</label>
                <input className="form-control" required minLength={3} value={formReason} onChange={(e) => setFormReason(e.target.value)} placeholder="VD: Cập nhật quy định bốc xếp theo quyết định QĐ-2026" />
              </div>

              <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
                <button type="button" className="btn btn-outline" onClick={() => setModalMode(null)}>Hủy</button>
                <button type="submit" className="btn btn-primary" disabled={saving}>
                  {saving ? "Đang lưu..." : "Lưu & Ghi Audit Log"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
