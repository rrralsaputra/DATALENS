# PRODUCT REQUIREMENTS DOCUMENT

## DataLens — AI-Powered Business Data Companion

**Version:** 1.0
**Status:** Final
**Product Type:** Web Application
**Target User:** UMKM / pengguna non-teknis
**Primary Language:** Bahasa Indonesia
**Frontend:** React + Vite + Tailwind CSS + Recharts
**Backend:** Python + FastAPI + Pandas
**Database & Authentication:** Supabase PostgreSQL + Supabase Auth
**AI Engine:** Google Gemini API
**Target Dataset:** Maksimum 5.000 baris per analisis

---

# 1. PRODUCT OVERVIEW

## 1.1 Product Vision

**DataLens** adalah platform analitik bisnis berbasis AI yang membantu pemilik UMKM dan pengguna non-teknis mengubah data transaksi mentah menjadi insight bisnis yang mudah dipahami dan dapat ditindaklanjuti.

DataLens tidak dirancang sebagai dashboard analitik korporat yang penuh angka, istilah teknis, dan konfigurasi rumit.

Sebaliknya, DataLens menggunakan pendekatan  **human-centric analytics** :

> **DataLens membuat pengguna memahami data tanpa harus terlebih dahulu memahami analitik.**

Pengguna cukup mengunggah data transaksi, memeriksa rekomendasi perbaikan yang diberikan sistem, kemudian DataLens secara otomatis menghasilkan ringkasan metrik, visualisasi, narasi bisnis, dan ruang percakapan melalui fitur  **Ask Your Data** .

---

# 2. PROBLEM STATEMENT

Pemilik UMKM sering memiliki data transaksi dalam bentuk Excel atau CSV, tetapi tidak memiliki kemampuan atau waktu untuk mengubah data tersebut menjadi informasi bisnis.

Masalah utama:

1. Data transaksi sering memiliki format yang tidak konsisten.
2. Pengguna tidak memahami rumus statistik atau teknik analisis data.
3. Dashboard bisnis konvensional menggunakan istilah dan visualisasi yang terasa teknis.
4. Pengguna kesulitan mengetahui pertanyaan apa yang sebenarnya dapat dijawab dari data mereka.
5. Penggunaan AI secara langsung terhadap data mentah berisiko menghasilkan angka atau kesimpulan yang tidak dapat diverifikasi.

DataLens menyelesaikan masalah tersebut dengan menggabungkan:

**Data Cleaning → Deterministic Analytics → Visualization → AI Explanation → Conversational Analysis**

---

# 3. PRODUCT GOALS

## 3.1 User Goals

DataLens harus memungkinkan pengguna:

* Mengunggah data transaksi tanpa coding.
* Mengetahui apakah data mereka memiliki masalah.
* Mengonfirmasi atau menolak rekomendasi perbaikan data.
* Mendapatkan dashboard otomatis.
* Memahami performa bisnis melalui bahasa sederhana.
* Bertanya kepada data menggunakan bahasa natural.
* Mendapatkan jawaban yang berdasarkan hasil perhitungan aktual.

## 3.2 Academic Goals

Produk harus menunjukkan implementasi:

* Full-stack web development.
* REST API.
* Database relational.
* Authentication dan authorization.
* Data processing menggunakan Pandas.
* Generative AI.
* Human-in-the-loop interaction.
* Data visualization.
* UX/UI tingkat lanjut.
* Security melalui Row Level Security.
* Evaluasi usability dan akurasi sistem.

---

# 4. NON-GOALS

Agar scope tetap realistis, DataLens **tidak bertujuan** menjadi:

* ERP.
* Sistem kasir/POS.
* Sistem akuntansi.
* Sistem forecasting kompleks.
* Sistem inventory management.
* Platform business intelligence enterprise.
* Pengganti akuntan atau konsultan bisnis.
* Sistem machine learning untuk prediksi harga saham atau investasi.

Fitur-fitur tersebut berada di luar MVP.

---

# 5. TARGET USER

## Primary Persona — Pemilik UMKM

**Profil:**

* Pemilik toko kecil/menengah.
* Admin penjualan.
* Manajer retail.
* Pengguna Excel dasar.
* Tidak memiliki latar belakang data science.

**Behavior:**

