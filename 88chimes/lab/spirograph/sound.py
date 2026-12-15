"""Audio synthesizer for spirograph/ — "3 gears · 1 unbroken crystal mandala".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Swiss mechanical clockwork gear ticks + 12-petal crystalline A-major harp weaving into a lush 100% Mandala Chord!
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


def lace_pad(midi, dur=2.5):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.06)) * np.exp(-t / (0.45 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.6)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_draw0 = float(d["t_draw0"])
    t_draw1 = float(d["t_draw1"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 12 crystal petals of the spirograph -> 60 crisp harmonic gear notes (5 notes per petal!)
    SCALE = [64, 66, 69, 71, 73, 76, 78, 81, 83, 85, 88]  # A major pentatonic / Lydian
    for k in range(60):
        u_lin = k / 59.0
        tk = t_draw0 + (t_draw1 - t_draw0) * (u_lin ** (1.0 / 1.08))
        # Petal-wave pitch contour (rises on outer apex, dips on inner cusp!)
        petal_ph = (k % 5)
        base_i = min(5, k // 10)
        m = SCALE[min(len(SCALE) - 1, base_i + petal_ph)]
        pan = 0.62 * np.cos(2.0 * np.pi * k / 12.0)

        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.0 * SR)], tk, gain=0.16 + 0.05 * u_lin, pan=pan)
        # Tactile wooden gear-tooth click every note!
        mc = pitch_shift(mar4, (m - 12) - 60)[:int(0.14 * SR)]
        add_wrap(buf, mc, tk, gain=0.14, pan=pan * 0.6)

    # 5 orbit bass blooms (A -> D -> F#m -> E -> A MAJ9!)
    for orb_i, bm in enumerate([45, 50, 42, 40]):
        tq = t_draw0 + (t_draw1 - t_draw0) * ((orb_i / 5.0) ** (1.0 / 1.08))
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.9 * SR)], tq, gain=0.34, pan=0.0)

    # 100% MANDALA COMPLETE BLOOM at t_draw1 (8.40s)!
    mb_fin = pitch_shift(mar2, 45 - 36)
    add_wrap(buf, mb_fin[:int(2.4 * SR)], t_draw1, gain=0.50, pan=0.0)
    for j, m in enumerate([64, 69, 73, 76, 80, 81, 85, 88, 93]):
        pan = -0.60 + 0.15 * j
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(2.2 * SR)], t_draw1 + j * 0.030, gain=0.22, pan=pan)
        if m <= 81:
            add_wrap(buf, lace_pad(m, dur=2.3), t_draw1, gain=0.09, pan=pan * 0.65)

    # Crisp unwind zip [10.50 -> 11.75s]
    for j, m in enumerate([88, 85, 81, 76, 73, 69, 64]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(0.65 * SR)], t_hold1 + j * 0.16, gain=0.12 * (1.0 - 0.09 * j), pan=0.46 - 0.15 * j)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(35, 0.25), (73, 0.18), (131, 0.12), (205, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 150) * decay
    mix = buf + wet * 0.46

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
