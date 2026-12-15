"""Deterministic 3/4 waltz crystal chime simulation for gymno/ (Erik Satie's Gymnopédie No. 1, 1888 PD).

    ~/rifeenv/bin/python sim.py ~/88lab/gymno/sim.npz

780 frames (13.00 s @ 60 fps = 6 exact 3/4 waltz bars @ 83.1 BPM, seamless harmonic loop!).
7 suspended faceted opal crystal prisms correspond to the exact 7 melody pitches:
    A4 (69), B4 (71), C#5 (73), D5 (74), F#5 (78), G5 (79), A5 (81)
Two warm crystal resonance bowls underneath pulse on every Gmaj7 / Dmaj7 waltz beat!
"""
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 13.00
TOTAL_F = int(round(DUR * FPS))  # 780 frames
N_BEATS = 18                     # 6 bars of 3/4 waltz!
BEAT_S = DUR / N_BEATS           # 0.722222 s per quarter beat (~83.1 BPM)

# Exact 7 melody pitches of Gymnopédie No. 1 Bars 1-6 (in ascending left-to-right pitch order!)
PITCHES = [69, 71, 73, 74, 78, 79, 81]  # A4, B4, C#5, D5, F#5, G5, A5
N_PRISMS = len(PITCHES)

# Melody events: (beat_idx, midi_note, dur_beats) — 100% verbatim Erik Satie (1888, public domain)!
MELODY = [
    (7,  78, 1.0),  # Bar 3 beat 2: F#5
    (8,  81, 1.0),  # Bar 3 beat 3: A5
    (9,  79, 1.0),  # Bar 4 beat 1: G5
    (10, 78, 1.0),  # Bar 4 beat 2: F#5
    (11, 73, 1.0),  # Bar 4 beat 3: C#5
    (12, 71, 1.0),  # Bar 5 beat 1: B4
    (13, 73, 1.0),  # Bar 5 beat 2: C#5
    (14, 74, 1.0),  # Bar 5 beat 3: D5
    (15, 69, 3.0),  # Bar 6 beat 1..3: A4 (dreamy held resolution!)
]


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1888)  # Year Satie composed Gymnopédie No. 1!

    # Graceful ascending curve of 7 opal crystal prisms spanning X in [-1.56, +1.56]
    prism_x = np.linspace(-1.56, 1.56, N_PRISMS, dtype=np.float32)
    prism_z = np.array([-0.42, -0.26, -0.10, 0.04, 0.22, 0.34, 0.48], dtype=np.float32)
    prism_h = np.array([0.86, 0.80, 0.75, 0.70, 0.64, 0.59, 0.54], dtype=np.float32)

    hit_t = np.array([b * BEAT_S for b, _, _ in MELODY], dtype=np.float32)
    hit_midi = np.array([m for _, m, _ in MELODY], dtype=np.int32)
    hit_idx = np.array([PITCHES.index(m) for _, m, _ in MELODY], dtype=np.int32)

    # Waypoints for the dreamy floating pearl orb across all 13.00s (seamless loop back to f=0!)
    # During intro bars 1-2 (t = 0 .. 5.05s), orb glides calmly between left Gmaj7 bowl & right Dmaj7 bowl,
    # then kisses every exact melody crystal prism on its exact beat!
    waypoints = [
        (0.00,          -0.92, -0.18, -0.95),  # Bar 1 beat 1: over Gmaj7 left bowl
        (1 * BEAT_S,    -0.55, -0.24, -0.68),  # Bar 1 beat 2: soft waltz rise
        (3 * BEAT_S,     0.92, -0.18, -0.95),  # Bar 2 beat 1: over Dmaj7 right bowl
        (4 * BEAT_S,     0.55, -0.24, -0.58),  # Bar 2 beat 2: rising toward F#5!
        (6 * BEAT_S,     0.15, -0.22, -0.20),  # Bar 3 beat 1: breath before melody
    ]
    for bt, m, _ in MELODY:
        idx = PITCHES.index(m)
        waypoints.append((bt * BEAT_S, float(prism_x[idx]), -0.22, float(prism_z[idx])))
    # Return smoothly from final A4 (beat 15) back to exact frame-0 Gmaj7 start!
    waypoints.append((DUR, -0.92, -0.18, -0.95))

    orb = np.zeros((TOTAL_F, 3), dtype=np.float32)
    prism_glow = np.zeros((TOTAL_F, N_PRISMS), dtype=np.float32)
    prism_sway = np.zeros((TOTAL_F, N_PRISMS), dtype=np.float32)
    bowl_glow = np.zeros((TOTAL_F, 2), dtype=np.float32)  # [0]=Gmaj7 left, [1]=Dmaj7 right

    for f in range(TOTAL_F):
        t = f / FPS
        # Interpolate dreamy waltz arc between surrounding waypoints
        seg = 0
        for j in range(len(waypoints) - 1):
            if waypoints[j][0] <= t <= waypoints[j + 1][0]:
                seg = j
                break
        t0, x0, y0, z0 = waypoints[seg]
        t1, x1, y1, z1 = waypoints[seg + 1]
        u = (t - t0) / max(1e-6, t1 - t0)
        s = smoothstep(u)
        arc_z = (0.36 if seg >= 4 else 0.22) * math.sin(math.pi * u)
        arc_y = -0.16 * math.sin(math.pi * u)
        orb[f] = (
            x0 + (x1 - x0) * s,
            y0 + (y1 - y0) * s + arc_y,
            z0 + (z1 - z0) * s + arc_z,
        )

        # Prism glow & gentle pendulum wind-chime sway (with wrapped decay for seamless loop!)
        for k in range(len(MELODY)):
            dt = (t - float(hit_t[k])) % DUR
            idx = int(hit_idx[k])
            if dt < 3.6:
                g = math.exp(-dt / 0.85)
                prism_glow[f, idx] = max(prism_glow[f, idx], g)
                prism_sway[f, idx] += 0.16 * math.exp(-dt / 1.25) * math.sin(2.0 * math.pi * 1.45 * dt)

        # Left Gmaj7 bowl (bars 0,2,4 -> beats 0,1, 6,7, 12,13) & Right Dmaj7 bowl (bars 1,3,5 -> beats 3,4, 9,10, 15,16)
        for bar in range(6):
            b_idx = bar % 2
            dt_bass = (t - (bar * 3.0) * BEAT_S) % DUR
            dt_ch = (t - (bar * 3.0 + 1.0) * BEAT_S) % DUR
            bowl_glow[f, b_idx] = max(
                bowl_glow[f, b_idx],
                0.75 * math.exp(-dt_bass / 0.72),
                1.00 * math.exp(-dt_ch / 0.95),
            )

    # Soft floating dreamy golden dust motes rising gently from struck prisms & bowls (140 motes)
    N_SP = 140
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        ev = k % len(MELODY)
        t0 = float(hit_t[ev]) + rng.uniform(0.0, 0.16)
        idx = int(hit_idx[ev])
        ox = float(prism_x[idx]) + rng.uniform(-0.10, 0.10)
        oy = rng.uniform(-0.18, 0.18)
        oz = float(prism_z[idx]) + rng.uniform(-0.20, 0.20)
        vx = rng.uniform(-0.22, 0.22)
        vy = rng.uniform(-0.15, 0.15)
        vz = rng.uniform(0.32, 0.78)
        life = rng.uniform(1.1, 2.0)
        rb = rng.uniform(0.012, 0.026)
        for f in range(TOTAL_F):
            dt = (f / FPS - t0) % DUR
            if 0.0 <= dt < life:
                u = dt / life
                sp_pos[f, k] = (ox + vx * dt, oy + vy * dt, oz + vz * dt)
                sp_rad[f, k] = rb * math.sin(math.pi * u)

    seam_err = float(np.linalg.norm(orb[0] - orb[-1]))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        beat_s=np.float32(BEAT_S),
        orb=orb,
        prism_x=prism_x,
        prism_z=prism_z,
        prism_h=prism_h,
        prism_glow=prism_glow,
        prism_sway=prism_sway,
        bowl_glow=bowl_glow,
        hit_t=hit_t,
        hit_midi=hit_midi,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {len(MELODY)} Satie melody notes, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
