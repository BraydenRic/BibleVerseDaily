"""A ball circles a ring of 12 chime pegs, faster and faster. Hits per second climb from clicks
to a buzz to a real note (fast enough clicks ARE a pitch), then the ball plays Jingle Bells
(public domain, 1857) just by changing speed, and slows back down to the start: a loop.

    ~/rifeenv/bin/python motion.py <out.npz> <out.wav>
"""
import sys
from pathlib import Path

import librosa
import numpy as np
import soundfile as sf
from scipy.signal import butter, fftconvolve, sosfilt

SR, FPS, PEGS = 48000, 60, 12
R_START, T_UP, T_HOLD, T_DOWN = 3.0, 6.3, 0.35, 1.7       # v2: quicker climb, the whole chorus
BEAT = 0.255
E, G, C, D, F = 329.63, 392.0, 261.63, 293.66, 349.23
MEL = [(E, 1), (E, 1), (E, 2), (E, 1), (E, 1), (E, 2), (E, 1), (G, 1), (C, 1.5), (D, .5), (E, 4),
       (F, 1), (F, 1), (F, 1.5), (F, .5), (F, 1), (E, 1), (E, 1), (E, 1), (G, 1), (G, 1), (F, 1), (D, 1), (C, 4)]

knots_t, seg = [], []
t = np.arange(int((T_UP) * SR)) / SR
u = t / T_UP
up = R_START * (C / R_START) ** (u ** 1.15)                         # nearly exponential climb to middle C
parts, env, notes = [up, np.full(int(T_HOLD * SR), C)], [np.ones(len(up)), np.ones(int(T_HOLD * SR))], []
now = T_UP + T_HOLD
for f, b in MEL:
    n = int(b * BEAT * SR); q = np.arange(n) / SR
    prev = parts[-1][-1]
    parts.append(f + (prev - f) * np.exp(-q / 0.012))                # the ball snaps to each note's speed
    e = np.minimum(1, q / 0.006) * (0.60 + 0.40 * np.exp(-q / 0.30))
    rel = int(0.045 * SR); e[-rel:] *= np.linspace(1, 0.04, rel)     # a breath, so repeated notes speak
    env.append(e); notes.append((now, f, b * BEAT)); now += n / SR
n = int(T_DOWN * SR); q = np.linspace(0, 1, n)
s = q * q * (3 - 2 * q)
parts.append(C * (R_START / C) ** s); env.append(np.ones(n))
rate, env = np.concatenate(parts), np.concatenate(env)
DUR = len(rate) / SR
FR = round(DUR * FPS)
phase = np.cumsum(rate) / SR
phase *= round(phase[-1] / PEGS) * PEGS / phase[-1]                 # whole laps: the ball ends where it began
hits = np.nonzero(np.diff(np.floor(phase + 1e-9)) > 0)[0] + 1
print(f"{DUR:.2f} s, {FR} frames, {len(hits)} hits, laps {phase[-1] / PEGS:.1f}")

smp = Path.home() / "samples/vsco2ce"
g, _ = librosa.load(smp / "glock_medium_G5.wav", sr=SR, mono=True)
g = g[int(np.argmax(np.abs(g) > .02 * np.abs(g).max())):]; g /= np.abs(g).max()
g = np.interp(np.arange(int(len(g) / 0.749)) * 0.749 * 1.0, np.arange(len(g)), g)          # sounds D6: the home note
L = len(rate); mix = np.zeros((L + 4 * SR, 2))
q = np.arange(int(0.05 * SR)) / SR
grain = (np.sin(2 * np.pi * 520 * q) * .75 + np.sin(2 * np.pi * 1050 * q) * .55 + np.sin(2 * np.pi * 2100 * q) * .35 + np.sin(2 * np.pi * 3300 * q) * .16) * np.exp(-q / 0.0050)
grain *= np.minimum(1, q / 0.0004)
warm = np.clip((np.log2(rate) - np.log2(70)) / 1.6, 0, 1); warm = warm * warm * (3 - 2 * warm)
for i in hits:
    r = rate[i]
    slow = np.clip(1 - np.log2(r / 10) / 2.6, 0, 1)                  # a real ding while the hits are slow
    peg = int(phase[i]) % PEGS
    ang = 2 * np.pi * phase[i] / PEGS
    pan = 0.6 * np.sin(ang) * np.clip(1 - np.log2(max(r, 8) / 8) / 4, 0, 1)
    gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    if slow > 0:
        k = int(min(len(g), SR * min(1.6, 3.2 / r)))
        y = g[:k] * np.exp(-3 * np.arange(k) / k) * slow * 0.34
        mix[i:i + k, 0] += y * gl; mix[i:i + k, 1] += y * gr
    a = env[i] * 0.42 / (1 + r / 160) ** 0.25 * (1 - 0.65 * slow) * (1 - 0.86 * warm[i])
    k = len(grain)
    mix[i:i + k, 0] += grain * a * gl; mix[i:i + k, 1] += grain * a * gr

tone = sum(np.sin(2 * np.pi * h * phase + .4 * h) / h ** p for h, p in ((1, 0), (2, 1.0), (3, 1.15), (4, 1.6), (5, 1.7), (6, 2.0), (8, 2.1)))
mix[:L] += (tone * warm * env * 0.30)[:, None]


