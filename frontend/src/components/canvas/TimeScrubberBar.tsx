"use client";

import React, { useEffect } from "react";
import { Pause, Play } from "lucide-react";

import { INDUSTRY_PACKS } from "@/data/industryPacks";
import { useHmiStore } from "@/store/useHmiStore";

export function TimeScrubberBar() {
  const {
    railExpanded,
    activePackId,
    scrubberIndex,
    isReplaying,
    setScrubberIndex,
    setReplaying,
  } = useHmiStore();

  const pack = INDUSTRY_PACKS[activePackId];
  const snapshot = pack.snapshots[scrubberIndex] ?? pack.snapshots[0];

  useEffect(() => {
    if (!isReplaying) return;
    const timer = setInterval(() => {
      const next = (useHmiStore.getState().scrubberIndex + 1) % pack.snapshots.length;
      setScrubberIndex(next);
    }, 450);
    return () => clearInterval(timer);
  }, [isReplaying, pack.snapshots.length, setScrubberIndex]);

  return (
    <footer className={`hmi-scrubber-footer ${railExpanded ? "rail-expanded" : ""}`}>
      <div
        style={{
          maxWidth: "1440px",
          margin: "0 auto",
          display: "flex",
          flexDirection: "column",
          gap: "6px",
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "12px",
            flexWrap: "wrap",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <button
              type="button"
              className="hmi-btn"
              onClick={() => setReplaying(!isReplaying)}
              aria-label={isReplaying ? "Pause Replay" : "Play Replay"}
              style={{ padding: "5px 8px" }}
            >
              {isReplaying ? <Pause size={13} /> : <Play size={13} />}
            </button>
            <span
              className="font-mono tabular-nums"
              style={{ fontSize: "14px", fontWeight: 700 }}
            >
              {snapshot.t}
            </span>
            <span
              className="font-mono"
              style={{
                fontSize: "11px",
                padding: "2px 6px",
                borderRadius: "4px",
                background: "var(--hmi-surface-alt)",
                color: "var(--hmi-ink-muted)",
              }}
            >
              {isReplaying ? "REPLAYING" : "DVR SYNC"}
            </span>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: "14px", flexWrap: "wrap" }}>
            {pack.eventPins.map((pin) => {
              const color =
                pin.kind === "spike"
                  ? "var(--hmi-alert)"
                  : pin.kind === "ai"
                    ? "var(--hmi-ai)"
                    : "var(--hmi-ink-muted)";
              return (
                <button
                  key={pin.label}
                  type="button"
                  onClick={() => {
                    setReplaying(false);
                    setScrubberIndex(pin.index);
                  }}
                  className="font-mono"
                  style={{
                    background: "transparent",
                    border: "none",
                    padding: 0,
                    cursor: "pointer",
                    fontSize: "11px",
                    fontWeight: pin.kind === "spike" ? 700 : 500,
                    color,
                    display: "inline-flex",
                    alignItems: "center",
                    gap: "5px",
                  }}
                >
                  <span
                    style={{
                      width: "7px",
                      height: "7px",
                      borderRadius: "9999px",
                      background: color,
                    }}
                  />
                  {pin.label}
                </button>
              );
            })}
          </div>
        </div>

        <div style={{ position: "relative", display: "flex", alignItems: "center" }}>
          <input
            type="range"
            min={0}
            max={pack.snapshots.length - 1}
            step={1}
            value={scrubberIndex}
            onChange={(e) => {
              setReplaying(false);
              setScrubberIndex(Number(e.target.value));
            }}
            className="hmi-scrubber-range"
            aria-label="Synchronized Time-Scrubber"
          />
          {pack.eventPins.map((pin) => {
            const pct = (pin.index / (pack.snapshots.length - 1)) * 100;
            const color =
              pin.kind === "spike"
                ? "var(--hmi-alert)"
                : pin.kind === "ai"
                  ? "var(--hmi-ai)"
                  : "var(--hmi-ink-subtle)";
            return (
              <span
                key={pin.label}
                style={{
                  position: "absolute",
                  left: `${pct}%`,
                  top: "0px",
                  width: "7px",
                  height: "7px",
                  borderRadius: "9999px",
                  background: color,
                  transform: "translate(-50%, -2px)",
                  pointerEvents: "none",
                }}
              />
            );
          })}
        </div>
      </div>
    </footer>
  );
}
