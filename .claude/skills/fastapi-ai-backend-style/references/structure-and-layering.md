# Structure & Layering

## Per-file responsibility (full table)

| File | Responsibility | Notes |
|---|---|---|
| `router.py` | HTTP routes only | No business logic. Always `response_model`, `summary`, `description`, `responses=`. |
| `service.py` | Business logic | Always a class. Depends on repositories only. |
| `repository.py` | Data access only | No business logic. `.flush()` not `.commit()`. |
| `schemas.py` | Pydantic I/O models | Request/Response/Update naming (see naming-conventions.md). |
| `models.py` | ORM models | Only if the domain owns tables. |
| `dependencies.py` | `Depends` providers | One `get_<thing>()` per service/repo. |
| `mappers.py` | ORM <-> schema conversion | Called in the router, just before return. Guard nullable relationships explicitly (`x.y if x.y is not None else default`). |
| `pipes.py` | Small pure functions | No DB, no I/O. Trivially unit-testable without fixtures. |
| `enums.py` | `StrEnum` definitions | Nowhere else. Reused by models/schemas/services. |
| `config.py` | Domain-scoped settings | Only if the domain has its own env vars. |
| `constants.py` | Magic strings/numbers | `SCREAMING_SNAKE_CASE`, grouped by concern. |
| `exceptions.py` | Exception class hierarchy | Subclasses of a shared base exception. |
| `errors.py` | Error-code/handler registration | Consumes `exceptions.py`, registers FastAPI handlers. |
| `tasks.py` | Background/async jobs | Only if the domain has work that shouldn't block a request. |

**AI pipeline sub-packages are the exception.** Internal library modules like
`ai/guardrails/`, `ai/rag/`, `ai/escalation/` are consumed by a domain that owns
the actual route (e.g. `chat/`) — they don't get their own `router.py`,
`dependencies.py`, `exceptions.py`, or `errors.py`. They typically need only
`schemas.py`, `service.py`, and (if there's data/config to name or pure helper
functions) `constants.py`/`pipes.py`.

## Why `exceptions.py` and `errors.py` stay separate

`exceptions.py` is the **exception class hierarchy** — what gets raised.
`errors.py` is the **error-code/message mapping and handler registration** —
how a raised exception becomes an HTTP response. Merging them is tempting at 2
domains and a genuine mess at 12+: you end up with handler-registration logic
interleaved with exception class definitions, making it hard to see either
concern clearly. Keep them separate from the first domain onward.

```python
# exceptions.py
class FooError(AppError):
    """Base for this domain's exceptions."""

class FooNotFound(FooError):
    message = "Foo not found"
    error_code = "foo_not_found"


# errors.py
from fastapi import FastAPI
from src.core.errors import create_exception_handler
from src.foo.exceptions import FooNotFound

def register_foo_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(FooNotFound, create_exception_handler(status_code=404))
```

## Layering contract — do / don't

**Router**

```python
# DO
@router.get("/config", response_model=FooResponse)
async def get_config(
    ctx: Context = Depends(get_current_context),
    service: FooService = Depends(get_foo_service),
) -> FooResponse:
    return await service.get_config(ctx.id)

# DON'T — business logic in the router, no response_model, double validation
@router.get("/config")
async def get_config(ctx=Depends(get_current_context)):
    row = await db.execute(select(Foo).where(Foo.id == ctx.id))  # reaching past the service
    return FooResponse.model_validate(row)  # AND declaring response_model elsewhere = double work
```

**Service**

```python
# DO — stateless, method-param session, repo-only deps, domain exceptions
class FooService:
    def __init__(self, repo: FooRepository | None = None) -> None:
        self.repo = repo or FooRepository()

    async def get_config(self, foo_id: int, session: AsyncSession) -> FooResponse:
        row = await self.repo.get_by_id(foo_id, session)
        if row is None:
            raise FooNotFound()
        return FooResponse.model_validate(row)

# DON'T
class FooService:
    def __init__(self, session: AsyncSession):   # session baked into the service = not reusable/testable
        self.session = session

    async def get_config(self, foo_id: int):
        try:
            ...
        except Exception:        # swallows real bugs, hides root cause
            raise HTTPException(500, "error")  # HTTP concern leaking into the service layer

    async def get_config_and_notify(self, foo_id: int):
        await BarService().notify(foo_id)  # service calling another service directly
```

**Repository**

```python
# DO
class FooRepository:
    async def get_by_id(self, foo_id: int, session: AsyncSession) -> Foo | None:
        return await session.get(Foo, foo_id)

    async def update(self, obj: Foo, data: dict, session: AsyncSession) -> Foo:
        for k, v in data.items():
            setattr(obj, k, v)
        await session.flush()   # not .commit() — the caller owns the transaction
        return obj

# DON'T
class FooRepository:
    async def update(self, obj: Foo, data: dict, session: AsyncSession) -> Foo:
        for k, v in data.items():
            setattr(obj, k, v)
        await session.commit()   # commits a transaction the repository doesn't own
        from src.foo.service import FooService  # repository importing a service = layering violation
        return obj
```

## Dependency injection

Use `Annotated[T, Depends(...)]`, not default-arg `Depends()`:

```python
# DO
async def get_config(
    service: Annotated[FooService, Depends(get_foo_service)],
) -> FooResponse: ...

# also fine, and what most of this codebase actually uses (equivalent, slightly older style)
async def get_config(
    service: FooService = Depends(get_foo_service),
) -> FooResponse: ...
```

Either form is acceptable — the important part is that the provider function
lives in `dependencies.py`, returns a **fresh instance** each call (services
are stateless, this is cheap), and dependencies that need to validate
something (e.g. resolve + authorize a tenant) do so as part of the dependency,
not as a second step in the router body:

```python
# dependencies.py
def get_foo_service() -> FooService:
    return FooService(repo=FooRepository())

async def get_current_context(
    token: str = Depends(oauth2_scheme),
) -> Context:
    # validates AND resolves in one step — a bad/expired token raises here,
    # the router body never has to check
    ...
```

Prefer `async def` dependencies. Reuse the same path-variable name across
routes when you want FastAPI to cache/share a dependency's resolution within
one request.

## Import rules

- Always explicit, module-level imports: `from src.foo import service as
  foo_service`, or `from src.foo.service import FooService`.
- Never wildcard imports (`from src.foo import *`).
- Never relative imports (`from ..foo import x`, `from .service import y`).
- Never reach into another domain's internals past its public surface — import
  `FooService`/`FooRepository`/schemas, not helpers buried inside `pipes.py`
  unless that domain intends `pipes.py` to be shared.

## Migrations (only if using SQLAlchemy + Alembic)

- One migration per PR.
- Always manually review the autogenerated diff — Alembic's rename detection
  can misfire as an inferred column drop; check for this specifically before
  merging.
- Migrations are append-only once merged: never edit a merged migration, write
  a new one instead.
- No destructive column drops without a rename-and-deprecate strategy spread
  across two migrations.
- Test both `alembic upgrade head` and `alembic downgrade -1` before opening
  the PR.
- Use descriptive slug filenames — never accept an auto hash-only name.
- If two migration heads appear, use `alembic merge`, never hand-edit
  `down_revision`.
