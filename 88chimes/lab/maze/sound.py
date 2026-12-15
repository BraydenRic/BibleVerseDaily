"""Audio synthesizer for maze/ ("watch light solve a 17x17 crystal maze").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba:
- Cyan BFS flood-fill: crystalline harmonic wave pulses stepping upward through E-minor/G-major
  pentatonic, stereo-panned to the live wavefront centroid!
- Exit discovered (7.45s): shimmering glass chime lock!
- Golden solution surge (7.65–9.25s): exhilarating rapid ascending harp/glockenspiel glissando
  tracing the golden orb from Start -> Exit, erupting in a triumphant E-Major-9th cathedral chord!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Mysterious sparkling E-minor / G-major pentatonic for the cyan search wave
SEARCH_SCALE = [64, 67, 69, 71, 74, 76, 79, 81, 83, 86, 88]
# Blazing triumphant E-Major-9th ascent for the golden solution ribbon!
SOLVE_SCALE = [64, 66, 68, 71, 73, 76, 78, 80, 83, 85, 88, 90, 92, 95]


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


def bell_tone(freq, dur=1.2):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (0.30 * dur))
    y = (0.76 * np.sin(2 * np.pi * freq * t)
         + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.16)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.08))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    step_t = d["step_t"]
    step_x = d["step_x"]
    t_found = float(d["t_found"])
    t_gold0 = float(d["t_gold0"])
    t_gold1 = float(d["t_gold1"])
    t_clear0 = float(d["t_clear0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Cyan BFS flood-fill chime pulses (rising tension & pitch across the labyrinth!)
    n_s = len(step_t)
    for k in range(n_s):
        t = float(step_t[k])
        u = k / max(n_s - 1, 1)
        pan = float(np.clip(step_x[k] / 1.8, -0.72, 0.72))
        # Subtle undulating melodic climb through E-minor pentatonic
        sc_i = int(u * (len(SEARCH_SCALE) - 3)) + (k % 3)
        m = SEARCH_SCALE[min(sc_i, len(SEARCH_SCALE) - 1)]
        g_sig = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        L = min(len(g_sig), int(0.45 * SR))
        g_sig = g_sig[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.15 * SR))
        gain = 0.16 + 0.10 * u
        add_wrap(buf, g_sig, t, gain=gain, pan=pan)
        if k % 2 == 0:
            mr = pitch_shift(mar4, (m - 12) - 60)
            Lm = min(len(mr), int(0.32 * SR))
            add_wrap(buf, mr[:Lm] * np.exp(-np.arange(Lm, dtype=np.float32) / (0.12 * SR)), t, gain=gain * 0.62, pan=-pan * 0.4)
        # Subtle heartbeat bass pulse every 10 BFS steps!
        if k % 10 == 0:
            bm = [40, 43, 45, 47, 48, 47][min(k // 10, 5)]
            add_wrap(buf, pitch_shift(mar2, bm - 36), t, gain=0.26, pan=0.0)

    # 2. Exit Discovered chime lock at t_found!
    for m_lk, pan_lk in [(76, -0.2), (83, +0.2), (88, 0.0)]:
        add_wrap(buf, pitch_shift(glock6, m_lk - 84), t_found, gain=0.22, pan=pan_lk)

    # 3. Blazing Golden Solution Surge (t_gold0 -> t_gold1): thrilling 14-note accelerating E-Major glissando!
    n_gl = len(SOLVE_SCALE)
    for k, sm in enumerate(SOLVE_SCALE):
        tk = t_gold0 + (k / n_gl) * (t_gold1 - t_gold0 - 0.04)
        pan_k = -0.65 + 1.30 * (k / (n_gl - 1))
        g = pitch_shift(glock5 if sm < 80 else glock6, sm - (72 if sm < 80 else 84))
        f = 440.0 * 2 ** ((sm - 69) / 12.0)
        add_wrap(buf, g, tk, gain=0.24 + 0.08 * (k / n_gl), pan=pan_k)
        add_wrap(buf, bell_tone(f, 0.9), tk, gain=0.18, pan=pan_k * 0.5)

    # 4. Triumphant E-Major-9th Victory Chord when Golden Orb slams into Exit at t_gold1!
    for j, vm in enumerate([52, 59, 64, 68, 71, 76, 78, 80, 83, 88]):
        tj = t_gold1 + j * 0.022
        pan_j = -0.5 + 1.0 * (j / 9.0)
        g = pitch_shift(glock5 if vm < 80 else glock6, vm - (72 if vm < 80 else 84))
        add_wrap(buf, g, tj, gain=0.22 if vm >= 68 else 0.16, pan=pan_j)
        add_wrap(buf, bell_tone(440 * 2 ** ((vm - 69) / 12), 1.8), tj, gain=0.16, pan=pan_j * 0.5)
    for bm, pb in [(40, -0.15), (47, +0.15)]:
        add_wrap(buf, pitch_shift(mar2, bm - 36), t_gold1, gain=0.38, pan=pb)

    # 5. Silky loop reset whoosh-chime at t_clear0!
    for k, cm in enumerate([83, 79, 76, 71, 67, 64]):
        tk = t_clear0 + k * 0.15
        g = pitch_shift(glock5, cm - 72)
        L = min(len(g), int(0.45 * SR))
        add_wrap(buf, g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.16 * SR)), tk, gain=0.16 * (1.0 - 0.10 * k), pan=0.4 - 0.16 * k)

    # Circular cathedral shimmer reverb -> seamless 12.00 s loop!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(31, 0.22), (59, 0.16), (97, 0.11)]:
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
