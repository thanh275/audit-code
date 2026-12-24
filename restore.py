"""Restore pinned audit-code sources without fetching repositories. Python 3.12+."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tarfile
import tempfile

VENDOR = Path(__file__).resolve().parent / "vendor"


def restore(name, spec, dest):
    # Hash exactly the bytes used for extraction, in manifest order.
    with tempfile.TemporaryFile() as stream:
        total = hashlib.sha256()
        for item in spec["parts"]:
            path = VENDOR / item["file"]
            if path.parent != VENDOR or path.is_symlink() or not path.is_file():
                raise ValueError(f"Missing or unsafe part: {path.name}")
            digest = hashlib.sha256()
            with path.open("rb") as src:
                for block in iter(lambda: src.read(1024 * 1024), b""):
                    digest.update(block)
                    total.update(block)
                    stream.write(block)
            if digest.hexdigest() != item["sha256"]:
                raise ValueError(f"Checksum mismatch: {path.name}")
        if total.hexdigest() != spec["sha256"]:
            raise ValueError(f"Archive mismatch: {name}")
        if dest is not None:
            stream.seek(0)
            with tarfile.open(fileobj=stream, mode="r:*") as archive:
                members = archive.getmembers()
                prefix = spec["prefix"]
                if prefix != Path(prefix).name or prefix in ("", ".", ".."):
                    raise ValueError("Invalid root")
                if sum(m.isfile() or m.issym() for m in members) != spec["entries"]:
                    raise ValueError(f"Unexpected file count: {name}")
                for m in members:
                    if ".." in Path(m.name).parts:
                        raise ValueError("Unexpected traversal")
                    if not m.name.startswith(spec["prefix"] + "/") and m.name != spec["prefix"]:
                        raise ValueError("Unexpected archive root")
                    if m.isdir() or m.isfile():
                        continue
                    if m.issym() and spec.get("links", {}).get(m.name[len(prefix)+1:]) == m.linkname:
                        target = (dest / m.name).parent / m.linkname
                        if target.resolve().is_relative_to(dest / prefix):
                            continue
                    if not (name == "codebase-memory-mcp" and m.issym()
                            and m.name == spec["prefix"] + "/Formula"
                            and m.linkname == "pkg/homebrew/Formula"):
                        raise ValueError("Unexpected archive link or special file")
                archive.extractall(dest, filter="data")
                root = dest / spec["prefix"]
                if root.name != name:
                    root.rename(dest / name)
        print(f"{name} {spec['version']}  SHA-256 OK" + ("  extracted" if dest else ""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="New directory to create. Omit to verify only.")
    manifest = json.loads((VENDOR / "sources.json").read_text(encoding="utf-8"))
    if any(Path(n).name != n or n in ("", ".", "..") for n in manifest):
        parser.error("Invalid component name")
    parser.add_argument("--only", choices=sorted(manifest))
    args = parser.parse_args()
    names = [args.only] if args.only else list(manifest)
    if not args.out:
        for name in names:
            restore(name, manifest[name], None)
        return
    if sys.version_info < (3, 12):
        parser.error("Extraction needs Python 3.12+")
    dest = args.out.expanduser().absolute()
    dest.mkdir(mode=0o700)
    try:
        for name in names:
            restore(name, manifest[name], dest)
    except BaseException:
        shutil.rmtree(dest)
        raise


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, tarfile.TarError) as error:
        sys.exit(f"Restore failed: {error}")
