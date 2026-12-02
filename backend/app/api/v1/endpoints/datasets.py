"""
DataLens — Dataset Endpoints
=============================
Endpoint untuk unggah file dataset, daftar dataset, detail/preview,
pemeriksaan anomali Human-in-the-Loop, konfirmasi perbaikan, dan editable table.
Semua operasi terisolasi per akun pengguna yang sedang login.
"""

import json
import logging
import math
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
import pandas as pd

from app.models.dataset import (
    ColumnMetadata,
    ConfirmCorrectionsRequest,
    ConfirmCorrectionsResponse,
    DatasetDetail,
    DatasetItem,
    DatasetMetadata,
    DatasetRowCreate,
    DatasetRowItem,
    DatasetRowMutationResponse,
    DatasetRowsResponse,
    DatasetRowUpdate,
    DatasetUploadResponse,
    MissingValuesMetadata,
)
from app.services.analytics_engine import compute_deterministic_analytics
from app.services.anomaly_detector import apply_corrections, detect_anomalies
from app.services.data_processor import process_dataset_file
from app.services.supabase_client import get_supabase_client
from app.core.security import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(get_current_user)])


def _resolve_workspace_id(workspace_id: Optional[str] = None, user_id: Optional[str] = None) -> str:
    """
    Memastikan workspace_id valid dan dimiliki oleh user, atau mengembalikan workspace aktif milik user.
    """
    client = get_supabase_client()

    if workspace_id and isinstance(workspace_id, str) and not workspace_id.startswith("annotation="):
        q = client.table("workspaces").select("id").eq("id", workspace_id)
        if user_id:
            q = q.eq("owner_id", user_id)
        res = q.execute()
        if res.data:
            return res.data[0]["id"]
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace dengan ID '{workspace_id}' tidak ditemukan untuk akun ini."
        )

    # 1. Cari workspace milik user yang sedang login
    if user_id:
        res = client.table("workspaces").select("id").eq("owner_id", user_id).order("created_at").limit(1).execute()
        if res.data:
            return res.data[0]["id"]

        try:
            new_ws = client.table("workspaces").insert({
                "owner_id": user_id,
                "name": "Workspace Utama",
            }).execute()
            if new_ws.data:
                return new_ws.data[0]["id"]
        except Exception as exc:
            logger.warning(f"Gagal membuat workspace untuk user {user_id}: {exc}")

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Sesi pengguna tidak valid atau workspace tidak ditemukan."
    )


def _verify_dataset_ownership(client: Any, dataset_id: str, user_id: str) -> Dict[str, Any]:
    """
    Memverifikasi bahwa dataset ada dan dimiliki oleh user yang sedang login melalui relasi workspace.
    """
    clean_id = str(dataset_id).strip().strip('"').strip("'")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User belum terautentikasi."
        )
    res = client.table("datasets").select("*, workspaces!inner(owner_id)").eq("id", clean_id).eq("workspaces.owner_id", user_id).execute()
    if not res.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset dengan ID '{clean_id}' tidak ditemukan untuk akun Anda."
        )
    dataset = res.data[0]
    dataset["user_id"] = user_id
    return dataset


def _store_dataframe_rows(
    client: Any,
    dataset_id: str,
    df: pd.DataFrame,
    flagged_indices: List[int],
    row_reasons: Optional[Dict[int, str]] = None,
) -> None:
    """
    Menyimpan baris-baris DataFrame ke tabel dataset_rows di Supabase
    dalam batch chunk untuk efisiensi dan keandalan, lengkap dengan label status dan alasan flag.
    """
    # Bersihkan baris lama jika ada
    try:
        client.table("dataset_rows").delete().eq("dataset_id", dataset_id).execute()
    except Exception as exc:
        logger.warning(f"Catatan pembersihan baris lama: {exc}")

    flagged_set = set(flagged_indices)
    reasons_map = row_reasons or {}
    records = json.loads(df.to_json(orient="records", date_format="iso"))

    batch_size = 300
    rows_to_insert = []
    for idx, rec in enumerate(records, start=1):
        is_flagged = idx in flagged_set
        reason = reasons_map.get(idx, "")
        
        # Simpan status & alasan di data_jsonb untuk konsistensi frontend
        rec["_status"] = "Perlu Dicek" if is_flagged else "Oke"
        if is_flagged and reason:
            rec["_reason"] = reason

        rows_to_insert.append({
            "dataset_id": dataset_id,
            "row_number": idx,
            "data_jsonb": rec,
            "is_flagged": is_flagged,
        })

        if len(rows_to_insert) >= batch_size:
            try:
                client.table("dataset_rows").insert(rows_to_insert).execute()
            except Exception as e:
                logger.error(f"Gagal insert batch dataset_rows: {e}", exc_info=True)
            rows_to_insert = []

    if rows_to_insert:
        try:
            client.table("dataset_rows").insert(rows_to_insert).execute()
        except Exception as e:
            logger.error(f"Gagal insert batch akhir dataset_rows: {e}", exc_info=True)


