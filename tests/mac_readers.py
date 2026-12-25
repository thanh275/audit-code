"""Assert per-file and per-grammar receipts on an actual offline install."""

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
sys.path.insert(0, str(CLI.parent.parent / "skill/scripts"))
from languages import PARSERS

SAMPLES = {
    "bash": ("sh", "#!/bin/sh\necho 'Ready'"),
    "c": ("c", "int main(void){return 0;}"),
    "cpp": ("cpp", "int sum(int a,int b){return a+b;}"),
    "csharp": ("cs", "class Cart { public int Count() {return 1;} }"),
    "css": ("css", "body {color: black;}"),
    "dart": ("dart", "int count() => 3;"),
    "elixir": ("ex", "defmodule Demo do\n  def ready(), do: true\nend"),
    "go": ("go", "package main\nfunc main() {}"),
    "haskell": ("hs", 'module Main where\nmain = putStrLn "ready"'),
    "hcl": ("hcl", "quantity = 2"),
    "html": ("html", "<html><body><h1>Hi</h1></body></html>"),
    "java": ("java", "class Item { int qty() {return 1;} }"),
    "javascript": ("js", "function count() {return 1;}"),
    "json": ("json", '{"cart":["pear"]}'),
    "kotlin": ("kt", "fun main() { println(1) }"),
    "lua": ("lua", "local function increment(x) return x + 1 end"),
    "markdown": ("md", "# Local demo\n\nBody text."),
    "nix": ("nix", "{ value = 2; }"),
    "php": ("php", "<?php function number() { return 3; }"),
    "python": ("py", "def inc(x): return x + 1"),
    "ruby": ("rb", "def inc(x)\n  x + 1\nend"),
    "rust": ("rs", "fn main() {}"),
    "scala": ("scala", "object Demo { def qty(): Int = 2 }"),
    "solidity": ("sol", "contract Cart { uint public quantity; }"),
    "swift": ("swift", "func qty() -> Int { return 3 }"),
    "tsx": ("tsx", "const title = <h1>Items</h1>;"),
    "typescript": ("ts", "const qty: number = 2;"),
    "yaml": ("yml", "quantity: 2"),
    "zig": ("zig", "const n: u8 = 1;"),
}


