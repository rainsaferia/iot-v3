"use client";

import React from "react";
import { X } from "lucide-react";

import { useHmiStore, type SheetId } from "@/store/useHmiStore";
import { AssetsFleetPanel } from "@/components/modules/AssetsFleetPanel";
import { DataConnectorsPanel } from "@/components/modules/DataConnectorsPanel";
import { AlertsWorkflowsPanel } from "@/components/modules/AlertsWorkflowsPanel";
import { InsightsReportsPanel } from "@/components/modules/InsightsReportsPanel";
import { AIHarnessPanel } from "@/components/modules/AIHarnessPanel";
import { IndustryPacksPanel } from "@/components/modules/IndustryPacksPanel";
import { WorkspaceSettingsPanel } from "@/components/modules/WorkspaceSettingsPanel";

const SHEET_META: Record<Exclude<SheetId, null>, { kicker: string; title: string }> = {
  fleet: { kicker: "HIERARCHY & SPATIAL REGISTRY", title: "Assets & Fleet" },
  connectors: { kicker: "MULTI-PROTOCOL INGESTION", title: "Data & Connectors" },
  workflows: { kicker: "CALM-BY-EXCEPTION ENGINE", title: "Alerts & Workflows" },
  reports: { kicker: "ANALYTICS & COMPLIANCE", title: "Insights & Reports" },
  ai_harness: { kicker: "HUMAN-IN-THE-LOOP GOVERNANCE", title: "AI Harness & Audit" },
  packs: { kicker: "CROSS-INDUSTRY SCHEMA v1.0", title: "Industry Starter Packs" },
  workspace: { kicker: "MULTI-TENANT & RBAC", title: "Workspace & Access" },
};

export function ContextualSheet() {
  const { activeSheet, railExpanded, closeSheet } = useHmiStore();
  if (!activeSheet) return null;

  const meta = SHEET_META[activeSheet];

  return (
    <aside
      className={`hmi-sheet ${railExpanded ? "rail-expanded" : ""}`}
      aria-label={meta.title}
    >
      <div className="hmi-sheet-header">
        <div>
          <div
            className="font-mono"
            style={{ fontSize: "11px", color: "var(--hmi-ink-subtle)", letterSpacing: "0.04em" }}
          >
            {meta.kicker}
          </div>
          <h2 style={{ margin: 0, fontSize: "14px", fontWeight: 700 }}>{meta.title}</h2>
        </div>
        <button
          type="button"
          className="hmi-btn"
          onClick={closeSheet}
          aria-label="Close panel"
          style={{ padding: "4px 6px" }}
        >
          <X size={14} />
        </button>
      </div>

      <div className="hmi-sheet-body">
        {activeSheet === "fleet" && <AssetsFleetPanel />}
        {activeSheet === "connectors" && <DataConnectorsPanel />}
        {activeSheet === "workflows" && <AlertsWorkflowsPanel />}
        {activeSheet === "reports" && <InsightsReportsPanel />}
        {activeSheet === "ai_harness" && <AIHarnessPanel />}
        {activeSheet === "packs" && <IndustryPacksPanel />}
        {activeSheet === "workspace" && <WorkspaceSettingsPanel />}
      </div>
    </aside>
  );
}
