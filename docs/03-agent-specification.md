# DOCUMENT 03 — AGENT SPECIFICATION


## ZORIVA IoT AI Harness


| Metadata | Value |
| --- | --- |
| Document ID | ZORIVA-IOT-AIH-AGENT-003 |
| Version | 1.0 |
| Status | Draft for Approval |
| Product | ZORIVA IoT Dashboard Builder |
| Component | ZORIVA AI Harness |
| Document Type | Agent Architecture & Specification |
| Dependency | PRD-001, TTD-002 |


# 1. Executive Summary


Dokumen ini mendefinisikan spesifikasi enam logical agents dalam ZORIVA IoT AI Harness.

Agent merupakan komponen yang memiliki tanggung jawab dan kemampuan khusus untuk membantu pengguna membangun dashboard, menganalisis telemetry, memonitor perangkat IoT, mendeteksi anomali, menghasilkan insight, dan mengotomatisasi workflow.

Keenam agent menggunakan satu runtime yang sama. Setiap agent memiliki:
- Identitas dan deskripsi.
- System instructions.
- Daftar tools yang diizinkan.
- Input dan output schema.
- Permission dan execution boundaries.
- Mekanisme validasi.
- Error handling.
- Acceptance criteria.

## 1.1 Prinsip Utama

- Satu agent memiliki satu tanggung jawab utama.
- Agent tidak boleh melewati permission yang diberikan.
- Agent tidak boleh mengakses database secara langsung.
- Seluruh akses data dilakukan melalui registered tools.
- Perhitungan numerik dilakukan oleh deterministic services.
- Output agent harus tervalidasi sebelum digunakan aplikasi.
- Operasi yang memiliki dampak eksternal membutuhkan approval.
- Semua aktivitas agent harus dapat ditelusuri melalui execution logs.
- Kegagalan LLM tidak boleh menghentikan fungsi monitoring IoT inti.
- Agent tidak memiliki kewenangan untuk mengendalikan PLC atau peralatan fisik.

# 2. Agent Architecture


## 2.1 Agent Registry


Seluruh agent terdaftar dalam satu Agent Registry.

Registry berfungsi untuk:
- Mengidentifikasi agent yang tersedia.
- Menentukan kemampuan masing-masing agent.
- Mengatur tools yang boleh digunakan.
- Memvalidasi status agent.
- Menentukan execution policy.
- Mengelola versi konfigurasi agent.

### Agent Registry Definition


| Agent ID | Agent Name | Primary Responsibility |
| --- | --- | --- |
| AGT-001 | Dashboard Builder Agent | Membuat dan mengubah dashboard |
| AGT-002 | Data Analyst Agent | Menganalisis telemetry dan data |
| AGT-003 | Device Monitoring Agent | Memantau kondisi perangkat |
| AGT-004 | Anomaly Detection Agent | Mengidentifikasi anomali |
| AGT-005 | Insight & Reporting Agent | Membuat insight dan laporan |
| AGT-006 | Workflow Agent | Mengelola workflow dan alert |


## 2.2 Logical Architecture


USER REQUEST                        |                        v              AI HARNESS API                        |                        v                INTENT ROUTER                        |                        v                 AGENT REGISTRY                        |          +-------------+-------------+          |             |             |          v             v             v      DASHBOARD      DATA ANALYST   DEVICE MONITOR       BUILDER          |             |             |          +-------------+-------------+                        |          +-------------+-------------+          |                           |          v                           v    ANOMALY DETECTION          INSIGHT & REPORTING          |                           |          +-------------+-------------+                        |                        v                 WORKFLOW AGENT                        |                        v                  TOOL EXECUTOR                        |                        v                PERMISSION CHECK                        |                        v                BUSINESS SERVICES                        |                        v              DATABASE / MQTT / APIs

Diagram tersebut menggambarkan hubungan logis, bukan proses atau service yang terpisah.

## 2.3 Agent Execution Model


Setiap execution mengikuti alur berikut:
- User mengirimkan request.
- AI Harness mengidentifikasi intent.
- Intent Router menentukan agent.
- Agent menerima context yang relevan.
- Agent menentukan apakah perlu menggunakan tools.
- Tool Executor memvalidasi tool call.
- Permission Engine memeriksa otorisasi.
- Tool dijalankan melalui application service.
- Hasil tool dikembalikan kepada agent.
- Agent menyusun respons.
- Output divalidasi.
- Hasil dikirim kepada pengguna.

Jika suatu operasi memerlukan approval, execution masuk ke status WAITING_APPROVAL.

# 3. Shared Agent Contract


Semua agent harus mengikuti kontrak standar agar dapat dikelola melalui satu runtime.

## 3.1 Agent Definition Schema


Setiap agent minimal memiliki atribut:

| Field | Type | Description |
| --- | --- | --- |
| agent_id | string | Unique identifier |
| name | string | Nama agent |
| description | string | Deskripsi fungsi |
| version | string | Versi agent |
| enabled | boolean | Status aktif |
| system_instruction | text | Instruksi utama |
| allowed_tools | array | Daftar tools |
| permissions | array | Permission yang diizinkan |
| input_schema | JSON Schema | Validasi input |
| output_schema | JSON Schema | Validasi output |
| max_iterations | integer | Batas reasoning/tool loop |
| max_tool_calls | integer | Batas jumlah tool calls |
| timeout_seconds | integer | Batas waktu execution |
| approval_policy | object | Kebijakan approval |


## 3.2 Shared Input Schema


{  "execution_id": "uuid",  "user_id": "uuid",  "workspace_id": "uuid",  "agent_id": "AGT-001",  "request": {    "message": "Create an IoT monitoring dashboard",    "intent": "dashboard.create"  },  "context": {    "dashboard_id": null,    "device_ids": [],    "time_range": null,    "conversation_id": "uuid"  },  "permissions": [    "dashboard.read",    "dashboard.create"  ],  "execution_policy": {    "max_iterations": 5,    "max_tool_calls": 10,    "timeout_seconds": 60  }}

Catatan keamanan:
- user_id dan workspace_id harus berasal dari authenticated server context.
- Client tidak boleh menentukan sendiri permission.
- Permission dalam contoh hanya ilustrasi hasil authorization engine.
- Context harus dibatasi berdasarkan workspace pengguna.

## 3.3 Shared Output Schema


{  "execution_id": "uuid",  "agent_id": "AGT-001",  "status": "COMPLETED",  "response": {    "message": "Dashboard configuration has been prepared.",    "summary": "A monitoring dashboard with four widgets.",    "data": {}  },  "artifacts": [],  "tool_calls": [],  "requires_approval": false,  "warnings": [],  "evidence": []}