@router.post(
    "/upload",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and process dataset",
    description="Menerima file .csv atau .xlsx, memeriksa anomali, mengekstrak metadata, dan menyimpan rows.",
)
async def upload_dataset(
    file: UploadFile = File(..., description="File dataset (.csv atau .xlsx)"),
    workspace_id: Optional[str] = Form(None, description="ID workspace opsional"),
    name: Optional[str] = Form(None, description="Nama dataset kustom opsional"),
    current_user: Any = Depends(get_current_user),
):
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File harus memiliki nama."
        )

    user_id = str(getattr(current_user, "id", None) or "")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User belum terautentikasi."
        )

    try:
        file_bytes = await file.read()
    except Exception as exc:
        logger.error(f"Gagal membaca upload file: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Gagal membaca konten file yang diunggah."
        )

    metadata_dict, df = process_dataset_file(filename=file.filename, file_bytes=file_bytes)
    clean_ws = str(workspace_id).strip() if isinstance(workspace_id, str) and not workspace_id.startswith("annotation=") else None
    target_workspace_id = _resolve_workspace_id(clean_ws, user_id=user_id)
    clean_name = str(name).strip() if isinstance(name, str) and not name.startswith("annotation=") else None
    dataset_name = clean_name if clean_name else file.filename

    anomalies = metadata_dict.get("anomalies") or detect_anomalies(df)
    has_anomalies = anomalies.get("has_anomalies", False)
    flagged_indices = anomalies.get("flagged_row_indices", [])

    # Status: 'needs_review' jika ada anomali yang perlu konfirmasi, atau 'validated' jika bersih
    initial_status = "needs_review" if has_anomalies else "validated"

    schema_payload = {
        "columns": metadata_dict["columns"],
        "missing_values": metadata_dict["missing_values"],
    }
    profiling_payload = {
        "sample_rows": metadata_dict["sample_rows"],
        "total_missing": metadata_dict["missing_values"]["total"],
        "row_issues": metadata_dict.get("row_issues", []),
        "anomalies": anomalies,
    }

    dataset_record = {
        "workspace_id": target_workspace_id,
        "name": dataset_name,
        "original_filename": file.filename,
        "row_count": metadata_dict["row_count"],
        "column_count": metadata_dict["column_count"],
        "status": initial_status,
        "schema_json": schema_payload,
        "profiling_json": profiling_payload,
    }

    client = get_supabase_client()
    try:
        res = client.table("datasets").insert(dataset_record).execute()
        if not res.data:
            raise RuntimeError("Supabase tidak mengembalikan data yang tersimpan.")
        saved_dataset = res.data[0]
        saved_dataset["user_id"] = user_id
        dataset_id = saved_dataset["id"]
    except Exception as exc:
        logger.error(f"Gagal menyimpan metadata ke Supabase: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Gagal menyimpan metadata dataset ke database: {str(exc)}"
        )

    # Simpan baris data ke dataset_rows beserta label status dan alasan
    _store_dataframe_rows(
        client=client,
        dataset_id=dataset_id,
        df=df,
        flagged_indices=flagged_indices,
        row_reasons=metadata_dict.get("row_reasons", {}),
    )

    return DatasetUploadResponse(
        message="Dataset berhasil diproses dan disimpan.",
        dataset=DatasetDetail(**saved_dataset),
        metadata=DatasetMetadata(**metadata_dict),
    )


@router.get(
    "/{dataset_id}/anomalies",
    summary="Get detected anomalies and recommendations",
    description="Mengambil daftar anomali dan rekomendasi perbaikan data untuk Human-in-the-Loop review.",
)
async def get_dataset_anomalies(
    dataset_id: str,
    current_user: Any = Depends(get_current_user),
):
    user_id = str(getattr(current_user, "id", None) or "")
    client = get_supabase_client()
    dataset = _verify_dataset_ownership(client, dataset_id, user_id)
    clean_id = dataset["id"]

    profiling = dataset.get("profiling_json") or {}
    anomalies = profiling.get("anomalies")

    if not anomalies:
        rows_res = client.table("dataset_rows").select("data_jsonb").eq("dataset_id", clean_id).order("row_number").execute()
        if rows_res.data:
            df = pd.DataFrame([r["data_jsonb"] for r in rows_res.data])
            anomalies = detect_anomalies(df)
            profiling["anomalies"] = anomalies
            client.table("datasets").update({"profiling_json": profiling}).eq("id", clean_id).execute()
        else:
            anomalies = {
                "has_anomalies": False,
                "total_issues": 0,
                "summary_friendly": "Belum ada anomali yang terdeteksi.",
                "flagged_row_indices": [],
                "issues": [],
            }

    return {
        "dataset_id": clean_id,
        "status": dataset.get("status"),
        "anomalies": anomalies,
    }


