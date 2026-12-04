# DOCUMENT 06 — DATA ARCHITECTURE & DATABASE SCHEMA SPECIFICATION
## ZORIVA IoT AI Harness

| Metadata | Detail |
|---|---|
| Document ID | ZORIVA-IOT-AIH-DATA-006 |
| Version | 1.0 |
| Status | Approval |
| Product | ZORIVA IoT Dashboard Builder |
| Component | Data Infrastructure & Persistence Layer |
| Dependency | INDEX-000, PRD-001, TTD-002, AGENT-003, TOOL-004, PROMPT-005 |
| Database | PostgreSQL 16+ (Optional TimescaleDB) |
| ORM & Migration | SQLAlchemy 2.x (asyncpg) + Alembic |

---

# 1. Executive Summary

Dokumen ini mendefinisikan arsitektur data, Entity-Relationship Diagram (ERD), DDL PostgreSQL lengkap, strategi indexing, kebijakan retensi & partitioning telemetry, serta standar akses data untuk **ZORIVA IoT AI Harness**.

Dokumen ini menjadi *single source of truth* untuk seluruh tabel database di semua domain (Identity, Workspace, IoT, Dashboard, Analytics, Anomaly, Reporting, Workflow, AI Harness, Prompt Management, Memory, Approval, Idempotency, dan Audit).

---

# 2. Data Architecture Principles

1. **Workspace Isolation by Design:** Setiap entitas operasional wajib memiliki `workspace_id` dengan foreign key ke `workspaces(id)` dan filter wajib di level repository/service.
2. **UTC Everywhere:** Seluruh kolom waktu menggunakan `TIMESTAMPTZ` dan disimpan dalam UTC.
3. **UUID Primary Keys:** Seluruh entitas bisnis menggunakan `UUID` (`gen_random_uuid()` atau UUIDv7 di aplikasi) kecuali data time-series volume tinggi (`telemetry`) yang menggunakan composite key `(workspace_id, device_id, metric_name, recorded_at)` atau `BIGSERIAL` + time partition.
4. **Optimistic Locking:** Resource yang bisa diubah oleh user maupun AI (`dashboards`, `workflows`) wajib memiliki kolom `version INTEGER NOT NULL DEFAULT 1`.
5. **Soft Delete untuk Konfigurasi:** Entitas `dashboards`, `devices`, `data_sources`, `workflows` menggunakan `deleted_at TIMESTAMPTZ` agar histori audit dan referensi tidak rusak.
6. **Zero Secret Plaintext in AI Tables:** Tabel AI (`agent_executions`, `ai_tool_executions`, `agent_memories`, `audit_logs`) dilarang menyimpan API keys, password, atau kredensial broker.
7. **Deterministic Telemetry Integrity:** Duplikat telemetry, timestamp tidak valid, dan unit tidak konsisten ditangani di layer ingestion sebelum masuk tabel `telemetry`.

---

# 3. High-Level Entity Relationship Diagram (ERD)

```mermaid
erDiagram
    users ||--o{ user_sessions : has
    users ||--o{ workspace_members : belongs_to
    workspaces ||--o{ workspace_members : contains

    workspaces ||--o{ gateways : owns
    workspaces ||--o{ device_groups : owns
    workspaces ||--o{ data_sources : owns
    workspaces ||--o{ devices : owns
    gateways ||--o{ devices : connects
    device_groups ||--o{ devices : groups
    data_sources ||--o{ devices : ingests

    devices ||--o{ telemetry : emits
    devices ||--o{ device_events : logs
    devices ||--o{ detection_rules : monitored_by
    devices ||--o{ anomalies : has

    workspaces ||--o{ dashboards : owns
    dashboards ||--o{ dashboard_widgets : contains
    workspaces ||--o{ dashboard_previews : generates

    workspaces ||--o{ workflows : owns
    workflows ||--o{ workflow_executions : runs
    workspaces ||--o{ alerts : triggers
    workspaces ||--o{ notification_recipients : defines
    workspaces ||--o{ notifications : sends

    workspaces ||--o{ reports : generates
    reports ||--o{ report_exports : exports

    ai_agents ||--o{ ai_agent_tools : allowed
    ai_tools ||--o{ ai_agent_tools : mapped
    ai_agents ||--o{ prompt_versions : uses
    prompt_versions ||--o{ prompt_evaluations : evaluated_by

    workspaces ||--o{ conversations : scopes
    conversations ||--o{ conversation_messages : contains
    conversations ||--o{ agent_executions : spawns
    agent_executions ||--o{ ai_tool_executions : invokes
    agent_executions ||--o{ ai_action_approvals : requests
    workspaces ||--o{ agent_memories : retains
    workspaces ||--o{ idempotency_records : guards
    workspaces ||--o{ audit_logs : records
```

