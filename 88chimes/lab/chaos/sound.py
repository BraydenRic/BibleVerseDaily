"""Audio synthesizer for chaos/ ("120 pendulums · 0.0001 deg apart") using real CC0 chimes.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Starts as ONE pure crystalline single-voice pendulum chime swinging in serene unison,
blossoms into a lush shimmering harmonic rainbow chord cloud as the butterfly effect explodes
across 120 pendulums, then performs a mesmerizing reverse-harp crystal rewind back to unison!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Ethereal E-Lydian butterfly spectrum across 3.5 octaves
SCALE = [52, 54, 56, 58, 59, 61, 63, 64, 66, 68, 70, 71, 73, 75, 76, 78, 80, 82, 83, 85, 87, 88]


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


def shimmer_note(freq, dur=0.95):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / (0.30 * dur))
    y = (0.64 * np.sin(2 * np.pi * freq * t)
         + 0.25 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.16)
         + 0.12 * np.sin(2 * np.pi * freq * 3.0 * t) * np.exp(-t / 0.07))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    fps = int(d["fps"])
    dur = float(d["dur"])
    n_fwd = int(d["n_fwd"])
    spread = d["spread"]  # 0..100 per frame
    p2 = d["p2"]          # (F, 120, 2)

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    mar = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    buf = np.zeros((int(round((dur + 0.15) * SR)), 2), np.float32)
    rng = np.random.default_rng(120)

    # Forward phase: voice density & shimmer richness track live chaos percentage (spread)!
    t_fwd = n_fwd / fps
    t_cur = 0.06
    step = 0
    while t_cur < t_fwd:
        fr = min(n_fwd - 1, int(round(t_cur * fps)))
        ch = float(spread[fr]) / 100.0  # 0..1 chaos level!
        # Low chaos -> serene single pendulum chime every ~0.35s; high chaos -> glittering 22-note/s rainbow harp storm!
        rate = 2.6 + 20.0 * (ch ** 1.15)
        # Pick pitch reflecting pendulum tip height + chaos spread
        if ch < 0.08:
            # Serene unison voice
            m = [64, 71, 76, 71][step % 4]
            pan = float(np.clip(p2[fr, 60, 0] * 0.7, -0.7, 0.7))
            add_stereo(buf, pitch_shift(glock, m - 72), t_cur, gain=0.38, pan=pan)
            add_stereo(buf, pitch_shift(mar, m - 60), t_cur, gain=0.22, pan=pan * 0.5)
        else:
            # Expanding butterfly rainbow cloud!
            k = int(rng.integers(0, p2.shape[1]))
            m_idx = min(len(SCALE) - 1, int((k / p2.shape[1]) * len(SCALE)))
            m = SCALE[m_idx]
            f = 440.0 * 2 ** ((m - 69) / 12.0)
            pan = float(np.clip(p2[fr, k, 0] * 0.85, -0.85, 0.85))
            g = 0.22 - 0.11 * ch
            add_stereo(buf, pitch_shift(glock, m - 72), t_cur, gain=g, pan=pan)
            add_stereo(buf, shimmer_note(f, 0.65), t_cur, gain=g * 0.55, pan=-pan * 0.5)
        t_cur += 1.0 / rate
        step += 1

    # Rewind phase (t_fwd .. dur): dazzling reverse-suction crystal arpeggio converging onto ONE crisp unison E5 bell!
    t_rev_dur = dur - t_fwd
    n_arp = 34
    for j in range(n_arp):
        u = j / float(n_arp - 1)
        tj = t_fwd + u * (t_rev_dur - 0.25)
        # Converging pitches narrowing inward toward unison E5 (MIDI 76)!
        m = SCALE[int(round((1.0 - u) * (len(SCALE) - 1) * (0.5 + 0.5 * np.sin(j * 1.4)) + u * 14))]
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        pan = float((1.0 - u) * 0.8 * np.sin(j * 1.1))
        # Reverse-envelope sparkle note for magical time-rewind feel!
        sig = shimmer_note(f, 0.35)[::-1] * (0.14 + 0.10 * u)
        add_stereo(buf, sig, tj, gain=1.0, pan=pan)

    # Crisp unison lock-in chord right before loop wrap!
    for j, m in enumerate([64, 71, 76, 83]):
        add_stereo(buf, pitch_shift(glock, m - 72), dur - 0.18 + j * 0.02, gain=0.30, pan=0.0)

    buf = buf[:int(round(dur * SR))]
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(31, 0.18), (53, 0.14), (79, 0.10), (113, 0.07)]:
        sh = int(d_ms * SR / 1000)
        rev[sh:, 0] += buf[:-sh, 1] * g_r
        rev[sh:, 1] += buf[:-sh, 0] * g_r
    buf += rev

    buf = np.tanh(buf * 1.10)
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
