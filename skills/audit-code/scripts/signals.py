"""Streaming text reader and evidence-backed leads. No project imports."""

import ast
import codecs
import hashlib
import os
import re
import warnings
from pathlib import PurePosixPath
from urllib.parse import unquote, urlsplit

from inventory import BLOCK, content
from ledger import get, project, setmeta
from scan import LINK, MARK, PRIVATE, clean, norm

# The byte threshold selects parsing strategy, never whether to read the file.
PARSE_BYTES = {"14A": 4, "14B": 12, "14C": 24}
SYMBOL = re.compile(
    r"\b(?:func(?:tion)?|fn|def|class|struct|interface|enum|record|type|protocol|trait|module|fun|void|sub|object|extension)\s+"
    r"(?:\([^)]{0,180}\)\s*)?([A-Za-z_$][\w$]*)"
    r"|\b(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^)]{0,300}\)|\w+)\s*=>"
    r"|^\s*(?:(?:public|private|internal|static|final|open|async|const|protected|virtual)\s+)*"
    r"(?:[A-Za-z_][\w.<>?]*\s+)([A-Za-z_]\w*)\s*\([^;{}]{0,200}\)\s*(?:\{|=>)"
)
IMPORT = re.compile(
    r"""(?:\bfrom\s+["']?|\bimport\s+(?:static\s+)?["']?|\brequire\(\s*["']|\buse\s+|#include\s*["<])([@\w:./-]+)"""
)
CALL = re.compile(r"\b([a-zA-Z_][\w.]*)\s*\(")
SCREEN = re.compile(r"(?i)\b(\w*(?:screen|viewcontroller|activity|fragment|page|dialog|window|form))\b")
UI = re.compile(
    r"""(?i)<(button|input|select|textarea|form|nav|dialog|a|label|menu|img|option|video)\b|\b(Button|TextField|TextInput|TouchableOpacity|onPress|onClick|onTap|NavigationLink|TabView|ElevatedButton|MenuItem|IBAction|TextBox|CheckBox)\b"""
)
ROUTE = re.compile(
    r"""(?:@(?:app|router)|\b(?:router|app|server))\.(get|put|post|patch|delete|route)\(\s*["']([/\w.{}:<>-]+)""",
    re.I,
)
FLOW = re.compile(
    r"\b(?:fetch|request|load|read|save|store|persist|commit|update|dispatch|emit|subscribe|navigate|insert|delete|write|render|publish|select|rollback|decode|serialize)\w*",
    re.I,
)
TEST_NAME = re.compile(
    r"(?i)(?:^|[._/-])(?:tests?|spec|__tests__|xctest|integrationtests?)(?:$|[._/-])"
)
ENTRY = re.compile(r"(?i)^(?:main|app|index|server|cli|__main__|entry|bootstrap|appdelegate)\.")
MANIFESTS = set(
    "Cargo.toml go.mod pyproject.toml requirements.txt setup.py package.json Podfile Package.swift pubspec.yaml build.gradle build.gradle.kts settings.gradle pom.xml AndroidManifest.xml Dockerfile Gemfile Makefile CMakeLists.txt Info.plist composer.json".split()
)
CONTROL = {
    "return",
    "switch",
    "catch",
    "for",
    "while",
    "if",
    "match",
    "print",
    "function",
    "class",
    "when",
    "assert",
    "elif",
    "else",
    "new",
    "try",
    "with",
}
PLATFORM = {
    "web": {"html", "htm", "vue", "svelte", "css", "jsx", "tsx", "scss"},
    "ios": {"storyboard", "xib", "xcconfig"},
    "android": {"kt", "kts", "gradle"},
    "windows": {"cs", "csproj", "vb", "ps1", "xaml"},
    "database": {"sql"},
    "flutter": {"dart"},
    "cli": {"sh", "bash", "zsh", "ps1", "bat"},
    "backend": {"go", "php", "rb", "rs", "py", "java", "ex", "cjs", "mjs", "js", "ts"},
}
DEPS = re.compile(r"""^\s*["']?([@\w./-]+)["']?\s*(?:[:=]+|[><~]+)\s*["']?[~^=<>]*\d""")
SAMPLE_CONTROL = re.compile(r"\b(class|def|function|fn|func|import)\b")
FORMATS = {"md", "markdown", "rst"}


