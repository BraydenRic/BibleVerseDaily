"""Audio synthesizer for solar/ — "all 8 planets aligning · once in 175 years".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + majestic Music of the Spheres planetary harmonics:
- Each of the 8 planets rings its harmonic overtone whenever it crosses the alignment meridian (theta = pi/2),
  weaving a hypnotic polyrhythmic planetary symphony that CONVERGES INTO ONE MASSIVE 8-PLANET
  UNISON SYZYGY CHORD RIGHT AT t = 9.12s!!
"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# 8 Celestial Music-of-the-Spheres pitches (Neptune deep -> Mercury sparkling high, Cmaj13#11!)
PLANET_MIDIS = [88, 84, 81, 79, 76, 74, 72, 67]  # Mercury(0)=E6 .. Neptune(7)=G4!
CYCLES = [8, 7, 6, 5, 4, 3, 2, 1]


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


def cosmic_pad(midi, dur=3.5):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.12)) * np.exp(-t / (0.45 * dur))
    y = 0.68 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.8) + 0.10 * np.sin(2 * np.pi * (freq * 1.003) * t)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_align = float(d["t_align"])
    p_pos = d["p_pos"]  # (720, 8, 3)

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Detect exact meridian crossings (x crossing 0 while z > 0) for each of the 8 planets!
    for k in range(8):
        m = PLANET_MIDIS[k]
        pan = -0.58 + 1.16 * (k / 7.0)
        xs = p_pos[:, k, 0]
        zs = p_pos[:, k, 2]
        for f in range(len(xs)):
            f_prev = (f - 1) % len(xs)
            # Crossing meridian from +X to -X (counterclockwise) while in upper half (z > -0.04)!
            if xs[f_prev] > 0.0 and xs[f] <= 0.0 and zs[f] > -0.04:
                tc = f / 60.0
                # Skip duplicates super close to t_align (handled by grand syzygy chord!)
                if abs(tc - t_align) < 0.25:
                    continue
                g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
                add_wrap(buf, g[:int(1.2 * SR)], tc, gain=0.18 + 0.02 * (7 - k), pan=pan)
                if k >= 4:
                    mc = pitch_shift(mar4, (m - 12) - 60)
                    add_wrap(buf, mc[:int(0.75 * SR)], tc, gain=0.16, pan=pan * 0.6)

    # 2. Warm solar orbital bass pulse
    for tb, bm in [(0.0, 48), (3.0, 45), (6.0, 43)]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.4 * SR)], tb, gain=0.38, pan=0.0)
        add_wrap(buf, cosmic_pad(bm + 12, dur=3.2), tb, gain=0.14, pan=0.0)

    # 3. GRAND 8-PLANET ALIGNMENT AT t_align (9.12s): MASSIVE 8-VOICE SYZYGY CATHEDRAL CHORD!!
    mb_a = pitch_shift(mar2, 48 - 36)  # Deep C3 solar resonance
    add_wrap(buf, mb_a[:int(2.8 * SR)], t_align, gain=0.56, pan=0.0)
    for k, m in enumerate(PLANET_MIDIS):
        pan = -0.62 + 1.24 * (k / 7.0)
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(2.6 * SR)], t_align + k * 0.018, gain=0.26, pan=pan)
        add_wrap(buf, cosmic_pad(m - 12 if m >= 79 else m, dur=3.0), t_align, gain=0.11, pan=pan * 0.7)

    # Vast deep-space planetarium dome reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(47, 0.28), (97, 0.21), (163, 0.15), (241, 0.10)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 210) * decay
    mix = buf + wet * 0.56

    mix = np.tanh(mix * 1.16) / np.tanh(1.16)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
