"use client";

import { create } from "zustand";
import {
  INDUSTRY_PACKS,
  type IndustryPackId,
  type SpatialDeviceMeta,
} from "@/data/industryPacks";
import {
  ZorivaDashboardConfigSchema,
  type DashboardConfig,
  type WidgetConfig,
} from "@/schemas/dashboard";

export type ThemeMode = "daylight" | "night";
export type SheetId =
  | null
  | "fleet"
  | "connectors"
  | "workflows"
  | "reports"
  | "ai_harness"
  | "packs"
  | "workspace";

export type CanvasViewMode = "grid" | "spatial";
export type WsStreamStatus = "demo" | "connecting" | "connected" | "disconnected";

export interface LiveTelemetrySample {
  device_id: string;
  timestamp: string;
  metrics: Record<string, number>;
  units?: Record<string, string>;
}

export interface GhostDiffState {
  status: "scanning" | "pending" | "committed";
  prompt: string;
  approvalId: string;
  summary: string;
  riskLevel: string;
  addedWidget: WidgetConfig;
  thresholdOverlay: {
    widgetKey: string;
    value: number;
    label: string;
  };
}

export interface ExecutionTraceStep {
  event: string;
  label: string;
  timestamp: string;
}

interface HmiState {
  themeMode: ThemeMode;
  railExpanded: boolean;
  activeSheet: SheetId;
  canvasViewMode: CanvasViewMode;
  activePackId: IndustryPackId;
  dashboardConfig: DashboardConfig;
  customDevices: SpatialDeviceMeta[];
  selectedDeviceId: string | null;
  scrubberIndex: number;
  isReplaying: boolean;
  ghostDiff: GhostDiffState | null;
  sseSteps: ExecutionTraceStep[];
  workspaceId: string;
  token: string;
  refreshToken: string;
  userEmail: string | null;
  userRole: "Admin" | "IoT Engineer" | "Operator" | "Analyst";
  wsStatus: WsStreamStatus;
  liveTelemetryMap: Record<string, LiveTelemetrySample>;

  toggleTheme: () => void;
  toggleRail: () => void;
  openSheet: (sheet: SheetId) => void;
  closeSheet: () => void;
  setCanvasViewMode: (mode: CanvasViewMode) => void;
  loadIndustryPack: (packId: IndustryPackId) => void;
  setDashboardWidgets: (widgets: WidgetConfig[]) => void;
  addCustomDevice: (device: SpatialDeviceMeta) => void;
  selectDevice: (deviceId: string | null) => void;
  setScrubberIndex: (idx: number) => void;
  setReplaying: (playing: boolean) => void;
  startGhostDiff: (prompt: string) => void;
  setGhostPending: (approvalId?: string) => void;
  approveGhostDiff: () => void;
  rejectGhostDiff: () => void;
  pushTraceStep: (step: ExecutionTraceStep) => void;
  clearTraceSteps: () => void;
  setAuth: (token: string, workspaceId: string, userRole?: HmiState["userRole"]) => void;
  setAuthSession: (params: {
    token: string;
    refreshToken?: string;
    workspaceId: string;
    userEmail?: string | null;
    userRole?: HmiState["userRole"];
  }) => void;
  signOut: () => void;
  setWsStatus: (status: WsStreamStatus) => void;
  ingestLiveTelemetry: (sample: LiveTelemetrySample) => void;
}

const DEFAULT_PACK = INDUSTRY_PACKS.manufacturing;

