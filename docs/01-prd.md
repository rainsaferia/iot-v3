# DOCUMENT 01 — PRODUCT REQUIREMENTS DOCUMENT (PRD)


# ZORIVA IoT AI Harness


Product: IoT Dashboard BuilderModule: AI HarnessDocument ID: ZORIVA-IOT-AIH-PRD-001Version: 1.0Status: Draft for ApprovalDocument Type: Product Requirements DocumentPrepared for: ZORIVAProduct Category: AI-Powered IoT Dashboard & Intelligence Platform

# 1. EXECUTIVE SUMMARY


## 1.1 Product Overview


ZORIVA IoT AI Harness adalah lapisan kecerdasan dan eksekusi AI yang terintegrasi dengan IoT Dashboard Builder.

Sistem memungkinkan pengguna berinteraksi dengan data IoT menggunakan bahasa natural, membangun dashboard secara otomatis, melakukan analisis telemetry, mendeteksi anomali, serta menjalankan workflow berbasis kondisi data.

AI Harness berfungsi sebagai penghubung antara Large Language Models (LLMs), data IoT, application tools, dan workflow execution.

Sistem tidak hanya menghasilkan jawaban berbasis teks, tetapi dapat melakukan pekerjaan melalui tools yang telah didefinisikan, dibatasi, dan diawasi.

## 1.2 Product Vision


“Make IoT Data Intelligent, Actionable, and Accessible.”

Mewujudkan platform IoT yang memungkinkan siapa pun membangun dashboard, memahami data perangkat, dan mengambil keputusan melalui bantuan AI.

## 1.3 Product Mission

- Menyederhanakan pembuatan dashboard IoT.
- Mengubah data telemetry menjadi informasi yang mudah dipahami.
- Mengotomatisasi proses analisis data.
- Mengidentifikasi anomali dan potensi masalah perangkat.
- Menyediakan AI Agent yang dapat menjalankan tugas berdasarkan instruksi pengguna.
- Membangun fondasi AI Harness yang dapat dikembangkan menjadi reusable runtime untuk ekosistem ZORIVA.

## 1.4 Product Positioning


ZORIVA IoT Dashboard Builder bukan sekadar dashboard visualization tool.

Produk ini menggabungkan:
- Visual Dashboard Builder.
- IoT Data Management.
- AI Agent Runtime.
- Automated Data Analysis.
- Intelligent Monitoring.
- Workflow Automation.

# 2. PRODUCT CONTEXT


## 2.1 Existing Product Decisions


Keputusan produk yang telah ditetapkan:

| Parameter | Keputusan |
| --- | --- |
| Product Model | B |
| Target Domain | General |
| Data Sources | Both |
| Deployment | Standalone |
| Dashboard Builder | Drag & Drop |
| AI Architecture | Shared AI Harness |
| Product Approach | Modular |
| Initial AI Runtime | Custom Runtime + Pydantic AI |


Catatan: keputusan Model B, domain general, dan standalone tetap menjadi baseline. AI Harness ditambahkan tanpa mengubah karakteristik utama produk.

## 2.2 Target Market


Platform ditujukan untuk:
- Industrial IoT.
- Smart Building.
- Smart Agriculture.
- Energy Monitoring.
- Environmental Monitoring.
- Manufacturing.
- Water Management.
- Equipment Monitoring.
- General IoT Applications.

## 2.3 Target Users


| User | Kebutuhan |
| --- | --- |
| Individual Developer | Membuat dashboard IoT dengan cepat |
| IoT Engineer | Mengintegrasikan perangkat dan telemetry |
| Data Analyst | Menganalisis data sensor |
| Operations Engineer | Memantau kondisi operasional |
| Business Owner | Memahami performa operasional |
| System Integrator | Membangun solusi IoT untuk pelanggan |


# 3. PROBLEM STATEMENT


## 3.1 Existing Problems


Pengembangan dan pengoperasian dashboard IoT menghadapi beberapa kendala.

Problem 1 — Dashboard Development Complexity

Pengguna perlu memahami struktur widget, query data, konfigurasi chart, dan dashboard layout.

Problem 2 — Data Interpretation

Data telemetry sering kali hanya ditampilkan sebagai angka dan grafik tanpa penjelasan yang mudah dipahami.

Problem 3 — Manual Monitoring

