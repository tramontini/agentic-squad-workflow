# Contributing

Start with a small change on a branch in your fork. Keep project-specific paths, secrets and real task evidence out of version control. Use synthetic fixtures and keep the default workflow usable without private infrastructure.

## Check the change

Run from the repository root with Python 3.12 and Git available.

```sh
python3 -m unittest -v
python3 examples/demo.py
```

For linting, use Ruff if installed.

```sh
ruff check src tests examples squad
ruff format --check src tests examples squad
```

Add regression tests for the changed behavior. For a new role, cover its permissions and malformed responses. For a skill, include a request that should load it and another that should not. Keep the [operator guide](docs/operations.md) and [example configuration](examples/config.toml) in sync with behavior.

## Share a change

Use English Conventional Commits and describe the problem, expected behavior, tests and migration impact in the pull request. Remove credentials, sensitive paths and identifying data from logs. Report sensitive security concerns privately to the repository maintainer.
