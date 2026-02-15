from src.core import ai_engine
from src.core.prompts.system import SCIENTIFIC_VERIFIER


async def generate_protocol(problem: str, proposal: str) -> str:
    """Generate a scientific verification report with experimental protocols.

    Uses AI to produce:
    - Evidence score (1-10)
    - Mechanism validation
    - Efficiency analysis
    - Key risks
    - Recommended experiments with step-by-step protocols
    - Confidence level (HIGH/MEDIUM/LOW)
    """
    user_prompt = f"""CONTAMINATION PROBLEM:
{problem}

PROPOSED SOLUTION:
{proposal}

Provide a thorough scientific assessment of this proposed solution, including
recommended experiments to validate it."""

    return await ai_engine.generate(SCIENTIFIC_VERIFIER, user_prompt)


def parse_confidence_level(protocol_text: str) -> str:
    """Extract the confidence level (HIGH/MEDIUM/LOW) from a protocol report."""
    text_upper = protocol_text.upper()
    # Search for confidence level section
    for level in ("HIGH", "MEDIUM", "LOW"):
        # Look for patterns like "Confidence Level\nHIGH" or "### Confidence Level: HIGH"
        markers = [
            f"CONFIDENCE LEVEL\n{level}",
            f"CONFIDENCE LEVEL: {level}",
            f"CONFIDENCE LEVEL\n**{level}",
            f"CONFIDENCE LEVEL\n- {level}",
            f"CONFIDENCE LEVEL\n\n{level}",
        ]
        for marker in markers:
            if marker in text_upper:
                return level
    return "UNKNOWN"


def parse_evidence_score(protocol_text: str) -> int | None:
    """Extract the evidence score (1-10) from a protocol report."""
    import re

    patterns = [
        r"evidence\s+score[:\s]*\[?(\d{1,2})\]?(?:/10)?",
        r"evidence\s+score[:\s]*(\d{1,2})/10",
        r"evidence\s+score[:\s]*(\d{1,2})\s+out\s+of\s+10",
    ]
    for pattern in patterns:
        match = re.search(pattern, protocol_text, re.IGNORECASE)
        if match:
            score = int(match.group(1))
            if 1 <= score <= 10:
                return score
    return None
