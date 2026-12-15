"""Audio synthesizer for prism/ ("1 beam of light -> 7 pure colors").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + shimmering optical crystal resonance:
- Each of the 7 refracted rainbow beams launches with a crystal shimmer and chimes a pure C-Lydian
  ascending harmonic gemstone note (C5, D5, E5, F#5, G5, A5, B5) when it strikes its diamond bell!
- At T_FULL = 8.45 s: blazing 8-voice FULL SPECTRUM C-Lydian cathedral chord!
- Reverse rainbow arpeggio gently folds all 7 beams back into pure white light for an exact seamless loop!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Pure optical C-Lydian rainbow scale: Red=C5, Orange=D5, Gold=E5, Emerald=F#5, Cyan=G5, Sapphire=A5, Violet=B5!
RAINBOW_MIDI = [72, 74, 76, 78, 79, 81, 83]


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


def glass_drone(midi, dur=2.6):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.04)) * np.exp(-t / (0.44 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.45)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_full = float(d["t_full"])
    t_fold0 = float(d["t_fold0"])
    t_launch = d["t_launch"]
    t_hit = d["t_hit"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Pure white beam luminous crystal hum at t = 0.05 s
    add_wrap(buf, glass_drone(60, dur=1.8), 0.05, gain=0.14, pan=-0.35)
    add_wrap(buf, pitch_shift(mar2, 0)[:int(1.6 * SR)], 0.05, gain=0.28, pan=-0.25)

    # 2. All 7 rainbow refraction launches & gemstone diamond bell hits!
    for k in range(7):
        tl = float(t_launch[k])
        th = float(t_hit[k])
        m = RAINBOW_MIDI[k]
        pan_h = 0.20 + 0.08 * k

        # Soft prism glass launch ping
        ml = pitch_shift(mar4, m - 12 - 60)
        add_wrap(buf, ml[:int(0.55 * SR)], tl, gain=0.20, pan=-0.18)

        # Blazing gemstone diamond bell strike + sustained harmonic overtone!
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g[:int(1.8 * SR)], th, gain=0.40, pan=pan_h)
        g_oct = pitch_shift(glock6, (m + 12) - 84)
        add_wrap(buf, g_oct[:int(1.1 * SR)], th + 0.018, gain=0.16, pan=pan_h)
        add_wrap(buf, glass_drone(m - 12, dur=2.2), th, gain=0.13, pan=pan_h * 0.5)

        # Gentle rhythmic echo chime halfway to next beam to maintain silky momentum
        if k < 6:
            tm = th + 0.42
            gm = pitch_shift(glock5, m - 72)
            add_wrap(buf, gm[:int(0.55 * SR)], tm, gain=0.16, pan=-0.15 + 0.07 * k)

    # 3. T_FULL: FULL SPECTRUM!! All 7 rainbow colors blazing in a radiant C-Lydian cathedral chord!
    add_wrap(buf, pitch_shift(mar2, 0)[:int(2.2 * SR)], t_full, gain=0.60, pan=0.0)
    full_chord = [60, 64, 67, 72, 74, 76, 78, 79, 81, 83, 84]
    for j, m in enumerate(full_chord):
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g[:int(2.0 * SR)], t_full + j * 0.022, gain=0.26, pan=(j - 5.0) * 0.16)
    for m_p, amp in [(48, 0.15), (60, 0.12), (67, 0.10), (74, 0.08), (78, 0.07)]:
        add_wrap(buf, glass_drone(m_p, dur=2.3), t_full, gain=amp, pan=0.0)

    # 4. Graceful descending rainbow fold back into pure white light (Violet -> Red)
    for k in range(7):
        tf = t_fold0 + k * 0.12
        m = RAINBOW_MIDI[6 - k]
        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g[:int(0.65 * SR)], tf, gain=0.20, pan=(3.0 - k) * 0.14)

    # Lush crystalline optical hall shimmer (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(33, 0.25), (61, 0.18), (107, 0.13), (173, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 145) * decay
    mix = buf + wet * 0.48

    mix = np.tanh(mix * 1.25) / np.tanh(1.25)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
