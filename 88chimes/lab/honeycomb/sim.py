"""Deterministic 169-cell 3D Golden Crystal Honeycomb Lattice simulation for honeycomb/ ("1 crystal -> 169 honeycomb").

    ~/rifeenv/bin/python sim.py ~/88lab/honeycomb/sim.npz

An iconic centered hexagonal crystal lattice (`R = 0..7` rings: 1 -> 7 -> 19 -> 37 -> 61 -> 91 -> 127 -> 169
hexagonal crystal prisms!) blooms outward wave-by-wave (720 f = 12.00 s @ 60 fps), each beveled honeycomb
cell rising like glowing liquid amber, topaz, champagne gold, and emerald honey until all 169 lock into a
shimmering golden honeycomb wave (`169 / 169 · PURE HONEYCOMB!`) before smoothly receding back to the 1 center
gold hexagon (`seam_err = 0.00000`).
"""
import colorsys
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames
MAX_RING = 7                     # 1 + 3*7*8 = 169 hexagons!!

T_COMPLETE = 8.75
T_FADE0 = 10.45
T_FADE1 = 11.82


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(4801)

    # Exact axial-coordinate centered hexagonal grid (rings 0..7 -> exact 169 hexagons!)
    # Spacing S = 0.168 so all 8 rings (169 cells, max R = 7*sqrt(3)*0.168 = 2.037) fit 100% INSIDE the R=2.25 gold tray!
    CELL_S = 0.168
    cells = []
    for q in range(-MAX_RING, MAX_RING + 1):
        for r in range(-MAX_RING, MAX_RING + 1):
            s = -q - r
            ring = max(abs(q), abs(r), abs(s))
            if ring <= MAX_RING:
                # Pointy-top hex axial -> Cartesian (x, y)
                x = CELL_S * math.sqrt(3.0) * (q + 0.5 * r)
                y = CELL_S * 1.5 * r
                ang = math.atan2(y, x) % (2.0 * math.pi)
                cells.append((ring, ang, x, y))

    # Sort cleanly by ring ascending, then smoothly around angle (spiral golden bloom!)
    cells.sort(key=lambda c: (c[0], c[1]))
    N_HEX = len(cells)
    assert N_HEX == 169

    hex_xy = np.array([(c[2], c[3]) for c in cells], dtype=np.float32)
    hex_ring = np.array([c[0] for c in cells], dtype=np.int32)
    hex_ang = np.array([c[1] for c in cells], dtype=np.float32)

    # Rich luxury honey-gold -> warm amber -> rose-topaz -> royal turquoise-gold radial gemstone gradient!
    hex_rgb = np.zeros((N_HEX, 3), dtype=np.float32)
    RING_COLS = [
        (1.00, 0.86, 0.30),  # Ring 0: pure royal honey gold
        (1.00, 0.74, 0.18),  # Ring 1: warm nectar gold
        (1.00, 0.58, 0.12),  # Ring 2: deep liquid amber
        (0.98, 0.40, 0.22),  # Ring 3: sunset topaz
        (0.94, 0.26, 0.44),  # Ring 4: ruby-honey blossom
        (0.66, 0.30, 0.92),  # Ring 5: royal amethyst glow
        (0.18, 0.68, 0.98),  # Ring 6: sapphire nectar
        (0.16, 0.90, 0.68),  # Ring 7: emerald crown border!
    ]
    for i in range(N_HEX):
        hex_rgb[i] = RING_COLS[int(hex_ring[i])]

    # Ring activation times (Ring 0 already blooming at t = 0.0 -> Rings 1..7 trigger accelerating waves!)
    ring_t0 = np.array([0.00, 0.72, 1.62, 2.62, 3.72, 4.90, 6.18, 7.45], dtype=np.float32)
    # Individual cell pop-up time sweeps rapidly around each ring!
    cell_t = np.zeros(N_HEX, dtype=np.float32)
    for i in range(N_HEX):
        rn = int(hex_ring[i])
        if rn == 0:
            cell_t[i] = 0.0
        else:
            # Sweep smoothly around the 6*rn cells in ring rn in ~0.78s (faster in outer rings!)
            sweep = 0.72 if rn < 7 else 0.95
            cell_t[i] = float(ring_t0[rn]) + sweep * (float(hex_ang[i]) / (2.0 * math.pi))

    hex_h = np.zeros((TOTAL_F, N_HEX), dtype=np.float32)      # Height / scale Z of each crystal hex column!
    hex_emit = np.zeros((TOTAL_F, N_HEX), dtype=np.float32)
    cells_lit = np.zeros(TOTAL_F, dtype=np.int32)

    for f in range(TOTAL_F):
        t = f / FPS
        lit = 0
        for i in range(N_HEX):
            rn = int(hex_ring[i])
            tc = float(cell_t[i])
            if rn == 0:
                lit += 1
                # Center master gold hexagon stays majestically raised all 12s, pulsing gently!
                wave_z = 0.24 * math.sin(2 * math.pi * 2.5 * (t - T_COMPLETE)) if (T_COMPLETE <= t < T_FADE0) else 0.0
                hex_h[f, i] = 0.62 + wave_z
                hex_emit[f, i] = 0.55 + (0.75 * math.exp(-(t - T_COMPLETE) / 0.50) if T_COMPLETE <= t < T_FADE0 else 0.0)
            elif t < tc:
                hex_h[f, i] = 0.0
                hex_emit[f, i] = 0.0
            elif t < T_FADE0:
                lit += 1
                dt_c = t - tc
                u_pop = min(1.0, dt_c / 0.28)
                # Springy overshoot rise as each crystal hexagon crystallizes!
                spring = smoothstep(u_pop) + 0.14 * math.sin(math.pi * u_pop) * math.exp(-dt_c / 0.18)
                base_h = 0.56 - 0.032 * rn
                # Radiant hexagonal ripple wave propagating outward after T_COMPLETE!
                ripple = 0.0
                r_emit = 0.0
                if t >= T_COMPLETE:
                    dt_w = t - T_COMPLETE
                    phase = dt_w * 5.2 - rn * 0.55
                    ripple = 0.22 * math.sin(phase) * math.exp(-dt_w / 1.8)
                    r_emit = 0.90 * math.exp(-((dt_w * 6.5 - rn) / 1.15) ** 2)
                hex_h[f, i] = max(0.02, base_h * spring + ripple)
                hex_emit[f, i] = 0.28 + 1.15 * math.exp(-dt_c / 0.24) + r_emit
            else:
                # Reverse outer-to-inner crystal fold (Ring 7 -> Ring 1) back to lone Center Hexagon!
                rev_delay = (MAX_RING - rn) * 0.13
                u_f = (t - (T_FADE0 + rev_delay)) / 0.42
                base_h = 0.56 - 0.032 * rn
                if u_f <= 0.0:
                    lit += 1
                    hex_h[f, i] = base_h
                    hex_emit[f, i] = 0.50
                elif u_f < 1.0:
                    s_r = 1.0 - smoothstep(u_f)
                    hex_h[f, i] = base_h * s_r
                    hex_emit[f, i] = 0.50 + 1.8 * math.sin(math.pi * u_f)
                else:
                    hex_h[f, i] = 0.0
                    hex_emit[f, i] = 0.0

        cells_lit[f] = lit

    # 220 Molten-Honey Golden Sparks rising across the 169-cell lattice right at T_COMPLETE!
    N_SP = 220
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        ci = k % N_HEX
        ox, oy = float(hex_xy[ci, 0]), float(hex_xy[ci, 1])
        delay = rng.uniform(0.0, 0.30)
        vz = rng.uniform(1.0, 2.8)
        life = rng.uniform(0.65, 1.25)
        rb = rng.uniform(0.014, 0.030)
        for f in range(TOTAL_F):
            dt = f / FPS - (T_COMPLETE + delay)
            if 0.0 <= dt < life:
                u = dt / life
                sp_pos[f, k] = (ox, oy, 0.35 + vz * dt)
                sp_rad[f, k] = rb * (1.0 - u * u)

    seam_err = float(np.max(np.abs(hex_h[0] - hex_h[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        t_complete=np.float32(T_COMPLETE),
        t_fade0=np.float32(T_FADE0),
        hex_xy=hex_xy,
        hex_ring=hex_ring,
        hex_rgb=hex_rgb,
        ring_t0=ring_t0,
        cell_t=cell_t,
        hex_h=hex_h,
        hex_emit=hex_emit,
        cells_lit=cells_lit,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_HEX} crystal hexagons (8 rings), seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
