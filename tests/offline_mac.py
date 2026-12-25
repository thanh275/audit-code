"""Exercise an installed bundle with synthetic inputs. Use a disposable HOME."""

import json
import signal
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

root = Path.home() / ".local/share/audit-code/3.0.0"
cli = root / "bin/audit-code"
servers = tomllib.loads((root / "mcp.toml").read_text())["mcp_servers"]


def run(*args):
    return subprocess.check_output(args, text=True, timeout=60).strip()


def exercise(key, project, filename):
    server = servers[key]
    args = [server["command"], *server.get("args", [])]
    if key == "audit_symbols":
        args.extend(["--project", str(project)])
    with subprocess.Popen(
        args, cwd=project, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    ) as p:

        def request(i, method, params):
            msg = dict(jsonrpc="2.0", method=method, params=params)
            if i:
                msg["id"] = i
            p.stdin.write(json.dumps(msg) + "\n")
            p.stdin.flush()
            if i:
                for line in p.stdout:
                    reply = json.loads(line)
                    if reply.get("id") == i:
                        return reply["result"]
                raise RuntimeError(f"{key} closed during {method}")

        def call(i, name, **kw):
            result = request(i, "tools/call", dict(name=name, arguments=kw))
            text = result["content"][0]["text"]
            if result.get("isError"):
                raise RuntimeError(text[:300])
            return text

        def timeout(*_):
            raise TimeoutError(key)

        signal.signal(signal.SIGALRM, timeout)
        signal.alarm(100)
        try:
            request(
                1,
                "initialize",
                dict(
                    protocolVersion="2025-06-18",
                    capabilities={},
                    clientInfo=dict(name="sample", version="1"),
                ),
            )
            request(None, "notifications/initialized", {})
            assert request(2, "tools/list", {})["tools"]
            if key == "audit_context":
                call(3, "ctx_index", source="offline-test", content="samplefn returns forty two")
                answer = call(4, "ctx_search", queries=["samplefn"])
                assert "forty two" in answer.lower(), answer[:250]
            elif key == "audit_browser":
                if "--browser" not in sys.argv:
                    print(key, "tool list OK", flush=True)
                    return
                answer = call(3, "browser_navigate", url="about:blank")
                assert "about:blank" in answer, answer[:250]
                print(key, "blank tab OK", flush=True)
                return
            elif key == "audit_graph":
                info = json.loads(call(3, "index_repository", repo_path=str(project)))
                answer = call(4, "search_graph", project=info["project"], name_pattern="samplefn")
            else:
                answer = call(3, "get_symbols_overview", relative_path=filename)
            assert "samplefn" in answer, answer[:250]
            print(key, filename, "OK", flush=True)
        finally:
            signal.alarm(0)
            p.stdin.close()
            try:
                p.wait(8)
            except subprocess.TimeoutExpired:
                p.kill()


with tempfile.TemporaryDirectory() as tmp:
    for name, code in [
        ("main.py", "def samplefn():\n    return 42\n"),
        ("main.ts", "export function samplefn() { return 42; }\n"),
    ]:
        project = Path(tmp).resolve() / name.split(".")[1]
        project.mkdir()
        (project / ".git").mkdir()
        (project / name).write_text(code)
        if name.endswith(".ts"):
            (project / "tsconfig.json").write_text('{"include":["*.ts"]}')
        if "--browser" in sys.argv:
            exercise("audit_browser", project, name)
            break
        path = run(
            cli,
            "start",
            "--root",
            project,
            "--choice",
            "1B",
            "2A",
            "3A",
            "4A",
            "5A",
            "6A",
            "7B",
            "8B",
            "9B",
            "10A",
            "11B",
            "12A",
            "13C",
            "14B",
            "15C",
        )
        run(cli, "render", "--run", path)
        assert json.loads(run(cli, "validate", "--run", path))["verified_outputs"] == 24
        print("Reports", name, "OK", flush=True)
        if name.endswith(".py"):
            exercise("audit_graph", project, name)
            exercise("audit_context", project, name)
            exercise("audit_browser", project, name)
        exercise("audit_symbols", project, name)

if "--browser" in sys.argv:
    # Exercise automatic dispatch outside the outer installer sandbox.
    with tempfile.TemporaryDirectory() as tmp:
        for ext, code in [
            ("py", "def samplefn():\n    return 42\n"),
            ("ts", "export function samplefn() { return 42; }\n"),
        ]:
            project = Path(tmp).resolve() / ext
            project.mkdir()
            (project / ("example." + ext)).write_text(code)
            path = Path(
                run(
                    cli,
                    "start",
                    "--root",
                    project,
                    "--choice",
                    "1B",
                    "2A",
                    "3A",
                    "4B",
                    "5A",
                    "6A",
                    "7B",
                    "8C",
                    "9B",
                    "10A",
                    "11B",
                    "12A",
                    "13C",
                    "14B",
                    "15C",
                )
            )
            routes = json.loads((path / "state/routes.json").read_text())
            assert {
                r["tool"]
                for r in routes["automatic"]
                if r["state"] in ("RAN", "SUBMITTED") and r["inputs"] == 1
            } == {"codebase-memory-mcp", "serena", "ast-grep"}, routes
            assert not routes["host"] and len(list(project.iterdir())) == 1
            run(cli, "render", "--run", path)
            assert json.loads(run(cli, "validate", "--run", path))["verified_outputs"] == 24
            print("Automatic routing", ext, "OK", flush=True)
