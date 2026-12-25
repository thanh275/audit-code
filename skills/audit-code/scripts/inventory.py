"""Filesystem and optional local Git snapshots. No checkout, filters, hooks or fetch."""

import hashlib
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from collections import Counter
from contextlib import contextmanager
from pathlib import Path, PurePosixPath

from languages import LANG
from ledger import event, get, one, project, serial, setmeta
from scan import CODE, PRIVATE, SKIP, TEXT, clean, is_private, norm, when

SOURCE = (
    CODE
    | (set(LANG) - {"md", "markdown", "json", "yaml", "yml"})
    | set(
        "tsx mdx mts cts vue scss sass less cxx hxx hh htm csx fs fsx pl pm dart ex exs erl groovy gql clj cu scala vb pas ipynb zig sol v sol smali rs lua mli ml nim hs hpp css html storyboard xib qml jsonnet".split()
    )
)
DOCUMENTS = set("md markdown rst txt adoc".split())
KNOWN = (
    SOURCE
    | TEXT
    | DOCUMENTS
    | set(
        "xml svg xcconfig plist pbxproj props csproj gradle config env-example properties sh sql lock bat fish elm rb mod sum sln xaml xcworkspace xcsettings xcassets".split()
    )
)
SOURCE_NAMES = {
    "Makefile",
    "CMakeLists.txt",
    "Gemfile",
    "Podfile",
    "Dockerfile",
    "Rakefile",
    "Justfile",
}
META_NAMES = {
    ".gitignore",
    ".dockerignore",
    ".ignore",
    "LICENSE",
    "NOTICE",
    "COPYING",
    "Procfile",
    "README",
}
DEPENDENCIES = {
    "node_modules",
    "vendor",
    "vendors",
    "Pods",
    "third_party",
    "third-party",
    "external",
    "bower_components",
    "vendored",
    "Carthage",
    "site-packages",
}
NEVER = (SKIP - {"node_modules"}) | {
    ".DS_Store-private",
    ".config",
    ".npm",
    ".gnupg",
    ".gcloud",
    ".terraform",
    ".docker",
}
GIT_PREFIX = "@git/"
BLOCK = 256 * 1024


def signature(st):
    return serial(
        [st.st_dev, st.st_ino, st.st_size, st.st_mode, st.st_nlink, st.st_mtime_ns, st.st_ctime_ns]
    )


def parents(s):
    parts = s.split("/")
    return ("/".join(parts[:n]) for n in range(1, len(parts) + 1))


def private_path(parts, directory):
    # Source modules named auth are common. Keep private stores and all data files in such
    # folders outside the reader, and apply the ordinary content mask to every source line.
    folders = parts if directory else parts[:-1]
    auth = any(a.lower() in {"auth", "oauth"} for a in folders)
    if any(PRIVATE.search(a) for a in folders if a.lower() not in {"auth", "oauth"}):
        return True
    if directory:
        return False
    name = parts[-1]
    source = PurePosixPath(name).suffix[1:].lower() in SOURCE - {"xml", "ipynb", "sql"}
    if auth and not source:
        return True
    if source:
        name = re.sub(r"(?i)(^|[._ -])(o?auth)(?=[._ -])", r"\1access", name)
    return is_private(name)


