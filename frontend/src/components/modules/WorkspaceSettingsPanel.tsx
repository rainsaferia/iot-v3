"use client";

import React, { useEffect, useState } from "react";

import { checkBackendHealth } from "@/services/api";
import { useHmiStore } from "@/store/useHmiStore";

export function WorkspaceSettingsPanel() {
  const { token, workspaceId, userRole, setAuth } = useHmiStore();
  const [jwtInput, setJwtInput] = useState(token);
  const [wsInput, setWsInput] = useState(workspaceId);
  const [role, setRole] = useState(userRole);
  const [saved, setSaved] = useState(false);
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    checkBackendHealth().then((ok) => {
      if (active) setBackendOnline(ok);
    });
    return () => {
      active = false;
    };
  }, []);

  function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setAuth(jwtInput.trim(), wsInput.trim() || "demo-plant-a", role);
    setSaved(true);
    setTimeout(() => setSaved(false), 1800);
  }

  return (
    <form
      onSubmit={handleSave}
      style={{ display: "flex", flexDirection: "column", gap: "12px" }}
    >
      <div style={{ color: "var(--hmi-ink-muted)" }}>
        Kosongkan JWT untuk <strong>Demo Mode</strong> lokal, atau isi JWT Bearer token dari <code>/api/v1/auth/login</code> untuk terhubung ke FastAPI backend.
      </div>

      <label style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
        <span className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ink-muted)" }}>
          WORKSPACE ID (X-Workspace-Id)
        </span>
        <input
          className="hmi-input font-mono"
          value={wsInput}
          onChange={(e) => setWsInput(e.target.value)}
        />
      </label>

      <label style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
        <span className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ink-muted)" }}>
          RBAC ROLE
        </span>
        <select
          className="hmi-select"
          value={role}
          onChange={(e) => setRole(e.target.value as typeof role)}
        >
          <option value="Admin">Admin (Full Governance)</option>
          <option value="IoT Engineer">IoT Engineer (Devices &amp; Connectors)</option>
          <option value="Operator">Operator (Monitor &amp; Approve)</option>
          <option value="Analyst">Analyst (Read &amp; Reports)</option>
        </select>
      </label>

      <label style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
        <span className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ink-muted)" }}>
          BACKEND JWT TOKEN (OPSIONAL)
        </span>
        <input
          type="password"
          className="hmi-input font-mono"
          placeholder="Bearer token..."
          value={jwtInput}
          onChange={(e) => setJwtInput(e.target.value)}
        />
      </label>

      <div
        className="font-mono"
        style={{
          fontSize: "11px",
          padding: "6px 10px",
          borderRadius: "6px",
          border: "1px solid var(--hmi-border)",
          background: "var(--hmi-bg)",
          color: backendOnline ? "var(--hmi-ok)" : "var(--hmi-ink-muted)",
        }}
      >
        Backend Status:{" "}
        {backendOnline === null
          ? "Memeriksa..."
          : backendOnline
            ? "ONLINE (FastAPI /health OK)"
            : "OFFLINE — Demo Mode Lokal Aktif"}
      </div>

      <button type="submit" className="hmi-btn hmi-btn-primary">
        {saved ? "Tersimpan ✓" : "Simpan Konfigurasi"}
      </button>
    </form>
  );
}
