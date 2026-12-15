"""Audio synthesizer for magnet/ ("every second, the magnet gets 2x stronger") using real CC0 chimes.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Every integer second doubling triggers a crisp ascending harmonic chime pulse + swirling harp
arpeggios whose rate accelerates with magnetic intensity (1x -> 512x), locking into a luminous
vibrating crystal chord at 512x before erupting in a celestial supernova chime boom!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Lydian celestial sparkle scale (C, D, E, F#, G, A, B across 3 octaves)
SCALE = [60, 62, 64, 66, 67, 69, 71, 72, 74, 76, 78, 79, 81, 83, 84, 86, 88, 90, 91]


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


def add_stereo(buf, sig, t, gain=1.0, pan=0.0):
    i0 = int(round(t * SR))
    if i0 < 0 or i0 >= len(buf):
        return
    n = min(len(sig), len(buf) - i0)
    if n <= 0:
        return
    gl = gain * np.cos((pan + 1.0) * np.pi / 4.0)
    gr = gain * np.sin((pan + 1.0) * np.pi / 4.0)
    buf[i0:i0 + n, 0] += sig[:n] * gl
    buf[i0:i0 + n, 1] += sig[:n] * gr


def shimmer_bell(freq, dur=0.75):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (0.28 * dur))
    y = (0.65 * np.sin(2 * np.pi * freq * t)
         + 0.24 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.15)
         + 0.14 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.07))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    dur = float(d["dur"])
    t_lock = float(d["t_lock"])
    t_burst = float(d["t_burst"])

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    mar = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    buf = np.zeros((int(round((dur + 0.15) * SR)), 2), np.float32)

    # 1) Every integer second (0s..9s): bold doubling magnetic pulse!
    for sec in range(10):
        m = SCALE[min(len(SCALE) - 1, sec + 2)]
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        # Warm marimba thump + bright glockenspiel chime
        add_stereo(buf, pitch_shift(mar, (m - 12) - 60), sec + 0.01, gain=0.28 + 0.03 * sec, pan=0.0)
        add_stereo(buf, pitch_shift(glock, m - 72), sec + 0.01, gain=0.25 + 0.035 * sec, pan=0.0)
        add_stereo(buf, shimmer_bell(f, 0.85), sec + 0.01, gain=0.14 + 0.02 * sec, pan=0.0)

    # 2) Accelerating swirling orbital chime arpeggios (2 notes/s at t=0 -> 18 notes/s at t=9s!)
    t_cur = 0.18
    step_i = 0
    while t_cur < t_lock:
        u = t_cur / t_lock
        rate = 2.4 + 17.5 * (u ** 1.65)
        m_idx = min(len(SCALE) - 1, int(u * (len(SCALE) - 5)) + (step_i % 5))
        m = SCALE[m_idx]
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        pan = float(0.75 * np.sin(t_cur * (2.5 + 8.0 * u)))
        gain = 0.16 * (1.0 - 0.35 * u) + 0.04
        add_stereo(buf, pitch_shift(glock, m - 72), t_cur, gain=gain, pan=pan)
        add_stereo(buf, shimmer_bell(f * 2.0, 0.25), t_cur, gain=gain * 0.22, pan=-pan * 0.6)
        t_cur += 1.0 / rate
        step_i += 1

    # 3) Trembling 512x magnetic lock harmonic riser (t_lock .. t_burst)
    n_h = int((t_burst - t_lock) * SR)
    th = np.arange(n_h, dtype=np.float32) / SR
    uh = th / max(1e-6, (t_burst - t_lock))
    riser = np.zeros(n_h, np.float32)
    for freq0 in (261.63, 329.63, 392.00, 523.25, 739.99):
        riser += np.sin(2 * np.pi * freq0 * (1.0 + 0.03 * uh) * th) * (0.14 + 0.22 * uh)
    riser *= (0.7 + 0.3 * np.sin(2 * np.pi * 24.0 * th)) * np.sin(np.pi * np.minimum(1.0, uh * 3.0) * 0.5)
    add_stereo(buf, riser, t_lock, gain=0.45, pan=0.0)

    # 4) SUPERNOVA starburst chime explosion at t_burst!
    chord = [60, 64, 67, 71, 74, 78, 84, 88]
    for j, m in enumerate(chord):
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_stereo(buf, pitch_shift(glock, m - 72), t_burst + j * 0.024, gain=0.48, pan=(j - 3.5) * 0.22)
        add_stereo(buf, shimmer_bell(f, 1.85), t_burst + j * 0.024, gain=0.28, pan=-(j - 3.5) * 0.18)
    tb = np.arange(int(0.85 * SR), dtype=np.float32) / SR
    boom = np.sin(2 * np.pi * (88.0 * np.exp(-tb * 2.4) + 36.0) * tb) * np.exp(-tb / 0.22)
    add_stereo(buf, boom.astype(np.float32), t_burst, gain=0.62, pan=0.0)

    # Silky descending return shimmer into exact frame-0 loop
    for j, m in enumerate([84, 79, 76, 72, 67]):
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_stereo(buf, shimmer_bell(f, 0.75), t_burst + 0.65 + j * 0.24, gain=0.14, pan=-0.35 + j * 0.18)

    buf = buf[:int(round(dur * SR))]
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(31, 0.18), (53, 0.14), (79, 0.11), (113, 0.07)]:
        sh = int(d_ms * SR / 1000)
        rev[sh:, 0] += buf[:-sh, 1] * g_r
        rev[sh:, 1] += buf[:-sh, 0] * g_r
    buf += rev

    buf = np.tanh(buf * 1.12)
    pk = float(np.max(np.abs(buf)))
    if pk > 1e-6:
        buf *= 0.80 / pk
    fade = int(0.03 * SR)
    buf[:fade] *= np.linspace(0, 1, fade)[:, None]
    buf[-fade:] *= np.linspace(1, 0, fade)[:, None]
    sf.write(sys.argv[2], buf, SR)
    rms_db = 20.0 * np.log10(float(np.sqrt(np.mean(buf ** 2))) + 1e-9)
    print(f"wrote {sys.argv[2]}: {dur:.2f}s peak={float(np.max(np.abs(buf))):.3f} rms_db={rms_db:.1f}")


if __name__ == "__main__":
    main()
