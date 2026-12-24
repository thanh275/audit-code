"""Read-only project inventory. Never imports, builds or follows project code."""

import ast
import hashlib
import os
import re
import stat
import warnings
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

CODE = set(
    "py pyw go java kt kts swift rs cpp c cc h hpp m mm php rb js ts jsx tsx cjs mjs css html htm vue svelte sh command zsh bash ps1 cs dart sql lua scala r pl bat xml gradle applescript".split()
)
TEXT = CODE | set(
    "md markdown txt json toml yaml yml cfg ini rst csv tsv proto graphql lock mk".split()
)
PRIVATE = re.compile(
    r"(^|[._ -])(key|keys|credentials?|secrets?|auth|oauth|login-data|tokens?|cookies?|wallets?|session[s]?|passwords?|passwd|raw|private[-_]?key|keystore|id_rsa|id_ed25519|api\.rtf|\.?env|history|transcript[s]?|logs?|\.?netrc|\.?npmrc|\.?pypirc)([._ -]|$)|(\.pem|\.p12|\.pfx|\.mobileprovision|\.jks|\.har|\.log|\.jsonl|\.sqlite3?|\.db|\.key)$",
    re.I,
)
SECRET = re.compile(
    r"(?i)(?:bearer\s+\S+|(?:password|passwd|api[_-]?key|access[_-]?token|secret|cookie|authorization)[\"' ]*\s*[:=]\s*[^\n,;]+|-----BEGIN [^-]*PRIVATE KEY-----|(?:gh[pousr]_|sk-|AKIA)[A-Za-z0-9_-]{12,}|https?://[^/\s]+:[^/\s]+@[^/\s]+)"
)
SKIP = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    ".venv",
    "venv",
    ".ssh",
    ".aws",
    ".gnupg",
    ".kube",
    ".gradle",
    "DerivedData",
    ".playwright-mcp",
    ".serena",
    ".codex",
    ".claude",
    ".idea",
    ".vscode",
    ".cache",
    ".tox",
    ".mypy_cache",
    ".ruff_cache",
}
MARK = re.compile(r"(?i)\b(TODO|FIXME|XXX|HACK|NotImplementedError)\b")
LINK = re.compile(r"(?<!!)\[[^\]\n]*\]\(([^)\n]+)\)")
MAX = 3 * 1024 * 1024


def is_private(name):
    # Session *plans* and environment guides are specifications, not runtime records.
    # Keep session directories, traces, credentials and all actual .env files out.
    if re.fullmatch(
        r"(?i)(?:[a-z0-9_-]+_)?session_plan[.]py(?:[.][a-z0-9-]+[.]pyc)?|session-group[.]json",
        name,
    ):
        return bool(PRIVATE.search(name.lower().replace("session", "plan")))
    if re.fullmatch(
        r"(?:STEP)?[0-9]+_(?:[A-Z0-9]+_(?:ENV|SESSION)|SESSION_WORKFLOW)[.]md",
        name,
    ):
        return bool(
            PRIVATE.search(
                name.replace("_ENV.", "_ENVIRONMENT.").replace("SESSION", "PLAN")
            )
        )
    return bool(PRIVATE.search(name))


def clean(s):
    return SECRET.sub("[đã ẩn]", str(s)).replace("\x00", "")


def when(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="seconds")


def norm(s):
    p = PurePosixPath(s)
    if (
        not s
        or p.is_absolute()
        or ".." in p.parts
        or str(p) != s
        or s == "."
        or "\\" in s
        or any(ord(x) < 32 for x in s)
    ):
        raise ValueError("Đường dẫn tương đối không hợp lệ")
    return s


def within(s, paths):
    return any(s == q or s.startswith(q + "/") for q in paths)


def python_map(path, text):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse(text, filename=path)
    symbols = []
    imports = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            symbols.append([n.name, n.lineno, n.end_lineno - n.lineno + 1])
        elif isinstance(n, ast.Import):
            imports.update(a.name for a in n.names)
        elif isinstance(n, ast.ImportFrom):
            imports.add("." * n.level + (n.module or ""))
    return {"symbols": symbols, "imports": sorted(imports)}


def read_file(path, before):
    with os.fdopen(
        os.open(
            path,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0),
        ),
        "rb",
    ) as f:
        for step in (0, 1):
            st = os.fstat(f.fileno())
            if (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns) != (
                before.st_dev,
                before.st_ino,
                before.st_size,
                before.st_mtime_ns,
            ):
                raise OSError("Changed")
            if not step:
                data = f.read(MAX + 1)
        if len(data) != st.st_size:
            raise OSError("Short read")
    return data


