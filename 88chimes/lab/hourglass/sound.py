"""Audio synthesizer for hourglass/ ("600 crystal grains · wait for the last grain").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + delicate crystalline sand-pearl cascade:
- Sparkling rapid crystal-bead tinkles cascading steadily through the glass neck (G-Major Lydian!)
- Sudden breathless hush for the final golden grain hanging on the waist -> blazing G-Major-9th TIME'S UP chime!
- Silky smooth ascending harmonic swoosh as the entire 3D golden hourglass flips 180° upside-down!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Shimmering G-Major / Lydian crystal sand scale
SCALE = [67, 69, 71, 73, 74, 76, 78, 79, 81, 83, 85, 86, 88, 90, 91, 95]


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


def bell_pad(midi, dur=2.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.03)) * np.exp(-t / (0.42 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.35)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_last = float(d["t_last"])
    t_flip0 = float(d["t_flip0"])
    t_pass = d["t_pass"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Crystalline sand-grain tinkles sampled every 6th grain (100 musical sparkles from 0.16s -> 8.28s!)
    for idx_k, gi in enumerate(range(0, len(t_pass) - 1, 6)):
        tp = float(t_pass[gi])
        u = gi / max(1, len(t_pass) - 2)
        sc_i = int(u * (len(SCALE) - 4)) + (idx_k % 4)
        m = SCALE[min(sc_i, len(SCALE) - 1)]
        pan = float(0.55 * np.sin(idx_k * 0.95))
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        L = min(len(g), int(0.32 * SR))
        g = g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.14 * SR))
        add_wrap(buf, g, tp, gain=0.22, pan=pan)
        if idx_k % 4 == 0:
            mb = pitch_shift(mar4, m - 12 - 60)
            add_wrap(buf, mb[:int(0.38 * SR)], tp, gain=0.20, pan=-pan * 0.5)

    # 2. Suspenseful double-heartbeat tick while Grain #600 hangs at the glass neck (8.42s, 8.68s)
    for k, th in enumerate([8.42, 8.68]):
        gh = pitch_shift(glock6, [83, 86][k] - 84)
        add_wrap(buf, gh[:int(0.45 * SR)], th, gain=0.32, pan=(-0.20 if k == 0 else 0.20))

    # 3. T_LAST = 8.95 s: LAST GRAIN DROPS -> TIME'S UP!! Blazing G-Major-9th cathedral chime!
    add_wrap(buf, pitch_shift(mar2, 7)[:int(2.0 * SR)], t_last, gain=0.58, pan=0.0)   # Deep G2!
    for j, m in enumerate([67, 71, 74, 78, 81, 83, 86, 91]):
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g[:int(1.8 * SR)], t_last + j * 0.022, gain=0.28, pan=(j - 3.5) * 0.20)
    for m_p, amp in [(55, 0.16), (67, 0.13), (71, 0.10), (74, 0.09), (81, 0.07)]:
        add_wrap(buf, bell_pad(m_p, dur=2.2), t_last, gain=amp, pan=0.0)

    # 4. Smooth 180° hourglass flip arpeggio swoosh (t_flip0 -> dur - 0.16)
    flip_notes = [67, 71, 74, 78, 79, 83, 86, 91]
    for k, m in enumerate(flip_notes):
        tf = t_flip0 + k * 0.19
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g[:int(0.65 * SR)], tf, gain=0.24, pan=(k - 3.5) * 0.18)

    # Warm crystalline glass hall shimmer (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(31, 0.24), (59, 0.17), (103, 0.12), (169, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 140) * decay
    mix = buf + wet * 0.45

    mix = np.tanh(mix * 1.45) / np.tanh(1.45)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