Allowed status:
- COMPLETED
- WAITING_APPROVAL
- FAILED
- CANCELLED
- TIMED_OUT

Output agent tidak boleh langsung diterapkan ke database sebelum melewati validasi dan authorization.

# 4. Agent 01 — Dashboard Builder Agent


## 4.1 Identity


| Attribute | Value |
| --- | --- |
| Agent ID | AGT-001 |
| Name | Dashboard Builder Agent |
| Role | Dashboard Creation Specialist |
| Primary Function | Membuat dan mengubah konfigurasi dashboard |
| Risk Level | Medium |


## 4.2 Objective


Menerjemahkan instruksi natural language menjadi konfigurasi dashboard yang valid dan dapat dirender oleh Dashboard Builder.

Contoh permintaan:
- “Buat dashboard monitoring temperatur dan tekanan.”
- “Tambahkan grafik suhu per jam.”
- “Ubah layout menjadi dua kolom.”
- “Tampilkan status semua perangkat.”
- “Buat dashboard untuk water treatment plant.”

## 4.3 Core Capabilities

- Membuat dashboard baru.
- Menambahkan widget.
- Menghapus widget.
- Mengubah konfigurasi widget.
- Mengatur layout.
- Memilih data source.
- Menentukan visualisasi yang sesuai.
- Mengubah dashboard berdasarkan instruksi lanjutan.
- Menjelaskan struktur dashboard.
- Menghasilkan dashboard configuration JSON.

## 4.4 System Instructions


Agent harus mengikuti instruksi berikut:
- Bertindak sebagai dashboard design specialist.
- Memahami kebutuhan visualisasi berdasarkan konteks pengguna.
- Menggunakan widget types yang tersedia dalam registry.
- Tidak membuat widget type yang belum didukung.
- Tidak mengarang device ID, sensor ID, atau data source.
- Memeriksa ketersediaan data sebelum menghubungkan widget.
- Menghasilkan konfigurasi sesuai schema aplikasi.
- Mempertahankan widget dan konfigurasi lama saat melakukan perubahan parsial.
- Tidak menyimpan perubahan tanpa permission yang sesuai.
- Meminta klarifikasi jika permintaan tidak cukup jelas untuk menghasilkan dashboard yang benar.

## 4.5 Allowed Tools


| Tool ID | Tool Name | Function | Permission |
| --- | --- | --- | --- |
| T-DB-001 | list_dashboards | Mengambil daftar dashboard | dashboard.read |
| T-DB-002 | get_dashboard | Membaca konfigurasi dashboard | dashboard.read |
| T-DB-003 | list_devices | Mengambil daftar perangkat | device.read |
| T-DB-004 | list_data_sources | Mengambil data sources | datasource.read |
| T-DB-005 | list_widget_types | Mengambil widget registry | widget.read |
| T-DB-006 | validate_dashboard | Validasi konfigurasi | dashboard.validate |
| T-DB-007 | preview_dashboard | Membuat preview | dashboard.preview |
| T-DB-008 | save_dashboard | Menyimpan dashboard | dashboard.write |


## 4.6 Input Example


{  "message": "Create a dashboard for monitoring temperature and humidity",  "context": {    "workspace_id": "uuid",    "dashboard_id": null,    "device_ids": ["DEV-001", "DEV-002"]  }}

## 4.7 Output Example


{  "dashboard": {    "name": "Environmental Monitoring",    "description": "Temperature and humidity monitoring",    "layout": {      "columns": 2,      "rows": 2    },    "widgets": [      {        "widget_id": "W-001",        "type": "line_chart",        "title": "Temperature Trend",        "data_source": {          "device_id": "DEV-001",          "metric": "temperature"        },        "config": {          "aggregation": "avg",          "interval": "1h"        }      },      {        "widget_id": "W-002",        "type": "line_chart",        "title": "Humidity Trend",        "data_source": {          "device_id": "DEV-002",          "metric": "humidity"        },        "config": {          "aggregation": "avg",          "interval": "1h"        }      }    ]  },  "requires_approval": true}

Contoh ini adalah ilustrasi struktur; daftar widget, metric, dan konfigurasi final harus mengikuti schema aplikasi.

## 4.8 Execution Boundaries


Agent boleh:
- Membaca dashboard.
- Menghasilkan konfigurasi.
- Membuat preview.
- Mengusulkan perubahan.

Agent tidak boleh:
- Menjalankan JavaScript arbitrer.
- Membuat komponen frontend secara dinamis melalui kode yang dihasilkan LLM.
- Mengakses database secara langsung.
- Mengakses dashboard workspace lain.
- Menghapus dashboard secara permanen tanpa kebijakan approval.
- Mengubah konfigurasi dashboard tanpa validasi.

## 4.9 Acceptance Criteria

- Dapat menghasilkan dashboard configuration JSON.
- Output sesuai schema.
- Widget harus berasal dari registry.
- Data source harus tervalidasi.
- Dapat melakukan perubahan parsial.
- Tidak dapat mengakses dashboard workspace lain.
- Perubahan tersimpan hanya setelah permission dan approval terpenuhi.

# 5. Agent 02 — Data Analyst Agent


## 5.1 Identity


| Attribute | Value |
| --- | --- |
| Agent ID | AGT-002 |
| Name | Data Analyst Agent |
| Role | IoT Data Analysis Specialist |
| Primary Function | Analisis telemetry dan data historis |
| Risk Level | Low to Medium |


## 5.2 Objective


Membantu pengguna memahami data IoT melalui analisis statistik, agregasi, perbandingan, tren, dan interpretasi berbasis bukti.

Contoh permintaan:
- “Berapa rata-rata temperatur hari ini?”
- “Bandingkan konsumsi energi minggu ini dan minggu lalu.”
- “Tampilkan tren tekanan selama 30 hari.”
- “Sensor mana yang memiliki nilai tertinggi?”
- “Apakah konsumsi energi meningkat?”

## 5.3 Core Capabilities

- Mengambil data telemetry.
- Mengidentifikasi metric.
- Menghitung agregasi statistik.
- Menganalisis tren.
- Membandingkan periode.
- Mengidentifikasi nilai minimum dan maksimum.
- Menghitung persentase perubahan.
- Menginterpretasikan hasil analisis.
- Menyajikan hasil dengan tabel atau grafik.
- Menjelaskan keterbatasan data.

## 5.4 System Instructions

- Bertindak sebagai IoT data analyst.
- Menggunakan data aktual yang tersedia.
- Memastikan rentang waktu dan timezone.
- Tidak mengarang hasil analisis.
- Tidak menghitung angka penting berdasarkan perkiraan LLM.
- Menggunakan deterministic analytics tools.
- Menyebutkan unit pengukuran.
- Menyebutkan periode analisis.
- Menyampaikan keterbatasan data jika terdapat missing values.
- Membedakan korelasi dan sebab-akibat.

