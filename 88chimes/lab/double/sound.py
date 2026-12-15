"""Sound for the doubling balls: every split is a real glockenspiel note (VSCO 2 CE, CC0).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav> <total_frames>

One bounce = one note. Early notes are a slow melody; the chords move on as the count grows, so
the crowd of hits turns into music. Full = a held breath, the trapdoor lands on the home chord,
the pour is thousands of tiny glass ticks, and a single "ting" brings back the first ball.
Everything ringing past the end is wrapped onto the start: the loop has no seam.
"""
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
d = np.load(sys.argv[1]); out = sys.argv[2]; FR = int(sys.argv[3])
FPS, FULL, HOLD = int(d["fps"]), float(d["full"]), float(d["hold"])
OPEN, DUR = FULL + HOLD, FR / FPS
L = int(DUR * SR); TAIL = 5 * SR
mix, wet = np.zeros((L + TAIL, 2)), np.zeros((L + TAIL, 2))
rng = np.random.default_rng(7)
S = Path.home() / "samples/vsco2ce"


def load(name):
    y, _ = librosa.load(S / name, sr=SR, mono=True)
    on = int(np.argmax(np.abs(y) > 0.02 * np.abs(y).max()))
    y = y[max(0, on - 24):]
    return y / np.abs(y).max()


# sounding pitch = file name + 12
GL = {79: load("glock_medium_G4.wav"), 84: load("glock_medium_C5.wav"), 91: load("glock_medium_G5.wav"),
      96: load("glock_medium_C6.wav"), 103: load("glock_medium_G6.wav")}
MA = {48: load("Marimba_hit_Outrigger_B2_loud_01.wav"), 60: load("Marimba_hit_Outrigger_C4_loud_01.wav"),
      67: load("Marimba_hit_Outrigger_G4_loud_01.wav"), 36: load("Marimba_hit_Outrigger_C2_loud_01.wav")}
MA[59 if 59 not in MA else 48] = MA.pop(48)         # B2 sounds B3
MA[72] = MA.pop(60); MA[79] = MA.pop(67); MA[48] = MA.pop(36)
cache = {}


def note(bank, midi, secs):
    key = (id(bank), midi, round(secs, 2))
    if key not in cache:
        root = min(bank, key=lambda k: abs(k - midi))
        y = bank[root]
        ratio = 2 ** ((midi - root) / 12)
        n = int(min(len(y) / ratio - 2, secs * SR))
        idx = np.arange(n) * ratio
        z = np.interp(idx, np.arange(len(y)), y)
        z *= np.exp(-3.2 * np.arange(n) / (secs * SR))
        k = min(n, 480); z[-k:] *= np.linspace(1, 0, k)
        cache[key] = z
    return cache[key]


def put(y, t, gain, pan=0.0, send=0.3):
    i = int(t * SR)
    if i < 0 or i >= len(mix):
        return
    y = y[: len(mix) - i]
    g = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * gain * 1.2
    s = y[:, None] * g
    mix[i:i + len(y)] += s
    wet[i:i + len(y)] += s * send


# chords by count, in D major: home, then leaning away until the trapdoor brings it home again
CH = [(1, [62, 69, 74, 78]), (8, [59, 66, 74, 78]), (40, [55, 62, 71, 74, 78]), (200, [57, 64, 71, 74, 76]),
      (900, [57, 64, 69, 74, 76, 79])]
