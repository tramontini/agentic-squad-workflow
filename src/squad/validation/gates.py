"""Run independent reviews and enforce evidence requirements."""

import json
from concurrent import futures

from ..registry import Agent


def review(roles, invoke, spec, base, sha, logs, context=None):
    """Collect concurrent verdicts from all configured review roles."""

    def inspect(role):
        """Validate one review and require one evidence entry per criterion."""
        agent = Agent(role)
        raw = invoke(
            role,
            agent.prompt(
                context=context, spec=json.loads(spec), base=base, sha=sha, tests=logs
            ),
        )
        data = agent.validate(raw)
        if type(data.get("approved")) is not bool or len(
            data.get("evidence", [])
        ) != len(json.loads(spec)["criteria"]):
            raise ValueError(f"Invalid report from {role}")
        return data

    with futures.ThreadPoolExecutor(max_workers=3) as pool:
        return dict(zip(roles, pool.map(inspect, roles), strict=True))
