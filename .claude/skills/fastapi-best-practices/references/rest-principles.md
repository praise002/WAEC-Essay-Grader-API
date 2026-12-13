## REST Principles

> Source: general REST API guidance collected alongside the FastAPI best-practices guide — external, copied for reference.


Build maintainable, scalable APIs by following these proven REST guidelines.

### Core REST Patterns

#### 1. **Follow RESTful Principles**
✅ Use resources as nouns, not verbs: `/users`, `/posts`, not `/getUsers`  
✅ Use HTTP verbs for actions: `GET`, `POST`, `PUT`, `DELETE`, `PATCH`  
✅ Stateless endpoints — each request contains all necessary context

#### 2. **Clear, Consistent Naming Conventions**
✅ Use lowercase with hyphens for multi-word endpoints: `/user-profiles`, `/api-keys`  
✅ Use plural nouns for collections: `/users`, not `/user`  
✅ Use singular nouns for single resources: `/users/{id}`, `/posts/{id}/comments/{comment_id}`

#### 3. **Version Your API**
✅ Always include version in URL: `/v1/users`, `/v2/products`  
✅ Maintains backward compatibility during transitions  
✅ Allows deprecation of old versions gracefully

```python
router = APIRouter(prefix="/v1")  # Include in all routers
```

#### 4. **Use Proper HTTP Status Codes**
✅ `200 OK` — Successful GET, PUT, PATCH  
✅ `201 Created` — Successful POST creating a resource  
✅ `204 No Content` — Successful DELETE  
✅ `400 Bad Request` — Client validation errors  
✅ `401 Unauthorized` — Authentication required/failed  
✅ `403 Forbidden` — Authenticated but not authorized  
✅ `404 Not Found` — Resource doesn't exist  
✅ `409 Conflict` — Resource already exists (duplicate)  
✅ `429 Too Many Requests` — Rate limit exceeded  
✅ `500 Internal Server Error` — Server-side error

#### 5. **Implement Pagination for Large Responses**
✅ Always paginate collections to prevent overwhelming clients  
✅ Use `skip` and `limit` or `page` and `page_size` parameters

```python
@router.get("/posts", response_model=list[PostSchema])
async def list_posts(skip: int = 0, limit: int = 10):
    return await service.get_posts(skip=skip, limit=limit)
```

#### 6. **Apply Rate Limiting and Throttling**
✅ Protect endpoints from abuse with slowapi or alternatives  
✅ Different limits for different endpoints (auth stricter than public)  
✅ Return `429 Too Many Requests` with retry info

#### 7. **Secure Your API with Authentication & HTTPS**
✅ Use **JWT tokens** for stateless authentication  
✅ Use **OAuth2** for third-party integrations  
✅ **Always** use HTTPS in production (never HTTP)  
✅ Implement token rotation and refresh strategies

#### 8. **Provide Meaningful Error Messages**
✅ Include error code, description, and context  
❌ Don't expose internal stack traces or database details

```python
{
  "error": {
    "code": "INVALID_EMAIL",
    "message": "Email format is invalid",
    "field": "email"
  }
}
```

#### 9. **Document Your API with OpenAPI/Swagger**
✅ FastAPI automatically generates OpenAPI docs  
✅ Add descriptions and examples to endpoints and schemas  
✅ Keep docs synchronized with actual API

```python
@router.get("/users/{user_id}")
async def get_user(user_id: UUID):
    """Retrieve a specific user by ID."""
    return await db.get_user(user_id)
```

#### 10. **Use Standard Request/Response Formats**
✅ **Always** use JSON for modern APIs  
✅ Consistent response envelope structure  
✅ Predictable field naming conventions

```python
# Consistent response structure
{
  "success": true,
  "data": {...},
  "message": "Resource created successfully"
}
```

#### 11. **Enable CORS for Cross-Domain Requests**
✅ Configure explicitly, don't allow all origins in production  
✅ Specify required methods and headers

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://frontend.example.com"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)
```

#### More principles (from the same notes)

12. **Optimize performance** — caching, compression.
13. **Implement logging and monitoring.**
14. **Validate all incoming data.**
15. **Ensure backward compatibility or versioning.**
16. **Follow security best practices** — input sanitization, HTTPS.
17. **Use query parameters for filtering, sorting, and pagination** — `/products?category=electronics&sort=price&limit=10`.
18. **Organize URLs hierarchically** — `/projects/123/tasks` (tasks belonging to project 123).
19. **Use plural nouns for collections** — `/books`, `/books/123`.
20. **Use nouns for resources, not verbs.**