@router.post(
    "/{dataset_id}/confirm-corrections",
    response_model=ConfirmCorrectionsResponse,
    summary="Confirm and apply data quality corrections",
    description="Menerapkan keputusan perbaikan user (hapus duplikat, seragamkan kategori, isi missing value, dll) sesuai PRD F3.",
)
async def confirm_corrections(
    dataset_id: str,
    payload: ConfirmCorrectionsRequest,
    current_user: Any = Depends(get_current_user),
):
    user_id = str(getattr(current_user, "id", None) or "")
    client = get_supabase_client()
    dataset = _verify_dataset_ownership(client, dataset_id, user_id)
    clean_id = dataset["id"]

    profiling = dataset.get("profiling_json") or {}
    anomalies = profiling.get("anomalies") or {}
    issues = anomalies.get("issues") or []

    # Ambil seluruh baris dari database
    rows_res = client.table("dataset_rows").select("row_number, data_jsonb").eq("dataset_id", clean_id).order("row_number").execute()
    if not rows_res.data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Dataset tidak memiliki baris data untuk diperbaiki."
        )

    df = pd.DataFrame([r["data_jsonb"] for r in rows_res.data])

    resolutions_dicts = [r.model_dump() for r in payload.resolutions]
    cleaned_df, applied_summary = apply_corrections(df=df, resolutions=resolutions_dicts, issues=issues)

    # Re-deteksi anomali pada data yang telah dibersihkan
    new_anomalies = detect_anomalies(cleaned_df)
    new_flagged = new_anomalies.get("flagged_row_indices", [])

    # Simpan ulang rows yang telah bersih ke dataset_rows
    _store_dataframe_rows(client=client, dataset_id=clean_id, df=cleaned_df, flagged_indices=new_flagged)

    # Perbarui rekaman dataset di database
    profiling["anomalies"] = new_anomalies
    sample_5 = cleaned_df.head(5)
    profiling["sample_rows"] = json.loads(sample_5.to_json(orient="records", date_format="iso"))

    client.table("datasets").update({
        "status": "validated",
        "row_count": len(cleaned_df),
        "column_count": len(cleaned_df.columns),
        "profiling_json": profiling,
    }).eq("id", clean_id).execute()

    return ConfirmCorrectionsResponse(
        message="Seluruh rekomendasi perbaikan data berhasil diterapkan.",
        dataset_id=clean_id,
        status="validated",
        summary=applied_summary,
        cleaned_rows_count=len(cleaned_df),
    )


@router.get(
    "/{dataset_id}/rows",
    response_model=DatasetRowsResponse,
    summary="Get paginated rows for Interactive Editable Table",
    description="Mendukung pagination, search kata kunci, filter baris bermasalah (flagged_only), dan sorting (PRD F4).",
)
async def get_dataset_rows(
    dataset_id: str,
    page: int = Query(1, ge=1, description="Nomor halaman"),
    page_size: int = Query(15, ge=1, le=100, description="Jumlah baris per halaman"),
    search: Optional[str] = Query(None, description="Pencarian kata kunci"),
    flagged_only: bool = Query(False, description="Filter hanya tampilkan baris bermasalah"),
    sort_by: Optional[str] = Query(None, description="Kolom untuk sorting"),
    sort_dir: Optional[str] = Query("asc", description="Arah sorting: asc atau desc"),
    current_user: Any = Depends(get_current_user),
):
    user_id = str(getattr(current_user, "id", None) or "")
    client = get_supabase_client()
    dataset = _verify_dataset_ownership(client, dataset_id, user_id)
    clean_id = dataset["id"]

    # Ambil schema untuk mengetahui daftar kolom
    schema_data = dataset.get("schema_json") or {}
    columns_info = schema_data.get("columns", [])
    # Saring nama kolom agar kolom internal (_status, _reason) tidak tampil sebagai kolom data biasa
    column_names = [c["name"] for c in columns_info if isinstance(c, dict) and "name" in c and not str(c.get("name", "")).startswith("_")]

    # Ambil seluruh baris dari database untuk filter & pagination
    query = client.table("dataset_rows").select("*").eq("dataset_id", clean_id)
    if flagged_only:
        query = query.eq("is_flagged", True)

    rows_res = query.order("row_number").execute()
    raw_rows = rows_res.data or []

    # Hitung total flagged
    flagged_count = sum(1 for r in raw_rows if r.get("is_flagged"))

    # Jika pencarian aktif
    filtered_rows = raw_rows
    if search and search.strip():
        s_term = search.strip().lower()
        filtered_rows = [
            r for r in raw_rows
            if any(s_term in str(val).lower() for k, val in (r.get("data_jsonb") or {}).items() if not str(k).startswith("_"))
        ]

    # Sorting
    if sort_by and sort_by in column_names:
        is_desc = sort_dir.lower() == "desc"
        def _get_sort_val(r):
            v = (r.get("data_jsonb") or {}).get(sort_by)
            if v is None:
                return ""
            try:
                return float(str(v).replace(".", "").replace(",", "."))
            except Exception:
                return str(v).lower()

        filtered_rows = sorted(filtered_rows, key=_get_sort_val, reverse=is_desc)

    total_filtered = len(filtered_rows)
    total_pages = max(1, math.ceil(total_filtered / page_size))
    start_idx = (page - 1) * page_size
    end_idx = start_idx + page_size
    paginated_items = filtered_rows[start_idx:end_idx]

    mapped_row_items: List[DatasetRowItem] = []
    for item in paginated_items:
        data_obj = item.get("data_jsonb") or {}
        is_fl = bool(item.get("is_flagged", False))
        status_val = data_obj.get("_status") or ("Perlu Dicek" if is_fl else "Oke")
        reason_val = data_obj.get("_reason") or ("Data pada baris ini belum lengkap atau tidak valid" if is_fl else None)

        mapped_row_items.append(DatasetRowItem(
            id=item["id"],
            dataset_id=item["dataset_id"],
            row_number=item["row_number"],
            data_jsonb=data_obj,
            is_flagged=is_fl,
            status=status_val,
            reason=reason_val,
            created_at=item.get("created_at"),
        ))

    return DatasetRowsResponse(
        rows=mapped_row_items,
        columns=column_names,
        total_rows=total_filtered,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        flagged_count=flagged_count,
    )


