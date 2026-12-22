"""Exercise CLI workflows with temporary Git repositories and fake agents."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1] / "squad"


class Workflow(unittest.TestCase):
    """Test the task lifecycle through the command-line interface."""

    def setUp(self):
        """Create a clean repository with local test commands and simulated providers."""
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
            .replace("# developer = [", 'developer = ["dev"] #')
            .replace('# developer = "script"', 'developer = "script"')
        )
        self.fake("dev", "echo ok >> result")
        self.fake(
            "codex",
            """case "$(cat)" in
            *Write*SDD*) echo '{"risks":[],"questions":[],"rollback":"revert","verification":["test result"],"objective":"x","scope":"x","constraints":"x","commit":"feat: add task filtering","criteria":["ok"]}' ;;
            *) echo '{"verdict":"APPROVED","summary":"Result file created","criteria":[{"id":"AC01","status":"PASS","expected":"Output file exists","observed":"test -f result exited successfully","evidence":["T1"]}],"limitations":[],"findings":[],"requires_human_review":false}' ;;
        esac""",
        )
        self.fake("gh", "exit 99")

    def fake(self, name, body):
        """Install a temporary executable in the test command path."""
        path = self.root / name
        path.write_text("#!/bin/sh\n" + body + "\n")
        path.chmod(0o755)

    def call(self, *args, fail=False):
        """Run a command and assert its expected success or failure."""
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
        """Verify parallel execution, isolation and publication safeguards."""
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
        """Resume a budget-blocked review without repeating development."""
        original = self.config.read_text()
        self.config.write_text(original.replace("5.0", "0.65"))
        self.call(CLI, "run", "endpoint", fail=True)
        self.assertIn("BLOCKED", self.call(CLI, "status"))
        self.config.write_text(original)
        self.assertIn("READY", self.call(CLI, "resume", "1"))
        self.assertEqual((self.home / "1/src/result").read_text(), "ok\n")

    def test_retry(self):
        """Check that a failed test triggers a corrective commit."""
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
        """Verify that QA rejection causes another implementation and review cycle."""
        self.fake(
            "codex",
            (self.root / "codex")
            .read_text()
            .replace(
                "            *) echo",
                """*qa.*) if test "$(wc -l < result)" -eq 1; then
              echo '{"verdict":"REJECTED","summary":"Missing second line","criteria":[{"id":"AC01","status":"FAIL","expected":"Two rows","observed":"Only one row appears","evidence":["D1"]}],"limitations":[],"findings":[],"requires_human_review":false}'
            else echo '{"verdict":"APPROVED","summary":"Result file created","criteria":[{"id":"AC01","status":"PASS","expected":"Output file exists","observed":"test -f result exited successfully","evidence":["T1"]}],"limitations":[],"findings":[],"requires_human_review":false}'; fi ;;
            *) echo""",
            ),
        )
        self.call(CLI, "run", "endpoint")
        self.assertIn("READY L2 2", self.call(CLI, "status"))
        self.assertEqual(len(list((self.home / "1").glob("*-*.json"))), 2)

    def test_invalid_report(self):
        """Block publication when an agent returns incomplete evidence."""
        self.fake(
            "codex",
            (self.root / "codex").read_text().replace('["T1"]', "[]"),
        )
        self.assertIn("Invalid report", self.call(CLI, "run", "endpoint", fail=True))
        self.assertIn("BLOCKED", self.call(CLI, "status"))

    def test_stale_critical_approval(self):
        """Restore missing security evidence before pushing the approved revision."""
        import json

        self.call(CLI, "run", "payment", "--level", "0")
        folder = self.home / "1"
        path = next(folder.glob("*-*.json"))
        report = json.loads(path.read_text())
        sha = report["sha"]
        del report["reports"]["security"]
        path.write_text(json.dumps(report))
        self.assertIn(
            "Resume", self.call(CLI, "draft", "1", "--approve", sha, fail=True)
        )
        self.assertIn("HUMAN", self.call(CLI, "resume", "1"))
        self.assertEqual((folder / "src/result").read_text(), "ok\n")
        self.assertEqual(len(list(folder.glob("*-*.json"))), 2)
        remote = self.root / "remote.git"
        self.call("git", "init", "--bare", str(remote))
        self.call("git", "remote", "add", "origin", str(remote))
        self.fake("gh", 'test "$1 $2 $3" = "pr create --draft"')
        self.call(CLI, "draft", "1", "--approve", sha)
        self.assertIn("DRAFT", self.call(CLI, "status"))
        self.assertEqual(
            self.call(
                "git", "--git-dir", str(remote), "rev-parse", "refs/heads/squad/1"
            ).strip(),
            sha,
        )

    def test_optional_documenter(self):
        """Include a documentation reviewer through a local workflow override."""
        import json

        override = self.home / "workflows"
        override.mkdir()
        source = (CLI.parent / "workflows/standard.toml").read_text()
        (override / "standard.toml").write_text(
            source.replace("'reviewer'", "'reviewer','documenter'")
        )
        self.call(CLI, "run", "endpoint")
        report = json.loads(next((self.home / "1").glob("*-*.json")).read_text())
        self.assertIn("documenter", report["reports"])

    def test_escalation(self):
        """Verify diagnosis on attempt three and provider escalation on attempt four."""
        self.fake("dev", "echo attempt >> marker")
        self.fake(
            "codex",
            (self.root / "codex")
            .read_text()
            .replace(
                "            *) echo",
                """            coordinator.*) echo '{"diagnosis":"missing file","action":"RETRY","verification":"check result"}' ;;
            developer.*) touch result ;;
            *) echo""",
            ),
        )
        self.call(CLI, "run", "typo")
        self.assertIn("READY L0 4", self.call(CLI, "status"))
        self.assertIn("missing file", (self.home / "1/request.md").read_text())

    def test_issue(self):
        """Queue a GitHub issue using the simulated CLI and classify its risk."""
        self.fake("gh", 'echo \'{"title":"Payment","body":"change"}\'')
        self.call(CLI, "run", "--issue", "42", "--enqueue")
        self.assertIn("QUEUED L3", self.call(CLI, "status"))

    def test_blocked_review_resume(self):
        """Retry missing evidence without invoking the developer a second time."""
        original = (self.root / "codex").read_text()
        blocked = (
            original.replace('"APPROVED"', '"BLOCKED"')
            .replace('"PASS"', '"BLOCKED"')
            .replace('"limitations":[]', '"limitations":["Missing fixture"]')
            .replace('["T1"]', "[]")
        )
        self.fake("codex", blocked)
        self.assertIn("Missing fixture", self.call(CLI, "run", "endpoint", fail=True))
        self.assertIn("BLOCKED L2 1", self.call(CLI, "status"))
        self.fake("codex", original)
        self.assertIn("READY", self.call(CLI, "resume", "1"))
        self.assertEqual((self.home / "1/src/result").read_text(), "ok\n")

    def test_planning_question(self):
        """Prevent implementation while a product decision is missing."""
        self.fake(
            "codex",
            (self.root / "codex")
            .read_text()
            .replace('"questions":[]', '"questions":["Which rounding rule?"]'),
        )
        self.assertIn(
            "Which rounding rule?", self.call(CLI, "run", "endpoint", fail=True)
        )
        self.assertIn("BLOCKED L2 0", self.call(CLI, "status"))
        self.assertFalse((self.home / "1/src/result").exists())

    def test_sensitive_context_and_handoff(self):
        """Check the file delivered to the developer and the recorded Git outcome."""
        self.call(CLI, "run", "Implement Go payment API")
        folder = self.home / "1"
        prompt = (folder / "request.md").read_text()
        self.assertIn("Payment processing", prompt)
        self.assertIn("Go service changes", prompt)
        self.assertNotIn("React Native", prompt)
        sha = self.call("git", "-C", str(folder / "src"), "rev-parse", "HEAD").strip()
        self.assertIn(sha, (folder / "implementation-1.md").read_text())

    def test_changed_plan_invalidates_approval(self):
        """Keep draft publication blocked after a specification edit."""
        self.call(CLI, "run", "endpoint")
        path = self.home / "1/spec.json"
        path.write_text(path.read_text().replace('"ok"', '"different"'))
        self.assertIn("Resume", self.call(CLI, "draft", "1", fail=True))

    def test_doctor_and_repeated_init(self):
        """Local diagnostics and reinitialization preserve operator settings."""
        settings = self.config.read_text()
        self.call(CLI, "init")
        self.assertEqual(self.config.read_text(), settings)
        self.assertIn("Local checks passed", self.call(CLI, "doctor"))
        self.config.write_text(
            settings.replace('["test","-f","result"]', '["missing-squad-test-command"]')
        )
        self.assertIn("Missing executable", self.call(CLI, "doctor", fail=True))
        self.assertFalse((self.home / "1").exists())