HOME = [62, 69, 74, 78, 81]
hits = d["hits"]
tt = hits[:, 0]
mel = [81, 78, 86, 85, 81, 90, 86, 93, 81, 85, 90, 88, 86, 93, 98, 90]
for k, (t, vn, gen, x, cnt, hue) in enumerate(hits):
    chord = [c for c in CH if c[0] <= cnt][-1][1]
    dens = np.searchsorted(tt, t + 0.1) - np.searchsorted(tt, t - 0.1)          # hits within 0.2 s
    pan = float(np.clip(x, -1, 1)) * 0.75
    v = 0.55 + 0.45 * min(1.0, vn / 2.6)
    if k < len(mel):
        m = mel[k]
        put(note(GL, m, 2.6), t, 0.30 * v, pan, 0.55)
        put(note(MA, m - 12, 1.2), t, 0.17 * v, pan, 0.3)
    else:
        pc = [p % 12 for p in chord]
        up = 84 + 6 * min(1.0, np.log2(cnt) / 12)
        # hue picks the note: related balls play related notes
        pool = [m for m in range(int(up) - 10, int(up) + 17) if m % 12 in pc]
        m = pool[int(np.clip(hue, 0, .999) * len(pool))]
        secs = float(np.clip(2.2 / (1 + dens / 10), 0.22, 2.2))
        put(note(GL, m, secs), t, 0.34 * v * (1 + 0.16 * np.log2(cnt / 16)) / (1 + dens / 2) ** 0.40, pan, 0.45)


def pad(chord, a, b, g0, g1, cut0, cut1, rel=0.5, octave=0):
    n = int((b - a + rel) * SR); t = np.arange(n) / SR
    y = np.zeros((n, 2))
    for m in chord:
        f = 440 * 2 ** ((m - 69 + octave) / 12)
        for det, pn in ((-0.004, -0.6), (0.0, 0.0), (0.005, 0.6)):
            ph = rng.random()
            saw = 2 * ((f * (1 + det) * t + ph) % 1) - 1
            y[:, 0] += saw * (1 - pn) / 2; y[:, 1] += saw * (1 + pn) / 2
    env = np.interp(t, [0, b - a, b - a + rel], [g0, g1, 0.0])
    env *= np.minimum(1, t / 0.12)
    # moving low-pass: blend of two fixed ones
    lo = sosfilt(butter(4, cut0, "low", fs=SR, output="sos"), y, axis=0)
    hi = sosfilt(butter(4, cut1, "low", fs=SR, output="sos"), y, axis=0)
    w = np.interp(t, [0, b - a], [0, 1])[:, None] ** 1.5
    y = (lo * (1 - w) + hi * w) * env[:, None] / len(chord)
    i = int(a * SR); y = y[: len(mix) - i]
    mix[i:i + len(y)] += y; wet[i:i + len(y)] += y * 0.35


marks = [float(tt[np.searchsorted(hits[:, 4], c)]) for c in (8, 40, 200, 900)]
pad(CH[1][1], marks[0], marks[1], 0.00, 0.14, 500, 900, octave=-12)
pad(CH[2][1], marks[1], marks[2], 0.14, 0.24, 700, 1400, octave=-12)
pad(CH[3][1], marks[2], marks[3], 0.24, 0.40, 1000, 2400, octave=-12)
pad(CH[4][1], marks[3], FULL + 0.12, 0.40, 0.75, 1600, 6000, rel=0.35, octave=-12)
pad(HOME, OPEN, OPEN + 2.5, 0.60, 0.10, 3200, 900, rel=0.9, octave=-12)


def noise(a, b, g, lo, hi, rel=0.1):
    n = int((b - a + rel) * SR); t = np.arange(n) / SR
    y = sosfilt(butter(3, (lo, hi), "band", fs=SR, output="sos"), rng.standard_normal((n, 2)), axis=0)
    y *= np.interp(t, *g)[:, None]
    i = int(a * SR); y = y[: len(mix) - i]; mix[i:i + len(y)] += y; wet[i:i + len(y)] += y * 0.2


noise(5.2, FULL + 0.05, ([0, FULL - 5.2, FULL - 5.15], [0, 0.16, 0.0]), 1500, 9000)        # the rush while it fills


def thump(t, f0, f1, g, secs=0.7):
    n = int(secs * SR); q = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-q * 28)
    put(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-q * 5.5 / secs) * np.minimum(1, q / 0.002), t, g, 0, 0.12)


