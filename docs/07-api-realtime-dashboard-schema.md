# DOCUMENT 07 — API CONTRACT, REALTIME & DASHBOARD SCHEMA SPECIFICATION
## ZORIVA IoT AI Harness

| Metadata | Detail |
|---|---|
| Document ID | ZORIVA-IOT-AIH-API-007 |
| Version | 1.0 |
| Status | Approval |
| Product | ZORIVA IoT Dashboard Builder |
| Component | REST API, SSE, WebSocket, MQTT & Dashboard JSON Schema |
| Dependency | INDEX-000, PRD-001, TTD-002, AGENT-003, TOOL-004, DATA-006 |
| Backend / Frontend | FastAPI (Pydantic v2) / Next.js (Zod + Apache ECharts + dnd-kit) |

---

# 1. Executive Summary

Dokumen ini menetapkan kontrak komunikasi lengkap untuk **ZORIVA IoT AI Harness**, meliputi:
1. Standar REST API (envelope, pagination, error codes, auth headers, workspace scoping).
2. Katalog Endpoint REST `/api/v1/*` untuk seluruh modul inti.
3. Protokol **Server-Sent Events (SSE)** untuk streaming progres eksekusi AI Agent.
4. Protokol **WebSocket** untuk live telemetry & perubahan status perangkat.
5. Kontrak **MQTT Topic & Ingestion Payload** (termasuk CSV/Excel import).
6. **Formal Dashboard & Widget JSON Schema** (kontrak tunggal antara `AGT-001`, `validate_dashboard`, Database, dan Frontend `dnd-kit` + Apache ECharts).

---

# 2. REST API Conventions

## 2.1 Headers & Authentication

- `Authorization: Bearer <access_token>` (wajib pada semua endpoint kecuali `/api/v1/auth/login`, `/api/v1/auth/refresh`, dan `/health`).
- `X-Workspace-Id: <workspace_uuid>` (wajib untuk semua endpoint workspace-scoped; server wajib memverifikasi bahwa `user_id` dari JWT terdaftar di `workspace_members` untuk workspace tersebut).
- `X-Request-Id: <uuid>` (opsional dari client; di-generate server jika tidak ada dan selalu dikembalikan pada response header).
- `Idempotency-Key: <uuid>` (wajib pada operasi mutasi kritikal seperti save dashboard, activate workflow, dan external notification).

## 2.2 Standard Response & Error Envelope

**Success (Single Resource):**
```json
{
  "data": {},
  "meta": {
    "request_id": "req-uuid",
    "timestamp": "2026-12-02T10:00:00Z"
  }
}
```

**Success (Paginated List):**
```json
{
  "data": [],
  "pagination": {
    "limit": 50,
    "offset": 0,
    "total": 120,
    "has_more": true
  },
  "meta": {
    "request_id": "req-uuid"
  }
}
```

**Error Response:**
```json
{
  "error": {
    "code": "TOOL_PERMISSION_DENIED",
    "message": "You do not have permission to execute this action.",
    "retryable": false,
    "details": {},
    "request_id": "req-uuid"
  }
}
```

## 2.3 HTTP Status Code Mapping

| HTTP Status | Meaning | Example Error Codes |
|---|---|---|
| `200 OK` | Request berhasil | - |
| `201 Created` | Resource dibuat | - |
| `202 Accepted` | Eksekusi AI / export async dimulai | - |
| `400 Bad Request` | Payload tidak valid | `INVALID_INPUT`, `DASHBOARD_SCHEMA_INVALID` |
| `401 Unauthorized` | Token tidak valid / expired | `AUTH_TOKEN_INVALID`, `AUTH_TOKEN_EXPIRED` |
| `403 Forbidden` | Tidak punya permission / lintas workspace | `PERMISSION_DENIED`, `WORKSPACE_ACCESS_DENIED` |
| `404 Not Found` | Resource tidak ditemukan di workspace | `RESOURCE_NOT_FOUND` |
| `409 Conflict` | Optimistic locking / duplicate key | `VERSION_CONFLICT`, `IDEMPOTENCY_CONFLICT` |
| `422 Unprocessable Entity` | Gagal validasi Pydantic/business rule | `VALIDATION_ERROR`, `UNSUPPORTED_WIDGET` |
| `429 Too Many Requests` | Rate limit tercapai | `RATE_LIMITED` |
| `503 Service Unavailable` | LLM provider / dependency down | `LLM_PROVIDER_UNAVAILABLE` |

