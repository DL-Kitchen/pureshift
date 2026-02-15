from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    problem: str = Field(..., min_length=10, description="Description of the contamination problem")


class FeedbackRequest(BaseModel):
    action: str = Field(..., pattern="^(accept|reject)$", description="'accept' or 'reject'")
    feedback: str = Field(default="", description="Feedback text (required when rejecting)")


class SolutionResponse(BaseModel):
    solution_id: str
    session_id: str
    problem: str
    proposal: str
    scientific_references: list[dict]
    status: str
    confidence_score: float | None = None


class FeedbackResponse(BaseModel):
    message: str
    solution_id: str
    status: str
    new_solution: SolutionResponse | None = None