---

# 4. Complete PostgreSQL DDL Schema

Ekstensi yang wajib diaktifkan pada migration awal:

```sql
CREATE EXTENSION IF NOT EXISTS pgcrypto;
-- Optional untuk fase scale-up:
-- CREATE EXTENSION IF NOT EXISTS timescaledb;
-- CREATE EXTENSION IF NOT EXISTS vector;
```

## 4.1 Domain 1 — Identity & Workspace RBAC

```sql
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           VARCHAR(255) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    full_name       VARCHAR(150) NOT NULL,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    timezone        VARCHAR(64) NOT NULL DEFAULT 'UTC',
    last_login_at   TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE user_sessions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id             UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    refresh_token_hash  VARCHAR(255) NOT NULL UNIQUE,
    user_agent          VARCHAR(512),
    ip_address          INET,
    expires_at          TIMESTAMPTZ NOT NULL,
    revoked_at          TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_user_sessions_user_id ON user_sessions(user_id);

CREATE TABLE workspaces (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(150) NOT NULL,
    slug            VARCHAR(120) NOT NULL UNIQUE,
    timezone        VARCHAR(64) NOT NULL DEFAULT 'UTC',
    settings        JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_by      UUID NOT NULL REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE workspace_members (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role            VARCHAR(32) NOT NULL CHECK (role IN ('OWNER', 'ADMIN', 'EDITOR', 'VIEWER')),
    custom_permissions JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (workspace_id, user_id)
);
CREATE INDEX idx_workspace_members_user ON workspace_members(user_id);
```

---

## 4.2 Domain 2 — IoT Devices, Data Sources & Telemetry

