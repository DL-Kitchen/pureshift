import os

import pytest
from fastapi.testclient import TestClient

from src.db import local
from src.db.models import Session, Solution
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


@pytest.fixture
def seeded_data():
    """Create sample sessions and solutions for testing."""
    s1 = Session(problem="microplastics in water")
    s2 = Session(problem="PFAS contamination")
    local.save_session(s1)
    local.save_session(s2)

    sol1 = Solution(
        session_id=s1.id, problem="microplastics in water",
        proposal="Membrane filtration system", confidence_score=75.0,
    )
    sol2 = Solution(
        session_id=s1.id, problem="microplastics in water",
        proposal="Electrocoagulation approach", confidence_score=45.0,
    )
    sol3 = Solution(
        session_id=s2.id, problem="PFAS contamination",
        proposal="Activated carbon adsorption",
    )
    local.save_solution(sol1)
    local.save_solution(sol2)
    local.save_solution(sol3)
    return {"sessions": [s1, s2], "solutions": [sol1, sol2, sol3]}


class TestExplorerSolutions:
    def test_list_all_solutions(self, client, seeded_data):
        resp = client.get("/api/explorer/solutions")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 3
        assert len(data["solutions"]) == 3

    def test_search_solutions(self, client, seeded_data):
        resp = client.get("/api/explorer/solutions?search=membrane")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert "Membrane" in data["solutions"][0]["proposal"]

    def test_filter_by_min_score(self, client, seeded_data):
        resp = client.get("/api/explorer/solutions?min_score=50")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 1
        assert data["solutions"][0]["confidence_score"] == 75.0

    def test_pagination(self, client, seeded_data):
        resp = client.get("/api/explorer/solutions?limit=2&offset=0")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 3
        assert len(data["solutions"]) == 2
        assert data["limit"] == 2
        assert data["offset"] == 0

    def test_get_solution_detail(self, client, seeded_data):
        sol_id = seeded_data["solutions"][0].id
        resp = client.get(f"/api/explorer/solutions/{sol_id}")
        assert resp.status_code == 200
        data = resp.json()
        assert data["solution_id"] == sol_id
        assert data["ratings"] == []
        assert data["rating_count"] == 0

    def test_get_nonexistent_solution(self, client):
        resp = client.get("/api/explorer/solutions/nonexistent")
        assert resp.status_code == 404


class TestRatings:
    def test_rate_solution(self, client, seeded_data):
        sol_id = seeded_data["solutions"][0].id
        resp = client.post(
            f"/api/explorer/solutions/{sol_id}/rate",
            json={"score": 5, "review": "Excellent approach"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["score"] == 5
        assert data["review"] == "Excellent approach"
        assert data["solution_id"] == sol_id

    def test_rate_and_retrieve(self, client, seeded_data):
        sol_id = seeded_data["solutions"][0].id
        client.post(f"/api/explorer/solutions/{sol_id}/rate", json={"score": 4})
        client.post(f"/api/explorer/solutions/{sol_id}/rate", json={"score": 5, "review": "Great"})

        resp = client.get(f"/api/explorer/solutions/{sol_id}")
        data = resp.json()
        assert data["rating_count"] == 2
        assert data["average_rating"] == 4.5
        assert len(data["ratings"]) == 2

    def test_rate_invalid_score(self, client, seeded_data):
        sol_id = seeded_data["solutions"][0].id
        resp = client.post(f"/api/explorer/solutions/{sol_id}/rate", json={"score": 6})
        assert resp.status_code == 422

    def test_rate_nonexistent_solution(self, client):
        resp = client.post("/api/explorer/solutions/fake/rate", json={"score": 3})
        assert resp.status_code == 404


class TestStats:
    def test_get_stats(self, client, seeded_data):
        resp = client.get("/api/explorer/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_solutions"] == 3
        assert data["total_verified"] == 2
        assert data["total_sessions"] == 2

    def test_stats_empty_db(self, client):
        resp = client.get("/api/explorer/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_solutions"] == 0


class TestDashboard:
    def test_list_sessions(self, client, seeded_data):
        resp = client.get("/api/dashboard/sessions")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2
        assert len(data["sessions"]) == 2
        # Verify session has expected shape
        session = data["sessions"][0]
        assert "id" in session
        assert "problem" in session
        assert "solution_count" in session

    def test_get_session_solutions(self, client, seeded_data):
        session_id = seeded_data["sessions"][0].id
        resp = client.get(f"/api/dashboard/sessions/{session_id}/solutions")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 2  # session 1 has 2 solutions

    def test_get_nonexistent_session(self, client):
        resp = client.get("/api/dashboard/sessions/fake/solutions")
        assert resp.status_code == 404


class TestDisclaimer:
    def test_disclaimer_endpoint(self, client):
        resp = client.get("/disclaimer")
        assert resp.status_code == 200
        data = resp.json()
        assert "disclaimer" in data
        assert "data_policy" in data
        assert data["license"] == "Apache 2.0"
