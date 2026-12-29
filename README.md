# Outages for Linux on Johan's macBook

## Setting up a fresh install

After installing Ubuntu following https://wiki.t2linux.org/, switch to the
T2 kernel and reboot into it:

```
sudo ./switch-to-t2-kernel.sh
```

Then run these from this directory and reboot:

```
sudo ./setup-system.sh
./setup-desktop.sh
```

`switch-to-t2-kernel.sh` keeps the Ubuntu kernel as a fallback in the GRUB
menu. `setup-system.sh` installs the apps and the system fixes from `files/`, and
rebuilds GRUB and the initramfs. `setup-desktop.sh` sets up the keyboard,
GNOME settings, Ghostty and VS Code for the logged in user. Both are safe to
run again.

Left for doing by hand:

- Sign in to Firefox Sync, it brings back "Open previous windows and tabs",
  see `firefox-session.md`.
- Blender's HIP device, see `blender-gpu.md`.
- To skip typing the disk password at boot, put it in
  `/etc/cryptsetup-keys.d/cryptroot.key` before running `setup-system.sh`:
  `printf %s PASSWORD | sudo install -D -m600 /dev/stdin /etc/cryptsetup-keys.d/cryptroot.key`.
  No trailing newline, or it won't match. `cryptroot` is the LUKS volume
  name from `rd.luks.name=...=cryptroot` on the kernel command line, if that
  differs, the key file and `91-cryptroot-key.conf` need the other name.

## TODO

Sorted in priority order. Once something works, move to DONE.

- Firefox loses its session on shutdown and brings up the restore page on
  the next boot. SIGTERM kills it without saving, a Firefox bug, sent as
  https://bugzilla.mozilla.org/show_bug.cgi?id=2086801. See
  `firefox-session.md`.
- Before using this machine for work: replace the dummy LUKS password, which
  is in the unencrypted initramfs, with a real one, and use GDM autologin so
  the disk password is the only one to type. See `disk-encryption.md`.
- Suspend to RAM with the Radeon off. Now it only works with the Radeon on,
  which costs about 15 W extra while awake. See `suspend-notes.md`.
  deqrocks has dGPU power management working on 16,x, unreleased so far:
  https://github.com/open-acpica/acpica/pull/1236#issuecomment-5927183157
- Proper quick wakeup: https://github.com/open-acpica/acpica/pull/1236
- After wakeup or power on, connect to the strongest known wifi, not just
  the one we were connected to last. Sometimes I close the lid and go to
  another room, where I should use some other wifi.
- Check whether the t2linux wiki's "Suspend workaround" section still
  applies, now that the screen comes back after suspending with it on since
  the T2 kernel 7.3.1-2. See `black-screen-after-resume.md`.
- Doing `git commit` brings up a notification saying VSCode is ready, and VSCode
  shows up behind some other windows. Can we make the window move to the front
  in this case? Some discussion here:
  https://github.com/ghostty-org/ghostty/discussions/5812#discussioncomment-18709875
  Also, Claude had some suggestion about a EDITOR wrapper for this specific case.
- Clicking a `file:///path#6` link, from riff for example, opens VSCode at
  the top of the file instead of on line 6. It works in iTerm2 on macOS,
  which turns `#6` into `code --goto`. Ghostty on Linux hands the link to
  `xdg-open`, and GLib drops the `#6`. Research and plan in
  `~/src/ghostty/.johans-notes/`.
- Better automatic screen brightness: fix GNOME's smoothing upstream, and
  maybe a power-law mapping. See "Improving it" in `auto-brightness.md`.
- The screen comes back very bright after GNOME blanks it. The gmux
  brightness register is reset to 80% while the screen is off, and the
  kernel doesn't notice. See `bright-screen-after-blank.md`.
