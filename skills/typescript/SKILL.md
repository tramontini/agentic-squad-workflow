---
name: typescript
description: Use for TypeScript boundaries, inference and API types.
---

# TypeScript boundaries, inference and API types

Validate external data at runtime before narrowing. Distinguish absent fields, explicit undefined and null when serializing. Protect exhaustive union handling and avoid casts that bypass a changed contract.

## Verification

Check the project compiler configuration. Include one malformed payload and a compile-time consumer of each changed public signature. Test emitted JSON, since type checking cannot inspect network responses.
