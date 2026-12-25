"""Expand pinned, reviewed pure modules and the unmodified ShellCheck arm64 release. Never runs package hooks."""

import hashlib
import json
import sys
import tarfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
import restore


def install(dest):
    pack = REPO / "offline/macos-arm64/shellcheck-v0.11.0.darwin.aarch64.tar.xz"
    if (
        pack.is_symlink()
        or hashlib.sha256(pack.read_bytes()).hexdigest()
        != "56affdd8de5527894dca6dc3d7e0a99a873b0f004d7aabc30ae407d3f48b0a79"
    ):
        raise ValueError("Unexpected ShellCheck package")
    dest.mkdir(mode=0o700)
    with tarfile.open(pack) as files:
        expected = {"shellcheck", "LICENSE.txt", "README.txt"}
        if len(files.getmembers()) != len(expected):
            raise ValueError("Incorrect ShellCheck content")
        for member in files:
            name = Path(member.name).name
            if (
                not member.isfile()
                or member.name != "shellcheck-v0.11.0/" + name
                or name not in expected
            ):
                raise ValueError("Unexpected archive path")
            expected.remove(name)
            path = dest / name
            with path.open("xb") as f:
                f.write(files.extractfile(member).read())
            if name == "shellcheck":
                path.chmod(0o700)
    manifest = json.loads((REPO / "vendor/sources.json").read_text())
    for folder, names in {
        "python": "pytest pluggy iniconfig packaging pygments",
        "js": "pixelmatch pngjs",
    }.items():
        target = dest / folder
        target.mkdir()
        for name in names.split():
            restore.restore(name, manifest[name], target)
    return dest


if __name__ == "__main__":
    install(Path(sys.argv[1]))
