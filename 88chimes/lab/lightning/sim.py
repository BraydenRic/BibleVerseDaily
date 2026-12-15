"""Deterministic dielectric breakdown sim for lightning/ — "watch lightning find the shortest path".

    ~/rifeenv/bin/python sim.py <out.npz>

Tall Brushed-Gold Tesla Coil Plasma Chamber (top emitter sphere -> bottom collector sphere):
- Electric cyan-sapphire stepped lightning leaders branch downward segment-by-segment searching
  through 3D space (128 jagged dielectric branches, many dead-ending in suspenseful forks!)
- At t=7.25s, the winning leader touches the bottom golden collector orb -> MAIN RETURN STROKE!!
  All dead branches fade out while the EXACT SHORTEST PATH erupts in blazing molten gold-white
  lightning with radial electric plasma arcs, then fades smoothly to calm dark Tesla coils (exact loop!).
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

TOP_Z = 1.24
BOT_Z = -1.56
T_STRIKE = 7.25
T_HOLD1 = 10.15


def build_lightning_tree(rng):
    """Build realistic jagged 3D stepped-leader branching tree with 1 exact winning shortest path to (0,0,BOT_Z)!"""
    # segments: list of (p0, p1, gen_depth, on_main_path, t_appear)
    segs = []

    # 1. Generate the exact winning jagged main path from (0, 0, TOP_Z) -> (0, 0, BOT_Z) in 22 crisp lightning kinks!
    N_MAIN = 22
    main_pts = np.zeros((N_MAIN + 1, 3), dtype=np.float32)
    main_pts[0] = (0.0, 0.0, TOP_Z)
    main_pts[-1] = (0.0, 0.0, BOT_Z)
    for k in range(1, N_MAIN):
        u = k / N_MAIN
        # Dramatic zigzag sideways excursion in middle, homing tightly to collector orb at bottom!
        env = math.sin(math.pi * u) ** 0.75
        zx = 0.62 * math.sin(u * 3.2 * math.pi + 0.4) * env + float(rng.uniform(-0.18, 0.18)) * env
        zy = float(rng.uniform(-0.22, 0.22)) * env
        zz = TOP_Z + (BOT_Z - TOP_Z) * u
        main_pts[k] = (zx, zy, zz)

    # Smooth accelerating stepped-leader timing from t=0.35 -> T_STRIKE (7.25s)
    for k in range(N_MAIN):
        u0 = (k / N_MAIN) ** 0.88
        u1 = ((k + 1) / N_MAIN) ** 0.88
        t0 = 0.35 + (T_STRIKE - 0.35) * u0
        t1 = 0.35 + (T_STRIKE - 0.35) * u1
        segs.append((main_pts[k], main_pts[k + 1], 0, 1, t0, t1))

    # 2. Spawn realistic branching dead-end electric forks off the main path (searching left & right!)
    def add_fork(p_start, z_dir_bias, x_bias, depth, n_steps, t_start):
        cur = p_start.copy()
        t_cur = t_start
        dt_step = 0.24 / (1.0 + 0.35 * depth)
        for s in range(n_steps):
            if cur[2] < BOT_Z + 0.22:
                break
            step_len = (0.20 if depth == 1 else 0.14) * float(rng.uniform(0.8, 1.25))
            dx = x_bias * step_len * float(rng.uniform(0.55, 1.15)) + float(rng.uniform(-0.08, 0.08))
            dy = float(rng.uniform(-0.10, 0.10))
            dz = -step_len * float(rng.uniform(0.65, 1.05))
            nxt = cur + np.array([dx, dy, dz], dtype=np.float32)
            # Keep safely inside the Tesla chamber width [-1.72, +1.72]!
            nxt[0] = float(np.clip(nxt[0], -1.68, 1.68))
            nxt[2] = max(nxt[2], BOT_Z + 0.24)
            t_nxt = min(T_STRIKE - 0.06, t_cur + dt_step)
            if t_nxt <= t_cur + 0.01:
                break
            segs.append((cur.copy(), nxt.copy(), depth, 0, t_cur, t_nxt))
            # Occasionally spawn a secondary hairline sub-fork!
            if depth == 1 and s in (2, 4) and len(segs) < 135:
                sub_bias = -x_bias * 0.75 if (s == 4) else x_bias * 1.1
                add_fork(nxt, -1.0, sub_bias, 2, 3, t_nxt)
            cur = nxt
            t_cur = t_nxt

    # Spawn 14 dramatic primary forks alternating left & right along main path (including 2 close-call near-misses!)
    fork_nodes = [2, 3, 5, 6, 8, 9, 11, 12, 14, 15, 17, 18, 19, 20]
    for idx, k in enumerate(fork_nodes):
        side = -1.0 if (idx % 2 == 0) else 1.0
        t_k = segs[k][4]
        n_st = 6 if k < 14 else 4
        add_fork(main_pts[k], -1.0, side * 0.95, 1, n_st, t_k + 0.04)

    return segs


def main():
    rng = np.random.default_rng(8872)
    out_path = sys.argv[1]
    segs = build_lightning_tree(rng)
    N_SEG = len(segs)

    seg_p0 = np.array([s[0] for s in segs], dtype=np.float32)
    seg_p1 = np.array([s[1] for s in segs], dtype=np.float32)
    seg_depth = np.array([s[2] for s in segs], dtype=np.int32)
    seg_main = np.array([s[3] for s in segs], dtype=np.int32)
    seg_t0 = np.array([s[4] for s in segs], dtype=np.float32)
    seg_t1 = np.array([s[5] for s in segs], dtype=np.float32)

    seg_prog = np.zeros((TOTAL, N_SEG), dtype=np.float32)
    seg_rad = np.zeros((TOTAL, N_SEG), dtype=np.float32)
    seg_emit = np.zeros((TOTAL, N_SEG), dtype=np.float32)
    seg_gold_mix = np.zeros((TOTAL, N_SEG), dtype=np.float32)  # 0 = electric cyan, 1 = blazing return-stroke gold!
    depth_pct = np.zeros(TOTAL, dtype=np.float32)
    orb_glow = np.zeros(TOTAL, dtype=np.float32)

    for f in range(TOTAL):
        t = f / FPS
        # Clean end fade from T_HOLD1 -> 11.75s so frame TOTAL-1 == frame 0!
        end_fade = 1.0 if t <= T_HOLD1 else max(0.0, (11.75 - t) / (11.75 - T_HOLD1))

        # Compute deepest reached point for live HUD ("0% -> 99% -> CONTACT!!")
        max_reach = 0.0
        for i in range(N_SEG):
            t0, t1 = float(seg_t0[i]), float(seg_t1[i])
            is_m = int(seg_main[i])
            dp = int(seg_depth[i])

            if t < t0 or end_fade <= 0.001:
                continue
            elif t < t1:
                u = (t - t0) / max(t1 - t0, 1e-4)
            else:
                u = 1.0

            if is_m:
                z_tip = float(seg_p0[i, 2]) * (1.0 - u) + float(seg_p1[i, 2]) * u
                max_reach = max(max_reach, (TOP_Z - z_tip) / (TOP_Z - BOT_Z))

            if t < T_STRIKE:
                # Searching stepped-leader plasma crackle!
                flicker = 0.78 + 0.22 * math.sin(t * 48.0 + i * 2.3)
                base_r = 0.022 if dp == 0 else (0.015 if dp == 1 else 0.010)
                seg_prog[f, i] = u
                seg_rad[f, i] = base_r * (0.8 + 0.2 * flicker)
                seg_emit[f, i] = (4.8 if dp == 0 else (3.6 if dp == 1 else 2.6)) * flicker
                seg_gold_mix[f, i] = 0.0
            else:
                # MAIN RETURN STROKE AT T_STRIKE (7.25s)!!
                dt_s = t - T_STRIKE
                if is_m == 1:
                    # Winning shortest path ERUPTS into thick blazing liquid-gold lightning conduit!!
                    pulse = 1.0 + 0.55 * math.exp(-dt_s * 2.8) + 0.16 * math.sin(dt_s * 38.0 + i * 0.7)
                    seg_prog[f, i] = 1.0
                    seg_rad[f, i] = 0.044 * pulse * (0.3 + 0.7 * end_fade)
                    seg_emit[f, i] = (9.5 * math.exp(-dt_s * 1.4) + 5.8) * end_fade
                    seg_gold_mix[f, i] = min(1.0, dt_s / 0.12)
                else:
                    # Dead-end forks quickly dissipate into faint electric vapor so shortest path shines alone!
                    dead_fade = math.exp(-dt_s * 3.8) * end_fade
                    seg_prog[f, i] = 1.0 if dead_fade > 0.04 else 0.0
                    seg_rad[f, i] = max(0.002, (0.013 if dp == 1 else 0.009) * dead_fade)
                    seg_emit[f, i] = 3.2 * dead_fade
                    seg_gold_mix[f, i] = 0.0

        depth_pct[f] = (max_reach * 100.0) if t < T_STRIKE else (100.0 * end_fade)
        orb_glow[f] = (1.5 + 8.0 * math.exp(-max(0.0, t - T_STRIKE) * 1.8) * end_fade) if t >= T_STRIKE else (1.5 + 1.5 * max_reach)

    seam_err = float(np.max(np.abs(seg_prog[0] - seg_prog[-1]))) + float(np.max(np.abs(seg_rad[0] - seg_rad[-1])))

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        top_z=TOP_Z,
        bot_z=BOT_Z,
        seg_p0=seg_p0,
        seg_p1=seg_p1,
        seg_main=seg_main,
        seg_t0=seg_t0,
        seg_prog=seg_prog,
        seg_rad=seg_rad,
        seg_emit=seg_emit,
        seg_gold_mix=seg_gold_mix,
        depth_pct=depth_pct,
        orb_glow=orb_glow,
        t_strike=T_STRIKE,
        t_hold1=T_HOLD1,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {N_SEG} lightning segments ({int(np.sum(seg_main))} main shortest path), seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
