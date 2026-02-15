import json
import sqlite3
from datetime import datetime
from pathlib import Path

from src.db.models import Feedback, Session, Solution, SolutionStatus

DB_PATH = Path("pureshift.db")


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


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
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS feedback (
            id TEXT PRIMARY KEY,
            solution_id TEXT NOT NULL REFERENCES solutions(id),
            text TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
    """)
    conn.close()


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
        """INSERT INTO solutions (id, session_id, problem, proposal, scientific_references, status, confidence_score, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            solution.id,
            solution.session_id,
            solution.problem,
            solution.proposal,
            json.dumps(solution.scientific_references),
            solution.status.value,
            solution.confidence_score,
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
    return Solution(
        id=row["id"],
        session_id=row["session_id"],
        problem=row["problem"],
        proposal=row["proposal"],
        scientific_references=json.loads(row["scientific_references"]),
        status=SolutionStatus(row["status"]),
        confidence_score=row["confidence_score"],
        created_at=datetime.fromisoformat(row["created_at"]),
    )


def update_solution_status(solution_id: str, status: SolutionStatus) -> None:
    conn = _get_conn()
    conn.execute("UPDATE solutions SET status = ? WHERE id = ?", (status.value, solution_id))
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
    return [
        Solution(
            id=row["id"],
            session_id=row["session_id"],
            problem=row["problem"],
            proposal=row["proposal"],
            scientific_references=json.loads(row["scientific_references"]),
            status=SolutionStatus(row["status"]),
            confidence_score=row["confidence_score"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )
        for row in rows
    ]
