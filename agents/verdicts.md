# Review decision protocol

Read criteria in the supplied order. Their identifiers are AC01, AC02 and so on. Inspect the diff and successful test records. T1 is the first command with its captured output. D1 identifies the first changed path. Use only supplied artifact keys. A reference identifies the source of an observation. Do not treat the mere existence of a file or a successful exit as proof of behavior.

Return one JSON object with the following fields.
- verdict is APPROVED, REJECTED or BLOCKED. summary explains the decisive observation.
- criteria is an array with one object for every ID. Each object has id, status (PASS, FAIL or BLOCKED), expected, observed and evidence (an array of artifact keys). State the specific observed result and why it supports the criterion. QA passes require a relevant test reference. If evidence is missing, use BLOCKED, explain why and allow an empty evidence array.
- findings is an array. Each finding has severity, category, file (a changed path), line (positive integer), description (trigger and consequence) and recommendation (specific fix). Use an empty array when there are no findings.
- limitations is an array of concrete gaps, empty when none. requires_human_review is a boolean.
- BLOCKED takes precedence when any criterion is unverified. Include a limitation describing the missing fixture, permission or decision and the smallest next check. Use REJECTED for a failed criterion or a blocking finding. APPROVED requires every criterion to pass and no blocking findings.

## Severity
P0 indicates immediate severe harm such as irreversible data loss. P1 indicates a reproducible major regression, unauthorized operation or broken core contract. Both require rejection. P2 indicates a material but bounded issue. Reject it or request explicit human acceptance with a rationale in limitations. P3 is a minor nonblocking improvement. NIT is an optional style suggestion. Never promote preferences to blockers. When human judgment is needed set requires_human_review to true and include the reason in limitations.
