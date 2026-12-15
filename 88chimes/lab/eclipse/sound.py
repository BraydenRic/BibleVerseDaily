"""Audio synthesizer for eclipse/ — "total solar eclipse in 12 seconds".

Awe-inspiring cosmic suspense build -> Diamond Ring crystal chime flash -> breathtaking
Totality E-minor-to-E-major celestial choir & glockenspiel corona bloom!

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


def cosmic_pad(midi, dur=3.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.25)) * np.exp(-t / (0.50 * dur))
    y = 0.72 * np.sin(2 * np.pi * freq * t) + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) + 0.08 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 1.2)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_diamond = float(d["t_diamond"])
    t_tot0 = float(d["t_tot0"])
    t_tot1 = float(d["t_tot1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Cosmic darkening suspense pulses as Moon approaches (0.30 -> 5.60s)
    SUSP = [
        (0.30, 40, [64, 71]), (1.60, 40, [67, 71]),
        (2.90, 38, [62, 69]), (4.20, 36, [60, 67, 71]),
    ]
    for tb, bm, notes in SUSP:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.4 * SR)], tb, gain=0.38, pan=0.0)
        add_wrap(buf, cosmic_pad(bm + 12, dur=2.2), tb, gain=0.082, pan=0.0)
        for j, m in enumerate(notes):
            g = pitch_shift(glock5, m - 72)
            add_wrap(buf, g[:int(1.6 * SR)], tb + j * 0.35, gain=0.20, pan=-0.35 + 0.35 * j)

    # 2. DIAMOND RING SHIMMER FLASH at t_diamond (5.85s)!
    for j, m in enumerate([76, 80, 83, 88, 92, 95]):
        g = pitch_shift(glock6, m - 84)
        add_wrap(buf, g[:int(1.8 * SR)], t_diamond + j * 0.032, gain=0.22, pan=-0.50 + 0.20 * j)

    # 3. TOTALITY — Breathtaking Radiant E-Major Celestial Corona Choir at t_tot0 (6.20s)!
    mb_t = pitch_shift(mar2, 40 - 36)  # deep cosmic E2
    add_wrap(buf, mb_t[:int(3.2 * SR)], t_tot0, gain=0.52, pan=0.0)
    for j, m in enumerate([52, 59, 64, 68, 71, 76, 80, 83, 88]):
        pan = -0.64 + 0.16 * j
        if m >= 64:
            g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
            add_wrap(buf, g[:int(2.6 * SR)], t_tot0 + j * 0.04, gain=0.19, pan=pan)
        if m <= 76:
            add_wrap(buf, cosmic_pad(m, dur=3.2), t_tot0, gain=0.088, pan=pan * 0.65)

    # Shimmering corona starlight glints during Totality (7.1..9.1s)
    for k, m in enumerate([88, 83, 80, 88, 92, 83]):
        g = pitch_shift(glock6, m - 84)
        add_wrap(buf, g[:int(1.2 * SR)], 7.15 + k * 0.36, gain=0.14, pan=0.55 * np.sin(k * 1.4))

    # 4. 3rd-contact Diamond Ring exit flash & quiet return [9.60 -> 11.75s]
    for j, m in enumerate([88, 83, 76, 71, 64]):
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.2 * SR)], t_tot1 + 0.25 + j * 0.32, gain=0.16 * (1.0 - 0.14 * j), pan=0.45 - 0.22 * j)

    wet = np.zeros_like(buf)
    for d_ms, decay in [(56, 0.32), (118, 0.24), (202, 0.18), (312, 0.13)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 220) * decay
    mix = buf + wet * 0.62

    mix = np.tanh(mix * 1.12) / np.tanh(1.12)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.85 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