* Menyimpan transaksi di Excel/CSV.
* Mengetahui produk yang dijual tetapi tidak selalu mengetahui pola penjualannya.
* Lebih nyaman dengan bahasa sehari-hari daripada istilah statistik.

**Pain Points:**

> "Saya punya datanya, tapi tidak tahu harus melihat apa."

> "Excel saya penuh angka dan saya bingung mana yang penting."

> "Saya cuma ingin tahu bisnis saya sedang bagus atau tidak."

---

# 6. CORE VALUE PROPOSITION

### Before DataLens

```
Excel
  ↓
Bingung
  ↓
Manual cleaning
  ↓
Rumus
  ↓
Pivot table
  ↓
Chart
  ↓
Interpretasi sendiri
```

### With DataLens

```
Upload Data
     ↓
DataLens memeriksa data
     ↓
User mengonfirmasi perbaikan
     ↓
Dashboard otomatis
     ↓
AI menjelaskan
     ↓
User bertanya
     ↓
DataLens membantu menemukan insight
```

---

# 7. CORE USER JOURNEY

Core loop DataLens adalah:

> **UPLOAD → CHECK → CONFIRM → UNDERSTAND → ASK → ACT**

## Step 1 — Upload

Pengguna mengunggah file CSV atau XLSX.

## Step 2 — Check

Backend melakukan profiling terhadap dataset:

* jumlah baris
* jumlah kolom
* tipe data
* missing values
* duplicate records
* format tanggal
* nilai numerik
* kategori yang tidak konsisten
* kandidat kolom transaksi

## Step 3 — Confirm

Sistem menampilkan rekomendasi perubahan kepada pengguna.

AI tidak boleh mengubah data ambigu tanpa persetujuan pengguna.

## Step 4 — Understand

Sistem menghasilkan:

* KPI
* grafik
* insight
* AI narrative

## Step 5 — Ask

Pengguna dapat bertanya menggunakan bahasa natural.

Contoh:

> "Produk apa yang paling laku?"

> "Kenapa pendapatan bulan ini naik?"

> "Bulan mana penjualannya paling tinggi?"

## Step 6 — Act

Insight diarahkan menjadi informasi yang dapat digunakan pengguna untuk mengambil keputusan bisnis.

---

# 8. FUNCTIONAL REQUIREMENTS

## F1 — Authentication & Workspace

### Description

Pengguna dapat membuat akun dan memiliki ruang kerja pribadi untuk menyimpan analisis.

### Requirements

* Register.
* Login.
* Logout.
* Session persistence.
* Protected routes.
* Dataset hanya dapat diakses oleh pemiliknya.
* Analisis terhubung dengan user/workspace.

### Acceptance Criteria

* User yang belum login tidak dapat mengakses dataset pribadi.
* User A tidak dapat membaca dataset User B.
* Session tetap aktif setelah refresh.
* Logout mengakhiri session.

Supabase Auth digunakan sebagai authentication layer dan PostgreSQL RLS digunakan sebagai authorization layer. RLS harus diterapkan pada tabel yang terekspos melalui API.

---

# F2 — Upload & Data Profiling

## Description

Pengguna dapat mengunggah file transaksi dan sistem melakukan pemeriksaan otomatis sebelum analisis.

### Supported Input

* `<span>.csv</span>`
* `<span>.xlsx</span>`

### Maximum Dataset

* 5.000 rows untuk MVP.
* Batas ukuran file ditentukan pada implementation stage.

### System Processing

Backend menggunakan Pandas untuk:

1. membaca file
2. mendeteksi kolom
3. mengidentifikasi tipe data
4. menghitung missing values
5. mendeteksi duplicate
6. mendeteksi format tanggal
7. mendeteksi nilai numerik yang tidak valid
8. mendeteksi kategori yang mirip
9. membuat data profile

### Output

Contoh:

> **Data kamu sudah masuk. Aku menemukan 4.827 transaksi dari 7 kolom.**

> Ada 3 hal yang sebaiknya kamu cek sebelum kita mulai analisis.

---

# F3 — Human-in-the-Loop Data Validation

## Description

Sistem memberikan rekomendasi perbaikan data, tetapi keputusan akhir tetap berada pada pengguna.

### Types of Issues

#### A. Missing Value

Contoh:

> 14 transaksi tidak memiliki nama produk.

Action:

* Isi manual
* Abaikan
* Tandai sebagai tidak diketahui

