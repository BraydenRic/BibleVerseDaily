"""Fit a song to an infinite-zoom loop so every level change lands on a beat.

    python neverplaces/tools/loopfit.py <song> [--levels 6] [--portal-scale 2.046] [--top 5]

Needs librosa (not in the repo requirements; on 2026-12-08 it was put in a
scratch venv: python3 -m venv --system-site-packages lv && lv/bin/pip install librosa).

The zoom moves at one constant speed. All outpainted levels are 3x zooms,
so each gets the same k beats. The first level (the green-portal one) is a
smaller zoom, so it gets j beats with j/k <= log(portal_scale)/log(3); the
renderer's "cover" factor shrinks that level's zoom to exactly 3^(j/k) so
the speed stays constant. Total loop = (levels-1)*k + j beats.

For every (k, j) whose per-level time is 1.6-3.2 s and whose loop fits in
the clip, it tries every beat as the loop start and scores how alike the 2 s
after the start and after the end are (log spectrogram cosine similarity),
so the music runs from the Reel's end straight back into its start. Prints
the best fits with the zoom.json values to use.
"""
from __future__ import annotations

import argparse
import math
import subprocess

import numpy as np


def load(path: str, sr: int = 22050) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def main() -> None:
    import librosa

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("song")
    ap.add_argument("--levels", type=int, default=6)
    ap.add_argument("--portal-scale", type=float, default=2.046, help="first level's zoom at cover 1")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--min-first", type=float, default=0.4,
                    help="first level's beats as a share of a level's (the opening frame is the hook; "
                         "1 beat of 6 flashed it past in 0.36 s)")
    args = ap.parse_args()

    sr, hop = 22050, 256
    y = load(args.song, sr)
    duration = len(y) / sr
    onset = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)
    tempo, beats = librosa.beat.beat_track(onset_envelope=onset, sr=sr, hop_length=hop, units="time")
    tempo = float(np.atleast_1d(tempo)[0])
    beats = np.asarray(beats)
    if len(beats) < 8:
        raise SystemExit("too few beats found")
    period = float(np.median(np.diff(beats)))
    strength = onset / (onset.max() + 1e-9)

    spec = np.log1p(np.abs(librosa.stft(y, n_fft=1024, hop_length=hop)) * 10).T
    spec /= np.linalg.norm(spec, axis=1, keepdims=True) + 1e-9
    fps = sr / hop
    window = int(2.0 * fps)
    rng = np.random.default_rng(0)
    pairs = rng.integers(0, len(spec) - window, size=(200, 2))
    baseline = float(np.mean([(spec[a:a + window] * spec[b:b + window]).sum(axis=1).mean() for a, b in pairs]))

    max_ratio = math.log(args.portal_scale) / math.log(3)
    fits = []
    for k in range(2, 17):
        if not 1.6 <= k * period <= 3.2:
            continue
        for j in range(1, k):
            if j / k > max_ratio:
                break
            if j / k < args.min_first:
                continue
            n = (args.levels - 1) * k + j
            loop = n * period
            for bi, start in enumerate(beats):
                if bi + n >= len(beats) or beats[bi + n] + 2.05 > duration:
                    break
                end = beats[bi + n]                          # the real beat n beats later
                a, b = int(start * fps), int(end * fps)
                sim = float((spec[a:a + window] * spec[b:b + window]).sum(axis=1).mean())
                hit = float(strength[min(a, len(strength) - 1)])
                fits.append((sim + 0.05 * hit, sim, k, j, n, start, end - start, hit))
    if not fits:
        raise SystemExit(f"no fit: beat {period:.3f} s, clip {duration:.1f} s")
    fits.sort(reverse=True)
    print(f"{args.song}: {duration:.1f} s, tempo {tempo:.1f} BPM (beat {period:.3f} s), "
          f"random-pair similarity {baseline:.3f}")
    shown = set()
    for score, sim, k, j, n, start, loop, hit in fits:
        if (k, j) in shown:
            continue
        shown.add((k, j))
        cover = args.portal_scale / 3 ** (j / k)
        print(f"  sim {sim:.3f} | {k} beats/level ({k * period:.2f} s), first level {j} | loop {n} beats = "
              f"{loop:.3f} s from {start:.3f} s (onset {hit:.2f}) -> \"cover\": {cover:.4f}, "
              f"\"seconds\": {loop:.4f}, \"song_start\": {start:.4f}")
        if len(shown) >= args.top:
            break


if __name__ == "__main__":
    main()
