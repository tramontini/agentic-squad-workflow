import json
import time


def record(folder, sha, logs, reports):
    evidence = json.dumps(
        {"sha": sha, "tests": logs, "reports": reports}, ensure_ascii=False, indent=2
    )
    (folder / f"{sha}-{time.time_ns()}.json").write_text(evidence)


def current(folder, sha, roles):
    """Only the last recorded verdict can authorize this revision."""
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
