"""audit-code 3.0.0 | Project review, resumable analysis and isolated app checks."""

import argparse
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reports
import scenarios
from choices import PLATFORMS, PRESETS, VERSION, options, questionnaire
from dispatch import plan, process, routing, summary
from inventory import drift, refresh
from isolate import BUNDLE, bundled, tools
from ledger import (
    CENTRE,
    DB,
    checkpoint,
    exclusive,
    get,
    journal,
    new_run,
    physical,
    project,
    project_store,
    put,
    read,
    setmeta,
    tally,
    utc,
    verify_dir,
)
from reviews import record
from scan import clean, norm
from signals import read_batch


def show(data):
    print(json.dumps(data, ensure_ascii=False, indent=2))


def positive(s):
    if not s.isdecimal() or not 0 < int(s) < 2**31:
        raise argparse.ArgumentTypeError("Use a positive integer")
    return int(s)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", action="version", version=VERSION)
    commands = p.add_subparsers(dest="action", required=True)
    commands.add_parser("questions", help="15 groups, quick presets and CUSTOM")
    commands.add_parser("tools", help="Local executable discovery")
    commands.add_parser("doctor", help="Check the local installation and offline payloads")
    commands.add_parser("runs", help="Find saved local checkpoints").add_argument("--root")
    s = commands.add_parser(
        "start", help="Create a private run, scan and plan. Never executes the target."
    )
    s.add_argument("--root", required=True)
    s.add_argument("--preset", choices=[*PRESETS, "CUSTOM"], type=str.upper)
    s.add_argument("--choice", nargs=15)
    for k in ("include", "exclude", "metadata", "document", "git-ref", "nested", "asset"):
        s.add_argument("--" + k, action="append", default=[])
    s.add_argument("--base", help="Local Git ref for 3C")
    s.add_argument("--platform", choices=PLATFORMS, action="append", default=[])
    s.add_argument("--batch", type=positive, help="Files per transaction or tool group")
    s.add_argument("--timeout", type=positive, help="Override adaptive seconds per tool or test")
    s.add_argument("--sample", type=positive, help="Only for 9A")
    s.add_argument("--batches", type=positive, help="Stop after N transactions, then resume")
    helptext = {
        "status": "Read checkpoint totals",
        "progress": "Show a compact terminal summary",
        "pending": "Inspect the next page of checks, tasks, features and attempts",
        "cases": "Review approved synthetic expectations and results by page or ID",
        "resume": "Continue static work or check input drift (exit 3)",
        "refresh": "Reconcile input changes, invalidate old conclusions",
        "edit-begin": "Reserve one project for the 1C editor",
        "edit-end": "Release an abandoned 1C reservation without changing anything",
        "after": "Reconcile authorized fixes and prepare regression",
        "retry": "Retry unavailable tools or failed cases",
        "record": "Apply reviewed entries from RUN/evidence.json",
        "import-results": "Attach sanitized test counts from the selected host to this revision",
        "queue": "Load a reviewed, synthetic RUN/plan.json and show the approval digest",
        "exercise": "Execute the matching approved test queue only",
        "render": "Create a local dashboard, Markdown and CSVs",
        "validate": "Verify report integrity and check drift, not acceptance",
        "accept": "Require a verified report plus complete evidence (exit 4 otherwise)",
        "cleanup-plan": "Review a list of disposable files for 1C and 7C",
        "quarantine": "Move only individually approved disposable files out of the project",
    }
    for name, h in helptext.items():
        cmd = commands.add_parser(name, help=h)
        cmd.add_argument("--run", required=True)
        if name in ("resume", "refresh", "after", "retry", "exercise"):
            cmd.add_argument("--batches", type=positive)
        if name in ("exercise", "quarantine"):
            cmd.add_argument("--approve", required=True)
        if name == "import-results":
            cmd.add_argument("--format", choices=("junit", "xctest", "lcov"), required=True)
            cmd.add_argument("--file", required=True, help="Simple file name in RUN/evidence")
            cmd.add_argument("--platform", required=True, choices=PLATFORMS)
            cmd.add_argument("--revision", required=True, type=positive)
        if name == "queue":
            cmd.add_argument(
                "--stream", action="store_true", help="Read plan.ndjson one case at a time"
            )
        if name == "progress":
            cmd.add_argument("--lang", choices=("vi", "en"), default="vi")
        if name == "pending":
            cmd.add_argument("--kind", help="Include only one kind or case")
        if name == "cases":
            cmd.add_argument("--id", help="Test ID")
        if name in ("pending", "cases"):
            cmd.add_argument("--page", type=positive, default=1)
            cmd.add_argument("--size", type=positive, default=30)
        if name == "retry":
            choice = cmd.add_mutually_exclusive_group(required=True)
            choice.add_argument("--tool")
            choice.add_argument("--cases", action="store_true")
            cmd.add_argument("--timeout", type=positive)
        if name == "cleanup-plan":
            cmd.add_argument("--file", action="append", required=True)
    return p


