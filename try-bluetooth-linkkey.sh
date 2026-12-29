#!/bin/sh
# Usage: sudo sh try-bluetooth-linkkey.sh KEY
# Steps 3-5 of bluetooth-dualboot.md: check the pairing file, set KEY, then
# connect while btmon records into /tmp/headphones.btsnoop.
set -u

KEY="${1:-}"
INFO=/var/lib/bluetooth/14:7D:DA:80:1F:1F/3C:B0:ED:B6:3F:CD/info
REPO=$(dirname "$0")
SNOOP=/tmp/headphones.btsnoop

if ! printf %s "$KEY" | grep -q -x -E '[0-9A-F]{32}'; then
    echo "KEY must be 32 uppercase hex digits, got '$KEY'."
    exit 1
fi

if ! (: < /dev/tty) 2>/dev/null; then
    echo "Run this from a terminal, it waits for Enter there."
    exit 1
fi

if ! sed -n '/^\[LinkKey\]/,/^\[/p' "$INFO" 2>/dev/null | grep -q '^Type=4$'; then
    echo "No [LinkKey] with Type=4 in $INFO, stopping."
    exit 1
fi

rm -f "$SNOOP"
btmon -w "$SNOOP" > /dev/null 2>&1 &
BTMON=$!
sleep 1

sh "$REPO/set-bluetooth-linkkey.sh" "$KEY"

printf 'Take the headphones out of the case, then press Enter. '
read -r _ < /dev/tty
timeout 20 bluetoothctl connect 3C:B0:ED:B6:3F:CD
sleep 2

kill "$BTMON"
wait "$BTMON" 2>/dev/null
chmod a+r "$SNOOP"
echo "Capture in $SNOOP"
