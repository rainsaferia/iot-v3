"use client";

import React, { useState } from "react";
import { Activity, LayoutDashboard } from "lucide-react";

import { AIAssistantPanel } from "@/components/ai/AIAssistantPanel";
import { DashboardGrid } from "@/components/dashboard/DashboardGrid";
import type { DashboardConfig, WidgetConfig } from "@/schemas/dashboard";

const INITIAL_DASHBOARD: DashboardConfig = {
  schema_version: "1.0",
  name: "Plant A Operations Overview",
  description: "12-column drag-and-drop IoT monitoring workspace",
  default_time_range: "24h",
  refresh_interval_seconds: 30,
  layout: { columns: 12, row_height: 80, gap: 16 },
  widgets: [
    {
      widget_key: "W-001",
      type: "line_chart",
      title: "Temperature Trend (DEV-001)",
      position: { x: 0, y: 0, w: 6, h: 4 },
      data_binding: {
        source_kind: "telemetry",
        device_ids: ["DEV-001"],
        metrics: ["temperature"],
        aggregation: "avg",
        interval: "1h",
      },
      visual_config: { smooth: true },
    },
    {
      widget_key: "W-002",
      type: "area_chart",
      title: "Humidity Trend (DEV-002)",
      position: { x: 6, y: 0, w: 6, h: 4 },
      data_binding: {
        source_kind: "telemetry",
        device_ids: ["DEV-002"],
        metrics: ["humidity"],
        aggregation: "avg",
        interval: "1h",
      },
      visual_config: { smooth: true },
    },
    {
      widget_key: "W-003",
      type: "metric_card",
      title: "Boiler Temperature KPI",
      position: { x: 0, y: 4, w: 3, h: 2 },
      data_binding: {
        source_kind: "telemetry",
        device_ids: ["DEV-001"],
        metrics: ["temperature"],
        aggregation: "latest",
      },
      visual_config: { unit: "°C" },
    },
    {
      widget_key: "W-004",
      type: "device_list",
      title: "Connected Fleet Status",
      position: { x: 3, y: 4, w: 9, h: 4 },
      data_binding: {
        source_kind: "device_status",
        device_ids: ["DEV-001", "DEV-002", "DEV-006"],
        metrics: [],
      },
      visual_config: {},
    },
  ],
};

export default function HomePage() {
  const [config, setConfig] = useState<DashboardConfig>(INITIAL_DASHBOARD);
  const [isPreview, setIsPreview] = useState(false);

  function handleReorder(widgets: WidgetConfig[]) {
    setConfig((prev) => ({ ...prev, widgets }));
  }

  return (
    <div style={{ minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <header
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          padding: "0.9rem 1.5rem",
          borderBottom: "1px solid #1e293b",
          backgroundColor: "#0f172a",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
          <LayoutDashboard size={20} color="#6366f1" />
          <span style={{ fontWeight: 700, fontSize: "1.05rem" }}>ZORIVA IoT AI Harness</span>
          <span style={{ fontSize: "0.8rem", color: "#94a3b8" }}>• {config.name}</span>
          {isPreview && (
            <span
              style={{
                fontSize: "0.75rem",
                padding: "0.15rem 0.5rem",
                borderRadius: "9999px",
                backgroundColor: "#4338ca",
                color: "#e0e7ff",
                fontWeight: 600,
              }}
            >
              AI Preview Mode
            </span>
          )}
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontSize: "0.8rem", color: "#34d399" }}>
          <Activity size={15} />
          <span>Schema v{config.schema_version} • 12-Col Grid</span>
        </div>
      </header>

      <main
        style={{
          flex: 1,
          display: "grid",
          gridTemplateColumns: "minmax(0, 1fr) 380px",
          gap: "1.25rem",
          padding: "1.25rem",
        }}
      >
        <section>
          <DashboardGrid config={config} onWidgetsReorder={handleReorder} />
        </section>
        <AIAssistantPanel
          token=""
          workspaceId="demo-plant-a"
          onPreviewConfig={(cfg) => {
            setConfig(cfg);
            setIsPreview(true);
          }}
          onDashboardSaved={() => setIsPreview(false)}
        />
      </main>
    </div>
  );
}
