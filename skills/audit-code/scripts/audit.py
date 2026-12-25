"""audit-code 2.0.0. No project commands, destructive operations or network."""

from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from scan import norm, scan, differences, clean
from dispatch import choices, dispatch
from outputs import template, render, validate

CENTRE = Path.home() / "AI-DEV/02_DEV_TOOLKIT/audits/audit-code"
TOOLBOX = Path.home() / "AI-DEV/02_DEV_TOOLKIT/skills/audit-code-v1.0/local-tools"


def tools():
    paths = [
        TOOLBOX / "bin",
        TOOLBOX / "node_modules/.bin",
        TOOLBOX / "clamav/bin",
        Path.home() / "Desktop/AI_DEV_HARNESS/.local/bin",
    ]
    names = "codebase-memory-mcp serena ast-grep tree-sitter deslop-please gitleaks shellcheck syft lychee jscpd knip depcruise playwright lighthouse maestro clamscan malcontent xcodebuild adb docker".split()
    if os.environ.get("AUDIT_CODE_BUNDLED") == "1":
        paths = []
        names.extend("context-mode playwright-mcp node rg tsc pyright pyright-langserver typescript-language-server".split())
    return {
        n: shutil.which(
            n, path=os.pathsep.join([*map(str, paths), os.getenv("PATH", "")])
        )
        for n in names
    }


def physical(path):
    arg = Path(path).expanduser()
    if (
        not arg.is_absolute()
        or ".." in arg.parts
        or arg.resolve() != arg
        or any(p.is_symlink() for p in (arg, *arg.parents))
    ):
        raise ValueError("Cần đường dẫn tuyệt đối thực, không qua liên kết")
    return arg


def put(path, data):
    if path.parent.resolve() != path.parent or path.is_symlink():
        raise ValueError("Từ chối liên kết")
    with tempfile.NamedTemporaryFile(
        dir=path.parent, delete=False, mode="w", encoding="utf-8"
    ) as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    os.replace(f.name, path)


def read(path):
    p = physical(path)
    if not p.is_file() or p.stat().st_nlink != 1:
        raise ValueError("Tệp trạng thái không hợp lệ")
    return json.loads(p.read_text(encoding="utf-8"))


def utc():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def start(a):
    root = physical(a.root)
    centre = physical(CENTRE)
    if (
        not root.is_dir()
        or root in (Path.home(), Path(root.anchor), centre)
        or centre.is_relative_to(root)
        or root.is_relative_to(centre)
    ):
        raise ValueError("Phạm vi không phù hợp hoặc chồng thư mục báo cáo")
    if clean(root) != str(root):
        raise ValueError("Đường dẫn chứa thông tin cần ẩn")
    rules = {
        k: [norm(i) for i in getattr(a, k)] for k in ("include", "exclude", "metadata")
    }
    rules["documents"] = [norm(p) for p in a.document]
    choices(a.choice, rules)
    label = root.name + "-" + hashlib.sha256(str(root).encode()).hexdigest()[:10]
    run = centre / label / (utc() + "-" + uuid.uuid4().hex[:8])
    physical(run)
    data = scan(root, rules)
    if a.choice[2] != "3A" and not data["files"]:
        raise ValueError("Phạm vi trống")
    inventory = tools()
    routing = dispatch(root, data, {"choice": a.choice, "policy": rules, "snapshot": "before"}, inventory)
    run.mkdir(parents=True, mode=0o700)
    for d in ("state", "maps", "evidence"):
        (run / d).mkdir()
    state = {
        "version": "2.0.0",
        "root": str(root),
        "choice": a.choice,
        "policy": rules,
        "started": utc(),
        "id": run.name,
        "phase": "inventory",
        "snapshot": "before",
        "next": "Đối chiếu bản đồ và ghi bằng chứng",
    }
    put(run / "state/audit.json", state)
    put(run / "maps/before.json", data)
    put(run / "state/tools.json", inventory)
    put(run / "state/routes.json", routing)
    review = template(state)
    review["tests"].extend(routing["automatic"])
    review["tests"].extend([name, "AI", "N/A", "NOT_RUN", "Chờ đối chiếu"]
                           for name in routing["host"])
    put(run / "review.json", review)
    state["phase"] = "review"
    put(run / "state/audit.json", state)
    print(run)


def execute(a):
    if a.action == "tools":
        print(json.dumps(tools(), indent=2))
        return
    if a.action == "start":
        start(a)
        return
    run = physical(a.run)
    if run.parent.parent != physical(CENTRE):
        raise ValueError("Lượt không thuộc thư mục kết quả")
    sp = run / "state/audit.json"
    state = read(sp)
    if state["id"] != run.name or state["phase"] == "inventory":
        raise ValueError("Lượt chưa hoàn tất kiểm kê hoặc sai định danh")
    snap = read(run / "maps" / (norm(state["snapshot"]) + ".json"))
    review = read(run / "review.json")
    if a.action in ("resume", "after"):
        if a.action == "after" and state["choice"][0] != "1C":
            raise ValueError("Chỉ ghi mốc sửa cho 1C")
        root = physical(state["root"])
        if not root.is_dir():
            raise ValueError("Không tìm thấy dự án")
        now = scan(root, state["policy"])
        delta = differences(snap, now)
        summary = {k: len(v) for k, v in delta.items()}
        if a.action == "after":
            key = "after-" + utc() + "-" + uuid.uuid4().hex[:5]
            put(run / "maps" / (key + ".json"), now)
            put(run / "maps" / (key + "-diff.json"), delta)
            state.update(
                snapshot=key, phase="retest", next="Đối chiếu thay đổi và kiểm thử lại"
            )
            if len(state["choice"]) == 8:
                routing = dispatch(root, now, state, tools())
                put(run / "state" / (key + "-routes.json"), routing)
                review["tests"].extend([[key + " " + row[0], *row[1:]] for row in routing["automatic"]])
                review["tests"].extend([key + " " + name, "AI", "N/A", "NOT_RUN", "Kiểm tra lại"]
                                       for name in routing["host"])
                put(run / "review.json", review)
            put(sp, state)
        print(
            json.dumps(
                {
                    "choice": state["choice"],
                    "next": state["next"],
                    "counts": summary,
                    "omissions_changed": now["omissions"] != snap["omissions"],
                },
                ensure_ascii=False,
            )
        )
        if a.action == "resume" and (
            any(summary.values()) or now["omissions"] != snap["omissions"]
        ):
            put(run / "state/drift.json", delta)
            return 3
    elif a.action == "render":
        render(run, state, snap, review)
        state.update(phase="reported", next=review["next"])
        put(sp, state)
    else:
        validate(run, state, snap, review)
    return 0


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("tools")
    s = sub.add_parser("start")
    s.add_argument("--root", required=True)
    s.add_argument("--choice", nargs=8, required=True)
    s.add_argument("--document", action="append", default=[])
    for n in ("include", "exclude", "metadata"):
        s.add_argument("--" + n, action="append", default=[])
    for n in ("resume", "after", "render", "validate"):
        sub.add_parser(n).add_argument("--run", required=True)
    try:
        return execute(p.parse_args())
    except (ValueError, OSError, KeyError, TypeError) as e:
        print(clean(str(e))[:260], file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
