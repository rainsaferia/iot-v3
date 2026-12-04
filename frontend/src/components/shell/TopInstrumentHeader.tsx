"use client";

import React from "react";
import { AlertTriangle, LayoutGrid, MapPin, Menu, Moon, Sparkles, Sun } from "lucide-react";

import { INDUSTRY_PACKS, type IndustryPackId } from "@/data/industryPacks";
import { useHmiStore } from "@/store/useHmiStore";

export function TopInstrumentHeader() {
  const {
    themeMode,
    activePackId,
    canvasViewMode,
    scrubberIndex,
    wsStatus,
    toggleTheme,
    setCanvasViewMode,
    loadIndustryPack,
    setScrubberIndex,
    setReplaying,
    startGhostDiff,
    setGhostPending,
    openSheet,
  } = useHmiStore();

  const pack = INDUSTRY_PACKS[activePackId];
  const snapshot = pack.snapshots[scrubberIndex] ?? pack.snapshots[0];
  const isAlert = snapshot?.status === "ALERT";

  function handleSimulateGhost() {
    startGhostDiff(pack.ghostProposal.prompt);
    setTimeout(() => {
      setGhostPending("demo-approval-001");
    }, 650);
  }

  return (
    <header className="hmi-header">
      <div style={{ display: "flex", alignItems: "center", gap: "10px", flexWrap: "wrap" }}>
        <button
          type="button"
          className="hmi-btn"
          onClick={() => openSheet("packs")}
          aria-label="Open Menu"
          style={{ padding: "5px 8px" }}
        >
          <Menu size={15} />
        </button>

        <select
          aria-label="Industry Workspace Switcher"
          className="hmi-select font-mono"
          value={activePackId}
          onChange={(e) => loadIndustryPack(e.target.value as IndustryPackId)}
          style={{ fontWeight: 600 }}
        >
          {Object.values(INDUSTRY_PACKS).map((p) => (
            <option key={p.id} value={p.id}>
              {p.workspaceLabel}
            </option>
          ))}
        </select>

        <span
          className="font-mono"
          style={{
            fontSize: "12px",
            fontWeight: 600,
            padding: "3px 10px",
            borderRadius: "9999px",
            display: "inline-flex",
            alignItems: "center",
            gap: "6px",
            background: isAlert ? "var(--hmi-alert)" : "var(--hmi-ok-bg)",
            color: isAlert ? "#ffffff" : "var(--hmi-ok)",
          }}
        >
          <span
            style={{
              width: "6px",
              height: "6px",
              borderRadius: "9999px",
              background: "currentColor",
            }}
          />
          {isAlert
            ? `EXCEPTION · ${pack.causalChain[0]} @ ${snapshot.t}`
            : "CALM · ALL NOMINAL"}
        </span>

        <button
          type="button"
          className="font-mono"
          onClick={() => openSheet("workspace")}
          title="Klik untuk Sign In / Pengaturan Koneksi Backend"
          style={{
            fontSize: "11px",
            fontWeight: 600,
            padding: "3px 9px",
            borderRadius: "9999px",
            border: "1px solid var(--hmi-border)",
            background: wsStatus === "connected" ? "var(--hmi-ok-bg)" : "var(--hmi-surface-alt)",
            color:
              wsStatus === "connected"
                ? "var(--hmi-ok)"
                : wsStatus === "disconnected"
                  ? "var(--hmi-alert)"
                  : "var(--hmi-ink-muted)",
            cursor: "pointer",
          }}
        >
          {wsStatus === "connected"
            ? "LIVE WS"
            : wsStatus === "connecting"
              ? "WS CONNECTING..."
              : wsStatus === "disconnected"
                ? "WS RETRYING"
                : "DEMO MODE"}
        </button>
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
        <div
          style={{
            display: "inline-flex",
            borderRadius: "6px",
            border: "1px solid var(--hmi-border)",
            overflow: "hidden",
          }}
        >
          <button
            type="button"
            onClick={() => setCanvasViewMode("grid")}
            style={{
              fontSize: "12px",
              padding: "5px 10px",
              border: "none",
              cursor: "pointer",
              display: "inline-flex",
              alignItems: "center",
              gap: "5px",
              background:
                canvasViewMode === "grid" ? "var(--hmi-ink)" : "var(--hmi-surface)",
              color:
                canvasViewMode === "grid" ? "var(--hmi-surface)" : "var(--hmi-ink-muted)",
              fontWeight: 600,
            }}
          >
            <LayoutGrid size={13} /> Grid
          </button>
          <button
            type="button"
            onClick={() => setCanvasViewMode("spatial")}
            style={{
              fontSize: "12px",
              padding: "5px 10px",
              border: "none",
              cursor: "pointer",
              display: "inline-flex",
              alignItems: "center",
              gap: "5px",
              background:
                canvasViewMode === "spatial" ? "var(--hmi-ink)" : "var(--hmi-surface)",
              color:
                canvasViewMode === "spatial" ? "var(--hmi-surface)" : "var(--hmi-ink-muted)",
              fontWeight: 600,
            }}
          >
            <MapPin size={13} /> Spatial
          </button>
        </div>

        <button
          type="button"
          className="hmi-btn hmi-btn-alert"
          onClick={() => {
            setReplaying(false);
            setScrubberIndex(pack.anomalyIndex);
          }}
        >
          <AlertTriangle size={13} />
          <span>Anomali {pack.snapshots[pack.anomalyIndex]?.t}</span>
        </button>

        <button
          type="button"
          className="hmi-btn"
          style={{
            background: "var(--hmi-ai-bg)",
            borderColor: "var(--hmi-ai-border)",
            color: "var(--hmi-ai)",
          }}
          onClick={handleSimulateGhost}
        >
          <Sparkles size={13} />
          <span>Ghost-Diff AI</span>
        </button>

        <button type="button" className="hmi-btn" onClick={toggleTheme}>
          {themeMode === "daylight" ? <Sun size={13} /> : <Moon size={13} />}
          <span>{themeMode === "daylight" ? "Daylight HMI" : "Night Shift"}</span>
        </button>
      </div>
    </header>
  );
}