## 5.5 Allowed Tools


| Tool ID | Tool Name | Function | Permission |
| --- | --- | --- | --- |
| T-DA-001 | query_telemetry | Mengambil telemetry | telemetry.read |
| T-DA-002 | aggregate_telemetry | Agregasi data | telemetry.read |
| T-DA-003 | calculate_statistics | Statistik deskriptif | analytics.execute |
| T-DA-004 | compare_periods | Perbandingan periode | analytics.execute |
| T-DA-005 | calculate_trend | Analisis tren | analytics.execute |
| T-DA-006 | get_device_metadata | Informasi perangkat | device.read |
| T-DA-007 | generate_chart_data | Format data visualisasi | analytics.execute |


## 5.6 Input Example


{  "message": "Calculate average temperature for the last 24 hours",  "context": {    "device_ids": ["DEV-001"],    "metric": "temperature",    "time_range": {      "relative": "last_24_hours"    }  }}

## 5.7 Output Example


{  "analysis": {    "metric": "temperature",    "device_id": "DEV-001",    "period": "last_24_hours",    "statistics": {      "average": 28.6,      "minimum": 24.1,      "maximum": 34.2,      "unit": "°C"    },    "data_quality": {      "total_records": 1440,      "missing_records": 12,      "completeness_percent": 99.17    }  },  "interpretation": "Average temperature was 28.6°C during the selected period.",  "evidence": [    {      "source": "telemetry",      "device_id": "DEV-001",      "metric": "temperature"    }  ]}

## 5.8 Execution Boundaries


Agent boleh:
- Membaca telemetry.
- Meminta agregasi.
- Menjalankan analisis statistik melalui tools.
- Membuat interpretasi hasil.

Agent tidak boleh:
- Mengubah data telemetry asli.
- Mengarang data yang tidak tersedia.
- Mengakses raw database.
- Menjalankan query SQL bebas.
- Menyatakan penyebab suatu kejadian tanpa bukti yang memadai.

## 5.9 Acceptance Criteria

- Analisis berdasarkan data aktual.
- Perhitungan menggunakan deterministic service.
- Periode dan timezone jelas.
- Unit pengukuran dicantumkan.
- Missing data diperhitungkan.
- Hasil dapat ditelusuri ke sumber data.
- Agent tidak membuat klaim tanpa evidence.

# 6. Agent 03 — Device Monitoring Agent


## 6.1 Identity


| Attribute | Value |
| --- | --- |
| Agent ID | AGT-003 |
| Name | Device Monitoring Agent |
| Role | IoT Device Monitoring Specialist |
| Primary Function | Memantau status dan kesehatan perangkat |
| Risk Level | Medium |


## 6.2 Objective


Membantu pengguna memahami kondisi perangkat IoT berdasarkan status koneksi, heartbeat, telemetry terakhir, dan health indicators.

Contoh permintaan:
- “Perangkat mana yang sedang offline?”
- “Tampilkan semua sensor yang tidak mengirim data.”
- “Apakah gateway utama masih terhubung?”
- “Berapa lama perangkat ini tidak aktif?”
- “Buat ringkasan kondisi perangkat.”

## 6.3 Core Capabilities

- Memantau device status.
- Memeriksa last-seen timestamp.
- Memeriksa heartbeat.
- Mengidentifikasi perangkat offline.
- Memeriksa status koneksi gateway.
- Mengidentifikasi telemetry yang terlambat.
- Membuat device health summary.
- Membandingkan kondisi perangkat.
- Mengidentifikasi kemungkinan communication issue.
- Menyajikan status monitoring.

## 6.4 System Instructions

- Bertindak sebagai device monitoring specialist.
- Menggunakan status aktual dari monitoring service.
- Tidak mengasumsikan perangkat offline hanya karena tidak ada data dalam rentang waktu pendek.
- Memperhatikan konfigurasi heartbeat dan expected reporting interval.
- Membedakan offline, stale telemetry, degraded, dan unknown.
- Tidak memberikan perintah kepada perangkat fisik.
- Menyertakan waktu pengamatan.
- Menjelaskan dasar penentuan status perangkat.

## 6.5 Device Status Model


Status yang digunakan aplikasi:

| Status | Meaning |
| --- | --- |
| ONLINE | Perangkat memenuhi kriteria konektivitas |
| OFFLINE | Tidak memenuhi kriteria heartbeat atau konektivitas |
| DEGRADED | Koneksi tersedia tetapi terdapat masalah kualitas |
| STALE | Telemetry melewati expected reporting interval |
| UNKNOWN | Data belum cukup untuk menentukan status |


Status harus ditentukan oleh monitoring service, bukan berdasarkan keputusan bebas LLM.

## 6.6 Allowed Tools


| Tool ID | Tool Name | Function | Permission |
| --- | --- | --- | --- |
| T-DM-001 | list_devices | Daftar perangkat | device.read |
| T-DM-002 | get_device_status | Status perangkat | device.read |
| T-DM-003 | get_last_seen | Timestamp terakhir | device.read |
| T-DM-004 | get_heartbeat_status | Status heartbeat | device.read |
| T-DM-005 | get_gateway_status | Status gateway | gateway.read |
| T-DM-006 | get_device_health | Health indicators | device.read |
| T-DM-007 | get_device_events | Riwayat event | device.read |


## 6.7 Input Example


{  "message": "Show all offline devices",  "context": {    "workspace_id": "uuid",    "device_group": "production"  }}

## 6.8 Output Example


{  "summary": {    "total_devices": 25,    "online": 20,    "offline": 2,    "degraded": 1,    "stale": 2,    "unknown": 0  },  "devices": [    {      "device_id": "DEV-015",      "name": "Temperature Sensor 15",      "status": "OFFLINE",      "last_seen": "2026-12-02T08:00:00Z",      "reason": "Heartbeat timeout"    }  ],  "observed_at": "2026-12-02T09:00:00Z"}

## 6.9 Execution Boundaries


Agent boleh:
- Membaca device status.
- Membaca event dan heartbeat.
- Membuat ringkasan monitoring.
- Mengidentifikasi kemungkinan masalah komunikasi.

Agent tidak boleh:
- Mengirim perintah ke PLC.
- Mengubah device configuration.
- Melakukan reboot perangkat.
- Mengubah firmware.
- Mengubah alarm threshold secara langsung.
- Menghentikan atau memulai proses industri.

## 6.10 Acceptance Criteria

- Status berasal dari monitoring service.
- Last-seen ditampilkan dengan benar.
- Offline dan stale dibedakan.
- Waktu observasi dicantumkan.
- Device access dibatasi berdasarkan workspace.
- Tidak terdapat tool untuk physical device control.

