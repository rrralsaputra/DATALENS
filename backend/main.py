"""
DataLens — FastAPI Application Entry Point (main)
=================================================
Re-exports app, create_app, and lifespan from app.main for local uvicorn and tests.
"""

from app.main import app, create_app, lifespan
from app.config import get_settings

__all__ = ["app", "create_app", "lifespan"]


if __name__ == "__main__":
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
