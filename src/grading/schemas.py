"""Request and response models for POST /grade."""

from pydantic import BaseModel, ConfigDict, Field


class MarkingPoint(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    point: str = Field(min_length=1, max_length=500)
    marks: float = Field(gt=0, le=100, allow_inf_nan=False)


class GradeRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    question: str = Field(min_length=1, max_length=2000)
    marking_scheme: list[MarkingPoint] = Field(min_length=1, max_length=30)
    student_answer: str = Field(max_length=8000)  # length cap also caps LLM cost


class AwardedPoint(BaseModel):
    id: str
    point: str
    marks_awarded: float
    max_marks: float
    evidence: str  # quote copied from the student's answer


class GradeResponse(BaseModel):
    score: float
    max_score: float
    feedback: str
    points_awarded: list[AwardedPoint]
    flags: list[str]  # e.g. "off_topic", "prompt_injection_detected"
    grader: str  # "llm", "mock" or "none" (no model was called)
