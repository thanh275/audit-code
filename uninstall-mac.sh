#!/bin/sh
# Preview by default. Remove only verifiable V3 components on explicit request.
set -eu
unset CDPATH PYTHONPATH PYTHONHOME
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
root="$HOME/.local/share/audit-code/3.0.0"
[ -d "$root" ] && [ "$(cd -P "$root" && pwd -P)" = "$root" ] || { echo "No regular 3.0.0 installation"; exit 2; }
for flag in "$@"; do
    case "$flag" in --apply|--runtime) ;; *) echo "Usage: /bin/sh uninstall-mac.sh [--runtime] [--apply]" >&2; exit 2;; esac
done
exec "$root/runtime/python/bin/python3" -IB "$root/clients.py" remove "$@"
