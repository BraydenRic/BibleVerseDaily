"""Audio synthesizer for freeze/ — "watch 1 drop freeze a crystal mirror" (Supercooled Ice Crystallization).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Crisp arctic glass-crackle glissando cascading across a shimmering B-major / F#-Lydian ice chord!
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


def ice_pad(midi, dur=2.8):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.14)) * np.exp(-t / (0.48 * dur))
    y = 0.80 * np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_hit = float(d["t_hit"])
    t_frozen = float(d["t_frozen"])
    t_thaw0 = float(d["t_thaw0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Shimmering crystalline F# Lydian arctic scale!
    SCALE = [66, 68, 70, 73, 75, 78, 80, 82, 85, 87, 90, 92, 94, 97]

    # 1. Still supercooled silence + 3 delicate falling droplet chimes before impact (0.2 -> 1.45s)
    for k, (tk, m) in enumerate([(0.25, 90), (0.68, 85), (1.10, 82)]):
        g = pitch_shift(glock6 if m >= 84 else glock5, m - (84 if m >= 84 else 72))
        add_wrap(buf, g[:int(1.2 * SR)], tk, gain=0.16, pan=0.0)

    # 2. NUCLEATION IMPACT AT t_hit (1.55s) — crisp crystalline SNAP!
    mb_hit = pitch_shift(mar2, 42 - 36)  # F#2
    add_wrap(buf, mb_hit[:int(2.2 * SR)], t_hit, gain=0.46, pan=0.0)
    for j, m in enumerate([78, 82, 85, 90]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.6 * SR)], t_hit + j * 0.015, gain=0.22, pan=-0.30 + 0.20 * j)

    # 3. 96 shimmering radial ice-crystallization crackle chimes sweeping outward [1.55 -> 7.60s]!
    rng = np.random.default_rng(10302)
    for k in range(96):
        u = k / 95.0
        tk = t_hit + (t_frozen - t_hit) * (u ** 0.90)
        # Climbing crystalline crackle!
        m = SCALE[min(len(SCALE) - 1, int(u * (len(SCALE) - 2)) + int(rng.integers(0, 3)))]
        pan = float(rng.uniform(-0.76, 0.76)) * (0.25 + 0.75 * u)
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(0.85 * SR)], tk, gain=0.11 + 0.05 * u, pan=pan)
        if k % 6 == 0:
            mc = pitch_shift(mar4, (m - 12 if m >= 72 else m) - 60)[:int(0.20 * SR)]
            add_wrap(buf, mc, tk, gain=0.14, pan=pan * 0.7)

    # 4. 100% FROZEN SOLID — Arctic F#maj9 Diamond Palace Chord at t_frozen (7.60s)!
    mb_f = pitch_shift(mar2, 42 - 36)
    add_wrap(buf, mb_f[:int(2.8 * SR)], t_frozen, gain=0.52, pan=0.0)
    for j, m in enumerate([66, 70, 73, 77, 78, 82, 85, 90, 94]):
        pan = -0.64 + 0.16 * j
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(2.4 * SR)], t_frozen + j * 0.032, gain=0.21, pan=pan)
        if m <= 82:
            add_wrap(buf, ice_pad(m, dur=2.6), t_frozen, gain=0.09, pan=pan * 0.65)

    # 5. Soft melting water-drop thaw [10.10 -> 11.75s]
    for j, m in enumerate([90, 85, 82, 78, 73, 70, 66]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(0.85 * SR)], t_thaw0 + j * 0.21, gain=0.13 * (1.0 - 0.10 * j), pan=0.45 - 0.15 * j)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(43, 0.29), (91, 0.22), (157, 0.16), (251, 0.11)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 185) * decay
    mix = buf + wet * 0.56

    mix = np.tanh(mix * 1.16) / np.tanh(1.16)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
