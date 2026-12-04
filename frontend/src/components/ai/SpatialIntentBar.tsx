"use client";

import React, { useEffect, useRef, useState } from "react";
import { Sparkles, X } from "lucide-react";

import { INDUSTRY_PACKS } from "@/data/industryPacks";
import { useSSEExecution } from "@/hooks/useSSEExecution";
import { submitAIChat } from "@/services/api";
import { useHmiStore } from "@/store/useHmiStore";

export function SpatialIntentBar() {
  const [input, setInput] = useState("");
  const inputRef = useRef<HTMLInputElement | null>(null);

  const {
    activePackId,
    selectedDeviceId,
    token,
    workspaceId,
    selectDevice,
    startGhostDiff,
    setGhostPending,
    pushTraceStep,
  } = useHmiStore();
  const { subscribeExecution } = useSSEExecution();

  const pack = INDUSTRY_PACKS[activePackId];

  // Cmd/Ctrl + K shortcut to focus Spatial AI Intent Bar
  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        inputRef.current?.focus();
      }
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const query = input.trim() || pack.ghostProposal.prompt;
    setInput("");
    startGhostDiff(query);

    if (!token) {
      setTimeout(() => {
        setGhostPending("demo-approval-001");
      }, 750);
      return;
    }

    try {
      const exec = await submitAIChat({ token, workspaceId }, query, {
        device_id: selectedDeviceId,
        industry_pack: activePackId,
      });
      await subscribeExecution(exec.execution_id, token, workspaceId);
      setGhostPending(exec.execution_id);
    } catch (err) {
      pushTraceStep({
        event: "execution.fallback",
        label: `Backend unreachable (${String(err)}), switched to local Ghost-Diff preview`,
        timestamp: new Date().toLocaleTimeString(),
      });
      setGhostPending("demo-approval-001");
    }
  }

  return (
    <form className="hmi-spatial-bar" onSubmit={handleSubmit}>
      <div style={{ display: "flex", alignItems: "center", gap: "6px", flexShrink: 0 }}>
        <span
          style={{
            width: "26px",
            height: "26px",
            borderRadius: "6px",
            background: "var(--hmi-ai)",
            color: "#ffffff",
            display: "inline-flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <Sparkles size={13} />
        </span>

        <span
          className="font-mono"
          style={{
            fontSize: "11px",
            padding: "3px 8px",
            borderRadius: "4px",
            background: selectedDeviceId ? "var(--hmi-ai-bg)" : "var(--hmi-surface-alt)",
            color: selectedDeviceId ? "var(--hmi-ai)" : "var(--hmi-ink-muted)",
            fontWeight: 600,
            display: "inline-flex",
            alignItems: "center",
            gap: "4px",
          }}
        >
          {selectedDeviceId ? `Target: ${selectedDeviceId}` : "Canvas: All"}
          {selectedDeviceId && (
            <button
              type="button"
              onClick={() => selectDevice(null)}
              aria-label="Clear target device"
              style={{
                background: "transparent",
                border: "none",
                padding: 0,
                cursor: "pointer",
                color: "inherit",
                display: "inline-flex",
              }}
            >
              <X size={11} />
            </button>
          )}
        </span>
      </div>

      <input
        ref={inputRef}
        type="text"
        value={input}
        onChange={(e) => setInput(e.target.value)}
        placeholder={`⌘K • Perintah AI (${pack.ghostProposal.prompt})`}
        style={{
          flex: 1,
          minWidth: 0,
          background: "transparent",
          border: "none",
          outline: "none",
          fontSize: "13px",
          color: "var(--hmi-ink)",
        }}
      />

      <button type="submit" className="hmi-btn hmi-btn-primary">
        Jalankan
      </button>
    </form>
  );
}
