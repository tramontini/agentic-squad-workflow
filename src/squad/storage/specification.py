"""Read saved plans across specification format changes."""

import json


def load(path):
    """Normalize legacy field names and return the specification as JSON."""
    saved = json.loads(path.read_text())
    # Normalize specs written by earlier CLI versions when resuming a job.
    for old, new in zip(
        ("objetivo", "escopo", "restricoes", "criterios", "pedido"),
        ("objective", "scope", "constraints", "criteria", "request"),
        strict=True,
    ):
        if old in saved:
            saved.setdefault(new, saved.pop(old))
    return json.dumps(saved, ensure_ascii=False, indent=2)
