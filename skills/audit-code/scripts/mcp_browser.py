"""Accessibility inventory over the bundled browser MCP. Keep only role counts."""

import contextlib
import os
import re
import signal
import subprocess
from pathlib import Path
from urllib.parse import quote

from choices import VERSION
from isolate import BIN, Client, environment
from ledger import put


def snapshot(work, spec, seconds):
    # Like the interactive runner, Chromium uses the native renderer sandbox. A trusted hook
    # sets the context offline and intercepts only the approved files before navigation.
    init = Path(__file__).resolve().with_name("mcp_page.cjs")
    put(work / "paths.json", [spec["target"], *spec.get("include", [])])
    width, height = spec["viewport"]
    put(
        work / "browser.json",
        dict(
            browser=dict(
                launchOptions=dict(
                    args=[
                        "--disable-background-networking",
                        "--disable-component-update",
                        "--disable-sync",
                        "--host-resolver-rules=MAP * ~NOTFOUND",
                    ]
                ),
                contextOptions=dict(
                    offline=True,
                    serviceWorkers="block",
                    acceptDownloads=False,
                    viewport=dict(width=width, height=height),
                ),
            )
        ),
    )
    argv = [
        BIN / "playwright-mcp",
        "--config",
        work / "browser.json",
        "--block-service-workers",
        "--init-page",
        init,
    ]
    proc = subprocess.Popen(
        argv,
        cwd=work,
        env=environment(work),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    try:
        client = Client(proc, seconds)
        client.request(
            "initialize",
            dict(
                protocolVersion="2025-06-18",
                capabilities={},
                clientInfo=dict(name="audit-code", version=VERSION),
            ),
        )
        client.request("notifications/initialized", {}, True)
        url = "https://audit.invalid/" + quote(spec["target"])
        nav = client.call("browser_navigate", url=url)
        if "audit.invalid" not in nav or "net::ERR" in nav:
            raise ValueError("MCP navigation unavailable")
        reply = client.call("browser_snapshot")
        if "audit.invalid" not in reply or "net::ERR" in reply:
            raise ValueError("Missing browser snapshot")
        roles = len(
            re.findall(
                r"(?m)^\s*- (?:button|link|heading|textbox|menuitem|checkbox|combobox|spinbutton)\b",
                reply,
            )
        )
        return {"mcp": "RAN", "roles": roles}
    finally:
        with contextlib.suppress(OSError):
            proc.stdin.close()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
        proc.stdout.close()
