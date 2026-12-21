# Bluetooth headphones in both macOS and Linux

macOS and Linux share the Bluetooth adapter address `14:7D:DA:80:1F:1F`, so
the headphones see them as one device and keep only one link key for it.
Pairing on either side replaces that key, and the other side then gets
`br-connection-key-missing`. Fix: give both sides the same key. Once they
have it, both work until the headphones are paired again somewhere.

Headphones: Nothing Ear (a), `3C:B0:ED:B6:3F:CD`.

## Where it stands

Two keys read from the macOS keychain (2026-12-20, and 2026-12-21 after
pairing again in macOS, with audio working in macOS) were both rejected in
Linux, in both byte orders.

A `btmon` capture in Linux shows Linux sending exactly the key from the
file, and the headphones answering `PIN or Key Missing (0x06)`. So Linux
loads and sends the key fine, the headphones don't accept it. The
headphones don't support Secure Connections, so `Type=4` (P-192) is right.

Open question: is the keychain value the real link key, or does macOS
transform it? To find out, compare with a key we know is real: macOS also
keeps link keys for keyboards in the NVRAM variable `BluetoothUHEDevices`,
which Linux can read in `/sys/firmware/efi/efivars/`. Its format is
documented by Asahi Linux's `asahi-btsync`
(https://github.com/AsahiLinux/asahi-nvram), which reverses the bytes for
BlueZ. The only device there is the Bluetooth keyboard `C4:14:11:04:CA:4D`.
Headphones aren't stored there. The keyboard key is still in use, so it's
not written here, only the start of its SHA-256 (uppercase hex, no dashes,
no newline): `b49b413b5c4e8f0f`, or `36ad67a18cccca4d` with its bytes
reversed.

## In macOS

1. Read the keyboard's keychain entry:

   ```
   sudo security find-generic-password -s MobileBluetooth -a C4:14:11:04:CA:4D -w /Library/Keychains/System.keychain | xxd -r -p | grep -A1 '>LinkKey<' | sed -n 's/.*<string>\(.*\)<\/string>.*/\1/p' | tr -d '-' | tr -d '\n' | shasum -a 256 | cut -c1-16
   ```

   It prints the start of the SHA-256 of the keyboard's keychain key.
2. Compare it with the NVRAM hashes above:
   - Matches either one: the
     keychain holds the real key, so the headphones reject a correct key.
     Likely a dead end, re-pair on the side you're switching to.
   - Unrelated: macOS transforms the key before storing it in the
     keychain. Look for the real headphone key elsewhere in macOS.
3. Don't pair the headphones or the keyboard anywhere while testing.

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
