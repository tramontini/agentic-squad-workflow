"""Load agent instructions and enforce input and output contracts."""

import json
import re
import tomllib
from pathlib import Path

from .validation.contracts import parse, valid

ROOT = Path(__file__).resolve().parents[2]
AGENTS = ROOT / "agents"


class Agent:
    """Represent one role's instructions and required data fields."""

    def __init__(self, role):
        """Load the named role's contract and shared and role-specific instructions."""
        if not re.fullmatch("[a-z][a-z0-9_-]*", role):
            raise ValueError("Invalid agent name")
        self.role = role
        folder = AGENTS / role
        contract = tomllib.loads((folder / "contract.toml").read_text())
        self.inputs = set(contract["inputs"])
        self.output = contract["output"]
        self.instructions = (AGENTS / "common.md").read_text() + (
            folder / "instructions.md"
        ).read_text()

    def prompt(self, *, context=None, **inputs):
        """Check input field names and assemble the prompt with its output requirements."""
        if inputs.keys() != self.inputs:
            raise ValueError(f"Invalid inputs for {self.role}")
        text = f"{self.role}. {self.instructions}"
        if "verdict" in self.output:
            text += "\n" + (AGENTS / "verdicts.md").read_text()
        if context is not None:
            text += context.select(self.role)
        if self.role != "developer":
            text += (
                "\nReturn only a JSON object. Types: text = nonempty string, list = nonempty array of nonempty strings, bool = boolean, array = JSON array, strings = string array (may be empty). Required fields: "
                + json.dumps(self.output)
            )
        return text + "\nInput data:\n" + json.dumps(inputs, ensure_ascii=False)

    def validate(self, raw):
        """Validate the response and retain only fields declared by the contract."""
        data = parse(raw) if isinstance(raw, str) else raw
        checks = {
            "array": lambda x: isinstance(x, list),
            "strings": lambda x: x == [] or valid(x),
            "text": lambda x: isinstance(x, str) and x.strip(),
            "list": valid,
            "bool": lambda x: type(x) is bool,
        }
        if not isinstance(data, dict) or not all(
            checks[kind](data.get(key)) for key, kind in self.output.items()
        ):
            raise ValueError(f"Invalid report from {self.role}")
        return {key: data[key] for key in self.output}
