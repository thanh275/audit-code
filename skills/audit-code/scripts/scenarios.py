"""Typed synthetic test plans. A report or an unreviewed file can never start the target."""

import copy
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import suppress
from pathlib import Path

from inventory import approved_copy, drift
from isolate import BIN, BUNDLE, bundled, environment, run, timeout
from ledger import event, fingerprint, get, one, read, serial, setmeta, writer
from scan import clean, norm

HERE = Path(__file__).resolve().parent
ENGINES = {
    "pytest",
    "sqlite",
    "javascript",
    "unittest",
    "python",
    "state",
    "python-cli",
    "python-check",
    "node-test",
    "node-check",
    "web",
}
LOGIC = {"sqlite", "javascript", "python", "state", "python-cli"}
EXISTING = {"pytest", "unittest", "node-test"}
BUILDS = {"python-check", "node-check"}
ACTIONS = {
    "click",
    "fill",
    "check",
    "select",
    "press",
    "text",
    "value",
    "visible",
    "hidden",
    "disabled",
    "enabled",
    "count",
    "reload",
    "back",
    "layout",
    "route",
    "disconnect",
    "reconnect",
    "restart",
}
KINDS = {
    "build",
    "logic",
    "unit",
    "integration",
    "consistency",
    "recovery",
    "performance",
    "functional",
    "interface",
    "regression",
}
ID = re.compile(r"[a-zA-Z][a-zA-Z0-9_.-]*")
RESULTS = {"PASS", "FAIL", "BLOCKED", "NOT_RUN", "UNVERIFIED", "PARTIAL", "N/A"}


def public_identifier(s):
    return isinstance(s, str) and s.isidentifier() and not s.startswith("_")


def validate_step(step, web=False):
    if not isinstance(step, dict):
        raise ValueError("Expected a step object")
    if web:
        action = step.get("action")
        if action not in ACTIONS or set(step) - {"action", "selector", "value"}:
            raise ValueError("Unsupported browser step")
        if action not in {
            "reload",
            "back",
            "layout",
            "route",
            "disconnect",
            "reconnect",
            "restart",
        } and not (isinstance(step.get("selector"), str) and step["selector"].strip()):
            raise ValueError("Selector required")
        if action in {"fill", "press", "select", "text", "value", "route"} and not isinstance(
            step.get("value"), str
        ):
            raise ValueError("Expected text value")
        if action == "route" and not re.fullmatch(r"/(?!/)[^\\\s]*", step["value"]):
            raise ValueError("Use a local route")
        if action == "check" and type(step.get("value")) is not bool:
            raise ValueError("Expected boolean")
        if action == "count" and type(step.get("value")) is not int:
            raise ValueError("Expected integer")
    else:
        if not public_identifier(step.get("function")) or not isinstance(step.get("args", []), list):
            raise ValueError("Expected public function and argument array")
        if ("expect" in step) == ("raises" in step):
            raise ValueError("One approved expectation per step")
        if "raises" in step and not public_identifier(step["raises"]):
            raise ValueError("Expected an exception type")


