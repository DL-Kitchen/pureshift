from src.core import ai_engine
from src.core.prompts.system import FEEDBACK_PROCESSOR, SOLUTION_GENERATOR
from src.science import literature


async def generate_solution(problem: str) -> dict:
    """Generate a decontamination solution proposal for a given problem.

    Returns dict with: proposal (str), references (list[dict]).
    """
    papers = await literature.search_papers(problem, max_results=5)

    references_context = _format_references(papers)
    user_prompt = f"""CONTAMINATION PROBLEM:
{problem}

RELEVANT SCIENTIFIC LITERATURE:
{references_context}

Based on this problem and the scientific literature, generate an innovative and viable decontamination solution/business proposal."""

    proposal = await ai_engine.generate(SOLUTION_GENERATOR, user_prompt)

    return {
        "proposal": proposal,
        "references": papers,
    }


async def iterate_solution(
    problem: str,
    previous_proposal: str,
    feedback_text: str,
    previous_references: list[dict],
) -> dict:
    """Generate an improved solution based on user feedback.

    Returns dict with: proposal (str), references (list[dict]).
    """
    refined_query = f"{problem} {feedback_text}"
    new_papers = await literature.search_papers(refined_query, max_results=5)
    all_references = _deduplicate_references(previous_references + new_papers)
    references_context = _format_references(all_references)

    user_prompt = f"""CONTAMINATION PROBLEM:
{problem}

PREVIOUS PROPOSAL:
{previous_proposal}

USER FEEDBACK (reason for rejection):
{feedback_text}

RELEVANT SCIENTIFIC LITERATURE:
{references_context}

Generate a NEW and IMPROVED solution that addresses the user's feedback."""

    proposal = await ai_engine.generate(FEEDBACK_PROCESSOR, user_prompt)

    return {
        "proposal": proposal,
        "references": all_references,
    }


def _format_references(papers: list[dict]) -> str:
    if not papers:
        return "No specific papers found. Use general scientific knowledge."
    lines = []
    for i, p in enumerate(papers, 1):
        authors = ", ".join(p.get("authors", [])[:3])
        lines.append(
            f"[{i}] {p.get('title', 'Untitled')} ({p.get('year', 'N/A')})\n"
            f"    Authors: {authors}\n"
            f"    Citations: {p.get('citations_count', 0)}\n"
            f"    Abstract: {(p.get('abstract', '') or 'N/A')[:300]}"
        )
    return "\n\n".join(lines)


def _deduplicate_references(papers: list[dict]) -> list[dict]:
    seen_titles: set[str] = set()
    unique = []
    for p in papers:
        title = (p.get("title") or "").lower().strip()
        if title and title not in seen_titles:
            seen_titles.add(title)
            unique.append(p)
    return unique
