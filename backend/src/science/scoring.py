from pydantic import BaseModel

from src.science.literature import compute_literature_score
from src.science.models import (
    CostBenefitInput,
    CostBenefitResult,
    EnvironmentalImpactInput,
    EnvironmentalImpactResult,
    MarketSizingInput,
    MarketSizingResult,
    TechnicalViabilityInput,
    TechnicalViabilityResult,
    compute_cost_benefit,
    compute_environmental_impact,
    compute_market_sizing,
    compute_technical_viability,
)
from src.science.protocols import parse_confidence_level, parse_evidence_score


class VerificationResult(BaseModel):
    """Complete scientific verification of a proposed solution."""

    # Overall
    confidence_score: float  # 0-100
    confidence_label: str  # HIGH/MEDIUM/LOW

    # Level 1: Literature
    literature_score: float
    literature_details: dict

    # Level 2: Economic viability (optional, needs params)
    economic_analysis: CostBenefitResult | None = None
    market_analysis: MarketSizingResult | None = None
    technical_analysis: TechnicalViabilityResult | None = None

    # Level 3: Experimental protocol (AI-generated text)
    protocol_report: str | None = None
    evidence_score_ai: int | None = None  # 1-10 from AI assessment

    # Supplementary: Environmental impact
    environmental_impact: EnvironmentalImpactResult | None = None

    summary: str


# Weights for the integrated score
WEIGHT_LITERATURE = 0.35
WEIGHT_ECONOMIC = 0.30
WEIGHT_PROTOCOL = 0.35


def compute_integrated_score(
    papers: list[dict],
    cost_benefit_params: CostBenefitInput | None = None,
    market_params: MarketSizingInput | None = None,
    technical_params: TechnicalViabilityInput | None = None,
    protocol_report: str | None = None,
    environmental_params: EnvironmentalImpactInput | None = None,
) -> VerificationResult:
    """Combine all 3 levels into a single verification result.

    Level 1 (literature) is always computed.
    Level 2 (economic/technical models) is computed if params are provided.
    Level 3 (protocol) is included if protocol_report text is provided.
    """
    # Level 1: Literature
    lit = compute_literature_score(papers)
    lit_score = lit["score"]

    # Level 2: Economic models
    econ_result = None
    market_result = None
    tech_result = None
    econ_score = 50.0  # default neutral if no params provided

    if cost_benefit_params:
        econ_result = compute_cost_benefit(cost_benefit_params)
        # NPV positive = good; scale from 0-100
        if econ_result.viable:
            econ_score = min(60 + econ_result.roi_pct / 10, 100)
        else:
            econ_score = max(0, 40 + econ_result.roi_pct / 10)

    if market_params:
        market_result = compute_market_sizing(market_params)

    if technical_params:
        tech_result = compute_technical_viability(technical_params)
        # Adjust econ_score based on efficiency
        if technical_params.removal_efficiency >= 0.9:
            econ_score = min(econ_score + 10, 100)
        elif technical_params.removal_efficiency < 0.5:
            econ_score = max(econ_score - 15, 0)

    # Level 3: Protocol / AI assessment
    protocol_score = 50.0  # default neutral
    evidence_ai = None
    if protocol_report:
        evidence_ai = parse_evidence_score(protocol_report)
        if evidence_ai is not None:
            protocol_score = evidence_ai * 10  # scale 1-10 to 0-100
        else:
            confidence_lvl = parse_confidence_level(protocol_report)
            protocol_score = {"HIGH": 85, "MEDIUM": 55, "LOW": 25}.get(confidence_lvl, 50)

    # Environmental impact (supplementary, does not affect score weights)
    env_result = None
    if environmental_params:
        env_result = compute_environmental_impact(environmental_params)

    # Integrated score
    total = (
        lit_score * WEIGHT_LITERATURE
        + econ_score * WEIGHT_ECONOMIC
        + protocol_score * WEIGHT_PROTOCOL
    )
    total = round(min(total, 100), 1)

    if total >= 70:
        label = "HIGH"
    elif total >= 40:
        label = "MEDIUM"
    else:
        label = "LOW"

    summary_parts = [f"Confidence: {total}/100 ({label})."]
    summary_parts.append(f"Literature: {lit['details']}")
    if econ_result:
        summary_parts.append(f"Economics: {econ_result.summary}")
    if tech_result:
        summary_parts.append(f"Technical: {tech_result.summary}")

    if env_result:
        summary_parts.append(f"Environmental: {env_result.summary}")

    return VerificationResult(
        confidence_score=total,
        confidence_label=label,
        literature_score=lit_score,
        literature_details=lit,
        economic_analysis=econ_result,
        market_analysis=market_result,
        technical_analysis=tech_result,
        protocol_report=protocol_report,
        evidence_score_ai=evidence_ai,
        environmental_impact=env_result,
        summary=" | ".join(summary_parts),
    )
