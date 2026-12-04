"use client";

import React from "react";
import { Download } from "lucide-react";

import { INDUSTRY_PACKS } from "@/data/industryPacks";
import { useHmiStore } from "@/store/useHmiStore";

export function InsightsReportsPanel() {
  const { activePackId } = useHmiStore();
  const pack = INDUSTRY_PACKS[activePackId];

  const avgToday =
    pack.snapshots.reduce((s, x) => s + x.primary, 0) / pack.snapshots.length;
  const avgPrev =
    pack.snapshots.reduce((s, x) => s + x.baseline, 0) / pack.snapshots.length;
  const peak = Math.max(...pack.snapshots.map((x) => x.primary));
  const unit = pack.devices[0]?.unit ?? "";

  function exportCsv() {
    const header = "timestamp,primary,baseline,secondary,tertiary,status\n";
    const rows = pack.snapshots
      .map((s) => `${s.t},${s.primary},${s.baseline},${s.secondary},${s.tertiary},${s.status}`)
      .join("\n");
    const blob = new Blob([header + rows], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `zoriva-${pack.id}-telemetry-report.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "8px" }}>
        <div
          style={{
            padding: "10px",
            borderRadius: "6px",
            border: "1px solid var(--hmi-border)",
            background: "var(--hmi-bg)",
          }}
        >
          <div className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ink-subtle)" }}>
            AVG TODAY
          </div>
          <div className="font-mono tabular-nums" style={{ fontSize: "16px", fontWeight: 700, marginTop: "2px" }}>
            {avgToday.toFixed(1)} {unit}
          </div>
        </div>
        <div
          style={{
            padding: "10px",
            borderRadius: "6px",
            border: "1px solid var(--hmi-border)",
            background: "var(--hmi-bg)",
          }}
        >
          <div className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ink-subtle)" }}>
            AVG PREV 24H
          </div>
          <div className="font-mono tabular-nums" style={{ fontSize: "16px", fontWeight: 700, marginTop: "2px" }}>
            {avgPrev.toFixed(1)} {unit}
          </div>
        </div>
      </div>

      <div
        style={{
          padding: "10px",
          borderRadius: "6px",
          border: "1px solid var(--hmi-border)",
          background: "var(--hmi-bg)",
          display: "flex",
          flexDirection: "column",
          gap: "4px",
        }}
      >
        <div className="font-mono" style={{ fontWeight: 700, fontSize: "11px", color: "var(--hmi-ink-subtle)" }}>
          AI EXECUTIVE SUMMARY
        </div>
        <div style={{ lineHeight: 1.45 }}>
          Terjadi 1 deviasi utama pada pukul{" "}
          <strong>{pack.snapshots[pack.anomalyIndex]?.t}</strong> dengan puncak{" "}
          <strong>
            {peak.toFixed(1)} {unit}
          </strong>
          . Rata-rata operasional hari ini{" "}
          {avgToday >= avgPrev ? "naik" : "turun"}{" "}
          <strong>{Math.abs(avgToday - avgPrev).toFixed(1)} {unit}</strong> dibanding periode sebelumnya.
        </div>
      </div>

      <button type="button" className="hmi-btn hmi-btn-primary" onClick={exportCsv}>
        <Download size={14} /> Ekspor Laporan Compliance (CSV)
      </button>
    </div>
  );
}
