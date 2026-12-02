"""
DataLens — Dataset Models & Schemas
====================================
Pydantic schemas untuk pemrosesan, upload, deteksi anomali, koreksi user, dan editable table.
"""

import warnings
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

# Abaikan UserWarning khusus field schema_json yang membayangi method bawaan BaseModel pydantic
warnings.filterwarnings("ignore", message=r".*shadows an attribute in parent.*")


class ColumnMetadata(BaseModel):
    """Informasi tipe data untuk setiap kolom."""
    name: str
    dtype: str


class MissingValuesMetadata(BaseModel):
    """Informasi missing values dalam dataset."""
    total: int
    by_column: Dict[str, int]


class DatasetMetadata(BaseModel):
    """Metadata hasil pemrosesan file dataset."""
    row_count: int
    column_count: int
    columns: List[ColumnMetadata]
    missing_values: MissingValuesMetadata
    sample_rows: List[Dict[str, Any]]
    row_issues: Optional[List[Dict[str, Any]]] = None
    flagged_row_indices: Optional[List[int]] = None
    anomalies: Optional[Dict[str, Any]] = None


class DatasetItem(BaseModel):
    """Representasi ringkas dataset dalam database."""
    id: str
    workspace_id: str
    name: str
    original_filename: str
    row_count: int
    column_count: int
    status: str
    user_id: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class DatasetDetail(DatasetItem):
    """Representasi detail dataset termasuk schema dan profiling."""
    model_config = {"protected_namespaces": ()}
    schema_json: Optional[Dict[str, Any]] = None
    profiling_json: Optional[Dict[str, Any]] = None


class DatasetUploadResponse(BaseModel):
    """Respons setelah file dataset berhasil diunggah dan diproses."""
    message: str = "Dataset berhasil diproses dan disimpan."
    dataset: DatasetDetail
    metadata: DatasetMetadata


# ─── Human-in-the-Loop Correction Schemas (Week 3) ────────────

class CorrectionResolutionItem(BaseModel):
    """Keputusan pengguna untuk satu issue anomali."""
    issue_id: str = Field(..., description="ID anomali yang diselesaikan")
    action: str = Field(..., description="Aksi yang dipilih: remove_duplicates, merge, fill_default, drop_rows, keep, ignore")
    canonical_value: Optional[str] = Field(None, description="Nilai kanonikal untuk penyeragaman kategori")
    default_value: Optional[Any] = Field(None, description="Nilai pengganti jika memilih fill_default")


class ConfirmCorrectionsRequest(BaseModel):
    """Request body untuk konfirmasi perbaikan data oleh pengguna."""
    resolutions: List[CorrectionResolutionItem] = Field(
        ...,
        description="Daftar resolusi perbaikan yang disetujui pengguna"
    )


class ConfirmCorrectionsResponse(BaseModel):
    """Respons setelah perbaikan data diterapkan."""
    message: str = "Perbaikan data berhasil diterapkan."
    dataset_id: str
    status: str = "validated"
    summary: Dict[str, Any]
    cleaned_rows_count: int


# ─── Editable Table Schemas (Week 3) ──────────────────────────

class DatasetRowItem(BaseModel):
    """Satu baris data dalam tabel interaktif."""
    id: str
    dataset_id: str
    row_number: int
    data_jsonb: Dict[str, Any]
    is_flagged: bool = False
    status: Optional[str] = "Oke"
    reason: Optional[str] = None
    created_at: Optional[str] = None


class DatasetRowsResponse(BaseModel):
    """Respons daftar baris terpaginasi untuk Editable Table."""
    rows: List[DatasetRowItem]
    columns: List[str]
    total_rows: int
    page: int
    page_size: int
    total_pages: int
    flagged_count: int


class DatasetRowUpdate(BaseModel):
    """Payload pembaruan nilai sel inline-editing."""
    data_jsonb: Dict[str, Any] = Field(..., description="Data JSON baris yang telah diperbarui")


class DatasetRowCreate(BaseModel):
    """Payload penambahan baris baru ke dataset."""
    data_jsonb: Dict[str, Any] = Field(..., description="Data JSON baris baru")


class DatasetRowMutationResponse(BaseModel):
    """Respons setelah baris ditambah, diubah, atau dihapus beserta KPI yang diperbarui."""
    message: str
    row: Optional[DatasetRowItem] = None
    deleted_row_number: Optional[int] = None
    dataset: DatasetDetail
    kpis: List[Dict[str, Any]] = []
    charts: List[Dict[str, Any]] = []
    total_rows: int

