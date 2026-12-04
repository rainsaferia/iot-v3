"use client";

import React, { useState } from "react";
import { MapPin, Plus } from "lucide-react";

import { INDUSTRY_PACKS, type SpatialDeviceMeta } from "@/data/industryPacks";
import { createDevice } from "@/services/api";
import { useHmiStore } from "@/store/useHmiStore";

export function AssetsFleetPanel() {
  const {
    activePackId,
    customDevices,
    token,
    workspaceId,
    selectDevice,
    closeSheet,
    addCustomDevice,
  } = useHmiStore();
  const pack = INDUSTRY_PACKS[activePackId];
  const allDevices = [...customDevices, ...pack.devices];

  const [showAdd, setShowAdd] = useState(false);
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [zone, setZone] = useState(pack.devices[0]?.site_zone ?? "Zone A");
  const [floorX, setFloorX] = useState("40");
  const [floorY, setFloorY] = useState("65");

  // Group by site_zone hierarchy
  const byZone = allDevices.reduce<Record<string, SpatialDeviceMeta[]>>((acc, d) => {
    const key = d.site_zone || "Unassigned Zone";
    acc[key] = acc[key] ? [...acc[key], d] : [d];
    return acc;
  }, {});

  async function handleAddDevice(e: React.FormEvent) {
    e.preventDefault();
    if (!code.trim() || !name.trim()) return;
    const newDev: SpatialDeviceMeta = {
      device_code: code.trim().toUpperCase(),
      name: name.trim(),
      device_type: "sensor",
      site_zone: zone.trim(),
      location: zone.trim(),
      protocol: "MQTT",
      geo_coords: {
        floor_x: Number(floorX) || 50,
        floor_y: Number(floorY) || 50,
      },
      unit: pack.devices[0]?.unit ?? "unit",
      normalRange: [0, 100],
      alertThreshold: 90,
    };

    if (token) {
      try {
        await createDevice(
          { token, workspaceId },
          {
            device_code: newDev.device_code,
            name: newDev.name,
            device_type: newDev.device_type,
            site_zone: newDev.site_zone,
            geo_coords: newDev.geo_coords,
          }
        );
      } catch {
        // Keep local optimistic registration in demo/offline mode
      }
    }

    addCustomDevice(newDev);
    setCode("");
    setName("");
    setShowAdd(false);
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <span className="font-mono" style={{ color: "var(--hmi-ink-muted)" }}>
          {allDevices.length} Assets • {Object.keys(byZone).length} Zones
        </span>
        <button
          type="button"
          className="hmi-btn"
          onClick={() => setShowAdd((v) => !v)}
        >
          <Plus size={13} /> Tambah Aset
        </button>
      </div>

      {showAdd && (
        <form
          onSubmit={handleAddDevice}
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
          <input
            className="hmi-input font-mono"
            placeholder="Kode (mis. DEV-009)"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            required
          />
          <input
            className="hmi-input"
            placeholder="Nama perangkat"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
          <input
            className="hmi-input"
            placeholder="Site / Zone (site_zone)"
            value={zone}
            onChange={(e) => setZone(e.target.value)}
          />
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "6px" }}>
            <input
              className="hmi-input font-mono"
              type="number"
              min={0}
              max={100}
              placeholder="X %"
              value={floorX}
              onChange={(e) => setFloorX(e.target.value)}
            />
            <input
              className="hmi-input font-mono"
              type="number"
              min={0}
              max={100}
              placeholder="Y %"
              value={floorY}
              onChange={(e) => setFloorY(e.target.value)}
            />
          </div>
          <button type="submit" className="hmi-btn hmi-btn-primary">
            Simpan ke Registry
          </button>
        </form>
      )}

      {Object.entries(byZone).map(([zoneName, devices]) => (
        <div key={zoneName} style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
          <div
            className="font-mono"
            style={{
              fontSize: "11px",
              fontWeight: 700,
              color: "var(--hmi-ink-subtle)",
              textTransform: "uppercase",
            }}
          >
            {zoneName}
          </div>
          {devices.map((dev) => (
            <div
              key={dev.device_code}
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
              <div style={{ display: "flex", justifyContent: "space-between", fontWeight: 700 }}>
                <span className="font-mono">{dev.device_code} · {dev.name}</span>
                <span className="font-mono" style={{ color: "var(--hmi-ok)", fontSize: "11px" }}>
                  ONLINE
                </span>
              </div>
              <div
                className="font-mono"
                style={{
                  color: "var(--hmi-ink-muted)",
                  fontSize: "11px",
                  display: "flex",
                  alignItems: "center",
                  gap: "6px",
                }}
              >
                <MapPin size={11} />
                {dev.geo_coords.lat !== undefined
                  ? `${dev.geo_coords.lat.toFixed(4)}, ${dev.geo_coords.lng?.toFixed(4)}`
                  : `Floor X:${dev.geo_coords.floor_x ?? 50}% Y:${dev.geo_coords.floor_y ?? 50}%`}
                <span>• {dev.protocol}</span>
              </div>
              <button
                type="button"
                onClick={() => {
                  selectDevice(dev.device_code);
                  closeSheet();
                }}
                className="font-mono"
                style={{
                  background: "transparent",
                  border: "none",
                  padding: 0,
                  textAlign: "left",
                  color: "var(--hmi-ai)",
                  textDecoration: "underline",
                  cursor: "pointer",
                  fontSize: "11px",
                  marginTop: "2px",
                }}
              >
                Pilih sebagai konteks Spatial AI →
              </button>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}