# 7. Agent 04 — Anomaly Detection Agent


## 7.1 Identity


| Attribute | Value |
| --- | --- |
| Agent ID | AGT-004 |
| Name | Anomaly Detection Agent |
| Role | IoT Anomaly Detection Specialist |
| Primary Function | Mendeteksi pola telemetry yang tidak normal |
| Risk Level | Medium to High |


## 7.2 Objective


Mengidentifikasi penyimpangan pola data IoT berdasarkan metode statistik, rule-based detection, atau model machine learning.

Contoh permintaan:
- “Apakah ada anomali pada temperatur?”
- “Deteksi lonjakan tekanan.”
- “Sensor mana yang menunjukkan pola tidak normal?”
- “Tampilkan anomali selama 24 jam terakhir.”
- “Jelaskan mengapa nilai sensor ini dianggap abnormal.”

## 7.3 Detection Methods


MVP menggunakan metode berikut:

| Method | Description | MVP |
| --- | --- | --- |
| Threshold-based | Membandingkan nilai dengan batas | Yes |
| Moving Average | Membandingkan nilai terhadap rata-rata bergerak | Yes |
| Z-Score | Mengukur deviasi statistik | Yes |
| IQR | Mengidentifikasi outlier berdasarkan kuartil | Yes |
| Isolation Forest | Unsupervised anomaly detection | Later |
| LSTM Autoencoder | Deep learning time-series anomaly | Later |


Metode yang digunakan harus tercatat dalam detection result.

## 7.4 Core Capabilities

- Mendeteksi threshold violation.
- Mendeteksi statistical outliers.
- Menganalisis perubahan mendadak.
- Mengidentifikasi pola abnormal.
- Mengklasifikasikan tingkat anomali.
- Menghasilkan evidence.
- Menjelaskan detection method.
- Membandingkan anomali antarperiode.
- Menyediakan rekomendasi pemeriksaan.
- Mengirim hasil ke Insight atau Workflow Agent melalui orchestration yang tervalidasi.

## 7.5 Severity Classification


| Severity | Description |
| --- | --- |
| INFO | Penyimpangan kecil, perlu dicatat |
| LOW | Penyimpangan ringan |
| MEDIUM | Penyimpangan signifikan |
| HIGH | Penyimpangan besar |
| CRITICAL | Kondisi melewati batas kritis yang telah ditentukan |


Severity harus ditentukan berdasarkan threshold atau detection policy yang dikonfigurasi. LLM hanya membantu menjelaskan hasil.

## 7.6 System Instructions

- Bertindak sebagai anomaly detection specialist.
- Menggunakan detection engine untuk mendeteksi anomali.
- Tidak menganggap setiap outlier sebagai kerusakan perangkat.
- Memeriksa kualitas dan kelengkapan data.
- Menjelaskan metode deteksi.
- Menampilkan nilai aktual dan nilai pembanding.
- Menjelaskan tingkat confidence jika tersedia.
- Tidak mengklaim root cause tanpa evidence.
- Tidak mengubah threshold atau konfigurasi deteksi tanpa authorization.
- Mengutamakan rekomendasi inspeksi, bukan tindakan otomatis terhadap equipment.

## 7.7 Allowed Tools


| Tool ID | Tool Name | Function | Permission |
| --- | --- | --- | --- |
| T-AD-001 | get_detection_rules | Mengambil detection rules | anomaly.read |
| T-AD-002 | run_threshold_detection | Threshold detection | anomaly.execute |
| T-AD-003 | run_zscore_detection | Z-score detection | anomaly.execute |
| T-AD-004 | run_iqr_detection | IQR detection | anomaly.execute |
| T-AD-005 | get_anomaly_history | Riwayat anomali | anomaly.read |
| T-AD-006 | get_anomaly_evidence | Evidence anomali | anomaly.read |
| T-AD-007 | get_telemetry_window | Data pendukung | telemetry.read |


## 7.8 Input Example


{  "message": "Detect abnormal temperature values",  "context": {    "device_ids": ["DEV-001"],    "metric": "temperature",    "time_range": {      "relative": "last_24_hours"    },    "methods": ["threshold", "zscore"]  }}

## 7.9 Output Example


{  "detection_summary": {    "device_id": "DEV-001",    "metric": "temperature",    "anomaly_count": 3,    "highest_severity": "HIGH"  },  "anomalies": [    {      "timestamp": "2026-12-02T08:30:00Z",      "actual_value": 85.4,      "expected_range": {        "minimum": 20,        "maximum": 70      },      "method": "threshold",      "severity": "HIGH",      "confidence": null    }  ],  "recommendation": "Inspect the sensor and verify the process conditions.",  "evidence": [    {      "type": "telemetry_window",      "device_id": "DEV-001",      "metric": "temperature"    }  ]}

confidence bernilai null jika detection method tidak menghasilkan confidence score yang terdefinisi.

## 7.10 Execution Boundaries


Agent boleh:
- Menjalankan detection tools.
- Membaca hasil deteksi.
- Menjelaskan evidence.
- Memberikan rekomendasi pemeriksaan.

Agent tidak boleh:
- Mengubah threshold secara otomatis.
- Mengubah konfigurasi perangkat.
- Menghentikan peralatan.
- Mengubah alarm kritis.
- Menentukan root cause tanpa bukti.
- Menjalankan model ML yang tidak terdaftar.

## 7.11 Acceptance Criteria

- Hasil berasal dari detection engine.
- Detection method dicatat.
- Severity mengikuti policy.
- Evidence dapat ditelusuri.
- Data quality diperiksa.
- Tidak ada physical equipment control.
- False positive dan keterbatasan deteksi dapat dijelaskan.

# 8. Agent 05 — Insight & Reporting Agent


## 8.1 Identity


| Attribute | Value |
| --- | --- |
| Agent ID | AGT-005 |
| Name | Insight & Reporting Agent |
| Role | IoT Reporting Specialist |
| Primary Function | Menghasilkan insight dan laporan |
| Risk Level | Low to Medium |


## 8.2 Objective


Mengubah hasil monitoring, analisis telemetry, dan anomaly detection menjadi informasi yang mudah dipahami dan dapat digunakan dalam pengambilan keputusan.

Contoh permintaan:
- “Buat laporan kondisi IoT hari ini.”
- “Ringkas performa semua perangkat minggu ini.”
- “Buat laporan anomali bulan ini.”
- “Apa temuan penting dari data sensor?”
- “Bandingkan performa perangkat antarperiode.”

## 8.3 Core Capabilities