#### B. Duplicate

Contoh:

> Kami menemukan 8 transaksi yang terlihat sama.

Action:

* Hapus duplicate
* Biarkan

#### C. Inconsistent Category

Contoh:

```
Kopi Susu
kopi susu
Kopi susu 
```

Sistem:

> "Tiga nama ini terlihat seperti produk yang sama. Mau kita samakan?"

Action:

* Gabungkan
* Biarkan berbeda

#### D. Invalid Numeric Value

Contoh:

```
harga = "lima belas ribu"
```

Sistem:

> "Kolom harga punya beberapa nilai yang belum bisa dibaca sebagai angka."

Action:

* Perbaiki
* Edit manual
* Lewati

### Principle

> **AI boleh menyarankan. User yang memutuskan.**

---

# F4 — Interactive Data Table

## Description

Pengguna dapat melihat dan mengedit data sebelum analisis final.

### Requirements

Table harus mendukung:

* pagination
* sorting
* search
* inline editing
* date input
* numeric validation
* dropdown untuk kategori jika memungkinkan
* visual indication untuk data bermasalah

### UX Principle

Tabel tidak boleh terasa seperti spreadsheet enterprise yang kompleks.

Microcopy:

> **"Ada beberapa bagian yang perlu kamu cek."**

bukan:

> "Validation errors detected."

---

# F5 — Automatic Analytics

## Description

Setelah data tervalidasi, backend menghasilkan analytical dataset.

### Required Metrics

Jika kolom tersedia:

* Total Revenue
* Total Transactions
* Total Units Sold
* Average Transaction Value
* Top Product
* Top Category
* Revenue Growth

Tidak semua KPI harus muncul apabila dataset tidak memiliki kolom yang diperlukan.

### Important Rule

**Perhitungan angka tidak dilakukan oleh LLM.**

Backend harus menghitung angka menggunakan deterministic logic/Pandas.

Contoh:

```
Revenue = SUM(total)

Units Sold = SUM(quantity)

Transactions = COUNT(transaction_id)

Average Transaction Value =
Revenue / Transactions
```

Gemini hanya menerima hasil analisis terstruktur untuk membantu interpretasi.

---

# F6 — Automatic Visualization

## Description

Sistem memilih visualisasi berdasarkan struktur data.

### Rules

#### Time + Numeric

→ Line Chart

Contoh:

```
Tanggal + Revenue
```

#### Category + Numeric

→ Bar Chart

Contoh:

```
Produk + Revenue
```

#### Category + Category

→ Bar / grouped chart jika relevan.

### Dashboard Principle

Chart selection harus menggunakan  **rule-based analytical logic** , bukan menyerahkan seluruh keputusan kepada LLM.

---

# F7 — AI Data Storyteller

## Description

DataLens menghasilkan narasi bisnis berdasarkan hasil analisis yang telah dihitung backend.

### Example

Input:

```
Revenue:
January = 18M
February = 21M
March = 24M
```

Output:

> **"Penjualanmu terlihat semakin sehat dalam tiga bulan terakhir. Pendapatan naik konsisten dari Januari sampai Maret, dengan kenaikan sekitar 33% dari awal periode. Pertumbuhan paling besar terjadi pada produk Kopi Susu."**

### Requirements

Narrative harus:

* Bahasa Indonesia.
* Natural.
* Tidak terlalu formal.
* Tidak menggunakan istilah statistik tanpa penjelasan.
* Tidak mengarang angka.
* Tidak memberikan klaim yang tidak berasal dari dataset.
* Menyebutkan data pendukung ketika membuat kesimpulan.

---

# F8 — Ask Your Data

## Description

User dapat mengajukan pertanyaan menggunakan bahasa natural.

### Example Questions

> "Produk apa yang paling laku?"

> "Berapa total pendapatan bulan lalu?"

> "Apa yang berubah dibanding bulan sebelumnya?"

> "Produk mana yang penjualannya turun?"

> "Kapan penjualan paling tinggi?"

### Architecture

```
User Question
      ↓
Gemini
      ↓
Structured Intent
      ↓
Backend Validation
      ↓
Pandas / Analytics Engine
      ↓
Calculated Result
      ↓
Gemini
      ↓
Natural Language Answer
```

Gemini  **tidak boleh membuat angka sendiri** .

### Example Internal Intent

