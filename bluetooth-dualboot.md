# Bluetooth headphones in both macOS and Linux

macOS and Linux share the Bluetooth adapter address `14:7D:DA:80:1F:1F`, so
the headphones see them as one device and keep only one link key for it.
Pairing on either side replaces that key, and the other side then gets
`br-connection-key-missing`. Fix: give both sides the same key. Once they
have it, both work until the headphones are paired again somewhere.

Headphones: Nothing Ear (a), `3C:B0:ED:B6:3F:CD`.

## Next, in macOS (handover from Linux, 2026-12-28)

Linux was given the 2026-12-28 key and still failed with
`br-connection-key-missing`. The `btmon` capture shows Linux connecting as
Central, then `Authentication Requested`, then `Link Key Request Reply` with
`946aa3ff3332897f273350492b1e1e66`: the same bytes in the same order as in
the macOS trace. The headphones answered `Auth Complete` with
`PIN or Key Missing (0x06)`. Nothing was paired between the macOS trace and
this try, and Linux still has the headphones, with this key, `Type=4`.

`PIN or Key Missing` suggests the headphones have no key at all for the
address they see, rather than a different one (unverified). So a likely
difference is the address: macOS may use another
Bluetooth address on air than `14:7D:DA:80:1F:1F`, which Linux's
controller reports from `Read BD ADDR`. Unverified so far, check it:

1. In the 2026-12-28 PacketLogger trace, or a new one of a reconnect, find
   the address macOS's controller reports from `Read BD ADDR`, and any
   vendor command that sets an address. Broadcom's is opcode `0xFC01`.
   Also check `system_profiler SPBluetoothDataType | grep -i address`.
2. If macOS uses another address, write it down here. Linux can then use
   the same address, either with `btmgmt public-addr` or by moving the
   pairing directory under `/var/lib/bluetooth/` (both unverified), and
   reuse the key.
3. If the address is the same, write down any other difference between the
   macOS trace and Linux's, from connecting to `Auth Complete`. The Linux
   capture is in `bluetooth-traces/`: `linux-2026-12-28.btsnoop` (opens in
   Wireshark) and `linux-2026-12-28.txt` (decoded with `btmon -r`). The
   connection attempt starts at `Create Connection`. Add the macOS trace
   there too, so both sides can compare.
4. Don't pair the headphones in Linux: that would break macOS again.
5. Commit and push what you learned, so the Linux side can continue.

## Where it stands

The macOS keychain holds the key macOS actually uses, in the byte order it
sends: checked 2026-12-28 with a PacketLogger trace of the headphones
reconnecting in macOS. The `Link Key Request Reply` sent
`946AA3FF3332897F273350492B1E1E66`, the headphones accepted it, and the
keychain `LinkKey` was `94-6A-A3-FF-33-32-89-7F-27-33-50-49-2B-1E-1E-66`,
the same bytes in the same order. Linux's `btmon` prints the key from
BlueZ's `Key=` in that order too.

Earlier keys from the keychain (2026-12-20 and 2026-12-21) were rejected in
Linux in both byte orders, with `btmon` showing Linux sending the key and
the headphones answering `PIN or Key Missing (0x06)`, the same as with the
2026-12-28 key above. So outdated keys don't explain it.

The headphones don't support Secure Connections, so `Type=4` (P-192) is
right in BlueZ. The 2026-12-28 macOS trace agrees: their host features say
Simple Pairing yes, Secure Connections no. In that trace macOS connects as
Central, authenticates with the stored key without pairing, and then turns
on encryption (E0, 16-byte key). Linux's `btmon` looks the same up to
the headphones' answer to the key.

## In macOS

Read the headphones' key:

```
sudo security find-generic-password -s MobileBluetooth -a 3C:B0:ED:B6:3F:CD -w /Library/Keychains/System.keychain | xxd -r -p
```

`LinkKey` is the key, `LocalAddress` should be `14:7D:DA:80:1F:1F`. Remove
the dashes to get the key for Linux. Don't pair the headphones anywhere
after reading it.

To see what macOS really sends, trace a reconnect with PacketLogger (in
Apple's "Additional Tools for Xcode"). It needs Apple's Bluetooth logging
profile installed, otherwise the trace stays empty. Save it as `.pklg`: the
text export leaves out the key bytes. The key follows the bytes
`0B 04 16 CD 3F B6 ED B0 3C` in the file.

## In Linux

```
sudo sh set-bluetooth-linkkey.sh KEY
bluetoothctl connect 3C:B0:ED:B6:3F:CD
```

If it fails with `br-connection-key-missing`, try the key with its bytes
reversed.

If it fails with `br-connection-page-timeout`, the headphones aren't
listening: take them out of the case and disconnect them from other devices.

The script keeps the original pairing file as `info.bak` next to `info`
in `/var/lib/bluetooth/14:7D:DA:80:1F:1F/3C:B0:ED:B6:3F:CD/`.
