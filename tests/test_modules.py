"""Test agent contracts, workflow rules and provider selection in isolation."""

import json
import tempfile
import unittest
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from src.squad.orchestrator.workflow import Workflow
from src.squad.providers.router import Providers
from src.squad.registry import Agent
from src.squad.storage.specification import load
from src.squad.validation.gates import review


class Modules(unittest.TestCase):
    """Verify module behavior without invoking external models."""

    def setUp(self):
        """Allocate a temporary configuration directory for each test."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)

    def test_contracts(self):
        """Reject missing inputs, malformed verdicts and invalid role names."""
        for name in ("qa", "reviewer", "security", "documenter"):
            agent = Agent(name)
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    agent.prompt(spec={})
                for invalid in (
                    {"approved": 1, "evidence": ["ok"]},
                    {"approved": True, "evidence": [" "]},
                    [],
                ):
                    with self.assertRaises(ValueError):
                        agent.validate(invalid)
        with self.assertRaises(ValueError):
            Agent("../other")

    def test_levels(self):
        """Check reviewer counts and human approval defaults at every level."""
        for level in range(4):
            flow = Workflow.load(level, self.home)
            self.assertEqual(len(flow.parallel_reviews), level)
            self.assertEqual(flow.human_approval, level == 3)

    def test_cannot_weaken_critical(self):
        """Ensure overrides cannot bypass critical checks or grant reviewers write access."""
        from dataclasses import replace

        flow = Workflow.load(3, self.home)
        for change in [
            {"human_approval": False},
            {"parallel_reviews": ["qa", "reviewer"]},
            {"parallel_reviews": flow.parallel_reviews + ["developer"]},
            {"planner": "developer"},
        ]:
            with self.assertRaises(ValueError):
                replace(flow, **change).check(3)

    def test_parallel_review(self):
        """Require all three reviewers to start before any can finish."""
        barrier = Barrier(3, timeout=5)

        def invoke(role, prompt):
            """Synchronize simulated reviewers and return an approving verdict."""
            self.assertIn(role + ".", prompt)
            barrier.wait()
            return '{"verdict":"APPROVED","summary":"Result file created","criteria":[{"id":"AC01","status":"PASS","expected":"Output file exists","observed":"test -f result exited successfully","evidence":["T1"]}],"limitations":[],"findings":[],"requires_human_review":false}'

        roles = ["qa", "reviewer", "security"]
        reports = review(
            roles,
            invoke,
            '{"criteria":["first"]}',
            "base",
            "sha",
            [[["test", "-f", "result"], ""]],
        )
        self.assertEqual(list(reports), roles)

    def test_evidence_count(self):
        """Reject reports with fewer evidence entries than criteria."""
        with self.assertRaises(ValueError):
            review(
                ["qa"],
                lambda *_: (
                    '{"verdict":"APPROVED","summary":"Result file created","criteria":[{"id":"AC01","status":"PASS","expected":"Output file exists","observed":"test -f result exited successfully","evidence":["T1"]}],"limitations":[],"findings":[],"requires_human_review":false}'
                ),
                '{"criteria":["a","b"]}',
                "base",
                "sha",
                [],
            )

    def test_provider_permissions(self):
        """Verify sandbox modes, model selection and invalid provider rejection."""
        cfg = {
            "timeout": 3,
            "models": {"reviewer": "test-model"},
            "providers": {"developer": "codex"},
        }
        router = Providers(cfg, self.home)
        with patch("src.squad.providers.codex.execute") as execute:
            for role in (
                "architect",
                "coordinator",
                "qa",
                "reviewer",
                "security",
                "documenter",
                "developer",
                "escalation",
            ):
                router.invoke(role, "text")
                cmd = execute.call_args.args[0]
                self.assertEqual(
                    cmd[cmd.index("--sandbox") + 1],
                    "workspace-write"
                    if role in ("developer", "escalation")
                    else "read-only",
                )
                self.assertEqual("test-model" in cmd, role == "reviewer")
        for bad in ("deepseek", "unknown"):
            cfg["providers"]["qa"] = bad
            with self.assertRaises(ValueError):
                router.invoke("qa", "test")

    def test_legacy_spec(self):
        """Confirm that older specifications load with English field names."""
        path = self.home / "spec.json"
        path.write_text('{"criterios":["a"],"objetivo":"x"}')
        self.assertEqual(json.loads(load(path)), {"criteria": ["a"], "objective": "x"})
