"""Audio synthesizer for spiral/ ("1,000 stars vs a black hole").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + cosmic Doppler harmonic shimmer:
- Accelerating starlight chimes rising in density & pitch as 1,000 stars spiral into the Event Horizon
- Deep gravitational marimba swell into the 0.50 s Singularity breath
- Blazing C-Lydian Big Bang Cathedral Chime Rebirth looping seamlessly back to t = 0!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Cosmic shimmering C-Lydian scale (C, D, E, F#, G, A, B!)
SCALE = [60, 62, 64, 66, 67, 69, 71, 72, 74, 76, 78, 79, 81, 83, 84, 86, 88, 91]


def load_sample(path):
    y, sr = sf.read(str(path), always_2d=True)
    y = y.mean(1).astype(np.float32)
    if sr != SR:
        n = int(round(len(y) * SR / sr))
        y = np.interp(np.linspace(0, len(y) - 1, n), np.arange(len(y)), y).astype(np.float32)
    return y


def pitch_shift(y, semis):
    rate = 2.0 ** (semis / 12.0)
    idx = np.arange(0, len(y) - 1, rate)
    return np.interp(idx, np.arange(len(y)), y).astype(np.float32)


def add_wrap(buf, sig, t, gain=1.0, pan=0.0):
    N = len(buf)
    i0 = int(round(t * SR)) % N
    gl = gain * np.cos((pan + 1.0) * np.pi / 4.0)
    gr = gain * np.sin((pan + 1.0) * np.pi / 4.0)
    idx = (i0 + np.arange(len(sig))) % N
    np.add.at(buf[:, 0], idx, sig * gl)
    np.add.at(buf[:, 1], idx, sig * gr)


def cosmic_pad(freq, dur=2.6):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.04)) * np.exp(-t / (0.40 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.35)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_sing = float(d["t_sing"])
    t_bang = float(d["t_bang"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Accelerating Keplerian accretion-disk chimes (rising tempo & pitch from t=0.10 -> t_sing=8.90 s!)
    t = 0.10
    k = 0
    while t < t_sing - 0.04:
        u = (t - 0.10) / (t_sing - 0.10)
        dt = 0.22 * ((1.0 - 0.80 * u) ** 1.35)   # 220ms -> 25ms relentless cosmic spiral!
        sc_i = int(u * (len(SCALE) - 4)) + (k % 4)
        m = SCALE[min(sc_i, len(SCALE) - 1)]
        pan = float(0.72 * np.sin(k * 0.75 + u * 8.0))
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        L = min(len(g), int(0.45 * SR))
        g = g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.16 * SR))
        add_wrap(buf, g, t, gain=0.16 + 0.08 * u, pan=pan)
        if k % 4 == 0:
            add_wrap(buf, pitch_shift(mar4, max(48, m - 12) - 60), t, gain=0.14, pan=-pan * 0.4)
        if k % 16 == 0:
            bm = [36, 38, 40, 42, 43][min(k // 16, 4)]
            add_wrap(buf, pitch_shift(mar2, bm - 36), t, gain=0.26 + 0.08 * u, pan=0.0)
        t += max(dt, 0.026)
        k += 1

    # 2. Deep gravitational Singularity thrum right at t_sing = 8.90 s!
    add_wrap(buf, pitch_shift(mar2, 36 - 36), t_sing, gain=0.44, pan=0.0)
    add_wrap(buf, cosmic_pad(440 * 2 ** ((36 - 69) / 12), 1.2), t_sing, gain=0.35, pan=0.0)

    # 3. BIG BANG REBIRTH (t_bang = 9.42 s): Blazing C-Lydian Cathedral Supernova Chord!
    bang_notes = [48, 55, 60, 64, 66, 67, 71, 74, 76, 78, 79, 83, 86, 88, 91]
    for j, bm in enumerate(bang_notes):
        tj = t_bang + j * 0.020
        pj = -0.72 + 1.44 * (j / (len(bang_notes) - 1))
        g = pitch_shift(glock5 if bm < 80 else glock6, bm - (72 if bm < 80 else 84))
        add_wrap(buf, g, tj, gain=0.25 if bm >= 64 else 0.18, pan=pj)
        add_wrap(buf, cosmic_pad(440 * 2 ** ((bm - 69) / 12), 2.5), tj, gain=0.18, pan=pj * 0.5)
    for bm, pb in [(36, -0.2), (43, +0.2)]:
        add_wrap(buf, pitch_shift(mar2, bm - 36), t_bang, gain=0.45, pan=pb)

    rev = np.zeros_like(buf)
    for d_ms, g_r in [(37, 0.25), (67, 0.19), (109, 0.14), (157, 0.09)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.20)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.82 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
