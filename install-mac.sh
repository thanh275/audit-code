#!/bin/sh
# Native macOS tools only. No network, sudo, package manager or shell profile edits.
set -eu
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
unset CDPATH COPYFILE_DISABLE
repo=$(cd -P "$(dirname "$0")" && pwd -P)
parts="$repo/offline/macos-arm64"
base="$HOME/.local/share/audit-code"
dest="$base/2.0.0"
skill="$HOME/.agents/skills/audit-code"
die() { echo "$*" >&2; exit 1; }
runtime_only=0
if [ "$#" -eq 1 ] && [ "$1" = "--runtime-only" ]; then
    runtime_only=1
elif [ "$#" -ne 0 ]; then
    die "Usage: /bin/sh install-mac.sh [--runtime-only]"
fi
[ "$(uname -s)-$(uname -m)" = Darwin-arm64 ] || die "Use a native Apple Silicon terminal."
[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 14 ] || die "Requires macOS 14+."
case "$HOME" in /*) ;; *) die "Expected an absolute HOME.";; esac
for path in "$dest" "$skill"; do
    if [ "$runtime_only" = 1 ] && [ "$path" = "$skill" ]; then continue; fi
    if [ -e "$path" ] || [ -L "$path" ]; then die "Already exists, left unchanged: $path"; fi
done
for dir in "$HOME/.local" "$HOME/.local/share" "$base" "$HOME/.agents" "$HOME/.agents/skills"; do
    [ ! -L "$dir" ] || die "Linked install path: $dir"
done
cd "$parts"
[ -s SHA256SUMS ] || die "Missing manifest."
/usr/bin/shasum -a 256 -c SHA256SUMS EXTRA.sha256
mkdir -p "$base" "$HOME/.agents/skills"
[ "$(cd -P "$base" && pwd -P)" = "$base" ] || die "Linked install path."
[ "$(cd -P "$HOME/.agents/skills" && pwd -P)" = "$HOME/.agents/skills" ] || die "Linked skill path."
stage=$(mktemp -d "$base/.install.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
trap 'exit 1' INT TERM HUP
count=0
while read -r digest part; do
    count=$((count+1))
    [ "$part" = "$(printf 'runtime.tar.xz.part%02d' "$count")" ] || die "Incorrect archive order."
    case "$part" in runtime.tar.xz.part[0-9][0-9]) ;; *) die "Unexpected part name.";; esac
    [ -f "$part" ] && [ ! -L "$part" ] || die "Missing part."
    cat "$part" >> "$stage/payload.xz"
done < SHA256SUMS
[ "$count" = 4 ] || die "Incomplete archive."
/usr/bin/tar -xf "$stage/payload.xz" -C "$stage"
rm "$stage/payload.xz"
for file in mcp-js.tar.gz chromium.zip.part01 chromium.zip.part02 chromium.zip.part03 chromium.zip.part04 chromium.zip.part05; do
    [ -f "$file" ] && [ ! -L "$file" ] || die "Missing or linked component."
done
/usr/bin/tar -xzf mcp-js.tar.gz -C "$stage"
cat chromium.zip.part01 chromium.zip.part02 chromium.zip.part03 chromium.zip.part04 chromium.zip.part05 > "$stage/browser.zip"
/usr/bin/ditto -x -k "$stage/browser.zip" "$stage/browser"
rm "$stage/browser.zip"
cp "$repo/licenses/Chromium/LICENSE" "$stage/browser/LICENSE"
"$stage/runtime/python/bin/python3" -I -B "$repo/offline/setup.py" "$stage" "$dest"
"$stage/runtime/python/bin/python3" -I -B "$stage/sources/restore.py"
"$stage/bin/audit-code" --help >/dev/null
"$stage/bin/codebase-memory-mcp" --version
"$stage/bin/node" --version
"$stage/bin/serena" --help >/dev/null
[ ! -e "$dest" ] && [ ! -L "$dest" ] || die "Destination changed."
mv "$stage" "$dest"
trap - EXIT
if [ "$runtime_only" = 1 ]; then echo "Runtime installed at $dest"; exit 0; fi
mkdir "$skill" || die "Skill path changed. Runtime installed at $dest."
cp -R "$dest/skill/." "$skill/"
printf 'Installed: %s/bin/audit-code\nSkill: %s\nMCP configuration sample: %s/mcp.toml\n' "$dest" "$skill" "$dest"
