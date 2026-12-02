"""
Unit & Integration Tests — Week 3: Human-in-the-Loop & AI Storyteller
======================================================================
Menguji deteksi anomali, rekomendasi perbaikan, konfirmasi user,
editable table, deterministik analytics engine, dan narasi AI Storyteller.
"""

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from main import app
from app.services.anomaly_detector import detect_anomalies, apply_corrections
from app.services.analytics_engine import compute_deterministic_analytics, identify_column_roles

client = TestClient(app)


def test_anomaly_detection_comprehensive():
    """Menguji deteksi 4 jenis anomali sesuai PRD F3 (duplikat, missing, casing, invalid numeric)."""
    df = pd.DataFrame([
        {"tgl": "2026-01-01", "produk": "Kopi Susu", "qty": 2, "harga": 18000},
        {"tgl": "2026-01-01", "produk": "kopi susu", "qty": 1, "harga": 18000},     # Casing beda
        {"tgl": "2026-01-01", "produk": "Kopi susu ", "qty": 1, "harga": 18000},    # Casing & spasi beda
        {"tgl": "2026-01-02", "produk": "Roti Bakar", "qty": 1, "harga": 15000},
        {"tgl": "2026-01-02", "produk": "Roti Bakar", "qty": 1, "harga": 15000},    # Duplikat persis
        {"tgl": "2026-01-03", "produk": None, "qty": 1, "harga": 20000},            # Missing value
        {"tgl": "2026-01-03", "produk": "Teh Manis", "qty": 1, "harga": "Rp 10.000"}, # Invalid numeric
    ])

    report = detect_anomalies(df)

    assert report["has_anomalies"] is True
    assert report["total_issues"] >= 3
    assert len(report["flagged_row_indices"]) > 0

    issue_types = [iss["type"] for iss in report["issues"]]
    assert "duplicate" in issue_types
    assert "inconsistent_category" in issue_types
    assert "missing_value" in issue_types


def test_apply_corrections():
    """Menguji penerapan keputusan perbaikan (hapus duplikat, seragamkan casing, isi missing)."""
    df = pd.DataFrame([
        {"produk": "Kopi Susu", "harga": 18000},
        {"produk": "kopi susu", "harga": 18000},
        {"produk": "Roti Bakar", "harga": 15000},
        {"produk": "Roti Bakar", "harga": 15000}, # duplikat
        {"produk": None, "harga": 20000},
    ])

    report = detect_anomalies(df)
    dup_issue = next(i for i in report["issues"] if i["type"] == "duplicate")
    cat_issue = next(i for i in report["issues"] if i["type"] == "inconsistent_category")
    mv_issue = next(i for i in report["issues"] if i["type"] == "missing_value")

    resolutions = [
        {"issue_id": dup_issue["id"], "action": "remove_duplicates"},
        {"issue_id": cat_issue["id"], "action": "merge", "canonical_value": "Kopi Susu"},
        {"issue_id": mv_issue["id"], "action": "fill_default", "default_value": "Menu Spesial"},
    ]

    cleaned_df, summary = apply_corrections(df, resolutions, report["issues"])

    assert len(cleaned_df) == 4  # 1 duplikat terhapus
    assert "kopi susu" not in cleaned_df["produk"].values
    assert cleaned_df["produk"].isna().sum() == 0


def test_deterministic_analytics_engine():
    """Menguji kalkulasi metrik bisnis akurat via Pandas (PRD F5 & F6)."""
    df = pd.DataFrame([
        {"tanggal": "2026-01-01", "produk": "Kopi Susu", "kategori": "Kopi", "qty": 2, "total": 36000},
        {"tanggal": "2026-01-02", "produk": "Kopi Susu", "kategori": "Kopi", "qty": 1, "total": 18000},
        {"tanggal": "2026-01-03", "produk": "Donat Gula", "kategori": "Snack", "qty": 3, "total": 24000},
    ])

    result = compute_deterministic_analytics(df)

    raw = result["raw_summary"]
    assert raw["total_revenue"] == 78000
    assert raw["total_transactions"] == 3
    assert raw["top_product"] == "Kopi Susu"
    assert raw["avg_basket"] == 26000
    assert len(result["kpis"]) == 4
    assert len(result["charts"]) >= 2
    assert result["charts"][0]["chart_type"] == "line"
    assert result["charts"][1]["chart_type"] == "bar"


def test_api_sample_dataset_endpoint():
    """Menguji pembuatan dan pemrosesan dataset sampel UMKM via API."""
    response = client.post("/api/v1/datasets/sample")
    assert response.status_code == 201
    data = response.json()
    assert "dataset" in data
    dataset_id = data["dataset"]["id"]

    # Cek endpoint anomali
    anom_res = client.get(f"/api/v1/datasets/{dataset_id}/anomalies")
    assert anom_res.status_code == 200
    anom_data = anom_res.json()
    assert anom_data["anomalies"]["has_anomalies"] is True

    # Cek endpoint rows untuk editable table
    rows_res = client.get(f"/api/v1/datasets/{dataset_id}/rows?page=1&page_size=10")
    assert rows_res.status_code == 200
    rows_data = rows_res.json()
    assert len(rows_data["rows"]) == 10
    assert rows_data["total_rows"] >= 20
    assert "columns" in rows_data

    # Cek endpoint inline edit
    first_row_id = rows_data["rows"][0]["id"]
    update_res = client.patch(
        f"/api/v1/datasets/{dataset_id}/rows/{first_row_id}",
        json={"data_jsonb": {"produk": "Kopi Susu Super", "harga": 25000, "total": 50000}}
    )
    assert update_res.status_code == 200
    assert update_res.json()["data_jsonb"]["produk"] == "Kopi Susu Super"

    # Cek endpoint konfirmasi perbaikan data
    conf_res = client.post(
        f"/api/v1/datasets/{dataset_id}/confirm-corrections",
        json={"resolutions": [
            {"issue_id": "issue_duplicate_rows", "action": "remove_duplicates"}
        ]}
    )
    assert conf_res.status_code == 200
    assert conf_res.json()["status"] == "validated"

    # Cek endpoint generate analysis (Week 3 output milestone)
    gen_res = client.post(
        "/api/v1/analysis/generate",
        json={"dataset_id": dataset_id}
    )
    assert gen_res.status_code == 200
    gen_data = gen_res.json()
    assert "analysis" in gen_data
    assert len(gen_data["analysis"]["kpis"]) == 4
    assert len(gen_data["analysis"]["charts"]) >= 2
    assert gen_data["analysis"]["headline"] is not None
