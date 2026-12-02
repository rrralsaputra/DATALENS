"""
DataLens — Data Processing Service
===================================
Modul pemrosesan dataset: validasi file, parsing CSV/XLSX, standardisasi teks (Title Case),
pembersihan numerik murni tanpa imputasi otomatis, validasi baris, dan ekstraksi metadata.
"""

import io
import json
import logging
import re
from typing import Any, Dict, List, Optional, Set, Tuple
import numpy as np
import pandas as pd
from fastapi import HTTPException, status

from app.config import get_settings

logger = logging.getLogger(__name__)

# Ekstensi file yang didukung
ALLOWED_EXTENSIONS = {".csv", ".xlsx"}

# Kata kunci kolom numerik/finansial
NUMERIC_KEYWORDS = [
    "harga", "price", "total", "subtotal", "omset", "omzet", "pendapatan",
    "sales", "amount", "biaya", "tarif", "bayar", "jumlah", "qty", "kuantitas", "quantity"
]


def validate_file_metadata(filename: str, file_size: int) -> str:
    """
    Validasi ekstensi file dan batas ukuran file yang diunggah.
    """
    settings = get_settings()

    if not filename or "." not in filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File tidak memiliki nama atau ekstensi yang valid."
        )

    ext = "." + filename.rsplit(".", 1)[-1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Tipe file '{ext}' tidak didukung. Harap unggah file dengan format .csv atau .xlsx."
        )

    max_size_bytes = settings.max_upload_size_bytes
    if file_size > max_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Ukuran file ({file_size / (1024 * 1024):.2f} MB) melebihi batas maksimal {settings.MAX_UPLOAD_SIZE_MB} MB."
        )

    return ext


def read_file_to_dataframe(file_bytes: bytes, file_ext: str) -> pd.DataFrame:
    """
    Membaca bytes file ke dalam DataFrame pandas dengan penanganan encoding dan format.
    """
    if len(file_bytes) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File yang diunggah kosong."
        )

    try:
        if file_ext == ".csv":
            encodings = ["utf-8", "utf-8-sig", "latin1", "cp1252"]
            df = None
            last_error = None

            for enc in encodings:
                try:
                    df = pd.read_csv(io.BytesIO(file_bytes), encoding=enc)
                    break
                except (UnicodeDecodeError, Exception) as e:
                    last_error = e
                    continue

            if df is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Gagal membaca file CSV. Pastikan encoding teks valid. Detail: {last_error}"
                )
        elif file_ext == ".xlsx":
            df = pd.read_excel(io.BytesIO(file_bytes), engine="openpyxl")
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Format file {file_ext} tidak didukung."
            )

        if df.empty:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File tidak berisi baris data."
            )

        return df

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Error parsing file: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Gagal memproses dan membaca isi file: {str(exc)}"
        )


def _is_numeric_column(col_name: str, series: pd.Series) -> bool:
    """
    Mendeteksi apakah suatu kolom merupakan kolom numerik/keuangan (harga, total, qty, dll)
    baik dari nama kolomnya maupun dari pola konten nilainya (misal ada 'Rp').
    """
    col_lower = str(col_name).lower()
    if any(kw in col_lower for kw in NUMERIC_KEYWORDS):
        return True

    # Cek jika tipe data sudah numerik
    if pd.api.types.is_numeric_dtype(series):
        return True

    # Cek sampel nilai string apakah mengandung 'rp' atau digit berulang
    sample_non_null = series.dropna().astype(str).head(10)
    if any(re.search(r"^\s*rp\b", s, re.IGNORECASE) for s in sample_non_null):
        return True

    return False


