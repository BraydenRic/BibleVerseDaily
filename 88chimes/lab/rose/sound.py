"""Audio synthesizer for rose/ ("wait until it finishes drawing") using real CC0 chimes.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

8 sweeping harp/glockenspiel arpeggio waves synchronized to each petal of the iridescent
crystal flower, culminating in an angelic D-major-9th bloom chord at 100% COMPLETE!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Lush D-major-9th floral harp scale
SCALE = [50, 54, 57, 61, 62, 64, 66, 69, 71, 73, 74, 76, 78, 81, 83, 86, 88, 90]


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


def add_stereo(buf, sig, t, gain=1.0, pan=0.0):
    i0 = int(round(t * SR))
    if i0 < 0 or i0 >= len(buf):
        return
    n = min(len(sig), len(buf) - i0)
    if n <= 0:
        return
    gl = gain * np.cos((pan + 1.0) * np.pi / 4.0)
    gr = gain * np.sin((pan + 1.0) * np.pi / 4.0)
    buf[i0:i0 + n, 0] += sig[:n] * gl
    buf[i0:i0 + n, 1] += sig[:n] * gr


def petal_harp(freq, dur=1.15):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.0025)) * np.exp(-t / (0.32 * dur))
    y = (0.66 * np.sin(2 * np.pi * freq * t)
         + 0.24 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.16)
         + 0.10 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.07))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_draw = float(d["t_draw"])
    t_hold = float(d["t_hold"])
    pts = d["pts"]

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    mar = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    buf = np.zeros((int(round((dur + 0.15) * SR)), 2), np.float32)

    # 8 sweeping petal harmonic waves (11 notes per petal = 88 crystal harp notes — @88chimes!!)
    N_NOTES = 88
    for i in range(N_NOTES):
        u = i / float(N_NOTES)
        ti = u * t_draw
        p_idx = int(u * len(pts)) % len(pts)
        pan = float(np.clip(pts[p_idx, 0] * 0.78, -0.78, 0.78))
        # Sweeping up-and-down wave synced to the 8 petal lobes!
        lobe_phase = (u * 8.0) % 1.0
        wave = math.sin(lobe_phase * math.pi)
        base_s = int(u * 6.0)
        m_idx = min(len(SCALE) - 1, base_s + int(round(wave * 10.0)))
        m = SCALE[m_idx]
        f = 440.0 * 2 ** ((m - 69) / 12.0)

        add_stereo(buf, pitch_shift(glock, m - 72), ti, gain=0.22 + 0.08 * u, pan=pan)
        add_stereo(buf, petal_harp(f, 0.95), ti, gain=0.14 + 0.05 * u, pan=-pan * 0.5)
        if i % 11 == 0:
            # Warm marimba downbeat accent at each petal tip!
            bm = SCALE[max(0, base_s)]
            add_stereo(buf, pitch_shift(mar, bm - 60), ti, gain=0.28, pan=0.0)

    # 100% COMPLETE BLOOM CHORD at t_draw!
    chord = [50, 57, 62, 66, 69, 73, 76, 78, 81, 86]
    for j, m in enumerate(chord):
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_stereo(buf, pitch_shift(glock, m - 72), t_draw + j * 0.025, gain=0.38, pan=(j - 4.5) * 0.18)
        add_stereo(buf, petal_harp(f, 1.95), t_draw + j * 0.025, gain=0.22, pan=-(j - 4.5) * 0.16)

    # Graceful unraveling shimmer during final fade
    t_f = t_draw + t_hold
    for j, m in enumerate([86, 81, 78, 74, 71, 66, 62]):
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_stereo(buf, petal_harp(f, 0.70), t_f + 0.12 + j * 0.16, gain=0.14, pan=-0.4 + j * 0.14)

    buf = buf[:int(round(dur * SR))]
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(31, 0.19), (53, 0.14), (79, 0.10), (113, 0.07)]:
        sh = int(d_ms * SR / 1000)
        rev[sh:, 0] += buf[:-sh, 1] * g_r
        rev[sh:, 1] += buf[:-sh, 0] * g_r
    buf += rev

    buf = np.tanh(buf * 1.10)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.80 / pk
    fade = int(0.03 * SR)
    buf[:fade] *= np.linspace(0, 1, fade)[:, None]
    buf[-fade:] *= np.linspace(1, 0, fade)[:, None]
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    import math
    main()