def _find_row(client: Any, dataset_id: str, row_identifier: str) -> Optional[Dict[str, Any]]:
    """
    Mencari satu baris di dataset_rows berdasarkan row_number (integer) atau id (UUID).
    """
    clean_identifier = str(row_identifier).strip().strip('"').strip("'")
    if clean_identifier.isdigit():
        r = client.table("dataset_rows").select("*").eq("dataset_id", dataset_id).eq("row_number", int(clean_identifier)).execute()
        if r.data:
            return r.data[0]
    r = client.table("dataset_rows").select("*").eq("dataset_id", dataset_id).eq("id", clean_identifier).execute()
    if r.data:
        return r.data[0]
    return None


def _recalculate_dataset_and_analytics(
    client: Any,
    clean_id: str,
    user_id: str,
    dataset: Dict[str, Any]
) -> tuple[DatasetDetail, List[Dict[str, Any]], List[Dict[str, Any]], int]:
    """
    Menjalankan validasi tipe data Pandas, profil anomali terbaru,
    dan kalkulasi ulang deterministik KPI & charts untuk dataset.
    Memperbarui tabel 'datasets' dan 'analyses' di Supabase.
    """
    # 1. Ambil seluruh baris data terbaru
    rows_res = client.table("dataset_rows").select("data_jsonb").eq("dataset_id", clean_id).order("row_number").execute()
    raw_records = [r["data_jsonb"] for r in (rows_res.data or [])]
    total_count = len(raw_records)

    # 2. Buat DataFrame bersih (tanpa kolom internal _status, _reason)
    if raw_records:
        df = pd.DataFrame(raw_records)
        clean_cols = [c for c in df.columns if not str(c).startswith("_")]
        clean_df = df[clean_cols] if clean_cols else df
    else:
        clean_df = pd.DataFrame()

    # 3. Validasi & profil anomali
    anomalies = detect_anomalies(clean_df) if not clean_df.empty else {
        "has_anomalies": False,
        "total_issues": 0,
        "issues": [],
        "flagged_row_indices": [],
    }
    sample_rows = json.loads(clean_df.head(5).to_json(orient="records", date_format="iso")) if not clean_df.empty else []

    profiling_json = dataset.get("profiling_json") or {}
    profiling_json["anomalies"] = anomalies
    profiling_json["sample_rows"] = sample_rows
    profiling_json["total_missing"] = int(clean_df.isna().sum().sum()) if not clean_df.empty else 0

    col_count = len(clean_df.columns) if not clean_df.empty else dataset.get("column_count", 0)
    new_status = "needs_review" if anomalies.get("has_anomalies") else "validated"

    # 4. Update tabel datasets
    upd_ds = client.table("datasets").update({
        "row_count": total_count,
        "column_count": col_count,
        "profiling_json": profiling_json,
        "status": new_status,
    }).eq("id", clean_id).execute()

    updated_dataset_dict = upd_ds.data[0] if upd_ds.data else {**dataset, "row_count": total_count, "column_count": col_count, "status": new_status, "profiling_json": profiling_json}
    updated_dataset_dict["user_id"] = user_id

    # 5. Hitung metrik deterministik KPI & Charts melalui analytics_engine
    analytics = compute_deterministic_analytics(clean_df)
    kpis = analytics.get("kpis", [])
    charts = analytics.get("charts", [])

    # 6. Perbarui rekaman 'analyses' di Supabase agar dashboard /latest selalu sinkron
    try:
        ans_res = client.table("analyses").select("id, summary_json").eq("dataset_id", clean_id).order("created_at", desc=True).limit(1).execute()
        if ans_res.data:
            existing_ans = ans_res.data[0]
            s_json = existing_ans.get("summary_json") or {}
            s_json["kpis"] = kpis
            s_json["raw_summary"] = analytics.get("raw_summary", {})
            s_json["growth"] = analytics.get("growth")
            client.table("analyses").update({
                "summary_json": s_json,
                "charts_json": charts,
            }).eq("id", existing_ans["id"]).execute()
        else:
            client.table("analyses").insert({
                "dataset_id": clean_id,
                "status": "completed",
                "summary_json": {
                    "headline": f"Ringkasan Performa: {dataset.get('name', 'Dataset')}",
                    "kpis": kpis,
                    "raw_summary": analytics.get("raw_summary", {}),
                    "growth": analytics.get("growth"),
                    "insights": [],
                    "recommendations": [],
                },
                "charts_json": charts,
                "narrative": f"Dataset berisi {total_count} transaksi yang telah diperbarui.",
            }).execute()
    except Exception as a_exc:
        logger.warning(f"Gagal memperbarui tabel analyses: {a_exc}")

    return DatasetDetail(**updated_dataset_dict), kpis, charts, total_count


