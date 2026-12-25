"""Optional reversible cleanup for a short, explicitly reviewed list of generated files."""

import hashlib
import os
import re
import stat
import uuid
from pathlib import PurePosixPath

from inventory import disk_file, refresh, signature
from ledger import event, fingerprint, get, physical, project, put, read, setmeta, utc
from reports import validate
from scan import norm


def candidate(db, root, key):
    name = PurePosixPath(norm(key))
    file = db.execute(
        """SELECT * FROM files WHERE path=? AND origin='' AND status='META'
             AND reason='unknown-or-binary'""",
        (key,),
    ).fetchone()
    if not file or any(s.lower() == "projects" for s in name.parts):
        raise ValueError("Ngoài danh sách tệp sinh có thể cách ly")
    if name.name == ".DS_Store":
        prefix = b"\0\0\0\1Bud1"
    else:
        match = re.fullmatch(r"([A-Za-z_]\w*)\.(?:cpython|pypy)-[0-9]+(?:\.opt-\d+)?\.pyc", name.name)
        if not match or name.parent.name != "__pycache__":
            raise ValueError("Chỉ cách ly .DS_Store hoặc bộ nhớ đệm Python đã đối chiếu")
        source = str(name.parent.parent / (match[1] + ".py"))
        if not db.execute(
            "SELECT 1 FROM files WHERE path=? AND status='READ' AND clean", (source,)
        ).fetchone():
            raise ValueError("Không có mã nguồn tương ứng")
        prefix = None
    repo = db.execute(
        """SELECT detail FROM repo WHERE path='.' OR substr(?,1,length(path)+1)=path||'/'
              ORDER BY length(path) DESC LIMIT 1""",
        (key,),
    ).fetchone()
    if not repo or (
        repo[0] != "no-git"
        and (
            not (repo[0].startswith("base=") or repo[0] == "unborn")
            or not db.execute(
                "SELECT 1 FROM versions WHERE path=? AND status='untracked'", (key,)
            ).fetchone()
        )
    ):
        raise ValueError("Không di chuyển tệp được Git quản lý hoặc chưa rõ trạng thái")
    h = hashlib.sha256()
    with disk_file(root, key, file["signature"]) as src:
        first = src.read(16)
        if (prefix and not first.startswith(prefix)) or (
            not prefix and (len(first) != 16 or first[2:4] != b"\r\n")
        ):
            raise ValueError("Định dạng tệp sinh không khớp")
        h.update(first)
        for block in iter(lambda: src.read(262144), b""):
            h.update(block)
    return dict(path=key, sha256=h.hexdigest(), size=file["size"], signature=file["signature"])


def relocate(root, entry, folder):
    """Act relative to held directories. Each destination directory is new, local and private."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    parts = entry["path"].split("/")
    name = parts.pop()
    fd = os.open(root, flags)
    try:
        for step in parts:
            child = os.open(step, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        st = os.stat(name, dir_fd=fd, follow_symlinks=False)
        if (
            signature(st) != entry["signature"]
            or not stat.S_ISREG(st.st_mode)
            or st.st_nlink != 1
            or st.st_dev != folder.stat().st_dev
        ):
            raise ValueError("Tệp thay đổi hoặc khác ổ đĩa")
        dest = folder / entry["path"]
        physical(dest).parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if dest.exists():
            raise ValueError("Đích cách ly đã tồn tại")
        os.rename(name, dest, src_dir_fd=fd)
        moved = dest.lstat()
        if (moved.st_ino, moved.st_dev) != (st.st_ino, st.st_dev):
            raise ValueError("Cần kiểm tra tệp đã di chuyển")
    finally:
        os.close(fd)


def handle(db, run, a):
    if os.name != "posix" or not {"1C", "7C"}.issubset(get(db, "policy")["choice"]):
        raise ValueError("Cần 1C, 7C, máy hỗ trợ và duyệt riêng từng tệp")
    if (run.parent / ".editing.json").exists():
        raise ValueError("Hoàn tất lượt sửa trước khi lập kế hoạch dọn")
    validate(db, run)
    root = project(get(db, "root"))
    path = run / "state/quarantine.json"
    proposal = a.action == "cleanup-plan"
    items = sorted(set(a.file)) if proposal else [i["path"] for i in read(path)["files"]]
    if not items:
        raise ValueError("Danh sách trống")
    data = dict(
        run=run.name,
        rev=get(db, "rev"),
        report=get(db, "rendered"),
        files=[candidate(db, root, k) for k in items],
    )
    code = fingerprint(data)
    if proposal:
        put(path, data)
        return dict(files=data["files"], approve=code)
    if read(path) != data or code != a.approve:
        raise ValueError("Danh sách hoặc nội dung khác bản đã duyệt")
    folder = physical(run / ("quarantine-" + uuid.uuid4().hex))
    folder.mkdir(mode=0o700)
    put(folder / "receipt.json", dict(data, at=utc(), approved=code))
    with db:
        setmeta(db, generation=get(db, "generation") + 1)
    for entry in data["files"]:
        relocate(root, entry, folder)
        with db:
            event(db, "cleanup", entry["path"], "QUARANTINED", folder.name)
    refresh(db, regression=True)
    return dict(moved=len(items), destination=str(folder), next="resume")
