"""Plan and execute qualified static readers. One SQLite row per tool and input."""

import json
import os
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

from choices import GROUPS, RUNTIME_GROUPS
from inventory import stage_file
from isolate import bundled, checked_exe, mcp, run, timeout
from languages import LANG, PARSERS
from ledger import event, get, one, project, put, setmeta, utc
from scan import norm
from signals import MANIFESTS

LS = {ext: "typescript" for ext in ("ts", "tsx", "js", "jsx", "mjs", "cjs", "mts", "cts")}
LS.update(py="python", pyi="python")
DESLOP = {
    "py": "python",
    "go": "go",
    "java": "java",
    "kt": "kotlin",
    "swift": "swift",
    "rs": "rust",
    **dict.fromkeys("js jsx ts tsx mjs cjs mts cts".split(), "typescript"),
    **dict.fromkeys("cpp cc cxx hh hpp hxx".split(), "cpp"),
}
SBOM = MANIFESTS | set(
    "Cargo.lock poetry.lock package-lock.json yarn.lock uv.lock go.sum pnpm-lock.yaml Gemfile.lock".split()
)
EXT = {"codebase-memory-mcp": "audit_graph", "serena": "audit_symbols", "context-mode": "audit_context"}
WEB = {"web", "electron"}
MOBILE = {"ios", "android", "flutter", "react-native"}


def platforms(db, p):
    seen = {r[0] for r in db.execute("SELECT DISTINCT value FROM facts WHERE type='platform'")}
    if "apple" in seen:
        seen.remove("apple")
        if "ios" not in seen:
            seen |= {"ios", "macos"}
    return sorted(set(p["platform"]) or seen)


def hosted(p, supported, extensions, automatic):
    v = p["choice"]
    prepare = set()
    if "4C" in v:
        if extensions & {"js", "ts", "tsx", "jsx"}:
            prepare.add("knip-reviewed-project")
        if extensions:
            prepare.add("clamscan-current-signatures")
    if "2A" not in v:
        prepare.add("isolated-build-test")
        if "10B" in v or "10C" in v:
            prepare.add("existing-suite")
        if "10C" in v:
            prepare.add("generated-contracts")
        if "12B" in v:
            prepare.add("disposable-database")
        if "12C" in v:
            prepare.add("authorized-staging")
        for platform in supported:
            prepare.add("platform-" + platform)
        if "5A" not in v:
            if "5C" in v:
                prepare.add("approved-device")
            if WEB.intersection(supported):
                prepare.add("audit_browser")
                if "4C" in v:
                    prepare.update(["axe-core", "lighthouse"])
            if "ios" in supported or "macos" in supported:
                prepare.add("xcodebuild")
            if "android" in supported:
                prepare.add("adb")
            if "4C" in v and MOBILE.intersection(supported):
                prepare.add("maestro")
    if "2C" in v:
        prepare.add("requirements")
    return sorted(prepare)


def readers(r, full):
    ext = r["ext"]
    if ext in LANG:
        yield "ast-grep", LANG[ext]
    if r["kind"] == "code":
        if ext in ("sh", "bash"):
            yield "shellcheck", "shell"
        if ext in LS:
            yield "serena", LS[ext]
        yield "codebase-memory-mcp", "mixed"
        if full:
            yield "jscpd", "mixed"
            if (
                ext in DESLOP
                and not r["path"].lower().endswith((".d.ts", ".d.mts", ".d.cts"))
                and Path(r["path"]).name != "Package.swift"
            ):
                yield "deslop-please", DESLOP[ext]
            if ext in LS and LS[ext] == "typescript":
                yield "depcruise", "web"
    if ext in ("md", "markdown", "html", "htm"):
        yield "lychee", "links"
    if full and Path(r["path"]).name in SBOM:
        yield "syft", "packages"
    if full and r["kind"] in ("doc", "code"):
        yield "context-mode", "inventory"