Pengguna harus terus memantau dashboard untuk mengetahui kondisi perangkat.

Problem 4 — Anomaly Identification

Perubahan pola sensor tidak selalu mudah dikenali secara manual.

Problem 5 — Fragmented Data Sources

Data dapat berasal dari MQTT, REST API, CSV, Excel, dan simulator dengan format berbeda.

Problem 6 — Limited Automation

Dashboard konvensional hanya menampilkan data dan belum mampu menjalankan workflow berdasarkan kondisi operasional.

## 3.2 Proposed Solution


Mengembangkan AI Harness yang mampu:
- Memahami instruksi pengguna.
- Mengidentifikasi kebutuhan data.
- Memilih tools yang sesuai.
- Menjalankan proses analisis.
- Memverifikasi hasil.
- Menghasilkan dashboard atau insight.
- Meminta persetujuan sebelum melakukan tindakan tertentu.

# 4. PRODUCT OBJECTIVES


## 4.1 Primary Objectives


| ID | Objective |
| --- | --- |
| OBJ-01 | Membangun reusable AI Harness |
| OBJ-02 | Mendukung natural language dashboard generation |
| OBJ-03 | Menyediakan AI-powered telemetry analytics |
| OBJ-04 | Mengimplementasikan intelligent monitoring |
| OBJ-05 | Mendukung anomaly detection |
| OBJ-06 | Mengintegrasikan berbagai sumber data IoT |
| OBJ-07 | Menyediakan controlled workflow execution |


## 4.2 Success Metrics


Target awal berikut merupakan sasaran produk yang perlu divalidasi melalui pengujian MVP.

| Metric | Target |
| --- | --- |
| Dashboard generation success | ≥ 90% |
| Valid tool execution | ≥ 95% |
| Correct structured output | ≥ 95% |
| Dashboard generation time | ≤ 30 detik |
| API availability target | ≥ 99% |
| Unauthorized tool execution | 0 |
| AI-generated dashboard configuration validation | 100% |


Target akurasi anomaly detection akan ditentukan berdasarkan dataset dan jenis sensor, bukan menggunakan satu angka universal.

# 5. PRODUCT SCOPE


## 5.1 In Scope — MVP


### A. AI Harness Core

- LLM provider integration.
- Agent runtime.
- Agent execution loop.
- Context management.
- Tool registry.
- Tool invocation.
- Permission management.
- Execution logging.
- Basic memory.
- Structured output validation.
- Human approval mechanism.

### B. AI Dashboard Builder

- Natural language dashboard creation.
- Widget recommendation.
- Chart selection.
- Dashboard configuration generation.
- Dashboard modification through AI.
- Dashboard configuration validation.
- Save and preview functionality.

### C. IoT Data Intelligence

- Telemetry data retrieval.
- Sensor trend analysis.
- Statistical summaries.
- Historical comparison.
- Threshold-based anomaly detection.
- AI-generated data explanation.

### D. Device Intelligence

- Device status inquiry.
- Sensor information retrieval.
- Device grouping.
- Basic device health monitoring.

### E. Reporting

- AI-generated summaries.
- Monitoring reports.
- Anomaly reports.
- Dashboard insight summaries.

## 5.2 Out of Scope — MVP


Fitur berikut tidak menjadi prioritas pada tahap pertama:
- Fully autonomous industrial control.
- Direct PLC control.
- Autonomous equipment shutdown.
- Complex multi-agent collaboration.
- Advanced predictive maintenance model training.
- Enterprise multi-region deployment.
- Custom foundation model training.
- Full digital twin simulation.
- Autonomous firmware deployment.

Fitur tersebut dapat dipertimbangkan setelah MVP stabil.

# 6. SYSTEM ARCHITECTURE OVERVIEW


## 6.1 High-Level Architecture


USERS                      |                      v          +-------------------------+          |   IoT Dashboard Builder |          |       Next.js UI        |          +-------------------------+                      |                      v          +-------------------------+          |       FastAPI           |          |      API Gateway        |          +-------------------------+                      |                      v          +-------------------------+          |    ZORIVA AI HARNESS    |          |                         |          |   Agent Runtime         |          |   Context Manager       |          |   Tool Registry         |          |   Policy Engine         |          |   Execution Manager     |          |   Approval Manager      |          |   Memory Manager        |          |   Observability         |          +-------------------------+                      |             +--------+--------+             |                 |             v                 v       +-----------+     +-----------+       | LLM Layer |     | IoT Tools |       +-----------+     +-----------+                              |                              v                  +----------------------+                  | IoT Data Intelligence|                  +----------------------+                              |                              v                  +----------------------+                  | PostgreSQL / MQTT   |                  | REST / CSV / Excel  |                  +----------------------+

