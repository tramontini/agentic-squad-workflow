# Agentic Squad Workflow

Run a software task from a written request to a tested Git branch. Each task gets a separate worktree, a specification, a local test run and the reviews required by its risk level. You decide whether to publish a draft pull request.

Fork this repository to adapt the process to your team. The workflow runs locally on macOS and Linux with Python 3.12 and Git. It uses the Python standard library. Your target project can use any language with a command-line test suite.

## Try it without credentials

From the root of a clone of your fork, run:

```sh
python3 examples/demo.py
```

The demo creates a temporary Git repository, changes a greeting, runs a real test and collects two simulated reviews. Look for `READY` and `Demo passed`. It removes the temporary repository on exit. No model account, GitHub login or API key is required.

## Run a task in your project

1. From the root of this checkout, add the CLI to your current shell.

   ```sh
   export PATH="$PWD:$PATH"
   ```

2. Change to a trusted target repository with at least one commit and a configured Git identity. Run `squad init`. It prints the location of the local configuration under the Git common directory.

3. Edit the generated [configuration](examples/config.toml). Replace `tests = []` with the command your project actually uses. For example, choose one of the following.

   | Project | Example |
   | --- | --- |
   | Python | `tests = [["python3", "-m", "unittest", "discover"]]` |
   | JavaScript | `tests = [["npm", "test"]]` |
   | Go | `tests = [["go", "test", "./..."]]` |

   Make dependencies available in a fresh worktree. The default uses an authenticated Codex CLI for every role. You can also [connect your own commands](docs/operations.md#other-tools) or [mix providers](docs/operations.md#mixed-providers). GitHub CLI is optional for local tasks.

4. Check your setup, then run a small change.

   ```sh
   squad doctor
   squad run "Document how to run the test suite" --level 1
   squad status
   ```

   Doctor checks local settings and executable availability. It does not authenticate, run tests or contact providers. Real tasks can incur provider charges. Worktrees isolate files, not host processes. Review commands, hooks, provider permissions and data handling before running untrusted tasks.

## How the workflow works

The architect defines acceptance criteria. The developer implements them. The runner commits locally and executes your tests. Independent reviews use the same revision. Rejected work goes back for correction. A missing prerequisite blocks the task until you resolve it and run `squad resume ID`.

| Level | Required checks |
| --- | --- |
| L0 | Project tests |
| L1 | Tests and code review |
| L2 | Tests, QA and code review |
| L3 | L2 checks, security review and human approval |

Queue work with `squad run "Your task" --enqueue` and start queued tasks with `squad start --parallel 2`. Inspect the reported worktree and local evidence before sharing changes. Only `squad draft ID` requests a push and draft PR. A HUMAN task also needs `--approve FULL_SHA`. There is no automatic merge or deploy.

## Make it yours

| To change | Start here |
| --- | --- |
| Role instructions and response formats | [Agents](agents) |
| Review requirements and escalation | [Workflows](workflows) |
| Languages, frameworks and domains | [Skills](skills) |
| Project-specific rules without changing Python | [Project policy](docs/operations.md#project-policy) |
| Runtime settings, costs and commands | [Configuration template](examples/config.toml) |

See the [operator guide](docs/operations.md) for recovery, review evidence, migration and configuration. See [Contributing](CONTRIBUTING.md) for development and testing.
