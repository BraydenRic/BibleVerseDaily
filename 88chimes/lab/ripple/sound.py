"""Audio synthesizer for ripple/ ("3 waves · wait for interference").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba synced directly to the 1.5 Hz triple-wave harmonic superposition:
- 0..3 s: 1 pure pulsing wave note (C5 + C3 marimba pulse!)
- 3..6 s: 2nd wave joins in a shimmering perfect-fifth dyad (C5 + G5 alternating interference!)
- 6..10.35 s: 3rd wave locks in creating a full sparkling C-Major-9th constructive interference shimmer!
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


def wave_pad(midi, dur=2.6):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.05)) * np.exp(-t / (0.45 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.4)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_src2 = float(d["t_src2"])
    t_src3 = float(d["t_src3"])
    t_fade0 = float(d["t_fade0"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 18 exact wave cycles over 12.00 s (period = 0.66667 s)!
    PERIOD = dur / 18.0
    for c in range(18):
        tc = c * PERIOD
        # Source 1 (always active): serene C5 pulse + deep C3 marimba wave
        g1 = pitch_shift(glock5, 0)
        add_wrap(buf, g1[:int(0.85 * SR)], tc, gain=0.30, pan=0.0)
        m1 = pitch_shift(mar4, 0)
        add_wrap(buf, m1[:int(0.65 * SR)], tc, gain=0.22, pan=0.0)

        # Source 2 (active 3.00 -> 10.6 s): G5 fifth ripple offset by 1/3 period!
        if t_src2 <= tc < t_fade0 + 0.5:
            g2 = pitch_shift(glock5, 7)
            add_wrap(buf, g2[:int(0.75 * SR)], tc + PERIOD * 0.333, gain=0.28, pan=-0.42)
            m2 = pitch_shift(mar4, 7)
            add_wrap(buf, m2[:int(0.55 * SR)], tc + PERIOD * 0.333, gain=0.20, pan=-0.35)

        # Source 3 (active 6.00 -> 10.5 s): E6 + D6 constructive interference triad!
        if t_src3 <= tc < t_fade0 + 0.3:
            m_note = 88 if (c % 2 == 0) else 86
            g3 = pitch_shift(glock6, m_note - 84)
            add_wrap(buf, g3[:int(0.75 * SR)], tc + PERIOD * 0.667, gain=0.26, pan=+0.42)
            # Constructive harmonic shimmer burst on every crest when all 3 waves interfere!
            g4 = pitch_shift(glock6, 7 if (c % 2 == 0) else 4)
            add_wrap(buf, g4[:int(0.55 * SR)], tc + PERIOD * 0.167, gain=0.16, pan=float(0.5 * np.sin(c)))

    # Deep resonant marimba swells marking each new wave source drop!
    for ts, bm, chord in [
        (0.02,  36, [60, 72]),
        (t_src2, 43, [60, 67, 72, 79]),
        (t_src3, 36, [60, 64, 67, 71, 74, 76, 79, 84]),  # Full 3-wave constructive interference bloom!
    ]:
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.9 * SR)], ts, gain=0.50, pan=0.0)
        for j, cm in enumerate(chord):
            add_wrap(buf, wave_pad(cm - 12, dur=2.5), ts + j * 0.02, gain=0.10, pan=(j - 0.5 * (len(chord) - 1)) * 0.18)

    # Shimmering underwater crystal gallery hall (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(33, 0.25), (61, 0.18), (107, 0.13), (173, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 145) * decay
    mix = buf + wet * 0.48

    mix = np.tanh(mix * 1.32) / np.tanh(1.32)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