def scan(root, policy):
    files, denied, issues, seen, symbols, links = (
        [],
        Counter(),
        [],
        defaultdict(list),
        {},
        [],
    )

    def walk(folder, prefix=""):
        try:
            with os.scandir(folder) as it:
                items = sorted(it, key=lambda x: x.name)
        except OSError:
            denied["inaccessible"] += 1
            return
        for e in items:
            rel = prefix + e.name
            if (
                policy["include"]
                and not within(rel, policy["include"])
                and not any(q.startswith(rel + "/") for q in policy["include"])
            ):
                denied["outside"] += 1
                continue
            if within(rel, policy["exclude"]) or e.name in SKIP:
                denied["excluded"] += 1
                continue
            try:
                st = e.stat(follow_symlinks=False)
            except OSError:
                denied["inaccessible"] += 1
                continue
            if (
                (
                    is_private(e.name)
                    if stat.S_ISREG(st.st_mode)
                    else PRIVATE.search(e.name)
                )
                or clean(rel) != rel
                or any(ord(c) < 32 or 0xD800 <= ord(c) <= 0xDFFF for c in e.name)
                or "\\" in e.name
            ):
                denied["private"] += 1
                continue
            try:
                if stat.S_ISLNK(st.st_mode):
                    denied["symlinks"] += 1
                    continue
                if stat.S_ISDIR(st.st_mode):
                    if os.path.ismount(e.path) or os.path.lexists(
                        os.path.join(e.path, ".git")
                    ):
                        denied["nested"] += 1
                    elif len(rel.split("/")) > 65:
                        denied["depth"] += 1
                    else:
                        walk(e.path, rel + "/")
                    continue
                if not stat.S_ISREG(st.st_mode):
                    denied["special"] += 1
                    continue
            except OSError:
                denied["inaccessible"] += 1
                continue
            ext = Path(e.name).suffix.lower().lstrip(".")
            is_code = ext in CODE or e.name in {
                "Makefile",
                "Dockerfile",
                "Podfile",
                "Gemfile",
            }
            row = {
                "path": rel,
                "size": st.st_size,
                "modified": when(st.st_mtime),
                "mtime_ns": st.st_mtime_ns,
                "mode": oct(stat.S_IMODE(st.st_mode)),
                "ext": ext,
                "code": is_code,
                "method": "metadata",
            }
            files.append(row)
            if (
                within(rel, policy["metadata"])
                or st.st_size > MAX
                or st.st_nlink > 1
                or not (ext in TEXT or is_code or e.name in {".gitignore", ".ignore"})
            ):
                continue
            try:
                raw = read_file(e.path, st)
            except OSError:
                row["method"] = "unreadable"
                continue
            if b"\0" in raw:
                continue
            try:
                text = raw.decode("utf-8-sig")
            except UnicodeError:
                continue
            row.update(
                sha256=hashlib.sha256(raw).hexdigest(),
                method="text",
                lines=len(text.splitlines()),
            )
            if raw.strip():
                seen[row["sha256"]].append(rel)
            if ext == "py":
                try:
                    symbols[rel] = python_map(rel, text)
                    row["method"] = "ast"
                except (ValueError, SyntaxError, RecursionError) as ex:
                    issues.append([rel, getattr(ex, "lineno", 0), "PY_PARSE"])
            if is_code or ext in {"md", "markdown"}:
                for i, line in enumerate(text.splitlines(), 1):
                    if is_code and (m := MARK.search(line)):
                        issues.append([rel, i, m[1].upper()])
                    if ext in {"md", "markdown"} and len(line) < 4096:
                        for m in LINK.finditer(line):
                            try:
                                u = urlsplit(m[1].split(' "')[0].strip("<>"))
                                if (
                                    u.scheme
                                    or u.netloc
                                    or not u.path
                                    or u.path.startswith("/")
                                ):
                                    continue
                                target = os.path.normpath(
                                    os.path.join(os.path.dirname(rel), unquote(u.path))
                                )
                                if (
                                    target.startswith(("../", "/"))
                                    or target in (".", "..")
                                    or PRIVATE.search(target)
                                    or clean(target) != target
                                ):
                                    continue
                                links.append((rel, i, target))
                            except ValueError:
                                continue

    walk(root)
    paths = {r["path"] for r in files}
    parents = {str(p) for f in paths for p in PurePosixPath(f).parents}
    unconfirmed = [
        [r, i, "LOCAL_LINK"] for r, i, t in links if t not in paths and t not in parents
    ]
    return {
        "files": files,
        "omissions": dict(denied),
        "symbols": symbols,
        "markers": issues,
        "links": len(links),
        "unconfirmed": unconfirmed,
        "duplicates": [v for v in seen.values() if len(v) > 1],
        "extensions": dict(Counter(f["ext"] for f in files)),
    }


def differences(before, after):
    old, new = ({x["path"]: x for x in m["files"]} for m in (before, after))
    return {
        k: sorted(v)
        for k, v in {
            "added": new.keys() - old.keys(),
            "removed": old.keys() - new.keys(),
            "changed": {p for p in new.keys() & old.keys() if new[p] != old[p]},
        }.items()
    }
