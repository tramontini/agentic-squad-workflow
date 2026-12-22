import json
import re
import tomllib
from pathlib import Path

from .validation.contracts import parse, valid

ROOT = Path(__file__).resolve().parents[2]
AGENTS = ROOT / "agents"


class Agent:
    def __init__(self, role):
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

    def prompt(self, **inputs):
        if inputs.keys() != self.inputs:
            raise ValueError(f"Invalid inputs for {self.role}")
        text = f"{self.role}. {self.instructions}"
        if self.role != "developer":
            text += (
                "\nReturn only a JSON object. Types: text = nonempty string, list = nonempty array of nonempty strings, bool = boolean. Required fields: "
                + json.dumps(self.output)
            )
        return text + "\nInput data:\n" + json.dumps(inputs, ensure_ascii=False)

    def validate(self, raw):
        data = parse(raw) if isinstance(raw, str) else raw
        checks = {
            "text": lambda x: isinstance(x, str) and x.strip(),
            "list": valid,
            "bool": lambda x: type(x) is bool,
        }
        if not isinstance(data, dict) or not all(
            checks[kind](data.get(key)) for key, kind in self.output.items()
        ):
            raise ValueError(f"Invalid report from {self.role}")
        return {key: data[key] for key in self.output}
