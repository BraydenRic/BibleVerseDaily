"""Can you guess the song? — Pachelbel's Canon in D (1680, public domain) on a 3D golden chime star!

    ~/rifeenv/bin/python sim.py <out.npz>

32 luminous beveled crystal chime nodes arranged cleanly around a brushed-gold carousel ring.
A radiant sapphire-gold marble bounces across the ring in crisp musical chords, lighting each
crystal peg on the exact beat of Pachelbel's Canon in D (iconic 8-chord progression + soaring
sixteenth-note melody) and leaving a luminous star-polygon light web inside the golden ring!
"""
import colorsys
import math
import sys

import numpy as np

FPS = 60
R_RING = 1.00
BALL_R = 0.044

# Pachelbel's Canon in D (public domain, ~1680) — 12.80s (768 frames @ 60fps, 32 eighth-note beats @ 0.40s!)
# Iconic 8-bar bass cycle x 2 (1st cycle: pure stately melody; 2nd cycle: sparkling double-time arpeggios!)
# Format: (time_sec, melody_midi, chord_midis)
BEAT = 0.38   # 0.38s per eighth-note pulse (~79 BPM quarter note — lush, hypnotic, emotional!)

# 32 musical steps = 12.16s exact unbroken loop! (D - A - Bm - F#m - G - D - G - A repeated twice!)
MELODY = [
    # Cycle 1: iconic stately soaring Canon melody (16 beats = 6.08s)
    (78, [50, 57, 62]),  # D  : F#5
    (74, []),            #    : D5
    (76, [45, 52, 57]),  # A  : E5
    (73, []),            #    : C#5
    (74, [47, 54, 59]),  # Bm : D5
    (71, []),            #    : B4
    (73, [42, 49, 54]),  # F#m: C#5
    (69, []),            #    : A4
    (71, [43, 50, 55]),  # G  : B4
    (67, []),            #    : G4
    (69, [50, 54, 57]),  # D  : A4
    (66, []),            #    : F#4
    (71, [43, 50, 55]),  # G  : B4
    (74, []),            #    : D5
    (73, [45, 52, 57]),  # A  : C#5
    (76, []),            #    : E5
    # Cycle 2: soaring emotional climax variation (16 beats = 6.08s -> wraps seamlessly into D/F#5!)
    (78, [50, 57, 62]),  # D  : F#5
    (81, []),            #    : A5
    (76, [45, 52, 57]),  # A  : E5
    (79, []),            #    : G5
    (78, [47, 54, 59]),  # Bm : F#5
    (74, []),            #    : D5
    (73, [42, 49, 54]),  # F#m: C#5
    (76, []),            #    : E5
    (74, [43, 50, 55]),  # G  : D5
    (71, []),            #    : B4
    (74, [50, 54, 57]),  # D  : D5
    (78, []),            #    : F#5
    (79, [43, 50, 55]),  # G  : G5
    (78, []),            #    : F#5
    (76, [45, 52, 57]),  # A  : E5
    (73, []),            #    : C#5 -> resolves cleanly back to F#5 on D major!
]


def build_canon():
    n_notes = len(MELODY)
    dur = n_notes * BEAT
    total_f = int(round(dur * FPS))
    dur = total_f / FPS
    beat_dt = dur / n_notes

    hit_t = np.arange(n_notes, dtype=np.float32) * beat_dt
    midi = np.array([m[0] for m in MELODY], np.int32)

    # Arrange 32 glowing crystal chime pegs around the golden ring in a star-polygon sequence
    # Step by 11/32 of a turn per beat (gcd(11, 32) = 1 -> visits ALL 32 pegs forming a gorgeous 32-point sacred star!)
    peg_ang = np.array([math.pi * 0.5 - (i * 11 * 2.0 * math.pi / n_notes) for i in range(n_notes)], np.float64)
    peg_x = (R_RING * np.cos(peg_ang)).astype(np.float32)
    peg_z = (R_RING * np.sin(peg_ang)).astype(np.float32)

    # Lush sapphire -> cyan -> pearl-gold -> rose pitch colors
    peg_rgb = np.zeros((n_notes, 3), np.float32)
    for i in range(n_notes):
        u = (midi[i] - 66.0) / 15.0
        hue = (0.60 - 0.52 * np.clip(u, 0.0, 1.0)) % 1.0
        peg_rgb[i] = colorsys.hsv_to_rgb(hue, 0.82, 1.0)

    # Marble travels smoothly along crisp arched chords from peg i -> peg (i+1)%32!
    pos = np.zeros((total_f, 2), np.float32)
    cur_step = np.zeros(total_f, np.int32)
    for fr in range(total_f):
        t = fr / FPS
        i = int(t / beat_dt) % n_notes
        j = (i + 1) % n_notes
        cur_step[fr] = i
        u = (t - i * beat_dt) / beat_dt
        # Smooth subtle chord arc curving slightly past origin for silky musical flow
        p0 = np.array([peg_x[i], peg_z[i]], np.float64)
        p1 = np.array([peg_x[j], peg_z[j]], np.float64)
        # Quadratic Bezier with gentle center pull (0.15)
        pm = 0.5 * (p0 + p1) * 0.85
        pt = ((1 - u) ** 2) * p0 + 2 * (1 - u) * u * pm + (u ** 2) * p1
        # Keep marble slightly inside peg rim so it visibly kisses each crystal peg!
        r_p = math.hypot(pt[0], pt[1])
        if r_p > R_RING - BALL_R - 0.02:
            pt *= (R_RING - BALL_R - 0.02) / r_p
        pos[fr] = pt.astype(np.float32)

    # Impact sparks at every crystal peg kiss!
    rng = np.random.default_rng(1680)
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_rgb = [], [], [], [], [], [], [], []
    for i in range(n_notes):
        is_down = (i % 2 == 0)
        cnt = 34 if is_down else 16
        # Spray inward from peg toward center
        ang_in = math.atan2(-peg_z[i], -peg_x[i]) + rng.uniform(-1.1, 1.1, cnt)
        spd = rng.uniform(0.35, 1.45 if is_down else 1.05, cnt)
        life = rng.uniform(0.35, 0.78, cnt)
        rad = rng.uniform(0.007, 0.016, cnt)
        sp_t.append(np.full(cnt, hit_t[i]))
        sp_x.append(np.full(cnt, peg_x[i])); sp_z.append(np.full(cnt, peg_z[i]))
        sp_vx.append(spd * np.cos(ang_in)); sp_vz.append(spd * np.sin(ang_in))
        sp_r.append(rad); sp_life.append(life)
        c = np.tile(peg_rgb[i], (cnt, 1))
        gm = rng.uniform(0, 1, cnt) < 0.35
        c[gm] = np.array([1.0, 0.86, 0.42], np.float32)
        sp_rgb.append(c)

    return dict(
        fps=FPS, dur=np.float32(dur), r_ring=np.float32(R_RING), ball_r=np.float32(BALL_R),
        n_notes=np.int32(n_notes), beat_dt=np.float32(beat_dt),
        hit_t=hit_t, midi=midi, peg_x=peg_x, peg_z=peg_z, peg_rgb=peg_rgb,
        pos=pos, cur_step=cur_step,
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
    data = build_canon()
    np.savez_compressed(sys.argv[1], **data)
    fr = len(data["pos"])
    print(f"canon sim (Canon in D): {fr} frames ({fr/FPS:.2f}s), pegs={int(data['n_notes'])}, "
          f"loop_step_dist={float(np.linalg.norm(data['pos'][0]-data['pos'][-1])):.4f}")
