"use client";

import React from "react";
import {
  Activity,
  BarChart3,
  BellRing,
  Cpu,
  Layers,
  LayoutGrid,
  PanelLeftClose,
  PanelLeftOpen,
  Settings2,
  ShieldCheck,
  Workflow,
} from "lucide-react";

import { INDUSTRY_PACKS } from "@/data/industryPacks";
import { useHmiStore, type SheetId } from "@/store/useHmiStore";

interface NavItem {
  id: SheetId | "canvas";
  label: string;
  icon: React.ReactNode;
}

const PRIMARY_NAV: NavItem[] = [
  { id: "canvas", label: "Operations Canvas", icon: <LayoutGrid size={18} /> },
  { id: "fleet", label: "Assets & Fleet", icon: <Cpu size={18} /> },
  { id: "connectors", label: "Data & Connectors", icon: <Workflow size={18} /> },
  { id: "workflows", label: "Alerts & Workflows", icon: <BellRing size={18} /> },
  { id: "reports", label: "Insights & Reports", icon: <BarChart3 size={18} /> },
  { id: "ai_harness", label: "AI Harness", icon: <ShieldCheck size={18} /> },
  { id: "packs", label: "Industry Packs", icon: <Layers size={18} /> },
];

export function PrecisionRail() {
  const {
    railExpanded,
    activeSheet,
    activePackId,
    scrubberIndex,
    ghostDiff,
    toggleRail,
    openSheet,
    closeSheet,
  } = useHmiStore();

  const pack = INDUSTRY_PACKS[activePackId];
  const snapshot = pack.snapshots[scrubberIndex] ?? pack.snapshots[0];
  const hasException = snapshot?.status === "ALERT";
  const hasPendingApproval = ghostDiff?.status === "pending";

  return (
    <aside className={`hmi-rail ${railExpanded ? "is-expanded" : ""}`}>
      <div>
        <div className="hmi-rail-brand">
          <div className="hmi-rail-logo">
            <Activity size={15} />
          </div>
          <div className="hmi-rail-label">
            <div style={{ fontWeight: 700, fontSize: "13px", lineHeight: 1.1 }}>ZORIVA</div>
            <div className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ink-subtle)" }}>
              IoT AI Harness
            </div>
          </div>
        </div>

        <nav className="hmi-rail-nav" aria-label="Navigasi Utama ZORIVA">
          {PRIMARY_NAV.map((item) => {
            const isActive =
              item.id === "canvas" ? activeSheet === null : activeSheet === item.id;
            return (
              <button
                key={item.id}
                type="button"
                title={item.label}
                onClick={() => {
                  if (item.id === "canvas") {
                    closeSheet();
                  } else {
                    openSheet(item.id);
                  }
                }}
                className={`hmi-rail-btn ${isActive ? "is-active" : ""}`}
              >
                <span style={{ flexShrink: 0, display: "flex" }}>{item.icon}</span>
                <span className="hmi-rail-label">{item.label}</span>
                {item.id === "workflows" && hasException && (
                  <span className="hmi-rail-dot" aria-label="Active Exception" />
                )}
                {item.id === "ai_harness" && hasPendingApproval && (
                  <span className="hmi-rail-badge font-mono">1</span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      <div
        className="hmi-rail-nav"
        style={{ borderTop: "1px solid var(--hmi-border)" }}
      >
        <button
          type="button"
          title="Workspace & Access (RBAC)"
          onClick={() => openSheet("workspace")}
          className={`hmi-rail-btn ${activeSheet === "workspace" ? "is-active" : ""}`}
        >
          <span style={{ flexShrink: 0, display: "flex" }}>
            <Settings2 size={18} />
          </span>
          <span className="hmi-rail-label">Workspace &amp; Access</span>
        </button>

        <button
          type="button"
          title={railExpanded ? "Collapse Rail" : "Expand Rail"}
          onClick={toggleRail}
          className="hmi-rail-btn"
        >
          <span style={{ flexShrink: 0, display: "flex" }}>
            {railExpanded ? <PanelLeftClose size={18} /> : <PanelLeftOpen size={18} />}
          </span>
          <span className="hmi-rail-label font-mono">
            {railExpanded ? "Collapse Rail" : "Expand Rail"}
          </span>
        </button>
      </div>
    </aside>
  );
}
