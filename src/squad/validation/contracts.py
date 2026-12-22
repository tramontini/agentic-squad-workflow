"""Parse agent JSON and check common response shapes."""

import json
import re


def parse(raw):
    """Decode a JSON response with optional Markdown fences."""
    return json.loads(re.sub(r"^\x60{3}(json)?\s*|\s*\x60{3}$", "", raw))


def valid(items):
    """Check for a nonempty list of nonblank strings."""
    return (
        isinstance(items, list)
        and bool(items)
        and all(isinstance(x, str) and x.strip() for x in items)
    )
