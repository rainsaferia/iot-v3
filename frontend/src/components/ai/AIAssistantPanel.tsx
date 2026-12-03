"use client";

import React, { useState } from "react";
import { Bot, CheckCircle2, Send, ShieldAlert, XCircle } from "lucide-react";

import { useSSEExecution } from "@/hooks/useSSEExecution";
import { ZorivaDashboardConfigSchema, type DashboardConfig } from "@/schemas/dashboard";
import { approveAction, rejectAction, submitAIChat } from "@/services/api";

const SUGGESTED_PROMPTS = [
  "Create a temperature & humidity monitoring dashboard",
  "Which devices have been offline for more than 30 minutes?",
  "Calculate average temperature for DEV-001 over the last 24 hours",
  "Create an alert if temperature exceeds 70°C",
];

interface PendingApprovalState {
  approvalId: string;
  summary: string;
  riskLevel: string;
  proposedConfig: DashboardConfig;
}

export function AIAssistantPanel({
  token,
  workspaceId,
  onPreviewConfig,
  onDashboardSaved,
}: {
  token: string;
  workspaceId: string;
  onPreviewConfig: (cfg: DashboardConfig) => void;
  onDashboardSaved: () => void;
}) {
  const [input, setInput] = useState("");
  const [messages, setMessages] = useState<Array<{ role: "user" | "assistant"; text: string }>>([
    {
      role: "assistant",
      text: "Halo! Saya ZORIVA IoT AI Assistant. Minta saya membuat dashboard, menganalisis telemetry, memantau perangkat, atau menyiapkan alert.",
    },
  ]);
  const [pendingApproval, setPendingApproval] = useState<PendingApprovalState | null>(null);
  const { steps, isStreaming, pushStep, clearSteps, subscribeExecution } = useSSEExecution();

  async function handleSubmit(promptText?: string) {
    const query = (promptText ?? input).trim();
    if (!query) return;
    setInput("");
    clearSteps();
    setMessages((prev) => [...prev, { role: "user", text: query }]);

    if (!token) {
      // Offline / local preview demo mode when no JWT is configured
      pushStep("execution.started", "Demo mode: Routing to AGT-001 Dashboard Builder");
      pushStep("tool.completed", "validate_dashboard & preview_dashboard (Schema v1.0)");
      const demoPreview: DashboardConfig = {
        schema_version: "1.0",
        name: "AI Proposed: Environmental Overview",
        description: `Generated from: "${query}"`,
        default_time_range: "24h",
        refresh_interval_seconds: 30,
        layout: { columns: 12, row_height: 80, gap: 16 },
        widgets: [
          {
            widget_key: "W-001",
            type: "metric_card",
            title: "Avg Temperature (24h)",
            position: { x: 0, y: 0, w: 3, h: 2 },
            data_binding: { source_kind: "telemetry", device_ids: ["DEV-001"], metrics: ["temperature"], aggregation: "avg" },
            visual_config: { unit: "°C" },
          },
          {
            widget_key: "W-002",
            type: "gauge",
            title: "Live Boiler Temp",
            position: { x: 3, y: 0, w: 3, h: 2 },
            data_binding: { source_kind: "telemetry", device_ids: ["DEV-001"], metrics: ["temperature"], aggregation: "latest" },
            visual_config: { min: 0, max: 100, unit: "°C" },
          },
          {
            widget_key: "W-003",
            type: "historical_trend",
            title: "Temperature vs Previous Period",
            position: { x: 6, y: 0, w: 6, h: 4 },
            data_binding: { source_kind: "telemetry", device_ids: ["DEV-001"], metrics: ["temperature"], aggregation: "avg", interval: "1h" },
            visual_config: { smooth: true },
          },
        ],
      };
      const parsed = ZorivaDashboardConfigSchema.safeParse(demoPreview);
      if (parsed.success) {
        onPreviewConfig(parsed.data);
        setPendingApproval({
          approvalId: "demo-approval-001",
          summary: "Save AI-generated dashboard 'AI Proposed: Environmental Overview'",
          riskLevel: "MEDIUM",
          proposedConfig: parsed.data,
        });
      }
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: "Draft dashboard sudah dimuat ke Preview Canvas. Silakan review dan tekan Approve untuk menyimpan.",
        },
      ]);
      return;
    }

    try {
      const exec = await submitAIChat({ token, workspaceId }, query);
      await subscribeExecution(exec.execution_id, token, workspaceId);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: exec.response?.summary || `Execution ${exec.status} (${exec.agent_id})`,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [...prev, { role: "assistant", text: `Error: ${String(err)}` }]);
    }
  }

  async function handleApprove() {
    if (!pendingApproval) return;
    if (token && pendingApproval.approvalId !== "demo-approval-001") {
      await approveAction({ token, workspaceId }, pendingApproval.approvalId);
    }
    onDashboardSaved();
    setPendingApproval(null);
    setMessages((prev) => [
      ...prev,
      { role: "assistant", text: "Dashboard approved and saved!" },
    ]);
  }

  async function handleReject() {
    if (!pendingApproval) return;
    if (token && pendingApproval.approvalId !== "demo-approval-001") {
      await rejectAction({ token, workspaceId }, pendingApproval.approvalId, "Rejected in UI");
    }
    setPendingApproval(null);
    setMessages((prev) => [
      ...prev,
      { role: "assistant", text: "Save request rejected. No changes were persisted." },
    ]);
  }

  return (
    <aside
      style={{
        backgroundColor: "#0f172a",
        border: "1px solid #334155",
        borderRadius: "0.75rem",
        padding: "1rem",
        display: "flex",
        flexDirection: "column",
        gap: "0.75rem",
        height: "100%",
      }}
    >
      <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontWeight: 700, color: "#f8fafc" }}>
        <Bot size={18} color="#818cf8" />
        <span>ZORIVA AI Assistant</span>
      </div>

      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
        {SUGGESTED_PROMPTS.map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => handleSubmit(p)}
            style={{
              fontSize: "0.75rem",
              padding: "0.3rem 0.6rem",
              borderRadius: "9999px",
              border: "1px solid #334155",
              backgroundColor: "#1e293b",
              color: "#cbd5e1",
              cursor: "pointer",
            }}
          >
            {p}
          </button>
        ))}
      </div>

      <div style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: "0.5rem", maxHeight: "340px" }}>
        {messages.map((m, idx) => (
          <div
            key={idx}
            style={{
              alignSelf: m.role === "user" ? "flex-end" : "flex-start",
              backgroundColor: m.role === "user" ? "#4f46e5" : "#1e293b",
              color: "#f8fafc",
              padding: "0.6rem 0.8rem",
              borderRadius: "0.5rem",
              fontSize: "0.85rem",
              maxWidth: "90%",
            }}
          >
            {m.text}
          </div>
        ))}
      </div>

      {steps.length > 0 && (
        <div style={{ backgroundColor: "#020617", borderRadius: "0.5rem", padding: "0.5rem", fontSize: "0.75rem", color: "#94a3b8" }}>
          <div style={{ fontWeight: 600, marginBottom: "0.25rem", color: "#cbd5e1" }}>
            Execution Trace {isStreaming ? "(Streaming...)" : ""}
          </div>
          {steps.map((s, i) => (
            <div key={i}>• [{s.timestamp}] {s.label}</div>
          ))}
        </div>
      )}

      {pendingApproval && (
        <div
          role="dialog"
          aria-label="Approval Required"
          style={{
            backgroundColor: "#1e1b4b",
            border: "1px solid #6366f1",
            borderRadius: "0.5rem",
            padding: "0.75rem",
            display: "flex",
            flexDirection: "column",
            gap: "0.5rem",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "0.4rem", color: "#fde047", fontWeight: 600, fontSize: "0.85rem" }}>
            <ShieldAlert size={16} />
            <span>Approval Required ({pendingApproval.riskLevel})</span>
          </div>
          <div style={{ fontSize: "0.8rem", color: "#e2e8f0" }}>{pendingApproval.summary}</div>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <button
              type="button"
              onClick={handleApprove}
              style={{
                flex: 1,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                gap: "0.3rem",
                padding: "0.4rem",
                borderRadius: "0.375rem",
                border: "none",
                backgroundColor: "#16a34a",
                color: "#fff",
                cursor: "pointer",
                fontWeight: 600,
              }}
            >
              <CheckCircle2 size={15} /> Approve &amp; Save
            </button>
            <button
              type="button"
              onClick={handleReject}
              style={{
                flex: 1,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                gap: "0.3rem",
                padding: "0.4rem",
                borderRadius: "0.375rem",
                border: "1px solid #ef4444",
                backgroundColor: "transparent",
                color: "#fca5a5",
                cursor: "pointer",
                fontWeight: 600,
              }}
            >
              <XCircle size={15} /> Reject
            </button>
          </div>
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSubmit();
        }}
        style={{ display: "flex", gap: "0.5rem" }}
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask ZORIVA AI to build a dashboard or analyze sensors..."
          style={{
            flex: 1,
            padding: "0.55rem 0.75rem",
            borderRadius: "0.5rem",
            border: "1px solid #334155",
            backgroundColor: "#1e293b",
            color: "#f8fafc",
            fontSize: "0.85rem",
          }}
        />
        <button
          type="submit"
          aria-label="Send prompt"
          style={{
            padding: "0.55rem 0.9rem",
            borderRadius: "0.5rem",
            border: "none",
            backgroundColor: "#6366f1",
            color: "#fff",
            cursor: "pointer",
            display: "flex",
            alignItems: "center",
          }}
        >
          <Send size={16} />
        </button>
      </form>
    </aside>
  );
}
