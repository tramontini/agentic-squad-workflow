"""Run independent reviews and enforce evidence requirements."""

import json
from concurrent import futures

from ..registry import Agent
from .verdict import artifacts, validate


def review(roles, invoke, spec, base, sha, logs, context=None, files=()):
    """Collect independent verdicts for a shared, immutable set of inputs."""
    plan = json.loads(spec)
    sources = artifacts(logs, files)

    def inspect(role):
        """Check one report against the plan and the actual artifact identifiers."""
        agent = Agent(role)
        prompt = agent.prompt(
            context=context, spec=plan, base=base, sha=sha, artifacts=sources
        )
        return validate(
            role, agent.validate(invoke(role, prompt)), plan["criteria"], logs, files
        )

    with futures.ThreadPoolExecutor(max_workers=3) as pool:
        return dict(zip(roles, pool.map(inspect, roles), strict=True))