## 6.2 Technology Stack


| Layer | Technology |
| --- | --- |
| Frontend | Next.js + TypeScript |
| UI Framework | Tailwind CSS |
| UI Components | shadcn/ui |
| Dashboard Charts | Apache ECharts |
| Drag & Drop | dnd-kit |
| Backend | Python |
| API Framework | FastAPI |
| AI Framework | Pydantic AI |
| LLM Provider | OpenAI / Anthropic / Ollama |
| Database | PostgreSQL |
| Time-Series | PostgreSQL + optional TimescaleDB |
| Messaging | MQTT |
| Realtime | WebSocket |
| Cache | Redis (optional) |
| Deployment | Docker Compose |
| Operating System | Ubuntu 24.04 LTS |


## 6.3 Architectural Principles

- Modular architecture.
- Provider-independent LLM integration.
- Domain-independent AI runtime.
- Deterministic business logic.
- Strict tool permission.
- Structured data exchange.
- Human-in-the-loop for sensitive actions.
- Observable agent execution.
- Reusable components.
- Security by design.

# 7. AI HARNESS FUNCTIONAL REQUIREMENTS


## 7.1 Agent Runtime


Requirement ID: FR-AH-001

The system must provide a centralized runtime to execute AI agents.

Capabilities:
- Receive user instructions.
- Build execution context.
- Select appropriate agent.
- Invoke LLM.
- Process tool calls.
- Validate tool outputs.
- Manage execution steps.
- Return final responses.

Acceptance Criteria:
- Runtime can execute a single agent.
- Agent can invoke registered tools.
- Runtime records execution steps.
- Runtime has configurable maximum execution limits.
- Failed executions produce structured errors.

## 7.2 Context Manager


Requirement ID: FR-AH-002

The system must manage context supplied to AI agents.

Context components:
- User context.
- Workspace context.
- Dashboard context.
- Device context.
- Data source context.
- Conversation context.
- Permission context.

Acceptance Criteria:
- Agent receives only authorized context.
- Context is scoped to the relevant workspace.
- Context size is controlled.
- Sensitive information is not exposed unnecessarily.

## 7.3 Tool Registry


Requirement ID: FR-AH-003

The system must provide centralized registration and discovery of tools.

Each tool must define:
- Tool name.
- Description.
- Input schema.
- Output schema.
- Permission requirement.
- Execution timeout.
- Risk classification.
- Validation rules.

Initial tools:

| Tool ID | Tool |
| --- | --- |
| TOOL-001 | get_devices |
| TOOL-002 | get_device_status |
| TOOL-003 | get_telemetry |
| TOOL-004 | analyze_sensor_data |
| TOOL-005 | detect_anomaly |
| TOOL-006 | generate_dashboard_config |
| TOOL-007 | update_dashboard_config |
| TOOL-008 | get_historical_data |
| TOOL-009 | generate_report |
| TOOL-010 | create_alert |


Acceptance Criteria:
- Tools are registered centrally.
- Only registered tools can be invoked.
- Input parameters are validated.
- Tool execution is logged.
- Unauthorized execution is rejected.

## 7.4 Policy & Permission Engine


Requirement ID: FR-AH-004

The system must control what each agent can access and execute.

Permission levels:

| Level | Permission |
| --- | --- |
| L0 | Read-only |
| L1 | Generate recommendations |
| L2 | Modify draft configurations |
| L3 | Execute approved actions |
| L4 | Administrative configuration |


MVP policy:
- Data retrieval: allowed according to user permissions.
- Dashboard generation: allowed.
- Dashboard modification: requires validation and user confirmation before saving.
- Alert creation: requires user authorization.
- Device control: disabled by default.

## 7.5 Execution Manager


Requirement ID: FR-AH-005

The system must manage the lifecycle of agent execution.

Execution states:

PENDING   |   vRUNNING   |   +------> WAITING_APPROVAL   |              |   |              v   |          APPROVED   |              |   v              vCOMPLETED <-------+   |   +------> FAILED   |   +------> CANCELLED