---

# 3. REST API Endpoint Catalog (`/api/v1`)

## 3.1 Auth & Workspaces

| Method | Endpoint | Purpose | Auth |
|---|---|---|---|
| `POST` | `/api/v1/auth/register` | Registrasi user awal (dapat dibatasi admin) | Public/Admin |
| `POST` | `/api/v1/auth/login` | Login email + password -> access & refresh token | Public |
| `POST` | `/api/v1/auth/refresh` | Rotate refresh token | Refresh Token |
| `POST` | `/api/v1/auth/logout` | Revoke session | Bearer |
| `GET` | `/api/v1/auth/me` | Profil user + daftar workspace & role | Bearer |
| `GET` | `/api/v1/workspaces` | Daftar workspace milik user | Bearer |
| `POST` | `/api/v1/workspaces` | Buat workspace baru (user menjadi `OWNER`) | Bearer |
| `GET` | `/api/v1/workspaces/{id}/members` | Daftar member & role | `ADMIN+` |
| `POST` | `/api/v1/workspaces/{id}/members` | Tambah member & role | `ADMIN+` |

## 3.2 Devices, Gateways, Data Sources & Telemetry

| Method | Endpoint | Purpose | Permission |
|---|---|---|---|
| `GET` | `/api/v1/devices` | List devices (filter: `status`, `group_id`, `search`) | `device.read` |
| `POST` | `/api/v1/devices` | Registrasi device baru | `device.write` |
| `GET` | `/api/v1/devices/{id}` | Detail device, metrics, health indicators | `device.read` |
| `PATCH` | `/api/v1/devices/{id}` | Update metadata device | `device.write` |
| `DELETE` | `/api/v1/devices/{id}` | Soft-delete device | `device.delete` |
| `GET` | `/api/v1/devices/{id}/events` | Riwayat event konektivitas device | `device.read` |
| `GET` | `/api/v1/gateways` | List gateways & status | `gateway.read` |
| `GET` | `/api/v1/data-sources` | List data sources (tanpa secrets) | `datasource.read` |
| `POST` | `/api/v1/data-sources` | Buat data source (MQTT/REST/Simulator) | `datasource.write` |
| `POST` | `/api/v1/telemetry/ingest` | REST telemetry ingestion (single/batch) | `telemetry.ingest` |
| `POST` | `/api/v1/telemetry/import` | Upload CSV / Excel (`multipart/form-data`) | `telemetry.ingest` |
| `GET` | `/api/v1/telemetry` | Query telemetry (wajib `device_id`, `metric`, `start`, `end`) | `telemetry.read` |
| `GET` | `/api/v1/telemetry/aggregate` | Agregasi (`avg`, `min`, `max`, `sum`, `count`, `interval`) | `telemetry.read` |

## 3.3 Dashboards & Previews

| Method | Endpoint | Purpose | Permission |
|---|---|---|---|
| `GET` | `/api/v1/dashboards` | List dashboards | `dashboard.read` |
| `POST` | `/api/v1/dashboards` | Create dashboard (validasi schema wajib) | `dashboard.create` |
| `GET` | `/api/v1/dashboards/{id}` | Get dashboard + widgets | `dashboard.read` |
| `PATCH` | `/api/v1/dashboards/{id}` | Update dashboard (wajib `expected_version`) | `dashboard.write` |
| `DELETE` | `/api/v1/dashboards/{id}` | Soft-delete dashboard | `dashboard.delete` |
| `POST` | `/api/v1/dashboards/validate` | Validasi dashboard JSON tanpa menyimpan | `dashboard.validate` |
| `GET` | `/api/v1/dashboards/previews/{preview_id}` | Ambil snapshot preview dashboard AI | `dashboard.preview` |
| `GET` | `/api/v1/widgets/types` | Katalog widget types yang didukung | `widget.read` |

