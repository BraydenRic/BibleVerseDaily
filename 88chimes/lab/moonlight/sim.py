"""Can you guess the song? — Beethoven's Moonlight Sonata (1801, public domain) on a 3D vibrating crystal harp!

    ~/rifeenv/bin/python sim.py <out.npz>

14 vertical brushed-gold & moonlit-crystal harp strings spanning a dark midnight concert frame.
A luminous moonlight pearl glides smoothly across the strings, plucking each string on the exact
triplet beat of Moonlight Sonata (bars 1-4: C#m -> C#m/B -> A -> D/F# -> C#m/G# -> G#7 -> C#m),
setting each plucked 3D string visibly vibrating in a physical standing sinusoidal wave!
"""
import colorsys
import math
import sys

import numpy as np

FPS = 60
STEP = 0.27    # lush adagio sostenuto triplet pulse (48 triplets = 12.96s exact seamless loop!)

# Beethoven Piano Sonata No. 14 Op. 27 No. 2 ("Moonlight", 1801 - public domain)
# Iconic opening 4 bars (12 triplets per bar = 48 notes -> exact loop back to Bar 1 C#m!)
# Each bar: 4 triplet arpeggios + deep resonant left-hand octave bass on chord changes!
TRIPLETS = [
    # Bar 1: C# minor (G#3, C#4, E4) x 4
    56, 61, 64,  56, 61, 64,  56, 61, 64,  56, 61, 64,
    # Bar 2: C# minor / B bass (G#3, C#4, E4) x 4
    56, 61, 64,  56, 61, 64,  56, 61, 64,  56, 61, 64,
    # Bar 3: A major x 2 (A3, C#4, E4), then D major / F# (A3, D4, F#4) x 2
    57, 61, 64,  57, 61, 64,  57, 62, 66,  57, 62, 66,
    # Bar 4: G#7 sus -> C#m/G# -> G#7 resolving cleanly back to Bar 1 C#m!
    56, 60, 66,  56, 61, 64,  56, 61, 63,  54, 60, 63,
]

# Deep resonant left-hand bass octaves (step_idx -> [midi_notes])
BASS_MAP = {
    0:  [37, 49],   # C#2 + C#3
    12: [35, 47],   # B1 + B2
    24: [33, 45],   # A1 + A2
    30: [30, 42],   # F#1 + F#2
    36: [32, 44],   # G#1 + G#2
    42: [32, 44],   # G#1 + G#2
}

# Iconic haunting right-hand dotted melody over the triplets (Bar 4 anticipation G#4 -> G#4!)
TOP_MELODY = {
    24: 68,   # subtle G#4 shimmer on A major
    36: 68,   # G#4 sustained
    45: 68,   # G#4 pickup into Bar 1!
}


def build_moonlight():
    n_notes = len(TRIPLETS)
    dur = n_notes * STEP
    total_f = int(round(dur * FPS))
    dur = total_f / FPS
    dt_step = dur / n_notes

    hit_t = np.arange(n_notes, dtype=np.float32) * dt_step
    midi = np.array(TRIPLETS, np.int32)

    # 13 chromatic-range harp strings covering MIDI 54 (F#3) through 66 (F#4)!
    STR_MIDI = np.arange(54, 67, dtype=np.int32)
    n_str = len(STR_MIDI)
    str_x = np.linspace(-0.84, 0.84, n_str).astype(np.float32)

    # Ethereal moonlit palette: deep indigo-sapphire -> silver-cyan -> pearl-gold!
    str_rgb = np.zeros((n_str, 3), np.float32)
    for k in range(n_str):
        u = k / float(n_str - 1)
        hue = (0.64 - 0.14 * u) % 1.0
        sat = 0.72 - 0.25 * u
        str_rgb[k] = colorsys.hsv_to_rgb(hue, sat, 1.0)

    # Map each triplet note to its exact harp string index
    note_str = np.array([int(m - 54) for m in midi], np.int32)

    # Smooth gliding moonlight pearl orb sweeping from string i -> string i+1 in a graceful wave!
    pos = np.zeros((total_f, 2), np.float32)
    for fr in range(total_f):
        t = fr / FPS
        i = int(t / dt_step) % n_notes
        j = (i + 1) % n_notes
        u = (t - i * dt_step) / dt_step
        se = 3 * u**2 - 2 * u**3
        x0, x1 = float(str_x[note_str[i]]), float(str_x[note_str[j]])
        # Gentle vertical figure-8 breathing wave along the strings!
        z_wave = 0.24 * math.sin(2.0 * math.pi * (t / dur) * 2.0) - 0.04 * math.sin(u * math.pi)
        pos[fr] = (x0 * (1 - se) + x1 * se, z_wave)

    # Generate moonlit stardust sparks at every string pluck!
    rng = np.random.default_rng(1801)
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_rgb = [], [], [], [], [], [], [], []
    for i in range(n_notes):
        is_bass = i in BASS_MAP
        cnt = 36 if is_bass else 14
        sx = float(str_x[note_str[i]])
        sz = 0.24 * math.sin(2.0 * math.pi * (float(hit_t[i]) / dur) * 2.0)
        sa = rng.uniform(0, 2 * math.pi, cnt)
        spd = rng.uniform(0.25, 1.15 if is_bass else 0.75, cnt)
        life = rng.uniform(0.45, 1.05, cnt)
        rad = rng.uniform(0.006, 0.015, cnt)
        sp_t.append(np.full(cnt, hit_t[i]))
        sp_x.append(np.full(cnt, sx)); sp_z.append(np.full(cnt, sz))
        sp_vx.append(spd * np.cos(sa)); sp_vz.append(spd * np.sin(sa) + 0.15)
        sp_r.append(rad); sp_life.append(life)
        c = np.tile(str_rgb[note_str[i]], (cnt, 1))
        gm = rng.uniform(0, 1, cnt) < 0.35
        c[gm] = np.array([1.0, 0.92, 0.70], np.float32)
        sp_rgb.append(c)

    return dict(
        fps=FPS, dur=np.float32(dur), dt_step=np.float32(dt_step),
        n_str=np.int32(n_str), str_x=str_x, str_rgb=str_rgb,
        hit_t=hit_t, midi=midi, note_str=note_str, pos=pos,
        sp_t=np.concatenate(sp_t).astype(np.float32),
        sp_x=np.concatenate(sp_x).astype(np.float32),
        sp_z=np.concatenate(sp_z).astype(np.float32),
        sp_vx=np.concatenate(sp_vx).astype(np.float32),
        sp_vz=np.concatenate(sp_vz).astype(np.float32),
        sp_r=np.concatenate(sp_r).astype(np.float32),
        sp_life=np.concatenate(sp_life).astype(np.float32),
        sp_rgb=np.vstack(sp_rgb).astype(np.float32),
    )


if __name__ == "__main__":
    data = build_moonlight()
    np.savez_compressed(sys.argv[1], **data)
    fr = len(data["pos"])
    print(f"moonlight sim (Moonlight Sonata): {fr} frames ({float(data['dur']):.2f}s), "
          f"strings={int(data['n_str'])}, notes={len(data['midi'])}")
