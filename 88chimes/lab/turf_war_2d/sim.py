"""4-Color Elevated-2.5D Pong Wars Territory Conquest simulation & Monte Carlo drama-seed hunter.

Run with `/home/lm1/rifeenv/bin/python`:
    ~/rifeenv/bin/python sim.py [/home/lm1/88lab/turf_war_2d/sim.npz] [--seeds 600] [--seed <fixed>]

Theme: `obsidian_gold` Elevated 2.5D (~36.00s @ 60fps = 2,160 frames).
Board: 16x16 = 256 tactile beveled ceramic tiles inside a machined 1.84x1.84m champagne-gold frame:
  0: AMBER   (#FFB64D) — Top-Left
  1: CYAN    (#56D4FF) — Top-Right
  2: CRIMSON (#FF5470) — Bottom-Left
  3: EMERALD (#2CE5A7) — Bottom-Right

Gameplay & Escalation Rules:
  - 0.0s - 2.0s: Clean opening lock-in hold ("Pick your color before it starts", 25/25/25/25).
  - 2.0s+: 4 glossy marbles bounce cleanly off enemy tiles, flipping each struck tile to their
    color with a 3D mechanical 180-deg flip-pop and pentatonic/lydian marimba note.
    Open-turf kinetic momentum allows fast breakaways; severing enemy pockets disconnected from
    the enemy's marble captures the cut-off orphan island in a rippling ceramic domino cascade!
  - 10.0s (SURGE MODE): +25% speed + 2-tile directional shockwave splash every 8th flip
    (blasting a breach so marbles can tunnel behind enemy lines!).
  - 0% territory -> ELIMINATED (marble shatters into micro-sparks + shockwave + elimination chime).
  - 20.0s (FINAL SHOWDOWN): Additional speed ramp + escalating shockwave splashes so the 1v1
    finale sweeps explosively to 100% total conquest around 32-34s with 0.35x micro-slowmo right
    on the winning elimination!
"""
from __future__ import annotations

import argparse
import math
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

# ---------------------------------------------------------------------------
# Shared Scene & Palette Constants
# ---------------------------------------------------------------------------
FPS = 60
DUR = 36.0
N_FRAMES = int(round(DUR * FPS))  # 2,160 frames
GRID_N = 16
N_TILES = GRID_N * GRID_N  # 256

ARENA_W = 1.84
ARENA_H = 1.84
CELL_SIZE = ARENA_W / GRID_N  # 0.115 m
BALL_R_CELL = 0.34
BALL_R_WORLD = BALL_R_CELL * CELL_SIZE  # 0.0391 m

T_LAUNCH = 2.0
T_SURGE = 10.0
T_SHOWDOWN = 20.0

COLOR_NAMES = ("AMBER", "CYAN", "CRIMSON", "EMERALD")
COLOR_HEX = ("#FFB64D", "#56D4FF", "#FF5470", "#2CE5A7")
COLOR_RGB = np.array(
    [
        [255, 182, 77],
        [86, 212, 255],
        [255, 84, 112],
        [44, 229, 167],
    ],
    dtype=np.uint8,
)

MAX_WAVES = 8
MAX_SPARKS = 64
FLIP_ANIM_S = 0.24

RING_OFFSETS = sorted(
    [(dr, dc) for dr in range(-4, 5) for dc in range(-4, 5) if not (dr == 0 and dc == 0)],
    key=lambda x: x[0] * x[0] + x[1] * x[1],
)


def cell_to_world(cx: float, cy: float) -> tuple[float, float]:
    """Map grid coordinates (cx in [0,16] left->right, cy in [0,16] top->bottom) to world (X, Z)."""
    wx = -0.5 * ARENA_W + cx * CELL_SIZE
    wz = +0.5 * ARENA_H - cy * CELL_SIZE
    return wx, wz


def _enforce_angle(vx: float, vy: float, speed: float, min_ratio: float = 0.22) -> tuple[float, float]:
    mag = math.hypot(vx, vy)
    if mag < 1e-9:
        vx, vy = 0.7071068, 0.7071068
    else:
        vx /= mag
        vy /= mag
    if abs(vx) < min_ratio:
        vx = math.copysign(min_ratio, vx if vx != 0.0 else 1.0)
        vy = math.copysign(math.sqrt(max(1e-6, 1.0 - vx * vx)), vy if vy != 0.0 else 1.0)
    if abs(vy) < min_ratio:
        vy = math.copysign(min_ratio, vy if vy != 0.0 else 1.0)
        vx = math.copysign(math.sqrt(max(1e-6, 1.0 - vy * vy)), vx if vx != 0.0 else 1.0)
    return vx * speed, vy * speed


def _capture_orphans(
    grid: list[int],
    counts: list[int],
    victim: int,
    attacker: int,
    vbx: float,
    vby: float,
    src_r: int,
    src_c: int,
    record_cells: bool = False,
) -> list[tuple[int, int, int]]:
    """Any disconnected island of `victim` tiles severed from `victim`'s marble falls to `attacker`."""
    vc = max(0, min(GRID_N - 1, int(vbx)))
    vr = max(0, min(GRID_N - 1, int(vby)))
    start = vr * GRID_N + vc
    if grid[start] != victim:
        best_d = 9999
        start = -1
        for idx in range(N_TILES):
            if grid[idx] == victim:
                d = abs((idx & 15) - vc) + abs((idx >> 4) - vr)
                if d < best_d:
                    best_d = d
                    start = idx
        if start < 0:
            return []

    vis = [False] * N_TILES
    q = deque([start])
    vis[start] = True
    while q:
        u = q.popleft()
        r0, c0 = u >> 4, u & 15
        if r0 > 0 and not vis[u - 16] and grid[u - 16] == victim:
            vis[u - 16] = True
            q.append(u - 16)
        if r0 < 15 and not vis[u + 16] and grid[u + 16] == victim:
            vis[u + 16] = True
            q.append(u + 16)
        if c0 > 0 and not vis[u - 1] and grid[u - 1] == victim:
            vis[u - 1] = True
            q.append(u - 1)
        if c0 < 15 and not vis[u + 1] and grid[u + 1] == victim:
            vis[u + 1] = True
            q.append(u + 1)

    captured: list[tuple[int, int, int]] = []
    for idx in range(N_TILES):
        if grid[idx] == victim and not vis[idx]:
            grid[idx] = attacker
            counts[victim] -= 1
            counts[attacker] += 1
            if record_cells:
                rr, cc = idx >> 4, idx & 15
                mdist = abs(rr - src_r) + abs(cc - src_c)
                captured.append((rr, cc, mdist))
    return captured