@router.post(
    "/{dataset_id}/rows",
    response_model=DatasetRowMutationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add 1 new row to dataset",
    description="Menambah 1 baris data baru ke dalam dataset, memvalidasi tipe data Pandas, dan mengkalkulasi ulang KPI/grafik.",
)
async def add_dataset_row(
    dataset_id: str,
    payload: DatasetRowCreate,
    current_user: Any = Depends(get_current_user),
):
    user_id = str(getattr(current_user, "id", None) or "")
    client = get_supabase_client()
    dataset = _verify_dataset_ownership(client, dataset_id, user_id)
    clean_id = dataset["id"]

    # Cari row_number berikutnya
    max_res = client.table("dataset_rows").select("row_number").eq("dataset_id", clean_id).order("row_number", desc=True).limit(1).execute()
    next_num = (max_res.data[0]["row_number"] + 1) if max_res.data else 1

    new_data = dict(payload.data_jsonb)
    has_empty = any(
        v is None or str(v).strip().lower() in ["", "nan", "none", "null"]
        for k, v in new_data.items()
        if not str(k).startswith("_")
    )
    new_data["_status"] = "Perlu Dicek" if has_empty else "Oke"
    if has_empty:
        new_data["_reason"] = "Masih terdapat kolom yang bernilai kosong"
    else:
        new_data.pop("_reason", None)

    ins_res = client.table("dataset_rows").insert({
        "dataset_id": clean_id,
        "row_number": next_num,
        "data_jsonb": new_data,
        "is_flagged": has_empty,
    }).execute()

    if not ins_res.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Gagal menambahkan baris baru ke database."
        )

    saved_row = ins_res.data[0]
    row_item = DatasetRowItem(
        id=saved_row["id"],
        dataset_id=saved_row["dataset_id"],
        row_number=saved_row["row_number"],
        data_jsonb=saved_row.get("data_jsonb") or {},
        is_flagged=bool(saved_row.get("is_flagged", False)),
        status=new_data["_status"],
        reason=new_data.get("_reason"),
        created_at=saved_row.get("created_at"),
    )

    updated_dataset, kpis, charts, total_count = _recalculate_dataset_and_analytics(
        client=client,
        clean_id=clean_id,
        user_id=user_id,
        dataset=dataset
    )

    return DatasetRowMutationResponse(
        message="Baris baru berhasil ditambahkan dan metrik KPI telah diperbarui.",
        row=row_item,
        dataset=updated_dataset,
        kpis=kpis,
        charts=charts,
        total_rows=total_count,
    )


