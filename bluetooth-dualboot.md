# Bluetooth headphones in both macOS and Linux

macOS and Linux share the Bluetooth adapter address `14:7D:DA:80:1F:1F`, so
the headphones see them as one device and keep only one link key for it.
Pairing on either side replaces that key, and the other side then gets
`br-connection-key-missing`. Fix: give both sides the same key. Once they
have it, both work until the headphones are paired again somewhere.

Headphones: Nothing Ear (a), `3C:B0:ED:B6:3F:CD`.

## Where it stands

Tried 2026-12-21: the key read from the macOS keychain on 2026-12-20,
`F7EC8CC0CCEA97812DE1156EDAA3E67A`, was rejected by the headphones in
Linux, in both that byte order and reversed.

Then on 2026-12-21 the headphones were paired again in macOS, and audio
works there. The keychain entry changed with the new pairing, so it is the
key macOS uses:

- `LinkKey`: `6588972D0CD33A9499E593FE8E66F31E`
- Reversed: `1EF3668EFE93E599943AD30C2D978865`
- `LinkKeyType`: `UnAuthenticated`

Next: set it in Linux, as below. Don't pair the headphones anywhere before
that.

## In macOS

1. Check that the headphones connect and play in macOS. If they don't,
   pair them in macOS first.
2. Read the key:

   ```
   sudo security find-generic-password -s MobileBluetooth -a 3C:B0:ED:B6:3F:CD -w /Library/Keychains/System.keychain | xxd -r -p
   ```

   It prints a small XML plist. `LinkKey` is the key,
   `LocalAddress` should be `14:7D:DA:80:1F:1F`.
3. Compare `LinkKey` with `F7-EC-8C-C0-CC-EA-97-81-2D-E1-15-6E-DA-A3-E6-7A`.
   - Different: write the new key down, without dashes, and go to Linux.
   - Same: this keychain entry is probably not the key macOS uses. Look for
     it elsewhere, for example
     `sudo defaults read /private/var/root/Library/Preferences/com.apple.bluetoothd.plist`
     (unverified, may not exist on this macOS version). If you find a
     different key, write it down.
4. Don't pair the headphones anywhere after reading the key.

## In Linux

```
sudo sh set-bluetooth-linkkey.sh KEY
bluetoothctl connect 3C:B0:ED:B6:3F:CD
```

If it fails with `br-connection-key-missing`, try the key with its bytes
reversed. If neither works, check `Type=` in the `[LinkKey]` section the
script prints. macOS calls this key `UnAuthenticated`, which in BlueZ should
be `Type=4` (P-192) or `Type=7` (P-256) (unverified).

If it fails with `br-connection-page-timeout`, the headphones aren't
listening: take them out of the case and disconnect them from other devices.

The script keeps the original pairing file as `info.bak` next to `info`
in `/var/lib/bluetooth/14:7D:DA:80:1F:1F/3C:B0:ED:B6:3F:CD/`.
