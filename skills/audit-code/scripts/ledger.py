"""Private, per-project journal. A transaction is the unit of restart."""

import hashlib
import json
import os
import sqlite3
import stat
import tempfile
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from choices import VERSION
from scan import clean

CENTRE = Path.home() / "AI-DEV/02_DEV_TOOLKIT/audits/audit-code"
DB = "audit.sqlite3"
SCHEMA = """
CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE files(
 path TEXT PRIMARY KEY, kind TEXT, ext TEXT, size INTEGER, signature TEXT,
 origin TEXT, module TEXT, status TEXT, reason TEXT DEFAULT '', digest TEXT DEFAULT '',
 lines INTEGER DEFAULT 0, eligible INTEGER DEFAULT 0, clean INTEGER DEFAULT 0,
 analysis TEXT DEFAULT '', modified TEXT, mode INTEGER
);
CREATE INDEX pending_files ON files(status,path);
CREATE TABLE facts(
 path TEXT, type TEXT, line INTEGER, value TEXT, PRIMARY KEY(path,type,line,value)
) WITHOUT ROWID;
CREATE INDEX fact_type ON facts(type,value);
CREATE INDEX batch_files ON files(digest);
CREATE TABLE edges(
 path TEXT,line INTEGER,kind TEXT,label TEXT,target TEXT,confidence TEXT,
 PRIMARY KEY(path,line,kind,label,target)
) WITHOUT ROWID;
CREATE INDEX reverse_edge ON edges(target,path);
CREATE TABLE coverage(
 id TEXT,kind TEXT,item TEXT, PRIMARY KEY(id,kind,item)
) WITHOUT ROWID;
CREATE INDEX linked_evidence ON coverage(kind,item,id);
CREATE TABLE changes(rev INTEGER,path TEXT,change TEXT,oldhash TEXT,newhash TEXT,
 PRIMARY KEY(rev,path)) WITHOUT ROWID;
CREATE TABLE repo(path TEXT PRIMARY KEY, head TEXT, detail TEXT);
CREATE TABLE versions(path TEXT PRIMARY KEY, status TEXT);
CREATE TABLE jobs(
 tool TEXT, lang TEXT, path TEXT, state TEXT, batch INTEGER DEFAULT 0, detail TEXT DEFAULT '',
 PRIMARY KEY(tool,path)
) WITHOUT ROWID;
CREATE INDEX batch_jobs ON jobs(batch,path);
CREATE INDEX pending_jobs ON jobs(state,tool,lang,path);
CREATE TABLE batches(id INTEGER PRIMARY KEY, rev INTEGER,tool TEXT,lang TEXT,n INTEGER,
 state TEXT,rc TEXT,detail TEXT,seconds REAL,at TEXT);
CREATE TABLE work(
 kind TEXT,id TEXT,status TEXT,detail TEXT,rev INTEGER,PRIMARY KEY(kind,id)
) WITHOUT ROWID;
CREATE TABLE cases(
 id TEXT PRIMARY KEY, category TEXT, target TEXT, engine TEXT, spec TEXT, state TEXT,
 note TEXT DEFAULT '', rev INTEGER, seconds REAL DEFAULT 0
);
CREATE INDEX queued_cases ON cases(state,id);
CREATE INDEX target_cases ON cases(target,state);
CREATE INDEX pending_cases ON cases(state,engine,target);
CREATE TABLE history(id INTEGER PRIMARY KEY,rev INTEGER,at TEXT,kind TEXT,item TEXT,
 state TEXT,detail TEXT);
CREATE TABLE assets(name TEXT PRIMARY KEY, digest TEXT);
CREATE TABLE omissions(reason TEXT PRIMARY KEY, n INTEGER);
"""


def utc():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")


def serial(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def fingerprint(data):
    return hashlib.sha256(serial(data).encode()).hexdigest()


def physical(path):
    p = Path(path).expanduser()
    if (
        not p.is_absolute()
        or ".." in p.parts
        or p.resolve() != p
        or any(q.is_symlink() for q in (p, *p.parents))
    ):
        raise ValueError("Cần đường dẫn thật, tuyệt đối, không qua liên kết")
    return p


def secure_file(p, *, optional=False):
    p = physical(p)
    if not optional or p.exists():
        s = p.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
            raise ValueError("Tệp phải là tệp thường, không dùng liên kết")
    return p


def digest(path):
    h = hashlib.sha256()
    with secure_file(path).open("rb") as f:
        for block in iter(lambda: f.read(256 * 1024), b""):
            h.update(block)
    return h.hexdigest()


@contextmanager
def writer(path):
    secure_file(path, optional=True)
    f = tempfile.NamedTemporaryFile(
        dir=path.parent, delete=False, mode="w", encoding="utf-8", newline=""
    )
    try:
        with f:
            yield f
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def put(path, data):
    with writer(path) as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")


def read(p):
    return json.loads(secure_file(p).read_text(encoding="utf-8"))


def project(root):
    p = physical(root)
    centre = physical(CENTRE)
    if (
        not p.is_dir()
        or p in (Path.home(), Path(p.anchor))
        or centre.is_relative_to(p)
        or p.is_relative_to(centre)
        or clean(p) != str(p)
        or any(ord(c) < 32 for c in str(p))
    ):
        raise ValueError("Phạm vi không phù hợp hoặc chồng với thư mục kết quả")
    return p


def project_store(root):
    label = hashlib.sha256(os.fsencode(root)).hexdigest()[:16]
    return physical(CENTRE / label)


def new_run(root):
    run = physical(project_store(root) / (utc() + "-" + uuid.uuid4().hex[:8]))
    run.mkdir(parents=True, mode=0o700)
    (run / "state").mkdir()
    (run / "evidence").mkdir()
    return run


def verify_dir(run):
    run = physical(run)
    if not run.is_dir() or run.parent.parent != physical(CENTRE):
        raise ValueError("Lượt không thuộc thư mục kết quả")
    for p in (run, run / "state", run / "evidence"):
        if not physical(p).is_dir():
            raise ValueError("Thư mục kết quả thiếu hoặc sai")
    return run


@contextmanager
def exclusive(directory):
    """OS lock released on crash. Never trust a repository-provided lock path."""
    p = secure_file(directory / ".audit.lock", optional=True)
    fd = os.open(p, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0), 0o600)
    try:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError("Đang có một tác vụ ghi. Không chạy hai lượt đồng thời") from None
        yield
    finally:
        os.close(fd)


