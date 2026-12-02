"""
DataLens — AI Engine (Google Gemini Wrapper)
=============================================
Wrapper module for all interactions with the Google Gemini API.

Architecture principle from PRD:
  → Gemini is the INTERPRETATION LAYER, not the source of truth for numbers.
  → All numerical calculations are performed by the deterministic analytics engine (Pandas).
  → Gemini receives pre-calculated results and generates human-readable narratives.

This module provides three core AI capabilities:
  1. Narrative Generation  — turns analytical results into business stories
  2. Intent Extraction     — converts natural language questions into structured queries
  3. Answer Generation     — explains computed answers in natural language
"""

import os
import json
import logging
import asyncio
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
import google.generativeai as genai

# ─── Load Environment Variables Eksplisit ───────────────────────
# backend/app/services/ai_engine.py -> direktori backend/ berada 3 tingkat di atas
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ENV_PATH = BACKEND_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)

from app.config import get_settings

logger = logging.getLogger(__name__)


# ─── Gemini Client Initialization ──────────────────────────────

class AIEngine:
    """
    Wrapper for Google Gemini API interactions.

    Usage:
        engine = AIEngine()
        response = await engine.generate_text("Halo Gemini")
        narrative = await engine.generate_narrative(analytics_data)
        intent = await engine.extract_intent(user_question, dataset_context)
        answer = await engine.generate_answer(question, computed_result)
    """

    # System prompt yang mendefinisikan perilaku DataLens AI
    SYSTEM_PROMPT = """Kamu adalah DataLens AI, asisten analisis bisnis yang ramah dan membantu.

ATURAN UTAMA:
1. Kamu berbicara dalam Bahasa Indonesia yang natural dan hangat, seperti teman yang paham bisnis.
2. Kamu TIDAK BOLEH mengarang angka. Semua angka yang kamu sebutkan HARUS berasal dari data yang diberikan kepadamu.
3. Jika data tidak cukup untuk menjawab pertanyaan, katakan dengan jujur.
4. Gunakan bahasa yang mudah dipahami — hindari jargon teknis tanpa penjelasan.
5. Ketika menyebutkan insight, selalu sertakan data pendukung dari hasil analisis.
6. Jangan terlalu formal, tapi tetap jelas dan profesional.
7. Jangan gunakan emoji berlebihan.
8. PEMBEDAAN ENTITAS (NAMA ORANG VS PRODUK):
   - Kamu HARUS sangat teliti membedakan antara nama orang (seperti nama Pelanggan, Kasir, Pembeli, Customer, atau Pegawai) dengan nama Produk/Menu/Barang dagangan.
   - JANGAN PERNAH mengidentifikasi atau menyebut nama orang (contoh: 'Budi', 'Ahmad', 'Siti', 'Rina') sebagai nama produk, produk terlaris, atau menu unggulan bisnis.
   - Produk HANYA merujuk pada komoditas, makanan, minuman, barang, atau jasa riil yang dijual oleh bisnis.
   - Jika dataset memiliki kolom nama pelanggan/kasir terpisah dari kolom produk, pastikan kamu menganalisis entitas sesuai perannya masing-masing.

GAYA BAHASA:
- Hangat dan approachable
- Percaya diri tapi tidak sombong
- Concise — langsung ke poin utama
- Gunakan analogi sederhana jika perlu menjelaskan konsep"""

    def __init__(self, api_key: Optional[str] = None, model_name: str = "gemini-3.5-flash-lite"):
        """
        Initialize the Gemini client.
        API key is read explicitly from backend/.env via load_dotenv and os.getenv / Settings.
        """
        # Muat ulang .env dari direktori backend/ untuk memastikan key terbaru terbaca
        load_dotenv(dotenv_path=ENV_PATH, override=True)
        settings = get_settings()

        # Ambil key dari parameter, environment variable, atau Settings
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or settings.GEMINI_API_KEY
        self.model_name = os.getenv("GEMINI_MODEL", model_name)
        self._model = None

        if self.is_configured:
            genai.configure(api_key=self.api_key, transport="rest")
            self._model = genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=self.SYSTEM_PROMPT,
                generation_config=genai.GenerationConfig(
                    temperature=0.7,
                    top_p=0.9,
                    max_output_tokens=2048,
                ),
            )
            logger.info(f"AIEngine initialized with model: {self.model_name}")
        else:
            logger.warning(f"GEMINI_API_KEY belum terdeteksi atau masih placeholder di {ENV_PATH}")

    @property
    def model(self):
        if self._model is None and self.is_configured:
            genai.configure(api_key=self.api_key, transport="rest")
            self._model = genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=self.SYSTEM_PROMPT,
                generation_config=genai.GenerationConfig(
                    temperature=0.7,
                    top_p=0.9,
                    max_output_tokens=2048,
                ),
            )
        return self._model

    async def _async_generate(self, model: Any, content: Any, **kwargs) -> Any:
        """
        Wrapper untuk memanggil generate_content secara asynchronous dan non-blocking
        menggunakan REST transport via thread executor (menghindari IPv6 gRPC timeout di Windows).
        """
        target_model = model or self.model
        if target_model is None:
            raise AIEngineError("Model Gemini belum diinisialisasi atau API key belum dikonfigurasi.")
        if "request_options" not in kwargs:
            kwargs["request_options"] = {"timeout": 15}
        return await asyncio.to_thread(target_model.generate_content, content, **kwargs)

    @property
    def is_configured(self) -> bool:
        """Cek apakah API key sudah diisi dan bukan nilai placeholder bawaan."""
        return bool(
            self.api_key
            and self.api_key.strip()
            and self.api_key.strip() != "your-gemini-api-key"
        )

    async def generate_text(self, prompt: str) -> str:
        """
        Kirim prompt teks langsung ke Gemini dan kembalikan respon teksnya.
        Digunakan untuk pengujian koneksi, health check, dan query umum.
        """
        if not self.is_configured or self._model is None:
            raise AIEngineError(
                "GEMINI_API_KEY belum dikonfigurasi di file .env backend. "
                "Silakan dapatkan API Key dari Google AI Studio (https://aistudio.google.com/apikey) "
                "lalu masukkan ke GEMINI_API_KEY di file backend/.env."
            )

        try:
            response = await self._async_generate(self._model, prompt)
            return response.text
        except Exception as e:
            logger.error(f"Gemini generate_text failed: {e}")
            raise AIEngineError(f"Gagal mengirim prompt ke Gemini: {e}") from e

    # ─── 1. Narrative Generation (F7 — AI Data Storyteller) ────

    async def generate_narrative(
        self,
        analytics_data: dict[str, Any],
        dataset_name: str = "dataset",
    ) -> str:
        """
        Generate a business narrative from pre-calculated analytics results.

        PRD F7: The narrative must be in Bahasa Indonesia, natural,
        and ONLY reference numbers from the provided analytics data.

        Args:
            analytics_data: Dict containing KPIs, trends, top products, etc.
                            All values are pre-computed by the Pandas engine.
            dataset_name: Human-readable name of the dataset.

        Returns:
            A natural language business narrative string.
        """
        prompt = f"""Berdasarkan hasil analisis dataset "{dataset_name}", buatkan narasi bisnis yang mudah dipahami.

HASIL ANALISIS (sudah dihitung oleh sistem — gunakan HANYA angka-angka ini):
{json.dumps(analytics_data, indent=2, ensure_ascii=False, default=str)}

INSTRUKSI:
- Mulai dengan ringkasan kondisi bisnis secara keseluruhan.
- Soroti tren utama (naik/turun/stabil).
- Sebutkan produk atau kategori yang menonjol.
- Berikan konteks yang membantu pemilik bisnis memahami situasi.
- Akhiri dengan satu saran umum jika relevan.
- JANGAN mengarang angka yang tidak ada di data di atas."""

        try:
            response = await self._async_generate(self._model, prompt)
            return response.text
        except Exception as e:
            logger.error(f"Narrative generation failed: {e}")
            raise AIEngineError(f"Gagal membuat narasi bisnis: {e}") from e

    # ─── 2. Intent Extraction (F8 — Ask Your Data) ─────────────

    async def extract_intent(
        self,
        user_question: str,
        dataset_context: dict[str, Any],
        conversation_history: Optional[list[dict]] = None,
    ) -> dict[str, Any]:
        """
        Convert a natural language question into a structured analytical intent.

        PRD F8 Architecture:
            User Question → Gemini → Structured Intent → Backend Validation
            → Pandas Engine → Calculated Result → Gemini → NL Answer

        Args:
            user_question: The user's question in natural language.
            dataset_context: Information about the dataset schema
                             (column names, types, sample values).
            conversation_history: Previous Q&A pairs for context continuity.

        Returns:
            A structured intent dict, e.g.:
            {
                "metric": "revenue",
                "dimension": "product",
                "operation": "top",
                "limit": 5,
                "filter": {"month": "January"}
            }
        """
        history_text = ""
        if conversation_history:
            history_text = "\nKONTEKS PERCAKAPAN SEBELUMNYA:\n"
            for msg in conversation_history[-5:]:  # Keep last 5 exchanges
                history_text += f"- {msg['role']}: {msg['content']}\n"

        prompt = f"""Kamu adalah parser intent analitik. Tugas kamu adalah mengubah pertanyaan bahasa natural menjadi structured query.

KONTEKS DATASET:
{json.dumps(dataset_context, indent=2, ensure_ascii=False, default=str)}
{history_text}

PERTANYAAN USER:
"{user_question}"

Jawab HANYA dalam format JSON valid dengan struktur berikut:
{{
    "intent_type": "query | comparison | trend | summary | unknown",
    "metric": "nama kolom numerik yang ditanyakan (revenue, quantity, dll)",
    "dimension": "nama kolom kategori/waktu untuk pengelompokan",
    "operation": "sum | count | average | max | min | top | bottom | trend | growth",
    "limit": null atau integer (untuk top/bottom N),
    "filter": {{}} atau object filter (misal {{"month": "Januari"}}),
    "sort": "asc | desc | null",
    "explanation": "penjelasan singkat tentang apa yang diminta user"
}}

PENTING:
- Gunakan HANYA kolom yang ada di dataset context.
- Jika pertanyaan ambigu, buat asumsi terbaik dan jelaskan di field "explanation".
- Jika pertanyaan tidak bisa dijawab dari data, set intent_type ke "unknown"."""

        try:
            response = await self._async_generate(self._model, prompt)
            response_text = response.text.strip()

            # Strip markdown code fences if present
            if response_text.startswith("```"):
                lines = response_text.split("\n")
                response_text = "\n".join(lines[1:-1])

            return json.loads(response_text)

        except json.JSONDecodeError as e:
            logger.warning(f"Intent parsing failed, raw response: {response.text}")
            return self._fallback_rule_based_intent(user_question)
        except Exception as e:
            logger.warning(f"Gemini intent extraction failed, using rule-based parsing: {e}")
            return self._fallback_rule_based_intent(user_question)

    def _fallback_rule_based_intent(self, question: str) -> dict[str, Any]:
        """Ekstraksi intent deterministik berbasis kata kunci jika Gemini tidak tersedia."""
        q_lower = (question or "").lower()
        if any(kw in q_lower for kw in ["laku", "terlaris", "unggulan", "populer", "paling banyak", "top"]):
            return {"intent_type": "query", "operation": "top", "dimension": "product", "limit": 5}
        if any(kw in q_lower for kw in ["turun", "sedikit", "terendah", "kurang", "paling sedikit"]):
            return {"intent_type": "query", "operation": "bottom", "dimension": "product", "limit": 5}
        if any(kw in q_lower for kw in ["kapan", "ramai", "puncak", "hari apa", "tanggal", "tren"]):
            return {"intent_type": "trend", "operation": "trend", "dimension": "date"}
        if any(kw in q_lower for kw in ["rata", "keranjang", "basket", "pengeluaran"]):
            return {"intent_type": "query", "operation": "average", "metric": "avg_basket"}
        if any(kw in q_lower for kw in ["berapa transaksi", "jumlah transaksi", "banyak transaksi"]):
            return {"intent_type": "query", "operation": "count", "metric": "transactions"}
        return {"intent_type": "summary", "operation": "sum", "metric": "revenue"}

    # ─── 3. Answer Generation (F8 — Ask Your Data response) ────

    async def generate_answer(
        self,
        user_question: str,
        computed_result: dict[str, Any],
        dataset_name: str = "dataset",
    ) -> str:
        """
        Generate a natural language answer from backend-computed results.

        The computed_result contains the actual numbers calculated by Pandas.
        Gemini's job is ONLY to explain these numbers in a friendly way.

        Args:
            user_question: The original question from the user.
            computed_result: The analytical result calculated by the backend.
            dataset_name: Human-readable dataset name for context.

        Returns:
            A natural language answer string.
        """
        prompt = f"""User bertanya tentang dataset "{dataset_name}":
"{user_question}"

HASIL PERHITUNGAN BACKEND (gunakan HANYA angka ini untuk menjawab):
{json.dumps(computed_result, indent=2, ensure_ascii=False, default=str)}

INSTRUKSI:
- Jawab pertanyaan user menggunakan HANYA data di atas.
- Gunakan bahasa yang hangat dan mudah dipahami.
- Sertakan angka spesifik dari hasil perhitungan.
- Jika hasil menunjukkan tren, jelaskan implikasinya.
- JANGAN mengarang angka yang tidak ada di hasil perhitungan."""

        try:
            response = await self._async_generate(self._model, prompt)
            return response.text.strip()
        except Exception as e:
            logger.warning(f"Answer generation fallback to rule-based explanation: {e}")
            return self._build_deterministic_answer(user_question, computed_result, dataset_name)

    def _build_deterministic_answer(
        self, user_question: str, computed_result: dict[str, Any], dataset_name: str
    ) -> str:
        """Menyusun narasi jawaban ramah dan deterministik langsung dari hasil perhitungan Pandas."""
        op = computed_result.get("operation")
        items = computed_result.get("items") or []

        if op == "top" and items:
            top_item = items[0]
            top_3 = ", ".join([f"{it['name']} ({it['revenue_formatted']})" for it in items[:3]])
            return (
                f"Berdasarkan data {dataset_name}, produk paling laris dan menghasilkan omzet tertinggi adalah "
                f"**{top_item['name']}** dengan total penjualan sebesar **{top_item['revenue_formatted']}** "
                f"({top_item.get('units', 0)} unit terjual). Tiga produk teratasmu meliputi: {top_3}."
            )

        if op == "bottom" and items:
            bottom_item = items[0]
            return (
                f"Berdasarkan analisis data tokomu, produk dengan kontribusi penjualan paling rendah adalah "
                f"**{bottom_item['name']}** dengan omzet **{bottom_item['revenue_formatted']}** "
                f"({bottom_item.get('units', 0)} unit terjual). Kamu bisa pertimbangkan strategi bundling atau promosi khusus untuk item ini."
            )

        if op == "average":
            avg_fmt = computed_result.get("avg_basket_formatted") or "Rp 0"
            return (
                f"Nilai rata-rata transaksi (average basket size) pelangganmu tercatat sebesar **{avg_fmt}** per transaksi. "
                f"Ini mencerminkan rata-rata jumlah uang yang dibelanjakan pembeli setiap kali bertransaksi di tokomu."
            )

        if op == "count":
            total_tx = computed_result.get("total_transactions", 0)
            units = computed_result.get("total_units_sold", 0)
            return (
                f"Terdapat total **{total_tx:,} transaksi** penjualan yang tercatat di dataset {dataset_name}, "
                f"dengan akumulasi barang terjual sebanyak **{units:,} unit**."
            )

        if op == "trend":
            peak_p = computed_result.get("peak_period", "periode puncak")
            peak_rev = computed_result.get("peak_revenue_formatted", "Rp 0")
            return (
                f"Penjualan paling ramai dan puncak omzet bisnismu tercatat pada **{peak_p}** "
                f"dengan pendapatan mencapai **{peak_rev}**. Periode ini merupakan momentum terbaik penjualanmu."
            )

        rev_fmt = computed_result.get("total_revenue_formatted", "Rp 0")
        tx_count = computed_result.get("total_transactions", 0)
        return (
            f"Berdasarkan data penjualan {dataset_name}, bisnismu membukukan total pendapatan sebesar **{rev_fmt}** "
            f"dari total **{tx_count:,} transaksi** tervalidasi. Performa tokomu berjalan aktif dan sehat!"
        )

    # ─── 4. Data Profiling Assistance ──────────────────────────

    async def suggest_data_fixes(
        self,
        profiling_result: dict[str, Any],
    ) -> str:
        """
        Generate user-friendly data quality recommendations.

        Used during the Human-in-the-Loop validation step (F3).
        Gemini explains detected issues in friendly Bahasa Indonesia.

        Args:
            profiling_result: Dict with detected issues (missing values,
                              duplicates, inconsistent categories, etc.)

        Returns:
            A friendly explanation of data issues and recommended fixes.
        """
        prompt = f"""Hasil profiling dataset menunjukkan beberapa masalah:

{json.dumps(profiling_result, indent=2, ensure_ascii=False, default=str)}

Jelaskan masalah-masalah ini kepada pemilik UMKM dalam bahasa yang ramah dan mudah dipahami.
- Jangan gunakan istilah teknis tanpa penjelasan.
- Untuk setiap masalah, berikan rekomendasi tindakan yang jelas.
- Gunakan nada seperti teman yang membantu, bukan software enterprise.
- Format sebagai daftar masalah yang terstruktur."""

        try:
            response = await self._async_generate(self._model, prompt)
            return response.text
        except Exception as e:
            logger.error(f"Data fix suggestion failed: {e}")
            raise AIEngineError(f"Gagal membuat rekomendasi perbaikan data: {e}") from e

    # ─── 5. Dataset Analysis & Insights (Week 3) ───────────────

    async def generate_dataset_analysis(
        self,
        dataset_metadata: dict[str, Any],
        sample_data: list[dict[str, Any]],
        custom_prompt: Optional[str] = None,
        column_mapping: Optional[dict[str, Optional[str]]] = None,
    ) -> dict[str, Any]:
        """
        Membuat analisis dataset lengkap menggunakan Gemini JSON Mode / Structured Output.

        Args:
            dataset_metadata: Metadata dataset (row_count, column_count, columns, missing_values, dll)
            sample_data: Sampel baris data (5 baris pertama)
            custom_prompt: Permintaan atau fokus analisis opsional dari pengguna
            column_mapping: Pemetaan kolom kustom (produk, revenue, tanggal)

        Returns:
            Dict hasil analisis yang mematuhi skema JSON
        """
        if not self.is_configured:
            raise AIEngineError(
                "GEMINI_API_KEY belum dikonfigurasi di backend/.env. "
                "Silakan isi API key dari https://aistudio.google.com/apikey"
            )

        system_instruction = (
            "Kamu adalah Senior Business Data Analyst untuk DataLens. "
            "Tugasmu adalah menganalisis struktur dataset dan sampel transaksi/bisnis UMKM. "
            "Berikan ringkasan eksekutif, metrik kunci, temuan/insight bisnis, rekomendasi strategis, "
            "serta saran visualisasi grafik yang tepat. "
            "Output WAJIB berupa JSON valid yang mematuhi skema yang ditentukan tanpa teks tambahan."
        )

        user_content = f"""Analisis informasi dataset bisnis berikut dan hasilkan analisis komprehensif dalam format JSON.

METADATA DATASET:
{json.dumps(dataset_metadata, indent=2, ensure_ascii=False, default=str)}

SAMPEL BARIS DATA (5 Baris Pertama):
{json.dumps(sample_data, indent=2, ensure_ascii=False, default=str)}
"""
        if column_mapping:
            mapping_instructions = []
            if column_mapping.get("produk"):
                mapping_instructions.append(f"- Gunakan kolom '{column_mapping['produk']}' sebagai nama Produk.")
            if column_mapping.get("revenue"):
                mapping_instructions.append(f"- Gunakan kolom '{column_mapping['revenue']}' sebagai metrik finansial utama (Harga/Revenue).")
            if column_mapping.get("tanggal"):
                mapping_instructions.append(f"- Gunakan kolom '{column_mapping['tanggal']}' sebagai kolom Tanggal transaksi.")
            if mapping_instructions:
                user_content += "\nPEMETAAN KOLOM DARI PENGGUNA (COLUMN MAPPING):\n" + "\n".join(mapping_instructions) + "\n"
                user_content += "PENTING: Pastikan kamu membedakan antara nama orang (Pelanggan/Kasir) dan nama Produk!\n"

        if custom_prompt and custom_prompt.strip():
            user_content += f"\nFOKUS ANALISIS PENGGUNA (CUSTOM PROMPT):\n\"{custom_prompt.strip()}\"\n"

        user_content += """
SKEMA JSON YANG WAJIB DIHASILKAN:
{
  "executive_summary": "Ringkasan kondisi bisnis dan temuan utama dalam 2-4 kalimat Bahasa Indonesia.",
  "key_metrics": [
    {
      "label": "Nama metrik",
      "value": "Nilai terformat (misal: '1,250 Transaksi', 'Rp 45.000.000')",
      "description": "Deskripsi singkat mengenai metrik ini"
    }
  ],
  "insights": [
    {
      "title": "Judul insight",
      "description": "Penjelasan pola atau tren yang terdeteksi dari data",
      "impact": "positive | negative | neutral"
    }
  ],
  "recommendations": [
    {
      "action": "Langkah aksi yang dapat diambil pemilik bisnis",
      "priority": "high | medium | low",
      "reason": "Alasan bisnis mengapa langkah ini disarankan"
    }
  ],
  "chart_suggestions": [
    {
      "chart_type": "bar | line | pie",
      "title": "Judul grafik yang direkomendasikan",
      "x_axis": "Nama kolom untuk sumbu X",
      "y_axis": "Nama kolom untuk sumbu Y atau metrik"
    }
  ]
}

PEDOMAN ANALISIS:
- Bahasa Indonesia yang mudah dipahami, ramah, dan berorientasi bisnis UMKM.
- 'impact' hanya boleh bernilai: 'positive', 'negative', atau 'neutral'.
- 'priority' hanya boleh bernilai: 'high', 'medium', atau 'low'.
- 'chart_type' hanya boleh bernilai: 'bar', 'line', atau 'pie'.
- Kolom pada 'chart_suggestions' harus sesuai dengan kolom yang ada pada metadata dataset.
"""

        try:
            # Menggunakan model terkonfigurasi dengan JSON mode
            structured_model = genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=system_instruction,
                generation_config=genai.GenerationConfig(
                    response_mime_type="application/json",
                    temperature=0.3,
                    top_p=0.9,
                    max_output_tokens=3000,
                ),
            )

            response = await self._async_generate(structured_model, user_content)
            raw_text = response.text.strip()

            # Bersihkan pembungkus markdown jika ada
            if raw_text.startswith("```"):
                lines = raw_text.splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                raw_text = "\n".join(lines).strip()

            parsed_json = json.loads(raw_text)

            # Validasi keberadaan key dasar
            for key in ["executive_summary", "key_metrics", "insights", "recommendations", "chart_suggestions"]:
                if key not in parsed_json:
                    parsed_json[key] = [] if key != "executive_summary" else "Analisis dataset selesai diproses."

            return parsed_json

        except json.JSONDecodeError as e:
            logger.error(f"Gagal mem-parsing output JSON dari Gemini: {e}\nRaw: {raw_text}")
            raise AIEngineError(f"Format respon AI tidak valid: {e}") from e
            logger.error(f"Generate dataset analysis failed: {e}", exc_info=True)
            raise AIEngineError(f"Gagal melakukan analisis dataset dengan AI: {e}") from e

    async def generate_storyteller_narrative(
        self,
        dataset_name: str,
        computed_analytics: dict[str, Any],
        custom_prompt: Optional[str] = None,
        column_mapping: Optional[dict[str, Optional[str]]] = None,
    ) -> dict[str, Any]:
        """
        Membuat narasi AI Data Storyteller berdasarkan metrik deterministik Pandas (PRD F7).
        Menjamin angka 100% konsisten dengan backend tanpa halusinasi LLM.
        """
        if not self.is_configured:
            # Fallback elegan jika API key belum aktif
            raw = computed_analytics.get("raw_summary", {})
            return {
                "headline": f"Ringkasan Performa Bisnis: {dataset_name}",
                "narrative": (
                    f"Bisnis kamu mencatatkan total pendapatan sebesar {raw.get('total_revenue_formatted', 'Rp 0')} "
                    f"dari {raw.get('total_transactions', 0)} transaksi tervalidasi. "
                    f"Produk dengan penjualan tertinggi adalah {raw.get('top_product', 'N/A')}. "
                    f"Rata-rata pelanggan berbelanja sebesar {raw.get('avg_basket_formatted', 'Rp 0')} per kunjungan."
                ),
                "key_takeaways": [
                    f"Total omzet tercatat: {raw.get('total_revenue_formatted', 'Rp 0')}",
                    f"Produk unggulan: {raw.get('top_product', 'N/A')}",
                    f"Rata-rata keranjang belanja: {raw.get('avg_basket_formatted', 'Rp 0')}",
                ],
                "recommendations": [
                    {
                        "action": f"Maksimalkan stok untuk produk unggulan {raw.get('top_product', 'utama')}",
                        "priority": "high",
                        "reason": "Merupakan kontributor pendapatan terbesar dalam periode ini.",
                    },
                    {
                        "action": "Buat paket bundling dengan produk pelengkap",
                        "priority": "medium",
                        "reason": f"Membantu meningkatkan nilai rata-rata keranjang di atas {raw.get('avg_basket_formatted', 'saat ini')}.",
                    },
                ],
            }

        raw = computed_analytics.get("raw_summary", {})
        system_instruction = (
            "Kamu adalah AI Data Storyteller untuk DataLens — teman yang paham bisnis dan data untuk UMKM. "
            "Gunakan nada bicara yang hangat, percaya diri, jelas, dan solutif. "
            "WAJIB menggunakan angka yang disediakan oleh backend dan JANGAN PERNAH mengarang angka sendiri. "
            "SANGAT PENTING: Jangan pernah tertukar antara nama orang (Pelanggan/Kasir) dan nama Produk! "
            "Output WAJIB berupa JSON valid."
        )

        user_content = f"""Berdasarkan hasil kalkulasi analitik aktual dari dataset "{dataset_name}" berikut:

HASIL KALKULASI BACKEND:
{json.dumps(raw, indent=2, ensure_ascii=False, default=str)}
"""
        if column_mapping:
            mapping_instructions = []
            if column_mapping.get("produk"):
                mapping_instructions.append(f"- Gunakan kolom '{column_mapping['produk']}' sebagai nama Produk.")
            if column_mapping.get("revenue"):
                mapping_instructions.append(f"- Gunakan kolom '{column_mapping['revenue']}' sebagai metrik finansial utama (Harga/Revenue).")
            if column_mapping.get("tanggal"):
                mapping_instructions.append(f"- Gunakan kolom '{column_mapping['tanggal']}' sebagai kolom Tanggal transaksi.")
            if mapping_instructions:
                user_content += "\nPEMETAAN KOLOM DARI PENGGUNA (COLUMN MAPPING):\n" + "\n".join(mapping_instructions) + "\n"
                user_content += "PENTING: Jangan tertukar antara nama orang (Pelanggan/Kasir) dan nama Produk! Pastikan entitas produk konsisten dengan pemetaan di atas.\n"

        if custom_prompt and custom_prompt.strip():
            user_content += f"\nPERTANYAAN / FOKUS KHUSUS DARI PENGGUNA:\n\"{custom_prompt.strip()}\"\n"

        user_content += """
Hasilkan narasi AI Data Storyteller dalam format JSON dengan skema:
{
  "headline": "Judul narasi yang ramah dan menarik (1 kalimat ringkas)",
  "narrative": "Narasi bisnis lengkap dalam 2-3 paragraf ramah Bahasa Indonesia. Jelaskan tren, kontributor terbesar, dan performa omzet.",
  "key_takeaways": [
    "Poin penting 1",
    "Poin penting 2",
    "Poin penting 3"
  ],
  "recommendations": [
    {
      "action": "Langkah strategis yang disarankan",
      "priority": "high | medium | low",
      "reason": "Alasan bisnis berbasis data"
    }
  ]
}
"""

        try:
            structured_model = genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=system_instruction,
                generation_config=genai.GenerationConfig(
                    response_mime_type="application/json",
                    temperature=0.35,
                    max_output_tokens=3000,
                ),
            )
            response = await self._async_generate(structured_model, user_content)
            raw_text = response.text.strip()
            if raw_text.startswith("```"):
                lines = raw_text.splitlines()
                if lines[0].startswith("```"):
                    lines = lines[1:]
                if lines and lines[-1].startswith("```"):
                    lines = lines[:-1]
                raw_text = "\n".join(lines).strip()

            parsed = json.loads(raw_text)
            for key in ["headline", "narrative", "key_takeaways", "recommendations"]:
                if key not in parsed:
                    parsed[key] = "" if key in ["headline", "narrative"] else []
            return parsed
        except Exception as e:
            logger.warning(f"Fallback to deterministic summary due to AI error: {e}")
            return {
                "headline": f"Performa Penjualan Bisnis: {dataset_name}",
                "narrative": (
                    f"Bisnismu membukukan total omzet {raw.get('total_revenue_formatted', 'Rp 0')} "
                    f"dari {raw.get('total_transactions', 0)} transaksi. "
                    f"Produk unggulan tokomu adalah {raw.get('top_product', 'N/A')}."
                ),
                "key_takeaways": [
                    f"Total omzet: {raw.get('total_revenue_formatted', 'Rp 0')}",
                    f"Produk terlaris: {raw.get('top_product', 'N/A')}",
                ],
                "recommendations": [
                    {
                        "action": "Tingkatkan promosi pada produk terlaris",
                        "priority": "high",
                        "reason": "Menjaga momentum pertumbuhan omzet tokomu.",
                    }
                ],
            }


