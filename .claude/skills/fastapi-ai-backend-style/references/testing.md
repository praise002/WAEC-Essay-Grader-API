# Testing Conventions

## Layout

```
tests/unit/<domain>/test_<thing>.py
tests/integration/<domain>/test_<thing>.py
```

Group related concerns into one test file when they're small/related (e.g.
several mock AI shells tested together in `test_mock_shells.py`, all prompt
builders together in `test_prompts.py`) rather than forcing a strict 1:1
file-per-module mapping.

## HTTP client

Always `httpx.AsyncClient` + `ASGITransport`:

```python
import httpx

async def test_get_config(app):
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/config")
    assert response.status_code == 200
```

Never `TestClient` (sync) or `async_asgi_testclient`.

## Dependency overrides, not monkeypatch

```python
app.dependency_overrides[get_foo_service] = lambda: FakeFooService()
```

Never monkeypatch a service/repository's internals directly — override the
FastAPI dependency instead, so the override is scoped to the test and torn
down automatically.

## Never mock the database in integration tests

Use a real database (e.g. via testcontainers spinning up real
Postgres/Redis) for anything DB-touching. A mocked DB can pass while a real
migration or constraint would fail — that gap is exactly what integration
tests exist to catch.

```python
@pytest.mark.asyncio
async def test_get_config_auto_creates_default(db_session):
    service = FooConfigService()
    result = await service.get_config(tenant_id=1, session=db_session)
    assert result.tenant_id == 1
```

## Mock only external LLM/third-party calls

Mock the LLM client (or any external API) at the boundary, with fixture files
holding canned responses for realistic AI outputs:

```python
@pytest.fixture
def mock_llm_client(monkeypatch):
    client = MagicMock(spec=LLMClient)
    client.chat = AsyncMock(return_value=ModelCallResult(text="...", usage=..., model="..."))
    return client
```

`spec=` keeps the mock honest to the real interface — a call to a method that
doesn't exist on the real class fails loudly instead of silently.

## Pure functions need no fixtures

```python
def test_redact_pii_masks_card_number():
    assert redact_pii("card 4111111111111111") == "card [REDACTED]"
```

## Assertion style

Plain `assert` statements, several per test when checking multiple facets of
one result object. No custom assertion helpers/matchers needed at this scale.

## Test docstrings — explain *why*, not what

Use a docstring when the test guards a specific regression or non-obvious
invariant:

```python
async def test_update_config_cannot_overwrite_tenant_id(db_session):
    """The repo pops tenant_id from update data — a malicious update must
    not move the config to another tenant."""
    ...
```

## Coverage expectations

Every module needs, at minimum:

- A happy-path test.
- A failure-path test.
- A tenant-isolation test, if the project is multi-tenant (see
  `multi-tenancy.md`).
