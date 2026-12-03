# DOCUMENT 09 — MEMORY, KNOWLEDGE & RETRIEVAL SPECIFICATION
## ZORIVA IoT AI Harness

| Metadata | Detail |
|---|---|
| Document ID | ZORIVA-IOT-AIH-MEM-009 |
| Version | 1.0 |
| Status | Approval |
| Product | ZORIVA IoT Dashboard Builder |
| Component | Memory Manager, Context Compression & Knowledge Retrieval |
| Dependency | INDEX-000, PRD-001, TTD-002, PROMPT-005, DATA-006, SEC-008 |
| Storage | PostgreSQL 16+ (MVP) -> Optional `pgvector` (Phase 2–3) |

---

# 1. Executive Summary

Dokumen ini mendefinisikan arsitektur pengelolaan memori percakapan, *task state*, preferensi pengguna, kompresi konteks, serta peta jalan *knowledge retrieval* (manual perangkat, SOP operasional, dan dokumentasi sensor) untuk **ZORIVA IoT AI Harness**.

Sesuai prinsip MVP pada `PRD-001` (§7.6) dan `PROMPT-005` (§7.3), fase awal **tidak memerlukan vector database terpisah**. Seluruh kebutuhan memori MVP berjalan deterministik di atas PostgreSQL (`conversations`, `conversation_messages`, dan `agent_memories`), sementara arsitektur disiapkan agar *semantic retrieval* dapat diaktifkan di Phase 2–3 tanpa mengubah antarmuka `MemoryManager`.

---

# 2. Memory Boundaries & Security Invariants

1. **Memory != Truth:** Memori tidak pernah menggantikan data aktual dari PostgreSQL/MQTT. Angka telemetry, status perangkat, dan konfigurasi dashboard aktif wajib selalu diambil via registered tools.
2. **Memory != Authorization:** Permission, role, dan workspace scope tidak pernah dibaca dari memory.
3. **Strict Workspace & User Isolation:** Setiap operasi read/write memory wajib menyertakan `workspace_id` dan `user_id` (kecuali Workspace Knowledge Base yang bersifat read-only bagi seluruh member workspace).
4. **No Sensitive Data Retention:** `MemorySensitivityFilter` wajib menolak atau me-redact API key, password, token, PII yang tidak perlu, dan raw payload besar sebelum disimpan.
5. **Untrusted Data Treatment:** Saat disuntikkan ke prompt, isi memory ditempatkan pada blok `<MEMORY_CONTEXT>` dengan prioritas terendah dalam instruction hierarchy (tidak boleh menimpa global/agent security policy).

---

# 3. MVP Memory Architecture (Three-Tier PostgreSQL Memory)

```mermaid
flowchart LR
    REQ[User Message] --> LOAD[Memory Manager]
    LOAD --> STM[Short-Term Memory<br/>conversation_messages]
    LOAD --> TM[Task Memory<br/>conversations.active_context<br/>+ agent_memories TASK]
    LOAD --> PM[Preference Memory<br/>agent_memories PREFERENCE]
    STM --> COMP[Context Compressor<br/>& Token Budget]
    TM --> COMP
    PM --> COMP
    COMP --> PA[Prompt Assembly Engine]
```

## 3.1 Tier 1 — Short-Term Conversation Memory

- **Storage:** `conversations` + `conversation_messages`.
- **Retrieval Rule:** Ambil maksimal **12 pesan terakhir** (`max_recent_messages = 12`) dalam `conversation_id` aktif.
- **Rolling Summarization:**
  - Ketika jumlah pesan melebihi 12 atau token histori melebihi **15%** budget context window:
  - Pesan lama (turn 1..N-8) diringkas menjadi `conversations.summary` (maks 400 token) yang memuat: entitas yang dibahas (`device_id`, `dashboard_id`, `metric`), keputusan user, dan pertanyaan yang belum terjawab.
  - Ringkasan disimpan sebagai `role = 'system_summary'` dan tidak boleh menyalin data telemetry mentah.

## 3.2 Tier 2 — Task Memory

- **Storage:** `conversations.active_context` (JSONB) + `agent_memories` (`memory_type = 'TASK'`).
- **Tujuan:** Menjaga kontinuitas tugas multi-turn, misalnya user membuat dashboard lalu berkata *"ubah grafik pertama jadi bar chart dan tambahkan sensor tekanan"*.
- **Isi yang Disimpan:**
  - `active_dashboard_id` / `active_preview_id`
  - `focused_device_ids[]` dan `focused_metrics[]`
  - `last_time_range`
  - `pending_approval_id` (jika ada)
  - Referensi `last_analysis_id` / `last_report_id`
