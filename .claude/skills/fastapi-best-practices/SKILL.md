---
name: fastapi-best-practices
description: >
  External community FastAPI best practices — zhanymkanov's FastAPI Best Practices guide and its
  agent companion, Kludex's FastAPI Tips, and general REST API principles — packaged as a reference.
  Use when writing or reviewing FastAPI code for general correctness and performance: async vs sync
  routes and blocking the event loop, threadpool limits, Pydantic v2 usage, dependency validation and
  chaining, BackgroundTasks vs task queues, SQLAlchemy 2.0 async, DB and index naming, Alembic,
  async test clients, API docs, middleware, WebSockets, REST naming and status codes. The developer's
  own fastapi-coding-style skill overrides this one wherever they conflict.
---

# FastAPI Best Practices (external)

Community guidance, not the developer's own style. Sources:

- [zhanymkanov/fastapi-best-practices](https://github.com/zhanymkanov/fastapi-best-practices) — the main guide and its AI-agent companion.
- [Kludex/fastapi-tips](https://github.com/Kludex/fastapi-tips) — performance and runtime tips from a Starlette/FastAPI maintainer.
- General REST principles collected with them.

## Precedence

1. The project's own `CLAUDE.md` / conventions docs.
2. The **`fastapi-coding-style`** skill (the developer's actual style).
3. This skill.

Use this skill for what the style skill doesn't cover (event-loop safety, threadpool behavior, Pydantic v2 details, WebSockets, middleware performance, DB naming) and as a review checklist for general FastAPI mistakes. When they conflict, follow the style skill and don't flag the developer's convention as a violation.

### Known conflicts — follow the right column

| Topic | This guide says | Developer's style (wins) |
|---|---|---|
| `Depends` form | `Annotated[T, Depends(...)]` everywhere; default-arg is "legacy" | Both accepted: default-arg `x: T = Depends(f)` or `Annotated` — consistent within a file. Don't flag default-arg as a violation |
| `response_model` + returning a model | Don't do both (model built twice) | Always declare `response_model` **and** return the envelope model — explicit docs win over the double construction cost |
| Exceptions in routes | Catch the specific error, raise `HTTPException` | Raise domain exceptions (`message` + `error_code`); registered handlers map them to status codes. Never `HTTPException` in services |
| Helpers file | `utils.py` | `pipes.py` for pure helpers |
| Error/response body | `{"error": {"code", "message", "field"}}`, `{"success": true, "data", ...}` | `{"status": "success"\|"failure", "message", "data"/"err_code"}` |
| Validation status | `400 Bad Request` | `422` with flattened `errors: [{field, message}]` |
| Pagination | `skip` / `limit` or `page` / `page_size` | `limit` / `offset` with `meta: {total, limit, offset}` |
| Startup objects | Lifespan state (`yield {"client": ...}`), not `app.state` | `app.state` set in `lifespan` (existing code); lifespan state acceptable in new standalone code |
| Docs in production | Hide `/docs` outside local/staging | Docs served under `settings.API_V1_STR`; hide only if the brief requires it |
| Async test marker | `pytest.mark.anyio` | pytest-asyncio with `asyncio_mode = "auto"` |
| Settings env prefix | `env_prefix="AUTH_"` per domain config | Plain `UPPER_CASE` names, one `settings` instance per domain, no prefix |
| Mocking | Never monkeypatch; `dependency_overrides` only | `dependency_overrides` for FastAPI deps; monkeypatch acceptable for module-level getters (e.g. `get_llm`) |

## Rules worth applying everywhere

**Event loop**
- Never block inside `async def`: no `requests`, `time.sleep`, sync file I/O, or sync DB drivers. Use `httpx.AsyncClient`, `asyncio.sleep`, async drivers.
- If a sync library is unavoidable: `await run_in_threadpool(fn, *args)`.
- Sync routes and **sync dependencies** run in a threadpool of 40 threads by default. Prefer `async def` dependencies, even trivial ones; raise the limit in `lifespan` only with a reason.
- CPU-bound work (>~50 ms) goes to a worker process (Celery/Arq/RQ), not a thread.
- Find blocking code with `PYTHONASYNCIODEBUG=1` (warns on tasks over 100 ms).

**Pydantic v2**
- Validate with built-ins: `Field(min_length, max_length, pattern, ge)`, `EmailStr`, `AnyUrl`, `StrEnum`.
- Never `Field(ge=18, default=None)`: pick required or `int | None = Field(default=None, ge=18)`.
- No `json_encoders` (deprecated): use `@field_serializer` or `Annotated[T, PlainSerializer(...)]`.
- A `ValueError` raised in a request-body validator becomes a 422 the client sees — write the message for the client.

**Dependencies**
- Use dependencies to **validate** against the DB (`valid_post_id` loads, 404s, returns the object), then chain them (`valid_owned_post` depends on `valid_post_id` + `parse_jwt_data`).
- Dependencies are cached per request: decompose freely.
- Reuse path-variable names across routes (`profile_id`) so dependencies can be shared.

**Background work**
- `BackgroundTasks` only for short (<1 s), in-process, losable work. Anything you'd page on goes to a real queue with retries.

**Database**
- SQLAlchemy 2.0 async (`AsyncSession`, `async_sessionmaker(expire_on_commit=False)`, `pool_pre_ping=True`); not `encode/databases`.
- Tables `lower_snake`, singular, module-prefixed groups (`payment_account`); `_at` for datetimes, `_date` for dates; same FK name everywhere.
- Explicit index naming convention on `MetaData` (see `references/agents.md`).
- SQL-first: joins, aggregation, and JSON shaping in Postgres; Pydantic validates the result.
- Alembic: async template, static and reversible migrations, `file_template = %%(year)d-%%(month).2d-%%(day).2d_%%(slug)s`.

**Runtime and libraries**
- Install `uvloop` + `httptools` in production (`uvloop; sys_platform != 'win32'`).
- Prefer pure ASGI middleware over `BaseHTTPMiddleware` / `@app.middleware("http")` on hot paths.
- WebSockets: `async for data in websocket.iter_text()` instead of `while True` (handles disconnect).
- `PyJWT`, not `python-jose`. `httpx.AsyncClient` + `ASGITransport` for tests, not `TestClient` or `async_asgi_testclient`; `asgi-lifespan`'s `LifespanManager` when tests need lifespan.
- ruff for lint and format.

**REST**
- Plural nouns for collections, kebab-case multi-word paths, hierarchy for ownership (`/projects/123/tasks`), versioned prefix, query params for filter/sort/paginate.
- Status codes: 200 read/update, 201 create, 204 delete, 401 unauthenticated, 403 forbidden, 404 missing, 409 duplicate/conflict, 429 rate limited, 500 server error (validation: see conflicts table).
- Rate-limit stricter on auth endpoints; explicit CORS origins in production; HTTPS only; never expose stack traces.

## Review checklist

Use the anti-pattern table in `references/agents.md` (blocking calls in async routes, `python-jose`, `json_encoders`, contradictory `Field`, broad `except Exception`, `BackgroundTasks` for critical work, sync ORM in async code, deep cross-domain imports, mocked DB in integration tests). Skip the rows the conflicts table above overrides.

## References

- `references/agents.md` — terse agent version: version matrix, Do/Don't blocks, anti-patterns, quick reference.
- `references/best-practices-guide.md` — the full guide with explanations and examples.
- `references/fastapi-tips.md` — Kludex's tips (uvloop, threadpool, WebSockets, AsyncClient, lifespan state, asyncio debug, ASGI middleware, threaded dependencies, anyio).
- `references/rest-principles.md` — REST naming, versioning, status codes, pagination, rate limiting, errors, CORS.

Not included: the source file's "Claude Prompts" section (general prompt templates, not FastAPI guidance; the planning skills cover that workflow).
