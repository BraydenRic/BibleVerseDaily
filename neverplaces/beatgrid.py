"""Find where a song's scene changes go: its deep-bass hits on a steady grid.

    python -m neverplaces.beatgrid neverplaces/sounds/<file>.m4a [--every BEATS]

How it works (the method behind never.places Reel 01, approved 2026-12-07):
1. Bass envelope: the song low-passed at 150 Hz, RMS in 5 ms steps.
2. Onset strength: how fast that envelope rises (positive slope).
3. Tempo: autocorrelation of the onset strength (60-200 BPM).
4. Grid: one cut every BEATS beats (default 8, what @pazgtmc does with
   Sleeping city). The phase is the one whose grid lands on the strongest
   bass rises overall.
5. Each grid point is then moved to the steepest bass rise within 80 ms, so
   cuts sit exactly on the hits, not on an idealized grid.

Prints every cut (s) with its strength, and the strongest early hit (the
natural place for the intro to end). Cutting on deep bass hits is the rule
both accounts use (The Endless Place's approved timing); cutting on
full-range onsets put a sped-up sound off.
"""
from __future__ import annotations

import argparse
import subprocess

import numpy as np
from scipy.signal import butter, sosfilt

SR = 22050
STEP = 0.005


def bass_onsets(path: str) -> tuple[np.ndarray, float]:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.float32).astype(float)
    low = sosfilt(butter(4, 150, "low", fs=SR, output="sos"), y)
    hop = int(STEP * SR)
    env = np.sqrt(np.convolve(low ** 2, np.ones(hop * 2) / (hop * 2), "same"))[::hop]
    rise = np.maximum(0, np.diff(env, prepend=env[0]))
    return rise / (rise.max() + 1e-12), len(y) / SR


def tempo(rise: np.ndarray) -> float:
    """Beat length in seconds from the onset autocorrelation."""
    x = rise - rise.mean()
    ac = np.correlate(x, x, "full")[len(x) - 1:]
    lags = np.arange(len(ac)) * STEP
    ok = (lags > 0.3) & (lags < 1.0)                      # 60..200 BPM
    return float(lags[ok][np.argmax(ac[ok])])


def grid(rise: np.ndarray, duration: float, beat: float, every: int) -> list[tuple[float, float]]:
    period = beat * every
    smooth = np.convolve(rise, np.ones(5) / 5, "same")
    best = None
    for phase in np.arange(0, period, STEP):
        idx = (np.arange(phase, duration, period) / STEP).astype(int)
        idx = idx[idx < len(smooth)]
        score = smooth[idx].sum()
        if best is None or score > best[0]:
            best = (score, phase)
    cuts = []
    for t in np.arange(best[1], duration, period):
        lo, hi = int((t - 0.08) / STEP), int((t + 0.08) / STEP)
        lo, hi = max(lo, 0), min(hi, len(rise))
        if hi <= lo:
            continue
        i = lo + int(np.argmax(rise[lo:hi]))
        cuts.append((round(i * STEP, 3), round(float(rise[lo:hi].max()), 3)))
    return cuts


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("song")
    ap.add_argument("--every", type=int, default=8, help="beats per scene (default 8)")
    ap.add_argument("--beat", type=float, help="override the detected beat length (s)")
    args = ap.parse_args()
    rise, duration = bass_onsets(args.song)
    beat = args.beat or tempo(rise)
    print(f"{args.song}: {duration:.2f} s, beat {beat:.3f} s ({60 / beat:.1f} BPM), "
          f"scene every {args.every} beats = {beat * args.every:.3f} s")
    cuts = grid(rise, duration, beat, args.every)
    for t, strength in cuts:
        print(f"  {t:7.3f}  {'#' * int(strength * 40)}")


if __name__ == "__main__":
    main()