def validate(spec, p):
    v = p["choice"]
    if "2A" in v:
        raise ValueError("2A cấm chạy dự án")
    if not isinstance(spec, dict) or not ID.fullmatch(spec.get("id", "")):
        raise ValueError("Mã bài thử không hợp lệ")
    engine = spec.get("engine")
    target = norm(spec["target"])
    if engine not in ENGINES or spec.get("category") not in KINDS:
        raise ValueError("Loại bài thử không được hỗ trợ")
    allowed = {
        "id",
        "category",
        "target",
        "engine",
        "include",
        "basis",
        "related",
        "platform",
        "covers",
        "maxElapsedMs",
    }
    if not isinstance(spec.get("covers", []), list) or any(
        not isinstance(i, dict)
        or set(i) != {"kind", "id"}
        or i["kind"] not in ("feature", "screen", "requirement")
        or not isinstance(i["id"], str)
        or not i["id"].strip()
        for i in spec.get("covers", [])
    ):
        raise ValueError("Use explicit feature, screen or requirement links")
    if "maxElapsedMs" in spec and (type(spec["maxElapsedMs"]) is not int or spec["maxElapsedMs"] <= 0):
        raise ValueError("Use a positive millisecond budget")
    if engine in LOGIC and "10C" not in v:
        raise ValueError("Tạo bài thử nghiệp vụ cần 10C")
    if engine in EXISTING and "10A" in v:
        raise ValueError("10A chỉ phân tích logic tĩnh")
    if not isinstance(spec.get("basis"), str) or not spec["basis"].strip():
        raise ValueError("Cần căn cứ cho kết quả mong đợi")
    for field in ("include", "related"):
        paths = spec.get(field, [])
        if not isinstance(paths, list) or not all(isinstance(x, str) and norm(x) for x in paths):
            raise ValueError("Cần danh sách đường dẫn tương đối")
    if engine == "web":
        if "5B" not in v:
            raise ValueError("Chỉ 5B chạy trình duyệt thử. 5C cần thiết bị thật")
        if not target.lower().endswith((".html", ".htm")):
            raise ValueError("Dùng trang HTML thử nghiệm độc lập")
        allowed.update(
            {
                "steps",
                "viewport",
                "explore",
                "axe",
                "visual",
                "expectedImage",
                "waitMs",
                "maxLoadMs",
                "responses",
                "compare",
            }
        )
        if "compare" in spec:
            d = spec["compare"]
            if (
                not isinstance(d, dict)
                or set(d) != {"reference", "maxPixels", "threshold"}
                or d["reference"] not in spec.get("include", [])
                or d["reference"] == target
                or not d["reference"].lower().endswith((".html", ".htm"))
                or type(d["maxPixels"]) is not int
                or d["maxPixels"] < 0
                or type(d["threshold"]) not in (int, float)
                or not 0 <= d["threshold"] <= 1
            ):
                raise ValueError(
                    "Compare needs a reviewed reference HTML, allowed pixels and a threshold 0..1"
                )
        if "responses" in spec:
            if "10C" not in v or not isinstance(spec["responses"], list):
                raise ValueError("Reviewed mock responses require 10C")
            for r in spec["responses"]:
                if (
                    not isinstance(r, dict)
                    or set(r) != {"method", "path", "status", "json"}
                    or not re.fullmatch(r"/(?!/)[a-zA-Z0-9_./-]+", r["path"])
                    or ".." in r["path"]
                    or r["method"] not in {"GET", "POST", "PUT", "PATCH", "DELETE"}
                    or type(r["status"]) is not int
                    or not 200 <= r["status"] <= 599
                ):
                    raise ValueError("Expected synthetic local responses")
        if (spec.get("explore") or spec.get("steps")) and "10C" not in v:
            raise ValueError("Kịch bản tương tác mới cần 10C")
        for key in ("explore", "axe", "visual"):
            if key in spec and type(spec[key]) is not bool:
                raise ValueError("Dùng true/false")
        if (
            not isinstance(spec.get("viewport"), list)
            or len(spec["viewport"]) != 2
            or not all(type(i) is int and 100 <= i <= 8192 for i in spec["viewport"])
        ):
            raise ValueError("Kích thước trình duyệt không hợp lệ")
        if "expectedImage" in spec and not re.fullmatch("[a-f0-9]{64}", spec["expectedImage"]):
            raise ValueError("Cần SHA-256 ảnh chuẩn")
        for k in ("waitMs", "maxLoadMs"):
            if k in spec and (type(spec[k]) is not int or spec[k] <= 0):
                raise ValueError("Cần số mili giây dương")
        for step in spec.get("steps", []):
            validate_step(step, True)
    elif engine == "sqlite":
        if "12B" not in v:
            raise ValueError("A disposable database needs 12B")
        allowed.add("steps")
        from contracts import validate_sql

        validate_sql(spec)
    elif engine.startswith("node") or engine == "javascript":
        if engine == "javascript":
            allowed.update({"function", "args", "expect", "raises"})
            validate_step(spec)
        if not target.endswith((".js", ".cjs", ".mjs")):
            raise ValueError("Cần tệp JavaScript")
    else:
        if not target.endswith(".py"):
            raise ValueError("Cần tệp Python")
        if engine == "python":
            allowed.update({"function", "args", "expect", "raises"})
            validate_step(spec)
        if engine == "state":
            allowed.update({"factory", "args", "steps"})
            if (
                not public_identifier(spec.get("factory"))
                or not isinstance(spec.get("args", []), list)
                or not spec.get("steps")
            ):
                raise ValueError("Cần tên lớp, tham số và các bước")
            for step in spec["steps"]:
                if set(step) - {"function", "args", "expect", "raises"}:
                    raise ValueError("Thao tác không được hỗ trợ")
                validate_step(step)
        if engine == "python-cli":
            allowed.update({"args", "stdout", "exit"})
            if (
                not isinstance(spec.get("args", []), list)
                or not all(isinstance(a, str) for a in spec.get("args", []))
                or not isinstance(spec.get("stdout"), str)
                or type(spec.get("exit")) is not int
            ):
                raise ValueError("Cần đối chiếu stdout và mã thoát")
    if set(spec) - allowed:
        raise ValueError("Trường bài thử chưa hỗ trợ")
    platform = spec.get(
        "platform", {"web": "web", "sqlite": "database", "python-cli": "cli"}.get(engine, "backend")
    )
    if (
        platform not in {"web", "backend", "cli", "database", "services"}
        or (p["platform"] and platform not in p["platform"])
        or (engine == "web" and platform != "web")
        or (engine == "sqlite" and platform != "database")
    ):
        raise ValueError("Sai nền tảng hoặc cần môi trường kiểm thử riêng")
    if clean(serial(spec)) != serial(spec) or "\x00" in serial(spec):
        raise ValueError("Loại dữ liệu nhạy cảm trước khi tạo kế hoạch")


