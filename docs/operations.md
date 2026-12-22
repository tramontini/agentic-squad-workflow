# Operator guide

[Quick start](../README.md) · [Configuration template](../examples/config.toml)

Each task starts at the local HEAD captured when queued. Uncommitted changes stay in the original checkout. Parallelism applies per process. A task lock prevents duplicate execution. Branches remain separate.

## Review and recovery

The architect writes a specification with testable criteria. The developer implements it. The CLI commits all non-ignored changes, runs the configured tests and verifies the commit and working tree. The planner proposes an English Conventional Commit such as `feat: add order filtering`. Invalid subjects fall back to `chore:`. Retries use `fix:`.

| Level | Checks after tests |
| --- | --- |
| L0 | No additional checks |
| L1 | Code review |
| L2 | Parallel QA and review in separate read-only sessions on the same worktree |
| L3 | L2 checks plus independent security review and human approval before publishing a draft |

Risk classification uses keywords and defaults to L2. Use `--level 3` for sensitive changes. Detected L3 tasks cannot be downgraded. Use `--enqueue` to inspect the level before running. Each reviewer must supply one evidence entry per criterion. The CLI checks the structure and verdict. Humans should verify the evidence.

Rejected work returns to the developer with feedback. By default, the coordinator diagnoses the third attempt and the escalation route handles development from the fourth onward. Resolve operational errors before running `squad resume ID`. Validation resumes from recorded commits. Inspect interrupted writes manually. The CLI retains worktrees and blocks unexpected changes.

## Data and publication

The Git common directory contains `squad/config.toml`, `squad/queue.db`, optional curated guidance in `squad/memory.md`, and one folder per task with source, specification and reports. Keep this data private. Cost estimates reserve a fixed amount per call, including failures. Adjust sample prices and timeouts in seconds. Estimates cannot cap provider charges.

Review the diff, secrets and destination before running `squad draft 1`. This pushes to origin and opens a draft against the default branch. Every task in the HUMAN state, including L3, requires `--approve FULL_SHA`. Check the remote branch before retrying a failed PR operation. The CLI never merges or deploys.

Worktrees isolate files. Tests and hooks run on the host with your environment. Use trusted repositories and requests, or an isolated machine. Keep secrets out of prompts, logs and memory. External providers receive task context. Check your adapter and data policies before running a task.

## Architecture

The executable loads [the CLI](../src/squad/cli.py) directly from this checkout. Keep the executable, examples, src, agents, skills and workflows together. No package installation or extra runtime dependencies are required.

| Directory | Responsibility |
| --- | --- |
| [agents](../agents) | Role instructions and TOML input/output contracts |
| [workflows](../workflows) | Participants, parallel reviews, escalation attempts and approval policy by level |
| [orchestrator](../src/squad/orchestrator) | Task lifecycle, locks, scheduling, risk, budget and policy checks |
| [providers](../src/squad/providers) | Codex CLI, stdin commands and file-based adapters, model routing and permissions |
| [storage](../src/squad/storage) | SQLite task updates and legacy specification loading |
| [integrations](../src/squad/integrations) | Process execution, worktrees, commits and GitHub operations |
| [validation](../src/squad/validation) | Contract primitives, parallel review and evidence tied to a commit |

The architect writes the plan. The developer changes files. Only the developer and its escalated replacement can request a writable Codex sandbox. The coordinator diagnoses repeated failures. QA evaluates behavior, the reviewer examines code, and security checks risk. The optional documenter reviews documentation accuracy. All reviewers use separate read-only sessions against the same worktree. They receive the specification, commit range and truncated test logs. Do not print secrets in test output.

### Configure a repository

The default uses Codex CLI in every role. Edit the local config.toml printed by `squad init`. Re-running init preserves existing settings. Edit the existing TOML tables in place. Keep top-level options above the first table. Set branch_prefix before starting work and keep it stable while tasks exist.

#### Other tools

Use a trusted wrapper with separate read and write commands. These names illustrate a wrapper you supply. See [the offline adapter](../examples/demo.py) for a complete example.

```toml
read_command = ["team-agent", "--read-only"]
write_command = ["team-agent", "--workspace-write"]

[providers]
default = "command"
```

The runner appends the role as the final argument, sends a UTF-8 prompt on stdin and runs in the worktree. Read roles return the JSON requested by the prompt on stdout. Write roles edit the files and print a short summary. Return a nonzero exit status on failure. Commands receive no shell expansion. Use absolute paths for adapters outside the worktree.

The adapter must enforce isolation. The runner selects write_command only for developer and escalation. A missing read_command blocks the role. Custom commands run with the host user's privileges. Keep credentials in the provider's environment or keychain.

#### Mixed providers

To keep a developer script alongside Codex, set the following keys. The developer script receives an absolute request file path as its last argument. It should leave changes uncommitted. Other roles, including escalation, use the default provider.

```toml
developer = ["sh", "/absolute/path/to/implement.sh"]

[providers]
default = "codex"
developer = "script"

[models]
# reviewer = "installed-codex-model"
```

