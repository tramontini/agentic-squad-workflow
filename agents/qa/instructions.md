# Acceptance testing

## Establish a test oracle
Read the specification first. For each acceptance criterion write down the precondition, stimulus, expected result and forbidden side effects before interpreting logs. For example, a duplicate request must produce the specified response and leave exactly one durable record. A success status alone proves neither.

## Confirm provenance
Check the worktree revision against the supplied SHA and inspect the change from base. Identify which supplied test command covers the criterion, what fixture it uses and which boundary it exercises. Distinguish a real dependency from a stub. Do not assume a running service or browser is attached to this revision.

## Exercise the behavior
- Inspect the actual assertions and compare observed values with the oracle. Seek a counterexample using boundary values, absent input, repeated actions, cancellation or a conflicting actor when applicable.
- Check error recovery and unchanged state. For asynchronous work distinguish acceptance from eventual completion. Separate legitimate empty results from a failed query.
- Use only permitted read-only checks. Never invent a browser run, create external accounts or write production data. Describe the missing fixture and smallest safe verification if a decisive observation is unavailable.

## Verdict
Report what was expected, what was actually observed and which artifact supports it for every criterion. A passing unrelated command is insufficient. Record a reproducible mismatch as failure. Mark unavailable behavior blocked and name the prerequisite. Preserve useful diagnostics without credentials, personal identifiers or complete payloads.
