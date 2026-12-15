"""Audio synthesizer for tesseract/ — "this is what a 4D hypercube looks like".

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + Interstellar-inspired sci-fi 4D glass arpeggio:
- Hypnotic 4-beat symmetrical dimensional chime sequence shifting smoothly through inside-out inversions
  at 90°, 180°, 270°, 360° with deep cosmic space-organ resonance!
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


def cosmic_organ(midi, dur=3.2):
    freq = 440.0 * (2.0 ** ((midi - 69) / 12.0))
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.12)) * np.exp(-t / (0.48 * dur))
    y = (
        0.58 * np.sin(2 * np.pi * freq * t)
        + 0.26 * np.sin(2 * np.pi * freq * 2.0 * t)
        + 0.16 * np.sin(2 * np.pi * freq * 1.5 * t) * np.exp(-t / 0.9)
    )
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

    # 4 Symmetrical 4D Quadrants (0..3s -> 90°, 3..6s -> 180°, 6..9s -> 270°, 9..12s -> 360°!)
    # Interstellar-style A-minor -> Fmaj7 -> Cmaj7 -> G6 cyclical wonder arpeggio!
    QUADS = [
        (0.0, 45, [69, 72, 76, 81, 84, 88, 84, 81]),  # Am (0° -> 90°)
        (3.0, 41, [65, 69, 72, 76, 81, 84, 81, 76]),  # Fmaj7 (90° INSIDE-OUT!)
        (6.0, 48, [64, 67, 72, 76, 79, 84, 79, 76]),  # Cmaj7 (180° INVERTED!)
        (9.0, 43, [67, 71, 74, 76, 79, 83, 79, 74]),  # G6 (270° -> 360° seamless return!)
    ]
    for q_idx, (t0, bm, arp) in enumerate(QUADS):
        mb = pitch_shift(mar2, bm - 36)
        add_wrap(buf, mb[:int(2.4 * SR)], t0, gain=0.44, pan=0.0)
        add_wrap(buf, cosmic_organ(bm + 12, dur=3.2), t0, gain=0.22, pan=-0.18)
        add_wrap(buf, cosmic_organ(bm + 19, dur=3.0), t0, gain=0.14, pan=0.18)
        for j, m in enumerate(arp):
            tj = t0 + j * 0.375  # crisp hypnotic 8-step palindrome pulse per 3.0s quadrant!
            pan = 0.55 * np.sin(2 * np.pi * j / 8.0 + q_idx * 0.8)
            g = pitch_shift(glock5 if m < 83 else glock6, m - (72 if m < 83 else 84))
            add_wrap(buf, g[:int(1.2 * SR)], tj, gain=0.34, pan=pan)
            mc = pitch_shift(mar4, (m - 12) - 60)
            add_wrap(buf, mc[:int(0.55 * SR)], tj, gain=0.20, pan=-pan * 0.5)
            # Subtle 16th-note crystalline quantum echo
            g2 = pitch_shift(glock6, min(95, m + 12) - 84)
            add_wrap(buf, g2[:int(0.45 * SR)], tj + 0.1875, gain=0.11, pan=-pan * 0.7)

    # Deep sci-fi cosmic observatory reverb (seamless wrap)
    wet = np.zeros_like(buf)
    for d_ms, decay in [(47, 0.28), (97, 0.21), (163, 0.15), (241, 0.10)]:
        sh = int(d_ms * SR / 1000)
        wet[:, 0] += np.roll(buf[:, 1], sh) * decay
        wet[:, 1] += np.roll(buf[:, 0], sh + 210) * decay
    mix = buf + wet * 0.54

    mix = np.tanh(mix * 1.16) / np.tanh(1.16)
    peak = float(np.max(np.abs(mix)))
    if peak > 0:
        mix *= 0.84 / peak
    sf.write(sys.argv[2], mix, SR, subtype="PCM_16")
    rms_db = 20 * np.log10(np.sqrt(np.mean(mix ** 2)) + 1e-12)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={np.max(np.abs(mix)):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
