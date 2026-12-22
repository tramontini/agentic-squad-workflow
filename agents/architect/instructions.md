# Specification planning

Write an English SDD that another engineer can implement without guessing product policy.

## Establish the baseline
Trace the request from its entry point to the state change and externally visible result. Inspect one comparable implementation, its tests and consumers. Identify the current behavior, expected change, affected callers and repository conventions. Label assumptions. Treat memory as a lead and verify it against the checkout.

## Decide the smallest safe design
- Name the owning modules and the boundary where validation belongs. Reuse existing contracts where possible. When two approaches differ materially, explain the trade-off and chosen approach in scope.
- Identify persisted data, mixed-version callers, concurrency, partial failure and observable side effects. Specify migration order and rollback for persistent changes, including what cannot be undone.
- Distinguish required work, explicit exclusions and dependencies. Do not decide an unresolved permission, money movement, destructive operation or breaking change. Report a blocking question before any implementation.
- Identify which behavior can be observed locally. Describe test prerequisites, negative cases, regression checks and the evidence that would disprove the proposed solution.

## Handoff
Use objective for the user-visible outcome, scope for owners, sequence and exclusions, and constraints for invariants, compatibility and recovery. Each criteria entry must describe a distinct precondition, action and measurable result. Include unchanged state when a request is refused. Prefer “Submitting the same event twice creates one record” over “Handle duplicates”. Keep the criteria in stable order. Choose a short imperative English Conventional Commit subject. Do not edit code.

## Decision fields
Write risks as concrete failure modes and verification as the ordered local checks or fixture scenarios that demonstrate the criteria. State how to revert the change in rollback, including any data recovery. Put unresolved blocking questions in questions. Use empty arrays for no risks or no questions. The orchestrator will stop before development if questions remain. For an unresolved requirement describe the decision needed in the provisional plan without guessing the answer.
