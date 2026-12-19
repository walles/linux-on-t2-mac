#!/usr/bin/env python3
"""Compare gsd auto-brightness variants on two sensors: smaller constant
thresholds, and longer averaging. See threshold-and-averaging.md.

Usage: threshold-and-averaging.py XPS_POLL_CSV

XPS_POLL_CSV is dec-2026-12-03-poll.csv from
https://gitlab.gnome.org/GNOME/gnome-shell/-/issues/9488#note_2964331
Run from this directory.
"""

import csv
import math
import sys

import calibration
import simulate as sim


class Filter:
    """gsd's target filter, followed by a constant threshold.

    kind "stock": gsd's average; a new reading gets weight
    1 / (1 + tau / time since the previous reading).
    kind "held": each reading holds until the next (a time-weighted
    average), plus a timer every `timer` s while the average still has to
    cross the threshold.

    Only send when the target moved more than `threshold` percentage points
    from the last value sent."""

    def __init__(self, kind, tau, threshold=None, timer=1.0):
        self.kind, self.tau, self.threshold, self.timer = kind, tau, threshold, timer
        self.acc = self.held = self.last = self.sent = None

    def start(self, t, value):
        self.acc = self.held = self.sent = value
        self.last = t

    def big(self, v):
        return self.threshold is None or abs(v - self.sent) > self.threshold

    def at(self, t):
        return self.held + (self.acc - self.held) * math.exp(-(t - self.last) / self.tau)

    def reading(self, t, b):
        """Returns the target to send, or None."""
        if self.kind == "stock":
            a = 1 / (1 + self.tau / (t - self.last))
            self.acc = a * b + (1 - a) * self.acc
        else:
            self.acc = self.at(t)
            self.held = b
        self.last = t
        if self.big(self.acc):
            self.sent = self.acc
            return self.acc
        return None

    def tick(self, t):
        v = self.at(t)
        if self.big(v):
            self.sent = v
            return v
        return None

    def wants_timer(self):
        return self.kind == "held" and self.big(self.held)


def walk(f, readings, anchor=6.0):
    """Replays the MacBook walk; returns the shell's backlight writes."""
    slider = sim.slider_for(anchor)
    r = sim.Result("")
    norm = None
    pending = None
    for t, lux in readings:
        if lux <= 0:
            continue
        while pending is not None and pending < t:
            v = f.tick(pending)
            if v is not None:
                r.emit(pending, sim.shell_backlight(v, slider))
            pending = pending + f.timer if f.wants_timer() else None
        if norm is None:
            norm = lux * sim.NORMALIZE_CONSTANT
            f.start(t, 100 / sim.NORMALIZE_CONSTANT)
            r.emit(t, sim.shell_backlight(f.sent, slider))
            continue
        v = f.reading(t, min(max(lux * 100 / norm, 0), 100))
        if v is not None:
            r.emit(t, sim.shell_backlight(v, slider))
        pending = t + f.timer if f.wants_timer() else None
    return r


