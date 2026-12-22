"""Run the task lifecycle from planning through draft publication."""

import fcntl
import json
import sqlite3
import subprocess
import sys
import time

from ..context import Context
from ..integrations.git import Worktree, commit_message
from ..integrations.github import publish
from ..integrations.process import execute
from ..providers.router import Providers
from ..registry import Agent
from ..storage.repository import Task
from ..storage.specification import load
from ..validation.contracts import valid
from ..validation.evidence import current, record
from ..validation.gates import review
from ..validation.verdict import decision
from .budget import reserve
from .workflow import Workflow


class Job:
    """Coordinate one persistent task and its isolated worktree."""

    def __init__(self, number, root, home, cfg):
        """Connect the task record, working directory and model providers."""
        self.id = number
        self.root, self.home, self.cfg = root, home, cfg
        self.task = Task(home, number)
        self.folder = home / str(number)
        self.folder.mkdir(exist_ok=True)
        self.tree = self.folder / "src"
        self.workspace = Worktree(self.tree, f"codex/squad-{number}")

        self.providers = Providers(cfg, self.tree)

    def reserve(self, *roles):
        """Reserve estimated costs for all requested agent roles."""
        reserve(self.task, self.cfg, *(self.providers.route(role) for role in roles))

    def plan(self, row, planner):
        """Load a saved specification or generate and atomically store a new one."""
        path = self.folder / "spec.json"
        if not path.exists():
            self.reserve(planner)
            memory = self.home / "memory.md"
            agent = Agent(planner)
            prompt = agent.prompt(
                context=self.context,
                request=row["task"],
                memory=memory.read_text() if memory.exists() else "",
            )
            spec = agent.validate(self.providers.invoke(planner, prompt))
            if spec["questions"]:
                raise ValueError("Planning blocked. " + " | ".join(spec["questions"]))
            spec["request"] = row["task"]
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(spec, ensure_ascii=False, indent=2))
            tmp.replace(path)
        return load(path)

    def implement(self, flow, r, spec, n):
        """Run one development attempt with any scheduled diagnosis or escalation."""
        sha = r["sha"]
        context = {"spec": json.loads(spec), "feedback": r["feedback"]}
        if n == flow.diagnose_at:
            self.reserve(flow.diagnostician)
            coordinator = Agent(flow.diagnostician)
            result = coordinator.validate(
                self.providers.invoke(
                    flow.diagnostician,
                    coordinator.prompt(context=self.context, **context),
                )
            )
            if result["action"] != "RETRY":
                raise ValueError(
                    "Diagnosis blocked. "
                    + result["diagnosis"]
                    + " "
                    + result["verification"]
                )
            context["feedback"] += (
                "\nDiagnosis: "
                + result["diagnosis"]
                + "\nVerify: "
                + result["verification"]
            )
        developer = Agent(flow.implementer)
        prompt = developer.prompt(context=self.context, **context)
        route = "escalation" if n >= flow.escalate_at else flow.implementer
        self.reserve(route)
        self.task.save(state="DEV", attempt=n)
        summary = self.providers.invoke(route, prompt)
        sha = self.workspace.commit(sha, commit_message(spec, self.id, n))
        files = self.workspace.git("diff", "--name-only", r["base"], sha).splitlines()
        if files:
            handoff = developer.validate(
                {
                    "files": files,
                    "sha": sha,
                    "summary": summary.strip() or "Adapter returned no narrative.",
                }
            )
            (self.folder / f"implementation-{n}.md").write_text(
                "# Implementation handoff\n\n"
                + json.dumps(handoff, ensure_ascii=False, indent=2)
            )
        self.task.save(sha=sha, pending=1)
        return sha

    def workflow(self):
        """Execute development, testing and review until approval or a blocking error."""
        r = self.task.row()
        if not self.cfg["tests"] or not all(valid(cmd) for cmd in self.cfg["tests"]):
            raise ValueError(f"Configure tests in {self.home / 'config.toml'}")
        flow = Workflow.load(r["level"], self.home)
        roles = flow.parallel_reviews
        for role in [flow.planner, flow.implementer, flow.diagnostician, *roles]:
            self.providers.route(role)
        self.workspace.create(self.root, r["base"])
        self.workspace.check_head(r["sha"])
        self.context = Context(self.tree, r["task"], self.cfg, self.home)
        self.task.save(state="PLAN")
        spec = self.plan(r, flow.planner)
        while True:
            r = self.task.row()
            sha = r["sha"]
            self.workspace.check_head(sha)
            if not r["pending"]:
                n = r["attempt"] + 1
                if n > self.cfg["attempts"]:
                    raise ValueError("Attempt limit reached")
                sha = self.implement(flow, r, spec, n)
            self.task.save(state="TEST")
            logs = []
            try:
                if not self.workspace.git("diff", "--name-only", r["base"], sha):
                    raise RuntimeError("No changes delivered")
                for cmd in self.cfg["tests"]:
                    logs.append(
                        [
                            cmd,
                            execute(cmd, self.tree, timeout=self.cfg["timeout"])[
                                -4000:
                            ],
                        ]
                    )
            except RuntimeError as e:
                self.task.save(feedback=str(e), pending=0)
                continue
            self.workspace.check_head(sha)
            self.task.save(state="REVIEW")
            self.reserve(*roles)
            files = self.workspace.git(
                "diff", "--name-only", r["base"], sha
            ).splitlines()
            reports = review(
                roles,
                self.providers.invoke,
                spec,
                r["base"],
                sha,
                logs,
                self.context,
                files,
            )
            self.workspace.check_head(sha)
            record(self.folder, sha, logs, reports, spec, files)
            outcome = decision(reports, flow.human_approval)
            if outcome == "BLOCKED":
                reasons = [
                    role + ": " + " ".join(item["limitations"])
                    for role, item in reports.items()
                    if item["verdict"] == "BLOCKED"
                ]
                raise ValueError("Review blocked. " + " | ".join(reasons))
            if outcome != "REJECTED":
                self.task.save(state=outcome, feedback="", pending=0, error="")
                return
            self.task.save(feedback=json.dumps(reports, ensure_ascii=False), pending=0)

    def is_current(self, row):
        """Recheck the current policy, specification, test commands and evidence."""
        flow = Workflow.load(row["level"], self.home)
        files = self.workspace.git(
            "diff", "--name-only", row["base"], row["sha"]
        ).splitlines()
        return current(
            self.folder, row["sha"], flow, row["state"], self.cfg["tests"], files
        )

    def run(self, action, approval=None):
        """Lock the task and handle execution, recovery or draft publication."""
        with (self.folder / "lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return False
            row = self.task.row()
            if action == "draft":
                if row["state"] not in ("READY", "HUMAN") or (
                    row["state"] == "HUMAN" and approval != row["sha"]
                ):
                    raise ValueError(
                        "Requires READY or human approval via --approve SHA"
                    )
                self.workspace.check_head(row["sha"])
                if not self.is_current(row):
                    raise ValueError(
                        "Workflow requirements changed. Resume the task before publishing."
                    )
                print(publish(self.tree, self.workspace.branch, row["sha"]))
                self.task.save(state="DRAFT")
                return True
            if action == "start" and row["state"] != "QUEUED":
                return True
            if row["state"] == "DRAFT":
                raise ValueError("Draft already created")
            start = time.monotonic()
            try:
                if row["state"] in ("HUMAN", "READY"):
                    self.workspace.check_head(row["sha"])
                    if self.is_current(row):
                        return True
                    self.task.save(pending=1)
                self.workflow()
                print(self.id, self.task.row()["state"], self.tree)
                return True
            except (
                OSError,
                RuntimeError,
                ValueError,
                LookupError,
                TypeError,
                sqlite3.Error,
                subprocess.SubprocessError,
            ) as e:
                self.task.save(state="BLOCKED", error=str(e))
                print(self.id, e, file=sys.stderr)
                return False
            finally:
                self.task.save(seconds=row["seconds"] + time.monotonic() - start)
