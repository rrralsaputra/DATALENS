"""
Unit & Integration Tests — Data Pipeline & Processing (Week 2)
===============================================================
Pengujian validasi data_processor, ekstraksi metadata pandas, dan endpoint datasets API.
"""

import io
import pytest
import pandas as pd
from fastapi import HTTPException
from fastapi.testclient import TestClient

from main import app
from app.services.data_processor import (
    validate_file_metadata,
    read_file_to_dataframe,
    extract_metadata,
    process_dataset_file,
)

client = TestClient(app)


# ─── 1. Unit Tests: data_processor.py ─────────────────────────

def test_validate_file_metadata_valid():
    """Memastikan ekstensi .csv dan .xlsx diterima."""
    assert validate_file_metadata("transaksi.csv", 1024) == ".csv"
    assert validate_file_metadata("laporan.XLSX", 2048) == ".xlsx"


def test_validate_file_metadata_invalid_extension():
    """Memastikan file dengan ekstensi selain .csv / .xlsx ditolak."""
    with pytest.raises(HTTPException) as exc:
        validate_file_metadata("dokumen.pdf", 1024)
    assert exc.value.status_code == 400
    assert "tidak didukung" in exc.value.detail


def test_validate_file_metadata_oversized():
    """Memastikan file yang melebihi batas ukuran ditolak (413)."""
    oversized = 11 * 1024 * 1024  # 11 MB (batas default 10 MB)
    with pytest.raises(HTTPException) as exc:
        validate_file_metadata("besar.csv", oversized)
    assert exc.value.status_code == 413
    assert "melebihi batas" in exc.value.detail


def test_process_dataset_file_csv():
    """Menguji pembacaan CSV dan ekstraksi metadata."""
    csv_content = (
        "tanggal,produk,jumlah,harga\n"
        "2024-01-01,Kopi Kenangan,2,18000\n"
        "2024-01-02,Roti Bakar,1,15000\n"
        "2024-01-03,Teh Tarik,,12000\n"
    ).encode("utf-8")

    metadata, df = process_dataset_file("test_data.csv", csv_content)

    assert metadata["row_count"] == 3
    assert metadata["column_count"] == 4
    assert len(metadata["columns"]) == 4
    assert metadata["missing_values"]["total"] == 1
    assert metadata["missing_values"]["by_column"]["jumlah"] == 1
    assert len(metadata["sample_rows"]) == 3
    assert metadata["sample_rows"][0]["produk"] == "Kopi Kenangan"
    assert metadata["sample_rows"][2]["jumlah"] is None  # Missing value di-sanitize ke None


def test_process_dataset_file_xlsx():
    """Menguji pembacaan file Excel (.xlsx) dan ekstraksi metadata."""
    df_source = pd.DataFrame({
        "customer": ["Budi", "Siti", "Andi"],
        "total_belanja": [50000, 75000, 120000],
    })
    buffer = io.BytesIO()
    df_source.to_excel(buffer, index=False, engine="openpyxl")
    xlsx_bytes = buffer.getvalue()

    metadata, df = process_dataset_file("test_excel.xlsx", xlsx_bytes)

    assert metadata["row_count"] == 3
    assert metadata["column_count"] == 2
    assert metadata["sample_rows"][0]["customer"] == "Budi"


def test_process_dataset_empty_file():
    """Menguji penolakan file kosong."""
    with pytest.raises(HTTPException) as exc:
        process_dataset_file("kosong.csv", b"")
    assert exc.value.status_code == 400


# ─── 2. Integration Tests: API Endpoints ──────────────────────

def test_api_upload_invalid_file_extension():
    """POST /api/v1/datasets/upload menolak tipe file selain CSV/XLSX."""
    response = client.post(
        "/api/v1/datasets/upload",
        files={"file": ("catatan.txt", b"Halo dunia", "text/plain")},
    )
    assert response.status_code == 400
    assert "tidak didukung" in response.json()["detail"]


def test_api_upload_and_retrieve_dataset():
    """
    Skenario alur lengkap:
    1. Upload dataset CSV
    2. Verifikasi respons metadata (row_count, column_count, sample_rows)
    3. Ambil daftar dataset via GET /
    4. Ambil detail dataset via GET /{dataset_id}
    """
    csv_data = (
        "id,nama_pelanggan,kategori,total\n"
        "1,Ahmad,Elektronik,250000\n"
        "2,Rina,Pakaian,150000\n"
        "3,Dewi,Makanan,50000\n"
        "4,Bambang,Elektronik,500000\n"
        "5,Citra,Pakaian,75000\n"
        "6,Eko,Makanan,30000\n"
    ).encode("utf-8")

    # 1. POST /api/v1/datasets/upload
    upload_res = client.post(
        "/api/v1/datasets/upload",
        files={"file": ("penjualan_umkm.csv", csv_data, "text/csv")},
        data={"name": "Penjualan Toko UMKM"},
    )
    assert upload_res.status_code == 201
    upload_body = upload_res.json()

    assert upload_body["message"] == "Dataset berhasil diproses dan disimpan."
    dataset_info = upload_body["dataset"]
    metadata_info = upload_body["metadata"]

    assert dataset_info["name"] == "Penjualan Toko UMKM"
    assert dataset_info["row_count"] == 6
    assert dataset_info["column_count"] == 4
    assert len(metadata_info["sample_rows"]) == 5  # Maksimal 5 baris pertama

    dataset_id = dataset_info["id"]

    # 2. GET /api/v1/datasets/ (List datasets)
    list_res = client.get("/api/v1/datasets/")
    assert list_res.status_code == 200
    datasets_list = list_res.json()
    assert isinstance(datasets_list, list)
    assert any(d["id"] == dataset_id for d in datasets_list)

    # 3. GET /api/v1/datasets/{dataset_id} (Detail & Preview)
    detail_res = client.get(f"/api/v1/datasets/{dataset_id}")
    assert detail_res.status_code == 200
    detail_body = detail_res.json()
    assert detail_body["id"] == dataset_id
    assert detail_body["name"] == "Penjualan Toko UMKM"
    assert "sample_rows" in detail_body["profiling_json"]
    assert len(detail_body["profiling_json"]["sample_rows"]) == 5

    # 4. Clean up test record dari Supabase agar database tetap bersih
    from app.services.supabase_client import get_supabase_client
    get_supabase_client().table("datasets").delete().eq("id", dataset_id).execute()


def test_api_get_nonexistent_dataset():
    """GET /api/v1/datasets/{dataset_id} menghasilkan 404 untuk ID yang tidak ada."""
    random_uuid = "00000000-0000-0000-0000-000000000000"
    res = client.get(f"/api/v1/datasets/{random_uuid}")
    assert res.status_code == 404
    assert "tidak ditemukan" in res.json()["detail"]
