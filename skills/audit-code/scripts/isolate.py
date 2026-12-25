"""Run fixed tools with private state. Standard I/O MCP, no persistent registration."""

import contextlib
import json
import os
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from choices import VERSION

BUNDLE = Path(__file__).resolve().parents[2]
BIN = BUNDLE / "bin"
NAMES = (
    "codebase-memory-mcp serena context-mode playwright-mcp ast-grep shellcheck "
    "jscpd deslop-please syft lychee depcruise knip gitleaks tree-sitter rg tsc pyright "
    "typescript-language-server pyright-langserver node playwright lighthouse clamscan "
    "malcontent maestro docker adb xcodebuild firefox webkit flutter appium jest vitest "
    "pytest dot gradle swift java"
).split()
FOLDERS = [
    Path("/opt/homebrew/bin"),
    Path("/usr/local/bin"),
    Path("/usr/bin"),
    Path("/bin"),
    Path.home() / ".local/bin",
    Path.home() / "Desktop/AI_DEV_HARNESS/.local/bin",
    Path.home() / "AI-DEV/02_DEV_TOOLKIT/skills/audit-code-v1.0/local-tools/bin",
    Path.home() / "AI-DEV/02_DEV_TOOLKIT/skills/audit-code-v1.0/local-tools/node_modules/.bin",
    Path.home() / "AI-DEV/02_DEV_TOOLKIT/skills/audit-code-v1.0/local-tools/clamav/bin",
]


def bundled():
    return (
        (BUNDLE / "runtime/python/bin/python3").is_file()
        and (BIN / "run").is_file()
        and (BUNDLE / "skill/scripts").resolve() == Path(__file__).resolve().parent
    )


def tools():
    folders = ([BIN] if bundled() else []) + FOLDERS
    return {n: shutil.which(n, path=os.pathsep.join(map(str, folders))) for n in NAMES}


def timeout(policy, rows, weight=1):
    if policy.get("timeout"):
        return policy["timeout"]
    return int(40 + weight * (len(rows) * 1.5 + sum(r["size"] for r in rows) / 65536))


def checked_exe(path, root):
    if not path:
        return False
    p = Path(path)
    return (
        p.is_absolute()
        and p.parent in (FOLDERS + ([BIN] if bundled() else []))
        and not p.is_relative_to(root)
        and not p.resolve().is_relative_to(root)
        and p.is_file()
        and os.access(p, os.X_OK)
    )


def environment(work):
    return dict(
        HOME=str(work),
        TMPDIR=str(work) + "/",
        LANG="en_US.UTF-8",
        LC_ALL="en_US.UTF-8",
        PATH=os.pathsep.join(
            ([str(BIN)] if bundled() else [])
            + ["/usr/bin", "/bin", "/usr/sbin", "/sbin", "/opt/homebrew/bin", "/usr/local/bin"]
        ),
        AUDIT_SAMPLE="1",
        CBM_RUNTIME_DIR=str(work),
        CBM_CACHE_DIR=str(work / "cache"),
        CBM_ALLOWED_ROOT=str(work / "src"),
        CBM_LSP_DISABLED="1",
        UV_OFFLINE="1",
        PIP_NO_INDEX="1",
        PYTHONDONTWRITEBYTECODE="1",
        PYTHONNOUSERSITE="1",
        SYFT_CHECK_FOR_APP_UPDATE="false",
        NO_COLOR="1",
        npm_config_offline="true",
        PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD="1",
        CI="1",
        GIT_TERMINAL_PROMPT="0",
    )


def sandbox(work, argv, *, target=False):
    if sys.platform != "darwin" or not Path("/usr/bin/sandbox-exec").is_file():
        raise OSError("Mac isolation unavailable")
    quote = lambda path: json.dumps(str(path), ensure_ascii=False)
    area = quote(work)
    profile = (
        f"(version 1)(allow default)(deny network*)(deny file-write*)"
        f'(allow file-write* (subpath {area}) (literal "/dev/null"))'
    )
    if target:
        # Only reviewed, synthetic workloads are admissible. No external data or IPC.
        profile += '(deny file-read-data)(deny process-exec)(deny mach-lookup)(deny signal)(allow file-read-data (literal "/"))'
        allowed = [
            "/usr",
            "/System",
            "/Library/Apple",
            "/private/var/db/timezone",
            "/dev",
            "/bin",
            "/sbin",
            work,
        ]
        if bundled():
            allowed.extend(
                [(BUNDLE / "runtime").resolve(), (BUNDLE / "engines").resolve(), BIN.resolve()]
            )
        else:
            allowed.append(Path(sys.base_prefix).resolve())
        for directory in allowed:
            profile += f"(allow file-read-data (subpath {quote(directory)}))"
        for program in (Path(argv[0]).resolve(), Path(sys.executable).resolve()):
            profile += f"(allow process-exec (literal {quote(program)}))"
    else:
        profile += f"(allow network* (local unix-socket (subpath {area})))"
    return ["/usr/bin/sandbox-exec", "-p", profile, *map(str, argv)]