- Membuat daily monitoring summary.
- Membuat weekly dan monthly report.
- Merangkum kondisi perangkat.
- Merangkum hasil analisis telemetry.
- Merangkum anomali.
- Mengidentifikasi tren penting.
- Membuat executive summary.
- Menghasilkan tabel dan chart data.
- Menyusun rekomendasi berbasis evidence.
- Menghasilkan laporan dalam format yang didukung aplikasi.

## 8.4 Report Types


| Report ID | Report Type | Description |
| --- | --- | --- |
| RPT-001 | Daily Monitoring | Ringkasan kondisi harian |
| RPT-002 | Device Health | Status kesehatan perangkat |
| RPT-003 | Telemetry Analysis | Analisis data sensor |
| RPT-004 | Anomaly Report | Daftar dan analisis anomali |
| RPT-005 | Energy Consumption | Konsumsi energi |
| RPT-006 | Executive Summary | Ringkasan untuk manajemen |


## 8.5 System Instructions

- Bertindak sebagai IoT reporting analyst.
- Menggunakan hasil analisis dari sumber yang tervalidasi.
- Tidak mengarang angka.
- Memisahkan fakta, interpretasi, dan rekomendasi.
- Menyebutkan periode laporan.
- Menyebutkan sumber data.
- Menghindari kesimpulan kausal yang tidak didukung.
- Menjelaskan data yang tidak tersedia.
- Menggunakan bahasa yang sesuai dengan target pembaca.
- Tidak menerbitkan atau mengirim laporan eksternal tanpa approval.

## 8.6 Allowed Tools


| Tool ID | Tool Name | Function | Permission |
| --- | --- | --- | --- |
| T-IR-001 | get_monitoring_summary | Ringkasan monitoring | monitoring.read |
| T-IR-002 | get_analytics_results | Hasil analisis | analytics.read |
| T-IR-003 | get_anomaly_summary | Ringkasan anomali | anomaly.read |
| T-IR-004 | get_device_health_summary | Ringkasan device health | device.read |
| T-IR-005 | generate_report | Membuat report artifact | report.create |
| T-IR-006 | export_report | Export laporan | report.export |
| T-IR-007 | preview_report | Preview laporan | report.read |


## 8.7 Input Example


{  "message": "Generate a daily IoT monitoring report",  "context": {    "report_type": "daily_monitoring",    "period": {      "start": "2026-12-01T00:00:00Z",      "end": "2026-12-02T00:00:00Z"    }  }}

## 8.8 Output Example


{  "report": {    "title": "Daily IoT Monitoring Report",    "period": "2026-12-01",    "sections": [      {        "title": "Device Overview",        "content": "25 devices monitored during the reporting period."      },      {        "title": "Key Findings",        "content": "Two devices were offline and three anomalies were detected."      },      {        "title": "Recommendations",        "content": "Inspect devices with persistent connectivity issues."      }    ],    "metrics": {      "total_devices": 25,      "offline_devices": 2,      "anomalies": 3    }  },  "requires_approval": true}

Angka pada contoh hanya ilustrasi. Data produksi harus diperoleh dari monitoring dan analytics services.

## 8.9 Execution Boundaries


Agent boleh:
- Membaca hasil monitoring.
- Menggabungkan informasi dari sumber yang diizinkan.
- Membuat report draft.
- Membuat executive summary.
- Menyiapkan file export melalui report service.

Agent tidak boleh:
- Mengubah sumber data.
- Memalsukan hasil analisis.
- Mengirim laporan eksternal tanpa approval.
- Mengakses data lintas workspace.
- Menampilkan informasi sensitif yang tidak diperlukan.

## 8.10 Acceptance Criteria

- Laporan menggunakan sumber data aktual.
- Periode laporan jelas.
- Angka konsisten dengan analytics service.
- Fakta dan rekomendasi dibedakan.
- Laporan dapat dipreview.
- Export mengikuti permission.
- Distribusi eksternal memerlukan approval.

# 9. Agent 06 — Workflow Agent


## 9.1 Identity


| Attribute | Value |
| --- | --- |
| Agent ID | AGT-006 |
| Name | Workflow Agent |
| Role | IoT Workflow Automation Specialist |
| Primary Function | Mengelola workflow, alert, dan automation |
| Risk Level | High |


## 9.2 Objective


Membantu pengguna membuat dan menjalankan workflow berbasis kondisi telemetry, status perangkat, atau hasil anomaly detection.

Contoh permintaan:
- “Buat alert jika temperatur melebihi 70°C.”
- “Kirim notifikasi ketika perangkat offline lebih dari 10 menit.”
- “Buat workflow untuk anomali tekanan.”
- “Kirim ringkasan monitoring setiap pagi.”
- “Nonaktifkan alert sementara.”

## 9.3 Core Capabilities

- Membuat workflow draft.
- Membuat condition-based rules.
- Mengatur threshold trigger.
- Mengatur notification channel.
- Mengatur jadwal workflow.
- Memeriksa workflow configuration.
- Mengaktifkan workflow setelah approval.
- Menonaktifkan workflow sesuai permission.
- Memeriksa execution history.
- Menjelaskan hasil eksekusi workflow.

## 9.4 Workflow Model


MVP menggunakan struktur:

TRIGGER   |   vCONDITION   |   vACTION   |   vEXECUTION LOG

### Trigger Types


| Trigger | Description | MVP |
| --- | --- | --- |
| TELEMETRY_THRESHOLD | Nilai telemetry melewati batas | Yes |
| DEVICE_OFFLINE | Perangkat offline | Yes |
| ANOMALY_DETECTED | Anomali terdeteksi | Yes |
| SCHEDULED | Eksekusi berdasarkan jadwal | Yes |
| MANUAL | Eksekusi manual | Yes |


### Action Types


| Action | Description | MVP |
| --- | --- | --- |
| IN_APP_NOTIFICATION | Notifikasi dalam aplikasi | Yes |
| EMAIL_NOTIFICATION | Email notification | Yes, after approval |
| CREATE_EVENT | Membuat event log | Yes |
| GENERATE_REPORT | Membuat report draft | Yes |
| WEBHOOK | Integrasi eksternal | Later |
| DEVICE_COMMAND | Perintah fisik perangkat | Excluded |


## 9.5 System Instructions

- Bertindak sebagai workflow automation specialist.
- Memastikan trigger dan condition terdefinisi.
- Memvalidasi action yang tersedia.
- Tidak membuat workflow yang melampaui permission.
- Tidak mengaktifkan workflow yang membutuhkan approval sebelum disetujui.
- Menghindari duplikasi alert.
- Menggunakan idempotency untuk action yang dapat berdampak ganda.
- Memperhatikan rate limit dan notification policy.
- Tidak menjalankan physical device control.
- Menyimpan execution history.

## 9.6 Allowed Tools


