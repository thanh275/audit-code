"""Optional large-repository acceptance. Pass the installed CLI and --tools for 100k MCP requests."""

import argparse
import csv
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def run(cli, root, size, tools):
    start = time.monotonic()
    modules = set()
    for i in range(size):
        folder = root / f"part{i // 500:04}"
        if folder not in modules:
            folder.mkdir()
            modules.add(folder)
        (folder / f"f{i:06}.py").write_text(f"def part{i}():\n    return {i}\n", encoding="utf-8")

    def command(*args, expected=0):
        result = subprocess.run([*cli, *map(str, args)], text=True, capture_output=True)
        if result.returncode != expected:
            raise RuntimeError((args[0], result.returncode, result.stderr[:300]))
        return result.stdout.strip()

    codes = "1A 2A 3A 4A 5A 6A 7A 8C 9C 10A 11B 12A 13C 14C 15C".split()
    if tools:
        codes[3] = "4B"
    out = Path(command("start", "--root", root, "--choice", *codes, "--batches", 3))

    def act(op, *args, code=0):
        return command(op, "--run", out, *args, expected=code)

    partial = json.loads(act("status"))
    assert partial["files"]["read"] == min(size, 2048)
    print("Saved", partial["files"], round(time.monotonic() - start), flush=True)
    assert len(json.loads(command("runs", "--root", root))) == 1
    if tools:
        # Stop after committed tool work and open again via a new process.
        checkpoint = json.loads(act("resume", "--batches", max(0, (size + 1023) // 1024 - 2) + 2))
        assert checkpoint["tool_files"]["RAN"] == min(1024, size)
        print(
            "Reader checkpoint", checkpoint["tool_files"], round(time.monotonic() - start), flush=True
        )
    final = json.loads(act("resume"))
    assert final["phase"] == "review"
    assert final["files"]["read"] == final["files"]["inventory"] == final["files"]["hashed"] == size
    assert final["files"]["modules"] == final["files"]["modules_read"] == len(modules)
    assert final["facts"]["symbol"] == size and not final["omitted"]
    print("Mapped", final["files"], round(time.monotonic() - start), flush=True)
    if tools:
        states = {(r["tool"], r["state"]): r["inputs"] for r in json.loads(act("status"))["tools"]}
        print("Tools", states, flush=True)
        assert states == {
            ("ast-grep", "RAN"): size,
            ("serena", "RAN"): size,
            ("codebase-memory-mcp", "SUBMITTED"): size,
        }
    act("render")
    verified = json.loads(act("validate"))
    assert verified["audit"] == "PARTIAL" and verified["verified_outputs"] == 24
    for name, n in (("03_", size), ("04_", len(modules)), ("11_", size * 3 if tools else 0)):
        with next(out.glob(name + "*.csv")).open(encoding="utf-8-sig", newline="") as stream:
            assert sum(1 for row in csv.reader(stream)) == n + 1, name
    with sqlite3.connect(out / "audit.sqlite3") as db:
        assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert (
            db.execute("SELECT count(*) FROM changes WHERE rev=1 AND change='added'").fetchone()[0]
            == size
        )
        assert db.execute("SELECT count(*) FROM batches").fetchone()[0] == (
            3 * ((size + 1023) // 1024) if tools else 0
        )
    print("Scale acceptance OK", size, len(modules), round(time.monotonic() - start), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", type=Path)
    parser.add_argument("--tools", action="store_true")
    parser.add_argument("--size", type=int, default=100000)
    a = parser.parse_args()
    if a.size < 2049 or (a.tools and not a.cli):
        parser.error("Use at least 2049 files. The --tools stress run needs --cli.")
    cli = (
        [a.cli.absolute()]
        if a.cli
        else [
            sys.executable,
            "-IB",
            Path(__file__).resolve().parents[1] / "skills/audit-code/scripts/audit.py",
        ]
    )
    with tempfile.TemporaryDirectory() as top:
        root = Path(top).resolve() / "project"
        root.mkdir()
        os.environ["HOME"] = str(root.parent)
        run(cli, root, a.size, a.tools)
