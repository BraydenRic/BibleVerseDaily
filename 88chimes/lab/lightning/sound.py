"""Audio synthesizer for lightning/ — "watch lightning find the shortest path".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + electric Tesla coil spark crackle & thunderous golden strike:
- Crisp high-voltage plasma tick-chimes snapping on each stepped leader branch downward
- Electric rising tension chord -> MASSIVE CRYSTALLINE THUNDERBOLT RETURN STROKE at t=7.25s!!
"""
import sys
from pathlib import Path
import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Electrifying A-minor -> A-major Picardy-third return-stroke lightning scale!
LEADER_SCALE = [69, 72, 74, 76, 79, 81, 84, 86, 88, 91, 93]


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


def electric_zap(rng, dur=0.065, freq=3400.0):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    noise = np.diff(rng.standard_normal(n).astype(np.float32), prepend=0.0)
    snap = noise * np.exp(-t / 0.012) * 0.22
    buzz = np.sin(2 * np.pi * freq * t) * np.exp(-t / 0.014) * 0.30
    return (snap + buzz).astype(np.float32)


def thunder_bloom(rng, dur=2.8):
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Deep resonant thunder sub-drop (110 Hz -> 38 Hz) + shimmering electric arc roar!
    f_sub = 38.0 + 75.0 * np.exp(-t / 0.065)
    sub = np.sin(2 * np.pi * np.cumsum(f_sub) / SR) * np.exp(-t / 0.55) * 0.65
    noise = rng.standard_normal(n).astype(np.float32)
    roar = np.convolve(noise, np.ones(18, dtype=np.float32) / 18.0, mode="same") * np.exp(-t / 0.65) * 0.25
    crackle = np.diff(noise, prepend=0.0) * np.exp(-t / 0.16) * 0.15
    return (sub + roar + crackle).astype(np.float32)


def power_pad(midi, dur=3.0):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.025)) * np.exp(-t / (0.45 * dur))
    y = 0.72 * np.sin(2 * np.pi * freq * t) + 0.28 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.7)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    seg_t0 = d["seg_t0"]
    seg_p1 = d["seg_p1"]
    seg_main = d["seg_main"]
    t_strike = float(d["t_strike"])
    t_hold1 = float(d["t_hold1"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    rng = np.random.default_rng(8872)
    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Stepped-leader crackling crystal chimes (main path + sparkling electric branch forks!)
    main_i = 0
    for i in range(len(seg_t0)):
        t0 = float(seg_t0[i])
        pan = float(np.clip(seg_p1[i, 0] / 1.8, -0.78, 0.78))
        if int(seg_main[i]) == 1:
            frac = main_i / 21.0
            m = LEADER_SCALE[min(len(LEADER_SCALE) - 1, int(frac * (len(LEADER_SCALE) - 1)))]
            g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
            add_wrap(buf, g[:int(0.8 * SR)], t0, gain=0.22 + 0.14 * frac, pan=pan)
            add_wrap(buf, electric_zap(rng, 0.06, 2800.0 + 1400.0 * frac), t0, gain=0.28, pan=pan)
            main_i += 1
        elif i % 3 == 0:
            add_wrap(buf, electric_zap(rng, 0.045, 4200.0), t0, gain=0.14, pan=pan)

    # 2. Rising Tesla bass pulse building tension right up to contact!
    for tb, bm in [(0.35, 45), (2.20, 45), (4.10, 48), (5.80, 52)]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.6 * SR)], tb, gain=0.34, pan=0.0)

    # 3. MAIN RETURN STROKE AT t_strike (7.25s) — MASSIVE THUNDER + RADIANT GOLDEN A-MAJOR POWER CHORD!!
    add_wrap(buf, thunder_bloom(rng, dur=2.9), t_strike, gain=0.72, pan=0.0)
    mb_hit = pitch_shift(mar2, 45 - 36)  # A2 thunder bass
    add_wrap(buf, mb_hit[:int(2.2 * SR)], t_strike, gain=0.52, pan=0.0)
    STRIKE_CHORD = [57, 64, 69, 73, 76, 81, 85, 88, 93]  # Blazing A Major 9th!
    for j, m in enumerate(STRIKE_CHORD):
        g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
        add_wrap(buf, g[:int(2.4 * SR)], t_strike + j * 0.024, gain=0.26, pan=-0.62 + 0.15 * j)
        if m <= 81:
            add_wrap(buf, power_pad(m, dur=2.8), t_strike, gain=0.12, pan=-0.45 + 0.14 * j)

    # 4. Quiet residual discharge spark as chamber resets cleanly
    add_wrap(buf, electric_zap(rng, 0.08, 2200.0), t_hold1 + 0.3, gain=0.14, pan=0.0)

    # Vast cathedral Tesla laboratory reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(41, 0.26), (83, 0.19), (143, 0.13), (221, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 180) * decay
    mix = buf + wet * 0.48

    mix = np.tanh(mix * 1.22) / np.tanh(1.22)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.86 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
