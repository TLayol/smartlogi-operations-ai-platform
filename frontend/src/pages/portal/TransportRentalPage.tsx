import React, { useEffect, useState } from "react";
import { apiFetch, formatDateTimeVn, toLocalDateTimeInput, uploadEvidenceFile } from "../../api/client";
import { StatusBadge } from "../../components/StatusBadge";
import { useAuth } from "../../context/AuthContext";

export const TransportPage: React.FC = () => {
  const { hasAnyRole } = useAuth();
  const isDsp = hasAnyRole(["DSP"]);
  const [tab, setTab] = useState<"trips" | "fleet" | "schedule">("trips");
  const [trips, setTrips] = useState<any[]>([]);
  const [vehicles, setVehicles] = useState<any[]>([]);
  const [drivers, setDrivers] = useState<any[]>([]);
  const [schedule, setSchedule] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);

  // Assign form state
  const [assignTripId, setAssignTripId] = useState<number | null>(null);
  const [assignVehicleId, setAssignVehicleId] = useState("");
  const [assignDriverId, setAssignDriverId] = useState("");
  const [assignStart, setAssignStart] = useState(() => toLocalDateTimeInput(3600000));
  const [assignEnd, setAssignEnd] = useState(() => toLocalDateTimeInput(5 * 3600000));

  // New vehicle
  const [newPlate, setNewPlate] = useState("");
  const [newVehType, setNewVehType] = useState<"VAN_1T" | "TRUCK_2T" | "TRUCK_5T">("TRUCK_2T");
  const [newCap, setNewCap] = useState("2000");

  const load = async () => {
    try {
      const [t, v, d, s] = await Promise.all([
        apiFetch("/api/v1/transport/trips"),
        apiFetch("/api/v1/transport/vehicles"),
        apiFetch("/api/v1/transport/drivers"),
        apiFetch("/api/v1/transport/schedule"),
      ]);
      setTrips(t.items || []);
      setVehicles(v.items || []);
      setDrivers(d.items || []);
      setSchedule(s.items || []);
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!assignTripId) return;
    setMsg(null);
    try {
      await apiFetch(`/api/v1/transport/trips/${assignTripId}/assign`, {
        method: "POST",
        body: {
          vehicle_id: Number(assignVehicleId),
          driver_id: Number(assignDriverId),
          start_time: new Date(assignStart).toISOString(),
          end_time: new Date(assignEnd).toISOString(),
        },
      });
      setMsg({ type: "success", text: "Đã phân công xe & tài xế (ASSIGNED) và giữ lịch dùng chung." });
      setAssignTripId(null);
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handlePickup = async (trip: any) => {
    const wt = window.prompt("Khối lượng thực tế nhận (kg):", String(trip.weight_kg));
    if (!wt) return;
    const person = window.prompt("Người bàn giao hàng:", trip.sender_contact || "Đại diện gửi");
    if (!person) return;
    try {
      await apiFetch(`/api/v1/transport/trips/${trip.id}/pickup`, {
        method: "POST",
        body: { occurred_at: new Date().toISOString(), handover_person: person, actual_weight_kg: Number(wt) },
      });
      setMsg({ type: "success", text: "Đã ghi nhận PICKED_UP (Đơn chuyển IN_PROGRESS)." });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleInTransit = async (tripId: number) => {
    try {
      await apiFetch(`/api/v1/transport/trips/${tripId}/in-transit`, {
        method: "POST",
        body: { occurred_at: new Date().toISOString() },
      });
      setMsg({ type: "success", text: "Đã cập nhật đang vận chuyển (IN_TRANSIT)." });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleDeliverWithFile = async (trip: any, file: File | null) => {
    if (!file) return;
    setMsg(null);
    try {
      const att = await uploadEvidenceFile(file, "TRANSPORT");
      await apiFetch(`/api/v1/transport/trips/${trip.id}/deliver`, {
        method: "POST",
        body: {
          occurred_at: new Date().toISOString(),
          receiver_name: trip.receiver_contact || "Người nhận",
          result_note: "Đã giao đủ nguyên vẹn kèm POD",
          delivered_success: true,
          attachment_ids: [att.id],
        },
      });
      setMsg({ type: "success", text: `Đã tải POD (${att.code}) và xác nhận DELIVERED.` });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleComplete = async (tripId: number) => {
    try {
      await apiFetch(`/api/v1/transport/trips/${tripId}/complete`, {
        method: "POST",
        body: { actual_release_at: new Date().toISOString() },
      });
      setMsg({ type: "success", text: "Đã hoàn tất chuyến (COMPLETED) và giải phóng xe/tài xế." });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleCreateVehicle = async (e: React.FormEvent) => {
    e.preventDefault();
    const capNum = Number(newCap);
    if (!Number.isFinite(capNum) || capNum <= 0) {
      setMsg({ type: "error", text: "Tải trọng xe (kg) phải là số dương lớn hơn 0." });
      return;
    }
    try {
      await apiFetch("/api/v1/transport/vehicles", {
        method: "POST",
        body: { plate_number: newPlate.trim(), vehicle_type_code: newVehType, capacity_kg: Math.round(capNum) },
      });
      setNewPlate("");
      setMsg({ type: "success", text: "Đã thêm xe mới vào đội xe." });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Vận tải hàng hóa & Đội xe (TRN-01 → TRN-05)</h1>
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      <div className="tabs">
        <button className={`tab-btn ${tab === "trips" ? "active" : ""}`} onClick={() => { setTab("trips"); setMsg(null); }}>Chuyến vận tải ({trips.length})</button>
        <button className={`tab-btn ${tab === "fleet" ? "active" : ""}`} onClick={() => { setTab("fleet"); setMsg(null); }}>Đội xe ({vehicles.length}) & Tài xế ({drivers.length})</button>
        <button className={`tab-btn ${tab === "schedule" ? "active" : ""}`} onClick={() => { setTab("schedule"); setMsg(null); }}>Lịch dùng chung Vận tải + Thuê xe ({schedule.length})</button>
      </div>

      {tab === "trips" && (
        <>
          {assignTripId && isDsp && (
            <form className="card" style={{ marginBottom: 16, borderColor: "#0284c7" }} onSubmit={handleAssign}>
              <h3 style={{ marginTop: 0 }}>Phân công xe & tài xế cho chuyến #{assignTripId} (BR-07/08)</h3>
              <div className="grid-4">
                <div className="form-group">
                  <label className="form-label">Xe ACTIVE *</label>
                  <select className="form-control" required value={assignVehicleId} onChange={(e) => setAssignVehicleId(e.target.value)}>
                    <option value="">-- Chọn xe --</option>
                    {vehicles.filter((v) => v.status === "ACTIVE").map((v) => (
                      <option key={v.id} value={v.id}>{v.plate_number} ({v.capacity_kg} kg)</option>
                    ))}
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Tài xế ACTIVE *</label>
                  <select className="form-control" required value={assignDriverId} onChange={(e) => setAssignDriverId(e.target.value)}>
                    <option value="">-- Chọn tài xế --</option>
                    {drivers.filter((d) => d.status === "ACTIVE").map((d) => (
                      <option key={d.id} value={d.id}>{d.code} - {d.name}</option>
                    ))}
                  </select>
                </div>
                <div className="form-group"><label className="form-label">Bắt đầu [ *</label><input className="form-control" type="datetime-local" required value={assignStart} onChange={(e) => setAssignStart(e.target.value)} /></div>
                <div className="form-group"><label className="form-label">Kết thúc ) *</label><input className="form-control" type="datetime-local" required value={assignEnd} onChange={(e) => setAssignEnd(e.target.value)} /></div>
              </div>
              <div style={{ display: "flex", gap: 8 }}>
                <button className="btn btn-primary btn-sm">Xác nhận phân công</button>
                <button type="button" className="btn btn-outline btn-sm" onClick={() => setAssignTripId(null)}>Đóng</button>
              </div>
            </form>
          )}

          <div className="card table-wrap">
            <table className="data-table">
              <thead><tr><th>Mã chuyến / Đơn</th><th>Tuyến & Hàng</th><th>Xe / Tài xế</th><th>Trạng thái</th><th>Thao tác DSP</th></tr></thead>
              <tbody>
                {trips.map((t) => (
                  <tr key={t.id}>
                    <td><strong>{t.code}</strong><div style={{ fontSize: "0.78rem", color: "#64748b" }}>{t.order_code}</div></td>
                    <td>
                      <div><strong>{t.pickup_address}</strong> → <strong>{t.delivery_address}</strong></div>
                      <div style={{ fontSize: "0.8rem", color: "#475569" }}>{t.cargo_description} ({t.weight_kg} kg)</div>
                    </td>
                    <td>{t.vehicle ? `${t.vehicle.plate_number} / ${t.driver?.name || ""}` : "Chưa phân"}</td>
                    <td><StatusBadge value={t.status} /> {t.is_overdue && <span className="badge badge-red">QUÁ HẠN</span>}</td>
                    <td>
                      <div className="td-actions">
                        {isDsp && ["UNASSIGNED", "ASSIGNED"].includes(t.status) && (
                          <button className="btn btn-primary btn-sm" onClick={() => setAssignTripId(t.id)}>Phân/Đổi xe</button>
                        )}
                        {isDsp && t.status === "ASSIGNED" && (
                          <button className="btn btn-success btn-sm" onClick={() => handlePickup(t)}>Nhận hàng (PICKED_UP)</button>
                        )}
                        {isDsp && t.status === "PICKED_UP" && (
                          <button className="btn btn-primary btn-sm" onClick={() => handleInTransit(t.id)}>Đang chạy (IN_TRANSIT)</button>
                        )}
                        {isDsp && t.status === "IN_TRANSIT" && (
                          <label className="btn btn-success btn-sm" style={{ cursor: "pointer" }}>
                            Tải POD & Giao hàng
                            <input type="file" accept=".pdf,.png,.jpg,.jpeg" style={{ display: "none" }} onChange={(e) => handleDeliverWithFile(t, e.target.files?.[0] || null)} />
                          </label>
                        )}
                        {isDsp && t.status === "DELIVERED" && (
                          <button className="btn btn-success btn-sm" onClick={() => handleComplete(t.id)}>Chốt COMPLETED</button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === "fleet" && (
        <div className="grid-2">
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Đội xe ({vehicles.length})</h3>
            {isDsp && (
              <form onSubmit={handleCreateVehicle} style={{ display: "flex", gap: 8, marginBottom: 12, flexWrap: "wrap" }}>
                <input className="form-control" style={{ flex: "1 1 160px" }} required placeholder="Biển số (VD: 29C-777.88)" value={newPlate} onChange={(e) => setNewPlate(e.target.value)} />
                <select
                  className="form-control"
                  style={{ width: 150 }}
                  value={newVehType}
                  onChange={(e) => {
                    const v = e.target.value as "VAN_1T" | "TRUCK_2T" | "TRUCK_5T";
                    setNewVehType(v);
                    setNewCap(v === "VAN_1T" ? "1000" : v === "TRUCK_5T" ? "5000" : "2000");
                  }}
                >
                  <option value="VAN_1T">Xe van 1 tấn</option>
                  <option value="TRUCK_2T">Xe tải 2 tấn</option>
                  <option value="TRUCK_5T">Xe tải 5 tấn</option>
                </select>
                <input className="form-control" type="number" min="1" style={{ width: 105 }} required value={newCap} onChange={(e) => setNewCap(e.target.value)} />
                <button className="btn btn-primary btn-sm">Thêm xe</button>
              </form>
            )}
            <table className="data-table">
              <thead><tr><th>Biển số</th><th>Loại</th><th>Tải (kg)</th><th>Trạng thái</th></tr></thead>
              <tbody>
                {vehicles.map((v) => (
                  <tr key={v.id}><td><strong>{v.plate_number}</strong></td><td>{v.vehicle_type_code}</td><td>{v.capacity_kg}</td><td><StatusBadge value={v.status} /></td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="card">
            <h3 style={{ marginTop: 0 }}>Danh sách tài xế ({drivers.length})</h3>
            <table className="data-table">
              <thead><tr><th>Mã</th><th>Họ tên</th><th>Điện thoại</th><th>Trạng thái</th></tr></thead>
              <tbody>
                {drivers.map((d) => (
                  <tr key={d.id}><td><strong>{d.code}</strong></td><td>{d.name}</td><td>{d.phone}</td><td><StatusBadge value={d.status} /></td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "schedule" && (
        <div className="card table-wrap">
          <h3 style={{ marginTop: 0 }}>Lịch nguồn lực dùng chung [Bắt đầu, Kết thúc) (BR-07)</h3>
          <table className="data-table">
            <thead><tr><th>Loại</th><th>Mã đơn</th><th>Xe</th><th>Tài xế</th><th>Bắt đầu</th><th>Kết thúc</th><th>Trạng thái</th></tr></thead>
            <tbody>
              {schedule.map((s) => (
                <tr key={s.booking_id}>
                  <td><StatusBadge value={s.source_type} /></td>
                  <td><strong>{s.order_code}</strong></td>
                  <td>{s.vehicle_plate}</td>
                  <td>{s.driver_name || "Thuê tự lái"}</td>
                  <td>{formatDateTimeVn(s.start_time)}</td>
                  <td>{formatDateTimeVn(s.end_time)}</td>
                  <td><StatusBadge value={s.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export const RentalPage: React.FC = () => {
  const { hasAnyRole } = useAuth();
  const isDsp = hasAnyRole(["DSP"]);
  const [records, setRecords] = useState<any[]>([]);
  const [vehicles, setVehicles] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "error" | "success"; text: string } | null>(null);
  const [resId, setResId] = useState<number | null>(null);
  const [vehId, setVehId] = useState("");
  const [rStart, setRStart] = useState(() => toLocalDateTimeInput(3600000));
  const [rEnd, setREnd] = useState(() => toLocalDateTimeInput(26 * 3600000));

  const load = async () => {
    try {
      const [r, v] = await Promise.all([
        apiFetch("/api/v1/rental/records"),
        apiFetch("/api/v1/transport/vehicles?active_only=true"),
      ]);
      setRecords(r.items || []);
      setVehicles(v.items || []);
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleReserve = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resId) return;
    try {
      await apiFetch(`/api/v1/rental/records/${resId}/reserve`, {
        method: "POST",
        body: { vehicle_id: Number(vehId), start_time: new Date(rStart).toISOString(), end_time: new Date(rEnd).toISOString(), reason: "Giữ xe theo lịch đơn thuê" },
      });
      setMsg({ type: "success", text: "Đã giữ xe thành công (RESERVED) trên lịch dùng chung." });
      setResId(null);
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleHandover = async (r: any, file: File | null) => {
    if (!file) return;
    const km = window.prompt("Số kilomet lúc bàn giao:", "12000");
    if (!km) return;
    try {
      const att = await uploadEvidenceFile(file, "RENTAL");
      await apiFetch(`/api/v1/rental/records/${r.id}/handover`, {
        method: "POST",
        body: {
          occurred_at: new Date().toISOString(),
          receiver_name: "Người đại diện nhận xe",
          handover_km: Number(km),
          fuel_note: "Đầy bình",
          body_condition: "Nguyên vẹn không móp méo",
          accessories: "Lốp dự phòng, bộ đồ nghề",
          attachment_ids: [att.id],
        },
      });
      setMsg({ type: "success", text: "Đã lập biên bản bàn giao (HANDED_OVER)." });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleReturn = async (r: any, file: File | null) => {
    if (!file) return;
    const km = window.prompt(`Số kilomet lúc trả (>= ${r.handover?.km || 0}):`, String((r.handover?.km || 0) + 150));
    if (!km) return;
    try {
      const att = await uploadEvidenceFile(file, "RENTAL");
      const out = await apiFetch(`/api/v1/rental/records/${r.id}/return`, {
        method: "POST",
        body: {
          occurred_at: new Date().toISOString(),
          return_person_name: "Người trả xe",
          return_km: Number(km),
          fuel_note: "Đủ nhiên liệu",
          body_condition: "Bình thường",
          accessories: "Đủ phụ kiện",
          attachment_ids: [att.id],
        },
      });
      setMsg({ type: "success", text: `Đã nhận lại xe (RETURNED). Số phút trả muộn: ${out.return_report?.late_minutes || 0}.` });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  const handleComplete = async (id: number) => {
    try {
      await apiFetch(`/api/v1/rental/records/${id}/complete`, { method: "POST" });
      setMsg({ type: "success", text: "Đã hoàn tất hồ sơ thuê xe (COMPLETED)." });
      load();
    } catch (e: any) {
      setMsg({ type: "error", text: e.message });
    }
  };

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Cho thuê xe vận tải tự lái (RNT-01 → RNT-05)</h1>
      {msg && <div className={`alert alert-${msg.type}`}>{msg.text}</div>}

      {resId && isDsp && (
        <form className="card" style={{ marginBottom: 16, borderColor: "#0284c7" }} onSubmit={handleReserve}>
          <h3 style={{ marginTop: 0 }}>Giữ xe cho hồ sơ thuê #{resId}</h3>
          <div className="grid-3">
            <div className="form-group">
              <label className="form-label">Chọn xe ACTIVE *</label>
              <select className="form-control" required value={vehId} onChange={(e) => setVehId(e.target.value)}>
                <option value="">-- Chọn xe --</option>
                {vehicles.map((v) => <option key={v.id} value={v.id}>{v.plate_number} ({v.capacity_kg} kg)</option>)}
              </select>
            </div>
            <div className="form-group"><label className="form-label">Bắt đầu *</label><input className="form-control" type="datetime-local" required value={rStart} onChange={(e) => setRStart(e.target.value)} /></div>
            <div className="form-group"><label className="form-label">Kết thúc *</label><input className="form-control" type="datetime-local" required value={rEnd} onChange={(e) => setREnd(e.target.value)} /></div>
          </div>
          <button className="btn btn-primary btn-sm">Giữ xe</button>{" "}
          <button type="button" className="btn btn-outline btn-sm" onClick={() => setResId(null)}>Hủy</button>
        </form>
      )}

      <div className="card table-wrap">
        <table className="data-table">
          <thead><tr><th>Mã thuê / Đơn</th><th>Yêu cầu & Xe</th><th>Lịch dự kiến</th><th>KM Giao / Trả</th><th>Trạng thái</th><th>Thao tác DSP</th></tr></thead>
          <tbody>
            {records.map((r) => (
              <tr key={r.id}>
                <td><strong>{r.code}</strong><div style={{ fontSize: "0.78rem", color: "#64748b" }}>{r.order_code}</div></td>
                <td>{r.vehicle ? <strong>{r.vehicle.plate_number}</strong> : `Cần ${r.requested_vehicle_type || "xe"}`}</td>
                <td style={{ fontSize: "0.82rem" }}>{formatDateTimeVn(r.planned_start)} → {formatDateTimeVn(r.planned_end)}</td>
                <td>{r.handover ? `${r.handover.km} km` : "—"} / {r.return_report ? `${r.return_report.km} km` : "—"}</td>
                <td><StatusBadge value={r.status} /> {r.is_overdue && <span className="badge badge-red">QUÁ HẠN TRẢ</span>}</td>
                <td>
                  <div className="td-actions">
                    {isDsp && ["UNASSIGNED", "RESERVED"].includes(r.status) && (
                      <button className="btn btn-primary btn-sm" onClick={() => setResId(r.id)}>Giữ / Đổi xe</button>
                    )}
                    {isDsp && r.status === "RESERVED" && (
                      <label className="btn btn-success btn-sm" style={{ cursor: "pointer" }}>
                        Ảnh & Bàn giao
                        <input type="file" accept=".pdf,.png,.jpg,.jpeg" style={{ display: "none" }} onChange={(e) => handleHandover(r, e.target.files?.[0] || null)} />
                      </label>
                    )}
                    {isDsp && r.status === "HANDED_OVER" && (
                      <label className="btn btn-primary btn-sm" style={{ cursor: "pointer" }}>
                        Ảnh & Nhận trả xe
                        <input type="file" accept=".pdf,.png,.jpg,.jpeg" style={{ display: "none" }} onChange={(e) => handleReturn(r, e.target.files?.[0] || null)} />
                      </label>
                    )}
                    {isDsp && r.status === "RETURNED" && (
                      <button className="btn btn-success btn-sm" onClick={() => handleComplete(r.id)}>Hoàn tất (COMPLETED)</button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};
