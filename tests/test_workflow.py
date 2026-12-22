import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "squad"


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / ".git/squad"
        self.env = dict(
            os.environ,
            PATH=f"{self.root}:{Path(sys.executable).parent}:/usr/bin:/bin",
            GIT_CONFIG_GLOBAL="/dev/null",
        )
        self.call("git", "init", "-q")
        self.call("git", "config", "user.name", "test")
        self.call("git", "config", "user.email", "test@example.org")
        self.call(
            "git", "commit", "--allow-empty", "-m", "chore: initialize test repository"
        )
        self.call(CLI, "init")
        self.config = self.home / "config.toml"
        self.config.write_text(
            self.config.read_text()
            .replace("tests = []", 'tests = [["test","-f","result"]]')
            .replace("developer = [", 'developer = ["dev"] #')
        )
        self.fake("dev", "echo ok >> result")
        self.fake(
            "codex",
            """case "$(cat)" in
            *Write*SDD*) echo '{"objective":"x","scope":"x","constraints":"x","commit":"feat: add task filtering","criteria":["ok"]}' ;;
            *) echo '{"approved":true,"evidence":["ok"]}' ;;
        esac""",
        )
        self.fake("gh", "exit 99")

    def fake(self, name, body):
        path = self.root / name
        path.write_text("#!/bin/sh\n" + body + "\n")
        path.chmod(0o755)

    def call(self, *args, fail=False):
        p = subprocess.run(
            args,
            check=False,
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(bool(p.returncode), fail, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def test_queue(self):
        for task in ["endpoint", "payment"]:
            self.call(CLI, "run", task, "--enqueue")
        self.call(CLI, "start", "--parallel", "2")
        status = self.call(CLI, "status")
        self.assertIn("READY", status)
        self.assertIn("HUMAN", status)
        self.assertFalse((self.root / "result").exists())
        self.assertIn("approval", self.call(CLI, "draft", "2", fail=True))
        (self.home / "1/src/result").write_text("changed")
        self.assertIn("changed", self.call(CLI, "draft", "1", fail=True))

    def test_resume(self):
        original = self.config.read_text()
        self.config.write_text(original.replace("5.0", "0.65"))
        self.call(CLI, "run", "endpoint", fail=True)
        self.assertIn("BLOCKED", self.call(CLI, "status"))
        self.config.write_text(original)
        self.assertIn("READY", self.call(CLI, "resume", "1"))
        self.assertEqual((self.home / "1/src/result").read_text(), "ok\n")

    def test_retry(self):
        self.fake("dev", "if test -f marker; then touch result; else touch marker; fi")
        self.call(CLI, "run", "simple bug")
        self.assertIn("READY L1 2", self.call(CLI, "status"))

        messages = self.call(
            "git", "-C", str(self.home / "1/src"), "log", "-2", "--format=%s"
        )
        self.assertEqual(
            messages.splitlines(),
            [
                "fix: address validation feedback for task #1",
                "feat: add task filtering",
            ],
        )

    def test_qa_reject(self):
        self.fake(
            "codex",
            (self.root / "codex")
            .read_text()
            .replace(
                "            *) echo",
                """*qa.*) if test "$(wc -l < result)" -eq 1; then
              echo '{"approved":false,"evidence":["incomplete"]}'
            else echo '{"approved":true,"evidence":["ok"]}'; fi ;;
            *) echo""",
            ),
        )
        self.call(CLI, "run", "endpoint")
        self.assertIn("READY L2 2", self.call(CLI, "status"))
        self.assertEqual(len(list((self.home / "1").glob("*-*.json"))), 2)

    def test_invalid_report(self):
        self.fake(
            "codex",
            (self.root / "codex")
            .read_text()
            .replace('["ok"]', "[]")
            .replace('"criteria":[]', '"criteria":["ok"]'),
        )
        self.assertIn("Invalid report", self.call(CLI, "run", "endpoint", fail=True))
        self.assertIn("BLOCKED", self.call(CLI, "status"))
