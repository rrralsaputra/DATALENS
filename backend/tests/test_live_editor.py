import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_live_data_editor_crud_and_recalc():
    """
    Menguji fitur Live Data Editor:
    1. POST /api/v1/datasets/sample (buat dataset sampel)
    2. POST /api/v1/datasets/{id}/rows (tambah baris baru)
    3. PUT /api/v1/datasets/{id}/rows/{row_index} (edit baris)
    4. DELETE /api/v1/datasets/{id}/rows/{row_index} (hapus baris)
    5. Validasi bahwa setiap aksi mengembalikan KPI yang telah dikalkulasi ulang
    """
    # 1. Siapkan dataset sampel
    sample_res = client.post("/api/v1/datasets/sample")
    assert sample_res.status_code == 201
    sample_data = sample_res.json()
    dataset_id = sample_data["dataset"]["id"]
    initial_rows = sample_data["dataset"]["row_count"]

    # 2. Tambah baris baru (POST)
    new_row_payload = {
        "data_jsonb": {
            "tanggal": "2026-03-20",
            "produk": "Cold Brew Hazelnut",
            "kategori": "Minuman Kopi",
            "jumlah": 2,
            "harga": 25000,
            "total": 50000,
        }
    }
    post_res = client.post(f"/api/v1/datasets/{dataset_id}/rows", json=new_row_payload)
    assert post_res.status_code == 201
    post_data = post_res.json()
    assert post_data["total_rows"] == initial_rows + 1
    assert post_data["row"]["data_jsonb"]["produk"] == "Cold Brew Hazelnut"
    assert len(post_data["kpis"]) > 0
    created_row_id = post_data["row"]["id"]

    # 3. Edit baris via PUT
    edit_payload = {
        "data_jsonb": {
            "tanggal": "2026-03-20",
            "produk": "Cold Brew Caramel",
            "kategori": "Minuman Kopi",
            "jumlah": 3,
            "harga": 25000,
            "total": 75000,
        }
    }
    put_res = client.put(f"/api/v1/datasets/{dataset_id}/rows/{created_row_id}", json=edit_payload)
    assert put_res.status_code == 200
    put_data = put_res.json()
    assert put_data["row"]["data_jsonb"]["produk"] == "Cold Brew Caramel"
    assert put_data["row"]["data_jsonb"]["total"] == 75000
    assert len(put_data["kpis"]) > 0

    # 4. Hapus baris via DELETE
    del_res = client.delete(f"/api/v1/datasets/{dataset_id}/rows/{created_row_id}")
    assert del_res.status_code == 200
    del_data = del_res.json()
    assert del_data["total_rows"] == initial_rows
    assert len(del_data["kpis"]) > 0
