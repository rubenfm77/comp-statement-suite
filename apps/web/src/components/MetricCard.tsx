/**
 * MetricCard — reusable KPI card with value, label, and YoY delta chip.
 */
import React from "react";

interface MetricCardProps {
  label: string;
  value: string;
  delta?: number | null;
  deltaPct?: number | null;
}

function formatDeltaChip(pct: number | null | undefined): {
  text: string;
  colour: string;
} | null {
  if (pct == null) return null;
  const sign = pct >= 0 ? "+" : "";
  return {
    text: `${sign}${pct.toFixed(1)}%`,
    colour: pct >= 0 ? "#16a34a" : "#dc2626",
  };
}

export const MetricCard: React.FC<MetricCardProps> = ({
  label,
  value,
  deltaPct,
}) => {
  const chip = formatDeltaChip(deltaPct);

  return (
    <div
      style={{
        background: "#fff",
        border: "1px solid #e5e7eb",
        borderRadius: 8,
        padding: "16px 20px",
        minWidth: 160,
        flex: 1,
      }}
    >
      <div
        style={{
          fontSize: 13,
          color: "#6b7280",
          marginBottom: 4,
          fontWeight: 500,
        }}
      >
        {label}
      </div>
      <div
        style={{
          fontSize: 22,
          fontWeight: 700,
          color: "#111827",
          marginBottom: chip ? 4 : 0,
        }}
      >
        {value}
      </div>
      {chip && (
        <div
          style={{
            display: "inline-block",
            background: chip.colour + "1a",
            color: chip.colour,
            borderRadius: 12,
            padding: "2px 8px",
            fontSize: 12,
            fontWeight: 600,
          }}
        >
          {chip.text}
        </div>
      )}
    </div>
  );
};

export default MetricCard;