```sql
CREATE TABLE gateways (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id        UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    gateway_code        VARCHAR(64) NOT NULL,
    name                VARCHAR(150) NOT NULL,
    status              VARCHAR(24) NOT NULL DEFAULT 'UNKNOWN'
                        CHECK (status IN ('ONLINE', 'OFFLINE', 'DEGRADED', 'UNKNOWN')),
    last_seen_at        TIMESTAMPTZ,
    metadata            JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at          TIMESTAMPTZ,
    UNIQUE (workspace_id, gateway_code)
);

CREATE TABLE device_groups (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    name            VARCHAR(120) NOT NULL,
    description     TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (workspace_id, name)
);

CREATE TABLE data_sources (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id        UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    source_code         VARCHAR(64) NOT NULL,
    name                VARCHAR(150) NOT NULL,
    source_type         VARCHAR(32) NOT NULL
                        CHECK (source_type IN ('mqtt', 'rest_api', 'csv', 'excel', 'simulator')),
    status              VARCHAR(24) NOT NULL DEFAULT 'ACTIVE'
                        CHECK (status IN ('ACTIVE', 'INACTIVE', 'ERROR')),
    config              JSONB NOT NULL DEFAULT '{}'::jsonb,
    encrypted_secrets   BYTEA, -- Encrypted via KMS/Fernet; NEVER exposed to AI
    last_ingested_at    TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at          TIMESTAMPTZ,
    UNIQUE (workspace_id, source_code)
);

CREATE TABLE devices (
    id                          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id                UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    device_code                 VARCHAR(64) NOT NULL, -- e.g. DEV-001
    name                        VARCHAR(150) NOT NULL,
    device_type                 VARCHAR(64) NOT NULL,
    location                    VARCHAR(200),
    gateway_id                  UUID REFERENCES gateways(id) ON DELETE SET NULL,
    device_group_id             UUID REFERENCES device_groups(id) ON DELETE SET NULL,
    data_source_id              UUID REFERENCES data_sources(id) ON DELETE SET NULL,
    status                      VARCHAR(24) NOT NULL DEFAULT 'UNKNOWN'
                                CHECK (status IN ('ONLINE', 'OFFLINE', 'DEGRADED', 'STALE', 'UNKNOWN')),
    status_reason               VARCHAR(120),
    heartbeat_interval_seconds  INTEGER NOT NULL DEFAULT 60 CHECK (heartbeat_interval_seconds > 0),
    expected_reporting_seconds  INTEGER NOT NULL DEFAULT 300 CHECK (expected_reporting_seconds > 0),
    last_seen_at                TIMESTAMPTZ,
    last_heartbeat_at           TIMESTAMPTZ,
    available_metrics           JSONB NOT NULL DEFAULT '[]'::jsonb, -- [{"name":"temperature","unit":"°C","type":"numeric"}]
    health_indicators           JSONB NOT NULL DEFAULT '{}'::jsonb,
    metadata                    JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at                  TIMESTAMPTZ,
    UNIQUE (workspace_id, device_code)
);
CREATE INDEX idx_devices_workspace_status ON devices(workspace_id, status) WHERE deleted_at IS NULL;
CREATE INDEX idx_devices_group ON devices(workspace_id, device_group_id);

-- Time-Series Telemetry Table (Partitioned by Range on recorded_at)
CREATE TABLE telemetry (
    id              BIGSERIAL,
    workspace_id    UUID NOT NULL,
    device_id       UUID NOT NULL,
    metric_name     VARCHAR(100) NOT NULL,
    value_numeric   DOUBLE PRECISION,
    value_text      TEXT,
    unit            VARCHAR(32),
    quality         VARCHAR(24) NOT NULL DEFAULT 'valid'
                    CHECK (quality IN ('valid', 'suspect', 'interpolated', 'quarantined')),
    source          VARCHAR(32) NOT NULL DEFAULT 'mqtt',
    recorded_at     TIMESTAMPTZ NOT NULL,
    ingested_at     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    raw_metadata    JSONB,
    PRIMARY KEY (workspace_id, device_id, metric_name, recorded_at, id)
) PARTITION BY RANGE (recorded_at);

-- Composite index optimal untuk query range, agregasi, dan anomaly window
CREATE INDEX idx_telemetry_lookup
    ON telemetry (workspace_id, device_id, metric_name, recorded_at DESC);

-- Deduplication helper index (mencegah duplikasi payload identik pada timestamp sama)
CREATE UNIQUE INDEX uq_telemetry_dedup
    ON telemetry (workspace_id, device_id, metric_name, recorded_at);

CREATE TABLE device_events (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    device_id       UUID NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
    event_type      VARCHAR(64) NOT NULL, -- DEVICE_ONLINE, DEVICE_OFFLINE, HEARTBEAT_TIMEOUT, STALE_TELEMETRY
    severity        VARCHAR(16) NOT NULL DEFAULT 'INFO',
    description     TEXT NOT NULL,
    details         JSONB NOT NULL DEFAULT '{}'::jsonb,
    occurred_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_device_events_lookup ON device_events(workspace_id, device_id, occurred_at DESC);
```

---

## 4.3 Domain 3 — Dashboards & Previews

```sql
CREATE TABLE dashboards (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    name            VARCHAR(150) NOT NULL,
    description     TEXT,
    layout          JSONB NOT NULL DEFAULT '{"columns": 12, "rowHeight": 80}'::jsonb,
    schema_version  VARCHAR(16) NOT NULL DEFAULT '1.0',
    version         INTEGER NOT NULL DEFAULT 1, -- Optimistic locking
    is_published    BOOLEAN NOT NULL DEFAULT FALSE,
    created_by      UUID NOT NULL REFERENCES users(id),
    updated_by      UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);
CREATE INDEX idx_dashboards_workspace ON dashboards(workspace_id) WHERE deleted_at IS NULL;

CREATE TABLE dashboard_widgets (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dashboard_id    UUID NOT NULL REFERENCES dashboards(id) ON DELETE CASCADE,
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    widget_key      VARCHAR(64) NOT NULL, -- e.g. W-001 (unique per dashboard)
    widget_type     VARCHAR(48) NOT NULL, -- line_chart, metric_card, gauge, etc.
    title           VARCHAR(150) NOT NULL,
    position        JSONB NOT NULL,       -- {"x": 0, "y": 0, "w": 6, "h": 4}
    data_binding    JSONB NOT NULL,       -- {"device_ids": [...], "metric": "temperature", "aggregation": "avg", ...}
    visual_config   JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (dashboard_id, widget_key)
);
CREATE INDEX idx_dashboard_widgets_dash ON dashboard_widgets(dashboard_id);

CREATE TABLE dashboard_previews (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id        UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    created_by          UUID NOT NULL REFERENCES users(id),
    execution_id        UUID,
    dashboard_config    JSONB NOT NULL,
    status              VARCHAR(24) NOT NULL DEFAULT 'READY',
    expires_at          TIMESTAMPTZ NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_dashboard_previews_exp ON dashboard_previews(expires_at);
```

