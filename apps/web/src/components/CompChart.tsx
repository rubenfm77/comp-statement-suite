/**
 * CompChart — recharts LineChart for KPI evolution over years.
 */
import React, { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { CompensationRecord } from "../api/compensation";

interface CompChartProps {
  history: CompensationRecord[];
  /** When true, render a stacked BarChart instead of a LineChart */
  stacked?: boolean;
}

const COMPONENTS: { key: keyof CompensationRecord; label: string; colour: string }[] = [
  { key: "base_salary", label: "Base Salary", colour: "#2563eb" },
  { key: "bonus_paid", label: "Bonus Paid", colour: "#16a34a" },
  { key: "car_allowance", label: "Car Allowance", colour: "#d97706" },
  { key: "healthcare", label: "Healthcare", colour: "#7c3aed" },
  { key: "pension", label: "Pension", colour: "#db2777" },
  { key: "total_comp", label: "Total Comp", colour: "#0f172a" },
];

function fmtEur(value: number): string {
  return `€${value.toLocaleString("en-EU", { maximumFractionDigits: 0 })}`;
}

const STACK_COMPONENTS = COMPONENTS.filter((c) => c.key !== "total_comp");

export const CompChart: React.FC<CompChartProps> = ({ history, stacked = false }) => {
  const [selected, setSelected] = useState<Set<string>>(
    new Set(["base_salary", "bonus_paid", "total_comp"])
  );

  const toggleComponent = (key: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(key)) {
        next.delete(key);
      } else {
        next.add(key);
      }
      return next;
    });
  };

  const chartData = history.map((r) => ({
    year: r.year,
    base_salary: r.base_salary,
    bonus_paid: r.bonus_paid,
    car_allowance: r.car_allowance,
    healthcare: r.healthcare,
    pension: r.pension,
    total_comp: r.total_comp,
  }));

  if (stacked) {
    return (
      <ResponsiveContainer width="100%" height={320}>
        <BarChart data={chartData} layout="vertical">
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis type="number" tickFormatter={fmtEur} width={90} />
          <YAxis type="category" dataKey="year" width={40} />
          <Tooltip formatter={(value: number) => fmtEur(value)} />
          <Legend />
          {STACK_COMPONENTS.map((c) => (
            <Bar key={c.key} dataKey={c.key} name={c.label} stackId="a" fill={c.colour} />
          ))}
        </BarChart>
      </ResponsiveContainer>
    );
  }

  return (
    <div>
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 16 }}>
        {COMPONENTS.map((c) => (
          <button
            key={c.key}
            onClick={() => toggleComponent(c.key)}
            style={{
              padding: "4px 12px",
              borderRadius: 16,
              border: `2px solid ${c.colour}`,
              background: selected.has(c.key) ? c.colour : "transparent",
              color: selected.has(c.key) ? "#fff" : c.colour,
              cursor: "pointer",
              fontSize: 13,
              fontWeight: 500,
            }}
          >
            {c.label}
          </button>
        ))}
      </div>
      <ResponsiveContainer width="100%" height={320}>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis dataKey="year" />
          <YAxis tickFormatter={(v: number) => fmtEur(v)} width={90} />
          <Tooltip formatter={(value: number) => fmtEur(value)} />
          <Legend />
          {COMPONENTS.filter((c) => selected.has(c.key)).map((c) => (
            <Line
              key={c.key}
              type="monotone"
              dataKey={c.key}
              name={c.label}
              stroke={c.colour}
              strokeWidth={2}
              dot={{ r: 4 }}
              activeDot={{ r: 6 }}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

export default CompChart;
