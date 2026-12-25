"""Exercise the actual installed command on fresh, synthetic, disposable fixtures only."""

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path(sys.argv[1]).absolute()
if sys.platform != "darwin" or CLI.name != "audit-code":
    raise SystemExit("Pass the Apple Silicon bundle's bin/audit-code")

TEST_APP = """<!doctype html><html lang="en"><head><title>Offline cart</title>
<meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body><main style="WIDTH"><h1>Shopping cart</h1>
<label for="entry">Item name</label><input id="entry">
<button id="save" type="button">Save</button><output id="message">New</output>
<script src="./cart.js"></script></main></body></html>"""
TEST_SCRIPT = """
const message = document.querySelector('output');
message.textContent = localStorage.getItem('item') || 'New';
document.querySelector('button').onclick = async () => {
  try {
    const res = await fetch('/store',{method:'POST'});
    const item = document.querySelector('input').value;
    localStorage.setItem('item',item);
    message.textContent = (await res.json()).note + item;
  } catch {message.textContent='Offline';}
};
"""
TEST_PY = """def inside(x):
    return 2 <= x < 8

class Cart:
    def __init__(self):
        self.items = 0
    def add(self):
        self.items += 1
    def count(self):
        return self.items
    def clear(self):
        self.items = 0
"""
UNIT_PY = """import unittest
from calc import inside
class Example(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(inside(3))
    def test_boundary(self):
        self.assertTrue(inside(8))
"""


def write(path, name, text):
    (path / name).write_text(text, encoding="utf-8")


def call(*args, code=0):
    result = subprocess.run([CLI, *map(str, args)], text=True, capture_output=True)
    if result.returncode != code:
        raise AssertionError(
            (args[0], code, result.returncode, result.stdout[:430], result.stderr[:430])
        )
    return result.stdout.strip()


def new_app(root):
    write(root, "calc.py", TEST_PY)
    write(root, "test_calc.py", UNIT_PY)
    write(
        root,
        "test_items.py",
        "import pytest\n@pytest.mark.parametrize('qty', [1,2])\ndef test_items(qty): assert qty>0\n",
    )
    write(root, "reference.html", TEST_APP.replace("WIDTH", "max-width:920px"))
    write(root, "visual.html", TEST_APP.replace("WIDTH", "max-width:920px;background:#eef"))
    write(
        root,
        "test_skip.py",
        "import unittest\n@unittest.skip('incomplete')\nclass Sample(unittest.TestCase):\n def test_x(self): pass\n",
    )
    write(root, "index.html", TEST_APP.replace("WIDTH", "width:920px"))
    write(root, "cart.js", TEST_SCRIPT)
    write(root, "cli.py", "print('cart ready')\n")
    write(root, "limit.mjs", "export const clamp = n => Math.min(8,Math.max(n,2));")
    write(
        root,
        "math.test.cjs",
        "require('node:test')('sum',()=>require('node:assert/strict').equal(1+1,2));",
    )
    write(root, "table.sql", "CREATE TABLE items(id INTEGER PRIMARY KEY, amount INTEGER NOT NULL);")
    write(root, "SPEC.md", "# Cart\n- [ ] Valid quantities include both 2 and 8.\n")


