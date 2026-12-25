#!/bin/sh
# Runs on a native Mac. No network during installation. Unix IPC allowed only for MCP tests.
set -eu
umask 077
repo=$(CDPATH='' cd -P "$(dirname "$0")/.." && pwd -P)
work=$(mktemp -d /private/tmp/ac.XXXXXXXX)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' INT TERM HUP
home="$work/Máy mới"
mkdir "$home" "$work/tmp"
cd "$work"
root="$home/.local/share/audit-code/3.0.0"
clean() {
    /usr/bin/env -i HOME="$home" TMPDIR="$work/tmp/" PATH=/usr/bin:/bin:/usr/sbin:/sbin LANG=en_US.UTF-8 \
        /usr/bin/sandbox-exec -p "(version 1)(allow default)(deny network*)$ipc(deny file-read* (subpath \"/opt/homebrew\")(subpath \"/usr/local\"))" "$@"
}
ipc=''
clean /bin/sh "$repo/install-mac.sh" --hermes
if clean /bin/sh "$repo/install-mac.sh"; then echo "Unexpected overwrite"; exit 1; fi
py="$root/runtime/python/bin/python3"
clean "$root/bin/audit-code" doctor > doctor.json
clean "$py" -IB -c 'import json; info=json.load(open("doctor.json")); assert info["source_packs"]==37 and info["installation"]["hermes"]=="current" and not info["missing"] and all(info["engines"].values()) and len(info["engines"])==8'
clean /bin/sh "$repo/uninstall-mac.sh" --runtime
test -s "$home/.agents/skills/audit-code/SKILL.md"
test -L "$home/.hermes/skills/audit-code/scripts"
clean "$py" -I -B "$repo/tests/test_skill.py"
clean "$root/bin/audit-code" tools > inventory.json
clean "$py" -I -B -c 'import json,sys; data=json.load(open("inventory.json")); assert all(data[t]==sys.argv[1]+"/bin/"+t for t in "serena codebase-memory-mcp ast-grep gitleaks jscpd pyright".split())' "$root"
for t in pytest shellcheck ast-grep tree-sitter rg lychee deslop-please jscpd knip depcruise playwright lighthouse pyright tsc typescript-language-server; do
    clean "$root/bin/$t" --version >/dev/null
done
clean "$root/bin/gitleaks" version
clean "$root/bin/syft" version
clean "$root/bin/node" -e 'if(!require("axe-core").version || !require("@axe-core/playwright").AxeBuilder)process.exit(1)'
echo "CLI, tools and JS modules OK"
ipc='(allow network* (local unix-socket)(remote unix-socket))'
clean "$py" -I -B -c 'import errno,socket; assert socket.socket().connect_ex(("127.0.0.1",65535)) in (errno.EPERM, errno.EACCES)'
clean "$py" -I -B "$repo/tests/offline_mac.py"
# A nested macOS process sandbox conflicts with Chromium's own renderer sandbox.
# Use a blank tab and a local HTML fixture, keeping the browser sandbox enabled.
browser() {
    /usr/bin/env -i HOME="$home" TMPDIR="$work/tmp/" PATH=/usr/bin:/bin:/usr/sbin:/sbin LANG=en_US.UTF-8 "$@"
}
browser "$py" -I -B "$repo/tests/offline_mac.py" --browser
browser "$root/bin/node" "$repo/tests/offline_web.cjs"
browser "$py" -IB "$repo/tests/mac_readers.py" "$root/bin/audit-code"
browser "$py" -IB "$repo/tests/mac_trials.py" "$root/bin/audit-code"
browser "$py" -IB "$repo/tests/scale.py" --cli "$root/bin/audit-code" --size 2501
clean /bin/sh "$repo/uninstall-mac.sh" --apply
test ! -e "$home/.agents/skills/audit-code"
test ! -e "$home/.hermes/skills/audit-code"
test -s "$root/skill/SKILL.md"
echo "Client removal verification OK"
