import fcntl
import json
import sqlite3
import subprocess
import sys
import time

from ..integrations.git import Worktree, commit_message
from ..integrations.github import publish
from ..integrations.process import execute
from ..registry import Agent
from ..storage.repository import Task
from ..validation.contracts import valid
from ..validation.evidence import record
from ..validation.gates import review
from .budget import reserve


class Job:
    def __init__(self, number, root, home, cfg):
        self.id = number
        self.root, self.home, self.cfg = root, home, cfg
        self.task = Task(home, number)
        self.folder = home / str(number)
        self.folder.mkdir(exist_ok=True)
        self.tree = self.folder / "src"
        self.workspace = Worktree(self.tree, f"codex/squad-{number}")

    def reserve(self, *models):
        reserve(self.task, self.cfg, *models)

    def gpt(self, prompt, write=False):
        mode = "workspace-write" if write else "read-only"
        return execute(
            ["codex", "-a", "never", "exec", "--ephemeral", "--sandbox", mode, "-"],
            self.tree,
            prompt,
            self.cfg["timeout"],
        )

    def plan(self, row):
        path = self.folder / "spec.json"
        if not path.exists():
            self.reserve("gpt")
            memory = self.home / "memory.md"
            agent = Agent("architect")
            prompt = agent.prompt(
                request=row["task"],
                memory=memory.read_text() if memory.exists() else "",
            )
            spec = agent.validate(self.gpt(prompt))
            spec["request"] = row["task"]
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(spec, ensure_ascii=False, indent=2))
            tmp.replace(path)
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

    def workflow(self):
        r = self.task.row()
        if not self.cfg["tests"] or not all(valid(cmd) for cmd in self.cfg["tests"]):
            raise ValueError(f"Configure tests in {self.home / 'config.toml'}")
        self.workspace.create(self.root, r["base"])
        self.workspace.check_head(r["sha"])
        self.task.save(state="PLAN")
        spec = self.plan(r)
        level = r["level"]
        roles = ["qa", "reviewer"] if level >= 2 else ["reviewer"] if level else []
        while True:
            r = self.task.row()
            sha = r["sha"]
            self.workspace.check_head(sha)
            if not r["pending"]:
                n = r["attempt"] + 1
                if n > self.cfg["attempts"]:
                    raise ValueError("Attempt limit reached")
                context = dict(spec=json.loads(spec), feedback=r["feedback"])
                if n == 3:
                    self.reserve("gpt")
                    coordinator = Agent("coordinator")
                    result = coordinator.validate(
                        self.gpt(coordinator.prompt(**context))
                    )
                    context["feedback"] += "\nDiagnosis: " + result["diagnosis"]
                developer = Agent("developer")
                prompt = developer.prompt(**context)
                model = "gpt" if n >= 4 else "deepseek"
                self.reserve(model)
                self.task.save(state="DEV", attempt=n)
                if model == "gpt":
                    self.gpt("Implement: " + prompt, True)
                else:
                    request = self.folder / "request.md"
                    request.write_text(prompt)
                    execute(
                        [*self.cfg["developer"], str(request)],
                        self.tree,
                        timeout=self.cfg["timeout"],
                    )
                sha = self.workspace.commit(sha, commit_message(spec, self.id, n))
                files = self.workspace.git(
                    "diff", "--name-only", r["base"], sha
                ).splitlines()
                if files:
                    developer.validate({"files": files})
                self.task.save(sha=sha, pending=1)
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
            self.reserve(*(["gpt"] * len(roles)))
            reports = review(
                roles, lambda role, prompt: self.gpt(prompt), spec, r["base"], sha, logs
            )
            self.workspace.check_head(sha)
            record(self.folder, sha, logs, reports)
            if all(item["approved"] for item in reports.values()):
                self.task.save(
                    state="HUMAN" if level == 3 else "READY", feedback="", pending=0
                )
                return
            self.task.save(feedback=json.dumps(reports, ensure_ascii=False), pending=0)

    def run(self, action, approval=None):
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
                        "Requires READY or human approval via --approve SHA for L3"
                    )
                self.workspace.check_head(row["sha"])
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
                    return True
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
