"""Route scoped evidence. Never run commands supplied by the target."""
import hashlib
import json
import os
from pathlib import Path
import signal
import time
import select
import subprocess
import sys
import tempfile
from scan import norm, clean, read_file

LANG = dict(py="python", js="javascript", jsx="javascript", ts="typescript",
            tsx="tsx", go="go", rs="rust", java="java", swift="swift")
SHELL = {"sh", "bash"}
WEB = {"js", "ts", "tsx", "jsx", "vue", "html", "svelte", "css"}
SOURCE = set(LANG) | SHELL | WEB | set("kt c cpp h cs rb php dart m mm".split())


def choices(values, rules):
    if len(values) != 8 or any(v not in [f"{i}{c}" for c in "ABC"]
                               for i, v in enumerate(values, 1)):
        raise ValueError("Cần đủ 8 lựa chọn theo thứ tự 1–8")
    _, depth, scope, _, ui, docs, cleanup, _ = values
    if depth == "2A" and ui != "5A":
        raise ValueError("2A chỉ cho phép 5A")
    if cleanup == "7C" and values[0] != "1C":
        raise ValueError("7C cần 1C và danh sách được duyệt riêng")
    if bool(rules["include"]) != (scope != "3A"):
        raise ValueError("3B/C cần --include, 3A không giới hạn bằng --include")
    if bool(rules["documents"]) != (docs != "6A"):
        raise ValueError("6B/C cần --document, 6A tự chọn tài liệu")


def route(v, rows):
    exts = {f["ext"] for f in rows if "sha256" in f}
    names = {Path(f["path"]).name for f in rows}
    full = v[3] == "4C"
    auto, host = [], []
    if v[3] != "4A":
        if exts & LANG.keys():
            auto.append("ast-grep")
        if exts & SHELL:
            auto.append("shellcheck")
        if exts & SOURCE:
            auto.append("codebase-memory-mcp")
            if exts & {"py", "js", "ts", "tsx", "jsx"}:
                auto.append("serena")
        if exts & {"md", "markdown"}:
            host.append("lychee")
        if full:
            if exts & SOURCE:
                auto.append("jscpd")
                host.extend(["deslop-please", "syft"])
            if exts & {"js", "jsx", "ts", "tsx"}:
                host.extend(["depcruise", "knip"])
            if len(rows) > 50:
                host.append("audit_context")
            if rows:
                host.append("clamscan")
    if v[1] != "2A":
        host.append("isolated-build-test")
        if v[4] != "5A":
            if exts & WEB:
                host.append("audit_browser")
                if full:
                    host.extend(["axe-core", "lighthouse"])
            if "swift" in exts or "Package.swift" in names:
                host.append("xcodebuild")
            if "kt" in exts or "AndroidManifest.xml" in names:
                host.append("adb")
            if full and ("adb" in host or "xcodebuild" in host):
                host.append("maestro")
    if v[1] == "2C":
        host.append("requirements")
    return auto, host


def rpc(name, args):
    def message(method, params, ident=None):
        data = dict(jsonrpc="2.0", method=method, params=params)
        if ident:
            data["id"] = ident
        return json.dumps(data) + "\n"
    return (message("initialize", dict(protocolVersion="2024-11-05", capabilities={},
                    clientInfo=dict(name="audit-code", version="2.0.0")), 1)
            + message("notifications/initialized", {})
            + (message("tools/call", dict(name="initial_instructions", arguments={}), 2)
               if name != "index_repository" else "")
            + message("tools/call", dict(name=name, arguments=args), 3))


def command(name, src, files):
    if name == "ast-grep":
        lang = LANG[next(f.suffix[1:] for f in files if f.suffix[1:] in LANG)]
        return ["run", "--lang", lang, "--pattern", "$A", "--files-with-matches", str(src)], ""
    if name == "shellcheck":
        return ["-f", "gcc", *[str(f) for f in files if f.suffix[1:] in SHELL][:50]], ""
    if name == "jscpd":
        return ["--silent", "--reporters", "json", "--output", "out", str(src)], ""
    if name == "serena":
        return (["start-mcp-server", "--agent-interface", "tools", "--project", str(src),
                 "--enable-web-dashboard", "false", "--enable-gui-log-window", "false"],
                rpc("get_symbols_overview", {"relative_path": str(files[0].relative_to(src))}))
    return ["--ui=false"], rpc("index_repository", {"repo_path": str(src), "incremental": False})


