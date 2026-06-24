/**
 * Axios instance. Token attached via module-level setter — never localStorage.
 */
import axios, { AxiosInstance } from "axios";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

let _token: string | null = null;

export function setAuthToken(token: string | null): void {
  _token = token;
}

const apiClient: AxiosInstance = axios.create({
  baseURL: API_URL,
  headers: { "Content-Type": "application/json" },
});

apiClient.interceptors.request.use((config) => {
  if (_token) {
    config.headers = config.headers ?? {};
    config.headers["Authorization"] = `Bearer ${_token}`;
  }
  return config;
});

export default apiClient;
