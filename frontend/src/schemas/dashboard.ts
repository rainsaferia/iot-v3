import { z } from "zod";

export const WidgetTypeSchema = z.enum([
  "metric_card",
  "line_chart",
  "area_chart",
  "bar_chart",
  "pie_chart",
  "gauge",
  "data_table",
  "status_indicator",
  "historical_trend",
  "device_list",
]);

export type WidgetType = z.infer<typeof WidgetTypeSchema>;

export const WidgetPositionSchema = z
  .object({
    x: z.number().int().min(0).max(11),
    y: z.number().int().min(0),
    w: z.number().int().min(2).max(12),
    h: z.number().int().min(2).max(12),
  })
  .strict()
  .refine((pos) => pos.x + pos.w <= 12, {
    message: "Widget position x + w must not exceed 12 columns",
  });

export const WidgetDataBindingSchema = z
  .object({
    source_kind: z.enum(["telemetry", "device_status", "alerts"]),
    device_ids: z.array(z.string()).default([]),
    device_group: z.string().nullable().optional(),
    metrics: z.array(z.string()).default([]),
    aggregation: z
      .enum(["raw", "avg", "min", "max", "sum", "count", "latest"])
      .nullable()
      .optional(),
    interval: z
      .enum(["1m", "5m", "15m", "1h", "6h", "1d"])
      .nullable()
      .optional(),
    time_range_override: z
      .enum(["15m", "1h", "6h", "24h", "7d", "30d"])
      .nullable()
      .optional(),
  })
  .strict();

export const WidgetConfigSchema = z
  .object({
    widget_key: z.string().regex(/^W-[0-9]{3}$/),
    type: WidgetTypeSchema,
    title: z.string().min(1).max(120),
    position: WidgetPositionSchema,
    data_binding: WidgetDataBindingSchema,
    visual_config: z.record(z.unknown()).default({}),
  })
  .strict();

export type WidgetConfig = z.infer<typeof WidgetConfigSchema>;

const FORBIDDEN_JS_PATTERNS = [
  "<script",
  "javascript:",
  "onerror=",
  "onload=",
  "eval(",
  "new function",
  "=>",
];

function containsExecutableJs(val: unknown): boolean {
  if (typeof val === "string") {
    const lower = val.toLowerCase();
    return FORBIDDEN_JS_PATTERNS.some((p) => lower.includes(p));
  }
  if (Array.isArray(val)) {
    return val.some(containsExecutableJs);
  }
  if (val && typeof val === "object") {
    return Object.entries(val).some(
      ([k, v]) => containsExecutableJs(k) || containsExecutableJs(v)
    );
  }
  return false;
}

export const ZorivaDashboardConfigSchema = z
  .object({
    schema_version: z.literal("1.0"),
    name: z.string().min(2).max(150),
    description: z.string().max(500).nullable().optional(),
    default_time_range: z
      .enum(["15m", "1h", "6h", "24h", "7d", "30d"])
      .default("24h"),
    refresh_interval_seconds: z
      .union([
        z.literal(0),
        z.literal(5),
        z.literal(10),
        z.literal(30),
        z.literal(60),
        z.literal(300),
      ])
      .default(30),
    layout: z
      .object({
        columns: z.literal(12),
        row_height: z.number().int().min(40).max(160).default(80),
        gap: z.number().int().min(4).max(32).default(16),
      })
      .strict(),
    widgets: z.array(WidgetConfigSchema).max(30),
  })
  .strict()
  .superRefine((cfg, ctx) => {
    const keys = new Set<string>();
    for (const w of cfg.widgets) {
      if (keys.has(w.widget_key)) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          message: `Duplicate widget_key '${w.widget_key}'`,
        });
      }
      keys.add(w.widget_key);
    }
    if (containsExecutableJs(cfg)) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: "Executable JavaScript patterns are forbidden in dashboard config",
      });
    }
  });

export type DashboardConfig = z.infer<typeof ZorivaDashboardConfigSchema>;