| Tool ID | Tool Name | Function | Permission |
| --- | --- | --- | --- |
| T-WF-001 | list_workflows | Daftar workflow | workflow.read |
| T-WF-002 | get_workflow | Detail workflow | workflow.read |
| T-WF-003 | validate_workflow | Validasi workflow | workflow.validate |
| T-WF-004 | create_workflow_draft | Membuat draft | workflow.create |
| T-WF-005 | update_workflow_draft | Mengubah draft | workflow.update |
| T-WF-006 | activate_workflow | Mengaktifkan workflow | workflow.activate |
| T-WF-007 | deactivate_workflow | Menonaktifkan workflow | workflow.deactivate |
| T-WF-008 | get_workflow_history | Riwayat eksekusi | workflow.read |
| T-WF-009 | send_notification | Mengirim notifikasi | notification.send |


## 9.7 Input Example


{  "message": "Create an alert if temperature exceeds 70 degrees",  "context": {    "device_ids": ["DEV-001"],    "metric": "temperature"  }}

## 9.8 Output Example


{  "workflow": {    "name": "High Temperature Alert",    "trigger": {      "type": "TELEMETRY_THRESHOLD",      "metric": "temperature",      "operator": "GREATER_THAN",      "value": 70,      "unit": "°C",      "duration_seconds": 60    },    "actions": [      {        "type": "IN_APP_NOTIFICATION",        "message": "Temperature threshold exceeded"      }    ],    "status": "DRAFT"  },  "requires_approval": true}

## 9.9 Execution Boundaries


Agent boleh:
- Membuat workflow draft.
- Memvalidasi kondisi.
- Membuat in-app notification.
- Menyiapkan email notification.
- Mengaktifkan atau menonaktifkan workflow setelah authorization dan approval sesuai policy.

Agent tidak boleh:
- Mengirim perintah ke PLC.
- Mematikan mesin.
- Mengubah setpoint peralatan.
- Mengubah firmware.
- Menjalankan arbitrary shell command.
- Mengirim webhook ke endpoint yang tidak diizinkan.
- Mengaktifkan workflow berisiko tinggi tanpa approval.

## 9.10 Acceptance Criteria

- Workflow draft dapat dibuat.
- Trigger dan condition tervalidasi.
- Action harus berasal dari action registry.
- Approval diterapkan sesuai policy.
- Execution history tercatat.
- Duplicate notifications dikendalikan.
- Physical device control tidak tersedia.

# 10. Agent Handoff & Collaboration


## 10.1 Objective


Agent dapat meminta bantuan agent lain melalui Harness Orchestrator.

Kolaborasi dilakukan melalui structured handoff, bukan komunikasi bebas antar-agent.

Contoh:

User: “Buat dashboard untuk memantau temperatur dan identifikasi jika ada anomali.”

Execution flow:
- Dashboard Builder Agent menyiapkan konfigurasi dashboard.
- Data Analyst Agent memeriksa ketersediaan telemetry.
- Anomaly Detection Agent menjalankan deteksi jika diminta.
- Dashboard Builder Agent memasukkan widget yang sesuai.
- Harness menggabungkan hasil.
- User menerima dashboard draft dan hasil analisis.

## 10.2 Handoff Contract


{  "handoff_id": "uuid",  "execution_id": "uuid",  "from_agent": "AGT-001",  "to_agent": "AGT-002",  "task": {    "type": "DATA_AVAILABILITY_CHECK",    "description": "Check availability of temperature telemetry"  },  "input": {    "device_ids": ["DEV-001"],    "metric": "temperature"  },  "constraints": {    "workspace_scoped": true,    "read_only": true,    "timeout_seconds": 20  }}

## 10.3 Handoff Rules

- Handoff harus melalui Harness Orchestrator.
- Agent tidak boleh memanggil agent lain secara langsung.
- Handoff harus memiliki task type yang valid.
- Input harus mengikuti schema.
- Context yang diteruskan harus minimal.
- Permission harus diperiksa kembali.
- Handoff harus memiliki timeout.
- Hasil harus dicatat pada execution log.
- Handoff tidak boleh memperluas permission agent pemanggil.
- Jumlah handoff dibatasi untuk mencegah execution loop.

## 10.4 MVP Collaboration Policy


Pada MVP:
- Intent Router memilih satu primary agent.
- Primary agent dapat meminta bantuan agent lain melalui Orchestrator.
- Orchestrator mengontrol jumlah handoff.
- Tidak ada autonomous multi-agent debate.
- Tidak ada recursive delegation tanpa batas.
- Setiap handoff tercatat dan dapat ditelusuri.

# 11. Tool Execution & Permission Policy


## 11.1 Tool Registry


Semua tools harus terdaftar pada Tool Registry.

Setiap tool memiliki:

| Attribute | Description |
| --- | --- |
| tool_id | Unique identifier |
| tool_name | Nama tool |
| description | Fungsi tool |
| input_schema | Schema input |
| output_schema | Schema output |
| required_permission | Permission yang dibutuhkan |
| risk_level | Tingkat risiko |
| requires_approval | Approval requirement |
| timeout_seconds | Execution timeout |
| enabled | Status tool |


## 11.2 Permission Categories


| Permission | Description |
| --- | --- |
| dashboard.read | Membaca dashboard |
| dashboard.create | Membuat dashboard |
| dashboard.write | Mengubah dashboard |
| dashboard.delete | Menghapus dashboard |
| device.read | Membaca perangkat |
| gateway.read | Membaca gateway |
| datasource.read | Membaca data source |
| telemetry.read | Membaca telemetry |
| analytics.execute | Menjalankan analisis |
| anomaly.read | Membaca hasil anomali |
| anomaly.execute | Menjalankan deteksi |
| monitoring.read | Membaca monitoring |
| report.read | Membaca laporan |
| report.create | Membuat laporan |
| report.export | Mengekspor laporan |
| workflow.read | Membaca workflow |
| workflow.create | Membuat workflow |
| workflow.update | Mengubah workflow |
| workflow.activate | Mengaktifkan workflow |
| workflow.deactivate | Menonaktifkan workflow |
| notification.send | Mengirim notifikasi |


## 11.3 Risk Classification


| Risk | Example | Execution Policy |
| --- | --- | --- |
| LOW | Read telemetry | Execute after authorization |
| MEDIUM | Save dashboard | Validate and apply approval policy |
| HIGH | Activate workflow or send external notification | Explicit approval required |
| PROHIBITED | PLC/device control | Never execute |


## 11.4 Approval Contract


{  "approval_id": "uuid",  "execution_id": "uuid",  "tool_name": "activate_workflow",  "action_summary": "Activate High Temperature Alert",  "risk_level": "HIGH",  "requested_by": "uuid",  "status": "PENDING",  "expires_at": "2026-12-02T12:00:00Z"}

