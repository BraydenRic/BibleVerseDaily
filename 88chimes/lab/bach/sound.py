"""Audio synthesizer for bach/ (Bach's Cello Suite No. 1 in G Major, Prelude BWV 1007, 1720).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Warm resonant wooden marimba + shimmering crystal glockenspiel upper halo + deep G2 pedal
resonance on bar downbeats + seamless circular baroque cathedral reverb!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"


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


def cello_harp(freq, dur=1.6):
    """Warm, woody baroque cello-harp harmonic bloom supporting the real VSCO2 samples."""
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.008)) * np.exp(-t / (0.36 * dur))
    y = (0.72 * np.sin(2 * np.pi * freq * t)
         + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.28)
         + 0.08 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.14))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]
    hit_idx = d["hit_idx"]
    bar_xyz = d["bar_xyz"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    for k, (t, m, idx) in enumerate(zip(hit_t, hit_midi, hit_idx)):
        f = 440.0 * 2 ** ((int(m) - 69) / 12.0)
        pan = float(np.clip(bar_xyz[int(idx), 0] / 2.2, -0.72, 0.72))

        # Musical phrasing: subtle accent on beat 1 (k%8==0) and apex note (k%8==2)!
        accent = 1.15 if (k % 8 == 0) else (1.06 if (k % 8 == 2) else 0.90)

        # Warm baroque marimba body + crystal harp bloom + delicate glockenspiel sparkle!
        add_wrap(buf, pitch_shift(mar4, int(m) - 60), float(t), gain=0.34 * accent, pan=pan * 0.75)
        add_wrap(buf, cello_harp(f, 1.45), float(t), gain=0.28 * accent, pan=pan * 0.45)
        g_hi = pitch_shift(glock5, (int(m) + 12) - 72)
        L = min(len(g_hi), int(0.65 * SR))
        add_wrap(buf, g_hi[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.24 * SR)), float(t), gain=0.16 * accent, pan=-pan * 0.45)

        # Deep warm G2 cello pedal bloom on every 8-note half-bar downbeat!
        if k % 8 == 0:
            add_wrap(buf, pitch_shift(mar2, 43 - 36), float(t), gain=0.36, pan=-0.10)
            add_wrap(buf, cello_harp(440 * 2 ** ((43 - 69) / 12), 2.4), float(t), gain=0.22, pan=0.0)

    # Lush circular baroque chapel reverb -> 100% seamless infinite loop!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(37, 0.24), (67, 0.18), (103, 0.13), (149, 0.08)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.12)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.82 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
