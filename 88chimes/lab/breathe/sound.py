"""Audio synthesizer for breathe/ ("stop scrolling · breathe with this").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Deeply calming, spa-level 4-2-4.5-1.5 ambient harmonic chime meditation using real CC0 VSCO2
Glockenspiel + Marimba + lush warm singing-bowl sine swell:
- INHALE (0–4s): gentle ascending C-Major-9th crystal harp bloom + rising warm harmonic bowl
- HOLD (4–6s): serene weightless shimmering overtone suspension
- EXHALE (6–10.5s): velvety descending resolution sighing smoothly to calm rest -> 0.0000 loop!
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


def singing_bowl(freq, dur=3.5):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.18)) * np.exp(-t / (0.42 * dur))
    y = (0.82 * np.sin(2 * np.pi * freq * t)
         + 0.14 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.8)
         + 0.04 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.4))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    breath = d["breath"]
    fps = int(d["fps"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Continuous velvety warm singing-bowl breath pad following exact breath(t) envelope!
    t_s = np.arange(N, dtype=np.float32) / SR
    b_env = np.interp(t_s * fps, np.arange(len(breath)), breath).astype(np.float32)
    # Pure C3 + G3 + D4 + E4 + B4 tranquil singing-bowl drone blooming gently with breath!
    for m, amp, ph_off in [(48, 0.12, 0.0), (55, 0.09, 0.5), (62, 0.07, 1.1), (64, 0.06, 1.7), (71, 0.04, 2.3)]:
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        # Integer cycles over 12.00 s for ZERO phase click at loop seam!
        f_cyc = round(f * dur) / dur
        wave = np.sin(2.0 * np.pi * f_cyc * t_s + ph_off)
        env = 0.18 + 0.82 * b_env
        buf[:, 0] += wave * env * amp * (0.9 + 0.1 * np.sin(ph_off))
        buf[:, 1] += wave * env * amp * (0.9 - 0.1 * np.sin(ph_off))

    # INHALE (0.10 -> 3.60 s): Gentle ascending C-Major-9th crystal harp notes!
    inhale_notes = [(0.15, 60, -0.45), (0.80, 64, -0.25), (1.45, 67, 0.0), (2.10, 71, +0.25), (2.75, 74, +0.42), (3.40, 79, 0.0)]
    for t, m, p in inhale_notes:
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g, t, gain=0.18, pan=p)
        add_wrap(buf, pitch_shift(mar4, (m - 12) - 60), t, gain=0.14, pan=-p * 0.4)
        add_wrap(buf, singing_bowl(440 * 2 ** ((m - 69) / 12), 2.8), t, gain=0.16, pan=p * 0.5)
    add_wrap(buf, pitch_shift(mar2, 36 - 36), 0.15, gain=0.22, pan=0.0)

    # HOLD (4.00 s): Ethereal crystalline high shimmer at peak bloom
    add_wrap(buf, pitch_shift(glock6, 84 - 84), 4.05, gain=0.16, pan=-0.28)
    add_wrap(buf, pitch_shift(glock6, 88 - 84), 4.85, gain=0.14, pan=+0.28)

    # EXHALE (6.10 -> 10.00 s): Velvety descending sigh back into deep calm!
    exhale_notes = [(6.10, 79, +0.40), (6.85, 76, +0.20), (7.60, 74, 0.0), (8.35, 71, -0.20), (9.10, 67, -0.38), (9.85, 64, 0.0)]
    for t, m, p in exhale_notes:
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g, t, gain=0.15, pan=p)
        add_wrap(buf, singing_bowl(440 * 2 ** ((m - 69) / 12), 3.0), t, gain=0.14, pan=p * 0.5)
    add_wrap(buf, pitch_shift(mar2, 43 - 36), 6.10, gain=0.20, pan=0.0)

    # Ultra-lush circular spa cathedral reverb -> zero seam!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(43, 0.26), (79, 0.20), (127, 0.15), (181, 0.10)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.05)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.78 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
