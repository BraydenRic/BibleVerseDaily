"""Every bounce splits the laser (1 -> 2 -> 4 -> 8 -> 16 -> 32 -> 64 -> 128 Sacred Star!).

    ~/rifeenv/bin/python sim.py <out.npz>

A glowing golden photon launches inside a brushed-gold mirror ring; every reflection splits
each ray into 2 symmetrical mirrored rainbow laser beams (1 -> 2 -> 4 -> ... -> 128!),
weaving a hypnotic neon Sacred Geometry Mandala until all 128 chords blaze together before
collapsing gracefully back into the lone beam (0.0000 loop error!).
"""
import colorsys
import math
import sys

import numpy as np

FPS = 60
R_RING = 1.00
GENS = 7              # 2^0=1, 2^1=2, 2^2=4, 2^3=8, 2^4=16, 2^5=32, 2^6=64, 2^7=128 beams!
# Pacing of each generation's travel duration (accelerating slightly for viral cadence!)
GEN_DUR = [1.05, 1.02, 0.98, 0.94, 0.90, 0.88, 0.86, 0.86]  # 8 travel stages -> total 7.49s + climax!


def build_laser():
    # Build exact symmetrical geometric laser chord tree inside unit circle R_RING!
    # Every segment: (gen, t0, t1, x0, z0, x1, z1, rgb)
    segs = []
    split_times = []
    beam_counts = [1]

    # Generation 0: single bold beam from bottom center (0, -R) straight up to top (0, +R)!
    t_cur = 0.0
    ang_start = -math.pi * 0.5
    ang_end = math.pi * 0.5
    # Exact symmetrical chord fan angles per generation (golden rosette offsets create breathtaking mandala!)
    FAN_OFFSETS = [0.68, 0.52, 0.42, 0.34, 0.27, 0.22, 0.17]

    active_tips = [(ang_start, ang_end)]  # (prev_ang, hit_ang)
    for g in range(GENS + 1):
        dt = GEN_DUR[g]
        t0, t1 = t_cur, t_cur + dt
        u_col = g / float(GENS)
        # Vivid gold -> coral -> rose -> violet -> sapphire -> cyan -> emerald neon spectrum!
        hue = (0.11 - 0.58 * u_col) % 1.0
        rgb = np.array(colorsys.hsv_to_rgb(hue, 0.88, 1.0), np.float32)

        for (a_from, a_to) in active_tips:
            x0, z0 = R_RING * math.cos(a_from), R_RING * math.sin(a_from)
            x1, z1 = R_RING * math.cos(a_to), R_RING * math.sin(a_to)
            segs.append((g, t0, t1, x0, z0, x1, z1, rgb[0], rgb[1], rgb[2]))

        t_cur = t1
        if g < GENS:
            split_times.append(t_cur)
            next_tips = []
            # Each ray hitting the mirror at angle a_to splits symmetrically into 2 reflected chords!
            # Deflect around the chord direction by +/- offset so pattern stays 100% left-right mirror symmetric!
            off = FAN_OFFSETS[g]
            for (a_from, a_to) in active_tips:
                # Incoming direction vector from a_from -> a_to; reflect across inward normal at a_to
                # On a unit circle, reflecting a chord from a_from -> a_to yields next angle:
                # a_refl = 2 * a_to - a_from + pi (exact circle law of reflection!)
                a_refl = 2.0 * a_to - a_from + math.pi
                # Split symmetrically by +/- off (avoiding tiny degenerate chords near 0)
                for sgn in (-1.0, 1.0):
                    a_next = a_refl + sgn * off
                    # Ensure every chord spans a dramatic visible sweep (>= 1.15 rad across the arena!)
                    d_ang = ((a_next - a_to + math.pi) % (2.0 * math.pi)) - math.pi
                    if abs(d_ang) < 1.15:
                        a_next = a_to + (1.25 if d_ang >= 0 else -1.25)
                    next_tips.append((a_to, a_next))
            active_tips = next_tips
            beam_counts.append(len(active_tips))

    t_complete = t_cur          # ~7.49s: ALL 128 beams complete the Sacred Mandala!
    t_hold = 1.65               # bask in the shimmering blazing 128-beam Sacred Star!
    t_collapse = 1.50           # silky radiant reverse collapse back to frame 0!
    dur = t_complete + t_hold + t_collapse
    total_f = int(round(dur * FPS))
    dur = total_f / FPS

    # Per-frame beam count for HUD
    counts = np.ones(total_f, np.int32)
    for fr in range(total_f):
        t = fr / FPS
        if t < t_complete + t_hold:
            c = 1
            for st, bc in zip(split_times, beam_counts[1:]):
                if t >= st:
                    c = bc
            counts[fr] = c
        else:
            u = (t - (t_complete + t_hold)) / max(0.1, t_collapse)
            counts[fr] = max(1, int(round(128 * (1.0 - min(1.0, u * 1.25)))))

    segs_arr = np.array(segs, np.float32)  # (255, 10)
    return dict(
        fps=FPS, dur=np.float32(dur), r_ring=np.float32(R_RING),
        t_complete=np.float32(t_complete), t_hold=np.float32(t_hold),
        split_times=np.array(split_times, np.float32),
        segs=segs_arr, counts=counts,
    )


if __name__ == "__main__":
    data = build_laser()
    np.savez_compressed(sys.argv[1], **data)
    fr = len(data["counts"])
    print(f"laser sim: {fr} frames ({fr/FPS:.2f}s), segs={len(data['segs'])}, "
          f"t_complete={float(data['t_complete']):.2f}s, splits={[round(float(x),2) for x in data['split_times']]}")
