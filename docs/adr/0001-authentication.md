# 1. Server-side sessions for authentication

**Status:** accepted, December 2026. Not implemented yet.

## Context

Scolia's client is a browser app. Accounts must be easy to sign out everywhere, and a script injection must not be able to steal a login.

## Decision

- Sessions live on the server. The browser holds only an opaque random ID in a `Secure`, `HttpOnly`, `SameSite=Lax` cookie, and the database stores a hash of that ID.
- Every request that changes state carries a CSRF token.
- Sessions rotate on login and privilege changes, and are revoked on logout and password reset.
- Passwords are hashed with Argon2id.
- The frontend and API share a parent domain.

## Consequences

- Any session can be revoked immediately, unlike a self-contained JWT.
- Each signed-in request costs a session lookup.
- Local development proxies `/api` through Vite so cookies stay same-origin.

See sections 7 and 9 of [ARCHITECTURE.md](../ARCHITECTURE.md).
