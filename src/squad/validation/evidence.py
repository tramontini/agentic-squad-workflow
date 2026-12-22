"""Archive test and review results by commit for publication checks."""

import json
import time


def record(folder, sha, logs, reports):
    """Write a timestamped record of tests and reviewer verdicts for a commit."""
    evidence = json.dumps(
        {"sha": sha, "tests": logs, "reports": reports}, ensure_ascii=False, indent=2
    )
    (folder / f"{sha}-{time.time_ns()}.json").write_text(evidence)


def current(folder, sha, roles):
    """Verify the latest evidence against the required reviewers and criteria."""
    from ..registry import Agent

    paths = sorted(folder.glob(f"{sha}-*.json"))
    if not paths:
        return False
    try:
        report = json.loads(paths[-1].read_text())
        spec = json.loads((folder / "spec.json").read_text())
        criteria = spec.get("criteria", spec.get("criterios"))
        reports = report["reports"]
        return (
            bool(criteria and report["tests"])
            and report["sha"] == sha
            and set(reports) == set(roles)
            and all(
                Agent(role).validate(reports[role])["approved"]
                and len(reports[role]["evidence"]) == len(criteria)
                for role in roles
            )
        )
    except (ValueError, KeyError, TypeError, FileNotFoundError):
        return False