class Scope:
    def __init__(self, p):
        self.p = p
        self.ignored = Counter()
        self.include = set(p["include"])
        self.dirs = {str(q) for path in self.include for q in PurePosixPath(path).parents}
        self.exclude = set(p["exclude"])
        self.metadata = set(p["metadata"])
        self.nested = set(p["nested"])
        self.docs = set(p["document"])
        self.assets = set(p.get("asset", []))

    def reason(self, rel, directory=False):
        try:
            norm(rel)
        except ValueError:
            return "invalid-path"
        parts = rel.split("/")
        if clean(rel) != rel or any(0xD800 <= ord(c) <= 0xDFFF for c in rel):
            return "private"
        if parts[0] == "@git" or any(a in NEVER for a in parts):
            return "system"
        if private_path(parts, directory):
            return "private"
        if any(a in self.exclude for a in parents(rel)):
            return "excluded"
        if (
            self.include
            and not (directory and rel in self.dirs)
            and not any(a in self.include for a in parents(rel))
        ):
            return "outside"
        if "9C" not in self.p["choice"] and any(x in DEPENDENCIES for x in parts):
            return "dependency"
        return ""

    def row(self, rel, sig, size, mode, mtime, nlink, rev="", oid=""):
        path = PurePosixPath(rel)
        name = path.name
        ext = path.suffix.lower().lstrip(".")
        kind = (
            "code"
            if ext in SOURCE or name in SOURCE_NAMES
            else "doc"
            if ext in DOCUMENTS or name in {"LICENSE", "README", "NOTICE"}
            else "data"
        )
        reason = ""
        if nlink != 1:
            reason = "multiple-links"
        elif any(a in self.metadata for a in parents(rel)):
            reason = "requested-metadata"
        elif ext not in KNOWN and name not in SOURCE_NAMES | META_NAMES:
            reason = "unknown-or-binary"
        if not rev and rel in self.assets:
            if reason != "unknown-or-binary" or ext not in {
                "png",
                "jpg",
                "jpeg",
                "gif",
                "webp",
                "ico",
                "woff",
                "woff2",
            }:
                raise ValueError("Require a single local fixture image or font")
            kind, reason = "asset", "approved-asset"
        key = f"{GIT_PREFIX}{rev}/{rel}" if rev else rel
        return (
            key,
            kind,
            ext,
            size,
            sig,
            oid,
            rel.partition("/")[0] if "/" in rel else ".",
            "META" if reason and kind != "asset" else "PENDING",
            reason,
            int(not reason),
            mtime,
            mode,
        )