def scenario_plan(requirement):
    return [
        dict(
            id="existing",
            engine="pytest",
            target="test_items.py",
            category="unit",
            basis="Two parameterized cases",
        ),
        dict(
            id="theme",
            engine="web",
            target="visual.html",
            category="interface",
            basis="Exact reference pixels",
            include=["reference.html", "cart.js"],
            compare=dict(reference="reference.html", threshold=0, maxPixels=0),
        ),
        dict(
            id="edge",
            engine="python",
            target="calc.py",
            function="inside",
            category="logic",
            basis="Valid quantities are 2 through 8 inclusive",
            boundary={"min": 2, "max": 8, "rule": "inside"},
            covers=[dict(kind="requirement", id=requirement)],
            related=["SPEC.md"],
        ),
        dict(
            id="unit",
            engine="unittest",
            category="unit",
            target="test_calc.py",
            include=["calc.py"],
            basis="Existing assertions",
        ),
        dict(
            id="cart",
            engine="state",
            category="integration",
            target="calc.py",
            factory="Cart",
            model=dict(
                start="empty",
                edges=[
                    {
                        "from": "empty",
                        "to": "full",
                        "steps": [dict(function="add", expect=None), dict(function="count", expect=1)],
                    },
                    {
                        "from": "full",
                        "to": "empty",
                        "steps": [
                            dict(function="clear", expect=None),
                            dict(function="count", expect=0),
                        ],
                    },
                    {
                        "from": "full",
                        "to": "full",
                        "steps": [dict(function="add", expect=None), dict(function="count", expect=2)],
                    },
                ],
            ),
            basis="Cart add, clear, repeat",
        ),
        dict(id="node", engine="node-test", category="unit", target="math.test.cjs", basis="Node test"),
        dict(
            id="js",
            engine="javascript",
            category="logic",
            target="limit.mjs",
            function="clamp",
            basis="Clip quantities to 2 and 8",
            boundary={"min": 2, "max": 8, "rule": "clamp"},
        ),
        dict(
            id="cli",
            engine="python-cli",
            category="functional",
            target="cli.py",
            exit=0,
            stdout="cart ready\n",
            basis="CLI exact output",
        ),
        dict(
            id="data",
            engine="sqlite",
            category="consistency",
            target="table.sql",
            basis="Rollback, constraint, reopen",
            steps=[
                dict(sql="INSERT INTO items VALUES(?,?)", params=[1, 3], count=1),
                dict(sql="BEGIN"),
                dict(sql="UPDATE items SET amount=7 WHERE id=1", count=1),
                dict(sql="ROLLBACK"),
                dict(sql="INSERT INTO items VALUES(1,8)", raises="IntegrityError"),
                dict(reopen=True),
                dict(sql="SELECT * FROM items ORDER BY id", rows=[[1, 3]]),
            ],
        ),
        dict(
            id="web",
            engine="web",
            category="recovery",
            target="index.html",
            include=["cart.js"],
            basis="Preserve the input after loss of connectivity and re-open after save",
            responses=[dict(method="POST", path="/store", status=200, json=dict(note="Added "))],
            viewports=[[375, 812], [1280, 800]],
            maxLoadMs=30000,
            visual=True,
            steps=[
                dict(action="fill", selector="input", value="Pear"),
                dict(action="disconnect"),
                dict(action="click", selector="#save"),
                dict(action="text", selector="#message", value="Offline"),
                dict(action="reconnect"),
                dict(action="click", selector="#save"),
                dict(action="text", selector="#message", value="Added Pear"),
                dict(action="restart"),
                dict(action="text", selector="#message", value="Pear"),
            ],
        ),
        dict(
            id="layout",
            engine="web",
            category="interface",
            target="index.html",
            include=["cart.js"],
            basis="Desktop layout and controls",
            explore=True,
            visual=True,
            responses=[dict(method="POST", path="/store", status=200, json=dict(note="Added "))],
        ),
    ]


