import os

import pytest

from src.db import local
from src.db.models import Feedback, Session, Solution


@pytest.fixture(autouse=True)
def temp_db(tmp_path):
    """Use a temporary database for each test."""
    db_path = tmp_path / "test.db"
    local.DB_PATH = db_path
    local.init_db()
    yield
    if db_path.exists():
        os.remove(db_path)


def test_init_db_creates_tables():
    conn = local._get_conn()
    tables = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    table_names = {t["name"] for t in tables}
    assert "sessions" in table_names
    assert "solutions" in table_names
    assert "feedback" in table_names
    conn.close()


def test_save_and_get_session():
    session = Session(problem="microplastics in drinking water")
    saved = local.save_session(session)
    assert saved.id == session.id


def test_save_and_get_solution():
    session = Session(problem="test")
    local.save_session(session)

    solution = Solution(
        session_id=session.id,
        problem="test problem",
        proposal="test proposal",
        scientific_references=[{"title": "Paper 1"}],
    )
    local.save_solution(solution)

    retrieved = local.get_solution(solution.id)
    assert retrieved is not None
    assert retrieved.problem == "test problem"
    assert retrieved.proposal == "test proposal"
    assert len(retrieved.scientific_references) == 1


def test_get_nonexistent_solution():
    assert local.get_solution("nonexistent") is None


def test_save_feedback_and_retrieve():
    session = Session(problem="test")
    local.save_session(session)

    solution = Solution(session_id=session.id, problem="p", proposal="prop")
    local.save_solution(solution)

    fb = Feedback(solution_id=solution.id, text="too expensive")
    local.save_feedback(fb)

    feedbacks = local.get_feedback_for_solution(solution.id)
    assert len(feedbacks) == 1
    assert feedbacks[0].text == "too expensive"


def test_get_solutions_for_session():
    session = Session(problem="test")
    local.save_session(session)

    for i in range(3):
        sol = Solution(session_id=session.id, problem="p", proposal=f"proposal {i}")
        local.save_solution(sol)

    solutions = local.get_solutions_for_session(session.id)
    assert len(solutions) == 3
