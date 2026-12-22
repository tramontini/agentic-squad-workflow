# Modular workflow
## Goal
Separate roles and infrastructure while preserving the squad command, existing TOML config, SQLite queues, Git checks, retries and budgets.
## Scope and requirements
Move responsibilities to src/squad modules for CLI, scheduling, engine, storage, integrations, providers and validation. Extract independent instructions and machine-checked input/output contracts for architect, developer, QA, reviewer, security and coordinator (diagnosis). Support declarative workflows per level including parallel gates, human approval at L3 and configurable provider selection. Prefer stdlib TOML. Preserve legacy shell developer adapter. Use English.
## Acceptance
Existing offline integration tests pass. Add regression tests for invalid outputs, workflow selection, provider isolation and security review. Document extension points.
## Constraints
No external calls, delegation, commits, push or changes outside this repo. Only implement the first extraction step now: move execute, risk, commit_message into dedicated modules under src/squad, retaining all behavior. Leave other steps to the orchestrator.
