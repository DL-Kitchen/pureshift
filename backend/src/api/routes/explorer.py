from fastapi import APIRouter, HTTPException, Query

from src.api.schemas import (
    RatingRequest,
    RatingResponse,
    SolutionDetailResponse,
    SolutionListItem,
    SolutionListResponse,
    StatsResponse,
)
from src.db import local
from src.db.models import Rating

router = APIRouter(prefix="/api/explorer", tags=["explorer"])


@router.get("/solutions", response_model=SolutionListResponse)
async def list_solutions(
    search: str | None = None,
    status: str | None = None,
    min_score: float | None = Query(default=None, ge=0, le=100),
    sort_by: str = Query(default="created_at", pattern="^(created_at|confidence_score)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    """List and search solutions with filtering and pagination."""
    solutions, total = local.list_solutions(
        status=status,
        search=search,
        min_score=min_score,
        sort_by=sort_by,
        sort_order=sort_order,
        limit=limit,
        offset=offset,
    )

    items = []
    for sol in solutions:
        avg, count = local.get_average_rating(sol.id)
        items.append(
            SolutionListItem(
                solution_id=sol.id,
                session_id=sol.session_id,
                problem=sol.problem,
                proposal=sol.proposal[:500],
                status=sol.status.value,
                confidence_score=sol.confidence_score,
                tags=sol.tags,
                average_rating=avg,
                rating_count=count,
                created_at=sol.created_at.isoformat(),
            )
        )

    return SolutionListResponse(solutions=items, total=total, limit=limit, offset=offset)


@router.get("/solutions/{solution_id}", response_model=SolutionDetailResponse)
async def get_solution_detail(solution_id: str):
    """Get a solution with its ratings and verification data."""
    sol = local.get_solution(solution_id)
    if not sol:
        raise HTTPException(status_code=404, detail="Solution not found")

    avg, count = local.get_average_rating(solution_id)
    ratings = local.get_ratings_for_solution(solution_id)

    return SolutionDetailResponse(
        solution_id=sol.id,
        session_id=sol.session_id,
        problem=sol.problem,
        proposal=sol.proposal,
        scientific_references=sol.scientific_references,
        status=sol.status.value,
        confidence_score=sol.confidence_score,
        tags=sol.tags,
        verification_data=sol.verification_data,
        average_rating=avg,
        rating_count=count,
        ratings=[
            RatingResponse(
                id=r.id,
                solution_id=r.solution_id,
                score=r.score,
                review=r.review,
                created_at=r.created_at.isoformat(),
            )
            for r in ratings
        ],
    )


@router.post("/solutions/{solution_id}/rate", response_model=RatingResponse)
async def rate_solution(solution_id: str, req: RatingRequest):
    """Rate and review a solution."""
    sol = local.get_solution(solution_id)
    if not sol:
        raise HTTPException(status_code=404, detail="Solution not found")

    rating = Rating(solution_id=solution_id, score=req.score, review=req.review)
    saved = local.save_rating(rating)

    return RatingResponse(
        id=saved.id,
        solution_id=saved.solution_id,
        score=saved.score,
        review=saved.review,
        created_at=saved.created_at.isoformat(),
    )


@router.get("/stats", response_model=StatsResponse)
async def get_stats():
    """Get aggregate platform stats."""
    stats = local.get_solution_stats()
    return StatsResponse(**stats)
