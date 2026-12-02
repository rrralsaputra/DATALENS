"""
DataLens — End-to-End Technical Audit Test (Week 1 - Week 5)
=============================================================
Verifies:
1. Security & Auth: Unauthenticated requests return 401 Unauthorized.
2. Pipeline Pandas & Cleaning: data_toko_kopi and data_laundry datasets.
3. Anomaly Detection & Column Mapping.
4. Deterministic Analytics Engine calculations.
5. Gemini Insights generation producing valid responses.
6. Ask Your Data natural language intent query execution.
"""

import io
import pytest
import pandas as pd
from fastapi.testclient import TestClient
from main import app
from app.services.data_processor import process_dataset_file
from app.services.anomaly_detector import detect_anomalies
from app.services.analytics_engine import compute_deterministic_analytics, execute_intent_query
from app.services.ai_engine import get_ai_engine


client = TestClient(app)


# Sample Dataset 1: Toko Kopi UMKM
DATA_TOKO_KOPI_CSV = (
    "tanggal,nama_produk,kategori,jumlah,harga_satuan,total_pendapatan,metode_bayar\n"
    "2026-03-01,Kopi Susu Gula Aren,Minuman,25,18000,450000,QRIS\n"
    "2026-03-01,Americano,Minuman,12,15000,180000,Tunai\n"
    "2026-03-01,Croissant Butter,Makanan,10,22000,220000,QRIS\n"
    "2026-03-02,Kopi Susu Gula Aren,Minuman,30,18000,540000,Transfer\n"
    "2026-03-02,Matcha Latte,Minuman,15,24000,360000,QRIS\n"
    "2026-03-02,Roti Bakar Cokelat,Makanan,8,16000,128000,Tunai\n"
    "2026-03-03,Kopi Susu Gula Aren,Minuman,40,18000,720000,QRIS\n"
    "2026-03-03,Americano,Minuman,18,15000,270000,QRIS\n"
    "2026-03-03,Croissant Butter,Makanan,14,22000,308000,Transfer\n"
)

# Sample Dataset 2: Laundry Kiloan UMKM
DATA_LAUNDRY_CSV = (
    "tanggal,layanan,berat_kg,harga_per_kg,total_biaya,status_bayar\n"
    "2026-03-01,Cuci Komplit Reguler,15,7000,105000,Lunas\n"
    "2026-03-01,Cuci Kering Kilat,8,12000,96000,Lunas\n"
    "2026-03-01,Setrika Saja,10,5000,50000,Belum Lunas\n"
    "2026-03-02,Cuci Komplit Reguler,22,7000,154000,Lunas\n"
    "2026-03-02,Bed Cover Besar,4,35000,140000,Lunas\n"
    "2026-03-02,Cuci Kering Kilat,12,12000,144000,Lunas\n"
    "2026-03-03,Cuci Komplit Reguler,30,7000,210000,Lunas\n"
    "2026-03-03,Setrika Saja,18,5000,90000,Lunas\n"
)


def test_audit_unauthenticated_requests_return_401():
    """Memverifikasi bahwa endpoint terlindungi tanpa token mengembalikan 401 Unauthorized."""
    endpoints = [
        ("GET", "/api/v1/datasets/"),
        ("POST", "/api/v1/datasets/upload"),
        ("POST", "/api/v1/datasets/sample"),
        ("POST", "/api/v1/analysis/generate"),
        ("POST", "/api/v1/analysis/ask"),
    ]
    # Simulasikan tanpa authorization header dan tanpa dependency override
    from app.core.security import get_current_user
    saved_override = app.dependency_overrides.pop(get_current_user, None)

    try:
        for method, url in endpoints:
            if method == "GET":
                resp = client.get(url)
            else:
                resp = client.post(url)
            assert resp.status_code == 401, f"Endpoint {method} {url} seharusnya 401 tetapi {resp.status_code}"
            assert "detail" in resp.json()
    finally:
        if saved_override:
            app.dependency_overrides[get_current_user] = saved_override


