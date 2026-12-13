---
name: fastapi-ai-backend-style
description: >
  Use when building, scaffolding, extending, or reviewing a Python/FastAPI backend
  for an AI-engineering product — LLM features, chat, RAG, agents, copilots,
  triage/classification pipelines, guardrails, hallucination checks. Encodes one
  developer's personal architecture and style: domain-driven src/<domain>/ layout,
  strict router -> service -> repository layering, mock-first AI development,
  prompt-builder functions, guardrails-before-LLM pipelines, cost-based model
  routing, provider-abstracted LLM clients, deterministic-over-AI bias,
  human-in-the-loop review, and matching testing/error-handling/config conventions.
  Trigger on requests like "new FastAPI domain/module", "add a service/router/
  repository", "scaffold a domain", "write a prompt builder", "wire up
  guardrails", "add an LLM client", "add a hallucination/confidence check",
  "review this code against our conventions", "set up a tenant-scoped
  repository", "structure this AI backend", or any FastAPI + LLM/AI backend code
  review or greenfield build.
---

# FastAPI AI-Backend Style

## When to use this

Applies to any Python/FastAPI backend with an AI/LLM component (chat, RAG,
agents, copilots, triage, classification). Structural/naming/testing rules in
here apply to *any* FastAPI backend, AI-flavored or not — degrade gracefully to
a plain FastAPI style guide when there's no LLM in the picture. Two modes:

- **SCAFFOLD** — building a new domain module or AI-pipeline piece. Use
  `scripts/scaffold_domain.py` + `templates/`.
- **REVIEW** — auditing existing code against these conventions. Use
  `references/review-checklist.md`.

## Core philosophy (non-negotiable)

1. **Domain-driven, one-directional layering.** Organize by bounded context
   (`src/<domain>/`), not by technical layer. `router -> service -> repository`,
   never the reverse, never sideways between services.
2. **Mock-first AI development.** Build the service shell that returns a
   realistic mocked result first; wire the real LLM call in as a separate, later
   step. Say so explicitly in the docstring. Never block feature delivery on
   final prompt-tuning.
3. **Deterministic-over-AI bias.** If something is computable with plain code
   (counting, thresholding, weighted scoring), don't spend an LLM call on it.
   Reserve the model for genuinely fuzzy/semantic judgment.
4. **Guardrails before generation; self-check output is disposable.** Every
   generation call is preceded by deterministic safety checks and (when
   retrieval is involved) a confidence gate, and followed by a factuality check.
   Anything produced by a self-check/correction step is used once and then
   discarded — it must never be persisted into conversation/context history.
5. **Human always overrides the AI.** Nothing AI-generated reaches a customer
   without a human approval/send step, a feedback signal, and logged overrides.

## Decide what you're doing

| You're... | Go to |
|---|---|
| Adding a new domain/feature module | `scripts/scaffold_domain.py` + `templates/domain/` |
| Adding an AI pipeline piece (prompt, guardrail, LLM client, hallucination check) | `templates/ai/` + `references/ai-engineering-patterns.md` |
| Adding tenant-scoped data access | `templates/multi_tenancy/` + `references/multi-tenancy.md` (only if the project is multi-tenant) |
| Reviewing/auditing existing code | `references/review-checklist.md` |

## Domain layout

Each domain gets a consistent file set, used as needed (not every domain needs
every file):

| File | Responsibility |
|---|---|
| `router.py` | HTTP routes. Zero business logic. |
| `service.py` | Business logic. Depends on repositories only. |
| `repository.py` | Data access only. |
| `schemas.py` | Pydantic request/response/update models. |
| `models.py` | ORM models (if the domain owns tables). |
| `dependencies.py` | FastAPI `Depends` provider functions (`get_<thing>`). |
| `mappers.py` | ORM <-> schema conversion helpers. |
| `pipes.py` | Small pure helper functions. |
| `enums.py` | `StrEnum` definitions used across this domain. |
| `config.py` | Domain-scoped settings, only if it has its own env vars. |
| `constants.py` | Magic strings/numbers, `SCREAMING_SNAKE_CASE`. |
| `exceptions.py` | The domain's exception **class hierarchy**. |
| `errors.py` | Error-code mapping + handler **registration** for this domain. |

**Keep `exceptions.py` and `errors.py` separate.** One is the exception class
hierarchy, the other is the code/message mapping consumed by the global
handler registry. Merging them becomes a mess once a project has a dozen
domains. See `references/structure-and-layering.md` for the full rationale and
code examples.

AI pipeline sub-packages (`ai/guardrails/`, `ai/rag/`, `ai/prompts/`, etc.) are
internal library modules, not routed features — they typically need only
`schemas.py`, `service.py`, `constants.py`, `pipes.py`; no `router.py`,
because they're consumed by a domain that owns the actual route.

