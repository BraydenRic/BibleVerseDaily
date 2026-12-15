"""Audio synthesizer for duel/ ("every rally gets faster · Gold vs Cyan") using real CC0 chimes.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Stereo left-right ping-pong glockenspiel/marimba duel climbing relentlessly in pitch & tempo
with every save (rally 1 -> 42!) until GOLD's match-point smash explodes in a golden chord!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Ascending electric B-minor -> D-major heroic scale across 2.5 octaves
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


def synth_ping(freq, dur=0.55):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.0018)) * np.exp(-t / (0.25 * dur))
    y = 0.68 * np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t / 0.12)
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    fps = int(d["fps"])
    dur = len(d["pos"]) / fps
    hits = d["hits"]  # (t, side, rcnt, hx, hz)

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    mar = load_sample(SAMP / "Marimba_hit_Outrigger_C4_loud_01.wav")
    buf = np.zeros((int(round((dur + 0.15) * SR)), 2), np.float32)

    for row in hits:
        ht, side, rcnt, hx, hz = float(row[0]), int(row[1]), int(row[2]), float(row[3]), float(row[4])
        u = min(1.0, rcnt / 42.0)
        if side == 2:
            # MATCH POINT WINNER! Blazing golden victory smash + crystal shatter cascade!
            chord = [62, 66, 69, 74, 76, 78, 81, 86, 90]
            for j, m in enumerate(chord):
                f = 440.0 * 2 ** ((m - 69) / 12.0)
                add_stereo(buf, pitch_shift(glock, m - 72), ht + j * 0.024, gain=0.48, pan=(j - 4.0) * 0.20)
                add_stereo(buf, synth_ping(f, 1.45), ht + j * 0.024, gain=0.25, pan=-(j - 4.0) * 0.16)
            tb = np.arange(int(0.70 * SR), dtype=np.float32) / SR
            boom = np.sin(2 * np.pi * (92.0 * np.exp(-tb * 2.4) + 42.0) * tb) * np.exp(-tb / 0.18)
            add_stereo(buf, boom.astype(np.float32), ht, gain=0.60, pan=0.0)
            continue

        # Distinct stereo L/R voice: Gold = LEFT (-0.72), Cyan = RIGHT (+0.72)!
        pan = -0.72 if side == 0 else 0.72
        m = SCALE[min(len(SCALE) - 1, int(u * (len(SCALE) - 2)) + (1 if side == 1 else 0))]
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_stereo(buf, pitch_shift(glock, m - 72), ht, gain=0.34 + 0.10 * u, pan=pan)
        add_stereo(buf, pitch_shift(mar, (m - 12) - 60), ht, gain=0.28, pan=pan * 0.8)
        add_stereo(buf, synth_ping(f, 0.35), ht, gain=0.18, pan=pan)

    # Silky reset chime into frame 0
    t_ret = float(d["ret_start"]) / fps
    for j, m in enumerate([78, 74, 71, 66]):
        add_stereo(buf, pitch_shift(glock, m - 72), t_ret + 0.25 + j * 0.16, gain=0.14, pan=-0.3 + j * 0.2)

    buf = buf[:int(round(dur * SR))]
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(27, 0.15), (47, 0.12), (71, 0.09), (107, 0.06)]:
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
