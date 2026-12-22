---
name: go
description: Use for Go service changes, goroutine lifetimes and error propagation.
---

# Go service changes, goroutine lifetimes and error propagation

Trace context cancellation through every blocking call. Pair each goroutine with an exit condition and decide which producer owns channel closure. Check wrapped errors with errors.Is or errors.As when callers depend on classification.

## Verification

Use table-driven cases for nil versus empty values and partial failures. Exercise cancellation before completion. For shared state, request a targeted race test and verify no goroutine outlives its owner.
