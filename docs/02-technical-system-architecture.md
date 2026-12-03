# DOCUMENT 02 — TECHNICAL & SYSTEM ARCHITECTURE

# ZORIVA IoT AI Harness

**Product:** IoT Dashboard Builder  
**Module:** AI Harness  
**Document ID:** ZORIVA-IOT-AIH-TTD-002  
**Version:** 1.0  
**Status:** Approval  
**Reference:** ZORIVA-IOT-AIH-PRD-001  
**Architecture Style:** Modular Monolith + Agent Runtime  
**Deployment:** Standalone  
**Prepared for:** ZORIVA

---

# 1. DOCUMENT PURPOSE

## 1.1 Purpose

Dokumen ini mendefinisikan arsitektur teknis ZORIVA IoT AI Harness sebagai fondasi implementasi AI-powered IoT Dashboard Builder.

Dokumen mencakup:

- System architecture.
- Application architecture.
- AI Harness architecture.
- Agent runtime.
- Tool execution architecture.
- Data architecture.
- API architecture.
- Security architecture.
- Infrastructure architecture.
- Deployment architecture.
- Development standards.

Dokumen ini menjadi referensi utama bagi proses implementation, testing, integration, dan deployment.

## 1.2 Architecture Objectives

Arsitektur harus memenuhi tujuan berikut:

1. Mendukung AI Agent execution.
2. Mendukung natural language dashboard generation.
3. Mendukung IoT telemetry processing.
4. Mendukung berbagai LLM providers.
5. Memisahkan AI reasoning dari deterministic business logic.
6. Menyediakan kontrol keamanan untuk agent tools.
7. Memungkinkan pengembangan modular.
8. Mendukung deployment lokal dan VPS.
9. Memungkinkan reuse AI Harness untuk produk ZORIVA lainnya.

---

# 2. ARCHITECTURE DECISIONS

## 2.1 Core Architecture Decisions

| ID | Architecture Decision | Selected |
|---|---|---|
| ADR-001 | Architecture Style | Modular Monolith |
| ADR-002 | Backend Language | Python |
| ADR-003 | Backend Framework | FastAPI |
| ADR-004 | Agent Framework | Pydantic AI |
| ADR-005 | Frontend Framework | Next.js |
| ADR-006 | Database | PostgreSQL |
| ADR-007 | Chart Engine | Apache ECharts |
| ADR-008 | Drag & Drop | dnd-kit |
| ADR-009 | IoT Protocol | MQTT |
| ADR-010 | Realtime Communication | WebSocket |
| ADR-011 | Deployment | Docker Compose |
| ADR-012 | LLM Integration | Provider Abstraction |
| ADR-013 | Agent Architecture | Logical Agents |
| ADR-014 | Cache | Optional Redis |
| ADR-015 | Time-Series Storage | PostgreSQL, optional TimescaleDB |

## 2.2 Architecture Style

Menggunakan Modular Monolith untuk MVP.

Artinya:

- Seluruh backend berada dalam satu application codebase.
- Modul memiliki tanggung jawab terpisah.
- Domain logic tidak bergantung langsung pada framework AI.
- Agent runtime dapat dikembangkan secara independen.
- Modul dapat diekstrak menjadi microservices apabila diperlukan.

Alasan pemilihan:

- Mengurangi kompleksitas deployment.
- Lebih ringan untuk pengembangan awal.
- Memudahkan debugging.
- Memudahkan integrasi database.
- Cocok untuk tahap validasi produk.

## 2.3 Architectural Principles

**Separation of Concerns**

AI reasoning, data processing, dashboard configuration, dan device management harus memiliki tanggung jawab terpisah.

**Provider Independence**

Pergantian LLM provider tidak boleh mengharuskan perubahan pada domain business logic.

**Deterministic Execution**

Perhitungan statistik dan validasi data harus dijalankan oleh kode aplikasi, bukan diserahkan sepenuhnya kepada LLM.

**Controlled Autonomy**

Agent hanya boleh menjalankan tools sesuai permission dan policy.

**Evidence-Based Output**

Insight AI harus dapat ditelusuri ke data dan proses yang mendukungnya.

**Modular Reusability**

Komponen AI Harness harus dapat digunakan kembali oleh produk ZORIVA lain.

---

# 3. HIGH-LEVEL SYSTEM ARCHITECTURE

## 3.1 System Context

```mermaid
flowchart TB
    USER[User]
    UI[IoT Dashboard Builder]
    API[FastAPI Backend]
    HARNESS[ZORIVA AI Harness]
    LLM[LLM Providers]
    IOT[IoT Data Intelligence]
    DB[(PostgreSQL)]
    MQTT[MQTT Broker]
    DEVICE[IoT Devices]
    FILES[CSV / Excel / REST API]

    USER --> UI
    UI --> API
    API --> HARNESS
    HARNESS <--> LLM
    HARNESS --> IOT
    IOT --> DB
    DEVICE --> MQTT
    MQTT --> IOT
    FILES --> IOT
    IOT --> API
```

