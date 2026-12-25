"""Short, per-run paths for Unix sockets with conservative interruption recovery on macOS."""

import os
import shutil
import sys
import uuid
from contextlib import contextmanager
from pathlib import Path

from ledger import physical, put, read, verify_dir

PARENT = Path("/private/tmp")


def recover(run):
    """Caller holds the project lock. Never search or sweep the system temporary directory."""
    record = physical(run / "state/scratch.json")
    if not record.exists():
        return
    entry = read(record)
    name = entry["name"]
    if (
        sys.platform != "darwin"
        or not name.startswith("ac3-")
        or "/" in name
        or len(name) != 20
        or entry["run"] != run.name
        or not shutil.rmtree.avoids_symlink_attacks
    ):
        raise ValueError("Dấu tạm không khớp. Kiểm tra thủ công")
    path = physical(PARENT / name)
    if path.exists():
        st = path.lstat()
        if (
            st.st_uid != os.getuid()
            or st.st_mode & 0o077
            or st.st_ino != entry["inode"]
            or st.st_dev != entry["device"]
            or read(path / ".owner.json") != entry
        ):
            raise ValueError("Dừng dọn vì không xác minh được vùng tạm")
        shutil.rmtree(path)
    record.unlink()


@contextmanager
def scratch(db):
    if sys.platform != "darwin":
        raise OSError("Mac sandbox unavailable")
    run = verify_dir(Path(db.execute("PRAGMA database_list").fetchone()[2]).parent)
    recover(run)
    code = uuid.uuid4().hex
    path = physical(PARENT / ("ac3-" + code[:16]))
    path.mkdir(mode=0o700)
    st = path.stat()
    row = dict(name=path.name, run=run.name, nonce=code, inode=st.st_ino, device=st.st_dev)
    put(path / ".owner.json", row)
    put(run / "state/scratch.json", row)
    try:
        yield path
    finally:
        recover(run)
