# Multi-Tenancy (optional module)

Skip this file entirely if the project is single-tenant. Only pull it in when
the target project actually serves multiple isolated customers/tenants from
one deployment.

## Defense in depth: two independent layers

1. **App-level scoping** — every tenant-scoped repository binds `tenant_id`
   once, at construction, and every query goes through that binding. No
   service or router ever calls `select(Model)` directly on a tenant-owned
   table.
2. **Database-level backstop** (e.g. Postgres Row-Level Security) — enforced
   independently of the app code, so a bug in layer 1 doesn't silently leak
   data across tenants.

Treat these as two independent bouncers, not one check done twice: a bug that
defeats one should still be caught by the other.

## `TenantScopedRepository`

```python
from typing import Generic, TypeVar

ModelT = TypeVar("ModelT")

class TenantScopedRepository(Generic[ModelT]):
    def __init__(self, tenant_id: int) -> None:
        self.tenant_id = tenant_id

    def _scoped(self, session: AsyncSession):
        """Every custom query method starts from here — never raw select(Model)."""
        return select(self.model).where(self.model.tenant_id == self.tenant_id)

    async def delete(self, obj: ModelT, session: AsyncSession) -> None:
        if obj.tenant_id != self.tenant_id:
            raise InsufficientPermission("Cannot delete another tenant's resource")
        await session.delete(obj)
        await session.flush()
```

Binding `tenant_id` once at construction (rather than passing it per call)
makes it structurally impossible to forget the filter on any individual
query — every method built on `_scoped()` inherits it.

## Lightweight context vs. full row

Resolve a small, frozen dataclass for the common case (~95% of endpoints);
reach for the full ORM row only when an endpoint genuinely needs heavy fields
(billing, settings pages):

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class TenantContext:
    id: int
    uuid: str
    status: str  # active | suspended | cancelled — deliberately minimal
```

```python
# 95% of endpoints
async def get_config(ctx: TenantContext = Depends(get_current_tenant)): ...

# only when you need the full row
async def get_billing(tenant = Depends(get_current_tenant_row)): ...
```

## Session-scoped variables on pooled connections

If using `SET`-based session variables for RLS, always use `SET LOCAL`
(scoped to the current transaction), never plain `SET` (persists for the life
of the pooled connection and can leak into the *next* request that happens to
reuse it):

```python
await session.execute(text("SET LOCAL app.tenant_id = :tid"), {"tid": tenant_id})
```

## Never trust the client for tenant identity

Never accept `tenant_id` from a header, query param, or request body. Always
derive it from verified auth (JWT claim, validated API key lookup). If you
find yourself writing `tenant_id: str = Query(...)` on a tenant-scoped route,
stop — that's a security bug, not a convenience.

## Auto-provisioning

Tenant-scoped config/settings rows can be auto-created lazily on first access
rather than requiring an explicit provisioning step:

```python
async def get_config(self, tenant_id: int, session: AsyncSession) -> FooResponse:
    config = await self.repo.get_by_tenant_id(tenant_id, session)
    if config is None:
        config = await self.repo.create(FooConfig(tenant_id=tenant_id), session)
        await session.commit()
    return FooResponse.model_validate(config)
```

## Testing

Every multi-tenant module needs a tenant-isolation test in addition to
happy/failure paths — create data under tenant A, verify tenant B's
context/repository cannot see or mutate it.
