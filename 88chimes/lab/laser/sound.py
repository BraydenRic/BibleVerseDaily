"""Audio synthesizer for laser/ ("every bounce splits the laser" 1 -> 128) using real CC0 chimes.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Each power-of-2 laser reflection doubles the harmonic shimmer voice count (1 -> 2 -> 4 -> 8
-> 16 -> 32 -> 64 -> 128), building an angelic shimmering laser-harp chord progression up to
a breathtaking Cmaj9#11 Sacred Star culmination!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Ethereal C-Lydian crystal harp chords doubling in richness at every split!
CHORDS = [
    [60],                                      # 1 beam (launch)
    [60, 67],                                  # 2 beams
    [60, 64, 67, 71],                          # 4 beams
    [60, 64, 67, 71, 74],                      # 8 beams
    [60, 64, 67, 71, 74, 78],                  # 16 beams
    [55, 60, 64, 67, 71, 74, 78, 83],          # 32 beams
    [48, 55, 60, 64, 67, 71, 74, 78, 83, 86],  # 64 beams
    [48, 52, 55, 60, 64, 67, 71, 74, 78, 83, 86, 91],  # 128 beams!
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


def laser_harp(freq, dur=1.45):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (0.35 * dur))
    y = (0.62 * np.sin(2 * np.pi * freq * t)
         + 0.26 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.22)
         + 0.14 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.10))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_complete = float(d["t_complete"])
    split_times = d["split_times"]

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    buf = np.zeros((int(round((dur + 0.15) * SR)), 2), np.float32)

    # Launch ping + each doubling split harmonic arpeggio!
    event_t = [0.02] + [float(x) for x in split_times]
    for g, et in enumerate(event_t):
        ch = CHORDS[min(g, len(CHORDS) - 1)]
        for j, m in enumerate(ch):
            f = 440.0 * 2 ** ((m - 69) / 12.0)
            pan = float(((j / max(1, len(ch) - 1)) - 0.5) * 1.4) if len(ch) > 1 else 0.0
            stagger = j * (0.022 if g < 5 else 0.015)
            gain = 0.34 / (1.0 + 0.14 * len(ch))
            add_stereo(buf, pitch_shift(glock, m - 72), et + stagger, gain=gain * 1.15, pan=pan)
            add_stereo(buf, laser_harp(f, 1.35 + 0.12 * g), et + stagger, gain=gain * 0.95, pan=-pan * 0.7)

    # GRAND 128-BEAM SACRED STAR CHORD AT t_complete!
    grand = [48, 55, 60, 64, 67, 71, 74, 78, 83, 86, 91, 95]
    for j, m in enumerate(grand):
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        pan = float(((j / (len(grand) - 1)) - 0.5) * 1.6)
        add_stereo(buf, pitch_shift(glock, m - 72), t_complete + j * 0.020, gain=0.28, pan=pan)
        add_stereo(buf, laser_harp(f, 2.35), t_complete + j * 0.020, gain=0.20, pan=-pan * 0.6)
    tb = np.arange(int(1.2 * SR), dtype=np.float32) / SR
    sub = np.sin(2 * np.pi * (65.41 * np.exp(-tb * 0.8) + 32.70) * tb) * np.exp(-tb / 0.38)
    add_stereo(buf, sub.astype(np.float32), t_complete, gain=0.45, pan=0.0)

    # Silky descending harp unwind during collapse back to frame 0
    t_col = t_complete + float(d["t_hold"])
    for j, m in enumerate([86, 83, 78, 74, 71, 67, 64, 60]):
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_stereo(buf, laser_harp(f, 0.75), t_col + 0.15 + j * 0.14, gain=0.14, pan=-0.5 + j * 0.14)

    buf = buf[:int(round(dur * SR))]
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(33, 0.20), (57, 0.15), (83, 0.11), (121, 0.08)]:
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
    main()
