# Essay grader implementation plan

**Status:** built. Written up after the first working version.

**Goal:** meet `task.md` with code small enough to explain line by line.

**Architecture:** one `grading` domain (router, service, graders) using three `ai`
modules (guardrails, retrieval, LLM client). No database.

**Decisions**

| Decision | Choice | Reason |
|---|---|---|
| Retrieval | Embeddings in memory, keyword fallback | At most 30 points per request |
| Model | `openai/gpt-4.1-mini` via OpenRouter | Low cost; matched all 7 sample marks |
| Score | Computed in code from quoted evidence | The model is not trusted with totals |
| Failure | HTTP 502 | A made-up score is worse than none |

**Order of work:** see `../../tasks.md`.

**Next:** a larger examiner-marked set, threshold tuning, authentication, rate limits.