def initial_review(db, p):
    v = p["choice"]
    rev = get(db, "rev")
    scope = platforms(db, p)
    if not scope and "13C" in v and "2A" not in v:
        scope = ["unclassified"]
    exts = {r[0] for r in db.execute("SELECT DISTINCT ext FROM files WHERE status='READ'")}
    names = {r[0] for r in db.execute("SELECT DISTINCT tool FROM jobs")}
    host = hosted(p, scope, exts, names)
    setmeta(db, platforms=scope)
    rows = []
    for i, label in enumerate(GROUPS, 1):
        skip = (
            ("2A" in v and i in RUNTIME_GROUPS)
            or (i == 16 and "5A" in v)
            or (i == 23 and "1C" not in v and "2A" in v)
        )
        rows.append(
            (
                "check",
                f"AUD-{i:02}",
                "N/A" if skip else "NOT_RUN",
                "Ngoài quyền đã chọn" if skip else label,
                rev,
            )
        )
    db.executemany("INSERT OR IGNORE INTO work VALUES(?,?,?,?,?)", rows)
    for key in host:
        db.execute(
            "INSERT OR IGNORE INTO work VALUES('host',?,'NOT_RUN','Chờ bằng chứng',?)", (key, rev)
        )
    # Facts confirm the census, never the behavior of an app.
    read, eligible, total = db.execute(
        "SELECT sum(status='READ'),sum(eligible),count(*) FROM files"
    ).fetchone()
    if (
        read
        and read == eligible
        and not one(db, "SELECT count(*) FROM omissions WHERE reason='inaccessible'")
    ):
        db.execute(
            """UPDATE work SET status='PASS',detail=?
            WHERE kind='check' AND id='AUD-02' AND status='NOT_RUN'""",
            (f"03_KIEM_KE.csv • {read}/{eligible} tệp đủ điều kiện, tổng {total}",),
        )
    for key in ("screen", "feature", "requirement"):
        db.execute(
            """INSERT OR IGNORE INTO work SELECT ?,path||'#'||line||':'||value,
                     'UNVERIFIED','Ứng viên từ mã nguồn',? FROM facts WHERE type=?""",
            (key, rev, key),
        )


def plan(db):
    p = get(db, "policy")
    v = p["choice"]
    with db:
        from relationships import update

        update(db)
        if "4A" not in v:

            def tasks():
                for r in db.execute("""SELECT path,kind,ext,clean,reason FROM files WHERE eligible AND status='READ'
                                      ORDER BY path"""):
                    for tool, lang in readers(r, "4C" in v):
                        skip = not r["clean"]
                        yield (
                            tool,
                            lang,
                            r["path"],
                            "BLOCKED" if skip else "PENDING",
                            "Filtered content" if skip else "",
                        )

            db.executemany(
                "INSERT OR IGNORE INTO jobs(tool,lang,path,state,detail) VALUES(?,?,?,?,?)", tasks()
            )
        initial_review(db, p)
        setmeta(db, phase="tools")
        event(db, "dispatch", "queue", "PLANNED", str(one(db, "SELECT count(*) FROM jobs")))


def ast_read(work, path, src, lang, mapping, seconds):
    base = [
        path,
        "run",
        "--lang",
        lang,
        "--files-with-matches",
        "--no-ignore",
        "hidden",
        "--no-ignore",
        "vcs",
        "--threads",
        "2",
    ]

    def matched(kind):
        with run(work, [*base, "--kind", kind, src], seconds) as (rc, f):
            return rc, {os.fsdecode(line.rstrip(b"\n")) for line in f}

    rc, found = matched(PARSERS[lang][0])
    if rc not in (0, 1):
        return rc, {}, "Language or parser unavailable"
    syntax, errors = matched("ERROR")
    if syntax not in (0, 1):
        return syntax, {}, "Syntax query failed"
    evidence = {}
    for key, local in mapping.items():
        if str(local) in errors:
            evidence[key] = ("UNVERIFIED", "Grammar reported ERROR. Check with compiler")
        elif str(local) in found:
            evidence[key] = ("RAN", "Root parsed. No ERROR node")
        else:
            evidence[key] = ("UNVERIFIED", "No AST root match")
    return rc, evidence, f"Roots={len(found)}, files with grammar errors={len(errors)}"


def symbols(work, path, src, mapping, lang, seconds, window):
    if lang == "typescript":
        (src / "tsconfig.json").write_text(
            '{"compilerOptions":{"allowJs":true,"noEmit":true},"include":["**/*"]}'
        )
    args = [
        path,
        "start-mcp-server",
        "--agent-interface",
        "tools",
        "--context",
        "codex",
        "--mode",
        "planning",
        "--project",
        str(src),
        "--enable-web-dashboard",
        "false",
        "--enable-gui-log-window",
        "false",
    ]
    evidence = {}
    total = 0
    with mcp(work, args, seconds) as client:
        client.call("initial_instructions")
        requests = ((k, str(f.relative_to(src))) for k, f in mapping.items())
        for key, body in client.overviews(requests, window):
            try:
                obj = json.loads(body)
                if not isinstance(obj, dict):
                    raise ValueError("Unexpected response")
                count = sum(len(v) if isinstance(v, list) else 1 for v in obj.values())
                evidence[key] = ("RAN", f"Symbols returned={count}")
                total += count
            except (ValueError, KeyError, TypeError):
                evidence[key] = ("BLOCKED", "No usable symbol response")
    return 0, evidence, f"Overview calls={len(mapping)}, symbols={total}"