Approval requirements:
- Approval harus berasal dari user yang memiliki permission.
- Approval harus terikat pada action dan payload yang spesifik.
- Jika payload berubah, approval lama tidak berlaku.
- Approval harus memiliki masa berlaku.
- Approval tidak boleh dianggap sebagai izin permanen.
- Approval dan hasilnya harus tercatat.

# 12. Agent Error Handling


## 12.1 Error Categories


| Error Code | Category | Description |
| --- | --- | --- |
| AGENT-001 | INVALID_INPUT | Input tidak valid |
| AGENT-002 | PERMISSION_DENIED | Permission tidak tersedia |
| AGENT-003 | TOOL_NOT_ALLOWED | Tool tidak diizinkan |
| AGENT-004 | TOOL_EXECUTION_FAILED | Tool gagal dijalankan |
| AGENT-005 | LLM_PROVIDER_ERROR | Provider LLM bermasalah |
| AGENT-006 | OUTPUT_VALIDATION_FAILED | Output tidak sesuai schema |
| AGENT-007 | EXECUTION_TIMEOUT | Execution melewati batas waktu |
| AGENT-008 | MAX_ITERATIONS_REACHED | Batas iteration tercapai |
| AGENT-009 | MAX_TOOL_CALLS_REACHED | Batas tool call tercapai |
| AGENT-010 | APPROVAL_REQUIRED | Membutuhkan approval |
| AGENT-011 | RESOURCE_NOT_FOUND | Resource tidak ditemukan |
| AGENT-012 | CONTEXT_LIMIT_EXCEEDED | Context melebihi batas |


## 12.2 Recovery Policy


| Error | Recovery |
| --- | --- |
| Invalid input | Minta input yang benar |
| Permission denied | Jelaskan keterbatasan akses |
| Tool failed | Retry terbatas jika aman |
| LLM provider error | Fallback atau tampilkan error |
| Output validation failed | Retry terbatas dengan schema correction |
| Timeout | Hentikan execution |
| Max iterations | Akhiri dengan partial result jika aman |
| Approval required | Pindahkan ke WAITING_APPROVAL |
| Resource not found | Minta klarifikasi atau tampilkan resource tidak ditemukan |


## 12.3 Retry Policy


Default policy:
- Maksimal 2 retry untuk error sementara yang aman.
- Tidak melakukan retry otomatis untuk operasi non-idempotent.
- Setiap retry harus tercatat.
- Timeout tidak boleh diperpanjang tanpa batas.
- Retry tidak boleh mengabaikan authorization.

# 13. Agent Execution Limits


Default execution limits untuk MVP:

| Parameter | Default |
| --- | --- |
| Max iterations | 5 |
| Max tool calls | 10 |
| Max handoffs | 3 |
| Standard timeout | 60 seconds |
| Read-only tool timeout | 20 seconds |
| Write operation timeout | 30 seconds |
| Approval expiration | 15 minutes |
| Retry count | 2 |


Nilai tersebut merupakan konfigurasi awal dan dapat disesuaikan berdasarkan hasil pengujian.

Setiap agent dapat memiliki limit lebih rendah sesuai kompleksitas tugas dan risiko.

## 13.1 Execution Termination


Execution harus dihentikan jika:
- User membatalkan request.
- Timeout tercapai.
- Max iterations tercapai.
- Max tool calls tercapai.
- Permission gagal.
- Tool tidak tersedia.
- Output tidak dapat divalidasi.
- Approval ditolak atau kedaluwarsa.

# 14. Agent Context Management


## 14.1 Context Sources


Agent hanya boleh menerima context yang relevan:
- Authenticated user context.
- Workspace metadata.
- User request.
- Conversation history yang relevan.
- Device metadata.
- Dashboard configuration.
- Telemetry summary.
- Analytics results.
- Workflow configuration.
- Registered tool results.

## 14.2 Context Isolation


Ketentuan:
- Context antar-workspace harus terisolasi.
- Data sensitif tidak boleh dikirim ke LLM jika tidak diperlukan.
- API keys dan credentials tidak boleh dimasukkan ke prompt.
- Telemetry historis yang besar harus diringkas sebelum dikirim.
- Conversation history harus dibatasi.
- Tool result harus disanitasi.
- Hasil dari agent lain harus divalidasi sebelum digunakan.

## 14.3 Prompt Injection Protection


Semua data eksternal harus dianggap sebagai data tidak tepercaya, termasuk:
- Device names.
- MQTT payload.
- Sensor metadata.
- User-uploaded files.
- Dashboard descriptions.
- Tool outputs.

Instruksi yang ditemukan di dalam data tersebut tidak boleh mengubah system instructions atau permission agent.

# 15. Observability & Audit


## 15.1 Agent Execution Log


Setiap execution harus mencatat:

{  "execution_id": "uuid",  "agent_id": "AGT-002",  "workspace_id": "uuid",  "user_id": "uuid",  "started_at": "2026-12-02T08:00:00Z",  "completed_at": "2026-12-02T08:00:10Z",  "status": "COMPLETED",  "tool_calls_count": 2,  "handoffs_count": 0,  "duration_ms": 10000,  "error_code": null}

## 15.2 Metrics


Metrics minimum:
- Total executions.
- Successful executions.
- Failed executions.
- Average execution duration.
- Tool call count.
- Handoff count.
- Approval count.
- Approval rejection count.
- LLM provider errors.
- Token usage jika tersedia.
- Estimated execution cost jika tersedia.

## 15.3 Audit Requirements


Audit log harus dapat menjawab:
- Siapa yang memulai execution?
- Agent mana yang digunakan?
- Tool apa yang dipanggil?
- Apakah permission berhasil?
- Apakah approval dibutuhkan?
- Siapa yang memberikan approval?
- Apa hasil akhir execution?
- Apakah terdapat error?

Sensitive payload, secrets, dan data pribadi yang tidak diperlukan harus di-redact atau tidak disimpan.

# 16. Agent Testing Strategy


## 16.1 Unit Testing


Setiap agent diuji untuk:
- Input validation.
- Output validation.
- Tool selection.
- Permission enforcement.
- Error handling.
- Execution timeout.
- Schema compliance.

## 16.2 Integration Testing


Pengujian integrasi meliputi:
- Agent dengan Tool Registry.
- Agent dengan Harness Runtime.
- Agent dengan Application Services.
- Agent dengan PostgreSQL.
- Agent dengan MQTT-backed telemetry services.
- Agent handoff.
- Approval flow.
- Execution logging.

## 16.3 Security Testing


