"""Expose the task queue and workflow actions as shell commands."""

import argparse
import sqlite3
import subprocess
import sys
import tomllib
from functools import partial
from pathlib import Path

from .doctor import check, validate_config
from .integrations.github import issue
from .integrations.process import execute
from .orchestrator.engine import Job
from .orchestrator.router import risk
from .orchestrator.scheduler import start
from .storage.repository import initialize

TEMPLATE = Path(__file__).resolve().parents[2] / "examples/config.toml"


def main():
    """Parse the command and dispatch it in the current Git repository."""
    p = argparse.ArgumentParser(description="agentic-squad-workflow")
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("init")
    sub.add_parser("status", help="Show queued tasks and results")
    sub.add_parser("doctor", help="Check local prerequisites without invoking agents")
    run = sub.add_parser("run")
    run.add_argument("task", nargs="?")
    run.add_argument("--issue", type=int)
    run.add_argument("--level", type=int, choices=range(4))
    run.add_argument("--enqueue", action="store_true")
    sub.add_parser("start").add_argument("--parallel", type=int)
    sub.add_parser("resume").add_argument("id", type=int)
    draft = sub.add_parser("draft")
    draft.add_argument("id", type=int)
    draft.add_argument("--approve")
    a = p.parse_args()
    root = Path(execute(["git", "rev-parse", "--show-toplevel"], "."))
    home = (
        Path(
            execute(
                ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], root
            )
        )
        / "squad"
    )
    config = home / "config.toml"
    if a.action == "init":
        home.mkdir(exist_ok=True)
        if not config.exists():
            config.write_text(TEMPLATE.read_text())
        initialize(home)
        print("Configure tests in", config)
        return True
    if not config.exists():
        raise ValueError("Run squad init in the target repository first.")
    cfg = tomllib.loads(config.read_text())
    if a.action == "doctor":
        return check(root, home, cfg)
    if a.action != "status":
        validate_config(cfg)
    job = partial(Job, root=root, home=home, cfg=cfg)
    with sqlite3.connect(home / "queue.db") as db:
        if a.action == "status":
            print("ID  STATE  LEVEL  ATTEMPTS  EST_USD  SEC  SHA  TASK")
            for i, state, level, n, cost, seconds, sha, task, error in db.execute(
                "SELECT id,state,level,attempt,cost,seconds,sha,task,error FROM jobs"
            ):
                print(
                    i,
                    state,
                    f"L{level}",
                    n,
                    f"{cost:.2f}",
                    round(seconds),
                    sha,
                    task.splitlines()[0][:70],
                )
                if state == "BLOCKED":
                    print(error)
            return True
        if a.action == "run":
            if bool(a.task) == bool(a.issue):
                p.error("Provide a task or --issue N")
            task = a.task or issue(root, a.issue)
            if not task.strip():
                p.error("Empty request")
            level = risk(task, cfg.get("critical_terms", []))
            if a.level is not None:
                level = 3 if level == 3 else a.level
            base = execute(["git", "rev-parse", "HEAD"], root)
            number = db.execute(
                "INSERT INTO jobs(task,level,base,sha) VALUES(?,?,?,?)",
                (task, level, base, base),
            ).lastrowid
            db.commit()
            print("Task", number, f"L{level}", flush=True)
            return a.enqueue or job(number).run("run")
        if a.action == "start":
            ids = [
                r[0]
                for r in db.execute(
                    "SELECT id FROM jobs WHERE state='QUEUED' ORDER BY id"
                )
            ]
            return start(ids, min(a.parallel or cfg["parallel"], cfg["parallel"]), job)
        return job(a.id).run(a.action, getattr(a, "approve", None))


def entry():
    """Convert command results and expected errors into process exit codes."""
    try:
        sys.exit(0 if main() else 1)
    except (
        OSError,
        RuntimeError,
        ValueError,
        LookupError,
        TypeError,
        sqlite3.Error,
        subprocess.SubprocessError,
    ) as exc:
        sys.exit(str(exc))
