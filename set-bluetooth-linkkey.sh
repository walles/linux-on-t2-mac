#!/bin/sh
# Usage: sudo sh set-bluetooth-linkkey.sh KEY
# Puts a Bluetooth link key from macOS into Linux's pairing file for the
# headphones. See bluetooth-dualboot.md.
set -eu

KEY="$1"
INFO=/var/lib/bluetooth/14:7D:DA:80:1F:1F/3C:B0:ED:B6:3F:CD/info

[ -f "$INFO.bak" ] || cp -a "$INFO" "$INFO.bak"
sed -i "/^\[LinkKey\]/,/^\[/ s/^Key=.*/Key=$KEY/" "$INFO"
systemctl restart bluetooth

sed -n '/^\[LinkKey\]/,/^$/p' "$INFO"
