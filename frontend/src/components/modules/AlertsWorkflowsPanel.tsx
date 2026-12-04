"use client";

import React, { useState } from "react";

import { INDUSTRY_PACKS } from "@/data/industryPacks";
import { useHmiStore } from "@/store/useHmiStore";

export function AlertsWorkflowsPanel() {
  const [tab, setTab] = useState<"alerts" | "workflows">("alerts");
  const [dryRunResult, setDryRunResult] = useState<string | null>(null);

  const { activePackId, ghostDiff, setScrubberIndex, setReplaying, closeSheet } =
    useHmiStore();
  const pack = INDUSTRY_PACKS[activePackId];
  const dev = pack.devices[0];
  const anomalySnap = pack.snapshots[pack.anomalyIndex];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "6px" }}>
        <button
          type="button"
          className={`hmi-btn ${tab === "alerts" ? "hmi-btn-primary" : ""}`}
          style={{ justifyContent: "center" }}
          onClick={() => setTab("alerts")}
        >
          Exceptions &amp; Rules
        </button>
        <button
          type="button"
          className={`hmi-btn ${tab === "workflows" ? "hmi-btn-primary" : ""}`}
          style={{ justifyContent: "center" }}
          onClick={() => setTab("workflows")}
        >
          Automations (If-Then)
        </button>
      </div>

      {tab === "alerts" ? (
        <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
          <div
            style={{
              padding: "10px",
              borderRadius: "6px",
              border: "1px solid var(--hmi-alert-border)",
              background: "var(--hmi-alert-bg)",
              display: "flex",
              flexDirection: "column",
              gap: "6px",
            }}
          >
            <div className="font-mono" style={{ fontWeight: 700, color: "var(--hmi-alert)" }}>
              EXCEPTION SPIKE @ {anomalySnap.t}
            </div>
            <div>
              {dev.device_code} mencapai{" "}
              <strong>
                {anomalySnap.primary.toFixed(1)} {dev.unit}
              </strong>{" "}
              (melewati batas {dev.alertThreshold} {dev.unit}) dan berdampak ke{" "}
              {pack.causalChain[1]}.
            </div>
            <button
              type="button"
              onClick={() => {
                setReplaying(false);
                setScrubberIndex(pack.anomalyIndex);
                closeSheet();
              }}
              className="font-mono"
              style={{
                background: "transparent",
                border: "none",
                padding: 0,
                textAlign: "left",
                color: "var(--hmi-alert)",
                fontWeight: 700,
                textDecoration: "underline",
                cursor: "pointer",
                fontSize: "12px",
              }}
            >
              Lompat ke Timeline {anomalySnap.t} →
            </button>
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
            <div style={{ display: "flex", justifyContent: "space-between", fontWeight: 700 }}>
              <span className="font-mono">
                RULE-01 · {dev.device_code} &gt; {dev.alertThreshold} {dev.unit}
              </span>
              <span
                className="font-mono"
                style={{
                  color:
                    ghostDiff?.status === "committed"
                      ? "var(--hmi-ok)"
                      : "var(--hmi-ink-muted)",
                }}
              >
                {ghostDiff?.status === "committed" ? "ACTIVE" : "DRAFT"}
              </span>
            </div>
            <div style={{ color: "var(--hmi-ink-muted)" }}>
              Kirim notifikasi operator &amp; tandai node hilir {pack.causalChain[1]}.
            </div>
          </div>
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
          <div
            style={{
              padding: "10px",
              borderRadius: "6px",
              border: "1px solid var(--hmi-border)",
              background: "var(--hmi-bg)",
              display: "flex",
              flexDirection: "column",
              gap: "6px",
            }}
          >
            <div style={{ fontWeight: 700 }}>WF-01 · Auto-Mitigation Cascade</div>
            <div className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ink-muted)" }}>
              IF {dev.device_code} &gt; {dev.alertThreshold} {dev.unit} FOR 5m
              <br />
              THEN throttle {pack.causalChain[1]} &amp; create incident ticket
            </div>
            <button
              type="button"
              className="hmi-btn"
              onClick={() =>
                setDryRunResult(
                  `Dry-run OK: Idempotency check passed. 1 action queued for ${pack.causalChain[1]}.`
                )
              }
            >
              Jalankan Dry-Run
            </button>
            {dryRunResult && (
              <div className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ok)" }}>
                {dryRunResult}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