def expand(entry):
    """Expand explicitly specified oracles, never guess product rules."""
    s = copy.deepcopy(entry)
    if not isinstance(s, dict):
        raise ValueError("Invalid scenario")
    if "model" in s:
        from contracts import states

        model = s.pop("model")
        for case in states(s, model):
            yield from expand(case)
    elif "boundary" in s:
        from contracts import contracts

        rule = s.pop("boundary")
        yield from contracts(s, rule)
    elif "examples" in s:
        variants = s.pop("examples")
        if not isinstance(variants, list) or not variants:
            raise ValueError("Empty example list")
        for i, overrides in enumerate(variants, 1):
            if not isinstance(overrides, dict) or set(overrides) - {
                "args",
                "expect",
                "raises",
                "steps",
                "stdout",
                "exit",
            }:
                raise ValueError("Example may only specify inputs and expectations")
            yield from expand(dict(s, **overrides, id=s["id"] + f".case{i}"))
    elif s.get("engine") == "web":
        viewports = s.pop("viewports", None)
        if viewports is not None:
            if not viewports or not isinstance(viewports, list) or "viewport" in s:
                raise ValueError("Invalid viewport list")
            for i, size in enumerate(viewports, 1):
                yield dict(s, viewport=size, id=s["id"] + f".screen{i}")
        else:
            s.setdefault("viewport", [1280, 800])
            yield s
    else:
        yield s


def subjects(s):
    return sorted(set([s["target"], *s.get("include", [])]))


def plan_id(db):
    import hashlib

    h = hashlib.sha256(serial([get(db, "policy"), get(db, "rev"), get(db, "id")]).encode())
    for (spec,) in db.execute("SELECT spec FROM cases ORDER BY id"):
        h.update(spec.encode())
        config = json.loads(spec)
        for path in subjects(config) + config.get("related", []):
            row = db.execute("SELECT digest,clean FROM files WHERE path=?", (path,)).fetchone()
            if row is None or not row["clean"]:
                raise ValueError("Đầu vào thử không còn trong phạm vi hoặc cần lọc")
            h.update(row["digest"].encode())
    return h.hexdigest()


