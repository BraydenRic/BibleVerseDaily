"""Deterministic celestial constellation sim for constellation/ — "connect 36 stars · guess the shape".

    ~/rifeenv/bin/python sim.py <out.npz>

36 diamond stars float in midnight space inside a delicate brushed-gold celestial astrolabe ring.
A blazing golden star-comet zips smoothly from star to star (1/36 -> 36/36), drawing luminous
golden constellation lines that crystallize into a breathtaking 3D Sculpted Celestial Butterfly!
Exact seamless 0.000000 loop!
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

# 36 curated 3D constellation star coordinates forming a breathtaking symmetrical Celestial Butterfly!
# Drawn in a clever curiosity-maximizing order (body -> inner curves -> sweeping upper wings -> lower tails -> antennae!)
# so viewers guess wildly until ~75% when the unmistakable butterfly silhouette locks in!
def butterfly_stars():
    # Classical parametric Temple Fay butterfly curve + sculpted royal crystal wing ribs!
    # We trace 36 ordered stars forming ONE continuous graceful symmetric path!
    pts = []
    # Right upper wing sweep (12 stars)
    ru = [
        (0.00,  0.00,  0.18),  # 0: heart center
        (0.28, -0.06,  0.42),  # 1
        (0.66, -0.14,  0.76),  # 2
        (1.12, -0.22,  1.12),  # 3
        (1.56, -0.28,  1.34),  # 4: upper wingtip peak
        (1.78, -0.24,  1.02),  # 5: outer apex
        (1.66, -0.18,  0.54),  # 6
        (1.32, -0.12,  0.16),  # 7
        (0.86, -0.08, -0.04),  # 8: wing waist notch
        # Right lower wing sweep (6 stars)
        (1.26, -0.14, -0.34),  # 9
        (1.38, -0.18, -0.78),  # 10
        (1.06, -0.14, -1.18),  # 11: lower tail jewel
        (0.62, -0.08, -1.26),  # 12
        (0.28, -0.04, -0.92),  # 13
        (0.08,  0.00, -0.46),  # 14: abdomen base
        # Center spine / tail tip -> head -> antennae (4 stars)
        (0.00,  0.04, -0.96),  # 15: lower body tip
        (0.00,  0.06, -0.20),  # 16: thorax
        (0.00,  0.06,  0.48),  # 17: crown head
        # Left upper wing sweep (mirror of right!)
        (-0.28, -0.06,  0.42), # 18
        (-0.66, -0.14,  0.76), # 19
        (-1.12, -0.22,  1.12), # 20
        (-1.56, -0.28,  1.34), # 21: left wingtip peak
        (-1.78, -0.24,  1.02), # 22
        (-1.66, -0.18,  0.54), # 23
        (-1.32, -0.12,  0.16), # 24
        (-0.86, -0.08, -0.04), # 25: left waist notch
        # Left lower wing sweep
        (-1.26, -0.14, -0.34), # 26
        (-1.38, -0.18, -0.78), # 27
        (-1.06, -0.14, -1.18), # 28
        (-0.62, -0.08, -1.26), # 29
        (-0.28, -0.04, -0.92), # 30
        (-0.08,  0.00, -0.46), # 31
        # Inner jewel eye-spots + delicate curved antennae! (4 stars)
        (-0.98, -0.20,  0.64), # 32: left jewel wing eye
        (-0.34,  0.02,  1.06), # 33: left antenna star
        ( 0.34,  0.02,  1.06), # 34: right antenna star
        ( 0.98, -0.20,  0.64), # 35: right jewel wing eye
    ]
    arr = np.array(ru, dtype=np.float32)
    # Center vertically nicely at Z = -0.08 so upper tips stay well below HUD!
    arr[:, 2] -= 0.08
    return arr


# 42 constellation line edges connecting the 36 stars into a luminous crystalline monarch butterfly!
# Ordered cleanly so each step reveals 1 more star + golden wing rib!
EDGES = [
    # Right upper wing outline
    (0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8), (8, 0),
    # Right lower wing outline
    (8, 9), (9, 10), (10, 11), (11, 12), (12, 13), (13, 14), (14, 0),
    # Central body axis
    (14, 15), (15, 16), (16, 17), (17, 0),
    # Left upper wing outline
    (0, 18), (18, 19), (19, 20), (20, 21), (21, 22), (22, 23), (23, 24), (24, 25), (25, 0),
    # Left lower wing outline
    (25, 26), (26, 27), (27, 28), (28, 29), (29, 30), (30, 31), (31, 0),
    # Inner stained-glass crystal wing veins + eyespots + antennae finale!
    (19, 32), (21, 32), (23, 32), (25, 32),
    (17, 33), (17, 34),
    (2, 35), (4, 35), (6, 35), (8, 35),
]


def main():
    out_path = sys.argv[1]
    stars = butterfly_stars()  # (36, 3)
    N_STARS = len(stars)       # 36
    N_EDGES = len(EDGES)       # 46

    # Timeline:
    # 0.00 .. 0.35s: Twinkling unconnected starfield (curiosity!)
    # 0.35 .. 8.35s: Accelerating golden comet connects all 46 constellation beams (1/36 -> 36/36!)
    # 8.35 .. 10.65s: FULL RADIANT CELESTIAL BUTTERFLY REVEAL + gentle iridescent wing flutter!!
    # 10.65 .. 12.00s: Graceful golden starburst fade back to twinkling unconnected starfield (exact loop!)
    T_DRAW0 = 0.35
    T_DRAW1 = 8.35
    T_HOLD1 = 10.65

    # Accelerating schedule for each edge (smooth power curve so early edges build curiosity, finale zips!)
    edge_t0 = np.zeros(N_EDGES, dtype=np.float32)
    edge_t1 = np.zeros(N_EDGES, dtype=np.float32)
    for e in range(N_EDGES):
        u0 = (e / N_EDGES) ** 0.84
        u1 = ((e + 1) / N_EDGES) ** 0.84
        edge_t0[e] = T_DRAW0 + (T_DRAW1 - T_DRAW0) * u0
        edge_t1[e] = T_DRAW0 + (T_DRAW1 - T_DRAW0) * u1

    # First time each of the 36 stars becomes connected!
    star_connect_t = np.full(N_STARS, T_DRAW1, dtype=np.float32)
    star_connect_t[0] = T_DRAW0
    for e, (a, b) in enumerate(EDGES):
        star_connect_t[b] = min(star_connect_t[b], edge_t1[e])
        star_connect_t[a] = min(star_connect_t[a], edge_t0[e])

    # Star colors: cyan-sapphire wingtips, liquid-gold inner body, rose-amethyst jewel eyespots!
    star_rgb = np.zeros((N_STARS, 3), dtype=np.float32)
    for i in range(N_STARS):
        x, y, z = stars[i]
        r = math.hypot(x, z)
        if i in (32, 35):
            star_rgb[i] = [1.00, 0.36, 0.72]  # Ruby-rose wing eyespots!
        elif i in (33, 34, 15, 16, 17, 0):
            star_rgb[i] = [1.00, 0.84, 0.30]  # Liquid-gold thorax & antennae
        elif r > 1.35:
            star_rgb[i] = [0.22, 0.88, 1.00]  # Electric cyan wingtips!
        else:
            star_rgb[i] = [0.64, 0.76, 1.00]  # Celestial sapphire crystal

    # Dynamic per-frame arrays
    star_pos = np.zeros((TOTAL, N_STARS, 3), dtype=np.float32)
    star_emit = np.zeros((TOTAL, N_STARS), dtype=np.float32)
    edge_prog = np.zeros((TOTAL, N_EDGES), dtype=np.float32)   # 0..1 draw/fade progress
    edge_glow = np.zeros((TOTAL, N_EDGES), dtype=np.float32)
    comet_pos = np.zeros((TOTAL, 3), dtype=np.float32)
    comet_rad = np.zeros(TOTAL, dtype=np.float32)
    stars_lit = np.zeros(TOTAL, dtype=np.int32)

    for f in range(TOTAL):
        t = f / FPS
        # Subtle graceful wing flutter ONLY during the reveal hold (t in [8.35, 10.65]), smoothly zero at seam!
        flutter = 0.0
        if T_DRAW1 <= t <= 11.40:
            env_fl = min(1.0, (t - T_DRAW1) / 0.45) * min(1.0, (11.40 - t) / 0.55)
            flutter = 0.28 * env_fl * math.sin((t - T_DRAW1) * 5.2)

        # Fade-out envelope from T_HOLD1 -> DUR - 0.15 so frame TOTAL-1 == frame 0 cleanly!
        fade_out = 1.0 if t <= T_HOLD1 else max(0.0, (11.80 - t) / (11.80 - T_HOLD1))

        # Apply subtle 3D wing hinge flutter around X=0!
        for i in range(N_STARS):
            p = stars[i].copy()
            if abs(p[0]) > 0.12 and flutter != 0.0:
                ang = flutter * (1.0 if p[0] > 0 else -1.0)
                ca, sa = math.cos(ang), math.sin(ang)
                ax = abs(p[0])
                ny = p[1] - ax * sa
                nx = (ax * ca) * (1.0 if p[0] > 0 else -1.0)
                p[0], p[1] = nx, ny
            star_pos[f, i] = p

            tw = 0.85 + 0.15 * math.sin(2.0 * math.pi * (t / DUR) * 4.0 + i * 1.1)
            if t >= star_connect_t[i] and fade_out > 0.0:
                dt_c = t - star_connect_t[i]
                flash = 6.5 * math.exp(-dt_c * 3.5)
                reveal_boost = 2.6 if (T_DRAW1 <= t <= T_HOLD1) else 0.0
                star_emit[f, i] = (1.6 * tw + (2.4 + flash + reveal_boost) * fade_out)
            else:
                star_emit[f, i] = 1.6 * tw

        # Count connected stars for HUD!
        lit = int(np.sum(star_connect_t <= t)) if t < T_HOLD1 else int(round(36 * fade_out))
        stars_lit[f] = max(0, min(36, lit))

        # Edge drawing & comet head tracking
        active_e = -1
        for e in range(N_EDGES):
            if t < edge_t0[e]:
                edge_prog[f, e] = 0.0
                edge_glow[f, e] = 0.0
            elif t <= edge_t1[e]:
                u = (t - edge_t0[e]) / max(edge_t1[e] - edge_t0[e], 1e-4)
                edge_prog[f, e] = u
                edge_glow[f, e] = 5.5
                active_e = e
                a, b = EDGES[e]
                comet_pos[f] = star_pos[f, a] * (1.0 - u) + star_pos[f, b] * u
                comet_rad[f] = 0.088
            else:
                edge_prog[f, e] = fade_out
                dt_e = t - edge_t1[e]
                rev = 2.2 if (T_DRAW1 <= t <= T_HOLD1) else 0.0
                edge_glow[f, e] = (1.8 + 3.2 * math.exp(-dt_e * 3.0) + rev) * fade_out

        if active_e < 0:
            comet_pos[f] = star_pos[f, 0]
            comet_rad[f] = 0.0001

    seam_err = float(np.max(np.abs(star_pos[0] - star_pos[-1]))) + float(np.max(np.abs(edge_prog[0] - edge_prog[-1])))

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        edges=np.array(EDGES, dtype=np.int32),
        star_pos=star_pos,
        star_rgb=star_rgb,
        star_emit=star_emit,
        edge_prog=edge_prog,
        edge_glow=edge_glow,
        comet_pos=comet_pos,
        comet_rad=comet_rad,
        stars_lit=stars_lit,
        edge_t1=edge_t1,
        star_connect_t=star_connect_t,
        t_draw1=T_DRAW1,
        t_hold1=T_HOLD1,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {N_STARS} stars & {N_EDGES} beams, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
