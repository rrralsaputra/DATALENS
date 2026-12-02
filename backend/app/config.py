"""
DataLens — Application Configuration
=====================================
Centralized settings loaded from environment variables.
Uses pydantic-settings for validation and type safety.
"""

from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache

# Load Environment Variables Eksplisit
BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BACKEND_DIR / ".env"
load_dotenv(dotenv_path=ENV_PATH)


class Settings(BaseSettings):
    #  Application
    APP_NAME: str = "DataLens"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    # Server─
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    # CORS  Frontend Origins
    # Comma-separated list of allowed origins for CORS.
    # Default includes common React/Vite dev server ports.
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"
    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_KEY: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    # Google Gemini AI
    GEMINI_API_KEY: str = ""
    # Upload Limits
    MAX_UPLOAD_SIZE_MB: int = 10
    MAX_DATASET_ROWS: int = 5000

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse comma-separated CORS origins into a list."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_upload_size_bytes(self) -> int:
        """Convert MB limit to bytes."""
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    model_config = SettingsConfigDict(
        env_file=(ENV_PATH, ".env", "../.env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    """
    Cached singleton for application settings.
    Call this wherever you need access to config values.
    """
    return Settings()
