"""Audio synthesizer for dna/ ("watch 24 crystal pairs build DNA").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba paired stereo chimes:
- Each base-pair snap rings a synchronized left/right harmonic dyad climbing up an ethereal
  E-Major-9th / Lydian crystal DNA staircase (24 rungs)
- 24/24 DOUBLE HELIX lock-in (8.25s): breathtaking soaring E-Major-9th harp bloom!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Ascending crystalline E-Lydian / Major-9th DNA harmonic ladder (24 notes!)
LADDER = [56, 59, 61, 63, 64, 66, 68, 70, 71, 73, 75, 76, 78, 80, 82, 83, 85, 87, 88, 90, 92, 92, 95, 95]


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


def crystal_bell(freq, dur=1.8):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (0.34 * dur))
    y = (0.76 * np.sin(2 * np.pi * freq * t)
         + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.20)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.10))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    snap_t = d["snap_t"]
    t_done = float(d["t_done"])
    t_unzip0 = float(d["t_unzip0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. 24 paired left+right base-pair crystal snap-ins ascending the double helix!
    for k, t in enumerate(snap_t):
        t = float(t)
        u = k / max(len(snap_t) - 1, 1)
        m = LADDER[min(k, len(LADDER) - 1)]
        pan = float(0.65 * np.sin(k * 0.55))
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g, t, gain=0.26 + 0.08 * u, pan=pan)
        add_wrap(buf, pitch_shift(mar4, max(48, m - 12) - 60), t, gain=0.22, pan=-pan * 0.55)
        add_wrap(buf, crystal_bell(440 * 2 ** ((m - 69) / 12), 1.1), t, gain=0.14, pan=0.0)
        if k % 6 == 0:
            bm = [40, 44, 47, 49][min(k // 6, 3)]   # E2 -> G#2 -> B2 -> C#3!
            add_wrap(buf, pitch_shift(mar2, bm - 36), t, gain=0.30, pan=0.0)

    # 2. 24/24 DOUBLE HELIX COMPLETE (t_done = 8.25 s): Radiant E-Major-9th Upward Energy Bloom!
    bloom = [52, 59, 64, 68, 71, 75, 76, 78, 80, 83, 88, 92]
    for j, bm in enumerate(bloom):
        tj = t_done + j * 0.032
        pj = -0.65 + 1.30 * (j / (len(bloom) - 1))
        g = pitch_shift(glock5 if bm < 80 else glock6, bm - (72 if bm < 80 else 84))
        add_wrap(buf, g, tj, gain=0.26, pan=pj)
        add_wrap(buf, crystal_bell(440 * 2 ** ((bm - 69) / 12), 2.3), tj, gain=0.20, pan=pj * 0.5)
    for bm, pb in [(40, -0.18), (47, +0.18)]:
        add_wrap(buf, pitch_shift(mar2, bm - 36), t_done, gain=0.42, pan=pb)

    # 3. Graceful crystal unzip shimmer (t_unzip0 = 10.45 s)
    for k, um in enumerate([88, 83, 80, 76, 71, 68, 64]):
        tk = t_unzip0 + k * 0.16
        g = pitch_shift(glock5 if um < 80 else glock6, um - (72 if um < 80 else 84))
        L = min(len(g), int(0.45 * SR))
        add_wrap(buf, g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.16 * SR)), tk, gain=0.16 * (1.0 - 0.08 * k), pan=0.45 - 0.14 * k)

    rev = np.zeros_like(buf)
    for d_ms, g_r in [(33, 0.24), (61, 0.18), (97, 0.12), (141, 0.08)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.15)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.82 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