@contextlib.contextmanager
def child(
    work, argv, *, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, target=False, cwd=None, env=None
):
    cmd = sandbox(work, argv, target=target)
    log = tempfile.TemporaryFile(dir=work)
    with log:
        p = subprocess.Popen(
            cmd,
            cwd=cwd or work,
            env=env or environment(work),
            stdin=stdin,
            stdout=stdout,
            stderr=log,
            start_new_session=True,
        )
        try:
            yield p
        finally:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(p.pid, signal.SIGKILL)
            p.wait()
            if p.stdin:
                with contextlib.suppress(BrokenPipeError):
                    p.stdin.close()
            if p.stdout:
                p.stdout.close()


@contextlib.contextmanager
def run(work, argv, seconds, **kwargs):
    with tempfile.TemporaryFile(dir=work) as f:
        with child(work, argv, stdout=f, **kwargs) as p:
            rc = p.wait(timeout=seconds)
        f.seek(0)
        yield rc, f


class Client:
    def __init__(self, p, seconds):
        self.p = p
        self.seconds = seconds
        self.deadline = time.monotonic() + seconds
        self.last = 0
        self.pending = bytearray()

    def send(self, method, params, notify=False):
        data = dict(jsonrpc="2.0", method=method, params=params)
        if not notify:
            self.last += 1
            data["id"] = self.last
        self.p.stdin.write((json.dumps(data) + "\n").encode())
        self.p.stdin.flush()
        return self.last

    def request(self, method, params, notify=False):
        i = self.send(method, params, notify)
        if not notify:
            _, reply = self.receive({i})
            return reply["result"]

    def receive(self, expected):
        while True:
            # Each MCP record can span arbitrarily many pipe reads.
            offset = 0
            while (end := self.pending.find(b"\n", offset)) < 0:
                wait = self.deadline - time.monotonic()
                if wait <= 0 or not select.select([self.p.stdout], [], [], wait)[0]:
                    raise subprocess.TimeoutExpired("MCP reply", self.seconds)
                part = os.read(self.p.stdout.fileno(), 65536)
                if not part:
                    raise ValueError("MCP closed before response")
                offset = len(self.pending)
                self.pending.extend(part)
            reply = json.loads(self.pending[:end])
            del self.pending[: end + 1]
            if reply.get("id") in expected:
                return reply["id"], reply

    @staticmethod
    def decode(result):
        body = "\n".join(x.get("text", "") for x in result.get("content", []))
        if not body or result.get("isError") or "error executing tool" in body.lower():
            raise ValueError("No MCP evidence")
        return body

    def call(self, name, **args):
        return self.decode(self.request("tools/call", dict(name=name, arguments=args)))

    def overviews(self, requests, window):
        """Pipeline read-only calls over one language server. Match by id, never arrival order."""
        items = iter(requests)
        pending = {}
        while True:
            while len(pending) < window:
                item = next(items, None)
                if item is None:
                    break
                key, path = item
                i = self.send(
                    "tools/call", dict(name="get_symbols_overview", arguments=dict(relative_path=path))
                )
                pending[i] = key
            if not pending:
                return
            i, reply = self.receive(pending)
            key = pending.pop(i)
            try:
                content = self.decode(reply["result"])
            except (ValueError, TypeError, KeyError):
                content = None
            yield key, content


@contextlib.contextmanager
def mcp(work, argv, seconds):
    with child(work, argv, stdin=subprocess.PIPE) as p:
        client = Client(p, seconds)
        client.request(
            "initialize",
            dict(
                protocolVersion="2025-06-18",
                capabilities={},
                clientInfo=dict(name="audit-code", version=VERSION),
            ),
        )
        client.request("notifications/initialized", {}, True)
        yield client
        p.stdin.close()
        if p.wait(timeout=15) and not (
            Path(argv[0]).name == "context-mode" and p.returncode == -signal.SIGTERM
        ):
            raise ValueError("MCP process error")
