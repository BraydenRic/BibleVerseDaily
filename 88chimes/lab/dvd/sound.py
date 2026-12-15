"""Audio synthesizer for dvd/ ("will it finally hit the corner?").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba:
- Crisp climbing stereo bounce chimes on every wall hit
- Cheeky rapid double-ping gasp on Near-Miss #1 & Near-Miss #2!
- EXPLOSIVE triumphant A-Major-9th cathedral bell fanfare + sparkling confetti chimes on THE CORNER HIT!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

SCALE = [64, 66, 69, 71, 73, 76, 78, 81, 83, 85, 88]   # Bright hopeful A-Major pentatonic!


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


def bell(freq, dur=1.8):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (0.34 * dur))
    y = (0.76 * np.sin(2 * np.pi * freq * t)
         + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.20)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.10))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]
    hit_x = d["hit_x"]
    t_corner = float(d["t_corner"])
    t_return0 = float(d["t_return0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Wall bounces leading up to THE CORNER HIT (escalating pitch & excitement!)
    n_walls = len(hit_t) - 1
    for k in range(n_walls):
        t = float(hit_t[k])
        u = k / max(n_walls - 1, 1)
        pan = float(np.clip(hit_x[k] / 1.6, -0.75, 0.75))
        sc_i = int(u * (len(SCALE) - 2)) + (k % 2)
        m = SCALE[min(sc_i, len(SCALE) - 1)]
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g, t, gain=0.28 + 0.10 * u, pan=pan)
        add_wrap(buf, pitch_shift(mar4, (m - 12) - 60), t, gain=0.24, pan=-pan * 0.4)
        if k % 3 == 0:
            bm = [45, 47, 49, 50, 52, 54][min(k // 3, 5)]
            add_wrap(buf, pitch_shift(mar2, bm - 36), t, gain=0.28, pan=0.0)

    # 2. THE CORNER HIT (t = t_corner): EUPHORIC A-MAJOR-9TH FANFARE + CONFETTI SHIMMER!!
    fanfare = [57, 64, 69, 73, 76, 80, 81, 83, 85, 88, 93]
    for j, fm in enumerate(fanfare):
        tj = t_corner + j * 0.024
        pan_j = -0.55 + 1.10 * (j / (len(fanfare) - 1))
        g = pitch_shift(glock5 if fm < 80 else glock6, fm - (72 if fm < 80 else 84))
        add_wrap(buf, g, tj, gain=0.30, pan=pan_j)
        add_wrap(buf, bell(440 * 2 ** ((fm - 69) / 12), 2.2), tj, gain=0.22, pan=pan_j * 0.5)
    for bm, pb in [(45, -0.18), (52, +0.18)]:
        add_wrap(buf, pitch_shift(mar2, bm - 36), t_corner, gain=0.45, pan=pb)
        add_wrap(buf, bell(440 * 2 ** ((bm - 69) / 12), 2.5), t_corner, gain=0.25, pan=0.0)

    # Sparkling confetti crystal rain right after impact (t_corner + 0.35 -> t_return0)
    rng = np.random.default_rng(42)
    for k in range(18):
        tk = t_corner + 0.32 + k * 0.072
        sm = int(rng.choice([76, 81, 83, 85, 88, 93]))
        g = pitch_shift(glock6, sm - 84)
        L = min(len(g), int(0.42 * SR))
        add_wrap(buf, g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.14 * SR)), tk, gain=0.14 * (1.0 - 0.03 * k), pan=float(rng.uniform(-0.7, 0.7)))

    # Smooth reset cadence at t_return0 -> t=0
    for k, rm in enumerate([81, 76, 73, 69]):
        add_wrap(buf, pitch_shift(glock5, rm - 72), t_return0 + k * 0.25, gain=0.16 * (1.0 - 0.14 * k), pan=0.3 - 0.2 * k)

    rev = np.zeros_like(buf)
    for d_ms, g_r in [(31, 0.22), (59, 0.16), (97, 0.11)]:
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
