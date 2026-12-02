# backend/app/core/security.py
"""
Security utilities for FastAPI endpoints.
Validates Supabase JWT access token from the Authorization header.
"""
import logging
from fastapi import Depends, HTTPException, Request, status
from supabase import create_client, Client
from app.config import get_settings

logger = logging.getLogger(__name__)

def _get_supabase_anon_client() -> Client:
    settings = get_settings()
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_ANON_KEY)

async def get_current_user(request: Request):
    auth: str = request.headers.get("Authorization")
    if not auth or not auth.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing or invalid Authorization header")
    token = auth.removeprefix("Bearer ").strip()
    client = _get_supabase_anon_client()
    try:
        # Supabase client verifies JWT synchronously in supabase-py
        user_res = client.auth.get_user(token)
        if not user_res or not getattr(user_res, "user", None):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
        return user_res.user
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Supabase token validation failed: %s", exc)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token validation error")
