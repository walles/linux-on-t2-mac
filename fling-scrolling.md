# Touchpad fling scrolling in VS Code

In Linux, the VS Code editor stops scrolling the moment your fingers leave
the touchpad. Web pages that use the browser's own scrolling coast on
(fling) instead, and so does the VS Code editor in macOS.

The plan is to report this to Chromium, which VS Code is built on: fixing
it there would give VS Code fling with no VS Code changes. Before reporting
it, we test whether macOS really behaves differently.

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

The steps used:

1. Open `fling-test.html` from this repo in Google Chrome: drag it onto a
   Chrome window, or `open -a "Google Chrome" fling-test.html`. Not Safari,
   the report is about Chromium.
2. Fling with two fingers over A, B and C, one at a time.
3. For each panel, write down whether it keeps moving after your fingers
   lift, and copy the three lines of numbers at its top.
4. Copy the version line at the bottom of the page.
5. Fling in the VS Code editor too, and write down whether it coasts.
6. Replace "Nobody has run this yet." above with a results table like the
   Linux one, commit and push. Then continue in Linux.

Expected: A and B coast in macOS, with their last burst running for more
than a second, like C did in Linux. If they don't, the platform difference
isn't there and the Chromium report needs rethinking.

## Next, in Linux

Draft the Chromium report: the platform difference, the test page as the
repro, and the two places in the code above. The Linux side has more
background in `~/src/vscode/.johans-notes/`, including the related VS Code
issues https://github.com/microsoft/vscode/issues/325859 and
https://github.com/microsoft/vscode/issues/351029.