def get(db, key, default=None):
    row = db.execute("SELECT v FROM meta WHERE k=?", (key,)).fetchone()
    return json.loads(row[0]) if row else default


def setmeta(db, **values):
    db.executemany("REPLACE INTO meta VALUES(?,?)", [(k, serial(v)) for k, v in values.items()])


def state(db):
    return {k: json.loads(v) for k, v in db.execute("SELECT k,v FROM meta")}


def event(db, kind, item, status, detail):
    db.execute(
        "INSERT INTO history(rev,at,kind,item,state,detail) VALUES(?,?,?,?,?,?)",
        (get(db, "rev"), utc(), kind, item, status, clean(detail)),
    )


def checkpoint(db, run):
    put(run / "state/audit.json", state(db))


def counts(db, query, params=()):
    return dict(db.execute(query, params).fetchall())


def one(db, sql, args=()):
    return db.execute(sql, args).fetchone()[0]


@contextmanager
def journal(run, *, initial=None, readonly=False):
    verify_dir(run)
    path = secure_file(run / DB, optional=bool(initial))
    for suffix in ("-journal", "-wal", "-shm"):
        secure_file(run / (DB + suffix), optional=True)
    if initial and path.exists():
        raise ValueError("Lượt đã tồn tại")
    db = sqlite3.connect(
        path.as_uri() + "?mode=" + ("rwc" if initial else "ro" if readonly else "rw"),
        uri=True,
        timeout=10,
        isolation_level="DEFERRED",
    )
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA temp_store=FILE")
        db.execute("PRAGMA cache_size=-16384")
        if initial:
            db.executescript(SCHEMA)
            with db:
                setmeta(
                    db,
                    version=VERSION,
                    id=run.name,
                    started=utc(),
                    phase="census",
                    rev=1,
                    generation=0,
                    **initial,
                )
                event(db, "run", run.name, "CREATED", VERSION)
            checkpoint(db, run)
        if get(db, "version") != VERSION or get(db, "id") != run.name:
            raise ValueError("Sai phiên bản hoặc mã lượt")
        if hashlib.sha256(os.fsencode(get(db, "root"))).hexdigest()[:16] != run.parent.name:
            raise ValueError("Sai dự án")
        yield db
    finally:
        db.close()


def tally(db):
    status = counts(db, "SELECT status,count(*) FROM files GROUP BY status")
    jobs = counts(db, "SELECT state,count(*) FROM jobs GROUP BY state")
    cases = counts(db, "SELECT state,count(*) FROM cases GROUP BY state")
    stats = dict(
        db.execute("""SELECT count(*) AS inventory,coalesce(sum(eligible),0) AS eligible,
        count(nullif(digest,'')) AS hashed, count(DISTINCT module) AS modules,
        count(CASE WHEN kind='code' THEN 1 END) AS source,
        count(CASE WHEN status='READ' THEN 1 END) AS read FROM files""").fetchone()
    )
    stats["unread_eligible"] = stats["eligible"] - stats["read"]
    stats["percent"] = round(stats["read"] * 100 / stats["eligible"], 2) if stats["eligible"] else None
    stats["modules_read"] = one(
        db,
        """SELECT count(*) FROM (
        SELECT module FROM files GROUP BY module HAVING sum(eligible)>0 AND sum(eligible)=sum(status='READ'))""",
    )
    progress = {
        k: {"total": n, "verified": done}
        for k, n, done in db.execute(
            "SELECT kind,count(*),sum(status='PASS') FROM work WHERE status!='N/A' GROUP BY kind"
        )
    }
    return dict(
        phase=get(db, "phase"),
        progress=progress,
        ideas=get(db, "idea_count", 0),
        revision=get(db, "rev"),
        files=stats,
        file_status=status,
        omitted=counts(db, "SELECT reason,n FROM omissions ORDER BY reason"),
        facts=counts(db, "SELECT type,count(*) FROM facts GROUP BY type"),
        tool_files=jobs,
        cases=cases,
        review=counts(db, "SELECT status,count(*) FROM work GROUP BY status"),
        pending_host=one(db, "SELECT count(*) FROM work WHERE kind='host' AND status='NOT_RUN'"),
        changed=counts(
            db, "SELECT change,count(*) FROM changes WHERE rev=? GROUP BY change", (get(db, "rev"),)
        ),
    )
