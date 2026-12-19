# Constant threshold and longer averaging, on two sensors

Answers carlosg's review of
[gsd !501](https://gitlab.gnome.org/GNOME/gnome-settings-daemon/-/merge_requests/501):
would a constant threshold work, would a smaller one do, and would averaging
over a longer past let the threshold go lower?

## Results

| Variant | MacBook: changes in steady light | MacBook: median lag | XPS: changes per 5 min |
|---|---|---|---|
| main | 31 | 4 s | 69 |
| threshold 0.01 | 25 | 4 s | 69 |
| threshold 0.02 | 9 | 5 s | 41 |
| threshold 0.03 | 5 | 3 s | 27 |
| threshold 0.05 | 5 | 3 s | 12 |
| average time constant 10 s, no threshold | 9 | 14 s | 14 |
| time constant 5 s, readings held + timer, threshold 0.03 | 3 | 5 s | 13 |
| time constant 10 s, readings held + timer, threshold 0.02 | 3 | 10 s | 10 |

Thresholds are on gsd's 0–1 target scale. Main averages with a time
constant of 1.6 s.

## MacBook Pro 2019

The walk from [dead-zone.md](dead-zone.md), replayed, same measures:

- Changes: backlight steps of at least 0.5 percentage points and 5% while
  standing still, 389 s in total.
- Lag: how much later than the sensor the backlight gets 90% of the way
  after a move.

This sensor only reports changes: in light, readings come a median 0.8 s
apart, but up to 36 s. gsd's average weights a new reading by the time since
the previous one, so a reading after a long gap gets almost all the weight.
That's why a longer time constant does little here unless each reading is
held until the next, which needs a timer for when the sensor goes quiet.

## Dell XPS 13 9320

From kramer650's logs in
[gnome-shell#9488](https://gitlab.gnome.org/GNOME/gnome-shell/-/issues/9488#note_2964331),
`dec-2026-12-03-poll.csv` (1 Hz lux and raw backlight).

In the dim room the sensor sees the screen's own light: lux goes from about
1.4 at the minimum backlight to about 2.0 at raw 35000–40000 (fit: 0.18 lux
per 10000 raw). So each variant changes what the sensor reads, and the log
can't be replayed as is. Instead a closed-loop model:

- Room light: the lux samples taken while the backlight was pinned at its
  minimum, 66 s, looped.
- Sensor: room light plus the screen's share, rounded to the sensor's
  0.03 lux steps, read every 0.8 s.
- gsd normalized at 1.764 lux, as after the user's last key press; slider
  at 0; the shell's 50.1 formula.
- Changes: backlight steps of at least 0.5 percentage points.

With main, the model swings the backlight between 4% and 22%. In the real
log, over a similar stretch, it swung between 13% and 26%.

## Reproduce

Download `dec-2026-12-03-poll.csv` from the issue comment above, then in
this directory:

    python3 threshold-and-averaging.py path/to/dec-2026-12-03-poll.csv
