"use client";

import React, { useEffect } from "react";

import { AmbientAgentBar } from "@/components/ai/AmbientAgentBar";
import { SpatialIntentBar } from "@/components/ai/SpatialIntentBar";
import { CausalFlowStrip } from "@/components/canvas/CausalFlowStrip";
import { SpatialZoneView } from "@/components/canvas/SpatialZoneView";
import { TimeScrubberBar } from "@/components/canvas/TimeScrubberBar";
import { DashboardGrid } from "@/components/dashboard/DashboardGrid";
import { ContextualSheet } from "@/components/shell/ContextualSheet";
import { PrecisionRail } from "@/components/shell/PrecisionRail";
import { TopInstrumentHeader } from "@/components/shell/TopInstrumentHeader";
import { useLiveTelemetryWS } from "@/hooks/useLiveTelemetryWS";
import { useHmiStore } from "@/store/useHmiStore";

export default function HomePage() {
  useLiveTelemetryWS();
  const {
    themeMode,
    canvasViewMode,
    dashboardConfig,
    setDashboardWidgets,
  } = useHmiStore();

  useEffect(() => {
    document.documentElement.setAttribute("data-hmi-theme", themeMode);
  }, [themeMode]);

  return (
    <div className="hmi-shell">
      <PrecisionRail />
      <ContextualSheet />

      <div className="hmi-workspace">
        <TopInstrumentHeader />
        <CausalFlowStrip />

        <main className="hmi-canvas">
          <AmbientAgentBar />
          {canvasViewMode === "grid" ? (
            <DashboardGrid
              config={dashboardConfig}
              onWidgetsReorder={setDashboardWidgets}
            />
          ) : (
            <SpatialZoneView />
          )}
        </main>

        <SpatialIntentBar />
        <TimeScrubberBar />
      </div>
    </div>
  );
}
