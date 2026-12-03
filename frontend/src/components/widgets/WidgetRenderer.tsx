"use client";

import React, { useEffect, useRef } from "react";
import * as echarts from "echarts";
import type { WidgetConfig } from "@/schemas/dashboard";

const ECHART_WIDGET_TYPES = new Set([
  "line_chart",
  "area_chart",
  "bar_chart",
  "pie_chart",
  "gauge",
  "historical_trend",
]);

function buildSafeEChartsOption(widget: WidgetConfig): echarts.EChartsOption {
  const metricLabel = widget.data_binding.metrics[0] || "value";
  const timestamps = ["08:00", "09:00", "10:00", "11:00", "12:00", "13:00"];
  const sampleValues = [27.4, 28.1, 29.0, 30.2, 29.5, 28.8];

  if (widget.type === "gauge") {
    const min = Number(widget.visual_config.min ?? 0);
    const max = Number(widget.visual_config.max ?? 100);
    const unit = String(widget.visual_config.unit ?? "°C");
    return {
      backgroundColor: "transparent",
      series: [
        {
          type: "gauge",
          min,
          max,
          progress: { show: true, width: 12 },
          axisLine: { lineStyle: { width: 12 } },
          detail: { valueAnimation: true, formatter: `{value} ${unit}`, fontSize: 16, color: "#e2e8f0" },
          data: [{ value: 28.8, name: metricLabel }],
        },
      ],
    };
  }

  if (widget.type === "pie_chart") {
    return {
      backgroundColor: "transparent",
      tooltip: { trigger: "item" },
      legend: { bottom: 0, textStyle: { color: "#94a3b8" } },
      series: [
        {
          type: "pie",
          radius: widget.visual_config.donut ? ["45%", "70%"] : "65%",
          data: [
            { value: 20, name: "ONLINE" },
            { value: 2, name: "OFFLINE" },
            { value: 1, name: "STALE" },
          ],
        },
      ],
    };
  }

  const isArea = widget.type === "area_chart";
  const isBar = widget.type === "bar_chart";
  const series: echarts.SeriesOption[] = [
    {
      name: metricLabel,
      type: isBar ? "bar" : "line",
      smooth: Boolean(widget.visual_config.smooth ?? true),
      areaStyle: isArea ? { opacity: 0.25 } : undefined,
      data: sampleValues,
      itemStyle: { color: "#6366f1" },
    },
  ];

  if (widget.type === "historical_trend") {
    series.push({
      name: `${metricLabel} (prev)`,
      type: "line",
      smooth: true,
      lineStyle: { type: "dashed", color: "#94a3b8" },
      data: [25.9, 26.4, 27.1, 28.0, 27.6, 27.2],
    });
  }

  return {
    backgroundColor: "transparent",
    tooltip: { trigger: "axis" },
    grid: { top: 24, right: 16, bottom: 28, left: 40 },
    xAxis: {
      type: "category",
      data: timestamps,
      axisLabel: { color: "#94a3b8" },
    },
    yAxis: {
      type: "value",
      axisLabel: { color: "#94a3b8" },
      splitLine: { lineStyle: { color: "#1e293b" } },
    },
    series,
  };
}

function EChartCanvas({ widget }: { widget: WidgetConfig }) {
  const containerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const chart = echarts.init(el);
    chart.setOption(buildSafeEChartsOption(widget));

    const observer = new ResizeObserver(() => chart.resize());
    observer.observe(el);
    return () => {
      observer.disconnect();
      chart.dispose();
    };
  }, [widget]);

  return <div ref={containerRef} style={{ width: "100%", height: "220px" }} />;
}

export function WidgetRenderer({ widget }: { widget: WidgetConfig }) {
  if (ECHART_WIDGET_TYPES.has(widget.type)) {
    return <EChartCanvas widget={widget} />;
  }

  if (widget.type === "metric_card") {
    const unit = String(widget.visual_config.unit ?? "°C");
    return (
      <div style={{ display: "flex", flexDirection: "column", justifyContent: "center", height: "120px" }}>
        <div style={{ fontSize: "2rem", fontWeight: 700, color: "#f8fafc" }}>28.8 {unit}</div>
        <div style={{ fontSize: "0.85rem", color: "#34d399" }}>
          +1.6% vs previous period ({widget.data_binding.device_ids[0] || "DEV-001"})
        </div>
      </div>
    );
  }

  if (widget.type === "status_indicator") {
    return (
      <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", height: "100px" }}>
        <span
          style={{
            width: 12,
            height: 12,
            borderRadius: "9999px",
            backgroundColor: "#22c55e",
            display: "inline-block",
          }}
        />
        <div>
          <div style={{ fontWeight: 600, color: "#f8fafc" }}>ONLINE</div>
          <div style={{ fontSize: "0.8rem", color: "#94a3b8" }}>
            {widget.data_binding.device_ids.join(", ") || "GW-001"} — Heartbeat OK
          </div>
        </div>
      </div>
    );
  }

  if (widget.type === "device_list") {
    const devices = [
      { code: "DEV-001", name: "Temperature Sensor 01", status: "ONLINE" },
      { code: "DEV-002", name: "Humidity Sensor 01", status: "ONLINE" },
      { code: "DEV-006", name: "Backup Temp Sensor 02", status: "OFFLINE" },
    ];
    return (
      <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
        {devices.map((d) => (
          <div
            key={d.code}
            style={{
              display: "flex",
              justifyContent: "space-between",
              padding: "0.5rem 0.75rem",
              borderRadius: "0.375rem",
              backgroundColor: "#0f172a",
              fontSize: "0.85rem",
            }}
          >
            <span>{d.code} — {d.name}</span>
            <span style={{ color: d.status === "ONLINE" ? "#22c55e" : "#ef4444", fontWeight: 600 }}>
              {d.status}
            </span>
          </div>
        ))}
      </div>
    );
  }

  // data_table
  return (
    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" }}>
      <thead>
        <tr style={{ textAlign: "left", borderBottom: "1px solid #334155", color: "#94a3b8" }}>
          <th style={{ padding: "0.4rem" }}>Device</th>
          <th style={{ padding: "0.4rem" }}>Metric</th>
          <th style={{ padding: "0.4rem" }}>Latest</th>
        </tr>
      </thead>
      <tbody>
        <tr style={{ borderBottom: "1px solid #1e293b" }}>
          <td style={{ padding: "0.4rem" }}>DEV-001</td>
          <td style={{ padding: "0.4rem" }}>temperature</td>
          <td style={{ padding: "0.4rem" }}>28.8 °C</td>
        </tr>
        <tr>
          <td style={{ padding: "0.4rem" }}>DEV-002</td>
          <td style={{ padding: "0.4rem" }}>humidity</td>
          <td style={{ padding: "0.4rem" }}>65.2 %</td>
        </tr>
      </tbody>
    </table>
  );
}