def entries(run_dir, stream):
    if stream:
        from ledger import secure_file

        with secure_file(run_dir / "plan.ndjson").open(encoding="utf-8") as source:
            for line in source:
                if line.strip():
                    yield json.loads(line)
        return
    plan = read(run_dir / "plan.json")
    if not isinstance(plan, dict) or set(plan) != {"cases"} or not isinstance(plan["cases"], list):
        raise ValueError("Plan requires a cases list")
    yield from plan["cases"]


def enqueue(db, run_dir, stream=False):
    policy = get(db, "policy")
    if "2A" in policy["choice"]:
        raise ValueError("Không nạp bài thử khi chỉ đọc")
    if drift(db):
        raise ValueError("Đầu vào đã thay đổi, cần refresh")
    from ledger import digest

    name = "plan.ndjson" if stream else "plan.json"
    identity = digest(run_dir / name)
    with db:
        db.execute("DROP TABLE IF EXISTS temp.previous")
        db.execute("CREATE TEMP TABLE previous AS SELECT * FROM cases")
        db.execute("CREATE UNIQUE INDEX temp.previous_case ON previous(id)")
        db.execute("DELETE FROM cases")
        db.execute("DELETE FROM coverage")
        for entry in entries(run_dir, stream):
            for spec in expand(entry):
                validate(spec, policy)
                for path in subjects(spec) + spec.get("related", []):
                    f = db.execute("SELECT * FROM files WHERE path=?", (path,)).fetchone()
                    if (
                        not f
                        or f["origin"]
                        or not f["clean"]
                        or (
                            f["status"] != "READ"
                            and not (
                                spec["engine"] == "web"
                                and path in spec.get("include", [])
                                and f["status"] == "ASSET"
                            )
                        )
                    ):
                        raise ValueError("Cần tệp thử có hash, đã lọc trong thư mục làm việc")
                if spec.get("covers") and (
                    spec["engine"] in BUILDS
                    or spec["engine"] == "web"
                    and not any(
                        step["action"]
                        in (
                            "text",
                            "value",
                            "visible",
                            "hidden",
                            "count",
                            "route",
                            "disabled",
                            "enabled",
                        )
                        for step in spec.get("steps", [])
                    )
                    and any(c["kind"] != "screen" for c in spec["covers"])
                ):
                    raise ValueError("Coverage needs a behavioral assertion")
                for link in spec.get("covers", []):
                    values = (link["kind"], link["id"])
                    if not db.execute("SELECT 1 FROM work WHERE kind=? AND id=?", values).fetchone():
                        raise ValueError("Unknown requirement, screen or feature")
                    db.execute("INSERT INTO coverage VALUES(?,?,?)", (spec["id"], *values))
                original = db.execute(
                    "SELECT spec,state,note,rev,seconds FROM previous WHERE id=?", (spec["id"],)
                ).fetchone()
                status, note, rev, t = ("NOT_RUN", "", get(db, "rev"), 0)
                if original and original[0] == serial(spec):
                    status, note, rev, t = original[1:]
                db.execute(
                    "INSERT INTO cases VALUES(?,?,?,?,?,?,?,?,?)",
                    (
                        spec["id"],
                        spec["category"],
                        spec["target"],
                        spec["engine"],
                        serial(spec),
                        status,
                        note,
                        rev,
                        t,
                    ),
                )
        if not one(db, "SELECT count(*) FROM cases"):
            raise ValueError("Plan requires at least one case")
        for (key,) in db.execute("""SELECT p.id FROM previous p LEFT JOIN cases c ON c.id=p.id
                       WHERE p.state='FAIL' AND (c.id IS NULL OR p.spec!=c.spec)"""):
            db.execute(
                "REPLACE INTO work VALUES('finding',?,'UNVERIFIED',?,?)",
                (
                    "retired-" + key,
                    "Failed check replaced or removed. Explain and review.",
                    get(db, "rev"),
                ),
            )
        approval = plan_id(db)
        reconcile(db)
        if digest(run_dir / name) != identity:
            raise ValueError("Plan changed while queuing")
        setmeta(db, generation=get(db, "generation") + 1, plan=approval, reviewed_plan=[name, identity])
        event(db, "test-plan", approval, "QUEUED", str(one(db, "SELECT count(*) FROM cases")))
    return {"plan": approval, "cases": one(db, "SELECT count(*) FROM cases")}