thump(FULL, 120, 62, 0.30, 0.5)
for q in range(9):                                       # packed full: a tight rattle holding its breath
    put(note(MA, 74, 0.10), FULL + 0.12 + q * 0.085, 0.05 + 0.012 * q, (-1) ** q * 0.3, 0.1)
thump(OPEN, 150, 41, 0.95, 1.2)                          # the trapdoor
for m, g in zip(HOME + [86, 90, 93], (.5, .45, .42, .40, .38, .34, .28, .24)):
    put(note(GL, m + 12 if m < 79 else m, 3.0), OPEN + 0.004 * rng.random(), g * 0.85, rng.uniform(-.5, .5), 0.7)
for m in (50, 57, 62):
    put(note(MA, m, 1.4), OPEN, 0.55, 0, 0.3)

# the pour: a tick for balls passing the doorway
Y = d["x"][:, :, 1]
cross = ((Y[:-1] > -1.15) & (Y[1:] <= -1.15)).sum(1)
xs = d["x"][1:, :, 0]
for f in np.nonzero(cross)[0]:
    who = np.nonzero((Y[f] > -1.15) & (Y[f + 1] <= -1.15))[0]
    for i in who[rng.random(len(who)) < 0.55]:
        m = rng.choice([86, 88, 90, 93, 95, 98, 100, 102, 105])
        put(note(GL, int(m), 0.16), (f + rng.random()) / FPS, 0.055 * rng.uniform(.5, 1), float(np.clip(xs[f, i] * 1.6, -.9, .9)), 0.25)
c = np.convolve(cross, np.ones(9) / 9, "same"); c = c / c.max()
n = len(c) * SR // FPS
env = np.interp(np.arange(n) / SR * FPS, np.arange(len(c)), c)
rain = sosfilt(butter(2, (2500, 11000), "band", fs=SR, output="sos"), rng.standard_normal((n, 2)), axis=0)
mix[:n] += rain * env[:, None] * 0.075

close = (len(d["n"]) + 0.10 * (FR - len(d["n"]))) / FPS
put(note(MA, 79, 0.15), close, 0.22, 0, 0.2); put(note(GL, 105, 0.12), close, 0.10, 0, 0.2)      # doors click shut
appear = (len(d["n"]) + 0.42 * (FR - len(d["n"]))) / FPS
put(note(GL, 86, 2.2), appear, 0.20, -0.2, 0.7); put(note(GL, 93, 2.0), appear + 0.09, 0.16, -0.2, 0.7)

# a bright room
n = int(2.3 * SR); q = np.arange(n) / SR
ir = rng.standard_normal((n, 2)) * np.exp(-q * 3.1)[:, None]
ir = sosfilt(butter(2, (350, 9000), "band", fs=SR, output="sos"), ir, axis=0); ir /= np.sqrt((ir ** 2).sum(0))
rev = np.stack([fftconvolve(wet[:, k], ir[:, k])[: len(mix)] for k in (0, 1)], 1)
y = mix + 0.55 * rev
loop = y[:L].copy(); k = min(TAIL, L); loop[:k] += y[L:L + k]                       # wrap the tail: seamless loop
loop = sosfilt(butter(2, 30, "high", fs=SR, output="sos"), np.concatenate([loop, loop]), axis=0)[L:]
drive = 1.0 / np.percentile(np.abs(loop), 99.8)
loop = np.tanh(loop * drive * 1.05) ; loop *= 0.89 / np.abs(loop).max()
sf.write(out, loop, SR, subtype="PCM_24")
for a in np.arange(0, DUR, 0.75):
    s = loop[int(a * SR):int((a + .75) * SR)]
    print(f"{a:5.2f}s rms {20 * np.log10(np.sqrt((s ** 2).mean()) + 1e-9):6.1f} dB", end="  ")
print()
