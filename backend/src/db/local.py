import json
import sqlite3
from datetime import datetime
from pathlib import Path

from src.db.models import Feedback, Rating, Session, Solution, SolutionStatus

DB_PATH = Path("pureshift.db")


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def _migrate_db(conn: sqlite3.Connection) -> None:
    """Run safe schema migrations for new columns and tables."""
    # Check existing columns on solutions table
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(solutions)").fetchall()}
    if "tags" not in columns:
        conn.execute("ALTER TABLE solutions ADD COLUMN tags TEXT DEFAULT '[]'")
    if "verification_data" not in columns:
        conn.execute("ALTER TABLE solutions ADD COLUMN verification_data TEXT DEFAULT NULL")

    # Create ratings table
    conn.execute("""
        CREATE TABLE IF NOT EXISTS ratings (
            id TEXT PRIMARY KEY,
            solution_id TEXT NOT NULL REFERENCES solutions(id),
            score INTEGER NOT NULL CHECK(score >= 1 AND score <= 5),
            review TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()


def init_db() -> None:
    """Create tables if they don't exist."""
    conn = _get_conn()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            problem TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS solutions (
            id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL REFERENCES sessions(id),
            problem TEXT NOT NULL,
            proposal TEXT NOT NULL,
            scientific_references TEXT DEFAULT '[]',
            status TEXT DEFAULT 'proposed',
            confidence_score REAL,
            tags TEXT DEFAULT '[]',
            verification_data TEXT DEFAULT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS feedback (
            id TEXT PRIMARY KEY,
            solution_id TEXT NOT NULL REFERENCES solutions(id),
            text TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS ratings (
            id TEXT PRIMARY KEY,
            solution_id TEXT NOT NULL REFERENCES solutions(id),
            score INTEGER NOT NULL CHECK(score >= 1 AND score <= 5),
            review TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );
    """)
    _migrate_db(conn)
    conn.close()


def _row_to_solution(row: sqlite3.Row) -> Solution:
    """Convert a database row to a Solution model."""
    tags_raw = row["tags"] if "tags" in row.keys() else "[]"
    verification_raw = row["verification_data"] if "verification_data" in row.keys() else None
    return Solution(
        id=row["id"],
        session_id=row["session_id"],
        problem=row["problem"],
        proposal=row["proposal"],
        scientific_references=json.loads(row["scientific_references"]),
        status=SolutionStatus(row["status"]),
        confidence_score=row["confidence_score"],
        tags=json.loads(tags_raw) if tags_raw else [],
        verification_data=json.loads(verification_raw) if verification_raw else None,
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def save_session(session: Session) -> Session:
    conn = _get_conn()
    conn.execute(
        "INSERT INTO sessions (id, problem, created_at) VALUES (?, ?, ?)",
        (session.id, session.problem, session.created_at.isoformat()),
    )
    conn.commit()
    conn.close()
    return session


def save_solution(solution: Solution) -> Solution:
    conn = _get_conn()
    conn.execute(
        """INSERT INTO solutions
        (id, session_id, problem, proposal, scientific_references, status, confidence_score, tags, verification_data, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            solution.id,
            solution.session_id,
            solution.problem,
            solution.proposal,
            json.dumps(solution.scientific_references),
            solution.status.value,
            solution.confidence_score,
            json.dumps(solution.tags),
            json.dumps(solution.verification_data) if solution.verification_data else None,
            solution.created_at.isoformat(),
        ),
    )
    conn.commit()
    conn.close()
    return solution


def get_solution(solution_id: str) -> Solution | None:
    conn = _get_conn()
    row = conn.execute("SELECT * FROM solutions WHERE id = ?", (solution_id,)).fetchone()
    conn.close()
    if not row:
        return None
    return _row_to_solution(row)


def update_solution_status(solution_id: str, status: SolutionStatus) -> None:
    conn = _get_conn()
    conn.execute("UPDATE solutions SET status = ? WHERE id = ?", (status.value, solution_id))
    conn.commit()
    conn.close()


def update_solution_verification(
    solution_id: str, score: float, verification_json: str
) -> None:
    """Persist verification results on a solution."""
    conn = _get_conn()
    conn.execute(
        "UPDATE solutions SET confidence_score = ?, verification_data = ? WHERE id = ?",
        (score, verification_json, solution_id),
    )
    conn.commit()
    conn.close()


def save_feedback(feedback: Feedback) -> Feedback:
    conn = _get_conn()
    conn.execute(
        "INSERT INTO feedback (id, solution_id, text, created_at) VALUES (?, ?, ?, ?)",
        (feedback.id, feedback.solution_id, feedback.text, feedback.created_at.isoformat()),
    )
    conn.commit()
    conn.close()
    return feedback


def get_feedback_for_solution(solution_id: str) -> list[Feedback]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM feedback WHERE solution_id = ? ORDER BY created_at", (solution_id,)
    ).fetchall()
    conn.close()
    return [
        Feedback(
            id=row["id"],
            solution_id=row["solution_id"],
            text=row["text"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )
        for row in rows
    ]


def get_solutions_for_session(session_id: str) -> list[Solution]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM solutions WHERE session_id = ? ORDER BY created_at", (session_id,)
    ).fetchall()
    conn.close()
    return [_row_to_solution(row) for row in rows]


# --- Listing / search ---


def list_solutions(
    *,
    status: str | None = None,
    search: str | None = None,
    min_score: float | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[Solution], int]:
    """Return (solutions, total_count) with optional filters."""
    conn = _get_conn()
    where_clauses: list[str] = []
    params: list = []

    if status:
        where_clauses.append("status = ?")
        params.append(status)
    if search:
        where_clauses.append("(problem LIKE ? OR proposal LIKE ?)")
        params.extend([f"%{search}%", f"%{search}%"])
    if min_score is not None:
        where_clauses.append("confidence_score >= ?")
        params.append(min_score)

    where = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    # Validate sort column
    allowed_sort = {"created_at", "confidence_score"}
    if sort_by not in allowed_sort:
        sort_by = "created_at"
    order = "DESC" if sort_order == "desc" else "ASC"

    count_row = conn.execute(f"SELECT COUNT(*) as cnt FROM solutions {where}", params).fetchone()
    total = count_row["cnt"]

    rows = conn.execute(
        f"SELECT * FROM solutions {where} ORDER BY {sort_by} {order} LIMIT ? OFFSET ?",
        params + [limit, offset],
    ).fetchall()
    conn.close()
    return [_row_to_solution(row) for row in rows], total


def list_sessions(
    *, limit: int = 20, offset: int = 0
) -> tuple[list[dict], int]:
    """Return (sessions_with_meta, total_count)."""
    conn = _get_conn()
    count_row = conn.execute("SELECT COUNT(*) as cnt FROM sessions").fetchone()
    total = count_row["cnt"]

    rows = conn.execute(
        """SELECT s.id, s.problem, s.created_at,
                  COUNT(sol.id) as solution_count,
                  MAX(sol.status) as latest_status
           FROM sessions s
           LEFT JOIN solutions sol ON sol.session_id = s.id
           GROUP BY s.id
           ORDER BY s.created_at DESC
           LIMIT ? OFFSET ?""",
        (limit, offset),
    ).fetchall()
    conn.close()
    return [
        {
            "id": row["id"],
            "problem": row["problem"],
            "created_at": row["created_at"],
            "solution_count": row["solution_count"],
            "latest_status": row["latest_status"] or "proposed",
        }
        for row in rows
    ], total


def get_solution_stats() -> dict:
    """Return aggregate stats."""
    conn = _get_conn()
    total = conn.execute("SELECT COUNT(*) as cnt FROM solutions").fetchone()["cnt"]
    verified = conn.execute(
        "SELECT COUNT(*) as cnt FROM solutions WHERE confidence_score IS NOT NULL"
    ).fetchone()["cnt"]
    avg_row = conn.execute(
        "SELECT AVG(confidence_score) as avg FROM solutions WHERE confidence_score IS NOT NULL"
    ).fetchone()
    avg_score = round(avg_row["avg"], 1) if avg_row["avg"] is not None else None
    sessions = conn.execute("SELECT COUNT(*) as cnt FROM sessions").fetchone()["cnt"]
    conn.close()
    return {
        "total_solutions": total,
        "total_verified": verified,
        "average_score": avg_score,
        "total_sessions": sessions,
    }


# --- Ratings ---


def save_rating(rating: Rating) -> Rating:
    conn = _get_conn()
    conn.execute(
        "INSERT INTO ratings (id, solution_id, score, review, created_at) VALUES (?, ?, ?, ?, ?)",
        (rating.id, rating.solution_id, rating.score, rating.review, rating.created_at.isoformat()),
    )
    conn.commit()
    conn.close()
    return rating


def get_ratings_for_solution(solution_id: str) -> list[Rating]:
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM ratings WHERE solution_id = ? ORDER BY created_at DESC", (solution_id,)
    ).fetchall()
    conn.close()
    return [
        Rating(
            id=row["id"],
            solution_id=row["solution_id"],
            score=row["score"],
            review=row["review"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )
        for row in rows
    ]


def get_average_rating(solution_id: str) -> tuple[float | None, int]:
    """Return (average_score, count) for a solution."""
    conn = _get_conn()
    row = conn.execute(
        "SELECT AVG(score) as avg, COUNT(*) as cnt FROM ratings WHERE solution_id = ?",
        (solution_id,),
    ).fetchone()
    conn.close()
    if row["cnt"] == 0:
        return None, 0
    return round(row["avg"], 1), row["cnt"]
