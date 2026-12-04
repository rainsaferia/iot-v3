"use client";

import React, { useState } from "react";

import { approveAction, rejectAction } from "@/services/api";
import { useHmiStore } from "@/store/useHmiStore";

export function AmbientAgentBar() {
  const [traceOpen, setTraceOpen] = useState(false);
  const {
    ghostDiff,
    sseSteps,
    token,
    workspaceId,
    approveGhostDiff,
    rejectGhostDiff,
  } = useHmiStore();

  if (!ghostDiff) return null;

  async function handleApprove() {
    if (token && ghostDiff && ghostDiff.approvalId !== "demo-approval-001") {
      try {
        await approveAction({ token, workspaceId }, ghostDiff.approvalId);
      } catch {
        // Fallback to local state commit if offline
      }
    }
    approveGhostDiff();
  }

  async function handleReject() {
    if (token && ghostDiff && ghostDiff.approvalId !== "demo-approval-001") {
      try {
        await rejectAction({ token, workspaceId }, ghostDiff.approvalId, "Rejected in HMI");
      } catch {
        // Fallback to local state reject if offline
      }
    }
    rejectGhostDiff();
  }

  const statusText =
    ghostDiff.status === "scanning"
      ? `Memeriksa telemetri untuk "${ghostDiff.prompt}"...`
      : ghostDiff.status === "pending"
        ? `Usulan Ghost-Diff siap di kanvas: ${ghostDiff.summary}`
        : "Disetujui & disimpan ke Schema v1.0. Widget & aturan alert aktif.";

  return (
    <div style={{ marginBottom: "14px" }}>
      <div
        style={{
          borderRadius: "8px",
          border: "1px solid var(--hmi-ai-border)",
          background: "var(--hmi-ai-bg)",
          padding: "10px 14px",
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "10px",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "10px", minWidth: 0 }}>
          <span
            style={{
              width: "9px",
              height: "9px",
              borderRadius: "9999px",
              background: ghostDiff.status === "committed" ? "var(--hmi-ok)" : "var(--hmi-ai)",
              flexShrink: 0,
            }}
          />
          <div style={{ fontSize: "12px", lineHeight: 1.4 }}>
            <strong style={{ color: "var(--hmi-ai)" }}>ZORIVA Spatial Agent</strong>
            <span style={{ marginLeft: "8px", color: "var(--hmi-ink)" }}>{statusText}</span>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <button
            type="button"
            className="font-mono"
            onClick={() => setTraceOpen((v) => !v)}
            style={{
              background: "transparent",
              border: "none",
              color: "var(--hmi-ai)",
              textDecoration: "underline",
              cursor: "pointer",
              fontSize: "12px",
            }}
          >
            SSE Trace ({sseSteps.length})
          </button>

          {ghostDiff.status === "pending" && (
            <div style={{ display: "flex", gap: "6px" }}>
              <button type="button" className="hmi-btn" onClick={handleReject}>
                Tolak
              </button>
              <button type="button" className="hmi-btn hmi-btn-ai" onClick={handleApprove}>
                Approve &amp; Terapkan
              </button>
            </div>
          )}
        </div>
      </div>

      {traceOpen && sseSteps.length > 0 && (
        <div
          className="font-mono"
          style={{
            marginTop: "6px",
            borderRadius: "6px",
            border: "1px solid var(--hmi-border)",
            background: "var(--hmi-surface)",
            padding: "8px 12px",
            fontSize: "11px",
            color: "var(--hmi-ink-muted)",
            display: "flex",
            flexDirection: "column",
            gap: "4px",
          }}
        >
          {sseSteps.map((s, i) => (
            <div key={i}>
              [{s.timestamp}] {s.event} → {s.label}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