---

## 4.4 Domain 4 — Analytics, Anomaly Detection & Reporting

```sql
CREATE TABLE detection_rules (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    device_id       UUID REFERENCES devices(id) ON DELETE CASCADE, -- NULL = workspace default
    metric_name     VARCHAR(100) NOT NULL,
    method          VARCHAR(32) NOT NULL CHECK (method IN ('threshold', 'moving_average', 'zscore', 'iqr')),
    params          JSONB NOT NULL, -- {"lower_bound": 0, "upper_bound": 70, "unit": "°C"}
    severity_map    JSONB NOT NULL DEFAULT '{"default": "HIGH"}'::jsonb,
    enabled         BOOLEAN NOT NULL DEFAULT TRUE,
    created_by      UUID NOT NULL REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_detection_rules_lookup ON detection_rules(workspace_id, device_id, metric_name) WHERE enabled = TRUE;

CREATE TABLE anomalies (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id        UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    device_id           UUID NOT NULL REFERENCES devices(id) ON DELETE CASCADE,
    rule_id             UUID REFERENCES detection_rules(id) ON DELETE SET NULL,
    metric_name         VARCHAR(100) NOT NULL,
    method              VARCHAR(32) NOT NULL,
    actual_value        DOUBLE PRECISION NOT NULL,
    expected_range      JSONB,
    score               DOUBLE PRECISION, -- z_score / deviation score
    confidence          DOUBLE PRECISION, -- nullable
    severity            VARCHAR(16) NOT NULL CHECK (severity IN ('INFO', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    evidence            JSONB NOT NULL DEFAULT '{}'::jsonb,
    detected_at         TIMESTAMPTZ NOT NULL,
    acknowledged_by     UUID REFERENCES users(id),
    acknowledged_at     TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_anomalies_lookup ON anomalies(workspace_id, device_id, severity, detected_at DESC);

CREATE TABLE analytics_results (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    execution_id    UUID,
    analysis_type   VARCHAR(48) NOT NULL, -- statistics, comparison, trend, aggregation
    device_ids      JSONB NOT NULL,
    metric_name     VARCHAR(100) NOT NULL,
    time_range      JSONB NOT NULL,
    result_payload  JSONB NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE reports (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id        UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    report_type         VARCHAR(48) NOT NULL, -- daily_monitoring, device_health, telemetry_analysis, anomaly_report, energy_consumption, executive_summary
    title               VARCHAR(200) NOT NULL,
    period_start        TIMESTAMPTZ NOT NULL,
    period_end          TIMESTAMPTZ NOT NULL,
    status              VARCHAR(24) NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'FINAL', 'ARCHIVED')),
    sections            JSONB NOT NULL DEFAULT '[]'::jsonb,
    evidence_references JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_by          UUID NOT NULL REFERENCES users(id),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE report_exports (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    report_id       UUID NOT NULL REFERENCES reports(id) ON DELETE CASCADE,
    format          VARCHAR(16) NOT NULL CHECK (format IN ('pdf', 'csv', 'xlsx')),
    status          VARCHAR(24) NOT NULL DEFAULT 'PENDING' CHECK (status IN ('PENDING', 'READY', 'FAILED', 'EXPIRED')),
    file_reference  VARCHAR(255), -- Managed object storage key, NEVER raw filesystem path
    file_size_bytes BIGINT,
    expires_at      TIMESTAMPTZ,
    created_by      UUID NOT NULL REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 4.5 Domain 5 — Workflows, Alerts & Notifications

```sql
CREATE TABLE workflows (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    name            VARCHAR(150) NOT NULL,
    description     TEXT,
    status          VARCHAR(24) NOT NULL DEFAULT 'DRAFT'
                    CHECK (status IN ('DRAFT', 'ACTIVE', 'INACTIVE')),
    version         INTEGER NOT NULL DEFAULT 1, -- Optimistic locking
    trigger_config  JSONB NOT NULL,
    conditions      JSONB NOT NULL DEFAULT '[]'::jsonb,
    actions         JSONB NOT NULL DEFAULT '[]'::jsonb,
    activated_at    TIMESTAMPTZ,
    created_by      UUID NOT NULL REFERENCES users(id),
    updated_by      UUID REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at      TIMESTAMPTZ
);
CREATE INDEX idx_workflows_workspace_status ON workflows(workspace_id, status) WHERE deleted_at IS NULL;