def invoke(name, exe, work, src, files):
    if name == "serena" and files[0].suffix in {".ts", ".tsx", ".js", ".jsx"}:
        (src / "tsconfig.json").write_text('{"compilerOptions":{"allowJs":true,"noEmit":true},"include":["**/*"]}')
    args, request = command(name, src, files)
    env = dict(HOME=str(work), TMPDIR=str(work), UV_OFFLINE="1", AUDIT_SAMPLE="1", CBM_RUNTIME_DIR=str(work),
               CBM_CACHE_DIR=str(work / "cache"), CBM_ALLOWED_ROOT=str(src),
               CBM_LSP_DISABLED="1", PYTHONDONTWRITEBYTECODE="1",
               PATH=f"{Path(exe).parent}:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin")
    folder = json.dumps(str(work), ensure_ascii=False)
    profile = (f'(version 1)(allow default)(deny network*)(deny file-write*)'
               f'(allow file-write* (subpath {folder}) (literal "/dev/null"))'
               f'(allow network* (local unix-socket (subpath {folder})))')
    with tempfile.TemporaryFile(dir=work) as output:
        proc = subprocess.Popen(["/usr/bin/sandbox-exec", "-p", profile, exe, *args],
                                cwd=work, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE if request else output,
                                stderr=subprocess.DEVNULL, start_new_session=True)
        try:
            if request:
                deadline = time.monotonic() + 25
                buffer = b""
                for line in request.splitlines():
                    proc.stdin.write((line + "\n").encode())
                    proc.stdin.flush()
                    ident = json.loads(line).get("id")
                    while ident:
                        while b"\n" not in buffer:
                            wait = deadline - time.monotonic()
                            if wait <= 0 or not select.select([proc.stdout], [], [], wait)[0]:
                                raise subprocess.TimeoutExpired(name, 25)
                            chunk = os.read(proc.stdout.fileno(), 65536)
                            if not chunk or len(buffer) > 1024 * 1024:
                                raise ValueError("Invalid MCP response")
                            buffer += chunk
                        raw, buffer = buffer.split(b"\n", 1)
                        reply = json.loads(raw)
                        if reply.get("id") == ident:
                            if ident == 3:
                                output.write(raw)
                            break
                proc.stdin.close()
                proc.wait(timeout=8)
            else:
                proc.communicate(timeout=25)
        finally:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
        output.seek(0)
        data = output.read(1024 * 1024).decode(errors="replace")
    rc = proc.returncode
    if request:
        replies = [json.loads(line) for line in data.splitlines() if line.startswith("{")]
        result = next((r.get("result", {}) for r in replies if r.get("id") == 3), {})
        body = " ".join(x.get("text", "") for x in result.get("content", []))
        if rc or result.get("isError") or not body or "error executing" in body.lower():
            return rc, "BLOCKED", "No confirmed MCP result"
        if name == "serena":
            symbols = json.loads(body)
            if not isinstance(symbols, dict) or not symbols:
                return rc, "BLOCKED", "Unexpected symbol response"
            return rc, "RAN", f"First file, symbol groups={len(symbols)}"
        info = json.loads(body)
        if not info.get("project") or info.get("status") != "indexed":
            return rc, "BLOCKED", "No graph identifier"
        return rc, "RAN", f"Indexed, nodes={info.get('nodes', 'n/a')}, edges={info.get('edges', 'n/a')}"
    if name == "jscpd" and not rc:
        report = json.loads((work / "out/jscpd-report.json").read_text())
        if not report.get("statistics", {}).get("total", {}).get("sources"):
            return rc, "BLOCKED", "No measured sources"
        return rc, "RAN", f"Duplicate pairs={len(report['duplicates'])}"
    if name == "shellcheck" and rc in (0, 1):
        return rc, "RAN", f"First 50 shell files, diagnostic lines={len(data.splitlines())}"
    if name == "ast-grep" and rc == 0 and data.strip():
        return rc, "RAN", f"First language, matching files={len(data.splitlines())}"
    return rc, "BLOCKED", "No verified result"


def dispatch(root, snap, state, tools):
    rows = snap["files"]
    v = state["choice"]
    docs = {x["path"] for x in rows if x["method"] == "text"
            and x["ext"] in {"md", "markdown", "txt", "rst"}}
    selected = set(state["policy"]["documents"])
    if not selected <= docs:
        raise ValueError("Tài liệu chỉ định phải là văn bản trong phạm vi đã đọc")
    auto, host = route(v, rows)
    results = []
    sources = [f for f in rows if "sha256" in f and f["ext"] in SOURCE]
    for name in auto:
        rc, status, note = "N/A", "BLOCKED", "Missing trusted local tool or macOS isolation"
        exe = tools.get(name)
        trusted = [Path("/opt/homebrew/bin"), Path("/usr/local/bin"), Path.home()/".local/bin",
                   Path.home()/"Desktop/AI_DEV_HARNESS/.local/bin",
                   Path.home()/"AI-DEV/02_DEV_TOOLKIT/skills/audit-code-v1.0/local-tools/bin",
                   Path.home()/"AI-DEV/02_DEV_TOOLKIT/skills/audit-code-v1.0/local-tools/node_modules/.bin",
                   Path(__file__).resolve().parents[2]/"bin"]
        if (sys.platform == "darwin" and exe and Path(exe).is_absolute()
                and Path(exe).parent in trusted
                and not Path(exe).resolve().is_relative_to(root)
                and Path("/usr/bin/sandbox-exec").is_file()):
            try:
                with tempfile.TemporaryDirectory(prefix="ac-", dir="/private/tmp") as tmp:
                    work = Path(tmp)
                    src = work / "src"
                    files = []
                    for row in sorted(sources, key=lambda f: f["ext"] not in LANG)[:500]:
                        if name == "serena" and row["ext"] not in {"py", "ts", "tsx", "js", "jsx"}:
                            continue
                        rel = norm(row["path"])
                        if any(part.startswith(".") for part in Path(rel).parts):
                            continue
                        p = root / rel
                        if p.resolve() != p or p.stat().st_nlink != 1:
                            continue
                        raw = read_file(p, p.stat())
                        if hashlib.sha256(raw).hexdigest() != row["sha256"]:
                            continue
                        text = raw.decode("utf-8-sig")
                        if clean(text) != text:
                            continue
                        dest = src / row["path"]
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_bytes(raw)
                        files.append(dest)
                    if files:
                        rc, status, note = invoke(name, exe, work, src, files)
                    else:
                        note = "No eligible sample"
            except subprocess.TimeoutExpired:
                note = "Timeout"
            except (ValueError, TypeError, KeyError, OSError, StopIteration, AttributeError):
                note = "Tool or sample unavailable"
        results.append([name, "offline sample <=500", rc, status, note])
    return dict(documents=sorted(selected if v[5] == "6B" else docs),
                automatic=results, host=host, snapshot=state["snapshot"])