## Layering contract

- **Router**: zero business logic. Always declares `response_model`. Returns
  the Pydantic model itself — never both construct-and-return a model *and*
  rely on `response_model` to re-validate it (that's double work). Dependencies
  wired via `Annotated[T, Depends(...)]`, not default-arg `Depends()`.
- **Service**: always a class, even for a thin mock shell. Receives
  session/redis/etc as **method parameters**, not constructor args — this
  keeps services stateless and safely reusable/testable. Depends on
  repositories only, never calls another service directly (avoids circular
  deps — if two domains need to coordinate, do it in the router or a
  dedicated orchestration layer). Raises domain exceptions, never
  `HTTPException`, never catches bare `Exception`. Constructor uses an
  optional-default fallback so production and tests both work cleanly:

  ```python
  class FooService:
      def __init__(self, repo: FooRepository | None = None) -> None:
          self.repo = repo or FooRepository()
  ```

- **Repository**: data access only. Calls `.flush()`, not `.commit()` — the
  service (or router, for simple cases) owns the transaction lifecycle.
  `session` is always the last parameter. Never imports from services,
  routers, or another domain's repository.

Full DI/dependency-chaining examples, import rules, and (if using SQLAlchemy)
migration discipline: `references/structure-and-layering.md`.

## Naming quick-reference

| Thing | Convention | Example |
|---|---|---|
| Files | `snake_case`, module path is the namespace | `guardrails/service.py` |
| Classes | `PascalCase`, `<Feature><Role>` | `GuardrailService`, `TenantConfigRepository` |
| Result/DTO objects | `<Thing>Result` | `HallucinationResult`, `RAGResult` |
| Request schemas | `<Entity><Verb>Request` | `UserRegisterRequest` |
| Response schemas | `<Entity>Response` | `TenantConfigResponse` |
| Patch/update schemas | `<Entity>Update` | `TenantConfigUpdate` |
| Functions | verb-first `snake_case` | `detect_prompt_injection` |
| Prompt builders | `build_<use_case>_prompt` | `build_escalation_detection_prompt` |
| Private helpers | `_leading_underscore` | `_check_tenant_status` |
| Constants | `SCREAMING_SNAKE_CASE` in `constants.py` | `DEFAULT_TOP_K` |
| Enums | `StrEnum`, `PascalCase` class / `snake_case` values, only in `enums.py` | `UserRole.admin` |
| Exceptions | `PascalCase`, no forced `Error` suffix, subclass a shared base | `TenantNotFound` |
| Dependency providers | `get_<thing>` | `get_tenant_config_service` |
| Tests | `test_{function}_{scenario}` | `test_register_duplicate_email_raises_error` |

Full exhaustive table + import rules (explicit module imports only, never
wildcard, never relative, never reach into another domain's internals):
`references/naming-conventions.md`.

## AI-engineering pipeline

This is the differentiator — the rules that make this an *AI-engineering*
style guide, not just a FastAPI one.

**Ordered pipeline for anything that calls an LLM to answer/act on user input:**

1. **Guardrails, before any LLM call.** Deterministic checks in a fixed order:
   empty/gibberish -> prompt-injection detection -> **PII redaction** (always
   first among content checks — no detector downstream should ever see raw
   PII) -> harmful-content filtering -> domain-specific checks (e.g. competitor
   mentions). Log prompt-injection attempts with enough context to investigate
   (caller id, timestamp, message hash); alert on them.
2. **Confidence/retrieval-quality gate, before generation.** If retrieval is
   involved (RAG), gate on a similarity/score threshold before spending a
   generation call on a query that has no good grounding.
3. **Generation.**
4. **Hallucination/factuality check, after generation.** A second, cheap LLM
   call with a small closed verdict set (e.g. `clean` / `contradicts_source` /
   `fabricated`). **Any correction hint produced here is used once to fix the
   response and then discarded — never persisted into conversation/context
   history.** Keeping it around causes the model to over-hedge on all
   subsequent turns.
5. **Human approval + feedback + override logging** for anything that reaches
   a customer: a send/approve step, a lightweight feedback signal (thumbs
   up/down or equivalent), and logging when a human overrides the AI's
   decision.

**Model routing:** route cheap, high-volume calls (classification, extraction,
detection, validation) to a fast/cheap model; route quality-critical, final
user-facing generation to a stronger model. Batch multiple cheap decisions into
one call when they share context (e.g. one call doing both keyword extraction
and category classification). Run independent calls **concurrently**
(`asyncio.gather`), never sequentially, when they don't depend on each other's
output.

**Prompts are plain typed functions, not classes or template engines:**

```python
def build_<use_case>_prompt(*, kw1: str, kw2: str) -> str:
    """Return exactly one JSON object, no explanation: {"verdict": ..., ...}"""
    return f"..."
```

One file per prompt-consumer under `ai/prompts/`. Keyword-only args. The
docstring states the *exact* expected model output contract — this is what
makes prompts trivially unit-testable via substring assertions.

**Provider abstraction:** one thin wrapper class per external LLM provider,
config-driven model/provider selection (switching provider or model is a
config change, never a code change), `tenacity` retry with a small fixed
attempt count and exponential backoff around the one network call, frozen
dataclasses for call results/token usage, a small custom exception hierarchy.

Full examples (guardrail pipeline, prompt builder, LLM client, hallucination
check) and the cost/observability logging policy:
`references/ai-engineering-patterns.md`.

## Config, errors, testing

- **Config**: `pydantic-settings`, one `BaseSettings` instance per domain (only
  if it has its own env vars) plus one global `settings` object for
  cross-cutting concerns; instantiate once at module level and import the
  instance. Details: `references/error-handling-and-config.md`.
- **Errors**: shared base exception carrying `message`/`error_code`; each
  domain's `errors.py` registers handlers for its `exceptions.py` classes via a
  shared handler factory; a central registry registers all domain handlers
  then the global fallback **last** (specific beats generic). Standard response
  envelope: `{"status": "success"|"failure", "message": ..., "data": ...,
  "err_code": ...}`. Details: `references/error-handling-and-config.md`.
- **Testing**: `httpx.AsyncClient` + `ASGITransport` (never `TestClient` or
  `async_asgi_testclient`); override dependencies via
  `app.dependency_overrides`, never monkeypatch; **never mock the DB** in
  integration tests — use a real database (e.g. via testcontainers); mock only
  external LLM/third-party calls, with fixture files for canned responses.
  Every module needs a happy-path test and a failure-path test at minimum.
  Details: `references/testing.md`.

## Optional modules

Only pull these in if the target project actually needs them:

- **Multi-tenancy** — `references/multi-tenancy.md` + `templates/multi_tenancy/`.
  Skip entirely for single-tenant projects.
- **SQLAlchemy + Alembic migrations** — migration-discipline subsection of
  `references/structure-and-layering.md`. Skip if the project uses a different
  persistence approach.

## Anti-patterns at a glance

| Don't | Do |
|---|---|
| `requests.get(...)` inside `async def` | Use an async HTTP client (`httpx.AsyncClient`) |
| Service raises `HTTPException` | Service raises a domain exception; a handler maps it |
| `except Exception:` around a whole route body | Catch specific, typed exceptions |
| Default-arg `Depends(...)` | `Annotated[T, Depends(...)]` |
| Session/redis passed into a service's `__init__` | Pass as method parameters |
| Service calls another service directly | Coordinate at the router, or via repositories |
| Prompt built with a class/template engine | `build_<use_case>_prompt(*, ...) -> str` function |
| LLM call before guardrails/PII redaction | Guardrails always run first, PII redaction first among them |
| Correction hint appended back into chat history | Use once, discard immediately |
| Quality model used for a cheap classification task | Route by cost: cheap model for classify/extract/detect |
| Mocking the DB in an integration test | Real DB (testcontainers), mock only external LLM/API calls |
| `tenant_id` read from a header/query param | Always derive tenant from verified auth |

Full anti-pattern table and audit workflow: `references/review-checklist.md`.

## File map

- `references/structure-and-layering.md` — full layering rules, DI examples, import rules, migration discipline.
- `references/naming-conventions.md` — exhaustive naming table + import conventions.
- `references/ai-engineering-patterns.md` — guardrails, prompts, LLM client, hallucination checks, cost/logging policy, deterministic-over-AI examples.
- `references/error-handling-and-config.md` — exception/error split, response envelope, settings patterns.
- `references/testing.md` — fixture conventions, mocking policy, coverage expectations.
- `references/multi-tenancy.md` — tenant-scoped repository pattern (optional module).
- `references/review-checklist.md` — the audit/enforce checklist, findings-report format.
- `templates/domain/*.tmpl` — per-role file skeletons for a new domain.
- `templates/ai/*.tmpl` — prompt builder, LLM client, guardrail pipeline, hallucination check skeletons.
- `templates/multi_tenancy/*.tmpl` — tenant-scoped repository skeleton.
- `templates/tests/*.tmpl` — unit/integration/prompt test skeletons.
- `scripts/scaffold_domain.py` — generates a new domain's file set from the templates.