def graph(work, path, src, mapping, seconds):
    with mcp(work, [path, "--ui=false"], seconds) as client:
        info = json.loads(client.call("index_repository", repo_path=str(src), incremental=False))
        if info.get("status") != "indexed" or not info.get("project"):
            raise ValueError("Index not confirmed")
    return (
        0,
        submitted(mapping),
        f"Batch graph nodes={info.get('nodes', 0)}, edges={info.get('edges', 0)}",
    )


def submitted(mapping):
    return {k: ("SUBMITTED", "Batch result only") for k in mapping}


def context(work, path, rows, seconds):
    # Only type counts and synthetic IDs are passed, never file content.
    summary = " ".join(
        f"{k}={n}" for k, n in sorted(Counter(r["ext"] for r in rows).items()) if k.isalnum()
    )
    with mcp(work, [path], seconds) as client:
        client.call("ctx_index", source="inventory", content="auditfiles inventory " + summary)
        out = client.call("ctx_search", queries=["auditfiles"])
        if "auditfiles" not in out.lower():
            raise ValueError("No index result")
    return (
        client.p.returncode,
        submitted([r["path"] for r in rows]),
        "Aggregate inventory indexed and queried before EOF",
    )


def maintenance(exe, work, src, lang, mapping, seconds):
    """Use only private, inert metadata. A receipt must cover the exact relative input path."""
    markers = {
        "typescript": ("package.json", '{"name":"audit-sample","private":true}'),
        "python": ("pyproject.toml", '[project]\nname = "audit-sample"\nversion = "0"\n'),
        "go": ("go.mod", "module sample.invalid/audit\n\ngo 1.21\n"),
        "java": ("build.gradle", ""),
        "kotlin": ("build.gradle", ""),
    }
    if lang in markers:
        file, data = markers[lang]
        with (src / file).open("x", encoding="utf-8") as f:
            f.write(data)
    elif lang == "swift":
        (src / "Audit.xcodeproj").mkdir()
    elif lang == "rust":
        with (src / "Cargo.toml").open("x", encoding="utf-8") as f:
            f.write('[package]\nname = "audit-sample"\nversion = "0.0.0"\nautobins = false\n')
            for i, key in enumerate(mapping):
                rel = json.dumps(key, ensure_ascii=False)
                f.write(f'\n[[bin]]\nname = "input{i}"\npath = {rel}\n')
    ir = work / "deslop.ndjson"
    until = time.monotonic() + seconds
    with run(work, [exe, "--lang", lang, "--write-ir", ir], seconds, cwd=src) as (rc, _):
        if rc or not ir.is_file() or ir.is_symlink():
            return rc, {}, "No verified source index for this batch"
    indexed = set()
    with ir.open(encoding="utf-8") as stream:
        for line in stream:
            if line.startswith('{"file":'):
                row = json.loads(line)["file"]
                if row.get("path") in mapping:
                    indexed.add(row["path"])
    if not indexed:
        return 0, {}, "No matching inputs in source index"
    with run(work, [exe, "--from-ir", ir, "--json"], max(0, until - time.monotonic()), cwd=src) as (
        rc,
        stream,
    ):
        if rc not in (0, 1):
            return rc, {}, "No confirmed lint results for indexed inputs"
        count = len(json.load(stream)["diagnostics"])
    results = {
        key: (
            ("RAN", "Input indexed, review batch diagnostics")
            if key in indexed
            else ("UNVERIFIED", "Parser did not include this path")
        )
        for key in mapping
    }
    return (
        rc,
        results,
        f"Isolated layout, indexed={len(indexed)}/{len(mapping)}, maintenance indicators={count}",
    )


def command(tool, exe, src, mapping, rows):
    if tool == "jscpd":
        # Drive parser limits from the inputs to prevent a hidden global truncation.
        return [
            exe,
            "--silent",
            "--reporters",
            "json",
            "--output",
            "out",
            "--no-gitignore",
            "--min-lines",
            "1",
            "--min-tokens",
            "5",
            "--summary",
            "--summary-top",
            str(len(mapping)),
            "--max-lines",
            str(1 + max(r["lines"] for r in rows)),
            "--max-size",
            str(1 + max(r["size"] for r in rows)),
            src,
        ], None
    if tool == "depcruise":
        return [exe, "--no-config", "--output-type", "json", src], None
    if tool == "shellcheck":
        return [exe, "--norc", "-f", "json", *mapping.values()], None
    if tool == "syft":
        return [exe, "scan", "dir:" + str(src), "-o", "json", "--quiet"], None
    raise ValueError("Unknown tool")


