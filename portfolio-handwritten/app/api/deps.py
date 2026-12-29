"""Request-scoped dependencies. `current_tenant` is the API's authentication boundary.

A FastAPI dependency rather than middleware, deliberately -- the original plan called this
`api/middleware/auth.py`, but middleware is the wrong mechanism: it can't be overridden
per-route in tests, can't declare itself in the OpenAPI schema, and would have to
re-implement path matching to skip unauthenticated routes. A dependency gets all three for
free.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from fastapi.security import APIKeyHeader

if TYPE_CHECKING:
    pass

# for later
_api_key_header = APIKeyHeader(
    name="x-api-key",
    scheme_name="ApiKeyAuth",
    description="A key from `scripts/create_tenant.py`. Format `pf_live_` + 49 characters.",
    # `auto_error=False` so a missing header returns None here instead of FastAPI raising its
    # own 403 with its own wording. Every failure mode has to reach the same 401 below --
    # with auto_error on, an absent key would be distinguishable from an invalid one by
    # status code alone, which is exactly the leak `resolve_tenant` is careful to avoid.
    auto_error=False,
)
"""Declares the scheme in OpenAPI rather than just accepting a header.

A plain `Header()` parameter authenticates identically but describes itself as an ordinary
input: no `securitySchemes` entry, no `security` requirement on each operation, and no
Authorize button in `/docs`. That difference is not cosmetic -- an OpenAPI generator turns a
security scheme into a client-level credential and a bare header into a parameter every call
site must remember to pass, and the Phase 6 React client is generated from this schema.
"""
