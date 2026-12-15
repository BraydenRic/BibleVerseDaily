"""Audio synthesizer for canon/ (Pachelbel's Canon in D) using real CC0 chimes + marimba!

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Plays the iconic Canon in D progression & soaring melody with circular-wrapped studio reverb
so the 12.16s loop repeats infinitely with zero click or rhythmic hiccup!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Exact left-hand Canon in D bass chords on every 2nd step (D, A, Bm, F#m, G, D, G, A x2)
CHORDS = {
    0: [50, 57, 62], 2: [45, 52, 57], 4: [47, 54, 59], 6: [42, 49, 54],
    8: [43, 50, 55], 10: [50, 54, 57], 12: [43, 50, 55], 14: [45, 52, 57],
    16: [50, 57, 62], 18: [45, 52, 57], 20: [47, 54, 59], 22: [42, 49, 54],
    24: [43, 50, 55], 26: [50, 54, 57], 28: [43, 50, 55], 30: [45, 52, 57],
}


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


def warm_harp(freq, dur=1.45):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (0.34 * dur))
    y = (0.68 * np.sin(2 * np.pi * freq * t)
         + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.18)
         + 0.10 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.08))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]
    midi = d["midi"]
    peg_x = d["peg_x"]

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    mar_c4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar_c2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    for i in range(len(midi)):
        t = float(hit_t[i])
        m = int(midi[i])
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        pan = float(np.clip(peg_x[i] * 0.70, -0.70, 0.70))
        # Second cycle blooms warmer & fuller!
        boost = 1.15 if i >= 16 else 1.0

        add_wrap(buf, pitch_shift(glock, m - 72), t, gain=0.40 * boost, pan=pan)
        add_wrap(buf, warm_harp(f, 1.35), t, gain=0.22 * boost, pan=pan * 0.5)
        add_wrap(buf, pitch_shift(mar_c4, m - 60), t, gain=0.14 * boost, pan=-pan * 0.3)

        if i in CHORDS:
            for j, bm in enumerate(CHORDS[i]):
                bf = 440.0 * 2 ** ((bm - 69) / 12.0)
                add_wrap(buf, pitch_shift(mar_c2, bm - 36), t + j * 0.095, gain=0.30, pan=-0.22 + j * 0.22)
                add_wrap(buf, warm_harp(bf, 1.65), t + j * 0.095, gain=0.16, pan=0.18 - j * 0.16)

    # Circular stereo cathedral reverb -> 100% seamless infinite loop!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(33, 0.19), (57, 0.15), (83, 0.11), (121, 0.07)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.08)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.80 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