def _clean_numeric_text(val: Any) -> Tuple[Optional[float], bool]:
    """
    Membersihkan representasi teks numerik ('Rp 18.000', '18.000,50', '25,000') ke float murni.
    JANGAN lakukan imputasi otomatis (jangan ubah None/kosong menjadi 0).
    
    Returns:
        (parsed_value, is_invalid_conversion)
    """
    if pd.isna(val) or val is None:
        return None, False

    val_str = str(val).strip()
    if val_str.lower() in ["", "nan", "none", "null", "undefined"]:
        return None, False

    # Jika sudah int atau float
    if isinstance(val, (int, float, np.integer, np.floating)):
        return float(val), False

    # Bersihkan prefix Rp, IDR, spasi, simbol mata uang
    cleaned = re.sub(r"(?i)\b(rp|idr)\b", "", val_str)
    cleaned = cleaned.replace(" ", "").strip()

    # Format angka Indonesia vs Internasional:
    # Contoh: 18.000 -> 18000; 18.000,50 -> 18000.50; 18,000.00 -> 18000.00
    if "." in cleaned and "," in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):
            # Format Indonesia: titik adalah ribuan, koma adalah desimal
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:
            # Format Internasional: koma adalah ribuan, titik adalah desimal
            cleaned = cleaned.replace(",", "")
    elif "." in cleaned:
        parts = cleaned.split(".")
        if len(parts) > 1 and all(len(p) == 3 for p in parts[1:]):
            # Ribuan khas Indonesia tanpa desimal: 18.000 atau 1.500.000
            cleaned = cleaned.replace(".", "")
        else:
            # Bisa jadi desimal biasa seperti 18.5
            pass
    elif "," in cleaned:
        # Jika koma tunggal, bisa jadi desimal (contoh: 18,5) atau ribuan (contoh: 18,000)
        parts = cleaned.split(",")
        if len(parts) == 2 and len(parts[1]) == 3:
            cleaned = cleaned.replace(",", "")
        else:
            cleaned = cleaned.replace(",", ".")

    try:
        parsed_num = float(cleaned)
        return parsed_num, False
    except (ValueError, TypeError):
        # Nilai tidak dapat dikonversi ke numerik (misal: "gratis", "promo", teks acak)
        return None, True


def clean_and_standardize_data(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, Set[int]]]:
    """
    1. Standardisasi Teks:
       - Terapkan Title Case dan hapus spasi berlebih pada semua kolom teks.
       - Pertahankan nilai null/NaN (JANGAN konversi menjadi string 'None' atau 'Tidak Diketahui').
    2. Pembersihan Numerik:
       - Hapus karakter non-numerik ('Rp', dll) dari kolom harga/total/keuangan.
       - JANGAN lakukan imputasi otomatis (jangan isi 0).
       - Lacak baris yang gagal dikonversi ke numerik untuk validasi baris.
       
    Returns:
        (cleaned_df, numeric_failed_tracker)
    """
    cleaned_df = df.copy()
    numeric_failed_tracker: Dict[str, Set[int]] = {}

    for col in cleaned_df.columns:
        series = cleaned_df[col]
        is_num_col = _is_numeric_column(col, series)

        if is_num_col:
            numeric_failed_tracker[col] = set()
            new_vals: List[Optional[float]] = []

            for idx, val in enumerate(series):
                row_num = idx + 1
                parsed_val, is_invalid = _clean_numeric_text(val)
                new_vals.append(parsed_val)
                if is_invalid:
                    numeric_failed_tracker[col].add(row_num)

            cleaned_df[col] = new_vals
        else:
            # Kolom teks: Title Case dan hapus spasi berlebih
            # Hindari mengubah tipe date/datetime atau kolom non-string murni
            if series.dtype == object or pd.api.types.is_string_dtype(series):
                def _title_clean(val: Any) -> Any:
                    if pd.isna(val) or val is None:
                        return None
                    val_s = str(val).strip()
                    if val_s.lower() in ["", "nan", "none", "null", "undefined"]:
                        return None
                    # Hapus spasi berlebih dan jadikan Title Case
                    normalized_space = re.sub(r"\s+", " ", val_s)
                    return normalized_space.title()

                cleaned_df[col] = series.apply(_title_clean)

    return cleaned_df, numeric_failed_tracker


def validate_dataset_rows(
    df: pd.DataFrame,
    numeric_failed_tracker: Optional[Dict[str, Set[int]]] = None
) -> Tuple[List[Dict[str, Any]], Dict[int, str], Set[int]]:
    """
    Validasi Baris:
    Memeriksa setiap baris data. Jika ada baris yang memiliki nilai kosong (null/missing)
    atau gagal dikonversi ke numerik, berikan label khusus:
    - status: "Perlu Dicek" (atau "Oke" jika bersih)
    - reason: "Kolom Harga tidak valid" atau "Kolom Kategori kosong"
    
    Returns:
        - row_issues: List dict seluruh baris yang bermasalah (dikirimkan ke frontend)
        - row_reasons_map: Dict mapping row_number -> string gabungan reason
        - flagged_indices: Set row_number yang bermasalah (1-indexed)
    """
    numeric_failed_tracker = numeric_failed_tracker or {}
    row_issues: List[Dict[str, Any]] = []
    row_reasons_map: Dict[int, str] = {}
    flagged_indices: Set[int] = set()

    total_rows = len(df)

    for idx in range(total_rows):
        row_num = idx + 1
        reasons: List[str] = []

        for col in df.columns:
            val = df.at[idx, col]
            col_display = str(col).replace("_", " ").title()

            # 1. Cek jika kolom numerik gagal dikonversi
            if col in numeric_failed_tracker and row_num in numeric_failed_tracker[col]:
                reasons.append(f"Kolom {col_display} tidak valid")

            # 2. Cek jika nilai kosong/missing (null, NaN, atau string kosong)
            elif pd.isna(val) or val is None or str(val).strip().lower() in ["", "none", "nan", "null"]:
                reasons.append(f"Kolom {col_display} kosong")

        if reasons:
            reason_str = ", ".join(reasons)
            row_reasons_map[row_num] = reason_str
            flagged_indices.add(row_num)
            row_issues.append({
                "row_number": row_num,
                "status": "Perlu Dicek",
                "reason": reason_str,
                "reasons": reasons,
            })

    return row_issues, row_reasons_map, flagged_indices


