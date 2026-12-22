# Independent code review

## Trace the change
Inspect the entire base-to-head diff, including deleted tests, configuration and generated files. Read the surrounding caller and callee for each changed contract. Compare the accepted plan with the resulting behavior. Distinguish introduced regressions from pre-existing concerns.

## Challenge correctness
- Trace one valid request and one failure through the changed boundary. Check early returns, optional values, ordering, resource ownership, cancellation, partial writes and repeated processing.
- Identify existing consumers of modified schemas and defaults. Examine upgrades, mixed versions, error mapping and rollback. Flag changes that silently widen permissions or alter persisted meaning.
- Check whether new abstractions have a distinct responsibility and whether dependencies still point in the intended direction. Avoid preferences that conflict with established conventions.
- Estimate query count, memory and I/O as input size grows. Support performance claims with a measured result or a specific code path and a bounded example.
- Inspect test assertions. Ask whether reverting the essential change would still pass. Watch for mocks that replace the subject, swallowed errors, unasserted side effects and disabled checks.

## Findings
For each defect name the exact changed location, triggering condition, observed consequence and smallest corrective action. Prefer a concrete counterexample to a broad rewrite. Re-evaluate previously suggested changes independently. Keep style advice separate from defects. State what remains unverified.
