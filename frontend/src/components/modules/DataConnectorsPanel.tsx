"use client";

import React from "react";
import { Radio } from "lucide-react";

const CONNECTORS = [
  {
    code: "DS-MQTT-01",
    protocol: "MQTT Broker (TLS)",
    endpoint: "mqtts://broker.zoriva.local:8883/plant-a/#",
    rate: "142 msg/min",
    status: "ACTIVE",
  },
  {
    code: "DS-MODBUS-02",
    protocol: "Modbus TCP / OPC-UA",
    endpoint: "opc.tcp://plc-boiler-01:4840",
    rate: "30 poll/min",
    status: "ACTIVE",
  },
  {
    code: "DS-LORA-03",
    protocol: "LoRaWAN ChirpStack",
    endpoint: "https://lns.zoriva.local/api/uplink",
    rate: "12 uplink/min",
    status: "ACTIVE",
  },
  {
    code: "DS-HOOK-04",
    protocol: "REST Webhook / CSV Batch",
    endpoint: "POST /api/v1/telemetry/ingest",
    rate: "On-demand",
    status: "STANDBY",
  },
];

export function DataConnectorsPanel() {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
      <div style={{ color: "var(--hmi-ink-muted)", fontSize: "12px" }}>
        Semua protokol dinormalisasi otomatis ke format telemetri kanonik ZORIVA.
      </div>

      {CONNECTORS.map((c) => (
        <div
          key={c.code}
          style={{
            padding: "10px",
            borderRadius: "6px",
            border: "1px solid var(--hmi-border)",
            background: "var(--hmi-bg)",
            display: "flex",
            flexDirection: "column",
            gap: "4px",
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <span className="font-mono" style={{ fontWeight: 700, display: "inline-flex", alignItems: "center", gap: "5px" }}>
              <Radio size={12} /> {c.protocol}
            </span>
            <span
              className="font-mono"
              style={{
                fontSize: "11px",
                fontWeight: 600,
                color: c.status === "ACTIVE" ? "var(--hmi-ok)" : "var(--hmi-ink-muted)",
              }}
            >
              {c.status}
            </span>
          </div>
          <div className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ink-muted)", wordBreak: "break-all" }}>
            {c.endpoint}
          </div>
          <div className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ink-subtle)" }}>
            {c.code} • Throughput: {c.rate}
          </div>
        </div>
      ))}
    </div>
  );
}