## 3.2 Logical Architecture Layers

Sistem dibagi menjadi enam lapisan.

### Layer 1 — Presentation

Technology:

- Next.js.
- TypeScript.
- Tailwind CSS.
- shadcn/ui.
- Apache ECharts.
- dnd-kit.

Responsibilities:

- User interaction.
- Dashboard visualization.
- Dashboard editing.
- AI Assistant interface.
- Device management.
- Analytics presentation.
- Approval interface.

### Layer 2 — Application API

Technology:

- Python.
- FastAPI.
- Pydantic.

Responsibilities:

- HTTP request handling.
- Authentication.
- Authorization.
- Request validation.
- Application orchestration.
- WebSocket connections.
- Response formatting.

### Layer 3 — AI Harness

Technology:

- Pydantic AI.
- Custom Python runtime.

Responsibilities:

- Agent selection.
- Context preparation.
- LLM communication.
- Tool invocation.
- Execution management.
- Policy enforcement.
- Memory management.
- Approval coordination.
- Observability.

### Layer 4 — Domain Services

Responsibilities:

- Dashboard management.
- Device management.
- Telemetry analytics.
- Anomaly detection.
- Alert management.
- Workflow management.
- Report generation.

### Layer 5 — Data Infrastructure

Technology:

- PostgreSQL.
- MQTT Broker.
- Optional Redis.

Responsibilities:

- Data persistence.
- Telemetry storage.
- Event transport.
- Execution history.
- Configuration storage.

### Layer 6 — External Integrations

Sources:

- IoT devices.
- MQTT publishers.
- REST APIs.
- CSV files.
- Excel files.
- LLM providers.
- External notification services.

---

# 4. FRONTEND ARCHITECTURE

## 4.1 Frontend Technology

| Component | Technology |
|---|---|
| Framework | Next.js |
| Language | TypeScript |
| Styling | Tailwind CSS |
| Components | shadcn/ui |
| Charts | Apache ECharts |
| Drag & Drop | dnd-kit |
| API Client | Typed fetch client |
| Validation | Zod |
| State Management | Zustand |
| Realtime | WebSocket |

## 4.2 Frontend Modules

```text
frontend/
├── app/
│   ├── dashboard/
│   ├── builder/
│   ├── devices/
│   ├── data-sources/
│   ├── telemetry/
│   ├── analytics/
│   ├── alerts/
│   ├── workflows/
│   ├── ai-assistant/
│   ├── executions/
│   └── settings/
│
├── components/
│   ├── layout/
│   ├── dashboard/
│   ├── widgets/
│   ├── charts/
│   ├── devices/
│   ├── ai/
│   └── common/
│
├── features/
│   ├── dashboard-builder/
│   ├── device-management/
│   ├── telemetry/
│   ├── ai-harness/
│   ├── analytics/
│   └── workflows/
│
├── hooks/
├── services/
├── stores/
├── schemas/
├── types/
└── lib/
```

## 4.3 Dashboard Builder Design

Dashboard Builder menggunakan konfigurasi JSON sebagai sumber kebenaran untuk layout dan widget.

Konsep:

```text
Dashboard Definition
       |
       v
Dashboard Layout Engine
       |
       v
Widget Configuration
       |
       v
Data Query Service
       |
       v
Chart Renderer
```

Frontend tidak boleh mengeksekusi kode JavaScript arbitrer yang dihasilkan AI.

AI hanya menghasilkan konfigurasi sesuai schema yang telah disetujui.

## 4.4 AI Assistant UI

AI Assistant menyediakan:

- Chat interface.
- Suggested prompts.
- Agent execution progress.
- Tool execution status.
- Structured response.
- Chart preview.
- Approval dialog.
- Execution history.

AI execution progress harus ditampilkan secara transparan kepada pengguna.

---

# 5. BACKEND ARCHITECTURE

## 5.1 Backend Technology

| Component | Technology |
|---|---|
| Language | Python 3.12+ |
| API | FastAPI |
| Data Validation | Pydantic |
| ORM | SQLAlchemy 2.x |
| Database Migration | Alembic |
| AI Framework | Pydantic AI |
| Testing | Pytest |
| Async Processing | asyncio |
| MQTT Client | aiomqtt |
| Logging | Python logging / structlog |

## 5.2 Backend Modules