def old(run, a):
    """Existing v1/v2 reports retain their original formats and limits. No new work under old permissions."""
    import outputs
    from scan import differences, scan

    state = read(run / "state/audit.json")
    if (
        state["id"] != run.name
        or state["version"] not in {"1.0", "1.1", "2.0.0"}
        or a.action not in ("render", "validate", "status", "resume")
    ):
        raise ValueError("Lượt cũ chỉ hỗ trợ status, resume, render và validate. Dùng start cho V3")
    if a.action == "status":
        show(state)
        return 0
    snap = read(run / "maps" / (norm(state["snapshot"]) + ".json"))
    review = read(run / "review.json")
    if a.action == "resume":
        new = scan(project(state["root"]), state["policy"])
        delta = differences(snap, new)
        changed = new["omissions"] != snap["omissions"] or any(delta.values())
        show(
            dict(choice=state["choice"], changed=changed, counts={k: len(r) for k, r in delta.items()})
        )
        return 3 if changed else 0
    if a.action == "render":
        outputs.render(run, state, snap, review)
    else:
        outputs.validate(run, state, snap, review)
    return 0


def advance(db, run, limit=None):
    """One committed transaction per step. Only resume after detecting drift."""
    p = get(db, "policy")
    mode = p["choice"][14]
    phase = get(db, "phase")
    paths = tools()
    put(run / "state/tools.json", paths)
    completed = 0
    while get(db, "phase") != "review":
        at = get(db, "phase")
        if at == "census":
            refresh(db, first=True)
        elif at == "reading":
            read_batch(db)
        elif at == "planning":
            plan(db)
        elif at == "tools":
            process(db, paths)
        else:
            raise ValueError("Sai giai đoạn")
        completed += 1
        checkpoint(db, run)
        if (
            (limit and completed >= limit)
            or mode == "15A"
            or (mode == "15B" and phase != get(db, "phase"))
        ):
            break
    if get(db, "phase") == "review":
        scenarios.automatic_candidates(db, run)
    routing(db, run)


def launch(a):
    policy = options(a)
    root = project(a.root)
    directory = project_store(root)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    with exclusive(directory):
        if (directory / ".editing.json").exists():
            raise ValueError("Có lượt 1C đang sửa. Kiểm tra runs và trạng thái trước")
        run = new_run(root)
        try:
            with journal(run, initial=dict(policy=policy, root=str(root))) as db:
                print(run, flush=True)
                advance(db, run, a.batches)
        except ValueError:
            # Remove only this invocation's empty checkpoint for an invalid initial scope.
            if (run / "state/audit.json").is_file() and read(run / "state/audit.json")[
                "phase"
            ] == "census":
                for name in ("state/tools.json", "state/audit.json", DB):
                    (run / name).unlink(missing_ok=True)
                for folder in (run / "state", run / "evidence", run):
                    folder.rmdir()
            raise


def pending(db, a):
    kind = " AND kind=?" if a.kind else ""
    args = [a.kind] if a.kind else []
    query = (
        """SELECT kind,id,status,detail FROM work
             WHERE status NOT IN ('PASS','N/A') AND id!='AUD-25'"""
        + kind
    )
    if not a.kind or a.kind == "case":
        query += " UNION ALL SELECT 'case',id,state,note FROM cases WHERE state!='PASS'"
    query += " ORDER BY 1,2 LIMIT ? OFFSET ?"
    show([dict(r) for r in db.execute(query, [*args, a.size, (a.page - 1) * a.size])])


