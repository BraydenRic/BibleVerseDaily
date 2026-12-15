"""Audio synthesizer for domino/ ("500 crystal dominoes. wait for the center") using real CC0 chimes.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Every falling crystal domino triggers an accelerating marimba-crystal clack-chime ascending
through an enchanting Lydian spiral until Domino #500 strikes the golden core in a blazing
chime gong explosion, followed by a reverse cascading shimmer as all 500 stand back up!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Enchanting F-Lydian spiral scale across 3.5 octaves
SCALE = [53, 55, 57, 59, 60, 62, 64, 65, 67, 69, 71, 72, 74, 76, 77, 79, 81, 83, 84, 86, 88, 91]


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


def crystal_clack(freq, dur=0.14):
    """Crisp tactile crystal-domino click + glassy harmonic ring."""
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    click = np.sin(2 * np.pi * (freq * 2.5) * t) * np.exp(-t / 0.008)
    ring = (0.65 * np.sin(2 * np.pi * freq * t) + 0.30 * np.sin(2 * np.pi * freq * 2.0 * t)) * np.exp(-t / 0.055)
    return ((0.45 * click + 0.55 * ring) * (1.0 - np.exp(-t / 0.0008))).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_center = float(d["t_center"])
    t_hit = d["t_hit"]
    dom_x = d["dom_x"]
    n_dom = int(d["n_dom"])

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    mar = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    buf = np.zeros((int(round((dur + 0.15) * SR)), 2), np.float32)

    last_mel = -1.0
    for i in range(n_dom):
        ht = float(t_hit[i])
        u = i / float(n_dom - 1)
        pan = float(np.clip(dom_x[i] * 0.65, -0.78, 0.78))
        # Every single domino gets a crisp tactile glass clack-click sweeping stereo left-right around the spiral!
        m_idx = min(len(SCALE) - 1, int(u * (len(SCALE) - 4)) + (i % 4))
        m = SCALE[m_idx]
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_stereo(buf, crystal_clack(f, 0.12), ht, gain=0.12 + 0.06 * u, pan=pan)

        # Layer melodic VSCO marimba + glockenspiel shimmer every ~42ms so it sings like a waterfall!
        if ht - last_mel >= 0.042:
            last_mel = ht
            add_stereo(buf, pitch_shift(mar, m - 60), ht, gain=0.17 * (1.0 - 0.3 * u), pan=pan * 0.7)
            add_stereo(buf, pitch_shift(glock, m - 72), ht, gain=0.13 + 0.08 * u, pan=pan)

    # CENTER CORE STRIKE! Glorious Fmaj9#11 golden crystal starburst chord!
    chord = [53, 57, 60, 64, 67, 71, 74, 77, 81, 84]
    for j, m in enumerate(chord):
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_stereo(buf, pitch_shift(glock, m - 72), t_center + j * 0.022, gain=0.44, pan=(j - 4.5) * 0.18)
        add_stereo(buf, crystal_clack(f, 0.85), t_center + j * 0.022, gain=0.22, pan=-(j - 4.5) * 0.16)
    tb = np.arange(int(0.80 * SR), dtype=np.float32) / SR
    boom = np.sin(2 * np.pi * (87.3 * np.exp(-tb * 2.2) + 43.65) * tb) * np.exp(-tb / 0.22)
    add_stereo(buf, boom.astype(np.float32), t_center, gain=0.58, pan=0.0)

    # Reverse stand-up shimmer ripple (0.55s after center -> end)
    for k in range(18):
        tk = t_center + 0.58 + k * 0.105
        m = SCALE[max(0, len(SCALE) - 1 - k)]
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_stereo(buf, crystal_clack(f, 0.25), tk, gain=0.12, pan=float(0.6 * np.sin(k * 0.9)))

    buf = buf[:int(round(dur * SR))]
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(29, 0.17), (49, 0.13), (73, 0.09), (109, 0.06)]:
        sh = int(d_ms * SR / 1000)
        rev[sh:, 0] += buf[:-sh, 1] * g_r
        rev[sh:, 1] += buf[:-sh, 0] * g_r
    buf += rev

    buf = np.tanh(buf * 1.12)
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