# ─── Custom Exception ──────────────────────────────────────────

class AIEngineError(Exception):
    """Raised when AI engine operations fail."""
    pass


# ─── Module-level convenience ──────────────────────────────────

_engine_instance: Optional[AIEngine] = None


def get_ai_engine(force_reload: bool = False) -> AIEngine:
    """
    Get or create the singleton AIEngine instance.
    Use this as a FastAPI dependency.
    """
    global _engine_instance
    load_dotenv(dotenv_path=ENV_PATH, override=True)
    current_key = os.getenv("GEMINI_API_KEY", "").strip()

    if _engine_instance is None or force_reload:
        _engine_instance = AIEngine()
    elif not _engine_instance.is_configured:
        # Cek jika pengguna baru saja mengisi key di backend/.env
        if current_key and current_key != "your-gemini-api-key":
            _engine_instance = AIEngine(api_key=current_key)
    return _engine_instance


async def generate_dataset_analysis(
    dataset_metadata: dict[str, Any],
    sample_data: list[dict[str, Any]],
    custom_prompt: Optional[str] = None,
    column_mapping: Optional[dict[str, Optional[str]]] = None,
) -> dict[str, Any]:
    """
    Helper fungsi tingkat modul untuk menjalankan analisis dataset via Gemini AI.
    """
    engine = get_ai_engine()
    return await engine.generate_dataset_analysis(
        dataset_metadata=dataset_metadata,
        sample_data=sample_data,
        custom_prompt=custom_prompt,
        column_mapping=column_mapping,
    )

