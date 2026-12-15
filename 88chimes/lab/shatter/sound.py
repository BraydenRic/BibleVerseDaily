"""Audio synthesizer for shatter/ ("1 ball vs 240 crystal tiles") using real CC0 chimes.

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Every crystal tile shattered plays an ascending glass-glockenspiel pentatonic note; milestone
multi-ball splits add bright shimmer octaves; the 8-ball finale becomes an intoxicating crystal
harp cascade culminating in a pure angelic chord on tile #240 (0 left)!
"""
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 48000
SAMP = Path.home() / "samples" / "vsco2ce"

# Eb major pentatonic across 3 lush octaves
SCALE = [63, 65, 67, 70, 72, 75, 77, 79, 82, 84, 87, 89, 91, 94, 96]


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


def glass_ping(freq, dur=0.55):
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.0018)) * np.exp(-t / (0.24 * dur))
    y = (0.68 * np.sin(2 * np.pi * freq * t)
         + 0.24 * np.sin(2 * np.pi * freq * 2.003 * t) * np.exp(-t / 0.11)
         + 0.12 * np.sin(2 * np.pi * freq * 3.01 * t) * np.exp(-t / 0.05))
    return (y * env).astype(np.float32)


def main():
    d = np.load(sys.argv[1])
    fps = int(d["fps"])
    dur = len(d["pos"]) / fps
    hits = d["hits"]  # (t, tile_idx, is_split, is_last, hx, hz)
    n_tiles = int(d["n_tiles"])

    glock = load_sample(SAMP / "glock_medium_C5.wav")
    base_midi = 72
    buf = np.zeros((int(round((dur + 0.15) * SR)), 2), np.float32)

    last_t = -1.0
    for idx_h, row in enumerate(hits):
        ht, ti, is_sp, is_last, hx, hz = float(row[0]), int(row[1]), int(row[2]), int(row[3]), float(row[4]), float(row[5])
        pan = float(np.clip(hx * 0.82, -0.82, 0.82))
        prog = idx_h / max(1, n_tiles - 1)

        if is_last:
            # Pure crystalline finale Eb-maj9 chime explosion!
            chord = [63, 67, 70, 75, 79, 82, 87, 91]
            for j, m in enumerate(chord):
                f = 440.0 * 2 ** ((m - 69) / 12.0)
                add_stereo(buf, pitch_shift(glock, m - base_midi), ht + j * 0.025, gain=0.52, pan=(j - 3.5) * 0.2)
                add_stereo(buf, glass_ping(f, 1.35), ht + j * 0.025, gain=0.28, pan=-(j - 3.5) * 0.18)
            tb = np.arange(int(0.55 * SR), dtype=np.float32) / SR
            boom = np.sin(2 * np.pi * (77.8 * np.exp(-tb * 2.5) + 38.9) * tb) * np.exp(-tb / 0.15)
            add_stereo(buf, boom.astype(np.float32), ht, gain=0.45, pan=0.0)
            continue

        if is_sp:
            # Exciting sparkle arpeggio on ball split (2 -> 4 -> 8)!
            for j, m in enumerate([75, 79, 82, 87]):
                f = 440.0 * 2 ** ((m - 69) / 12.0)
                add_stereo(buf, glass_ping(f, 0.75), ht + j * 0.028, gain=0.32, pan=pan * 0.6)

        # Keep fast multi-ball glissando sparkling & crystal-clear (min 22ms spacing for loud notes)
        min_gap = 0.022 if prog > 0.5 else 0.032
        if ht - last_t < min_gap:
            # Tiny glassy tick so density feels real without muddying!
            m = SCALE[(idx_h % len(SCALE))]
            f = 440.0 * 2 ** ((m - 69) / 12.0)
            add_stereo(buf, glass_ping(f, 0.18), ht, gain=0.06, pan=pan)
            continue
        last_t = ht

        # Ascending melodic pattern through Eb pentatonic as clearance progresses!
        step = int(prog * (len(SCALE) - 5)) + (idx_h % 5)
        m = SCALE[min(len(SCALE) - 1, step)]
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        gain = 0.24 - 0.07 * prog  # duck gently as 8 balls trigger rapid harp waterfalls
        add_stereo(buf, pitch_shift(glock, m - base_midi), ht, gain=gain, pan=pan)
        add_stereo(buf, glass_ping(f * 2.0, 0.24), ht, gain=gain * 0.22, pan=pan)

    # Crystal wave re-assembly ascending shimmer during return!
    t_ret = float(d["ret_start"]) / fps
    for j, m in enumerate([63, 67, 70, 75, 79, 82]):
        f = 440.0 * 2 ** ((m - 69) / 12.0)
        add_stereo(buf, glass_ping(f, 0.65), t_ret + 0.30 + j * 0.11, gain=0.14, pan=-0.4 + j * 0.16)

    buf = buf[:int(round(dur * SR))]
    rev = np.zeros_like(buf)
    for d_ms, g_r in [(27, 0.16), (43, 0.12), (67, 0.09), (103, 0.06)]:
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