def duplicate_results(work, args, mapping, primary, until):
    """Account for short inputs without treating three-token matches as useful duplicates."""

    def indexed(report):
        return {row["path"]: row for row in report["summary"]["files"] if row["path"] in mapping}

    matched = indexed(primary)
    results = {
        path: ("RAN", f"Tokens={row['tokens']}, duplicate lines={row['duplicatedLines']}")
        for path, row in matched.items()
    }
    short = 0
    if len(matched) < len(mapping):
        # The primary JSON omits every input below the clone window. The independent
        # complexity pass tokenizes without generating matches or copying source fragments.
        probe = list(args)
        probe[probe.index("--summary")] = "--complexity"
        probe[probe.index("--min-tokens") + 1] = "1"
        try:
            with run(work, probe, max(0, until - time.monotonic())) as (code, _):
                info = work / "out/jscpd-complexity.json"
                if code == 0 and info.is_file() and not info.is_symlink():
                    with info.open() as stream:
                        sizes = indexed(json.load(stream))
                    for key in mapping.keys() - matched.keys():
                        row = sizes.get(key)
                        if row and 0 < row["tokens"] < 5:
                            results[key] = (
                                "RAN",
                                f"Tokens={row['tokens']}, below 5-token clone window, token count only",
                            )
                            short += 1
        except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
            # Keep the paths verified by the primary report if the optional recount fails.
            pass
    for key in mapping:
        results.setdefault(key, ("UNVERIFIED", "No matching path in duplicate report"))
    count = len(primary["duplicates"])
    return (
        results,
        f"Compared={len(matched)}, short={short}, unresolved={len(mapping) - len(matched) - short}, duplicate pairs={count}",
    )


def other(tool, path, work, src, mapping, rows, seconds):
    args, cwd = command(tool, path, src, mapping, rows)
    until = time.monotonic() + seconds
    with run(work, args, seconds, cwd=cwd) as (rc, f):
        if rc not in (0, 1, 2):
            return rc, {}, "Execution error"
        allfiles = submitted(mapping)
        if tool == "jscpd":
            report = work / "out/jscpd-report.json"
            if rc or report.is_symlink() or not report.is_file():
                return rc, {}, "Missing duplicate report"
            with report.open() as stream:
                obj = json.load(stream)
            results, note = duplicate_results(work, args, mapping, obj, until)
            return rc, results, note
        info = json.load(f)
        if tool == "shellcheck" and rc in (0, 1):
            stats = Counter(i["file"] for i in info)
            return (
                rc,
                {k: ("RAN", f"Diagnostics={stats[str(f)]}") for k, f in mapping.items()},
                f"Diagnostics={len(info)}",
            )
        if tool == "depcruise" and rc == 0:
            dep = {str(work / m["source"]): len(m["dependencies"]) for m in info["modules"]}
            return (
                rc,
                {
                    k: ("RAN", f"Dependencies={dep[str(f)]}")
                    for k, f in mapping.items()
                    if str(f) in dep
                },
                f"Modules={len(dep)}",
            )
        if tool == "syft" and rc == 0:
            return rc, allfiles, f"Packages found={len(info['artifacts'])}"
        return rc, {}, "Command did not complete"


def links(db, rows, path, work, seconds):
    """Resolve local links against all in-scope files, never inspect real external targets."""
    src = work / "links"
    src.mkdir()
    (src / "found.txt").touch()
    n = bad = 0
    evidence = {}
    with (src / "index.md").open("w") as out:
        for r in rows:
            missing = 0
            for (target,) in db.execute(
                "SELECT value FROM facts WHERE path=? AND type='link'", (r["path"],)
            ):
                found = db.execute(
                    "SELECT 1 FROM files WHERE path=? OR (path>=? AND path<?) LIMIT 1",
                    (target, target + "/", target + "0"),
                ).fetchone()
                n += 1
                if found:
                    out.write("[local](found.txt)\n")
                else:
                    missing += 1
                    bad += 1
                    out.write(f"[local](missing-{n}.txt)\n")
            evidence[r["path"]] = ("RAN", f"Unresolved relative targets={missing}")
    args = [path, "--offline", "--format", "json", "--no-progress", src / "index.md"]
    with run(work, args, seconds) as (rc, f):
        info = json.load(f)
    if rc not in (0, 2) or info["errors"] != bad:
        return rc, {}, "Review projected links against inventory"
    return rc, evidence, f"Relative link projection={n}, unresolved={bad}"


