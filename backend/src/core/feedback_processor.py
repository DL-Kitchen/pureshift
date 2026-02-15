from src.db import local
from src.db.models import Feedback, SolutionStatus


def process_acceptance(solution_id: str) -> bool:
    """Mark a solution as accepted. Returns True if successful."""
    solution = local.get_solution(solution_id)
    if not solution:
        return False
    local.update_solution_status(solution_id, SolutionStatus.ACCEPTED)
    return True


def process_rejection(solution_id: str, feedback_text: str) -> Feedback | None:
    """Mark a solution as rejected and store feedback. Returns the Feedback or None."""
    solution = local.get_solution(solution_id)
    if not solution:
        return None
    local.update_solution_status(solution_id, SolutionStatus.REJECTED)
    feedback = Feedback(solution_id=solution_id, text=feedback_text)
    return local.save_feedback(feedback)


def get_conversation_history(session_id: str) -> list[dict[str, str]]:
    """Build conversation history from a session's solutions and feedback.

    Returns a list of {"role": "user"|"model", "text": "..."} for AI context.
    """
    solutions = local.get_solutions_for_session(session_id)
    history: list[dict[str, str]] = []

    for sol in solutions:
        history.append({"role": "model", "text": sol.proposal})
        feedbacks = local.get_feedback_for_solution(sol.id)
        for fb in feedbacks:
            history.append({"role": "user", "text": fb.text})

    return history
