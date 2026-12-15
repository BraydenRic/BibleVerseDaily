"""Hypnotic 16-chime polyrhythm symphony using real VSCO 2 CE glockenspiel + marimba samples.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Every ring k (0..15) has its own pitch along a radiant 3-octave D-major pentatonic / add9 chord
(outer rings = warm resonant marimba bass, inner rings = sparkling crystal glockenspiel).
At 50% (7.0s) all even/odd rings chime in a perfect alternating chord; at 100% (14.0s / 0.0s)
all 16 strike in one breathtaking unison chord wrapped seamlessly around the loop!
"""
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
d = np.load(sys.argv[1])
out = sys.argv[2]
FPS = int(d["fps"])
FR = len(d["pos"])
DUR = FR / FPS
L = int(round(DUR * SR))
TAIL = 5 * SR
mix, wet = np.zeros((L + TAIL, 2)), np.zeros((L + TAIL, 2))
rng = np.random.default_rng(160)
S = Path.home() / "samples/vsco2ce"


def load(name):
    y, _ = librosa.load(S / name, sr=SR, mono=True)
    on = int(np.argmax(np.abs(y) > 0.02 * np.abs(y).max()))
    y = y[max(0, on - 24):]
    return y / np.abs(y).max()


GL = {79: load("glock_medium_G4.wav"), 84: load("glock_medium_C5.wav"), 91: load("glock_medium_G5.wav"),
      96: load("glock_medium_C6.wav"), 103: load("glock_medium_G6.wav")}
MA = {59: load("Marimba_hit_Outrigger_B2_loud_01.wav"), 72: load("Marimba_hit_Outrigger_C4_loud_01.wav"),
      79: load("Marimba_hit_Outrigger_G4_loud_01.wav"), 48: load("Marimba_hit_Outrigger_C2_loud_01.wav")}
cache = {}


def note(bank, midi, secs):
    key = (id(bank), int(midi), round(secs, 2))
    if key not in cache:
        root = min(bank, key=lambda k: abs(k - midi))
        y = bank[root]
        ratio = 2 ** ((midi - root) / 12)
        n = int(min(len(y) / ratio - 2, secs * SR))
        idx = np.arange(n) * ratio
        z = np.interp(idx, np.arange(len(y)), y)
        z *= np.exp(-3.0 * np.arange(n) / (secs * SR))
        k = min(n, 480)
        z[-k:] *= np.linspace(1, 0, k)
        cache[key] = z
    return cache[key]


def put(y, t, gain, pan=0.0, send=0.42):
    i = int(round(t * SR)) % L
    y = y[: len(mix) - i]
    g = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * gain * 1.2
    s = y[:, None] * g
    mix[i:i + len(y)] += s
    wet[i:i + len(y)] += s * send


# 16 luminous pitches (outer k=15 -> lowest D3 warm marimba, inner k=0 -> highest A6 crystal glock!)
# D major pentatonic across 3+ octaves: EVERY combination sounds heavenly!
NOTES_LOW_TO_HIGH = [50, 54, 57, 59, 62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86, 90]
NOTES_BY_K = list(reversed(NOTES_LOW_TO_HIGH))   # k=0 inner=highest (90), k=15 outer=lowest (50)

hits = d["hits"]
tt = hits[:, 0]
for (t, rk, side) in hits:
    t, k, side = float(t), int(rk), int(side)
    # Count simultaneous hits within 40ms so the 100% unison chord sounds grand without clipping!
    dens = int(np.searchsorted(tt, t + 0.04) - np.searchsorted(tt, t - 0.04))
    scale = 1.0 / (1.0 + 0.14 * max(0, dens - 1))
    midi = NOTES_BY_K[k]
    pan = float(side * (0.20 + 0.55 * (k / 15.0)))
    if k >= 9:
        # Outer rings: lush warm marimba + subtle glock shimmer
        put(note(MA, midi, 0.95), t, 0.34 * scale, pan, send=0.35)
        put(note(GL, midi + 24, 0.70), t, 0.14 * scale, pan, send=0.45)
    else:
        # Inner rings: crisp crystal glockenspiel + warm undertone
        put(note(GL, min(midi + 12, 108), 0.85), t, 0.28 * scale, pan, send=0.45)
        put(note(MA, midi - 12, 0.65), t, 0.16 * scale, pan * 0.6, send=0.28)

# Subtle warm sub-thump on the 100% unison alignment (SYNC_T) and 50% split!
SYNC_T = float(d["sync_t"]) if "sync_t" in d else 0.0
for (tu, amp) in ((SYNC_T, 0.65), ((SYNC_T - DUR / 2.0) % DUR, 0.32)):
    nth = int(0.45 * SR); ts = np.arange(nth) / SR
    th = np.sin(2 * np.pi * np.cumsum(54 + 65 * np.exp(-ts * 22)) / SR) * np.exp(-ts * 7.5)
    put(th, tu, amp, 0.0, send=0.20)

# Seamless shimmering ambient drone pad (D major 9, swells right into SYNC_T!)
pt = np.arange(L) / SR
breathe = 0.78 + 0.22 * np.cos(2 * np.pi * (pt - SYNC_T) / DUR)
for j, m in enumerate([50, 57, 62, 66, 69]):
    f = 440.0 * 2 ** ((m - 69) / 12)
    ph = 2 * np.pi * f * pt
    v = (np.sin(ph) + 0.22 * np.sin(ph * 2.0 + j)) * breathe * 0.028
    pan = -0.35 + 0.7 * j / 4
    mix[:L, 0] += v * np.cos((pan + 1) * np.pi / 4)
    mix[:L, 1] += v * np.sin((pan + 1) * np.pi / 4)

# Circular hall reverb + circular HPF + gentle limiter (100% seamless loop!)
ir_t = np.arange(int(2.4 * SR)) / SR
y = mix[:L].copy()
y[: min(L, TAIL)] += mix[L: L + min(L, TAIL)]
w_loop = wet[:L].copy()
w_loop[: min(L, TAIL)] += wet[L: L + min(L, TAIL)]
for c in range(2):
    ir = rng.normal(size=len(ir_t)) * np.exp(-ir_t * 2.9)
    ir = sosfilt(butter(2, 6400, "low", fs=SR, output="sos"), ir)
    ir /= np.sqrt((ir ** 2).sum())
    y[:, c] += 0.36 * fftconvolve(np.r_[w_loop[:, c], w_loop[:, c]], ir)[L: 2 * L]
hp = butter(2, 30, "high", fs=SR, output="sos")
for c in range(2):
    y[:, c] = sosfilt(hp, np.r_[y[:, c], y[:, c]])[L:]
y = np.tanh(y * 1.15) / np.tanh(1.15)
y *= 0.76 / (np.abs(y).max() + 1e-9)
sf.write(out, y, SR, subtype="PCM_24")
print(f"wrote {out}: {DUR:.2f}s peak={np.abs(y).max():.3f} rms_db={20*np.log10(np.sqrt((y**2).mean())):.1f}")
