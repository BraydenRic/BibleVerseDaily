"""Emotional, heartwarming VSCO 2 CE glockenspiel + marimba + warm pad soundtrack for bestie/.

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
FR = len(d["pos_a"])
DUR = FR / FPS
L = int(round(DUR * SR))
TAIL = 5 * SR
mix, wet = np.zeros((L + TAIL, 2)), np.zeros((L + TAIL, 2))
rng = np.random.default_rng(77)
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
        z *= np.exp(-2.6 * np.arange(n) / (secs * SR))
        k = min(n, 480)
        z[-k:] *= np.linspace(1, 0, k)
        cache[key] = z
    return cache[key]


def put(y, t, gain, pan=0.0, send=0.40):
    i = int(round(t * SR))
    if i < 0 or i >= len(mix):
        return
    y = y[: len(mix) - i]
    g = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * gain * 1.2
    s = y[:, None] * g
    mix[i:i + len(y)] += s
    wet[i:i + len(y)] += s * send


# Emotional key: F major / D minor (warm nostalgic major -> tender minor tension -> triumphant major!)
SYNC_MEL = [(77, 81), (79, 84), (81, 86), (84, 88), (81, 86), (79, 84), (77, 81)]
TRAP_NOTES = [81, 84, 86, 84, 81, 86, 88, 86, 84, 88, 89]
HELIX_NOTES = [77, 81, 84, 86, 89]

for (t, kind, hx, hy, val) in d["events"]:
    t, kind, val = float(t), int(kind), int(round(val))
    pan = float(np.clip(hx * 0.6, -0.65, 0.65))
    if kind == 0:  # always in sync: sweet twin harmony chimes!
        m1, m2 = SYNC_MEL[val % len(SYNC_MEL)]
        put(note(GL, m1 + 12, 1.05), t, 0.30, -0.35, send=0.45)
        put(note(GL, m2 + 12, 1.05), t + 0.03, 0.28, 0.35, send=0.45)
        put(note(MA, m1 - 12, 0.75), t, 0.30, 0.0, send=0.25)
    elif kind == 1:  # trapped anxious pings inside gold cage
        m = TRAP_NOTES[val % len(TRAP_NOTES)]
        put(note(GL, m + 12, 0.45), t, 0.24, -0.35, send=0.35)
    elif kind == 2:  # Sky RAMS the gold cage (metallic punch + low thud!)
        nth = int(0.32 * SR); tt = np.arange(nth) / SR
        th = np.sin(2 * np.pi * np.cumsum(65 + 110 * np.exp(-tt * 28)) / SR) * np.exp(-tt * 12)
        put(th, t, 0.58 + 0.14 * val, 0.2, send=0.18)
        # metallic ring clang
        clang = note(GL, 74 + 2 * val, 0.85)
        put(clang, t, 0.42, 0.1, send=0.5)
        put(note(MA, 53 + 2 * val, 0.7), t, 0.48, 0.0, send=0.25)
    elif kind == 3:  # CAGE SHATTERS! Huge triumphant golden burst!
        nth = int(0.55 * SR); tt = np.arange(nth) / SR
        boom = np.sin(2 * np.pi * np.cumsum(52 + 130 * np.exp(-tt * 22)) / SR) * np.exp(-tt * 7)
        put(boom, t, 0.80, 0.0, send=0.22)
        nsh = int(0.75 * SR); ts = np.arange(nsh) / SR
        sh = sosfilt(butter(2, [3400, 12000], "band", fs=SR, output="sos"), rng.normal(size=nsh)) * np.exp(-ts * 5.2)
        put(sh / (np.abs(sh).max() + 1e-6), t, 0.26, 0.0, send=0.55)
        for j, m in enumerate([65, 72, 77, 81, 84, 89, 93]):  # Fmaj7 triumph!
            put(note(GL, min(m + 12, 108), 1.5), t + j * 0.025, 0.34, -0.6 + 0.2 * j, send=0.55)
    elif kind == 4:  # Sky CATCHES Rose in mid-air! Warm heroic chord cushion!
        nth = int(0.45 * SR); tt = np.arange(nth) / SR
        th = np.sin(2 * np.pi * np.cumsum(58 + 85 * np.exp(-tt * 18)) / SR) * np.exp(-tt * 8)
        put(th, t, 0.65, 0.0, send=0.25)
        for j, m in enumerate([67, 74, 79, 81, 86, 91]):  # G9 / Bbmaj7 lift!
            put(note(GL, min(m + 12, 108), 1.35), t + j * 0.03, 0.32, -0.5 + 0.2 * j, send=0.52)
            if j < 2:
                put(note(MA, m - 12, 0.9), t + j * 0.03, 0.36, 0.0, send=0.28)
    elif kind == 5:  # Double-helix rising duet chimes
        m = HELIX_NOTES[val % len(HELIX_NOTES)]
        put(note(GL, m + 12, 1.0), t, 0.26, -0.45 if val % 2 == 0 else 0.45, send=0.5)
        put(note(GL, m + 16, 1.0), t + 0.05, 0.22, 0.45 if val % 2 == 0 else -0.45, send=0.5)
    elif kind == 6:  # Glowing heart bloom finale chord!
        for j, m in enumerate([65, 72, 77, 79, 81, 84, 89, 93]):  # lush Fmaj9!
            put(note(GL, min(m + 12, 108), 1.9), t + j * 0.032, 0.32, -0.65 + 1.3 * j / 7, send=0.60)
            if j < 3:
                put(note(MA, m - 12, 1.2), t + j * 0.032, 0.34, 0.0, send=0.30)

# Gentle descending whoosh during Rose's fall (8.15..9.50s)
t_d0, t_d1 = 8.20, 9.50
nd = int((t_d1 - t_d0) * SR); td = np.arange(nd) / SR
ud = td / (t_d1 - t_d0)
f_wh = 950 * (320 / 950) ** (ud ** 1.3)
whoosh = np.sin(2 * np.pi * np.cumsum(f_wh) / SR) * np.sin(np.pi * ud) ** 0.8 * 0.075
put(whoosh, t_d0, 1.0, -0.1, send=0.45)

# Emotional warm chord pad across the entire 14.8s arc (Fmaj -> Dm -> Bbmaj -> Csus -> Fmaj9!)
pt = np.arange(L) / SR
PAD_SEGS = [
    (0.0, 3.0, [53, 60, 65, 69]),     # Fmaj warm
    (3.0, 7.35, [50, 57, 62, 65]),    # Dm tender tension
    (7.35, 9.55, [46, 53, 58, 62]),   # Bbmaj open hope
    (9.55, 12.6, [48, 55, 60, 64]),   # Cmaj lift
    (12.6, DUR, [53, 60, 65, 69, 72]),# Fmaj9 home!
]
pad = np.zeros((L, 2))
for t0_, t1_, midis in PAD_SEGS:
    env = np.clip((pt - t0_ + 0.35) / 0.70, 0, 1) * np.clip((t1_ - pt + 0.35) / 0.70, 0, 1)
    env *= np.clip(pt / 0.4, 0, 1) * np.clip((DUR - pt) / 0.4, 0, 1)
    for j, m in enumerate(midis):
        f = 440.0 * 2 ** ((m - 69) / 12)
        ph = 2 * np.pi * f * pt
        v = (np.sin(ph) + 0.25 * np.sin(ph * 2.001 + j)) * env * 0.030
        pan = -0.35 + 0.7 * j / max(1, len(midis) - 1)
        pad[:, 0] += v * np.cos((pan + 1) * np.pi / 4)
        pad[:, 1] += v * np.sin((pan + 1) * np.pi / 4)
mix[:L] += pad

# Seamless circular reverb + HPF + soft saturation
ir_t = np.arange(int(2.4 * SR)) / SR
y = mix[:L].copy()
y[: min(L, TAIL)] += mix[L: L + min(L, TAIL)]
w_loop = wet[:L].copy()
w_loop[: min(L, TAIL)] += wet[L: L + min(L, TAIL)]
for c in range(2):
    ir = rng.normal(size=len(ir_t)) * np.exp(-ir_t * 2.8)
    ir = sosfilt(butter(2, 6000, "low", fs=SR, output="sos"), ir)
    ir /= np.sqrt((ir ** 2).sum())
    y[:, c] += 0.38 * fftconvolve(np.r_[w_loop[:, c], w_loop[:, c]], ir)[L: 2 * L]
hp = butter(2, 30, "high", fs=SR, output="sos")
for c in range(2):
    y[:, c] = sosfilt(hp, np.r_[y[:, c], y[:, c]])[L:]
y = np.tanh(y * 1.12) / np.tanh(1.12)
y *= 0.76 / (np.abs(y).max() + 1e-9)
sf.write(out, y, SR, subtype="PCM_24")
print(f"wrote {out}: {DUR:.2f}s peak={np.abs(y).max():.3f} rms_db={20*np.log10(np.sqrt((y**2).mean())):.1f}")
