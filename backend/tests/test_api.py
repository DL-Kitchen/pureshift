import os
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from src.db import local
from src.main import app


@pytest.fixture(autouse=True)
def temp_db(tmp_path):
    db_path = tmp_path / "test.db"
    local.DB_PATH = db_path
    local.init_db()
    yield
    if db_path.exists():
        os.remove(db_path)


@pytest.fixture
def client():
    return TestClient(app)


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["app"] == "PureShift"


@patch("src.core.solution_generator.generate_solution", new_callable=AsyncMock)
def test_generate_solution(mock_generate, client):
    mock_generate.return_value = {
        "proposal": "Build a membrane filtration system...",
        "references": [{"title": "Test Paper", "year": 2024}],
    }

    resp = client.post(
        "/api/solutions/generate",
        json={"problem": "microplastics in drinking water supply"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["proposal"] == "Build a membrane filtration system..."
    assert data["status"] == "proposed"
    assert len(data["scientific_references"]) == 1


def test_generate_solution_validation(client):
    resp = client.post("/api/solutions/generate", json={"problem": "short"})
    assert resp.status_code == 422


@patch("src.core.solution_generator.generate_solution", new_callable=AsyncMock)
def test_get_solution(mock_generate, client):
    mock_generate.return_value = {
        "proposal": "Test proposal",
        "references": [],
    }
    gen_resp = client.post(
        "/api/solutions/generate",
        json={"problem": "microplastics in drinking water supply"},
    )
    solution_id = gen_resp.json()["solution_id"]

    resp = client.get(f"/api/solutions/{solution_id}")
    assert resp.status_code == 200
    assert resp.json()["solution_id"] == solution_id


def test_get_solution_not_found(client):
    resp = client.get("/api/solutions/nonexistent")
    assert resp.status_code == 404


@patch("src.core.solution_generator.generate_solution", new_callable=AsyncMock)
def test_accept_solution(mock_generate, client):
    mock_generate.return_value = {"proposal": "Test", "references": []}
    gen_resp = client.post(
        "/api/solutions/generate",
        json={"problem": "microplastics in drinking water supply"},
    )
    solution_id = gen_resp.json()["solution_id"]

    resp = client.post(
        f"/api/solutions/{solution_id}/feedback",
        json={"action": "accept"},
    )
    assert resp.status_code == 200
    assert resp.json()["status"] == "accepted"


@patch("src.core.solution_generator.iterate_solution", new_callable=AsyncMock)
@patch("src.core.solution_generator.generate_solution", new_callable=AsyncMock)
def test_reject_solution_generates_new(mock_generate, mock_iterate, client):
    mock_generate.return_value = {"proposal": "Original", "references": []}
    mock_iterate.return_value = {"proposal": "Improved version", "references": []}

    gen_resp = client.post(
        "/api/solutions/generate",
        json={"problem": "microplastics in drinking water supply"},
    )
    solution_id = gen_resp.json()["solution_id"]

    resp = client.post(
        f"/api/solutions/{solution_id}/feedback",
        json={"action": "reject", "feedback": "Too expensive, need cheaper alternative"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "rejected"
    assert data["new_solution"] is not None
    assert data["new_solution"]["proposal"] == "Improved version"


@patch("src.core.solution_generator.generate_solution", new_callable=AsyncMock)
def test_reject_without_feedback_fails(mock_generate, client):
    mock_generate.return_value = {"proposal": "Test", "references": []}
    gen_resp = client.post(
        "/api/solutions/generate",
        json={"problem": "microplastics in drinking water supply"},
    )
    solution_id = gen_resp.json()["solution_id"]

    resp = client.post(
        f"/api/solutions/{solution_id}/feedback",
        json={"action": "reject", "feedback": ""},
    )
    assert resp.status_code == 400
