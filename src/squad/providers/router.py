"""Route roles to Codex, trusted stdin commands or file-based developer scripts."""

from ..integrations.process import execute
from ..validation.contracts import valid
from . import codex, script

WRITERS = {"developer", "escalation"}


class Providers:
    """Resolve provider permissions and dispatch agent requests."""

    def __init__(self, cfg, tree):
        """Bind provider settings to the target worktree."""
        self.cfg = cfg
        self.tree = tree

    def route(self, role):
        """Resolve role overrides while preserving older developer configurations."""
        settings = self.cfg.get("providers", {})
        fallback = (
            "script" if role == "developer" and self.cfg.get("developer") else "codex"
        )
        provider = settings.get(role, settings.get("default", fallback))
        if provider == "deepseek":
            provider = "script"
        if provider not in ("command", "codex", "script") or (
            provider == "script" and role != "developer"
        ):
            raise ValueError(f"Unsupported provider {provider} for {role}")
        return provider

    def command(self, role):
        """Resolve the exact command for a role without starting it."""
        provider = self.route(role)
        if provider == "codex":
            return ["codex"]
        key = (
            "developer"
            if provider == "script"
            else ("write_command" if role in WRITERS else "read_command")
        )
        args = self.cfg.get(key)
        if not valid(args):
            raise ValueError(f"Set {key} to a nonempty command array for {role}")
        return args

    def invoke(self, role, prompt):
        """Send the task through the selected adapter with its role-specific access."""
        provider = self.route(role)
        args = self.command(role)
        timeout = self.cfg["timeout"]
        if provider == "script":
            return script.invoke(self.tree, prompt, timeout, args)
        if provider == "command":
            return execute([*args, role], self.tree, prompt, timeout)
        return codex.invoke(
            self.tree,
            prompt,
            timeout,
            write=role in WRITERS,
            model=self.cfg.get("models", {}).get(role),
        )
