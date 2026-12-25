"""Exercise a privately copied SQLite schema. Database files from the project are never opened."""

import json
import sqlite3
import sys
from pathlib import Path


def fresh(path):
    db = sqlite3.connect(path, isolation_level=None)
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA foreign_keys=ON")

    def permit(op, a, b, dbname, source):
        if op in (sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH, sqlite3.SQLITE_PRAGMA):
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    db.set_authorizer(permit)
    return db


def main():
    spec = json.load(sys.stdin)
    dbfile = Path.cwd().parent / "synthetic.sqlite"
    db = fresh(dbfile)
    total = failed = errors = 0
    mismatch = []
    try:
        db.executescript(Path(spec["target"]).read_text(encoding="utf-8"))
        for n, step in enumerate(spec["steps"], 1):
            if "reopen" in step:
                db.close()
                db = fresh(dbfile)
                continue
            total += 1
            try:
                cursor = db.execute(step["sql"], step.get("params", []))
                if "rows" in step:
                    okay = [list(row) for row in cursor] == step["rows"]
                elif "count" in step:
                    okay = cursor.rowcount == step["count"]
                else:
                    okay = "raises" not in step
            except sqlite3.Error as exc:
                if (
                    isinstance(exc, (sqlite3.OperationalError, sqlite3.ProgrammingError))
                    and "raises" not in step
                ):
                    errors += 1
                    continue
                okay = type(exc).__name__ == step.get("raises")
            if not okay:
                failed += 1
                mismatch.append(n)
    finally:
        db.close()
    print(json.dumps(dict(total=total, failed=failed, skipped=0, errors=errors, mismatch=mismatch)))


if __name__ == "__main__":
    main()
