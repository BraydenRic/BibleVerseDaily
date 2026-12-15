"""Sound for every bounce losing a side (24 -> 3 -> shatter): crisp climbing chime arpeggio + shatter chord.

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
T_SHAT = float(d["t_shatter"])
L = int(round(DUR * SR))
TAIL = 5 * SR
mix, wet = np.zeros((L + TAIL, 2)), np.zeros((L + TAIL, 2))
rng = np.random.default_rng(240)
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


def put(y, t, gain, pan=0.0, send=0.38):
    i = int(round(t * SR))
    if i < 0 or i >= len(mix):
        return
    y = y[: len(mix) - i]
    g = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * gain * 1.2
    s = y[:, None] * g
    mix[i:i + len(y)] += s
    wet[i:i + len(y)] += s * send


# Uplifting E-major / Lydian scale climbing cleanly as 24 -> 3!
SCALE = [64, 66, 68, 71, 73, 76, 78, 80, 83, 85, 88, 90, 92, 95, 97, 100]
hits = d["hits"]
for k, (ht, na, hvn, hx, hz) in enumerate(hits):
    ht, na = float(ht), int(na)
    u = k / max(1, len(hits) - 1)
    pan = float(np.clip(hx * 0.65, -0.7, 0.7))
    if na == 0:  # FINAL TRIANGLE SHATTER!
        nb = int(0.75 * SR); tb = np.arange(nb) / SR
        boom = np.sin(2 * np.pi * np.cumsum(46 + 120 * np.exp(-tb * 24)) / SR) * np.exp(-tb * 6)
        put(boom, ht, 0.85, 0.0, send=0.22)
        nsh = int(0.95 * SR); ts = np.arange(nsh) / SR
        sh = sosfilt(butter(2, [3200, 12000], "band", fs=SR, output="sos"), rng.normal(size=nsh)) * np.exp(-ts * 4.6)
        put(sh / (np.abs(sh).max() + 1e-6), ht, 0.30, 0.0, send=0.55)
        for j, m in enumerate([64, 71, 76, 80, 83, 88, 92, 95, 100]):
            put(note(GL, min(m + 12, 108), 1.6), ht + j * 0.025, 0.32, -0.65 + 1.3 * j / 8, send=0.58)
            if j < 3:
                put(note(MA, m - 12, 1.0), ht + j * 0.025, 0.36, 0.0, send=0.30)
    else:
        midi = SCALE[min(len(SCALE) - 1, int(u * (len(SCALE) - 2)) + (k % 2))]
        put(note(GL, min(midi + 12, 108), 0.90), ht, 0.36 + 0.14 * u, pan, send=0.42)
        put(note(MA, midi - 12, 0.70), ht, 0.34 + 0.16 * u, pan * 0.5, send=0.25)
        # Sharp slice click!
        nc = int(0.06 * SR); tc = np.arange(nc) / SR
        ck = sosfilt(butter(2, [2800, 7500], "band", fs=SR, output="sos"), rng.normal(size=nc)) * np.exp(-tc * 95)
        put(ck / (np.abs(ck).max() + 1e-6), ht, 0.14 + 0.10 * u, pan, send=0.30)

# Re-forge sparkle back into 24-gon
for j, m in enumerate([76, 80, 83, 88]):
    put(note(GL, m, 0.75), DUR - 0.72 + j * 0.13, 0.15, -0.4 + 0.26 * j, send=0.55)

# Warm E-major 9 ambient pad
pt = np.arange(L) / SR
prog = np.clip(pt / max(T_SHAT, 1.0), 0, 1)
env = np.clip(pt / 2.0, 0, 1) * np.clip((DUR - pt) / 0.6, 0, 1) * (0.22 + 0.78 * prog)
for j, m in enumerate([52, 59, 64, 68, 71]):
    f = 440.0 * 2 ** ((m - 69) / 12)
    ph = 2 * np.pi * f * pt
    v = (np.sin(ph) + 0.25 * np.sin(ph * 2.001 + j)) * env * 0.028
    pan = -0.35 + 0.7 * j / 4
    mix[:L, 0] += v * np.cos((pan + 1) * np.pi / 4)
    mix[:L, 1] += v * np.sin((pan + 1) * np.pi / 4)

# Seamless circular reverb + HPF + soft saturation
ir_t = np.arange(int(2.2 * SR)) / SR
y = mix[:L].copy()
y[: min(L, TAIL)] += mix[L: L + min(L, TAIL)]
w_loop = wet[:L].copy()
w_loop[: min(L, TAIL)] += wet[L: L + min(L, TAIL)]
for c in range(2):
    ir = rng.normal(size=len(ir_t)) * np.exp(-ir_t * 3.0)
    ir = sosfilt(butter(2, 6200, "low", fs=SR, output="sos"), ir)
    ir /= np.sqrt((ir ** 2).sum())
    y[:, c] += 0.35 * fftconvolve(np.r_[w_loop[:, c], w_loop[:, c]], ir)[L: 2 * L]
hp = butter(2, 30, "high", fs=SR, output="sos")
for c in range(2):
    y[:, c] = sosfilt(hp, np.r_[y[:, c], y[:, c]])[L:]
y = np.tanh(y * 1.15) / np.tanh(1.15)
y *= 0.76 / (np.abs(y).max() + 1e-9)
sf.write(out, y, SR, subtype="PCM_24")
print(f"wrote {out}: {DUR:.2f}s peak={np.abs(y).max():.3f} rms_db={20*np.log10(np.sqrt((y**2).mean())):.1f}")
