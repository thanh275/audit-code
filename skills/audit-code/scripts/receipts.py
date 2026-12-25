"""Import filtered aggregate test evidence. No application command, external path or report instruction executes."""

import json
import re
import xml.etree.ElementTree as ET

from inventory import drift
from ledger import digest, event, get, one, secure_file, serial, setmeta
from scan import norm

NAME = re.compile("[a-zA-Z][a-zA-Z0-9_-]*[.](xml|info|json)")
STATUS = {"PASS", "FAIL", "BLOCKED", "PARTIAL"}


def classify(stats):
    if any(type(n) is not int or n < 0 for n in stats.values()):
        raise ValueError("Expected nonnegative counts")
    if stats["failed"] + stats["skipped"] + stats["errors"] > stats["total"]:
        raise ValueError("Case counts do not reconcile")
    if stats["failed"]:
        return "FAIL"
    if not stats["total"] or stats["skipped"] + stats["errors"] == stats["total"]:
        return "BLOCKED"
    return "PARTIAL" if stats["skipped"] or stats["errors"] else "PASS"


def junit(path):
    """Count testcase elements rather than trusting testsuite attributes or reading result text."""
    with path.open("rb") as source:
        previous = b""
        for block in iter(lambda: source.read(65536), b""):
            data = previous + block
            if b"<!" in data or b"\0" in data:
                raise ValueError("Use sanitized UTF-8 results without DTD, comments, CDATA or logs")
            previous = data[-2:]
    counts = dict(total=0, failed=0, errors=0, skipped=0)
    expected = {}
    root = None
    try:
        for action, node in ET.iterparse(path, events=("start", "end")):
            key = node.tag
            if key not in {"testsuites", "testsuite", "testcase", "failure", "error", "skipped"}:
                raise ValueError("Use the sanitized JUnit subset only")
            if action == "start":
                if root is None:
                    if key not in {"testsuites", "testsuite"}:
                        raise ValueError("Missing suite")
                    root = node
                    expected = {
                        k: int(node.attrib[t])
                        for t, k in (
                            ("tests", "total"),
                            ("failures", "failed"),
                            ("errors", "errors"),
                            ("skipped", "skipped"),
                        )
                        if t in node.attrib
                    }
                continue
            if node.text and node.text.strip():
                raise ValueError("Remove raw result text before importing")
            if key == "testcase":
                details = [sub.tag for sub in node]
                if len(details) > 1:
                    raise ValueError("Ambiguous testcase")
                counts["total"] += 1
                if details:
                    counts[
                        {"failure": "failed", "error": "errors", "skipped": "skipped"}[details[0]]
                    ] += 1
            node.clear()
    except ET.ParseError:
        raise ValueError("Malformed JUnit report") from None
    if any(counts[k] != value for k, value in expected.items()):
        raise ValueError("Suite count mismatch")
    return classify(counts), counts


def xctest(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    names = {
        "totalTestCount": "total",
        "failedTests": "failed",
        "skippedTests": "skipped",
        "expectedFailures": "errors",
    }
    if not isinstance(data, dict) or set(data) - set(names) - {"passedTests", "result"}:
        raise ValueError("Supply only aggregate XCTest counts and result")
    values = {v: data[k] for k, v in names.items()}
    status = classify(values)
    if (
        type(data["passedTests"]) is not int
        or data["passedTests"]
        != values["total"] - values["errors"] - values["failed"] - values["skipped"]
    ):
        raise ValueError("XCTest counts do not reconcile")
    if status == "PASS" and data["result"] != "Passed":
        status = "PARTIAL"
    return status, values


def lcov(db, path):
    """An executed-line count is not proof that any assertion passed."""
    db.execute("DROP TABLE IF EXISTS temp.observed")
    db.execute(
        "CREATE TEMP TABLE observed(path TEXT,line INTEGER,hit INTEGER,PRIMARY KEY(path,line)) WITHOUT ROWID"
    )
    source = None
    with path.open(encoding="utf-8") as f:
        for raw in f:
            row = raw.strip()
            if row.startswith("SF:"):
                source = norm(row[3:])
                if not db.execute(
                    "SELECT 1 FROM files WHERE path=? AND status='READ' AND clean AND origin=''",
                    (source,),
                ).fetchone():
                    raise ValueError("Coverage outside this revision")
            elif row.startswith("DA:"):
                if not source:
                    raise ValueError("Expected a relative source reference")
                line, hits, *_ = row[3:].split(",")
                if (
                    not line.isdecimal()
                    or not hits.isdecimal()
                    or not (0 < int(line) <= one(db, "SELECT lines FROM files WHERE path=?", (source,)))
                ):
                    raise ValueError("Invalid line coverage")
                db.execute(
                    """INSERT INTO observed VALUES(?,?,?) ON CONFLICT(path,line) DO UPDATE SET
                             hit=max(hit,excluded.hit)""",
                    (source, int(line), int(int(hits) > 0)),
                )
            elif row == "end_of_record":
                source = None
            elif row and not row.startswith(
                ("TN:", "FN:", "FNDA:", "LF:", "LH:", "BRDA:", "BRF:", "BRH:", "FNF:", "FNH:")
            ):
                raise ValueError("Expected sanitized LCOV data")
    data = dict(
        db.execute("""SELECT count(DISTINCT path) AS files,count(*) AS lines,
       coalesce(sum(hit),0) AS executed FROM observed""").fetchone()
    )
    return "UNVERIFIED" if data["lines"] else "BLOCKED", data


def ingest(db, run, a):
    p = get(db, "policy")
    if "2A" in p["choice"] or (p["platform"] and a.platform not in p["platform"]):
        raise ValueError("No runtime evidence in this scope")
    if get(db, "rev") != a.revision or drift(db):
        raise ValueError("Review the current revision before importing host results")
    if (
        not NAME.fullmatch(a.file)
        or a.file.rsplit(".", 1)[1] != {"junit": "xml", "xctest": "json", "lcov": "info"}[a.format]
    ):
        raise ValueError("Use a simple relative result file in RUN/evidence")
    path = secure_file(run / "evidence" / a.file)
    before = digest(path)
    with db:
        if a.format == "lcov":
            status, stats = lcov(db, path)
        else:
            status, stats = {"junit": junit, "xctest": xctest}[a.format](path)
        if digest(path) != before:
            raise ValueError("Result changed during import")
        label = a.platform + "-" + a.format + "-" + a.file
        kind = "coverage" if a.format == "lcov" else "external"
        note = serial(dict(stats, sha256=before, revision=a.revision, platform=a.platform))
        db.execute("REPLACE INTO work VALUES(?,?,?,?,?)", (kind, label, status, note, a.revision))
        event(db, kind, label, status, note)
        setmeta(db, generation=get(db, "generation") + 1)
    return dict(source=a.format, status=status, **stats)
