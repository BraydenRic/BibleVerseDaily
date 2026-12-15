"""Audio synthesizer for mirror/ ("symmetry doubles every second" — 1x -> 64x Kaleidoscope!).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba harmonic polyphony literally doubling in richness at each
symmetry fold (1x solo -> 2x fifth -> 4x triad -> 8x maj7 -> 16x sparkling arpeggio -> 32x choir
-> 64x blazing Eb-Major-9th cathedral mandala bloom!) with seamless circular reverb!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Lush Eb-Major-9th crystal chord layers added progressively at each symmetry doubling!
LAYERS = [
    [63],                             # 1x: Eb4 solo jewel
    [70],                             # 2x: + Bb4 perfect fifth
    [67, 75],                         # 4x: + G4, Eb5 major triad
    [74, 79],                         # 8x: + D5, G5 major 7th
    [77, 82, 86],                     # 16x: + F5, Bb5, D6 major 9th!
    [72, 84, 87, 91],                 # 32x: + C5, C6, Eb6, G6 celestial halo!
    [51, 58, 63, 67, 70, 74, 77, 79, 82, 86, 91],  # 64x: FULL CATHEDRAL MANDALA BLOOM!
]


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


def crystal_bell(freq, dur=2.2):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / (0.36 * dur))
    y = (0.76 * np.sin(2 * np.pi * freq * t)
         + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.22)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.11))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    step_t = d["step_t"]
    t_back = float(d["t_fold_back"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    active_pool = []
    for lvl, ts in enumerate(step_t):
        ts = float(ts)
        notes = LAYERS[lvl]
        active_pool.extend(notes)

        # Big shimmering doubling-click chord right on ts!
        for j, m in enumerate(notes):
            tj = ts + j * (0.022 if lvl < 6 else 0.018)
            pan = float(-0.68 + 1.36 * (j / max(len(notes) - 1, 1))) if len(notes) > 1 else 0.0
            g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
            add_wrap(buf, g, tj, gain=0.28 if lvl < 6 else 0.24, pan=pan)
            add_wrap(buf, crystal_bell(440 * 2 ** ((m - 69) / 12), 2.0), tj, gain=0.20, pan=pan * 0.5)
            if m < 76:
                add_wrap(buf, pitch_shift(mar4, m - 60), tj, gain=0.18, pan=-pan * 0.4)

        # Warm bass swell escalating with fold level
        bm = [39, 43, 46, 48, 46, 43, 39][lvl]   # Eb2 -> G2 -> Bb2 -> C3 -> Bb2 -> G2 -> Eb2!
        add_wrap(buf, pitch_shift(mar2, bm - 36), ts, gain=0.24 + 0.035 * lvl, pan=0.0)

        # Sparkling intermediate kaleidoscope pulses between doublings (doubling rhythmic shimmer!)
        t_next = float(step_t[lvl + 1]) if lvl + 1 < len(step_t) else t_back
        n_sub = min(12, 2 + lvl * 2)
        for s in range(1, n_sub):
            tk = ts + (s / n_sub) * (t_next - ts)
            m = active_pool[(lvl * 5 + s * 3) % len(active_pool)]
            pan_s = float(0.68 * np.sin(s * 1.4 + lvl))
            g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
            L = min(len(g), int(0.45 * SR))
            add_wrap(buf, g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.16 * SR)), tk, gain=0.14 + 0.012 * lvl, pan=pan_s)

    # Graceful return fold cascade (64 -> 1)
    for k, rm in enumerate([86, 82, 79, 75, 70, 67, 63]):
        tk = t_back + k * 0.16
        g = pitch_shift(glock5 if rm < 80 else glock6, rm - (72 if rm < 80 else 84))
        L = min(len(g), int(0.50 * SR))
        add_wrap(buf, g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.18 * SR)), tk, gain=0.16 * (1.0 - 0.08 * k), pan=0.45 - 0.15 * k)

    rev = np.zeros_like(buf)
    for d_ms, g_r in [(33, 0.24), (61, 0.18), (97, 0.13), (149, 0.08)]:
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
