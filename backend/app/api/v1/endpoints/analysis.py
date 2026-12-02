"""
DataLens — Analysis & Insights Endpoints
=========================================
Endpoint untuk generate analisis AI berbasis Gemini (AI Data Storyteller)
dan Deterministic Analytics Engine menggunakan Pandas (PRD F5, F6, F7).
"""

import json
import logging
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
import pandas as pd

from app.models.analysis import (
    AnalysisGenerateRequest,
    AnalysisGenerateResponse,
    AnalysisRecord,
    AskQuestionRequest,
    AskQuestionResponse,
    ChatMessageItem,
    ChartSuggestion,
    DatasetAnalysisResult,
    InsightItem,
    KeyMetric,
    RecommendationItem,
)
from app.services.ai_engine import get_ai_engine, AIEngineError
from app.services.analytics_engine import compute_deterministic_analytics, execute_intent_query
from app.services.supabase_client import get_supabase_client
from app.core.security import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(dependencies=[Depends(get_current_user)])


def _clean_uuid(uuid_str: str) -> str:
    """Membersihkan UUID dari spasi dan tanda kutip."""
    if not uuid_str:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="ID dataset tidak boleh kosong."
        )
    return str(uuid_str).strip().strip('"').strip("'")


@router.post(
    "/generate",
    response_model=AnalysisGenerateResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate AI dataset analysis and insights",
    description="Menghitung metrik deterministik dengan Pandas & menyusun narasi AI Data Storyteller dengan Gemini (PRD F5, F6, F7).",
)
async def generate_analysis(
    payload: AnalysisGenerateRequest,
    current_user: Any = Depends(get_current_user),
):
    """
    Generate insight bisnis komprehensif dari dataset:
    1. Mengambil data baris dari tabel dataset_rows (atau fallback ke profiling sample)
    2. Menghitung KPI & grafik deterministik menggunakan Pandas
    3. Mengirimkan angka aktual ke Gemini AI untuk narasi bisnis (AI Data Storyteller)
    4. Menyimpan rekaman analisis ke tabel 'analyses' di Supabase
    5. Mengembalikan respons analitik lengkap
    """
    clean_id = _clean_uuid(payload.dataset_id)
    user_id = str(getattr(current_user, "id", None) or "")
    client = get_supabase_client()

    # 1. Ambil data dataset dari database
    try:
        query = client.table("datasets").select("*, workspaces!inner(owner_id)").eq("id", clean_id)
        if user_id:
            query = query.eq("workspaces.owner_id", user_id)
        ds_res = query.execute()
        if not ds_res.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset dengan ID '{clean_id}' tidak ditemukan."
            )
        dataset = ds_res.data[0]
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Gagal mengakses dataset {clean_id}: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Gagal mengakses database dataset: {str(exc)}"
        )

    # 2. Ambil baris dataset untuk perhitungan deterministik Pandas
    rows_res = client.table("dataset_rows").select("data_jsonb").eq("dataset_id", clean_id).order("row_number").execute()
    if rows_res.data:
        df = pd.DataFrame([r["data_jsonb"] for r in rows_res.data])
    else:
        # Fallback ke sample_rows dari profiling_json
        sample_rows = (dataset.get("profiling_json") or {}).get("sample_rows") or []
        df = pd.DataFrame(sample_rows) if sample_rows else pd.DataFrame()

    # 3. Hitung metrik deterministik menggunakan analytical engine
    deterministic_result = compute_deterministic_analytics(df, column_mapping=payload.column_mapping)

    # 4. Panggil Gemini AI Engine untuk AI Data Storyteller narrative
    ai_engine = get_ai_engine()
    dataset_name = dataset.get("name") or dataset.get("original_filename") or "Dataset"
    
    try:
        storyteller_result = await ai_engine.generate_storyteller_narrative(
            dataset_name=dataset_name,
            computed_analytics=deterministic_result,
            custom_prompt=payload.custom_prompt,
            column_mapping=payload.column_mapping,
        )
    except Exception as exc:
        logger.warning(f"AI Storyteller fallback to rule-based narrative: {exc}")
        raw = deterministic_result.get("raw_summary", {})
        storyteller_result = {
            "headline": f"Ringkasan Performa: {dataset_name}",
            "narrative": (
                f"Bisnis kamu mencatatkan total omzet sebesar {raw.get('total_revenue_formatted', 'Rp 0')} "
                f"dari {raw.get('total_transactions', 0)} transaksi tervalidasi. "
                f"Produk unggulan adalah {raw.get('top_product', 'N/A')}."
            ),
            "key_takeaways": [
                f"Omzet: {raw.get('total_revenue_formatted', 'Rp 0')}",
                f"Produk terlaris: {raw.get('top_product', 'N/A')}",
            ],
            "recommendations": [
                {
                    "action": f"Maksimalkan ketersediaan stok produk {raw.get('top_product', 'unggulan')}",
                    "priority": "high",
                    "reason": "Merupakan kontributor utama omzet bisnis.",
                }
            ],
        }

    # 5. Rakit key_metrics dan insights terstruktur
    kpi_cards = deterministic_result.get("kpis", [])
    key_metrics_list = [
        KeyMetric(label=k["label"], value=str(k["value"]), description=k["description"])
        for k in kpi_cards
    ]

    # Convert insights & recommendations
    recommendations_list = [
        RecommendationItem(
            action=r.get("action", ""),
            priority=r.get("priority", "medium") if r.get("priority") in ["high", "medium", "low"] else "medium",
            reason=r.get("reason", "")
        )
        for r in storyteller_result.get("recommendations", [])
    ]

    insights_list = [
        InsightItem(
            title=f"Tren Pertumbuhan: {deterministic_result.get('growth', 0)}%",
            description="Pertumbuhan omzet dihitung berdasarkan perbandingan periode transaksi.",
            impact="positive" if (deterministic_result.get("growth") or 0) >= 0 else "negative",
        ),
        InsightItem(
            title=f"Produk Unggulan: {deterministic_result.get('raw_summary', {}).get('top_product', 'N/A')}",
            description=f"Menghasilkan omzet tertinggi senilai {deterministic_result.get('raw_summary', {}).get('top_product_revenue', 'Rp 0')}.",
            impact="positive",
        ),
    ]

    # Chart suggestions
    chart_suggestions_list = [
        ChartSuggestion(
            chart_type="line",
            title="Tren Pendapatan Transaksi",
            x_axis="period",
            y_axis="revenue",
        ),
        ChartSuggestion(
            chart_type="bar",
            title="Top 5 Produk Terlaris",
            x_axis="name",
            y_axis="revenue",
        ),
    ]

    headline_text = storyteller_result.get("headline") or f"Performa Bisnis: {dataset_name}"
    narrative_text = storyteller_result.get("narrative") or storyteller_result.get("executive_summary") or ""
    key_takeaways_list = storyteller_result.get("key_takeaways", [])

    analysis_result_obj = DatasetAnalysisResult(
        headline=headline_text,
        executive_summary=narrative_text,
        narrative=narrative_text,
        key_metrics=key_metrics_list,
        kpis=kpi_cards,
        insights=insights_list,
        key_takeaways=key_takeaways_list,
        recommendations=recommendations_list,
        chart_suggestions=chart_suggestions_list,
        charts=deterministic_result.get("charts", []),
        growth=deterministic_result.get("growth"),
    )

    # 6. Simpan hasil analisis ke tabel analyses di Supabase
    workspace_id = dataset.get("workspace_id")
    summary_payload = {
        "workspace_id": workspace_id,
        "headline": headline_text,
        "executive_summary": narrative_text,
        "kpis": kpi_cards,
        "insights": [i.model_dump() for i in insights_list],
        "key_takeaways": key_takeaways_list,
        "recommendations": [r.model_dump() for r in recommendations_list],
        "chart_suggestions": [c.model_dump() for c in chart_suggestions_list],
        "growth": deterministic_result.get("growth"),
        "raw_summary": deterministic_result.get("raw_summary"),
        "column_mapping": payload.column_mapping,
    }
    charts_payload = deterministic_result.get("charts", [])

    analysis_id = None
    try:
        insert_res = client.table("analyses").insert({
            "dataset_id": clean_id,
            "status": "completed",
            "summary_json": summary_payload,
            "charts_json": charts_payload,
            "narrative": narrative_text,
        }).execute()

        if insert_res.data:
            analysis_id = insert_res.data[0]["id"]

        # Perbarui status dataset menjadi 'ready' (PRD Milestone Output Week 3)
        client.table("datasets").update({"status": "ready"}).eq("id", clean_id).execute()

    except Exception as exc:
        logger.warning(f"Gagal mencatat analisis ke tabel analyses: {exc}", exc_info=True)

    return AnalysisGenerateResponse(
        message="Analisis AI Storyteller dan perhitungan deterministik berhasil di-generate.",
        dataset_id=clean_id,
        analysis_id=analysis_id,
        analysis=analysis_result_obj,
    )