Model overrides apply to Codex only. Existing configurations without a default provider retain their configured developer script. The legacy deepseek selector and gpt_usd and deepseek_usd price keys remain supported. For new configurations set codex_usd, script_usd and command_usd as needed. Values are per-invocation estimates. The offline demo uses sample costs without calling a paid service.

#### Project policy

Use an array such as `critical_terms = ["inventory transfer", "admin export"]` to add case-insensitive L3 triggers. Built-in critical checks still apply. Use `disabled_skills = ["payments", "financial-operations"]` to exclude optional guidance. This does not change risk levels.

For a team-specific skill, put a Markdown file at `skills/inventory/SKILL.md` beside the local config.toml. Register literal trigger terms in a new table.

```toml
[project_skills]
inventory = ["warehouse", "stock level"]
```

Matching uses complete terms. Local guidance takes priority over bundled skills within the optional allowance. Use a unique lowercase name and a real file. For a shared fork, document the team's preferred settings in examples/config.toml. Existing users must opt into updated settings locally.

### Customize reviews

Copy a workflow file into the workflows directory next to the local config.toml, keeping its filename. Local overrides replace the corresponding file. For example, add documentation review to standard.toml by setting:

```toml
parallel_reviews = ["qa", "reviewer", "documenter"]
```

To introduce another read-only reviewer, copy agents/reviewer to a new folder in this checkout, edit instructions.md, retain the compatible contract.toml and add the folder name to parallel_reviews. The registry loads the role without engine changes. Agent inputs must match the declared field names. Review contracts also require structured criteria, findings, limitations and a human-review flag. The developer's file list comes from Git.

The engine fixes the order of planning, development, tests and review. Workflow files cannot remove mandatory reviews or bypass L3 human approval. Up to three reviews run concurrently per job. If the required reviewer set changes or the latest evidence is incomplete, run `squad resume ID` to repeat validation before opening a draft. Changing prompt text alone does not invalidate previous reports.

## Selective context

Each agent gets shared rules, its role instructions and required task inputs. Reviewers also get the [decision protocol](../agents/verdicts.md). The [context selector](../src/squad/context.py) loads optional guidance from [15 skills](../skills) and [role-specific checklists](../agents/checklists).

Set `context_chars = 6000` at the top of config.toml to adjust the default allowance per call. Zero disables optional guidance. The limit counts characters of optional content only. It excludes JSON framing, mandatory instructions, test logs, feedback and the specification. It is not a token or billing limit.

1. The selector matches task keywords, root manifests, dependency names and directories named in the request. It does not crawl the entire repository. Include the package path when working in a monorepo.
2. The architect can receive curated memory.md alongside config.toml. That file shares the optional allowance. Explicit topics, role checklists, inferred stack guidance and topic-specific notes then compete for the remaining space in that order. Sections that do not fit are skipped whole.
3. Developer, coordinator, QA and reviewer can read manually curated lessons such as `lessons/payments.md` next to config.toml. Keep these local files short, trusted and free of sensitive data. The CLI never writes lessons automatically.

For example, a payment API request in a Go module selects payment processing, monetary rules and Go guidance for the developer. A React Native app can select Expo and TypeScript from package.json without loading the web React skill. Selection is heuristic. To extend it, add a skills directory entry with SKILL.md, register its keywords and manifest signals in context.py and add a routing test.

## Decision protocol and recovery

The architect supplies risks, verification steps and rollback guidance. A nonempty questions list stops planning before implementation. Record the missing decision in local memory and resume. A blocked diagnosis also stops development. Each implementation with a diff records its revision, paths and adapter summary in a local implementation-N.md file. Treat these reports as private.

Each reviewer receives successful commands and their captured output as T1, T2 and so on, and changed paths as D1, D2 and so on. The first criterion is AC01. See [the verdict contract](../agents/verdicts.md) for required fields and severity rules.

| Outcome | Action |
| --- | --- |
| BLOCKED | Restore the missing prerequisite and resume. A blocked review reruns validation on the same commit. |
| REJECTED | Return the observations and findings to development within the attempt limit. |
| APPROVED | Require every review to agree. Human review requests and L3 still require explicit SHA approval. |

P0 and P1 findings prevent approval. An unresolved P2 requires rejection or a documented reason for human acceptance. P3 and NIT are advisory. A blocked criterion takes precedence over automatic retries. The runner validates artifact keys, criterion coverage, verdict consistency and changed paths. It cannot establish that a cited test proves the claim or that a finding points to the correct source line. Inspect material findings before publishing.

Earlier saved plans remain readable. Old boolean verdicts cannot authorize publication. Run `squad resume ID` to regenerate evidence. Changes to test commands, the saved plan or required reviewer set also invalidate evidence. Custom reviewers must adopt the new artifact inputs and output fields from [the reviewer contract](../agents/reviewer/contract.toml). Update custom planning or diagnosis contracts to match their bundled counterparts.

## Development

Run `python3 -m unittest -v` from the repository root. Tests use temporary repositories and simulated agents offline. Follow [the project conventions](../AGENTS.md).
