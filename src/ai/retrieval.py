"""Find the marking points that are relevant to a student's answer.

Each marking point is compared with every sentence of the answer (and with the
whole answer, for ideas spread over two sentences); the best match is its score.
A marking scheme has at most 30 points, so an in-memory comparison is enough and
a vector database would add nothing.
"""

import logging
import math
import re

from src.ai.guardrails import split_sentences
from src.ai.llm import LLMClient, LLMError
from src.config import Settings

logger = logging.getLogger(__name__)

_STOPWORDS = frozenset(
    "a an and are as at be been but by can for from has have in into is it its "
    "of on or so that the their them they this to was were which will with".split()
)


def content_words(text: str) -> set[str]:
    """Lower-cased words without stopwords, cut to 6 letters as a crude stemmer."""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {word[:6] for word in words if word not in _STOPWORDS}


def lexical_scores(points: list[str], chunks: list[str]) -> list[float]:
    """Share of each point's words found in its best-matching chunk."""
    chunk_words = [content_words(chunk) for chunk in chunks]
    scores = []
    for point in points:
        words = content_words(point)
        best = max((len(words & other) for other in chunk_words), default=0)
        scores.append(best / len(words) if words else 0.0)
    return scores


def cosine(a: list[float], b: list[float]) -> float:
    norm = math.hypot(*a) * math.hypot(*b)
    return sum(x * y for x, y in zip(a, b)) / norm if norm else 0.0


class Retriever:
    def __init__(self, config: Settings, client: LLMClient | None = None) -> None:
        self.config = config
        self.client = client  # None means offline: lexical matching only

    async def find_relevant(self, points: list[str], answer: str) -> list[int]:
        """Return the indexes of the points that the answer appears to address."""
        sentences = split_sentences(answer)
        if not sentences:
            return []
        chunks = sentences + [answer] if len(sentences) > 1 else sentences

        if self.client:
            try:
                vectors = await self.client.embed(points + chunks)
                point_vectors, chunk_vectors = vectors[: len(points)], vectors[len(points) :]
                return [
                    index
                    for index, vector in enumerate(point_vectors)
                    if max(cosine(vector, c) for c in chunk_vectors)
                    >= self.config.embedding_threshold
                ]
            except LLMError as error:
                # Keyword matching could drop a correct paraphrase and score it 0,
                # so let the grader judge every point instead.
                logger.warning("Embeddings unavailable, keeping all points: %s", error)
                return list(range(len(points)))

        return [
            index
            for index, score in enumerate(lexical_scores(points, chunks))
            if score >= self.config.lexical_threshold
        ]