@router.get(
    "/latest/{dataset_id}",
    response_model=AnalysisGenerateResponse,
    summary="Get latest analysis or generate if none exists",
    description="Mengambil analisis terakhir untuk dataset, atau mengkalkulasi secara otomatis jika belum tersedia.",
)
async def get_latest_analysis(
    dataset_id: str,
    current_user: Any = Depends(get_current_user),
):
    clean_id = _clean_uuid(dataset_id)
    user_id = str(getattr(current_user, "id", None) or "")
    client = get_supabase_client()

    # Cek kepemilikan dataset
    if user_id:
        ds_check = client.table("datasets").select("id, workspaces!inner(owner_id)").eq("id", clean_id).eq("workspaces.owner_id", user_id).execute()
        if not ds_check.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset dengan ID '{clean_id}' tidak ditemukan."
            )

    # Cek apakah sudah ada analisis yang selesai
    try:
        res = client.table("analyses").select("*").eq("dataset_id", clean_id).order("created_at", desc=True).limit(1).execute()
        if res.data:
            rec = res.data[0]
            summary = rec.get("summary_json") or {}
            charts = rec.get("charts_json") or []
            narrative = rec.get("narrative") or summary.get("executive_summary") or ""

            kpis = summary.get("kpis", [])
            key_metrics_list = [
                KeyMetric(label=k["label"], value=str(k["value"]), description=k["description"])
                for k in kpis
            ]
            insights_list = [InsightItem(**i) for i in summary.get("insights", [])]
            recommendations_list = [RecommendationItem(**r) for r in summary.get("recommendations", [])]
            
            raw_sugg = summary.get("chart_suggestions") or []
            if raw_sugg:
                chart_suggestions_list = [ChartSuggestion(**c) for c in raw_sugg]
            elif charts:
                chart_suggestions_list = [
                    ChartSuggestion(
                        chart_type=c.get("chart_type", "bar"),
                        title=c.get("title", "Visualisasi Analisis"),
                        x_axis=c.get("x_axis", "name"),
                        y_axis=c.get("y_axis", "revenue"),
                    )
                    for c in charts
                ]
            else:
                chart_suggestions_list = []

            result_obj = DatasetAnalysisResult(
                headline=summary.get("headline", "Ringkasan Performa Bisnis"),
                executive_summary=narrative,
                narrative=narrative,
                key_metrics=key_metrics_list,
                kpis=kpis,
                insights=insights_list,
                key_takeaways=summary.get("key_takeaways", []),
                recommendations=recommendations_list,
                chart_suggestions=chart_suggestions_list,
                charts=charts,
                growth=summary.get("growth"),
            )

            return AnalysisGenerateResponse(
                message="Analisis dataset ditemukan.",
                dataset_id=clean_id,
                analysis_id=rec.get("id"),
                analysis=result_obj,
            )
    except Exception as exc:
        logger.warning(f"Gagal mengambil analisis terbaru: {exc}")

    # Jika belum ada analisis, buat analisis baru
    return await generate_analysis(AnalysisGenerateRequest(dataset_id=clean_id), current_user=current_user)


