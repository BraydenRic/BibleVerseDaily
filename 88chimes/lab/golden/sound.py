"""Audio synthesizer for golden/ ("changing the angle by 0.1° · wait for 137.5°").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + velvety harmonic bells:
- 0.00–7.80 s: hypnotic pulsing phyllotaxis arpeggio subtly tightening from slightly detuned
  mysterious shimmer toward crystal-clear pure intonation as the angle converges on 137.508°!
- 7.80 s: PURE GOLDEN RATIO LOCK-IN — heavenly G-Major-9th cathedral harp sweep & resonant
  golden chime bloom!
- 10.35–12.00 s: silky reverse cascade seamlessly looping back to 0.00 s!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Lush G-Major-9th / Lydian crystal palette
SCALE = [62, 66, 67, 69, 71, 74, 78, 79, 81, 83, 86, 90]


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


def pure_chime(freq, dur=1.8):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / (0.34 * dur))
    y = (0.76 * np.sin(2 * np.pi * freq * t)
         + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.22)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.10))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_lock = float(d["t_lock"])
    t_back = float(d["t_back"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Hypnotic Golden-Angle convergence pulse (48 sparkling spiral notes 0.08 -> 7.68 s)
    # Subtle micro-detune shrinks smoothly to 0.000 cents right at t_lock = 7.80 s!
    n_pulses = 48
    for k in range(n_pulses):
        u = k / (n_pulses - 1)
        t = 0.08 + u * (t_lock - 0.18)
        m = SCALE[(k * 5) % len(SCALE)]   # Golden-stride index (5/12 ~ 1-1/phi!) -> hypnotic Fibonacci melody!
        # Micro-detune fades cleanly from ±0.16 semitone at start -> exact 0.00 pure harmony at lock!
        detune = (1.0 - u) * 0.14 * np.sin(k * 1.7)
        pan = float(0.65 * np.sin(k * 2.39996))  # pan steps by exact Golden Angle radians!!

        g = pitch_shift(glock5 if m < 80 else glock6, (m + detune) - (72 if m < 80 else 84))
        L = min(len(g), int(0.55 * SR))
        g = g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.20 * SR))
        gain = 0.18 + 0.10 * u
        add_wrap(buf, g, t, gain=gain, pan=pan)
        if k % 3 == 0:
            mr = pitch_shift(mar4, (m - 12 + detune * 0.5) - 60)
            Lm = min(len(mr), int(0.40 * SR))
            add_wrap(buf, mr[:Lm] * np.exp(-np.arange(Lm, dtype=np.float32) / (0.15 * SR)), t, gain=gain * 0.65, pan=-pan * 0.4)
        if k % 12 == 0:
            bm = [43, 45, 47, 50][k // 12]   # G2 -> A2 -> B2 -> D3 harmonic ascent!
            add_wrap(buf, pitch_shift(mar2, bm - 36), t, gain=0.28, pan=0.0)

    # 2. 137.508° GOLDEN ANGLE LOCK-IN (t = 7.80 s): Heavenly G-Major-9th radial bloom chord!
    chord = [55, 62, 67, 71, 74, 78, 81, 83, 86, 90, 91]
    for j, cm in enumerate(chord):
        tj = t_lock + j * 0.036
        pan_j = -0.60 + 1.20 * (j / (len(chord) - 1))
        f = 440.0 * 2 ** ((cm - 69) / 12.0)
        g = pitch_shift(glock5 if cm < 80 else glock6, cm - (72 if cm < 80 else 84))
        add_wrap(buf, g, tj, gain=0.25 if cm >= 71 else 0.18, pan=pan_j)
        add_wrap(buf, pure_chime(f, 2.2), tj, gain=0.20, pan=pan_j * 0.5)
    for bm, pb in [(43, -0.15), (50, +0.15)]:
        add_wrap(buf, pitch_shift(mar2, bm - 36), t_lock, gain=0.40, pan=pb)
        add_wrap(buf, pure_chime(440 * 2 ** ((bm - 69) / 12), 2.6), t_lock, gain=0.24, pan=0.0)

    # 3. Silky return cascade (t_back = 10.35 s -> 12.00 s)
    back_notes = [86, 83, 81, 78, 74, 71, 67]
    for k, bm in enumerate(back_notes):
        tk = t_back + k * 0.20
        g = pitch_shift(glock5 if bm < 80 else glock6, bm - (72 if bm < 80 else 84))
        L = min(len(g), int(0.50 * SR))
        add_wrap(buf, g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.18 * SR)), tk, gain=0.17 * (1.0 - 0.07 * k), pan=0.45 - 0.15 * k)

    # Seamless circular cathedral reverb!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(33, 0.24), (61, 0.18), (97, 0.12), (141, 0.08)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.18)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.82 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
