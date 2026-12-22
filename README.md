# agentic-squad-workflow

Turn a task description or GitHub issue into a tested Git branch. The CLI runs locally and keeps each task in a separate worktree.

## Quick start

Use macOS or Linux with Python 3.12, Git, an authenticated Codex CLI configured for GPT, and a DeepSeek adapter with a funded OpenRouter key. GitHub CLI is required only for issues and draft pull requests.

Add the directory containing `squad` to your PATH. From a trusted repository with a configured Git identity and at least one commit, run `squad init`. Open the configuration file printed by the command. Set at least one test command and check the developer script path. For example:

```toml
tests = [["python3", "-m", "unittest", "discover"]]
developer = ["sh", "/absolute/path/to/implement.sh"]
```

The default script path is specific to the original local installation. Supply your own adapter if needed. It receives a request file path as its final argument, runs in the task worktree and must leave changes uncommitted. Set OPENROUTER_API_KEY in the environment. Make dependencies available in a fresh worktree.

```sh
squad run "Add a status filter to the orders endpoint"
squad run --issue 128 --enqueue
squad start --parallel 2
squad status
squad resume 2
```

Each task starts at the local HEAD captured when queued. Uncommitted changes stay in the original checkout. Parallelism applies per process. A task lock prevents duplicate execution. Branches remain separate.

## Review and recovery

GPT writes a specification with testable criteria. DeepSeek implements it. The CLI commits all non-ignored changes, runs the configured tests and verifies the commit and working tree. The planner proposes an English Conventional Commit such as `feat: add order filtering`. Invalid subjects fall back to `chore:`. Retries use `fix:`.

| Level | Checks after tests |
| --- | --- |
| L0 | No additional checks |
| L1 | Code review |
| L2 | Parallel QA and review in separate read-only sessions on the same worktree |
| L3 | L2 checks plus independent security review and human approval before publishing a draft |

Risk classification uses keywords and defaults to L2. Use `--level 3` for sensitive changes. Detected L3 tasks cannot be downgraded. Use `--enqueue` to inspect the level before running. Each reviewer must supply one evidence entry per criterion. The CLI checks the structure and verdict. Humans should verify the evidence.

Rejected work returns to the developer with feedback. GPT diagnoses the third attempt and implements from the fourth onward. Resolve operational errors before running `squad resume ID`. Validation resumes from recorded commits. Inspect interrupted writes manually. The CLI retains worktrees and blocks unexpected changes.

## Data and publication

The Git common directory contains `squad/config.toml`, `squad/queue.db`, optional curated guidance in `squad/memory.md`, and one folder per task with source, specification and reports. Keep this data private. Cost estimates reserve a fixed amount per call, including failures. Adjust sample prices and timeouts in seconds. Estimates cannot cap provider charges.

Review the diff, secrets and destination before running `squad draft 1`. This pushes to origin and opens a draft against the default branch. L3 also requires `--approve FULL_SHA`. Check the remote branch before retrying a failed PR operation. The CLI never merges or deploys.

Worktrees isolate files. Tests and hooks run on the host with your environment. Use trusted repositories and requests, or an isolated machine. Keep secrets out of prompts, logs and memory. The DeepSeek adapter sends context to OpenRouter.

## Architecture

The executable loads [the CLI](src/squad/cli.py) directly from this checkout. Keep the executable, src, agents and workflows together. No package installation or extra runtime dependencies are required.

| Directory | Responsibility |
| --- | --- |
| [agents](agents) | Role instructions and TOML input/output contracts |
| [workflows](workflows) | Participants, parallel reviews, escalation attempts and approval policy by level |
| [orchestrator](src/squad/orchestrator) | Task lifecycle, locks, scheduling, risk, budget and policy checks |
| [providers](src/squad/providers) | Codex CLI and DeepSeek script adapters, model routing and permissions |
| [storage](src/squad/storage) | SQLite task updates and legacy specification loading |
| [integrations](src/squad/integrations) | Process execution, worktrees, commits and GitHub operations |
| [validation](src/squad/validation) | Contract primitives, parallel review and evidence tied to a commit |

The architect writes the plan. The developer changes files. Only the developer and its escalated replacement can request a writable Codex sandbox. The coordinator diagnoses repeated failures. QA evaluates behavior, the reviewer examines code, and security checks risk. The optional documenter reviews documentation accuracy. All reviewers use separate read-only sessions against the same worktree. They receive the specification, commit range and truncated test logs. Do not print secrets in test output.

### Configure a repository

Existing configuration and queued tasks remain usable. Append these optional tables to the local config.toml to use Codex for development or select a specific installed Codex model per role. Omit the developer override to keep the existing DeepSeek script.

```toml
[providers]
developer = "codex"

[models]
# reviewer = "your-codex-model-id"
# escalation = "your-codex-model-id"
```

Only the developer supports the DeepSeek adapter. It receives a request file and uses the model configured in the script. Other roles use Codex. Budget calculations use gpt_usd for Codex calls and deepseek_usd for the script, including parallel reviews.

### Customize reviews

Copy a workflow file into the workflows directory next to the local config.toml, keeping its filename. Local overrides replace the corresponding file. For example, add documentation review to standard.toml by setting:

```toml
parallel_reviews = ["qa", "reviewer", "documenter"]
```

To introduce another read-only reviewer, copy agents/reviewer to a new folder in this checkout, edit instructions.md, retain the compatible contract.toml and add the folder name to parallel_reviews. The registry loads the role without engine changes. Agent inputs must match the declared field names. Output checks enforce nonempty strings, string lists and booleans. The developer's file list comes from Git.

The engine fixes the order of planning, development, tests and review. Workflow files cannot remove mandatory reviews or bypass L3 human approval. Up to three reviews run concurrently per job. If the required reviewer set changes or the latest evidence is incomplete, run `squad resume ID` to repeat validation before opening a draft. Changing prompt text alone does not invalidate previous reports.

## Development

Run `python3 -m unittest -v` in this directory. Tests use temporary repositories and simulated agents offline. Follow [the project conventions](AGENTS.md).