CREATE TABLE workflow_executions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    workflow_id     UUID NOT NULL REFERENCES workflows(id) ON DELETE CASCADE,
    workflow_version INTEGER NOT NULL,
    status          VARCHAR(24) NOT NULL CHECK (status IN ('RUNNING', 'COMPLETED', 'FAILED', 'SKIPPED')),
    trigger_payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    action_results  JSONB NOT NULL DEFAULT '[]'::jsonb,
    error_message   TEXT,
    triggered_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at    TIMESTAMPTZ
);
CREATE INDEX idx_workflow_executions_wf ON workflow_executions(workflow_id, triggered_at DESC);

CREATE TABLE alerts (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    workflow_id     UUID REFERENCES workflows(id) ON DELETE SET NULL,
    device_id       UUID REFERENCES devices(id) ON DELETE SET NULL,
    severity        VARCHAR(16) NOT NULL CHECK (severity IN ('INFO', 'LOW', 'MEDIUM', 'HIGH', 'CRITICAL')),
    title           VARCHAR(200) NOT NULL,
    message         TEXT NOT NULL,
    status          VARCHAR(24) NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'ACKNOWLEDGED', 'RESOLVED')),
    triggered_at    TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at     TIMESTAMPTZ
);
CREATE INDEX idx_alerts_workspace ON alerts(workspace_id, status, triggered_at DESC);

CREATE TABLE notification_recipients (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id        UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    recipient_code      VARCHAR(64) NOT NULL, -- e.g. RECIPIENT-001
    channel             VARCHAR(24) NOT NULL CHECK (channel IN ('IN_APP', 'EMAIL')),
    target_address      VARCHAR(255) NOT NULL, -- user_id or verified email
    label               VARCHAR(150) NOT NULL,
    is_verified         BOOLEAN NOT NULL DEFAULT FALSE,
    enabled             BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (workspace_id, recipient_code)
);