def invoke(db, tool, lang, path, rows, root, policy):
    if not checked_exe(path, root):
        return "N/A", {}, "Unavailable local tool"
    if sys.platform != "darwin":
        return "N/A", {}, "Mac sandbox unavailable"
    if tool == "context-mode" and not bundled():
        return "N/A", {}, "Requires isolated bundled context"
    seconds = timeout(policy, rows, 2 if tool == "serena" else 1)
    # Short path keeps the private MCP Unix socket within macOS path limits.
    from scratch import scratch

    with scratch(db) as work:
        if tool == "context-mode":
            return context(work, path, rows, seconds)
        if tool == "lychee":
            return links(db, rows, path, work, seconds)
        src = work / "src"
        mapping = {}
        for r in rows:
            key = norm(r["path"])
            dest = src / key
            try:
                stage_file(root, r, dest)
                mapping[key] = dest
            except (ValueError, OSError):
                continue
        if not mapping:
            return "N/A", {}, "No verified copies"
        if tool == "codebase-memory-mcp":
            return graph(work, path, src, mapping, seconds)
        if tool == "serena":
            return symbols(
                work,
                path,
                src,
                mapping,
                lang,
                seconds,
                {"14A": 2, "14B": 8, "14C": 16}[policy["choice"][13]],
            )
        if tool == "ast-grep":
            return ast_read(work, path, src, lang, mapping, seconds)
        if tool == "deslop-please":
            return maintenance(path, work, src, lang, mapping, seconds)
        return other(tool, path, work, src, mapping, rows, seconds)


def summary(db):
    return [
        dict(r)
        for r in db.execute("""SELECT tool,state,count(*) AS inputs
                    FROM jobs GROUP BY tool,state ORDER BY tool,state""")
    ]


def routing(db, run_dir):
    p = get(db, "policy")
    data = dict(
        automatic=summary(db),
        host=[dict(r) for r in db.execute("SELECT id,status FROM work WHERE kind='host' ORDER BY id")],
        platforms=get(db, "platforms", []),
        choice=p["choice"],
        revision=get(db, "rev"),
    )
    put(run_dir / "state/routes.json", data)


def process(db, lookup):
    pair = db.execute("""SELECT tool,lang FROM jobs WHERE state='PENDING'
                    ORDER BY tool,lang LIMIT 1""").fetchone()
    if not pair:
        with db:
            setmeta(db, phase="review")
        return False
    tool, lang = pair
    policy = get(db, "policy")
    root = project(get(db, "root"))
    rows = db.execute(
        """SELECT f.* FROM jobs j INDEXED BY pending_jobs JOIN files f ON f.path=j.path
                    WHERE j.state='PENDING' AND tool=? AND lang=? ORDER BY j.path LIMIT ?""",
        (tool, lang, policy["batch"]),
    ).fetchall()
    start = time.monotonic()
    try:
        rc, results, detail = invoke(db, tool, lang, lookup.get(tool), rows, root, policy)
    except subprocess.TimeoutExpired:
        rc, results, detail = "N/A", {}, "Timeout, review time budget and retry"
    except (
        ValueError,
        TypeError,
        AttributeError,
        KeyError,
        IndexError,
        OSError,
        subprocess.SubprocessError,
    ) as exc:
        rc, results, detail = "N/A", {}, f"No confirmed result ({type(exc).__name__})"
    execution = (
        "RAN"
        if results
        and all(s[0] in {"RAN", "SUBMITTED"} for s in results.values())
        and len(results) == len(rows)
        else "PARTIAL"
        if results
        else "BLOCKED"
    )
    with db:
        rev = get(db, "rev")
        bid = db.execute(
            "INSERT INTO batches(rev,tool,lang,n,state,rc,detail,seconds,at) VALUES(?,?,?,?,?,?,?,?,?)",
            (
                rev,
                tool,
                lang,
                len(rows),
                execution,
                str(rc),
                detail,
                round(time.monotonic() - start, 3),
                utc(),
            ),
        ).lastrowid
        for r in rows:
            state, note = results.get(
                r["path"], ("BLOCKED", detail if not results else "No matching output or input changed")
            )
            db.execute(
                "UPDATE jobs SET batch=?,state=?,detail=? WHERE tool=? AND path=?",
                (bid, state, note, tool, r["path"]),
            )
        setmeta(db, generation=get(db, "generation") + 1)
    return True