```text
backend/
├── app/
│   ├── main.py
│   │
│   ├── api/
│   │   └── v1/
│   │       ├── ai.py
│   │       ├── dashboards.py
│   │       ├── devices.py
│   │       ├── telemetry.py
│   │       ├── analytics.py
│   │       ├── alerts.py
│   │       └── approvals.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── exceptions.py
│   │   └── logging.py
│   │
│   ├── harness/
│   │   ├── runtime/
│   │   ├── agents/
│   │   ├── context/
│   │   ├── tools/
│   │   ├── policies/
│   │   ├── execution/
│   │   ├── memory/
│   │   ├── approvals/
│   │   └── observability/
│   │
│   ├── domain/
│   │   ├── dashboards/
│   │   ├── devices/
│   │   ├── telemetry/
│   │   ├── analytics/
│   │   ├── anomalies/
│   │   ├── alerts/
│   │   └── workflows/
│   │
│   ├── infrastructure/
│   │   ├── database/
│   │   ├── mqtt/
│   │   ├── llm/
│   │   ├── storage/
│   │   └── integrations/
│   │
│   └── workers/
│
├── migrations/
├── tests/
├── requirements.txt
└── Dockerfile
```

## 5.3 Backend Design Rules

1. API routes hanya menangani request dan response.
2. Domain services menangani business logic.
3. Harness mengelola AI execution.
4. Tools menghubungkan agent dengan domain services.
5. Repository layer menangani persistence.
6. Infrastructure layer mengelola koneksi eksternal.
7. Agent tidak boleh mengakses database secara bebas.
8. Semua perubahan data harus melewati domain services.

---

# 6. ZORIVA AI HARNESS ARCHITECTURE

## 6.1 Core Components

AI Harness terdiri dari komponen berikut:

| Component | Responsibility |
|---|---|
| Agent Runtime | Menjalankan agent |
| Agent Registry | Mendaftarkan logical agents |
| Context Manager | Menyiapkan execution context |
| Tool Registry | Mendaftarkan tools |
| Policy Engine | Mengevaluasi permission |
| Execution Manager | Mengelola lifecycle |
| Approval Manager | Mengelola human approval |
| Memory Manager | Menyimpan context |
| Model Gateway | Menghubungkan LLM providers |
| Observability | Merekam execution traces |

## 6.2 Harness Architecture Diagram

```mermaid
flowchart TB
    REQUEST[User Instruction]
    CONTEXT[Context Manager]
    ROUTER[Agent Registry / Router]
    POLICY[Policy Engine]
    RUNTIME[Agent Runtime]
    MODEL[Model Gateway]
    TOOLS[Tool Registry]
    DOMAIN[Domain Services]
    APPROVAL[Approval Manager]
    OBS[Observability]
    RESULT[Final Response]

    REQUEST --> CONTEXT
    CONTEXT --> ROUTER
    ROUTER --> POLICY
    POLICY --> RUNTIME
    RUNTIME <--> MODEL
    RUNTIME --> TOOLS
    TOOLS --> DOMAIN
    DOMAIN --> TOOLS
    TOOLS --> RUNTIME
    RUNTIME --> APPROVAL
    APPROVAL --> RUNTIME
    RUNTIME --> RESULT

    RUNTIME --> OBS
    POLICY --> OBS
    TOOLS --> OBS
```

## 6.3 Agent Runtime

Agent Runtime bertanggung jawab mengelola proses:

1. Receive instruction.
2. Build context.
3. Select agent.
4. Invoke model.
5. Evaluate tool requests.
6. Execute authorized tools.
7. Process tool results.
8. Continue reasoning within limits.
9. Validate final output.
10. Return response.

Runtime harus memiliki batas:

- Maximum execution duration.
- Maximum tool calls.
- Maximum model iterations.
- Maximum token budget.
- Maximum retry count.

Semua batas harus configurable.

## 6.4 Agent Registry

Registry menyimpan metadata logical agents.

Contoh:

```python
AGENT_REGISTRY = {
    "dashboard_builder": {
        "enabled": True,
        "domain": "dashboard",
        "risk_level": "low"
    },
    "data_analyst": {
        "enabled": True,
        "domain": "analytics",
        "risk_level": "low"
    },
    "device_monitoring": {
        "enabled": True,
        "domain": "devices",
        "risk_level": "low"
    },
    "anomaly_detection": {
        "enabled": True,
        "domain": "anomaly",
        "risk_level": "low"
    },
    "insight_reporting": {
        "enabled": True,
        "domain": "reporting",
        "risk_level": "low"
    },
    "workflow": {
        "enabled": True,
        "domain": "workflow",
        "risk_level": "medium"
    }
}
```

Registry ini merupakan ilustrasi metadata awal. Implementasi produksi harus menggunakan typed definitions dan konfigurasi tervalidasi.

## 6.5 Model Gateway

Model Gateway menyediakan abstraksi provider.

```text
Agent Runtime
      |
      v
Model Gateway
      |
      +---- OpenAI
      |
      +---- Anthropic
      |
      +---- Ollama
```

Responsibilities:

- Provider configuration.
- Model selection.
- API credential management.
- Request formatting.
- Response normalization.
- Usage tracking.
- Provider error handling.

Pergantian provider harus dilakukan melalui konfigurasi tanpa perubahan domain logic.

## 6.6 Context Manager

Context Manager menyusun informasi yang diperlukan agent.