Requirements:
- Execution ID generation.
- Execution status tracking.
- Timeout management.
- Retry policy.
- Cancellation support.
- Error handling.
- Execution history.

## 7.6 Memory Manager


Requirement ID: FR-AH-006

The system must support controlled memory management.

Memory categories:
- Session Memory.
- Workspace Memory.
- User Preferences.
- Dashboard Metadata.
- Device Metadata.

MVP:
- Session conversation history.
- Workspace dashboard context.
- Relevant device metadata.

Long-term semantic memory and vector search are optional future enhancements.

## 7.7 Observability


Requirement ID: FR-AH-007

The system must record agent activities.

Information to record:
- Execution ID.
- User ID.
- Workspace ID.
- Agent name.
- Model provider.
- Tool calls.
- Execution duration.
- Token usage, when available.
- Errors.
- Approval status.
- Final execution status.

Sensitive payloads and credentials must not be recorded in plaintext.

# 8. AI AGENT SPECIFICATION


The MVP defines six logical agents.

## 8.1 Dashboard Builder Agent


Agent ID: AGENT-001

Purpose:

Create and modify IoT dashboards using natural language instructions.

Example:

“Create a dashboard for monitoring water treatment with flow rate, pressure, temperature, and water level.”

Capabilities:
- Understand dashboard requirements.
- Identify required devices and metrics.
- Recommend widgets.
- Generate dashboard JSON.
- Validate widget configuration.
- Preview dashboard.
- Modify existing dashboard.

Output:

Structured Dashboard Configuration.

## 8.2 Data Analyst Agent


Agent ID: AGENT-002

Purpose:

Analyze IoT telemetry and generate useful insights.

Capabilities:
- Calculate averages.
- Identify minimum and maximum values.
- Calculate trends.
- Compare historical periods.
- Identify abnormal changes.
- Generate explanations.

Example:

“Analyze the last 24 hours of temperature readings and compare them with the previous day.”

## 8.3 Device Monitoring Agent


Agent ID: AGENT-003

Purpose:

Monitor connected device information and status.

Capabilities:
- Retrieve device status.
- Identify offline devices.
- Monitor telemetry availability.
- Summarize device health.
- Identify missing data.

## 8.4 Anomaly Detection Agent


Agent ID: AGENT-004

Purpose:

Identify abnormal sensor readings.

MVP detection methods:
- Static threshold.
- Statistical threshold.
- Rolling average.
- Standard deviation.
- Rate-of-change detection.

AI is responsible for explaining findings, while detection calculations are executed by deterministic algorithms.

## 8.5 Insight & Reporting Agent


Agent ID: AGENT-005

Purpose:

Generate operational summaries and reports.

Capabilities:
- Daily monitoring summary.
- Weekly performance report.
- Sensor trend report.
- Anomaly summary.
- Device health summary.

## 8.6 Workflow Agent


Agent ID: AGENT-006

Purpose:

Coordinate approved workflows based on telemetry events.

MVP capabilities:
- Create notification workflows.
- Define threshold conditions.
- Trigger authorized alerts.
- Generate incident summaries.
- Request human approval.

Direct equipment control is excluded from the MVP.

# 9. AI DASHBOARD BUILDER REQUIREMENTS


## 9.1 Natural Language Interface


Users must be able to describe dashboard requirements using ordinary language.

Example:

“Build an energy monitoring dashboard with total consumption, voltage, current, power factor, and daily energy trends.”

## 9.2 Dashboard Configuration Schema


AI must produce structured dashboard configurations.

Example:

{  "dashboard_name": "Energy Monitoring",  "layout": {    "columns": 12  },  "widgets": [    {      "type": "metric",      "title": "Total Energy",      "data_source": "energy_meter_01",      "metric": "energy_kwh"    },    {      "type": "line_chart",      "title": "Daily Consumption",      "data_source": "energy_meter_01",      "metric": "energy_kwh",      "aggregation": "daily"    }  ]}

This example is illustrative. The final schema must be formally defined in the technical design document.

## 9.3 Supported Widgets


MVP widget library:
- Metric Card.
- Line Chart.
- Area Chart.
- Bar Chart.
- Pie Chart.
- Gauge.
- Data Table.
- Status Indicator.
- Historical Trend.
- Device List.