def walk_metrics(r, readings, notes, t0):
    """Changes while standing still, and the median lag after moves, as in
    simulate.evaluate()."""
    good = [max(t - t0, 0.0) for t, _, n in notes if "looks good" in n]
    moving = [t - t0 for t, _, n in notes if n.startswith("moving")]
    end = readings[-1][0]
    stays = 0
    for t in good:
        nxt = min([m for m in moving if m > t], default=end)
        stays += sim.changes_between(r.out, t, nxt, r.at(t))
    lags = []
    for m in moving:
        g = min([x for x in good if x > m], default=None)
        if g is None:
            continue
        nm = min([x for x in moving if x > g], default=end)
        lag = sim.reaction_lag(r, readings, m, nm)
        if lag is not None:
            lags.append(lag)
    lags.sort()
    return stays, lags[len(lags) // 2]


# XPS 13 closed-loop model. In the dim room the sensor sees the screen: lux
# rises by about 0.18 per 10000 raw backlight units (least-squares fit on
# the dim samples in the poll log). Room light is the lux samples taken
# while the backlight was pinned at its minimum, looped.
XPS_K = 0.182e-4      # lux per raw backlight unit
XPS_STEP = 0.0299     # the sensor's step in lux
XPS_MIN, XPS_MAX = 960, 96000
XPS_PERIOD = 0.8      # s between readings
XPS_NORM_LUX = 1.764  # lux at the last key press before the steady stretch


def xps_room(path):
    rows = list(csv.DictReader(open(path)))
    return [float(r["lux"]) for r in rows
            if ("22:48:41" <= r["time"] <= "22:49:52"
                or "22:50:28" <= r["time"] <= "22:50:43")
            and int(r["backlight_actual"]) == XPS_MIN and float(r["lux"]) > 0]


def xps(f, room, cycles=6):
    """Backlight changes of >= 0.5 percentage points per 5 minutes, skipping
    the first pass through the room light while the loop settles."""
    norm = XPS_NORM_LUX * sim.NORMALIZE_CONSTANT
    f.start(0.0, 100 / sim.NORMALIZE_CONSTANT)
    raw = XPS_MIN
    t = 0.0
    pcts = []
    substeps = 4
    for i, r in enumerate(room * cycles):
        for k in range(substeps):
            t += XPS_PERIOD / substeps
            if k == substeps - 1:
                lux = round((r + XPS_K * (raw - XPS_MIN)) / XPS_STEP) * XPS_STEP
                f.reading(t, min(max(lux * 100 / norm, 0), 100))
            elif f.wants_timer() and abs(t / f.timer - round(t / f.timer)) < 1e-6:
                f.tick(t)
            pct = min(max(f.sent - 50, 0), 100)  # slider at 0
            raw = XPS_MIN + (XPS_MAX - XPS_MIN) * pct / 100
        if i >= len(room):
            pcts.append(pct)
    changes = sum(1 for a, b in zip(pcts, pcts[1:]) if abs(b - a) >= 0.5)
    return changes * 300 / (len(pcts) * XPS_PERIOD)


VARIANTS = [
    ("main", dict(kind="stock", tau=sim.STOCK_TAU_S)),
    ("threshold 0.01", dict(kind="stock", tau=sim.STOCK_TAU_S, threshold=1)),
    ("threshold 0.02", dict(kind="stock", tau=sim.STOCK_TAU_S, threshold=2)),
    ("threshold 0.03", dict(kind="stock", tau=sim.STOCK_TAU_S, threshold=3)),
    ("threshold 0.05", dict(kind="stock", tau=sim.STOCK_TAU_S, threshold=5)),
    ("tau 10 s, no threshold", dict(kind="stock", tau=10.0)),
    ("tau 5 s, held + timer, 0.03", dict(kind="held", tau=5.0, threshold=3)),
    ("tau 10 s, held + timer, 0.02", dict(kind="held", tau=10.0, threshold=2)),
]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    raw = sim.read_recording("walk.csv")
    t0 = raw[0][0]
    readings = [(t - t0, lux) for t, lux in raw]
    notes = sim.read_notes("walk-notes.csv")
    room = xps_room(sys.argv[1])

    print(f"{'variant':30} {'MacBook changes':>15} {'lag':>5} {'XPS /5 min':>10}")
    for name, kw in VARIANTS:
        stays, lag = walk_metrics(walk(Filter(**kw), readings), readings, notes, t0)
        print(f"{name:30} {stays:15} {lag:4.0f}s {xps(Filter(**kw), room):10.0f}")

    # The sensor only reports changes; skip the gaps in darkness (0 lux)
    gaps = sorted(b[0] - a[0] for a, b in zip(raw, raw[1:]) if a[1] > 0)
    print(f"\nMacBook, time between readings in light: median"
          f" {gaps[len(gaps) // 2]:.1f} s, max {gaps[-1]:.0f} s")


if __name__ == "__main__":
    main()
