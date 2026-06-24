/**
 * Demo mode — serves bundled JSON data when no API is available.
 * Used when VITE_DEMO_MODE=true or when the API call fails.
 */
import raw from "./data.json";
import type { Employee, Scenario, DeptSummary, LevelSummary, DashboardSummary } from "../api/compensation";

const DEMO_USER = {
  userId:     "USR001",
  username:   "demo",
  role:       "admin",
  employeeId: raw.employees[0].employee_id as string,
};

export function isDemoMode(): boolean {
  return import.meta.env.VITE_DEMO_MODE === "true" || !import.meta.env.VITE_API_URL;
}

export function getDemoToken(): string {
  return "demo-token";
}

export function getDemoUser() {
  return DEMO_USER;
}

export function getDemoMe(): Employee {
  return raw.employees[0] as unknown as Employee;
}

export function getDemoDashboard(employeeId: string): DashboardSummary {
  const emp = (raw.employees.find((e) => e.employee_id === employeeId) ?? raw.employees[0]) as unknown as Employee;
  const scenarios = raw.scenarios.filter((s) => s.employee_id === emp.employee_id) as unknown as Scenario[];
  const reports   = (raw.employees.slice(1, 4)) as unknown as Employee[];
  return { profile: emp, scenarios, reports };
}

export function getDemoEmployees(): Employee[] {
  return raw.employees as unknown as Employee[];
}

export function getDemoScenarios(employeeId: string): Scenario[] {
  return raw.scenarios.filter((s) => s.employee_id === employeeId) as unknown as Scenario[];
}

export function getDemoDeptSummary(): DeptSummary[] {
  return raw.dept_summary as unknown as DeptSummary[];
}

export function getDemoLevelSummary(): LevelSummary[] {
  return raw.level_summary as unknown as LevelSummary[];
}
