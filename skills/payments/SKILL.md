---
name: payments
description: Use for Payment processing, retries and settlement state.
---

# Payment processing, retries and settlement state

Map authorization, capture, settlement, reversal and refund transitions that apply. Identify idempotency scope and the atomic point between provider acknowledgement and local persistence. Keep provider references separate from user-controlled identifiers.

## Verification

Simulate a timeout after provider acceptance, duplicate delivery and out-of-order callbacks. Verify a single durable effect, a consistent response and reconciliation records. Never initiate live charges.
