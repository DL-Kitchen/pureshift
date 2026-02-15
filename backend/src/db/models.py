from datetime import UTC, datetime
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


class SolutionStatus(str, Enum):
    PROPOSED = "proposed"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    ITERATING = "iterating"


class Solution(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    session_id: str
    problem: str
    proposal: str
    scientific_references: list[dict] = Field(default_factory=list)
    status: SolutionStatus = SolutionStatus.PROPOSED
    confidence_score: float | None = None
    tags: list[str] = Field(default_factory=list)
    verification_data: dict | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Feedback(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    solution_id: str
    text: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Rating(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    solution_id: str
    score: int = Field(..., ge=1, le=5)
    review: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class Session(BaseModel):
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    problem: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
