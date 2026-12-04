"use client";

import React, { useState } from "react";

import { INDUSTRY_PACKS } from "@/data/industryPacks";
import { ingestKnowledgeDocument, searchKnowledge } from "@/services/api";
import { useHmiStore } from "@/store/useHmiStore";

interface LocalSopItem {
  title: string;
  source: string;
  text: string;
}

const DEMO_SOPS: LocalSopItem[] = [
  {
    title: "Boiler Thermal Excursion SOP",
    source: "sop/boiler-thermal.md",
    text: "Jika suhu boiler > 85°C, buka cooling bypass valve CV-02 dan verifikasi sensor DEV-01.",
  },
  {
    title: "Gateway Heartbeat Timeout Checklist",
    source: "sop/gateway-heartbeat.md",
    text: "Periksa koneksi MQTT TLS port 8883 dan status power PoE jika device OFFLINE > 300 detik.",
  },
];

export function AIHarnessPanel() {
  const {
    activePackId,
    ghostDiff,
    sseSteps,
    token,
    workspaceId,
    approveGhostDiff,
    rejectGhostDiff,
    startGhostDiff,
    setGhostPending,
    closeSheet,
  } = useHmiStore();
  const pack = INDUSTRY_PACKS[activePackId];

  const [sopQuery, setSopQuery] = useState("");
  const [sopTitle, setSopTitle] = useState("");
  const [sopContent, setSopContent] = useState("");
  const [localSops, setLocalSops] = useState<LocalSopItem[]>(DEMO_SOPS);
  const [sopResults, setSopResults] = useState<LocalSopItem[]>(DEMO_SOPS);
  const [sopStatus, setSopStatus] = useState<string | null>(null);

  async function handleSopSearch(e: React.FormEvent) {
    e.preventDefault();
    const q = sopQuery.trim();
    if (!q) {
      setSopResults(localSops);
      return;
    }
    if (token) {
      try {
        const hits = await searchKnowledge({ token, workspaceId }, q, 5);
        setSopResults(hits.map((h) => ({ title: h.title, source: h.source, text: h.text })));
        setSopStatus(`Ditemukan ${hits.length} snippet dari backend RAG.`);
        return;
      } catch {
        // Fallback to local SOP search if backend unreachable
      }
    }
    const lowered = q.toLowerCase();
    const filtered = localSops.filter(
      (s) => s.title.toLowerCase().includes(lowered) || s.text.toLowerCase().includes(lowered)
    );
    setSopResults(filtered);
    setSopStatus(`Demo Mode: ${filtered.length} SOP cocok.`);
  }

  async function handleSopIngest(e: React.FormEvent) {
    e.preventDefault();
    if (!sopTitle.trim() || !sopContent.trim()) return;
    const item: LocalSopItem = {
      title: sopTitle.trim(),
      source: `sop/${sopTitle.trim().toLowerCase().replace(/\s+/g, "-")}.md`,
      text: sopContent.trim(),
    };
    if (token) {
      try {
        const res = await ingestKnowledgeDocument({ token, workspaceId }, {
          title: item.title,
          source: item.source,
          content: item.text,
        });
        setSopStatus(`Terindeks ke RAG (${res.chunks_indexed} chunk).`);
      } catch {
        setSopStatus("Backend offline: disimpan ke daftar SOP lokal.");
      }
    } else {
      setSopStatus("Demo Mode: SOP ditambahkan secara lokal.");
    }
    const next = [item, ...localSops];
    setLocalSops(next);
    setSopResults(next);
    setSopTitle("");
    setSopContent("");
  }

  function handleRunSimulation() {
    closeSheet();
    startGhostDiff(pack.ghostProposal.prompt);
    setTimeout(() => setGhostPending("demo-approval-001"), 650);
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
      {ghostDiff?.status === "pending" ? (
        <div
          style={{
            padding: "12px",
            borderRadius: "6px",
            border: "1px solid var(--hmi-ai-border)",
            background: "var(--hmi-ai-bg)",
            display: "flex",
            flexDirection: "column",
            gap: "8px",
          }}
        >
          <div className="font-mono" style={{ fontWeight: 700, color: "var(--hmi-ai)" }}>
            PENDING APPROVAL • RISK: {ghostDiff.riskLevel}
          </div>
          <div>{ghostDiff.summary}</div>
          <div style={{ display: "flex", gap: "8px" }}>
            <button
              type="button"
              className="hmi-btn hmi-btn-ai"
              onClick={() => {
                approveGhostDiff();
                closeSheet();
              }}
            >
              Approve &amp; Terapkan
            </button>
            <button
              type="button"
              className="hmi-btn"
              onClick={() => {
                rejectGhostDiff();
                closeSheet();
              }}
            >
              Tolak
            </button>
          </div>
        </div>
      ) : (
        <div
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
          <div style={{ color: "var(--hmi-ink-muted)" }}>
            Tidak ada antrean approval AI saat ini.
          </div>
          <button type="button" className="hmi-btn hmi-btn-ai" onClick={handleRunSimulation}>
            Simulasi Ghost-Diff Proposal →
          </button>
        </div>
      )}

      <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
        <div className="font-mono" style={{ fontSize: "11px", fontWeight: 700, color: "var(--hmi-ink-subtle)" }}>
          GUARDRAILS &amp; POLICIES
        </div>
        <div
          className="font-mono"
          style={{
            padding: "10px",
            borderRadius: "6px",
            border: "1px solid var(--hmi-border)",
            background: "var(--hmi-bg)",
            fontSize: "11px",
            color: "var(--hmi-ink-muted)",
            lineHeight: 1.5,
          }}
        >
          • Schema v1.0 Strict Validation (No executable JS)
          <br />• Human-in-the-loop gate for MEDIUM/HIGH writes
          <br />• Workspace isolation via X-Workspace-Id + RBAC
        </div>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
        <div className="font-mono" style={{ fontSize: "11px", fontWeight: 700, color: "var(--hmi-ink-subtle)" }}>
          SOP &amp; KNOWLEDGE BASE (RAG)
        </div>
        <form onSubmit={handleSopSearch} style={{ display: "flex", gap: "6px" }}>
          <input
            className="hmi-input font-mono"
            placeholder="Cari SOP / manual..."
            value={sopQuery}
            onChange={(e) => setSopQuery(e.target.value)}
          />
          <button type="submit" className="hmi-btn">
            Cari
          </button>
        </form>
        <form onSubmit={handleSopIngest} style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
          <input
            className="hmi-input"
            placeholder="Judul SOP baru..."
            value={sopTitle}
            onChange={(e) => setSopTitle(e.target.value)}
          />
          <input
            className="hmi-input"
            placeholder="Isi panduan / ambang batas..."
            value={sopContent}
            onChange={(e) => setSopContent(e.target.value)}
          />
          <button type="submit" className="hmi-btn hmi-btn-primary">
            Index SOP ke RAG
          </button>
        </form>
        {sopStatus && (
          <div className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ai)" }}>
            {sopStatus}
          </div>
        )}
        {sopResults.slice(0, 3).map((s, idx) => (
          <div
            key={`${s.source}-${idx}`}
            style={{
              padding: "8px",
              borderRadius: "6px",
              border: "1px solid var(--hmi-border)",
              background: "var(--hmi-bg)",
              fontSize: "11px",
              lineHeight: 1.45,
            }}
          >
            <div className="font-mono" style={{ fontWeight: 700 }}>{s.title}</div>
            <div style={{ color: "var(--hmi-ink-muted)" }}>{s.text}</div>
          </div>
        ))}
      </div>

      {sseSteps.length > 0 && (
        <div style={{ display: "flex", flexDirection: "column", gap: "4px" }}>
          <div className="font-mono" style={{ fontSize: "11px", fontWeight: 700, color: "var(--hmi-ink-subtle)" }}>
            EXECUTION AUDIT LOG
          </div>
          {sseSteps.map((s, i) => (
            <div
              key={i}
              className="font-mono"
              style={{
                padding: "6px 8px",
                borderRadius: "4px",
                background: "var(--hmi-bg)",
                border: "1px solid var(--hmi-border)",
                fontSize: "11px",
              }}
            >
              [{s.timestamp}] {s.label}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
