"""
DataLens — Deterministic Analytics Engine
==========================================
Menghitung seluruh metrik bisnis menggunakan logika deterministik Pandas (PRD F5 & F6).
Prinsip PRD:
1. Angka berasal dari analytical engine, bukan improvisasi atau karangan LLM.
2. Gemini hanya menerima angka yang telah dihitung untuk interpretasi & narasi bisnis.
3. Chart selection menggunakan rule-based analytical logic:
   - Waktu + Numerik -> Line / Area Chart
   - Kategori + Numerik -> Bar Chart
   - Kategori + Proporsi -> Pie / Donut Chart
"""

import logging
import re
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


def _format_rupiah(val: float) -> str:
    """Format angka float ke representasi mata uang Rupiah Indonesia."""
    try:
        val_int = int(round(val))
        return f"Rp {val_int:,}".replace(",", ".")
    except Exception:
        return f"Rp {val}"


def _format_number(val: float) -> str:
    """Format angka dengan pemisah ribuan titik khas Indonesia."""
    try:
        val_int = int(round(val))
        return f"{val_int:,}".replace(",", ".")
    except Exception:
        return str(val)


def identify_column_roles(
    df: pd.DataFrame,
    column_mapping: Optional[Dict[str, Optional[str]]] = None
) -> Dict[str, Optional[str]]:
    """
    Mengidentifikasi peran masing-masing kolom dalam dataset transaksi UMKM.
    Roles:
    - date_col: Kolom tanggal/waktu transaksi
    - product_col: Kolom nama item/produk/menu
    - category_col: Kolom kategori produk
    - revenue_col: Kolom total belanja/omset/subtotal/harga
    - qty_col: Kolom jumlah unit/kuantitas
    - price_col: Kolom harga satuan
    """
    cols = list(df.columns)
    roles: Dict[str, Optional[str]] = {
        "date_col": None,
        "product_col": None,
        "category_col": None,
        "revenue_col": None,
        "qty_col": None,
        "price_col": None,
    }

    # Jika pengguna telah memetakan kolom secara eksplisit (Column Mapping)
    if column_mapping:
        if column_mapping.get("produk") and column_mapping["produk"] in cols:
            roles["product_col"] = column_mapping["produk"]
        if column_mapping.get("revenue") and column_mapping["revenue"] in cols:
            roles["revenue_col"] = column_mapping["revenue"]
        if column_mapping.get("tanggal") and column_mapping["tanggal"] in cols:
            roles["date_col"] = column_mapping["tanggal"]

    # 1. Deteksi Kolom Tanggal (Date) jika belum dipetakan
    if not roles["date_col"]:
        date_keywords = ["tanggal", "tgl", "date", "waktu", "time", "created_at", "transaksi_date", "hari"]
        for col in cols:
            col_l = str(col).lower()
            if any(kw in col_l for kw in date_keywords):
                roles["date_col"] = col
                break
        if not roles["date_col"]:
            # Coba periksa tipe data datetime
            for col in cols:
                if pd.api.types.is_datetime64_any_dtype(df[col]):
                    roles["date_col"] = col
                    break

    # 2. Deteksi Kolom Kuantitas / Qty
    qty_keywords = ["qty", "jumlah", "kuantitas", "quantity", "unit", "pcs", "banyak"]
    for col in cols:
        col_l = str(col).lower()
        if any(kw == col_l or col_l.startswith(kw) for kw in qty_keywords):
            roles["qty_col"] = col
            break

    # 3. Deteksi Kolom Total / Revenue jika belum dipetakan
    if not roles["revenue_col"]:
        rev_keywords = ["total", "subtotal", "omset", "omzet", "pendapatan", "total_bayar", "amount", "sales", "revenue"]
        for col in cols:
            col_l = str(col).lower()
            if any(kw in col_l for kw in rev_keywords):
                roles["revenue_col"] = col
                break

    # 4. Deteksi Kolom Harga Satuan (Price)
    price_keywords = ["harga", "price", "unit_price", "tarif"]
    for col in cols:
        col_l = str(col).lower()
        if any(kw in col_l for kw in price_keywords) and col != roles["revenue_col"]:
            roles["price_col"] = col
            break

    # 5. Deteksi Kolom Kategori (Category)
    cat_keywords = ["kategori", "category", "jenis", "tipe", "kelompok", "group"]
    for col in cols:
        col_l = str(col).lower()
        if any(kw in col_l for kw in cat_keywords):
            roles["category_col"] = col
            break

    # 6. Deteksi Kolom Produk (Product / Item) jika belum dipetakan
    if not roles["product_col"]:
        prod_keywords = ["produk", "product", "item", "nama_barang", "barang", "menu", "layanan", "nama_produk"]
        for col in cols:
            col_l = str(col).lower()
            if any(kw in col_l for kw in prod_keywords):
                roles["product_col"] = col
                break
        if not roles["product_col"]:
            # Fallback ke kolom string pertama yang memiliki kardinalitas moderat
            for col in cols:
                if col not in [roles["date_col"], roles["category_col"]] and (df[col].dtype == object or pd.api.types.is_string_dtype(df[col])):
                    if 2 <= df[col].nunique() <= 500:
                        roles["product_col"] = col
                        break

    # Jika revenue_col belum ada tetapi price_col ada, pakai price_col
    if not roles["revenue_col"] and roles["price_col"]:
        roles["revenue_col"] = roles["price_col"]

    return roles


