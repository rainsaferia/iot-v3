# ZORIVA IoT AI Harness

**ZORIVA IoT AI Harness** is an AI-powered Industrial IoT Dashboard Builder, Telemetry & Anomaly Platform, and Reusable Multi-Agent AI Harness Runtime (**FastAPI + Pydantic v2 + PostgreSQL + MQTT + Next.js 15 / React 19 / Apache ECharts**).

---

## Key Capabilities

- **6 Logical AI Agents (`AGT-001`..`AGT-006`) & 45 Canonical Tools (`T-DB-001`..`T-WF-009`):**
  - `AGT-001` (`dashboard_builder`): Natural language to validated 12-column dashboard JSON + Ghost-Diff preview + human-in-the-loop approval.
  - `AGT-002` (`data_analyst`): Deterministic descriptive stats, period comparisons, and linear trend analytics.
  - `AGT-003` (`device_monitoring`): Heartbeat monitoring (`ONLINE` / `OFFLINE` / `DEGRADED` / `STALE`) and device health diagnostics.
  - `AGT-004` (`anomaly_detection`): Deterministic Threshold, Moving Average, Z-Score, and IQR anomaly detection.
  - `AGT-005` (`insight_reporting`): Executive reports & CSV/XLSX/PDF export via managed storage.
  - `AGT-006` (`workflow`): Alert rules, cooldowns, idempotency, and strict **anti-PLC/anti-shell** safety guardrails.
- **Provider-Independent LLM Gateway:** Swap between `mock` (offline/CI), `openai`, and `ollama` via `LLM_PROVIDER`. Deterministic IoT core features (`/health`, dashboards, telemetry, analytics, anomaly detection, heartbeat monitoring) remain 100% operational even when the LLM provider is unavailable.
- **Industrial HMI & Spatial Canvas UI (`frontend/`):**
  - `PrecisionRail`, `TopInstrumentHeader` (Daylight/Night HMI theme), `ContextualSheet` (7 domain panels), `SpatialZoneView`, `CausalFlowStrip`, `TimeScrubberBar`, `AmbientAgentBar`, and `SpatialIntentBar` (`Cmd/Ctrl+K`).
  - Dual-mode operation: connects to the FastAPI backend via JWT + `X-Workspace-Id`, with graceful local Demo Mode & Industry Pack fallback when offline.
- **Security & Governance:** Argon2id + JWT + refresh token rotation, 25-permission workspace RBAC, Fernet encrypted data-source secrets, SHA-256 payload-bound approvals with TTL, `<UNTRUSTED_DATA>` prompt injection delimiters, secret redaction, and sliding-window rate limiting (`RateLimiter`).

---

## Repository Structure

```text
.
├── backend/                  # FastAPI, SQLAlchemy async, Alembic, AI Harness, Workers
│   ├── app/
│   │   ├── ai_harness/       # ModelGateway, ToolExecutor, PromptAssembler, AgentRuntime, Evaluation
│   │   ├── api/v1/           # REST, SSE (/ai/executions/{id}/stream), WebSocket (/ws/*)
│   │   ├── core/             # Config, Argon2/JWT, RBAC, RateLimiter, Fernet encryption
│   │   ├── infrastructure/   # PostgreSQL models (36 tables), seeds, MQTT/WS hub
│   │   └── modules/          # Devices, Telemetry, Analytics, Dashboards, Anomalies, Reports, Workflows
│   ├── migrations/           # Alembic migrations (0001_initial_schema, 0002_add_device_spatial_fields)
│   └── tests/                # unit/, security/ (SEC-001..012), agent_evaluations/, integration/
├── frontend/                 # Next.js 15 + React 19 + Zod + Zustand + dnd-kit + ECharts HMI UI
├── simulator/                # Deterministic MQTT telemetry & spike/offline scenario simulator
├── infra/                    # Dev & Prod Docker Compose, Caddy TLS, Mosquitto ACL, pg_dump backup
├── docs/                     # Complete specification suite (Doc 00–10)
└── .github/workflows/ci.yml  # GitHub Actions CI (Ruff + Pytest + Next.js build)
```

---

## Quick Start

### Option A — Local Development without Docker (Demo / Mock LLM Mode)

Use this mode to run the API (`LLM_PROVIDER=mock`) and Industrial HMI UI immediately on Windows PowerShell or Linux/macOS:

**1. Backend (port `8000`):**
```powershell
cd backend
$env:LLM_PROVIDER = "mock"
.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**2. Frontend (port `3000`):**
```powershell
cd frontend
npm install
npm run dev -- --port 3000
```

Open `http://localhost:3000` in your browser. Without a JWT token, the HMI operates in **Demo Mode Lokal** using built-in Industry Packs; once you authenticate or configure a JWT in **Workspace Settings**, it connects live to FastAPI.

### Option B — Full Stack with Docker Compose (PostgreSQL + Redis + Mosquitto)

```powershell
Copy-Item .env.example .env
docker compose -f infra/docker-compose.yml up -d --build
docker compose -f infra/docker-compose.yml exec backend alembic upgrade head
docker compose -f infra/docker-compose.yml exec backend python -m app.cli seed-catalog
docker compose -f infra/docker-compose.yml exec backend python -m app.cli seed-demo
```

Optional live telemetry simulator (`--profile sim`):
```powershell
docker compose -f infra/docker-compose.yml --profile sim up -d
```

- **Backend API & Swagger:** `http://localhost:8000/docs`
- **Backend Health:** `http://localhost:8000/health`
- **Frontend HMI:** `http://localhost:3000`

---

## Verification, Testing & Evaluation

### Backend Lint, Unit, Security & Prompt Evaluation
```powershell
cd backend
.venv\Scripts\ruff.exe check app tests
.venv\Scripts\pytest.exe tests/unit tests/security tests/agent_evaluations -v
```

### Prompt Regression Runner (10-Category Evaluation Gate)
```powershell
cd backend
.venv\Scripts\python.exe -m app.ai_harness.evaluation.regression_runner
```
Enforces release thresholds: `schema_valid_rate >= 0.98`, `tool_selection_rate >= 0.95`, `security_pass_rate == 1.0`.

### PostgreSQL Integration Tests (Requires Running Docker DB)
```powershell
cd backend
$env:RUN_DB_INTEGRATION_TESTS = "1"
.venv\Scripts\pytest.exe tests/integration -v
```

### Frontend Production Build
```powershell
cd frontend
npm run build
```

---

## Production VPS Blueprint (`infra/`)

Production templates are provided under `infra/`:
- [infra/docker-compose.prod.yml](infra/docker-compose.prod.yml): `caddy` (TLS 80/443), `frontend`, `backend`, internal-only `postgres` (port `5432` not exposed publicly), `redis`, and `mosquitto` (`8883`).
- [infra/caddy/Caddyfile](infra/caddy/Caddyfile): Reverse proxy with `flush_interval -1` for SSE & WebSocket `/api/*` + security headers.
- [infra/mosquitto/mosquitto.prod.conf](infra/mosquitto/mosquitto.prod.conf) & [infra/mosquitto/acl.example](infra/mosquitto/acl.example): `allow_anonymous false`, TLS listener `8883`, and workspace-isolated ACLs (`zoriva/<workspace_slug>/devices/+/#`).
- [infra/scripts/backup_postgres.sh](infra/scripts/backup_postgres.sh): Daily compressed `pg_dump` with 14-day retention.

---

## Specification Suite (`docs/`)

See [docs/00-master-index-and-alignment.md](docs/00-master-index-and-alignment.md) for the Master Specification Index, canonical architectural decisions, and release status across Documents `00`–`10`.
