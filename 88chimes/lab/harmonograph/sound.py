"""Audio synthesizer for harmonograph/ — "watch 2 pendulums draw pure harmony".

Pure Perfect-Fifth (3:2) Pythagorean chime spiral on CC0 VSCO2 Glockenspiel + Marimba!

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>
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


def crystal_drone(midi, dur=2.6):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.22)) * np.exp(-t / (0.46 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 1.5 * t) * np.exp(-t / 1.1)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_draw0 = float(d["t_draw0"])
    t_draw1 = float(d["t_draw1"])
    t_hold_end = float(d["t_hold_end"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Stacked Perfect Fifths (3:2 ratio!): C -> G -> D -> A -> E -> B -> F# (C Lydian open harmony!)
    FIFTHS = [60, 67, 74, 72, 79, 76, 81, 83, 86, 88, 91, 93]

    # 1. Pendulum release warm C2 + G2 fifth anchor
    for bm, td, p in [(36, 0.15, -0.2), (43, 0.45, 0.2)]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.4 * SR)], td, gain=0.34, pan=p)

    # 2. 48 Hypnotic 3:2 polyrhythmic pendulum chimes (Left = 2-cycle, Right = 3-cycle!)
    n_l = 24
    for k in range(n_l):
        u = k / (n_l - 1)
        tk = t_draw0 + (t_draw1 - t_draw0) * u
        m = FIFTHS[min(len(FIFTHS) - 1, (k // 2) % len(FIFTHS))]
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.4 * SR)], tk, gain=0.16 + 0.05 * u, pan=-0.52)
        if k % 3 == 0:
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.95 * SR)], tk, gain=0.17, pan=-0.35)

    n_r = 36
    for k in range(n_r):
        u = k / (n_r - 1)
        tk = t_draw0 + (t_draw1 - t_draw0) * u
        m = FIFTHS[min(len(FIFTHS) - 1, 2 + ((k // 3) % (len(FIFTHS) - 2)))]
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.2 * SR)], tk, gain=0.14 + 0.04 * u, pan=0.52)

    # Warm bass shifts along draw
    for tb, bm in [(3.00, 41), (5.70, 43)]:  # F2 -> G2 -> resolves to C2!
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.4 * SR)], tb, gain=0.36, pan=0.0)

    # 3. 100% PURE HARMONY BLOOM at t_draw1 (8.40s) — Cmaj9(#11) stacked-fifths crystal chord!
    mb_f = pitch_shift(mar2, 36 - 36)
    add_wrap(buf, mb_f[:int(2.8 * SR)], t_draw1, gain=0.48, pan=0.0)
    for j, m in enumerate([60, 67, 72, 74, 79, 83, 86, 91]):
        pan = -0.60 + 0.17 * j
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(2.4 * SR)], t_draw1 + j * 0.038, gain=0.20, pan=pan)
        if m <= 79:
            add_wrap(buf, crystal_drone(m, dur=2.5), t_draw1, gain=0.082, pan=pan * 0.6)

    # 4. Graceful descending fifths return [10.30 -> 11.75s]
    for j, m in enumerate([86, 79, 74, 67, 60]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.0 * SR)], t_hold_end + j * 0.28, gain=0.14 * (1.0 - 0.12 * j), pan=0.40 - 0.20 * j)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(46, 0.30), (98, 0.22), (168, 0.16), (262, 0.11)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 190) * decay
    mix = buf + wet * 0.56

    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
