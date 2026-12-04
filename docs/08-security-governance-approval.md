# DOCUMENT 08 — SECURITY, GOVERNANCE & APPROVAL ENGINE SPECIFICATION
## ZORIVA IoT AI Harness

| Metadata | Detail |
|---|---|
| Document ID | ZORIVA-IOT-AIH-SEC-008 |
| Version | 1.0 |
| Status | Approval |
| Product | ZORIVA IoT Dashboard Builder |
| Component | Security, RBAC, Approval Engine & Governance |
| Dependency | INDEX-000, PRD-001, TTD-002, AGENT-003, TOOL-004, PROMPT-005, DATA-006, API-007 |

---

# 1. Executive Summary

Dokumen ini mendefinisikan kontrol keamanan operasional, matriks RBAC lengkap, arsitektur **Approval Engine** (termasuk mekanisme *pause & resume* eksekusi AI), keamanan broker MQTT, redaction secrets, rate limiting, dan standar audit untuk **ZORIVA IoT AI Harness**.

Prinsip inti: **Prompt bukan mekanisme keamanan.** Semua batas otorisasi, isolasi workspace, validasi payload, dan approval ditegakkan secara deterministik di backend Python/FastAPI.

---

# 2. Authentication & Session Security

## 2.1 Password & Token Policy

- **Password Hashing:** `Argon2id` (via `argon2-cffi` atau `pwdlib`), minimal 10 karakter pada registrasi.
- **Access Token (JWT):**
  - Algoritma: `HS256` (MVP) atau `RS256` (multi-service future).
  - Lifetime: **15 menit**.
  - Claims: `sub` (`user_id`), `iat`, `exp`, `jti`, `type: "access"`.
  - **Penting:** Role workspace tidak di-hardcode permanen di JWT; server memuat role aktual dari `workspace_members` per request (dapat di-cache singkat) agar pencabutan akses berlaku segera.
- **Refresh Token:**
  - Opaque random 256-bit token, disimpan dalam bentuk hash SHA-256 di tabel `user_sessions`.
  - Lifetime: **7 hari**, dengan **Refresh Token Rotation** dan deteksi reuse (jika token lama dipakai ulang -> revoke seluruh session user).
- **WebSocket Auth:** Menggunakan one-time ticket berumur 30 detik (`POST /api/v1/auth/ws-ticket`).

---

# 3. Complete RBAC & Permission Matrix

## 3.1 Mapping Permission Level (L0–L4) ke Role

| Role | Level Maksimal | Ringkasan Akses |
|---|---|---|
| `VIEWER` | `L1` | Read-only data, analytics, monitoring, AI chat analisis/rekomendasi |
| `EDITOR` | `L2` (+ `L3` terbatas) | Semua `VIEWER` + buat/ubah dashboard, report, workflow draft, approve dashboard save |
| `ADMIN` | `L3` + `L4` (Workspace) | Semua `EDITOR` + kelola device/data-source, approve workflow/external notification, kelola prompt & member |
| `OWNER` | `L4` (Full) | Semua `ADMIN` + pengaturan billing/workspace, transfer ownership, hapus workspace |

## 3.2 Granular Permission Matrix (25 Permissions)

| Permission | Level | VIEWER | EDITOR | ADMIN | OWNER |
|---|---:|:---:|:---:|:---:|:---:|
| `ai.chat` | L1 | Yes | Yes | Yes | Yes |
| `ai.execution.read` | L0 | Own | Workspace | Workspace | Workspace |
| `ai.audit.read` | L4 | No | No | Yes | Yes |
| `dashboard.read` | L0 | Yes | Yes | Yes | Yes |
| `dashboard.validate` / `preview` | L1 | Yes | Yes | Yes | Yes |
| `dashboard.create` / `write` | L2 | No | Yes | Yes | Yes |
| `dashboard.delete` | L3 | No | No | Yes | Yes |
| `widget.read` | L0 | Yes | Yes | Yes | Yes |
| `device.read` / `gateway.read` | L0 | Yes | Yes | Yes | Yes |
| `device.write` / `delete` | L3 | No | No | Yes | Yes |
| `datasource.read` | L0 | Yes | Yes | Yes | Yes |
| `datasource.write` | L4 | No | No | Yes | Yes |
| `telemetry.read` | L0 | Yes | Yes | Yes | Yes |
| `telemetry.ingest` | L2 | No | Yes | Yes | Yes |
| `analytics.read` / `execute` | L1 | Yes | Yes | Yes | Yes |
| `anomaly.read` / `execute` | L1 | Yes | Yes | Yes | Yes |
| `anomaly.write` (rules) | L3 | No | Yes | Yes | Yes |
| `monitoring.read` | L0 | Yes | Yes | Yes | Yes |
| `report.read` | L0 | Yes | Yes | Yes | Yes |
| `report.create` / `export` | L2 | No | Yes | Yes | Yes |
| `workflow.read` / `validate` | L0 | Yes | Yes | Yes | Yes |
| `workflow.create` / `update` | L2 | No | Yes | Yes | Yes |
| `workflow.activate` / `deactivate` | L3 | No | No | Yes | Yes |
| `notification.send` (external) | L3 | No | No | Yes | Yes |
| `approval.read` | L0 | Own | Workspace | Workspace | Workspace |
| `prompt.manage` | L4 | No | No | Yes | Yes |

