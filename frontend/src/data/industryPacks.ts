import type { DashboardConfig, WidgetConfig } from "@/schemas/dashboard";

export type IndustryPackId =
  | "manufacturing"
  | "agriculture"
  | "energy"
  | "building"
  | "water";

export interface SpatialDeviceMeta {
  device_code: string;
  name: string;
  device_type: string;
  site_zone: string;
  location: string;
  protocol: "MQTT" | "Modbus/OPC-UA" | "LoRaWAN" | "BACnet" | "Webhook";
  geo_coords: {
    lat?: number;
    lng?: number;
    floor_x?: number;
    floor_y?: number;
    floor_label?: string;
  };
  unit: string;
  normalRange: [number, number];
  alertThreshold: number;
}

export interface TimelineSnapshot {
  t: string;
  primary: number;
  baseline: number;
  secondary: number;
  tertiary: number;
  status: "NORMAL" | "ALERT";
}

export interface IndustryPack {
  id: IndustryPackId;
  name: string;
  sectorLabel: string;
  workspaceLabel: string;
  summary: string;
  spatialModeLabel: string;
  spatialModeType: "floorplan" | "gis";
  causalChain: [string, string, string];
  devices: SpatialDeviceMeta[];
  snapshots: TimelineSnapshot[];
  anomalyIndex: number;
  eventPins: Array<{ index: number; label: string; kind: "calib" | "spike" | "ai" }>;
  dashboard: DashboardConfig;
  ghostProposal: {
    prompt: string;
    summary: string;
    thresholdValue: number;
    thresholdLabel: string;
    addedWidget: WidgetConfig;
  };
}

const TIMESTAMPS = [
  "08:00", "08:30", "09:00", "09:30", "10:00", "10:30", "11:00",
  "11:30", "12:00", "12:30", "13:00", "13:30", "14:00", "14:20",
  "14:45", "15:15", "16:00", "16:30", "17:00", "17:30", "18:00",
];

function buildSnapshots(
  primaryCurve: number[],
  baselineCurve: number[],
  secondaryCurve: number[],
  tertiaryCurve: number[],
  alertThreshold: number
): TimelineSnapshot[] {
  return TIMESTAMPS.map((t, i) => ({
    t,
    primary: primaryCurve[i],
    baseline: baselineCurve[i],
    secondary: secondaryCurve[i],
    tertiary: tertiaryCurve[i],
    status: primaryCurve[i] >= alertThreshold ? "ALERT" : "NORMAL",
  }));
}

