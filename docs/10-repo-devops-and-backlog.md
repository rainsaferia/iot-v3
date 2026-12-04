# DOCUMENT 10 — REPOSITORY STRUCTURE, DEVOPS & IMPLEMENTATION BACKLOG
## ZORIVA IoT AI Harness

| Metadata | Detail |
|---|---|
| Document ID | ZORIVA-IOT-AIH-IMPL-010 |
| Version | 1.0 |
| Status | Approval |
| Product | ZORIVA IoT Dashboard Builder |
| Component | Monorepo Layout, Docker/VPS DevOps, IoT Simulator & Sprint Backlog |
| Dependency | INDEX-000 through MEM-009 |

---

# 1. Executive Summary

Dokumen ini menjembatani seluruh spesifikasi desain (Doc 00–09) menjadi **rencana eksekusi konkret**:
1. Struktur Monorepo kanonik (`backend/`, `frontend/`, `simulator/`, `infra/`, `docs/`).
2. Konfigurasi Docker Compose untuk local development & production VPS Ubuntu 24.04 LTS.
3. Spesifikasi **IoT Simulator & Seed Data** agar seluruh 6 agent dan 45 tools dapat diuji end-to-end tanpa hardware fisik.
4. **MVP Implementation Backlog** terurut dalam 6 fase / sprint dengan dependensi dan *acceptance criteria* yang terukur.

---

# 2. Canonical Monorepo Structure

Struktur ini menyatukan perbedaan layout antara `TTD-002`, `AGENT-003`, dan `PROMPT-005`:

```text
zoriva-iot-ai-harness/
├── docs/                                # Spec Doc 00..10
├── infra/
│   ├── docker-compose.yml               # Local development stack
│   ├── docker-compose.prod.yml          # Production overrides (Caddy/Nginx + TLS)
│   ├── mosquitto/
│   │   ├── mosquitto.conf
│   │   └── acl.example
│   └── caddy/
│       └── Caddyfile
│
├── simulator/                           # Standalone IoT MQTT/REST simulator
│   ├── pyproject.toml
│   ├── profiles/
│   │   ├── industrial_sensors.yaml      # Temperature, pressure, humidity, energy
│   │   └── anomaly_scenarios.yaml       # Spike, drift, offline/heartbeat timeout
│   └── run_simulator.py
│
├── backend/
│   ├── pyproject.toml
│   ├── alembic.ini
│   ├── Dockerfile
│   ├── migrations/
│   │   └── versions/
│   ├── app/
│   │   ├── main.py
│   │   ├── core/                        # config.py, security.py, exceptions.py, logging.py, rate_limit.py
│   │   ├── infrastructure/
│   │   │   ├── database/                # session.py, base_model.py, base_repository.py
│   │   │   ├── mqtt/                    # client.py, ingestion_consumer.py
│   │   │   ├── storage/                 # local/s3 export file storage
│   │   │   └── notifications/           # email_sender.py
│   │   ├── api/
│   │   │   └── v1/                      # auth, workspaces, devices, data_sources, telemetry,
│   │   │                                # dashboards, analytics, anomalies, reports, workflows,
│   │   │                                # alerts, ai, approvals, prompts, ws_telemetry
│   │   ├── modules/                     # Deterministic Domain Services & Repositories
│   │   │   ├── auth/
│   │   │   ├── workspaces/
│   │   │   ├── devices/
│   │   │   ├── data_sources/
│   │   │   ├── telemetry/
│   │   │   ├── dashboards/              # schema validator, preview service, persistence
│   │   │   ├── analytics/               # deterministic stats, trend, period comparison
│   │   │   ├── anomalies/               # threshold, moving avg, zscore, iqr engines
│   │   │   ├── reporting/               # report builder + pdf/csv/xlsx exporter
│   │   │   ├── workflows/               # rule evaluator, trigger runner
│   │   │   └── notifications/
│   │   ├── ai_harness/                  # Reusable ZORIVA AI Harness Runtime
│   │   │   ├── runtime/                 # executor.py, orchestrator.py, intent_router.py, execution_manager.py
│   │   │   ├── registry/                # agent_registry.py, tool_registry.py
│   │   │   ├── agents/                  # base.py + 6 logical agents
│   │   │   ├── tools/                   # 6 tool groups (45 tools) + tool_executor.py
│   │   │   ├── policies/                # permission_engine.py, approval_engine.py, execution_limits.py
│   │   │   ├── context/                 # context_loader.py, context_compressor.py, memory_manager.py
│   │   │   ├── prompt_engine/           # prompt_assembler.py, prompt_registry.py, prompt_validator.py
│   │   │   ├── prompts/                 # global/, agents/, schemas/, evaluations/
│   │   │   ├── providers/               # base.py, openai_provider.py, anthropic_provider.py, ollama_provider.py
│   │   │   ├── schemas/                 # agent.py, execution.py, handoff.py, tool.py, dashboard.py
│   │   │   ├── evaluation/              # evaluator.py, security_evaluator.py, regression_runner.py
│   │   │   └── observability/           # execution_logger.py, token_tracker.py, audit_logger.py, redactor.py
│   │   └── workers/                     # heartbeat_monitor.py, retention_cleanup.py, workflow_scheduler.py
│   └── tests/
│       ├── unit/
│       ├── integration/
│       ├── security/
│       └── agent_evaluations/
│
└── frontend/
    ├── package.json
    ├── Dockerfile
    ├── src/
    │   ├── app/                         # Next.js App Router pages
    │   ├── components/                  # layout, dashboard, widgets (10 MVP), charts (ECharts), ai, common
    │   ├── features/                    # dashboard-builder, device-management, telemetry, ai-harness, workflows
    │   ├── hooks/                       # useSSEExecution, useTelemetryWS
    │   ├── services/                    # Typed fetch API client
    │   ├── stores/                      # Zustand stores
    │   ├── schemas/                     # Zod schemas (mirroring Doc 07 Dashboard JSON Schema)
    │   └── types/
    └── tests/
```

