import json
import re


def parse(raw):
    return json.loads(re.sub(r"^\x60{3}(json)?\s*|\s*\x60{3}$", "", raw))


def valid(items):
    return (
        isinstance(items, list)
        and bool(items)
        and all(isinstance(x, str) and x.strip() for x in items)
    )
