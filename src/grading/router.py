from typing import Annotated

from fastapi import APIRouter, Depends

from src.grading.dependencies import get_grading_service
from src.grading.schemas import GradeRequest, GradeResponse
from src.grading.service import GradingService

router = APIRouter(tags=["grading"])


@router.post("/grade", response_model=GradeResponse)
async def grade_answer(
    request: GradeRequest,
    service: Annotated[GradingService, Depends(get_grading_service)],
) -> GradeResponse:
    return await service.grade(request)
