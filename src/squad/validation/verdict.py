"""Check criterion coverage, artifact references and severity-based decisions."""

from .contracts import valid


def artifacts(logs, files):
    """Assign stable identifiers to the captured commands and changed paths."""
    return {
        **{f"T{i}": item for i, item in enumerate(logs, 1)},
        **{f"D{i}": path for i, path in enumerate(files, 1)},
    }


def require(condition, reason):
    """Reject incomplete or contradictory reviews before they can authorize a draft."""
    if not condition:
        raise ValueError(f"Invalid report: {reason}")


def validate(role, data, criteria, logs, files):
    """Validate one structured verdict against the artifacts for this revision."""
    refs = artifacts(logs, files)
    rows = data["criteria"]
    require(valid(criteria) and len(rows) == len(criteria), "criterion coverage")
    blocked = failed = False
    for i, row in enumerate(rows, 1):
        require(
            isinstance(row, dict) and row.get("id") == f"AC{i:02}",
            "criterion order or ID",
        )
        status = row.get("status")
        require(status in ("PASS", "FAIL", "BLOCKED"), "criterion status")
        require(
            valid([row.get("expected"), row.get("observed")]), "missing observation"
        )
        evidence = row.get("evidence")
        require(
            (status == "BLOCKED" and evidence == [])
            or (valid(evidence) and all(key in refs for key in evidence)),
            "unknown or missing evidence",
        )
        if role == "qa" and status == "PASS":
            require(
                any(key.startswith("T") for key in evidence), "QA needs test evidence"
            )
        blocked |= status == "BLOCKED"
        failed |= status == "FAIL"
    human = data["requires_human_review"]
    if blocked or human:
        require(valid(data["limitations"]), "explain the limitation")
    medium = False
    for finding in data["findings"]:
        require(
            isinstance(finding, dict)
            and valid(
                [finding.get(k) for k in ("category", "description", "recommendation")]
            ),
            "incomplete finding",
        )
        severity = finding.get("severity")
        require(severity in ("P0", "P1", "P2", "P3", "NIT"), "severity")
        require(
            finding.get("file") in files
            and type(finding.get("line")) is int
            and finding["line"] > 0,
            "finding location",
        )
        failed |= severity in ("P0", "P1")
        medium |= severity == "P2"
    if medium and data["verdict"] != "APPROVED":
        failed = True
    if medium and data["verdict"] == "APPROVED":
        require(human, "P2 requires explicit acceptance")
    expected = "BLOCKED" if blocked else "REJECTED" if failed else "APPROVED"
    require(data["verdict"] == expected, "verdict conflicts with criteria or severity")
    return data


def decision(reports, human):
    """Prefer a missing prerequisite over retries and preserve mandatory approval."""
    verdicts = {report["verdict"] for report in reports.values()}
    if "BLOCKED" in verdicts:
        return "BLOCKED"
    if "REJECTED" in verdicts:
        return "REJECTED"
    if human or any(report["requires_human_review"] for report in reports.values()):
        return "HUMAN"
    return "READY"
