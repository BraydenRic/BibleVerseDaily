"""Audio synthesizer for race/ ("pick your color before it starts") using real CC0 chimes.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Each racer color plays a distinct sparkling note voice in a lush D-major pentatonic scale;
ring escapes trigger a crisp upward crystal chime glint; the winning breakout unleashes a
triumphant harmonic victory chord & shimmering confetti cascade!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# D major pentatonic across 2.5 octaves (MIDI)
SCALE = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88, 90, 93]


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


def synth_chime(freq, dur=0.95, bright=1.0):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.0025)) * np.exp(-t / (0.28 * dur))
    y = (0.65 * np.sin(2 * np.pi * freq * t)
         + 0.25 * bright * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.14)
         + 0.14 * bright * np.sin(2 * np.pi * freq * 2.756 * t) * np.exp(-t / 0.07))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    fps = int(d["fps"])
    dur = len(d["pos"]) / fps
    t_win = float(d["t_win"])
    hits = d["hits"]  # (t, orb_id, kind, ri, hx, hz)

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    xylo = load_sample(SAMP / "Marimba_hit_Outrigger_C6_loud_01.wav")
    base_midi = 72  # C5

    buf = np.zeros((int(round((dur + 0.1) * SR)), 2), np.float32)
    rng = np.random.default_rng(77)

    # Opening shimmer chord (gentle invite at t=0.04s)
    for j, m in enumerate([62, 69, 74, 78]):
        add_stereo(buf, pitch_shift(glock, m - base_midi) * 0.22, 0.03 + j * 0.035, gain=0.42, pan=-0.35 + j * 0.23)

    # Per-orb note counter so bouncing stays sparkling & uncluttered
    last_bounce_t = -1.0
    for row in hits:
        ht, orb_id, kind, ri, hx, hz = float(row[0]), int(row[1]), int(row[2]), int(row[3]), float(row[4]), float(row[5])
        pan = float(np.clip(hx * 0.72, -0.78, 0.78))
        if kind == 0:
            # Thin overlapping bounces slightly so audio stays musical, never muddy!
            if ht - last_bounce_t < 0.048:
                continue
            last_bounce_t = ht
            midi = SCALE[min(len(SCALE) - 1, ri * 2 + orb_id)]
            src, bm = (glock, 72) if orb_id in (0, 2) else (xylo, 84)
            sig = pitch_shift(src, midi - bm)
            add_stereo(buf, sig, ht, gain=0.19 + 0.02 * ri, pan=pan)
        elif kind == 1:
            # Exciting ring escape double-glint!
            m1 = SCALE[min(len(SCALE) - 2, ri * 2 + 2)]
            m2 = SCALE[min(len(SCALE) - 1, ri * 2 + 4)]
            f1 = 440.0 * 2 ** ((m1 - 69) / 12.0)
            f2 = 440.0 * 2 ** ((m2 - 69) / 12.0)
            add_stereo(buf, pitch_shift(glock, m1 - base_midi), ht, gain=0.42, pan=pan)
            add_stereo(buf, synth_chime(f2, 0.75, 1.15), ht + 0.038, gain=0.32, pan=pan * 0.7)
        else:
            # WINNER BREAKOUT! Triumphant Dmaj9 crystal fanfare + sparkling cascade
            fanfare = [62, 66, 69, 74, 76, 78, 81, 86]
            for j, m in enumerate(fanfare):
                f = 440.0 * 2 ** ((m - 69) / 12.0)
                add_stereo(buf, pitch_shift(glock, m - base_midi), ht + j * 0.032, gain=0.52, pan=(j - 3.5) * 0.2)
                add_stereo(buf, synth_chime(f, 1.45, 1.2), ht + j * 0.032, gain=0.30, pan=-(j - 3.5) * 0.16)
            # Warm sub-boom anchor
            tb = np.arange(int(0.65 * SR), dtype=np.float32) / SR
            boom = np.sin(2 * np.pi * (73.4 * np.exp(-tb * 2.2) + 42.0) * tb) * np.exp(-tb / 0.16)
            add_stereo(buf, boom.astype(np.float32), ht, gain=0.55, pan=0.0)
            # 24 glittering celebration micro-chimes
            for _ in range(24):
                dt = float(rng.uniform(0.08, 1.15))
                m = int(rng.choice([74, 76, 78, 81, 83, 86, 90]))
                f = 440.0 * 2 ** ((m - 69) / 12.0)
                add_stereo(buf, synth_chime(f, 0.55, 1.3), ht + dt, gain=float(rng.uniform(0.06, 0.14)), pan=float(rng.uniform(-0.8, 0.8)))

    # Soft shimmer swoosh during final return so loop feels silky
    t_ret = float(d["ret_start"]) / fps
    for j, m in enumerate([74, 71, 69, 66]):
        add_stereo(buf, pitch_shift(glock, m - base_midi), t_ret + 0.15 + j * 0.16, gain=0.16, pan=-0.3 + j * 0.2)

    # Trim exact duration & short seamless fades
    buf = buf[:int(round(dur * SR))]
    # Subtle studio stereo reverb tail via multi-tap comb
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(29, 0.16), (47, 0.13), (71, 0.10), (109, 0.07)]:
        sh = int(d_ms * SR / 1000)
        rev[sh:, 0] += buf[:-sh, 1] * g_r
        rev[sh:, 1] += buf[:-sh, 0] * g_r
    buf += rev

    # Soft limiter & normalize to -1.8 dBFS peak
    buf = np.tanh(buf * 1.15)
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
