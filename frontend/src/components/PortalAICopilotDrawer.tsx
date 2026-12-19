import React, { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  Bot,
  CheckCircle2,
  ChevronDown,
  FileSearch,
  GitCompare,
  Layers,
  Send,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  Workflow,
  X,
} from "lucide-react";
import { aiApiFetch, formatDateTimeVn, formatVnd, newIdempotencyKey } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { MarkdownViewer } from "./MarkdownViewer";

type DrawerTab = "OKA" | "SRI" | "IDP" | "PAD" | "WAA" | "MAA";

interface Props {
  open: boolean;
  onClose: () => void;
}

export const PortalAICopilotDrawer: React.FC<Props> = ({ open, onClose }) => {
  const { user, hasAnyRole } = useAuth();
  const navigate = useNavigate();

  const roles = user?.roles || [];
  const isSingleAdm = roles.length === 1 && roles[0] === "ADM";
  const canSri = hasAnyRole(["SAL", "MGR"]);
  const canOps = hasAnyRole(["SAL", "DSP", "WHS", "FIN", "MGR"]) && !isSingleAdm;
  const canDiff = hasAnyRole(["MGR", "ADM"]);
  const canOwnClusters = hasAnyRole(["MGR"]);
  const canPad01 = hasAnyRole(["DSP", "SAL", "MGR"]);
  const canPad02 = hasAnyRole(["DSP", "MGR"]);
  const canPad03 = hasAnyRole(["SAL", "FIN", "MGR"]);
  const canPad04 = hasAnyRole(["WHS", "MGR"]);

  const availableTabs = useMemo(() => {
    const list: { id: DrawerTab; label: string }[] = [{ id: "OKA", label: "OKA Tri thức" }];
    if (canSri) list.push({ id: "SRI", label: "SRI Tiếp nhận" });
    if (canOps) {
      list.push({ id: "IDP", label: "IDP Chứng từ" });
      list.push({ id: "PAD", label: "PAD Dự báo" });
      list.push({ id: "WAA", label: "WAA & HITL" });
      list.push({ id: "MAA", label: "MAA Phân tích" });
    }
    return list;
  }, [canSri, canOps]);

  const [tab, setTab] = useState<DrawerTab>("OKA");
  const [aiOnline, setAiOnline] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [errMsg, setErrMsg] = useState<string | null>(null);
  const [infoMsg, setInfoMsg] = useState<string | null>(null);
  const [lastTraceId, setLastTraceId] = useState<string | null>(null);
  const [lastUseCase, setLastUseCase] = useState<string>("OKA-01");
  const [lastMeta, setLastMeta] = useState<any>(null);
  const [fbDone, setFbDone] = useState<string | null>(null);

  // OKA state
  const [okaQuery, setOkaQuery] = useState("");
  const [okaOut, setOkaOut] = useState<any>(null);
  const [tplSit, setTplSit] = useState("");
  const [tplOut, setTplOut] = useState<any>(null);
  const [diffCode, setDiffCode] = useState("POL-TRN-001");
  const [diffOut, setDiffOut] = useState<any>(null);
  const [ctxEntityType, setCtxEntityType] = useState("ORDER");
  const [ctxEntityId, setCtxEntityId] = useState("");
  const [ctxOut, setCtxOut] = useState<any>(null);

  // SRI state
  const [sriText, setSriText] = useState("");
  const [sriOut, setSriOut] = useState<any>(null);

  // IDP state
  const [idpFile, setIdpFile] = useState<File | null>(null);
  const [idpText, setIdpText] = useState("");
  const [idpOut, setIdpOut] = useState<any>(null);
  const [idpEditOrder, setIdpEditOrder] = useState("");
  const [idpEditDate, setIdpEditDate] = useState("");
  const [idpEditQty, setIdpEditQty] = useState("");
  const [idpEditAmt, setIdpEditAmt] = useState("");
  const [idpEditNotes, setIdpEditNotes] = useState("");
  const [idpRevOut, setIdpRevOut] = useState<any>(null);
  const [chkOrder, setChkOrder] = useState("");
  const [chkSvc, setChkSvc] = useState("TRANSPORT");
  const [chkStatus, setChkStatus] = useState("IN_TRANSIT");
  const [chkDocs, setChkDocs] = useState("");
  const [chkOut, setChkOut] = useState<any>(null);
  const [snapQty, setSnapQty] = useState("");
  const [snapAmt, setSnapAmt] = useState("");
  const [crossOut, setCrossOut] = useState<any>(null);
  const [sumText, setSumText] = useState("");
  const [sumOut, setSumOut] = useState<any>(null);

  // PAD state
  const [pad01Veh, setPad01Veh] = useState("TRUCK_2T");
  const [pad01Gap, setPad01Gap] = useState("");
  const [pad01Hour, setPad01Hour] = useState("");
  const [pad01Cap, setPad01Cap] = useState("");
  const [pad02Veh, setPad02Veh] = useState("TRUCK_2T");
  const [pad02Lag1, setPad02Lag1] = useState("");
  const [pad02Horizon, setPad02Horizon] = useState("");
  const [pad03Amt, setPad03Amt] = useState("");
  const [pad03DueDays, setPad03DueDays] = useState("");
  const [pad03PriorOd, setPad03PriorOd] = useState("");
  const [pad04Before, setPad04Before] = useState("");
  const [pad04Delta, setPad04Delta] = useState("");
  const [pad04Vr, setPad04Vr] = useState("");
  const [padOut, setPadOut] = useState<any>(null);
  const [padScanOut, setPadScanOut] = useState<any>(null);
  const [dismissAlertId, setDismissAlertId] = useState<string | null>(null);
  const [dismissReason, setDismissReason] = useState("");

  // WAA state
  const [waaCode, setWaaCode] = useState("WAA-04");
  const [waaText, setWaaText] = useState("");
  const [waaOrderCode, setWaaOrderCode] = useState("");
  const [waaCurStatus, setWaaCurStatus] = useState("IN_TRANSIT");
  const [waaOut, setWaaOut] = useState<any>(null);
  const [pendingList, setPendingList] = useState<any[]>([]);
  const [showAllPending, setShowAllPending] = useState(false);
  const [editPaId, setEditPaId] = useState<string | null>(null);
  const [editReason, setEditReason] = useState("");

  // MAA state
  const [nlqText, setNlqText] = useState("");
  const [nlqOut, setNlqOut] = useState<any>(null);
  const [briefOut, setBriefOut] = useState<any>(null);
  const [clusterOut, setClusterOut] = useState<any>(null);
  const [cmpPrevOrders, setCmpPrevOrders] = useState("18");
  const [cmpCurrOrders, setCmpCurrOrders] = useState("24");
  const [cmpPrevOverdue, setCmpPrevOverdue] = useState("4");
  const [cmpCurrOverdue, setCmpCurrOverdue] = useState("2");
  const [cmpOut, setCmpOut] = useState<any>(null);
  const [ownerEditKey, setOwnerEditKey] = useState<string | null>(null);
  const [ownerEditLabel, setOwnerEditLabel] = useState("");

  const checkHealth = async () => {
    try {
      await aiApiFetch("/ai/v1/health");
      setAiOnline(true);
    } catch {
      setAiOnline(false);
    }
  };

  useEffect(() => {
    if (!open) return;
    checkHealth();
    if (canOps) {
      aiApiFetch("/ai/v1/pending-actions")
        .then((r) => setPendingList(r.items || []))
        .catch(() => {});
    }
  }, [open, canOps]);

  if (!open) return null;

  const wrapCall = async (useCase: string, fn: () => Promise<any>, onSuccess: (data: any) => void) => {
    setBusy(true);
    setErrMsg(null);
    setInfoMsg(null);
    setFbDone(null);
    try {
      const data = await fn();
      setAiOnline(true);
      onSuccess(data);
      setLastUseCase(useCase);
      setLastTraceId(data?.trace_id || null);
      setLastMeta({
        latency_ms: data?.latency_ms,
        terminal_state: data?.terminal_state || data?.route || "OK",
        used_live_llm: data?.used_live_llm ?? false,
      });
    } catch (e: any) {
      if (e?.status === undefined || e?.status === 502 || e?.status === 504) {
        setAiOnline(false);
        setErrMsg("Dịch vụ AI (:8001) hiện chưa khởi động — toàn bộ quy trình Stage 1 Web vẫn hoạt động bình thường.");
      } else {
        setErrMsg(e.message || "Không thể xử lý yêu cầu AI.");
      }
    } finally {
      setBusy(false);
    }
  };

  const sendFeedback = async (decision: "ACCEPT" | "EDIT" | "REJECT") => {
    if (!lastTraceId) return;
    try {
      await aiApiFetch("/ai/v1/feedback", {
        method: "POST",
        body: { trace_id: lastTraceId, use_case: lastUseCase, decision },
      });
      setFbDone(`Đã ghi nhận đánh giá ${decision} cho ${lastTraceId}.`);
    } catch (e: any) {
      setErrMsg(e.message || "Không gửi được phản hồi.");
    }
  };

  const handlePendingDecision = async (actionId: string, decision: "APPROVE" | "REJECT" | "EDIT", customReason?: string) => {
    setBusy(true);
    setErrMsg(null);
    try {
      await aiApiFetch(`/ai/v1/pending-actions/${actionId}/decision`, {
        method: "POST",
        body: { decision, reason: customReason || `Xác nhận trên Trợ lý AI bởi ${user?.username}` },
      });
      const r = await aiApiFetch("/ai/v1/pending-actions");
      setPendingList(r.items || []);
      setEditPaId(null);
      setEditReason("");
      setInfoMsg(`Đã ghi nhận quyết định ${decision} cho ${actionId} (vẫn yêu cầu thao tác chính thức trên Web theo BR).`);
    } catch (e: any) {
      setErrMsg(e.message);
    } finally {
      setBusy(false);
    }
  };

  const canActOnPending = (pa: any): boolean => {
    if (pa.status !== "PENDING") return false;
    if (pa.created_by && user?.username && pa.created_by === user.username) return false;
    const reqRoles: string[] = pa.approver_roles || [];
    return reqRoles.some((r) => roles.includes(r));
  };

  const jumpToDoc = (webUrl: string, docCode?: string) => {
    if (webUrl && webUrl.includes("code=")) {
      navigate(webUrl);
      onClose();
    } else if (docCode) {
      navigate(`/portal/documents?code=${encodeURIComponent(docCode)}`);
      onClose();
    } else if (webUrl) {
      navigate(webUrl);
      onClose();
    }
  };

  return (
    <div className="ai-drawer-backdrop no-print" role="dialog" aria-label="Trợ lý Vận hành AI Stage 2">
      <div className="ai-drawer-panel">
        <div className="ai-drawer-head">
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              <Bot size={20} color="var(--p-accent)" />
              <h2 style={{ margin: 0, fontSize: "1.22rem", fontFamily: "var(--font-display)" }}>
                Trợ lý Vận hành AI (Stage 2)
              </h2>
              <span className={`badge ${aiOnline ? "badge-green" : aiOnline === false ? "badge-amber" : "badge-gray"}`}>
                {aiOnline ? "AI :8001 ONLINE" : aiOnline === false ? "AI :8001 OFFLINE" : "ĐANG KIỂM TRA"}
              </span>
            </div>
            <div className="mono" style={{ fontSize: "0.75rem", color: "var(--p-muted)", marginTop: 4 }}>
              RBAC: {roles.join(", ")} · Human-in-the-Loop · Decoupled HTTP Service
            </div>
          </div>
          <button type="button" className="btn btn-outline btn-sm" onClick={onClose} aria-label="Đóng Trợ lý AI">
            <X size={16} /> Đóng
          </button>
        </div>

        <div className="ai-drawer-tabs">
          {availableTabs.map((t) => (
            <button
              key={t.id}
              type="button"
              className={`ai-tab-btn ${tab === t.id ? "active" : ""}`}
              onClick={() => {
                setTab(t.id);
                setErrMsg(null);
                setInfoMsg(null);
              }}
            >
              {t.label}
            </button>
          ))}
        </div>

        <div className="ai-drawer-body">
          {aiOnline === false && (
            <div className="alert alert-warning" style={{ fontSize: "0.84rem" }}>
              <AlertTriangle size={15} style={{ verticalAlign: "text-bottom", marginRight: 6 }} />
              Dịch vụ AI (<code>:8001</code>) đang tắt hoặc tạm gián đoạn. Mọi chức năng Stage 1 Web trên <code>:8000</code> vẫn hoạt động bình thường.
            </div>
          )}
          {errMsg && <div className="alert alert-error" style={{ fontSize: "0.85rem" }}>{errMsg}</div>}
          {infoMsg && <div className="alert alert-success" style={{ fontSize: "0.85rem" }}>{infoMsg}</div>}

          {/* ---------------- OKA TAB ---------------- */}
          {tab === "OKA" && (
            <div className="ai-section-stack">
              <div className="ai-box">
                <label className="form-label">Hỏi đáp quy định ACTIVE &amp; Trợ lý AI (OKA-01)</label>
                <div style={{ display: "flex", gap: 8 }}>
                  <input
                    className="form-control"
                    value={okaQuery}
                    onChange={(e) => setOkaQuery(e.target.value)}
                    placeholder="Nhập câu hỏi SOP/POL/BR hoặc thống kê..."
                  />
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    disabled={busy}
                    onClick={() =>
                      wrapCall("OKA-01", () => aiApiFetch("/ai/v1/copilot", { method: "POST", body: { query: okaQuery } }), setOkaOut)
                    }
                  >
                    <Send size={14} /> Hỏi
                  </button>
                </div>
                {okaOut && (
                  <div className="ai-result-card">
                    <div className="mono" style={{ fontSize: "0.74rem", color: "var(--p-muted)", marginBottom: 6 }}>
                      Route: {okaOut.route} · State: {okaOut.terminal_state}
                    </div>
                    {okaOut.superseded_warning && <div className="alert alert-warning">{okaOut.superseded_warning}</div>}
                    <div style={{ fontSize: "0.88rem", lineHeight: 1.5 }}>
                      <MarkdownViewer content={okaOut.answer_vi} />
                    </div>
                    {okaOut.source_jumps?.length > 0 && (
                      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 10 }}>
                        {okaOut.source_jumps.map((s: any) => (
                          <button
                            key={s.citation_label}
                            type="button"
                            className="btn btn-outline btn-sm"
                            onClick={() => jumpToDoc(s.web_url, s.doc_code)}
                          >
                            {s.citation_label} → Mở tài liệu
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>

              <div className="ai-box">
                <label className="form-label">Gợi ý biểu mẫu theo tình huống (OKA-02)</label>
                <div style={{ display: "flex", gap: 8 }}>
                  <input
                    className="form-control"
                    value={tplSit}
                    onChange={(e) => setTplSit(e.target.value)}
                    placeholder="VD: Lập biên bản sự cố vận tải giao trễ"
                  />
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    disabled={busy}
                    onClick={() =>
                      wrapCall("OKA-02", () => aiApiFetch("/ai/v1/oka/templates", { method: "POST", body: { situation: tplSit } }), setTplOut)
                    }
                  >
                    Gợi ý mẫu
                  </button>
                </div>
                {tplOut && tplOut.abstained && (
                  <div className="alert alert-warning" style={{ marginTop: 8, fontSize: "0.82rem" }}>
                    Tình huống nằm ngoài danh mục biểu mẫu vận hành SmartLogi nên không gợi ý mẫu.
                  </div>
                )}
                {tplOut?.recommendations?.map((r: any) => (
                  <div key={r.doc_code} className="ai-result-card" style={{ marginTop: 8 }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                      <strong>{r.doc_code} (v{r.doc_version}) — {r.title}</strong>
                      <button type="button" className="btn btn-outline btn-sm" onClick={() => jumpToDoc(r.web_url, r.doc_code)}>Mở</button>
                    </div>
                    <div style={{ fontSize: "0.8rem", color: "var(--p-muted)", marginTop: 4 }}>
                      <div><strong>Hệ thống điền:</strong> {r.system_fields?.join("; ")}</div>
                      <div><strong>Nhân sự nhập:</strong> {r.user_input_fields?.join("; ")}</div>
                      {r.approval_fields?.length > 0 && (
                        <div><strong>Phê duyệt/Thẩm quyền:</strong> {r.approval_fields.join("; ")}</div>
                      )}
                    </div>
                  </div>
                ))}
              </div>

              {canOps && (
                <div className="ai-box">
                  <label className="form-label">Cố vấn ngữ cảnh bản ghi live (OKA-04)</label>
                  <div style={{ display: "flex", gap: 8 }}>
                    <select className="form-control" style={{ maxWidth: 120 }} value={ctxEntityType} onChange={(e) => setCtxEntityType(e.target.value)}>
                      <option value="ORDER">ORDER</option>
                      <option value="TRIP">TRIP</option>
                      <option value="LOT">LOT</option>
                    </select>
                    <input className="form-control" style={{ maxWidth: 100 }} value={ctxEntityId} onChange={(e) => setCtxEntityId(e.target.value)} placeholder="ID" />
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      disabled={busy}
                      onClick={() =>
                        wrapCall(
                          "OKA-04",
                          () => aiApiFetch("/ai/v1/oka/context-advise", { method: "POST", body: { entity_type: ctxEntityType, entity_id: Number(ctxEntityId) || 1 } }),
                          setCtxOut
                        )
                      }
                    >
                      Kiểm tra trạng thái thực
                    </button>
                  </div>
                  {ctxOut && (
                    <div className="ai-result-card">
                      <strong>{ctxOut.entity_code} · Trạng thái: {ctxOut.live_status}</strong>
                      <ul style={{ margin: "6px 0 0", paddingLeft: 18, fontSize: "0.84rem" }}>
                        {(ctxOut.hard_system_rules || []).map((r: any, idx: number) => (
                          <li key={idx}>
                            <code>{r.rule}</code>: {r.text}{" "}
                            {r.action_url && (
                              <button
                                type="button"
                                className="btn btn-outline btn-sm"
                                style={{ padding: "1px 6px", fontSize: "0.72rem", marginLeft: 4 }}
                                onClick={() => { navigate(r.action_url); onClose(); }}
                              >
                                Mở màn hình
                              </button>
                            )}
                          </li>
                        ))}
                      </ul>
                      {ctxOut.sop_guidelines?.length > 0 && (
                        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 8 }}>
                          {ctxOut.sop_guidelines.map((s: any) => (
                            <button
                              key={s.citation_label}
                              type="button"
                              className="btn btn-outline btn-sm"
                              onClick={() => jumpToDoc(s.web_url, s.doc_code)}
                            >
                              {s.citation_label} → Mở SOP
                            </button>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}

              {canDiff && (
                <div className="ai-box">
                  <label className="form-label"><GitCompare size={14} /> So sánh phiên bản Policy/SOP (OKA-03)</label>
                  <div style={{ display: "flex", gap: 8 }}>
                    <select className="form-control" value={diffCode} onChange={(e) => setDiffCode(e.target.value)}>
                      <option value="POL-TRN-001">POL-TRN-001 (v1.0 vs v2.0)</option>
                      <option value="POL-COM-003">POL-COM-003 (v1.0 vs v1.1)</option>
                      <option value="SOP-WHS-001">SOP-WHS-001 (v1.0 vs v1.1)</option>
                      <option value="SOP-ADM-001">SOP-ADM-001 (v1.0 vs v1.1)</option>
                    </select>
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      disabled={busy}
                      onClick={() =>
                        wrapCall("OKA-03", () => aiApiFetch("/ai/v1/oka/version-diff", { method: "POST", body: { doc_code: diffCode } }), setDiffOut)
                      }
                    >
                      Đối chiếu
                    </button>
                  </div>
                  {diffOut && (
                    <div className="ai-result-card" style={{ fontSize: "0.82rem" }}>
                      <strong>{diffOut.doc_code}: v{diffOut.version_a} → v{diffOut.version_b}</strong>
                      <div>Thêm: {diffOut.added_lines?.length || 0} dòng · Bỏ: {diffOut.removed_lines?.length || 0} dòng</div>
                      <div>Mã SRS/Rule ảnh hưởng: {(diffOut.impact_draft?.srs_and_rule_refs || []).join(", ")}</div>
                      {((diffOut.added_lines_clean || diffOut.added_lines)?.length > 0 || (diffOut.removed_lines_clean || diffOut.removed_lines)?.length > 0) && (
                        <div className="mono" style={{ marginTop: 6, maxHeight: 150, overflowY: "auto", background: "var(--p-bg-subtle, #f6f5f2)", padding: 8, borderRadius: 6, fontSize: "0.74rem" }}>
                          {(diffOut.removed_lines_clean || diffOut.removed_lines || []).slice(0, 6).map((ln: string, i: number) => (
                            <div key={`rem-${i}`} style={{ color: "#991b1b" }}>- {ln}</div>
                          ))}
                          {(diffOut.added_lines_clean || diffOut.added_lines || []).slice(0, 8).map((ln: string, i: number) => (
                            <div key={`add-${i}`} style={{ color: "var(--ok-ink, #156644)" }}>+ {ln}</div>
                          ))}
                        </div>
                      )}
                      {diffOut.impact_draft?.impact_items?.length > 0 && (
                        <div style={{ marginTop: 8 }}>
                          <strong>Rà soát từng mục tác động (Chấp nhận / Loại bỏ):</strong>
                          <div style={{ display: "flex", flexDirection: "column", gap: 6, marginTop: 4 }}>
                            {diffOut.impact_draft.impact_items.slice(0, 8).map((it: any) => (
                              <div key={it.item_id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8, padding: "4px 6px", background: "var(--p-card)", border: "1px solid var(--line)" }}>
                                <div style={{ fontSize: "0.76rem" }}>
                                  <code>{it.label}</code> — {it.detail}{" "}
                                  <span className={`badge ${it.decision === "ACCEPTED" ? "badge-green" : it.decision === "REJECTED" ? "badge-red" : "badge-gray"}`}>
                                    {it.decision || "PENDING"}
                                  </span>
                                </div>
                                <div style={{ display: "flex", gap: 4 }}>
                                  <button
                                    type="button"
                                    className="btn btn-outline btn-sm"
                                    style={{ padding: "1px 6px", fontSize: "0.7rem" }}
                                    disabled={busy}
                                    onClick={() =>
                                      wrapCall(
                                        "OKA-03",
                                        async () => {
                                          await aiApiFetch("/ai/v1/oka/version-diff/decision", {
                                            method: "POST",
                                            body: {
                                              doc_code: diffOut.doc_code,
                                              version_a: diffOut.version_a,
                                              version_b: diffOut.version_b,
                                              item_id: it.item_id,
                                              decision: "ACCEPTED",
                                            },
                                          });
                                          return await aiApiFetch("/ai/v1/oka/version-diff", { method: "POST", body: { doc_code: diffOut.doc_code } });
                                        },
                                        setDiffOut
                                      )
                                    }
                                  >
                                    Chấp nhận
                                  </button>
                                  <button
                                    type="button"
                                    className="btn btn-outline btn-sm"
                                    style={{ padding: "1px 6px", fontSize: "0.7rem" }}
                                    disabled={busy}
                                    onClick={() =>
                                      wrapCall(
                                        "OKA-03",
                                        async () => {
                                          await aiApiFetch("/ai/v1/oka/version-diff/decision", {
                                            method: "POST",
                                            body: {
                                              doc_code: diffOut.doc_code,
                                              version_a: diffOut.version_a,
                                              version_b: diffOut.version_b,
                                              item_id: it.item_id,
                                              decision: "REJECTED",
                                            },
                                          });
                                          return await aiApiFetch("/ai/v1/oka/version-diff", { method: "POST", body: { doc_code: diffOut.doc_code } });
                                        },
                                        setDiffOut
                                      )
                                    }
                                  >
                                    Loại bỏ
                                  </button>
                                </div>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* ---------------- SRI TAB ---------------- */}
          {tab === "SRI" && canSri && (
            <div className="ai-section-stack">
              <div className="ai-box">
                <label className="form-label">Chuẩn hóa yêu cầu, Top-5 khách trùng &amp; câu hỏi làm rõ (SRI-01..05)</label>
                <textarea
                  className="form-control"
                  rows={3}
                  value={sriText}
                  onChange={(e) => setSriText(e.target.value)}
                  placeholder="Dán tin nhắn/yêu cầu khách hàng (xem mẫu trong demo/01_COPY_PASTE_DEMO.md)..."
                />
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  style={{ marginTop: 8 }}
                  disabled={busy}
                  onClick={() =>
                    wrapCall("SRI-01..05", () => aiApiFetch("/ai/v1/sri/process", { method: "POST", body: { raw_text: sriText } }), setSriOut)
                  }
                >
                  <Sparkles size={14} /> Phân tích &amp; So trùng
                </button>
              </div>
              {sriOut && (
                <div className="ai-result-card" style={{ fontSize: "0.84rem" }}>
                  <div><strong>Dịch vụ:</strong> <span className="badge badge-blue">{sriOut.service_type}</span> · <strong>Ưu tiên:</strong> {sriOut.classification?.priority}</div>
                  {sriOut.normalization && (
                    <div style={{ marginTop: 8, padding: 8, background: "var(--p-card)", border: "1px solid var(--line)" }}>
                      <strong>Chuẩn hóa Trước / Sau (SRI-01 · Không ghi đè bản gốc):</strong>
                      <div style={{ fontSize: "0.78rem", marginTop: 4 }}>
                        <div><span style={{ color: "var(--p-muted)" }}>Bản gốc:</span> {sriOut.normalization.raw_text}</div>
                        <div><span style={{ color: "var(--ok-ink)" }}>Sau chuẩn hóa:</span> {sriOut.normalization.normalized_text}</div>
                      </div>
                      {(sriOut.normalization.diffs || []).length > 0 && (
                        <table className="data-table" style={{ marginTop: 6, fontSize: "0.76rem" }}>
                          <thead><tr><th>Loại</th><th>Trước</th><th>Sau</th></tr></thead>
                          <tbody>
                            {sriOut.normalization.diffs.map((d: any, idx: number) => (
                              <tr key={idx}>
                                <td><code>{d.type}</code></td>
                                <td>{d.original}</td>
                                <td><strong>{d.normalized}</strong></td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      )}
                    </div>
                  )}
                  {sriOut.validation_conflicts?.length > 0 && (
                    <div className="alert alert-warning" style={{ marginTop: 8 }}>{sriOut.validation_conflicts.join("; ")}</div>
                  )}
                  <div style={{ marginTop: 8 }}><strong>Trường trích xuất:</strong></div>
                  <ul style={{ margin: "4px 0", paddingLeft: 18 }}>
                    {(sriOut.extracted_fields || []).map((f: any, idx: number) => (
                      <li key={idx}><code>{f.field}</code>: <strong>{String(f.value ?? f.raw_candidate)}</strong> ({Math.round(f.confidence * 100)}%)</li>
                    ))}
                  </ul>
                  <div style={{ marginTop: 8 }}><strong>Top-5 ứng viên trùng (không tự gộp):</strong></div>
                  <ul style={{ margin: "4px 0", paddingLeft: 18 }}>
                    {(sriOut.duplicates?.matches || []).length === 0 && <li>Không phát hiện trùng sát ngưỡng.</li>}
                    {(sriOut.duplicates?.matches || []).map((m: any) => (
                      <li key={m.code}>
                        {m.code} — {m.name} ({m.phone}) · Điểm {m.similarity_score !== undefined ? `${Math.round(m.similarity_score * 100)}%` : (m.score ?? "N/A")}
                      </li>
                    ))}
                  </ul>
                  {sriOut.handoff_summary && (
                    <div style={{ marginTop: 8, padding: 8, background: "var(--p-card)", border: "1px solid var(--line)" }}>
                      <strong>Tóm tắt bàn giao SAL (3–5 dòng · {sriOut.handoff_summary.request_code}):</strong>
                      <ul style={{ margin: "4px 0", paddingLeft: 18, fontSize: "0.78rem" }}>
                        <li>Dịch vụ đề xuất: <strong>{sriOut.handoff_summary.service_type}</strong> · Ưu tiên: <strong>{sriOut.handoff_summary.priority}</strong></li>
                        <li>Lịch tham chiếu: {sriOut.handoff_summary.deadline_reference}</li>
                        <li>Mục thiếu/mâu thuẫn: {(sriOut.handoff_summary.missing_or_unclear || []).join("; ") || "Đủ trường cơ bản"}</li>
                        <li>Chế độ an toàn: Nháp SAL chỉnh sửa được (chặn tự gửi)</li>
                      </ul>
                    </div>
                  )}
                  {sriOut.clarification_questions?.length > 0 && (
                    <div style={{ marginTop: 8 }}>
                      <strong>Câu hỏi đề xuất SAL hỏi thêm:</strong>
                      <ul style={{ margin: "4px 0", paddingLeft: 18 }}>
                        {sriOut.clarification_questions.map((q: string, i: number) => <li key={i}>{q}</li>)}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* ---------------- IDP TAB ---------------- */}
          {tab === "IDP" && canOps && (
            <div className="ai-section-stack">
              <div className="ai-box">
                <label className="form-label"><FileSearch size={14} /> Tải tệp PDF/Ảnh hoặc dán văn bản chứng từ (IDP-01..02)</label>
                <input type="file" accept=".pdf,.png,.jpg,.jpeg" className="form-control" style={{ marginBottom: 8 }} onChange={(e) => setIdpFile(e.target.files?.[0] || null)} />
                <textarea
                  className="form-control"
                  rows={3}
                  value={idpText}
                  onChange={(e) => setIdpText(e.target.value)}
                  placeholder="Hoặc dán văn bản chứng từ tại đây nếu không tải tệp PDF/Ảnh..."
                />
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  style={{ marginTop: 8 }}
                  disabled={busy}
                  onClick={() =>
                    wrapCall(
                      "IDP-01",
                      () => {
                        if (idpFile) {
                          const fd = new FormData();
                          fd.append("file", idpFile);
                          return aiApiFetch("/ai/v1/idp/extract", { method: "POST", body: fd, isFormData: true });
                        }
                        return aiApiFetch("/ai/v1/idp/extract", { method: "POST", body: { filename: "paste.txt", ocr_text_override: idpText } });
                      },
                      (data: any) => {
                        setIdpOut(data);
                        setIdpEditOrder(String(data?.fields?.order_code?.value ?? data?.fields?.order_code?.raw_candidate ?? ""));
                        setIdpEditDate(String(data?.fields?.date?.value ?? data?.fields?.date?.raw_candidate ?? ""));
                        setIdpEditQty(String(data?.fields?.quantity?.value ?? data?.fields?.quantity?.raw_candidate ?? ""));
                        setIdpEditAmt(String(data?.fields?.amount_vnd?.value ?? data?.fields?.amount_vnd?.raw_candidate ?? ""));
                        setIdpEditNotes("");
                        setIdpRevOut(null);
                      }
                    )
                  }
                >
                  Trích xuất chứng từ
                </button>
                {idpOut && (
                  <div className="ai-result-card" style={{ fontSize: "0.84rem" }}>
                    <div><strong>Loại chứng từ:</strong> {idpOut.doc_type} ({Math.round((idpOut.doc_type_confidence || 0) * 100)}%)</div>
                    <div>
                      Mã đơn: <code>{idpOut.fields?.order_code?.value || "—"}</code> · Ngày: <code>{idpOut.fields?.date?.value || "—"}</code> · SL:{" "}
                      <strong>{idpOut.fields?.quantity?.value ?? "—"} {idpOut.fields?.unit?.value || ""}</strong> · Số tiền: <strong>{formatVnd(idpOut.fields?.amount_vnd?.value)}</strong>
                    </div>
                    {idpOut.requires_human_review && (
                      <div style={{ fontSize: "0.78rem", color: "var(--p-muted)", marginTop: 4 }}>
                        Cần nhân sự duyệt · Trường thiếu/độ tin cậy thấp: {(idpOut.low_confidence_fields || []).join(", ") || "Không"}
                      </div>
                    )}

                    {/* Side-by-side Source vs Human Correction */}
                    <div className="grid-2" style={{ gap: 8, marginTop: 10, padding: 8, background: "var(--p-card)", border: "1px solid var(--line)" }}>
                      <div>
                        <span className="mini-field-label">Văn bản nguồn trích xuất (Bản gốc AI)</span>
                        <pre className="mono" style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: "0.72rem", maxHeight: 145, overflowY: "auto", background: "var(--p-surface)", padding: 6, border: "1px solid var(--line)" }}>
                          {idpOut.source_text_excerpt || "(Trống — cần review ảnh gốc)"}
                        </pre>
                      </div>
                      <div>
                        <span className="mini-field-label">Hiệu chỉnh trực tiếp (Lưu tách biệt bản AI gốc)</span>
                        <div className="grid-2" style={{ gap: 4 }}>
                          <input className="form-control" value={idpEditOrder} onChange={(e) => setIdpEditOrder(e.target.value)} placeholder="Mã đơn" aria-label="Sửa mã đơn IDP" />
                          <input className="form-control" value={idpEditDate} onChange={(e) => setIdpEditDate(e.target.value)} placeholder="Ngày (YYYY-MM-DD)" aria-label="Sửa ngày IDP" />
                          <input className="form-control" value={idpEditQty} onChange={(e) => setIdpEditQty(e.target.value)} placeholder="Số lượng" aria-label="Sửa số lượng IDP" />
                          <input className="form-control" value={idpEditAmt} onChange={(e) => setIdpEditAmt(e.target.value)} placeholder="Số tiền VND" aria-label="Sửa số tiền IDP" />
                        </div>
                        <input className="form-control" style={{ marginTop: 4 }} value={idpEditNotes} onChange={(e) => setIdpEditNotes(e.target.value)} placeholder="Ghi chú sửa tay (tuỳ chọn)" />
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          style={{ marginTop: 6 }}
                          disabled={busy || !idpOut.trace_id}
                          onClick={() =>
                            wrapCall(
                              "IDP-01",
                              () =>
                                aiApiFetch("/ai/v1/idp/revisions", {
                                  method: "POST",
                                  body: {
                                    trace_id: idpOut.trace_id,
                                    filename: idpOut.filename || "document.txt",
                                    doc_type: idpOut.doc_type || "UNKNOWN",
                                    original_fields: idpOut.fields || {},
                                    corrected_fields: {
                                      order_code: idpEditOrder,
                                      date: idpEditDate,
                                      quantity: idpEditQty,
                                      amount_vnd: idpEditAmt,
                                    },
                                    notes: idpEditNotes || "Hiệu chỉnh nhân sự từ nguồn chứng từ",
                                  },
                                }),
                              setIdpRevOut
                            )
                          }
                        >
                          Lưu chỉnh sửa tách biệt
                        </button>
                        {idpRevOut && (
                          <div style={{ fontSize: "0.74rem", color: "var(--ok-ink)", marginTop: 4 }}>
                            Đã lưu bản chỉnh #{idpRevOut.revision_id} (giữ nguyên kết quả AI gốc).
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="grid-3" style={{ gap: 6, marginTop: 8 }}>
                      <input className="form-control" value={chkOrder} onChange={(e) => setChkOrder(e.target.value)} placeholder="Mã đơn đối chiếu" />
                      <input className="form-control" value={snapQty} onChange={(e) => setSnapQty(e.target.value)} placeholder="SL gốc" />
                      <input className="form-control" value={snapAmt} onChange={(e) => setSnapAmt(e.target.value)} placeholder="Tiền gốc VND" />
                    </div>
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      style={{ marginTop: 6 }}
                      disabled={busy}
                      onClick={() =>
                        wrapCall(
                          "IDP-02",
                          () =>
                            aiApiFetch("/ai/v1/idp/crosscheck", {
                              method: "POST",
                              body: {
                                extracted_doc: idpOut,
                                order_snapshot: {
                                  order_code: chkOrder,
                                  quantity: snapQty ? Number(snapQty) : undefined,
                                  amount_vnd: snapAmt ? Number(snapAmt) : undefined,
                                },
                              },
                            }),
                          setCrossOut
                        )
                      }
                    >
                      IDP-02 Đối chiếu sai lệch đơn
                    </button>
                    {crossOut && (
                      <div style={{ marginTop: 6, paddingTop: 6, borderTop: "1px solid var(--p-border)" }}>
                        <strong>Sẵn sàng xác nhận:</strong>{" "}
                        <span className={`badge ${crossOut.ready_to_confirm ? "badge-green" : "badge-red"}`}>
                          {crossOut.ready_to_confirm ? "KHỚP" : `CHẶN (${crossOut.blocking_errors?.length || 0} lỗi)`}
                        </span>
                        {(crossOut.blocking_errors || []).map((be: any, idx: number) => (
                          <div key={idx} style={{ fontSize: "0.78rem", color: "#991b1b" }}>
                            [{be.code}] <code>{be.field}</code>: chứng từ={String(be.doc_value)} vs đơn={String(be.order_value)}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>

              <div className="ai-box">
                <label className="form-label">Kiểm tra bộ chứng từ theo quy trình (IDP-03)</label>
                <div className="grid-3" style={{ gap: 8 }}>
                  <select className="form-control" value={chkSvc} onChange={(e) => setChkSvc(e.target.value)}>
                    <option value="TRANSPORT">TRANSPORT</option>
                    <option value="RENTAL">RENTAL</option>
                    <option value="WAREHOUSE">WAREHOUSE</option>
                  </select>
                  <select className="form-control" value={chkStatus} onChange={(e) => setChkStatus(e.target.value)}>
                    <option value="CONFIRMED">CONFIRMED</option>
                    <option value="IN_PROGRESS">IN_PROGRESS</option>
                    <option value="IN_TRANSIT">IN_TRANSIT</option>
                    <option value="DELIVERED">DELIVERED</option>
                    <option value="COMPLETED">COMPLETED</option>
                  </select>
                  <input className="form-control" value={chkOrder} onChange={(e) => setChkOrder(e.target.value)} placeholder="Mã đơn" />
                </div>
                <input className="form-control" style={{ marginTop: 8 }} value={chkDocs} onChange={(e) => setChkDocs(e.target.value)} placeholder="Mã chứng từ đã đính kèm, cách dấu phẩy" />
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  style={{ marginTop: 8 }}
                  disabled={busy}
                  onClick={() =>
                    wrapCall(
                      "IDP-03",
                      () =>
                        aiApiFetch("/ai/v1/idp/checklist", {
                          method: "POST",
                          body: {
                            service_type: chkSvc,
                            status: chkStatus,
                            order_code: chkOrder,
                            attached_docs: chkDocs.split(",").map((x) => x.trim()).filter(Boolean),
                          },
                        }),
                      setChkOut
                    )
                  }
                >
                  Kiểm tra thiếu hồ sơ
                </button>
                {chkOut && (
                  <div className="ai-result-card" style={{ fontSize: "0.84rem" }}>
                    <strong>Đủ điều kiện chốt bước:</strong> {chkOut.sufficient_for_review ? "ĐỦ" : "THIẾU"} · Thiếu:{" "}
                    <code>{(chkOut.missing_docs || chkOut.missing_items || []).join(", ") || "Không"}</code>
                    {chkOut.wrong_order_docs?.length > 0 && (
                      <div style={{ color: "#991b1b", fontSize: "0.78rem" }}>Sai mã đơn: {chkOut.wrong_order_docs.length} tài liệu</div>
                    )}
                    {chkOut.duplicate_docs?.length > 0 && (
                      <div style={{ color: "var(--p-muted)", fontSize: "0.78rem" }}>Trùng loại: {chkOut.duplicate_docs.length} tài liệu</div>
                    )}
                  </div>
                )}
              </div>

              <div className="ai-box">
                <label className="form-label">Tóm tắt sự cố / chứng từ bám số liệu gốc (IDP-04)</label>
                <textarea
                  className="form-control"
                  rows={2}
                  value={sumText}
                  onChange={(e) => setSumText(e.target.value)}
                  placeholder="Nhập nội dung biên bản sự cố/chứng từ cần tóm tắt..."
                />
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  style={{ marginTop: 8 }}
                  disabled={busy}
                  onClick={() => wrapCall("IDP-04", () => aiApiFetch("/ai/v1/idp/summarize", { method: "POST", body: { source_text: sumText, doc_code: chkOrder } }), setSumOut)}
                >
                  Tóm tắt sự cố (không quy kết lỗi)
                </button>
                {sumOut && (
                  <div className="ai-result-card" style={{ fontSize: "0.84rem" }}>
                    <div>{sumOut.summary_text}</div>
                    {sumOut.grounded_numbers?.length > 0 && (
                      <div style={{ fontSize: "0.78rem", color: "var(--p-muted)", marginTop: 4 }}>
                        Số liệu trích nguồn: {sumOut.grounded_numbers.map((g: any) => g.raw).join(", ")}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ---------------- PAD TAB ---------------- */}
          {tab === "PAD" && canOps && (
            <div className="ai-section-stack">
              <div className="ai-box">
                <label className="form-label"><Activity size={14} /> Tham số đầu vào &amp; Dự báo theo phân quyền vai trò (PAD-01..05)</label>

                {canPad01 && (
                  <div style={{ marginBottom: 10, paddingBottom: 8, borderBottom: "1px solid var(--p-border)" }}>
                    <div className="grid-4" style={{ gap: 6, marginBottom: 6 }}>
                      <div>
                        <label className="mini-field-label">Loại xe</label>
                        <select className="form-control" value={pad01Veh} onChange={(e) => setPad01Veh(e.target.value)} aria-label="Loại xe PAD-01">
                          <option value="VAN_1T">VAN_1T</option>
                          <option value="TRUCK_2T">TRUCK_2T</option>
                          <option value="TRUCK_5T">TRUCK_5T</option>
                        </select>
                      </div>
                      <div>
                        <label className="mini-field-label">Gap lịch (phút)</label>
                        <input className="form-control" type="number" value={pad01Gap} onChange={(e) => setPad01Gap(e.target.value)} placeholder="Gap (phút)" title="Khoảng đệm phút BR-09" />
                      </div>
                      <div>
                        <label className="mini-field-label">Giờ chạy (0–23)</label>
                        <input className="form-control" type="number" value={pad01Hour} onChange={(e) => setPad01Hour(e.target.value)} placeholder="Giờ chạy (0-23)" title="Giờ khởi hành dự kiến" />
                      </div>
                      <div>
                        <label className="mini-field-label">Tỷ lệ tải (0–1)</label>
                        <input className="form-control" type="number" step="0.05" value={pad01Cap} onChange={(e) => setPad01Cap(e.target.value)} placeholder="Tải ratio" title="Tỷ lệ tải trọng (0..1)" />
                      </div>
                    </div>
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      disabled={busy}
                      onClick={() =>
                        wrapCall(
                          "PAD-01",
                          () =>
                            aiApiFetch("/ai/v1/pad/delay-risk", {
                              method: "POST",
                              body: {
                                payload: {
                                  service_type: "TRANSPORT",
                                  vehicle_type: pad01Veh,
                                  estimated_distance_km: 140,
                                  weight_kg: 1800,
                                  capacity_utilization_ratio: Number(pad01Cap),
                                  next_booking_gap_minutes: Number(pad01Gap),
                                  planned_start_hour: Number(pad01Hour),
                                  is_peak_season: 1,
                                  customer_prior_late_rate: 0.35,
                                },
                              },
                            }),
                          setPadOut
                        )
                      }
                    >
                      PAD-01 Rủi ro trễ
                    </button>
                  </div>
                )}

                {canPad02 && (
                  <div style={{ marginBottom: 10, paddingBottom: 8, borderBottom: "1px solid var(--p-border)" }}>
                    <div className="grid-3" style={{ gap: 6, marginBottom: 6 }}>
                      <div>
                        <label className="mini-field-label">Loại xe dự báo</label>
                        <select className="form-control" value={pad02Veh} onChange={(e) => setPad02Veh(e.target.value)} aria-label="Loại xe PAD-02">
                          <option value="TRUCK_2T">TRUCK_2T</option>
                          <option value="VAN_1T">VAN_1T</option>
                          <option value="TRUCK_5T">TRUCK_5T</option>
                        </select>
                      </div>
                      <div>
                        <label className="mini-field-label">Nhu cầu tuần trước</label>
                        <input className="form-control" type="number" value={pad02Lag1} onChange={(e) => setPad02Lag1(e.target.value)} placeholder="Nhu cầu tuần trước" title="demand_lag_1" />
                      </div>
                      <div>
                        <label className="mini-field-label">Số tuần dự báo</label>
                        <input className="form-control" type="number" min="1" max="8" value={pad02Horizon} onChange={(e) => setPad02Horizon(e.target.value)} placeholder="Số tuần dự báo" title="horizon_weeks" />
                      </div>
                    </div>
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      disabled={busy}
                      onClick={() =>
                        wrapCall(
                          "PAD-02",
                          () =>
                            aiApiFetch("/ai/v1/pad/fleet-demand", {
                              method: "POST",
                              body: {
                                horizon_weeks: Number(pad02Horizon) || 1,
                                items: [
                                  { vehicle_type: pad02Veh, demand_lag_1: Number(pad02Lag1), demand_lag_2: Math.max(1, Number(pad02Lag1) - 1), rolling_mean_4: Number(pad02Lag1), month: 11, week_of_year: 48, is_peak_season: 1 },
                                ],
                              },
                            }),
                          setPadOut
                        )
                      }
                    >
                      PAD-02 Nhu cầu xe
                    </button>
                  </div>
                )}

                {canPad03 && (
                  <div style={{ marginBottom: 10, paddingBottom: 8, borderBottom: "1px solid var(--p-border)" }}>
                    <div className="grid-3" style={{ gap: 6, marginBottom: 6 }}>
                      <div>
                        <label className="mini-field-label">Giá trị đơn (VND)</label>
                        <input className="form-control" type="number" value={pad03Amt} onChange={(e) => setPad03Amt(e.target.value)} placeholder="Số tiền VND" title="quoted_total_vnd" />
                      </div>
                      <div>
                        <label className="mini-field-label">Hạn TT (ngày)</label>
                        <input className="form-control" type="number" value={pad03DueDays} onChange={(e) => setPad03DueDays(e.target.value)} placeholder="Hạn TT (ngày)" title="due_term_days" />
                      </div>
                      <div>
                        <label className="mini-field-label">Số lần quá hạn</label>
                        <input className="form-control" type="number" value={pad03PriorOd} onChange={(e) => setPad03PriorOd(e.target.value)} placeholder="Số lần quá hạn" title="customer_prior_overdue_count" />
                      </div>
                    </div>
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      disabled={busy}
                      onClick={() =>
                        wrapCall(
                          "PAD-03",
                          () =>
                            aiApiFetch("/ai/v1/pad/overdue-risk", {
                              method: "POST",
                              body: {
                                payload: {
                                  service_type: "TRANSPORT",
                                  customer_type: "COMPANY",
                                  customer_prior_orders: 6,
                                  customer_prior_overdue_count: Number(pad03PriorOd),
                                  quoted_total_vnd: Number(pad03Amt),
                                  due_term_days: Number(pad03DueDays),
                                  is_peak_season: 1,
                                },
                              },
                            }),
                          setPadOut
                        )
                      }
                    >
                      PAD-03 Quá hạn công nợ
                    </button>
                  </div>
                )}

                {canPad04 && (
                  <div style={{ marginBottom: 10, paddingBottom: 8, borderBottom: "1px solid var(--p-border)" }}>
                    <div className="grid-3" style={{ gap: 6, marginBottom: 6 }}>
                      <div>
                        <label className="mini-field-label">Tồn trước điều chỉnh</label>
                        <input className="form-control" type="number" value={pad04Before} onChange={(e) => setPad04Before(e.target.value)} placeholder="Tồn trước" title="stock_before" />
                      </div>
                      <div>
                        <label className="mini-field-label">Chênh lệch (+/-)</label>
                        <input className="form-control" type="number" value={pad04Delta} onChange={(e) => setPad04Delta(e.target.value)} placeholder="Chênh lệch (+/-)" title="quantity_delta" />
                      </div>
                      <div>
                        <label className="mini-field-label">Variance ratio</label>
                        <input className="form-control" type="number" step="0.01" value={pad04Vr} onChange={(e) => setPad04Vr(e.target.value)} placeholder="variance_ratio (trống=tự tính)" title="variance_ratio" />
                      </div>
                    </div>
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      disabled={busy}
                      onClick={() =>
                        wrapCall(
                          "PAD-04",
                          () =>
                            aiApiFetch("/ai/v1/pad/warehouse-anomaly", {
                              method: "POST",
                              body: {
                                payload: {
                                  stock_before: Number(pad04Before),
                                  quantity_delta: Number(pad04Delta),
                                  ...(pad04Vr.trim() !== "" ? { variance_ratio: Number(pad04Vr) } : {}),
                                },
                              },
                            }),
                          setPadOut
                        )
                      }
                    >
                      PAD-04 Bất thường kho
                    </button>
                  </div>
                )}

                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    disabled={busy}
                    onClick={() => wrapCall("PAD-05", () => aiApiFetch("/ai/v1/pad/composite-scan", { method: "POST" }), setPadScanOut)}
                  >
                    PAD-05 Quét Live toàn hệ thống
                  </button>
                </div>
                {padOut && (
                  <div className="ai-result-card" style={{ fontSize: "0.84rem" }}>
                    {padOut.risk_band && (
                      <div style={{ marginBottom: 8, display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                        <strong>Mức độ rủi ro:</strong>
                        <span className={`badge ${padOut.risk_band === "HIGH" ? "badge-red" : padOut.risk_band === "MEDIUM" ? "badge-amber" : "badge-green"}`}>
                          {padOut.risk_band} ({Math.round((padOut.probability ?? 0) * 100)}%)
                        </span>
                        {padOut.auto_dunning_blocked && <span className="badge badge-gray">Chặn đòi nợ tự động</span>}
                        {padOut.auto_reschedule_blocked && <span className="badge badge-gray">Chặn tự dời lịch</span>}
                      </div>
                    )}
                    {padOut.is_anomaly !== undefined && (
                      <div style={{ marginBottom: 8, display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                        <strong>Kiểm tra kho WHS-05:</strong>
                        <span className={`badge ${padOut.is_anomaly ? "badge-red" : "badge-green"}`}>
                          {padOut.is_anomaly ? "PHÁT HIỆN BẤT THƯỜNG" : "BÌNH THƯỜNG"}
                        </span>
                        {padOut.hard_rule_blocked && <span className="badge badge-red">BR-11 TỒN ÂM</span>}
                      </div>
                    )}
                    {padOut.forecasts?.length > 0 && (
                      <div style={{ marginBottom: 8 }}>
                        <strong>Dự báo nhu cầu ({padOut.horizon_weeks} tuần):</strong>
                        <ul style={{ margin: "4px 0", paddingLeft: 18 }}>
                          {padOut.forecasts.map((fc: any, idx: number) => (
                            <li key={idx}>
                              <code>{fc.vehicle_type}</code>: <strong>{fc.predicted_units} xe</strong> (khoảng {fc.interval_low}–{fc.interval_high})
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {(padOut.key_factors || padOut.contributing_factors || padOut.anomalous_fields)?.length > 0 && (
                      <div style={{ marginBottom: 6 }}>
                        <strong>Yếu tố trọng yếu:</strong>
                        <ul style={{ margin: "4px 0", paddingLeft: 18 }}>
                          {(padOut.key_factors || padOut.contributing_factors || padOut.anomalous_fields).map((f: string, i: number) => (
                            <li key={i}>{f}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                    {padOut.rag_policy_codes?.length > 0 && (
                      <div style={{ marginBottom: 6 }}>
                        <strong>Quy định viện dẫn:</strong> {padOut.rag_policy_codes.join(", ")}
                      </div>
                    )}
                    {padOut.recommendation && (
                      <div style={{ marginBottom: 6 }}>
                        <strong>Khuyến nghị:</strong> {padOut.recommendation}
                      </div>
                    )}
                    <details style={{ marginTop: 8 }}>
                      <summary style={{ cursor: "pointer", color: "var(--p-muted)", fontSize: "0.76rem" }}>Xem chi tiết dữ liệu thô (JSON)</summary>
                      <pre className="mono" style={{ fontSize: "0.74rem", overflowX: "auto", marginTop: 4 }}>
                        {JSON.stringify(padOut, null, 2)}
                      </pre>
                    </details>
                  </div>
                )}
                {padScanOut && (
                  <div className="ai-result-card" style={{ fontSize: "0.84rem" }}>
                    <strong>Quét {padScanOut.orders_scanned} đơn live:</strong> {padScanOut.active_alerts_count ?? padScanOut.alerts_count} cảnh báo đang mở ({padScanOut.alerts_count} tổng)
                    {(padScanOut.alerts || []).map((a: any) => (
                      <div key={a.alert_id} style={{ marginTop: 8, paddingTop: 6, borderTop: "1px solid var(--line)" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 6 }}>
                          <div>
                            <span className={`badge ${a.dismissed ? "badge-gray" : a.severity === "HIGH" ? "badge-red" : "badge-amber"}`}>
                              {a.dismissed ? a.dismiss_status || "DISMISSED" : a.severity}
                            </span>{" "}
                            <strong>{a.alert_type}</strong>: {a.detail}
                            {a.dismissed && a.dismiss_reason && (
                              <div style={{ fontSize: "0.74rem", color: "var(--p-muted)" }}>
                                Lý do bỏ qua ({a.dismissed_by}): {a.dismiss_reason}
                              </div>
                            )}
                          </div>
                          {!a.dismissed && a.can_dismiss_with_reason && canOwnClusters && (
                            <button
                              type="button"
                              className="btn btn-outline btn-sm"
                              style={{ fontSize: "0.7rem", padding: "2px 6px", whiteSpace: "nowrap" }}
                              onClick={() => {
                                setDismissAlertId(dismissAlertId === a.alert_id ? null : a.alert_id);
                                setDismissReason("");
                              }}
                            >
                              Đóng / Bỏ qua
                            </button>
                          )}
                        </div>
                        {dismissAlertId === a.alert_id && (
                          <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
                            <input
                              className="form-control"
                              value={dismissReason}
                              onChange={(e) => setDismissReason(e.target.value)}
                              placeholder="Nhập lý do xác nhận / bỏ qua cảnh báo..."
                            />
                            <button
                              type="button"
                              className="btn btn-primary btn-sm"
                              disabled={busy || dismissReason.trim().length < 3}
                              onClick={() =>
                                wrapCall(
                                  "PAD-05",
                                  async () => {
                                    await aiApiFetch(`/ai/v1/pad/alerts/${encodeURIComponent(a.alert_id)}/dismiss`, {
                                      method: "POST",
                                      body: { status: "DISMISSED", reason: dismissReason.trim() },
                                    });
                                    setDismissAlertId(null);
                                    setDismissReason("");
                                    return await aiApiFetch("/ai/v1/pad/composite-scan", { method: "POST" });
                                  },
                                  setPadScanOut
                                )
                              }
                            >
                              Lưu lý do
                            </button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* ---------------- WAA & HITL TAB ---------------- */}
          {tab === "WAA" && canOps && (
            <div className="ai-section-stack">
              <div className="ai-box">
                <label className="form-label"><Workflow size={14} /> Kích hoạt Workflow Agent (Luôn dừng tại Pending Action)</label>
                <div className="grid-3" style={{ gap: 8 }}>
                  <select className="form-control" value={waaCode} onChange={(e) => setWaaCode(e.target.value)}>
                    {canSri && <option value="WAA-01">WAA-01 Tiếp nhận</option>}
                    {hasAnyRole(["DSP", "SAL", "MGR"]) && <option value="WAA-02">WAA-02 Sự cố vận tải</option>}
                    <option value="WAA-03">WAA-03 Phân loại khiếu nại</option>
                    <option value="WAA-04">WAA-04 Đánh giá đổi/hủy BR-15</option>
                    {hasAnyRole(["DSP", "WHS", "FIN", "MGR"]) && <option value="WAA-05">WAA-05 Đối soát cuối ngày</option>}
                  </select>
                  <input className="form-control" value={waaOrderCode} onChange={(e) => setWaaOrderCode(e.target.value)} placeholder="Mã đơn" />
                  <select className="form-control" value={waaCurStatus} onChange={(e) => setWaaCurStatus(e.target.value)}>
                    <option value="CONFIRMED">CONFIRMED</option>
                    <option value="IN_TRANSIT">IN_TRANSIT</option>
                    <option value="DELIVERED">DELIVERED</option>
                    <option value="COMPLETED">COMPLETED</option>
                  </select>
                </div>
                <textarea
                  className="form-control"
                  rows={2}
                  style={{ marginTop: 8 }}
                  value={waaText}
                  onChange={(e) => setWaaText(e.target.value)}
                  placeholder="Nhập mô tả yêu cầu hoặc sự cố để Agent phân tích..."
                />
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  style={{ marginTop: 8 }}
                  disabled={busy}
                  onClick={() =>
                    wrapCall(
                      waaCode,
                      async () => {
                        const todayIso = new Date().toISOString().slice(0, 10);
                        const deterministicEodKey = `waa05-${user?.username || "staff"}-${todayIso}`;
                        const out = await aiApiFetch("/ai/v1/waa/execute", {
                          method: "POST",
                          idempotencyKey: waaCode === "WAA-05" ? deterministicEodKey : newIdempotencyKey(waaCode.toLowerCase()),
                          body: {
                            workflow_code: waaCode,
                            payload: {
                              raw_text: waaText,
                              order_code: waaOrderCode,
                              current_status: waaCurStatus,
                              requested_action: "CANCEL_OR_RESCHEDULE",
                              next_booking_gap_minutes: 45,
                              business_date: todayIso,
                            },
                          },
                        });
                        const p = await aiApiFetch("/ai/v1/pending-actions");
                        setPendingList(p.items || []);
                        return out;
                      },
                      setWaaOut
                    )
                  }
                >
                  Chạy FSM &amp; Tạo đề xuất duyệt
                </button>
                {waaOut && (
                  <div className="ai-result-card" style={{ fontSize: "0.84rem" }}>
                    <div><strong>State:</strong> <span className="badge badge-amber">{waaOut.terminal_state}</span> · Auto-commit: <code>{String(waaOut.auto_executed)}</code></div>
                    <div style={{ marginTop: 6 }}>{waaOut.summary_vi}</div>
                  </div>
                )}
              </div>

              <div className="ai-box">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
                  <label className="form-label" style={{ margin: 0 }}>Hàng đợi xác nhận con người (Human-in-the-Loop · {pendingList.length})</label>
                  {pendingList.length > 6 && (
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      style={{ fontSize: "0.72rem", padding: "2px 8px" }}
                      onClick={() => setShowAllPending(!showAllPending)}
                    >
                      {showAllPending ? "Thu gọn (6 mục)" : `Xem tất cả (${pendingList.length})`}
                    </button>
                  )}
                </div>
                {(showAllPending ? pendingList : pendingList.slice(0, 6)).map((pa) => (
                  <div key={pa.action_id} className="ai-result-card" style={{ marginBottom: 8, fontSize: "0.82rem" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                      <div>
                        <code>{pa.action_id}</code> · <strong>{pa.workflow_code}</strong> ({pa.entity_code}) · Duyệt: <strong>{(pa.approver_roles || []).join("/")}</strong>
                        <span style={{ color: "var(--p-muted)", fontSize: "0.74rem", marginLeft: 6 }}>tạo bởi {pa.created_by}</span>
                      </div>
                      <span className={`badge ${pa.status === "CONFIRMED" ? "badge-green" : pa.status === "REJECTED" ? "badge-red" : "badge-amber"}`}>
                        {pa.status}
                      </span>
                    </div>
                    {pa.status === "PENDING" && canActOnPending(pa) && (
                      <div style={{ marginTop: 8 }}>
                        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                          <button type="button" className="btn btn-primary btn-sm" onClick={() => handlePendingDecision(pa.action_id, "APPROVE")}>
                            <CheckCircle2 size={13} /> Duyệt đề xuất
                          </button>
                          <button type="button" className="btn btn-outline btn-sm" onClick={() => { setEditPaId(editPaId === pa.action_id ? null : pa.action_id); setEditReason(pa.decision_reason || ""); }}>
                            Sửa (Edit)
                          </button>
                          <button type="button" className="btn btn-outline btn-sm" onClick={() => handlePendingDecision(pa.action_id, "REJECT")}>
                            Từ chối
                          </button>
                        </div>
                        {editPaId === pa.action_id && (
                          <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
                            <input className="form-control" value={editReason} onChange={(e) => setEditReason(e.target.value)} placeholder="Nhập ghi chú chỉnh sửa trước khi duyệt..." />
                            <button type="button" className="btn btn-primary btn-sm" onClick={() => handlePendingDecision(pa.action_id, "EDIT", editReason)}>
                              Lưu ghi chú
                            </button>
                          </div>
                        )}
                      </div>
                    )}
                    {pa.status === "PENDING" && !canActOnPending(pa) && (
                      <div style={{ fontSize: "0.75rem", color: "var(--p-muted)", marginTop: 6 }}>
                        {pa.created_by === user?.username
                          ? `Maker-Checker: Cần nhân sự khác thuộc vai trò ${(pa.approver_roles || []).join("/")} xác nhận.`
                          : `Chờ vai trò ${(pa.approver_roles || []).join("/")} xác nhận.`}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* ---------------- MAA TAB ---------------- */}
          {tab === "MAA" && canOps && (
            <div className="ai-section-stack">
              <div className="ai-box">
                <label className="form-label"><Layers size={14} /> Hỏi đáp chỉ số qua Semantic Layer (MAA-01 · Không sinh SQL)</label>
                <div style={{ display: "flex", gap: 8 }}>
                  <input
                    className="form-control"
                    value={nlqText}
                    onChange={(e) => setNlqText(e.target.value)}
                    placeholder="VD: Tình hình công nợ quá hạn hiện nay thế nào?"
                  />
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    disabled={busy}
                    onClick={() => wrapCall("MAA-01", () => aiApiFetch("/ai/v1/maa/nlq", { method: "POST", body: { query: nlqText } }), setNlqOut)}
                  >
                    Truy vấn
                  </button>
                </div>
                {nlqOut && (
                  <div className="ai-result-card" style={{ fontSize: "0.84rem" }}>
                    <div><strong>Scope:</strong> <code>{nlqOut.metric_scope}</code> · Refused: <code>{String(nlqOut.refused)}</code></div>
                    <div style={{ marginTop: 4 }}>{nlqOut.answer_vi}</div>
                    {(nlqOut.metric_definition || nlqOut.data_freshness) && (
                      <div style={{ fontSize: "0.75rem", color: "var(--p-muted)", marginTop: 6, paddingTop: 6, borderTop: "1px solid var(--line)" }}>
                        {nlqOut.metric_definition && <div><strong>Định nghĩa chỉ số:</strong> {nlqOut.metric_definition}</div>}
                        {nlqOut.data_freshness && <div><strong>Độ mới dữ liệu (data_freshness):</strong> {formatDateTimeVn(nlqOut.data_freshness)}</div>}
                      </div>
                    )}
                    {nlqOut.rows?.length > 0 && (
                      <div style={{ marginTop: 6, maxHeight: 160, overflowY: "auto" }}>
                        <table className="data-table">
                          <thead>
                            <tr>{Object.keys(nlqOut.rows[0]).map((k) => <th key={k}>{k}</th>)}</tr>
                          </thead>
                          <tbody>
                            {nlqOut.rows.slice(0, 8).map((r: any, idx: number) => (
                              <tr key={idx}>{Object.keys(nlqOut.rows[0]).map((k) => <td key={k}>{String(r[k] ?? "—")}</td>)}</tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                )}
              </div>

              <div className="ai-box">
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    disabled={busy}
                    onClick={() => wrapCall("MAA-02", () => aiApiFetch("/ai/v1/maa/morning-briefing", { method: "POST" }), setBriefOut)}
                  >
                    MAA-02 Điểm tin đầu ca
                  </button>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    disabled={busy}
                    onClick={() => wrapCall("MAA-04", () => aiApiFetch("/ai/v1/maa/clusters"), setClusterOut)}
                  >
                    MAA-04 Cụm nguyên nhân sự cố
                  </button>
                </div>
                {briefOut && (
                  <div className="ai-result-card" style={{ fontSize: "0.84rem" }}>
                    {(briefOut.sections || []).map((s: any) => (
                      <div key={s.section}><strong>{s.title} ({s.count}):</strong> {(s.highlights || []).join(" · ")}</div>
                    ))}
                  </div>
                )}
                {clusterOut && (
                  <div className="ai-result-card" style={{ fontSize: "0.82rem" }}>
                    <div style={{ fontSize: "0.74rem", color: "var(--p-muted)", marginBottom: 6 }}>
                      Nguồn: <code>{clusterOut.data_source || "incidents_complaints_eval"}</code> · Yêu cầu live: {clusterOut.live_requests_observed ?? 0} · Sự cố chuyến live: {clusterOut.live_incidents_observed ?? 0}
                    </div>
                    {(clusterOut.clusters || []).map((c: any) => (
                      <div key={c.cluster_key} style={{ marginBottom: 8, paddingBottom: 6, borderBottom: "1px solid var(--p-border)" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 6 }}>
                          <div>
                            <code>{c.cluster_key}</code> ({c.size} ca): <strong>{c.owner_label_vi || c.suggested_theme}</strong> — [{(c.top_keywords || []).join(", ")}]
                          </div>
                          {canOwnClusters && (
                            <button
                              type="button"
                              className="btn btn-outline btn-sm"
                              style={{ fontSize: "0.72rem", padding: "2px 8px" }}
                              onClick={() => {
                                setOwnerEditKey(ownerEditKey === c.cluster_key ? null : c.cluster_key);
                                setOwnerEditLabel(c.owner_label_vi || c.suggested_theme || "");
                              }}
                            >
                              Gắn nhãn Owner
                            </button>
                          )}
                        </div>
                        {ownerEditKey === c.cluster_key && (
                          <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
                            <input
                              className="form-control"
                              value={ownerEditLabel}
                              onChange={(e) => setOwnerEditLabel(e.target.value)}
                              placeholder="Tên nhãn Process Owner xác nhận..."
                            />
                            <button
                              type="button"
                              className="btn btn-primary btn-sm"
                              disabled={busy}
                              onClick={() =>
                                wrapCall(
                                  "MAA-04",
                                  async () => {
                                    await aiApiFetch("/ai/v1/maa/clusters/label", {
                                      method: "POST",
                                      body: { cluster_key: c.cluster_key, label_vi: ownerEditLabel },
                                    });
                                    const fresh = await aiApiFetch("/ai/v1/maa/clusters");
                                    setClusterOut(fresh);
                                    setOwnerEditKey(null);
                                    return fresh;
                                  },
                                  () => {}
                                )
                              }
                            >
                              Lưu nhãn
                            </button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="ai-box">
                <label className="form-label">So sánh chỉ số hai kỳ — tách tương quan &amp; nhân quả (MAA-03)</label>
                <div className="grid-4" style={{ gap: 6, marginBottom: 6 }}>
                  <div>
                    <label className="mini-field-label">Đơn kỳ trước</label>
                    <input className="form-control" type="number" value={cmpPrevOrders} onChange={(e) => setCmpPrevOrders(e.target.value)} placeholder="Đơn kỳ trước" title="Đơn hàng kỳ trước" />
                  </div>
                  <div>
                    <label className="mini-field-label">Đơn kỳ này</label>
                    <input className="form-control" type="number" value={cmpCurrOrders} onChange={(e) => setCmpCurrOrders(e.target.value)} placeholder="Đơn kỳ này" title="Đơn hàng kỳ này" />
                  </div>
                  <div>
                    <label className="mini-field-label">Quá hạn kỳ trước</label>
                    <input className="form-control" type="number" value={cmpPrevOverdue} onChange={(e) => setCmpPrevOverdue(e.target.value)} placeholder="Quá hạn kỳ trước" title="Khoản quá hạn kỳ trước" />
                  </div>
                  <div>
                    <label className="mini-field-label">Quá hạn kỳ này</label>
                    <input className="form-control" type="number" value={cmpCurrOverdue} onChange={(e) => setCmpCurrOverdue(e.target.value)} placeholder="Quá hạn kỳ này" title="Khoản quá hạn kỳ này" />
                  </div>
                </div>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  disabled={busy}
                  onClick={() =>
                    wrapCall(
                      "MAA-03",
                      () =>
                        aiApiFetch("/ai/v1/maa/period-comparison", {
                          method: "POST",
                          body: {
                            period_a_label: "Tháng trước",
                            period_b_label: "Tháng hiện tại",
                            previous_metrics: { orders_total: Number(cmpPrevOrders), overdue_count: Number(cmpPrevOverdue) },
                            current_metrics: { orders_total: Number(cmpCurrOrders), overdue_count: Number(cmpCurrOverdue) },
                          },
                        }),
                      setCmpOut
                    )
                  }
                >
                  MAA-03 So sánh 2 kỳ
                </button>
                {cmpOut && (
                  <div className="ai-result-card" style={{ fontSize: "0.82rem" }}>
                    <div style={{ marginBottom: 4 }}><strong>{cmpOut.period_a} → {cmpOut.period_b}:</strong></div>
                    {(cmpOut.comparisons || []).map((cp: any) => (
                      <div key={cp.metric}>
                        <code>{cp.metric}</code>: {cp.previous} → <strong>{cp.current}</strong> ({cp.delta >= 0 ? "+" : ""}{cp.delta}{cp.pct_change !== null ? `, ${cp.pct_change}%` : ""})
                      </div>
                    ))}
                    <div style={{ fontSize: "0.76rem", color: "var(--p-muted)", marginTop: 6 }}>
                      {cmpOut.correlation_vs_causation_disclaimer}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Shared Feedback & Trace Bar */}
          {lastTraceId && (
            <div className="ai-feedback-bar">
              <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", flexWrap: "wrap", gap: 8 }}>
                <span style={{ fontSize: "0.8rem", color: "var(--p-muted)" }}>Đánh giá kết quả gần nhất:</span>
                <div style={{ display: "flex", gap: 6 }}>
                  <button type="button" className="btn btn-outline btn-sm" onClick={() => sendFeedback("ACCEPT")}>
                    <ThumbsUp size={13} /> Accept
                  </button>
                  <button type="button" className="btn btn-outline btn-sm" onClick={() => sendFeedback("EDIT")}>
                    Sửa (Edit)
                  </button>
                  <button type="button" className="btn btn-outline btn-sm" onClick={() => sendFeedback("REJECT")}>
                    <ThumbsDown size={13} /> Reject
                  </button>
                </div>
              </div>
              {fbDone && <div style={{ fontSize: "0.78rem", color: "var(--ok-ink)", marginTop: 4 }}>{fbDone}</div>}
              <details style={{ marginTop: 6, fontSize: "0.76rem", color: "var(--p-muted)" }}>
                <summary style={{ cursor: "pointer", display: "inline-flex", alignItems: "center", gap: 4 }}>
                  <ChevronDown size={13} /> Trace &amp; Kiểm toán ({lastTraceId})
                </summary>
                <div className="mono" style={{ marginTop: 4 }}>
                  trace_id={lastTraceId} · use_case={lastUseCase} · latency={lastMeta?.latency_ms ?? "—"}ms · state={lastMeta?.terminal_state} · llm={String(lastMeta?.used_live_llm)}
                </div>
              </details>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