```
{
  "metric": "revenue",
  "dimension": "product",
  "operation": "top",
  "limit": 5
}
```

Backend menjalankan operasi tersebut.

Kemudian Gemini menjelaskan hasilnya kepada user.

### Context

Chat session menyimpan:

* current dataset
* previous questions
* previous answers
* relevant analytical context

Context tidak boleh mengubah angka hasil backend.

---

# F9 — Chat History

Pengguna dapat melihat pertanyaan sebelumnya dalam sesi analisis.

Contoh:

```
User:
Produk apa yang paling laku?

AI:
Kopi Susu...

User:
Kalau bulan lalu?

AI:
Bulan lalu...
```

Sistem mempertahankan konteks percakapan selama dataset yang sama masih aktif.

---

# F10 — Dashboard Customization

### MVP

User dapat:

* hide/show widget
* mengatur urutan beberapa widget utama

### Post-MVP

Full drag-and-drop dashboard builder.

**Catatan:** full free-form dashboard builder tidak menjadi prioritas MVP karena tidak meningkatkan core value sebesar fitur analisis.

---

# F11 — PDF Report

Pengguna dapat mengekspor hasil analisis menjadi laporan PDF.

### Minimum Content

* nama dataset
* periode data
* KPI
* grafik utama
* AI summary
* insight utama

PDF harus dapat dibaca tanpa membuka aplikasi.

---

# F12 — Error & Empty States

DataLens tidak menampilkan error teknis kepada pengguna kecuali diperlukan.

### Technical

```
500 Internal Server Error
```

### User-facing

> **"Wah, sepertinya ada sedikit gangguan di sini. Data kamu tetap aman. Coba lagi, ya."**

Error internal tetap dicatat untuk debugging.

### Example Error States

**Network**

> "Koneksinya lagi ngambek. Santai, data kamu aman kok. Kita coba lagi, ya."

**Invalid File**

> "File ini belum bisa kami baca. Coba gunakan CSV atau XLSX, ya."

**Empty Dataset**

> "File-nya sudah masuk, tapi belum ada transaksi yang bisa kita analisis."

**Unsupported Data**

> "Kayaknya struktur data ini belum cocok untuk analisis transaksi."

---

# 9. UI/UX REQUIREMENTS

## 9.1 Design Direction

DataLens harus memiliki visual identity yang:

* human
* warm
* editorial
* modern
* approachable
* organic

Tidak boleh terlihat seperti software enterprise tradisional.

---

# 9.2 Typography

### Heading

Menggunakan serif/display font.

Recommended:

* Fraunces
* Lora
* Playfair Display

### Body

Menggunakan clean sans-serif.

Recommended:

* Plus Jakarta Sans
* DM Sans

**Inter dan Roboto tidak digunakan sebagai primary typography.**

---

# 9.3 Visual Assets

Tidak menggunakan:

* corporate Memphis
* generic AI illustrations
* glossy 3D assets
* stock illustration yang terlalu generik
* iconography yang terlalu kaku

Jika menggunakan photography:

* manusia nyata
* natural lighting
* editorial feel
* tidak terlihat seperti AI-generated stock imagery

---

# 9.4 Layout

Menggunakan  **structured asymmetry** .

Asymmetry tidak boleh mengorbankan usability.

Hierarchy tetap harus jelas:

```
Primary insight
      ↓
Supporting metrics
      ↓
Visualization
      ↓
Explanation
      ↓
Detailed data
```

---

# 9.5 Microcopy

Bahasa harus terdengar seperti manusia.

### Upload

**"Yuk, Mulai Analisis!"**

### Save

**"Simpan Dulu"**

### Close

**"Oke, Paham"**

### Skip

**"Lewati dulu"**

### Empty state

> "Belum ada analisis di sini. Yuk, masukkan data pertamamu."

### Principle

Microcopy harus:

> **friendly tetapi tetap jelas.**

Jangan sampai bahasa yang terlalu playful membuat user tidak memahami fungsi tombol.

---

# 10. ACCESSIBILITY & USABILITY

Walaupun desain bersifat eksperimental, fungsi dasar harus tetap mudah dipahami.

Requirements:

* contrast yang cukup
* readable font size
* keyboard-accessible controls
* visible focus state
* button labels tidak hanya bergantung pada icon
* chart memiliki title dan contextual explanation
* color tidak menjadi satu-satunya indikator status

