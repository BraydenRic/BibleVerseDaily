"""Audio synthesizer for ode/ (Beethoven's Ode to Joy, Symphony No. 9 in D Major, 1824).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Real CC0 VSCO2 Glockenspiel + Marimba + majestic warm D-Major harmonies:
- Phrase 1 (0–6.4s): bright joyful celesta/glockenspiel melody + warm marimba bass
- Phrase 2 (6.4–12.8s): triumphant double-octave cathedral bell bloom + lush orchestral chords!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

BASS_CHORDS = {
    50: [57, 62, 66],   # D major
    55: [59, 62, 67],   # G major
    57: [61, 64, 69],   # A major
    47: [54, 59, 62],   # B minor
}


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


def bell_warm(freq, dur=1.6):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.004)) * np.exp(-t / (0.34 * dur))
    y = (0.76 * np.sin(2 * np.pi * freq * t)
         + 0.18 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.22)
         + 0.06 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.10))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    hit_t = d["hit_t"]
    hit_midi = d["hit_midi"]
    hit_bass = d["hit_bass"]
    step_xy = d["step_xy"]

    glock5 = load_sample(SAMP / "glock_medium_C5.wav")
    glock6 = load_sample(SAMP / "glock_medium_C6.wav")
    mar4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)

    for k, (t, m, bm) in enumerate(zip(hit_t, hit_midi, hit_bass)):
        t = float(t); m = int(m); bm = int(bm)
        is_p2 = (k >= 15)
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        pan = float(np.clip(step_xy[k, 0] / 2.2, -0.68, 0.68))

        g = pitch_shift(glock5 if m < 80 else glock6, m - (72 if m < 80 else 84))
        add_wrap(buf, g, t, gain=0.40 if not is_p2 else 0.46, pan=pan)
        add_wrap(buf, bell_warm(f, 1.35), t, gain=0.28, pan=pan * 0.5)
        add_wrap(buf, pitch_shift(mar4, (m - 12) - 60), t, gain=0.22, pan=-pan * 0.35)

        # Phrase 2 soaring majestic octave chime shimmer!
        if is_p2:
            g_hi = pitch_shift(glock6, (m + 12) - 84)
            L = min(len(g_hi), int(0.75 * SR))
            add_wrap(buf, g_hi[:L] * np.exp(-np.arange(L, dtype=np.float32) / (0.28 * SR)), t + 0.005, gain=0.18, pan=-pan * 0.5)

        if bm > 0:
            add_wrap(buf, pitch_shift(mar2, (bm - 12) - 36), t, gain=0.32 if not is_p2 else 0.40, pan=0.0)
            add_wrap(buf, bell_warm(440 * 2 ** (((bm - 12) - 69) / 12), 1.8), t, gain=0.18, pan=0.0)
            if is_p2 and bm in BASS_CHORDS:
                for ci, cm in enumerate(BASS_CHORDS[bm]):
                    add_wrap(buf, pitch_shift(mar4, cm - 60), t + ci * 0.014, gain=0.14, pan=-0.3 + ci * 0.3)

    rev = np.zeros_like(buf)
    for d_ms, g_r in [(37, 0.24), (67, 0.18), (103, 0.13), (149, 0.08)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.12)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.82 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
