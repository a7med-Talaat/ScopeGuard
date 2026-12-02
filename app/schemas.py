import re
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator

CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
MODEL_ID_RE = re.compile(r"^[a-zA-Z0-9._:/-]{2,120}$")


class AnalyzeRequest(BaseModel):
    """Validated user request for contract/job offer analysis."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(..., min_length=30, max_length=6000)
    role: Literal["freelancer", "agency", "employee"] = "freelancer"
    provider: Literal["gemini", "groq", "openrouter"] = "gemini"
    model: str | None = Field(default=None, max_length=120)

    @field_validator("text")
    @classmethod
    def strip_and_validate_length(cls, value: str) -> str:
        cleaned = CONTROL_CHARS_RE.sub("", value).strip()
        if len(cleaned) > 6000:
            raise ValueError("Text must not exceed 6000 characters.")
        non_ws_count = len("".join(cleaned.split()))
        if non_ws_count < 30:
            raise ValueError("Text must contain at least 30 non-whitespace characters.")
        return cleaned

    @field_validator("model")
    @classmethod
    def validate_model_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            return None
        if not MODEL_ID_RE.match(cleaned):
            raise ValueError("Invalid model identifier format.")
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
    clarifying_questions: list[
        Annotated[str, Field(min_length=1, max_length=500)]
    ] = Field(default_factory=list, max_length=10)
    reply_draft: str = Field(..., min_length=1, max_length=3000)