def reconcile(db):
    """Only user-reviewed links count. Keep manual failures independent from machine results."""
    db.execute("""UPDATE work SET status='UNVERIFIED',detail='Cần xác minh lại'
      WHERE kind IN ('feature','screen','requirement') AND detail LIKE '12_THU_NGHIEM.csv • %'""")
    db.execute("""WITH results AS (
        SELECT kind,item,count(*) n,sum(state='PASS') ok,sum(state='FAIL') bad
        FROM coverage JOIN cases USING (id) GROUP BY kind,item)
      UPDATE work SET status=CASE WHEN r.bad>0 THEN 'FAIL' WHEN r.ok=r.n THEN 'PASS' ELSE 'UNVERIFIED' END,
          detail='12_THU_NGHIEM.csv • '||r.ok||'/'||r.n||' đã qua'
        FROM results r WHERE work.kind=r.kind AND work.id=r.item
        AND work.status IN ('UNVERIFIED','NOT_RUN','NOT_FOUND')""")
    if "4A" not in get(db, "policy")["choice"]:
        done = one(
            db,
            """SELECT count(*) FROM cases WHERE engine='web' AND state='PASS'
                      AND CASE WHEN json_valid(note) THEN json_extract(note,'$.mcp')='RAN' ELSE 0 END""",
        )
        db.execute("""UPDATE work SET status='NOT_RUN',detail='Cần xác minh lại'
                  WHERE kind='host' AND id='audit_browser' AND detail LIKE 'MCP browser • %'""")
        if done and done == one(db, "SELECT count(*) FROM cases WHERE engine='web'"):
            db.execute(
                """UPDATE work SET status='PASS',detail=? WHERE
                       kind='host' AND id='audit_browser' AND status='NOT_RUN'""",
                (f"MCP browser • {done} initial snapshots",),
            )


def invalidate(db, rev, delta):
    """Keep unchanged evidence. Direct inputs take precedence over regression preferences."""
    policy = get(db, "policy")
    changed = {
        p
        for p, k in db.execute("SELECT path,change FROM changes WHERE rev=?", (rev,))
        if k not in ("affected", "dependent")
    }
    related = {p for (p,) in db.execute("SELECT path FROM changes WHERE rev=?", (rev,))}
    modules = {p.partition("/")[0] if "/" in p else "." for p in changed}
    for key, raw in db.execute("SELECT id,spec FROM cases"):
        s = json.loads(raw)
        targets = set(subjects(s))
        critical = bool(targets & changed)
        depends = bool((targets | set(s.get("related", []))) & related)
        module = any((p.partition("/")[0] if "/" in p else ".") in modules for p in targets)
        if (
            "11C" in policy["choice"]
            or critical
            or ("11B" in policy["choice"] and (depends or module))
            or not delta
            or ("git" in delta and not changed)
            or "omissions" in delta
        ):
            db.execute(
                "UPDATE cases SET state='NOT_RUN',rev=?,seconds=0,note='Retest' WHERE id=?", (rev, key)
            )
        elif depends:
            db.execute(
                "UPDATE cases SET state='UNVERIFIED',note='Related input changed' WHERE id=?", (key,)
            )
    setmeta(db, plan=None)