@router.put(
    "/{dataset_id}/rows/{row_index}",
    response_model=DatasetRowMutationResponse,
    summary="Edit specific row in dataset",
    description="Mengedit isi baris tertentu dalam dataset (berdasarkan row_number atau row_id), memvalidasi tipe data Pandas, dan mengkalkulasi ulang KPI/grafik.",
)
async def edit_dataset_row(
    dataset_id: str,
    row_index: str,
    payload: DatasetRowUpdate,
    current_user: Any = Depends(get_current_user),
):
    user_id = str(getattr(current_user, "id", None) or "")
    client = get_supabase_client()
    dataset = _verify_dataset_ownership(client, dataset_id, user_id)
    clean_id = dataset["id"]

    target_row = _find_row(client, clean_id, row_index)
    if not target_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Baris dengan indeks/ID '{row_index}' tidak ditemukan pada dataset ini."
        )

    new_data = dict(payload.data_jsonb)
    has_empty = any(
        v is None or str(v).strip().lower() in ["", "nan", "none", "null"]
        for k, v in new_data.items()
        if not str(k).startswith("_")
    )
    new_data["_status"] = "Perlu Dicek" if has_empty else "Oke"
    if has_empty:
        new_data["_reason"] = "Masih terdapat kolom yang bernilai kosong"
    else:
        new_data.pop("_reason", None)

    upd_res = client.table("dataset_rows").update({
        "data_jsonb": new_data,
        "is_flagged": has_empty,
    }).eq("id", target_row["id"]).execute()

    if not upd_res.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Gagal memperbarui baris data."
        )

    saved_row = upd_res.data[0]
    row_item = DatasetRowItem(
        id=saved_row["id"],
        dataset_id=saved_row["dataset_id"],
        row_number=saved_row["row_number"],
        data_jsonb=saved_row.get("data_jsonb") or {},
        is_flagged=bool(saved_row.get("is_flagged", False)),
        status=new_data["_status"],
        reason=new_data.get("_reason"),
        created_at=saved_row.get("created_at"),
    )

    updated_dataset, kpis, charts, total_count = _recalculate_dataset_and_analytics(
        client=client,
        clean_id=clean_id,
        user_id=user_id,
        dataset=dataset
    )

    return DatasetRowMutationResponse(
        message="Baris data berhasil diperbarui dan metrik KPI telah dihitung ulang.",
        row=row_item,
        dataset=updated_dataset,
        kpis=kpis,
        charts=charts,
        total_rows=total_count,
    )


@router.delete(
    "/{dataset_id}/rows/{row_index}",
    response_model=DatasetRowMutationResponse,
    summary="Delete specific row from dataset",
    description="Menghapus baris tertentu dalam dataset (berdasarkan row_number atau row_id), merapikan urutan baris, dan mengkalkulasi ulang KPI/grafik.",
)
async def delete_dataset_row(
    dataset_id: str,
    row_index: str,
    current_user: Any = Depends(get_current_user),
):
    user_id = str(getattr(current_user, "id", None) or "")
    client = get_supabase_client()
    dataset = _verify_dataset_ownership(client, dataset_id, user_id)
    clean_id = dataset["id"]

    target_row = _find_row(client, clean_id, row_index)
    if not target_row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Baris dengan indeks/ID '{row_index}' tidak ditemukan pada dataset ini."
        )

    deleted_num = target_row.get("row_number")

    # Hapus baris dari database
    client.table("dataset_rows").delete().eq("id", target_row["id"]).execute()

    # Rapikan urutan row_number untuk baris yang tersisa
    rem_res = client.table("dataset_rows").select("id, row_number").eq("dataset_id", clean_id).order("row_number").execute()
    for idx, r in enumerate(rem_res.data or [], start=1):
        if r["row_number"] != idx:
            try:
                client.table("dataset_rows").update({"row_number": idx}).eq("id", r["id"]).execute()
            except Exception as renum_exc:
                logger.warning(f"Gagal re-number row {r['id']}: {renum_exc}")

    updated_dataset, kpis, charts, total_count = _recalculate_dataset_and_analytics(
        client=client,
        clean_id=clean_id,
        user_id=user_id,
        dataset=dataset
    )

    return DatasetRowMutationResponse(
        message="Baris berhasil dihapus dan metrik KPI telah diperbarui.",
        row=None,
        deleted_row_number=deleted_num,
        dataset=updated_dataset,
        kpis=kpis,
        charts=charts,
        total_rows=total_count,
    )


@router.patch(
    "/{dataset_id}/rows/{row_id}",
    response_model=DatasetRowItem,
    summary="Inline edit row cell",
    description="Memperbarui nilai sel secara inline dan mengevaluasi status is_flagged (PRD F4).",
)
async def update_dataset_row(
    dataset_id: str,
    row_id: str,
    payload: DatasetRowUpdate,
    current_user: Any = Depends(get_current_user),
):
    user_id = str(getattr(current_user, "id", None) or "")
    client = get_supabase_client()
    dataset = _verify_dataset_ownership(client, dataset_id, user_id)
    clean_id = str(dataset_id).strip().strip('"').strip("'")
    clean_row_id = str(row_id).strip().strip('"').strip("'")

    existing = client.table("dataset_rows").select("*").eq("id", clean_row_id).eq("dataset_id", clean_id).execute()
    if not existing.data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Baris dengan ID '{clean_row_id}' tidak ditemukan pada dataset ini."
        )

    # Periksa apakah masih ada nilai null atau teks kosong
    new_data = dict(payload.data_jsonb)
    has_empty = any(
        v is None or str(v).strip().lower() in ["", "nan", "none", "null"]
        for k, v in new_data.items()
        if not str(k).startswith("_")
    )

    new_data["_status"] = "Perlu Dicek" if has_empty else "Oke"
    if has_empty:
        new_data["_reason"] = "Masih terdapat kolom yang bernilai kosong"
    else:
        new_data.pop("_reason", None)

    upd_res = client.table("dataset_rows").update({
        "data_jsonb": new_data,
        "is_flagged": has_empty,
    }).eq("id", clean_row_id).execute()

    if not upd_res.data:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Gagal memperbarui baris data."
        )

    # Jalankan rekalkulasi background metrik agar sinkron
    try:
        _recalculate_dataset_and_analytics(client, clean_id, user_id, dataset)
    except Exception as exc:
        logger.warning(f"Gagal rekalkulasi pasca patch: {exc}")

    saved_row = upd_res.data[0]
    return DatasetRowItem(
        id=saved_row["id"],
        dataset_id=saved_row["dataset_id"],
        row_number=saved_row["row_number"],
        data_jsonb=saved_row.get("data_jsonb") or {},
        is_flagged=bool(saved_row.get("is_flagged", False)),
        status="Perlu Dicek" if has_empty else "Oke",
        reason="Masih terdapat kolom yang bernilai kosong" if has_empty else None,
        created_at=saved_row.get("created_at"),
    )