def extract_metadata(
    df: pd.DataFrame,
    row_issues: Optional[List[Dict[str, Any]]] = None,
    flagged_row_indices: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """
    Ekstrak metadata dataset dari DataFrame pandas:
    - row_count: Total jumlah baris
    - column_count: Total jumlah kolom
    - columns: Daftar kolom beserta tipe data
    - missing_values: Hitungan missing values per kolom dan total
    - sample_rows: 5 baris pertama dalam format JSON serializable (tanpa imputasi palsu)
    - row_issues: Baris-baris bermasalah dengan status "Perlu Dicek" dan reason
    - anomalies: Rekomendasi Human-in-the-Loop review
    """
    row_count = int(len(df))
    column_count = int(len(df.columns))

    columns_info: List[Dict[str, str]] = [
        {
            "name": str(col),
            "dtype": str(df[col].dtype),
        }
        for col in df.columns
    ]

    missing_by_col = {str(col): int(df[col].isna().sum()) for col in df.columns}
    total_missing = int(sum(missing_by_col.values()))

    # Sample rows (5 baris pertama)
    sample_5 = df.head(5)
    sample_rows = json.loads(sample_5.to_json(orient="records", date_format="iso"))

    from app.services.anomaly_detector import detect_anomalies
    anomalies = detect_anomalies(df)

    # Sinkronisasi flagged_row_indices dari validasi baris ke anomali
    if flagged_row_indices:
        merged_indices = sorted(list(set(anomalies.get("flagged_row_indices", []) + flagged_row_indices)))
        anomalies["flagged_row_indices"] = merged_indices
        if merged_indices:
            anomalies["has_anomalies"] = True

    return {
        "row_count": row_count,
        "column_count": column_count,
        "columns": columns_info,
        "missing_values": {
            "total": total_missing,
            "by_column": missing_by_col,
        },
        "sample_rows": sample_rows,
        "row_issues": row_issues or [],
        "flagged_row_indices": flagged_row_indices or [],
        "anomalies": anomalies,
    }


def process_dataset_file(filename: str, file_bytes: bytes) -> Tuple[Dict[str, Any], pd.DataFrame]:
    """
    Alur pemrosesan dataset lengkap:
    1. Validasi tipe file & batas ukuran
    2. Parsing file ke pandas DataFrame
    3. Standardisasi Teks (Title Case & hapus spasi berlebih)
    4. Pembersihan Numerik (Hapus 'Rp' tanpa imputasi otomatis)
    5. Validasi Baris (Tandai 'Perlu Dicek' beserta reason spesifik)
    6. Ekstraksi metadata dataset lengkap
    
    Returns:
        Tuple berupa (metadata_dict, cleaned_dataframe)
    """
    file_ext = validate_file_metadata(filename=filename, file_size=len(file_bytes))
    raw_df = read_file_to_dataframe(file_bytes=file_bytes, file_ext=file_ext)

    # Standardisasi teks & pembersihan numerik murni
    cleaned_df, numeric_failed_tracker = clean_and_standardize_data(raw_df)

    # Validasi setiap baris
    row_issues, row_reasons_map, flagged_indices = validate_dataset_rows(cleaned_df, numeric_failed_tracker)

    # Ekstraksi metadata
    metadata = extract_metadata(
        df=cleaned_df,
        row_issues=row_issues,
        flagged_row_indices=sorted(list(flagged_indices)),
    )
    metadata["row_reasons"] = row_reasons_map

    return metadata, cleaned_df