def fragments(f, stream_hash):
    """Yield bounded pieces of long lines with a small look-behind for boundary markers."""
    decoder = codecs.getincrementaldecoder("utf-8-sig")("strict")
    carry, line = "", 1
    while True:
        block = f.read(BLOCK)
        stream_hash.update(block)
        text = carry + decoder.decode(block, final=not block)
        if "\0" in text:
            raise UnicodeError("binary")
        pos = 0
        while (k := text.find("\n", pos)) >= 0:
            yield line, text[pos:k].removesuffix("\r"), False
            pos = k + 1
            line += 1
        carry = text[pos:]
        if not block:
            if carry:
                yield line, carry, False
            break
        if len(carry) > BLOCK:
            yield line, carry, True
            carry = carry[-512:]


def py_facts(text, out):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        code = ast.parse(text)
    stack = [(code, "<module>")]
    while stack:
        node, owner = stack.pop()
        at = getattr(node, "lineno", 1)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            owner = node.name if owner == "<module>" else owner + "." + node.name
            out("symbol", at, owner)
            out("length", at, f"{owner}={node.end_lineno - at + 1}")
            if SCREEN.search(node.name):
                out("screen", at, owner)
            if node.name.startswith("test"):
                out("test", at, owner)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                out("import", at, alias.name)
        elif isinstance(node, ast.ImportFrom):
            prefix = "." * node.level + (node.module or "")
            if node.module:
                out("import", at, prefix)
            else:
                for alias in node.names:
                    out("import", at, prefix + alias.name)
        elif isinstance(node, ast.Call):
            func = node.func
            name = getattr(func, "id", getattr(func, "attr", None))
            if name:
                out("call", at, owner + " -> " + name)
                if FLOW.match(name):
                    out("flow", at, owner + " -> " + name)
        elif isinstance(
            node, (ast.If, ast.For, ast.While, ast.Match, ast.Try, ast.IfExp, ast.ExceptHandler)
        ):
            out("branch", at, owner + " " + type(node).__name__)
        elif isinstance(node, ast.Constant) and node.value is Ellipsis:
            out("marker", at, "ellipsis")
        stack.extend((child, owner) for child in ast.iter_child_nodes(node))


def relative_link(path, field):
    try:
        url = urlsplit(field.split(' "')[0].strip("<>"))
        if url.scheme or url.netloc or not url.path or url.path.startswith("/"):
            return None
        target = norm(os.path.normpath(os.path.join(os.path.dirname(path), unquote(url.path))))
        if PRIVATE.search(target) or clean(target) != target:
            return None
        return target
    except ValueError:
        return None


