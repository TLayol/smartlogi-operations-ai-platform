const TOKEN_STORAGE_KEY = "smartlogi_auth_token";
const TOKEN_SESSION_EXP_KEY = "smartlogi_auth_session_exp";
const REMEMBER_STORAGE_KEY = "smartlogi_auth_remembered";
const DEFAULT_MAX_SESSION_MS = 60 * 60 * 1000;
export const AUTH_EXPIRED_EVENT = "smartlogi:auth-expired";

export function getStoredToken(): string | null {
  const now = Date.now();
  const sessTok = sessionStorage.getItem(TOKEN_STORAGE_KEY);
  if (sessTok) {
    const sessExpRaw = sessionStorage.getItem(TOKEN_SESSION_EXP_KEY);
    if (sessExpRaw) {
      const sessExp = Number(sessExpRaw);
      if (!Number.isFinite(sessExp) || now >= sessExp) {
        sessionStorage.removeItem(TOKEN_STORAGE_KEY);
        sessionStorage.removeItem(TOKEN_SESSION_EXP_KEY);
        return null;
      }
    }
    return sessTok;
  }

  const rawRemembered = localStorage.getItem(REMEMBER_STORAGE_KEY);
  if (!rawRemembered) return null;
  try {
    const parsed = JSON.parse(rawRemembered) as { token?: string; expiresAt?: number };
    if (!parsed?.token || !Number.isFinite(parsed.expiresAt) || now >= Number(parsed.expiresAt)) {
      localStorage.removeItem(REMEMBER_STORAGE_KEY);
      return null;
    }
    return parsed.token;
  } catch {
    localStorage.removeItem(REMEMBER_STORAGE_KEY);
    return null;
  }
}

export function setStoredToken(
  token: string | null,
  options: { rememberMe?: boolean; expiresInSeconds?: number } = {}
): void {
  if (!token) {
    sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    sessionStorage.removeItem(TOKEN_SESSION_EXP_KEY);
    localStorage.removeItem(REMEMBER_STORAGE_KEY);
    return;
  }
  const ttlMs =
    options.expiresInSeconds && Number.isFinite(options.expiresInSeconds)
      ? Math.max(60_000, options.expiresInSeconds * 1000)
      : DEFAULT_MAX_SESSION_MS;
  const expiresAt = Date.now() + ttlMs;

  if (options.rememberMe) {
    localStorage.setItem(REMEMBER_STORAGE_KEY, JSON.stringify({ token, expiresAt }));
    sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    sessionStorage.removeItem(TOKEN_SESSION_EXP_KEY);
  } else {
    sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
    sessionStorage.setItem(TOKEN_SESSION_EXP_KEY, String(expiresAt));
    localStorage.removeItem(REMEMBER_STORAGE_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  errorCode?: string;
  fieldErrors?: Record<string, string>;
  detail: any;

  constructor(status: number, message: string, detail?: any) {
    super(message);
    this.status = status;
    this.detail = detail;
    this.errorCode = detail?.error_code;
    this.fieldErrors = detail?.field_errors;
  }
}

export async function apiFetch<T = any>(
  path: string,
  options: {
    method?: string;
    body?: any;
    idempotencyKey?: string;
    isFormData?: boolean;
    signal?: AbortSignal;
  } = {}
): Promise<T> {
  const headers: Record<string, string> = {};
  const token = getStoredToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  if (options.idempotencyKey) {
    headers["Idempotency-Key"] = options.idempotencyKey;
  }
  let fetchBody: any = undefined;
  if (options.body !== undefined) {
    if (options.isFormData) {
      fetchBody = options.body;
    } else {
      headers["Content-Type"] = "application/json";
      fetchBody = JSON.stringify(options.body);
    }
  }

  const res = await fetch(path, {
    method: options.method || "GET",
    headers,
    body: fetchBody,
    signal: options.signal,
  });

  if (!res.ok) {
    let data: any = null;
    try {
      data = await res.json();
    } catch {
      // ignore non-json error
    }
    const detail = data?.detail ?? data;
    if (
      res.status === 401 &&
      !path.includes("/api/v1/auth/login") &&
      (detail?.error_code === "SESSION_EXPIRED" ||
        detail?.error_code === "SESSION_INVALID" ||
        detail?.error_code === "ACCOUNT_LOCKED" ||
        detail?.error_code === "UNAUTHORIZED")
    ) {
      setStoredToken(null);
      if (typeof window !== "undefined") {
        window.dispatchEvent(new Event(AUTH_EXPIRED_EVENT));
      }
    }
    let msg = `Lỗi hệ thống (HTTP ${res.status})`;
    if (typeof detail === "string") {
      msg = detail;
    } else if (detail?.message) {
      msg = detail.message;
    } else if (Array.isArray(detail) && detail[0]?.msg) {
      msg = detail
        .map((d: any) => {
          const cleanMsg = String(d.msg || "").replace(/^Value error,\s*/i, "");
          const field = d.loc?.slice(-1)[0];
          return field ? `${field}: ${cleanMsg}` : cleanMsg;
        })
        .join("; ");
    }
    throw new ApiError(res.status, msg, detail);
  }

  const ct = res.headers.get("content-type") || "";
  if (ct.includes("application/json")) {
    return (await res.json()) as T;
  }
  return (await res.blob()) as unknown as T;
}

export async function uploadEvidenceFile(file: File, entityType: string): Promise<{ id: number; code: string; original_filename: string }> {
  const fd = new FormData();
  fd.append("file", file);
  fd.append("entity_type", entityType);
  return apiFetch("/api/v1/attachments/upload", {
    method: "POST",
    body: fd,
    isFormData: true,
  });
}

export function formatVnd(amount: number | null | undefined): string {
  if (amount === null || amount === undefined) return "0 đ";
  return `${Math.round(amount).toLocaleString("vi-VN")} đ`;
}

export function formatDateTimeVn(iso: string | null | undefined): string {
  if (!iso) return "—";
  try {
    const trimmed = String(iso).trim();
    const hasTz = /(?:Z|[+-]\d{2}:?\d{2})$/i.test(trimmed);
    const normalized = hasTz ? trimmed : `${trimmed.replace(" ", "T")}Z`;
    return new Date(normalized).toLocaleString("vi-VN", { timeZone: "Asia/Ho_Chi_Minh" });
  } catch {
    return iso;
  }
}

export function toLocalDateTimeInput(offsetMs = 0): string {
  const d = new Date(Date.now() + offsetMs);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function newIdempotencyKey(prefix: string): string {
  return `${prefix}-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

export async function aiApiFetch<T = any>(
  path: string,
  options: {
    method?: string;
    body?: any;
    idempotencyKey?: string;
    isFormData?: boolean;
    signal?: AbortSignal;
  } = {}
): Promise<T> {
  if (typeof window !== "undefined" && window.location.port === "8000" && path.startsWith("/ai/")) {
    return await apiFetch<T>(`${window.location.protocol}//${window.location.hostname}:8001${path}`, options);
  }
  return await apiFetch<T>(path, options);
}