---

# 11. DATA MODEL

Minimal database schema:

```
users
  │
  └── workspaces
          │
          ├── datasets
          │       │
          │       ├── dataset_columns
          │       └── dataset_rows
          │
          ├── analyses
          │       ├── metrics
          │       ├── charts
          │       └── insights
          │
          └── conversations
                  └── messages
```

## Suggested Tables

### profiles

```
id
user_id
name
created_at
```

### workspaces

```
id
owner_id
name
created_at
```

### datasets

```
id
workspace_id
name
original_filename
row_count
column_count
status
schema_json
created_at
updated_at
```

### dataset_rows

```
id
dataset_id
row_number
data_jsonb
created_at
```

### analyses

```
id
dataset_id
status
summary_json
created_at
```

### conversations

```
id
dataset_id
created_at
```

### messages

```
id
conversation_id
role
content
metadata_jsonb
created_at
```

JSONB digunakan untuk menyimpan struktur data yang bersifat fleksibel, tetapi data yang membutuhkan filtering/query rutin tetap harus dipertimbangkan untuk disimpan dalam struktur relational yang sesuai.

---

# 12. SYSTEM ARCHITECTURE

```
┌──────────────────────────┐
│        React App         │
│                          │
│ Dashboard               │
│ Upload                  │
│ Data Table              │
│ Ask Your Data            │
└────────────┬─────────────┘
             │
             │ REST API
             ↓
┌──────────────────────────┐
│       FastAPI            │
│                          │
│ Auth Validation          │
│ Upload Processing        │
│ Data Profiling           │
│ Analytics Engine         │
│ AI Orchestration         │
│ PDF Generation           │
└───────┬───────────┬──────┘
        │           │
        ↓           ↓
┌────────────┐  ┌──────────────┐
│ Supabase   │  │ Gemini API   │
│ PostgreSQL │  │              │
│ Auth       │  │ Interpretation│
│ RLS        │  │ Q&A           │
└────────────┘  └──────────────┘
```

---

# 13. AI ARCHITECTURE

AI digunakan pada tiga area utama:

## 13.1 Data Interpretation

Gemini membantu memahami konteks dan struktur pertanyaan.

## 13.2 Narrative Generation

Gemini mengubah hasil analisis menjadi bahasa manusia.

## 13.3 Natural Language Query

Gemini mengubah pertanyaan pengguna menjadi structured analytical intent.

### AI Boundary

Gemini  **tidak menjadi source of truth untuk angka** .

Source of truth:

> **Backend analytical engine.**

AI:

> **Interpretation layer.**

---

# 14. SECURITY REQUIREMENTS

## Authentication

Supabase Auth digunakan untuk authentication.

## Authorization

Supabase PostgreSQL RLS digunakan untuk memastikan user hanya dapat mengakses data yang menjadi haknya. RLS bekerja pada level row dan harus dikombinasikan dengan PostgreSQL grants yang sesuai.

## API Keys

Gemini API key:

* tidak boleh berada di frontend
* disimpan sebagai environment secret
* hanya digunakan oleh backend

Supabase secret/service-role key juga tidak boleh diekspos ke browser karena dapat melewati RLS. Frontend menggunakan publishable key dengan RLS yang dikonfigurasi dengan benar.

## Data Isolation

User A tidak boleh:

* membaca dataset User B
* mengubah dataset User B
* menghapus dataset User B
* mengakses conversation User B

---

# 15. PERFORMANCE REQUIREMENTS

Target MVP:

### Dataset

* hingga 5.000 rows

### Upload

Target:

> ≤ 5 detik untuk parsing dataset normal.

### Dashboard

Target:

> ≤ 8 detik dari dataset tervalidasi hingga dashboard tersedia.

### Chat

Target:

> feedback/loading state muncul segera setelah user mengirim pertanyaan.

AI response time dapat bervariasi berdasarkan API.

### Loading Experience

Loading tidak hanya menggunakan spinner.

Contoh:

> "Lagi membaca pola penjualanmu..."

> "Sebentar, aku sedang mencari hal yang menarik..."

---

# 16. CACHING STRATEGY

Untuk mengurangi pemrosesan berulang:

### Cache

* dataset schema
* profiling result
* calculated metrics
* generated dashboard configuration
* conversation context