## 9.4 Dashboard Validation


The system must validate:
- Widget type.
- Data source availability.
- Metric existence.
- Chart configuration.
- Layout configuration.
- User permissions.

Invalid configurations must not be published.

## 9.5 User Confirmation


Workflow:
- User submits instruction.
- AI generates configuration.
- System validates configuration.
- User previews dashboard.
- User approves.
- Dashboard is saved.

AI must never silently overwrite an existing dashboard.

# 10. IOT DATA INTELLIGENCE REQUIREMENTS


## 10.1 Data Source Integration


Supported sources:

| Source | MVP |
| --- | --- |
| MQTT | Yes |
| REST API | Yes |
| CSV | Yes |
| Excel | Yes |
| Simulator | Yes |
| WebSocket | Realtime delivery |
| PLC Direct Integration | No |


## 10.2 Data Normalization


All incoming data should be transformed into a standardized telemetry format.

Example:

{  "device_id": "SENSOR-001",  "timestamp": "2026-12-02T10:00:00Z",  "metrics": {    "temperature": 28.5,    "humidity": 72.0,    "pressure": 101.2  },  "unit": {    "temperature": "celsius",    "humidity": "percent",    "pressure": "kpa"  }}

The production schema must support metric-level units, timestamps, source metadata, and data validation.

## 10.3 Telemetry Analytics


Required operations:
- Aggregation.
- Filtering.
- Time range selection.
- Historical comparison.
- Trend calculation.
- Missing data detection.
- Basic anomaly detection.

## 10.4 Data Integrity


The system must handle:
- Invalid payloads.
- Duplicate records.
- Missing timestamps.
- Out-of-order telemetry.
- Unsupported metric types.
- Unit inconsistencies.

# 11. USER EXPERIENCE REQUIREMENTS


## 11.1 Main Application Modules


The platform should provide:
- Main Dashboard.
- Dashboard Builder.
- AI Assistant.
- Device Management.
- Data Sources.
- Telemetry Explorer.
- Analytics & Insights.
- Alerts & Workflows.
- AI Execution History.
- Settings.

## 11.2 AI Assistant Interface


The AI Assistant should support:
- Natural language input.
- Suggested prompts.
- Tool execution status.
- Progress indicators.
- Structured results.
- Charts and data previews.
- Approval requests.
- Execution history.

## 11.3 Example Interaction


User:

“Show me all sensors with unusual temperature readings today.”

AI:

“I found three sensors with temperature readings outside their configured thresholds.”

The result should include:
- Device identification.
- Latest readings.
- Configured threshold.
- Time of anomaly.
- Historical comparison.
- Suggested investigation.

The result must include supporting telemetry evidence.

# 12. SECURITY & GOVERNANCE


## 12.1 Authentication


MVP authentication requirements:
- User login.
- Session management.
- Password protection.
- Role-based access control.
- Workspace isolation.

## 12.2 AI Security


Requirements:
- Tool allowlisting.
- Input validation.
- Output validation.
- Prompt injection resistance.
- Workspace-scoped data access.
- Secret management.
- Execution timeout.
- Rate limiting.
- Audit logging.

## 12.3 Human-in-the-Loop


User approval is required for:
- Saving AI-generated dashboard changes.
- Modifying existing configurations.
- Creating externally delivered alerts.
- Executing potentially impactful workflows.

## 12.4 Data Privacy

- LLM provider credentials must be protected.
- Sensitive data must be minimized before model transmission.
- User data must be isolated by workspace.
- Provider-specific data handling must be documented.
- Logs must avoid unnecessary sensitive information.

# 13. NON-FUNCTIONAL REQUIREMENTS


| ID | Requirement | Target |
| --- | --- | --- |
| NFR-001 | API response | p95 ≤ 500 ms for simple non-AI requests |
| NFR-002 | Dashboard rendering | p95 ≤ 3 seconds under agreed test load |
| NFR-003 | AI dashboard generation | ≤ 30 seconds target |
| NFR-004 | Tool execution | Configurable timeout |
| NFR-005 | Availability | 99% initial target |
| NFR-006 | Security | Workspace isolation |
| NFR-007 | Scalability | Modular horizontal scaling |
| NFR-008 | Reliability | Structured errors and retry policies |
| NFR-009 | Maintainability | Modular codebase |
| NFR-010 | Observability | Execution tracing and audit logs |