@router.post(
    "/sample",
    response_model=DatasetUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Load realistic UMKM sample dataset",
    description="Membuat dan memproses dataset sampel kedai kopi UMKM dengan anomali terencana untuk pengujian Week 3.",
)
async def create_sample_dataset(current_user: Any = Depends(get_current_user)):
    """
    Menyiapkan dataset sampel 'transaksi_kopi_kenangan_umkm.csv' dengan 20 transaksi
    yang mencakup skenario anomali (casing beda, duplikat, dan missing value)
    untuk menguji alur Human-in-the-Loop secara komprehensif.
    Mencegah pembuatan duplikat sampel demo berulang kali untuk user yang sama.
    """
    sample_name = "Kedai Kopi Kenangan (Sampel Demo)"
    user_id = str(getattr(current_user, "id", None) or "")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User belum terautentikasi.")
    client = get_supabase_client()

    target_workspace_id = _resolve_workspace_id(None, user_id=user_id)

    # Cek dulu apakah user sudah memiliki dataset demo tersebut di workspace miliknya
    try:
        existing = client.table("datasets").select(
            "*, workspaces!inner(owner_id)"
        ).eq("workspaces.owner_id", user_id).eq("name", sample_name).execute()
        if existing.data:
            saved_dataset = existing.data[0]
            saved_dataset["user_id"] = user_id
            profiling = saved_dataset.get("profiling_json") or {}
            schema_json = saved_dataset.get("schema_json") or {}
            return DatasetUploadResponse(
                message="Dataset sampel demo sudah tersedia dan siap digunakan.",
                dataset=DatasetDetail(**saved_dataset),
                metadata=DatasetMetadata(
                    row_count=saved_dataset.get("row_count", 0),
                    column_count=saved_dataset.get("column_count", 0),
                    columns=[ColumnMetadata(**c) for c in schema_json.get("columns", [])],
                    missing_values=MissingValuesMetadata(**(schema_json.get("missing_values") or {"total": 0, "by_column": {}})),
                    sample_rows=profiling.get("sample_rows") or [],
                    anomalies=profiling.get("anomalies"),
                ),
            )
    except Exception as check_exc:
        logger.warning(f"Pengecekan dataset sampel eksisting: {check_exc}")

    rows_data = [
        # Data normal
        {"tanggal": "2026-03-01", "produk": "Kopi Susu Aren", "kategori": "Minuman Kopi", "jumlah": 2, "harga": 18000, "total": 36000},
        {"tanggal": "2026-03-01", "produk": "Kopi Susu Aren", "kategori": "Minuman Kopi", "jumlah": 1, "harga": 18000, "total": 18000},
        {"tanggal": "2026-03-01", "produk": "Croissant Cokelat", "kategori": "Kudapan", "jumlah": 1, "harga": 22000, "total": 22000},
        {"tanggal": "2026-03-02", "produk": "Teh Melati Wangi", "kategori": "Non-Coffee", "jumlah": 2, "harga": 12000, "total": 24000},
        {"tanggal": "2026-03-02", "produk": "Kopi Susu Aren", "kategori": "Minuman Kopi", "jumlah": 3, "harga": 18000, "total": 54000},
        # Anomali 1: Casing tidak konsisten ('kopi susu aren' vs 'Kopi Susu Aren')
        {"tanggal": "2026-03-02", "produk": "kopi susu aren", "kategori": "Minuman Kopi", "jumlah": 2, "harga": 18000, "total": 36000},
        {"tanggal": "2026-03-03", "produk": "Kopi susu aren", "kategori": "Minuman Kopi", "jumlah": 1, "harga": 18000, "total": 18000},
        {"tanggal": "2026-03-03", "produk": "kopi susu aren ", "kategori": "Minuman Kopi", "jumlah": 2, "harga": 18000, "total": 36000},
        # Anomali 2: Duplikat transaksi persis
        {"tanggal": "2026-03-04", "produk": "Matcha Latte", "kategori": "Non-Coffee", "jumlah": 1, "harga": 24000, "total": 24000},
        {"tanggal": "2026-03-04", "produk": "Matcha Latte", "kategori": "Non-Coffee", "jumlah": 1, "harga": 24000, "total": 24000},
        # Anomali 3: Missing value produk
        {"tanggal": "2026-03-05", "produk": None, "kategori": "Kudapan", "jumlah": 1, "harga": 15000, "total": 15000},
        # Anomali 4: Format teks pada harga
        {"tanggal": "2026-03-05", "produk": "Roti Bakar Srikaya", "kategori": "Kudapan", "jumlah": 1, "harga": "Rp 15.000", "total": 15000},
        # Lanjutan transaksi
        {"tanggal": "2026-03-06", "produk": "Americano Dingin", "kategori": "Minuman Kopi", "jumlah": 2, "harga": 16000, "total": 32000},
        {"tanggal": "2026-03-06", "produk": "Kopi Susu Aren", "kategori": "Minuman Kopi", "jumlah": 4, "harga": 18000, "total": 72000},
        {"tanggal": "2026-03-07", "produk": "Croissant Keju", "kategori": "Kudapan", "jumlah": 2, "harga": 24000, "total": 48000},
        {"tanggal": "2026-03-07", "produk": "Kopi Susu Aren", "kategori": "Minuman Kopi", "jumlah": 5, "harga": 18000, "total": 90000},
        {"tanggal": "2026-03-08", "produk": "Earl Grey Milk Tea", "kategori": "Non-Coffee", "jumlah": 2, "harga": 20000, "total": 40000},
        {"tanggal": "2026-03-08", "produk": "Kopi Susu Aren", "kategori": "Minuman Kopi", "jumlah": 3, "harga": 18000, "total": 54000},
        {"tanggal": "2026-03-09", "produk": "Donat Kampung Cokelat", "kategori": "Kudapan", "jumlah": 4, "harga": 8000, "total": 32000},
        {"tanggal": "2026-03-10", "produk": "Kopi Susu Aren", "kategori": "Minuman Kopi", "jumlah": 2, "harga": 18000, "total": 36000},
    ]

    df_sample = pd.DataFrame(rows_data)
    csv_bytes = df_sample.to_csv(index=False).encode("utf-8")

    from fastapi import UploadFile
    import io
    sample_file = UploadFile(
        filename="transaksi_kopi_kenangan_umkm.csv",
        file=io.BytesIO(csv_bytes),
    )
    return await upload_dataset(
        file=sample_file,
        workspace_id=target_workspace_id,
        name=sample_name,
        current_user=current_user,
    )