def git_exe():
    if sys.platform == "darwin":
        # Never trigger a developer-tools installation dialog.
        for candidate in (
            "/opt/homebrew/bin/git",
            "/usr/local/bin/git",
            "/Library/Developer/CommandLineTools/usr/bin/git",
        ):
            if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
                return candidate
        try:
            tool = subprocess.run(
                ["/usr/bin/xcrun", "--find", "git"],
                capture_output=True,
                env={"PATH": "/usr/bin:/bin"},
                timeout=10,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        return tool.stdout.decode().strip() if not tool.returncode else None
    return shutil.which("git", path=os.defpath)


def git_ok(repo):
    marker = repo / ".git"
    if not marker.is_dir() or marker.is_symlink():
        return False
    if any(
        (marker / x).is_symlink()
        for x in ("objects", "refs", "config", "index", "HEAD", "objects/info", "objects/pack")
    ):
        return False
    return not any((marker / "objects/info" / x).exists() for x in ("alternates", "http-alternates"))


@contextmanager
def git_read(repo, *args):
    binary = git_exe()
    if not binary or not git_ok(repo):
        raise ValueError("Git không khả dụng hoặc thư mục Git liên kết, cần kiểm tra riêng")
    env = dict(
        PATH=os.defpath,
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CONFIG_GLOBAL=os.devnull,
        GIT_OPTIONAL_LOCKS="0",
        GIT_ALLOW_PROTOCOL="",
        GIT_TERMINAL_PROMPT="0",
        GIT_NO_REPLACE_OBJECTS="1",
        GIT_NO_LAZY_FETCH="1",
        LC_ALL="C",
    )
    with tempfile.TemporaryFile() as f:
        result = subprocess.run(
            [
                binary,
                "--no-pager",
                "-c",
                "core.fsmonitor=false",
                "-c",
                "core.hooksPath=" + os.devnull,
                "--git-dir=" + str(repo / ".git"),
                "--work-tree=" + str(repo),
                *args,
            ],
            cwd=repo,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=f,
            stderr=subprocess.DEVNULL,
        )
        if result.returncode:
            raise ValueError("Không đọc được dữ liệu Git cục bộ")
        f.seek(0)
        yield f


def resolve(repo, ref):
    with git_read(repo, "rev-parse", "--verify", "--end-of-options", ref + "^{commit}") as f:
        oid = f.read().decode("ascii").strip()
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", oid):
        raise ValueError("Mốc Git không hợp lệ")
    return oid


def git_rows(repo, rev=None):
    args = ["ls-tree", "-rzl", rev] if rev else ["ls-files", "-zs"]
    with git_read(repo, *args) as f:
        carry = b""
        for block in iter(lambda: f.read(BLOCK), b""):
            parts = (carry + block).split(b"\0")
            carry = parts.pop()
            for row in parts:
                left, rawpath = row.split(b"\t", 1)
                words = left.split()
                if rev:
                    mode, _, oid, size = words
                else:
                    mode, oid, stage = words
                    size = b"0"
                    if stage != b"0":
                        mode = b"conflict"
                yield (
                    os.fsdecode(rawpath),
                    mode.decode(),
                    oid.decode(),
                    int(size) if size.isdigit() else 0,
                )


@contextmanager
def disk_file(root, rel, sig):
    """Resolve each component without following symlinks, including during replacement."""
    norm(rel)
    if os.name == "posix":
        directory = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        fd = os.open(root, directory)
        try:
            names = rel.split("/")
            for part in names[:-1]:
                sub = os.open(part, directory, dir_fd=fd)
                os.close(fd)
                fd = sub
            leaf = os.open(names[-1], os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=fd)
        finally:
            os.close(fd)
    else:
        from ledger import physical

        leaf = os.open(physical(root / rel), os.O_RDONLY | getattr(os, "O_BINARY", 0))
    with os.fdopen(leaf, "rb") as f:

        def verify():
            st = os.fstat(f.fileno())
            if signature(st) != sig or not stat.S_ISREG(st.st_mode) or st.st_nlink != 1:
                raise OSError("File changed")

        verify()
        yield f
        verify()


@contextmanager
def content(root, row):
    if row["origin"]:
        if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", row["origin"]):
            raise ValueError("Sai mã Git")
        with git_read(root, "cat-file", "blob", row["origin"]) as f:
            yield f
    else:
        with disk_file(root, row["path"], row["signature"]) as f:
            yield f


def stage_file(root, row, dest, *, allow_asset=False):
    if not row["clean"] or (row["status"] != "READ" and not (allow_asset and row["status"] == "ASSET")):
        raise ValueError("Tệp chưa đủ điều kiện tạo bản sao")
    h = hashlib.sha256()
    dest.parent.mkdir(parents=True, exist_ok=True)
    with content(root, row) as f, dest.open("xb") as out:
        for block in iter(lambda: f.read(BLOCK), b""):
            h.update(block)
            out.write(block)
    if h.hexdigest() != row["digest"]:
        dest.unlink()
        raise ValueError("Nội dung đã đổi")


def walk(root, scope, repos):
    stack = [""]
    while stack:
        folder = stack.pop()
        path = root / folder
        try:
            if path.resolve() != path:
                scope.ignored["symlink"] += 1
                continue
            with os.scandir(path) as it:
                for e in it:
                    rel = folder + "/" + e.name if folder else e.name
                    try:
                        st = e.stat(follow_symlinks=False)
                        directory = stat.S_ISDIR(st.st_mode)
                        reason = scope.reason(rel, directory)
                        if reason:
                            scope.ignored[reason] += 1
                        elif stat.S_ISLNK(st.st_mode):
                            scope.ignored["symlink"] += 1
                        elif directory:
                            if st.st_dev != root.stat().st_dev or os.path.ismount(e.path):
                                scope.ignored["mount"] += 1
                                continue
                            if os.path.lexists(Path(e.path) / ".git"):
                                repos[rel] = "included" if rel in scope.nested else "approval-required"
                                if rel not in scope.nested:
                                    scope.ignored["nested"] += 1
                                    continue
                            stack.append(rel)
                        elif stat.S_ISREG(st.st_mode):
                            yield scope.row(
                                rel,
                                signature(st),
                                st.st_size,
                                stat.S_IMODE(st.st_mode),
                                when(st.st_mtime),
                                st.st_nlink,
                            )
                        else:
                            scope.ignored["special"] += 1
                    except OSError:
                        scope.ignored["inaccessible"] += 1
        except OSError:
            scope.ignored["inaccessible"] += 1


def git_map(db, root, scope, repos):
    """Compare only local objects. No diff drivers or project-supplied commands."""
    policy = scope.p
    for folder, detail in repos.items():
        if detail == "approval-required":
            db.execute("INSERT INTO trees VALUES(?, '',?)", (folder, detail))
            continue
        repo = root / folder
        required = folder == "." and (policy["base"] or policy["git_ref"])
        if not git_ok(repo):
            if required:
                raise ValueError("Cần mốc thuộc kho Git thật tại ROOT")
            db.execute(
                "INSERT INTO trees VALUES(?, '',?)",
                (folder, "external-git" if os.path.lexists(repo / ".git") else "no-git"),
            )
            continue
        try:
            head = resolve(repo, "HEAD")
        except (ValueError, OSError):
            head = ""
        try:
            base = resolve(repo, policy["base"]) if folder == "." and policy["base"] else head
            prefix = "" if folder == "." else folder + "/"

            def accepted(p, folder=folder, prefix=prefix):
                return not scope.reason(p) and not any(
                    r != folder
                    and r != "."
                    and p.startswith(r + "/")
                    and (not prefix or r.startswith(prefix))
                    for r in repos
                )

            old = (
                {
                    prefix + p: (oid, mode)
                    for p, mode, oid, _ in git_rows(repo, base)
                    if accepted(prefix + p)
                }
                if base
                else {}
            )
            index = {
                prefix + p: (oid, mode) for p, mode, oid, _ in git_rows(repo) if accepted(prefix + p)
            }
            changes = {}
            for path in sorted(set(old) | set(index)):
                if path not in index:
                    changes[path] = "deleted-index"
                elif path not in old:
                    changes[path] = "added-index"
                elif old[path] != index[path]:
                    changes[path] = "changed-index"
            for path, sig, mode, size, eligible in db.execute(
                "SELECT path,signature,mode,size,eligible FROM incoming WHERE origin=''"
            ):
                if not path.startswith(prefix) or not accepted(path):
                    continue
                if path not in index:
                    changes[path] = "untracked" if path not in old else "recreated"
                elif not eligible:
                    changes.setdefault(path, "metadata-only")
                else:
                    oid, permissions = index[path]
                    h = hashlib.new("sha1" if len(oid) == 40 else "sha256")
                    h.update(f"blob {size}\0".encode())
                    with disk_file(root, path, sig) as f:
                        for block in iter(lambda: f.read(BLOCK), b""):
                            h.update(block)
                    if h.hexdigest() != oid or bool(mode & 0o100) != (permissions == "100755"):
                        changes[path] = (
                            changes.get(path, "") + ("+" if path in changes else "") + "worktree"
                        )
            for path in index:
                if not db.execute("SELECT 1 FROM incoming WHERE path=?", (path,)).fetchone():
                    changes[path] = "absent-or-excluded"
            db.executemany("INSERT OR REPLACE INTO tracked VALUES(?,?)", changes.items())
            if required and policy["base"]:
                db.execute("""DELETE FROM incoming WHERE path NOT IN
                  (SELECT path FROM tracked WHERE status != 'metadata-only')""")
            if folder == ".":
                for revision in sorted({resolve(repo, ref) for ref in policy["git_ref"]}):
                    for path, mode, oid, size in git_rows(repo, revision):
                        if mode not in ("100644", "100755") or not accepted(path):
                            scope.ignored["git-excluded"] += 1
                            continue
                        if policy["base"] and path not in changes:
                            continue
                        insert(db, scope.row(path, oid, size, int(mode, 8), "", 1, revision, oid))
            db.execute(
                "INSERT INTO trees VALUES(?,?,?)", (folder, head, "base=" + base if base else "unborn")
            )
        except (ValueError, OSError, subprocess.SubprocessError):
            if required:
                raise ValueError("Không đối chiếu được mốc Git cục bộ đã chọn") from None
            db.execute("INSERT OR REPLACE INTO trees VALUES(?,?,'git-unavailable')", (folder, head))


def insert(db, row):
    db.execute(
        """INSERT INTO incoming
        (path,kind,ext,size,signature,origin,module,status,reason,eligible,modified,mode)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
        row,
    )


def collect(db):
    root = project(get(db, "root"))
    policy = get(db, "policy")
    scope = Scope(policy)
    repos = {".": "root"}
    for table, source in (("incoming", "files"), ("trees", "repo"), ("tracked", "versions")):
        db.execute("DROP TABLE IF EXISTS temp." + table)
        db.execute(f"CREATE TEMP TABLE {table} AS SELECT * FROM {source} WHERE 0")
        db.execute(f"CREATE UNIQUE INDEX temp.idx_{table} ON {table}(path)")
    for row in walk(root, scope, repos):
        insert(db, row)
    if scope.nested - repos.keys():
        raise ValueError("Kho lồng nhau chưa tìm thấy trong phạm vi")
    git_map(db, root, scope, repos)
    if (
        not one(db, "SELECT count(*) FROM incoming")
        and not one(db, "SELECT count(*) FROM tracked")
        and not one(db, "SELECT count(*) FROM files")
    ):
        raise ValueError("Phạm vi trống hoặc không đọc được")
    for k in ("document", "include"):
        for path in policy[k]:
            if k == "document":
                ok = db.execute(
                    "SELECT 1 FROM incoming WHERE path=? AND kind='doc' AND eligible", (path,)
                )
            else:
                ok = db.execute(
                    "SELECT 1 FROM incoming WHERE path=? OR substr(path,1,length(?)+1)=?||'/' LIMIT 1",
                    (path, path, path),
                )
            if not ok.fetchone():
                raise ValueError("Không tìm thấy " + k + " trong phạm vi")
    for path in scope.assets:
        if not db.execute("SELECT 1 FROM incoming WHERE path=? AND kind='asset'", (path,)).fetchone():
            raise ValueError("Unapproved or missing asset")
    if policy["sample"]:
        db.execute(
            """UPDATE incoming SET eligible=0,reason='sample',status='META' WHERE eligible AND path NOT IN
            (SELECT path FROM incoming WHERE eligible ORDER BY kind='code' DESC,path LIMIT ?)""",
            (policy["sample"],),
        )
        for path in scope.docs:
            db.execute(
                "UPDATE incoming SET eligible=1,reason='',status='PENDING' WHERE path=?", (path,)
            )
    return dict(scope.ignored)


def diff(db, omits):
    db.execute("DROP TABLE IF EXISTS temp.delta")
    db.execute("CREATE TEMP TABLE delta(path TEXT PRIMARY KEY, change TEXT)")
    db.execute("""INSERT INTO delta SELECT n.path,CASE WHEN f.path IS NULL THEN 'added' ELSE 'changed' END
               FROM incoming n LEFT JOIN files f ON f.path=n.path
               WHERE f.path IS NULL OR f.signature!=n.signature OR f.eligible!=n.eligible
                  OR (n.eligible=0 AND f.reason!=n.reason)""")
    db.execute("""INSERT INTO delta SELECT path,'removed' FROM files
                  WHERE path NOT IN (SELECT path FROM incoming)""")
    out = dict(db.execute("SELECT change,count(*) FROM delta GROUP BY change"))
    if omits != dict(db.execute("SELECT reason,n FROM omissions")):
        out["omissions"] = 1
    for t, f in (("trees", "repo"), ("tracked", "versions")):
        if any(
            db.execute(f"SELECT * FROM {a} EXCEPT SELECT * FROM {b} LIMIT 1").fetchone()
            for a, b in ((t, f), (f, t))
        ):
            out["git"] = 1
    return out


def drift(db):
    with db:
        return diff(db, collect(db))


def refresh(db, *, first=False, regression=False):
    """Commit a census in one transaction. A crash before commit leaves the old baseline intact."""
    with db:
        omits = collect(db)
        delta = diff(db, omits)
        if not first and not delta and not regression:
            return {}
        rev = get(db, "rev") + int(not first)
        db.execute(
            """INSERT INTO changes SELECT ?, d.path, d.change, f.digest, ''
                    FROM delta d LEFT JOIN files f ON f.path=d.path""",
            (rev,),
        )
        db.execute(
            """INSERT INTO changes SELECT ?,path,'affected','','' FROM jobs
            WHERE batch IN (SELECT batch FROM jobs WHERE path IN (SELECT path FROM delta) AND batch>0
                AND tool IN ('codebase-memory-mcp','serena','jscpd','syft','lychee','context-mode','depcruise','deslop-please'))
            AND path NOT IN (SELECT path FROM delta) GROUP BY path""",
            (rev,),
        )
        if not first:
            from relationships import impact

            impact(db, rev)
        db.execute("DELETE FROM jobs WHERE path IN (SELECT path FROM changes WHERE rev=?)", (rev,))
        db.execute("DELETE FROM facts WHERE path IN (SELECT path FROM delta)")
        db.execute("DELETE FROM files WHERE path IN (SELECT path FROM delta)")
        db.execute("""INSERT INTO files SELECT path,kind,ext,size,signature,origin,module,status,
                    reason,'',0,eligible,0,'',modified,mode FROM incoming
                    WHERE path IN (SELECT path FROM delta)""")
        for src, dst in (("trees", "repo"), ("tracked", "versions")):
            db.execute("DELETE FROM " + dst)
            db.execute(f"INSERT INTO {dst} SELECT * FROM {src}")
        db.execute("DELETE FROM omissions")
        db.executemany("INSERT INTO omissions VALUES(?,?)", omits.items())
        if not first:
            from scenarios import invalidate

            invalidate(db, rev, delta)
            # Historical evidence is journaled. Never carry conclusions to a different baseline.
            db.execute("""DELETE FROM work WHERE kind NOT IN ('finding','manual-test','plan')
                AND NOT (kind IN ('requirement','screen','feature') AND instr(id,'#')=0)""")
            db.execute(
                """UPDATE work SET status='UNVERIFIED',detail='Recheck against the new revision',rev=?""",
                (rev,),
            )
        setmeta(db, phase="reading", rev=rev, generation=get(db, "generation") + 1, last_change=delta)
        event(db, "baseline", str(rev), "COMMITTED", serial(delta))
        return delta


def approved_copy(db, destination, paths, *, web=False):
    """Materialize only inventoried, matching and non-sensitive files in a private empty workspace."""
    root = project(get(db, "root"))
    scope = Scope(get(db, "policy"))
    for key in sorted(set(paths)):
        norm(key)
        if scope.reason(key) or key.startswith(GIT_PREFIX):
            raise ValueError("Không chạy từ Git hoặc ngoài phạm vi")
        row = db.execute("SELECT * FROM files WHERE path=? AND origin=''", (key,)).fetchone()
        if not row:
            raise ValueError("Tệp thử ngoài kiểm kê")
        stage_file(root, row, destination / key, allow_asset=web)
