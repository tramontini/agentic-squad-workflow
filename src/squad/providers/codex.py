"""Run ephemeral Codex sessions for planning, development and review."""

from ..integrations.process import execute


def invoke(tree, prompt, timeout, *, write, model=None):
    """Send a prompt to Codex with the selected model and sandbox permissions."""
    mode = "workspace-write" if write else "read-only"
    args = ["codex", "-a", "never", "exec", "--ephemeral", "--sandbox", mode]
    if model:
        args.extend(["--model", model])
    return execute([*args, "-"], tree, prompt, timeout)