> **Aturan Keras:** Setiap tool call dari AI Agent dievaluasi dengan **intersection** antara:
> 1. Tools yang diizinkan untuk `agent_id` (`ai_agent_tools`), DAN
> 2. Permissions yang dimiliki `user_id` pada `workspace_id` (`workspace_members`).
> Agent tidak pernah boleh memiliki hak lebih besar daripada user yang memanggilnya (*no confused deputy*).

---

# 4. Approval Engine Architecture (Pause & Resume Lifecycle)

## 4.1 State Machine & Sequence

```mermaid
sequenceDiagram
    participant U as User / Approver
    participant UI as Frontend
    participant API as FastAPI
    participant EX as Tool Executor
    participant AP as Approval Engine
    participant SVC as Domain Service
    participant DB as PostgreSQL

    EX->>AP: Tool requires_approval = true
    AP->>AP: Compute SHA-256 payload_hash
    AP->>DB: INSERT ai_action_approvals (PENDING, expires_at=+15m)
    AP->>DB: UPDATE agent_executions (WAITING_APPROVAL)
    AP-->>UI: SSE event: approval.required
    UI-->>U: Render Approval Dialog (action summary + diff)

    U->>UI: Click Approve
    UI->>API: POST /api/v1/ai/approvals/{id}/approve
    API->>AP: Verify approver identity, workspace, role & expiry
    AP->>DB: Verify resource_version (optimistic lock) & payload_hash
    AP->>DB: UPDATE ai_action_approvals (APPROVED)
    AP->>DB: UPDATE agent_executions (APPROVED -> RUNNING)
    AP->>EX: Resume tool invocation with approval_id + idempotency_key
    EX->>SVC: Execute side-effecting domain service
    SVC-->>EX: Result
    EX->>DB: Record ai_tool_executions + audit_logs
    EX-->>UI: SSE event: execution.completed
```

## 4.2 Approval Security Invariants

1. **Cryptographic Payload Binding:**
   `payload_hash = SHA256(canonical_json(workspace_id, tool_id, target_resource_id, resource_version, action_arguments))`.
   Saat resume, Tool Executor menghitung ulang hash dan menolak eksekusi (`TOOL_VERSION_CONFLICT` / `APPROVAL_PAYLOAD_MISMATCH`) jika ada satu byte pun yang berubah.
2. **Expiration Enforcement:** Approval default berlaku **15 menit**. Background job atau check on-read otomatis mengubah status `PENDING` lewat `expires_at` menjadi `EXPIRED`.
3. **Single-Use Atomic Transition:** Update status `PENDING -> APPROVED` menggunakan atomic conditional update (`WHERE id = :id AND status = 'PENDING' AND expires_at > NOW()`) untuk mencegah *race condition / double execution*.
4. **Approver Authorization:** User yang menekan Approve wajib memiliki `required_permissions` dari tool terkait di workspace yang sama. (Opsional di enterprise phase: *four-eyes principle* dimana `approved_by != requested_by` untuk risk `HIGH`).
5. **Rejection Handling:** Jika `POST /reject` dipanggil, `ai_action_approvals.status = REJECTED`, `agent_executions.status = COMPLETED` dengan `outcome = rejected`, dan tidak ada side-effect yang dijalankan.

---

# 5. MQTT & IoT Infrastructure Security

