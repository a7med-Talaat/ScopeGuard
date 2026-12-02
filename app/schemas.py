from typing import Literal
from pydantic import BaseModel, Field, field_validator


class AnalyzeRequest(BaseModel):
    """Validated user request for contract/job offer analysis."""

    text: str = Field(..., min_length=30, max_length=6000)
    role: Literal["freelancer", "agency", "employee"] = "freelancer"

    @field_validator("text")
    @classmethod
    def strip_and_validate_length(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 30:
            raise ValueError("Text must contain at least 30 non-whitespace characters.")
        if len(cleaned) > 6000:
            raise ValueError("Text must not exceed 6000 characters.")
        return cleaned


class RedFlag(BaseModel):
    """A single detected contractual risk or ambiguous clause."""

    title: str = Field(..., min_length=1, max_length=200)
    severity: Literal["high", "medium", "low"]
    clause_excerpt: str = Field(..., min_length=1, max_length=500)
    explanation: str = Field(..., min_length=1, max_length=1000)


class AnalysisReport(BaseModel):
    """Structured contract risk report returned by the analyzer."""

    detected_language: Literal["ar", "en", "mixed"]
    summary: str = Field(..., min_length=1, max_length=1000)
    red_flags: list[RedFlag] = Field(default_factory=list, max_length=15)
    clarifying_questions: list[str] = Field(default_factory=list, max_length=10)
    reply_draft: str = Field(..., min_length=1, max_length=3000)
