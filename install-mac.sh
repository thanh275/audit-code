#!/bin/sh
# Native macOS tools only. No network, sudo, package manager or shell profile edits.
set -eu
umask 077
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
unset CDPATH COPYFILE_DISABLE
repo=$(cd -P "$(dirname "$0")" && pwd -P)
parts="$repo/offline/macos-arm64"
base="$HOME/.local/share/audit-code"
dest="$base/3.0.0"
skill="$HOME/.agents/skills/audit-code"
die() { echo "$*" >&2; exit 1; }
runtime_only=0
hermes=0
upgrade=0
for flag in "$@"; do
    case "$flag" in
        --runtime-only) runtime_only=1 ;;
        --hermes) hermes=1 ;;
        --upgrade) upgrade=1 ;;
        *) die "Usage: /bin/sh install-mac.sh [--runtime-only | --hermes --upgrade]" ;;
    esac
done
[ "$runtime_only" = 0 ] || [ "$hermes$upgrade" = 00 ] || die "Use --runtime-only alone."
[ "$(uname -s)-$(uname -m)" = Darwin-arm64 ] || die "Use a native Apple Silicon terminal."
[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 14 ] || die "Requires macOS 14+."
case "$HOME" in /*) ;; *) die "Expected an absolute HOME.";; esac
[ "$(cd -P "$HOME" && pwd -P)" = "$HOME" ] || die "Use the actual home directory."
for dir in "$HOME/.local" "$HOME/.local/share" "$base"; do
    [ ! -L "$dir" ] || die "Linked install path: $dir"
done
[ ! -e "$dest" ] && [ ! -L "$dest" ] || die "Already installed, left unchanged: $dest"
if [ "$runtime_only" = 0 ]; then
    for dir in "$HOME/.agents" "$HOME/.agents/skills" "$HOME/.hermes" "$HOME/.hermes/skills"; do
        [ ! -L "$dir" ] || die "Linked client path: $dir"
    done
    if [ "$upgrade" = 0 ] && { [ -e "$skill" ] || [ -L "$skill" ]; }; then
        die "An existing skill was preserved. --upgrade supports an unchanged V2 only."
    fi
fi
cd "$repo"
[ -s offline/inputs.sha256 ] && [ ! -L offline/inputs.sha256 ] || die "Missing installer manifest."
/usr/bin/shasum -a 256 -c offline/inputs.sha256 >/dev/null
cd "$parts"
[ -s SHA256SUMS ] || die "Missing manifest."
/usr/bin/shasum -a 256 -c SHA256SUMS EXTRA.sha256
mkdir -p "$base"
[ "$(cd -P "$base" && pwd -P)" = "$base" ] || die "Linked install path."
stage=$(mktemp -d "$base/.install.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
trap 'exit 1' INT TERM HUP
count=0
while read -r _digest part; do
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
py="$stage/runtime/python/bin/python3"
set --
if [ "$hermes" = 1 ]; then set -- "$@" --hermes; fi
if [ "$upgrade" = 1 ]; then set -- "$@" --upgrade; fi
if [ "$runtime_only" = 0 ]; then "$py" -IB "$repo/offline/clients.py" precheck "$@"; fi
"$py" -IB "$repo/offline/manifest.py"
"$py" -IB "$repo/offline/setup.py" "$stage" "$dest"
"$py" -IB "$stage/sources/restore.py"
"$stage/bin/audit-code" --version
"$stage/bin/codebase-memory-mcp" --version
"$stage/bin/node" --version
"$stage/bin/serena" --help >/dev/null
"$stage/bin/shellcheck" --version
"$py" -IB -c 'import sys,pathlib; sys.path.insert(0,sys.argv[1]); import clients; clients.seal(pathlib.Path(sys.argv[1]))' "$stage"
[ ! -e "$dest" ] && [ ! -L "$dest" ] || die "Destination changed."
mv "$stage" "$dest"
trap - EXIT
if [ "$runtime_only" = 1 ]; then echo "Runtime installed at $dest"; exit 0; fi
"$dest/runtime/python/bin/python3" -IB "$dest/clients.py" activate "$@"
printf 'Installed: %s/bin/audit-code\nRun doctor to verify the offline runtime.\n' "$dest"
