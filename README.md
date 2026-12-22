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

Review the diff, secrets and destination before running `squad draft 1`. This pushes to origin and opens a draft against the default branch. Every task in the HUMAN state, including L3, requires `--approve FULL_SHA`. Check the remote branch before retrying a failed PR operation. The CLI never merges or deploys.

Worktrees isolate files. Tests and hooks run on the host with your environment. Use trusted repositories and requests, or an isolated machine. Keep secrets out of prompts, logs and memory. The DeepSeek adapter sends context to OpenRouter.

## Architecture

The executable loads [the CLI](src/squad/cli.py) directly from this checkout. Keep the executable, src, agents, skills and workflows together. No package installation or extra runtime dependencies are required.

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

To introduce another read-only reviewer, copy agents/reviewer to a new folder in this checkout, edit instructions.md, retain the compatible contract.toml and add the folder name to parallel_reviews. The registry loads the role without engine changes. Agent inputs must match the declared field names. Review contracts also require structured criteria, findings, limitations and a human-review flag. The developer's file list comes from Git.

The engine fixes the order of planning, development, tests and review. Workflow files cannot remove mandatory reviews or bypass L3 human approval. Up to three reviews run concurrently per job. If the required reviewer set changes or the latest evidence is incomplete, run `squad resume ID` to repeat validation before opening a draft. Changing prompt text alone does not invalidate previous reports.

## Selective context

Each agent gets shared rules, its role instructions and required task inputs. Reviewers also get the [decision protocol](agents/verdicts.md). The [context selector](src/squad/context.py) loads optional guidance from [15 skills](skills) and [role-specific checklists](agents/checklists).

Set `context_chars = 6000` at the top of config.toml to adjust the default allowance per call. Zero disables optional guidance. The limit counts characters of optional content only. It excludes JSON framing, mandatory instructions, test logs, feedback and the specification. It is not a token or billing limit.

1. The selector matches task keywords, root manifests, dependency names and directories named in the request. It does not crawl the entire repository. Include the package path when working in a monorepo.
2. The architect can receive curated memory.md alongside config.toml. That file shares the optional allowance. Explicit topics, role checklists, inferred stack guidance and topic-specific notes then compete for the remaining space in that order. Sections that do not fit are skipped whole.
3. Developer, coordinator, QA and reviewer can read manually curated lessons such as `lessons/payments.md` next to config.toml. Keep these local files short, trusted and free of sensitive data. The CLI never writes lessons automatically.

For example, a payment API request in a Go module selects payment processing, monetary rules and Go guidance for the developer. A React Native app can select Expo and TypeScript from package.json without loading the web React skill. Selection is heuristic. To extend it, add a skills directory entry with SKILL.md, register its keywords and manifest signals in context.py and add a routing test.

## Decision protocol and recovery

The architect supplies risks, verification steps and rollback guidance. A nonempty questions list stops planning before implementation. Record the missing decision in local memory and resume. A blocked diagnosis also stops development. Each implementation with a diff records its revision, paths and adapter summary in a local implementation-N.md file. Treat these reports as private.

Each reviewer receives successful commands and their captured output as T1, T2 and so on, and changed paths as D1, D2 and so on. The first criterion is AC01. See [the verdict contract](agents/verdicts.md) for required fields and severity rules.

| Outcome | Action |
| --- | --- |
| BLOCKED | Restore the missing prerequisite and resume. A blocked review reruns validation on the same commit. |
| REJECTED | Return the observations and findings to development within the attempt limit. |
| APPROVED | Require every review to agree. Human review requests and L3 still require explicit SHA approval. |

P0 and P1 findings prevent approval. An unresolved P2 requires rejection or a documented reason for human acceptance. P3 and NIT are advisory. A blocked criterion takes precedence over automatic retries. The runner validates artifact keys, criterion coverage, verdict consistency and changed paths. It cannot establish that a cited test proves the claim or that a finding points to the correct source line. Inspect material findings before publishing.

Earlier saved plans remain readable. Old boolean verdicts cannot authorize publication. Run `squad resume ID` to regenerate evidence. Changes to test commands, the saved plan or required reviewer set also invalidate evidence. Custom reviewers must adopt the new artifact inputs and output fields from [the reviewer contract](agents/reviewer/contract.toml). Update custom planning or diagnosis contracts to match their bundled counterparts.

## Development

Run `python3 -m unittest -v` in this directory. Tests use temporary repositories and simulated agents offline. Follow [the project conventions](AGENTS.md).