@router.get(
    "/dataset/{dataset_id}",
    response_model=List[AnalysisRecord],
    summary="Get analysis history for dataset",
    description="Mengambil riwayat seluruh analisis yang telah di-generate untuk dataset tertentu.",
)
async def get_dataset_analysis_history(dataset_id: str):
    clean_id = _clean_uuid(dataset_id)
    client = get_supabase_client()

    try:
        res = (
            client.table("analyses")
            .select("*")
            .eq("dataset_id", clean_id)
            .order("created_at", desc=True)
            .execute()
        )
        return res.data or []
    except Exception as exc:
        logger.error(f"Gagal mengambil riwayat analisis dataset {clean_id}: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Terjadi kesalahan saat mengambil riwayat analisis: {str(exc)}"
        )


@router.post(
    "/ask",
    response_model=AskQuestionResponse,
    summary="Ask Your Data conversational analysis (PRD F8)",
    description="Mengubah pertanyaan bahasa natural menjadi structured intent, menghitung hasil deterministik Pandas, dan menjelaskan kembali dengan Gemini AI tanpa manipulasi angka.",
)
async def ask_your_data(payload: AskQuestionRequest):
    """
    Fitur Ask Your Data (PRD F8):
    1. Mengambil baris data transaksi
    2. Menentukan structured intent melalui Gemini AI (atau rule-based fallback)
    3. Mengeksekusi kalkulasi deterministik akurat menggunakan Pandas Analytics Engine
    4. Menyusun narasi jawaban ramah melalui Gemini AI dari angka riil Pandas
    5. Menyimpan riwayat percakapan ke tabel conversations & messages di Supabase
    """
    clean_id = _clean_uuid(payload.dataset_id)
    client = get_supabase_client()

    # 1. Pastikan dataset valid
    try:
        ds_res = client.table("datasets").select("*").eq("id", clean_id).execute()
        if not ds_res.data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Dataset dengan ID '{clean_id}' tidak ditemukan."
            )
        dataset = ds_res.data[0]
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Gagal mengakses dataset {clean_id}: {exc}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Gagal mengakses dataset: {str(exc)}"
        )

    # 2. Ambil data baris
    rows_res = client.table("dataset_rows").select("data_jsonb").eq("dataset_id", clean_id).order("row_number").execute()
    if rows_res.data:
        df = pd.DataFrame([r["data_jsonb"] for r in rows_res.data])
    else:
        sample_rows = (dataset.get("profiling_json") or {}).get("sample_rows") or []
        df = pd.DataFrame(sample_rows) if sample_rows else pd.DataFrame()

    # 3. Kelola sesi conversation di Supabase
    conv_id = payload.conversation_id
    if not conv_id:
        try:
            c_res = client.table("conversations").select("id").eq("dataset_id", clean_id).order("created_at", desc=True).limit(1).execute()
            if c_res.data:
                conv_id = c_res.data[0]["id"]
            else:
                new_c = client.table("conversations").insert({
                    "dataset_id": clean_id,
                    "title": f"Tanya Jawab {dataset.get('name', 'Dataset')}"
                }).execute()
                if new_c.data:
                    conv_id = new_c.data[0]["id"]
        except Exception as exc:
            logger.warning(f"Gagal menyiapkan conversation di Supabase: {exc}")

    if not conv_id:
        conv_id = "00000000-0000-0000-0000-000000000000"

    # 4. Ambil history percakapan sebelumnya
    history = []
    try:
        if conv_id and conv_id != "00000000-0000-0000-0000-000000000000":
            m_res = client.table("messages").select("role, content").eq("conversation_id", conv_id).order("created_at").limit(10).execute()
            if m_res.data:
                history = m_res.data
    except Exception as exc:
        logger.warning(f"Gagal membaca riwayat percakapan: {exc}")

    # 5. Gemini: Extract intent
    ai_engine = get_ai_engine()
    dataset_context = {
        "columns": list(df.columns),
        "row_count": len(df),
        "sample": df.head(3).to_dict(orient="records") if not df.empty else []
    }

    intent = await ai_engine.extract_intent(
        user_question=payload.question,
        dataset_context=dataset_context,
        conversation_history=history,
    )

    # 6. Pandas: Execute deterministic calculation
    computed_result = execute_intent_query(df=df, intent=intent, column_mapping=payload.column_mapping)

    # 7. Gemini: Generate natural language answer
    dataset_name = dataset.get("name") or dataset.get("original_filename") or "Dataset"
    answer_text = await ai_engine.generate_answer(
        user_question=payload.question,
        computed_result=computed_result,
        dataset_name=dataset_name,
    )

    # 8. Simpan pesan user & assistant ke tabel messages di Supabase
    try:
        if conv_id and conv_id != "00000000-0000-0000-0000-000000000000":
            client.table("messages").insert([
                {"conversation_id": conv_id, "role": "user", "content": payload.question},
                {"conversation_id": conv_id, "role": "assistant", "content": answer_text, "metadata_jsonb": {"intent": intent, "computed_result": computed_result}},
            ]).execute()
    except Exception as exc:
        logger.warning(f"Gagal menyimpan pesan ke database: {exc}")

    return AskQuestionResponse(
        conversation_id=str(conv_id),
        question=payload.question,
        answer=answer_text,
        intent=intent,
        computed_result=computed_result,
    )


@router.get(
    "/conversations/{dataset_id}",
    response_model=List[ChatMessageItem],
    summary="Get conversation history for dataset (PRD F9)",
    description="Mengambil riwayat percakapan tanya-jawab pada dataset tertentu.",
)
async def get_dataset_conversations(dataset_id: str):
    clean_id = _clean_uuid(dataset_id)
    client = get_supabase_client()

    try:
        c_res = client.table("conversations").select("id").eq("dataset_id", clean_id).order("created_at", desc=True).limit(1).execute()
        if not c_res.data:
            return []
        conv_id = c_res.data[0]["id"]
        m_res = client.table("messages").select("*").eq("conversation_id", conv_id).order("created_at", desc=False).execute()
        return m_res.data or []
    except Exception as exc:
        logger.warning(f"Gagal mengambil pesan percakapan: {exc}")
        return []