- **TTL:** Default **24 jam** sejak update terakhir (`expires_at`).

## 3.3 Tier 3 — User & Workspace Preference Memory

- **Storage:** `agent_memories` (`memory_type = 'PREFERENCE'`).
- **Contoh Key yang Diizinkan (Allowlisted Keys):**
  - `preferred_temperature_unit`: `"celsius"` | `"fahrenheit"`
  - `preferred_timezone`: `"Asia/Makassar"`
  - `preferred_chart_style`: `"smooth_line"` | `"bar"`
  - `preferred_report_language`: `"id"` | `"en"`
  - `default_time_range`: `"24h"` | `"7d"`
- **Governance:** User dapat melihat, mengubah, dan menghapus seluruh preference memory melalui halaman **Settings -> AI Preferences** (`GET/DELETE /api/v1/ai/memories`).

---

# 4. Memory Write Pipeline & Privacy Filter

```text
Agent Execution Completed
         |
         v
Extract Candidate Updates (Task State / Explicit User Preference)
         |
         v
Allowlist Key Check (Reject arbitrary/unstructured keys in MVP)
         |
         v
Sensitivity & Secret Redaction Filter (SEC-008)
         |
         v
Payload Size Cap (<= 4 KB per memory entry)
         |
         v
Upsert into agent_memories (workspace_id + user_id scoped)
```

---

# 5. Python Interface Contract (`MemoryManager`)

```python
from typing import Protocol, Any
from uuid import UUID
from pydantic import BaseModel


class RetrievedMemoryBundle(BaseModel):
    conversation_summary: str | None = None
    recent_messages: list[dict[str, Any]] = []
    task_context: dict[str, Any] = {}
    preferences: dict[str, Any] = {}
    knowledge_snippets: list[dict[str, Any]] = []  # Empty in MVP, populated in Phase 2


class MemoryManager(Protocol):
    async def load_context(
        self,
        workspace_id: UUID,
        user_id: UUID,
        conversation_id: UUID | None,
        query: str,
        max_tokens: int,
    ) -> RetrievedMemoryBundle: ...

    async def update_task_memory(
        self,
        workspace_id: UUID,
        user_id: UUID,
        conversation_id: UUID,
        updates: dict[str, Any],
    ) -> None: ...

    async def upsert_preference(
        self,
        workspace_id: UUID,
        user_id: UUID,
        key: str,
        value: Any,
        source: str,
    ) -> None: ...
```

---

# 6. Phase 2–3 Blueprint — Knowledge Base & Semantic Retrieval (RAG)

Setelah MVP stabil, ZORIVA AI Harness dapat mendukung dokumen pengetahuan operasional IoT (misalnya: *datasheet sensor*, *SOP penanganan overheat*, *panduan kalibrasi perangkat*) per workspace:

1. **Storage:** Aktifkan ekstensi `pgvector` di PostgreSQL yang sama (tanpa menambah infrastruktur database baru).
2. **Tabel Tambahan (Phase 2):**
   - `knowledge_documents(id, workspace_id, title, doc_type, source_ref, status, created_at)`
   - `knowledge_chunks(id, document_id, workspace_id, chunk_index, content, embedding VECTOR(1536), metadata JSONB)`
3. **Hybrid Retrieval:** Kombinasi PostgreSQL full-text search (`tsvector`) + cosine similarity `pgvector` dengan filter wajib `WHERE workspace_id = :workspace_id`.
4. **Prompt Injection Guardrail:** Seluruh chunk dokumen yang ditarik dibungkus tag `<UNTRUSTED_KNOWLEDGE_DOC source="...">...</UNTRUSTED_KNOWLEDGE_DOC>` dan wajib menyertakan sitasi judul dokumen di output agent.

---

# 7. Definition of Done (MVP)

- [ ] Short-term conversation history (maks 12 pesan) berfungsi dengan isolasi workspace.
- [ ] Rolling summarization otomatis aktif ketika percakapan melewati batas token.
- [ ] Task memory memungkinkan instruksi lanjutan multi-turn pada Dashboard Builder & Data Analyst.
- [ ] Preference memory allowlisted dapat dilihat dan dihapus oleh user.
- [ ] Sensitivity filter menolak penyimpanan secrets/credentials dan lulus unit test.
- [ ] Cleanup job menghapus memory kedaluwarsa sesuai `expires_at`.

---

**END OF DOCUMENT 09**  
*ZORIVA — Intelligence for a Better Tomorrow.*
