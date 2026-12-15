"""Audio synthesizer for galaxy/ ("watch 1,000 stars form a galaxy").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + majestic cosmic Lydian star-birth orchestra:
- Sparse twinkling newborn star chimes accelerating into sweeping orbital arpeggios as the spiral arms
  wind together -> colossal blazing D-Lydian Cosmic Galaxy Chord right at T_BORN = 8.45 s!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Vast cosmic D-Lydian scale (D, E, F#, G#, A, B, C#)
SCALE = [62, 64, 66, 68, 69, 71, 73, 74, 76, 78, 80, 81, 83, 85, 86, 90]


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


def nebula_pad(midi, dur=2.8):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.08)) * np.exp(-t / (0.46 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.5)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_born = float(d["t_born"])
    t_disp0 = float(d["t_disp0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Accelerating swirling star-birth chimes climbing smoothly toward T_BORN = 8.45 s!
    t = 0.10
    k = 0
    while t < t_born - 0.05:
        u = t / t_born
        dt = 0.24 * ((1.0 - 0.72 * u) ** 1.25)
        sc_i = int(u * (len(SCALE) - 5)) + (k % 5)
        m = SCALE[min(sc_i, len(SCALE) - 1)]
        pan = float(0.68 * np.sin(k * 0.85 + u * 6.0))
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        L = min(len(g), int(0.55 * SR))
        g = g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.24 * SR))
        add_wrap(buf, g, t, gain=0.26 - 0.04 * u, pan=pan)
        if k % 4 == 0:
            mb = pitch_shift(mar4, m - 12 - 60)
            add_wrap(buf, mb[:int(0.55 * SR)], t, gain=0.20, pan=-pan * 0.5)
        t += max(0.052, dt)
        k += 1

    # 2. Warm cosmic swells building at 0.05s, 3.0s, 5.8s
    for ts, bm, pms in [
        (0.05, 38, [50, 57]),
        (3.00, 45, [57, 64, 66]),
        (5.80, 42, [54, 62, 69]),
    ]:
        add_wrap(buf, pitch_shift(mar2, bm - 36)[:int(1.8 * SR)], ts, gain=0.38, pan=0.0)
        for pm in pms:
            add_wrap(buf, nebula_pad(pm, dur=2.6), ts, gain=0.09, pan=0.0)

    # 3. T_BORN = 8.45 s: 100% GALAXY BORN!! Colossal blazing D-Lydian Cosmic Symphony!
    add_wrap(buf, pitch_shift(mar2, 2)[:int(2.4 * SR)], t_born, gain=0.62, pan=0.0)
    for j, m in enumerate([62, 66, 69, 73, 74, 76, 78, 80, 81, 86, 90]):
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g[:int(2.1 * SR)], t_born + j * 0.020, gain=0.25, pan=(j - 5.0) * 0.16)
    for m_p, amp in [(50, 0.16), (62, 0.13), (66, 0.10), (69, 0.09), (74, 0.07), (80, 0.06)]:
        add_wrap(buf, nebula_pad(m_p, dur=2.6), t_born, gain=amp, pan=0.0)

    # 4. Silky stardust dispersion back to frame-0 nebula (t_disp0 -> dur - 0.16)
    for k, m in enumerate([86, 81, 78, 74, 71, 69, 66, 62]):
        td = t_disp0 + k * 0.17
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g[:int(0.60 * SR)], td, gain=0.20, pan=(3.5 - k) * 0.18)

    # Deep intergalactic concert shimmer (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(37, 0.26), (71, 0.19), (119, 0.14), (191, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 160) * decay
    mix = buf + wet * 0.50

    mix = np.tanh(mix * 1.38) / np.tanh(1.38)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
