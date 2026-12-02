"""
Unit Tests — Week 4: Security & Authentication Enforcement
==========================================================
Memastikan endpoint terproteksi mengembalikan 401 Unauthorized
jika tidak terdapat header Authorization yang valid.
"""

from fastapi.testclient import TestClient
from main import app
from app.core.security import get_current_user

client = TestClient(app)


def test_unauthenticated_requests_fail():
    """Memastikan permintaan tanpa Authorization header ditolak dengan 401."""
    # Hapus override auth khusus untuk test ini
    app.dependency_overrides.pop(get_current_user, None)
    try:
        response = client.get("/api/v1/datasets/")
        assert response.status_code == 401
        assert "Authorization" in response.json()["detail"]
    finally:
        # Override akan dipulihkan oleh fixture autouse
        pass

