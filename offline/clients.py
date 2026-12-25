"""Managed client folders with opt-in upgrades. Never traverses client symlinks or edits API/MCP configuration."""

import argparse
import fcntl
import hashlib
import json
import os
import shutil
import stat
import sys
import tempfile
import uuid
from contextlib import contextmanager
from pathlib import Path

VERSION = "3.0.0"
HOME = Path.home()
BASE = HOME / ".local/share/audit-code"
INSTALL = BASE / VERSION
CODEX = HOME / ".agents/skills/audit-code"
HERMES = HOME / ".hermes/skills/audit-code"
SLASH_DIRS = ("assets", "references", "scripts")
OLD_CODEX = "5349abec405c6409c6f3742ed1cafd5d7cecddec04436872cd4f44b778e29015"
OLD_HERMES = "b788fae5963edd6aa2b8ecc8886e30a7f4eb12df1c2415472803f0c149930bc5"
RECEIPT = ".installation.json"


def physical(path):
    if (
        not path.is_absolute()
        or path.resolve() != path
        or any(p.is_symlink() for p in (path, *path.parents))
    ):
        raise ValueError(f"Linked path refused · {path.name}")
    return path


def describe(root, *, client=False, omit=()):
    """Digest directories, relative names, link destinations and contents. Never dereference links."""
    if not physical(root).is_dir():
        raise ValueError("Expected a directory")
    h = hashlib.sha256()
    count = 0
    size = 0
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root).as_posix()
        if name in omit or any(name.startswith(n + "/") for n in omit):
            continue
        st = path.lstat()
        if stat.S_ISLNK(st.st_mode):
            target = os.readlink(path)
            if client:
                if name not in SLASH_DIRS or target != str(CODEX / name):
                    raise ValueError("Unexpected client link")
                target = "@codex/" + name
            value = ["link", target]
        elif stat.S_ISDIR(st.st_mode):
            value = ["dir"]
        elif stat.S_ISREG(st.st_mode):
            if client and st.st_nlink != 1:
                raise ValueError("Shared client file")
            with path.open("rb") as f:
                data = hashlib.file_digest(f, "sha256").hexdigest()
            value = ["file", data] if client else ["file", data, st.st_mode & 0o111]
            count += 1
            size += st.st_size
        else:
            raise ValueError(f"Unsupported path · {name}")
        h.update(json.dumps([name, value], ensure_ascii=True).encode() + b"\n")
    return dict(files=count, size=size, sha256=h.hexdigest())


def fingerprint(path):
    return describe(path, client=True)["sha256"]


def fill(source, folder, slash):
    if slash:
        raw = (source / "SKILL.md").read_text(encoding="utf-8")
        body = raw.split("\n---\n", 1)[1].lstrip()
        header = (
            '---\nname: audit-code\ndescription: "Chỉ dùng theo lệnh /audit-code do người dùng nhập trực tiếp."\n---\n\n'
            "Nếu không có lệnh /audit-code trực tiếp trong yêu cầu của người dùng, dừng ngay và không gọi công cụ nào.\n\n"
        )
        (folder / "SKILL.md").write_text(header + body, encoding="utf-8")
        for part in SLASH_DIRS:
            (folder / part).symlink_to(CODEX / part, target_is_directory=True)
    else:
        if any(p.is_symlink() for p in source.rglob("*")):
            raise ValueError("Linked source")
        shutil.copytree(source, folder, dirs_exist_ok=True)


def seal(root):
    if root.parent != BASE or not root.name.startswith(".install."):
        raise ValueError("Seal a fresh installer stage only")
    physical(root)
    info = describe(root, omit={"state"})
    info["initial_state"] = describe(root / "state")
    with tempfile.TemporaryDirectory(dir=BASE) as d:
        dest = Path(d)
        fill(root / "skill", dest, True)
        info.update(hermes=fingerprint(dest), codex=fingerprint(root / "skill"), version=VERSION)
    with (root / RECEIPT).open("x") as out:
        json.dump(info, out, sort_keys=True)


def receipt():
    p = physical(INSTALL / RECEIPT)
    if not p.is_file() or p.stat().st_nlink != 1:
        raise ValueError("Unrecognized installation")
    r = json.loads(p.read_text())
    if r["version"] != VERSION:
        raise ValueError("Wrong version")
    return r


def state(folder, expected):
    try:
        physical(folder)
        if not folder.exists():
            return "absent"
        found = fingerprint(folder)
        if found == expected:
            return "current"
        if found == (OLD_CODEX if folder == CODEX else OLD_HERMES):
            return "v2"
    except (OSError, ValueError):
        pass
    return "custom"


