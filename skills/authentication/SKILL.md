---
name: authentication
description: Use for Session identity, authentication lifecycle and permission checks.
---

# Session identity, authentication lifecycle and permission checks

Distinguish identity verification from authorization on a resource. Locate the server-side check, session expiry, revocation path and privilege refresh. Keep credentials out of URLs, logs and returned error details.

## Verification

Use synthetic identities for missing, expired, revoked and valid sessions. Verify tenant isolation and unchanged state after denied writes. Check logout and role changes with existing sessions without contacting live accounts.
