"""Audio synthesizer for plinko/ ("128 balls vs the golden pyramid" Galton Chime Board).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba crystal rainstorm pitched horizontally across an ethereal
D-Major Pentatonic harmonic scale, culminating in a radiant Gaussian Bell-Curve triumph chord
and silky downward harp glissando as the golden trapdoor opens!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Ethereal D Major Pentatonic across 2.5 octaves (mapped smoothly by horizontal peg X!)
SCALE = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88, 90, 93]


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


def crystal_ping(freq, dur=0.55):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.002)) * np.exp(-t / 0.14)
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.06)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    pegs = d["pegs"]
    hit_t = d["hit_t"]
    hit_peg = d["hit_peg"]
    hit_spd = d["hit_spd"]
    t_complete = float(d["t_complete"])
    t_open = float(d["t_open"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    # Pre-cache short crisp glockenspiel raindrop notes across SCALE
    cache_g = {}
    cache_m = {}
    for m in SCALE:
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        L = min(len(g), int(0.48 * SR))
        cache_g[m] = g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.16 * SR))
        mr = pitch_shift(mar4, (m - 12) - 60)
        Lm = min(len(mr), int(0.35 * SR))
        cache_m[m] = mr[:Lm] * np.exp(-np.arange(Lm, dtype=np.float32) / (0.13 * SR))

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Sort hits chronologically and thin gently per-peg (min 45ms per peg, max ~24 hits/sec total)
    # so the crystal rainstorm sparkles cleanly without muddying!
    order = np.argsort(hit_t)
    last_peg_t = np.full(len(pegs), -1.0)
    last_global_t = -1.0

    for idx in order:
        t = float(hit_t[idx])
        pi = int(hit_peg[idx])
        spd = float(hit_spd[idx])
        if t - last_peg_t[pi] < 0.055 or t - last_global_t < 0.022:
            continue
        last_peg_t[pi] = t
        last_global_t = t

        px = float(pegs[pi, 0])
        row = int(pegs[pi, 2])
        # Map horizontal X + row nicely onto D-major pentatonic!
        u_x = np.clip((px + 1.65) / 3.30, 0.0, 0.999)
        sc_i = int(u_x * (len(SCALE) - 3)) + (row % 3)
        m = SCALE[min(sc_i, len(SCALE) - 1)]
        pan = float(np.clip(px / 1.9, -0.78, 0.78))
        gain = float(np.clip(spd / 2.8, 0.30, 1.0)) * 0.25

        add_wrap(buf, cache_g[m], t, gain=gain, pan=pan)
        if row >= 4:
            add_wrap(buf, cache_m[m], t, gain=gain * 0.72, pan=pan * 0.6)

    # Radiant Bell-Curve Completion Sweep & D-Major-9th Triumph Chord at t_complete!
    t_fin = min(t_complete - 0.14, t_open - 1.15)
    # Sweeping crystal arpeggio tracing the bell curve left -> peak -> right!
    sweep_notes = [62, 66, 69, 74, 78, 81, 86, 81, 78, 74, 69, 66, 62]
    for k, sm in enumerate(sweep_notes):
        tk = t_fin + k * 0.062
        pan_k = -0.72 + 1.44 * (k / (len(sweep_notes) - 1))
        g = pitch_shift(glock5 if sm < 80 else glock6, sm - (72 if sm < 80 else 84))
        add_wrap(buf, g, tk, gain=0.22, pan=pan_k)
        f = 440.0 * 2 ** ((sm - 69) / 12.0)
        add_wrap(buf, crystal_ping(f, 0.95), tk, gain=0.16, pan=pan_k * 0.5)

    # Deep warm D2 + A2 marimba foundation right at peak of the bell curve!
    t_peak = t_fin + 6 * 0.062
    for bm, pan_b in [(38, -0.2), (45, 0.2), (50, 0.0)]:
        add_wrap(buf, pitch_shift(mar2, bm - 36), t_peak, gain=0.28, pan=pan_b)

    # Trapdoor release silky downward crystal cascade at t_open!
    rel_notes = [86, 83, 81, 78, 76, 74, 71, 69, 66, 64, 62]
    for k, rm in enumerate(rel_notes):
        tk = t_open + k * 0.058
        add_wrap(buf, cache_g[rm], tk, gain=0.20 * (1.0 - 0.04 * k), pan=0.45 - 0.90 * (k / len(rel_notes)))
    add_wrap(buf, pitch_shift(mar2, 50 - 36), t_open, gain=0.22, pan=0.0)

    # Lush circular hall shimmer reverb -> seamless 12.00 s loop!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(29, 0.22), (53, 0.16), (89, 0.11)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.48)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.82 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
