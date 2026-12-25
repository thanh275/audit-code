"""Cross-batch source references. All matches are local leads, not proof of runtime reachability."""

import posixpath
from functools import lru_cache

from inventory import GIT_PREFIX
from ledger import get, one

MODULES = (
    ".py",
    ".pyw",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".cjs",
    ".mjs",
    ".mts",
    ".cts",
    ".swift",
    ".rs",
    ".java",
    ".kt",
    ".h",
    ".hpp",
    ".c",
    ".cc",
    ".cpp",
    ".go",
    ".rb",
    ".php",
    ".dart",
    ".vue",
    ".svelte",
)


def split_origin(path):
    if path.startswith(GIT_PREFIX):
        prefix, tail = path[len(GIT_PREFIX) :].split("/", 1)
        return GIT_PREFIX + prefix + "/", tail
    return "", path


def aliases(db):
    db.execute("DROP TABLE IF EXISTS temp.alias")
    db.execute("CREATE TEMP TABLE alias(key TEXT,path TEXT,PRIMARY KEY(key,path)) WITHOUT ROWID")

    def produce():
        for (path,) in db.execute("SELECT path FROM files WHERE kind='code' AND status='READ'"):
            prefix, name = split_origin(path)
            base, ext = posixpath.splitext(name)
            if ext not in MODULES:
                continue
            yield prefix + base, path
            if posixpath.basename(base) in {"index", "__init__", "mod"}:
                yield prefix + posixpath.dirname(base), path

    db.executemany("INSERT OR IGNORE INTO alias VALUES(?,?)", produce())


def candidates(source, kind, label):
    prefix, source = split_origin(source)
    root = posixpath.dirname(source)
    if kind == "link":
        if not label.startswith(GIT_PREFIX):
            label = prefix + label
        if split_origin(label)[0] == prefix:
            yield label
        return
    if source.endswith((".py", ".pyw")):
        dots = len(label) - len(label.lstrip("."))
        package = label[dots:].replace(".", "/")
        paths = (
            [posixpath.join(root, "../" * max(0, dots - 1), package)]
            if dots
            else [package, posixpath.join(root, package), "src/" + package]
        )
    elif label.startswith(("./", "../")):
        paths = [posixpath.join(root, label)]
    elif source.endswith((".kt", ".java", ".swift")):
        paths = [label.replace(".", "/"), posixpath.join(root, label.rsplit(".", 1)[-1])]
    elif source.endswith((".h", ".c", ".cpp", ".cc", ".hpp", ".m", ".mm")):
        paths = [posixpath.join(root, label), label, "include/" + label]
    else:
        paths = [label.replace("::", "/")]
    for path in paths:
        name = posixpath.normpath(path)
        if name not in {".", ".."} and not name.startswith(("../", "/", "@git/")):
            yield prefix + name


def resolve(db):
    db.execute("DELETE FROM edges")
    if one(db, "SELECT EXISTS(SELECT 1 FROM facts WHERE type IN ('link','import'))"):
        aliases(db)

        @lru_cache(maxsize=8192)
        def find(key):
            if db.execute(
                "SELECT 1 FROM files WHERE path=? AND status IN ('READ','ASSET')", (key,)
            ).fetchone():
                return key, "local-path"
            a = db.execute("SELECT path FROM alias WHERE key=? LIMIT 2", (key,)).fetchall()
            if len(a) == 1:
                return a[0][0], "module-candidate"
            return None

        def edges():
            for source, line, kind, label in db.execute(
                "SELECT path,line,type,value FROM facts WHERE type IN ('link','import')"
            ):
                for target in candidates(source, kind, label):
                    match = find(target)
                    if match and match[0] != source:
                        yield source, line, kind, label, *match
                        break

        db.executemany("INSERT OR IGNORE INTO edges VALUES(?,?,?,?,?,?)", edges())
        db.execute("DROP TABLE alias")

    # Match call names only when the symbol name is unique in the same snapshot.
    # Avoid cartesian expansion on common identifiers such as init, get or render.
    if one(db, "SELECT EXISTS(SELECT 1 FROM facts WHERE type='call')"):

        def reference(path, value):
            return split_origin(path)[0] + value.split(" -> ")[-1].rsplit(".", 1)[-1]

        db.create_function("ac_ref", 2, reference, deterministic=True)
        db.execute("DROP TABLE IF EXISTS temp.defs")
        db.execute("CREATE TEMP TABLE defs(key TEXT PRIMARY KEY,path TEXT) WITHOUT ROWID")
        db.execute("""INSERT INTO defs SELECT ac_ref(path,value),min(path)
           FROM facts WHERE type='symbol' GROUP BY ac_ref(path,value) HAVING count(*)=1""")
        db.execute("""INSERT OR IGNORE INTO edges
            SELECT c.path,c.line,c.type,c.value,d.path,'unique-name-only'
            FROM facts c JOIN defs d ON d.key=ac_ref(c.path,c.value) WHERE c.type='call'""")
        db.execute("DROP TABLE defs")


def impact(db, rev):
    """Reverse, transitive closure on the last known graph, including cyclic imports."""
    db.execute(
        """WITH RECURSIVE impacted(path) AS (
      SELECT path FROM changes WHERE rev=? AND change NOT IN ('affected','dependent')
      UNION SELECT e.path FROM edges e JOIN impacted i ON i.path=e.target)
      INSERT OR IGNORE INTO changes SELECT ?,i.path,'dependent',f.digest,f.digest
        FROM impacted i JOIN files f ON f.path=i.path""",
        (rev, rev),
    )


def update(db):
    rev = get(db, "rev")
    resolve(db)
    if rev > 1:
        impact(db, rev)
        # Newly resolved imports can change the meaning of an existing case.
        from scenarios import invalidate

        invalidate(db, rev, get(db, "last_change"))
    db.execute("DELETE FROM facts WHERE type='unreferenced-candidate'")
    # Review leads only. Public APIs, exports, frameworks and reflection defeat name matching.
    db.execute("""INSERT OR IGNORE INTO facts
        SELECT s.path,'unreferenced-candidate',s.line,s.value FROM facts s
         WHERE s.type='symbol' AND substr(s.value,1,1)='_' AND substr(s.value,1,2)!='__'
         AND NOT EXISTS(SELECT 1 FROM edges e WHERE e.target=s.path AND e.kind='call'
                  AND (e.label=s.value OR substr(e.label,-length(s.value)-1)=' '||s.value))""")