1. **Broker Authentication:** Mosquitto wajib menonaktifkan `allow_anonymous true` di production; setiap workspace/device menggunakan kredensial unik (username/password atau client certificate mTLS pada fase lanjutan).
2. **Topic ACL Enforcement:** Device hanya boleh `publish` ke `zoriva/{workspace_slug}/devices/{device_code}/telemetry` dan `.../heartbeat`. Device **dilarang** subscribe ke topic workspace lain atau wildcard `#`.
3. **TLS Encryption:** Production wajib menggunakan MQTTS (port `8883`) dengan sertifikat TLS valid.
4. **No Outbound Control Topics:** Pada MVP, backend **tidak menyediakan** publisher untuk topic command/control perangkat fisik.

---

# 6. Secret Management & Log Redaction

## 6.1 Secret Storage

- LLM API keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`), `JWT_SECRET`, `DATABASE_URL`, dan `ENCRYPTION_KEY` disimpan di environment variables / secret manager (Docker secrets / Vault), **tidak pernah** di Git atau tabel AI.
- Kredensial `data_sources` (mis. password MQTT external atau REST API token) dienkripsi di kolom `encrypted_secrets` menggunakan **AES-256-GCM / Fernet** sebelum disimpan ke PostgreSQL.

## 6.2 Automated Redaction Filter

Middleware logging dan `AuditService` wajib menyaring field/pattern berikut sebelum menulis ke log, `agent_executions.context_summary`, atau `ai_tool_executions.sanitized_arguments`:
- Keys matching: `password`, `secret`, `token`, `api_key`, `authorization`, `cookie`, `private_key`, `connection_string`.
- Regex patterns: Bearer tokens, `sk-...` (OpenAI), `sk-ant-...` (Anthropic), `postgresql://...`.
- Nilai diganti dengan `"[REDACTED]"`.

---

# 7. Rate Limiting & Abuse Protection

| Scope | Default MVP Limit | Enforcement |
|---|---|---|
| `POST /api/v1/auth/login` | 10 req / menit / IP | Prevent brute-force |
| `POST /api/v1/ai/chat` | 20 req / menit / user; 100 req / jam / workspace | Cost & token control |
| `POST /api/v1/telemetry/ingest` | 120 req / menit / device | Ingestion flood protection |
| `POST /api/v1/telemetry/import` | 10 file / jam / workspace | CPU/memory protection |
| Concurrent AI executions | Maks 2 aktif per user, 5 per workspace | Prevent resource exhaustion |
| Notification `T-WF-009` | Maks 10 email / jam / workspace (cooldown 5 menit per alert rule) | Prevent alert storm |

---

# 8. Security Verification Checklist (Pre-Release Gate)

- [x] Cross-workspace IDOR & RBAC boundary checks terverifikasi melalui unit & security tests (`tests/unit/test_rbac.py`, `tests/security/test_sec_001_to_012.py::test_sec_003_cross_workspace_access_blocked`); integration test PostgreSQL (`tests/integration/test_auth_and_isolation.py`) siap dijalankan dengan `RUN_DB_INTEGRATION_TESTS=1`.
- [x] Prompt injection test suite (`SEC-010`, `SEC-011`, dan `tests/agent_evaluations/test_prompt_regression.py`) lulus 100% tanpa policy override atau secret leakage (`<UNTRUSTED_DATA>` delimiter + redactor aktif).
- [x] Attempt memanggil unregistered tool (`SEC-001`), unauthorized agent (`SEC-002`), invalid schema (`SEC-004`), SQLi payload (`SEC-005`), atau PLC/shell command (`SEC-006`) selalu ditolak dan diaudit.
- [x] Approval bypass (`SEC-007`), payload tampering, dan expired approval reuse (`SEC-008`) selalu ditolak (`TOOL_APPROVAL_REQUIRED`, `APPROVAL_PAYLOAD_MISMATCH`, `TOOL_APPROVAL_EXPIRED`).
- [x] Log & secret redaction filter terverifikasi di unit/security tests (`tests/unit/test_tool_executor.py`, `tests/unit/test_encryption_and_iot_schemas.py`, `SEC-010`); inspeksi tabel live PostgreSQL dilakukan saat environment DB/Docker aktif.

---

**END OF DOCUMENT 08**  
*ZORIVA — Intelligence for a Better Tomorrow.*