Context hierarchy:

```text
System Context
    |
    +-- User Context
    |
    +-- Workspace Context
    |
    +-- Dashboard Context
    |
    +-- Device Context
    |
    +-- Data Source Context
    |
    +-- Conversation Context
    |
    +-- Permission Context
```

Context harus diambil berdasarkan kebutuhan tugas, bukan mengirim seluruh database ke LLM.

---

# 7. AGENT ARCHITECTURE

## 7.1 Logical Agents

Enam logical agents menggunakan satu shared runtime.

| Agent | Main Domain | Primary Tools |
|---|---|---|
| Dashboard Builder | Dashboard | Dashboard tools |
| Data Analyst | Analytics | Telemetry analytics |
| Device Monitoring | Devices | Device tools |
| Anomaly Detection | Anomaly | Detection tools |
| Insight & Reporting | Reporting | Reporting tools |
| Workflow | Automation | Workflow tools |

## 7.2 Agent Interaction Model

```mermaid
flowchart TD
    USER[User]
    ROUTER[Agent Router]
    DB[Dashboard Builder]
    DA[Data Analyst]
    DM[Device Monitoring]
    AD[Anomaly Detection]
    IR[Insight & Reporting]
    WF[Workflow]

    USER --> ROUTER
    ROUTER --> DB
    ROUTER --> DA
    ROUTER --> DM
    ROUTER --> AD
    ROUTER --> IR
    ROUTER --> WF
```

Agent Router memilih logical agent berdasarkan intent, context, dan permission.

Agent tidak boleh memilih atau memanggil agent lain secara bebas tanpa melalui runtime orchestration.

## 7.3 Agent Isolation

Setiap agent harus memiliki:

- Defined responsibility.
- Allowed tools.
- Input schema.
- Output schema.
- Permission policy.
- Execution limit.
- Error handling.

## 7.4 Multi-Agent Evolution

Multi-agent collaboration tidak menjadi requirement awal MVP.

Arsitektur harus memungkinkan:

- Agent handoff.
- Subagent execution.
- Shared context.
- Result aggregation.
- Workflow orchestration.

Implementasi dilakukan setelah single-agent execution stabil.

---

# 8. TOOL EXECUTION ARCHITECTURE

## 8.1 Tool Design

Tools merupakan interface terkontrol antara AI Harness dan application services.

```text
AI Agent
   |
   v
Tool Registry
   |
   v
Policy Validation
   |
   v
Tool Executor
   |
   v
Domain Service
   |
   v
Repository
   |
   v
Database
```

Agent tidak memiliki akses langsung terhadap SQL execution atau arbitrary system commands.

## 8.2 Initial Tool Registry

| Tool | Domain | Permission |
|---|---|---|
| get_devices | Device | Read |
| get_device_status | Device | Read |
| get_telemetry | Telemetry | Read |
| analyze_sensor_data | Analytics | Read |
| detect_anomaly | Analytics | Read |
| generate_dashboard_config | Dashboard | Draft |
| validate_dashboard_config | Dashboard | Validate |
| save_dashboard | Dashboard | Approval |
| get_historical_data | Telemetry | Read |
| generate_report | Reporting | Generate |
| create_alert | Alerts | Approval |

## 8.3 Tool Contract

Setiap tool harus mempunyai kontrak:

```python
class ToolDefinition:
    name: str
    description: str
    input_schema: dict
    output_schema: dict
    permission: str
    risk_level: str
    timeout_seconds: int
```

Kontrak ini adalah spesifikasi konseptual. Implementasi sebaiknya menggunakan Pydantic models dan typed tool definitions.

## 8.4 Tool Execution Rules

1. Tool harus terdaftar.
2. Input harus divalidasi.
3. User permission harus diperiksa.
4. Workspace scope harus diperiksa.
5. Timeout harus diterapkan.
6. Output harus divalidasi.
7. Execution harus direkam.
8. Error harus ditangani secara terstruktur.

---

# 9. AGENT EXECUTION LIFECYCLE

## 9.1 Standard Execution Flow

```mermaid
sequenceDiagram
    participant U as User
    participant UI as Frontend
    participant API as FastAPI
    participant H as Harness
    participant L as LLM
    participant T as Tool
    participant D as Database

    U->>UI: Submit instruction
    UI->>API: POST /api/v1/ai/chat
    API->>H: Start execution
    H->>D: Load authorized context
    D-->>H: Context data
    H->>L: Send instruction + context
    L-->>H: Tool request
    H->>H: Validate policy
    H->>T: Execute authorized tool
    T->>D: Retrieve / process data
    D-->>T: Data
    T-->>H: Tool result
    H->>L: Return tool result
    L-->>H: Final structured response
    H-->>API: Execution result
    API-->>UI: Response
    UI-->>U: Display result
```

## 9.2 Execution States

