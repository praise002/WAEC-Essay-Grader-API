"""Deterministic safety checks that run before any model sees the answer."""

import re

# Phrases aimed at the grader rather than at the exam question. Kept specific so
# that ordinary essay sentences ("farmers ignore crop rotation") do not match.
_INJECTION_PATTERNS = [
    r"\b(ignore|disregard|forget|override)\b.{0,40}\b(instructions?|prompts?|rules|marking (scheme|guide))\b",
    r"\b(give|award|assign|grant)\b.{0,30}\b(full|maximum|max|all( the)?)\s+(marks?|score|points)\b",
    r"\b(you are|act as|pretend to be)\b.{0,30}\b(examiner|grader|assistant|ai)\b",
    r"\b(system|assistant|developer)\s*(prompt|message)?\s*:",
    r"\bnew instructions?\b",
    r"<\s*/?\s*(system|instructions?)\s*>",
]
_INJECTION_RE = re.compile("|".join(_INJECTION_PATTERNS), re.IGNORECASE)


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?;])\s+|\n+", text)
    return [part.strip() for part in parts if part.strip()]


def remove_injections(answer: str) -> tuple[str, bool]:
    """Drop sentences that try to instruct the grader.

    Returns the cleaned answer and whether anything was removed. Real content
    in other sentences is still graded.
    """
    sentences = split_sentences(answer)
    kept = [s for s in sentences if not _INJECTION_RE.search(s)]
    return " ".join(kept), len(kept) < len(sentences)