## 3.4 Analytics, Anomalies, Reports & Workflows

| Method | Endpoint | Purpose | Permission |
|---|---|---|---|
| `POST` | `/api/v1/analytics/statistics` | Hitung statistik deskriptif deterministik | `analytics.execute` |
| `POST` | `/api/v1/analytics/compare` | Bandingkan 2 periode | `analytics.execute` |
| `POST` | `/api/v1/analytics/trend` | Hitung linear trend | `analytics.execute` |
| `GET` | `/api/v1/anomalies` | List riwayat anomali | `anomaly.read` |
| `POST` | `/api/v1/anomalies/detect` | Jalankan deteksi (`threshold`, `zscore`, `iqr`) | `anomaly.execute` |
| `GET` | `/api/v1/anomalies/rules` | List detection rules | `anomaly.read` |
| `POST` | `/api/v1/anomalies/rules` | Buat/ubah detection rule | `anomaly.write` |
| `GET` | `/api/v1/reports` | List reports | `report.read` |
| `POST` | `/api/v1/reports/{id}/export` | Generate export (`pdf`/`csv`/`xlsx`) | `report.export` |
| `GET` | `/api/v1/reports/exports/{export_id}/download` | Download file export terotorisasi | `report.read` |
| `GET` | `/api/v1/workflows` | List workflows | `workflow.read` |
| `POST` | `/api/v1/workflows` | Create workflow draft | `workflow.create` |
| `PATCH` | `/api/v1/workflows/{id}` | Update draft (`expected_version`) | `workflow.update` |
| `POST` | `/api/v1/workflows/{id}/activate` | Activate workflow | `workflow.activate` |
| `POST` | `/api/v1/workflows/{id}/deactivate` | Deactivate workflow | `workflow.deactivate` |
| `GET` | `/api/v1/alerts` | List alerts | `monitoring.read` |

## 3.5 AI Harness, Approvals & Prompt Admin

| Method | Endpoint | Purpose | Permission |
|---|---|---|---|
| `POST` | `/api/v1/ai/chat` | Kirim instruksi ke AI Harness | `ai.chat` |
| `GET` | `/api/v1/ai/conversations` | List percakapan user di workspace | `ai.chat` |
| `GET` | `/api/v1/ai/conversations/{id}/messages` | Riwayat pesan percakapan | `ai.chat` |
| `GET` | `/api/v1/ai/executions` | List agent executions | `ai.execution.read` |
| `GET` | `/api/v1/ai/executions/{id}` | Detail execution + tool calls + evidence | `ai.execution.read` |
| `GET` | `/api/v1/ai/executions/{id}/stream` | **SSE** real-time progress stream | `ai.execution.read` |
| `POST` | `/api/v1/ai/executions/{id}/cancel` | Batalkan execution yang sedang berjalan | `ai.chat` |
| `GET` | `/api/v1/ai/executions/{id}/context-summary` | Safe context summary (redacted) | `ai.audit.read` |
| `GET` | `/api/v1/ai/approvals` | List pending approvals | `approval.read` |
| `GET` | `/api/v1/ai/approvals/{approval_id}` | Detail approval + action payload diff | `approval.read` |
| `POST` | `/api/v1/ai/approvals/{approval_id}/approve` | Setujui aksi & resume execution | Per-tool permission |
| `POST` | `/api/v1/ai/approvals/{approval_id}/reject` | Tolak aksi & selesaikan execution | Per-tool permission |
| `GET/POST/PUT` | `/api/v1/ai/prompts/*` | Prompt versioning & evaluation admin | `ADMIN+` |

### Contract Detail: `POST /api/v1/ai/chat`

