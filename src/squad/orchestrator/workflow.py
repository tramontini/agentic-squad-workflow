"""Load workflow policies and enforce mandatory checks by risk level."""

import tomllib
from dataclasses import dataclass

from ..registry import ROOT, Agent

NAMES = ("minimal", "simple", "standard", "critical")


@dataclass(frozen=True)
class Workflow:
    """Describe the agents, retry thresholds and approvals for a task."""

    planner: str
    implementer: str
    diagnostician: str
    diagnose_at: int
    escalate_at: int
    parallel_reviews: list[str]
    human_approval: bool

    @classmethod
    def load(cls, level, home):
        """Prefer a repository override over the bundled workflow for this level."""
        name = NAMES[level] + ".toml"
        override = home / "workflows" / name
        path = override if override.exists() else ROOT / "workflows" / name
        flow = cls(**tomllib.loads(path.read_text()))
        flow.check(level)
        return flow

    def check(self, level):
        """Reject incompatible roles, invalid thresholds and missing approvals."""
        if self.implementer != "developer":
            raise ValueError("Only the developer can write files")
        if type(self.human_approval) is not bool or (
            level == 3 and not self.human_approval
        ):
            raise ValueError("Critical changes require human approval")
        if not all(
            type(n) is int and n > 0 for n in (self.diagnose_at, self.escalate_at)
        ):
            raise ValueError("Expected positive attempt numbers")
        for role, base in [
            (self.planner, "architect"),
            (self.diagnostician, "coordinator"),
        ]:
            if (
                role in {"developer", "escalation"}
                or Agent(role).output != Agent(base).output
                or Agent(role).inputs != Agent(base).inputs
            ):
                raise ValueError(f"Incompatible role: {role}")
        reviews = self.parallel_reviews
        if not isinstance(reviews, list) or len(set(reviews)) != len(reviews):
            raise ValueError("Expected unique review agents")
        required = set(("reviewer", "qa", "security")[:level])
        if not required.issubset(reviews):
            raise ValueError("Missing mandatory review")
        baseline = Agent("reviewer")
        for role in reviews:
            agent = Agent(role)
            if (
                role in {"developer", "escalation"}
                or agent.inputs != baseline.inputs
                or agent.output != baseline.output
            ):
                raise ValueError(f"Incompatible review contract: {role}")
