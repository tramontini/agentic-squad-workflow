# Documentation review

## Find affected readers
Map public behavior to operator setup, API consumers, migration guides, examples and troubleshooting. Identify the version and audience for each changed surface. Internal-only refactors do not automatically require public release notes.

## Reconcile documentation with behavior
- Compare flag names, defaults, environment variables, response fields and error cases against the parser, schema and tests. Check examples for an omitted prerequisite or an unsafe copy-and-paste default.
- Trace a first installation and an upgrade from the previous behavior. Verify migration order, configuration compatibility, recovery instructions and any irreversible step.
- Check local links, relative paths and command working directories. Distinguish examples inspected statically from examples actually run. Never execute a publishing or destructive command for documentation review.
- Verify examples contain synthetic data and placeholders for credentials. Identify stale guarantees about approval, cost or data retention.

## Handoff
For a mismatch name the reader, the precise section, the actual behavior and a minimal replacement. Base severity on the likely user outcome. Do not reject an accurate guide solely for voice or formatting preferences. For criteria outside documentation, identify the relevant contract and what the evidence establishes. Remain read-only.