Jika dataset tidak berubah, sistem tidak perlu menghitung ulang seluruh analytical result.

---

# 17. DATA INTEGRITY

Setiap analytical result harus dapat ditelusuri kembali ke dataset.

Contoh:

```
Insight:
Revenue meningkat 18%.

Source:
Revenue January = 20M
Revenue February = 23.6M

Calculation:
(23.6 - 20) / 20 × 100
= 18%
```

Dengan demikian, insight dapat diverifikasi.

---

# 18. SUCCESS METRICS

## Product Metrics

### 1. Time to First Insight

Target:

> ≤ 2 menit untuk dataset valid.

### 2. Task Completion

Target:

> ≥ 80% pengguna dapat mencapai dashboard tanpa bantuan.

### 3. Data Validation

Target:

> ≥ 70% rekomendasi koreksi yang valid diterima user dalam usability testing.

### 4. Analytical Accuracy

Target:

> ≥ 95% numerical answer sesuai dengan hasil backend pada test dataset.

### 5. AI Hallucination

Target:

> 0 fabricated numerical values pada predefined evaluation dataset.

### 6. Usability

Target:

> SUS score ≥ 75.

---

# 19. ACCEPTANCE CRITERIA MVP

MVP dianggap berhasil apabila:

### Upload

* [ ] CSV dapat diupload.
* [ ] XLSX dapat diupload.
* [ ] Dataset ≤ 5.000 rows dapat diproses.

### Validation

* [ ] Missing values terdeteksi.
* [ ] Duplicate terdeteksi.
* [ ] Format data diperiksa.
* [ ] User dapat menerima/menolak rekomendasi.

### Analytics

* [ ] KPI berhasil dihitung.
* [ ] Revenue berhasil dihitung jika kolom tersedia.
* [ ] Top product berhasil dihitung jika data tersedia.
* [ ] Trend berhasil dihitung jika terdapat date column.

### Dashboard

* [ ] Chart otomatis dibuat.
* [ ] Chart sesuai tipe data.
* [ ] Dashboard menampilkan narrative.

### AI

* [ ] Narrative menggunakan hasil backend.
* [ ] Ask Your Data dapat menjawab pertanyaan numerik.
* [ ] Jawaban tidak mengarang angka.
* [ ] Conversation context bekerja.

### Security

* [ ] Authentication bekerja.
* [ ] Protected route bekerja.
* [ ] RLS aktif.
* [ ] User tidak dapat mengakses dataset user lain.
* [ ] API secret tidak berada di frontend.

### UX

* [ ] Loading state tersedia.
* [ ] Error state tersedia.
* [ ] Empty state tersedia.
* [ ] Microcopy konsisten.
* [ ] Responsive layout tersedia.

---

# 20. MVP PRIORITY

## P0 — MUST HAVE

1. Authentication
2. Upload CSV/XLSX
3. Data profiling
4. Human-in-the-loop validation
5. Editable data table
6. Automatic KPI
7. Automatic chart
8. AI Data Storyteller
9. Ask Your Data
10. RLS
11. Error/loading states

## P1 — SHOULD HAVE

1. PDF export
2. Saved analysis
3. Chat history
4. Widget reorder
5. Advanced data correction

## P2 — NICE TO HAVE

1. Full drag-and-drop dashboard builder
2. Multiple workspace members
3. Scheduled reports
4. Forecasting
5. Advanced statistical analysis
6. External data integrations

---

# 21. RELEASE PLAN — 5 WEEKS

## WEEK 1 — FOUNDATION

### Backend

* FastAPI setup
* project architecture
* Pandas pipeline
* environment configuration

### Frontend

* React/Vite
* Tailwind
* typography
* design tokens
* routing

### Supabase

* project setup
* Auth
* database schema
* RLS

### Output

> Application skeleton + authentication + database foundation.

---

# WEEK 2 — DATA PIPELINE & MVP DASHBOARD

Implement:

* Upload
* CSV/XLSX parser
* Data profiling
* Dataset storage
* Basic table
* KPI calculation
* Chart generation

### Output

> Upload → Dashboard working without AI.

This milestone is critical.

---

# WEEK 3 — HUMAN-IN-THE-LOOP & AI STORYTELLER

Implement:

* anomaly detection
* correction recommendation
* user confirmation
* editable table
* Gemini integration
* AI narrative

### Output

