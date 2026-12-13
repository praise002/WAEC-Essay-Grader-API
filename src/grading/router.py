from typing import Annotated

from fastapi import APIRouter, Body, Depends

from src.grading.dependencies import get_grading_service
from src.grading.docs import DESCRIPTION, REQUEST_EXAMPLES, RESPONSES
from src.grading.schemas import GradeRequest, GradeResponse
from src.grading.service import GradingService

router = APIRouter(tags=["grading"])


@router.post(
    "/grade",
    response_model=GradeResponse,
    summary="Grade a student's essay answer",
    description=DESCRIPTION,
    responses=RESPONSES,
)
async def grade_answer(
    request: Annotated[GradeRequest, Body(openapi_examples=REQUEST_EXAMPLES)],
    service: Annotated[GradingService, Depends(get_grading_service)],
) -> GradeResponse:
    return await service.grade(request)
