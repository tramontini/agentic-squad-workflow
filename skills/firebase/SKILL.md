---
name: firebase
description: Use for Firebase data rules, clients and environment separation.
---

# Firebase data rules, clients and environment separation

Identify client versus privileged SDK paths. Check project aliases, rules, indexes and emulator routing. Keep tenant and owner constraints consistent across reads, queries and writes.

## Verification

Use isolated emulator fixtures for signed-out, owner and unrelated users. Include updates that change ownership and queries spanning tenants. Flag missing emulator coverage and never deploy during review.
