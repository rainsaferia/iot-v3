# DOCUMENT 00 — MASTER SPECIFICATION INDEX & CANONICAL ALIGNMENT
## ZORIVA IoT AI Harness

| Metadata | Detail |
|---|---|
| Document ID | ZORIVA-IOT-AIH-INDEX-000 |
| Version | 1.0 |
| Status | Approval |
| Product | ZORIVA IoT Dashboard Builder |
| Module | ZORIVA AI Harness |
| Purpose | Single Source of Truth untuk indeks dokumen & resolusi konflik antar-spesifikasi |

---

# 1. Executive Summary

Dokumen ini berfungsi sebagai **peta navigasi utama (Master Index)** sekaligus **Canonical Alignment Reference** untuk seluruh rangkaian spesifikasi **ZORIVA IoT AI Harness** (Document 01 hingga Document 10).

Selama penyusunan Document 01–05 secara bertahap, muncul beberapa variasi penamaan (ID agent, katalog tool awal vs final, struktur folder backend, nama tabel database, dan endpoint approval). Dokumen ini menetapkan **keputusan kanonik tunggal** sehingga seluruh tim engineering, QA, dan AI coding agent mengacu pada kontrak yang 100% konsisten tanpa mengubah file historis (`.docx`) secara destruktif.

---

# 2. Complete Specification Suite (Doc 00–10)

| No | Document ID | File Path | Domain | Status |
|---|---|---|---|---|
| 00 | `ZORIVA-IOT-AIH-INDEX-000` | `docs/00-master-index-and-alignment.md` | Master Index & Conflict Resolution | Active |
| 01 | `ZORIVA-IOT-AIH-PRD-001` | `docs/01-prd.md` *(archive: `docs/archive/*.docx`)* | Product Vision, Scope, MVP Requirements | Baseline |
| 02 | `ZORIVA-IOT-AIH-TTD-002` | `docs/02-technical-system-architecture.md` | High-Level System & Tech Stack | Baseline |
| 03 | `ZORIVA-IOT-AIH-AGENT-003` | `docs/03-agent-specification.md` *(archive: `docs/archive/*.docx`)* | 6 Logical Agents & Handoff Contracts | Baseline |
| 04 | `ZORIVA-IOT-AIH-TOOL-004` | `docs/04-tool-specification.md` | 45 Registered Tools & Tool Executor | Baseline |
| 05 | `ZORIVA-IOT-AIH-PROMPT-005` | `docs/05-prompt-context-engineering.md` | Prompts, Context Assembly, Injection Defense | Baseline |
| 06 | `ZORIVA-IOT-AIH-DATA-006` | `docs/06-data-architecture-schema.md` | ERD, PostgreSQL DDL, Indexing, Retention | Active |
| 07 | `ZORIVA-IOT-AIH-API-007` | `docs/07-api-realtime-dashboard-schema.md` | REST, SSE, WebSocket, MQTT & Dashboard JSON Schema | Active |
| 08 | `ZORIVA-IOT-AIH-SEC-008` | `docs/08-security-governance-approval.md` | Auth, RBAC Matrix, Approval Resume, MQTT ACL | Active |
| 09 | `ZORIVA-IOT-AIH-MEM-009` | `docs/09-memory-knowledge-retrieval.md` | Short-Term/Task/Preference Memory & Phase 2 RAG | Active |
| 10 | `ZORIVA-IOT-AIH-IMPL-010` | `docs/10-repo-devops-and-backlog.md` | Monorepo, Docker, IoT Simulator & Sprint Backlog | Active |

---

# 3. Canonical Alignment Decisions (Resolusi Konflik Doc 01–05)

Apabila ditemukan perbedaan antara dokumen awal (Doc 01–05) dengan dokumen implementasi (Doc 06–10), aturan di bawah ini berlaku sebagai **keputusan final (authoritative)**.

## 3.1 Agent Identifiers

| Canonical `agent_id` | Canonical `agent_slug` | Agent Name | Legacy References (Superseded) |
|---|---|---|---|
| `AGT-001` | `dashboard_builder` | Dashboard Builder Agent | `AGENT-001` (PRD-001) |
| `AGT-002` | `data_analyst` | Data Analyst Agent | `AGENT-002` (PRD-001) |
| `AGT-003` | `device_monitoring` | Device Monitoring Agent | `AGENT-003` (PRD-001) |
| `AGT-004` | `anomaly_detection` | Anomaly Detection Agent | `AGENT-004` (PRD-001) |
| `AGT-005` | `insight_reporting` | Insight & Reporting Agent | `AGENT-005` (PRD-001) |
| `AGT-006` | `workflow` | Workflow Agent | `AGENT-006` (PRD-001) |

**Aturan:**
- Database, Audit Log, Tool Registry (`agent_access`), dan API internal menggunakan `agent_id` (`AGT-001`..`AGT-006`).
- Nama file prompt, konfigurasi YAML, dan routing slug menggunakan `agent_slug` (`dashboard_builder`, dst.).

## 3.2 Tool Catalog & Resolusi Duplikasi Nama Tool

- Katalog **45 tools** pada `TOOL-004` (`T-DB-001` s/d `T-WF-009`) menggantikan daftar awal 10–11 tool pada `PRD-001` (§7.3) dan `TTD-002` (§8.2).
- **Resolusi duplikasi `list_devices`:**

| Tool ID | Legacy Name (`TOOL-004`) | Canonical Name | Agent | Perbedaan Fungsi |
|---|---|---|---|---|
| `T-DB-003` | `list_devices` | `list_dashboard_devices` | `AGT-001` | Mengembalikan device beserta `available_metrics` untuk binding widget dashboard |
| `T-DM-001` | `list_devices` | `list_monitored_devices` | `AGT-003` | Mengembalikan device dengan filter `status` (`ONLINE`/`OFFLINE`/`DEGRADED`/`STALE`) & `device_group` |