def audit(root):
    choice = "1C 2C 3A 4A 5B 6A 7B 8C 9B 10C 11C 12B 13C 14B 15C".split()
    run = Path(call("start", "--root", root, "--choice", *choice))

    def act(cmd, *args, code=0):
        return call(cmd, "--run", run, *args, code=code)

    auto = json.loads((run / "suggestions.json").read_text())["cases"]
    assert "calc.py" in next(i for i in auto if i["target"] == "test_calc.py")["include"]
    assert next(i for i in auto if i["target"] == "test_items.py")["engine"] == "pytest"
    assert "cart.js" in next(i for i in auto if i["target"] == "index.html")["include"]
    requirement = json.loads(act("pending", "--kind", "requirement"))[-1]["id"]
    cases = scenario_plan(requirement)
    write(run, "plan.ndjson", "".join(json.dumps(s) + "\n" for s in cases))
    queued = json.loads(act("queue", "--stream"))
    assert queued["cases"] == 26, queued
    approval = queued["plan"]
    act("exercise", "--approve", "0" * 64, code=2)
    first = json.loads(act("exercise", "--approve", approval, "--batches", "2"))
    assert first["executed"] == 2
    rest = json.loads(act("exercise", "--approve", approval, code=4))
    pending = json.loads(act("pending", "--kind", "case"))
    print(
        "First pass", rest["results"], [(row["id"], row["detail"][:200]) for row in pending], flush=True
    )
    assert {r["id"] for r in pending} == {"edge.edge6", "unit", "web.screen1", "theme"}
    assert (
        json.loads(next(row["detail"] for row in pending if row["id"] == "theme"))["changedPixels"] > 0
    )
    assert "horizontal-overflow" in next(row["detail"] for row in pending if row["id"] == "web.screen1")
    assert json.loads(act("pending", "--kind", "requirement"))[-1]["status"] == "FAIL"
    act("render")
    assert json.loads(act("validate"))["audit"] == "FAIL"
    subprocess.run(
        [CLI.with_name("node"), Path(__file__).with_name("offline_web.cjs"), run / "00_TONG_QUAN.html"],
        check=True,
    )
    act("edit-begin")
    write(root, "calc.py", TEST_PY.replace("x < 8", "x <= 8"))
    write(root, "index.html", TEST_APP.replace("WIDTH", "max-width:920px"))
    write(root, "visual.html", TEST_APP.replace("WIDTH", "max-width:920px"))
    changed = json.loads(act("after"))
    assert changed["cases"] == {"NOT_RUN": 26}, changed
    act("exercise", "--approve", approval, code=2)
    second = json.loads(act("queue", "--stream"))["plan"]
    assert second != approval
    summary = json.loads(act("exercise", "--approve", second))
    print("Regression", summary, flush=True)
    assert summary == {"executed": 26, "results": {"PASS": 26}}, summary
    assert json.loads(act("exercise", "--approve", second))["executed"] == 0
    assert not any(r["id"] == requirement for r in json.loads(act("pending", "--kind", "requirement")))
    act("render")
    assert json.loads(act("validate"))["verified_outputs"] == 24
    assert json.loads(act("accept", code=4))["audit"] == "PARTIAL"
    with sqlite3.connect(run / "audit.sqlite3") as db:
        assert (
            db.execute("SELECT count(*) FROM history WHERE kind='case' AND state='FAIL'").fetchone()[0]
            == 4
        )
        info = json.loads(db.execute("SELECT note FROM cases WHERE id='web.screen1'").fetchone()[0])
        assert info["disconnected"] == info["mocked"] == 1 and len(info["image"]) == 64
        assert (
            db.execute("SELECT count(*) FROM changes WHERE rev=2 AND change='changed'").fetchone()[0]
            == 3
        )
        assert (
            json.loads(db.execute("SELECT note FROM cases WHERE id='theme'").fetchone()[0])[
                "changedPixels"
            ]
            == 0
        )
        assert (
            json.loads(db.execute("SELECT note FROM cases WHERE id='existing'").fetchone()[0])["total"]
            == 2
        )
    skip = dict(
        id="skip", engine="unittest", target="test_skip.py", category="unit", basis="No assertions ran"
    )
    write(run, "plan.json", json.dumps(dict(cases=[skip])))
    code = json.loads(act("queue"))["plan"]
    assert json.loads(act("exercise", "--approve", code, code=4))["results"] == {"BLOCKED": 1}
    assert not (run / "state/scratch.json").exists()
    assert not any(root.glob("*.sqlite*")) and not (root / "__pycache__").exists()
    print("Behavior, evidence, drift, recovery and missing tests OK", flush=True)
    for n in range(510):
        write(root, f"check{n}.py", f"n={n}")
    write(root, "broken.py", "if True")
    act("refresh")
    compiled = [
        s
        for s in json.loads((run / "suggestions.json").read_text())["cases"]
        if s["engine"] == "python-check"
    ]
    assert len(compiled) > 500
    write(run, "plan.json", json.dumps(dict(cases=compiled)))
    code = json.loads(act("queue"))["plan"]
    results = json.loads(act("exercise", "--approve", code, code=4))["results"]
    assert results == {"PASS": len(compiled) - 1, "FAIL": 1}, results
    print("Batched syntax checks", results, flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as top:
        os.environ["HOME"] = str(Path(top).resolve())
        root = Path(top).resolve() / "Offline sample"
        root.mkdir()
        new_app(root)
        audit(root)