def run_sim_core(seed: int, record_full: bool = False, max_sim_s: float = 35.8) -> dict[str, Any]:
    """Run deterministic 4-color Pong Wars Territory Conquest simulation for a given seed."""
    rng = np.random.default_rng(seed)

    grid = [(2 if r >= 8 else 0) + (1 if c >= 8 else 0) for r in range(GRID_N) for c in range(GRID_N)]
    counts = [64, 64, 64, 64]

    quad_centers = [(4.0, 4.0), (12.0, 4.0), (4.0, 12.0), (12.0, 12.0)]
    bx = [quad_centers[i][0] + float(rng.uniform(-2.4, 2.4)) for i in range(4)]
    by = [quad_centers[i][1] + float(rng.uniform(-2.4, 2.4)) for i in range(4)]
    vx = [0.0] * 4
    vy = [0.0] * 4
    base_s = 19.2
    cd_base = 0.148

    for i in range(4):
        ang = float(rng.uniform(0.0, 2.0 * math.pi))
        vx[i], vy[i] = _enforce_angle(math.cos(ang), math.sin(ang), base_s, 0.24)

    alive = [True, True, True, True]
    alive_count = 4
    direct_flips = [0, 0, 0, 0]
    next_flip_t = [T_LAUNCH] * 4
    pierce_until = [-1.0] * 4
    run_dist = [0.0] * 4

    # Drama scoring trackers
    min_pct = [25.0, 25.0, 25.0, 25.0]
    min_t = [T_LAUNCH, T_LAUNCH, T_LAUNCH, T_LAUNCH]
    min_rank_at_min = [1, 1, 1, 1]
    worst_rank = [1, 1, 1, 1]
    lead_changes = 0
    late_lead_changes = 0
    prev_leader = -1
    behind_in_1v1 = [False, False, False, False]

    # Events:
    # elim: (t_sim, victim, killer, vx_cell, vy_cell)
    # flip: (t_sim, r, c, old, new, ball, is_splash, cascade_dist)
    #       is_splash: 0=direct hit, 1=shockwave splash, 2=severed orphan cascade
    elim_events: list[tuple[float, int, int, float, float]] = []
    flip_events: list[tuple[float, int, int, int, int, int, int, int]] = []
    wall_events: list[tuple[float, float, int]] = []
    b2b_events: list[tuple[float, float]] = []
    splash_wave_events: list[tuple[float, float, float, int, int]] = []  # (t_sim, wx, wz, col, power)
    last_b2b_t = -1.0

    sub_hz = 240
    dt = 1.0 / sub_hz
    n_steps = int(round((max_sim_s - T_LAUNCH) * sub_hz))

    hist_t: list[float] = []
    hist_bx: list[tuple[float, float, float, float]] = []
    hist_by: list[tuple[float, float, float, float]] = []
    hist_vx: list[tuple[float, float, float, float]] = []
    hist_vy: list[tuple[float, float, float, float]] = []
    hist_alive: list[tuple[int, int, int, int]] = []
    hist_counts: list[tuple[int, int, int, int]] = []

    if record_full:
        hist_t.append(0.0)
        hist_bx.append(tuple(bx))
        hist_by.append(tuple(by))
        hist_vx.append((0.0, 0.0, 0.0, 0.0))
        hist_vy.append((0.0, 0.0, 0.0, 0.0))
        hist_alive.append((1, 1, 1, 1))
        hist_counts.append(tuple(counts))

        hist_t.append(T_LAUNCH)
        hist_bx.append(tuple(bx))
        hist_by.append(tuple(by))
        hist_vx.append(tuple(vx))
        hist_vy.append(tuple(vy))
        hist_alive.append((1, 1, 1, 1))
        hist_counts.append(tuple(counts))

    R = BALL_R_CELL
    R2 = R * R
    R_B2B = 2.0 * R
    R_B2B2 = R_B2B * R_B2B
    lo_b = R
    hi_b = GRID_N - R
    winner = -1
    t_win_sim = -1.0

    jit = rng.uniform(-0.18, 0.18, size=8192)
    jp = 0

    for step in range(1, n_steps + 1):
        t_now = T_LAUNCH + step * dt

        if t_now < T_SURGE:
            v_tier = base_s
            cd = cd_base
            max_kin = 3
            dpb = 1.62
        elif t_now < T_SHOWDOWN:
            # SURGE MODE: +25% speed + 2-tile shockwave splash every 8th flip
            v_tier = base_s * 1.25
            cd = cd_base * 0.76
            max_kin = 7
            dpb = 1.18
        else:
            # FINAL SHOWDOWN: step up again & build relentless momentum to 100% conquest
            u = min(1.0, (t_now - T_SHOWDOWN) / 9.0)
            v_tier = base_s * (1.66 + 0.64 * u)
            cd = cd_base * (0.58 - 0.20 * u)
            max_kin = int(8 + 9 * u)
            dpb = 0.92 - 0.24 * u

        for i in range(4):
            if not alive[i]:
                continue

            if alive_count <= 1:
                # Victorious calm cruise across conquered mosaic
                spd = min(11.5, v_tier * 0.42)
            else:
                spd = v_tier * (1.0 + 0.72 * min(1.0, run_dist[i] / 7.5))

            m = math.hypot(vx[i], vy[i])
            if m > 1e-9:
                vx[i] = vx[i] / m * spd
                vy[i] = vy[i] / m * spd

            run_dist[i] += spd * dt
            nx = bx[i] + vx[i] * dt
            ny = by[i] + vy[i] * dt
            hw = False

            if nx < lo_b:
                nx = lo_b
                vx[i] = abs(vx[i])
                hw = True
            elif nx > hi_b:
                nx = hi_b
                vx[i] = -abs(vx[i])
                hw = True

            if ny < lo_b:
                ny = lo_b
                vy[i] = abs(vy[i])
                hw = True
            elif ny > hi_b:
                ny = hi_b
                vy[i] = -abs(vy[i])
                hw = True

            if hw:
                if record_full:
                    wall_events.append((t_now, nx, i))
                ang = math.atan2(vy[i], vx[i]) + float(jit[jp & 8191])
                jp += 1
                # Endgame frontier guidance on outer walls when a leader crosses wide open turf
                if alive_count > 1 and t_now >= 15.0 and counts[i] >= 80:
                    sx_e = 0.0
                    sy_e = 0.0
                    n_e = 0
                    for idx_e in range(N_TILES):
                        if grid[idx_e] != i:
                            sx_e += (idx_e & 15) + 0.5
                            sy_e += (idx_e >> 4) + 0.5
                            n_e += 1
                    if n_e > 0:
                        aim = math.atan2(sy_e / n_e - ny, sx_e / n_e - nx)
                        diff = ((aim - ang + math.pi) % (2.0 * math.pi)) - math.pi
                        if abs(diff) < 1.4:
                            ang += 0.42 * diff
                vx[i], vy[i] = _enforce_angle(math.cos(ang), math.sin(ang), spd, 0.22)

            bx[i] = nx
            by[i] = ny
            if alive_count <= 1:
                continue

            cc = max(0, min(GRID_N - 1, int(nx)))
            cr = max(0, min(GRID_N - 1, int(ny)))

            best_d2 = R2
            br = -1
            bc = -1
            bdx = 0.0
            bdy = 0.0
            bpx = 0.0
            bpy = 0.0

            r_lo = cr - 1 if cr > 0 else 0
            r_hi = cr + 1 if cr < GRID_N - 1 else GRID_N - 1
            c_lo = cc - 1 if cc > 0 else 0
            c_hi = cc + 1 if cc < GRID_N - 1 else GRID_N - 1

            for rr in range(r_lo, r_hi + 1):
                ro = rr * GRID_N
                py_cl = ny if (rr <= ny <= rr + 1.0) else (float(rr) if ny < rr else float(rr + 1))
                dy = ny - py_cl
                dy2 = dy * dy
                if dy2 >= best_d2:
                    continue
                for col in range(c_lo, c_hi + 1):
                    if grid[ro + col] == i:
                        continue
                    px_cl = nx if (col <= nx <= col + 1.0) else (float(col) if nx < col else float(col + 1))
                    dx = nx - px_cl
                    d2 = dx * dx + dy2
                    if d2 < best_d2:
                        best_d2 = d2
                        br = rr
                        bc = col
                        bdx = dx
                        bdy = dy
                        bpx = px_cl
                        bpy = py_cl

            if br >= 0:
                idx = br * GRID_N + bc
                splash_n = 0
                did_flip = False
                surge_extra = 0
                touched: set[int] = set()

                if t_now >= next_flip_t[i]:
                    old = grid[idx]
                    grid[idx] = i
                    next_flip_t[i] = t_now + cd
                    counts[old] -= 1
                    counts[i] += 1
                    direct_flips[i] += 1
                    did_flip = True
                    touched.add(old)
                    if record_full:
                        flip_events.append((t_now, br, bc, old, i, i, 0, 0))
                    if alive[old] and counts[old] == 0:
                        alive[old] = False
                        alive_count -= 1
                        elim_events.append((t_now, old, i, bx[old], by[old]))
                        if alive_count == 1:
                            winner = i
                            t_win_sim = t_now

                    kin_extra = min(max_kin, int(run_dist[i] / dpb))
                    run_dist[i] = 0.0
                    if alive_count > 1 and t_now >= T_SURGE:
                        if t_now < T_SHOWDOWN and direct_flips[i] % 8 == 0:
                            surge_extra = 2
                        elif t_now >= T_SHOWDOWN and direct_flips[i] % 4 == 0:
                            surge_extra = 5
                    splash_n = kin_extra + surge_extra

                if splash_n > 0 and did_flip and alive_count > 1:
                    ux = vx[i] / max(1e-6, spd)
                    uy = vy[i] / max(1e-6, spd)
                    cands: list[tuple[float, int, int]] = []
                    for dr, dc in RING_OFFSETS:
                        r2, c2 = br + dr, bc + dc
                        if 0 <= r2 < GRID_N and 0 <= c2 < GRID_N and grid[r2 * GRID_N + c2] != i:
                            d = math.hypot(dc, dr)
                            cands.append((d - 0.55 * (dc * ux + dr * uy) / d, r2, c2))
                    cands.sort()
                    if record_full and surge_extra > 0:
                        wx_s, wz_s = cell_to_world(bc + 0.5, br + 0.5)
                        splash_wave_events.append((t_now, wx_s, wz_s, i, surge_extra))
                    for _, r2, c2 in cands[:splash_n]:
                        if alive_count <= 1:
                            break
                        idx2 = r2 * GRID_N + c2
                        o2 = grid[idx2]
                        grid[idx2] = i
                        counts[o2] -= 1
                        counts[i] += 1
                        touched.add(o2)
                        if record_full:
                            flip_events.append((t_now, r2, c2, o2, i, i, 1, abs(r2 - br) + abs(c2 - bc)))
                        if alive[o2] and counts[o2] == 0:
                            alive[o2] = False
                            alive_count -= 1
                            elim_events.append((t_now, o2, i, bx[o2], by[o2]))
                            if alive_count == 1:
                                winner = i
                                t_win_sim = t_now

                # Severed orphan-island domino capture!
                if did_flip and alive_count > 1:
                    for v in touched:
                        if alive[v] and counts[v] > 0:
                            cap = _capture_orphans(grid, counts, v, i, bx[v], by[v], br, bc, record_cells=record_full)
                            if record_full and cap:
                                for r_c, c_c, md in cap:
                                    flip_events.append((t_now, r_c, c_c, v, i, i, 2, md))
                            if counts[v] == 0:
                                alive[v] = False
                                alive_count -= 1
                                elim_events.append((t_now, v, i, bx[v], by[v]))
                                if alive_count == 1:
                                    winner = i
                                    t_win_sim = t_now

                # Clean bounce (on a Surge/Showdown shockwave breach, glide smoothly forward for 45ms into the breach!)
                if surge_extra > 0 and did_flip:
                    pierce_until[i] = t_now + 0.045
                    vx[i], vy[i] = _enforce_angle(vx[i], vy[i], v_tier * 1.16, 0.22)
                elif t_now < pierce_until[i]:
                    # Still gliding through breach cavity (no premature lip bounce!)
                    pass
                else:
                    if abs(bdx) >= abs(bdy):
                        sgn = 1.0 if bdx >= 0.0 else -1.0
                        vx[i] = abs(vx[i]) * sgn
                        bx[i] = max(lo_b, min(hi_b, bpx + sgn * (R + 1e-4)))
                    else:
                        sgn = 1.0 if bdy >= 0.0 else -1.0
                        vy[i] = abs(vy[i]) * sgn
                        by[i] = max(lo_b, min(hi_b, bpy + sgn * (R + 1e-4)))
                    ang = math.atan2(vy[i], vx[i]) + float(jit[jp & 8191]) * 0.45
                    jp += 1
                    vx[i], vy[i] = _enforce_angle(math.cos(ang), math.sin(ang), v_tier, 0.22)

        # Elastic ball-vs-ball separation (zero 3D overlap + crystal clink!)
        if alive_count >= 2:
            for i in range(3):
                if not alive[i]:
                    continue
                for j in range(i + 1, 4):
                    if not alive[j]:
                        continue
                    dx = bx[j] - bx[i]
                    dy = by[j] - by[i]
                    d2 = dx * dx + dy * dy
                    if 1e-9 < d2 < R_B2B2:
                        dist = math.sqrt(d2)
                        nx_n = dx / dist
                        ny_n = dy / dist
                        ov = 0.5 * (R_B2B - dist) + 1e-4
                        bx[i] = max(lo_b, min(hi_b, bx[i] - nx_n * ov))
                        by[i] = max(lo_b, min(hi_b, by[i] - ny_n * ov))
                        bx[j] = max(lo_b, min(hi_b, bx[j] + nx_n * ov))
                        by[j] = max(lo_b, min(hi_b, by[j] + ny_n * ov))
                        rvx = vx[j] - vx[i]
                        rvy = vy[j] - vy[i]
                        vn = rvx * nx_n + rvy * ny_n
                        if vn < 0.0:
                            vx[i] += vn * nx_n
                            vy[i] += vn * ny_n
                            vx[j] -= vn * nx_n
                            vy[j] -= vn * ny_n
                            vx[i], vy[i] = _enforce_angle(vx[i], vy[i], v_tier, 0.22)
                            vx[j], vy[j] = _enforce_angle(vx[j], vy[j], v_tier, 0.22)
                            if record_full and (t_now - last_b2b_t) > 0.08:
                                b2b_events.append((t_now, 0.5 * (bx[i] + bx[j])))
                                last_b2b_t = t_now

        # Drama telemetry every 0.1s
        if step % 24 == 0:
            order = sorted(range(4), key=lambda k: (-counts[k], k))
            ranks = [0, 0, 0, 0]
            for rk, cid in enumerate(order, start=1):
                ranks[cid] = rk
            leader = order[0]
            if prev_leader >= 0 and leader != prev_leader and counts[leader] > counts[prev_leader] + 4:
                lead_changes += 1
                if t_now >= 18.0:
                    late_lead_changes += 1
            prev_leader = leader

            if t_now >= 4.5:
                for cid in range(4):
                    if alive[cid]:
                        p = counts[cid] * (100.0 / N_TILES)
                        if ranks[cid] > worst_rank[cid]:
                            worst_rank[cid] = ranks[cid]
                        if p < min_pct[cid]:
                            min_pct[cid] = p
                            min_t[cid] = t_now
                            min_rank_at_min[cid] = ranks[cid]
                        if alive_count == 2 and ranks[cid] == 2 and p <= 38.0:
                            behind_in_1v1[cid] = True

        if record_full:
            hist_t.append(t_now)
            hist_bx.append(tuple(bx))
            hist_by.append(tuple(by))
            hist_vx.append(tuple(vx))
            hist_vy.append(tuple(vy))
            hist_alive.append((int(alive[0]), int(alive[1]), int(alive[2]), int(alive[3])))
            hist_counts.append(tuple(counts))

        # Fast pruning during headless Monte Carlo search
        if not record_full:
            if len(elim_events) == 1 and elim_events[0][0] < 13.0:
                break
            if t_now > 21.0 and len(elim_events) == 0:
                break
            if t_now > 27.0 and len(elim_events) < 2:
                break
            if winner >= 0 and t_now >= t_win_sim + 0.05:
                break

    score = -1e9
    valid = False
    if winner >= 0 and len(elim_events) == 3:
        e0 = elim_events[0][0]
        e1 = elim_events[1][0]
        e2 = elim_events[2][0]
        w_min = min_pct[winner]
        w_min_t = min_t[winner]
        w_rank = min_rank_at_min[winner]

        # Remember 0.35x slowmo around e2 adds ~0.46s to video time at e2 -> e2_sim in [31.2, 33.4]
        # puts final knockout cleanly at video time ~[31.7, 33.9]s (leaving 2.1-4.3s celebration)!
        in_e0 = 13.8 <= e0 <= 20.2
        in_e1 = 20.8 <= e1 <= 26.5
        in_e2 = 31.0 <= e2 <= 33.5
        sep_ok = (e1 - e0 >= 2.8) and (e2 - e1 >= 4.5)
        # TRUE UNDERDOG COMEBACK: drops to <= 14% (ideally 2%-13%) in 3rd or 4th place mid-match!
        underdog_ok = (1.5 <= w_min <= 14.0) and (w_rank >= 3) and (6.5 <= w_min_t <= 26.0)

        if in_e0 and in_e1 and in_e2 and sep_ok and underdog_ok:
            valid = True
            # 1) Jaw-dropping underdog survival sweet spot (~4.5% - 10.5% in 4th place!)
            s_underdog = 45.0 - abs(w_min - 7.5) * 3.0
            if w_rank == 4:
                s_underdog += 16.0
            else:
                s_underdog += 6.0
            if behind_in_1v1[winner]:
                s_underdog += 24.0  # Huge bonus when underdog ALSO fights back from behind in 1v1!

            # 2) Ideal viral beat pacing: e0 ~ 16.8s, e1 ~ 23.4s, e2 ~ 32.4s
            s_pacing = (
                26.0
                - abs(e0 - 16.8) * 2.2
                - abs(e1 - 23.4) * 2.2
                - abs(e2 - 32.4) * 5.0
            )

            # 3) Juicy mid-match nadir timing (11s..21s)
            s_nadir_t = 16.0 - abs(w_min_t - 15.5) * 1.1

            # 4) Volatility & lead changes
            s_leads = min(24.0, lead_changes * 2.6) + min(18.0, late_lead_changes * 4.5)

            score = s_underdog + s_pacing + s_nadir_t + s_leads

    res: dict[str, Any] = {
        "seed": seed,
        "valid": valid,
        "score": score,
        "winner": winner,
        "elim_events": elim_events,
        "winner_min_pct": min_pct[winner] if winner >= 0 else 100.0,
        "winner_min_t": min_t[winner] if winner >= 0 else 0.0,
        "winner_min_rank": min_rank_at_min[winner] if winner >= 0 else 1,
        "winner_worst_rank": worst_rank[winner] if winner >= 0 else 1,
        "behind_in_1v1": behind_in_1v1[winner] if winner >= 0 else False,
        "lead_changes": lead_changes,
        "late_lead_changes": late_lead_changes,
        "t_win_sim": t_win_sim,
    }
    if record_full:
        res.update(
            {
                "flip_events": flip_events,
                "wall_events": wall_events,
                "b2b_events": b2b_events,
                "splash_wave_events": splash_wave_events,
                "hist_t": np.array(hist_t, dtype=np.float64),
                "hist_bx": np.array(hist_bx, dtype=np.float32),
                "hist_by": np.array(hist_by, dtype=np.float32),
                "hist_vx": np.array(hist_vx, dtype=np.float32),
                "hist_vy": np.array(hist_vy, dtype=np.float32),
                "hist_alive": np.array(hist_alive, dtype=np.uint8),
                "hist_counts": np.array(hist_counts, dtype=np.int16),
            }
        )
    return res