## 3.3 Backend Module & Folder Structure

Struktur `backend/app/ai_harness/` + `backend/app/modules/` (dari `AGENT-003` & `PROMPT-005`) ditetapkan sebagai standar kanonik, menggantikan `backend/app/harness/` + `backend/app/domain/` pada `TTD-002` §5.2. Detail lengkap terdapat pada **Document 10**.

## 3.4 Database Table Naming

Nama tabel pada **Document 06 (`DATA-006`)** menjadi sumber kebenaran tunggal:

| Konsep | Variasi Lama | Nama Tabel Kanonik (`DATA-006`) |
|---|---|---|
| Agent definitions | `agents` | `ai_agents` |
| Tool definitions | `tool_registry`, `ai_tools` | `ai_tools` |
| Agent-Tool mapping | `ai_agent_tools` | `ai_agent_tools` |
| Tool execution log | `tool_executions`, `ai_tool_executions` | `ai_tool_executions` |
| Approval records | `approvals`, `ai_action_approvals` | `ai_action_approvals` |
| Agent memory | `memories`, `agent_memories` | `agent_memories` |
| Workspace RBAC | *(belum ada)* | `workspace_members` |

## 3.5 Execution Limits & Timeouts

| Parameter | Canonical MVP Default | Config Env Var | Max Configurable |
|---|---|---|---|
| Max agent iterations | `5` | `MAX_AGENT_ITERATIONS` | `8` |
| Max tool calls per execution | `10` | `MAX_TOOL_CALLS` | `15` |
| Max handoffs per execution | `3` | `MAX_AGENT_HANDOFFS` | `5` |
| Standard execution timeout | `60s` | `AGENT_TIMEOUT_SECONDS` | `120s` |
| Read-only tool timeout | `20s` | `TOOL_READ_TIMEOUT_SECONDS` | `45s` |
| Write/side-effect tool timeout | `30s` | `TOOL_WRITE_TIMEOUT_SECONDS` | `60s` |
| Approval expiration | `15m` | `APPROVAL_EXPIRATION_MINUTES` | `60m` |
| Transient retry count | `2` | `MAX_TRANSIENT_RETRIES` | `3` |

## 3.6 Status Enums (Memisahkan Lifecycle vs Semantic Outcome)

- **Execution Lifecycle Status (`agent_executions.status`)** — `UPPER_SNAKE_CASE`:
  `PENDING`, `CONTEXT_LOADING`, `RUNNING`, `WAITING_APPROVAL`, `APPROVED`, `COMPLETED`, `FAILED`, `CANCELLED`, `TIMED_OUT`
- **Agent Response Outcome (`response.outcome`)** — `lower_snake_case`:
  `success`, `needs_clarification`, `partial`, `rejected`, `failed`
- **Tool Execution Status (`ai_tool_executions.status`)** — `UPPER_SNAKE_CASE`:
  `SUCCESS`, `FAILED`, `REJECTED`, `WAITING_APPROVAL`, `TIMED_OUT`
- **Approval Status (`ai_action_approvals.status`)** — `UPPER_SNAKE_CASE`:
  `PENDING`, `APPROVED`, `REJECTED`, `EXPIRED`, `CANCELLED`

## 3.7 Approval API Endpoints

Menggunakan endpoint eksplisit dari `TOOL-004` (§14.1), menggantikan endpoint generik `POST /api/v1/ai/approvals/{id}` di `PRD-001` & `TTD-002`:
- `GET /api/v1/ai/approvals`
- `GET /api/v1/ai/approvals/{approval_id}`
- `POST /api/v1/ai/approvals/{approval_id}/approve`
- `POST /api/v1/ai/approvals/{approval_id}/reject`

## 3.8 Dashboard Grid Layout

- Sistem grid menggunakan **12 kolom responsif** (`layout.columns = 12`) sebagaimana ditetapkan di `PRD-001` §9.2.
- Layout 2-kolom yang dicontohkan di `AGENT-003` & `TOOL-004` direpresentasikan sebagai 2 widget dengan lebar `w: 6` masing-masing pada grid 12 kolom. Detail lengkap pada **Document 07**.

---

# 4. Implementation & Release Status (Phase 1–7)

- **Phases 1–6 (Core MVP) — Completed:** Foundation, Auth/RBAC (25 permissions), 36 PostgreSQL tables (`0001_initial_schema`), MQTT/REST/CSV ingestion, deterministic Analytics/Anomaly/Heartbeat/Workflow/Reporting engines, ZORIVA AI Harness (6 agents, 45 canonical tools, approval engine, SSE/WS), Security Suite (`SEC-001`..`SEC-012`), 10-category Prompt Regression Runner, Admin Prompt API (`/api/v1/ai/prompts`), dan Production VPS Blueprint (`infra/`, `.github/workflows/ci.yml`).
- **Phase 7 (Spatial HMI Addendum) — Completed:** Migrasi `0002_add_device_spatial_fields` (`site_zone`, `geo_coords`) di backend serta Industrial HMI Shell (`PrecisionRail`, `TopInstrumentHeader`, `ContextualSheet`, `SpatialZoneView`, `CausalFlowStrip`, `TimeScrubberBar`, `AmbientAgentBar`, `SpatialIntentBar`) di frontend dengan fallback Demo Mode lokal.
- **Pending Environment Verification:** 3 integration test PostgreSQL (`backend/tests/integration/`) dan verifikasi browser headless otomatis (tergantung aktivasi Docker Desktop dan tools MCP `chrome_devtools` di host).

---

**END OF DOCUMENT 00**  
*ZORIVA — Intelligence for a Better Tomorrow.*
