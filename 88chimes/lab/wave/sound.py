"""Audio synthesizer for wave/ ("256 crystal pillars · wait for harmony") using real CC0 chimes.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Starts with delicate scattered water-droplet glass ticks that gradually quantize and lock
into lush, hypnotic, rolling ocean-wave F-major-9th marimba & glockenspiel chords at 100%!
"""
import math
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Serene F-major-9th ocean wave scale
SCALE = [53, 55, 57, 60, 62, 64, 65, 67, 69, 72, 74, 76, 77, 79, 81, 84, 86, 88]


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


def crystal_drop(freq, dur=1.25):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.0035)) * np.exp(-t / (0.34 * dur))
    y = (0.68 * np.sin(2 * np.pi * freq * t)
         + 0.22 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.18)
         + 0.10 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.08))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    fps = int(d["fps"])
    dur = float(d["dur"])
    pct = d["pct"]

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    mar_c4 = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    mar_c2 = load_sample(SAMP / "Marimba_hit_Outrigger_C2_loud_01.wav")

    N = int(round(dur * SR))
    buf = np.zeros((N, 2), np.float32)
    rng = np.random.default_rng(256)

    # 96 musical pulses over 12.0s (8 notes/sec!) jittering randomly at 0% -> locking into silky ocean waves at 100%!
    N_PULSES = 96
    for i in range(N_PULSES):
        base_t = (i / float(N_PULSES)) * dur
        fr = min(len(pct) - 1, int(round(base_t * fps)))
        h = float(pct[fr]) / 100.0
        # Timing jitter melts smoothly to 0.000s as harmony approaches 100%!
        t_jit = base_t + float(rng.uniform(-0.055, 0.055)) * ((1.0 - h) ** 1.4)
        # Wave pitch contour: chaotic scatter -> lush rolling sinusoidal harp wave!
        wave_idx = int(round(8.5 + 7.5 * math.sin(2.0 * math.pi * (i / 16.0))))
        rand_idx = int(rng.integers(0, len(SCALE)))
        m_idx = int(round(rand_idx * (1.0 - h) + wave_idx * h))
        m = SCALE[max(0, min(len(SCALE) - 1, m_idx))]
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        pan = float(0.75 * math.sin(2.0 * math.pi * (i / 16.0))) * h + float(rng.uniform(-0.7, 0.7)) * (1.0 - h)

        add_wrap(buf, pitch_shift(glock, m - 72), t_jit, gain=0.14 + 0.16 * h, pan=pan)
        add_wrap(buf, crystal_drop(f, 0.95), t_jit, gain=0.12 + 0.10 * h, pan=-pan * 0.5)
        if i % 8 == 0:
            # Deep ocean wave marimba chord swell growing richer with harmony!
            bass_m = [41, 45, 48, 52][(i // 8) % 4]
            add_wrap(buf, pitch_shift(mar_c2, bass_m - 36), base_t, gain=0.18 + 0.25 * h, pan=0.0)
            add_wrap(buf, pitch_shift(mar_c4, (bass_m + 12) - 60), base_t, gain=0.16 + 0.14 * h, pan=pan * 0.4)

    # Radiant 100% HARMONY chord wash at t=8.8s!
    for j, m in enumerate([53, 57, 60, 64, 67, 69, 72, 76, 79, 84]):
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_wrap(buf, crystal_drop(f, 2.2), 8.80 + j * 0.028, gain=0.22, pan=(j - 4.5) * 0.18)

    # Circular stereo cathedral reverb -> exact seamless loop!
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(33, 0.20), (57, 0.15), (83, 0.11), (121, 0.08)]:
        sh = int(d_ms * SR / 1000)
        rev[:, 0] += np.roll(buf[:, 1], sh) * g_r
        rev[:, 1] += np.roll(buf[:, 0], sh) * g_r
    buf += rev

    buf = np.tanh(buf * 1.08)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.80 / pk
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