def _eval_seed_chunk(seeds: list[int]) -> list[dict[str, Any]]:
    out = []
    for s in seeds:
        r = run_sim_core(s, record_full=False)
        if r["valid"]:
            out.append(r)
    return out


def hunt_best_seed(n_seeds: int = 600, seed_start: int = 1000) -> dict[str, Any]:
    t0 = time.time()
    all_seeds = list(range(seed_start, seed_start + n_seeds))
    n_workers = min(8, max(1, (Path("/proc/cpuinfo").read_text().count("processor") if Path("/proc/cpuinfo").exists() else 4)))
    chunk_sz = max(1, (n_seeds + n_workers - 1) // n_workers)
    chunks = [all_seeds[i : i + chunk_sz] for i in range(0, n_seeds, chunk_sz)]

    valid_hits: list[dict[str, Any]] = []
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for res_list in ex.map(_eval_seed_chunk, chunks):
            valid_hits.extend(res_list)

    dt = time.time() - t0
    print(f"[sim] Hunted {n_seeds} seeds in {dt:.2f}s -> {len(valid_hits)} valid underdog-comeback drama seeds!", flush=True)
    if not valid_hits:
        raise RuntimeError(f"No valid drama seed found in {n_seeds} seeds [{seed_start}..{seed_start+n_seeds-1}].")

    valid_hits.sort(key=lambda r: r["score"], reverse=True)
    for k, h in enumerate(valid_hits[:6]):
        et = [round(e[0], 2) for e in h["elim_events"]]
        print(
            f"  #{k+1} seed={h['seed']} score={h['score']:.1f} winner={COLOR_NAMES[h['winner']]} "
            f"min={h['winner_min_pct']:.1f}% (rank #{h['winner_min_rank']} @ {h['winner_min_t']:.1f}s) "
            f"1v1_comeback={h['behind_in_1v1']} elims={et} leads={h['lead_changes']} (late={h['late_lead_changes']})",
            flush=True,
        )
    return valid_hits[0]


def build_time_warp(t_win_sim: float) -> tuple[np.ndarray, np.ndarray, float, float, Any]:
    """Smooth monotone mapping between video time `t_vid` (0..36.0s) and `t_sim`.

    Slows smoothly to `0.35x` micro-slowmo right on the winning final elimination!
    """
    s_center = t_win_sim + 0.03
    s_half = 0.22
    min_scale = 0.35

    s_grid = np.linspace(0.0, 38.0, 38001, dtype=np.float64)
    u = (s_grid - s_center) / s_half
    dip = np.where(np.abs(u) < 1.0, 0.5 * (1.0 + np.cos(math.pi * u)), 0.0)
    scale_of_s = 1.0 - (1.0 - min_scale) * dip
    dt_s = s_grid[1] - s_grid[0]
    dt_v = dt_s / scale_of_s
    v_grid = np.concatenate([[0.0], np.cumsum(0.5 * (dt_v[:-1] + dt_v[1:]))])

    def sim_to_vid(ts: float | np.ndarray) -> float | np.ndarray:
        return np.interp(ts, s_grid, v_grid)

    vid_frames = np.arange(N_FRAMES, dtype=np.float64) / FPS
    sim_time = np.interp(vid_frames, v_grid, s_grid).astype(np.float32)
    time_scale = np.interp(sim_time, s_grid, scale_of_s).astype(np.float32)
    slowmo_start_t = float(sim_to_vid(s_center - s_half))
    slowmo_end_t = float(sim_to_vid(s_center + s_half))
    return sim_time, time_scale, slowmo_start_t, slowmo_end_t, sim_to_vid


def bake_sim_npz(seed: int, out_path: Path) -> None:
    print(f"[sim] Baking full 60fps simulation for winning seed={seed}...", flush=True)
    full = run_sim_core(seed, record_full=True, max_sim_s=37.0)
    assert full["winner"] >= 0 and len(full["elim_events"]) == 3

    winner = int(full["winner"])
    t_win_sim = float(full["t_win_sim"])
    sim_time, time_scale, slowmo_start_t, slowmo_end_t, sim_to_vid = build_time_warp(t_win_sim)

    flip_ev = full["flip_events"]
    n_flips = len(flip_ev)
    flip_t_sim = np.array([e[0] for e in flip_ev], dtype=np.float64)
    flip_t = np.asarray(sim_to_vid(flip_t_sim), dtype=np.float32)
    flip_row = np.array([e[1] for e in flip_ev], dtype=np.int16)
    flip_col = np.array([e[2] for e in flip_ev], dtype=np.int16)
    flip_old = np.array([e[3] for e in flip_ev], dtype=np.int8)
    flip_new = np.array([e[4] for e in flip_ev], dtype=np.int8)
    flip_ball = np.array([e[5] for e in flip_ev], dtype=np.int8)
    flip_is_splash = np.array([e[6] for e in flip_ev], dtype=np.int8)
    flip_cascade_d = np.array([e[7] for e in flip_ev], dtype=np.int16)
    flip_x = np.array([cell_to_world(e[2] + 0.5, e[1] + 0.5)[0] for e in flip_ev], dtype=np.float32)
    flip_z = np.array([cell_to_world(e[2] + 0.5, e[1] + 0.5)[1] for e in flip_ev], dtype=np.float32)

    wall_ev = full["wall_events"]
    wall_t = np.asarray(sim_to_vid(np.array([e[0] for e in wall_ev], dtype=np.float64)), dtype=np.float32) if wall_ev else np.zeros(0, dtype=np.float32)
    wall_x = np.array([cell_to_world(e[1], 8.0)[0] for e in wall_ev], dtype=np.float32) if wall_ev else np.zeros(0, dtype=np.float32)
    wall_ball = np.array([e[2] for e in wall_ev], dtype=np.int8) if wall_ev else np.zeros(0, dtype=np.int8)

    b2b_ev = full["b2b_events"]
    b2b_t = np.asarray(sim_to_vid(np.array([e[0] for e in b2b_ev], dtype=np.float64)), dtype=np.float32) if b2b_ev else np.zeros(0, dtype=np.float32)
    b2b_x = np.array([cell_to_world(e[1], 8.0)[0] for e in b2b_ev], dtype=np.float32) if b2b_ev else np.zeros(0, dtype=np.float32)

    elim_ev = full["elim_events"]
    elim_t = np.array([float(sim_to_vid(e[0])) for e in elim_ev], dtype=np.float32)
    elim_color = np.array([e[1] for e in elim_ev], dtype=np.int8)
    elim_killer = np.array([e[2] for e in elim_ev], dtype=np.int8)
    elim_pos = np.array([cell_to_world(e[3], e[4]) for e in elim_ev], dtype=np.float32)
    t_win_vid = float(elim_t[2])

    ht = full["hist_t"]
    ball_pos = np.zeros((N_FRAMES, 4, 2), dtype=np.float32)
    ball_vel = np.zeros((N_FRAMES, 4, 2), dtype=np.float32)
    ball_alive = np.zeros((N_FRAMES, 4), dtype=np.uint8)
    ball_scale = np.ones((N_FRAMES, 4), dtype=np.float32)
    ball_spin = np.zeros((N_FRAMES, 4, 3), dtype=np.float32)

    vid_t_arr = np.arange(N_FRAMES, dtype=np.float64) / FPS

    for i in range(4):
        bx_f = np.interp(sim_time, ht, full["hist_bx"][:, i])
        by_f = np.interp(sim_time, ht, full["hist_by"][:, i])
        vx_f = np.interp(sim_time, ht, full["hist_vx"][:, i])
        vy_f = np.interp(sim_time, ht, full["hist_vy"][:, i])

        for fr in range(N_FRAMES):
            tv = float(vid_t_arr[fr])
            wx, wz = cell_to_world(float(bx_f[fr]), float(by_f[fr]))
            if tv < T_LAUNCH:
                ang_b = 2.0 * math.pi * (tv * 0.75) + i * 1.57
                amp = 0.012 * (1.0 - max(0.0, (tv - 1.65) / 0.35))
                wx += math.cos(ang_b) * amp
                wz += math.sin(ang_b) * amp
                if tv > 1.78:
                    u_l = (tv - 1.78) / 0.22
                    ball_scale[fr, i] = 1.0 + 0.14 * math.sin(math.pi * u_l)
            ball_pos[fr, i, 0] = wx
            ball_pos[fr, i, 1] = wz
            ball_vel[fr, i, 0] = float(vx_f[fr]) * CELL_SIZE
            ball_vel[fr, i, 1] = -float(vy_f[fr]) * CELL_SIZE

        el_idx = [k for k in range(3) if elim_color[k] == i]
        t_dead = float(elim_t[el_idx[0]]) if el_idx else 999.0
        for fr in range(N_FRAMES):
            tv = float(vid_t_arr[fr])
            if tv < t_dead:
                ball_alive[fr, i] = 1
            else:
                ball_alive[fr, i] = 0
                ball_scale[fr, i] = 0.0

        rx, rz = 0.0, 0.0
        for fr in range(1, N_FRAMES):
            if ball_alive[fr, i]:
                dx = float(ball_pos[fr, i, 0] - ball_pos[fr - 1, i, 0])
                dz = float(ball_pos[fr, i, 1] - ball_pos[fr - 1, i, 1])
                rx += dz / BALL_R_WORLD
                rz -= dx / BALL_R_WORLD
                if vid_t_arr[fr] < T_LAUNCH:
                    rx += 0.018
                    rz += 0.012
            ball_spin[fr, i, 0] = rx
            ball_spin[fr, i, 1] = 0.35 * rx - 0.25 * rz
            ball_spin[fr, i, 2] = rz

    # Subtle tactile marble pop on direct flips
    for k in range(n_flips):
        if flip_is_splash[k] == 0:
            b_id = int(flip_ball[k])
            f0 = max(0, int(round(float(flip_t[k]) * FPS)))
            f1 = min(N_FRAMES, f0 + 7)
            for fr in range(f0, f1):
                if ball_alive[fr, b_id]:
                    u = (fr - f0) / 7.0
                    pop = 1.0 + 0.13 * math.sin(math.pi * u) * (1.0 - u)
                    if pop > ball_scale[fr, b_id]:
                        ball_scale[fr, b_id] = pop

    # Reconstruct exact per-frame 16x16 tile owner, prev_owner, 3D flip progress, and flash
    tile_owner = np.zeros((N_FRAMES, GRID_N, GRID_N), dtype=np.int8)
    tile_prev_owner = np.zeros((N_FRAMES, GRID_N, GRID_N), dtype=np.int8)
    tile_flip_u = np.ones((N_FRAMES, GRID_N, GRID_N), dtype=np.float32)
    tile_flash = np.zeros((N_FRAMES, GRID_N, GRID_N), dtype=np.float32)
    counts_arr = np.zeros((N_FRAMES, 4), dtype=np.int16)
    pct_arr = np.zeros((N_FRAMES, 4), dtype=np.float32)

    cur_owner = np.zeros((GRID_N, GRID_N), dtype=np.int8)
    for r in range(GRID_N):
        for c in range(GRID_N):
            cur_owner[r, c] = (2 if r >= 8 else 0) + (1 if c >= 8 else 0)
    cur_prev = cur_owner.copy()
    last_flip_t = np.full((GRID_N, GRID_N), -10.0, dtype=np.float32)
    cur_counts = np.array([64, 64, 64, 64], dtype=np.int16)

    win_wx, win_wz = float(elim_pos[2, 0]), float(elim_pos[2, 1])
    tile_dist_win = np.zeros((GRID_N, GRID_N), dtype=np.float32)
    for r in range(GRID_N):
        for c in range(GRID_N):
            wx, wz = cell_to_world(c + 0.5, r + 0.5)
            tile_dist_win[r, c] = math.hypot(wx - win_wx, wz - win_wz)

    # Compute safe visual domino-ripple timestamps per flip (staggering splash/orphan waves by distance
    # while clamping strictly before any subsequent flip on the same tile and before t_win_vid!)
    next_same_tile = np.full(n_flips, t_win_vid + 10.0, dtype=np.float64)
    last_seen_cell: dict[tuple[int, int], float] = {}
    for k in range(n_flips - 1, -1, -1):
        key_c = (int(flip_row[k]), int(flip_col[k]))
        if key_c in last_seen_cell:
            next_same_tile[k] = last_seen_cell[key_c]
        last_seen_cell[key_c] = float(flip_t[k])

    flip_t_vis = flip_t.astype(np.float64).copy()
    for k in range(n_flips):
        kind = int(flip_is_splash[k])
        if kind == 1:
            stagger = min(0.055, 0.014 * int(flip_cascade_d[k]))
        elif kind == 2:
            stagger = min(0.24, 0.020 * int(flip_cascade_d[k]))
        else:
            stagger = 0.0
        if stagger > 0.0:
            max_t = min(float(next_same_tile[k]) - 0.015, t_win_vid)
            flip_t_vis[k] = min(max(float(flip_t[k]), max_t), float(flip_t[k]) + stagger)

    vis_order = np.argsort(flip_t_vis, kind="stable")

    f_ptr = 0
    for fr in range(N_FRAMES):
        tv = float(vid_t_arr[fr])
        while f_ptr < n_flips:
            k_ev = int(vis_order[f_ptr])
            if float(flip_t_vis[k_ev]) > tv:
                break
            rr = int(flip_row[k_ev])
            cc = int(flip_col[k_ev])
            new_o = int(flip_new[k_ev])
            old_o = int(cur_owner[rr, cc])
            if old_o != new_o:
                cur_prev[rr, cc] = old_o
                cur_owner[rr, cc] = new_o
                last_flip_t[rr, cc] = float(flip_t_vis[k_ev])
                cur_counts[old_o] -= 1
                cur_counts[new_o] += 1
            f_ptr += 1

        tile_owner[fr] = cur_owner
        tile_prev_owner[fr] = cur_prev
        counts_arr[fr] = cur_counts
        pct_arr[fr] = cur_counts.astype(np.float32) * (100.0 / N_TILES)

        age = tv - last_flip_t
        eff_dur = FLIP_ANIM_S / max(0.45, float(time_scale[fr]))
        u = np.clip(age / eff_dur, 0.0, 1.0)
        tile_flip_u[fr] = u

        fl = np.where((age >= 0.0) & (age < eff_dur * 1.45), np.exp(-np.maximum(0.0, age - eff_dur * 0.28) / (eff_dur * 0.42)), 0.0)
        fl = np.where((age >= 0.0) & (age < eff_dur * 0.28), np.clip(age / (eff_dur * 0.28), 0.0, 1.0), fl)
        fl = np.where(age < 0.0, 0.0, fl)

        # Post-conquest golden radial victory wave rippling cleanly across the conquered 16x16 mosaic!
        if tv > t_win_vid + 0.14:
            dt_v = tv - (t_win_vid + 0.14)
            ring_r = dt_v * 1.65
            wave_v = np.exp(-((tile_dist_win - ring_r) / 0.22) ** 2) * math.exp(-dt_v * 0.55) * 0.85
            if dt_v > 0.85:
                ring_r2 = (dt_v - 0.85) * 1.45
                wave_v = np.maximum(wave_v, np.exp(-((tile_dist_win - ring_r2) / 0.26) ** 2) * math.exp(-(dt_v - 0.85) * 0.75) * 0.50)
            fl = np.maximum(fl, wave_v)

        tile_flash[fr] = np.clip(fl, 0.0, 1.0).astype(np.float32)

    # Pre-bake Shockwave Rings & Shatter Micro-Sparks
    wave_triggers: list[tuple[float, float, float, int, float, float]] = []
    last_sw_t = -1.0
    for sw_t_sim, sw_wx, sw_wz, sw_c, sw_pow in full["splash_wave_events"]:
        tv_w = float(sim_to_vid(sw_t_sim))
        if tv_w - last_sw_t > 0.10:
            max_r = 0.36 if sw_pow <= 2 else 0.52
            wave_triggers.append((tv_w, float(sw_wx), float(sw_wz), int(sw_c), max_r, 0.38))
            last_sw_t = tv_w

    for k in range(3):
        is_final = (k == 2)
        wave_triggers.append((float(elim_t[k]), float(elim_pos[k, 0]), float(elim_pos[k, 1]), int(elim_color[k]), 0.88 if not is_final else 1.28, 0.75 if not is_final else 1.30))
        if is_final:
            wave_triggers.append((float(elim_t[k]) + 0.08, float(elim_pos[k, 0]), float(elim_pos[k, 1]), int(elim_killer[k]), 1.42, 1.48))

    wave_triggers.sort(key=lambda w: w[0])
    wave_pos = np.zeros((N_FRAMES, MAX_WAVES, 2), dtype=np.float32)
    wave_rad = np.zeros((N_FRAMES, MAX_WAVES), dtype=np.float32)
    wave_alpha = np.zeros((N_FRAMES, MAX_WAVES), dtype=np.float32)
    wave_col = np.zeros((N_FRAMES, MAX_WAVES), dtype=np.int8)

    for fr in range(N_FRAMES):
        tv = float(vid_t_arr[fr])
        slot = 0
        for wt, wx, wz, wc, max_r, wdur in wave_triggers:
            age = tv - wt
            if 0.0 <= age < wdur and slot < MAX_WAVES:
                u = age / wdur
                ease = 1.0 - (1.0 - u) ** 2.4
                wave_pos[fr, slot, 0] = wx
                wave_pos[fr, slot, 1] = wz
                wave_rad[fr, slot] = 0.035 + (max_r - 0.035) * ease
                wave_alpha[fr, slot] = (1.0 - u) ** 1.6
                wave_col[fr, slot] = wc
                slot += 1

    sp_rng = np.random.default_rng(seed + 8888)
    spark_list: list[tuple[float, float, float, float, float, float, float, int, float]] = []
    for k in range(3):
        n_sp = 28 if k == 2 else 20
        t0 = float(elim_t[k])
        x0, z0 = float(elim_pos[k, 0]), float(elim_pos[k, 1])
        c_vic = int(elim_color[k])
        c_kil = int(elim_killer[k])
        for j in range(n_sp):
            ang = (2.0 * math.pi * j / n_sp) + float(sp_rng.uniform(-0.18, 0.18))
            spd = float(sp_rng.uniform(0.32, 0.92 if k < 2 else 1.18))
            r0 = float(sp_rng.uniform(0.009, 0.018))
            life = float(sp_rng.uniform(0.55, 0.95 if k < 2 else 1.50))
            col = c_vic if (j % 4 != 0) else c_kil
            spark_list.append((t0, x0, z0, math.cos(ang) * spd, float(sp_rng.uniform(-0.14, -0.02)), math.sin(ang) * spd, r0, col, life))

    last_sp_t = -1.0
    for wt, wx, wz, wc, max_r, _ in wave_triggers:
        if max_r < 0.6 and (wt - last_sp_t) > 0.24:
            last_sp_t = wt
            for j in range(6):
                ang = (2.0 * math.pi * j / 6.0) + float(sp_rng.uniform(-0.25, 0.25))
                spd = float(sp_rng.uniform(0.24, 0.56))
                spark_list.append((wt, wx, wz, math.cos(ang) * spd, -0.05, math.sin(ang) * spd, float(sp_rng.uniform(0.006, 0.011)), wc, 0.34))

    spark_pos = np.zeros((N_FRAMES, MAX_SPARKS, 3), dtype=np.float32)
    spark_rad = np.zeros((N_FRAMES, MAX_SPARKS), dtype=np.float32)
    spark_col = np.zeros((N_FRAMES, MAX_SPARKS), dtype=np.int8)

    for fr in range(N_FRAMES):
        tv = float(vid_t_arr[fr])
        slot = 0
        for t0, x0, z0, svx, svy, svz, r0, sc_id, life in spark_list:
            age = tv - t0
            if 0.0 <= age < life and slot < MAX_SPARKS:
                u = age / life
                drag = 1.0 - math.exp(-age * 3.8)
                spark_pos[fr, slot, 0] = max(-0.90, min(0.90, x0 + (svx / 3.8) * drag))
                spark_pos[fr, slot, 1] = -0.032 + svy * age * (1.0 - 0.5 * u)
                spark_pos[fr, slot, 2] = max(-0.90, min(0.90, z0 + (svz / 3.8) * drag))
                spark_rad[fr, slot] = r0 * (1.0 - u * u)
                spark_col[fr, slot] = sc_id
                slot += 1

    # Exact video-time underdog nadir & comeback timestamp
    w_pct_curve = pct_arr[:, winner]
    f_search_start = int(4.5 * FPS)
    f_search_end = int(elim_t[2] * FPS)
    f_nadir = f_search_start + int(np.argmin(w_pct_curve[f_search_start:f_search_end]))
    winner_min_pct = float(w_pct_curve[f_nadir])
    winner_min_t = float(f_nadir / FPS)
    nadir_order = sorted(range(4), key=lambda k: (-int(counts_arr[f_nadir, k]), k))
    winner_worst_rank = nadir_order.index(winner) + 1

    comeback_f = f_nadir
    for fr in range(f_nadir, f_search_end):
        is_lead = int(np.argmax(counts_arr[fr])) == winner
        if w_pct_curve[fr] >= max(30.0, winner_min_pct + 20.0) or (is_lead and fr > f_nadir + 60):
            comeback_f = fr
            break
    comeback_t = float(comeback_f / FPS)

    # 6 iconic hero_stills frame indices
    f_still_1 = int(0.80 * FPS)
    f_still_2 = int(10.65 * FPS)
    f_still_3 = int(np.clip(f_nadir, 0, N_FRAMES - 1))
    f_still_4 = int(np.clip(round((float(elim_t[1]) + 0.08) * FPS), 0, N_FRAMES - 1))
    f_still_5 = int(np.clip(round(0.5 * (float(elim_t[1]) + float(elim_t[2])) * FPS), 0, N_FRAMES - 1))
    f_still_6 = int(np.clip(round((float(elim_t[2]) + 0.14) * FPS), 0, N_FRAMES - 1))
    hero_stills = np.array([f_still_1, f_still_2, f_still_3, f_still_4, f_still_5, f_still_6], dtype=np.int32)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out_path,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        n_frames=np.int32(N_FRAMES),
        seed=np.int32(seed),
        grid_n=np.int32(GRID_N),
        arena_w=np.float32(ARENA_W),
        arena_h=np.float32(ARENA_H),
        ball_r=np.float32(BALL_R_WORLD),
        color_names=np.array(COLOR_NAMES),
        color_hex=np.array(COLOR_HEX),
        color_rgb=COLOR_RGB,
        tile_owner=tile_owner,
        tile_prev_owner=tile_prev_owner,
        tile_flip_u=tile_flip_u,
        tile_flash=tile_flash,
        ball_pos=ball_pos,
        ball_vel=ball_vel,
        ball_alive=ball_alive,
        ball_scale=ball_scale,
        ball_spin=ball_spin,
        pct=pct_arr,
        counts=counts_arr,
        time_scale=time_scale,
        sim_time=sim_time,
        wave_pos=wave_pos,
        wave_rad=wave_rad,
        wave_alpha=wave_alpha,
        wave_col=wave_col,
        spark_pos=spark_pos,
        spark_rad=spark_rad,
        spark_col=spark_col,
        flip_t=flip_t,
        flip_t_vis=flip_t_vis.astype(np.float32),
        flip_row=flip_row,
        flip_col=flip_col,
        flip_old=flip_old,
        flip_new=flip_new,
        flip_ball=flip_ball,
        flip_is_splash=flip_is_splash,
        flip_x=flip_x,
        flip_z=flip_z,
        wall_t=wall_t,
        wall_x=wall_x,
        wall_ball=wall_ball,
        b2b_t=b2b_t,
        b2b_x=b2b_x,
        elim_t=elim_t,
        elim_color=elim_color,
        elim_killer=elim_killer,
        elim_pos=elim_pos,
        winner_color=np.int32(winner),
        winner_min_pct=np.float32(winner_min_pct),
        winner_min_t=np.float32(winner_min_t),
        winner_worst_rank=np.int32(winner_worst_rank),
        comeback_t=np.float32(comeback_t),
        t_launch=np.float32(T_LAUNCH),
        t_surge=np.float32(T_SURGE),
        t_showdown=np.float32(T_SHOWDOWN),
        slowmo_start_t=np.float32(slowmo_start_t),
        slowmo_end_t=np.float32(slowmo_end_t),
        hero_stills=hero_stills,
    )

    print(
        f"[sim] Saved {out_path} ({out_path.stat().st_size / 1e6:.2f} MB)\n"
        f"      Winner: {COLOR_NAMES[winner]} | Underdog nadir: {winner_min_pct:.1f}% (Rank #{winner_worst_rank} @ {winner_min_t:.2f}s)\n"
        f"      Comeback surge @ {comeback_t:.2f}s | Total flips: {n_flips} (wall={len(wall_t)}, b2b={len(b2b_t)})\n"
        f"      Eliminations (video time): "
        f"1st {COLOR_NAMES[elim_color[0]]} @ {elim_t[0]:.2f}s | "
        f"2nd {COLOR_NAMES[elim_color[1]]} @ {elim_t[1]:.2f}s | "
        f"3rd {COLOR_NAMES[elim_color[2]]} @ {elim_t[2]:.2f}s (100% CONQUEST!)\n"
        f"      0.35x micro-slowmo window: [{slowmo_start_t:.2f}s .. {slowmo_end_t:.2f}s]\n"
        f"      Hero stills (frames): {hero_stills.tolist()}",
        flush=True,
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="4-Color Elevated-2.5D Pong Wars sim + drama-seed hunter")
    ap.add_argument("out_npz", nargs="?", default="/home/lm1/88lab/turf_war_2d/sim.npz")
    ap.add_argument("--seeds", type=int, default=600, help="Number of Monte Carlo seeds to evaluate")
    ap.add_argument("--seed-start", type=int, default=1000, help="Starting seed integer")
    ap.add_argument("--seed", type=int, default=None, help="Skip hunt and bake a specific seed directly")
    args = ap.parse_args()

    out_path = Path(args.out_npz)
    if args.seed is not None:
        best_seed = int(args.seed)
    else:
        best = hunt_best_seed(n_seeds=args.seeds, seed_start=args.seed_start)
        best_seed = int(best["seed"])

    bake_sim_npz(best_seed, out_path)


if __name__ == "__main__":
    main()
