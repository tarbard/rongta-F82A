#!/bin/bash
# Install the F82A print filter and create the print queue. Run as your normal user.
set -euo pipefail
cd "$(dirname "$0")"
uri=$(lpinfo -v | awk '$2 ~ /^usb:.*F82A/ {print $2; exit}')
[ -n "$uri" ] || { echo "F82A not found. Switch it on, plug it in and try again." >&2; exit 1; }
sudo install -o root -g root -m 755 f82a.py /usr/lib/cups/filter/f82a
if command -v restorecon >/dev/null; then sudo restorecon /usr/lib/cups/filter/f82a; fi
sudo lpadmin -p F82A -D "Rongta F82A" -v "$uri" -P F82A.ppd -o printer-error-policy=retry-job -E
echo "Installed. Test with: lp -d F82A some-file.pdf"
