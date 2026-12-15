"""Audio synthesizer for fractal/ ("watch 1 pyramid split 5 times" — 1 -> 4 -> 16 -> 64 -> 256 -> 1,024).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba synced directly to all 5 fractal quadruplings:
- Each split (1 -> 4 -> 16 -> 64 -> 256 -> 1,024) doubles harmonic chime density & climbs upward in
  a blazing F-Lydian crystalline shimmer chord (4, 8, 12, 16, 20 voices!)
- Massive cosmic F-Lydian cathedral chord at 1,024 CRYSTALS -> reverse shimmer folding seamlessly back to 1!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Cosmic shimmering F-Lydian scale (F, G, A, B, C, D, E)
SCALE = [65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84, 86, 88, 89, 93]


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


def cosmic_pad(midi, dur=2.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.03)) * np.exp(-t / (0.42 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.35)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_splits = d["t_splits"]
    t_max = float(d["t_max"])
    t_fuse0 = float(d["t_fuse0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Opening solid golden pyramid resonant tone (t = 0.06s)
    add_wrap(buf, pitch_shift(mar2, 5)[:int(1.6 * SR)], 0.06, gain=0.42, pan=0.0)
    add_wrap(buf, pitch_shift(glock5, 5)[:int(1.3 * SR)], 0.06, gain=0.34, pan=0.0)
    add_wrap(buf, cosmic_pad(53, dur=1.6), 0.06, gain=0.14, pan=0.0)

    # 5 Exponential Quadrupling Fractal Splits (1->4, 4->16, 16->64, 64->256, 256->1,024)!
    for lvl, ts in enumerate(t_splits):
        ts = float(ts)
        # Deep resonant crystal cleave bass + marimba pulse
        mb = pitch_shift(mar2, [5, 7, 9, 12, 5][lvl])
        add_wrap(buf, mb[:int(1.2 * SR)], ts, gain=0.36 + 0.03 * lvl, pan=0.0)

        # Rapid sparkling quadrupling arpeggio matching visual 0.72s split bloom!
        n_notes = 4 + 4 * lvl   # 4, 8, 12, 16, 20 crystal chimes!
        for k in range(n_notes):
            tk = ts + 0.68 * (k / n_notes)
            sc_i = min(len(SCALE) - 1, lvl * 2 + (k % 6))
            m = SCALE[sc_i]
            pan = float(0.70 * np.sin(k * 1.15 + lvl))
            g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
            L = min(len(g), int(0.55 * SR))
            g = g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.24 * SR))
            add_wrap(buf, g, tk, gain=0.30 - 0.02 * lvl, pan=pan)
        # Warm marimba chord lock at end of split (ts + 0.66)
        m_lock = pitch_shift(mar4, SCALE[min(lvl * 2 + 4, len(SCALE) - 1)] - 12 - 60)
        add_wrap(buf, m_lock[:int(0.65 * SR)], ts + 0.66, gain=0.26, pan=0.0)

    # T_MAX: 1,024 CRYSTALS!! Blazing F-Lydian Cosmic Cathedral Chime Symphony!
    add_wrap(buf, pitch_shift(mar2, 5)[:int(2.2 * SR)], t_max, gain=0.60, pan=0.0)
    for j, m in enumerate([65, 69, 72, 76, 77, 79, 81, 83, 84, 89]):
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g[:int(1.9 * SR)], t_max + j * 0.022, gain=0.26, pan=(j - 4.5) * 0.18)
    for m_p, amp in [(53, 0.16), (65, 0.13), (69, 0.10), (72, 0.09), (79, 0.07)]:
        add_wrap(buf, cosmic_pad(m_p, dur=2.3), t_max, gain=amp, pan=0.0)

    # Reverse crystal fusion arpeggio back to 1 solid golden pyramid (t_fuse0 -> dur - 0.18)
    for k, m in enumerate([89, 84, 81, 79, 76, 72, 69, 65]):
        tf = t_fuse0 + k * 0.21
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g[:int(0.60 * SR)], tf, gain=0.22, pan=(3.5 - k) * 0.18)

    # Vast luminous cathedral reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(33, 0.25), (61, 0.18), (107, 0.13), (173, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 145) * decay
    mix = buf + wet * 0.46

    mix = np.tanh(mix * 1.42) / np.tanh(1.42)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
