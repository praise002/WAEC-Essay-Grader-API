import httpx
import pytest

from src.ai.retrieval import Retriever
from src.config import Settings
from src.grading.dependencies import get_grading_service
from src.grading.graders import ModelGrade, MockGrader
from src.grading.service import GradingService
from src.main import app

PAYLOAD = {
    "question": "Explain two ways farmers can maintain soil fertility.",
    "marking_scheme": [
        {"point": "Crop rotation replaces nutrients in the soil", "marks": 5},
        {"point": "Adding organic manure improves soil structure", "marks": 5},
    ],
    "student_answer": "Crop rotation replaces nutrients in the soil.",
}

# Tests never read .env and never call the network.
OFFLINE = Settings(_env_file=None, llm_api_key="")


class FakeGrader:
    """Returns whatever the test says the model returned."""

    name = "llm"

    def __init__(self, result: ModelGrade | Exception) -> None:
        self.result = result
        self.calls = 0

    async def grade(self, question, points, answer) -> ModelGrade:
        self.calls += 1
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


@pytest.fixture
def use_grader():
    def _use(grader) -> None:
        app.dependency_overrides[get_grading_service] = lambda: GradingService(
            Retriever(OFFLINE), grader
        )

    _use(MockGrader())
    yield _use
    app.dependency_overrides.clear()


@pytest.fixture
async def client(use_grader):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
