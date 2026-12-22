"""Exercise prompt selection and review policy with controlled artifacts."""

import json
import tempfile
import unittest
from pathlib import Path

from src.squad.context import ROOT, TOPICS, Context, detect
from src.squad.orchestrator.router import risk
from src.squad.registry import Agent
from src.squad.validation.verdict import decision, validate


class Selection(unittest.TestCase):
    """Check what reaches the agent for representative repositories."""

    def setUp(self):
        """Provide isolated repository signals and local memory."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.home = self.root / "state"
        self.home.mkdir()

    def context(self, task, limit=6000):
        """Build context with an explicit allowance."""
        return Context(self.root, task, {"context_chars": limit}, self.home)

    def test_financial_api(self):
        """Prioritize payment rules and the service language over unrelated skills."""
        (self.root / "go.mod").touch()
        ctx = self.context("Corrigir pagamento duplicado na API")
        prompt = Agent("developer").prompt(context=ctx, spec={}, feedback="")
        for text in (
            "Payment processing",
            "Monetary calculations",
            "Go service changes",
            "Duplicate",
            "Api checks",
        ):
            self.assertIn(text.lower(), prompt.lower())
        self.assertNotIn("React Native", prompt)
        self.assertIn("Privacy checks", ctx.select("security"))
        self.assertNotIn("Api checks", ctx.select("security"))

    def test_mobile_manifest(self):
        """Avoid web defaults when React is a native peer dependency."""
        (self.root / "package.json").write_text(
            json.dumps(
                {
                    "dependencies": {"react": "1", "react-native": "1", "expo": "1"},
                    "devDependencies": {"typescript": "1"},
                }
            )
        )
        ctx = self.context("Fix offline mobile navigation")
        self.assertEqual(set(ctx.extra), {"typescript", "react-native", "expo"})
        self.assertIn("Mobile checks", ctx.select("qa"))
        self.assertNotIn("React browser", ctx.select("qa"))
        self.assertNotIn("Frontend checks", ctx.select("qa"))

    def test_monorepo(self):
        """Use only the nested project named by the user."""
        for name, file in (("web", "tsconfig.json"), ("api", "go.mod")):
            d = self.root / "packages" / name
            d.mkdir(parents=True)
            (d / file).touch()
        ctx = self.context("Change packages/api/handlers")
        self.assertEqual(ctx.extra, ["go"])

    def test_selective_memory(self):
        """Exclude unrelated notes and omit sections that do not fit."""
        lessons = self.home / "lessons"
        lessons.mkdir()
        (lessons / "python.md").write_text("Use the async fixture")
        (lessons / "go.md").write_text("Unrelated note")
        (self.home / "memory.md").write_text("m" * 200)
        ctx = self.context("Fix Python bug")
        self.assertIn("Use the async fixture", ctx.select("developer"))
        self.assertNotIn("Unrelated note", ctx.select("developer"))
        self.assertNotIn("Use the async fixture", ctx.select("security"))
        self.assertEqual(self.context("Python", 100).memory, "")
        for limit in (0, 3, 200, 600, 1500):
            small = self.context("Fix Python API bug", limit)
            self.assertLessEqual(
                len(small.select("architect")) + len(small.memory), limit
            )
            self.assertLessEqual(len(small.select("developer")), limit)
        with self.assertRaises(ValueError):
            self.context("task", -1)

    def test_empty_budget(self):
        """Retain the mandatory contract when optional context is disabled."""
        ctx = self.context("payment", 0)
        self.assertEqual(ctx.select("qa"), "")
        prompt = Agent("qa").prompt(
            context=ctx, spec={}, artifacts={}, base="abc", sha="def"
        )
        self.assertIn("requires_human_review", prompt)
        self.assertIn("AC01", prompt)

    def test_manifest_boundaries(self):
        """Ignore malformed package data and symlinked manifests."""
        (self.root / "package.json").write_text("{invalid")
        (self.root / "go.mod").symlink_to(self.root / "package.json")
        self.assertFalse(detect(self.root))
        self.assertEqual(self.context("Go to account settings").primary, [])

    def test_catalog(self):
        """Ensure every bundled skill has a route and can reach an actual prompt."""
        self.assertEqual(
            set(TOPICS), {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
        )
        for name in TOPICS:
            task = {"go": "Golang", "financial-operations": "saldo"}.get(name, name)
            with self.subTest(name=name):
                ctx = self.context(task)
                self.assertIn(name, ctx.primary)
                body = (
                    (ROOT / "skills" / name / "SKILL.md")
                    .read_text()
                    .split("---", 2)[2]
                    .strip()
                )
                self.assertIn(body, ctx.select("developer"))
        for task in ("PIX", "refund", "login", "ledger"):
            self.assertEqual(risk(task), 3)


class Decisions(unittest.TestCase):
    """Challenge review claims with mismatched references and findings."""

    def setUp(self):
        """Start from an approval backed by a successful file assertion."""
        self.data = json.loads(
            '{"verdict":"APPROVED","summary":"Result file created","criteria":[{"id":"AC01","status":"PASS","expected":"Output file exists","observed":"test -f result exited successfully","evidence":["T1"]}],"limitations":[],"findings":[],"requires_human_review":false}'
        )
        self.row = self.data["criteria"][0]
        self.finding = {
            "file": "result",
            "line": 1,
            "severity": "P1",
            "category": "logic",
            "description": "Wrong total",
            "recommendation": "Reconcile totals",
        }

    def outcome(self, role="qa"):
        """Run the same contract and policy checks as a live review."""
        report = Agent(role).validate(self.data)
        validate(
            role,
            report,
            ["Output file exists"],
            [[["test", "-f", "result"], ""]],
            ["result"],
        )
        return decision({role: report}, False)

    def test_fake_evidence(self):
        """Reject missing, generic and nonexistent artifact references."""
        for refs in ([], ["Everything looks good"], ["T0"], ["T2"], ["D2"], ["D1"]):
            self.row["evidence"] = refs
            with self.assertRaises(ValueError):
                self.outcome()
        self.assertEqual(self.outcome("reviewer"), "READY")

    def test_wrong_id_and_status(self):
        """Prevent an approval from masking a missing or failed criterion."""
        self.row["id"] = "AC02"
        with self.assertRaises(ValueError):
            self.outcome()
        self.row.update(id="AC01", status="FAIL")
        with self.assertRaises(ValueError):
            self.outcome()
        self.data["verdict"] = "REJECTED"
        self.assertEqual(self.outcome(), "REJECTED")

    def test_severity(self):
        """Reject severe findings and demand a reason and approval for P2."""
        self.data["findings"] = [self.finding]
        for severity in ("P0", "P1", "P2", "UNKNOWN"):
            self.finding["severity"] = severity
            with self.assertRaises(ValueError):
                self.outcome()
        for severity in ("P3", "NIT"):
            self.finding["severity"] = severity
            self.assertEqual(self.outcome(), "READY")
        self.finding["severity"] = "P2"
        self.data["requires_human_review"] = True
        with self.assertRaises(ValueError):
            self.outcome()
        self.data["limitations"] = ["Manual reconciliation needed"]
        self.assertEqual(self.outcome(), "HUMAN")
        self.finding["file"] = "missing.py"
        with self.assertRaises(ValueError):
            self.outcome()

    def test_blocked_precedence(self):
        """Stop retries when a reviewer cannot access a required fixture."""
        self.row.update(status="BLOCKED", evidence=[])
        self.data["verdict"] = "BLOCKED"
        with self.assertRaises(ValueError):
            self.outcome()
        self.data["limitations"] = ["Missing fixture"]
        self.assertEqual(self.outcome(), "BLOCKED")
        self.assertEqual(
            decision({"qa": self.data, "reviewer": {"verdict": "REJECTED"}}, False),
            "BLOCKED",
        )
