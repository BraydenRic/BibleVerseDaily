"""Audio synthesizer for infect/ ("every touch turns it to gold") using real CC0 chimes.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Starts with delicate single-coin golden pings -> multiplies exponentially into a shimmering
liquid-gold chime waterfall -> peaks in a blazing major-9th golden gong chord at 200/200!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Warm golden G-major pentatonic across 3 octaves
SCALE = [55, 57, 59, 62, 64, 67, 69, 71, 74, 76, 79, 81, 83, 86, 88, 91]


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


def gold_chime(freq, dur=0.75):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.002)) * np.exp(-t / (0.28 * dur))
    y = (0.64 * np.sin(2 * np.pi * freq * t)
         + 0.26 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.14)
         + 0.14 * np.sin(2 * np.pi * freq * 2.756 * t) * np.exp(-t / 0.07))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    fps = int(d["fps"])
    dur = len(d["pos"]) / fps
    n_balls = int(d["n_balls"])
    hits = d["hits"]  # (t, ball_id, hx, hz, count_after)

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    mar = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    buf = np.zeros((int(round((dur + 0.15) * SR)), 2), np.float32)

    last_t = -1.0
    for idx_h, row in enumerate(hits):
        ht, bid, hx, hz, ca = float(row[0]), int(row[1]), float(row[2]), float(row[3]), int(row[4])
        pan = float(np.clip(hx * 0.78, -0.78, 0.78))
        prog = ca / float(n_balls)

        if ca == n_balls:
            # 200/200 PURE GOLD! Majestic shimmering G-maj9 chord + warm golden bloom
            chord = [55, 59, 62, 67, 71, 74, 78, 79, 83, 86]
            for j, m in enumerate(chord):
                f = 440.0 * 2 ** ((m - 69) / 12.0)
                add_stereo(buf, pitch_shift(glock, m - 72), ht + j * 0.024, gain=0.45, pan=(j - 4.5) * 0.18)
                add_stereo(buf, gold_chime(f, 1.65), ht + j * 0.024, gain=0.25, pan=-(j - 4.5) * 0.15)
            tb = np.arange(int(0.75 * SR), dtype=np.float32) / SR
            boom = np.sin(2 * np.pi * (98.0 * np.exp(-tb * 2.2) + 49.0) * tb) * np.exp(-tb / 0.20)
            add_stereo(buf, boom.astype(np.float32), ht, gain=0.55, pan=0.0)
            continue

        # Keep dense mid-cascade sparkling & crystal clear (never muddy!)
        if ht - last_t < 0.020:
            m = SCALE[idx_h % len(SCALE)]
            f = 440.0 * 2 ** ((m - 69) / 12.0)
            add_stereo(buf, gold_chime(f, 0.22), ht, gain=0.055, pan=pan)
            continue
        last_t = ht

        step = int(prog * (len(SCALE) - 5)) + (idx_h % 5)
        m = SCALE[min(len(SCALE) - 1, step)]
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        gain = 0.26 - 0.09 * prog
        add_stereo(buf, pitch_shift(glock, m - 72), ht, gain=gain, pan=pan)
        if ca <= 15 or ca >= n_balls - 12:
            # Extra crisp marimba accent on first few & thrilling final 12 conversions!
            add_stereo(buf, pitch_shift(mar, (m - 12) - 60), ht, gain=0.24, pan=pan)
            add_stereo(buf, gold_chime(f * 2.0, 0.35), ht, gain=0.12, pan=pan)

    # Silky reset shimmer into frame 0
    t_ret = float(d["ret_start"]) / fps
    for j, m in enumerate([79, 76, 74, 71, 67]):
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_stereo(buf, gold_chime(f, 0.70), t_ret + 0.25 + j * 0.18, gain=0.13, pan=-0.35 + j * 0.18)

    buf = buf[:int(round(dur * SR))]
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(29, 0.16), (49, 0.12), (73, 0.09), (107, 0.06)]:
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
