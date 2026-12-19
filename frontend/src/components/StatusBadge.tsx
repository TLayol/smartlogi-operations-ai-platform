import React from "react";

const COLOR_MAP: Record<string, string> = {
  // Green
  ACTIVE: "badge-green",
  PUBLISHED: "badge-green",
  ACCEPTED: "badge-green",
  COMPLETED: "badge-green",
  PAID: "badge-green",
  POSTED: "badge-green",
  APPROVED: "badge-green",
  RESOLVED: "badge-green",
  RELEASED: "badge-green",
  // Blue
  NEW: "badge-blue",
  CLARIFYING: "badge-blue",
  QUOTING: "badge-blue",
  SENT: "badge-blue",
  CONFIRMED: "badge-blue",
  ASSIGNED: "badge-blue",
  RESERVED: "badge-blue",
  IN_PROGRESS: "badge-blue",
  PICKED_UP: "badge-blue",
  IN_TRANSIT: "badge-blue",
  HANDED_OVER: "badge-blue",
  IN_STORAGE: "badge-blue",
  DELIVERED: "badge-blue",
  RETURNED: "badge-blue",
  HELD: "badge-blue",
  IN_USE: "badge-blue",
  // Amber
  DRAFT: "badge-amber",
  UNASSIGNED: "badge-amber",
  WAITING_RECEIPT: "badge-amber",
  PARTIALLY_PAID: "badge-amber",
  PENDING: "badge-amber",
  PENDING_APPROVAL: "badge-amber",
  MAINTENANCE: "badge-amber",
  OPEN: "badge-amber",
  // Red
  CANCELLED: "badge-red",
  REJECTED: "badge-red",
  EXPIRED: "badge-red",
  UNPAID: "badge-red",
  LOCKED: "badge-red",
  REVERSED: "badge-red",
  CLOSED_LOST: "badge-red",
  // Gray
  SUPERSEDED: "badge-gray",
  INACTIVE: "badge-gray",
  HIDDEN: "badge-gray",
  NOT_APPLICABLE: "badge-gray",
};

export const StatusBadge: React.FC<{ value?: string | null }> = ({ value }) => {
  if (!value) return <span className="badge badge-gray">—</span>;
  const cls = COLOR_MAP[value] || "badge-gray";
  return <span className={`badge ${cls}`}>{value}</span>;
};

export const SERVICE_LABELS: Record<string, string> = {
  TRANSPORT: "Vận tải hàng hóa",
  RENTAL: "Cho thuê xe tự lái",
  WAREHOUSE: "Kho bãi trung chuyển",
};