CREATE TABLE notifications (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id        UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    recipient_id        UUID NOT NULL REFERENCES notification_recipients(id),
    channel             VARCHAR(24) NOT NULL,
    subject             VARCHAR(200),
    message             TEXT NOT NULL,
    status              VARCHAR(24) NOT NULL CHECK (status IN ('PENDING', 'SENT', 'FAILED', 'RATE_LIMITED')),
    approval_id         UUID,
    error_message       TEXT,
    sent_at             TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

---

## 4.6 Domain 6 — AI Harness, Tools, Prompts, Memory & Approvals

```sql
CREATE TABLE ai_agents (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id        VARCHAR(32) NOT NULL UNIQUE, -- AGT-001 .. AGT-006
    slug            VARCHAR(64) NOT NULL UNIQUE, -- dashboard_builder, etc.
    name            VARCHAR(120) NOT NULL,
    description     TEXT NOT NULL,
    version         VARCHAR(32) NOT NULL DEFAULT '1.0.0',
    risk_level      VARCHAR(16) NOT NULL CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
    enabled         BOOLEAN NOT NULL DEFAULT TRUE,
    execution_policy JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ai_tools (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tool_id             VARCHAR(32) NOT NULL UNIQUE, -- T-DB-001 .. T-WF-009
    name                VARCHAR(80) NOT NULL UNIQUE,
    version             VARCHAR(32) NOT NULL DEFAULT '1.0.0',
    description         TEXT NOT NULL,
    required_permissions JSONB NOT NULL DEFAULT '[]'::jsonb,
    risk_level          VARCHAR(16) NOT NULL CHECK (risk_level IN ('LOW', 'MEDIUM', 'HIGH')),
    requires_approval   BOOLEAN NOT NULL DEFAULT FALSE,
    timeout_seconds     INTEGER NOT NULL DEFAULT 20,
    idempotent          BOOLEAN NOT NULL DEFAULT TRUE,
    enabled             BOOLEAN NOT NULL DEFAULT TRUE,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE ai_agent_tools (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id    VARCHAR(32) NOT NULL REFERENCES ai_agents(agent_id) ON DELETE CASCADE,
    tool_id     VARCHAR(32) NOT NULL REFERENCES ai_tools(tool_id) ON DELETE CASCADE,
    enabled     BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE (agent_id, tool_id)
);

CREATE TABLE prompt_versions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prompt_id           VARCHAR(64) NOT NULL,
    agent_id            VARCHAR(32) REFERENCES ai_agents(agent_id), -- NULL = global prompt
    version             VARCHAR(32) NOT NULL,
    content             TEXT NOT NULL,
    status              VARCHAR(24) NOT NULL DEFAULT 'DRAFT'
                        CHECK (status IN ('DRAFT', 'TESTING', 'APPROVED', 'ACTIVE', 'DEPRECATED')),
    change_description  TEXT,
    created_by          UUID REFERENCES users(id),
    approved_by         UUID REFERENCES users(id),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    approved_at         TIMESTAMPTZ,
    UNIQUE (prompt_id, version)
);

CREATE TABLE prompt_evaluations (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prompt_version_id   UUID NOT NULL REFERENCES prompt_versions(id) ON DELETE CASCADE,
    test_case_id        VARCHAR(64) NOT NULL,
    score               DOUBLE PRECISION NOT NULL,
    result              VARCHAR(24) NOT NULL CHECK (result IN ('PASS', 'FAIL', 'ERROR')),
    evaluation_details  JSONB NOT NULL DEFAULT '{}'::jsonb,
    evaluated_at        TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE conversations (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title           VARCHAR(200),
    active_context  JSONB NOT NULL DEFAULT '{}'::jsonb, -- dashboard_id, focused device_ids
    summary         TEXT, -- Compressed older turns
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_conversations_ws_user ON conversations(workspace_id, user_id, updated_at DESC);

CREATE TABLE conversation_messages (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    role            VARCHAR(24) NOT NULL CHECK (role IN ('user', 'assistant', 'system_summary')),
    content         TEXT NOT NULL,
    execution_id    UUID,
    token_count     INTEGER,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_conv_messages_conv ON conversation_messages(conversation_id, created_at ASC);

CREATE TABLE agent_executions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id          UUID NOT NULL,
    workspace_id        UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id             UUID NOT NULL REFERENCES users(id),
    conversation_id     UUID REFERENCES conversations(id) ON DELETE SET NULL,
    agent_id            VARCHAR(32) NOT NULL REFERENCES ai_agents(agent_id),
    prompt_version_id   UUID REFERENCES prompt_versions(id),
    provider            VARCHAR(32),
    model               VARCHAR(80),
    input_message       TEXT NOT NULL,
    status              VARCHAR(32) NOT NULL
                        CHECK (status IN (
                            'PENDING', 'CONTEXT_LOADING', 'RUNNING',
                            'WAITING_APPROVAL', 'APPROVED',
                            'COMPLETED', 'FAILED', 'CANCELLED', 'TIMED_OUT'
                        )),
    outcome             VARCHAR(32)
                        CHECK (outcome IN ('success', 'needs_clarification', 'partial', 'rejected', 'failed')),
    response_payload    JSONB,
    context_summary     JSONB, -- Safe non-sensitive summary for debugging
    tool_calls_count    INTEGER NOT NULL DEFAULT 0,
    handoffs_count      INTEGER NOT NULL DEFAULT 0,
    prompt_tokens       INTEGER,
    completion_tokens   INTEGER,
    total_tokens        INTEGER,
    duration_ms         INTEGER,
    error_code          VARCHAR(64),
    error_message       TEXT,
    started_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at        TIMESTAMPTZ
);
CREATE INDEX idx_agent_executions_ws ON agent_executions(workspace_id, started_at DESC);
CREATE INDEX idx_agent_executions_status ON agent_executions(status) WHERE status IN ('RUNNING', 'WAITING_APPROVAL');

CREATE TABLE ai_tool_executions (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id        UUID NOT NULL REFERENCES agent_executions(id) ON DELETE CASCADE,
    workspace_id        UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id             UUID NOT NULL REFERENCES users(id),
    agent_id            VARCHAR(32) NOT NULL,
    tool_id             VARCHAR(32) NOT NULL REFERENCES ai_tools(tool_id),
    sanitized_arguments JSONB NOT NULL DEFAULT '{}'::jsonb,
    status              VARCHAR(24) NOT NULL
                        CHECK (status IN ('SUCCESS', 'FAILED', 'REJECTED', 'WAITING_APPROVAL', 'TIMED_OUT')),
    duration_ms         INTEGER,
    records_returned    INTEGER DEFAULT 0,
    error_code          VARCHAR(64),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_ai_tool_executions_exec ON ai_tool_executions(execution_id, created_at ASC);

CREATE TABLE ai_action_approvals (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    execution_id        UUID NOT NULL REFERENCES agent_executions(id) ON DELETE CASCADE,
    workspace_id        UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    tool_id             VARCHAR(32) NOT NULL REFERENCES ai_tools(tool_id),
    requested_by        UUID NOT NULL REFERENCES users(id),
    approved_by         UUID REFERENCES users(id),
    action_summary      TEXT NOT NULL,
    risk_level          VARCHAR(16) NOT NULL,
    target_resource_id  VARCHAR(128),
    resource_version    INTEGER,
    action_arguments    JSONB NOT NULL,
    payload_hash        VARCHAR(64) NOT NULL, -- SHA-256 canonical JSON hash
    status              VARCHAR(24) NOT NULL DEFAULT 'PENDING'
                        CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'EXPIRED', 'CANCELLED')),
    decision_reason     TEXT,
    expires_at          TIMESTAMPTZ NOT NULL,
    decided_at          TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_approvals_ws_status ON ai_action_approvals(workspace_id, status, expires_at);

CREATE TABLE agent_memories (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id         UUID REFERENCES users(id) ON DELETE CASCADE,
    memory_type     VARCHAR(24) NOT NULL CHECK (memory_type IN ('SHORT_TERM', 'TASK', 'PREFERENCE')),
    memory_key      VARCHAR(120) NOT NULL,
    memory_value    JSONB NOT NULL,
    source          VARCHAR(64) NOT NULL,
    confidence      DOUBLE PRECISION NOT NULL DEFAULT 1.0,
    expires_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (workspace_id, user_id, memory_type, memory_key)
);
CREATE INDEX idx_agent_memories_lookup ON agent_memories(workspace_id, user_id, memory_type);
```

---

## 4.7 Domain 7 — Idempotency & Audit Logs

```sql
CREATE TABLE idempotency_records (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id        UUID NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    tool_id             VARCHAR(32) NOT NULL,
    idempotency_key     VARCHAR(128) NOT NULL,
    payload_hash        VARCHAR(64) NOT NULL,
    execution_status    VARCHAR(24) NOT NULL CHECK (execution_status IN ('IN_PROGRESS', 'COMPLETED', 'FAILED')),
    result_snapshot     JSONB,
    expires_at          TIMESTAMPTZ NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (workspace_id, tool_id, idempotency_key)
);

CREATE TABLE audit_logs (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id    UUID REFERENCES workspaces(id) ON DELETE SET NULL,
    user_id         UUID REFERENCES users(id) ON DELETE SET NULL,
    request_id      UUID,
    execution_id    UUID,
    category        VARCHAR(32) NOT NULL, -- AUTH, SECURITY, TOOL, APPROVAL, DASHBOARD, WORKFLOW
    action          VARCHAR(80) NOT NULL,
    resource_type   VARCHAR(64),
    resource_id     VARCHAR(128),
    outcome         VARCHAR(24) NOT NULL CHECK (outcome IN ('SUCCESS', 'DENIED', 'FAILED')),
    details         JSONB NOT NULL DEFAULT '{}'::jsonb, -- Redacted
    ip_address      INET,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_audit_logs_ws_time ON audit_logs(workspace_id, created_at DESC);
CREATE INDEX idx_audit_logs_category ON audit_logs(category, created_at DESC);
```

---

# 5. Telemetry Partitioning, Retention & TimescaleDB Upgrade Path

## 5.1 MVP Partitioning Strategy (Native PostgreSQL)

- Tabel `telemetry` dipartisi per bulan (`telemetry_2026_12`, `telemetry_2027_01`, dst.) menggunakan job maintenance ringan atau trigger/script Alembic.
- Query wajib menyertakan filter `workspace_id`, `device_id`, dan range `recorded_at` agar PostgreSQL melakukan **partition pruning** otomatis.

## 5.2 Retention Policy (Configurable per Workspace)

| Data Table | Default MVP Retention | Cleanup Mechanism |
|---|---|---|
| `telemetry` | 90 hari (raw) | `DROP TABLE telemetry_YYYY_MM` pada partisi kedaluwarsa |
| `dashboard_previews` | 24 jam | Scheduled cleanup job |
| `report_exports` | 7 hari | Scheduled cleanup job + hapus object file |
| `agent_memories` (`SHORT_TERM`/`TASK`) | 24 jam – 7 hari | TTL cleanup berdasarkan `expires_at` |
| `idempotency_records` | 24 jam | Scheduled cleanup job |
| `agent_executions` & `audit_logs` | 180 hari (minimum) | Archival / purge terkelola |

## 5.3 Upgrade Path ke TimescaleDB

Apabila volume telemetry melebihi ~10 juta baris/bulan atau query agregasi mulai melambat:
1. Aktifkan `CREATE EXTENSION timescaledb;`
2. Konversi `telemetry` menjadi hypertable (`create_hypertable('telemetry', 'recorded_at')`).
3. Tambahkan **Continuous Aggregates** (`telemetry_hourly`, `telemetry_daily`) agar tool `aggregate_telemetry` (`T-DA-002`) dan `compare_periods` (`T-DA-004`) tetap berjalan dalam milidetik tanpa mengubah kontrak API/Tool.

---

# 6. Repository & Migration Standards

1. **SQLAlchemy 2.x Async:** Seluruh query menggunakan `AsyncSession` dengan `select()` typed statements; dilarang menggunakan string concatenation SQL.
2. **Mandatory Workspace Scoping:** Base repository wajib menerima `workspace_id: UUID` dari authenticated server context pada setiap method `get`, `list`, `create`, `update`, `delete`.
3. **Alembic Versioning:** Setiap perubahan schema wajib melalui `alembic revision --autogenerate` yang direview secara manual (terutama constraint, index, dan partisi).
4. **Seed Migration:** Data master `ai_agents` (6 agent), `ai_tools` (45 tools), `ai_agent_tools`, dan initial `prompt_versions` (`v1.0.0`, status `ACTIVE`) di-seed secara idempotent melalui CLI/migration seed script.

---

# 7. Schema Addendum — Spatial Device Fields (`0002_add_device_spatial_fields`)

Untuk mendukung **Industrial HMI Spatial Zone View** (`frontend/src/components/canvas/SpatialZoneView.tsx`), migrasi `backend/migrations/versions/0002_add_device_spatial_fields.py` menambahkan 2 kolom opsional pada tabel `devices`:

| Column | Type | Nullable | Purpose |
|---|---|---|---|
| `site_zone` | `VARCHAR(120)` | `TRUE` | Pengelompokan hierarki zona pabrik/gedung (diindeks via `idx_devices_site_zone`) |
| `geo_coords` | `JSONB` | `TRUE` | Koordinat geografis (`lat`, `lng`) dan floorplan (`floor_x`, `floor_y`, `floor_label`) |

---

**END OF DOCUMENT 06**  
*ZORIVA — Intelligence for a Better Tomorrow.*
