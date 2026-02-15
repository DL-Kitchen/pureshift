from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    problem: str = Field(..., min_length=10, description="Description of the contamination problem")

    model_config = {
        "json_schema_extra": {
            "examples": [
                {"problem": "Microplastic contamination in municipal drinking water systems"}
            ]
        }
    }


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


# --- Explorer / Dashboard schemas ---


class SolutionListParams(BaseModel):
    search: str | None = None
    status: str | None = None
    min_score: float | None = Field(default=None, ge=0, le=100)
    sort_by: str = Field(default="created_at", pattern="^(created_at|confidence_score)$")
    sort_order: str = Field(default="desc", pattern="^(asc|desc)$")
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class SolutionListItem(BaseModel):
    solution_id: str
    session_id: str
    problem: str
    proposal: str
    status: str
    confidence_score: float | None = None
    tags: list[str] = []
    average_rating: float | None = None
    rating_count: int = 0
    created_at: str


class SolutionListResponse(BaseModel):
    solutions: list[SolutionListItem]
    total: int
    limit: int
    offset: int


class SessionItem(BaseModel):
    id: str
    problem: str
    created_at: str
    solution_count: int
    latest_status: str


class SessionListResponse(BaseModel):
    sessions: list[SessionItem]
    total: int


class RatingRequest(BaseModel):
    score: int = Field(..., ge=1, le=5, description="Rating score from 1 to 5")
    review: str = Field(default="", max_length=2000, description="Optional review text")


class RatingResponse(BaseModel):
    id: str
    solution_id: str
    score: int
    review: str
    created_at: str


class SolutionDetailResponse(SolutionResponse):
    tags: list[str] = []
    verification_data: dict | None = None
    average_rating: float | None = None
    rating_count: int = 0
    ratings: list[RatingResponse] = []


class StatsResponse(BaseModel):
    total_solutions: int
    total_verified: int
    average_score: float | None
    total_sessions: int
