from ..integrations.process import execute


def invoke(tree, prompt, timeout, *, write, model=None):
    mode = "workspace-write" if write else "read-only"
    args = ["codex", "-a", "never", "exec", "--ephemeral", "--sandbox", mode]
    if model:
        args.extend(["--model", model])
    return execute([*args, "-"], tree, prompt, timeout)
