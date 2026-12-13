# Review Checklist (enforce mode)

Use this when auditing existing code against this style, rather than
generating new code. Scan the target files, collect findings, and report them
— don't silently rewrite anything unless the invocation explicitly asked for
a fix pass.

## Output format

Report findings as a table:

| file:line | issue | convention violated | severity | suggested fix |
|---|---|---|---|---|

Severities: `critical` (correctness/security — e.g. tenant isolation, context
persistence), `high` (architecture violation likely to cause real bugs),
`medium` (style/consistency), `low` (nitpick). Sort findings by severity,
highest first.

## Layering violations

- [ ] Router contains business logic, or calls a repository directly.
- [ ] Router constructs-and-returns a model *and* declares a matching
      `response_model` (double validation).
- [ ] Service takes `session`/`redis`/etc. as a constructor arg instead of a
      method parameter.
- [ ] Service calls another service directly (circular-dependency smell).
- [ ] Service raises `HTTPException`, or catches bare `Exception`.
- [ ] Repository calls `.commit()` instead of `.flush()`.
- [ ] Repository imports from a service, router, or another domain's
      repository.
- [ ] Default-arg `Depends(...)` where `Annotated[T, Depends(...)]` (or the
      dependency being wired through `dependencies.py` at all) would be
      expected.

## Naming / import violations

- [ ] Wildcard or relative import.
- [ ] Deep cross-domain import reaching past another domain's service/schemas
      into its private helpers.
- [ ] Enum defined outside `enums.py`, or a plain `Enum`/string literal used
      where `StrEnum` is the convention.
- [ ] Exception classes living in `errors.py` instead of `exceptions.py` (or
      vice versa) — these must stay separate files.

## AI-pipeline violations (highest-value section)

- [ ] **An LLM call is made before guardrails ran, or before PII redaction
      specifically** — check that PII redaction happens before any other
      content-inspecting check.
- [ ] Prompt-injection or harmful-content detection missing entirely, or
      reordered after the PII check.
- [ ] No confidence/retrieval-quality gate before a RAG generation call.
- [ ] No post-generation hallucination/factuality check on a RAG or agentic
      answer.
- [ ] **Any self-check/correction-hint output is written back into
      conversation/context history** rather than used once and discarded.
      This is the single highest-severity finding this checklist can raise —
      flag as `critical` even if nothing else here is `critical`.
- [ ] A quality-tier model is used for a classification/extraction/detection
      task a cheap model could handle.
- [ ] Two independent LLM/analysis calls run sequentially where
      `asyncio.gather` would remove the added latency.
- [ ] A prompt is built with a class or template engine instead of a
      `build_<use_case>_prompt(*, ...) -> str` function.
- [ ] AI-generated content is sent to a customer with no human
      approval/feedback/override-logging step.
- [ ] Model id, base URL, or other provider-specific value is hardcoded in a
      client or service instead of read from config.

## Deterministic-over-AI / over-engineering

- [ ] An LLM call is used for something computable deterministically (pure
      counting, thresholding, weighted scoring).
- [ ] Infrastructure complexity (sharding, per-tenant queues, circuit
      breakers beyond simple retry, multi-region, etc.) added without a
      stated, concrete trigger in a comment or doc.

## Multi-tenancy (only if the project is multi-tenant)

- [ ] `tenant_id` accepted from a client-supplied header, query param, or
      body field instead of derived from verified auth.
- [ ] A custom repository method bypasses `_scoped()`/the tenant-bound base
      and calls `select(Model)` directly.
- [ ] A session-scoped tenant variable is set with plain `SET` instead of
      `SET LOCAL` on a pooled connection.

## Testing gaps

- [ ] Module missing a happy-path or failure-path test.
- [ ] Multi-tenant module missing a tenant-isolation test.
- [ ] Integration test mocks the database instead of using a real one.
- [ ] A test uses monkeypatch on service/repository internals instead of
      `app.dependency_overrides`.

## Reporting guidance

Don't auto-fix everything silently. Surface findings with severity, explain
*why* each one matters (one sentence, tie back to the specific rule above),
and only apply fixes directly if the invocation was an explicit "review and
fix" request rather than a plain "review."
