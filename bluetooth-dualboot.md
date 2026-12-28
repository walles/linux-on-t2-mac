# Bluetooth headphones in both macOS and Linux

macOS and Linux share the Bluetooth adapter address `14:7D:DA:80:1F:1F`, so
the headphones see them as one device and keep only one link key for it.
Pairing on either side replaces that key, and the other side then gets
`br-connection-key-missing`. Fix: give both sides the same key. Once they
have it, both work until the headphones are paired again somewhere.

Headphones: Nothing Ear (a), `3C:B0:ED:B6:3F:CD`.

## Next, in Linux (handover from macOS, 2026-12-28)

The headphones were paired in macOS on 2026-12-28 and work there. Their
key is `946AA3FF3332897F273350492B1E1E66`. Don't pair them anywhere,
including in Linux, until this is done: that would replace the key again.

Linux still has an older key for the headphones. That's expected: the
script below replaces it. Keep the headphones in their case while Linux
boots and until step 3, so Linux doesn't try the old key first.

1. Check that `Type=4` is in the `[LinkKey]` section of
   `/var/lib/bluetooth/14:7D:DA:80:1F:1F/3C:B0:ED:B6:3F:CD/info`. If the
   file or the section is missing, Linux has forgotten the headphones:
   stop and tell Johan, the script can't create it.
2. Start a capture in another terminal, so a failure can be checked:
   `sudo btmon -w /tmp/headphones.btsnoop`.
3. Take the headphones out of the case, then:

   ```
   sudo sh set-bluetooth-linkkey.sh 946AA3FF3332897F273350492B1E1E66
   bluetoothctl connect 3C:B0:ED:B6:3F:CD
   ```

4. Depending on what happens:
   - Connects: play some audio to check it. Then the real test is booting
     macOS again and checking that the headphones still work there
     without pairing. If they do, the key is shared: move the README TODO
     to DONE and rewrite this file into a short "how to share the key"
     note.
   - `br-connection-key-missing`: try the reversed key,
     `661E1E2B495033277F893233FFA36A94`. If that fails too, check in the
     `btmon` capture which key Linux sent in `Link Key Request Reply` and
     what the headphones answered, and write that down here. Then ask
     Johan before pairing in Linux, since that breaks macOS again.
   - `br-connection-page-timeout`: the headphones aren't listening.
     Disconnect them from other devices (macOS is off, but check phones)
     and try again.
5. Commit and push what you learned, so the macOS side can continue.

## Where it stands

The macOS keychain holds the key macOS actually uses, in the byte order it
sends: checked 2026-12-28 with a PacketLogger trace of the headphones
reconnecting in macOS. The `Link Key Request Reply` sent
`946AA3FF3332897F273350492B1E1E66`, the headphones accepted it, and the
keychain `LinkKey` was `94-6A-A3-FF-33-32-89-7F-27-33-50-49-2B-1E-1E-66`,
the same bytes in the same order. BlueZ's `Key=` should use that order too
(unverified).

Earlier keys from the keychain (2026-12-20 and 2026-12-21) were rejected in
Linux in both byte orders, with `btmon` showing Linux sending the key and
the headphones answering `PIN or Key Missing (0x06)`. Most likely the
headphones had been paired again since the key was read: they had been
used from Linux before the 2026-12-28 macOS re-pairing.

The headphones don't support Secure Connections, so `Type=4` (P-192) is
right in BlueZ. The 2026-12-28 macOS trace agrees: their host features say
Simple Pairing yes, Secure Connections no. In that trace macOS connects as
Central, authenticates with the stored key without pairing, and then turns
on encryption (E0, 16-byte key). Linux should look the same in `btmon`.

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
