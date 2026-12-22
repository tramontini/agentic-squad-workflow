"""Check local workflow prerequisites without running models or project tests."""

import shutil

from .context import TOPICS, project_skills
from .integrations.process import execute
from .orchestrator.budget import rate
from .orchestrator.workflow import Workflow
from .providers.router import Providers
from .validation.contracts import valid


def validate_config(cfg):
    """Reject unsafe or ambiguous settings before assigning work."""
    for key in ("parallel", "attempts", "timeout"):
        if type(cfg.get(key)) is not int or cfg[key] <= 0:
            raise ValueError(f"Set {key} to a positive integer")
    limit = cfg.get("context_chars", 6000)
    if type(limit) is not int or limit < 0:
        raise ValueError("Set context_chars to a nonnegative integer")
    for key in ("disabled_skills", "critical_terms"):
        items = cfg.get(key, [])
        if items != [] and not valid(items):
            raise ValueError(f"Set {key} to an array of nonempty strings")
    if set(cfg.get("disabled_skills", [])) - TOPICS.keys():
        raise ValueError("Unknown disabled_skills entry. Check the skills directory.")
    for key in ("providers", "models"):
        if not isinstance(cfg.get(key, {}), dict):
            raise TypeError(f"Set {key} as a TOML table")
    rate(cfg, "budget")


def check(root, home, cfg):
    """Verify Git, test commands and every configured workflow locally."""
    validate_config(cfg)
    project_skills(home, cfg)
    execute(["git", "rev-parse", "--verify", "HEAD"], root)
    for identity in ("GIT_AUTHOR_IDENT", "GIT_COMMITTER_IDENT"):
        execute(["git", "var", identity], root)
    prefix = cfg.get("branch_prefix", "codex/squad-")
    execute(["git", "check-ref-format", "--branch", prefix + "1"], root)
    tests = cfg.get("tests")
    if not isinstance(tests, list) or not tests or not all(valid(cmd) for cmd in tests):
        raise ValueError(f"Configure tests in {home / 'config.toml'}")
    commands = [cmd[0] for cmd in tests]
    providers = Providers(cfg, root)
    for level in range(4):
        flow = Workflow.load(level, home)
        roles = [flow.planner, flow.implementer, *flow.parallel_reviews]
        if cfg["attempts"] >= flow.diagnose_at:
            roles.append(flow.diagnostician)
        if cfg["attempts"] >= flow.escalate_at:
            roles.append("escalation")
        for role in roles:
            commands.append(providers.command(role)[0])
            rate(cfg, providers.route(role))
    for name in sorted(set(commands)):
        if not shutil.which(str(root / name) if "/" in name else name):
            raise ValueError(f"Missing executable: {name}")
    print(
        "Local checks passed. Model access, test results and remote permissions were not checked."
    )
    return True
