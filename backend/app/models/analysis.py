"""
DataLens — Analysis Models & Schemas
=====================================
Pydantic schemas untuk AI Analysis & Deterministic Insights Engine (Week 3).
"""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class KeyMetric(BaseModel):
    """Metrik kunci yang diidentifikasi dari data."""
    label: str = Field(..., description="Nama label metrik bisnis")
    value: str = Field(..., description="Nilai metrik terformat")
    description: str = Field(..., description="Penjelasan singkat mengenai metrik")


class InsightItem(BaseModel):
    """Temuan atau pola insight bisnis dari dataset."""
    title: str = Field(..., description="Judul temuan insight")
    description: str = Field(..., description="Deskripsi lengkap insight")
    impact: Literal["positive", "negative", "neutral"] = Field(
        default="neutral",
        description="Dampak bisnis dari insight: positive, negative, atau neutral"
    )


class RecommendationItem(BaseModel):
    """Rekomendasi aksi strategis untuk pemilik bisnis."""
    action: str = Field(..., description="Langkah konkret yang disarankan")
    priority: Literal["high", "medium", "low"] = Field(
        default="medium",
        description="Prioritas tindakan: high, medium, atau low"
    )
    reason: str = Field(..., description="Alasan mengapa tindakan ini direkomendasikan")


class ChartSuggestion(BaseModel):
    """Rekomendasi visualisasi grafik yang relevan."""
    chart_type: Literal["bar", "line", "pie"] = Field(
        ...,
        description="Jenis visualisasi grafik: bar, line, atau pie"
    )
    title: str = Field(..., description="Judul grafik yang dianjurkan")
    x_axis: str = Field(..., description="Kolom untuk sumbu horizontal (X)")
    y_axis: str = Field(..., description="Kolom untuk sumbu vertikal (Y) atau metrik")


class DatasetAnalysisResult(BaseModel):
    """Struktur data hasil analisis dataset terstruktur dari AI & Deterministic Engine."""
    headline: Optional[str] = Field(None, description="Judul narasi AI Data Storyteller")
    executive_summary: str = Field(..., description="Ringkasan eksekutif kondisi bisnis")
    narrative: Optional[str] = Field(None, description="Narasi lengkap dari AI Data Storyteller")
    key_metrics: List[KeyMetric] = Field(default_factory=list, description="Daftar metrik utama")
    kpis: List[Dict[str, Any]] = Field(default_factory=list, description="KPI cards terformat")
    insights: List[InsightItem] = Field(default_factory=list, description="Daftar insight bisnis")
    key_takeaways: List[str] = Field(default_factory=list, description="Poin penting yang perlu diingat")
    recommendations: List[RecommendationItem] = Field(default_factory=list, description="Daftar rekomendasi aksi")
    chart_suggestions: List[ChartSuggestion] = Field(default_factory=list, description="Daftar saran visualisasi grafik")
    charts: List[Dict[str, Any]] = Field(default_factory=list, description="Data visualisasi grafik aktual")
    growth: Optional[float] = Field(None, description="Persentase pertumbuhan omzet")


class AnalysisGenerateRequest(BaseModel):
    """Request body untuk generate analisis dataset."""
    dataset_id: str = Field(..., description="UUID dataset yang ingin dianalisis")
    custom_prompt: Optional[str] = Field(None, description="Fokus atau pertanyaan spesifik dari pengguna")
    column_mapping: Optional[Dict[str, Optional[str]]] = Field(
        default=None,
        description="Pemetaan kolom kustom (produk, revenue, tanggal) dari pengguna"
    )


class AnalysisRecord(BaseModel):
    """Model data rekaman analisis yang tersimpan di Supabase."""
    id: str
    dataset_id: str
    status: str
    summary_json: Optional[Dict[str, Any]] = None
    charts_json: Optional[Any] = None
    narrative: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class AnalysisGenerateResponse(BaseModel):
    """Response hasil generate analisis dataset."""
    message: str = "Analisis dataset berhasil di-generate."
    dataset_id: str
    analysis_id: Optional[str] = None
    analysis: DatasetAnalysisResult


class AskQuestionRequest(BaseModel):
    """Request body untuk fitur Ask Your Data (PRD F8)."""
    dataset_id: str = Field(..., description="UUID dataset yang ditanyakan")
    question: str = Field(..., description="Pertanyaan pengguna dalam bahasa natural")
    conversation_id: Optional[str] = Field(None, description="UUID sesi percakapan jika ada")
    column_mapping: Optional[Dict[str, Optional[str]]] = Field(None, description="Pemetaan kolom kustom")


class ChatMessageItem(BaseModel):
    """Struktur pesan percakapan Ask Your Data."""
    id: Optional[str] = None
    role: Literal["user", "assistant", "system"]
    content: str
    metadata_jsonb: Optional[Dict[str, Any]] = None
    created_at: Optional[str] = None


class AskQuestionResponse(BaseModel):
    """Response jawaban pertanyaan analitik Ask Your Data."""
    conversation_id: str
    question: str
    answer: str
    intent: Optional[Dict[str, Any]] = None
    computed_result: Optional[Dict[str, Any]] = None
    created_at: Optional[str] = None
