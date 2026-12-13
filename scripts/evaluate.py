"""Compare the grader with hand-marked answers: python -m scripts.evaluate"""

import asyncio
import json
from pathlib import Path

from src.grading.dependencies import get_grading_service
from src.grading.schemas import GradeRequest


async def main() -> None:
    data = json.loads(Path("scripts/gold.json").read_text())
    service = get_grading_service()
    errors = []
    for case in data["cases"]:
        result = await service.grade(GradeRequest(
            question=data["question"],
            marking_scheme=data["marking_scheme"],
            student_answer=case["answer"],
        ))
        errors.append(abs(result.score - case["expected"]))
        print(f"{case['name']:<22} expected {case['expected']:g}  got {result.score:g}")
    print(f"\ngrader={service.grader.name}")
    print(f"mean absolute error: {sum(errors) / len(errors):.2f} marks")
    print(f"exact agreement:     {errors.count(0)}/{len(errors)}")


if __name__ == "__main__":
    asyncio.run(main())
