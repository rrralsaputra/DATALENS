from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def test_test_ai_unconfigured():
    with patch("app.services.ai_engine.AIEngine.is_configured", False):
        response = client.get("/test-ai")
        assert response.status_code == 503
        data = response.json()
        assert "GEMINI_API_KEY belum dikonfigurasi" in data["detail"]


def test_test_ai_get_success():
    with patch("app.services.ai_engine.AIEngine.is_configured", True), \
         patch("app.services.ai_engine.AIEngine.generate_text", new_callable=AsyncMock) as mock_gen:
        mock_gen.return_value = "Halo dari Gemini!"
        response = client.get("/test-ai?prompt=Halo")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["response"] == "Halo dari Gemini!"


def test_test_ai_post_success():
    with patch("app.services.ai_engine.AIEngine.is_configured", True), \
         patch("app.services.ai_engine.AIEngine.generate_text", new_callable=AsyncMock) as mock_gen:
        mock_gen.return_value = "Jawaban pertanyaan bisnis."
        response = client.post("/test-ai", json={"prompt": "Analisis produk"})
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert data["prompt"] == "Analisis produk"
        assert data["response"] == "Jawaban pertanyaan bisnis."
