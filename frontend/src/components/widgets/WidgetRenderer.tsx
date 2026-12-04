"use client";

import React, { useEffect, useRef } from "react";
import * as echarts from "echarts";

import { INDUSTRY_PACKS, type IndustryPack } from "@/data/industryPacks";
import type { WidgetConfig } from "@/schemas/dashboard";
import { useHmiStore, type GhostDiffState, type ThemeMode } from "@/store/useHmiStore";

const ECHART_WIDGET_TYPES = new Set([
  "line_chart",
  "area_chart",
  "bar_chart",
  "pie_chart",
  "historical_trend",
]);

function readCssVar(name: string, fallback: string): string {
  if (typeof window === "undefined") return fallback;
  const val = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return val || fallback;
}

function buildPrecisionOption(
  widget: WidgetConfig,
  pack: IndustryPack,
  scrubberIndex: number,
  ghostDiff: GhostDiffState | null,
  _theme: ThemeMode
): echarts.EChartsOption {
  const ink = readCssVar("--hmi-ink", "#191c21");
  const inkMuted = readCssVar("--hmi-ink-muted", "#5f6670");
  const border = readCssVar("--hmi-border", "#dad6cc");
  const surfaceAlt = readCssVar("--hmi-surface-alt", "#eae7df");
  const alertColor = readCssVar("--hmi-alert", "#d14124");
  const aiColor = readCssVar("--hmi-ai", "#2756d6");

  const timestamps = pack.snapshots.map((s) => s.t);
  const isTertiary = widget.widget_key === "W-003";
  const seriesValues = pack.snapshots.map((s) => (isTertiary ? s.tertiary : s.primary));
  const baselineValues = pack.snapshots.map((s) => s.baseline);
  const primaryDev = pack.devices[0];
  const currentTime = timestamps[scrubberIndex] ?? timestamps[0];

  if (widget.type === "pie_chart") {
    return {
      backgroundColor: "transparent",
      tooltip: { trigger: "item" },
      series: [
        {
          type: "pie",
          radius: ["45%", "70%"],
          data: [
            { value: pack.devices.length, name: "ONLINE", itemStyle: { color: ink } },
            { value: 0, name: "OFFLINE", itemStyle: { color: alertColor } },
          ],
        },
      ],
    };
  }

  const showThreshold =
    ghostDiff &&
    (ghostDiff.status === "pending" || ghostDiff.status === "committed") &&
    ghostDiff.thresholdOverlay.widgetKey === widget.widget_key;

  const markLineData: Array<Record<string, unknown>> = [
    {
      xAxis: currentTime,
      lineStyle: { color: ink, width: 1.5, type: "dashed" },
      label: { show: false },
    },
  ];

  if (showThreshold && ghostDiff) {
    markLineData.push({
      yAxis: ghostDiff.thresholdOverlay.value,
      lineStyle: { color: aiColor, width: 1.8, type: "dashed" },
      label: {
        show: true,
        formatter: ghostDiff.thresholdOverlay.label,
        color: aiColor,
        fontSize: 11,
        fontFamily: "monospace",
        position: "insideStartTop",
      },
    });
  }

  const series: echarts.SeriesOption[] = [
    {
      name: widget.title,
      type: widget.type === "bar_chart" ? "bar" : "line",
      smooth: Boolean(widget.visual_config.smooth ?? true),
      symbol: "none",
      lineStyle: { width: 2.2, color: ink },
      itemStyle: { color: ink },
      areaStyle:
        widget.type === "area_chart"
          ? { color: surfaceAlt, opacity: 0.7 }
          : undefined,
      data: seriesValues,
      markArea:
        !isTertiary && primaryDev
          ? {
              silent: true,
              itemStyle: { color: surfaceAlt, opacity: 0.55 },
              data: [
                [
                  { yAxis: primaryDev.normalRange[0] },
                  { yAxis: primaryDev.normalRange[1] },
                ],
              ],
            }
          : undefined,
      markLine: {
        silent: true,
        symbol: "none",
        data: markLineData as never,
      },
    },
  ];

  if (widget.type === "historical_trend" || widget.widget_key === "W-001") {
    series.push({
      name: "Previous 24h",
      type: "line",
      smooth: true,
      symbol: "none",
      lineStyle: { type: "dashed", width: 1.2, color: inkMuted },
      data: baselineValues,
    });
  }

  return {
    backgroundColor: "transparent",
    animationDuration: 220,
    tooltip: { trigger: "axis" },
    grid: { top: 22, right: 16, bottom: 24, left: 42 },
    xAxis: {
      type: "category",
      data: timestamps,
      axisLine: { lineStyle: { color: border } },
      axisLabel: { color: inkMuted, fontSize: 11, fontFamily: "monospace" },
    },
    yAxis: {
      type: "value",
      scale: true,
      axisLabel: { color: inkMuted, fontSize: 11, fontFamily: "monospace" },
      splitLine: { lineStyle: { color: border } },
    },
    series,
  };
}

