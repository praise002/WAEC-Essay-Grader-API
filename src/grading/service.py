"""Grading pipeline: guardrails -> retrieval -> grading -> verification."""

import logging
import math
import re

from src.ai.guardrails import remove_injections
from src.ai.retrieval import Retriever, content_words
from src.grading.graders import Grader, ModelGrade
from src.grading.schemas import AwardedPoint, GradeRequest, GradeResponse, MarkingPoint

logger = logging.getLogger(__name__)

OFF_TOPIC_FEEDBACK = (
    "Your answer does not appear to address this question. "
    "Read the question again and answer it directly."
)


def _normalise(text: str) -> str:
    return " " + " ".join(re.findall(r"[a-z0-9]+", text.lower())) + " "


def is_quote_from(evidence: str, answer: str) -> bool:
    """True if the evidence really appears in the answer (ignoring case/punctuation)."""
    return bool(content_words(evidence)) and _normalise(evidence) in _normalise(answer)


def verify_awards(
    grade: ModelGrade, points: dict[str, MarkingPoint], answer: str
) -> tuple[list[AwardedPoint], bool]:
    """Keep only awards that the code can justify.

    Unknown or repeated ids and quotes that are not in the answer are rejected;
    marks are limited to the point's value. Returns the accepted awards and
    whether anything the model claimed had to be changed.
    """
    accepted: dict[str, AwardedPoint] = {}
    corrected = False
    for award in grade.awards:
        point = points.get(award.id)
        if point is None or award.id in accepted:
            corrected = True
            continue
        if award.marks <= 0:
            continue
        if not is_quote_from(award.evidence, answer):
            corrected = True
            continue
        marks = min(award.marks, point.marks)
        if marks < point.marks:
            marks = math.floor(marks * 2) / 2  # round partial marks down to 0.5
        corrected = corrected or marks != award.marks
        if marks > 0:
            accepted[award.id] = AwardedPoint(
                id=award.id,
                point=point.point,
                marks_awarded=marks,
                max_marks=point.marks,
                evidence=award.evidence,
            )
    return list(accepted.values()), corrected


def build_feedback(
    score: float, max_score: float, awarded: list[AwardedPoint],
    points: dict[str, MarkingPoint], model_feedback: str,
) -> str:
    """Lead with the verified score; list what is missing in code."""
    full = {a.id for a in awarded if a.marks_awarded == a.max_marks}
    missing = [p.point.rstrip(".") for key, p in points.items() if key not in full]
    parts = [f"You scored {score:g} out of {max_score:g}."]
    if model_feedback:
        parts.append(model_feedback)
    if missing:
        parts.append("To earn more marks, cover: " + "; ".join(missing) + ".")
    return " ".join(parts)


class GradingService:
    def __init__(self, retriever: Retriever, grader: Grader) -> None:
        self.retriever = retriever
        self.grader = grader

    async def grade(self, request: GradeRequest) -> GradeResponse:
        points = {f"P{i}": p for i, p in enumerate(request.marking_scheme, start=1)}
        max_score = sum(p.marks for p in points.values())

        answer, injected = remove_injections(request.student_answer)
        flags = []
        if injected:
            flags.append("prompt_injection_detected")
            logger.warning("Prompt injection removed from a student answer")

        def nothing_to_grade(flag: str, feedback: str) -> GradeResponse:
            return GradeResponse(
                score=0, max_score=max_score, feedback=feedback,
                points_awarded=[], flags=[*flags, flag], grader="none",
            )

        if not content_words(answer):
            return nothing_to_grade("empty_answer", "No answer to the question was found.")

        keys = list(points)
        relevant = await self.retriever.find_relevant(
            [p.point for p in points.values()], answer
        )
        if not relevant:
            return nothing_to_grade("off_topic", OFF_TOPIC_FEEDBACK)

        candidates = [
            {"id": keys[i], "point": points[keys[i]].point, "marks": points[keys[i]].marks}
            for i in relevant
        ]
        grade = await self.grader.grade(request.question, candidates, answer)

        # Only retrieved points may be awarded.
        allowed = {c["id"]: points[c["id"]] for c in candidates}
        awarded, corrected = verify_awards(grade, allowed, answer)
        score = sum(a.marks_awarded for a in awarded)  # never taken from the model

        if corrected:
            flags.append("model_output_corrected")
        # Model prose may contradict a corrected or manipulated result, so drop it.
        model_feedback = "" if corrected or injected else grade.feedback
        return GradeResponse(
            score=score,
            max_score=max_score,
            feedback=build_feedback(score, max_score, awarded, points, model_feedback),
            points_awarded=awarded,
            flags=flags,
            grader=self.grader.name,
        )