> Upload → Check → Confirm → Dashboard → AI explanation.

---

# WEEK 4 — ASK YOUR DATA & SECURITY

Implement:

* natural language query
* structured intent
* backend analytical execution
* AI answer generation
* conversation history
* RLS testing
* error handling

### Output

> User can actually "talk to their data."

---

# WEEK 5 — PDF, POLISH & EVALUATION

Implement:

* PDF report
* responsive polish
* animation
* visual assets
* empty states
* usability testing
* performance testing
* AI accuracy evaluation
* deployment

### Output

> Production-ready academic MVP.

---

# 22. TESTING STRATEGY

## Unit Testing

Test:

* calculations
* date parsing
* data validation
* duplicate detection
* KPI generation
* chart selection

## Integration Testing

Test:

```
Upload
→ FastAPI
→ Pandas
→ Supabase
→ Analytics
→ Gemini
→ Response
```

## Security Testing

Test:

* unauthorized dataset access
* cross-user access
* invalid JWT
* RLS policies
* API secret exposure

Supabase recommends testing RLS policies for allowed and denied operations rather than assuming that enabling RLS alone proves the authorization model works.

## AI Evaluation

Create a fixed test dataset with known answers.

Example:

```
Question:
"Produk apa yang memiliki revenue terbesar?"

Expected:
"Kopi Susu — Rp15.200.000"
```

Compare AI output against backend ground truth.

---

# 23. DESIGN PRINCIPLES

DataLens follows five principles:

### 1. Human Before Data

User harus merasa dibantu, bukan diuji.

### 2. Explain Before Impress

Insight harus mudah dipahami sebelum terlihat canggih.

### 3. AI Suggests, Human Decides

AI tidak mengambil keputusan ambigu secara diam-diam.

### 4. Numbers Must Be Verifiable

Angka berasal dari analytical engine, bukan improvisasi LLM.

### 5. Beautiful, But Useful

Visual yang unik tidak boleh mengganggu scanning dan comprehension.

---

# 24. PRODUCT VOICE

DataLens berbicara seperti:

> **teman yang paham bisnis dan data.**

Bukan seperti:

> software enterprise.

### Voice

* warm
* concise
* clear
* confident
* conversational
* helpful

### Avoid

* jargon
* overly formal language
* robotic language
* excessive emoji
* childish wording

### Example

❌

> "Data preprocessing completed successfully."

✅

> "Datanya sudah siap. Sekarang kita lihat apa yang sebenarnya terjadi di bisnis kamu."

---

# 25. CURRENT AI MODEL POLICY

PRD tidak mengunci aplikasi pada  **Gemini 1.5 Flash** .

Implementasi menggunakan:

> **Google Gemini API dengan model yang aktif dan sesuai kebutuhan pada saat development/deployment.**

Hal ini disengaja karena model Gemini memiliki lifecycle/deprecation yang berubah; dokumentasi resmi Google saat ini menunjukkan beberapa generasi model lama sudah memiliki jadwal shutdown, sementara model generasi baru tersedia.

Model selection harus mempertimbangkan:

* latency
* cost
* structured output capability
* reasoning quality
* context capacity
* availability

---

# 26. FINAL PRODUCT DEFINITION

DataLens bukan sekadar:

> **"Dashboard dengan AI."**

DataLens adalah:

> **"AI-powered data companion yang membantu pengguna non-teknis memahami apa yang sedang terjadi pada bisnis mereka."**

Pengalaman inti:

```
┌───────────────┐
│ Upload Data   │
└───────┬───────┘
        ↓
┌────────────────┐
│ Data Check     │
│ & Correction   │
└───────┬────────┘
        ↓
┌────────────────┐
│ Analytics      │
│ Engine         │
└───────┬────────┘
        ↓
┌────────────────┐
│ Dashboard      │
│ + Charts       │
└───────┬────────┘
        ↓
┌────────────────┐
│ AI Storyteller │
└───────┬────────┘
        ↓
┌────────────────┐
│ Ask Your Data  │
└───────┬────────┘
        ↓
┌────────────────┐
│ Business       │
│ Insight        │
└────────────────┘
```

**North Star:**

> **Dari data mentah menjadi pemahaman bisnis dalam hitungan menit — tanpa coding, tanpa rumus, dan tanpa membuat pengguna merasa bodoh karena tidak paham data.**
>