All performance targets must be validated against a defined workload and deployment configuration.

# 14. DATA MODEL — HIGH-LEVEL ENTITIES


Initial logical entities:

| Entity | Description |
| --- | --- |
| users | User accounts |
| workspaces | User workspaces |
| devices | Registered IoT devices |
| data_sources | External data connections |
| telemetry | Sensor measurements |
| dashboards | Dashboard definitions |
| dashboard_widgets | Dashboard widget configurations |
| agents | Agent definitions |
| agent_executions | Agent execution records |
| tool_registry | Registered tools |
| tool_executions | Tool execution records |
| conversations | Conversation sessions |
| memories | Stored contextual information |
| alerts | Alert configurations |
| workflows | Workflow definitions |
| approvals | Human approval records |
| audit_logs | Security and activity records |


Detailed ERD and database constraints will be defined in the Technical Architecture and Data Architecture documents.

# 15. API REQUIREMENTS


Initial API groups:

| Method | Endpoint | Description |
| --- | --- | --- |
| POST | /api/v1/ai/chat | Submit AI instruction |
| GET | /api/v1/ai/executions | List executions |
| GET | /api/v1/ai/executions/{id} | Execution details |
| POST | /api/v1/ai/approvals/{id} | Submit approval decision |
| GET | /api/v1/devices | Retrieve devices |
| GET | /api/v1/telemetry | Retrieve telemetry |
| POST | /api/v1/dashboards | Create dashboard |
| GET | /api/v1/dashboards | List dashboards |
| PATCH | /api/v1/dashboards/{id} | Update dashboard |
| POST | /api/v1/analytics/anomaly | Run anomaly analysis |
| GET | /api/v1/analytics/insights | Retrieve insights |


These endpoints are initial proposals, not final API contracts.

All endpoints must enforce authentication and workspace authorization.

# 16. MVP ACCEPTANCE CRITERIA


The MVP will be considered functionally complete when the following scenarios pass.

### Scenario 1 — AI Dashboard Generation


Given a user has registered IoT devices,

When the user requests a dashboard through natural language,

Then the AI generates a valid dashboard configuration that can be previewed and approved.

### Scenario 2 — Telemetry Analysis


Given telemetry data is available,

When the user requests an analysis,

Then the AI retrieves the appropriate data, executes analytical tools, and returns evidence-backed results.

### Scenario 3 — Anomaly Detection


Given sensor thresholds are configured,

When telemetry exceeds the configured threshold,

Then the system detects the anomaly and provides its relevant details.

### Scenario 4 — Device Monitoring


Given multiple IoT devices are registered,

When the user requests device status,

Then the system retrieves and summarizes the authorized device information.

### Scenario 5 — Tool Security


Given an agent attempts to invoke an unauthorized tool,

When the policy engine evaluates the request,

Then execution is rejected and recorded.

### Scenario 6 — Approval Workflow


Given an AI agent proposes an action requiring approval,

When the action is submitted,

Then the system waits for an authorized human decision before execution.

### Scenario 7 — Execution Traceability


Given an AI execution has completed,

When an administrator views execution history,

Then the system provides its status, tool calls, duration, and relevant audit information.

# 17. IMPLEMENTATION PHASES


## Phase 1 — AI Harness Foundation


Deliverables:
- FastAPI foundation.
- LLM provider abstraction.
- Pydantic AI integration.
- Agent runtime.
- Context manager.
- Tool registry.
- Policy engine.
- Execution manager.
- Basic memory.
- Execution logging.

## Phase 2 — IoT Data Foundation


Deliverables:
- Device registry.
- Telemetry ingestion.
- MQTT integration.
- REST integration.
- CSV/Excel import.
- Data normalization.
- IoT simulator.

## Phase 3 — AI Dashboard Builder


Deliverables:
- Natural language interface.
- Dashboard generation.
- Widget configuration schema.
- Widget validation.
- Preview and approval.
- Dashboard persistence.

## Phase 4 — Intelligence Layer


Deliverables:
- Data Analyst Agent.
- Device Monitoring Agent.
- Anomaly Detection Agent.
- Insight & Reporting Agent.
- Historical analysis.

## Phase 5 — Workflow Automation


Deliverables:
- Workflow Agent.
- Trigger conditions.
- Alert creation.
- Approval engine integration.
- Workflow execution logs.

