"""Sound for 10 escaping rings: real VSCO 2 CE glockenspiel + marimba + crystalline shatter chords.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Every bounce climbs a bright Lydian/major-9th chime scale; every ring escape unleashes a sparkling
harmonic shatter chord + sub-thump + sweeping shimmer; final ring 10 triggers a euphoric triumph
cascade and soft re-bloom swell wrapped seamlessly around the loop.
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
rng = np.random.default_rng(19)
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
        z *= np.exp(-2.8 * np.arange(n) / (secs * SR))
        k = min(n, 480)
        z[-k:] *= np.linspace(1, 0, k)
        cache[key] = z
    return cache[key]


def put(y, t, gain, pan=0.0, send=0.35):
    i = int(round(t * SR))
    if i < 0 or i >= len(mix):
        return
    y = y[: len(mix) - i]
    g = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * gain * 1.2
    s = y[:, None] * g
    mix[i:i + len(y)] += s
    wet[i:i + len(y)] += s * send


# Uplifting D-major / Lydian chord progression across rings 0..9 (climbs in pitch & excitement!)
CHORDS = [
    [62, 69, 74, 78, 81],   # 0: Dmaj
    [64, 71, 76, 78, 83],   # 1: Em9
    [66, 73, 76, 81, 85],   # 2: F#m7
    [67, 74, 78, 81, 86],   # 3: Gmaj9
    [69, 76, 81, 85, 88],   # 4: A6/9
    [71, 78, 83, 86, 90],   # 5: Bm9
    [67, 74, 79, 83, 86],   # 6: Gmaj
    [69, 76, 81, 85, 93],   # 7: A13
    [71, 78, 85, 86, 93],   # 8: Bm9 high
    [74, 81, 86, 90, 93, 98],  # 9: Dmaj9 triumphant apex!
]

# 1. Bounce notes inside each ring
hits = d["hits"]
ring_hit_idx = np.zeros(10, int)
for (t, rk, vn, hx, hy) in hits:
    k = int(rk)
    ch = CHORDS[min(k, 9)]
    idx = ring_hit_idx[k]
    ring_hit_idx[k] += 1
    midi = ch[idx % len(ch)] + (12 if idx >= len(ch) else 0)
    midi = min(midi, 106)
    g = float(np.clip(0.28 + 0.08 * vn, 0.25, 0.58))
    pan = float(np.clip(hx * 0.65, -0.7, 0.7))
    put(note(GL, midi, 0.85), float(t), g, pan, send=0.35)
    put(note(MA, midi - 12, 0.55), float(t), g * 0.42, pan * 0.6, send=0.22)

# 2. Ring break shatter chords + crystalline glass shimmer + sub-thump
breaks = d["break_t"]
for k, tb in enumerate(breaks):
    tb = float(tb)
    ch = CHORDS[k]
    is_final = (k == len(breaks) - 1)
    # Lush ascending arpeggio chord
    for j, m in enumerate(ch):
        delay = j * (0.028 if is_final else 0.018)
        pan = -0.55 + 1.1 * j / max(1, len(ch) - 1)
        put(note(GL, min(m + 12, 108), 1.6 if is_final else 1.05), tb + delay, 0.42 if is_final else 0.26, pan, send=0.52)
        if j < 2:
            put(note(MA, m - 12, 1.1 if is_final else 0.75), tb + delay, 0.48 if is_final else 0.30, pan * 0.4, send=0.30)
    # Crisp sub-bass impact thump
    nth = int(0.32 * SR)
    tt = np.arange(nth) / SR
    f0 = 72 + 12 * (k / 9)
    thump = np.sin(2 * np.pi * np.cumsum(f0 * 0.55 + f0 * np.exp(-tt * 28)) / SR) * np.exp(-tt * 14)
    put(thump, tb, 0.65 if is_final else 0.36, 0.0, send=0.12)
    # Crystalline shard sparkle burst (micro-chimes + high filtered noise)
    n_sp = 16 if is_final else 7
    for q in range(n_sp):
        m = int(rng.choice(ch)) + int(rng.choice([12, 24]))
        m = min(m, 108)
        dt_q = rng.uniform(0.01, 0.35 if is_final else 0.18)
        put(note(GL, m, 0.32), tb + dt_q, (0.11 if is_final else 0.07) * (1 - dt_q * 1.4), rng.uniform(-0.85, 0.85), send=0.6)
    nsh = int((0.55 if is_final else 0.28) * SR)
    ts = np.arange(nsh) / SR
    shimmer = sosfilt(butter(2, [3500, 11000], "band", fs=SR, output="sos"), rng.normal(size=nsh))
    shimmer *= np.exp(-ts * (6.5 if is_final else 13.0)) * np.clip(ts / 0.008, 0, 1)
    put(shimmer / (np.abs(shimmer).max() + 1e-6), tb, 0.22 if is_final else 0.12, 0.0, send=0.5)

# 3. Warm rising ambient pad that swells cleanly with broken rings and resolves smoothly
pad_t = np.arange(L) / SR
pad = np.zeros((L, 2))
t_esc = float(d["t_esc"])
env_pad = np.clip(pad_t / 3.0, 0, 1) * np.clip((DUR - pad_t) / 0.8, 0, 1)
# Swells as rings break
prog = np.clip(pad_t / max(t_esc, 1.0), 0, 1)
env_pad *= 0.22 + 0.78 * (prog ** 1.3)
for idx_f, midi in enumerate([50, 57, 62, 66, 69]):   # warm D major 9 pad
    f = 440.0 * 2 ** ((midi - 69) / 12)
    ph = 2 * np.pi * f * pad_t
    v = (np.sin(ph) + 0.28 * np.sin(ph * 2.001 + idx_f) + 0.12 * np.sin(ph * 1.003)) * env_pad
    pan = -0.35 + 0.7 * idx_f / 4
    pad[:, 0] += v * np.cos((pan + 1) * np.pi / 4) * 0.032
    pad[:, 1] += v * np.sin((pan + 1) * np.pi / 4) * 0.032
mix[:L] += pad

# 4. Soft re-bloom shimmer chime leading back to frame 0
t_bloom = DUR - 0.85
for j, m in enumerate([74, 78, 81, 86]):
    put(note(GL, m, 0.75), t_bloom + j * 0.14, 0.15, -0.4 + 0.26 * j, send=0.55)

# 5. Seamless stereo hall reverb + circular wrap + high-pass + gentle limiter
ir_t = np.arange(int(2.2 * SR)) / SR
y = mix[:L].copy()
y[: min(L, TAIL)] += mix[L: L + min(L, TAIL)]
w_loop = wet[:L].copy()
w_loop[: min(L, TAIL)] += wet[L: L + min(L, TAIL)]
for c in range(2):
    ir = rng.normal(size=len(ir_t)) * np.exp(-ir_t * 3.1)
    ir = sosfilt(butter(2, 6000, "low", fs=SR, output="sos"), ir)
    ir /= np.sqrt((ir ** 2).sum())
    rv = fftconvolve(np.r_[w_loop[:, c], w_loop[:, c]], ir)[L: 2 * L]
    y[:, c] += 0.34 * rv
hp = butter(2, 30, "high", fs=SR, output="sos")
for c in range(2):
    y[:, c] = sosfilt(hp, np.r_[y[:, c], y[:, c]])[L:]
y = np.tanh(y * 1.15) / np.tanh(1.15)
y *= 0.78 / (np.abs(y).max() + 1e-9)
sf.write(out, y, SR, subtype="PCM_24")
print(f"wrote {out}: {DUR:.2f}s peak={np.abs(y).max():.3f} rms_db={20*np.log10(np.sqrt((y**2).mean())):.1f}")