- After logging out and back in, GTK apps like Ghostty can take about 100 s
  to show a window. Seen 2026-12-07. At logout, GNOME restarts the session
  D-Bus, but Firefox, while shutting down, started `xdg-desktop-portal`
  again. systemd then refused to stop D-Bus ("Transaction for
  dbus.service/stop is destructive"). The new session inherited a portal
  stuck in "starting", and GTK waited 25 s per portal interface until
  systemd gave up on it. Workaround: `systemctl --user restart
  xdg-desktop-portal`, or reboot instead of logging out.
- Hide the mouse pointer while typing, in all apps, as a GNOME setting.
  Waiting upstream in https://gitlab.gnome.org/GNOME/mutter/-/merge_requests/3033
  since 2023. Ghostty can do it alone with `mouse-hide-while-typing = true`.
  Research and plan in `~/src/mutter/.johans-notes/`.
- Go back to Ubuntu's Ghostty deb once `apt-cache policy ghostty` shows 1.4
  or later: `sudo snap remove ghostty && sudo apt install ghostty`, and
  switch `setup-system.sh` back to the deb. The snap is there because
  Ghostty 1.3 doesn't withdraw its notifications when you focus the
  terminal, fixed in 1.4 by https://github.com/ghostty-org/ghostty/pull/14108.
- Make Ubuntu's encrypted "Install alongside" growable, so Linux can take
  over space macOS gives up later without a second LUKS volume. That's why
  this machine has LVM under LUKS. Research and plan in
  `~/src/subiquity/.johans-notes/`.
- Smooth screen zoom with modifier + scroll, like Ctrl+scroll on macOS.
  GNOME's Zoom (the magnifier) only has keyboard shortcuts today. Being built
  in https://gitlab.gnome.org/GNOME/gnome-shell/-/merge_requests/4353
  (`Super+Shift+scroll`), with a competing draft in
  https://gitlab.gnome.org/GNOME/gnome-shell/-/merge_requests/4460. Until
  then, the Deperto extension does `Super+scroll`:
  https://github.com/orsso/deperto. Plan in
  `~/src/gnome-shell/.johans-notes/`.
- Touchpad fling scrolling in the VS Code editor. Chromium drops the fling
  in Linux for pages that scroll in JavaScript, like the editor. macOS
  doesn't, tested. Reported as
  https://issues.chromium.org/issues/599361211. See `fling-scrolling.md`.
- sysprof captures miss many function names. In a 2026-12-07 capture of
  gnome-shell, about half the user-space samples had no innermost function: in
  libmozjs, libgallium (Mesa), libc and libmutter. sysprof cached "not found"
  for all four in `~/.cache/debuginfod_client/<build-id>/debuginfo` (zero-byte
  files). Yet debuginfod.ubuntu.com serves libmutter's symbols when asked with
  curl, and libc's are installed locally (`libc6-dbg`, in
  `/usr/lib/debug/.build-id/`), so the problem is sysprof's lookup, not
  missing symbols. The server did answer 404 for libc's build ID, which is odd
  too. Part of it is fixed: fish doesn't read Ubuntu's
  `/etc/profile.d/debuginfod.sh` (Debian drops elfutils' `debuginfod.fish`:
  https://bugs.launchpad.net/ubuntu/+source/elfutils/+bug/2191158), so
  `DEBUGINFOD_URLS` was unset, now set in
  `~/.config/fish/conf.d/debuginfod.fish` (installed by `setup-desktop.sh`);
  that took unresolved samples from two thirds to half. Apps started from the
  dock still don't get it. Details in
  `~/src/gnome-shell-extension-appindicator/.johans-notes/tools.md` ("sysprof
  capture for the Mutter issue").
- `unattended-upgrade` uses a full CPU core for minutes before installing
  anything when many upgrades are waiting: about 4 minutes with 130 upgrades
  (2026-12-11 and 2026-12-19), compared with 5 s for a handful. Each daily
  cycle pays this twice: in `apt-daily.service` (`--download-only`), and
  again in `apt-daily-upgrade.service`.
  `calculate_upgradable_pkgs()` calls `cache.get_changes()` once for each
  waiting upgrade, and that walks all of apt's ~200,000 packages in Python.
  `rewind_cache()` marks everything again whenever a package is held back.
  Reported upstream in
  https://github.com/mvo5/unattended-upgrades/issues/402, with a draft fix
  in https://github.com/mvo5/unattended-upgrades/pull/403. Plan in
  `~/src/unattended-upgrades/.johans-notes/`.
- Bluetooth headphones paired in macOS won't connect from Linux. Seen
  2026-12-20 with Nothing Ear (a): GNOME says
  `org.bluez.Error.Failed: br-connection-key-missing`, and bluetoothd logs
  `Hands-Free Voice gateway failed connect ... Connection refused (111)`.
  Both systems use the same Bluetooth adapter address, so pairing in macOS
  makes the headphones replace the link key Linux still has. Re-pairing in
  Linux fixes Linux and breaks macOS the same way. To keep both working,
  pair in one system and copy its link key into the other's Bluetooth
  settings. A fresh macOS key was rejected in Linux, and then in macOS too, so
  the headphones had forgotten it. Next: give Linux the key before it meets
  the headphones, steps in `bluetooth-dualboot.md`.

# DONE

- Blender Cycles renders on the Radeon with HIP, with denoising, using the
  Blender Foundation's snap and Ubuntu's HIP runtime. See `blender-gpu.md`.
- Plugging in the charger with the lid closed woke the machine, and it then
  stayed awake all night with the lid closed, getting warm. Now
  logind suspends again after any wake with the lid closed. See
  `wake-with-lid-closed.md`.
- Screen brightness kept changing on its own. GNOME's Automatic Screen
  Brightness was following a coarse, flapping light sensor. Turned it off.
  Notes in `auto-brightness.md`.
- Daily automatic upgrades. Ubuntu's `unattended-upgrades` skipped every run
  because the machine is always on battery. Now runs on battery when above
  30%, and retries when getting online. See `auto-upgrades.md`.
  - The battery is found by type, since the kernel picks its name.
- Make "Generating locales" faster by removing unused language packs. Notes in
  `locales.md`.
- Make both Cmd keys act as Ctrl, while keeping Cmd-Tab for switching apps and
  single / double tap of right Cmd for the overview / desktop picker. Setup in
  `keyboard-mappings.md`.
- Can we get the GNOME clock to show seconds?
- Suspend to RAM on lid close. And wake back up on lid open with everything
  working. Specifically, keyboard, trackpad, wifi, touch bar.
  - logind handles the lid, with
    `files/etc/systemd/logind.conf.d/lid-inhibit.conf` so that it waits for
    anything that blocks suspend, like apt installing. The screen comes back
    after suspending with it on, with the T2 kernel 7.3.1-2 or later. See
    `black-screen-after-resume.md`.
  - Suspend hangs with the Radeon powered off. logind doesn't check for
    that, so don't enable `amdgpu-off` without handling it.
- Wake up from suspend quickly. Takes about 5s.
  - Fixed by the Thunderbolt ACPI table override in `acpi/`, installed by
    `setup-system.sh`. See `suspend-notes.md`.
- GNOME thinks I have a mouse, not a trackpad. Can't two finger scroll or
  two-finger click for right click. GNOME settings say nothing about
  trackpads.
  - Works out of the box with the T2 kernel, where `hid-magicmouse` drives the
    trackpad. On the fallback Ubuntu kernel it's a plain mouse.
- Inserting my USB drive should make it accessible in Linux
  - Fixed by `files/etc/udev/rules.d/90-t2-usbc-hotplug.rules`: the USB-C
    xHCI controllers runtime-suspended and never woke on plug-in, since Apple
    firmware lacks the ACPI links for that. Now they're kept powered on.
- Get a terminal program that can do split panes. And can search in the
  infinite scrollback buffer of each tab / pane. No terminal multiplexer.
  - Ghostty (`snap install ghostty --classic`).
    `~/.config/ghostty/config.ghostty` sets `scrollback-limit = 1000000000`,
    1 GB per pane, allocated lazily. Truly
    unlimited scrollback isn't supported by Ghostty yet, maintainer comment:
    https://github.com/ghostty-org/ghostty/discussions/8593
- Install vscode, set as default editor
- Want to be able to close lid and open it again after a minute. Computer
  should be alive and healthy with keyboard, wifi and things working.
  Whatever is easiest, even if power consumption is still on lid-open levels.
- Hard code password "empty" in initrd somewhere so I don't have to type it
  at boot. If we at some point go for a real password, the hard coded password
  would have to go.
- Lower power consumption with lid open. Read something about graphics and
  things needing some parameter somewhere to fix battery usage.
- Redo ~/src/twin's has-arrow-keys-emulation detection based on that Windows
  Terminal person's suggestion. This should make PTYXIS work OOTB, and we need
  to regression test it against whatever else we have. Skip as much per-terminal
  logic as possible.
