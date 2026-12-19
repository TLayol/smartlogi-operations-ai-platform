import React, { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { BookOpen, FileText, Printer, Search, ShieldCheck } from "lucide-react";
import { apiFetch } from "../../api/client";
import { MarkdownViewer } from "../../components/MarkdownViewer";

interface PublicDocSummary {
  doc_code: string;
  doc_version: string;
  doc_type: string;
  title: string;
  applies_to: string;
  char_count: number;
  word_count: number;
}

interface PublicDocDetail extends PublicDocSummary {
  status: string;
  visibility: string;
  content_md: string;
}

const DOC_TYPE_LABELS: Record<string, string> = {
  ALL: "Tất cả tài liệu công khai",
  POL: "Chính sách (POL)",
  FAQ: "Câu hỏi thường gặp (FAQ)",
  GUIDE: "Hướng dẫn dịch vụ (GUIDE)",
  ORG: "Hồ sơ công ty (ORG)",
};

export const PublicDocumentsPage: React.FC = () => {
  const { docCode } = useParams<{ docCode?: string }>();
  const navigate = useNavigate();

  const [docs, setDocs] = useState<PublicDocSummary[]>([]);
  const [selected, setSelected] = useState<PublicDocDetail | null>(null);
  const [typeFilter, setTypeFilter] = useState<string>("ALL");
  const [query, setQuery] = useState<string>("");
  const [loadingList, setLoadingList] = useState<boolean>(true);
  const [loadingDoc, setLoadingDoc] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setLoadingList(true);
    const params = new URLSearchParams();
    if (typeFilter !== "ALL") params.set("doc_type", typeFilter);
    if (query.trim()) params.set("q", query.trim());
    const qs = params.toString() ? `?${params.toString()}` : "";

    apiFetch<{ items: PublicDocSummary[] }>(`/api/v1/public/documents${qs}`)
      .then((res) => {
        setDocs(res.items || []);
        if (!docCode && res.items && res.items.length > 0) {
          const defaultDoc = res.items.find((d) => d.doc_code === "POL-COM-001") || res.items[0];
          navigate(`/policies/${defaultDoc.doc_code}`, { replace: true });
        }
      })
      .catch((err: any) => setError(err.message || "Không thể tải danh mục tài liệu công khai."))
      .finally(() => setLoadingList(false));
  }, [typeFilter, query]);

  useEffect(() => {
    if (!docCode) return;
    setLoadingDoc(true);
    setError(null);
    apiFetch<PublicDocDetail>(`/api/v1/public/documents/${encodeURIComponent(docCode)}`)
      .then(setSelected)
      .catch((err: any) => {
        setSelected(null);
        setError(err.message || "Tài liệu công khai không tồn tại hoặc không thuộc phạm vi công bố.");
      })
      .finally(() => setLoadingDoc(false));
  }, [docCode]);

  return (
    <div className="container section">
      <div className="no-print" style={{ marginBottom: 20 }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap", justifyContent: "space-between" }}>
          <div>
            <h1 style={{ margin: 0, display: "flex", alignItems: "center", gap: 10 }}>
              <BookOpen size={26} color="var(--brand-600)" /> Chính sách &amp; Tài liệu công khai
            </h1>
            <p className="lead-copy">
              Chính sách bảo vệ dữ liệu khách hàng, điều kiện tiếp nhận yêu cầu, tra cứu tiến độ và giải đáp chi tiết 03 dịch vụ (chỉ hiển thị phiên bản <strong>ACTIVE · PUBLIC</strong> theo <code>BR-18</code> &amp; <code>POL-COM-003</code>).
            </p>
          </div>
          <Link to="/request" className="btn btn-primary btn-sm">Gửi yêu cầu dịch vụ</Link>
        </div>

        <div className="card" style={{ marginTop: 16, padding: 14 }}>
          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center", justifyContent: "space-between" }}>
            <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
              {Object.entries(DOC_TYPE_LABELS).map(([k, label]) => (
                <button
                  key={k}
                  type="button"
                  className={`btn btn-sm ${typeFilter === k ? "btn-primary" : "btn-outline"}`}
                  onClick={() => setTypeFilter(k)}
                >
                  {label}
                </button>
              ))}
            </div>
            <div style={{ position: "relative", minWidth: 240, flex: "1 1 240px", maxWidth: 340 }}>
              <Search size={15} style={{ position: "absolute", left: 10, top: 11, color: "#64748b" }} />
              <input
                className="form-control"
                style={{ paddingLeft: 32 }}
                placeholder="Tìm mã hoặc từ khóa tài liệu..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
            </div>
          </div>
        </div>
      </div>

      <div className="doc-split">
        <aside className="doc-list-panel no-print">
          <div style={{ fontSize: "0.8rem", fontWeight: 700, color: "#64748b", marginBottom: 8, textTransform: "uppercase" }}>
            Danh mục công khai ({docs.length})
          </div>
          {loadingList && <div style={{ color: "#64748b", fontSize: "0.88rem" }}>Đang tải danh sách...</div>}
          {!loadingList && docs.length === 0 && (
            <div style={{ color: "#64748b", fontSize: "0.88rem" }}>Không có tài liệu phù hợp từ khóa.</div>
          )}
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {docs.map((d) => {
              const active = selected?.doc_code === d.doc_code;
              return (
                <button
                  key={d.doc_code}
                  type="button"
                  onClick={() => navigate(`/policies/${d.doc_code}`)}
                  className={`doc-list-item ${active ? "active" : ""}`}
                >
                  <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 6 }}>
                    <strong style={{ fontSize: "0.84rem" }}>{d.doc_code}</strong>
                    <span className="badge badge-blue">{d.doc_type} · v{d.doc_version}</span>
                  </div>
                  <div style={{ fontSize: "0.86rem", marginTop: 4, textAlign: "left", color: active ? "#0f172a" : "#334155" }}>
                    {d.title}
                  </div>
                  <div style={{ fontSize: "0.78rem", color: "var(--ink-600)", marginTop: 4, textAlign: "left" }}>
                    {d.word_count.toLocaleString("vi-VN")} từ
                  </div>
                </button>
              );
            })}
          </div>
        </aside>

        <article className="card doc-reader-panel">
          {error && <div className="alert alert-error">{error}</div>}
          {loadingDoc && <div style={{ padding: 24, color: "#64748b" }}>Đang tải toàn văn tài liệu...</div>}
          {!loadingDoc && selected && (
            <>
              <div className="doc-reader-header">
                <div>
                  <div style={{ display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center", marginBottom: 6 }}>
                    <span className="badge badge-blue">{selected.doc_code} · v{selected.doc_version}</span>
                    <span className="badge badge-green">ACTIVE</span>
                    <span className="badge badge-gray"><ShieldCheck size={12} style={{ marginRight: 3 }} /> PUBLIC</span>
                    <span style={{ fontSize: "0.78rem", color: "#64748b" }}>
                      {selected.word_count.toLocaleString("vi-VN")} từ · {selected.char_count.toLocaleString("vi-VN")} ký tự
                    </span>
                  </div>
                  <div style={{ fontSize: "0.82rem", color: "#64748b" }}>
                    <FileText size={13} style={{ verticalAlign: "middle", marginRight: 4 }} />
                    Phạm vi áp dụng: <strong>{selected.applies_to || "Công khai khách hàng"}</strong>
                  </div>
                </div>
                <button type="button" className="btn btn-outline btn-sm no-print" onClick={() => window.print()}>
                  <Printer size={14} /> In / Lưu PDF
                </button>
              </div>

              <MarkdownViewer content={selected.content_md} />
            </>
          )}
        </article>
      </div>
    </div>
  );
};