function EChartCanvas({ widget }: { widget: WidgetConfig }) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const { activePackId, scrubberIndex, ghostDiff, themeMode } = useHmiStore();
  const pack = INDUSTRY_PACKS[activePackId];

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const chart = echarts.init(el);
    chart.setOption(
      buildPrecisionOption(widget, pack, scrubberIndex, ghostDiff, themeMode)
    );

    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(el);
    return () => {
      observer.disconnect();
      chart.dispose();
    };
  }, [widget, pack, scrubberIndex, ghostDiff, themeMode]);

  return (
    <div
      ref={containerRef}
      style={{
        width: "100%",
        height: widget.widget_key === "W-003" ? "135px" : "210px",
      }}
    />
  );
}

export function WidgetRenderer({ widget }: { widget: WidgetConfig }) {
  const { activePackId, scrubberIndex, selectDevice } = useHmiStore();
  const pack = INDUSTRY_PACKS[activePackId];
  const snapshot = pack.snapshots[scrubberIndex] ?? pack.snapshots[0];
  const isAlert = snapshot?.status === "ALERT";

  if (ECHART_WIDGET_TYPES.has(widget.type)) {
    return <EChartCanvas widget={widget} />;
  }

  // ISA-101 Moving Analog Indicator for gauge widgets
  if (widget.type === "gauge") {
    const dev = pack.devices[1] ?? pack.devices[0];
    const val = snapshot.secondary;
    const max = Number(widget.visual_config.max ?? 100);
    const pct = Math.max(0, Math.min(100, Math.round((val / max) * 100)));
    const isHigh = val >= dev.alertThreshold;

    return (
      <div style={{ display: "flex", flexDirection: "column", gap: "10px", paddingTop: "4px" }}>
        <div>
          <div
            className="font-mono"
            style={{
              display: "flex",
              justifyContent: "space-between",
              fontSize: "12px",
              marginBottom: "6px",
            }}
          >
            <span style={{ color: "var(--hmi-ink-muted)" }}>{dev.name}</span>
            <span
              className="tabular-nums"
              style={{
                fontWeight: 700,
                color: isHigh ? "var(--hmi-alert)" : "var(--hmi-ink)",
              }}
            >
              {val.toFixed(1)} {dev.unit}
            </span>
          </div>

          <div
            style={{
              position: "relative",
              height: "20px",
              borderRadius: "4px",
              border: "1px solid var(--hmi-border)",
              background: "var(--hmi-surface-alt)",
              overflow: "hidden",
            }}
          >
            <div
              style={{
                position: "absolute",
                top: 0,
                bottom: 0,
                left: "25%",
                width: "45%",
                background: "var(--hmi-border)",
                opacity: 0.6,
              }}
            />
            <div
              style={{
                position: "absolute",
                top: 0,
                bottom: 0,
                right: 0,
                width: "20%",
                background: "var(--hmi-alert-bg)",
                borderLeft: "1px dashed var(--hmi-alert)",
              }}
            />
            <div
              style={{
                position: "absolute",
                top: "3px",
                bottom: "3px",
                left: 0,
                width: `${pct}%`,
                background: isHigh ? "var(--hmi-alert)" : "var(--hmi-ink)",
                transition: "width 160ms ease",
              }}
            />
          </div>
        </div>
        <div
          className="font-mono"
          style={{
            display: "flex",
            justifyContent: "space-between",
            fontSize: "11px",
            color: "var(--hmi-ink-subtle)",
          }}
        >
          <span>Normal: {dev.normalRange[0]}–{dev.normalRange[1]} {dev.unit}</span>
          <span>Limit: {dev.alertThreshold} {dev.unit}</span>
        </div>
      </div>
    );
  }

  if (widget.type === "metric_card") {
    const unit = String(widget.visual_config.unit ?? pack.devices[0]?.unit ?? "");
    return (
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "center", gap: "4px" }}>
        <div
          className="font-mono tabular-nums"
          style={{
            fontSize: "26px",
            fontWeight: 700,
            color: isAlert ? "var(--hmi-alert)" : "var(--hmi-ink)",
          }}
        >
          {snapshot.primary.toFixed(1)} {unit}
        </div>
        <div className="font-mono" style={{ fontSize: "12px", color: "var(--hmi-ink-muted)" }}>
          Baseline: {snapshot.baseline.toFixed(1)} {unit} @ {snapshot.t}
        </div>
      </div>
    );
  }

  if (widget.type === "device_list") {
    const vals = [snapshot.primary, snapshot.secondary, snapshot.tertiary];
    return (
      <div style={{ overflowX: "auto" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "12px" }}>
          <thead>
            <tr
              className="font-mono"
              style={{
                textAlign: "left",
                borderBottom: "1px solid var(--hmi-border)",
                color: "var(--hmi-ink-subtle)",
              }}
            >
              <th style={{ padding: "8px 10px 8px 0" }}>DEVICE</th>
              <th style={{ padding: "8px 10px 8px 0" }}>ZONE</th>
              <th style={{ padding: "8px 10px 8px 0" }}>READING</th>
              <th style={{ padding: "8px 10px 8px 0" }}>STATE</th>
              <th style={{ padding: "8px 0", textAlign: "right" }}>AI</th>
            </tr>
          </thead>
          <tbody className="font-mono">
            {pack.devices.map((dev, idx) => {
              const v = vals[idx] ?? 0;
              const bad =
                idx === 0 ? isAlert : idx === 1 ? v >= dev.alertThreshold : false;
              return (
                <tr
                  key={dev.device_code}
                  style={{
                    borderBottom: "1px solid var(--hmi-border)",
                    background: bad ? "var(--hmi-alert-bg)" : "transparent",
                  }}
                >
                  <td style={{ padding: "8px 10px 8px 0", fontWeight: 700 }}>
                    {dev.device_code}
                  </td>
                  <td style={{ padding: "8px 10px 8px 0", color: "var(--hmi-ink-muted)" }}>
                    {dev.site_zone}
                  </td>
                  <td
                    className="tabular-nums"
                    style={{
                      padding: "8px 10px 8px 0",
                      fontWeight: 700,
                      color: bad ? "var(--hmi-alert)" : "var(--hmi-ink)",
                    }}
                  >
                    {v.toFixed(1)} {dev.unit}
                  </td>
                  <td style={{ padding: "8px 10px 8px 0" }}>
                    <span
                      style={{
                        padding: "2px 6px",
                        borderRadius: "4px",
                        fontSize: "11px",
                        background: bad ? "var(--hmi-alert)" : "var(--hmi-surface-alt)",
                        color: bad ? "#ffffff" : "var(--hmi-ink-muted)",
                        fontWeight: 600,
                      }}
                    >
                      {bad ? "EXCEPTION" : "NOMINAL"}
                    </span>
                  </td>
                  <td style={{ padding: "8px 0", textAlign: "right" }}>
                    <button
                      type="button"
                      onClick={(e) => {
                        e.stopPropagation();
                        selectDevice(dev.device_code);
                      }}
                      style={{
                        background: "transparent",
                        border: "none",
                        color: "var(--hmi-ai)",
                        textDecoration: "underline",
                        cursor: "pointer",
                        fontSize: "12px",
                      }}
                    >
                      Tanya AI
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    );
  }

  return (
    <div className="font-mono" style={{ fontSize: "12px", color: "var(--hmi-ink-muted)" }}>
      {widget.title} ({widget.type})
    </div>
  );
}