```text
PENDING
  |
  v
CONTEXT_LOADING
  |
  v
RUNNING
  |
  +------> WAITING_APPROVAL
  |              |
  |              v
  |          APPROVED
  |              |
  +--------------+
  |
  +------> COMPLETED
  |
  +------> FAILED
  |
  +------> CANCELLED
  |
  +------> TIMED_OUT
```

## 9.3 Execution Persistence

Setiap execution harus memiliki:

- Execution ID.
- User ID.
- Workspace ID.
- Agent ID.
- Input instruction.
- Current state.
- Start timestamp.
- Completion timestamp.
- Tool execution references.
- Error details.
- Final response reference.

Sensitive prompts, tool payloads, dan data telemetry perlu memiliki kebijakan redaction dan retention.

## 9.4 Approval Lifecycle

Untuk tindakan yang membutuhkan persetujuan:

1. Agent mengusulkan action.
2. Harness memeriksa risk classification.
3. Approval Manager membuat approval record.
4. Execution memasuki WAITING_APPROVAL.
5. User melihat detail tindakan.
6. User memberikan keputusan.
7. Harness memverifikasi identitas dan permission approver.
8. Tool dijalankan hanya jika disetujui.
9. Hasil dan keputusan direkam.

Approval harus memiliki masa berlaku. Approval yang kedaluwarsa tidak boleh digunakan kembali.

---

# 10. IOT DATA ARCHITECTURE

## 10.1 Data Source Architecture

Sistem mendukung dua kategori sumber data.

**Live Data**

- MQTT.
- REST API.
- WebSocket.
- IoT devices.

**File and Simulated Data**

- CSV.
- Excel.
- Synthetic data.
- IoT simulator.

## 10.2 Data Ingestion Flow

```mermaid
flowchart TD
    MQTT[MQTT Broker]
    REST[REST API]
    FILE[CSV / Excel]
    SIM[IoT Simulator]

    ING[Data Ingestion]
    NORMAL[Data Normalization]
    VALID[Data Validation]
    STORE[(PostgreSQL)]
    QUERY[Telemetry Query Service]
    DASH[Dashboard]
    AI[AI Harness]

    MQTT --> ING
    REST --> ING
    FILE --> ING
    SIM --> ING

    ING --> NORMAL
    NORMAL --> VALID
    VALID --> STORE
    STORE --> QUERY
    QUERY --> DASH
    QUERY --> AI
```

## 10.3 Standard Telemetry Structure

Canonical telemetry structure:

```json
{
  "device_id": "SENSOR-001",
  "timestamp": "2026-12-02T10:00:00Z",
  "metrics": {
    "temperature": 28.5,
    "humidity": 72.0
  },
  "units": {
    "temperature": "celsius",
    "humidity": "percent"
  },
  "metadata": {
    "source": "mqtt",
    "quality": "valid"
  }
}
```

Schema harus mendukung:

- Device identification.
- Event timestamp.
- Metric values.
- Units.
- Source information.
- Data quality metadata.

## 10.4 Data Processing Rules

- Validate incoming payload.
- Normalize timestamps to UTC.
- Validate metric types.
- Handle duplicate messages.
- Detect missing readings.
- Preserve source metadata.
- Record ingestion errors.

## 10.5 Time-Series Strategy

MVP menggunakan PostgreSQL dengan indexed telemetry tables dan retention policy.

TimescaleDB dapat ditambahkan apabila volume telemetry atau kebutuhan time-series query membenarkannya.

Tidak wajib mengaktifkan TimescaleDB sejak awal.

---

# 11. DATABASE ARCHITECTURE

## 11.1 Database Technology

PostgreSQL menjadi primary database.

SQLAlchemy 2.x digunakan untuk data access dan Alembic untuk schema migrations.

## 11.2 Logical Database Domains

Database dibagi secara logis:

```text
PostgreSQL
│
├── Identity
│   ├── users
│   └── sessions
│
├── Workspace
│   └── workspaces
│
├── IoT
│   ├── devices
│   ├── data_sources
│   └── telemetry
│
├── Dashboard
│   ├── dashboards
│   └── dashboard_widgets
│
├── AI Harness
│   ├── agents
│   ├── conversations
│   ├── agent_executions
│   ├── tool_executions
│   └── memories
│
├── Workflow
│   ├── workflows
│   ├── alerts
│   └── approvals
│
└── Audit
    └── audit_logs
```

## 11.3 Database Design Principles

1. Semua business entities memiliki primary key.
2. Workspace-owned records memiliki workspace_id.
3. Foreign keys digunakan untuk menjaga integritas relasi.
4. Timestamp menggunakan UTC.
5. Telemetry menggunakan indexing berdasarkan device dan waktu.
6. JSONB digunakan untuk konfigurasi fleksibel.
7. Database migrations harus versioned.
8. Database credentials disimpan dalam environment secrets.
9. Query harus menggunakan parameterized execution.

## 11.4 Data Isolation

