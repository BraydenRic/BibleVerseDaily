"""Audio synthesizer for chopin/ — Chopin's Nocturne Op. 9 No. 2 in Eb Major (1832, public domain).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + velvety singing nocturne resonance:
- Authentic Chopin 12/8 left-hand bass-chord-chord waltz accompaniment (Eb -> G7 -> Cm -> Fm7 -> Bb7 -> Eb)
- Singing cantabile crystal melody (Bb4 -> G5 -> F-G-F -> Eb5 -> Bb4 -> G5 -> C6!!)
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


def nocturne_voice(midi, dur=2.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.018)) * np.exp(-t / (0.44 * dur))
    y = (
        0.74 * np.sin(2 * np.pi * freq * t)
        + 0.20 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.55)
        + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.25)
    )
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    eig_s = float(d["eig_s"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # 1. Singing Chopin cantabile melody on crystal glockenspiel + warm felt-piano voice!
    for k in range(len(hit_t)):
        t = float(hit_t[k])
        m = int(hit_midi[k])
        pan = float(np.clip((m - 77) / 12.0, -0.50, 0.50))
        is_peak = (m >= 84 or k in (1, 5, 8, 12, 16))
        g = pitch_shift(glock5 if m < 82 else glock6, m - (72 if m < 82 else 84))
        L = min(len(g), int((1.9 if is_peak else 1.05) * SR))
        add_wrap(buf, g[:L], t, gain=0.40 if is_peak else 0.34, pan=pan)
        add_wrap(buf, nocturne_voice(m, dur=2.2 if is_peak else 1.25), t, gain=0.28 if is_peak else 0.22, pan=pan * 0.7)

    # 2. Classic Chopin 12/8 Left-Hand Bass-Chord-Chord Nocturne Accompaniment (12 groups of 3 eighths!)
    # Format: (start_eighth, bass_midi, chord1_midis, chord2_midis)
    LH_GROUPS = [
        (1,  39, [55, 58, 63], [55, 58, 63]),  # Eb major
        (4,  43, [53, 58, 62], [53, 58, 62]),  # Bb7/G -> G7 color
        (7,  48, [55, 60, 63], [55, 60, 63]),  # Cm
        (10, 46, [53, 58, 62], [53, 58, 62]),  # Bb7
        (13, 41, [56, 60, 63], [56, 60, 65]),  # Fm7 (under soaring C6!)
        (16, 46, [56, 58, 62], [56, 58, 62]),  # Bb7
        (19, 39, [55, 58, 63], [55, 58, 63]),  # Eb major
        (22, 46, [53, 56, 62], [53, 56, 62]),  # Bb7
        (25, 39, [55, 58, 63], [55, 58, 63]),  # Eb major home!
        (28, 44, [56, 60, 63], [56, 60, 63]),  # Ab major warm lift
        (31, 48, [55, 60, 63], [55, 60, 63]),  # Cm
        (34, 46, [53, 56, 62], [53, 58, 62]),  # Bb7 cadence back to Eb!
    ]
    for st, bm, ch1, ch2 in LH_GROUPS:
        tb = st * eig_s
        tc1 = (st + 1) * eig_s
        tc2 = (st + 2) * eig_s
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(1.4 * SR)], tb, gain=0.40, pan=-0.22)
        add_wrap(buf, nocturne_voice(bm + 12, dur=1.4), tb, gain=0.14, pan=-0.18)
        for j, cm in enumerate(ch1):
            mc = pitch_shift(mar4, cm - 60)
            add_wrap(buf, mc[:int(0.65 * SR)], tc1 + j * 0.010, gain=0.16, pan=(j - 1) * 0.16)
        for j, cm in enumerate(ch2):
            mc = pitch_shift(mar4, cm - 60)
            add_wrap(buf, mc[:int(0.55 * SR)], tc2 + j * 0.010, gain=0.13, pan=(j - 1) * 0.16)

    # Lush candlelit Parisian salon hall reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(37, 0.25), (71, 0.18), (119, 0.13), (189, 0.09)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 160) * decay
    mix = buf + wet * 0.48

    mix = np.tanh(mix * 1.18) / np.tanh(1.18)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
