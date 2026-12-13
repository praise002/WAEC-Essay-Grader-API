# Error Handling & Config

## Exception hierarchy

Shared base exception carrying class-level `message` and `error_code`,
overridable at raise time:

```python
# src/core/exceptions.py
class AppError(Exception):
    message: str = "An error occurred"
    error_code: str = "internal_error"

    def __init__(self, message: str | None = None) -> None:
        super().__init__(message or self.message)
        if message:
            self.message = message


# src/core/errors.py
from fastapi import Request
from fastapi.responses import JSONResponse

def create_exception_handler(status_code: int):
    async def handler(request: Request, exc: AppError):
        return JSONResponse(
            status_code=status_code,
            content={"status": "failure", "message": exc.message, "err_code": exc.error_code},
        )
    return handler
```

Each domain's `errors.py` registers its own exceptions against this factory;
a central registry wires every domain in, then registers the global
fallback handlers **last** — so specific handlers take precedence over the
generic catch-all:

```python
# src/core/error_registry.py
def register_all_error_handlers(app: FastAPI) -> None:
    register_auth_error_handlers(app)
    register_foo_error_handlers(app)
    # ...
    register_global_error_handlers(app)  # always last
```

Global handlers should cover at minimum: request validation errors (a custom
shape, not FastAPI's default), and a catch-all `Exception` handler that logs
via structured logging and returns a generic 500 — this is the *only* place a
bare `Exception` should be caught.

## Response envelope

Consistent everywhere, success and failure alike:

```json
{"status": "success", "message": "...", "data": {...}}
{"status": "failure", "message": "...", "err_code": "tenant_not_found"}
```

## Config

`pydantic-settings`, one global `Settings` instance for cross-cutting concerns
(DB, cache, AI provider keys, CORS, rate limits), plus one `<domain>_settings`
per domain that has its own env vars — never one giant monolithic settings
class:

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    ...

settings = Settings()  # instantiate once, import the instance everywhere
```

Useful validation patterns:

- `BeforeValidator` for CSV-style env vars (`"a,b,c"` -> `["a", "b", "c"]`).
- `AliasChoices` to accept an alternate env var name
  (`AliasChoices("LLM_API_KEY", "OPENROUTER_API_KEY")`).
- `@computed_field` for values derived from other settings.
- `@model_validator(mode="after")` for cross-field derivation (e.g. assembling
  a DB URL from parts) and for secret-strength enforcement — **raise** in
  production if a secret is left at its default value, only **warn** locally.

Group settings fields under section-comment headers (`# App`, `# Database`,
`# AI providers`, `# Rate limiting`, ...) and mirror the same section
structure in `.env.example`, with inline guidance comments on
security-sensitive fields.
