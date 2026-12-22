# Local agent workflow

## Goal
Build a Python 3.12 standard-library CLI that coordinates agents in external Git repositories.

## Requirements
- Initialize local configuration and a SQLite queue under the Git directory. Accept a task description or GitHub issue number. Support parallel workers, exclusive task locks, status, recovery, timeouts and estimated budgets.
- Start from the queued commit in a dedicated branch and worktree. Preserve the original checkout.
- Ask GPT to plan a structured specification in read-only mode. Pass its path to the configured DeepSeek script in the worktree. Prevent recursive delegation.
- Classify risk from L0 to L3. Run configured tests at every level. Add review at L1, parallel QA and review at L2, and human approval at L3. Bind evidence to the tested commit.
- Limit retries, pass feedback to the developer and escalate to GPT. Create draft pull requests only on explicit request.

## Acceptance
Use temporary Git repositories and fake agents to verify successful runs, rejection, recovery and isolation. Document limitations.

## Constraints
Keep tests offline. Never merge, deploy or copy credentials.
