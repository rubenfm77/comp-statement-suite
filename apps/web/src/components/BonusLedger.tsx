/**
 * BonusLedger — earned vs paid + deferred schedule using recharts BarChart.
 */
import React, { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { BonusAward, BonusPayment, ForwardPipelineEntry } from "../api/compensation";

interface BonusLedgerProps {
  awards: BonusAward[];
  payments: BonusPayment[];
  pipeline: ForwardPipelineEntry[];
}

function fmtEur(value: number): string {
  return `€${value.toLocaleString("en-EU", { maximumFractionDigits: 0 })}`;
}

export const BonusLedger: React.FC<BonusLedgerProps> = ({
  awards,
  payments,
  pipeline,
}) => {
  const [tab, setTab] = useState<"earned" | "deferred">("earned");

  // ── Earned vs Paid data ───────────────────────────────────────────────────
  const earnedByPerfYear: Record<number, number> = {};
  for (const award of awards) {
    earnedByPerfYear[award.performance_year] =
      (earnedByPerfYear[award.performance_year] ?? 0) + award.gross_amount;
  }

  const paidByPayYear: Record<number, number> = {};
  for (const pmt of payments) {
    if (pmt.status === "paid") {
      paidByPayYear[pmt.payment_year] =
        (paidByPayYear[pmt.payment_year] ?? 0) + pmt.amount;
    }
  }

  const earnedYears = Array.from(
    new Set([
      ...Object.keys(earnedByPerfYear).map(Number),
      ...Object.keys(paidByPayYear).map(Number),
    ])
  ).sort();

  const earnedChartData = earnedYears.map((yr) => ({
    year: yr,
    "Earned (Awarded)": earnedByPerfYear[yr] ?? 0,
    Paid: paidByPayYear[yr] ?? 0,
  }));

  // ── Deferred schedule data ────────────────────────────────────────────────
  const scheduledByYear: Record<number, number> = {};
  for (const entry of pipeline) {
    scheduledByYear[entry.payment_year] =
      (scheduledByYear[entry.payment_year] ?? 0) + entry.amount;
  }

  const allPayYears = Array.from(
    new Set([
      ...Object.keys(paidByPayYear).map(Number),
      ...Object.keys(scheduledByYear).map(Number),
    ])
  ).sort();

  const deferredChartData = allPayYears.map((yr) => ({
    year: yr,
    Paid: paidByPayYear[yr] ?? 0,
    "Scheduled (Future)": scheduledByYear[yr] ?? 0,
  }));

  const tabStyle = (active: boolean): React.CSSProperties => ({
    padding: "8px 20px",
    cursor: "pointer",
    border: "none",
    borderBottom: active ? "2px solid #2563eb" : "2px solid transparent",
    background: "none",
    fontWeight: active ? 700 : 400,
    color: active ? "#2563eb" : "#6b7280",
    fontSize: 14,
  });

  return (
    <div>
      <div style={{ display: "flex", borderBottom: "1px solid #e5e7eb", marginBottom: 20 }}>
        <button style={tabStyle(tab === "earned")} onClick={() => setTab("earned")}>
          Earned vs Paid
        </button>
        <button style={tabStyle(tab === "deferred")} onClick={() => setTab("deferred")}>
          Deferred Schedule
        </button>
      </div>

      {tab === "earned" && (
        <div>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={earnedChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="year" />
              <YAxis tickFormatter={fmtEur} width={90} />
              <Tooltip formatter={(value: number) => fmtEur(value)} />
              <Legend />
              <Bar dataKey="Earned (Awarded)" fill="#2563eb" />
              <Bar dataKey="Paid" fill="#16a34a" />
            </BarChart>
          </ResponsiveContainer>

          <h4 style={{ marginTop: 24, marginBottom: 12 }}>Award Summary</h4>
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
            <thead>
              <tr style={{ borderBottom: "2px solid #e5e7eb" }}>
                {["Award ID", "Perf. Year", "Gross Awarded", "Paid", "Scheduled"].map(
                  (h) => (
                    <th key={h} style={{ textAlign: "left", padding: "8px 12px", fontWeight: 600 }}>
                      {h}
                    </th>
                  )
                )}
              </tr>
            </thead>
            <tbody>
              {awards
                .slice()
                .sort((a, b) => a.performance_year - b.performance_year)
                .map((award) => {
                  const paid = payments
                    .filter((p) => p.award_id === award.award_id && p.status === "paid")
                    .reduce((s, p) => s + p.amount, 0);
                  const scheduled = payments
                    .filter((p) => p.award_id === award.award_id && p.status === "scheduled")
                    .reduce((s, p) => s + p.amount, 0);
                  return (
                    <tr
                      key={award.award_id}
                      style={{ borderBottom: "1px solid #f3f4f6" }}
                    >
                      <td style={{ padding: "8px 12px", color: "#6b7280" }}>
                        {award.award_id}
                      </td>
                      <td style={{ padding: "8px 12px" }}>{award.performance_year}</td>
                      <td style={{ padding: "8px 12px" }}>{fmtEur(award.gross_amount)}</td>
                      <td style={{ padding: "8px 12px", color: "#16a34a" }}>{fmtEur(paid)}</td>
                      <td style={{ padding: "8px 12px", color: "#d97706" }}>
                        {fmtEur(scheduled)}
                      </td>
                    </tr>
                  );
                })}
            </tbody>
          </table>
        </div>
      )}

      {tab === "deferred" && (
        <div>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={deferredChartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
              <XAxis dataKey="year" />
              <YAxis tickFormatter={fmtEur} width={90} />
              <Tooltip formatter={(value: number) => fmtEur(value)} />
              <Legend />
              <Bar dataKey="Paid" fill="#16a34a" stackId="a" />
              <Bar dataKey="Scheduled (Future)" fill="#d97706" stackId="a" />
            </BarChart>
          </ResponsiveContainer>

          <h4 style={{ marginTop: 24, marginBottom: 12 }}>Upcoming Payments</h4>
          {pipeline.length === 0 ? (
            <p style={{ color: "#6b7280" }}>No future scheduled payments.</p>
          ) : (
            <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 14 }}>
              <thead>
                <tr style={{ borderBottom: "2px solid #e5e7eb" }}>
                  {["Payment Year", "Perf. Year", "Award ID", "Amount"].map((h) => (
                    <th
                      key={h}
                      style={{ textAlign: "left", padding: "8px 12px", fontWeight: 600 }}
                    >
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {pipeline.map((entry) => (
                  <tr
                    key={`${entry.award_id}-${entry.payment_year}`}
                    style={{ borderBottom: "1px solid #f3f4f6" }}
                  >
                    <td style={{ padding: "8px 12px" }}>{entry.payment_year}</td>
                    <td style={{ padding: "8px 12px" }}>{entry.performance_year}</td>
                    <td style={{ padding: "8px 12px", color: "#6b7280" }}>
                      {entry.award_id}
                    </td>
                    <td style={{ padding: "8px 12px", color: "#d97706" }}>
                      {fmtEur(entry.amount)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
};

export default BonusLedger;
