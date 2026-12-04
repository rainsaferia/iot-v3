"use client";

import React from "react";

import { INDUSTRY_PACKS } from "@/data/industryPacks";
import { useHmiStore } from "@/store/useHmiStore";

export function AIHarnessPanel() {
  const {
    activePackId,
    ghostDiff,
    sseSteps,
    approveGhostDiff,
    rejectGhostDiff,
    startGhostDiff,
    setGhostPending,
    closeSheet,
  } = useHmiStore();
  const pack = INDUSTRY_PACKS[activePackId];

  function handleRunSimulation() {
    closeSheet();
    startGhostDiff(pack.ghostProposal.prompt);
    setTimeout(() => setGhostPending("demo-approval-001"), 650);
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
      {ghostDiff?.status === "pending" ? (
        <div
          style={{
            padding: "12px",
            borderRadius: "6px",
            border: "1px solid var(--hmi-ai-border)",
            background: "var(--hmi-ai-bg)",
            display: "flex",
            flexDirection: "column",
            gap: "8px",
          }}
        >
          <div className="font-mono" style={{ fontWeight: 700, color: "var(--hmi-ai)" }}>
            PENDING APPROVAL • RISK: {ghostDiff.riskLevel}
          </div>
          <div>{ghostDiff.summary}</div>
          <div style={{ display: "flex", gap: "8px" }}>
            <button
              type="button"
              className="hmi-btn hmi-btn-ai"
              onClick={() => {
                approveGhostDiff();
                closeSheet();
              }}
            >
              Approve &amp; Terapkan
            </button>
            <button
              type="button"
              className="hmi-btn"
              onClick={() => {
                rejectGhostDiff();
                closeSheet();
              }}
            >
              Tolak
            </button>
          </div>
        </div>
      ) : (
        <div
          style={{
            padding: "10px",
            borderRadius: "6px",
            border: "1px solid var(--hmi-border)",
            background: "var(--hmi-bg)",
            display: "flex",
            flexDirection: "column",
            gap: "8px",
          }}
        >
          <div style={{ color: "var(--hmi-ink-muted)" }}>
            Tidak ada antrean approval AI saat ini.
          </div>
          <button type="button" className="hmi-btn hmi-btn-ai" onClick={handleRunSimulation}>
            Simulasi Ghost-Diff Proposal →
          </button>
        </div>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
        <div className="font-mono" style={{ fontSize: "11px", fontWeight: 700, color: "var(--hmi-ink-subtle)" }}>
          GUARDRAILS &amp; POLICIES
        </div>
        <div
          className="font-mono"
          style={{
            padding: "10px",
            borderRadius: "6px",
            border: "1px solid var(--hmi-border)",
            background: "var(--hmi-bg)",
            fontSize: "11px",
            color: "var(--hmi-ink-muted)",
            lineHeight: 1.5,
          }}
        >
          • Schema v1.0 Strict Validation (No executable JS)
          <br />• Human-in-the-loop gate for MEDIUM/HIGH writes
          <br />• Workspace isolation via X-Workspace-Id + RBAC
        </div>
      </div>

      {sseSteps.length > 0 && (
        <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
          <div className="font-mono" style={{ fontSize: "11px", fontWeight: 700, color: "var(--hmi-ink-subtle)" }}>
            EXECUTION AUDIT LOG
          </div>
          {sseSteps.map((s, i) => (
            <div
              key={i}
              className="font-mono"
              style={{
                padding: "6px 8px",
                borderRadius: "4px",
                background: "var(--hmi-bg)",
                border: "1px solid var(--hmi-border)",
                fontSize: "11px",
              }}
            >
              [{s.timestamp}] {s.label}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
