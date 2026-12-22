---
name: postgresql
description: Use for PostgreSQL schema evolution, transaction semantics and queries.
---

# PostgreSQL schema evolution, transaction semantics and queries

Check nullable keys, unique constraints and conflict targets. Identify lock acquisition order and the transaction boundary. Sequence additive schema changes, compatible readers, backfill and eventual removal.

## Verification

Use disposable fixtures for duplicate inserts, concurrent updates and rollback. Inspect supplied plans for scans or unbounded joins. Estimate lock duration and migration recovery without running writes against shared databases.
