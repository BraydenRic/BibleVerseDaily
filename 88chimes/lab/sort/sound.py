"""Audio synthesizer for sort/ ("sorting 64 rainbow crystals by sound").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba:
- Authentic sorting-by-sound audio: each swap rings the crystal pitch matching that bar's height
  mapped across a gorgeous 2.5-octave C-Major-Pentatonic crystal organ!
- Iconic 64-bar ascending verification sweep glissando (8.35 -> 9.95 s) -> radiant C-Major-9th chord!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# 16 crystalline notes spanning 3 octaves of C Major Pentatonic (zero ugly buzz, pure ASMR euphoria!)
SCALE = [55, 57, 60, 62, 64, 67, 69, 72, 74, 76, 79, 81, 84, 86, 88, 91]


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


def crystal_bell(freq, dur=1.4):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.002)) * np.exp(-t / (0.30 * dur))
    y = (0.78 * np.sin(2 * np.pi * freq * t)
         + 0.16 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.16)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.08))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    ev_t = d["ev_t"]
    ev_j = d["ev_j"]
    ev_val = d["ev_val"]
    t_ver0 = float(d["t_ver0"])
    t_ver1 = float(d["t_ver1"])
    t_shuf0 = float(d["t_shuf0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    # Pre-cache crisp staccato chimes for all 16 crystal organ pitches
    cache_g, cache_m = {}, {}
    for m in SCALE:
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        L = min(len(g), int(0.32 * SR))
        cache_g[m] = g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.11 * SR))
        mr = pitch_shift(mar4, max(48, m - 12) - 60)
        Lm = min(len(mr), int(0.26 * SR))
        cache_m[m] = mr[:Lm] * np.exp(-np.arange(Lm, dtype=np.float32) / (0.09 * SR))

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Sorting swaps — pitch mapped directly to bar rank (val 0..63) + stereo pan by bar position!
    last_t = -1.0
    for k in range(len(ev_t)):
        t = float(ev_t[k])
        if t - last_t < 0.032:
            continue
        last_t = t
        val = int(ev_val[k])
        pos_i = int(ev_j[k])
        m = SCALE[min(int(val * len(SCALE) / 64), len(SCALE) - 1)]
        pan = float(-0.76 + 1.52 * (pos_i / 63.0))
        add_wrap(buf, cache_g[m], t, gain=0.22, pan=pan)
        add_wrap(buf, cache_m[m], t, gain=0.16, pan=pan * 0.5)

    # 2. ICONIC 32-step crystal verification glissando sweeping Bar 0 -> Bar 63!
    n_ver = 32
    for k in range(n_ver):
        u = k / (n_ver - 1)
        tk = t_ver0 + u * (t_ver1 - t_ver0)
        m = SCALE[min(int(u * len(SCALE)), len(SCALE) - 1)]
        # Smooth continuous chromatic sparkle between scale degrees for that iconic ascending sweep!
        semi_f = 55.0 + 36.0 * u
        f = 440.0 * 2 ** ((semi_f - 69.0) / 12.0)
        pan = -0.78 + 1.56 * u
        add_wrap(buf, cache_g[m], tk, gain=0.22 + 0.08 * u, pan=pan)
        add_wrap(buf, crystal_bell(f, 0.55), tk, gain=0.18, pan=pan * 0.6)

    # 3. Radiant C-Major-9th Perfection Chord right at Bar #63 (t_ver1 = 9.95 s)!
    for j, cm in enumerate([48, 55, 60, 64, 67, 71, 74, 76, 79, 84, 88]):
        tj = t_ver1 + j * 0.020
        pan_j = -0.5 + 1.0 * (j / 10.0)
        g = pitch_shift(glock5 if cm < 80 else glock6, cm - (72 if cm < 80 else 84))
        add_wrap(buf, g, tj, gain=0.24 if cm >= 64 else 0.16, pan=pan_j)
        add_wrap(buf, crystal_bell(440 * 2 ** ((cm - 69) / 12), 1.8), tj, gain=0.18, pan=pan_j * 0.5)
    for bm, pb in [(36, -0.18), (43, +0.18)]:
        add_wrap(buf, pitch_shift(mar2, bm - 36), t_ver1, gain=0.38, pan=pb)

    # 4. Crisp shuffle flutter back to chaotic start at t_shuf0!
    for k in range(8):
        tk = t_shuf0 + k * 0.13
        m = SCALE[(k * 7) % len(SCALE)]
        add_wrap(buf, cache_g[m], tk, gain=0.15 * (1.0 - 0.08 * k), pan=0.5 - 0.14 * k)

    rev = np.zeros_like(buf)
    for d_ms, g_r in [(29, 0.20), (53, 0.14), (89, 0.09)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.25)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.82 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