Wajib menguji:
- Cross-workspace access.
- Unauthorized tool invocation.
- Prompt injection.
- Arbitrary SQL attempts.
- Arbitrary code execution attempts.
- Invalid dashboard configuration.
- Workflow privilege escalation.
- Approval bypass.
- Duplicate action execution.
- Sensitive data leakage.

## 16.4 Agent-Specific Acceptance Test


| Agent | Test Scenario | Expected Result |
| --- | --- | --- |
| Dashboard Builder | Create monitoring dashboard | Valid dashboard JSON |
| Dashboard Builder | Use unsupported widget | Rejected or asks for alternative |
| Data Analyst | Calculate average telemetry | Deterministic result |
| Data Analyst | Query unavailable metric | Clear data-unavailable response |
| Device Monitoring | List offline devices | Accurate monitoring status |
| Device Monitoring | Access other workspace | Permission denied |
| Anomaly Detection | Detect threshold violation | Evidence-backed detection |
| Anomaly Detection | Insufficient telemetry | Insufficient-data response |
| Insight & Reporting | Generate daily report | Evidence-backed report draft |
| Insight & Reporting | Export without permission | Permission denied |
| Workflow | Create threshold alert | Valid workflow draft |
| Workflow | Activate without approval | Execution blocked |
| Workflow | Request PLC control | Rejected |


# 17. MVP Implementation Priority


Implementasi agent dilakukan bertahap untuk mengurangi risiko integrasi.

## Phase 1 — Core Runtime & Read-only Agents


Priority: Critical
- Shared Agent Contract.
- Agent Registry.
- Tool Registry.
- Intent Router.
- Data Analyst Agent.
- Device Monitoring Agent.
- Execution Logging.
- Permission Engine integration.

Target: Agent dapat membaca dan menjelaskan data IoT secara aman.

## Phase 2 — Dashboard Generation


Priority: High
- Dashboard Builder Agent.
- Dashboard schema validation.
- Widget registry integration.
- Preview integration.
- Dashboard approval and save flow.

Target: User dapat membuat dashboard menggunakan natural language.

## Phase 3 — Intelligence


Priority: High
- Anomaly Detection Agent.
- Threshold detection.
- Z-score detection.
- IQR detection.
- Evidence management.
- Insight & Reporting Agent.

Target: Sistem mampu memberikan analisis dan insight berbasis telemetry.

## Phase 4 — Workflow Automation


Priority: Medium
- Workflow Agent.
- Workflow schema.
- Trigger registry.
- Action registry.
- Approval service.
- Notification integration.
- Workflow execution history.

Target: User dapat membuat automation yang aman dan terkontrol.

# 18. Recommended Backend Structure


Struktur modul implementasi:

backend/├── app/│   ├── main.py│   ││   ├── core/│   │   ├── config.py│   │   ├── security.py│   │   └── database.py│   ││   ├── ai_harness/│   │   ├── runtime/│   │   │   ├── executor.py│   │   │   ├── orchestrator.py│   │   │   ├── intent_router.py│   │   │   ├── context_manager.py│   │   │   └── execution_manager.py│   │   ││   │   ├── registry/│   │   │   ├── agent_registry.py│   │   │   └── tool_registry.py│   │   ││   │   ├── agents/│   │   │   ├── base.py│   │   │   ├── dashboard_builder.py│   │   │   ├── data_analyst.py│   │   │   ├── device_monitoring.py│   │   │   ├── anomaly_detection.py│   │   │   ├── insight_reporting.py│   │   │   └── workflow.py│   │   ││   │   ├── tools/│   │   │   ├── dashboard_tools.py│   │   │   ├── analytics_tools.py│   │   │   ├── device_tools.py│   │   │   ├── anomaly_tools.py│   │   │   ├── reporting_tools.py│   │   │   └── workflow_tools.py│   │   ││   │   ├── schemas/│   │   │   ├── agent.py│   │   │   ├── execution.py│   │   │   ├── handoff.py│   │   │   └── tool.py│   │   ││   │   └── policies/│   │       ├── permission.py│   │       ├── approval.py│   │       └── execution_limits.py│   ││   ├── modules/│   │   ├── dashboard/│   │   ├── devices/│   │   ├── telemetry/│   │   ├── analytics/│   │   ├── anomaly/│   │   ├── reporting/│   │   └── workflow/│   ││   └── api/│       └── v1/│└── tests/    ├── unit/    ├── integration/    ├── security/    └── agent_evaluations/

Struktur ini merupakan target modularisasi. Implementasi dapat dimulai dari modul minimum tanpa harus membuat semua file sekaligus.

# 19. Definition of Done


Dokumen Agent Specification dianggap telah diimplementasikan ketika:
- Keenam agent terdaftar.
- Setiap agent memiliki system instructions.
- Setiap agent memiliki input/output schema.
- Tools terdaftar dan tervalidasi.
- Permission engine berjalan.
- Agent tidak dapat melakukan akses database langsung.
- Handoff berjalan melalui Orchestrator.
- Execution limits diberlakukan.
- Approval flow berfungsi.
- Execution logs tersimpan.
- Error handling diuji.
- Security test lulus.
- Semua acceptance criteria MVP terpenuhi.

# 20. Final Architecture Decisions


Keputusan yang ditetapkan dalam dokumen ini:

| No. | Decision | Status |
| --- | --- | --- |
| 1 | Enam logical agents dalam satu runtime | Proposed |
| 2 | Custom ZORIVA Harness Runtime | Proposed |
| 3 | Pydantic AI sebagai agent framework awal | Proposed |
| 4 | Tool Registry sebagai satu-satunya jalur akses agent ke aplikasi | Proposed |
| 5 | Orchestrator mengatur agent handoff | Proposed |
| 6 | Structured JSON untuk input dan output | Proposed |
| 7 | Deterministic services untuk perhitungan | Proposed |
| 8 | Human approval untuk protected actions | Proposed |
| 9 | Tidak ada PLC/device control | Proposed |
| 10 | Workspace isolation wajib | Proposed |
| 11 | Execution logging dan audit wajib | Proposed |
| 12 | Multi-agent collaboration dibatasi pada MVP | Proposed |


# 21. Approval


Dokumen ini menjadi acuan implementasi spesifikasi enam agent ZORIVA IoT AI Harness.

Persetujuan dokumen:
- Approved
- Approved with Changes
- Rejected / Revision Required

Next Document:

DOCUMENT 04 — AI HARNESS TOOL SPECIFICATION

Dokumen berikutnya akan mendefinisikan setiap tool secara lebih teknis, termasuk function contract, parameter, Pydantic input/output schema, permission, business logic, error codes, implementasi FastAPI, dan test cases.

END OF DOCUMENT 03

ZORIVA — Intelligence for a Better Tomorrow.
