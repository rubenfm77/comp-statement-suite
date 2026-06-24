/**
 * AuthContext — token in React state only, never localStorage.
 * Falls back to demo mode (bundled JSON) when no API is configured.
 */
import React, { createContext, useCallback, useContext, useState } from "react";
import axios from "axios";
import { setAuthToken } from "../api/client";
import { isDemoMode, getDemoToken, getDemoUser } from "../demo";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export interface SessionUser {
  userId:     string;
  username:   string;
  role:       string;
  employeeId: string;
}

interface AuthContextValue {
  token:  string | null;
  user:   SessionUser | null;
  login:  (username: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [user,  setUser]  = useState<SessionUser | null>(null);

  const logout = useCallback(() => {
    if (token && !isDemoMode()) {
      axios.post(`${API_URL}/auth/logout`, null, {
        headers: { Authorization: `Bearer ${token}` },
      }).catch(() => {});
    }
    setToken(null);
    setUser(null);
    setAuthToken(null);
  }, [token]);

  const login = useCallback(async (username: string, password: string) => {
    // Demo mode: any credentials accepted, data comes from bundled JSON
    if (isDemoMode()) {
      const demoUser = getDemoUser();
      const demoToken = getDemoToken();
      setToken(demoToken);
      setAuthToken(demoToken);
      setUser({ ...demoUser, username: username || demoUser.username });
      return;
    }
    const { data } = await axios.post<{
      token: string; user_id: string; username: string; role: string; employee_id: string;
    }>(`${API_URL}/auth/login`, { username, password });
    setToken(data.token);
    setAuthToken(data.token);
    setUser({ userId: data.user_id, username: data.username, role: data.role, employeeId: data.employee_id });
  }, []);

  return (
    <AuthContext.Provider value={{ token, user, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be inside <AuthProvider>");
  return ctx;
}
