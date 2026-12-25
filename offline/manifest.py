"""Record and check the installer inputs. Tool archives have dedicated part manifests."""

import argparse
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "offline/inputs.sha256"
FILES = (
    "install-mac.sh",
    "uninstall-mac.sh",
    "restore.py",
    "LICENSE",
    "NOTICE",
    "vendor/sources.json",
    "offline/macos-arm64/SHA256SUMS",
    "offline/macos-arm64/EXTRA.sha256",
    "offline/clients.py",
    "offline/engines.py",
    "offline/manifest.py",
    "offline/setup.py",
)


def inputs():
    selected = set(FILES)
    for name in ("skills/audit-code", "offline/launchers", "licenses"):
        tree = ROOT / name
        if tree.resolve() != tree or not tree.is_dir():
            raise ValueError("Invalid input tree")
        for p in tree.rglob("*"):
            if p.is_symlink():
                raise ValueError("Linked input refused")
            if p.is_file() and p.name != ".DS_Store" and "__pycache__" not in p.parts:
                selected.add(p.relative_to(ROOT).as_posix())
    lines = []
    for name in sorted(selected):
        p = ROOT / name
        if p.resolve() != p or not p.is_file() or any(c in name for c in "\r\n\\"):
            raise ValueError("Unsafe installer input")
        lines.append(hashlib.sha256(p.read_bytes()).hexdigest() + "  " + name + "\n")
    return "".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Maintainers only. Recreate after review")
    a = parser.parse_args()
    content = inputs()
    if LIST.is_symlink() or LIST.resolve() != LIST:
        parser.error("Unexpected manifest path")
    if a.write:
        LIST.write_text(content, encoding="utf-8")
    elif content != LIST.read_text(encoding="utf-8"):
        parser.error("Installation inputs changed")
    print("Verified installer inputs", len(content.splitlines()))
