from . import codex, deepseek


class Providers:
    def __init__(self, cfg, tree):
        self.cfg = cfg
        self.tree = tree

    def route(self, role):
        default = "deepseek" if role == "developer" else "codex"
        provider = self.cfg.get("providers", {}).get(role, default)
        if provider == "deepseek" and role == "developer":
            return "deepseek"
        if provider != "codex":
            raise ValueError(f"Unsupported provider {provider} for {role}")
        return "gpt"

    def invoke(self, role, prompt):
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