def reservation(run, db, a):
    owner = run.parent / ".editing.json"
    current = read(owner)["id"] if owner.exists() else None
    if current and current != run.name:
        raise ValueError("Đang có lượt khác giữ quyền sửa cho dự án này")
    if a.action in ("edit-begin", "edit-end", "after", "quarantine", "cleanup-plan"):
        if "1C" not in get(db, "policy")["choice"]:
            raise ValueError("Chỉ 1C được giao sửa")
        if a.action == "edit-begin":
            if current or get(db, "phase") != "review" or drift(db):
                raise ValueError("Cần mốc hiện tại và chưa có người sửa")
            put(owner, dict(id=run.name, at=utc()))
            show({"editor": run.name})
            return True
        if a.action == "edit-end":
            if not current:
                raise ValueError("Không có lượt đang sửa")
            if drift(db):
                raise ValueError("Nguồn đã đổi, dùng after")
            owner.unlink()
            show({"released": run.name})
            return True
        if a.action == "after" and not current:
            raise ValueError("Cần edit-begin trước khi sửa hoặc refresh để đối chiếu")
    if current and a.action not in ("after", "edit-end", "quarantine"):
        raise ValueError("Hãy hoàn tất lần sửa bằng after hoặc edit-end")
    return False


def handle(a, run, db):
    action = a.action
    if action == "progress":
        from progress import report

        print(report(db, a.lang))
        return 0
    if action == "status":
        show(dict(version=VERSION, choices=get(db, "policy")["choice"], tools=summary(db), **tally(db)))
        return 0
    if action == "cases":
        query = "SELECT id, spec, state,note,rev FROM cases"
        args = []
        if a.id:
            query += " WHERE id=?"
            args.append(a.id)
        query += " ORDER BY id LIMIT ? OFFSET ?"
        show(
            [
                dict(id=i, case=json.loads(spec), state=status, evidence=clean(detail), revision=rev)
                for i, spec, status, detail, rev in db.execute(
                    query, (*args, a.size, (a.page - 1) * a.size)
                )
            ]
        )
        return 0
    if action == "pending":
        pending(db, a)
        return 0
    if reservation(run, db, a):
        return 0
    phase = get(db, "phase")
    if action in ("resume", "after", "refresh"):
        if phase != "census" and action == "resume":
            delta = drift(db)
            if delta:
                show({"drift": delta, "next": "refresh"})
                return 3
        if action in ("after", "refresh") and phase != "census":
            refresh(db, regression=action == "after")
            if action == "after":
                (run.parent / ".editing.json").unlink()
        advance(db, run, a.batches)
        show(tally(db))
        return 0
    if phase != "review":
        raise ValueError("Còn lô chưa xử lý. Dùng resume trước")
    if action in ("validate", "accept"):
        result = reports.validate(db, run, action == "accept")
        show(result)
        return 4 if result["accepted"] is False else 0
    if action == "render":
        if drift(db):
            raise ValueError("Nguồn đã thay đổi. Dùng refresh")
        print(reports.render(db, run))
    elif action == "record":
        if drift(db):
            raise ValueError("Nguồn đã thay đổi. Dùng refresh")
        show(record(db, read(run / "evidence.json")))
    elif action == "import-results":
        import receipts

        show(receipts.ingest(db, run, a))
    elif action == "queue":
        show(scenarios.enqueue(db, run, a.stream))
    elif action == "exercise":
        policy = get(db, "policy")
        limit = (
            1 if "15A" in policy["choice"] else policy["batch"] if "15B" in policy["choice"] else None
        )
        if a.batches:
            limit = min(limit, a.batches) if limit else a.batches
        result = scenarios.execute(db, a.approve, limit)
        show(result)
        if any(result["results"].get(s) for s in ("FAIL", "PARTIAL", "BLOCKED", "UNVERIFIED")):
            checkpoint(db, run)
            return 4
    elif action == "retry":
        if drift(db):
            raise ValueError("Nguồn đã thay đổi. Dùng refresh")
        with db:
            p = get(db, "policy")
            if a.timeout:
                p["timeout"] = a.timeout
                setmeta(db, policy=p, plan=None)
            if a.cases:
                db.execute(
                    "UPDATE cases SET state='NOT_RUN',note='' WHERE state NOT IN ('PASS','NOT_RUN')"
                )
                scenarios.reconcile(db)
            else:
                cursor = db.execute(
                    """UPDATE jobs SET state='PENDING',detail='' WHERE tool=? AND
                                   state IN ('BLOCKED','UNVERIFIED')""",
                    (a.tool,),
                )
                if not cursor.rowcount:
                    raise ValueError("Không có lô cần thử lại cho công cụ này")
                setmeta(db, phase="tools")
            setmeta(db, generation=get(db, "generation") + 1)
        if not a.cases:
            advance(db, run, a.batches)
        show(tally(db))
    elif action in ("cleanup-plan", "quarantine"):
        import cleanup

        show(cleanup.handle(db, run, a))
    checkpoint(db, run)
    routing(db, run)
    return 0


