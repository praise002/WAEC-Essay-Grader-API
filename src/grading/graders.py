"""The two graders: a real LLM and an offline mock with the same interface."""

import json
import re
from typing import Protocol

from pydantic import BaseModel, Field, ValidationError

from src.ai.guardrails import split_sentences
from src.ai.llm import LLMClient, LLMError
from src.ai.prompts import GRADING_SYSTEM_PROMPT, build_grading_prompt
from src.ai.retrieval import lexical_scores


class Award(BaseModel):
    id: str
    marks: float = Field(allow_inf_nan=False)
    evidence: str = ""
    comment: str = ""


class ModelGrade(BaseModel):
    """What a grader claims. It is verified by the service before use."""

    awards: list[Award]
    feedback: str = ""


class Grader(Protocol):
    name: str

    async def grade(self, question: str, points: list[dict], answer: str) -> ModelGrade: ...


def parse_model_grade(raw: str) -> ModelGrade:
    # Some models wrap JSON in a ```json fence despite being told not to.
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    try:
        return ModelGrade.model_validate(json.loads(text))
    except (json.JSONDecodeError, ValidationError) as error:
        raise LLMError("The model did not return a valid grade") from error


class LLMGrader:
    name = "llm"

    def __init__(self, client: LLMClient) -> None:
        self.client = client

    async def grade(self, question: str, points: list[dict], answer: str) -> ModelGrade:
        prompt = build_grading_prompt(question=question, points=points, student_answer=answer)
        raw = await self.client.complete_json(GRADING_SYSTEM_PROMPT, prompt)
        return parse_model_grade(raw)


class MockGrader:
    """Keyword-overlap stand-in for running and testing without an API key.

    It cannot understand meaning (a negated sentence still matches), so it is
    for wiring and demos, not for real grading.
    """

    name = "mock"

    async def grade(self, question: str, points: list[dict], answer: str) -> ModelGrade:
        sentences = split_sentences(answer)
        awards = []
        for point in points:
            scored = [(lexical_scores([point["point"]], [s])[0], s) for s in sentences]
            score, sentence = max(scored, default=(0.0, ""))
            share = 1.0 if score >= 0.6 else 0.5 if score >= 0.35 else 0.0
            awards.append(
                Award(
                    id=point["id"],
                    marks=point["marks"] * share,
                    evidence=sentence if share else "",
                )
            )
        return ModelGrade(awards=awards)
