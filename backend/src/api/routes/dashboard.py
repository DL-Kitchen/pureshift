from fastapi import APIRouter, HTTPException, Query

from src.api.schemas import SessionItem, SessionListResponse, SolutionResponse
from src.db import local

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/sessions", response_model=SessionListResponse)
async def list_sessions(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """List all sessions (history) with solution counts."""
    sessions, total = local.list_sessions(limit=limit, offset=offset)
    return SessionListResponse(
        sessions=[SessionItem(**s) for s in sessions],
        total=total,
    )


@router.get("/sessions/{session_id}/solutions")
async def get_session_solutions(session_id: str):
    """Get all solutions for a session, ordered by creation time."""
    solutions = local.get_solutions_for_session(session_id)
    if not solutions:
        raise HTTPException(status_code=404, detail="Session not found or has no solutions")

    return [
        SolutionResponse(
            solution_id=s.id,
            session_id=s.session_id,
            problem=s.problem,
            proposal=s.proposal,
            scientific_references=s.scientific_references,
            status=s.status.value,
            confidence_score=s.confidence_score,
        )
        for s in solutions
    ]
