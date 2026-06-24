/**
 * AuthContext — stores session token in React state only.
 * Token is NEVER written to localStorage or sessionStorage.
 */
import React, { createContext, useCallback, useContext, useState } from "react";
import axios from "axios";
import { setAuthToken } from "../api/client";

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
    if (token) {
      axios.post(`${API_URL}/auth/logout`, null, {
        headers: { Authorization: `Bearer ${token}` },
      }).catch(() => {});
    }
    setToken(null);
    setUser(null);
    setAuthToken(null);
  }, [token]);

  const login = useCallback(async (username: string, password: string) => {
    const { data } = await axios.post<{
      token: string; user_id: string; username: string; role: string; employee_id: string;
    }>(`${API_URL}/auth/login`, { username, password });
    setToken(data.token);
    setAuthToken(data.token);
    setUser({
      userId:     data.user_id,
      username:   data.username,
      role:       data.role,
      employeeId: data.employee_id,
    });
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
