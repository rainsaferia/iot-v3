"use client";

import React from "react";

import { INDUSTRY_PACKS } from "@/data/industryPacks";
import { useHmiStore } from "@/store/useHmiStore";

export function CausalFlowStrip() {
  const { activePackId, scrubberIndex, selectedDeviceId, selectDevice } = useHmiStore();
  const pack = INDUSTRY_PACKS[activePackId];
  const snapshot = pack.snapshots[scrubberIndex] ?? pack.snapshots[0];
  const isAlert = snapshot?.status === "ALERT";

  const nodes = pack.devices.slice(0, 3);
  const readings = [snapshot.primary, snapshot.secondary, snapshot.tertiary];

  return (
    <section className="hmi-causal-strip" aria-label="Causal Signal Flow">
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "16px",
          minWidth: "660px",
          maxWidth: "1440px",
          margin: "0 auto",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "8px", flexShrink: 0 }}>
          <span
            className="font-mono"
            style={{
              fontSize: "11px",
              fontWeight: 700,
              letterSpacing: "0.05em",
              color: "var(--hmi-ink-muted)",
              textTransform: "uppercase",
            }}
          >
            Causal Flow
          </span>
          <span
            style={{
              fontSize: "12px",
              color: isAlert ? "var(--hmi-alert)" : "var(--hmi-ink-subtle)",
              fontWeight: isAlert ? 600 : 400,
            }}
          >
            {isAlert
              ? `Efek domino terdeteksi: ${nodes[0]?.device_code} memicu lonjakan di ${nodes[1]?.device_code}`
              : "Aliran sistem nominal · klik node untuk sorot konteks AI"}
          </span>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
          {nodes.map((node, i) => {
            const val = readings[i] ?? 0;
            const nodeAlert =
              i === 0 ? isAlert : i === 1 ? val >= node.alertThreshold : false;
            const isSelected = selectedDeviceId === node.device_code;

            return (
              <React.Fragment key={node.device_code}>
                <button
                  type="button"
                  onClick={() =>
                    selectDevice(isSelected ? null : node.device_code)
                  }
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: "8px",
                    padding: "6px 10px",
                    borderRadius: "6px",
                    background: "var(--hmi-surface)",
                    border: isSelected
                      ? "1.5px solid var(--hmi-ai)"
                      : nodeAlert
                        ? "1px solid var(--hmi-alert-border)"
                        : "1px solid var(--hmi-border)",
                    cursor: "pointer",
                    textAlign: "left",
                  }}
                >
                  <span
                    style={{
                      width: "8px",
                      height: "8px",
                      borderRadius: "9999px",
                      background: nodeAlert ? "var(--hmi-alert)" : "var(--hmi-ok)",
                      flexShrink: 0,
                    }}
                  />
                  <div>
                    <div
                      className="font-mono"
                      style={{ fontSize: "11px", color: "var(--hmi-ink-muted)" }}
                    >
                      {node.device_code} · {node.name}
                    </div>
                    <div
                      className="font-mono tabular-nums"
                      style={{
                        fontSize: "12px",
                        fontWeight: 700,
                        color: nodeAlert ? "var(--hmi-alert)" : "var(--hmi-ink)",
                      }}
                    >
                      {val.toFixed(1)} {node.unit}
                    </div>
                  </div>
                </button>

                {i < nodes.length - 1 && (
                  <svg width="42" height="16" style={{ flexShrink: 0 }}>
                    <line
                      x1="2"
                      y1="8"
                      x2="34"
                      y2="8"
                      stroke={
                        i === 0 && isAlert ? "var(--hmi-alert)" : "var(--hmi-ink-subtle)"
                      }
                      strokeWidth="1.5"
                      className={`hmi-flow-line ${i === 0 && isAlert ? "is-fast" : ""}`}
                    />
                    <polygon
                      points="32,4 40,8 32,12"
                      fill={
                        i === 0 && isAlert ? "var(--hmi-alert)" : "var(--hmi-ink-subtle)"
                      }
                    />
                  </svg>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </div>
    </section>
  );
}