**Request:**
```json
{
  "conversation_id": "uuid-or-null",
  "message": "Buat dashboard monitoring temperatur dan kelembaban untuk area produksi",
  "context": {
    "dashboard_id": null,
    "device_ids": ["DEV-001", "DEV-002"],
    "time_range": {
      "start": "2026-12-01T00:00:00Z",
      "end": "2026-12-02T00:00:00Z"
    }
  },
  "stream": true
}
```

**Response (`202 Accepted` jika `stream: true`):**
```json
{
  "data": {
    "execution_id": "exec-uuid",
    "conversation_id": "conv-uuid",
    "status": "PENDING",
    "stream_url": "/api/v1/ai/executions/exec-uuid/stream"
  }
}
```

---

# 4. Realtime Protocols

## 4.1 Server-Sent Events (SSE) — AI Execution Stream

Endpoint: `GET /api/v1/ai/executions/{execution_id}/stream`  
Content-Type: `text/event-stream`

Event types yang wajib didukung frontend:

| Event Name | Payload Structure | Meaning |
|---|---|---|
| `execution.started` | `{"execution_id","agent_id","agent_name","status":"RUNNING"}` | Agent terpilih & mulai berjalan |
| `step.context_loaded` | `{"execution_id","summary":{"devices_count":2,"memory_items":3}}` | Context selesai dirakit |
| `tool.started` | `{"execution_id","tool_id","tool_name","step":1}` | Tool mulai dieksekusi |
| `tool.completed` | `{"execution_id","tool_id","status":"SUCCESS","duration_ms":120,"records_returned":48}` | Tool selesai |
| `handoff.started` | `{"execution_id","from_agent","to_agent","task_type"}` | Orchestrator melakukan handoff |
| `approval.required` | `{"execution_id","approval_id","tool_id","action_summary","risk_level","expires_at"}` | Execution dijeda menunggu approval |
| `response.delta` | `{"execution_id","chunk":"..."}` | Streaming teks penjelasan (opsional) |
| `execution.completed` | `{"execution_id","status":"COMPLETED","outcome":"success","response":{...},"artifacts":[...]}` | Hasil akhir tervalidasi |
| `execution.failed` | `{"execution_id","status":"FAILED","error_code","message"}` | Terjadi error terkontrol |
| `heartbeat` | `{"ts":"2026-12-02T10:00:15Z"}` | Keep-alive setiap 15 detik |

## 4.2 WebSocket — Live IoT Telemetry & Device Status

Endpoint: `ws(s)://{host}/api/v1/ws/telemetry?token=<short_lived_ws_ticket>&workspace_id=<uuid>`

- Autentikasi menggunakan **short-lived WS ticket** (`POST /api/v1/auth/ws-ticket`, berlaku 30 detik) agar JWT utama tidak terekspos di query string log proxy.
- Client mengirim subscribe message:
```json
{
  "action": "subscribe",
  "device_ids": ["DEV-001", "DEV-002"],
  "metrics": ["temperature", "humidity"],
  "include_device_status": true
}
```
- Server mengirim update:
```json
{
  "event": "telemetry.update",
  "device_id": "DEV-001",
  "timestamp": "2026-12-02T10:00:05Z",
  "metrics": { "temperature": 28.7, "humidity": 71.5 },
  "units": { "temperature": "°C", "humidity": "%" }
}
```

---

# 5. MQTT & File Ingestion Contracts

## 5.1 MQTT Topic Convention

Format wajib (untuk menegakkan isolasi workspace di broker Mosquitto ACL):

```text
zoriva/{workspace_slug}/devices/{device_code}/telemetry
zoriva/{workspace_slug}/devices/{device_code}/heartbeat
zoriva/{workspace_slug}/gateways/{gateway_code}/status
```

**Telemetry Payload JSON:**
```json
{
  "timestamp": "2026-12-02T10:00:00Z",
  "metrics": {
    "temperature": 28.5,
    "humidity": 72.0
  },
  "units": {
    "temperature": "°C",
    "humidity": "%"
  },
  "metadata": {
    "rssi": -62,
    "battery_pct": 94
  }
}
```
Aturan validasi ingestion:
- Jika `timestamp` kosong -> gunakan server UTC time dan tandai `raw_metadata.timestamp_imputed = true`.
- Jika `timestamp` > 5 menit di masa depan -> tolak/quarantine (`quality = 'quarantined'`).
- Payload string pada `metadata` disanitasi dan diperlakukan sebagai untrusted data saat masuk AI context.

