import os

import pytest

from src.db import local
from src.db.models import Feedback, Rating, Session, Solution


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
    assert "ratings" in table_names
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


# --- Listing tests ---


def test_list_solutions_basic():
    session = Session(problem="test")
    local.save_session(session)
    for i in range(5):
        sol = Solution(session_id=session.id, problem=f"problem {i}", proposal=f"proposal {i}")
        local.save_solution(sol)

    solutions, total = local.list_solutions()
    assert total == 5
    assert len(solutions) == 5


def test_list_solutions_search():
    session = Session(problem="test")
    local.save_session(session)
    local.save_solution(Solution(session_id=session.id, problem="microplastics in water", proposal="membrane filter"))
    local.save_solution(Solution(session_id=session.id, problem="PFAS contamination", proposal="carbon adsorption"))

    solutions, total = local.list_solutions(search="microplastics")
    assert total == 1
    assert "microplastics" in solutions[0].problem


def test_list_solutions_with_min_score():
    session = Session(problem="test")
    local.save_session(session)
    sol1 = Solution(session_id=session.id, problem="p1", proposal="prop1", confidence_score=80.0)
    sol2 = Solution(session_id=session.id, problem="p2", proposal="prop2", confidence_score=30.0)
    local.save_solution(sol1)
    local.save_solution(sol2)

    solutions, total = local.list_solutions(min_score=50)
    assert total == 1
    assert solutions[0].confidence_score == 80.0


def test_list_solutions_pagination():
    session = Session(problem="test")
    local.save_session(session)
    for i in range(10):
        local.save_solution(Solution(session_id=session.id, problem="p", proposal=f"prop {i}"))

    solutions, total = local.list_solutions(limit=3, offset=0)
    assert total == 10
    assert len(solutions) == 3

    solutions2, _ = local.list_solutions(limit=3, offset=3)
    assert len(solutions2) == 3
    assert solutions[0].id != solutions2[0].id


def test_list_sessions():
    s1 = Session(problem="problem 1")
    s2 = Session(problem="problem 2")
    local.save_session(s1)
    local.save_session(s2)
    local.save_solution(Solution(session_id=s1.id, problem="p", proposal="prop"))

    sessions, total = local.list_sessions()
    assert total == 2
    assert len(sessions) == 2
    # Each session dict has expected keys
    assert "solution_count" in sessions[0]


def test_get_solution_stats():
    session = Session(problem="test")
    local.save_session(session)
    local.save_solution(
        Solution(session_id=session.id, problem="p", proposal="prop", confidence_score=75.0)
    )
    local.save_solution(
        Solution(session_id=session.id, problem="p2", proposal="prop2")
    )

    stats = local.get_solution_stats()
    assert stats["total_solutions"] == 2
    assert stats["total_verified"] == 1
    assert stats["average_score"] == 75.0
    assert stats["total_sessions"] == 1


# --- Rating tests ---


def test_save_and_get_rating():
    session = Session(problem="test")
    local.save_session(session)
    sol = Solution(session_id=session.id, problem="p", proposal="prop")
    local.save_solution(sol)

    rating = Rating(solution_id=sol.id, score=4, review="Good solution")
    local.save_rating(rating)

    ratings = local.get_ratings_for_solution(sol.id)
    assert len(ratings) == 1
    assert ratings[0].score == 4
    assert ratings[0].review == "Good solution"


def test_average_rating():
    session = Session(problem="test")
    local.save_session(session)
    sol = Solution(session_id=session.id, problem="p", proposal="prop")
    local.save_solution(sol)

    local.save_rating(Rating(solution_id=sol.id, score=5, review="Excellent"))
    local.save_rating(Rating(solution_id=sol.id, score=3, review="Decent"))

    avg, count = local.get_average_rating(sol.id)
    assert count == 2
    assert avg == 4.0


def test_average_rating_no_ratings():
    avg, count = local.get_average_rating("nonexistent")
    assert avg is None
    assert count == 0


def test_update_solution_verification():
    session = Session(problem="test")
    local.save_session(session)
    sol = Solution(session_id=session.id, problem="p", proposal="prop")
    local.save_solution(sol)

    local.update_solution_verification(sol.id, 72.5, '{"confidence_score": 72.5}')

    updated = local.get_solution(sol.id)
    assert updated.confidence_score == 72.5
    assert updated.verification_data == {"confidence_score": 72.5}


def test_migration_is_idempotent():
    """Calling init_db multiple times should not fail."""
    local.init_db()
    local.init_db()
    conn = local._get_conn()
    tables = {t["name"] for t in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    assert "ratings" in tables
    conn.close()
