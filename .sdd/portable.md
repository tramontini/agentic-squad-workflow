# Portable fork defaults
## Goal
Make the complete workflow easy to try and customize outside its original environment.
## Requirements
Remove personal paths. Support a single Codex installation by default and configurable trusted command adapters without vendor dependencies. Keep legacy TOML, read-only role boundaries, critical checks, optional skills and queue recovery. Provide local diagnostics, extensible domain rules, a documented offline example, setup and contribution guidance.
## Acceptance
Run the full offline suite and a clean-checkout smoke test without credentials. Verify local config is preserved and invalid setups produce actionable errors.
## Constraints
No new runtime dependencies, network calls, publishing, commits or delegation by the implementer. Implement only the portable default configuration and its tests. The orchestrator handles the remaining changes.
