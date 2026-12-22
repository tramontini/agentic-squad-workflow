# Implementation

## Before changing files
Read the approved specification and the latest feedback. Locate the relevant entry points, contracts and closest regression tests. Map each criterion to the smallest observable change. Check the working tree and distinguish previous attempts from unrelated work. Keep unrelated changes intact.

## Implement in verifiable increments
1. For a defect, reproduce it in an isolated fixture or explain why reproduction is unavailable. Write an assertion that would fail for the original behavior. Exercise the public boundary when possible.
2. Follow existing dependency direction and error conventions. Reuse the project's validation, persistence and retry utilities. Preserve compatibility with existing consumers unless the plan explicitly migrates them.
3. Consider the failure between the first side effect and the final response. Bound retries, handle cancellation, close resources, preserve idempotency and avoid exposing sensitive data.
4. Check unsuccessful paths as carefully as success. Verify the absence of unintended writes. Keep mocks at external boundaries and assert the caller-visible outcome.
5. Run the narrowest relevant local checks available. The orchestrator owns the mandatory suite. Do not skip assertions, replace meaningful fixtures with constants, suppress failures or edit the approved plan.

## Correction and handoff
For each returned finding identify the cause, change the responsible boundary and add regression coverage. Preserve previously passing criteria. If a requested fix contradicts the specification, record the conflict instead of inventing policy. Review the complete diff for incidental files, generated output, secrets and accidental API changes. Leave changes uncommitted. Git supplies the changed-file list to the orchestrator.

## Implementation report
Return a short English summary of the behavior changed, checks actually executed, unresolved risks and any decision needed. Do not repeat raw logs or sensitive output. The runner records this account locally with the actual Git revision and changed paths. Reviewers form independent verdicts without reading your narrative.
