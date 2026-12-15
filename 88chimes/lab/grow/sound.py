"""Sound for the growing ball: accelerating chimes + rising pressure sub + 100% prism shatter.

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
FR = len(d["pos"])
DUR = FR / FPS
L = int(round(DUR * SR))
TAIL = 5 * SR
mix, wet = np.zeros((L + TAIL, 2)), np.zeros((L + TAIL, 2))
rng = np.random.default_rng(42)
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


# Ascending C-major / Lydian pentatonic sparkle as the marble grows from 1% -> 100%
SCALE = [60, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84, 86, 88, 91, 93, 96, 98, 100, 103]
hits = d["hits"]
n_hits = len(hits)
for k, (t, pct, vn, nx, ny, hr) in enumerate(hits):
    u = k / max(1, n_hits - 1)
    # Melodic climbing pattern with subtle wave so it sounds musical, not a raw chromatic scale
    idx = min(len(SCALE) - 1, int(u * (len(SCALE) - 3)) + (k % 3))
    midi = SCALE[idx]
    # Marimba gets deeper & fuller as the ball physically gets heavier/larger!
    bass_midi = int(round(67 - 20 * u))
    dens_cut = 1.0 / (1.0 + 0.12 * max(0, (pct - 75) / 5))
    g = float(np.clip(0.32 + 0.14 * u, 0.25, 0.55)) * dens_cut
    pan = float(np.clip(nx * 0.65, -0.7, 0.7))
    put(note(GL, min(midi + 12, 108), 0.75 * (1 - 0.35 * u)), float(t), g, pan, send=0.38)
    put(note(MA, max(44, bass_midi), 0.65), float(t), g * (0.45 + 0.45 * u), pan * 0.4, send=0.22)
    # Soft weighty thump once ball is big (>40%)
    if pct > 35:
        nth = int(0.18 * SR)
        tt = np.arange(nth) / SR
        f0 = 115 - 55 * u
        th = np.sin(2 * np.pi * np.cumsum(f0 * 0.6 + f0 * np.exp(-tt * 30)) / SR) * np.exp(-tt * 18)
        put(th, float(t), 0.12 + 0.28 * ((pct - 35) / 65) ** 1.3 * dens_cut, pan * 0.2, send=0.10)

# 100% hold tension riser (deep humming swell during the 0.45s jammed hold!)
t_full = float(d["t_full"])
t_burst = float(d["t_burst"])
hold_dur = max(0.1, t_burst - t_full)
nh = int((hold_dur + 0.05) * SR)
th = np.arange(nh) / SR
uh = np.clip(th / hold_dur, 0, 1)
f_rise = 85 * (2.6 ** uh)
riser = (np.sin(2 * np.pi * np.cumsum(f_rise) / SR) + 0.45 * np.sin(2 * np.pi * np.cumsum(f_rise * 1.5) / SR))
riser *= (uh ** 1.3) * np.clip((nh - np.arange(nh)) / (0.02 * SR), 0, 1)
put(riser, t_full, 0.42, 0.0, send=0.45)

# 100% PRISM SHATTER + EUPHORIC HARP/GLOCK CASCADE + SWIRL RE-FORM!
# Big clean sub drop
nb = int(0.65 * SR)
tb = np.arange(nb) / SR
boom = np.sin(2 * np.pi * np.cumsum(48 + 110 * np.exp(-tb * 24)) / SR) * np.exp(-tb * 6.5)
put(boom, t_burst, 0.78, 0.0, send=0.18)
# Crisp crystalline burst shimmer
nsh = int(0.85 * SR)
ts = np.arange(nsh) / SR
shimmer = sosfilt(butter(2, [3200, 12000], "band", fs=SR, output="sos"), rng.normal(size=nsh))
shimmer *= np.exp(-ts * 4.8) * np.clip(ts / 0.005, 0, 1)
put(shimmer / (np.abs(shimmer).max() + 1e-6), t_burst, 0.28, 0.0, send=0.55)
# Radiant Cmaj9 cascade arpeggio
burst_chord = [60, 67, 72, 74, 76, 79, 84, 88, 91, 96]
for j, m in enumerate(burst_chord):
    delay = j * 0.022
    pan = -0.65 + 1.3 * j / (len(burst_chord) - 1)
    put(note(GL, min(m + 12, 108), 1.5), t_burst + delay, 0.30, pan, send=0.55)
    if j < 3:
        put(note(MA, m - 12, 1.1), t_burst + delay, 0.35, pan * 0.3, send=0.30)

# Swirling reverse-chime shimmer pulling particles back into the 1% marble!
t_pull = t_burst + 0.75
for j, m in enumerate([96, 91, 88, 84, 79, 76, 72]):
    put(note(GL, m, 0.55), t_pull + j * 0.09, 0.14, 0.55 - 1.1 * j / 6, send=0.55)

# Warm rising background pad
pt = np.arange(L) / SR
prog = np.clip(pt / max(t_full, 1.0), 0, 1)
env = np.clip(pt / 2.2, 0, 1) * np.clip((DUR - pt) / 0.65, 0, 1) * (0.20 + 0.80 * (prog ** 1.4))
for idx_f, midi in enumerate([48, 55, 60, 64, 67]):
    f = 440.0 * 2 ** ((midi - 69) / 12)
    ph = 2 * np.pi * f * pt
    v = (np.sin(ph) + 0.24 * np.sin(ph * 2.001 + idx_f)) * env
    pan = -0.35 + 0.7 * idx_f / 4
    mix[:L, 0] += v * np.cos((pan + 1) * np.pi / 4) * 0.030
    mix[:L, 1] += v * np.sin((pan + 1) * np.pi / 4) * 0.030

# Seamless circular stereo hall reverb + HPF + gentle limiter
ir_t = np.arange(int(2.1 * SR)) / SR
y = mix[:L].copy()
y[: min(L, TAIL)] += mix[L: L + min(L, TAIL)]
w_loop = wet[:L].copy()
w_loop[: min(L, TAIL)] += wet[L: L + min(L, TAIL)]
for c in range(2):
    ir = rng.normal(size=len(ir_t)) * np.exp(-ir_t * 3.2)
    ir = sosfilt(butter(2, 6200, "low", fs=SR, output="sos"), ir)
    ir /= np.sqrt((ir ** 2).sum())
    y[:, c] += 0.34 * fftconvolve(np.r_[w_loop[:, c], w_loop[:, c]], ir)[L: 2 * L]
hp = butter(2, 30, "high", fs=SR, output="sos")
for c in range(2):
    y[:, c] = sosfilt(hp, np.r_[y[:, c], y[:, c]])[L:]
y = np.tanh(y * 1.15) / np.tanh(1.15)
y *= 0.78 / (np.abs(y).max() + 1e-9)
sf.write(out, y, SR, subtype="PCM_24")
print(f"wrote {out}: {DUR:.2f}s peak={np.abs(y).max():.3f} rms_db={20*np.log10(np.sqrt((y**2).mean())):.1f}")