## Phase 6 — Production Readiness


Deliverables:
- Authentication.
- Workspace isolation.
- Security testing.
- Performance testing.
- Observability.
- Docker deployment.
- Production documentation.

# 18. RISKS & MITIGATION


| Risk | Mitigation |
| --- | --- |
| LLM generates invalid dashboard JSON | Schema validation |
| AI selects incorrect devices | Device context and tool validation |
| Hallucinated telemetry analysis | Evidence-backed tool execution |
| Excessive LLM costs | Token limits, caching, model routing |
| Long agent execution | Timeouts and bounded loops |
| Unauthorized tool execution | Policy engine |
| Incorrect anomaly detection | Deterministic algorithms and threshold configuration |
| Data inconsistency | Data normalization and validation |
| Vendor lock-in | LLM provider abstraction |
| Uncontrolled autonomous actions | Human approval and action restrictions |


# 19. MVP PRIORITY MATRIX


| Feature | Priority |
| --- | --- |
| Agent Runtime | P0 |
| Tool Registry | P0 |
| Context Manager | P0 |
| Policy Engine | P0 |
| Execution Logging | P0 |
| Device Registry | P0 |
| Telemetry Retrieval | P0 |
| AI Dashboard Generation | P0 |
| Dashboard Validation | P0 |
| Basic Data Analytics | P0 |
| Threshold Anomaly Detection | P1 |
| AI Reporting | P1 |
| Workflow Agent | P1 |
| Long-term Memory | P2 |
| Advanced Predictive Maintenance | P2 |
| Multi-agent Collaboration | P2 |


Priority definitions:
- P0: Mandatory for initial MVP.
- P1: Important after core MVP works.
- P2: Future enhancement.

# 20. DEFINITION OF DONE


The first release must satisfy the following conditions:
- AI Harness runtime is operational.
- LLM provider integration works.
- At least one agent can execute successfully.
- Tool registry is functional.
- Tool inputs and outputs are validated.
- Context manager is operational.
- Policy enforcement works.
- Execution history is recorded.
- IoT telemetry can be retrieved.
- Dashboard configuration can be generated.
- Dashboard configuration can be validated.
- User approval is required for dashboard persistence.
- Basic sensor analytics works.
- Basic anomaly detection works.
- Security tests pass.
- Docker deployment works.

# 21. PRODUCT EVOLUTION


After the initial release, the architecture should support future expansion.

Potential capabilities:
- Advanced multi-agent orchestration.
- Predictive maintenance.
- Advanced anomaly detection.
- Natural language SQL analytics.
- Automated operational reporting.
- Event-driven agent execution.
- External system integrations.
- Reusable ZORIVA Agent Runtime.
- Cross-product agent capabilities.
- Integration with other ZORIVA AI products.

The long-term objective is to transform the initial IoT AI Harness into a reusable intelligence infrastructure for ZORIVA products.

# 22. FINAL PRODUCT DECISIONS


The following decisions form the baseline for subsequent technical design.

| Decision | Selected |
| --- | --- |
| Product | IoT Dashboard Builder |
| AI Architecture | Custom AI Harness |
| Initial Framework | Pydantic AI |
| Backend | Python + FastAPI |
| Frontend | Next.js |
| Database | PostgreSQL |
| LLM | Provider-independent |
| Agent Architecture | Modular logical agents |
| Data Sources | MQTT, REST, CSV, Excel, Simulator |
| Dashboard Generation | Natural Language + Drag & Drop |
| Execution Control | Policy + Human Approval |
| Deployment | Docker Compose |
| Initial Environment | Local development |
| Long-term Runtime | Reusable ZORIVA AI Harness |


# 23. DOCUMENT APPROVAL


Document: ZORIVA IoT AI Harness PRDVersion: 1.0Status: Draft for Approval

This document establishes the functional, technical, operational, and security requirements for the first implementation of ZORIVA IoT AI Harness.

Approval of this document will establish the baseline for:
- Document 02 — Technical Architecture.
- Document 03 — Agent Specification.
- Document 04 — Tool Registry Specification.
- Document 05 — Data Architecture.
- Document 06 — API Contracts.
- Document 07 — Security & Governance.
- Document 08 — Repository Structure.
- Document 09 — Development Backlog.

End of Document 01.

ZORIVA

Intelligence for a Better Tomorrow.