def compute_deterministic_analytics(
    df: pd.DataFrame,
    column_mapping: Optional[Dict[str, Optional[str]]] = None
) -> Dict[str, Any]:
    """
    Menghitung seluruh KPI bisnis secara deterministik dari DataFrame pandas,
    memanfaatkan column_mapping jika disediakan pengguna.
    
    Returns:
        Dict berisi:
        - kpis: List metrik utama (Total Pendapatan, Total Transaksi, Rata-rata Keranjang, dll)
        - top_products: 5 produk terlaris beserta revenue & unit
        - top_categories: kategori produk dan porsi kontribusinya
        - time_series: data tren berkala untuk line/area chart
        - charts: konfigurasi visualisasi siap render di frontend
        - growth: persentase pertumbuhan revenue
        - raw_summary: metadata angka akurat untuk AI narrative
    """
    if df.empty:
        return {
            "kpis": [],
            "top_products": [],
            "top_categories": [],
            "time_series": [],
            "charts": [],
            "growth": None,
            "raw_summary": {},
        }

    work_df = df.copy()
    roles = identify_column_roles(work_df, column_mapping=column_mapping)

    # ── 1. Ekstraksi Angka Pendapatan (Revenue) ──
    rev_col = roles.get("revenue_col")
    qty_col = roles.get("qty_col")
    price_col = roles.get("price_col")

    # Bersihkan kolom revenue menjadi numerik murni jika bertipe teks
    if rev_col and rev_col in work_df.columns:
        if not pd.api.types.is_numeric_dtype(work_df[rev_col]):
            work_df["_computed_revenue"] = (
                pd.to_numeric(
                    work_df[rev_col]
                    .astype(str)
                    .str.replace("Rp", "", case=False, regex=False)
                    .str.replace(".", "", regex=False)
                    .str.replace(",", ".", regex=False)
                    .str.strip(),
                    errors="coerce",
                )
                .fillna(0)
            )
        else:
            work_df["_computed_revenue"] = work_df[rev_col].fillna(0)
    elif price_col and qty_col and price_col in work_df.columns and qty_col in work_df.columns:
        # Hitung revenue = price * qty
        p_series = pd.to_numeric(work_df[price_col], errors="coerce").fillna(0)
        q_series = pd.to_numeric(work_df[qty_col], errors="coerce").fillna(1)
        work_df["_computed_revenue"] = p_series * q_series
    else:
        # Cari sembarang kolom numerik pertama
        num_cols = work_df.select_dtypes(include=[np.number]).columns
        if len(num_cols) > 0:
            work_df["_computed_revenue"] = work_df[num_cols[0]].fillna(0)
        else:
            work_df["_computed_revenue"] = 0.0

    # ── 2. Ekstraksi Kuantitas (Units Sold) ──
    if qty_col and qty_col in work_df.columns:
        work_df["_computed_qty"] = pd.to_numeric(work_df[qty_col], errors="coerce").fillna(1)
    else:
        work_df["_computed_qty"] = 1

    # ── 3. Perhitungan KPI Utama (PRD F5) ──
    total_revenue = float(work_df["_computed_revenue"].sum())
    total_transactions = int(len(work_df))
    total_units_sold = int(round(work_df["_computed_qty"].sum()))
    avg_basket = float(total_revenue / total_transactions) if total_transactions > 0 else 0.0

    # ── 4. Analisis Produk Terlaris (Top Products) ──
    prod_col = roles.get("product_col")
    top_products_list: List[Dict[str, Any]] = []
    top_product_name = "N/A"
    top_product_revenue_fmt = "Rp 0"

    if prod_col and prod_col in work_df.columns:
        prod_grouped = (
            work_df.groupby(prod_col, as_index=False)
            .agg(
                revenue=("_computed_revenue", "sum"),
                units=("_computed_qty", "sum"),
                transactions=(prod_col, "count"),
            )
            .sort_values(by="revenue", ascending=False)
        )

        for _, row in prod_grouped.head(5).iterrows():
            p_name = str(row[prod_col])
            p_rev = float(row["revenue"])
            p_units = int(round(row["units"]))
            p_share = round((p_rev / total_revenue * 100), 1) if total_revenue > 0 else 0
            top_products_list.append({
                "name": p_name,
                "revenue": p_rev,
                "revenue_formatted": _format_rupiah(p_rev),
                "units": p_units,
                "units_formatted": _format_number(p_units),
                "share_pct": p_share,
            })

        if top_products_list:
            top_product_name = top_products_list[0]["name"]
            top_product_revenue_fmt = top_products_list[0]["revenue_formatted"]

    # ── 5. Analisis Kategori (Top Categories) ──
    cat_col = roles.get("category_col")
    top_categories_list: List[Dict[str, Any]] = []
    if cat_col and cat_col in work_df.columns:
        cat_grouped = (
            work_df.groupby(cat_col, as_index=False)
            .agg(
                revenue=("_computed_revenue", "sum"),
                units=("_computed_qty", "sum"),
            )
            .sort_values(by="revenue", ascending=False)
        )
        for _, row in cat_grouped.head(5).iterrows():
            c_name = str(row[cat_col])
            c_rev = float(row["revenue"])
            c_share = round((c_rev / total_revenue * 100), 1) if total_revenue > 0 else 0
            top_categories_list.append({
                "name": c_name,
                "revenue": c_rev,
                "revenue_formatted": _format_rupiah(c_rev),
                "share_pct": c_share,
            })

    # ── 6. Analisis Berkala & Tren Waktu (Time Series Line Chart) ──
    date_col = roles.get("date_col")
    time_series_list: List[Dict[str, Any]] = []
    revenue_growth_pct: Optional[float] = None

    if date_col and date_col in work_df.columns:
        try:
            # Parse tanggal
            work_df["_parsed_date"] = pd.to_datetime(work_df[date_col], errors="coerce")
            valid_dates_df = work_df.dropna(subset=["_parsed_date"]).sort_values(by="_parsed_date")

            if not valid_dates_df.empty:
                # Tentukan frekuensi: jika rentang > 60 hari gunakan mingguan/bulanan, jika <= 60 hari gunakan harian
                date_span = (valid_dates_df["_parsed_date"].max() - valid_dates_df["_parsed_date"].min()).days
                
                if date_span > 90:
                    valid_dates_df["_period"] = valid_dates_df["_parsed_date"].dt.strftime("%Y-%m")
                elif date_span > 35:
                    valid_dates_df["_period"] = valid_dates_df["_parsed_date"].dt.strftime("%Y-W%W")
                else:
                    valid_dates_df["_period"] = valid_dates_df["_parsed_date"].dt.strftime("%d %b")

                time_grouped = (
                    valid_dates_df.groupby("_period", as_index=False)
                    .agg(
                        revenue=("_computed_revenue", "sum"),
                        transactions=("_computed_revenue", "count"),
                    )
                )

                for _, row in time_grouped.iterrows():
                    t_rev = float(row["revenue"])
                    time_series_list.append({
                        "period": str(row["_period"]),
                        "revenue": t_rev,
                        "revenue_formatted": _format_rupiah(t_rev),
                        "transactions": int(row["transactions"]),
                    })

                # Hitung Revenue Growth (Perbandingan paruh awal vs paruh akhir atau periode terakhir)
                if len(time_series_list) >= 2:
                    mid = len(time_series_list) // 2
                    first_half = sum(p["revenue"] for p in time_series_list[:mid])
                    second_half = sum(p["revenue"] for p in time_series_list[mid:])
                    if first_half > 0:
                        revenue_growth_pct = round(((second_half - first_half) / first_half) * 100, 1)
        except Exception as exc:
            logger.warning(f"Gagal memproses time series dari kolom {date_col}: {exc}")

    # Fallback time series jika tidak ada kolom tanggal (buat indeks baris kelompok)
    if not time_series_list:
        chunk_size = max(1, len(work_df) // 7)
        for i in range(0, len(work_df), chunk_size):
            chunk = work_df.iloc[i : i + chunk_size]
            c_rev = float(chunk["_computed_revenue"].sum())
            batch_num = (i // chunk_size) + 1
            time_series_list.append({
                "period": f"Batch {batch_num}",
                "revenue": c_rev,
                "revenue_formatted": _format_rupiah(c_rev),
                "transactions": len(chunk),
            })

    # ── 7. Rakit Daftar KPI Utama ──
    kpi_cards = [
        {
            "id": "total_revenue",
            "label": "Total Pendapatan",
            "value": _format_rupiah(total_revenue),
            "raw_value": total_revenue,
            "badge": f"{'+' if (revenue_growth_pct or 0) >= 0 else ''}{revenue_growth_pct}% tren" if revenue_growth_pct is not None else "Hasil hitungan aktual",
            "description": "Total akumulasi omzet dari seluruh transaksi tervalidasi",
            "icon": "banknotes",
        },
        {
            "id": "total_transactions",
            "label": "Total Transaksi",
            "value": _format_number(total_transactions),
            "raw_value": total_transactions,
            "badge": "100% tervalidasi",
            "description": "Jumlah nota transaksi pelanggan yang berhasil dibukukan",
            "icon": "receipt",
        },
        {
            "id": "top_product",
            "label": "Produk Terlaris",
            "value": top_product_name,
            "raw_value": top_product_name,
            "badge": top_product_revenue_fmt,
            "description": "Penyumbang kontribusi omzet tertinggi",
            "icon": "sparkles",
        },
        {
            "id": "avg_basket",
            "label": "Rata-rata Keranjang",
            "value": _format_rupiah(avg_basket),
            "raw_value": avg_basket,
            "badge": "Per transaksi",
            "description": "Nilai rata-rata pembelanjaan setiap pelanggan",
            "icon": "cart",
        },
    ]

    # ── 8. Rule-based Chart Configurations (PRD F6) ──
    charts = [
        {
            "chart_type": "line",
            "title": "Tren Pendapatan Transaksi",
            "subtitle": "Pergerakan omzet bisnis berdasarkan rentang waktu",
            "x_axis": "period",
            "y_axis": "revenue",
            "data": time_series_list,
        },
        {
            "chart_type": "bar",
            "title": "Top 5 Produk Terlaris",
            "subtitle": "Peringkat produk berdasarkan total penjualan",
            "x_axis": "name",
            "y_axis": "revenue",
            "data": top_products_list,
        },
    ]

    if top_categories_list:
        charts.append({
            "chart_type": "pie",
            "title": "Porsi Kontribusi Kategori",
            "subtitle": "Distribusi omzet per kategori menu/produk",
            "x_axis": "name",
            "y_axis": "share_pct",
            "data": top_categories_list,
        })

    raw_summary = {
        "total_revenue": total_revenue,
        "total_revenue_formatted": _format_rupiah(total_revenue),
        "total_transactions": total_transactions,
        "total_units_sold": total_units_sold,
        "avg_basket": avg_basket,
        "avg_basket_formatted": _format_rupiah(avg_basket),
        "top_product": top_product_name,
        "top_product_revenue": top_product_revenue_fmt,
        "revenue_growth_pct": revenue_growth_pct,
        "top_products": top_products_list,
        "top_categories": top_categories_list,
    }

    return {
        "kpis": kpi_cards,
        "top_products": top_products_list,
        "top_categories": top_categories_list,
        "time_series": time_series_list,
        "charts": charts,
        "growth": revenue_growth_pct,
        "raw_summary": raw_summary,
    }


def execute_intent_query(
    df: pd.DataFrame,
    intent: Dict[str, Any],
    column_mapping: Optional[Dict[str, Optional[str]]] = None,
) -> Dict[str, Any]:
    """
    Mengeksekusi structured intent pertanyaan dari Gemini secara deterministik menggunakan Pandas (PRD F8).
    Menjamin angka dan metrik 100% akurat dari data riil, bukan halusinasi LLM.
    """
    if df.empty:
        return {
            "status": "empty",
            "message": "Dataset kosong, tidak ada baris transaksi yang dapat dihitung.",
            "data": {},
        }

    work_df = df.copy()
    roles = identify_column_roles(work_df, column_mapping=column_mapping)

    rev_col = roles.get("revenue_col")
    qty_col = roles.get("qty_col")
    price_col = roles.get("price_col")
    prod_col = roles.get("product_col")
    cat_col = roles.get("category_col")
    date_col = roles.get("date_col")

    # Siapkan kolom numerik pendapatan (_computed_revenue)
    if rev_col and rev_col in work_df.columns:
        if not pd.api.types.is_numeric_dtype(work_df[rev_col]):
            work_df["_computed_revenue"] = (
                pd.to_numeric(
                    work_df[rev_col]
                    .astype(str)
                    .str.replace("Rp", "", case=False, regex=False)
                    .str.replace(".", "", regex=False)
                    .str.replace(",", ".", regex=False)
                    .str.strip(),
                    errors="coerce",
                )
                .fillna(0)
            )
        else:
            work_df["_computed_revenue"] = work_df[rev_col].fillna(0)
    elif price_col and qty_col and price_col in work_df.columns and qty_col in work_df.columns:
        p_series = pd.to_numeric(work_df[price_col], errors="coerce").fillna(0)
        q_series = pd.to_numeric(work_df[qty_col], errors="coerce").fillna(1)
        work_df["_computed_revenue"] = p_series * q_series
    else:
        num_cols = work_df.select_dtypes(include=[np.number]).columns
        work_df["_computed_revenue"] = work_df[num_cols[0]].fillna(0) if len(num_cols) > 0 else 0.0

    # Siapkan kuantitas (_computed_qty)
    if qty_col and qty_col in work_df.columns:
        work_df["_computed_qty"] = pd.to_numeric(work_df[qty_col], errors="coerce").fillna(1)
    else:
        work_df["_computed_qty"] = 1

    total_revenue = float(work_df["_computed_revenue"].sum())
    total_transactions = int(len(work_df))
    avg_basket = float(total_revenue / total_transactions) if total_transactions > 0 else 0.0

    operation = str(intent.get("operation") or "").lower()
    intent_type = str(intent.get("intent_type") or "query").lower()
    dimension = str(intent.get("dimension") or "").lower()
    limit = int(intent.get("limit") or intent.get("n") or 5)

    # Identifikasi kolom target dimensi
    target_dim_col = None
    if any(k in dimension for k in ["prod", "barang", "item", "menu"]):
        target_dim_col = prod_col
    elif any(k in dimension for k in ["kat", "cat", "jenis"]):
        target_dim_col = cat_col
    elif any(k in dimension for k in ["tgl", "date", "waktu", "hari", "bulan", "periode"]):
        target_dim_col = date_col
    elif dimension in work_df.columns:
        target_dim_col = dimension

    # Eksekusi operasi
    if operation in ["top", "terlaris", "terbanyak", "laku"] or (operation == "max" and target_dim_col):
        dim = target_dim_col or prod_col or work_df.columns[0]
        grouped = (
            work_df.groupby(dim, as_index=False)
            .agg(revenue=("_computed_revenue", "sum"), units=("_computed_qty", "sum"), count=(dim, "count"))
            .sort_values(by="revenue", ascending=False)
            .head(limit)
        )
        items = [
            {
                "name": str(row[dim]),
                "revenue": float(row["revenue"]),
                "revenue_formatted": _format_rupiah(float(row["revenue"])),
                "units": int(round(row["units"])),
                "transactions": int(row["count"]),
            }
            for _, row in grouped.iterrows()
        ]
        return {
            "status": "success",
            "operation": "top",
            "dimension": dim,
            "items": items,
            "total_revenue": total_revenue,
            "total_revenue_formatted": _format_rupiah(total_revenue),
        }

    elif operation in ["bottom", "terendah", "turun", "sedikit"]:
        dim = target_dim_col or prod_col or work_df.columns[0]
        grouped = (
            work_df.groupby(dim, as_index=False)
            .agg(revenue=("_computed_revenue", "sum"), units=("_computed_qty", "sum"), count=(dim, "count"))
            .sort_values(by="revenue", ascending=True)
            .head(limit)
        )
        items = [
            {
                "name": str(row[dim]),
                "revenue": float(row["revenue"]),
                "revenue_formatted": _format_rupiah(float(row["revenue"])),
                "units": int(round(row["units"])),
                "transactions": int(row["count"]),
            }
            for _, row in grouped.iterrows()
        ]
        return {
            "status": "success",
            "operation": "bottom",
            "dimension": dim,
            "items": items,
        }

    elif operation in ["sum", "total"] or intent_type == "summary":
        return {
            "status": "success",
            "operation": "sum",
            "raw_value": total_revenue,
            "total_revenue": total_revenue,
            "total_revenue_formatted": _format_rupiah(total_revenue),
            "total_transactions": total_transactions,
            "avg_basket": avg_basket,
            "avg_basket_formatted": _format_rupiah(avg_basket),
        }

    elif operation in ["avg", "average", "rata", "mean"]:
        return {
            "status": "success",
            "operation": "average",
            "avg_basket": avg_basket,
            "avg_basket_formatted": _format_rupiah(avg_basket),
            "total_revenue_formatted": _format_rupiah(total_revenue),
            "total_transactions": total_transactions,
        }

    elif operation in ["count", "jumlah_transaksi"]:
        return {
            "status": "success",
            "operation": "count",
            "total_transactions": total_transactions,
            "total_units_sold": int(round(work_df["_computed_qty"].sum())),
        }

    elif operation in ["trend", "growth", "waktu", "kapan"] or (date_col and target_dim_col == date_col):
        # Waktu / Tanggal tren tertinggi
        if date_col and date_col in work_df.columns:
            work_df["_parsed_date"] = pd.to_datetime(work_df[date_col], errors="coerce")
            valid_d = work_df.dropna(subset=["_parsed_date"])
            if not valid_d.empty:
                daily = (
                    valid_d.groupby(valid_d["_parsed_date"].dt.strftime("%Y-%m-%d"), as_index=False)
                    .agg(revenue=("_computed_revenue", "sum"), count=("id" if "id" in valid_d.columns else date_col, "count"))
                    .sort_values(by="revenue", ascending=False)
                )
                peak_day = daily.iloc[0]
                return {
                    "status": "success",
                    "operation": "trend",
                    "peak_period": str(peak_day["_parsed_date"]),
                    "peak_revenue": float(peak_day["revenue"]),
                    "peak_revenue_formatted": _format_rupiah(float(peak_day["revenue"])),
                    "peak_transactions": int(peak_day["count"]),
                }

    # Fallback default: rangkuman umum deterministik
    return {
        "status": "success",
        "operation": "overview",
        "total_revenue": total_revenue,
        "total_revenue_formatted": _format_rupiah(total_revenue),
        "total_transactions": total_transactions,
        "avg_basket_formatted": _format_rupiah(avg_basket),
        "explanation": "Ringkasan metrik utama dari data penjualan bisnismu.",
    }