def automatic_candidates(db, run_dir):
    """Draft a reviewable plan only. No commands, imports or test data from project instructions."""
    v = get(db, "policy")["choice"]
    if "2A" in v:
        return
    from design import draft

    draft(db, run_dir)
    platforms = get(db, "policy")["platform"]
    with writer(run_dir / "suggestions.json") as out:
        out.write('{"cases":[\n')
        first = True
        for r in db.execute("""SELECT path,ext FROM files WHERE status='READ' AND clean=1 AND origin=''
                            AND kind='code' ORDER BY path"""):
            target, ext = r
            p = Path(target)
            if any(
                part in {"vendor", "node_modules", ".venv", "third_party", "Pods", "external"}
                for part in p.parts
            ):
                continue
            engine = None
            if ext in {"html", "htm"} and "5B" in v:
                engine = "web"
            elif ext == "py":
                engine = "python-check"
                if (p.name.startswith("test_") or p.name.endswith("_test.py")) and "10A" not in v:
                    suite = db.execute(
                        """SELECT 1 FROM facts WHERE path=? AND type='import'
                        AND (value='unittest' OR value LIKE 'unittest.%')""",
                        (target,),
                    ).fetchone()
                    engine = "unittest" if suite else "pytest"
            elif ext in ("mjs", "js", "cjs"):
                engine = "node-test" if ".test." in p.name and "10A" not in v else "node-check"
            if not engine:
                continue
            platform = "web" if engine == "web" else "cli" if platforms == ["cli"] else "backend"
            if platforms and platform not in platforms:
                continue
            spec = dict(
                id="T" + fingerprint(target)[:18],
                target=target,
                engine=engine,
                platform=platform,
                category="interface" if engine == "web" else "unit" if engine in EXISTING else "build",
                basis="Layout and accessible controls"
                if engine == "web"
                else "Existing test assertions"
                if engine in EXISTING
                else "Language syntax",
            )
            if engine in {"web", "unittest", "node-test", "pytest"}:
                refs = [
                    name
                    for (name,) in db.execute(
                        """WITH RECURSIVE deps(path) AS (
                    VALUES(?) UNION SELECT e.target FROM edges e JOIN deps d ON d.path=e.path
                        WHERE e.kind IN ('import','link'))
                    SELECT f.path FROM deps JOIN files f USING(path)
                    WHERE (f.status='READ' OR (f.status='ASSET' AND ?='web'))
                      AND f.clean=1 AND f.origin='' AND f.path!=? AND f.kind!='doc'
                    ORDER BY f.path""",
                        (target, engine, target),
                    )
                ]
                if refs:
                    spec["include"] = refs
            if engine == "web":
                spec.update(viewports=[[375, 812], [1280, 800]], explore="10C" in v)
            if not first:
                out.write(",\n")
            out.write(serial(spec))
            first = False
        out.write("\n]}\n")


