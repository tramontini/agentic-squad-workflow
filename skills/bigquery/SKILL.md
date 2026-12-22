---
name: bigquery
description: Use for BigQuery transformations, partitions and analytical correctness.
---

# BigQuery transformations, partitions and analytical correctness

State input and output grain. Check join multiplicity, deduplication keys, late events, partition predicates and timezone boundaries. Avoid scanning unrelated columns or partitions.

## Verification

Reconcile counts and totals against a small fixture with duplicates, nulls and delayed arrivals. Verify an incremental rerun preserves results. Use supplied cost estimates and avoid live billable queries.
