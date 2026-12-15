"""Audio synthesizer for vortex/ ("120 marbles vs the golden funnel").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba synced directly to all 120 funnel throat plunges:
- Swirling glass-marble rolling hum beneath accelerating crystalline throat plinks (D-Major Lydian!)
- High-speed 4-lap final gold marble whip -> blazing D-Major-9th crystal chord at T_ZERO!
- Sparkling ascending fountain harp rebirth looping seamlessly back to t = 0!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Radiant D-Major / Lydian harmonic scale for rising vortex cascade!
SCALE = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88, 90, 93, 95, 98]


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


def crystal_pad(freq, dur=2.2):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.03)) * np.exp(-t / (0.38 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.3)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_zero = float(d["t_zero"])
    t_f0 = float(d["t_fountain0"])
    t_drop = d["t_drop"]
    drop_pan = d["drop_pan"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Warm swirling marimba pulse while outer ring orbits into the funnel (0.12 -> 1.90 s)
    for k in range(10):
        t = 0.12 + k * 0.18
        m = SCALE[k % 6] - 12
        g = pitch_shift(mar4, m - 60)
        add_wrap(buf, g[:int(0.42 * SR)], t, gain=0.22, pan=float(0.55 * np.sin(k * 0.85)))

    # 2. All 119 marble plunges synced directly to t_drop[0..118] with rising scale & stereo swirl!
    n_main = len(t_drop) - 1
    for i in range(n_main):
        td = float(t_drop[i])
        u = i / max(1, n_main - 1)
        sc_i = int(u * (len(SCALE) - 4)) + (i % 4)
        m = SCALE[min(sc_i, len(SCALE) - 1)]
        pan = float(drop_pan[i])
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        L = min(len(g), int(0.40 * SR))
        g = g[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.16 * SR))
        # Subtle density taper so fast middle cascade stays sparkling & never muddy!
        gain = 0.36 - 0.08 * u
        add_wrap(buf, g, td, gain=gain, pan=pan)
        if i % 3 == 0:
            m_low = pitch_shift(mar4, m - 12 - 60)
            L2 = min(len(m_low), int(0.28 * SR))
            add_wrap(buf, m_low[:L2], td, gain=0.22, pan=-pan * 0.5)

    # 3. Dramatic final golden marble solo throat whip (5 blazing accelerating chimes into T_ZERO!)
    whip_ts = np.linspace(float(t_drop[n_main - 1]) + 0.11, t_zero - 0.07, 5)
    whip_notes = [78, 81, 83, 86, 90]
    for k, (wt, wm) in enumerate(zip(whip_ts, whip_notes)):
        g = pitch_shift(glock6, wm - 84)
        L = min(len(g), int(0.45 * SR))
        add_wrap(buf, g[:L], float(wt), gain=0.34 + 0.03 * k, pan=float(0.75 * np.sin(k * 1.9)))

    # 4. T_ZERO: VORTEX CLEARED!! Radiant D-Major-9th crystal fountain explosion!
    add_wrap(buf, pitch_shift(mar2, 2)[:int(1.8 * SR)], t_zero, gain=0.58, pan=0.0)   # Deep D2!
    for j, m in enumerate([62, 66, 69, 73, 76, 78, 81, 86]):
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g[:int(1.6 * SR)], t_zero + j * 0.020, gain=0.30, pan=(j - 3.5) * 0.22)
    for freq, amp in [(146.83, 0.16), (293.66, 0.13), (369.99, 0.10), (440.00, 0.09), (659.25, 0.07)]:
        add_wrap(buf, crystal_pad(freq, dur=2.2), t_zero, gain=amp, pan=0.0)

    # 5. Sparkling ascending champagne-fountain rebirth harp sweep (t_f0 -> dur - 0.18)
    reb_notes = [62, 66, 69, 74, 78, 81, 86, 90, 93, 98]
    for k, m in enumerate(reb_notes):
        tr = t_f0 + k * 0.16
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        add_wrap(buf, g[:int(0.55 * SR)], tr, gain=0.22, pan=(k - 4.5) * 0.16)

    # Warm stereo hall shimmer (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(31, 0.24), (59, 0.17), (103, 0.12), (167, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 140) * decay
    mix = buf + wet * 0.45

    mix = np.tanh(mix * 1.65) / np.tanh(1.65)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