def verify(root):
    assert set(PARSERS) == set(SAMPLES)
    for lang, (ext, code) in SAMPLES.items():
        (root / f"{lang}.{ext}").write_text(code + "\n", encoding="utf-8")
    for i in range(60):
        (root / f"repeat{i}.sh").write_text(f"#!/bin/sh\necho {i}\n")
    (root / "last.sh").write_text("#!/bin/sh\nif true; then\n")
    (root / "intentional.py").write_text("if invalid $::\nx = )\n")
    (root / "missing.py").write_text("def bad(:\n")
    v = "1A 2A 3A 4B 5A 6A 7A 8C 9C 10A 11B 12A 13C 14B 15C".split()

    def call(*args):
        return subprocess.check_output([CLI, *map(str, args)], text=True).strip()

    run = Path(call("start", "--root", root, "--choice", *v))
    with sqlite3.connect(run / "audit.sqlite3") as db:
        receipts = dict(
            db.execute("""SELECT lang,count(*) FROM jobs
            WHERE tool='ast-grep' AND state='RAN' GROUP BY lang""")
        )
        print("Language receipts", len(receipts), "of", len(SAMPLES), flush=True)
        print(
            "Unconfirmed",
            db.execute("""SELECT tool,path,state,detail FROM jobs
                   WHERE state NOT IN ('RAN','SUBMITTED') LIMIT 15""").fetchall(),
            flush=True,
        )
        assert set(receipts) == set(SAMPLES), set(SAMPLES) - set(receipts)
        assert (
            db.execute("SELECT count(*) FROM jobs WHERE tool='shellcheck' AND state='RAN'").fetchone()[
                0
            ]
            == 62
        )
        assert (
            db.execute("SELECT detail FROM jobs WHERE tool='shellcheck' AND path='last.sh'").fetchone()[
                0
            ]
            != "Diagnostics=0"
        )
        assert (
            db.execute(
                "SELECT state FROM jobs WHERE tool='ast-grep' AND path='intentional.py'"
            ).fetchone()[0]
            == "UNVERIFIED"
        )
        assert (
            db.execute("SELECT analysis FROM files WHERE path='missing.py'").fetchone()[0]
            == "parse-failed"
        )
        assert (
            db.execute(
                "SELECT count(*) FROM jobs WHERE tool='serena' AND state='RAN' AND path NOT IN ('intentional.py','missing.py')"
            ).fetchone()[0]
            == 4
        )
    call("render", "--run", run)
    assert json.loads(call("validate", "--run", run))["audit"] == "PARTIAL"
    assert not (run / "state/scratch.json").exists()
    print("All grammars, shell checks and known syntax errors OK", flush=True)
    # Maintenance tools need recognizable layouts even when real manifests are excluded.
    subset = "cpp go java javascript kotlin python rust swift tsx typescript".split()
    names = {f"{lang}.{SAMPLES[lang][0]}" for lang in subset}
    (root / "empty.sh").write_text("")
    before = set(root.iterdir())
    batch = Path(
        call(
            "start",
            "--root",
            root,
            "--choice",
            *"1A 2A 3B 4C 5A 6A 7A 8B 9B 10A 11A 12A 13C 14B 15C".split(),
            *(
                part
                for name in sorted(names | {"c.c", "repeat0.sh", "empty.sh"})
                for part in ("--include", name)
            ),
        )
    )
    with sqlite3.connect(batch / "audit.sqlite3") as db:
        confirmed = db.execute("SELECT lang,path,state FROM jobs WHERE tool='deslop-please'").fetchall()
        assert len({lang for lang, _, _ in confirmed}) == 8, confirmed
        assert {p for _, p, state in confirmed if state == "RAN"} == names, confirmed
        assert len(confirmed) == len(names)
        dupes = {
            path: (state, detail)
            for path, state, detail in db.execute(
                "SELECT path,state,detail FROM jobs WHERE tool='jscpd'"
            )
        }
        assert dupes["javascript.js"][0] == "RAN" and "duplicate lines" in dupes["javascript.js"][1], (
            dupes
        )
        assert dupes["repeat0.sh"][0] == "RAN" and "token count only" in dupes["repeat0.sh"][1], dupes
        assert dupes["empty.sh"][0] == "UNVERIFIED", dupes
        assert db.execute("SELECT state FROM jobs WHERE tool='ast-grep' AND path='c.c'").fetchone() == (
            "RAN",
        )
    assert set(root.iterdir()) == before and not (batch / "state/scratch.json").exists()
    print("Maintenance index verified across eight frontends without project manifests", flush=True)
    ui = Path(
        call(
            "start",
            "--root",
            root,
            "--choice",
            *"1A 2B 3B 4B 5B 6A 7A 8C 9B 10C 11B 12A 13A 14B 15C".split(),
            "--include",
            "html.html",
            "--platform",
            "web",
        )
    )
    spec = dict(
        id="display",
        engine="web",
        target="html.html",
        category="interface",
        basis="Heading in the accessibility tree",
        axe=False,
        steps=[dict(action="text", selector="h1", value="Hi")],
    )
    (ui / "plan.json").write_text(json.dumps({"cases": [spec]}))
    code = json.loads(call("queue", "--run", ui))["plan"]
    assert json.loads(call("exercise", "--run", ui, "--approve", code))["results"] == {"PASS": 1}
    with sqlite3.connect(ui / "audit.sqlite3") as db:
        result = json.loads(db.execute("SELECT note FROM cases WHERE id='display'").fetchone()[0])
        assert result["mcp"] == "RAN" and result["roles"] == 1
        assert (
            db.execute("SELECT status FROM work WHERE kind='host' AND id='audit_browser'").fetchone()[0]
            == "PASS"
        )
    print("Offline Playwright MCP accessibility snapshot OK", flush=True)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        os.environ["HOME"] = str(Path(d).resolve())
        root = Path(d).resolve() / "app"
        root.mkdir()
        verify(root)
