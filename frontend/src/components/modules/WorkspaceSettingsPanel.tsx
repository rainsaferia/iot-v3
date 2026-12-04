"use client";

import React, { useEffect, useState } from "react";

import {
  checkBackendHealth,
  listWorkspaces,
  loginUser,
  logoutUser,
} from "@/services/api";
import { useHmiStore } from "@/store/useHmiStore";

export function WorkspaceSettingsPanel() {
  const {
    token,
    refreshToken,
    workspaceId,
    userEmail,
    userRole,
    wsStatus,
    setAuth,
    setAuthSession,
    signOut,
  } = useHmiStore();

  const [email, setEmail] = useState(userEmail ?? "owner@zoriva.io");
  const [password, setPassword] = useState("");
  const [authError, setAuthError] = useState<string | null>(null);
  const [authLoading, setAuthLoading] = useState(false);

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

  async function handleSignIn(e: React.FormEvent) {
    e.preventDefault();
    setAuthError(null);
    setAuthLoading(true);
    try {
      const tokens = await loginUser(email.trim(), password);
      let resolvedWorkspace = wsInput.trim() || workspaceId;
      try {
        const workspaces = await listWorkspaces({
          token: tokens.access_token,
          workspaceId: "",
        });
        if (workspaces.length > 0) {
          resolvedWorkspace = workspaces[0].id;
        }
      } catch {
        // Keep current workspaceId if listing workspaces fails
      }
      setAuthSession({
        token: tokens.access_token,
        refreshToken: tokens.refresh_token,
        workspaceId: resolvedWorkspace,
        userEmail: email.trim(),
        userRole: role,
      });
      setJwtInput(tokens.access_token);
      setWsInput(resolvedWorkspace);
      setPassword("");
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Login gagal.");
    } finally {
      setAuthLoading(false);
    }
  }

  async function handleSignOut() {
    if (token && refreshToken) {
      try {
        await logoutUser(token, refreshToken);
      } catch {
        // Always clear local session even if backend is unreachable
      }
    }
    signOut();
    setJwtInput("");
  }

  function handleSaveManual(e: React.FormEvent) {
    e.preventDefault();
    setAuth(jwtInput.trim(), wsInput.trim() || "demo-plant-a", role);
    setSaved(true);
    setTimeout(() => setSaved(false), 1800);
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "14px" }}>
      <div
        className="font-mono"
        style={{
          fontSize: "11px",
          padding: "8px 10px",
          borderRadius: "6px",
          border: "1px solid var(--hmi-border)",
          background: "var(--hmi-bg)",
          color: backendOnline ? "var(--hmi-ok)" : "var(--hmi-ink-muted)",
          lineHeight: 1.5,
        }}
      >
        <div>
          Backend:{" "}
          {backendOnline === null
            ? "Memeriksa..."
            : backendOnline
              ? "ONLINE (FastAPI /health OK)"
              : "OFFLINE — Demo Mode Lokal Aktif"}
        </div>
        <div>WebSocket Stream: {wsStatus.toUpperCase()}</div>
      </div>

      {token ? (
        <div
          style={{
            padding: "10px",
            borderRadius: "6px",
            border: "1px solid var(--hmi-border-strong)",
            background: "var(--hmi-bg)",
            display: "flex",
            flexDirection: "column",
            gap: "8px",
          }}
        >
          <div className="font-mono" style={{ fontSize: "11px", fontWeight: 700, color: "var(--hmi-ok)" }}>
            SIGNED IN • {userEmail || "JWT Session"}
          </div>
          <div className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ink-muted)" }}>
            Workspace: {workspaceId}
          </div>
          <button type="button" className="hmi-btn" onClick={handleSignOut}>
            Sign Out (Kembali ke Demo Mode)
          </button>
        </div>
      ) : (
        <form
          onSubmit={handleSignIn}
          style={{
            padding: "10px",
            borderRadius: "6px",
            border: "1px solid var(--hmi-border)",
            background: "var(--hmi-bg)",
            display: "flex",
            flexDirection: "column",
            gap: "8px",
          }}
        >
          <div className="font-mono" style={{ fontSize: "11px", fontWeight: 700, color: "var(--hmi-ink-subtle)" }}>
            SIGN IN KE BACKEND (LIVE MODE)
          </div>
          <input
            type="email"
            className="hmi-input font-mono"
            placeholder="owner@zoriva.io"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <input
            type="password"
            className="hmi-input font-mono"
            placeholder="Password..."
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          {authError && (
            <div className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-alert)" }}>
              {authError}
            </div>
          )}
          <button type="submit" className="hmi-btn hmi-btn-primary" disabled={authLoading}>
            {authLoading ? "Masuk..." : "Sign In"}
          </button>
        </form>
      )}

      <form
        onSubmit={handleSaveManual}
        style={{ display: "flex", flexDirection: "column", gap: "10px" }}
      >
        <div className="font-mono" style={{ fontSize: "11px", fontWeight: 700, color: "var(--hmi-ink-subtle)" }}>
          KONFIGURASI WORKSPACE &amp; DEMO OVERRIDE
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
            MANUAL JWT TOKEN (OPSIONAL)
          </span>
          <input
            type="password"
            className="hmi-input font-mono"
            placeholder="Bearer token..."
            value={jwtInput}
            onChange={(e) => setJwtInput(e.target.value)}
          />
        </label>

        <button type="submit" className="hmi-btn">
          {saved ? "Tersimpan ✓" : "Simpan Konfigurasi Manual"}
        </button>
      </form>
    </div>
  );
}
