"""Verify fork defaults, local adaptation and compatibility with prior releases."""

import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

from src.squad.cli import TEMPLATE
from src.squad.context import Context
from src.squad.orchestrator.budget import rate
from src.squad.orchestrator.router import risk
from src.squad.providers.router import Providers


class Portability(unittest.TestCase):
    """Exercise provider selection and project policy without invoking models."""

    def setUp(self):
        """Load the same settings copied by squad init."""
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.cfg = tomllib.loads(TEMPLATE.read_text())

    def test_single_provider(self):
        """A new fork needs no private developer script."""
        router = Providers(self.cfg, self.home)
        for role in ("architect", "developer", "escalation", "qa", "security"):
            self.assertEqual(router.command(role), ["codex"])
        self.assertNotIn("developer", self.cfg)

    def test_old_settings(self):
        """Existing file adapters and price estimates remain usable."""
        old = {"developer": ["dev"], "gpt_usd": 0.25, "deepseek_usd": 0.05}
        router = Providers(old, self.home)
        self.assertEqual(router.command("developer"), ["dev"])
        self.assertEqual(rate(old, router.route("developer")), 0.05)
        self.assertEqual(rate(old, router.route("qa")), 0.25)
        old["providers"] = {"developer": "deepseek"}
        self.assertEqual(router.command("developer"), ["dev"])

    def test_commands(self):
        """A missing reader must never fall back to a writable command."""
        self.cfg.update(providers={"default": "command"}, write_command=["writer"])
        router = Providers(self.cfg, self.home)
        with self.assertRaisesRegex(ValueError, "read_command"):
            router.invoke("security", "prompt")
        self.cfg["read_command"] = ["reader"]
        with patch("src.squad.providers.router.execute") as run:
            for role, binary in (
                ("qa", "reader"),
                ("developer", "writer"),
                ("escalation", "writer"),
            ):
                router.invoke(role, "prompt")
                self.assertEqual(
                    run.call_args.args[:3], ([binary, role], self.home, "prompt")
                )

    def test_project_policy(self):
        """Use custom domain guidance without disabling built-in safety rules."""
        folder = self.home / "skills/inventory"
        folder.mkdir(parents=True)
        (folder / "SKILL.md").write_text("Check reservation expiry.")
        self.cfg.update(
            project_skills={"inventory": ["stock level"]}, disabled_skills=["python"]
        )
        ctx = Context(self.home, "Update stock level in Python", self.cfg, self.home)
        self.assertIn("reservation expiry", ctx.select("developer"))
        self.assertNotIn("python", ctx.primary)
        self.assertEqual(
            Context(self.home, "Other", self.cfg, self.home).select("developer"), ""
        )
        self.assertEqual(risk("Update stock level", ["stock level"]), 3)
        self.assertEqual(risk("payment", []), 3)
        self.cfg["project_skills"] = {"../outside": ["test"]}
        with self.assertRaises(ValueError):
            Context(self.home, "test", self.cfg, self.home)