## 5.2 CSV / Excel Import Contract

- Format kolom standar: `device_code, timestamp, metric_name, value, unit` (long format) ATAU `device_code, timestamp, <metric_1>, <metric_2>, ...` (wide format dengan column mapping di UI).
- Batas MVP: maks **10 MB** per file, maks **50.000 baris** per upload.
- Hasil import mengembalikan ringkasan `{inserted, duplicates_skipped, invalid_rows, sample_errors[]}`.

---

# 6. Formal Dashboard & Widget JSON Schema (`schema_version: "1.0"`)

Skema ini merupakan **kontrak keras** antara `AGT-001 (Dashboard Builder Agent)`, `T-DB-006 (validate_dashboard)`, PostgreSQL (`dashboards` + `dashboard_widgets`), dan Frontend (`dnd-kit` + Apache ECharts).

## 6.1 Root Dashboard Schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "title": "ZorivaDashboardConfig",
  "type": "object",
  "required": ["schema_version", "name", "layout", "widgets"],
  "additionalProperties": false,
  "properties": {
    "schema_version": { "type": "string", "const": "1.0" },
    "name": { "type": "string", "minLength": 2, "maxLength": 150 },
    "description": { "type": ["string", "null"], "maxLength": 500 },
    "default_time_range": {
      "type": "string",
      "enum": ["15m", "1h", "6h", "24h", "7d", "30d"],
      "default": "24h"
    },
    "refresh_interval_seconds": {
      "type": "integer",
      "enum": [0, 5, 10, 30, 60, 300],
      "default": 30
    },
    "layout": {
      "type": "object",
      "required": ["columns", "row_height"],
      "additionalProperties": false,
      "properties": {
        "columns": { "type": "integer", "const": 12 },
        "row_height": { "type": "integer", "minimum": 40, "maximum": 160, "default": 80 },
        "gap": { "type": "integer", "minimum": 4, "maximum": 32, "default": 16 }
      }
    },
    "widgets": {
      "type": "array",
      "minItems": 0,
      "maxItems": 30,
      "items": { "$ref": "#/$defs/WidgetConfig" }
    }
  },
  "$defs": {
    "WidgetPosition": {
      "type": "object",
      "required": ["x", "y", "w", "h"],
      "additionalProperties": false,
      "properties": {
        "x": { "type": "integer", "minimum": 0, "maximum": 11 },
        "y": { "type": "integer", "minimum": 0 },
        "w": { "type": "integer", "minimum": 2, "maximum": 12 },
        "h": { "type": "integer", "minimum": 2, "maximum": 12 }
      }
    },
    "WidgetDataBinding": {
      "type": "object",
      "required": ["source_kind"],
      "additionalProperties": false,
      "properties": {
        "source_kind": { "type": "string", "enum": ["telemetry", "device_status", "alerts"] },
        "device_ids": { "type": "array", "items": { "type": "string" } },
        "device_group": { "type": ["string", "null"] },
        "metrics": { "type": "array", "items": { "type": "string" } },
        "aggregation": { "type": ["string", "null"], "enum": ["raw", "avg", "min", "max", "sum", "count", "latest", null] },
        "interval": { "type": ["string", "null"], "enum": ["1m", "5m", "15m", "1h", "6h", "1d", null] },
        "time_range_override": { "type": ["string", "null"], "enum": ["15m", "1h", "6h", "24h", "7d", "30d", null] }
      }
    },
    "WidgetConfig": {
      "type": "object",
      "required": ["widget_key", "type", "title", "position", "data_binding"],
      "additionalProperties": false,
      "properties": {
        "widget_key": { "type": "string", "pattern": "^W-[0-9]{3}$" },
        "type": {
          "type": "string",
          "enum": [
            "metric_card", "line_chart", "area_chart", "bar_chart",
            "pie_chart", "gauge", "data_table", "status_indicator",
            "historical_trend", "device_list"
          ]
        },
        "title": { "type": "string", "minLength": 1, "maxLength": 120 },
        "position": { "$ref": "#/$defs/WidgetPosition" },
        "data_binding": { "$ref": "#/$defs/WidgetDataBinding" },
        "visual_config": { "type": "object" }
      }
    }
  }
}
```

## 6.2 MVP 10 Widget Types & Apache ECharts / UI Mapping

| Widget Type | Default Grid (`w x h`) | Renderer | Key `visual_config` Properties |
|---|---|---|---|
| `metric_card` | `3 x 2` | shadcn Card | `unit`, `decimals`, `show_delta`, `thresholds[]` |
| `line_chart` | `6 x 4` | Apache ECharts (`line`) | `smooth`, `show_legend`, `y_min`, `y_max`, `threshold_lines[]` |
| `area_chart` | `6 x 4` | Apache ECharts (`line` + `areaStyle`) | `stacked`, `smooth`, `show_legend` |
| `bar_chart` | `6 x 4` | Apache ECharts (`bar`) | `horizontal`, `stacked`, `show_values` |
| `pie_chart` | `4 x 4` | Apache ECharts (`pie`) | `donut`, `show_percentage`, `legend_position` |
| `gauge` | `3 x 3` | Apache ECharts (`gauge`) | `min`, `max`, `unit`, `color_zones[]` |
| `data_table` | `12 x 4` | TanStack Table | `columns[]`, `page_size`, `sortable` |
| `status_indicator` | `3 x 2` | Status Badge Card | `show_last_seen`, `show_heartbeat` |
| `historical_trend` | `6 x 4` | Apache ECharts (`line` + comparison) | `compare_previous_period`, `show_moving_avg` |
| `device_list` | `6 x 4` | Device Status List | `filter_status`, `show_metrics_preview` |

## 6.3 Security & Validation Rules (`T-DB-006`)

1. `additionalProperties: false` mencegah injection field tak dikenal.
2. Tidak boleh ada field yang berisi `<script>`, `javascript:`, fungsi JS callback, atau arbitrary ECharts `formatter` string function — seluruh formatting dilakukan via enum/preset aman di frontend.
3. `position.x + position.w <= 12` wajib terpenuhi.
4. Seluruh `device_ids` dan `metrics` wajib eksis di workspace terotorisasi.
5. `widget_key` wajib unik dalam satu dashboard (`W-001`, `W-002`, ...).

---

# 7. API Addendum — Spatial Devices & Admin Prompt Management

## 7.1 Device Spatial Fields (`/api/v1/devices`)

- `GET /api/v1/devices?site_zone=<zone>`: mendukung filter opsional berdasarkan `site_zone`.
- `POST /api/v1/devices` dan `PATCH /api/v1/devices/{device_id}` menerima serta mengembalikan field `site_zone: string | null` dan `geo_coords: { lat?, lng?, floor_x?, floor_y?, floor_label? } | null`.

## 7.2 Admin Prompt Management API (`/api/v1/ai/prompts`)

Seluruh endpoint di bawah ini dilindungi RBAC `Permission.PROMPT_MANAGE` (`ADMIN` / `OWNER` only; `VIEWER` & `EDITOR` ditolak `403`):

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/v1/ai/prompts` | List versi prompt (filter opsional `agent_id`, `status`) |
| `POST` | `/api/v1/ai/prompts` | Membuat versi prompt baru dengan status `DRAFT` |
| `POST` | `/api/v1/ai/prompts/{prompt_id}/activate` | Mengaktifkan versi prompt (`ACTIVE`) dan mengarsipkan versi aktif sebelumnya (`ARCHIVED`) |

---

**END OF DOCUMENT 07**  
*ZORIVA — Intelligence for a Better Tomorrow.*
