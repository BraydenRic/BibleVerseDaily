"""Audio synthesizer for fit/ ("25 crystal blocks · zero gaps" — Gemstone Tetris Quad-Clear!).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba tactile block-lock chimes climbing through G-Major,
a suspended shimmering anticipation swell as THE GOLDEN LONG BAR descends, then an explosive
G-Major-9th Quad-Clear fanfare + crisp 10-row crystal line-clear sweep!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

SCALE = [62, 64, 67, 69, 71, 74, 76, 79, 81, 83, 86, 88]   # Bright joyful G-Major pentatonic!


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
         + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.18)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.09))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    lock_t = d["lock_t"]
    mino_target = d["mino_target"]
    t_last = float(d["t_last_lock"])
    t_clear0 = float(d["t_clear0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Satisfying tactile wooden-crystal lock-in thock + rising chime for Pieces 0..23!
    for pid in range(24):
        t = float(lock_t[pid])
        u = pid / 23.0
        px = float(np.mean(mino_target[pid * 4:(pid + 1) * 4, 0]))
        pan = float(np.clip(px / 1.8, -0.72, 0.72))
        sc_i = int(u * (len(SCALE) - 3)) + (pid % 3)
        m = SCALE[min(sc_i, len(SCALE) - 1)]

        # Crisp marimba tactile "thock" + crystalline chime ping!
        add_wrap(buf, pitch_shift(mar4, (m - 12) - 60), t, gain=0.30, pan=pan * 0.7)
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g, t, gain=0.22 + 0.08 * u, pan=pan)
        if pid % 4 == 0:
            bm = [43, 45, 47, 48, 50, 52][min(pid // 4, 5)]
            add_wrap(buf, pitch_shift(mar2, bm - 36), t, gain=0.28, pan=0.0)

    # 2. Shimmering anticipation trill as THE GOLDEN LONG BAR glides down into the 4-trench (t_last - 0.65 -> t_last)!
    for k, am in enumerate([74, 78, 81, 83, 86]):
        tk = t_last - 0.62 + k * 0.115
        g = pitch_shift(glock5 if am < 80 else glock6, am - (72 if am < 80 else 84))
        L = min(len(g), int(0.45 * SR))
        add_wrap(buf, g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.16 * SR)), tk, gain=0.16 + 0.02 * k, pan=0.45)

    # 3. PIECE #25 LOCKS IN (t_last = 8.85 s): EUPHORIC G-MAJOR-9TH QUAD-CLEAR FANFARE!!
    fanfare = [55, 62, 67, 71, 74, 78, 79, 81, 83, 86, 91]
    for j, fm in enumerate(fanfare):
        tj = t_last + j * 0.022
        pj = -0.60 + 1.20 * (j / (len(fanfare) - 1))
        g = pitch_shift(glock5 if fm < 80 else glock6, fm - (72 if fm < 80 else 84))
        add_wrap(buf, g, tj, gain=0.28, pan=pj)
        add_wrap(buf, bell(440 * 2 ** ((fm - 69) / 12), 2.1), tj, gain=0.22, pan=pj * 0.5)
    for bm, pb in [(43, -0.18), (50, +0.18)]:
        add_wrap(buf, pitch_shift(mar2, bm - 36), t_last, gain=0.44, pan=pb)

    # 4. Crisp 10-row ascending crystal line-clear sweep at t_clear0 = 10.55 s!
    clear_notes = [67, 69, 71, 74, 76, 79, 81, 83, 86, 91]
    for row, cm in enumerate(clear_notes):
        tk = t_clear0 + row * 0.075
        g = pitch_shift(glock5 if cm < 80 else glock6, cm - (72 if cm < 80 else 84))
        L = min(len(g), int(0.42 * SR))
        add_wrap(buf, g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.14 * SR)), tk, gain=0.18, pan=-0.5 + 0.11 * row)

    rev = np.zeros_like(buf)
    for d_ms, g_r in [(31, 0.22), (59, 0.16), (97, 0.10)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.18)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.82 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