def chord(ms, a, b, gain, rel=0.4):
    n = int((b - a + rel) * SR); q = np.arange(n) / SR; y = np.zeros((n, 2))
    for m in ms:
        f = 440 * 2 ** ((m - 69) / 12)
        for det, pn in ((-.003, .25), (.003, .75)):
            w = sum(np.sin(2 * np.pi * f * (1 + det) * h * q + h) / h ** 1.6 for h in (1, 2, 3, 4, 5))
            y[:, 0] += w * (1 - pn); y[:, 1] += w * pn
    e = np.minimum(1, q / 0.05) * np.interp(q, [0, b - a, b - a + rel], [1, .75, 0])
    i = int(a * SR); y = (y * e[:, None] * gain / len(ms))[: len(mix) - i]; mix[i:i + len(y)] += y


m0 = T_UP + T_HOLD
B4 = 4 * BEAT
for k, (ms, root) in enumerate([((60, 64, 67), 48)] * 2 + [((60, 64, 67), 48), ((60, 64, 67), 43), ((60, 65, 69), 41), ((60, 64, 67), 48),
                                ((59, 62, 65, 67), 43), ((60, 64, 67, 72), 48)]):
    a = m0 + k * B4
    last = k == 7
    chord(ms, a, a + B4 * 0.96, 0.17, 1.4 if last else 0.12)
    for b_ in ((0,) if last else (0, 2)):                            # a round bass on 1 and 3
        n = int(0.45 * SR); q = np.arange(n) / SR; f0 = 440 * 2 ** ((root - 69) / 12)
        y = (np.sin(2 * np.pi * f0 * q) + .35 * np.sin(4 * np.pi * f0 * q)) * np.exp(-q * 6) * np.minimum(1, q / .004) * 0.30
        i = int((a + b_ * BEAT) * SR); mix[i:i + n] += y[:, None]
rs = np.random.default_rng(5)
hp = butter(4, (6500, 11500), "band", fs=SR, output="sos")
for k in range(0, 57):                                               # sleigh bells on the half beats
    n = int(0.11 * SR); q = np.arange(n) / SR
    y = sosfilt(hp, rs.standard_normal((n, 2)), axis=0) * (np.exp(-q * 34) * np.minimum(1, q / .003))[:, None]
    i = int((m0 + k * BEAT / 2) * SR); mix[i:i + n] += y * (0.16 if k % 2 == 0 else 0.08)
bells = {E: 88, G: 91, C: 84, D: 86, F: 89}
for a, f, ln in notes:                                              # a soft glockenspiel an octave and more above
    m = bells[f]; y = np.interp(np.arange(int(SR * 1.5)) * 2 ** ((m - 86) / 12), np.arange(len(g)), g)
    y = y * np.exp(-2.6 * np.arange(len(y)) / len(y)); i = int(a * SR); mix[i:i + len(y)] += (y * 0.26)[:, None]
n = int(1.9 * SR); q = np.arange(n) / SR; rng = np.random.default_rng(3)
ir = sosfilt(butter(2, (300, 8000), "band", fs=SR, output="sos"), rng.standard_normal((n, 2)) * np.exp(-q * 3.6)[:, None], axis=0)
ir /= np.sqrt((ir ** 2).sum(0))
y = mix + 0.16 * np.stack([fftconvolve(mix[:, k], ir[:, k])[: len(mix)] for k in (0, 1)], 1)
loop = y[:L].copy(); k = min(len(y) - L, L); loop[:k] += y[L:L + k]
loop = sosfilt(butter(2, (40, 9000), "band", fs=SR, output="sos"), np.concatenate([loop, loop]), axis=0)[L:]
loop = np.tanh(loop / np.percentile(np.abs(loop), 99.7) * 0.72); loop *= .89 / np.abs(loop).max()
sf.write(sys.argv[2], loop, SR, subtype="PCM_24")
fi = np.minimum((np.arange(FR) / FPS * SR).astype(int), L - 1)
note_f, since, idx = np.zeros(FR), np.full(FR, 9.0), np.full(FR, -1)
for a, f, ln in notes:
    i0, i1 = int(np.ceil(a * FPS)), int(np.ceil((a + ln) * FPS))
    note_f[i0:i1] = f; idx[i0:i1] = idx.max() + 1
    since[i0:] = np.arange(FR - i0) / FPS + (i0 / FPS - a)
np.savez(sys.argv[1], phase=phase[fi], rate=rate[fi], env=env[fi], note=note_f, since=since, idx=idx, starts=np.array([a for a, _, _ in notes]), freqs=np.array([f for _, f, _ in notes]), fps=FPS, pegs=PEGS, t_mel=m0, t_end=now)
for a in np.arange(0, DUR, 1):
    s_ = loop[int(a * SR):int((a + 1) * SR)]; print(f"{a:.0f}s {rate[int(a * SR)]:.0f}Hz {20 * np.log10(np.sqrt((s_ ** 2).mean()) + 1e-9):.1f}dB", end="  ")
print()
