"""
DataLens — Supabase Client Service
====================================
Initializes and provides the Supabase client for database and auth operations.
"""

import logging
from typing import Optional

from supabase import create_client, Client

from app.config import get_settings

logger = logging.getLogger(__name__)

_supabase_client: Optional[Client] = None


def get_supabase_client() -> Client:
    """
    Get or create the Supabase client singleton.

    Uses the SERVICE_ROLE_KEY for backend operations (bypasses RLS).
    The frontend uses the ANON_KEY which respects RLS policies.
    """
    global _supabase_client
    if _supabase_client is None:
        settings = get_settings()
        service_key = settings.SUPABASE_SERVICE_ROLE_KEY or settings.SUPABASE_KEY
        _supabase_client = create_client(
            supabase_url=settings.SUPABASE_URL,
            supabase_key=service_key,
        )
        logger.info("Supabase client initialized")
    return _supabase_client


def get_supabase_anon_client() -> Client:
    """
    Create a Supabase client with the ANON key.
    Use this when you want RLS policies to be enforced,
    e.g., when validating user tokens and acting on their behalf.
    """
    settings = get_settings()
    anon_key = settings.SUPABASE_ANON_KEY or settings.SUPABASE_KEY
    return create_client(
        supabase_url=settings.SUPABASE_URL,
        supabase_key=anon_key,
    )
