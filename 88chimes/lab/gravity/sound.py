"""Sound for gravity doubling every second (1x -> 1,024x): accelerating metallic chimes -> heavy hammer -> shatter!

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>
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
DUR = float(d["dur"])
T_BREAK = float(d["t_break"])
L = int(round(DUR * SR))
TAIL = 5 * SR
mix, wet = np.zeros((L + TAIL, 2)), np.zeros((L + TAIL, 2))
rng = np.random.default_rng(1024)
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


def put(y, t, gain, pan=0.0, send=0.35):
    i = int(round(t * SR))
    if i < 0 or i >= len(mix):
        return
    y = y[: len(mix) - i]
    g = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * gain * 1.2
    s = y[:, None] * g
    mix[i:i + len(y)] += s
    wet[i:i + len(y)] += s * send


# 1. Every bounce on the gold plate (escalates from pure bell ping -> rapid crushing metallic hammer!)
SCALE = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88, 90, 93, 95, 98]
hits_t = d["hits_t"][:-1]
for k, ht in enumerate(hits_t):
    ht = float(ht)
    u = ht / T_BREAK
    dens = int(np.searchsorted(hits_t, ht + 0.12) - np.searchsorted(hits_t, ht - 0.12))
    dcut = 1.0 / (1.0 + 0.16 * max(0, dens - 1))
    midi = SCALE[min(len(SCALE) - 1, int(u * (len(SCALE) - 2)) + (k % 2))]
    # Crisp chime + deepening kinetic anvil thud as G-force surges!
    put(note(GL, min(midi + 12, 108), 0.70 * (1 - 0.55 * u)), ht, (0.34 + 0.15 * u) * dcut, rng.uniform(-0.18, 0.18), send=0.38)
    put(note(MA, max(44, int(68 - 22 * u)), 0.55), ht, (0.30 + 0.35 * u) * dcut, 0.0, send=0.22)
    # Kinetic bass impact punch grows with gravity!
    nth = int(0.18 * SR); tt = np.arange(nth) / SR
    f0 = 95 - 45 * u
    th = np.sin(2 * np.pi * np.cumsum(f0 * 0.55 + f0 * np.exp(-tt * 32)) / SR) * np.exp(-tt * (20 - 6 * u))
    put(th, ht, (0.12 + 0.52 * (u ** 1.4)) * dcut, 0.0, send=0.14)

# 2. Subtle clean power-of-2 pulse at every integer second 1..9 (reinforces the doubling rhythm!)
for sec in range(1, 10):
    m = 50 + min(24, sec * 2)
    put(note(MA, m, 0.45), float(sec), 0.18, 0.0, send=0.30)

# 3. Massive 1,024x SHATTER BOOM + golden debris cascade at T_BREAK = 10.0s!
nb = int(0.90 * SR); tb = np.arange(nb) / SR
boom = np.sin(2 * np.pi * np.cumsum(38 + 150 * np.exp(-tb * 24)) / SR) * np.exp(-tb * 5.2)
put(boom, T_BREAK, 0.92, 0.0, send=0.25)
nsh = int(1.1 * SR); ts = np.arange(nsh) / SR
sh = sosfilt(butter(2, [2400, 12000], "band", fs=SR, output="sos"), rng.normal(size=nsh)) * np.exp(-ts * 4.2) * np.clip(ts / 0.004, 0, 1)
put(sh / (np.abs(sh).max() + 1e-6), T_BREAK, 0.34, 0.0, send=0.55)
# Tumbling gold shards (24 micro-chimes raining down across stereo field!)
for q in range(24):
    dt_q = rng.uniform(0.01, 0.95)
    m = int(rng.choice([74, 78, 81, 86, 90, 93, 98, 102]))
    put(note(GL, m, 0.48), T_BREAK + dt_q, 0.16 * (1 - dt_q * 0.7), rng.uniform(-0.85, 0.85), send=0.58)

# 4. Weightless re-forge shimmer leading gracefully back into 1x!
for j, m in enumerate([74, 78, 81, 86, 90]):
    put(note(GL, m, 0.85), T_BREAK + 1.55 + j * 0.16, 0.16, -0.45 + 0.22 * j, send=0.58)

# 5. Rising gravitational rumble + tension drone building from 4s -> 10s!
pt = np.arange(L) / SR
u_r = np.clip((pt - 3.5) / (T_BREAK - 3.5), 0, 1) * (pt < T_BREAK + 0.05)
f_dr = 55.0 * (1.0 + 1.35 * (u_r ** 1.8))
dr = (np.sin(2 * np.pi * np.cumsum(f_dr) / SR) + 0.4 * np.sin(2 * np.pi * np.cumsum(f_dr * 1.5) / SR)) * (u_r ** 1.5) * 0.16
mix[:L, 0] += dr; mix[:L, 1] += dr

# Seamless circular reverb + HPF + soft saturation
ir_t = np.arange(int(2.2 * SR)) / SR
y = mix[:L].copy()
y[: min(L, TAIL)] += mix[L: L + min(L, TAIL)]
w_loop = wet[:L].copy()
w_loop[: min(L, TAIL)] += wet[L: L + min(L, TAIL)]
for c in range(2):
    ir = rng.normal(size=len(ir_t)) * np.exp(-ir_t * 3.0)
    ir = sosfilt(butter(2, 6000, "low", fs=SR, output="sos"), ir)
    ir /= np.sqrt((ir ** 2).sum())
    y[:, c] += 0.34 * fftconvolve(np.r_[w_loop[:, c], w_loop[:, c]], ir)[L: 2 * L]
hp = butter(2, 30, "high", fs=SR, output="sos")
for c in range(2):
    y[:, c] = sosfilt(hp, np.r_[y[:, c], y[:, c]])[L:]
y = np.tanh(y * 1.15) / np.tanh(1.15)
y *= 0.78 / (np.abs(y).max() + 1e-9)
sf.write(out, y, SR, subtype="PCM_24")
print(f"wrote {out}: {DUR:.2f}s peak={np.abs(y).max():.3f} rms_db={20*np.log10(np.sqrt((y**2).mean())):.1f}")