export const useHmiStore = create<HmiState>((set, get) => ({
  themeMode: "daylight",
  railExpanded: false,
  activeSheet: null,
  canvasViewMode: "grid",
  activePackId: "manufacturing",
  dashboardConfig: DEFAULT_PACK.dashboard,
  customDevices: [],
  selectedDeviceId: null,
  scrubberIndex: 5, // Calm 10:30 start for Calm-by-Exception contrast
  isReplaying: false,
  ghostDiff: null,
  sseSteps: [],
  workspaceId: "demo-plant-a",
  token: "",
  refreshToken: "",
  userEmail: null,
  userRole: "IoT Engineer",
  wsStatus: "demo",
  liveTelemetryMap: {},

  toggleTheme: () =>
    set((s) => {
      const next: ThemeMode = s.themeMode === "daylight" ? "night" : "daylight";
      if (typeof document !== "undefined") {
        document.documentElement.setAttribute("data-hmi-theme", next);
      }
      return { themeMode: next };
    }),

  toggleRail: () => set((s) => ({ railExpanded: !s.railExpanded })),

  openSheet: (sheet) =>
    set((s) => ({
      activeSheet: s.activeSheet === sheet ? null : sheet,
    })),

  closeSheet: () => set({ activeSheet: null }),

  setCanvasViewMode: (mode) => set({ canvasViewMode: mode }),

  loadIndustryPack: (packId) => {
    const pack = INDUSTRY_PACKS[packId];
    const parsed = ZorivaDashboardConfigSchema.safeParse(pack.dashboard);
    set({
      activePackId: packId,
      dashboardConfig: parsed.success ? parsed.data : pack.dashboard,
      customDevices: [],
      selectedDeviceId: null,
      scrubberIndex: 5,
      isReplaying: false,
      ghostDiff: null,
      sseSteps: [],
      workspaceId: pack.workspaceLabel,
    });
  },

  setDashboardWidgets: (widgets) =>
    set((s) => ({
      dashboardConfig: { ...s.dashboardConfig, widgets },
    })),

  addCustomDevice: (device) =>
    set((s) => ({
      customDevices: [device, ...s.customDevices],
    })),

  selectDevice: (deviceId) => set({ selectedDeviceId: deviceId }),

  setScrubberIndex: (idx) => set({ scrubberIndex: Math.max(0, Math.min(20, idx)) }),

  setReplaying: (playing) => set({ isReplaying: playing }),

  startGhostDiff: (prompt) => {
    const pack = INDUSTRY_PACKS[get().activePackId];
    const now = new Date().toLocaleTimeString();
    set({
      isReplaying: false,
      scrubberIndex: pack.anomalyIndex,
      sseSteps: [
        {
          event: "execution.started",
          label: `AGT-001 inspecting ${get().selectedDeviceId || pack.causalChain[0]} for "${prompt}"`,
          timestamp: now,
        },
      ],
      ghostDiff: {
        status: "scanning",
        prompt,
        approvalId: "demo-approval-001",
        summary: pack.ghostProposal.summary,
        riskLevel: "MEDIUM",
        addedWidget: pack.ghostProposal.addedWidget,
        thresholdOverlay: {
          widgetKey: "W-001",
          value: pack.ghostProposal.thresholdValue,
          label: pack.ghostProposal.thresholdLabel,
        },
      },
    });
  },

  setGhostPending: (approvalId) =>
    set((s) => {
      if (!s.ghostDiff) return s;
      const now = new Date().toLocaleTimeString();
      return {
        sseSteps: [
          ...s.sseSteps,
          {
            event: "tool.completed",
            label: `validate_dashboard(schema="v1.0") → +1 Widget (${s.ghostDiff.addedWidget.widget_key}) & Threshold Overlay • RISK: MEDIUM`,
            timestamp: now,
          },
        ],
        ghostDiff: {
          ...s.ghostDiff,
          status: "pending",
          approvalId: approvalId ?? s.ghostDiff.approvalId,
        },
      };
    }),

  approveGhostDiff: () =>
    set((s) => {
      if (!s.ghostDiff) return s;
      const existing = s.dashboardConfig.widgets.filter(
        (w) => w.widget_key !== s.ghostDiff?.addedWidget.widget_key
      );
      const resized = existing.map((w) =>
        w.widget_key === "W-004"
          ? { ...w, position: { ...w.position, w: 7 } }
          : w
      );
      const nextWidgets = [...resized, s.ghostDiff.addedWidget];
      const candidate = { ...s.dashboardConfig, widgets: nextWidgets };
      const parsed = ZorivaDashboardConfigSchema.safeParse(candidate);
      const now = new Date().toLocaleTimeString();

      return {
        dashboardConfig: parsed.success ? parsed.data : candidate,
        sseSteps: [
          ...s.sseSteps,
          {
            event: "approval.approved",
            label: "Committed to Schema v1.0 & alert threshold activated",
            timestamp: now,
          },
        ],
        ghostDiff: {
          ...s.ghostDiff,
          status: "committed",
        },
      };
    }),

  rejectGhostDiff: () =>
    set((s) => ({
      ghostDiff: null,
      sseSteps: [
        ...s.sseSteps,
        {
          event: "approval.rejected",
          label: "Proposal rejected. No dashboard changes persisted.",
          timestamp: new Date().toLocaleTimeString(),
        },
      ],
    })),

  pushTraceStep: (step) => set((s) => ({ sseSteps: [...s.sseSteps, step] })),

  clearTraceSteps: () => set({ sseSteps: [] }),

  setAuth: (token, workspaceId, userRole) =>
    set((s) => ({
      token,
      workspaceId,
      userRole: userRole ?? s.userRole,
    })),

  setAuthSession: ({ token, refreshToken, workspaceId, userEmail, userRole }) =>
    set((s) => ({
      token,
      refreshToken: refreshToken ?? s.refreshToken,
      workspaceId,
      userEmail: userEmail !== undefined ? userEmail : s.userEmail,
      userRole: userRole ?? s.userRole,
    })),

  signOut: () =>
    set({
      token: "",
      refreshToken: "",
      userEmail: null,
      wsStatus: "demo",
      liveTelemetryMap: {},
    }),

  setWsStatus: (wsStatus) => set({ wsStatus }),

  ingestLiveTelemetry: (sample) =>
    set((s) => ({
      liveTelemetryMap: {
        ...s.liveTelemetryMap,
        [sample.device_id]: sample,
      },
    })),
}));
