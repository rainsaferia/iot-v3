"use client";

import React from "react";
import { MapPin, Radio } from "lucide-react";

import { INDUSTRY_PACKS } from "@/data/industryPacks";
import { useHmiStore } from "@/store/useHmiStore";

export function SpatialZoneView() {
  const {
    activePackId,
    customDevices,
    scrubberIndex,
    selectedDeviceId,
    liveTelemetryMap,
    selectDevice,
  } = useHmiStore();
  const pack = INDUSTRY_PACKS[activePackId];
  const snapshot = pack.snapshots[scrubberIndex] ?? pack.snapshots[0];
  const isAlert = snapshot?.status === "ALERT";

  const allDevices = [...customDevices, ...pack.devices];
  const readings = [snapshot.primary, snapshot.secondary, snapshot.tertiary];

  return (
    <div className="hmi-card" style={{ minHeight: "420px" }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          flexWrap: "wrap",
          gap: "8px",
        }}
      >
        <div>
          <div className="font-mono" style={{ fontSize: "11px", color: "var(--hmi-ink-subtle)" }}>
            SPATIAL &amp; ASSET TOPOLOGY ({pack.spatialModeType.toUpperCase()})
          </div>
          <h2 style={{ margin: "2px 0 0", fontSize: "15px", fontWeight: 700 }}>
            {pack.spatialModeLabel}
          </h2>
        </div>
        <span className="font-mono" style={{ fontSize: "12px", color: "var(--hmi-ink-muted)" }}>
          {allDevices.length} Sensor Pins • Snapshot @ {snapshot.t}
        </span>
      </div>

      {/* Interactive Blueprint / GIS Canvas */}
      <div
        style={{
          position: "relative",
          height: "330px",
          borderRadius: "8px",
          border: "1px solid var(--hmi-border)",
          backgroundColor: "var(--hmi-surface-alt)",
          backgroundImage:
            "linear-gradient(to right, var(--hmi-border) 1px, transparent 1px), linear-gradient(to bottom, var(--hmi-border) 1px, transparent 1px)",
          backgroundSize: "36px 36px",
          overflow: "hidden",
        }}
      >
        {/* Zone boundary labels */}
        <div
          className="font-mono"
          style={{
            position: "absolute",
            top: "12px",
            left: "14px",
            fontSize: "11px",
            color: "var(--hmi-ink-muted)",
            background: "var(--hmi-surface)",
            padding: "3px 8px",
            borderRadius: "4px",
            border: "1px solid var(--hmi-border)",
          }}
        >
          {pack.spatialModeType === "gis"
            ? "GIS Coordinate Plane (Lat/Lng)"
            : "Floorplan Coordinate Plane (X/Y %)"}
        </div>

        {/* Pins */}
        {allDevices.map((dev, idx) => {
          const x =
            dev.geo_coords.floor_x ??
            (dev.geo_coords.lng ? ((dev.geo_coords.lng - 107.608) / 0.008) * 70 + 15 : 22 + idx * 25);
          const y =
            dev.geo_coords.floor_y ??
            (dev.geo_coords.lat ? ((Math.abs(dev.geo_coords.lat) - 6.89) / 0.03) * 60 + 25 : 45);
          const clampedX = Math.max(10, Math.min(88, x));
          const clampedY = Math.max(18, Math.min(82, y));

          const liveSample = liveTelemetryMap[dev.device_code];
          const liveFirstValue = liveSample
            ? Object.values(liveSample.metrics).find((v) => typeof v === "number")
            : undefined;
          const val = liveFirstValue ?? (idx < 3 ? readings[idx] : undefined);
          const isLive = liveFirstValue !== undefined;
          const devAlert = (isLive && val !== undefined && val >= dev.alertThreshold) || (idx === 0 && isAlert);
          const isSelected = selectedDeviceId === dev.device_code;

          return (
            <button
              key={dev.device_code}
              type="button"
              onClick={() => selectDevice(isSelected ? null : dev.device_code)}
              style={{
                position: "absolute",
                left: `${clampedX}%`,
                top: `${clampedY}%`,
                transform: "translate(-50%, -50%)",
                background: "var(--hmi-surface)",
                border: isSelected
                  ? "2px solid var(--hmi-ai)"
                  : devAlert
                    ? "1.5px solid var(--hmi-alert)"
                    : "1px solid var(--hmi-border-strong)",
                borderRadius: "8px",
                padding: "8px 10px",
                boxShadow: "var(--hmi-shadow)",
                cursor: "pointer",
                textAlign: "left",
                minWidth: "148px",
              }}
            >
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: "6px",
                }}
              >
                <span
                  className="font-mono"
                  style={{
                    fontSize: "11px",
                    fontWeight: 700,
                    color: devAlert ? "var(--hmi-alert)" : "var(--hmi-ink)",
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "4px",
                  }}
                >
                  {pack.spatialModeType === "gis" ? <MapPin size={12} /> : <Radio size={12} />}
                  {dev.device_code}
                </span>
                {val !== undefined && (
                  <span
                    className="font-mono tabular-nums"
                    style={{
                      fontSize: "12px",
                      fontWeight: 700,
                      color: devAlert ? "var(--hmi-alert)" : "var(--hmi-ink)",
                    }}
                  >
                    {val.toFixed(1)} {dev.unit}
                    {isLive ? " ●" : ""}
                  </span>
                )}
              </div>
              <div style={{ fontSize: "11px", color: "var(--hmi-ink-muted)", marginTop: "2px" }}>
                {dev.site_zone}
              </div>
              <div
                className="font-mono"
                style={{ fontSize: "10px", color: "var(--hmi-ink-subtle)", marginTop: "2px" }}
              >
                {dev.geo_coords.lat !== undefined
                  ? `${dev.geo_coords.lat.toFixed(4)}, ${dev.geo_coords.lng?.toFixed(4)}`
                  : `X:${dev.geo_coords.floor_x ?? 50}% Y:${dev.geo_coords.floor_y ?? 50}%`}
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
}
