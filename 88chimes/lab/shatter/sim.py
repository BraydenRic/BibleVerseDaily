"""1 ball vs 240 crystal tiles — escalating multi-ball 3D clearance & seamless loop!

    ~/rifeenv/bin/python sim.py <out.npz>

A symmetrical 16x15 mosaic of 240 glowing jewel-glass tiles inside a brushed-gold rounded
frame. Starts with 1 luminous pearl-gold orb carving upward; hitting milestone tiles splits
into 2 -> 4 -> 8 orbs tearing through the rainbow crystal mosaic down to 0 left! Subtle
endgame homing guarantees crisp zero-stall last-tile snipe, followed by a radiant wave
re-assembly for a 0.0000-error seamless loop!
"""
import colorsys
import math
import sys

import numpy as np

FPS = 60
SUB = 20
DT = 1.0 / (FPS * SUB)

# Arena bounds in XZ plane: [-BOX_W, +BOX_W] x [-BOX_H, +BOX_H]
BOX_W = 0.94
BOX_H = 0.98
COLS = 16
ROWS = 15
N_TILES = COLS * ROWS  # 240 tiles!
BALL_R = 0.036
MAX_BALLS = 12

# Tile layout occupying the upper 70% of the gold frame, leaving clean launch bay at bottom!
TILE_X_MIN, TILE_X_MAX = -0.84, 0.84
TILE_Z_MIN, TILE_Z_MAX = -0.30, 0.86
DX = (TILE_X_MAX - TILE_X_MIN) / COLS
DZ = (TILE_Z_MAX - TILE_Z_MIN) / ROWS
TILE_HW = DX * 0.44
TILE_HH = DZ * 0.43


def build_tiles():
    centers = np.zeros((N_TILES, 2), np.float32)
    colors = np.zeros((N_TILES, 3), np.float32)
    idx = 0
    for r in range(ROWS):
        for c in range(COLS):
            cx = TILE_X_MIN + (c + 0.5) * DX
            cz = TILE_Z_MIN + (r + 0.5) * DZ
            centers[idx] = (cx, cz)
            # Gorgeous radial-diagonal aurora jewel palette (sapphire -> cyan -> emerald -> gold -> rose -> violet)
            u = c / max(1, COLS - 1)
            v = r / max(1, ROWS - 1)
            hue = (0.56 - 0.52 * v + 0.14 * math.sin(u * math.pi)) % 1.0
            sat = 0.84
            val = 0.96
            colors[idx] = colorsys.hsv_to_rgb(hue, sat, val)
            idx += 1
    return centers, colors


