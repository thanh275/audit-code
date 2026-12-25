"""Run against synthetic data in a disposable home directory."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills/audit-code/scripts/audit.py"


class SkillTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.project = self.home / "example"
        self.project.mkdir()
        (self.project / "hello.py").write_text("raise SystemExit(77)\n")
        (self.project / ".env").write_text("fixture-only\n")

    def cli(self, *args, code=0):
        result = subprocess.run([sys.executable, "-I", "-B", CLI, *args],
                                env=dict(os.environ, HOME=str(self.home)),
                                cwd=self.home, text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stderr)
        return result.stdout.strip()

    def start(self, action="1B", depth="2A"):
        return Path(self.cli("start", "--root", self.project, "--choice", action, depth, "3A", "4A", "5A", "6A", "7B", "8B"))

    def test_all_choices(self):
        for a in "ABC":
            for b in "ABC":
                run = self.start("1" + a, "2" + b)
                self.assertTrue(run.is_relative_to(self.home))
                self.assertFalse(run.is_relative_to(self.project))
                self.cli("render", "--run", run)
                result = json.loads(self.cli("validate", "--run", run))
                self.assertEqual(result["checks"], {"NOT_RUN": 24})
                self.assertEqual(result["verified_outputs"], 13 if a == "A" else 14)
                self.assertFalse(any(b"fixture-only" in p.read_bytes()
                                     for p in run.rglob("*") if p.is_file()))

    def test_question_policy(self):
        args = ["start", "--root", self.project, "--choice"]
        for values in ["1A 2A", "1A 2A 3A 4A 5B 6A 7A 8A",
                       "1A 2A 3A 4A 5A 6A 7C 8A", "1B 2A 3B 4A 5A 6A 7B 8B",
                       "1A 2A 3C 4A 5A 6A 7A 8A", "1A 2A 3A 4A 5A 6B 7A 8A",
                       "1B 2B 3A 4C 5C 6A 7B 7B"]:
            self.cli(*args, *values.split(), code=2)
        self.assertFalse((self.home / "AI-DEV").exists())

    def test_routes_and_scope(self):
        (self.project / "spec.md").write_text("Example")
        (self.project / "other.md").write_text("Other")
        (self.project / "index.html").write_text("<html></html>")
        for scope in ("3B", "3C"):
            values = ["1C", "2C", scope, "4C", "5B", "6B", "7C", "8C"]
            run = Path(self.cli("start", "--root", self.project, "--choice", *values,
                                 "--include", "index.html", "--include", "spec.md",
                                 "--document", "spec.md", "--metadata", "index.html"))
            routing = json.loads((run / "state/routes.json").read_text())
            self.assertEqual(routing["documents"], ["spec.md"])
            self.assertEqual(routing["automatic"], [])
            self.assertIn("requirements", routing["host"])
            self.assertNotIn("audit_browser", routing["host"])
            self.assertEqual(json.loads((run / "state/audit.json").read_text())["choice"], values)
            self.assertTrue((self.project / "index.html").exists())

    def test_ui_gate(self):
        (self.project / "index.html").write_text("<button>Test</button>")
        for depth, ui in [("2A", "5A"), ("2B", "5B"), ("2C", "5C")]:
            run = Path(self.cli("start", "--root", self.project, "--choice",
                                 "1B", depth, "3A", "4A", ui, "6A", "7A", "8A"))
            routing = json.loads((run / "state/routes.json").read_text())
            self.assertEqual("audit_browser" in routing["host"], ui != "5A")
            self.assertEqual("isolated-build-test" in routing["host"], depth != "2A")
            self.assertEqual(routing["automatic"], [])
            self.assertFalse((self.project / ".serena").exists())

    def test_drift(self):
        run = self.start("1C")
        self.cli("resume", "--run", run)
        (self.project / "hello.py").write_text("print(42)\n")
        self.cli("resume", "--run", run, code=3)
        self.cli("after", "--run", run)
        self.cli("resume", "--run", run)

    def test_guardrails(self):
        self.cli("start", "--root", self.project, "--choice", "1A", "2D", code=2)
        alias = self.home / "alias"
        alias.symlink_to(self.project)
        self.cli("start", "--root", alias, "--choice", "1A", "2A", "3A", "4A", "5A", "6A", "7A", "8A", code=2)
        run = self.start()
        self.cli("after", "--run", run, code=2)
        self.cli("render", "--run", run)
        (run / "00_TONG_QUAN.html").write_text("changed")
        self.cli("validate", "--run", run, code=2)


if __name__ == "__main__":
    unittest.main()