def verify():
    r = receipt()
    return dict(
        codex=state(CODEX, r["codex"]),
        hermes=state(HERMES, r["hermes"]),
        runtime="current"
        if describe(INSTALL, omit={RECEIPT, "state"})["sha256"] == r["sha256"]
        else "changed",
        files=r["files"],
        bytes=r["size"],
        state="initial" if describe(INSTALL / "state") == r["initial_state"] else "in-use",
    )


@contextmanager
def lock():
    with os_fd(BASE) as fd:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


@contextmanager
def os_fd(folder):
    fd = os.open(physical(folder), os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY)
    try:
        yield fd
    finally:
        os.close(fd)


def precheck(hermes, upgrade):
    physical(INSTALL)
    for folder in [CODEX, HERMES] if hermes else [CODEX]:
        prior = state(folder, None)
        if prior != "absent" and not (prior == "v2" and upgrade):
            raise ValueError(
                f"Existing {folder.parent.parent.name} skill ({prior}) kept. Only exact V2 accepts --upgrade"
            )
    if not hermes and state(HERMES, None) != "absent":
        raise ValueError("Existing Hermes folder. Review it and include --hermes to upgrade both")


def register(hermes, upgrade):
    precheck(hermes, upgrade)
    data = verify()
    if data["runtime"] != "current":
        raise ValueError("Runtime changed, client installation refused")
    r = receipt()
    prepared = []
    swapped = []
    try:
        for folder, key in [(CODEX, "codex"), (HERMES, "hermes")]:
            if key == "hermes" and not hermes:
                continue
            parent = physical(folder.parent)
            parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            stage = Path(tempfile.mkdtemp(prefix=".ac-install-", dir=parent))
            prior = parent / (".ac-old-" + uuid.uuid4().hex)
            prepared.append((folder, key, stage, prior))
            fill(INSTALL / "skill", stage, folder == HERMES)
            if fingerprint(stage) != r[key]:
                raise ValueError("Client verification failed")
        for folder, key, stage, prior in prepared:
            if state(folder, r[key]) != data[key]:
                raise ValueError("Client changed during installation")
            if data[key] == "v2":
                folder.rename(prior)
            swapped.append((folder, key, stage, prior))
            stage.rename(folder)
            if fingerprint(folder) != r[key]:
                raise ValueError("Client changed after activation")
    except BaseException:
        for folder, key, stage, prior in reversed(swapped):
            if folder.exists() and state(folder, r[key]) == "current" and not stage.exists():
                folder.rename(stage)
            if prior.exists() and not os.path.lexists(folder):
                prior.rename(folder)
        raise
    else:
        for _, key, _, prior in swapped:
            if prior.exists() and fingerprint(prior) == (OLD_CODEX if key == "codex" else OLD_HERMES):
                shutil.rmtree(prior)
    finally:
        for _, _, stage, _ in prepared:
            if stage.exists():
                shutil.rmtree(stage)
    return dict(codex="current", hermes="current" if hermes else "absent", version=VERSION)


def remove(apply, runtime):
    """Dry run by default. All user reports, global configuration and prior runtimes remain."""
    data = verify()
    selected = []
    for client, folder in (("hermes", HERMES), ("codex", CODEX)):
        if data[client] == "custom":
            raise ValueError(f"Modified {client} skill, no changes")
        if data[client] == "current":
            selected.append(folder)
    if runtime:
        if data["runtime"] != "current" or data["state"] != "initial":
            raise ValueError(
                "Runtime or mutable MCP state changed. Remove only the clients and keep the runtime"
            )
        selected.append(INSTALL)
    result = dict(paths=[str(x) for x in selected], applied=apply)
    if apply:
        if verify() != data:
            raise ValueError("Installation changed")
        for folder in selected:
            shutil.rmtree(physical(folder))
    return result


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("precheck", "activate", "check", "remove"))
    p.add_argument("--upgrade", action="store_true")
    p.add_argument("--hermes", action="store_true")
    p.add_argument("--runtime", action="store_true")
    p.add_argument("--apply", action="store_true")
    args = p.parse_args()
    with lock():
        if args.action == "precheck":
            precheck(args.hermes, args.upgrade)
            return
        if args.action == "activate":
            data = register(args.hermes, args.upgrade)
        elif args.action == "remove":
            data = remove(args.apply, args.runtime)
        else:
            data = verify()
        print(json.dumps(data, ensure_ascii=False, indent=2))
        if args.action == "check" and any(v in {"changed", "custom"} for v in data.values()):
            sys.exit(2)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as exc:
        sys.exit(str(exc))
