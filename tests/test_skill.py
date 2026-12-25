"""Portable tests for a private, disposable home. No real projects and no external test frameworks."""

import contextlib
import csv
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / "skills/audit-code/scripts/audit.py"
sys.path.insert(0, str(CLI.parent))
from choices import PRESETS, VERSION, select
from contracts import validate_sql
from inventory import git_exe
from isolate import Client
from ledger import exclusive
from scenarios import expand, validate

DEFAULT = "1A 2A 3A 4A 5A 6A 7A 8C 9B 10A 11B 12A 13C 14B 15C".split()


def choice(codes):
    items = DEFAULT.copy()
    for code in codes.split():
        items[int(code[:-1]) - 1] = code
    return items


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data, encoding="utf-8")
    return path


class SkillTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.project = self.home / "ví dụ"
        self.project.mkdir()
        self.input = write(self.project / "hello.py", "raise SystemExit(77)\n")
        write(self.project / ".env", "fixture-only\n")
        self.env = dict(
            os.environ, HOME=str(self.home), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"
        )

    def cli(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-IB", CLI, *map(str, args)],
            env=self.env,
            cwd=self.home,
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, code, (args[0], result.stderr[:450], result.stdout[:270]))
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout.strip()

    def start(self, codes="", *flags, code=0):
        args = ["start", "--root", self.project, "--choice", *choice(codes)]
        return Path(self.cli(*args, *flags, code=code))

    def act(self, run, op, *flags, code=0):
        return self.cli(op, "--run", run, *flags, code=code)

    def info(self, run, op="status", *flags, code=0):
        return json.loads(self.act(run, op, *flags, code=code))

    def sql(self, run, sql, args=()):
        with contextlib.closing(sqlite3.connect(run / "audit.sqlite3")) as db:
            return db.execute(sql, args).fetchall()

    def test_presets(self):
        q = json.loads(self.cli("questions"))
        self.assertEqual(q["version"], VERSION)
        self.assertEqual(list(q["presets"]), [*PRESETS, "CUSTOM"])
        self.assertEqual(len(q["questions"]), 15)
        for preset, text in PRESETS.items():
            self.assertEqual(select(preset, None), text.split())
            self.assertEqual(select("CUSTOM", text.split()), text.split())
        for wrong in (["1A", "2B"], ["1A"] * 15, ["1A"] + DEFAULT[1:-1] + ["15X"]):
            self.cli("start", "--root", self.project, "--choice", *wrong, code=2)
        for invalid in ("5B", "10B", "7C", "3B", "3C", "6C", "13A", "13B", "12B"):
            self.start(invalid, code=2)
        self.start("", "--sample", 1, code=2)
        self.start("", "--exclude", "../outside", code=2)
        self.start("", "--git-ref", "--help", code=2)
        self.start("", "--batch", "0", code=2)
        self.assertFalse((self.home / "AI-DEV").exists())

    def test_authority_and_depth(self):
        for auth in "ABC":
            for depth in "ABC":
                run = self.start("1" + auth + " 2" + depth)
                self.assertTrue(run.is_relative_to(self.home) and not run.is_relative_to(self.project))
                self.act(run, "render")
                result = self.info(run, "validate")
                self.assertEqual(result["verified_outputs"], 24)
                self.assertEqual(result["audit"], "PARTIAL")
                self.assertIsNone(result["accepted"])
                self.assertEqual(self.sql(run, "SELECT count(*) FROM work WHERE kind='check'"), [(25,)])
                self.assertFalse(
                    any(b"fixture-only" in p.read_bytes() for p in run.rglob("*") if p.is_file())
                )
                self.assertEqual(self.input.read_text(), "raise SystemExit(77)\n")
                self.assertEqual((run / "suggestions.json").exists(), depth != "A")
                if auth != "C":
                    self.act(run, "edit-begin", code=2)
                if depth == "A":
                    self.act(run, "queue", code=2)
                    write(
                        run / "evidence.json",
                        json.dumps(
                            [
                                dict(
                                    kind="check",
                                    id="AUD-17",
                                    status="PASS",
                                    evidence="Not allowed here",
                                )
                            ]
                        ),
                    )
                    self.act(run, "record", code=2)

    def test_routes_and_scope(self):
        write(self.project / "spec.md", "# Item\n")
        write(self.project / "other.md", "# Other\n")
        write(self.project / "index.html", "<button>OK</button>")
        for ui in ("5A", "5B", "5C"):
            run = self.start(
                "1C 2C 3B " + ui + " 6B 7C 10C 13B",
                "--include",
                "spec.md",
                "--include",
                "index.html",
                "--document",
                "spec.md",
                "--platform",
                "web",
                "--platform",
                "cli",
            )
            routes = json.loads((run / "state/routes.json").read_text())
            tasks = {r["id"] for r in routes["host"]}
            self.assertEqual(routes["platforms"], ["cli", "web"])
            self.assertEqual("approved-device" in tasks, ui == "5C")
            self.assertEqual("audit_browser" in tasks, ui != "5A")
            self.assertIn("requirements", tasks)
            self.assertEqual(self.info(run)["files"]["read"], 2)
            self.assertIn("spec.md", self.info(run, "pending", "--kind", "requirement")[0]["id"])
        self.start("3B", "--include", "absent", code=2)
        self.assertEqual(len(json.loads(self.cli("runs"))), 3)

    def test_permissions_links_and_binary(self):
        alias = self.home / "alias"
        alias.symlink_to(self.project)
        self.cli("start", "--root", alias, "--preset", "QUICK", code=2)
        self.cli("start", "--root", self.home, "--preset", "QUICK", code=2)
        (self.project / "alias").symlink_to(self.home)
        write(self.project / "auth/Login.py", "def login(): return True\n")
        write(self.project / "auth/cache.json", "fixture-only")
        write(self.project / "API.rtf", "fixture-only")
        write(self.project / "private.key", "fixture-only")
        write(self.project / "masked.py", "password = 'synthetic-only'\n")
        write(self.project / "storage" / "data.bin", "ignored")
        (self.project / "invalid.py").write_bytes(b"\x00")
        first = write(self.project / "linked.py", "never-copied")
        os.link(first, self.project / "hard.py")
        run = self.start()
        self.assertEqual(self.info(run)["file_status"], dict(READ=3, META=3, BINARY=1))
        self.assertEqual(self.sql(run, "SELECT clean FROM files WHERE path='masked.py'"), [(0,)])
        self.assertEqual(self.info(run)["omitted"]["symlink"], 1)
        self.act(run, "render")
        for data in (b"never-copied", b"synthetic-only", b"fixture-only"):
            self.assertFalse(
                any(data in file.read_bytes() for file in run.rglob("*") if file.is_file())
            )
        self.assertIn("UTF-8", str(self.info(run, "validate")["limits"]))

    def test_streaming_no_500_limit_and_sample(self):
        huge = write(
            self.project / "large.py", "#" + "x" * 5_100_000 + "\n\ndef last_marker(): return 42\n"
        )
        for n in range(506):
            write(self.project / "mine" / f"{n}.py", "x=1\n")
        write(self.project / "node_modules" / "dep.js", "export const n=1\n")
        mine = self.start("14A", "--batches", 2)
        self.assertEqual(self.info(mine)["files"]["read"], 64)
        self.assertEqual(self.info(mine, "resume")["files"]["read"], 508)
        self.assertEqual(
            self.sql(mine, "SELECT value FROM facts WHERE type='symbol'"), [("last_marker",)]
        )
        self.assertEqual(
            self.sql(mine, "SELECT digest FROM files WHERE path='large.py'"),
            [(hashlib.sha256(huge.read_bytes()).hexdigest(),)],
        )
        sample = self.start("9A", "--sample", 7)
        self.assertEqual(self.info(sample)["files"]["read"], 7)
        self.act(sample, "render")
        self.assertIn("Chỉ khảo sát mẫu", self.info(sample, "accept", code=4)["limits"])
        allfiles = self.start("9C 14C")
        self.assertEqual(self.info(allfiles)["files"]["read"], 509)
        self.assertEqual(self.info(allfiles)["files"]["hashed"], 509)

    def test_transaction_modes_and_impact(self):
        write(self.project / "lib/a.py", "from lib.b import value\n")
        write(self.project / "lib/b.py", "from lib.a import entry\nvalue=2\n")
        write(self.project / "ui/c.py", "from lib.a import entry\n")
        run = self.start("1C 15A", "--batch", 2)
        self.assertEqual(self.info(run)["phase"], "reading")
        self.assertEqual(self.info(run, "resume")["files"]["read"], 2)
        self.act(run, "render", code=2)
        self.act(run, "resume")
        self.act(run, "resume")
        self.assertEqual(self.info(run, "resume")["phase"], "review")
        other = self.start("1C 15B")
        for phase in ("planning", "tools", "review"):
            self.assertEqual(self.info(other, "resume")["phase"], phase)
        with exclusive(run.parent):
            self.act(run, "resume", code=2)
            self.info(run)
        self.act(run, "edit-begin")
        self.act(other, "edit-begin", code=2)
        self.start(code=2)
        write(self.project / "lib/b.py", "value=3\n")
        self.act(run, "edit-end", code=2)
        self.act(run, "after")
        self.assertEqual(self.info(other, "resume", code=3)["drift"]["changed"], 1)
        refreshed = self.info(other, "refresh")
        self.assertEqual(refreshed["changed"], {"changed": 1, "dependent": 2})
        self.assertEqual(
            self.sql(other, "SELECT count(*) FROM changes WHERE rev=2 AND path='hello.py'"), [(0,)]
        )
        self.assertEqual(self.info(other, "resume")["phase"], "tools")
        self.assertEqual(self.info(other, "resume")["phase"], "review")
        self.assertEqual(self.info(other, "resume")["revision"], 2)

    def test_quarantine_requires_a_fresh_approval(self):
        generated = write(self.project / ".DS_Store", "\0\0\0\1Bud1data")
        cache = self.project / "__pycache__/hello.cpython-312.pyc"
        cache.parent.mkdir()
        cache.write_bytes(b"\0\0\r\n" + b"0" * 12)
        previous = write(self.project / "reports/report.md", "Old report")
        normal = self.start()
        self.act(normal, "cleanup-plan", "--file", ".DS_Store", code=2)
        run = self.start("1C 7C")
        self.act(run, "cleanup-plan", "--file", ".DS_Store", code=2)
        self.act(run, "render")
        for name in ("reports/report.md", "hello.py", "../outside", "absent.pyc"):
            self.act(run, "cleanup-plan", "--file", name, code=2)
        approved = self.info(
            run, "cleanup-plan", "--file", ".DS_Store", "--file", cache.relative_to(self.project)
        )
        self.act(run, "quarantine", "--approve", "0" * 64, code=2)
        self.assertTrue(generated.is_file())
        result = self.info(run, "quarantine", "--approve", approved["approve"])
        self.assertFalse(generated.exists() or cache.exists())
        self.assertEqual(result["moved"], 2)
        self.assertTrue((Path(result["destination"]) / ".DS_Store").is_file())
        self.assertEqual(previous.read_text(), "Old report")
        self.assertEqual(self.info(run, "resume")["revision"], 2)

    def test_git_scopes(self):
        binary = git_exe()
        if not binary:
            self.skipTest("No local Git")

        def git(path, *args):
            subprocess.run(
                [
                    binary,
                    "-C",
                    path,
                    "-c",
                    "core.hooksPath=" + os.devnull,
                    "-c",
                    "user.name=Fixture",
                    "-c",
                    "user.email=local@example.invalid",
                    *args,
                ],
                env=self.env,
                check=True,
                capture_output=True,
            )

        git(self.project, "init", "-q")
        write(self.project / "was.py", "def historical(): return 2\n")
        write(self.project / "same.py", "def same(): return 2\n")
        git(self.project, "add", "hello.py", "was.py", "same.py")
        git(self.project, "commit", "-qm", "fixture")
        (self.project / "was.py").unlink()
        write(self.input, "def present(): return 4\n")
        write(self.project / "untracked.py", "def other(): return 1\n")
        run = self.start("3C", "--base", "HEAD", "--git-ref", "HEAD")
        keys = [n for (n,) in self.sql(run, "SELECT path FROM files")]
        self.assertNotIn("same.py", keys)
        self.assertIn("hello.py", keys)
        self.assertIn("untracked.py", keys)
        self.assertTrue(any(n.startswith("@git/") and n.endswith("/was.py") for n in keys))
        self.assertIn(("historical",), self.sql(run, "SELECT value FROM facts WHERE type='symbol'"))
        nested = self.project / "nested"
        nested.mkdir()
        git(nested, "init", "-q")
        write(nested / "tiny.py", "print(3)\n")
        self.assertEqual(self.info(self.start())["omitted"]["nested"], 1)
        approved = self.start("", "--nested", "nested")
        self.assertNotIn("nested", self.info(approved)["omitted"])
        self.assertIn(("nested/tiny.py",), self.sql(approved, "SELECT path FROM files"))
        self.start("3C", "--base", "no-such-branch", code=2)
        self.start("", "--git-ref", "no-such-branch", code=2)

    def test_report_acceptance_and_tampering(self):
        write(self.project / "=2+2.py", "value=2\n")
        run = self.start()
        self.act(run, "render")
        with (run / "03_KIEM_KE.csv").open(encoding="utf-8-sig") as stream:
            self.assertTrue(any(r[0] == "'=2+2.py" for r in csv.reader(stream)))
        result = self.info(run, "accept", code=4)
        self.assertFalse(result["accepted"])
        items = self.info(run, "pending", "--size", 100)
        self.assertEqual(self.info(run, "pending", "--page", 2, "--size", 2), items[2:4])
        records = [
            dict(
                kind=i["kind"],
                id=i["id"],
                status="PASS",
                evidence="Reviewed local sample and source at " + i["id"],
            )
            for i in items
        ]
        extra = [dict(kind="check", id="AUD-25", status="PASS", evidence="Cannot override final gate")]
        write(run / "evidence.json", json.dumps(records + extra))
        self.act(run, "record", code=2)
        self.assertEqual(items, self.info(run, "pending", "--size", 100))
        write(run / "evidence.json", json.dumps(records))
        self.act(run, "record")
        self.act(run, "validate", code=2)
        self.act(run, "render")
        self.assertTrue(self.info(run, "accept")["accepted"])
        doc = write(run / "00_TONG_QUAN.html", "tampered")
        self.act(run, "validate", code=2)
        doc.unlink()
        doc.symlink_to(self.input)
        self.act(run, "render", code=2)
        self.assertEqual(self.input.read_text(), "raise SystemExit(77)\n")

    def test_contract_expansion_and_permitted_engines(self):
        edge = dict(
            engine="python",
            function="inside",
            id="value",
            basis="contract",
            target="hello.py",
            category="logic",
        )
        regular = list(expand(dict(edge, boundary=dict(rule="inside", min=2, max=8))))
        self.assertEqual([c["expect"] for c in regular], [False, True, True, True, True, True, False])
        text = list(expand(dict(edge, boundary=dict(rule="length", min=0, max=3, character="á"))))
        self.assertEqual([len(c["args"][0]) for c in text], [0, 1, 2, 3, 4])
        for bad in [
            dict(edge, boundary=dict(rule="clamp", min=3, max=2)),
            dict(
                edge,
                engine="state",
                model={"start": "a", "edges": [{"from": "b", "to": "c", "steps": [{}]}]},
            ),
        ]:
            with self.assertRaises(ValueError):
                list(expand(bad))
        for codes in ("2A", "2B 10A", "2C 10B"):
            with self.assertRaises(ValueError):
                validate(regular[0], dict(choice=choice(codes), platform=[]))
        validate(regular[0], dict(choice=choice("2B 10C"), platform=[]))
        run = self.start("2B 10C")
        case = regular[0]
        for bad in (
            dict(case, target="../hello.py"),
            dict(case, target=".env"),
            dict(case, command="run"),
            dict(case, include=[".env"]),
        ):
            write(run / "plan.json", json.dumps({"cases": [bad]}))
            self.act(run, "queue", code=2)
        write(run / "plan.json", json.dumps({"cases": [case]}))
        receipt = self.info(run, "queue")
        write(run / "plan.json", json.dumps({"cases": [regular[1]]}))
        self.act(run, "exercise", "--approve", receipt["plan"], code=2)
        self.assertEqual(self.info(run)["cases"], {"NOT_RUN": 1})

    def test_typed_database_steps(self):
        query = {"sql": "SELECT 1", "rows": [[1]]}
        validate_sql({"target": "fixture.sql", "steps": [query, {"reopen": True}]})
        validate_sql({"target": "fixture.sql", "steps": [{"sql": "SELECT 1 WHERE 0", "rows": []}]})
        for step in [
            {"reopen": 1},
            {"sql": []},
            dict(query, rows=[[True]]),
            dict(query, rows=[1]),
            dict(query, params=[2**64]),
            {"sql": "DELETE FROM cart", "count": -1},
            {"sql": "UPDATE cart SET n=1", "raises": None},
        ]:
            with self.subTest(step=step), self.assertRaises(ValueError):
                validate_sql({"target": "fixture.sql", "steps": [query, step]})

    def test_filtered_native_results_and_line_coverage(self):
        run = self.start("2B 10B 13A", "--platform", "ios")

        def ingest(fmt, name, code=0):
            return self.act(
                run,
                "import-results",
                "--format",
                fmt,
                "--platform",
                "ios",
                "--revision",
                1,
                "--file",
                name,
                code=code,
            )

        fixture = write(
            run / "evidence/native.xml",
            '<testsuite tests="2"><testcase/><testcase><skipped/></testcase></testsuite>',
        )
        self.assertEqual(json.loads(ingest("junit", "native.xml"))["status"], "PARTIAL")
        write(fixture, "<testsuite><testcase><failure/></testcase></testsuite>")
        self.assertEqual(json.loads(ingest("junit", "native.xml"))["status"], "FAIL")
        self.act(run, "render")
        self.assertEqual(self.info(run, "validate")["audit"], "FAIL")
        write(fixture, '<testsuite tests="8"><testcase/></testsuite>')
        ingest("junit", "native.xml", 2)
        write(fixture, "<testsuite><system-out>omitted</system-out></testsuite>")
        ingest("junit", "native.xml", 2)
        ingest("junit", "../native.xml", 2)
        write(
            run / "evidence/result.json",
            json.dumps(
                dict(
                    totalTestCount=4,
                    failedTests=0,
                    skippedTests=0,
                    passedTests=4,
                    expectedFailures=0,
                    result="Passed",
                )
            ),
        )
        self.assertEqual(json.loads(ingest("xctest", "result.json"))["status"], "PASS")
        write(run / "evidence/lines.info", "SF:hello.py\nDA:1,3\nDA:1,0\nend_of_record\n")
        self.assertEqual(json.loads(ingest("lcov", "lines.info"))["executed"], 1)
        write(self.input, "print(4)\n")
        ingest("xctest", "result.json", 2)
        self.act(run, "refresh")
        ingest("xctest", "result.json", 2)
        self.assertFalse(self.sql(run, "SELECT 1 FROM work WHERE kind='external' AND status='PASS'"))

    def test_asset_eligibility(self):
        write(self.project / "ui.html", '<html><img src="apple.png"></html>')
        (self.project / "apple.png").write_bytes(b"\x89PNG\r\n\x1a\nfixture")
        self.start("", "--asset", "apple.png", code=2)
        run = self.start("2B 5B 10C", "--asset", "apple.png")
        self.assertEqual(self.info(run)["file_status"], dict(ASSET=1, READ=2))
        self.assertEqual(self.info(run)["files"]["eligible"], 2)
        self.assertEqual(self.info(run, "resume")["revision"], 1)
        plan = json.loads((run / "suggestions.json").read_text())
        self.assertEqual(
            next(r["include"] for r in plan["cases"] if r["engine"] == "web"), ["apple.png"]
        )
        write(run / "plan.json", json.dumps(plan))
        self.assertEqual(self.info(run, "queue")["cases"], 3)

    def test_missing_mcp_and_message_paging(self):
        # Simulate a missing MCP without changing any user configuration or invoking a binary.
        run = self.start("4B", "--batches", 3)
        self.assertEqual(self.info(run)["phase"], "tools")
        probe = """import sys,pathlib
sys.path.insert(0,str(pathlib.Path(sys.argv[1]).parent))
import ledger,dispatch
with ledger.journal(pathlib.Path(sys.argv[2])) as db:
    while dispatch.process(db,{}): pass
"""
        subprocess.run([sys.executable, "-IB", "-c", probe, CLI, run], env=self.env, check=True)
        self.assertEqual(self.info(run)["tool_files"], {"BLOCKED": 3})
        self.assertEqual(self.info(run)["files"]["read"], 1)
        self.act(run, "render")
        self.assertEqual(self.info(run, "validate")["audit"], "PARTIAL")
        with tempfile.TemporaryFile() as pipe:
            payload = "v" * 1_200_000
            pipe.write(json.dumps(dict(id=1, result=payload)).encode() + b"\n")
            pipe.seek(0)
            client = Client(type("Process", (), dict(stdout=pipe))(), 2)
            self.assertEqual(client.receive({1})[1]["result"], payload)
        client = Client(type("Process", (), dict(stdout=None))(), 0)
        with self.assertRaises(subprocess.TimeoutExpired):
            client.receive({1})


if __name__ == "__main__":
    unittest.main()
