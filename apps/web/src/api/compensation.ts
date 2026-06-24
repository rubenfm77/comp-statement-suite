/**
 * Typed API calls for the compensation domain.
 */
import apiClient from "./client";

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

export const getMe           = () => apiClient.get<Employee>("/me").then(r => r.data);
export const listEmployees   = () => apiClient.get<Employee[]>("/employees").then(r => r.data);
export const getEmployee     = (id: string) => apiClient.get<Employee>(`/employees/${id}`).then(r => r.data);
export const getScenarios    = (id: string) => apiClient.get<Scenario[]>(`/employees/${id}/scenarios`).then(r => r.data);
export const getDeptSummary  = () => apiClient.get<DeptSummary[]>("/analytics/by-department").then(r => r.data);
export const getLevelSummary = () => apiClient.get<LevelSummary[]>("/analytics/by-level").then(r => r.data);
export const getDashboard    = () => apiClient.get<DashboardSummary>("/dashboard/summary").then(r => r.data);
