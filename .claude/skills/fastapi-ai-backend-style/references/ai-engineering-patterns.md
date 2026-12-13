# AI-Engineering Patterns

The most distinctive part of this style. These are hard-won rules, not
arbitrary preferences — several exist because a specific failure mode was
observed once and then guarded against permanently.

## Mock-first AI development

Build the service shell first, with a realistic **mocked** result, and wire
the real LLM call in later as an isolated step. State this explicitly in the
docstring so it's clear the shell is intentional, not forgotten:

```python
class EscalationService:
    """Detects whether a conversation needs human escalation.

    Month 1: returns a mocked result so downstream code (routing, ticket
    creation) can be built and tested against a stable contract.
    Month 2: real wiring — replace the body with an LLMClient call using
    build_escalation_detection_prompt().
    """

    async def detect_intent(self, message: str) -> EscalationIntentResult:
        return EscalationIntentResult(escalate=False, confidence=0.0, reason=None)
```

This lets dependent code (routing, persistence, UI) get built and tested
against a stable contract without waiting on prompt-tuning, and it makes the
staged rollout visible in the code itself rather than only in a roadmap doc.

## Deterministic-over-AI bias

Don't spend an LLM call on something plain code can compute. Classic example:
let the model extract/classify (fuzzy, semantic), then resolve ties or scoring
deterministically:

```python
# Model does the fuzzy part: extract keywords, meaning-based intent
keywords = await llm.extract_keywords(message)

# Plain code does the deterministic part: weighted scoring, tie-breaking
WEIGHTS = {"critical": 3, "high": 2, "medium": 1, "low": 0}
priority = max(bucket_matches, key=lambda b: WEIGHTS[b] * bucket_matches[b])
```

If you find yourself asking the model "which of these four buckets, weighted
by these rules" — that's arithmetic, not judgment. Do it in Python.

## Guardrails pipeline

Deterministic checks, in a fixed order, always before any LLM call:

```python
async def run_guardrails(text: str) -> GuardrailResult:
    if is_empty_or_gibberish(text):
        return GuardrailResult(passed=False, failed_check="empty_or_gibberish")

    if detect_prompt_injection(text):
        log_injection_attempt(text)  # caller id, timestamp, message hash
        return GuardrailResult(passed=False, failed_check="prompt_injection")

    # PII redaction runs before any other content check — no downstream
    # detector should ever see a raw card number, phone number, or address.
    text = redact_pii(text)

    if detect_harmful_content(text):
        return GuardrailResult(passed=False, failed_check="harmful_content")

    return GuardrailResult(passed=True, failed_check=None, redacted_text=text)
```

Order matters: empty/gibberish first (cheapest check, filters most junk),
injection detection next, **PII redaction always before harmful-content or any
other check that inspects content**, then domain-specific checks last.

## Confidence gate + hallucination check — two distinct, sequential gates

```
retrieve -> [confidence gate] -> generate -> [hallucination check] -> respond
```

The confidence gate runs on the *retrieval*, before spending a generation
call: if nothing retrieved clears a similarity/score threshold, skip
generation and fall back (e.g. escalate, or answer "I don't have enough
information"). The hallucination check runs *after* generation, as a second,
cheap LLM call, checking the generated answer against the retrieved sources
with a small closed verdict set:

```python
async def check_hallucination(answer: str, sources: list[str]) -> HallucinationResult:
    """Second, cheap-model call. verdict is one of:
    - "clean": answer is fully supported by sources
    - "contradicts_source": answer conflicts with retrieved content
    - "fabricated": answer includes claims with no support in sources

    correction_hint (if verdict != "clean") is used ONCE to patch the response
    and then discarded immediately — never persisted into conversation
    context. Keeping it around causes the model to hedge on all subsequent
    turns, roughly doubling the hedge rate observed in later responses.
    """
    ...
```

```python
# DO
result = await check_hallucination(answer, sources)
if result.verdict != "clean":
    answer = apply_correction(answer, result.correction_hint)
# result.correction_hint goes out of scope here — never written to history

# DON'T
conversation_history.append({"role": "system", "content": result.correction_hint})
# now every subsequent call in this conversation sees the correction hint too
```

## Model routing

- **Cheap/fast model**: classification, extraction, validation, detection —
  anything high-volume and not the final user-facing text. Batch multiple
  cheap decisions into a single call when they share context (e.g. one call
  that both extracts keywords *and* picks a category).
- **Quality model**: final generation that a customer will read — RAG
  answers, summaries, drafts.
- **Concurrency**: run independent calls with `asyncio.gather`, never
  sequentially, when neither depends on the other's output (e.g. escalation
  detection and query rewriting can run in parallel).

