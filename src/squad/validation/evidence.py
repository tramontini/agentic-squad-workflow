"""Archive and revalidate the latest review against the tested revision and plan."""

import json
import time

from ..registry import Agent
from ..storage.specification import load
from .verdict import decision, validate


def record(folder, sha, logs, reports, spec, files):
    """Bind the exact acceptance criteria and artifact order to each review."""
    evidence = {
        "sha": sha,
        "tests": logs,
        "reports": reports,
        "spec": json.loads(spec),
        "files": files,
    }
    (folder / f"{sha}-{time.time_ns()}.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2)
    )


def current(folder, sha, flow, state, commands, files):
    """Recompute the permitted state and invalidate incomplete or legacy evidence."""
    paths = sorted(folder.glob(f"{sha}-*.json"))
    if not paths:
        return False
    try:
        report = json.loads(paths[-1].read_text())
        spec = json.loads(load(folder / "spec.json"))
        logs = report["tests"]
        reports = report["reports"]
        if (
            not commands
            or [cmd for cmd, _ in logs] != commands
            or report["files"] != files
            or report["spec"] != spec
            or report["sha"] != sha
            or set(reports) != set(flow.parallel_reviews)
        ):
            return False
        for role in flow.parallel_reviews:
            validate(
                role, Agent(role).validate(reports[role]), spec["criteria"], logs, files
            )
        return state == decision(reports, flow.human_approval)
    except (ValueError, KeyError, TypeError, AttributeError, FileNotFoundError):
        return False
