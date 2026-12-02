"""
Unit & Integration Tests — Week 4: Ask Your Data (F8) & Conversation History (F9)
==================================================================================
Menguji ekstraksi intent, kalkulasi deterministik Pandas via execute_intent_query,
dan endpoint /api/v1/analysis/ask serta riwayat chat.
"""

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from main import app
from app.services.analytics_engine import execute_intent_query

client = TestClient(app)


def test_execute_intent_query_top_products():
    """Menguji eksekusi query produk terlaris (top product) dengan Pandas."""
    df = pd.DataFrame([
        {"produk": "Kopi Gula Aren", "qty": 10, "harga": 18000, "total": 180000},
        {"produk": "Teh Tarik", "qty": 5, "harga": 12000, "total": 60000},
        {"produk": "Roti Bakar", "qty": 2, "harga": 15000, "total": 30000},
    ])

    intent = {
        "intent_type": "query",
        "operation": "top",
        "dimension": "produk",
        "limit": 2,
    }

    result = execute_intent_query(df, intent)

    assert result["status"] == "success"
    assert result["operation"] == "top"
    assert len(result["items"]) == 2
    assert result["items"][0]["name"] == "Kopi Gula Aren"
    assert result["items"][0]["revenue"] == 180000
    assert result["total_revenue"] == 270000


def test_execute_intent_query_summary():
    """Menguji kalkulasi ringkasan omzet dan rata-rata keranjang."""
    df = pd.DataFrame([
        {"produk": "Menu A", "total": 100000},
        {"produk": "Menu B", "total": 50000},
    ])

    intent = {
        "intent_type": "summary",
        "operation": "sum",
    }

    result = execute_intent_query(df, intent)

    assert result["status"] == "success"
    assert result["total_revenue"] == 150000
    assert result["total_transactions"] == 2
    assert result["avg_basket"] == 75000


def test_execute_intent_query_average():
    """Menguji kalkulasi nilai rata-rata transaksi."""
    df = pd.DataFrame([
        {"produk": "Item 1", "total": 20000},
        {"produk": "Item 2", "total": 40000},
    ])

    intent = {
        "intent_type": "query",
        "operation": "average",
    }

    result = execute_intent_query(df, intent)

    assert result["status"] == "success"
    assert result["avg_basket"] == 30000