```python
escalation_result, rewritten_query = await asyncio.gather(
    detect_escalation_intent(message),
    rewrite_query(message),
)
```

## Prompts are functions, not classes or templates

```python
def build_hallucination_check_prompt(*, answer: str, sources: list[str]) -> str:
    """Return exactly one JSON object, no explanation:
    {"verdict": "clean"|"contradicts_source"|"fabricated", "correction_hint": str|null}
    """
    joined_sources = "\n".join(f"- {s}" for s in sources)
    return (
        f"Answer to check:\n{answer}\n\n"
        f"Sources:\n{joined_sources}\n\n"
        "Judge whether the answer is fully supported by the sources."
    )
```

Rules: keyword-only args (`*`), one file per prompt-consumer under
`ai/prompts/` (e.g. `chat.py`, `triage.py`, `escalation.py`), the docstring
states the *exact* output contract the model must follow. This makes prompts
unit-testable with plain substring assertions — no mocking an LLM required to
test that the prompt asks for the right shape of output.

## Provider abstraction

One thin wrapper class per external LLM provider. Switching model or provider
should be a config change, never a code change:

```python
from dataclasses import dataclass
import tenacity

class LLMClientError(Exception):
    pass

class LLMNotConfigured(LLMClientError):
    pass

@dataclass(frozen=True)
class TokenUsage:
    prompt_tokens: int
    completion_tokens: int

@dataclass(frozen=True)
class ModelCallResult:
    text: str
    usage: TokenUsage
    model: str

MAX_ATTEMPTS = 3
INITIAL_BACKOFF_SECONDS = 1

class LLMClient:
    """Provider-agnostic wrapper. Pointing at a different provider or model
    is a config change (model id / base url in settings), never a code change.
    """

    def __init__(self, model: str, base_url: str, api_key: str) -> None:
        if not api_key:
            raise LLMNotConfigured("LLM API key missing")
        self._model = model
        self._client = ...  # e.g. an OpenAI-compatible async client

    @tenacity.retry(
        stop=tenacity.stop_after_attempt(MAX_ATTEMPTS),
        wait=tenacity.wait_exponential(multiplier=INITIAL_BACKOFF_SECONDS),
    )
    async def chat(self, prompt: str) -> ModelCallResult:
        """
        Args:
            prompt: the fully-built prompt string.
        Raises:
            LLMClientError: on exhausted retries or a non-retryable failure.
        """
        ...
```

Model IDs and base URLs are **config values**, never hardcoded string
literals inside the client or the prompt-consuming service.

## Cost & observability logging

- Log token usage and estimated cost per call, tagged with a correlation id
  (and a tenant/caller id if multi-tenant), for internal aggregation —
  never surface raw cost figures to end users.
- Structured logging (e.g. `structlog`) with an explicit level policy:
  - `DEBUG` — pipeline internals, dev-only.
  - `INFO` — every request.
  - `WARNING` — corrections applied, low-confidence retrievals, escalations.
  - `ERROR` — hard failures (API/DB down, guardrail trips worth investigating).

## Human-in-the-loop

Anything AI-generated that reaches a customer needs: a human approval/send
step (don't auto-send AI output), a lightweight feedback signal on the output
(thumbs up/down or equivalent), and a rule that a human can always override the
AI's decision — log every override so patterns can be reviewed later.

## Avoid over-engineering

Defer infrastructure complexity (sharding, multi-region, circuit breakers
beyond simple retry, per-tenant queues, etc.) until there's a concrete reason
to add it. State the trigger explicitly in a comment or doc rather than
silently gold-plating: `# revisit if p95 latency > 2s at current volume`,
not just "someday we might need this."
