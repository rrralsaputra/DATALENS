"""
DataLens — Anomaly Detection & Correction Recommendation Engine
===============================================================
Mendeteksi anomali pada dataset:
- Duplikat baris
- Missing values (nilai kosong)
- Ketidakkonsistenan penulisan kategori / casing (e.g., 'Kopi Susu' vs 'kopi susu')
- Nilai numerik tidak valid / teks pada kolom angka
- Menandai baris bermasalah (is_flagged = True)
- Menghasilkan rekomendasi perbaikan berbasis Human-in-the-Loop (PRD F3)
"""

import logging
import re
from typing import Any, Dict, List, Optional, Set, Tuple
import pandas as pd

logger = logging.getLogger(__name__)


def detect_anomalies(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Mendeteksi anomali dan menghasilkan rekomendasi perbaikan data terstruktur
    sesuai prinsip Human-in-the-Loop DataLens (PRD F3).
    
    Args:
        df: pandas DataFrame dari dataset transaksi
        
    Returns:
        Dict berisi:
        - has_anomalies: bool
        - total_issues: int
        - summary_friendly: str (pesan ramah dalam Bahasa Indonesia)
        - flagged_row_indices: List[int] (indeks baris 1-indexed yang bermasalah)
        - issues: List[Dict] (daftar masalah dan opsi perbaikan yang dapat dipilih user)
    """
    issues: List[Dict[str, Any]] = []
    flagged_indices: Set[int] = set()
    total_rows = len(df)

    # ─────────────────────────────────────────────────────────────
    # 1. Deteksi Baris Duplikat (PRD F3.B)
    # ─────────────────────────────────────────────────────────────
    dup_mask = df.duplicated(keep="first")
    dup_count = int(dup_mask.sum())
    if dup_count > 0:
        dup_indices = [int(i) + 1 for i in df[dup_mask].index.tolist()]
        flagged_indices.update(dup_indices)
        
        # Ambil sampel 3 baris duplikat untuk ditampilkan ke pengguna
        sample_dups = df[dup_mask].head(3).to_dict(orient="records")
        
        issues.append({
            "id": "issue_duplicate_rows",
            "type": "duplicate",
            "column": None,
            "title": f"Ditemukan {dup_count} Transaksi Duplikat",
            "description": (
                f"Kami menemukan {dup_count} transaksi yang datanya identik persis dengan transaksi lain. "
                "Menyimpan duplikat bisa membuat hitungan omzet dan jumlah penjualan terhitung ganda."
            ),
            "affected_rows_count": dup_count,
            "affected_row_numbers": dup_indices[:15],
            "sample": sample_dups,
            "suggested_action": "remove_duplicates",
            "options": [
                {
                    "action": "remove_duplicates",
                    "label": "Hapus Duplikat (Disarankan)",
                    "description": f"Hapus {dup_count} baris duplikat agar data akurat",
                    "is_recommended": True,
                },
                {
                    "action": "keep",
                    "label": "Biarkan Tetap Ada",
                    "description": "Pertahankan semua baris tanpa perubahan",
                    "is_recommended": False,
                },
            ],
        })

    # ─────────────────────────────────────────────────────────────
    # 2. Deteksi Missing Values per Kolom (PRD F3.A)
    # ─────────────────────────────────────────────────────────────
    for col in df.columns:
        null_mask = df[col].isna() | (df[col].astype(str).str.strip().isin(["", "nan", "None", "null", "NULL", "NaN"]))
        null_count = int(null_mask.sum())
        
        if null_count > 0:
            null_indices = [int(i) + 1 for i in df[null_mask].index.tolist()]
            flagged_indices.update(null_indices)
            
            # Tentukan apakah kolom berupa teks atau angka
            is_numeric_col = pd.api.types.is_numeric_dtype(df[col]) or any(
                term in str(col).lower() for term in ["harga", "total", "jumlah", "qty", "subtotal", "price", "amount"]
            )
            
            if is_numeric_col:
                default_fill_val = 0
                fill_label = "Isi dengan Angka 0 (Disarankan)"
            else:
                default_fill_val = "Tidak Diketahui"
                fill_label = "Isi dengan 'Tidak Diketahui' (Disarankan)"

            issues.append({
                "id": f"issue_missing_{col}",
                "type": "missing_value",
                "column": str(col),
                "title": f"Nilai Kosong pada Kolom '{col}'",
                "description": (
                    f"Ada {null_count} baris yang tidak memiliki isi pada kolom '{col}'. "
                    "Data yang kosong dapat mempengaruhi keakuratan ringkasan metrik."
                ),
                "affected_rows_count": null_count,
                "affected_row_numbers": null_indices[:15],
                "suggested_action": "fill_default",
                "default_value": default_fill_val,
                "options": [
                    {
                        "action": "fill_default",
                        "label": fill_label,
                        "description": f"Ganti nilai kosong dengan '{default_fill_val}'",
                        "is_recommended": True,
                    },
                    {
                        "action": "drop_rows",
                        "label": f"Hapus {null_count} Baris Ini",
                        "description": "Keluarkan transaksi yang tidak lengkap dari analisis",
                        "is_recommended": False,
                    },
                    {
                        "action": "ignore",
                        "label": "Biarkan Kosong",
                        "description": "Lanjutkan tanpa mengisi nilai kosong",
                        "is_recommended": False,
                    },
                ],
            })

    # ─────────────────────────────────────────────────────────────
    # 3. Deteksi Ketidakkonsistenan Kategori / Casing (PRD F3.C)
    # Contoh: 'Kopi Susu', 'kopi susu', 'Kopi susu '
    # ─────────────────────────────────────────────────────────────
    for col in df.columns:
        # Periksa kolom bertipe teks/objek
        if df[col].dtype == object or pd.api.types.is_string_dtype(df[col]):
            # Hindari memeriksa kolom berdimensi ID yang unik per baris
            non_null_series = df[col].dropna().astype(str).str.strip()
            unique_count = non_null_series.nunique()
            if 1 < unique_count <= 250:
                # Kelompokkan berdasarkan representasi normalisasi (lowercase & single whitespace)
                clusters: Dict[str, List[str]] = {}
                for val in non_null_series.unique():
                    if not val:
                        continue
                    norm_key = re.sub(r"\s+", " ", val.strip().lower())
                    clusters.setdefault(norm_key, []).append(val)

                for norm_key, variants in clusters.items():
                    if len(variants) > 1:
                        # Ditemukan variasi penulisan untuk entitas yang sama
                        # Cari varian yang paling sering muncul sebagai rekomendasi kanonikal
                        val_counts = non_null_series[non_null_series.isin(variants)].value_counts()
                        canonical_candidate = str(val_counts.index[0])
                        # Utamakan Title Case jika ada varian Title Case
                        for v in variants:
                            if v.istitle() and len(v) > 2:
                                canonical_candidate = v
                                break

                        affected_mask = df[col].astype(str).str.strip().isin(variants)
                        affected_count = int(affected_mask.sum())
                        aff_indices = [int(i) + 1 for i in df[affected_mask].index.tolist()]
                        flagged_indices.update(aff_indices)

                        issues.append({
                            "id": f"issue_category_{col}_{norm_key.replace(' ', '_')}",
                            "type": "inconsistent_category",
                            "column": str(col),
                            "title": f"Variasi Penulisan pada Kolom '{col}'",
                            "description": (
                                f"Kami menemukan {len(variants)} penulisan berbeda yang merujuk pada hal yang sama: "
                                f"{', '.join([repr(v) for v in variants[:4]])}. "
                                f"Mau kita seragamkan menjadi '{canonical_candidate}'?"
                            ),
                            "canonical_value": canonical_candidate,
                            "variants": variants,
                            "affected_rows_count": affected_count,
                            "affected_row_numbers": aff_indices[:15],
                            "suggested_action": "merge",
                            "options": [
                                {
                                    "action": "merge",
                                    "label": f"Satukan jadi '{canonical_candidate}' (Disarankan)",
                                    "description": f"Ubah semua {len(variants)} variasi penulisan menjadi '{canonical_candidate}'",
                                    "is_recommended": True,
                                },
                                {
                                    "action": "keep",
                                    "label": "Biarkan Berbeda",
                                    "description": "Tetap anggap sebagai entitas terpisah",
                                    "is_recommended": False,
                                },
                            ],
                        })

    # ─────────────────────────────────────────────────────────────
    # 4. Deteksi Nilai Numerik Tidak Valid (PRD F3.D)
    # Kolom dengan nama harga, total, qty, jumlah yang memiliki teks non-angka
    # ─────────────────────────────────────────────────────────────
    numeric_name_keywords = ["harga", "total", "jumlah", "qty", "kuantitas", "subtotal", "omset", "price", "amount"]
    for col in df.columns:
        col_lower = str(col).lower()
        if any(kw in col_lower for kw in numeric_name_keywords):
            # Jika belum numerik, periksa apakah ada teks yang tidak bisa di-cast
            if not pd.api.types.is_numeric_dtype(df[col]):
                # Coba parse ke numerik
                cleaned_series = (
                    df[col]
                    .astype(str)
                    .str.replace("Rp", "", case=False, regex=False)
                    .str.replace(".", "", regex=False)
                    .str.replace(",", ".", regex=False)
                    .str.strip()
                )
                coerced = pd.to_numeric(cleaned_series, errors="coerce")
                invalid_mask = coerced.isna() & df[col].notna()
                invalid_count = int(invalid_mask.sum())
                
                if invalid_count > 0:
                    inv_indices = [int(i) + 1 for i in df[invalid_mask].index.tolist()]
                    flagged_indices.update(inv_indices)
                    sample_invalids = df[col][invalid_mask].head(3).tolist()

                    issues.append({
                        "id": f"issue_invalid_numeric_{col}",
                        "type": "invalid_numeric",
                        "column": str(col),
                        "title": f"Nilai Non-Angka pada Kolom '{col}'",
                        "description": (
                            f"Kolom '{col}' memiliki {invalid_count} nilai yang belum bisa dibaca sebagai angka "
                            f"(contoh: {sample_invalids}). "
                            "Kolom ini dibutuhkan untuk menghitung total pendapatan dan transaksi."
                        ),
                        "affected_rows_count": invalid_count,
                        "affected_row_numbers": inv_indices[:15],
                        "suggested_action": "coerce_numeric",
                        "options": [
                            {
                                "action": "coerce_numeric",
                                "label": "Bersihkan & Konversi ke Angka (Disarankan)",
                                "description": "Hapus simbol mata uang dan ubah nilai teks yang tidak valid menjadi 0",
                                "is_recommended": True,
                            },
                            {
                                "action": "drop_rows",
                                "label": f"Hapus {invalid_count} Baris Ini",
                                "description": "Hapus baris yang berisi nilai non-angka",
                                "is_recommended": False,
                            },
                            {
                                "action": "ignore",
                                "label": "Biarkan Apa Adanya",
                                "description": "Lanjutkan tanpa melakukan konversi",
                                "is_recommended": False,
                            },
                        ],
                    })

    total_issues = len(issues)
    has_anomalies = total_issues > 0

    if has_anomalies:
        summary_friendly = (
            f"Data kamu sudah masuk ({total_rows:,} transaksi, {len(df.columns)} kolom). "
            f"Aku menemukan {total_issues} hal yang sebaiknya kamu cek dan konfirmasi "
            "sebelum kita lanjut ke dashboard analitik."
        )
    else:
        summary_friendly = (
            f"Datanya rapi sekali! Kami memeriksa seluruh {total_rows:,} baris transaksi "
            "dan tidak menemukan anomali yang perlu diperbaiki. Siap dianalisis!"
        )

    return {
        "has_anomalies": has_anomalies,
        "total_issues": total_issues,
        "summary_friendly": summary_friendly,
        "flagged_row_indices": sorted(list(flagged_indices)),
        "issues": issues,
    }


def apply_corrections(
    df: pd.DataFrame,
    resolutions: List[Dict[str, Any]],
    issues: List[Dict[str, Any]],
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Menerapkan keputusan perbaikan user terhadap DataFrame.
    
    Args:
        df: DataFrame asli yang akan diperbaiki
        resolutions: Daftar keputusan user, format: [{"issue_id": str, "action": str, ...}]
        issues: Daftar issue asli dari hasil profiling deteksi anomali
        
    Returns:
        Tuple berupa:
        - DataFrame yang telah dibersihkan
        - Ringkasan aksi yang telah dieksekusi (applied_summary)
    """
    cleaned_df = df.copy()
    issues_map = {iss["id"]: iss for iss in issues}
    applied_actions: List[Dict[str, Any]] = []

    for res in resolutions:
        issue_id = res.get("issue_id")
        action = res.get("action")
        issue = issues_map.get(issue_id)
        if not issue or not action or action in ["keep", "ignore"]:
            continue

        issue_type = issue.get("type")
        col = issue.get("column")

        # 1. Hapus Duplikat
        if issue_type == "duplicate" and action == "remove_duplicates":
            before_len = len(cleaned_df)
            cleaned_df = cleaned_df.drop_duplicates(keep="first")
            after_len = len(cleaned_df)
            removed = before_len - after_len
            applied_actions.append({
                "issue_id": issue_id,
                "action": action,
                "message": f"Berhasil menghapus {removed} baris transaksi duplikat.",
            })

        # 2. Penyeragaman Kategori (Merge Casing / Variants)
        elif issue_type == "inconsistent_category" and action == "merge":
            canonical = res.get("canonical_value") or issue.get("canonical_value")
            variants = issue.get("variants", [])
            if col and col in cleaned_df.columns and canonical and variants:
                # Ganti varian
                cleaned_df[col] = cleaned_df[col].astype(str).str.strip()
                cleaned_df[col] = cleaned_df[col].replace({v.strip(): canonical for v in variants})
                applied_actions.append({
                    "issue_id": issue_id,
                    "action": action,
                    "message": f"Berhasil menyeragamkan penulisan kolom '{col}' menjadi '{canonical}'.",
                })

        # 3. Pengisian Missing Values
        elif issue_type == "missing_value":
            if col and col in cleaned_df.columns:
                if action == "fill_default":
                    default_val = res.get("default_value", issue.get("default_value", "Tidak Diketahui"))
                    # Ganti string kosong dan NaN
                    cleaned_df[col] = cleaned_df[col].replace(
                        ["", "nan", "None", "null", "NULL", "NaN"], None
                    )
                    cleaned_df[col] = cleaned_df[col].fillna(default_val)
                    applied_actions.append({
                        "issue_id": issue_id,
                        "action": action,
                        "message": f"Nilai kosong pada kolom '{col}' telah diisi dengan '{default_val}'.",
                    })
                elif action == "drop_rows":
                    before_len = len(cleaned_df)
                    cleaned_df = cleaned_df[cleaned_df[col].notna() & (cleaned_df[col].astype(str).str.strip() != "")]
                    after_len = len(cleaned_df)
                    applied_actions.append({
                        "issue_id": issue_id,
                        "action": action,
                        "message": f"Menghapus {before_len - after_len} baris dengan nilai kosong pada kolom '{col}'.",
                    })

        # 4. Pembersihan & Konversi Nilai Numerik
        elif issue_type == "invalid_numeric":
            if col and col in cleaned_df.columns:
                if action == "coerce_numeric":
                    cleaned_series = (
                        cleaned_df[col]
                        .astype(str)
                        .str.replace("Rp", "", case=False, regex=False)
                        .str.replace(".", "", regex=False)
                        .str.replace(",", ".", regex=False)
                        .str.strip()
                    )
                    cleaned_df[col] = pd.to_numeric(cleaned_series, errors="coerce").fillna(0)
                    applied_actions.append({
                        "issue_id": issue_id,
                        "action": action,
                        "message": f"Kolom '{col}' berhasil dibersihkan dan dikonversi ke format angka.",
                    })
                elif action == "drop_rows":
                    cleaned_series = (
                        cleaned_df[col]
                        .astype(str)
                        .str.replace("Rp", "", case=False, regex=False)
                        .str.replace(".", "", regex=False)
                        .str.replace(",", ".", regex=False)
                        .str.strip()
                    )
                    valid_mask = pd.to_numeric(cleaned_series, errors="coerce").notna()
                    before_len = len(cleaned_df)
                    cleaned_df = cleaned_df[valid_mask]
                    applied_actions.append({
                        "issue_id": issue_id,
                        "action": action,
                        "message": f"Menghapus {before_len - len(cleaned_df)} baris non-angka pada kolom '{col}'.",
                    })

    # Reset index
    cleaned_df = cleaned_df.reset_index(drop=True)

    summary = {
        "original_rows": len(df),
        "cleaned_rows": len(cleaned_df),
        "actions_applied_count": len(applied_actions),
        "applied_actions": applied_actions,
    }

    return cleaned_df, summary
