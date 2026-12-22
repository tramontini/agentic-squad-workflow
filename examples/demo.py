"""Run a complete offline task in a temporary repository using deterministic adapters."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "squad"


def respond(mode, role):
    """Simulate each agent for a single greeting change in the disposable checkout."""
    payload = json.loads(sys.stdin.read().split("\nInput data:\n", 1)[1])
    target = Path("greeting.txt")
    if role == "architect":
        return {
            "objective": "Update the sample greeting",
            "scope": "greeting.txt",
            "constraints": "Keep a single line",
            "criteria": ["The file contains Hello, team!"],
            "commit": "feat: greet the team",
            "risks": [],
            "questions": [],
            "verification": ["Run check.py"],
            "rollback": "Revert the change",
        }
    if role == "developer" and mode == "write" and target.read_text() == "Hello!\n":
        target.write_text("Hello, team!\n")
        return "Changed the greeting."
    if role not in ("qa", "reviewer") or mode != "read":
        raise ValueError("Unexpected demo role")
    observed = target.read_text().strip()
    if observed != "Hello, team!" or "T1" not in payload["artifacts"]:
        raise ValueError("Expected a tested greeting")
    return {
        "verdict": "APPROVED",
        "summary": "The greeting matches.",
        "criteria": [
            {
                "id": "AC01",
                "status": "PASS",
                "expected": "Hello, team!",
                "observed": observed,
                "evidence": ["T1", "D1"],
            }
        ],
        "limitations": [],
        "findings": [],
        "requires_human_review": False,
    }


def demo():
    """Exercise init, doctor, development, real Git commits and two simulated reviews."""
    with tempfile.TemporaryDirectory(prefix="squad demo ") as folder:
        root = Path(folder)
        env = {
            "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
            "HOME": folder,
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
        }

        def run(*args):
            """Execute a demo command with isolated Git settings."""
            subprocess.run(args, cwd=root, env=env, check=True)

        run("git", "init", "-q")
        run("git", "config", "user.name", "Demo")
        run("git", "config", "user.email", "demo@example.org")
        (root / "greeting.txt").write_text("Hello!\n")
        (root / "check.py").write_text(
            'from pathlib import Path\nassert Path("greeting.txt").read_text().strip()=="Hello, team!"\n'
        )
        run("git", "add", "greeting.txt", "check.py")
        run("git", "commit", "-qm", "chore: initialize demo")
        run(CLI, "init")
        home = root / ".git/squad"
        config = home / "config.toml"
        adapter = [sys.executable, str(Path(__file__).resolve())]
        settings = (
            config.read_text()
            .replace(
                "tests = []", "tests = " + json.dumps([[sys.executable, "check.py"]])
            )
            .replace('default = "codex"', 'default = "command"')
        )
        for mode in ("read", "write"):
            settings = (
                f"{mode}_command = " + json.dumps([*adapter, mode]) + "\n" + settings
            )
        config.write_text(settings)
        run(CLI, "doctor")
        run(CLI, "run", "Update the greeting to Hello, team!")
        run(CLI, "status")
        report = json.loads(next((home / "1").glob("*-*.json")).read_text())
        if (
            set(report["reports"]) != {"qa", "reviewer"}
            or (root / "greeting.txt").read_text() != "Hello!\n"
        ):
            raise RuntimeError("Demo isolation or review check failed")
        print("Demo passed. The temporary checkout will be removed.")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        demo()
    else:
        print(json.dumps(respond(*sys.argv[1:])))
