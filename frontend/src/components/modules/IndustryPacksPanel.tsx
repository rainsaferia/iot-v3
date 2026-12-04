"use client";

import React from "react";
import { CheckCircle2 } from "lucide-react";

import { INDUSTRY_PACKS, type IndustryPackId } from "@/data/industryPacks";
import { useHmiStore } from "@/store/useHmiStore";

export function IndustryPacksPanel() {
  const { activePackId, loadIndustryPack, closeSheet } = useHmiStore();

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
      <div style={{ color: "var(--hmi-ink-muted)" }}>
        Pilih template sektor industri (Schema v1.0) untuk mengganti seluruh kanvas, aliran kausal, peta spasial, dan timeline secara instan.
      </div>

      {Object.values(INDUSTRY_PACKS).map((pack) => {
        const active = pack.id === activePackId;
        return (
          <button
            key={pack.id}
            type="button"
            onClick={() => {
              loadIndustryPack(pack.id as IndustryPackId);
              closeSheet();
            }}
            style={{
              textAlign: "left",
              padding: "10px 12px",
              borderRadius: "8px",
              border: active
                ? "1.5px solid var(--hmi-ai)"
                : "1px solid var(--hmi-border)",
              background: active ? "var(--hmi-ai-bg)" : "var(--hmi-bg)",
              cursor: "pointer",
              display: "flex",
              flexDirection: "column",
              gap: "4px",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <span style={{ fontWeight: 700, fontSize: "13px", color: "var(--hmi-ink)" }}>
                {pack.name}
              </span>
              {active && <CheckCircle2 size={15} color="var(--hmi-ai)" />}
            </div>
            <div className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ai)" }}>
              {pack.sectorLabel} • {pack.devices.length} Devices
            </div>
            <div style={{ fontSize: "11px", color: "var(--hmi-ink-muted)", lineHeight: 1.4 }}>
              {pack.summary}
            </div>
          </button>
        );
      })}
    </div>
  );
}