@router.get(
    "/",
    response_model=List[DatasetItem],
    summary="Get list of datasets",
    description="Mengambil daftar seluruh dataset yang tersimpan milik user yang login, diurutkan dari yang terbaru.",
)
async def list_datasets(
    workspace_id: Optional[str] = Query(None, description="Filter berdasarkan ID workspace opsional"),
    current_user: Any = Depends(get_current_user),
):
    user_id = str(getattr(current_user, "id", None) or "")
    if not user_id:
        return []
    try:
        client = get_supabase_client()
        query = client.table("datasets").select(
            "id, workspace_id, name, original_filename, row_count, column_count, status, created_at, updated_at, workspaces!inner(owner_id)"
        ).eq("workspaces.owner_id", user_id)
        if workspace_id:
            query = query.eq("workspace_id", workspace_id)

        res = query.order("created_at", desc=True).execute()
        datasets = []
        for item in (res.data or []):
            item["user_id"] = user_id
            datasets.append(DatasetItem(**item))
        return datasets
    except Exception as exc:
        logger.error(f"Gagal mengambil daftar dataset: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Terjadi kesalahan saat mengambil daftar dataset: {str(exc)}"
        )


@router.get(
    "/{dataset_id}",
    response_model=DatasetDetail,
    summary="Get dataset preview and details",
    description="Melihat detail dan preview dataset berdasarkan dataset_id untuk user yang sedang login.",
)
async def get_dataset_detail(
    dataset_id: str,
    current_user: Any = Depends(get_current_user),
):
    clean_id = str(dataset_id).strip().strip('"').strip("'")
    user_id = str(getattr(current_user, "id", None) or "")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User belum terautentikasi.")
    try:
        client = get_supabase_client()
        dataset = _verify_dataset_ownership(client, clean_id, user_id)
        return DatasetDetail(**dataset)
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Gagal mengambil detail dataset {dataset_id}: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Terjadi kesalahan saat mengambil detail dataset: {str(exc)}"
        )
