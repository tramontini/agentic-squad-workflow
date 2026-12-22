"""Select providers and model settings for individual roles."""

from . import codex, deepseek


class Providers:
    """Resolve provider permissions and dispatch agent requests."""

    def __init__(self, cfg, tree):
        """Bind provider settings to the target worktree."""
        self.cfg = cfg
        self.tree = tree

    def route(self, role):
        """Return the billing key for an allowed provider and role combination."""
        default = "deepseek" if role == "developer" else "codex"
        provider = self.cfg.get("providers", {}).get(role, default)
        if provider == "deepseek" and role == "developer":
            return "deepseek"
        if provider != "codex":
            raise ValueError(f"Unsupported provider {provider} for {role}")
        return "gpt"

    def invoke(self, role, prompt):
        """Run the selected adapter with role-specific write permissions."""
        if self.route(role) == "deepseek":
            return deepseek.invoke(
                self.tree, prompt, self.cfg["timeout"], self.cfg["developer"]
            )
        return codex.invoke(
            self.tree,
            prompt,
            self.cfg["timeout"],
            write=role in {"developer", "escalation"},
            model=self.cfg.get("models", {}).get(role),
        )