def browser(work, src, spec, seconds, with_mcp):
    if (
        not bundled()
        or not (BUNDLE / "browser/chrome-mac/Chromium.app/Contents/MacOS/Chromium").is_file()
    ):
        raise OSError("Bundled Chromium required")
    # Chromium needs its own sandbox. Use intercepted, in-memory origins and no inherited cookies.
    with tempfile.TemporaryFile(dir=work) as out:
        proc = subprocess.Popen(
            [BIN / "node", HERE / "browser_trial.cjs"],
            cwd=src,
            env=environment(work),
            stdin=subprocess.PIPE,
            stdout=out,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        try:
            proc.communicate(serial(spec).encode(), timeout=seconds)
        finally:
            with suppress(ProcessLookupError):
                os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
        out.seek(0)
        if proc.returncode:
            return "BLOCKED", f"Browser stopped, exit={proc.returncode}"
        stats = json.load(out)
        if with_mcp:
            from mcp_browser import snapshot

            try:
                stats.update(snapshot(work, spec, seconds))
            except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
                stats.update(mcp="BLOCKED")
                stats["skipped"] += 1
        return outcome(stats)


def outcome(info):
    if not all(type(info[k]) is int and info[k] >= 0 for k in ("total", "failed", "skipped", "errors")):
        raise ValueError("Unexpected result")
    if info["failed"]:
        status = "FAIL"
    elif not info["total"] or info["errors"] >= info["total"] or info["skipped"] >= info["total"]:
        status = "BLOCKED"
    elif info["errors"] or info["skipped"]:
        status = "PARTIAL"
    else:
        status = "PASS"
    return status, serial(info)


def trial(db, spec):
    engine = spec["engine"]
    policy = get(db, "policy")
    validate(spec, policy)
    files = subjects(spec)
    rows = [db.execute("SELECT size FROM files WHERE path=?", (path,)).fetchone() for path in files]
    seconds = timeout(policy, rows)
    if not policy.get("timeout"):
        seconds += len(spec.get("steps", [])) * 5
        if spec.get("explore"):
            n = one(db, "SELECT count(*) FROM facts WHERE path=? AND type='control'", (spec["target"],))
            seconds += n * (2 + spec.get("waitMs", 3500) / 1000)
    from scratch import scratch

    with scratch(db) as work:
        src = work / "fixture"
        src.mkdir()
        approved_copy(db, src, files, web=engine == "web")
        if engine == "web":
            return browser(work, src, spec, seconds, "4A" not in policy["choice"])
        data = serial(spec).encode()
        if engine == "javascript":
            if not bundled():
                return "BLOCKED", "Use the installed Node runtime"
            driver = work / "trial.cjs"
            driver.write_bytes((HERE / "javascript_trial.cjs").read_bytes())
            argv = [BUNDLE / "runtime/bin/node", driver]
        elif engine.startswith("node"):
            if not bundled():
                return "BLOCKED", "Use the installed Node runtime"
            flags = (
                ["--check"]
                if engine == "node-check"
                else ["--test", "--test-reporter=tap", "--test-isolation=none"]
            )
            argv = [BUNDLE / "runtime/bin/node", *flags, src / spec["target"]]
        elif engine == "pytest":
            if not bundled() or not (BUNDLE / "engines/python/pytest/pytest/__init__.py").is_file():
                return "BLOCKED", "Use the installed pytest runtime"
            driver = work / "pytest_trial.py"
            driver.write_bytes((HERE / "pytest_trial.py").read_bytes())
            argv = [sys.executable, "-I", "-B", driver, BUNDLE / "engines/python"]
        elif engine == "python-cli":
            argv = [sys.executable, "-I", "-B", src / spec["target"], *spec.get("args", [])]
            data = b""
        else:
            driver = work / "trial.py"
            driver.write_bytes(
                (HERE / ("database_trial.py" if engine == "sqlite" else "python_trial.py")).read_bytes()
            )
            argv = [sys.executable, "-I", "-B", driver]
        with tempfile.TemporaryFile(dir=work) as ip:
            ip.write(data)
            ip.seek(0)
            with run(work, argv, seconds, cwd=src, target=True, stdin=ip) as (rc, f):
                if rc < 0:
                    return "BLOCKED", f"Terminated by signal {-rc}"
                if engine == "python-cli":
                    okay = rc == spec["exit"] and f.read() == spec["stdout"].encode()
                    return ("PASS" if okay else "FAIL"), f"CLI exact output comparison, exit={rc}"
                if engine == "node-check":
                    return (
                        "PASS" if rc == 0 else "FAIL" if rc == 1 else "BLOCKED"
                    ), f"Node syntax exit={rc}"
                if engine == "node-test":
                    stats = {}
                    for line in f:
                        m = re.fullmatch(rb"# (tests|pass|fail|cancelled|skipped|todo) (\d+)\s*", line)
                        if m:
                            stats[m[1].decode()] = int(m[2])
                    if not stats or (rc and not stats.get("fail")):
                        return "BLOCKED", f"Test runner unavailable or incomplete, exit={rc}"
                    return outcome(
                        dict(
                            total=stats["tests"],
                            failed=stats["fail"],
                            errors=stats["cancelled"],
                            skipped=stats["skipped"] + stats["todo"],
                            exit=rc,
                        )
                    )
                if rc:
                    return (
                        "FAIL" if engine == "python-check" and rc == 1 else "BLOCKED"
                    ), f"Runner exit={rc}"
                return outcome(json.load(f))


def compile_batch(db, rows, policy):
    """One isolated interpreter per batch. Each file still has a distinct result."""
    from scratch import scratch

    targets = [r["target"] for r in rows]
    items = [db.execute("SELECT size FROM files WHERE path=?", (path,)).fetchone() for path in targets]
    with scratch(db) as work:
        src = work / "fixture"
        src.mkdir()
        approved_copy(db, src, targets)
        driver = work / "compile_trial.py"
        driver.write_bytes((HERE / "compile_trial.py").read_bytes())
        with tempfile.TemporaryFile(dir=work) as ip:
            ip.write(serial(targets).encode())
            ip.seek(0)
            with run(
                work,
                [sys.executable, "-IB", driver],
                timeout(policy, items),
                cwd=src,
                target=True,
                stdin=ip,
            ) as (rc, f):
                results = [json.loads(line) for line in f]
    if (
        rc
        or len(results) != len(rows)
        or any(i != row[0] or row[1] not in RESULTS for i, row in enumerate(results))
    ):
        raise ValueError("Incomplete compiler receipts")
    return [tuple(result[1:]) for result in results]


def execute(db, approve, limit):
    policy = get(db, "policy")
    if "2A" in policy["choice"] or not approve or approve != get(db, "plan") or approve != plan_id(db):
        raise ValueError("Cần duyệt đúng kế hoạch, dữ liệu thử và phạm vi hiện tại")
    from ledger import digest

    run_dir = Path(db.execute("PRAGMA database_list").fetchone()[2]).parent
    name, identity = get(db, "reviewed_plan")
    if name not in {"plan.json", "plan.ndjson"} or digest(run_dir / name) != identity:
        raise ValueError("Plan changed. Queue and verify the updated plan")
    if drift(db):
        raise ValueError("Nguồn đã đổi, dừng trước khi chạy thử")
    n = 0
    rev = get(db, "rev")
    while not limit or n < limit:
        row = db.execute(
            "SELECT id,target,spec,engine FROM cases WHERE state='NOT_RUN' ORDER BY id LIMIT 1"
        ).fetchone()
        if not row:
            break
        start = time.monotonic()
        spec = json.loads(row["spec"])
        rows = [row]
        try:
            if row["engine"] == "python-check" and not spec.get("maxElapsedMs"):
                chunk = min(limit - n, policy["batch"]) if limit else policy["batch"]
                rows = db.execute(
                    """SELECT id,target FROM cases WHERE state='NOT_RUN' AND engine='python-check'
                           AND json_extract(spec,'$.maxElapsedMs') IS NULL ORDER BY id LIMIT ?""",
                    (chunk,),
                ).fetchall()
                results = compile_batch(db, rows, policy)
            else:
                status, note = trial(db, spec)
                if (
                    status == "PASS"
                    and "maxElapsedMs" in spec
                    and (time.monotonic() - start) * 1000 > spec["maxElapsedMs"]
                ):
                    status, note = "FAIL", f"Whole trial exceeded budget of {spec['maxElapsedMs']} ms"
                results = [(status, note)]
        except subprocess.TimeoutExpired:
            results = [("BLOCKED", "Test timed out")] * len(rows)
        except (ValueError, TypeError, OSError, KeyError, subprocess.SubprocessError) as e:
            results = [("BLOCKED", "No verified test result (" + type(e).__name__ + ")")] * len(rows)
        elapsed = round((time.monotonic() - start) / len(rows), 6)
        with db:
            for item, (status, note) in zip(rows, results, strict=True):
                key = item["id"]
                if len(rows) > 1:
                    note += f" · averaged over {len(rows)} inputs"
                db.execute(
                    "UPDATE cases SET state=?,note=?,seconds=?,rev=? WHERE id=?",
                    (status, clean(note), elapsed, rev, key),
                )
                event(db, "case", key, status, note)
            setmeta(db, generation=get(db, "generation") + 1)
        n += len(rows)
    with db:
        reconcile(db)
    if drift(db):
        raise ValueError("Nguồn đổi trong lúc chạy, đối chiếu lại trước khi dùng kết quả")
    return {
        "executed": n,
        "results": dict(db.execute("SELECT state,count(*) FROM cases GROUP BY state")),
    }