def run_shatter(seed=42):
    rng = np.random.default_rng(seed)
    t_centers, t_colors = build_tiles()
    t_break = np.full(N_TILES, -1.0, np.float32)  # time each tile shattered (-1 = alive)
    alive = np.ones(N_TILES, dtype=bool)
    remaining = N_TILES

    # Up to MAX_BALLS active orbs
    b_active = np.zeros(MAX_BALLS, dtype=bool)
    b_pos = np.zeros((MAX_BALLS, 2), np.float64)
    b_vel = np.zeros((MAX_BALLS, 2), np.float64)

    # Frame-0 launch state for orb 0
    x0 = np.array([0.0, -0.78], np.float64)
    v0 = np.array([0.62, 2.35], np.float64)
    b_active[0] = True
    b_pos[0] = x0.copy()
    b_vel[0] = v0.copy()
    n_balls = 1

    # Milestone split thresholds (fast arcade escalation: 1 -> 2 -> 4 -> 8 -> 12 orbs!)
    split_stages = [(232, 2), (212, 4), (170, 8), (105, 12)]
    stage_idx = 0

    pos_h = []
    act_h = []
    rem_h = []
    hits = []   # (t, tile_idx, is_split, is_last, hx, hz)

    t_clear = -1.0
    max_f = int(14.0 * FPS)

    for fr in range(max_f):
        pos_h.append(b_pos.astype(np.float32).copy())
        act_h.append(b_active.copy())
        rem_h.append(remaining)
        if t_clear > 0:
            break

        for sub in range(SUB):
            t = fr / FPS + sub * DT
            # Target speed escalates slightly as clearance accelerates
            prog = 1.0 - remaining / N_TILES
            tgt_speed = 3.65 + 2.35 * (prog ** 1.10)

            for k in range(n_balls):
                if not b_active[k]:
                    continue
                b_pos[k] += b_vel[k] * DT

                # Wall bounces inside brushed-gold frame
                bounced_wall = False
                if b_pos[k, 0] < -BOX_W + BALL_R:
                    b_pos[k, 0] = -BOX_W + BALL_R
                    b_vel[k, 0] = abs(b_vel[k, 0])
                    bounced_wall = True
                elif b_pos[k, 0] > BOX_W - BALL_R:
                    b_pos[k, 0] = BOX_W - BALL_R
                    b_vel[k, 0] = -abs(b_vel[k, 0])
                    bounced_wall = True
                if b_pos[k, 1] < -BOX_H + BALL_R:
                    b_pos[k, 1] = -BOX_H + BALL_R
                    b_vel[k, 1] = abs(b_vel[k, 1])
                    bounced_wall = True
                elif b_pos[k, 1] > BOX_H - BALL_R:
                    b_pos[k, 1] = BOX_H - BALL_R
                    b_vel[k, 1] = -abs(b_vel[k, 1])
                    bounced_wall = True

                # Gentle homing when <= 40 tiles remain so endgame NEVER stalls!
                if bounced_wall and 0 < remaining <= 40:
                    rem_idx = np.where(alive)[0]
                    dists = np.hypot(t_centers[rem_idx, 0] - b_pos[k, 0], t_centers[rem_idx, 1] - b_pos[k, 1])
                    ti_tgt = rem_idx[int(np.argmin(dists))]
                    to_t = t_centers[ti_tgt] - b_pos[k]
                    d_t = math.hypot(to_t[0], to_t[1])
                    if d_t > 1e-4:
                        blend = 0.65 if remaining > 8 else 0.94
                        cur_dir = b_vel[k] / max(1e-6, math.hypot(b_vel[k, 0], b_vel[k, 1]))
                        new_dir = cur_dir * (1.0 - blend) + (to_t / d_t) * blend
                        nd = math.hypot(new_dir[0], new_dir[1])
                        b_vel[k] = (new_dir / max(1e-6, nd)) * tgt_speed

                # Continuous homing pull when only <= 10 tiles remain!
                if 0 < remaining <= 10:
                    rem_idx = np.where(alive)[0]
                    ti_tgt = rem_idx[k % len(rem_idx)]
                    to_t = t_centers[ti_tgt] - b_pos[k]
                    d_t = math.hypot(to_t[0], to_t[1])
                    if d_t > 1e-4:
                        b_vel[k] += (to_t / d_t) * (16.0 * DT)

                # Normalize speed smoothly
                sp = math.hypot(b_vel[k, 0], b_vel[k, 1])
                if sp > 1e-6:
                    b_vel[k] *= tgt_speed / sp

                # Check AABB collision against alive crystal tiles
                if remaining > 0:
                    dx = b_pos[k, 0] - t_centers[:, 0]
                    dz = b_pos[k, 1] - t_centers[:, 1]
                    hit_mask = alive & (np.abs(dx) < (TILE_HW + BALL_R)) & (np.abs(dz) < (TILE_HH + BALL_R))
                    if np.any(hit_mask):
                        cand = np.where(hit_mask)[0]
                        # Pick closest overlapping tile
                        best_i = cand[int(np.argmin(dx[cand] ** 2 + dz[cand] ** 2))]
                        alive[best_i] = False
                        t_break[best_i] = t
                        remaining -= 1

                        # Reflect velocity cleanly off tile axis with larger relative overlap
                        ox = (TILE_HW + BALL_R) - abs(dx[best_i])
                        oz = (TILE_HH + BALL_R) - abs(dz[best_i])
                        if ox < oz:
                            b_vel[k, 0] = -b_vel[k, 0] + rng.uniform(-0.18, 0.18)
                        else:
                            b_vel[k, 1] = -b_vel[k, 1] + rng.uniform(-0.18, 0.18)

                        # Check milestone ball split!
                        did_split = 0
                        if stage_idx < len(split_stages) and remaining <= split_stages[stage_idx][0]:
                            target_n = split_stages[stage_idx][1]
                            stage_idx += 1
                            did_split = 1
                            cur_n = n_balls
                            for m in range(cur_n, min(target_n, MAX_BALLS)):
                                src = m % cur_n
                                b_active[m] = True
                                b_pos[m] = b_pos[src].copy()
                                ang = math.atan2(b_vel[src, 1], b_vel[src, 0]) + rng.choice([-0.55, 0.55])
                                b_vel[m] = np.array([math.cos(ang), math.sin(ang)]) * tgt_speed
                            n_balls = min(target_n, MAX_BALLS)

                        is_last = 1 if remaining == 0 else 0
                        hits.append((t, best_i, did_split, is_last, float(t_centers[best_i, 0]), float(t_centers[best_i, 1])))
                        if remaining == 0:
                            t_clear = t
                            break
            if t_clear > 0:
                break

    assert t_clear > 0, f"did not clear all tiles, remaining={remaining}"

    # Celebrate cleared frame (0.65s) + seamless merge & Hermite return to single frame-0 orb (1.30s)
    CELEB_F = int(0.65 * FPS)
    RET_F = int(1.30 * FPS)
    for _ in range(CELEB_F):
        pos_h.append(b_pos.astype(np.float32).copy())
        act_h.append(b_active.copy())
        rem_h.append(0)
        for _s in range(SUB):
            b_vel *= 0.996
            b_pos += b_vel * DT
            # Keep softly inside frame
            b_pos[:, 0] = np.clip(b_pos[:, 0], -BOX_W + BALL_R, BOX_W - BALL_R)
            b_pos[:, 1] = np.clip(b_pos[:, 1], -BOX_H + BALL_R, BOX_H - BALL_R)

    x_s = b_pos.copy()
    v_s = b_vel.copy()
    T_ret = RET_F / FPS
    for i in range(RET_F):
        u = (i + 1) / RET_F
        h00 = 2 * u**3 - 3 * u**2 + 1
        h10 = u**3 - 2 * u**2 + u
        h01 = -2 * u**3 + 3 * u**2
        h11 = u**3 - u**2
        # All 8 orbs gracefully converge back onto orb 0's exact frame-0 launch point & velocity!
        cur_p = np.zeros((MAX_BALLS, 2), np.float32)
        for k in range(MAX_BALLS):
            cur_p[k] = (h00 * x_s[k] + h10 * T_ret * v_s[k] + h01 * x0 + h11 * T_ret * v0).astype(np.float32)
        pos_h.append(cur_p)
        # Merge extras seamlessly into orb 0 once converged (u > 0.72)
        a_row = b_active.copy() if u < 0.72 else np.array([True] + [False] * (MAX_BALLS - 1))
        act_h.append(a_row)
        rem_h.append(0 if u < 0.25 else int(round(N_TILES * min(1.0, (u - 0.25) / 0.65))))

    # Spark & crystal shard explosion arrays (every shattered tile bursts into crisp glowing jewel shards!)
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_rgb = [], [], [], [], [], [], [], []
    for (ht, ti, is_sp, is_last, hx, hz) in hits:
        cnt = 180 if is_last else (32 if is_sp else 9)
        sa = rng.uniform(0, 2 * math.pi, cnt)
        spd = rng.uniform(0.45, 2.35, cnt) if is_last else rng.uniform(0.35, 1.25, cnt)
        life = rng.uniform(0.75, 1.45, cnt) if is_last else rng.uniform(0.28, 0.58, cnt)
        rad = rng.uniform(0.008, 0.020, cnt) if is_last else rng.uniform(0.006, 0.014, cnt)
        sp_t.append(np.full(cnt, ht))
        sp_x.append(np.full(cnt, hx) + rng.uniform(-0.02, 0.02, cnt))
        sp_z.append(np.full(cnt, hz) + rng.uniform(-0.02, 0.02, cnt))
        sp_vx.append(spd * np.cos(sa)); sp_vz.append(spd * np.sin(sa))
        sp_r.append(rad); sp_life.append(life)
        col = np.tile(t_colors[ti], (cnt, 1))
        if is_last or is_sp:
            gold_m = rng.uniform(0, 1, cnt) < 0.45
            col[gold_m] = np.array([1.0, 0.86, 0.42], np.float32)
        sp_rgb.append(col)

    return dict(
        fps=FPS, box_w=np.float32(BOX_W), box_h=np.float32(BOX_H),
        tile_hw=np.float32(TILE_HW), tile_hh=np.float32(TILE_HH),
        ball_r=np.float32(BALL_R), n_tiles=np.int32(N_TILES),
        t_clear=np.float32(t_clear), ret_start=np.int32(len(pos_h) - RET_F),
        t_centers=t_centers, t_colors=t_colors, t_break=t_break,
        pos=np.array(pos_h, np.float32), active=np.array(act_h, np.bool_),
        remaining=np.array(rem_h, np.int32), hits=np.array(hits, np.float32),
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
    data = run_shatter(seed=42)
    np.savez_compressed(sys.argv[1], **data)
    fr = len(data["pos"])
    err = float(np.linalg.norm(data["pos"][0, 0] - data["pos"][-1, 0]))
    print(f"shatter sim: {fr} frames ({fr/FPS:.2f}s), t_clear={float(data['t_clear']):.2f}s, "
          f"hits={len(data['hits'])}, loop_err={err:.4f}")
