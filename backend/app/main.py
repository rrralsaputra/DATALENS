"""
DataLens — FastAPI Application Entry Point (app.main)
======================================================
Main application with production CORS configuration for Vercel frontend communication.
"""

import sys
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# ─── Load Environment Variables Eksplisit ───────────────────────
BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BACKEND_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)

from app.config import get_settings
from app.services.ai_engine import get_ai_engine, AIEngineError

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

logger = logging.getLogger(__name__)


class TestAIPromptRequest(BaseModel):
    """Schema request body untuk uji coba prompt ke Gemini AI."""
    prompt: str = Field(
        default="Halo Gemini, perkenalkan dirimu secara singkat sebagai asisten AI DataLens!",
        description="Prompt yang ingin dikirimkan ke model Gemini AI",
    )


# ─── Lifespan (startup / shutdown) ─────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    print(f"[DataLens] {settings.APP_NAME} v{settings.APP_VERSION} starting...")
    print(f"   Supabase URL : {settings.SUPABASE_URL or '(not configured)'}")
    print(f"   Debug mode   : {settings.DEBUG}")
    print(f"   Max rows     : {settings.MAX_DATASET_ROWS}")
    yield
    print(f"[DataLens] {settings.APP_NAME} shutting down...")


# ─── Application Instance ──────────────────────────────────────
def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "AI-Powered Business Data Companion — "
            "Membantu UMKM mengubah data transaksi mentah menjadi insight bisnis."
        ),
        lifespan=lifespan,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
    )

    # ── CORS Middleware ──────────────────────────────────────
    # Mengizinkan request dari domain produksi (Vercel) maupun localhost
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-Id"],
    )

    # ── Register Routers ─────────────────────────────────────
    from app.api.v1.endpoints import datasets, analysis
    app.include_router(datasets.router, prefix="/api/v1/datasets", tags=["Datasets"])
    app.include_router(analysis.router, prefix="/api/v1/analysis", tags=["Analysis"])

    # ── Health Check ─────────────────────────────────────────
    @app.get("/", tags=["Health"])
    async def root():
        return {
            "app": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "status": "healthy",
            "message": "DataLens API is running 🚀",
        }

    @app.get("/health", tags=["Health"])
    async def health_check():
        ai_engine = get_ai_engine()
        return {
            "status": "healthy",
            "services": {
                "api": True,
                "supabase": bool(settings.SUPABASE_URL and "your-project" not in settings.SUPABASE_URL),
                "gemini": ai_engine.is_configured,
            },
        }

    # ── Gemini AI Test Endpoints ─────────────────────────────
    @app.get("/test-ai", tags=["AI"])
    async def test_ai_get(
        prompt: str = Query(
            default="Halo Gemini, perkenalkan dirimu secara singkat sebagai asisten AI DataLens!",
            description="Prompt uji coba untuk dikirim ke Gemini AI",
        )
    ):
        ai_engine = get_ai_engine()
        if not ai_engine.is_configured:
            raise HTTPException(
                status_code=503,
                detail=(
                    "GEMINI_API_KEY belum dikonfigurasi di file .env. "
                    "Silakan isi API key dari https://aistudio.google.com/apikey ke dalam GEMINI_API_KEY."
                ),
            )

        try:
            ai_response = await ai_engine.generate_text(prompt)
            return {
                "status": "success",
                "model": ai_engine.model_name,
                "prompt": prompt,
                "response": ai_response,
            }
        except AIEngineError as e:
            raise HTTPException(status_code=500, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Terjadi kesalahan saat memanggil Gemini AI: {e}")

    @app.post("/test-ai", tags=["AI"])
    async def test_ai_post(payload: Optional[TestAIPromptRequest] = Body(default=None)):
        prompt_text = (
            payload.prompt
            if payload and payload.prompt
            else "Halo Gemini, perkenalkan dirimu secara singkat sebagai asisten AI DataLens!"
        )

        ai_engine = get_ai_engine()
        if not ai_engine.is_configured:
            raise HTTPException(
                status_code=503,
                detail=(
                    "GEMINI_API_KEY belum dikonfigurasi di file .env. "
                    "Silakan isi API key dari https://aistudio.google.com/apikey ke dalam GEMINI_API_KEY."
                ),
            )

        try:
            ai_response = await ai_engine.generate_text(prompt_text)
            return {
                "status": "success",
                "model": ai_engine.model_name,
                "prompt": prompt_text,
                "response": ai_response,
            }
        except AIEngineError as e:
            raise HTTPException(status_code=500, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Terjadi kesalahan saat memanggil Gemini AI: {e}")

    return app


app = create_app()