export const INDUSTRY_PACKS: Record<IndustryPackId, IndustryPack> = {
  manufacturing: {
    id: "manufacturing",
    name: "Manufacturing & Boiler HMI",
    sectorLabel: "Industrial Manufacturing",
    workspaceLabel: "PLANT-A · Boiler Operations",
    summary: "Pemantauan suhu boiler, beban katup uap, dan kelembapan hall berbasis ISA-101.",
    spatialModeLabel: "Denah Plant A · Lantai 1",
    spatialModeType: "floorplan",
    causalChain: ["DEV-001", "DEV-006", "DEV-002"],
    devices: [
      {
        device_code: "DEV-001",
        name: "Boiler Core Sensor",
        device_type: "temperature",
        site_zone: "Zone A · Boiler Bay",
        location: "Boiler Bay 01",
        protocol: "Modbus/OPC-UA",
        geo_coords: { floor_x: 22, floor_y: 44, floor_label: "Lantai 1" },
        unit: "°C",
        normalRange: [55, 68],
        alertThreshold: 70,
      },
      {
        device_code: "DEV-006",
        name: "Main Steam Valve",
        device_type: "valve_load",
        site_zone: "Zone B · Steam Header",
        location: "Main Steam Header",
        protocol: "MQTT",
        geo_coords: { floor_x: 52, floor_y: 46, floor_label: "Lantai 1" },
        unit: "%",
        normalRange: [25, 70],
        alertThreshold: 75,
      },
      {
        device_code: "DEV-002",
        name: "Hall Ambient Sensor",
        device_type: "humidity",
        site_zone: "Zone C · Production Hall",
        location: "Production Hall East",
        protocol: "MQTT",
        geo_coords: { floor_x: 80, floor_y: 52, floor_label: "Lantai 1" },
        unit: "%RH",
        normalRange: [40, 62],
        alertThreshold: 70,
      },
    ],
    snapshots: buildSnapshots(
      [58.2, 59.0, 60.1, 61.3, 61.8, 62.4, 63.0, 63.5, 64.1, 64.8, 65.9, 67.4, 71.2, 74.8, 72.1, 68.4, 65.2, 63.8, 62.7, 61.9, 61.2],
      [58.0, 58.6, 59.5, 60.2, 60.9, 61.4, 62.0, 62.3, 62.8, 63.1, 63.4, 63.5, 63.3, 63.4, 63.0, 62.6, 62.1, 61.8, 61.3, 60.8, 60.4],
      [38, 40, 41, 43, 43, 44, 45, 47, 48, 50, 54, 61, 78, 89, 82, 66, 53, 48, 45, 42, 41],
      [49.2, 49.8, 50.1, 50.4, 50.7, 51.0, 51.2, 51.6, 52.0, 52.5, 53.2, 54.0, 56.8, 59.4, 58.1, 55.3, 53.1, 52.0, 51.4, 50.8, 50.3],
      70
    ),
    anomalyIndex: 13,
    eventPins: [
      { index: 6, label: "11:00 Calib", kind: "calib" },
      { index: 13, label: "14:20 Spike", kind: "spike" },
      { index: 17, label: "16:30 AI Rule", kind: "ai" },
    ],
    dashboard: {
      schema_version: "1.0",
      name: "Plant A · Boiler Precision HMI",
      description: "Calm-by-Exception 12-column industrial workspace",
      default_time_range: "24h",
      refresh_interval_seconds: 30,
      layout: { columns: 12, row_height: 80, gap: 16 },
      widgets: [
        {
          widget_key: "W-001",
          type: "line_chart",
          title: "Boiler Core Temperature",
          position: { x: 0, y: 0, w: 7, h: 4 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["DEV-001"],
            metrics: ["temperature"],
            aggregation: "avg",
            interval: "1h",
          },
          visual_config: { smooth: true, unit: "°C" },
        },
        {
          widget_key: "W-002",
          type: "gauge",
          title: "Steam Valve & Pressure Load",
          position: { x: 7, y: 0, w: 5, h: 2 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["DEV-006"],
            metrics: ["valve_opening"],
            aggregation: "latest",
          },
          visual_config: { min: 0, max: 100, unit: "%" },
        },
        {
          widget_key: "W-003",
          type: "area_chart",
          title: "Hall Ambient Humidity",
          position: { x: 7, y: 2, w: 5, h: 2 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["DEV-002"],
            metrics: ["humidity"],
            aggregation: "avg",
            interval: "1h",
          },
          visual_config: { smooth: true, unit: "%RH" },
        },
        {
          widget_key: "W-004",
          type: "device_list",
          title: "Connected Plant Fleet",
          position: { x: 0, y: 4, w: 12, h: 4 },
          data_binding: {
            source_kind: "device_status",
            device_ids: ["DEV-001", "DEV-006", "DEV-002"],
            metrics: [],
          },
          visual_config: {},
        },
      ],
    },
    ghostProposal: {
      prompt: "Pasang alert > 70°C & bandingkan 24 jam lalu",
      summary: "Tambah widget Thermal Drift (W-005) & pasang threshold alert > 70°C pada Boiler DEV-001",
      thresholdValue: 70,
      thresholdLabel: "PROPOSED ALERT > 70°C",
      addedWidget: {
        widget_key: "W-005",
        type: "historical_trend",
        title: "Thermal Drift vs Previous 24h",
        position: { x: 7, y: 4, w: 5, h: 4 },
        data_binding: {
          source_kind: "telemetry",
          device_ids: ["DEV-001"],
          metrics: ["temperature"],
          aggregation: "avg",
          interval: "1h",
        },
        visual_config: { smooth: true, unit: "°C" },
      },
    },
  },

  agriculture: {
    id: "agriculture",
    name: "Smart Agriculture & Irrigation",
    sectorLabel: "Precision Agriculture",
    workspaceLabel: "AGRI-NORTH · Drip & Soil Grid",
    summary: "Kelembapan tanah, pompa irigasi otomatis, dan mikroklimat lahan berbasis GIS.",
    spatialModeLabel: "Peta Blok Lahan · GPS GIS",
    spatialModeType: "gis",
    causalChain: ["AG-001", "AG-002", "AG-003"],
    devices: [
      {
        device_code: "AG-001",
        name: "Soil Moisture Probe A1",
        device_type: "soil_moisture",
        site_zone: "Block A · West Ridge",
        location: "Block A Sector 1",
        protocol: "LoRaWAN",
        geo_coords: { lat: -6.8915, lng: 107.6107 },
        unit: "%VWC",
        normalRange: [32, 55],
        alertThreshold: 60,
      },
      {
        device_code: "AG-002",
        name: "Drip Irrigation Pump",
        device_type: "pump_flow",
        site_zone: "Block A · Pump House",
        location: "Main Manifold",
        protocol: "LoRaWAN",
        geo_coords: { lat: -6.8921, lng: 107.6122 },
        unit: "L/m",
        normalRange: [20, 75],
        alertThreshold: 80,
      },
      {
        device_code: "AG-003",
        name: "Canopy Weather Station",
        device_type: "ambient_temp",
        site_zone: "Block B · Greenhouse",
        location: "Central Mast",
        protocol: "MQTT",
        geo_coords: { lat: -6.8908, lng: 107.6134 },
        unit: "°C",
        normalRange: [22, 32],
        alertThreshold: 36,
      },
    ],
    snapshots: buildSnapshots(
      [42, 41, 40, 39, 38, 37, 36, 35, 34, 33, 32, 31, 61, 64, 62, 54, 48, 46, 45, 44, 43],
      [44, 43, 42, 42, 41, 40, 40, 39, 38, 38, 37, 37, 36, 36, 36, 35, 35, 35, 34, 34, 34],
      [25, 25, 26, 26, 28, 30, 32, 34, 35, 38, 42, 48, 82, 86, 79, 55, 40, 32, 28, 26, 25],
      [24.1, 24.5, 25.2, 26.0, 27.1, 28.4, 29.0, 29.8, 30.5, 31.2, 31.8, 32.0, 32.6, 33.1, 32.4, 30.8, 29.2, 28.0, 27.1, 26.3, 25.6],
      60
    ),
    anomalyIndex: 13,
    eventPins: [
      { index: 6, label: "11:00 Valve Check", kind: "calib" },
      { index: 13, label: "14:20 Over-Irrigation", kind: "spike" },
      { index: 17, label: "16:30 AI Auto-Stop", kind: "ai" },
    ],
    dashboard: {
      schema_version: "1.0",
      name: "Agri North · Precision Irrigation",
      description: "LoRaWAN soil moisture & automated pump telemetry",
      default_time_range: "24h",
      refresh_interval_seconds: 30,
      layout: { columns: 12, row_height: 80, gap: 16 },
      widgets: [
        {
          widget_key: "W-001",
          type: "line_chart",
          title: "Soil Moisture (%VWC)",
          position: { x: 0, y: 0, w: 7, h: 4 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["AG-001"],
            metrics: ["soil_moisture"],
            aggregation: "avg",
            interval: "1h",
          },
          visual_config: { smooth: true, unit: "%VWC" },
        },
        {
          widget_key: "W-002",
          type: "gauge",
          title: "Drip Pump Flow Load",
          position: { x: 7, y: 0, w: 5, h: 2 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["AG-002"],
            metrics: ["flow_rate"],
            aggregation: "latest",
          },
          visual_config: { min: 0, max: 100, unit: "L/m" },
        },
        {
          widget_key: "W-003",
          type: "area_chart",
          title: "Canopy Air Temperature",
          position: { x: 7, y: 2, w: 5, h: 2 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["AG-003"],
            metrics: ["temperature"],
            aggregation: "avg",
            interval: "1h",
          },
          visual_config: { smooth: true, unit: "°C" },
        },
        {
          widget_key: "W-004",
          type: "device_list",
          title: "Field Sensor Nodes",
          position: { x: 0, y: 4, w: 12, h: 4 },
          data_binding: {
            source_kind: "device_status",
            device_ids: ["AG-001", "AG-002", "AG-003"],
            metrics: [],
          },
          visual_config: {},
        },
      ],
    },
    ghostProposal: {
      prompt: "Deteksi over-irrigation & matikan pompa otomatis > 60% VWC",
      summary: "Tambah widget Evapotranspiration Delta (W-005) & threshold > 60% VWC",
      thresholdValue: 60,
      thresholdLabel: "PROPOSED CUTOFF > 60% VWC",
      addedWidget: {
        widget_key: "W-005",
        type: "historical_trend",
        title: "Moisture vs Evapotranspiration",
        position: { x: 7, y: 4, w: 5, h: 4 },
        data_binding: {
          source_kind: "telemetry",
          device_ids: ["AG-001"],
          metrics: ["soil_moisture"],
          aggregation: "avg",
          interval: "1h",
        },
        visual_config: { smooth: true, unit: "%VWC" },
      },
    },
  },

  energy: {
    id: "energy",
    name: "Energy & Power Quality",
    sectorLabel: "Energy & Utilities",
    workspaceLabel: "GRID-01 · Main Substation",
    summary: "Beban daya kW, faktor daya, dan integrasi BESS untuk pencegahan peak tariff.",
    spatialModeLabel: "Denah Gardu & Panel",
    spatialModeType: "floorplan",
    causalChain: ["EN-001", "EN-002", "EN-003"],
    devices: [
      {
        device_code: "EN-001",
        name: "Main Feeder Meter",
        device_type: "power_kw",
        site_zone: "Substation · Bay 1",
        location: "Incoming 20kV",
        protocol: "Modbus/OPC-UA",
        geo_coords: { floor_x: 24, floor_y: 42, floor_label: "Panel Room" },
        unit: "kW",
        normalRange: [180, 390],
        alertThreshold: 420,
      },
      {
        device_code: "EN-002",
        name: "Transformer Load Ratio",
        device_type: "load_pct",
        site_zone: "Substation · Trafo 2",
        location: "Transformer B",
        protocol: "Modbus/OPC-UA",
        geo_coords: { floor_x: 54, floor_y: 48, floor_label: "Panel Room" },
        unit: "%",
        normalRange: [35, 78],
        alertThreshold: 85,
      },
      {
        device_code: "EN-003",
        name: "BESS Inverter Bank",
        device_type: "battery_soc",
        site_zone: "Battery Yard",
        location: "BESS Rack 01",
        protocol: "MQTT",
        geo_coords: { floor_x: 82, floor_y: 50, floor_label: "Outdoor Yard" },
        unit: "%SoC",
        normalRange: [30, 95],
        alertThreshold: 98,
      },
    ],
    snapshots: buildSnapshots(
      [240, 255, 270, 295, 310, 328, 340, 355, 368, 380, 395, 410, 445, 472, 450, 398, 360, 342, 320, 290, 265],
      [235, 245, 260, 280, 295, 310, 325, 335, 345, 355, 360, 365, 368, 370, 365, 350, 330, 315, 295, 275, 250],
      [48, 51, 54, 59, 62, 65, 68, 71, 73, 76, 79, 82, 89, 94, 90, 79, 72, 68, 64, 58, 53],
      [88, 88, 86, 85, 84, 82, 80, 79, 78, 76, 74, 72, 66, 61, 63, 68, 74, 78, 81, 84, 86],
      420
    ),
    anomalyIndex: 13,
    eventPins: [
      { index: 6, label: "11:00 Tariff Shift", kind: "calib" },
      { index: 13, label: "14:20 Peak Demand", kind: "spike" },
      { index: 17, label: "16:30 BESS Discharge", kind: "ai" },
    ],
    dashboard: {
      schema_version: "1.0",
      name: "Substation · Power Quality HMI",
      description: "Peak demand & transformer load telemetry",
      default_time_range: "24h",
      refresh_interval_seconds: 30,
      layout: { columns: 12, row_height: 80, gap: 16 },
      widgets: [
        {
          widget_key: "W-001",
          type: "line_chart",
          title: "Main Feeder Active Power",
          position: { x: 0, y: 0, w: 7, h: 4 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["EN-001"],
            metrics: ["power_kw"],
            aggregation: "avg",
            interval: "1h",
          },
          visual_config: { smooth: true, unit: "kW" },
        },
        {
          widget_key: "W-002",
          type: "gauge",
          title: "Transformer Utilization",
          position: { x: 7, y: 0, w: 5, h: 2 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["EN-002"],
            metrics: ["load_pct"],
            aggregation: "latest",
          },
          visual_config: { min: 0, max: 100, unit: "%" },
        },
        {
          widget_key: "W-003",
          type: "area_chart",
          title: "BESS State of Charge",
          position: { x: 7, y: 2, w: 5, h: 2 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["EN-003"],
            metrics: ["soc"],
            aggregation: "avg",
            interval: "1h",
          },
          visual_config: { smooth: true, unit: "%SoC" },
        },
        {
          widget_key: "W-004",
          type: "device_list",
          title: "Substation Assets",
          position: { x: 0, y: 4, w: 12, h: 4 },
          data_binding: {
            source_kind: "device_status",
            device_ids: ["EN-001", "EN-002", "EN-003"],
            metrics: [],
          },
          visual_config: {},
        },
      ],
    },
    ghostProposal: {
      prompt: "Aktifkan peak shaving BESS saat beban > 420 kW",
      summary: "Tambah widget Peak Shaving Savings (W-005) & threshold 420 kW",
      thresholdValue: 420,
      thresholdLabel: "PEAK SHAVING > 420 kW",
      addedWidget: {
        widget_key: "W-005",
        type: "historical_trend",
        title: "Peak Demand vs Baseline",
        position: { x: 7, y: 4, w: 5, h: 4 },
        data_binding: {
          source_kind: "telemetry",
          device_ids: ["EN-001"],
          metrics: ["power_kw"],
          aggregation: "avg",
          interval: "1h",
        },
        visual_config: { smooth: true, unit: "kW" },
      },
    },
  },

  building: {
    id: "building",
    name: "Smart Building & HVAC",
    sectorLabel: "Commercial Facility",
    workspaceLabel: "TOWER-B · HVAC & IAQ",
    summary: "Kualitas udara CO₂ ruang kerja, efisiensi chiller, dan kenyamanan termal.",
    spatialModeLabel: "Denah Tower B · Lantai 12",
    spatialModeType: "floorplan",
    causalChain: ["BLD-001", "BLD-002", "BLD-003"],
    devices: [
      {
        device_code: "BLD-001",
        name: "AHU-12 CO2 Sensor",
        device_type: "co2_ppm",
        site_zone: "Floor 12 · Open Office",
        location: "Zone North",
        protocol: "BACnet",
        geo_coords: { floor_x: 28, floor_y: 38, floor_label: "Floor 12" },
        unit: "ppm",
        normalRange: [400, 850],
        alertThreshold: 950,
      },
      {
        device_code: "BLD-002",
        name: "Chiller Valve Loop",
        device_type: "valve_load",
        site_zone: "Floor 12 · Mechanical",
        location: "Riser Shaft B",
        protocol: "BACnet",
        geo_coords: { floor_x: 56, floor_y: 56, floor_label: "Floor 12" },
        unit: "%",
        normalRange: [25, 75],
        alertThreshold: 82,
      },
      {
        device_code: "BLD-003",
        name: "Zone Thermal Comfort",
        device_type: "temperature",
        site_zone: "Floor 12 · Meeting Wing",
        location: "Boardroom 12A",
        protocol: "MQTT",
        geo_coords: { floor_x: 80, floor_y: 40, floor_label: "Floor 12" },
        unit: "°C",
        normalRange: [21, 25],
        alertThreshold: 27,
      },
    ],
    snapshots: buildSnapshots(
      [440, 480, 520, 590, 640, 690, 730, 780, 820, 860, 900, 940, 1020, 1140, 1060, 910, 810, 720, 640, 560, 490],
      [430, 460, 500, 550, 590, 630, 670, 700, 730, 750, 770, 790, 800, 810, 790, 750, 700, 650, 590, 520, 470],
      [32, 35, 38, 42, 46, 50, 54, 58, 63, 68, 74, 79, 86, 92, 87, 75, 64, 55, 48, 42, 36],
      [22.4, 22.6, 22.8, 23.0, 23.2, 23.4, 23.6, 23.8, 24.0, 24.2, 24.5, 24.8, 25.4, 26.1, 25.6, 24.7, 24.0, 23.6, 23.2, 22.9, 22.6],
      950
    ),
    anomalyIndex: 13,
    eventPins: [
      { index: 6, label: "11:00 Townhall", kind: "calib" },
      { index: 13, label: "14:20 CO2 Peak", kind: "spike" },
      { index: 17, label: "16:30 Fresh Air Boost", kind: "ai" },
    ],
    dashboard: {
      schema_version: "1.0",
      name: "Tower B · HVAC & Air Quality",
      description: "Indoor air quality & chiller optimization",
      default_time_range: "24h",
      refresh_interval_seconds: 30,
      layout: { columns: 12, row_height: 80, gap: 16 },
      widgets: [
        {
          widget_key: "W-001",
          type: "line_chart",
          title: "Open Office CO2 Concentration",
          position: { x: 0, y: 0, w: 7, h: 4 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["BLD-001"],
            metrics: ["co2_ppm"],
            aggregation: "avg",
            interval: "1h",
          },
          visual_config: { smooth: true, unit: "ppm" },
        },
        {
          widget_key: "W-002",
          type: "gauge",
          title: "AHU Fresh Air Damper",
          position: { x: 7, y: 0, w: 5, h: 2 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["BLD-002"],
            metrics: ["damper_pct"],
            aggregation: "latest",
          },
          visual_config: { min: 0, max: 100, unit: "%" },
        },
        {
          widget_key: "W-003",
          type: "area_chart",
          title: "Boardroom Temperature",
          position: { x: 7, y: 2, w: 5, h: 2 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["BLD-003"],
            metrics: ["temperature"],
            aggregation: "avg",
            interval: "1h",
          },
          visual_config: { smooth: true, unit: "°C" },
        },
        {
          widget_key: "W-004",
          type: "device_list",
          title: "Floor 12 HVAC Nodes",
          position: { x: 0, y: 4, w: 12, h: 4 },
          data_binding: {
            source_kind: "device_status",
            device_ids: ["BLD-001", "BLD-002", "BLD-003"],
            metrics: [],
          },
          visual_config: {},
        },
      ],
    },
    ghostProposal: {
      prompt: "Buka damper fresh-air saat CO2 > 950 ppm",
      summary: "Tambah widget IAQ Ventilation Drift (W-005) & threshold 950 ppm",
      thresholdValue: 950,
      thresholdLabel: "VENTILATION BOOST > 950 ppm",
      addedWidget: {
        widget_key: "W-005",
        type: "historical_trend",
        title: "CO2 Trend vs Occupancy",
        position: { x: 7, y: 4, w: 5, h: 4 },
        data_binding: {
          source_kind: "telemetry",
          device_ids: ["BLD-001"],
          metrics: ["co2_ppm"],
          aggregation: "avg",
          interval: "1h",
        },
        visual_config: { smooth: true, unit: "ppm" },
      },
    },
  },

  water: {
    id: "water",
    name: "Water & Environmental",
    sectorLabel: "Water Treatment & Environment",
    workspaceLabel: "WTP-03 · Intake & Quality",
    summary: "Pemantauan kekeruhan (NTU), debit pompa, dan pH air baku secara kontinu.",
    spatialModeLabel: "Peta Titik Pantau Sungai & WTP",
    spatialModeType: "gis",
    causalChain: ["WTR-001", "WTR-002", "WTR-003"],
    devices: [
      {
        device_code: "WTR-001",
        name: "Intake Turbidity Sensor",
        device_type: "turbidity",
        site_zone: "River Intake · Weir 1",
        location: "Upstream Gate",
        protocol: "LoRaWAN",
        geo_coords: { lat: -6.9147, lng: 107.6098 },
        unit: "NTU",
        normalRange: [1.0, 4.5],
        alertThreshold: 5.0,
      },
      {
        device_code: "WTR-002",
        name: "Coagulant Dosing Pump",
        device_type: "dosing_rate",
        site_zone: "Clarifier Basin",
        location: "Dosing Skid A",
        protocol: "Modbus/OPC-UA",
        geo_coords: { lat: -6.9154, lng: 107.6112 },
        unit: "%",
        normalRange: [20, 70],
        alertThreshold: 80,
      },
      {
        device_code: "WTR-003",
        name: "Outlet pH Analyzer",
        device_type: "ph",
        site_zone: "Clearwell Reservoir",
        location: "Distribution Header",
        protocol: "MQTT",
        geo_coords: { lat: -6.9162, lng: 107.6129 },
        unit: "pH",
        normalRange: [6.5, 8.2],
        alertThreshold: 8.5,
      },
    ],
    snapshots: buildSnapshots(
      [2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 2.8, 3.0, 3.3, 3.6, 4.1, 4.7, 6.2, 7.8, 6.9, 5.1, 4.2, 3.5, 3.0, 2.7, 2.4],
      [2.0, 2.1, 2.1, 2.2, 2.3, 2.3, 2.4, 2.5, 2.5, 2.6, 2.6, 2.7, 2.7, 2.8, 2.7, 2.6, 2.5, 2.4, 2.3, 2.2, 2.1],
      [30, 31, 32, 33, 35, 36, 39, 42, 46, 51, 58, 66, 84, 93, 88, 72, 58, 49, 42, 37, 34],
      [7.1, 7.1, 7.2, 7.2, 7.2, 7.1, 7.1, 7.0, 7.0, 6.9, 6.9, 6.8, 6.7, 6.6, 6.7, 6.9, 7.0, 7.1, 7.1, 7.2, 7.2],
      5.0
    ),
    anomalyIndex: 13,
    eventPins: [
      { index: 6, label: "11:00 Flush", kind: "calib" },
      { index: 13, label: "14:20 Runoff Spike", kind: "spike" },
      { index: 17, label: "16:30 AI Dosing", kind: "ai" },
    ],
    dashboard: {
      schema_version: "1.0",
      name: "WTP-03 · Water Quality Compliance",
      description: "Turbidity, coagulant dosing & pH audit trail",
      default_time_range: "24h",
      refresh_interval_seconds: 30,
      layout: { columns: 12, row_height: 80, gap: 16 },
      widgets: [
        {
          widget_key: "W-001",
          type: "line_chart",
          title: "River Intake Turbidity (NTU)",
          position: { x: 0, y: 0, w: 7, h: 4 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["WTR-001"],
            metrics: ["turbidity"],
            aggregation: "avg",
            interval: "1h",
          },
          visual_config: { smooth: true, unit: "NTU" },
        },
        {
          widget_key: "W-002",
          type: "gauge",
          title: "Coagulant Dosing Rate",
          position: { x: 7, y: 0, w: 5, h: 2 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["WTR-002"],
            metrics: ["dosing_pct"],
            aggregation: "latest",
          },
          visual_config: { min: 0, max: 100, unit: "%" },
        },
        {
          widget_key: "W-003",
          type: "area_chart",
          title: "Outlet pH Balance",
          position: { x: 7, y: 2, w: 5, h: 2 },
          data_binding: {
            source_kind: "telemetry",
            device_ids: ["WTR-003"],
            metrics: ["ph"],
            aggregation: "avg",
            interval: "1h",
          },
          visual_config: { smooth: true, unit: "pH" },
        },
        {
          widget_key: "W-004",
          type: "device_list",
          title: "WTP Monitoring Stations",
          position: { x: 0, y: 4, w: 12, h: 4 },
          data_binding: {
            source_kind: "device_status",
            device_ids: ["WTR-001", "WTR-002", "WTR-003"],
            metrics: [],
          },
          visual_config: {},
        },
      ],
    },
    ghostProposal: {
      prompt: "Compliance alert jika turbidity > 5.0 NTU",
      summary: "Tambah widget Turbidity SLA Audit (W-005) & threshold 5.0 NTU",
      thresholdValue: 5.0,
      thresholdLabel: "COMPLIANCE LIMIT > 5.0 NTU",
      addedWidget: {
        widget_key: "W-005",
        type: "historical_trend",
        title: "Turbidity SLA vs Yesterday",
        position: { x: 7, y: 4, w: 5, h: 4 },
        data_binding: {
          source_kind: "telemetry",
          device_ids: ["WTR-001"],
          metrics: ["turbidity"],
          aggregation: "avg",
          interval: "1h",
        },
        visual_config: { smooth: true, unit: "NTU" },
      },
    },
  },
};
