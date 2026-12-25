"""Create a standalone installation in a new private staging directory."""

import json
import shutil
import sys
from pathlib import Path

repo = Path(__file__).resolve().parents[1]
stage, final = map(Path, sys.argv[1:])
runtime = stage / "runtime"
sys.path.insert(0, str(repo / "offline"))
import engines

engines.install(stage / "engines")
for bundle in (runtime, stage / "browser", stage / "extra"):
    for p in bundle.rglob("*"):
        if p.is_symlink() and not p.resolve(strict=True).is_relative_to(bundle):
            raise ValueError(f"Unexpected link: {p.name}")
for src, dest in [
    (repo / "skills/audit-code", stage / "skill"),
    (repo / "offline/launchers", stage / "bin"),
]:
    if src.resolve() != src or any(p.is_symlink() for p in src.rglob("*")):
        raise ValueError("Refusing a linked input")
    shutil.copytree(src, dest, ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"))
shutil.copyfile(repo / "offline/clients.py", stage / "clients.py")
source = stage / "sources"
source.mkdir()
shutil.copyfile(repo / "restore.py", source / "restore.py")
vendor = repo / "vendor"
if vendor.is_symlink() or any(not p.is_file() or p.is_symlink() for p in vendor.iterdir()):
    raise ValueError("Invalid source bundle")
shutil.copytree(vendor, source / "vendor")
for doc in ("LICENSE", "NOTICE"):
    shutil.copyfile(repo / doc, stage / doc)
commands = (
    "pytest shellcheck playwright-mcp context-mode audit-code codebase-memory-mcp serena node ast-grep tree-sitter rg "
    "gitleaks syft lychee deslop-please jscpd knip depcruise playwright "
    "lighthouse tsc pyright pyright-langserver typescript-language-server"
)
(stage / "bin/run").chmod(0o755)
for cmd in commands.split():
    (stage / "bin" / cmd).symlink_to("run")
for directory in ("graph", "serena", "context", "browser"):
    (stage / "state" / directory).mkdir(parents=True, mode=0o700)
home = stage / "state/serena"
settings = {
    "web_dashboard": False,
    "web_dashboard_open_on_launch": False,
    "gui_log_window": False,
    "agent_interface": "tools",
    "ls_specific_settings": {
        "python": {"ls_path": str(final / "bin/pyright-langserver")},
        "typescript": {"ls_path": str(final / "bin/typescript-language-server")},
    },
}
template = (runtime / "lib/serena/resources/serena_config.template.yml").read_text()
for key, value in settings.items():
    lines = template.splitlines()
    (pos,) = [i for i, line in enumerate(lines) if line.startswith(key + ":")]
    lines[pos] = key + ": " + json.dumps(value, ensure_ascii=False)
    template = "\n".join(lines) + "\n"
(home / "serena_config.yml").write_text(template, encoding="utf-8")
ts = home / "language_servers/static/TypeScriptLanguageServer/ts-lsp"
ts.mkdir(parents=True)
(ts / "node_modules").symlink_to(final / "runtime/js/node_modules", target_is_directory=True)
with (stage / "mcp.toml").open("w", encoding="utf-8") as out:
    for name, command in [
        ("audit_graph", "codebase-memory-mcp"),
        ("audit_symbols", "serena"),
        ("audit_browser", "playwright-mcp"),
        ("audit_context", "context-mode"),
    ]:
        print(f"[mcp_servers.{name}]", file=out)
        print("command =", json.dumps(str(final / "bin" / command), ensure_ascii=False), file=out)
        if name == "audit_context":
            print('enabled_tools = ["ctx_index", "ctx_search", "ctx_stats"]', file=out)
        if name == "audit_symbols":
            print(
                'args = ["start-mcp-server", "--context", "codex", "--mode", "planning", '
                '"--agent-interface", "tools", "--enable-web-dashboard", "false", '
                '"--enable-gui-log-window", "false"]',
                file=out,
            )
        print(file=out)
