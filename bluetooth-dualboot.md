# Bluetooth headphones in both macOS and Linux

macOS and Linux share the Bluetooth adapter address `14:7D:DA:80:1F:1F`, so
the headphones see them as one device and keep only one link key for it.
Pairing on either side replaces that key, and the other side then gets
`br-connection-key-missing`. The fix is to pair in macOS and copy the key to
Linux. After that, don't pair them again on either side.

Works since 2026-12-29 with Nothing Ear (a), `3C:B0:ED:B6:3F:CD`: paired in
macOS, then connected in Linux, then in macOS again, with audio in both and
no pairing in between.

This repo is public. Never commit a working link key, or captures containing
one. macOS captures can also have other devices' keys and names in them.

## Sharing the key

Linux needs to have been paired with the headphones at some point, since the
script only replaces the key in an existing pairing.

1. In macOS, pair the headphones and check that they play audio.
2. Read the key:

   ```
   sudo security find-generic-password -s MobileBluetooth -a 3C:B0:ED:B6:3F:CD -w /Library/Keychains/System.keychain | xxd -r -p
   ```

   `LocalAddress` should be `14:7D:DA:80:1F:1F`. Save `LinkKey` somewhere
   private that you can reach from Linux, without the dashes. Keep the byte
   order.
3. Put the headphones in their case and close it, then boot Linux.
4. With the case still closed, set the key. This prints the key too:

   ```
   sudo sh set-bluetooth-linkkey.sh KEY
   ```

5. Take the headphones out. They should connect by themselves, otherwise:
   `bluetoothctl connect 3C:B0:ED:B6:3F:CD`.

The first time, the script keeps the original pairing file as `info.bak`
next to `info` in
`/var/lib/bluetooth/14:7D:DA:80:1F:1F/3C:B0:ED:B6:3F:CD/`.

## If it doesn't work

- `br-connection-page-timeout`: the headphones aren't listening. Take them
  out of the case and disconnect them from other devices.
- `br-connection-key-missing`, `PIN or Key Missing (0x06)` in captures: the
  headphones don't accept the key. Check whether they still connect in macOS
  without pairing. If not, they have forgotten the pairing, so start over.

This happened on 2026-12-28, and we don't know why. The headphones accepted a
key in macOS, then rejected it in Linux, and then in macOS as well, with
nothing paired in between. Linux's journal shows no headphone connection
before the key was set. When it worked, the headphones had been paired just
minutes before, and they started the connection to Linux themselves.

The byte order and address aren't the problem. Captures show both systems
sending the key in the order the keychain has it, from the same address.
`Type=4` (P-192) is right in the pairing file, since the headphones don't
support Secure Connections.

To capture a connection:

- Linux: `sudo sh try-bluetooth-linkkey.sh KEY` sets the key and records to
  `/tmp/headphones.btsnoop`. The rejected 2026-12-28 connection is in
  `bluetooth-traces/`, its key no longer works.
- macOS: PacketLogger, in Apple's "Additional Tools for Xcode". It needs
  Apple's Bluetooth logging profile, otherwise the trace stays empty. Save
  as `.pklg`, the text export leaves out the key.
