import React, { createContext, useContext, useEffect, useState } from "react";
import { AUTH_EXPIRED_EVENT, apiFetch, getStoredToken, setStoredToken } from "../api/client";

export interface AuthUser {
  id: number;
  username: string;
  display_name: string;
  email?: string;
  roles: string[];
  must_change_password?: boolean;
}

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  login: (username: string, password: string, rememberMe?: boolean) => Promise<void>;
  logout: () => Promise<void>;
  hasAnyRole: (roles: string[]) => boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const onExpired = () => setUser(null);
    window.addEventListener(AUTH_EXPIRED_EVENT, onExpired);
    const token = getStoredToken();
    if (!token) {
      setLoading(false);
      return () => window.removeEventListener(AUTH_EXPIRED_EVENT, onExpired);
    }
    apiFetch<AuthUser>("/api/v1/auth/me")
      .then((u) => setUser(u))
      .catch(() => {
        setStoredToken(null);
        setUser(null);
      })
      .finally(() => setLoading(false));
    return () => window.removeEventListener(AUTH_EXPIRED_EVENT, onExpired);
  }, []);

  const login = async (username: string, password: string, rememberMe = false) => {
    const res = await apiFetch<{
      access_token: string;
      expires_in_seconds?: number;
      user: AuthUser;
    }>("/api/v1/auth/login", {
      method: "POST",
      body: { username, password, remember_me: rememberMe },
    });
    setStoredToken(res.access_token, {
      rememberMe,
      expiresInSeconds: res.expires_in_seconds,
    });
    setUser(res.user);
  };

  const logout = async () => {
    try {
      await apiFetch("/api/v1/auth/logout", { method: "POST" });
    } catch {
      // ignore if already expired
    } finally {
      setStoredToken(null);
      setUser(null);
    }
  };

  const hasAnyRole = (roles: string[]) => {
    if (!user) return false;
    return user.roles.some((r) => roles.includes(r));
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, hasAnyRole }}>
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