def examine(db, root, row, policy):
    path = row["path"]
    file = PurePosixPath(path)
    ext, kind = row["ext"], row["kind"]
    if kind == "asset":
        headers = {
            "png": b"\x89PNG\r\n\x1a\n",
            "jpg": b"\xff\xd8\xff",
            "jpeg": b"\xff\xd8\xff",
            "gif": b"GIF8",
            "webp": b"RIFF",
            "ico": b"\x00\x00\x01\x00",
            "woff": b"wOFF",
            "woff2": b"wOF2",
        }
        with content(root, row) as source:
            first = source.read(16)
            if not first.startswith(headers[ext]) or (ext == "webp" and first[8:12] != b"WEBP"):
                raise ValueError("Unexpected asset header")
            h = hashlib.sha256(first)
            for block in iter(lambda: source.read(BLOCK), b""):
                h.update(block)
        db.execute(
            "UPDATE files SET status='ASSET',clean=1,digest=?,analysis='hash-only' WHERE path=?",
            (h.hexdigest(), path),
        )
        db.execute(
            "UPDATE changes SET newhash=? WHERE path=? AND rev=?", (h.hexdigest(), path, get(db, "rev"))
        )
        return
    syntax = ext in ("py", "pyw") and row["size"] <= PARSE_BYTES[policy["choice"][13]] * 1024**2
    document = kind == "doc" and ("6B" not in policy["choice"] or path in policy["document"])
    h = hashlib.sha256()
    staged = []

    def flush():
        db.executemany("INSERT OR IGNORE INTO facts(path,type,line,value) VALUES(?,?,?,?)", staged)
        staged.clear()

    def add(what, number, val):
        if val and clean(val) == str(val) and not any(ord(c) < 32 for c in str(val)):
            staged.append((path, what, number, str(val)))
            if len(staged) >= 1000:
                flush()

    if document:
        add("document", 0, "provided" if path in policy["document"] else "discovered")
    if ENTRY.match(file.name) and kind == "code":
        add("entry", 1, file.name)
    if file.name in MANIFESTS or ext in ("csproj", "sln", "pbxproj"):
        add("manifest", 1, file.name)
    if TEST_NAME.search(path):
        add("test", 1, "file")
    if file.name in (".DS_Store", "Thumbs.db") or "__pycache__" in file.parts:
        add("cleanup", 0, "generated candidate")
    if ext in ("htm", "html", "storyboard", "xib", "qml", "vue", "svelte", "xaml") or (
        kind == "code" and SCREEN.search(file.stem)
    ):
        add("screen", 1, file.stem)
    for name, langs in PLATFORM.items():
        if ext in langs:
            add("platform", 1, name)
    for test, name in [
        (file.name == "AndroidManifest.xml", "android"),
        (file.name == "Dockerfile", "services"),
        (ext == "swift", "apple"),
        (file.name == "pubspec.yaml", "flutter"),
    ]:
        if test:
            add("platform", 1, name)
    if not row["eligible"]:
        flush()
        return
    count = 0
    safe = True
    method = "stream"
    reason = ""
    text = []
    try:
        with content(root, row) as f:
            for count, line, split in fragments(f, h):
                if syntax and not split:
                    text.append(line)
                if split:
                    syntax = False
                    add("segmented", count, "long-line")
                if clean(line) != line:
                    safe = False
                    add("masked", count, "omitted from tool copies")
                    continue
                if not line.strip():
                    continue
                if kind == "code" or document:
                    for match in MARK.finditer(line):
                        add("marker", count, match[0].upper())
                if document and re.match(r"^\s{0,3}(?:#{1,6}\s+|[-*]\s+\[.\]|\w{1,12}-\d+\b)", line):
                    add("requirement", count, "candidate")
                if ext in ("html", "htm", "vue", "svelte"):
                    for field in re.findall(r"""(?i)\b(?:href|src)\s*=\s*["']([^"']+)["']""", line):
                        target = relative_link(path, field)
                        if target:
                            add("link", count, target)
                if ext in FORMATS and document and "](" in line:
                    for match in LINK.finditer(line):
                        target = relative_link(path, match[1])
                        if target:
                            add("link", count, target)
                if file.name in MANIFESTS:
                    m = DEPS.match(line)
                    if m:
                        add("package", count, m[1])
                    if file.name == "package.json":
                        for key, name in [
                            ('"electron"', "electron"),
                            ('"react-native"', "react-native"),
                            ('"playwright"', "web"),
                            ('"react-dom"', "web"),
                        ]:
                            if key in line:
                                add("platform", count, name)
                if kind != "code":
                    continue
                if file.name == "Dockerfile" or ext in {
                    "py",
                    "js",
                    "ts",
                    "java",
                    "kt",
                    "cs",
                    "rb",
                    "go",
                    "php",
                }:
                    for m in ROUTE.finditer(line):
                        val = m[1].upper() + " " + m[2]
                        add("endpoint", count, val)
                        add("feature", count, val)
                if ext not in ("py", "pyw", "css", "scss", "less", "sql"):
                    for m in UI.finditer(line):
                        val = m[1] or m[2]
                        # Repeated controls need distinct references, without text or form values.
                        label = val + "@" + str(m.start() + 1)
                        add("control", count, label)
                        if val.lower() in {
                            "button",
                            "form",
                            "onpress",
                            "onclick",
                            "ontap",
                            "ibaction",
                            "menuitem",
                        }:
                            add("feature", count, label)
                if ext in {"py", "pyw"} and re.search(
                    r"""(?:if\s+__name__\s*==\s*['"]__main__|argparse\.ArgumentParser\(|@click\.command\()""",
                    line,
                ):
                    add("platform", count, "cli")
                    add("entry", count, "Python CLI candidate")
                if syntax:
                    continue
                for m in SYMBOL.finditer(line):
                    val = next(x for x in m.groups() if x)
                    if val not in CONTROL:
                        add("symbol", count, val)
                        if SCREEN.search(val):
                            add("screen", count, val)
                        if val.lower().startswith("test"):
                            add("test", count, val)
                for m in IMPORT.finditer(line):
                    add("import", count, m[1])
                for m in CALL.finditer(line):
                    if m[1] not in CONTROL:
                        add("call", count, m[1])
                        if FLOW.match(m[1].split(".")[-1]):
                            add("flow", count, m[1])
                if re.search(r"\b(if|switch|catch|while|case|when|guard)\b", line):
                    add("branch", count, "candidate")
        if syntax and safe:
            try:
                py_facts("\n".join(text), add)
                method = "python-ast"
            except (ValueError, SyntaxError, RecursionError, OverflowError) as e:
                add("marker", getattr(e, "lineno", 1) or 1, "PY_PARSE")
                method = "parse-failed"
        elif syntax and not safe:
            method = "text-masked"
        if not safe:
            reason = "masked"
        status = "READ"
    except (UnicodeError, OSError, ValueError) as e:
        status = "BINARY" if isinstance(e, UnicodeError) else "ERROR"
        reason = "non-UTF8-or-NUL" if status == "BINARY" else "unavailable-or-changed"
        safe = False
        method = ""
        staged.clear()
        db.execute("DELETE FROM facts WHERE path=?", (path,))
    flush()
    digest = h.hexdigest() if status == "READ" else ""
    db.execute(
        """UPDATE files SET status=?,reason=?,digest=?,lines=?,clean=?,analysis=? WHERE path=?""",
        (status, reason, digest, count, int(safe), method, path),
    )
    db.execute("UPDATE changes SET newhash=? WHERE path=? AND rev=?", (digest, path, get(db, "rev")))


def read_batch(db):
    policy = get(db, "policy")
    root = project(get(db, "root"))
    rows = db.execute(
        "SELECT * FROM files WHERE status='PENDING' ORDER BY path LIMIT ?", (policy["batch"],)
    ).fetchall()
    with db:
        for row in rows:
            examine(db, root, row, policy)
        if not db.execute("SELECT 1 FROM files WHERE status='PENDING' LIMIT 1").fetchone():
            db.execute("""INSERT OR IGNORE INTO facts
                SELECT path,'cleanup',0,'generated candidate' FROM files
                WHERE path LIKE '%/__pycache__/%' OR path LIKE '__pycache__/%' OR
                path='.DS_Store' OR path LIKE '%/.DS_Store' OR path LIKE '%.pyc'""")
            db.execute("""INSERT OR IGNORE INTO facts
                SELECT path,'cleanup',0,'prior report candidate' FROM files WHERE
                path LIKE '%/reports/%' OR path LIKE 'reports/%' OR path LIKE '%report%.md'""")
            setmeta(db, phase="planning")
    return len(rows)