def doctor():
    import platform

    info = dict(
        version=VERSION,
        python=sys.version.split()[0],
        platform=platform.system(),
        architecture=platform.machine(),
        sqlite=sqlite3.sqlite_version,
        bundled=bundled(),
        tools=tools(),
        sandbox=Path("/usr/bin/sandbox-exec").is_file(),
        mcp_registration="not changed",
    )
    if bundled():
        source = BUNDLE / "sources"
        if (BUNDLE / "clients.py").is_file():
            check = subprocess.run(
                [sys.executable, "-IB", BUNDLE / "clients.py", "check"], capture_output=True
            )
            info["installation"] = (
                json.loads(check.stdout)
                if check.stdout
                else {"error": "Managed installation unreadable"}
            )
            info["client_check"] = check.returncode
        else:
            info["client_check"] = 2
        verify = subprocess.run([sys.executable, "-IB", source / "restore.py"], capture_output=True)
        info["source_check"] = verify.returncode
        info["source_packs"] = verify.stdout.count(b"SHA-256 OK")
        info["chromium"] = (
            BUNDLE / "browser/chrome-mac/Chromium.app/Contents/MacOS/Chromium"
        ).is_file()
        info["missing"] = [
            n
            for n in (
                "serena",
                "codebase-memory-mcp",
                "node",
                "context-mode",
                "playwright-mcp",
                "ast-grep",
                "jscpd",
                "syft",
                "lychee",
                "shellcheck",
                "pytest",
                "gitleaks",
                "pyright-langserver",
                "typescript-language-server",
                "playwright",
                "depcruise",
                "deslop-please",
                "tsc",
                "tree-sitter",
                "rg",
                "pyright",
                "lighthouse",
                "knip",
            )
            if not (BUNDLE / "bin" / n).is_file()
        ]
        info["engines"] = {}
        for name, entry in {
            "pytest": "python/pytest/pytest/__init__.py",
            "pluggy": "python/pluggy/pluggy/__init__.py",
            "iniconfig": "python/iniconfig/iniconfig/__init__.py",
            "packaging": "python/packaging/packaging/__init__.py",
            "pygments": "python/pygments/pygments/__init__.py",
            "pixelmatch": "js/pixelmatch/index.js",
            "pngjs": "js/pngjs/lib/png.js",
            "shellcheck": "shellcheck",
        }.items():
            found = (BUNDLE / "engines" / entry).is_file()
            info["engines"][name] = found
            if not found:
                info["missing"].append("engines/" + entry)
    show(info)
    return (
        2
        if bundled()
        and (info["source_check"] or info["client_check"] or info["missing"] or not info["chromium"])
        else 0
    )


def execute(a):
    if a.action == "questions":
        show(questionnaire())
    elif a.action == "tools":
        show(tools())
    elif a.action == "doctor":
        return doctor()
    elif a.action == "runs":
        root = str(project(a.root)) if a.root else None
        entries = []
        for f in sorted(physical(CENTRE).glob("*/*/state/audit.json")):
            try:
                v = read(f)
                if not root or v["root"] == root:
                    entries.append(
                        dict(
                            run=str(f.parents[1]),
                            phase=v["phase"],
                            version=v["version"],
                            editing=(f.parents[2] / ".editing.json").exists(),
                        )
                    )
            except (ValueError, KeyError, OSError):
                continue
        show(entries)
    elif a.action == "start":
        launch(a)
    else:
        run = verify_dir(a.run)
        if not (run / DB).exists():
            return old(run, a)
        if a.action in ("status", "pending", "cases", "progress"):
            with journal(run, readonly=True) as db:
                return handle(a, run, db)
        with exclusive(run.parent), journal(run) as db:
            from scratch import recover

            recover(run)
            return handle(a, run, db)
    return 0


def main():
    os.umask(0o077)
    try:
        return execute(parser().parse_args())
    except KeyboardInterrupt:
        print("Đã dừng. Kiểm tra runs và resume từ giao dịch đã lưu.", file=sys.stderr)
        return 130
    except (
        ValueError,
        OSError,
        KeyError,
        TypeError,
        OverflowError,
        sqlite3.Error,
        subprocess.SubprocessError,
    ) as e:
        print(clean(str(e))[:300], file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
