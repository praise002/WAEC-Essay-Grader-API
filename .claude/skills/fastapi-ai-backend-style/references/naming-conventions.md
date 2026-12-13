# Naming Conventions

## Files

`snake_case`. The module path itself is the namespace — `guardrails/service.py`,
not `guardrail_service.py`.

## Classes

`PascalCase`, shaped `<Feature><Role>`:

- Services: `FooService`, `TenantConfigService`
- Repositories: `FooRepository`, `TenantConfigRepository`
- Context/value objects: `TenantContext`, `RequestContext`
- Result/DTO objects: `<Thing>Result` — `GuardrailResult`, `HallucinationResult`,
  `RAGResult`, `EscalationIntentResult`

## Pydantic schemas

| Purpose | Convention | Example |
|---|---|---|
| Request body | `<Entity><Verb>Request` | `UserRegisterRequest`, `AgentInviteRequest` |
| Response body | `<Entity>Response` | `TenantConfigResponse`, `RegisterResponse` |
| PATCH/partial-update body | `<Entity>Update` | `TenantConfigUpdate` |
| Shared cross-cutting validator base | `<Concern>NormalizedModel` | `EmailNormalizedModel` |

Response models that read from ORM objects set
`model_config = ConfigDict(from_attributes=True)`. Update/patch models set
`model_config = ConfigDict(extra="ignore")`, make every field optional
(`X | None = None`), and are applied with
`data.model_dump(exclude_unset=True)` so unset fields don't overwrite existing
values. Result/DTO schemas used for AI outputs carry a docstring that explains
field *semantics*, not just types — especially anything with disposal/lifetime
rules (e.g. "discarded immediately after use, never persisted").

## Functions

Verb-first `snake_case`: `detect_prompt_injection`, `redact_pii`,
`register_all_error_handlers`. Prompt builders are uniformly prefixed
`build_..._prompt`. Dependency providers are uniformly prefixed `get_<thing>`.

## Private / module-internal helpers

Leading underscore: `_ok`, `_fail`, `_check_tenant_status`.

## Constants

`SCREAMING_SNAKE_CASE`, grouped in `constants.py` per module:
`DEFAULT_TOP_K`, `MIN_MEANINGFUL_CHARS`, `HEARTBEAT_INTERVAL_SECONDS`.

## Enums

`StrEnum` (never plain `Enum` or bare string literals) — `StrEnum` values are
both DB-safe and JSON-safe. `PascalCase` class name, `snake_case` values.
Enums live **only** in `enums.py` and are imported everywhere they're needed —
never redefined inline in a schema or service.

```python
from enum import StrEnum

class UserRole(StrEnum):
    admin = "admin"
    agent = "agent"
    manager = "manager"
```

## Exceptions

`PascalCase`, describing the failure as a noun/adjective phrase — an `Error`
suffix is not required (`TenantNotFound`, `NotFound`, `InsufficientPermission`
are all fine; so is `GuardrailError` when a suffix reads better). Always
subclass a shared base exception carrying class-level `message` and
`error_code` (snake_case), overridable at raise time.

## Dependency providers

`get_<thing>` — `get_foo_service`, `get_session`, `get_current_context`.

## Tests

`test_{function_or_behavior}_{scenario}` — e.g.
`test_register_duplicate_email_raises_error`,
`test_update_config_cannot_overwrite_tenant_id`. The name should make the
*scenario* obvious without opening the test body.

## Import conventions

- Explicit, module-level imports only: `from src.auth import service as
  auth_service`, or `from src.auth.service import AuthService`.
- Never wildcard imports.
- Never relative imports (`.`, `..`) — always the full `src.`-rooted path.
- Never reach past another domain's public surface (its service/repository/
  schemas) into its private helpers.
