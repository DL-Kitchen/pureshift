from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.db import local
from src.science import literature, protocols
from src.science.models import (
    CostBenefitInput,
    MarketSizingInput,
    TechnicalViabilityInput,
)
from src.science.scoring import VerificationResult, compute_integrated_score

router = APIRouter(prefix="/api/solutions", tags=["verification"])


class VerifyRequest(BaseModel):
    """Optional economic/technical parameters for deeper analysis."""

    cost_benefit: CostBenefitInput | None = None
    market_sizing: MarketSizingInput | None = None
    technical_viability: TechnicalViabilityInput | None = None
    include_protocol: bool = Field(
        default=True, description="Generate AI experimental protocol (uses AI quota)"
    )


@router.post("/{solution_id}/verify", response_model=VerificationResult)
async def verify_solution(solution_id: str, req: VerifyRequest | None = None):
    """Run scientific verification on a solution.

    Level 1 (literature search) always runs.
    Level 2 (economic models) runs if parameters are provided in the request body.
    Level 3 (experimental protocol) runs if include_protocol is true (default).
    """
    solution = local.get_solution(solution_id)
    if not solution:
        raise HTTPException(status_code=404, detail="Solution not found")

    if req is None:
        req = VerifyRequest()

    # Level 1: Search papers for the solution's problem
    papers = await literature.search_papers(solution.problem, max_results=10)

    # Level 3: Generate experimental protocol via AI
    protocol_report = None
    if req.include_protocol:
        protocol_report = await protocols.generate_protocol(
            solution.problem, solution.proposal
        )

    # Compute integrated score
    result = compute_integrated_score(
        papers=papers,
        cost_benefit_params=req.cost_benefit,
        market_params=req.market_sizing,
        technical_params=req.technical_viability,
        protocol_report=protocol_report,
    )

    # Update solution confidence score in DB
    if solution.confidence_score != result.confidence_score:
        conn = local._get_conn()
        conn.execute(
            "UPDATE solutions SET confidence_score = ? WHERE id = ?",
            (result.confidence_score, solution_id),
        )
        conn.commit()
        conn.close()

    return result
