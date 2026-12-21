# Touchpad fling scrolling in VS Code

In Linux, the VS Code editor stops scrolling the moment your fingers leave
the touchpad. Web pages that use the browser's own scrolling coast on
(fling) instead, and so does the VS Code editor in macOS.

Reported to Chromium, which VS Code is built on, as
https://issues.chromium.org/issues/599361211. Fixing it there would give VS
Code fling with no VS Code changes.

## Why it happens

In Linux, Chromium generates the fling itself, and it drops it for pages
that scroll in JavaScript, which the VS Code editor does:

- `FlingController::ProcessGestureFlingStart` in
  `components/input/fling_controller.cc`: "Don't start a touchpad gesture
  fling if the previous scroll events were consumed", that is, if the page
  called `preventDefault()` on the last wheel event.
- `RenderWidgetHostViewInput::StopFlingingIfNecessary` in
  `components/input/render_widget_host_view_input.cc` stops a fling as soon
  as one of its steps doesn't scroll anything native. So leaving out
  `preventDefault()` doesn't help either.

## Test page

`fling-test.html` has three panels. Fling with two fingers over each one and
see whether it keeps moving after your fingers lift. Each panel counts the
wheel events it gets, and the bottom line shows the browser version.

- A: scrolls in JavaScript and calls `preventDefault()`, like VS Code.
- B: scrolls in JavaScript without `preventDefault()`.
- C: native browser scrolling, for comparison.

Results in Chromium 159 (snap), GNOME on Wayland, 2026-12-21:

| Panel | Fling | Last burst of wheel events |
|---|---|---|
| A | No | 5 events over 75 ms |
| B | No | 11 events over 87 ms (not cancelable) |
| C | Yes | 119 events over 1913 ms (not cancelable) |

## In macOS

Results in Google Chrome 159.0.8154.58, macOS 26.7.3, MacBookPro16,1
built-in touchpad, 2026-12-21:

| Panel | Fling | Last burst of wheel events |
|---|---|---|
| A | Yes | 76 events over 1254 ms (all cancelable) |
| B | Yes | 71 events over 1187 ms (not cancelable) |
| C | Yes | 65 events over 1111 ms (not cancelable) |

So in macOS, Chromium keeps sending wheel events after the fingers lift even
to pages that scroll in JavaScript and call `preventDefault()`. That's the
platform difference the Chromium report is about.

VS Code in macOS coasts too, both in the editor and in the file tree.

## Next

Wait for Chromium's triage of the issue. Plan and notes in
`~/src/chromium/.johans-notes/`.
