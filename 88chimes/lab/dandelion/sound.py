"""Audio synthesizer for dandelion/ — "1 wish · 400 glowing golden seeds".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Dreamy golden twilight wind-chime cascade (exact 12.00s seamless loop):
- Gentle warm Gmaj9 opening while the dandelion glows in the breeze
- Sparkling ascending crystal chime glissando as the 400 golden seeds lift into the sky
- Soaring euphoric "WISH GRANTED" major-9th chord bloom -> delicate magical shimmer return!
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


def dream_pad(midi, dur=2.8):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.20)) * np.exp(-t / (0.46 * dur))
    y = 0.80 * np.sin(2 * np.pi * freq * t) + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_blow0 = float(d["t_blow0"])
    t_blow1 = float(d["t_blow1"])
    t_return0 = float(d["t_return0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Warm dreamy G Major Pentatonic / Lydian wish scale
    SCALE = [67, 69, 71, 74, 76, 78, 79, 81, 83, 86, 88, 91, 93]

    # 1. Opening tranquil glow (0.0 -> 1.95s)
    mb0 = pitch_shift(mar2, 43 - 36)  # G2
    add_wrap(buf, mb0[:int(2.4 * SR)], 0.15, gain=0.36, pan=0.0)
    for j, m in enumerate([67, 71, 74, 78]):
        add_wrap(buf, dream_pad(m, dur=2.6), 0.15 + j * 0.08, gain=0.075, pan=-0.35 + 0.22 * j)
        g = pitch_shift(glock5, m - 72)
        add_wrap(buf, g[:int(1.6 * SR)], 0.25 + j * 0.36, gain=0.17, pan=-0.32 + 0.22 * j)

    # 2. Sparkling golden seed lift-off breeze cascade (1.95 -> 7.45s, 72 airy crystal sparkles!)
    rng = np.random.default_rng(8902)
    for k in range(72):
        u = k / 71.0
        tk = t_blow0 + (t_blow1 - t_blow0) * (u ** 0.94)
        idx_s = min(len(SCALE) - 1, int(u * (len(SCALE) - 2)) + int(rng.integers(0, 3)))
        m = SCALE[min(len(SCALE) - 1, idx_s)]
        pan = -0.62 + 1.24 * u + float(rng.uniform(-0.18, 0.18))
        pan = float(np.clip(pan, -0.82, 0.82))
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.3 * SR)], tk, gain=0.14 + 0.06 * np.sin(u * np.pi), pan=pan)
        if k % 6 == 0:
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(1.0 * SR)], tk, gain=0.16, pan=pan * 0.6)

    # Warm bass harmonic drift during lift-off
    for tb, bm in [(2.2, 48), (4.8, 50), (7.45, 43)]:  # C3 -> D3 -> G2!
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.6 * SR)], tb, gain=0.44 if tb > 7 else 0.34, pan=0.0)

    # 3. WISH GRANTED soaring golden bloom at 7.45s!
    for j, m in enumerate([67, 71, 74, 78, 81, 83, 86, 91]):
        tj = 7.45 + j * 0.045
        pan = -0.60 + 0.17 * j
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(2.4 * SR)], tj, gain=0.22, pan=pan)
        if m <= 81:
            add_wrap(buf, dream_pad(m, dur=2.6), tj, gain=0.095, pan=pan * 0.7)

    # 4. Graceful magical coalescence shimmer [9.35 -> 11.7s]
    for j, m in enumerate([91, 86, 83, 79, 78, 74, 71, 67]):
        tj = t_return0 + j * 0.24
        g = pitch_shift(glock5 if m < 84 else glock6, m - (72 if m < 84 else 84))
        add_wrap(buf, g[:int(1.2 * SR)], tj, gain=0.14 * (1.0 - 0.06 * j), pan=0.52 - 0.14 * j)

    # Magical starlight reverb (seamless wrap!)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(47, 0.29), (97, 0.22), (167, 0.16), (263, 0.11)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 200) * decay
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
