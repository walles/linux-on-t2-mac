# Bluetooth headphones in both macOS and Linux

macOS and Linux share the Bluetooth adapter address `14:7D:DA:80:1F:1F`, so
the headphones see them as one device and keep only one link key for it.
Pairing on either side replaces that key, and the other side then gets
`br-connection-key-missing`. Fix: give both sides the same key. Once they
have it, both work until the headphones are paired again somewhere.

Headphones: Nothing Ear (a), `3C:B0:ED:B6:3F:CD`.

## Next, in Linux (handover from macOS, 2026-12-29)

The headphones had forgotten the pairing, so Linux did nothing wrong with
the 2026-12-28 key. On 2026-12-29 macOS sent that same key and also got
`PIN or Key Missing (0x06)`, in all 8 attempts. Nothing had been paired in
between. macOS uses the same address as Linux: its controller reports
`14:7D:DA:80:1F:1F` after a reset, and macOS never sends `0xFC01`.

Main suspect (unverified): Linux met the headphones while it still had its
old key, and the headphones drop a pairing when that fails. So this time
Linux must have the new key before the headphones leave their case.

This repo is public. Never commit a working link key, or a macOS trace: that
has the keyboard's key and other people's devices in it. Johan has the new
headphone key outside the repo, and types it in.

1. Keep the headphones in their closed case.
2. Look for connection attempts on 2026-12-28 from before the new key was
   set, around 16:02 to 16:15:
   `journalctl -u bluetooth --since "2026-12-28 16:00" --until "2026-12-28 16:30"`.
   One with the old key would support the suspicion.
3. Have Johan run this, with the key without dashes, in the byte order
   macOS shows it:

   ```
   sudo sh set-bluetooth-linkkey.sh KEY
   ```

4. Start `sudo btmon -w /tmp/headphones.btsnoop` in another terminal.
5. Now take the headphones out, and if they don't connect by themselves:
   `bluetoothctl connect 3C:B0:ED:B6:3F:CD`.
6. Depending on what happens:
   - Connects: play some audio, then boot macOS and check that they
     connect there without pairing. If so, the key is shared.
   - `PIN or Key Missing` again: the old key isn't the explanation. Don't
     pair in Linux. Write down what happened, then check in macOS whether
     the headphones still connect there.
7. Commit and push what you learned, without any keys.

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
2026-12-28 key. The headphones may have forgotten those pairings too.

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
