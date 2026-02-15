from fastapi import APIRouter, HTTPException

from src.api.schemas import (
    FeedbackRequest,
    FeedbackResponse,
    GenerateRequest,
    SolutionResponse,
)
from src.core import feedback_processor, solution_generator
from src.db import local
from src.db.models import Session, Solution, SolutionStatus

router = APIRouter(prefix="/api/solutions", tags=["solutions"])


@router.post("/generate", response_model=SolutionResponse)
async def generate_solution(req: GenerateRequest):
    """Generate a new decontamination solution proposal."""
    session = Session(problem=req.problem)
    local.save_session(session)

    result = await solution_generator.generate_solution(req.problem)

    solution = Solution(
        session_id=session.id,
        problem=req.problem,
        proposal=result["proposal"],
        scientific_references=result["references"],
    )
    local.save_solution(solution)

    return SolutionResponse(
        solution_id=solution.id,
        session_id=session.id,
        problem=solution.problem,
        proposal=solution.proposal,
        scientific_references=solution.scientific_references,
        status=solution.status.value,
        confidence_score=solution.confidence_score,
    )


@router.post("/{solution_id}/feedback", response_model=FeedbackResponse)
async def submit_feedback(solution_id: str, req: FeedbackRequest):
    """Accept or reject a solution with feedback. If rejected, generates a new iteration."""
    solution = local.get_solution(solution_id)
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")

    if req.action == "accept":
        feedback_processor.process_acceptance(solution_id)
        return FeedbackResponse(
            message="Solution accepted",
            solution_id=solution_id,
            status=SolutionStatus.ACCEPTED.value,
        )

    # Reject path: must have feedback text
    if not req.feedback.strip():
        raise HTTPException(status_code=400, detail="Feedback text required when rejecting")

    feedback_processor.process_rejection(solution_id, req.feedback)

    # Generate improved solution based on feedback
    result = await solution_generator.iterate_solution(
        problem=solution.problem,
        previous_proposal=solution.proposal,
        feedback_text=req.feedback,
        previous_references=solution.scientific_references,
    )

    new_solution = Solution(
        session_id=solution.session_id,
        problem=solution.problem,
        proposal=result["proposal"],
        scientific_references=result["references"],
        status=SolutionStatus.ITERATING,
    )
    local.save_solution(new_solution)

    return FeedbackResponse(
        message="Solution rejected. New proposal generated.",
        solution_id=solution_id,
        status=SolutionStatus.REJECTED.value,
        new_solution=SolutionResponse(
            solution_id=new_solution.id,
            session_id=new_solution.session_id,
            problem=new_solution.problem,
            proposal=new_solution.proposal,
            scientific_references=new_solution.scientific_references,
            status=new_solution.status.value,
            confidence_score=new_solution.confidence_score,
        ),
    )


@router.get("/{solution_id}", response_model=SolutionResponse)
async def get_solution(solution_id: str):
    """Get a specific solution by ID."""
    solution = local.get_solution(solution_id)
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")
    return SolutionResponse(
        solution_id=solution.id,
        session_id=solution.session_id,
        problem=solution.problem,
        proposal=solution.proposal,
        scientific_references=solution.scientific_references,
        status=solution.status.value,
        confidence_score=solution.confidence_score,
    )