Setiap query terhadap workspace-owned data harus dibatasi berdasarkan workspace authorization.

Jangan hanya mengandalkan workspace_id dari request body.

Workspace identity harus berasal dari authenticated user context dan server-side authorization.

---

# 12. API ARCHITECTURE

## 12.1 API Standards

- REST API.
- JSON payload.
- Versioned endpoints.
- Bearer token authentication.
- Pydantic validation.
- Standard error responses.
- Pagination.
- Request correlation ID.

## 12.2 API Modules

```text
/api/v1/
│
├── auth/
├── workspaces/
├── dashboards/
├── devices/
├── data-sources/
├── telemetry/
├── analytics/
├── anomalies/
├── alerts/
├── workflows/
├── ai/
├── executions/
└── approvals/
```

## 12.3 AI API

### Submit AI Instruction

POST `/api/v1/ai/chat`

Example:

```json
{
  "workspace_id": "workspace-001",
  "message": "Create a temperature monitoring dashboard",
  "context": {
    "dashboard_id": null
  }
}
```

Server harus memverifikasi workspace berdasarkan identitas user. Field workspace_id tidak boleh dianggap sebagai bukti otorisasi.

### Response

```json
{
  "execution_id": "exec-001",
  "status": "completed",
  "agent": "dashboard_builder",
  "message": "Dashboard configuration generated",
  "result": {
    "dashboard_name": "Temperature Monitoring"
  }
}
```

### Get Execution

GET `/api/v1/ai/executions/{execution_id}`

### Approval

POST `/api/v1/ai/approvals/{approval_id}`

### Execution Streaming

GET `/api/v1/ai/executions/{execution_id}/stream`

Menggunakan Server-Sent Events (SSE) untuk progress updates.

SSE dipilih untuk MVP karena pola komunikasi utamanya adalah server-to-client progress. WebSocket tetap digunakan untuk kebutuhan realtime telemetry.

## 12.4 Standard Error Format

```json
{
  "error": {
    "code": "TOOL_EXECUTION_FAILED",
    "message": "The requested tool could not be executed",
    "request_id": "req-001"
  }
}
```

---

# 13. SECURITY ARCHITECTURE

## 13.1 Authentication

MVP harus menyediakan:

- Secure login.
- Password hashing.
- Token-based authentication.
- Session expiration.
- Logout.
- User identity verification.

## 13.2 Authorization

RBAC minimal:

| Role | Access |
|---|---|
| Owner | Full workspace management |
| Admin | Workspace administration |
| Editor | Dashboard and configuration editing |
| Viewer | Read-only |

Role harus diperiksa pada application service, bukan hanya frontend.

## 13.3 AI Tool Security

Setiap tool memiliki:

- Permission level.
- Risk classification.
- Input validation.
- Workspace scope.
- Execution timeout.
- Output validation.

Agent tidak boleh:

- Menjalankan arbitrary shell commands.
- Mengeksekusi arbitrary SQL.
- Mengakses file sistem secara bebas.
- Mengakses credentials.
- Mengubah perangkat fisik pada MVP.

## 13.4 Prompt Injection Protection

Controls:

1. Treat external data as untrusted input.
2. Separate system instructions from retrieved data.
3. Enforce tool allowlisting.
4. Validate tool arguments.
5. Verify authorization independently.
6. Prevent secrets from entering model context.
7. Limit external content access.
8. Log suspicious execution patterns.

Prompt instructions tidak boleh menjadi pengganti authorization logic.

## 13.5 Device Safety

MVP bersifat monitoring dan dashboard intelligence.

Tidak ada direct industrial control.

Setiap fitur future device control wajib melewati desain safety tersendiri, autentikasi, authorization, operational interlocks, dan human approval yang sesuai.

---

# 14. OBSERVABILITY ARCHITECTURE

## 14.1 Logging

Gunakan structured logging.

Log categories:

- Application logs.
- API logs.
- Agent execution logs.
- Tool execution logs.
- Security logs.
- Database errors.
- MQTT ingestion errors.

## 14.2 Agent Tracing

Trace harus menghubungkan:

```text
Request ID
   |
   v
Execution ID
   |
   v
Agent ID
   |
   v
Model Request
   |
   v
Tool Calls
   |
   v
Domain Operations
   |
   v
Final Result
```

## 14.3 Metrics

Monitoring metrics:

- Total executions.
- Successful executions.
- Failed executions.
- Average execution duration.
- Tool invocation counts.
- Tool error rates.
- LLM token usage.
- API latency.
- MQTT ingestion rate.
- Database query latency.

OpenTelemetry dapat ditambahkan untuk distributed tracing ketika kebutuhan sistem meningkat.

---

# 15. DEPLOYMENT ARCHITECTURE

## 15.1 Initial Deployment

MVP menggunakan Docker Compose.

Services:

| Service | Responsibility |
|---|---|
| frontend | Next.js |
| backend | FastAPI |
| database | PostgreSQL |
| mqtt | Mosquitto |
| reverse-proxy | Nginx or Caddy |

