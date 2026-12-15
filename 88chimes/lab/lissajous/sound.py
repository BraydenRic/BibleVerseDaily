"""Audio synthesizer for lissajous/ ("changing the ratio · 1:1 -> 5:4").

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Pure Just-Intonation Pythagorean Harmony directly mirroring the visual Lissajous ratios:
    1:1 Unison (C5+C5) -> 2:1 Octave (C5+C6) -> 3:2 Perfect Fifth (C5+G5)
    -> 4:3 Perfect Fourth (C5+F5) -> 5:4 Major Third (C5+E5+G5+C6 blazing radiant chord!)
Played on real CC0 VSCO2 Glockenspiel + Marimba + pure just-intonation sine resonance!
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


def pure_tone(freq, dur=2.2):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.035)) * np.exp(-t / (0.45 * dur))
    y = 0.78 * np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.40)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    # Exact Just-Intonation C4 = 261.6256 Hz -> C5 = 523.251 Hz!
    F_BASE = 261.6256
    # (t_lock, ratio_num, ratio_den, chord_semis_from_C5)
    INTERVALS = [
        (0.04, 1, 1, [0]),                 # 1:1 Unison (C5)
        (1.78, 2, 1, [0, 12]),             # 2:1 Octave (C5 + C6)
        (3.62, 3, 2, [0, 7, 12]),          # 3:2 Perfect Fifth (C5 + G5 + C6)
        (5.68, 4, 3, [0, 5, 12, 17]),      # 4:3 Perfect Fourth (C5 + F5 + C6 + F6)
        (7.82, 5, 4, [0, 4, 7, 12, 16, 19]),  # 5:4 Major Third -> full pure radiant C-Major harmony!!
    ]

    for idx_i, (tl, num, den, semis_list) in enumerate(INTERVALS):
        is_54 = (idx_i == 4)
        f1 = F_BASE
        f2 = F_BASE * (num / den)
        # Pure Just-Intonation interval voices (left = fundamental, right = exact mathematical harmonic!)
        add_wrap(buf, pure_tone(f1, dur=2.5 if is_54 else 1.6), tl, gain=0.18 if is_54 else 0.14, pan=-0.30)
        add_wrap(buf, pure_tone(f2, dur=2.5 if is_54 else 1.6), tl, gain=0.18 if is_54 else 0.14, pan=+0.30)
        if is_54:
            add_wrap(buf, pure_tone(F_BASE * 1.5, dur=2.5), tl, gain=0.11, pan=0.0)
            add_wrap(buf, pure_tone(F_BASE * 2.0, dur=2.5), tl, gain=0.10, pan=0.0)

        # Warm marimba anchor
        add_wrap(buf, pitch_shift(mar2, 0)[:int(1.8 * SR)], tl, gain=0.52 if is_54 else 0.34, pan=0.0)
        add_wrap(buf, pitch_shift(mar4, round(12.0 * np.log2(num / den)))[:int(1.1 * SR)], tl + 0.02, gain=0.26, pan=0.22)

        # Crystal glockenspiel interval chimes!
        for j, sm in enumerate(semis_list):
            g = pitch_shift(glock5 if sm < 10 else glock6, sm if sm < 10 else sm - 12)
            add_wrap(buf, g[:int((2.0 if is_54 else 1.2) * SR)], tl + j * 0.028, gain=0.30 if is_54 else 0.34, pan=(j - 0.5 * (len(semis_list) - 1)) * 0.25)

    # Shimmering crystal morph transitions between ratios (0.90, 2.75, 4.75, 6.85, 10.35)
    for tm, notes in [
        (0.90, [0, 4, 7, 12]),
        (2.75, [12, 9, 7, 4, 7]),
        (4.75, [7, 5, 4, 5, 7]),
        (6.85, [5, 7, 9, 11, 12, 16]),
        (10.35, [16, 12, 7, 4, 0]),
    ]:
        for k, sm in enumerate(notes):
            g = pitch_shift(glock5 if sm < 10 else glock6, sm if sm < 10 else sm - 12)
            add_wrap(buf, g[:int(0.45 * SR)], tm + k * 0.16, gain=0.18, pan=float(0.50 * np.sin(k * 1.1)))

    # Pure concert-hall shimmer (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(33, 0.25), (61, 0.18), (107, 0.13), (173, 0.08)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 145) * decay
    mix = buf + wet * 0.48

    mix = np.tanh(mix * 1.28) / np.tanh(1.28)
    peak = float(np.max(np.abs(mix)))
    if peak > 1e-6:
        mix *= 0.80 / peak
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(mix ** 2))) + 1e-12)
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(mix))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