---

# 3. DevOps, Docker Compose & Production Blueprint

## 3.1 Local Services (`infra/docker-compose.yml`)

| Service | Image / Build | Port (Local) | Healthcheck |
|---|---|---|---|
| `db` | `postgres:16-alpine` | `5432` | `pg_isready -U zoriva` |
| `mqtt` | `eclipse-mosquitto:2` | `1883` | TCP/pub check |
| `backend` | `./backend` | `8000` | `GET /health` |
| `frontend` | `./frontend` | `3000` | `GET /` |
| `simulator` *(profile: `sim`)* | `./simulator` | - | Publishes every 5s |

## 3.2 Production VPS Hardening (Ubuntu 24.04 LTS)

- **Reverse Proxy:** Caddy (otomatis Let's Encrypt TLS) meneruskan `/` ke `frontend:3000`, `/api/` ke `backend:8000` (dengan `flush_interval -1` untuk SSE streaming dan WebSocket upgrade header).
- **Firewall (UFW):** Hanya buka port `22` (SSH key-only), `80`/`443` (HTTPS), dan `8883` (MQTTS jika menerima device eksternal). Port `5432` PostgreSQL **tidak pernah** diekspos ke publik.
- **Automated Backup:** Cron harian `pg_dump` terkompresi + upload ke object storage eksternal dengan retensi 14 hari.
- **CI Pipeline (GitHub Actions):**
  1. Backend: `ruff check`, `mypy`, `pytest tests/unit tests/security`.
  2. Frontend: `npm run lint`, `npm run typecheck`, `npm run build`.
  3. Prompt Regression (on prompt PR): jalankan `evaluation/security_evaluator.py` dengan mock/sandbox LLM.

---

# 4. IoT Simulator & Seed Data Specification

Agar seluruh skenario MVP dapat dikembangkan dan diuji secara deterministik tanpa perangkat fisik:

1. **Seed Command (`python -m app.cli seed-demo`):**
   - Membuat 2 workspace (`demo-plant-a`, `demo-plant-b`) untuk pengujian **cross-workspace isolation**.
   - Membuat 4 user (`owner@`, `admin@`, `editor@`, `viewer@`) untuk pengujian **RBAC**.
   - Membuat 1 gateway (`GW-001`), 2 device group (`production`, `utilities`), dan 6 device (`DEV-001`..`DEV-006`: temperature, humidity, pressure, energy meter, water flow, + 1 device offline untuk uji `AGT-003`).
   - Mengisi **7 hari data historis telemetry** (interval 5 menit) + 2 `detection_rules` threshold + 1 sample dashboard.
2. **Live Simulator (`docker compose --profile sim up`):**
   - Mem-publish telemetry realistis (pola sinusoidal harian + noise kecil) ke broker Mosquitto setiap 5 detik.
   - Mendukung mode injeksi skenario: `--inject-spike DEV-001 temperature 88.5` (untuk uji `AGT-004` Anomaly Detection) dan `--drop-heartbeat DEV-006` (untuk uji `AGT-003` Device Monitoring).

---

# 5. MVP Implementation Backlog (6 Phases)

## Phase 1 — Foundation, Auth & Database (Week 1–2)

| Task ID | Deliverable | Dependency | Acceptance Criteria |
|---|---|---|---|
| `P1-01` | Monorepo scaffold, Docker Compose (`db`, `mqtt`, `backend`, `frontend`) | - | `docker compose up` healthy di local Windows/Linux |
| `P1-02` | PostgreSQL DDL via Alembic (Domain 1–7 sesuai Doc 06) | `P1-01` | `alembic upgrade head` sukses, partisi `telemetry` aktif |
| `P1-03` | Auth (Argon2id + JWT + Refresh Rotation) & Workspace RBAC middleware | `P1-02` | Login/refresh/logout + 25 permission checks lulus unit test |
| `P1-04` | Seed CLI (`demo-plant-a/b`, 4 roles, 6 devices, 7d telemetry) | `P1-03` | Seed idempotent, siap untuk test & UI dev |

## Phase 2 — IoT Data Pipeline & Deterministic Domain Services (Week 3–4)

| Task ID | Deliverable | Dependency | Acceptance Criteria |
|---|---|---|---|
| `P2-01` | Device, Gateway & Data Source CRUD API (encrypted secrets) | `P1-03` | Secrets tidak pernah muncul di response API |
| `P2-02` | MQTT Ingestion Worker (`aiomqtt`) + REST Ingest + CSV/Excel Import | `P2-01` | Deduplikasi, UTC normalization, quarantine invalid payload |
| `P2-03` | Heartbeat Monitor Worker (`ONLINE`/`OFFLINE`/`DEGRADED`/`STALE`) | `P2-02` | Status berubah otomatis saat heartbeat timeout & catat `device_events` |
| `P2-04` | WebSocket Live Telemetry Hub + IoT Simulator | `P2-02` | Frontend menerima update realtime via WS ticket 30s |
| `P2-05` | Deterministic Analytics Service (stats, aggregate, compare, trend) | `P2-02` | Hasil statistik 100% deterministik, handle missing values |

## Phase 3 — ZORIVA AI Harness Core Runtime (Week 5–6)

| Task ID | Deliverable | Dependency | Acceptance Criteria |
|---|---|---|---|
| `P3-01` | Provider Gateway (`LLMProvider` Protocol + OpenAI adapter + Ollama stub) | `P1-01` | Swap provider via env tanpa ubah business logic |
| `P3-02` | Tool Registry + Tool Executor + Permission Intersection + Audit Logger | `P1-03` | Unregistered/unauthorized tool selalu ditolak & tercatat |
| `P3-03` | Prompt Assembly Engine + Untrusted Delimiter + Token Budget + Memory Manager | `P1-02` | Prompt injection delimiter aktif, 12-msg window + summary jalan |
| `P3-04` | Agent Runtime + Execution Manager + SSE Streaming (`/executions/{id}/stream`) | `P3-01..03` | Bounded iterations/tool calls/timeout, SSE events tampil di client |
| `P3-05` | `AGT-002` (Data Analyst) & `AGT-003` (Device Monitoring) + Read-only Tools | `P2-05, P3-04` | Menjawab pertanyaan telemetry & device health dengan evidence |

## Phase 4 — AI Dashboard Builder & Frontend UI (Week 7–8)

| Task ID | Deliverable | Dependency | Acceptance Criteria |
|---|---|---|---|
| `P4-01` | Formal Dashboard Schema Validator (Pydantic v2 + Zod) sesuai Doc 07 | `P2-01` | Menolak widget tak dikenal, JS injection, dan device lintas workspace |
| `P4-02` | Frontend Dashboard Grid (`dnd-kit` 12-col) + 10 MVP Widgets (Apache ECharts) | `P4-01` | Render manual & drag-and-drop berjalan mulus |
| `P4-03` | `AGT-001` (Dashboard Builder Agent) + Dashboard Tools (`T-DB-001..008`) | `P3-04, P4-01` | Generate JSON valid + preview snapshot (`dashboard_previews`) |
| `P4-04` | Approval Engine (Pause/Resume + SHA-256 Payload Hash + Optimistic Lock) | `P3-02` | Save dashboard lewat `WAITING_APPROVAL` -> user approve -> tersimpan |
| `P4-05` | AI Assistant Chat UI (SSE progress, chart preview, approval modal) | `P4-03, P4-04` | End-to-end natural language -> preview -> approve -> live dashboard |

## Phase 5 — Anomaly Detection, Reporting & Workflow Automation (Week 9–10)

| Task ID | Deliverable | Dependency | Acceptance Criteria |
|---|---|---|---|
| `P5-01` | Deterministic Anomaly Engine (Threshold, Moving Avg, Z-Score, IQR) + `AGT-004` | `P2-05, P3-04` | Mendeteksi spike simulator dengan evidence & severity policy |
| `P5-02` | Reporting Service (Draft + PDF/CSV/XLSX Export) + `AGT-005` | `P5-01` | Generate & download report terotorisasi |
| `P5-03` | Workflow Engine (Trigger/Condition/Action + Cooldown + Idempotency) + `AGT-006` | `P4-04` | Draft -> Validate -> Approve -> Activate -> Alert/Email terkirim |
| `P5-04` | Orchestrator Controlled Handoff (maks 3 handoffs) | `P4-03, P5-01` | Multi-step request (mis. dashboard + anomaly check) berjalan terkontrol |

## Phase 6 — Security Hardening, Eval Suite & Production Release (Week 11–12)

| Task ID | Deliverable | Dependency | Acceptance Criteria |
|---|---|---|---|
| `P6-01` | Automated Security Test Suite (`SEC-001..012` + IDOR + Prompt Injection) | `P5-03` | 100% security tests lulus |
| `P6-02` | Prompt Evaluation Dataset & Regression Runner (Doc 05 §14) | `P5-04` | Schema-valid >= 98%, tool selection >= 95%, 0 critical hallucination |
| `P6-03` | Graceful Degradation Verification (LLM offline -> IoT core tetap normal) | `P4-05` | Manual dashboard, MQTT, telemetry & analytics tetap 100% aktif |
| `P6-04` | Production VPS Deployment (Ubuntu 24.04 + Caddy TLS + Backup + Monitoring) | `P6-01..03` | Smoke test production lulus, API availability & latency sesuai NFR |

---

# 6. Master Release Sign-Off Gate

Status verifikasi terakhir (`master`):
- **Backend Lint (`ruff check app tests`):** `All checks passed!`
- **Backend Automated Suites (`pytest tests/unit tests/security tests/agent_evaluations`):** **66 passed** (termasuk `SEC-001`..`SEC-012`, 10-kategori prompt regression gates, 45 canonical tools, graceful degradation, dan device spatial schemas).
- **Frontend Production Build (`npm run build`):** Sukses (`4/4` static pages, 0 TypeScript/Next.js error; Industrial HMI + Spatial Canvas).
- **PostgreSQL Integration Suites (`tests/integration/`):** 3 test (`test_auth_and_isolation.py`, `test_db_schema.py`, `test_seed_cli.py`) terimplementasi dan di-skip otomatis hingga Docker PostgreSQL dijalankan (`RUN_DB_INTEGRATION_TESTS=1`).

Checklist Rilis:
- [x] Seluruh 7 kapabilitas skenario MVP (Auth/RBAC, IoT Ingestion, Analytics, Dashboard Builder + Approval, Anomaly Detection, Reporting, Workflow Anti-PLC) terimplementasi end-to-end beserta unit & regression tests.
- [x] Seluruh 12 security test cases di `TOOL-004` (§19.3) (`SEC-001`..`SEC-012`) dan `RateLimiter` lulus 100% (`tests/security/test_sec_001_to_012.py`).
- [x] Kontrak Dashboard JSON Schema (`API-007` §6) tervalidasi identik di Backend (Pydantic v2) dan Frontend (Zod).
- [x] Graceful degradation terverifikasi saat LLM API tidak tersedia (`tests/unit/test_graceful_degradation.py`).
- [ ] Live PostgreSQL integration & end-to-end Docker Compose smoke test (`alembic upgrade head` + `seed-demo` + `RUN_DB_INTEGRATION_TESTS=1`) pada host dengan Docker Desktop aktif.

---

**END OF DOCUMENT 10**  
*ZORIVA — Intelligence for a Better Tomorrow.*