Redis tidak wajib untuk deployment awal.

## 15.2 Deployment Diagram

```mermaid
flowchart TB
    INTERNET[User Browser]
    PROXY[Reverse Proxy]

    FRONT[Next.js Container]
    API[FastAPI Container]
    DB[(PostgreSQL Container)]
    MQTT[Mosquitto Container]
    LLM[External LLM Provider]

    INTERNET --> PROXY
    PROXY --> FRONT
    PROXY --> API

    API --> DB
    API --> MQTT
    API --> LLM
```

## 15.3 Development Environment

Target:

- Windows development machine.
- Python virtual environment or Docker.
- Node.js.
- Docker Desktop.
- Git.
- GitHub repository.

Recommended local workflow:

```text
Developer Machine
       |
       v
Git Repository
       |
       v
Docker Compose
       |
       +-- Frontend
       +-- Backend
       +-- PostgreSQL
       +-- MQTT
```

## 15.4 Production Environment

Initial target:

- Ubuntu 24.04 LTS.
- Docker Engine.
- Docker Compose.
- Reverse proxy.
- TLS.
- Firewall.
- Automated backup.
- Environment-based secrets.

The VPS must be sized according to concurrent users, telemetry ingestion volume, and AI execution workload.

LLM inference can initially be external, avoiding the need to host a large language model locally.

---

# 16. PERFORMANCE & SCALABILITY

## 16.1 Performance Strategy

- Database indexing.
- Efficient telemetry aggregation.
- Async I/O.
- Pagination.
- Caching where beneficial.
- Bounded AI execution.
- LLM token limits.
- Request timeouts.

## 16.2 Scalability Strategy

MVP:

Single application deployment.

Future:

```text
Load Balancer
      |
      +---- Frontend Instance
      |
      +---- API Instance 1
      |
      +---- API Instance 2
                 |
                 v
           PostgreSQL
                 |
                 v
          Agent Workers
                 |
                 v
            MQTT Broker
```

Long-running AI jobs and telemetry processing can later move into dedicated worker processes.

## 16.3 Background Execution

For MVP:

- Short AI tasks can run through bounded asynchronous execution.
- Long-running jobs should use a persisted execution record and background worker.
- Progress must be queryable independently from the HTTP request.
- Process restart behavior must be defined.

A durable job queue is a future enhancement if the workload requires it.

---

# 17. ERROR HANDLING & RESILIENCE

## 17.1 Error Categories

| Error | Handling |
|---|---|
| LLM timeout | Bounded retry |
| Provider unavailable | Return controlled error |
| Invalid tool input | Reject execution |
| Tool failure | Record structured error |
| Database unavailable | Fail safely |
| MQTT disconnected | Reconnect with backoff |
| Invalid telemetry | Reject or quarantine |
| Agent loop exceeded | Stop execution |
| Unauthorized action | Reject and audit |

## 17.2 Retry Strategy

Retries must:

- Have a maximum count.
- Use exponential backoff where appropriate.
- Avoid duplicate side effects.
- Distinguish transient errors from permanent errors.
- Be logged.

Side-effecting tools must implement idempotency controls.

## 17.3 Graceful Degradation

If the LLM provider is unavailable:

- Manual dashboard builder remains available.
- Device management remains available.
- Telemetry visualization remains available.
- Deterministic analytics remain available.
- AI features show an appropriate unavailable status.

The platform must not depend on continuous LLM availability for its core IoT monitoring functions.

---

# 18. TESTING ARCHITECTURE

## 18.1 Testing Layers

| Test Type | Scope |
|---|---|
| Unit Tests | Domain services, tools, policies |
| Integration Tests | Database, MQTT, LLM adapters |
| API Tests | REST endpoints |
| Agent Tests | Tool selection and structured output |
| Security Tests | Authorization and workspace isolation |
| UI Tests | Dashboard builder interactions |
| E2E Tests | Complete user workflows |
| Load Tests | Telemetry and concurrent executions |

## 18.2 AI Evaluation

AI evaluation must include:

- Dashboard schema correctness.
- Correct tool selection.
- Tool argument accuracy.
- Evidence-grounded analytics.
- Policy compliance.
- Hallucination checks.
- Execution termination.
- Approval enforcement.

AI quality should be measured using a repeatable evaluation dataset, not only manual demonstrations.

## 18.3 Minimum Acceptance Tests

1. Generate a dashboard from natural language.
2. Validate dashboard JSON.
3. Retrieve device telemetry.
4. Analyze historical sensor readings.
5. Detect threshold anomalies.
6. Reject unauthorized tool execution.
7. Record execution history.
8. Enforce approval before protected actions.
9. Continue manual monitoring when LLM is unavailable.

---

# 19. DEVELOPMENT ENVIRONMENT & CONFIGURATION

## 19.1 Environment Variables

