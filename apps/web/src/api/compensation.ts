/**
 * Typed API calls — falls back to bundled demo data when VITE_DEMO_MODE=true
 * or when no VITE_API_URL is set (e.g. Vercel static deploy).
 */
import apiClient from "./client";
import {
  isDemoMode, getDemoMe, getDemoDashboard, getDemoEmployees,
  getDemoScenarios, getDemoDeptSummary, getDemoLevelSummary,
} from "../demo";

export interface Employee {
  employee_id: string;
  name:        string;
  department:  string;
  level:       string;
  region:      string;
  hire_year:   number;
  base_salary: number;
  bonus:       number;
  equity:      number;
  total_comp:  number;
  manager_id:  string | null;
  role?:       string;
  username?:   string;
}

export interface Scenario {
  employee_id: string;
  scenario:    "base" | "target" | "stretch";
  base_salary: number;
  bonus:       number;
  equity:      number;
  total_comp:  number;
}

export interface DeptSummary {
  department:   string;
  headcount:    number;
  median_base:  number;
  median_bonus: number;
  median_total: number;
}

export interface LevelSummary {
  level:        string;
  headcount:    number;
  median_base:  number;
  median_bonus: number;
  median_total: number;
}

export interface DashboardSummary {
  profile:   Employee | null;
  scenarios: Scenario[];
  reports:   Employee[];
}

export const getMe           = (): Promise<Employee>        => isDemoMode() ? Promise.resolve(getDemoMe()) : apiClient.get<Employee>("/me").then(r => r.data);
export const listEmployees   = (): Promise<Employee[]>      => isDemoMode() ? Promise.resolve(getDemoEmployees()) : apiClient.get<Employee[]>("/employees").then(r => r.data);
export const getEmployee     = (id: string): Promise<Employee>  => isDemoMode() ? Promise.resolve(getDemoEmployees().find(e => e.employee_id === id) ?? getDemoMe()) : apiClient.get<Employee>(`/employees/${id}`).then(r => r.data);
export const getScenarios    = (id: string): Promise<Scenario[]> => isDemoMode() ? Promise.resolve(getDemoScenarios(id)) : apiClient.get<Scenario[]>(`/employees/${id}/scenarios`).then(r => r.data);
export const getDeptSummary  = (): Promise<DeptSummary[]>   => isDemoMode() ? Promise.resolve(getDemoDeptSummary()) : apiClient.get<DeptSummary[]>("/analytics/by-department").then(r => r.data);
export const getLevelSummary = (): Promise<LevelSummary[]>  => isDemoMode() ? Promise.resolve(getDemoLevelSummary()) : apiClient.get<LevelSummary[]>("/analytics/by-level").then(r => r.data);
export const getDashboard    = (): Promise<DashboardSummary> => isDemoMode() ? Promise.resolve(getDemoDashboard(getDemoMe().employee_id)) : apiClient.get<DashboardSummary>("/dashboard/summary").then(r => r.data);