def test_audit_toko_kopi_pipeline():
    """Audit pipeline lengkap untuk sampel data_toko_kopi."""
    file_bytes = DATA_TOKO_KOPI_CSV.encode("utf-8")
    metadata, df = process_dataset_file(filename="data_toko_kopi.csv", file_bytes=file_bytes)

    assert metadata["row_count"] == 9
    assert metadata["column_count"] == 7
    assert "nama_produk" in df.columns
    assert "total_pendapatan" in df.columns

    # 1. Anomaly detection
    anomalies = detect_anomalies(df)
    assert "has_anomalies" in anomalies

    # 2. Deterministic Analytics Engine (Pandas)
    column_mapping = {
        "date_column": "tanggal",
        "product_column": "nama_produk",
        "revenue_column": "total_pendapatan",
        "category_column": "kategori",
    }
    analytics = compute_deterministic_analytics(df, column_mapping)
    assert len(analytics["kpis"]) == 4
    assert analytics["kpis"][0]["raw_value"] > 0
    assert analytics["raw_summary"]["total_revenue"] > 0
    assert len(analytics["top_products"]) > 0

    # 3. Ask Your Data Intent Execution
    intent = {
        "intent_type": "top_products",
        "operation": "top",
        "target_column": "total_pendapatan",
        "group_by": "nama_produk",
        "n": 3,
    }
    query_result = execute_intent_query(df, intent, column_mapping)
    assert query_result["operation"] == "top"
    assert len(query_result["items"]) == 3
    assert query_result["items"][0]["name"] == "Kopi Susu Gula Aren"

    # 4. Gemini AI Insights Generation
    ai_engine = get_ai_engine()
    assert ai_engine.is_configured

    answer = ai_engine._build_deterministic_answer(
        "Apa produk terlaris?", query_result, "Toko Kopi Kenangan"
    )
    assert "Kopi Susu Gula Aren" in answer
    assert "Rp" in answer


def test_audit_laundry_pipeline():
    """Audit pipeline lengkap untuk sampel data_laundry."""
    file_bytes = DATA_LAUNDRY_CSV.encode("utf-8")
    metadata, df = process_dataset_file(filename="data_laundry.csv", file_bytes=file_bytes)

    assert metadata["row_count"] == 8
    assert metadata["column_count"] == 6

    column_mapping = {
        "date_column": "tanggal",
        "product_column": "layanan",
        "revenue_column": "total_biaya",
        "category_column": "layanan",
    }
    analytics = compute_deterministic_analytics(df, column_mapping)
    assert len(analytics["kpis"]) == 4
    assert analytics["kpis"][0]["raw_value"] > 0
    assert analytics["raw_summary"]["total_revenue"] > 0

    # Ask Your Data summary intent
    intent = {
        "intent_type": "summary",
        "operation": "sum",
        "target_column": "total_biaya",
        "group_by": None,
    }
    query_result = execute_intent_query(df, intent, column_mapping)
    assert query_result["operation"] == "sum"
    assert query_result["raw_value"] > 0


@pytest.mark.asyncio
async def test_audit_gemini_live_connection():
    """Audit langsung koneksi Google Gemini AI dan respon narasi."""
    ai_engine = get_ai_engine()
    if not ai_engine.is_configured:
        pytest.skip("Gemini API key not configured")

    sample_analytics = {
        "kpis": {
            "total_revenue": 3176000,
            "total_revenue_formatted": "Rp 3.176.000",
            "total_orders": 9,
            "average_order_value": 352888,
            "average_order_value_formatted": "Rp 352.888",
        },
        "top_products": [
            {"name": "Kopi Susu Gula Aren", "revenue": 1710000, "revenue_formatted": "Rp 1.710.000"}
        ],
        "trends": {"daily": [{"date": "2026-03-01", "revenue": 850000}]},
    }

    narrative = await ai_engine.generate_narrative(sample_analytics, "Kedai Kopi")
    assert isinstance(narrative, str)
    assert len(narrative) > 20