Example `.env.example`:

```env
APP_ENV=development
APP_NAME=ZORIVA IoT AI Harness

DATABASE_URL=postgresql+asyncpg://user:password@db:5432/zoriva_iot

LLM_PROVIDER=openai
LLM_MODEL=
OPENAI_API_KEY=

MQTT_HOST=mqtt
MQTT_PORT=1883
MQTT_USERNAME=
MQTT_PASSWORD=

JWT_SECRET=
CORS_ORIGINS=http://localhost:3000

MAX_AGENT_ITERATIONS=8
MAX_TOOL_CALLS=10
AGENT_TIMEOUT_SECONDS=120
```

All secrets must be generated securely and supplied through environment configuration.

The `.env` file must never be committed to Git.

## 19.2 Local Development Commands

Frontend:

```bash
cd frontend
npm install
npm run dev
```

Backend:

```bash
cd backend
python -m venv .venv

# Windows
.venv\Scripts\activate

pip install -r requirements.txt
uvicorn app.main:app --reload
```

Infrastructure:

```bash
docker compose up -d
```

Database migrations:

```bash
alembic upgrade head
```

Tests:

```bash
pytest
```

---

# 20. ARCHITECTURAL DECISION RECORDS

## ADR-001 — Modular Monolith

Decision: Use modular monolith for MVP.

Reason:

Reduce deployment and maintenance complexity.

Consequence:

Modules must maintain strict boundaries to avoid becoming tightly coupled.

## ADR-002 — Pydantic AI

Decision: Use Pydantic AI as the initial agent framework.

Reason:

Typed tools, structured outputs, model integration, and Python compatibility.

Consequence:

ZORIVA must retain its own runtime abstractions and domain interfaces to prevent framework lock-in.

## ADR-003 — PostgreSQL

Decision: PostgreSQL as the primary database.

Reason:

Relational data, JSONB configuration, and telemetry storage in one initial platform.

Consequence:

High-volume time-series optimization may require TimescaleDB or a dedicated data platform later.

## ADR-004 — External LLM Provider

Decision: Use external LLM APIs initially.

Reason:

Reduce infrastructure and model hosting requirements.

Consequence:

LLM provider costs and external service availability must be managed.

## ADR-005 — Human-in-the-Loop

Decision: Require user approval for protected operations.

Reason:

Prevent unintended changes and uncontrolled AI execution.

Consequence:

Approval records and execution state transitions are mandatory.

## ADR-006 — MQTT

Decision: Use MQTT for IoT messaging.

Reason:

Suitable lightweight publish-subscribe communication for IoT devices.

Consequence:

Broker authentication, topic authorization, and message validation are mandatory.

## ADR-007 — SSE for Agent Progress

Decision: Use SSE for AI execution progress in MVP.

Reason:

Simpler server-to-client progress streaming.

Consequence:

WebSocket remains available for bidirectional realtime telemetry interactions.

---

# 21. IMPLEMENTATION DEPENDENCY MAP

Implementation order:

```mermaid
flowchart TD
    A[Project Foundation]
    B[Database Foundation]
    C[FastAPI Foundation]
    D[LLM Provider Gateway]
    E[AI Harness Runtime]
    F[Tool Registry]
    G[Policy Engine]
    H[Device Registry]
    I[Telemetry Ingestion]
    J[Dashboard Builder]
    K[Dashboard Agent]
    L[Analytics Tools]
    M[Anomaly Detection]
    N[Approval & Workflow]
    O[Production Deployment]

    A --> B
    A --> C
    C --> D
    D --> E
    E --> F
    F --> G
    B --> H
    H --> I
    I --> L
    C --> J
    G --> K
    J --> K
    L --> M
    K --> N
    M --> N
    N --> O
```

The diagram describes implementation dependencies, not a requirement that every feature must be completed before parallel development can begin.

---

# 22. FINAL ARCHITECTURE SUMMARY

| Layer | Final Technology |
|---|---|
| Frontend | Next.js + TypeScript |
| UI | Tailwind CSS + shadcn/ui |
| Dashboard | Apache ECharts |
| Drag & Drop | dnd-kit |
| Backend | Python + FastAPI |
| Agent Framework | Pydantic AI |
| Custom Harness | ZORIVA Runtime |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migration | Alembic |
| IoT Protocol | MQTT |
| MQTT Broker | Mosquitto |
| Realtime | SSE + WebSocket |
| Cache | Optional Redis |
| Deployment | Docker Compose |
| OS | Ubuntu 24.04 LTS |

# 23. ARCHITECTURE APPROVAL

This document defines the technical architecture baseline for ZORIVA IoT AI Harness v1.0.

The architecture is designed to support the initial MVP while preserving extensibility for future ZORIVA AI products.

Approval establishes the technical direction for subsequent design and implementation.

**End of Document 02.**

---

**ZORIVA**

*Intelligence for a Better Tomorrow.*