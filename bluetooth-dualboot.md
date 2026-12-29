# Bluetooth headphones in both macOS and Linux

macOS and Linux share the Bluetooth adapter address `14:7D:DA:80:1F:1F`, so
the headphones see them as one device and keep only one link key for it.
Pairing on either side replaces that key, and the other side then gets
`br-connection-key-missing`. Fix: give both sides the same key. Once they
have it, both work until the headphones are paired again somewhere.

Headphones: Nothing Ear (a), `3C:B0:ED:B6:3F:CD`.

## Next, in macOS (handover from Linux, 2026-12-29)

The key from the 2026-12-29 macOS pairing works in Linux. It was set with
`try-bluetooth-linkkey.sh` while the headphones were in their closed case.
When they were taken out, the headphones connected to Linux by themselves,
Linux answered their `Link Key Request` with the macOS key, and encryption
came on (E0). No new link key was made, so nothing was re-paired. Audio
plays through them.

The real test: check that the headphones connect in macOS without pairing.

1. Put the headphones in their case and close it before rebooting, so they
   don't reconnect to anything while Linux shuts down or macOS starts.
2. Boot macOS and log in. Only then take the headphones out.
3. Depending on what happens:
   - They connect: play some audio to check. Then the key is shared. Move
     the README TODO to DONE, and rewrite this file into a short "how to
     share the key" note. Keep in it: set the key in Linux before the
     headphones meet Linux, and never commit a working key.
   - They don't: put them back in the case and write down what macOS logs
     or PacketLogger shows. Don't pair anywhere yet, that would replace the
     key we want to look at.
4. Commit and push what you learned, without any keys.

Why it failed before is still open. On 2026-12-28 the journal shows no
headphone connection in Linux before the new key was set, yet that key was
rejected, and afterwards macOS was rejected with it too. This time two
things were different: the headphones started the connection themselves,
and they had been paired in macOS minutes before, not hours.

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
