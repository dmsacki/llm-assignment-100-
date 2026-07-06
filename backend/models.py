from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class AskRequest(BaseModel):
    question: str = Field(..., description="The student's question")
    session_id: str = Field(default="default", description="Conversation/session identifier")

    @field_validator("question")
    @classmethod
    def question_not_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Question must not be empty.")
        return v.strip()


class SourceRef(BaseModel):
    title: str
    snippet: str
    score: float


class AskResponse(BaseModel):
    answer: str
    sources: List[SourceRef]
    session_id: str
    provider: str
    latency_ms: int


class FeedbackRequest(BaseModel):
    session_id: str
    question: str
    answer: str
    rating: str  # "good" | "average" | "poor"


class HealthResponse(BaseModel):
    status: str
    llm_provider: str
    knowledge_base_chunks: int
    reranker_enabled: bool
