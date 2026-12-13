from src.ai.llm import LLMClient
from src.ai.retrieval import Retriever
from src.config import settings
from src.grading.graders import LLMGrader, MockGrader
from src.grading.service import GradingService


def get_grading_service() -> GradingService:
    """Real models when an API key is set, offline mock otherwise."""
    if not settings.llm_api_key:
        return GradingService(Retriever(settings), MockGrader())
    client = LLMClient(settings)
    return GradingService(Retriever(settings, client), LLMGrader(client))
