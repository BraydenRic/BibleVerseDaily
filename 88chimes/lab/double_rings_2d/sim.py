"""Physics simulation for `double_rings_2d` ("Every bounce, it doubles · 3 Platinum Rings").

Elevated-2.5D Studio Kit (`midnight_jewel` theme, 38.00s @ 60fps = 2,280 frames).

    ~/rifeenv/bin/python sim.py [out.npz] [seed]

Defaults:
    out.npz -> /home/lm1/88lab/double_rings_2d/sim.npz
    seed    -> 8833

3-Ring Escalating Architecture:
  - Ring 0 (r=0.50..0.55, 12 shards): 1 -> 2 -> 4 -> 8 -> 16 balls -> cracks cyan -> SHATTERS ~11.6s!
  - Ring 1 (r=0.78..0.83, 14 shards): 16 -> 32 -> 64 balls -> cracks orchid-violet -> SHATTERS ~23.5s!
  - Ring 2 (r=1.04..1.10, 16 shards): 64 -> 128 balls -> 150ms breath -> SUPERNOVA SHATTER ~33.6s!
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 38.0
N_FRAMES = int(round(DUR * FPS))  # 2280 frames
SUB = 16
DT = 1.0 / (FPS * SUB)

MAX_BALLS = 128
RING_R_IN = (0.50, 0.78, 1.04)
RING_R_OUT = (0.55, 0.83, 1.10)
RING_N_SHARDS = (12, 14, 16)
TOTAL_SHARDS = sum(RING_N_SHARDS)  # 42
SAFETY_MARGIN = 0.006
G_NORMAL = 3.55

# Curated midnight_jewel 8-generation jewel color progression (gen 0 -> gen 7)
GEN_PALETTE_HEX = (
    "#7CEEFF",  # gen 0 (1)   : glacier ice cyan
    "#45D4FF",  # gen 1 (2)   : sky aqua crystal
    "#3B9EFF",  # gen 2 (4)   : sapphire prism
    "#6B6EFF",  # gen 3 (8)   : cobalt indigo
    "#A65BFF",  # gen 4 (16)  : electric amethyst
    "#DA62FF",  # gen 5 (32)  : radiant orchid
    "#FF7ED6",  # gen 6 (64)  : crystal rose-violet
    "#ECF7FF",  # gen 7 (128) : luminous ice pearl
)

# Hit event kinds
HIT_WALL = 0
HIT_SPLIT = 1
HIT_MILESTONE = 2
HIT_BALL = 3
HIT_SHATTER_R0 = 4
HIT_SHATTER_R1 = 5
HIT_SHATTER_R2 = 6

# Wave schedule: (wave_idx, target_count, ring_idx, t_open, t_deadline, min_global_dt, ball_cd, v_min)
WAVE_SCHEDULE = (
    (0,   2, 0,  0.00,  1.80, 0.25, 0.45, 0.42),
    (1,   4, 0,  2.20,  4.40, 0.65, 1.00, 0.40),
    (2,   8, 0,  4.90,  7.40, 0.38, 0.72, 0.36),
    (3,  16, 0,  7.90, 10.45, 0.20, 0.50, 0.32),
    # Ring 0 shatters at ~11.65s!
    (4,  32, 1, 12.10, 16.50, 0.14, 0.48, 0.30),
    (5,  64, 1, 17.20, 22.10, 0.085, 0.34, 0.28),
    # Ring 1 shatters at ~23.55s!
    (6, 128, 2, 24.00, 31.30, 0.055, 0.22, 0.25),
    # Ring 2 shatters at ~33.55s!
)


def target_radius(n_active: int, active_ring: int, stress_u: float = 0.0) -> float:
    """Keep balls crisp & comfortably packed inside whichever ring is currently enclosing them."""
    if active_ring == 0:
        # 1..16 inside r=0.50: 0.095 -> 0.068
        g = min(4.0, math.log2(max(1, n_active)))
        r = 0.095 * ((0.068 / 0.095) ** (g / 4.0))
    elif active_ring == 1:
        # 16..64 inside r=0.78: 0.068 -> 0.064
        g = max(0.0, min(2.0, math.log2(max(16, n_active)) - 4.0))
        r = 0.068 * ((0.064 / 0.068) ** (g / 2.0))
    else:
        # 64..128 inside r=1.04: 0.064 -> 0.0665
        g = max(0.0, min(1.0, math.log2(max(64, n_active)) - 6.0))
        r = 0.064 + 0.0025 * g
    if stress_u > 0.0:
        r *= 1.0 + 0.075 * (stress_u ** 1.3)
    return float(r)


def build_all_shards(rng: np.random.Generator):
    a0_list, a1_list, ring_id_list, cent_list = [], [], [], []
    for rk in range(3):
        ns = RING_N_SHARDS[rk]
        base = np.linspace(0.0, 360.0, ns, endpoint=False)
        jit = rng.uniform(-2.4, 2.4, size=ns)
        jit[0] = 0.0
        splits = np.sort((base + jit) % 360.0)
        a0 = splits.copy()
        a1 = np.empty(ns, dtype=np.float64)
        a1[:-1] = splits[1:]
        a1[-1] = splits[0] + 360.0
        r_mid = 0.5 * (RING_R_IN[rk] + RING_R_OUT[rk])
        for k in range(ns):
            mid = math.radians(0.5 * (a0[k] + a1[k]))
            a0_list.append(a0[k])
            a1_list.append(a1[k])
            ring_id_list.append(rk)
            cent_list.append((r_mid * math.cos(mid), r_mid * math.sin(mid)))
    return (
        np.array(a0_list, dtype=np.float64),
        np.array(a1_list, dtype=np.float64),
        np.array(ring_id_list, dtype=np.int32),
        np.array(cent_list, dtype=np.float64),
    )


def simulate(seed: int = 8833) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)

    x = np.zeros((MAX_BALLS, 2), dtype=np.float64)
    v = np.zeros((MAX_BALLS, 2), dtype=np.float64)
    r = np.zeros(MAX_BALLS, dtype=np.float64)
    rt = np.zeros(MAX_BALLS, dtype=np.float64)
    gen = np.zeros(MAX_BALLS, dtype=np.int32)
    last_split = np.full(MAX_BALLS, -10.0, dtype=np.float64)
    flash = np.zeros(MAX_BALLS, dtype=np.float64)

    n = 1
    x[0] = (-0.11, 0.27)
    v[0] = (0.48, 0.05)
    r[0] = target_radius(1, 0)
    rt[0] = r[0]
    gen[0] = 0
    flash[0] = 0.35

    ball_pos = np.zeros((N_FRAMES, MAX_BALLS, 2), dtype=np.float32)
    ball_rad = np.zeros((N_FRAMES, MAX_BALLS), dtype=np.float32)
    ball_gen = np.zeros((N_FRAMES, MAX_BALLS), dtype=np.int8)
    ball_flash = np.zeros((N_FRAMES, MAX_BALLS), dtype=np.float32)
    ball_count = np.zeros(N_FRAMES, dtype=np.int32)
    active_ring_arr = np.zeros(N_FRAMES, dtype=np.int8)

    ring_jitter = np.zeros((N_FRAMES, 3, 2), dtype=np.float32)
    ring_stress = np.zeros((N_FRAMES, 3), dtype=np.float32)
    ring_flash = np.zeros((N_FRAMES, 3), dtype=np.float32)
    ring_alive = np.ones((N_FRAMES, 3), dtype=np.int8)

    shard_a0, shard_a1, shard_ring_id, shard_centroids = build_all_shards(rng)
    shard_pos = np.zeros((N_FRAMES, TOTAL_SHARDS, 3), dtype=np.float32)
    shard_rot = np.zeros((N_FRAMES, TOTAL_SHARDS, 3), dtype=np.float32)
    shard_alive = np.zeros((N_FRAMES, TOTAL_SHARDS), dtype=np.int8)
    shard_ember = np.zeros((N_FRAMES, 3), dtype=np.float32)

    sh_p = np.zeros((TOTAL_SHARDS, 3), dtype=np.float64)
    sh_v = np.zeros((TOTAL_SHARDS, 3), dtype=np.float64)
    sh_r = np.zeros((TOTAL_SHARDS, 3), dtype=np.float64)
    sh_w = np.zeros((TOTAL_SHARDS, 3), dtype=np.float64)
    sh_on = np.zeros(TOTAL_SHARDS, dtype=bool)

    hit_t, hit_x, hit_z, hit_vn, hit_gen, hit_count, hit_kind = [], [], [], [], [], [], []
    wave_t, wave_x, wave_z, wave_r0, wave_r1, wave_dur, wave_kind = [], [], [], [], [], [], []
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_kind = [], [], [], [], [], [], [], []

    milestone_counts = np.array([1, 2, 4, 8, 16, 32, 64, 128], dtype=np.int32)
    milestone_t = np.full(8, -1.0, dtype=np.float64)
    milestone_frames = np.full(8, -1, dtype=np.int32)
    milestone_t[0] = 0.0
    milestone_frames[0] = 0

    def emit_sparks(t_now, px, pz, nx_in, nz_in, count, spd_lo, spd_hi, r_lo, r_hi, l_lo, l_hi, k_id=0, omni=False):
        base_a = math.atan2(nz_in, nx_in)
        for _ in range(count):
            ang = rng.uniform(0.0, 2.0 * math.pi) if omni else (base_a + rng.uniform(-1.15, 1.15))
            spd = rng.uniform(spd_lo, spd_hi)
            sp_t.append(t_now); sp_x.append(px); sp_z.append(pz)
            sp_vx.append(spd * math.cos(ang)); sp_vz.append(spd * math.sin(ang))
            sp_r.append(rng.uniform(r_lo, r_hi)); sp_life.append(rng.uniform(l_lo, l_hi))
            sp_kind.append(k_id)

    def emit_wave(t_now, px, pz, r0, r1, wdur, wkind):
        wave_t.append(t_now); wave_x.append(px); wave_z.append(pz)
        wave_r0.append(r0); wave_r1.append(r1); wave_dur.append(wdur); wave_kind.append(wkind)

    t_ring_trigger = [-1.0, -1.0, -1.0]
    t_ring_shatter = [11.65, 23.55, 33.55]
    ring_shatter_frame = [int(round(ts * FPS)) for ts in t_ring_shatter]
    shattered = [False, False, False]
    ring_flash_v = [0.0, 0.0, 0.0]

    wave_idx = 0
    last_global_split = -10.0
    last_ball_hit_log = -10.0
    last_wall_hit_log = -10.0
    RING_Y_CENTER = 0.076

    t = 0.0
    for fr in range(N_FRAMES):
        active_ring = 0 if not shattered[0] else (1 if not shattered[1] else (2 if not shattered[2] else 3))
        ball_pos[fr, :n] = x[:n].astype(np.float32)
        ball_rad[fr, :n] = r[:n].astype(np.float32)
        ball_gen[fr, :n] = gen[:n].astype(np.int8)
        ball_flash[fr, :n] = np.clip(flash[:n], 0.0, 1.0).astype(np.float32)
        ball_count[fr] = n
        active_ring_arr[fr] = active_ring

        for rk in range(3):
            ring_alive[fr, rk] = 0 if shattered[rk] else 1
            if not shattered[rk]:
                if t_ring_trigger[rk] >= 0.0 and t >= t_ring_trigger[rk]:
                    u = float(np.clip((t - t_ring_trigger[rk]) / max(0.15, t_ring_shatter[rk] - t_ring_trigger[rk]), 0.0, 1.0))
                    ring_stress[fr, rk] = float(u ** 1.30)
                    amp = (0.011 + 0.0025 * rk) * (u ** 1.6)
                    ring_jitter[fr, rk] = (
                        amp * math.sin(2.0 * math.pi * (28.0 + 4.0 * rk) * t),
                        amp * math.cos(2.0 * math.pi * (35.0 + 3.0 * rk) * t + 0.8),
                    )
                ring_flash[fr, rk] = float(np.clip(ring_flash_v[rk], 0.0, 1.0))
            else:
                dt_s = max(0.0, t - t_ring_shatter[rk])
                shard_ember[fr, rk] = float(math.exp(-dt_s * 1.55))

        shard_pos[fr] = sh_p.astype(np.float32)
        shard_rot[fr] = sh_r.astype(np.float32)
        shard_alive[fr] = sh_on.astype(np.int8)

        if fr == N_FRAMES - 1:
            break

        for _ in range(SUB):
            t += DT
            for rk in range(3):
                ring_flash_v[rk] *= math.exp(-DT * 9.5)
            flash[:n] *= math.exp(-DT * 8.0)

            active_ring = 0 if not shattered[0] else (1 if not shattered[1] else (2 if not shattered[2] else 3))

            # Check trigger for ring stress buildup
            if not shattered[0] and n >= 16 and t_ring_trigger[0] < 0.0:
                t_ring_trigger[0] = t
                t_ring_shatter[0] = max(t + 1.05, 11.45)
                ring_shatter_frame[0] = int(round(t_ring_shatter[0] * FPS))
            if not shattered[1] and n >= 64 and t_ring_trigger[1] < 0.0:
                t_ring_trigger[1] = t
                t_ring_shatter[1] = max(t + 1.15, 23.35)
                ring_shatter_frame[1] = int(round(t_ring_shatter[1] * FPS))
            if not shattered[2] and n >= 128 and t_ring_trigger[2] < 0.0:
                t_ring_trigger[2] = t
                t_ring_shatter[2] = max(t + 1.85, 33.40)
                ring_shatter_frame[2] = int(round(t_ring_shatter[2] * FPS))

            # Check ring shatters!
            for rk in range(3):
                if (not shattered[rk]) and t_ring_trigger[rk] >= 0.0 and t >= t_ring_shatter[rk]:
                    shattered[rk] = True
                    ring_shatter_frame[rk] = fr
                    # Launch shards of ring rk
                    idxs = np.where(shard_ring_id == rk)[0]
                    for si in idxs:
                        cx, cz = shard_centroids[si]
                        rad_d = math.hypot(cx, cz) + 1e-9
                        ux, uz = cx / rad_d, cz / rad_d
                        sh_on[si] = True
                        sh_p[si] = (cx, RING_Y_CENTER, cz)
                        spd = rng.uniform(1.55 + 0.35 * rk, 2.55 + 0.45 * rk)
                        sh_v[si] = (ux * spd + rng.uniform(-0.22, 0.22), rng.uniform(-0.35, -0.05), uz * spd + rng.uniform(-0.22, 0.22))
                        sh_w[si] = (rng.uniform(-4.5, 4.5), rng.uniform(-6.5, 6.5), rng.uniform(-4.5, 4.5))
                    # Radial outward expansion kick on balls!
                    for i in range(n):
                        d_i = math.hypot(x[i, 0], x[i, 1]) + 1e-6
                        kick = (0.75 if rk < 2 else 1.85) * (0.65 + 0.55 * (d_i / RING_R_IN[rk]))
                        v[i, 0] += (x[i, 0] / d_i) * kick + rng.uniform(-0.18, 0.18)
                        v[i, 1] += (x[i, 1] / d_i) * kick + rng.uniform(-0.18, 0.18)
                        flash[i] = 1.0
                    hkind = (HIT_SHATTER_R0, HIT_SHATTER_R1, HIT_SHATTER_R2)[rk]
                    hit_t.append(t); hit_x.append(0.0); hit_z.append(0.0)
                    hit_vn.append(2.5 + 0.5 * rk); hit_gen.append(min(7, 4 + rk)); hit_count.append(n); hit_kind.append(hkind)
                    emit_wave(t, 0.0, 0.0, RING_R_IN[rk] * 0.92, RING_R_IN[rk] * (1.85 if rk < 2 else 2.20), 0.58 + 0.12 * rk, 2 + rk)
                    if rk == 2:
                        emit_wave(t + 0.06, 0.0, 0.0, 0.95, 2.50, 0.85, 4)
                    for ang_deg in range(0, 360, 15):
                        ar = math.radians(ang_deg)
                        emit_sparks(t, RING_R_IN[rk] * math.cos(ar), RING_R_IN[rk] * math.sin(ar),
                                    math.cos(ar), math.sin(ar), 2 if rk < 2 else 3, 1.2, 3.0, 0.008, 0.018, 0.35, 0.72, k_id=rk, omni=False)

            active_ring = 0 if not shattered[0] else (1 if not shattered[1] else (2 if not shattered[2] else 3))

            # Advance active shards
            if np.any(sh_on):
                sh_v[sh_on, 2] -= 1.85 * DT
                sh_v[sh_on] *= math.exp(-DT * 0.85)
                sh_p[sh_on] += sh_v[sh_on] * DT
                sh_r[sh_on] += sh_w[sh_on] * DT
                # Hide shards that have flown well off-frame so they don't clutter outer rings
                dist_sh = np.hypot(sh_p[:, 0], sh_p[:, 2])
                sh_on[dist_sh > 2.45] = False

            # Smooth radius tracking
            stress_u = 0.0
            if active_ring < 3 and t_ring_trigger[active_ring] >= 0.0:
                stress_u = float(np.clip((t - t_ring_trigger[active_ring]) / max(0.15, t_ring_shatter[active_ring] - t_ring_trigger[active_ring]), 0.0, 1.0))
            tr_val = target_radius(n, min(2, active_ring), stress_u if active_ring < 3 else 0.0)
            rt[:n] = tr_val
            r[:n] += (rt[:n] - r[:n]) * min(1.0, DT * 8.5)

            # Gravity + micro-breath right before Ring 2 supernova shatter!
            in_breath = (active_ring == 2 and t_ring_trigger[2] >= 0.0 and (t_ring_shatter[2] - 0.15) <= t < t_ring_shatter[2])
            g_eff = 0.25 if in_breath else (1.35 if active_ring == 3 else G_NORMAL)
            v[:n, 1] -= g_eff * DT
            if active_ring == 3:
                v[:n] *= math.exp(-DT * 0.55)
            elif in_breath:
                v[:n] *= math.exp(-DT * 6.5)

            x[:n] += v[:n] * DT

            # Determine wave eligibility
            while wave_idx < len(WAVE_SCHEDULE) and n >= WAVE_SCHEDULE[wave_idx][1]:
                wave_idx += 1

            can_split_now = False
            cur_wave = None
            if wave_idx < len(WAVE_SCHEDULE):
                w = WAVE_SCHEDULE[wave_idx]
                _, tgt_n, req_ring, t_open, t_dead, min_gdt, b_cd, v_min = w
                if active_ring == req_ring and t >= t_open and n < tgt_n:
                    cur_wave = w
                    if (t - last_global_split) >= min_gdt:
                        can_split_now = True

            # Wall collisions inside current active ring
            if active_ring < 3:
                R_wall = RING_R_IN[active_ring]
                for i in range(n):
                    px, pz = x[i, 0], x[i, 1]
                    dist = math.hypot(px, pz)
                    max_d = R_wall - r[i] - SAFETY_MARGIN
                    if dist > max_d and dist > 1e-9:
                        nx, nz = px / dist, pz / dist
                        x[i, 0] = nx * max_d
                        x[i, 1] = nz * max_d
                        vn = v[i, 0] * nx + v[i, 1] * nz
                        if vn > 0.0:
                            # Elastic lively bounce
                            rest = 0.965 if n <= 16 else (0.935 if n <= 64 else 0.90)
                            v[i, 0] -= (1.0 + rest) * vn * nx
                            v[i, 1] -= (1.0 + rest) * vn * nz
                            # Keep balls energetic so they don't settle flat!
                            spd = math.hypot(v[i, 0], v[i, 1])
                            min_spd = 1.65 if active_ring == 0 else (1.85 if active_ring == 1 else 2.05)
                            if spd < min_spd:
                                boost = min_spd / max(spd, 0.15)
                                v[i, 0] *= boost
                                v[i, 1] *= boost
                            max_spd = 3.25 if active_ring == 0 else 3.85
                            if spd > max_spd:
                                sc_s = max_spd / spd
                                v[i, 0] *= sc_s
                                v[i, 1] *= sc_s

                            ring_flash_v[active_ring] = min(1.0, ring_flash_v[active_ring] + 0.35)

                            did_split = False
                            if can_split_now and cur_wave is not None and n < MAX_BALLS:
                                _, tgt_n, _, _, _, _, b_cd, v_min = cur_wave
                                if (t - last_split[i]) >= b_cd and vn >= v_min:
                                    # Split ball i -> i + new child n!
                                    c_idx = n
                                    n += 1
                                    new_g = min(7, gen[i] + 1)
                                    gen[i] = new_g
                                    gen[c_idx] = new_g
                                    # Tangent separation so both marbles pop cleanly apart!
                                    tx, tz = -nz, nx
                                    off = r[i] * 0.65
                                    x[c_idx, 0] = x[i, 0] + tx * off - nx * (r[i] * 0.25)
                                    x[c_idx, 1] = x[i, 1] + tz * off - nz * (r[i] * 0.25)
                                    x[i, 0] -= tx * off * 0.5
                                    x[i, 1] -= tz * off * 0.5
                                    v[c_idx, 0] = v[i, 0] + tx * rng.uniform(0.55, 0.95) - nx * 0.35
                                    v[c_idx, 1] = v[i, 1] + tz * rng.uniform(0.55, 0.95) - nz * 0.35
                                    v[i, 0] -= tx * 0.35
                                    v[i, 1] -= tz * 0.35
                                    r[c_idx] = r[i] * 0.82
                                    rt[c_idx] = target_radius(n, active_ring)
                                    last_split[i] = t
                                    last_split[c_idx] = t
                                    flash[i] = 1.0
                                    flash[c_idx] = 1.0
                                    last_global_split = t
                                    can_split_now = False
                                    did_split = True

                                    # Check power-of-2 milestone
                                    is_mile = False
                                    for mi, mc in enumerate(milestone_counts):
                                        if n == int(mc) and milestone_t[mi] < 0.0:
                                            milestone_t[mi] = t
                                            milestone_frames[mi] = fr
                                            is_mile = True
                                            break
                                    hit_t.append(t); hit_x.append(nx * R_wall); hit_z.append(nz * R_wall)
                                    hit_vn.append(float(vn)); hit_gen.append(new_g); hit_count.append(n)
                                    hit_kind.append(HIT_MILESTONE if is_mile else HIT_SPLIT)
                                    if n <= 32 or is_mile or (n % 4 == 0):
                                        emit_wave(t, nx * R_wall, nz * R_wall, r[i] * 0.9, r[i] * (3.6 if is_mile else 2.5), 0.36 if is_mile else 0.26, 1 if is_mile else 0)
                                    emit_sparks(t, nx * R_wall, nz * R_wall, -nx, -nz, 4 if is_mile else 2, 0.55, 1.55, 0.006, 0.013, 0.22, 0.44, k_id=active_ring)

                            if (not did_split) and (t - last_wall_hit_log) >= (0.045 if n < 16 else 0.085) and vn > 0.30:
                                last_wall_hit_log = t
                                flash[i] = max(flash[i], 0.45)
                                hit_t.append(t); hit_x.append(nx * R_wall); hit_z.append(nz * R_wall)
                                hit_vn.append(float(vn)); hit_gen.append(int(gen[i])); hit_count.append(n); hit_kind.append(HIT_WALL)
                                if n <= 16:
                                    emit_wave(t, nx * R_wall, nz * R_wall, r[i] * 0.7, r[i] * 2.0, 0.22, 0)

                # Deadline catch-up guard so we ALWAYS reach exact 2,4,8,16,32,64,128 on time!
                if cur_wave is not None and n < cur_wave[1] and t >= (cur_wave[4] - 0.15) and (t - last_global_split) >= 0.035 and n < MAX_BALLS:
                    i = int(rng.integers(0, n))
                    c_idx = n
                    n += 1
                    new_g = min(7, int(math.ceil(math.log2(max(2, n)))))
                    gen[i] = new_g; gen[c_idx] = new_g
                    ang = rng.uniform(0.0, 2.0 * math.pi)
                    x[c_idx] = x[i] + np.array([math.cos(ang), math.sin(ang)]) * (r[i] * 0.5)
                    v[c_idx] = np.array([math.cos(ang), math.sin(ang)]) * 1.4
                    r[c_idx] = r[i] * 0.85; rt[c_idx] = target_radius(n, active_ring)
                    flash[i] = 1.0; flash[c_idx] = 1.0
                    last_global_split = t
                    is_mile = False
                    for mi, mc in enumerate(milestone_counts):
                        if n == int(mc) and milestone_t[mi] < 0.0:
                            milestone_t[mi] = t; milestone_frames[mi] = fr; is_mile = True; break
                    hit_t.append(t); hit_x.append(float(x[i, 0])); hit_z.append(float(x[i, 1]))
                    hit_vn.append(1.1); hit_gen.append(new_g); hit_count.append(n)
                    hit_kind.append(HIT_MILESTONE if is_mile else HIT_SPLIT)

            # Fast vectorized pairwise elastic ball-to-ball collisions
            if n > 1:
                dx = x[:n, 0:1] - x[:n, 0:1].T
                dz = x[:n, 1:2] - x[:n, 1:2].T
                d2 = dx * dx + dz * dz
                min_d = r[:n, None] + r[:n, None].T
                # Upper triangle colliding pairs
                iu, ju = np.where((d2 < (min_d * min_d)) & (np.triu(np.ones((n, n), dtype=bool), 1)))
                for idx_p in range(len(iu)):
                    i, j = int(iu[idx_p]), int(ju[idx_p])
                    dist = math.sqrt(float(d2[i, j]))
                    md = float(min_d[i, j])
                    if dist < 1e-7:
                        ang = rng.uniform(0.0, 2.0 * math.pi)
                        nx, nz = math.cos(ang), math.sin(ang)
                        dist = 1e-4
                    else:
                        nx, nz = float(dx[i, j]) / dist, float(dz[i, j]) / dist
                    ov = 0.5 * (md - dist)
                    x[i, 0] += nx * ov; x[i, 1] += nz * ov
                    x[j, 0] -= nx * ov; x[j, 1] -= nz * ov
                    rvn = (v[i, 0] - v[j, 0]) * nx + (v[i, 1] - v[j, 1]) * nz
                    if rvn < 0.0:
                        imp = -0.92 * rvn
                        v[i, 0] += imp * nx; v[i, 1] += imp * nz
                        v[j, 0] -= imp * nx; v[j, 1] -= imp * nz
                        if (-rvn) > 0.75 and (t - last_ball_hit_log) >= 0.042:
                            last_ball_hit_log = t
                            hit_t.append(t); hit_x.append(float(0.5 * (x[i, 0] + x[j, 0]))); hit_z.append(float(0.5 * (x[i, 1] + x[j, 1])))
                            hit_vn.append(float(-rvn)); hit_gen.append(int(max(gen[i], gen[j]))); hit_count.append(n); hit_kind.append(HIT_BALL)

                # Strict final clamp inside active ring so zero balls ever clip!
                if active_ring < 3:
                    R_wall = RING_R_IN[active_ring]
                    dists = np.hypot(x[:n, 0], x[:n, 1])
                    max_ds = R_wall - r[:n] - SAFETY_MARGIN
                    over = dists > max_ds
                    if np.any(over):
                        scale = max_ds[over] / np.maximum(dists[over], 1e-9)
                        x[:n, 0][over] *= scale
                        x[:n, 1][over] *= scale

    hero_stills = np.array([
        int(0.8 * FPS),
        max(10, ring_shatter_frame[0] - 12),
        min(N_FRAMES - 1, ring_shatter_frame[0] + 18),
        max(10, ring_shatter_frame[1] - 12),
        min(N_FRAMES - 1, ring_shatter_frame[1] + 18),
        max(10, ring_shatter_frame[2] - 12),
        min(N_FRAMES - 1, ring_shatter_frame[2] + 22),
    ], dtype=np.int32)

    return dict(
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        n_frames=np.int32(N_FRAMES),
        ring_r_in=np.array(RING_R_IN, dtype=np.float32),
        ring_r_out=np.array(RING_R_OUT, dtype=np.float32),
        ring_n_shards=np.array(RING_N_SHARDS, dtype=np.int32),
        ball_pos=ball_pos,
        ball_rad=ball_rad,
        ball_gen=ball_gen,
        ball_flash=ball_flash,
        ball_count=ball_count,
        active_ring=active_ring_arr,
        ring_jitter=ring_jitter,
        ring_stress=ring_stress,
        ring_flash=ring_flash,
        ring_alive=ring_alive,
        shard_a0=shard_a0.astype(np.float32),
        shard_a1=shard_a1.astype(np.float32),
        shard_ring_id=shard_ring_id.astype(np.int32),
        shard_centroids=shard_centroids.astype(np.float32),
        shard_pos=shard_pos,
        shard_rot=shard_rot,
        shard_alive=shard_alive,
        shard_ember=shard_ember,
        t_ring_shatter=np.array(t_ring_shatter, dtype=np.float32),
        ring_shatter_frame=np.array(ring_shatter_frame, dtype=np.int32),
        milestone_counts=milestone_counts,
        milestone_t=milestone_t.astype(np.float32),
        milestone_frames=milestone_frames,
        hero_stills=hero_stills,
        gen_palette_hex=np.array(GEN_PALETTE_HEX),
        hit_t=np.array(hit_t, dtype=np.float32),
        hit_x=np.array(hit_x, dtype=np.float32),
        hit_z=np.array(hit_z, dtype=np.float32),
        hit_vn=np.array(hit_vn, dtype=np.float32),
        hit_gen=np.array(hit_gen, dtype=np.int8),
        hit_count=np.array(hit_count, dtype=np.int32),
        hit_kind=np.array(hit_kind, dtype=np.int8),
        wave_t=np.array(wave_t, dtype=np.float32),
        wave_x=np.array(wave_x, dtype=np.float32),
        wave_z=np.array(wave_z, dtype=np.float32),
        wave_r0=np.array(wave_r0, dtype=np.float32),
        wave_r1=np.array(wave_r1, dtype=np.float32),
        wave_dur=np.array(wave_dur, dtype=np.float32),
        wave_kind=np.array(wave_kind, dtype=np.int8),
        sp_t=np.array(sp_t, dtype=np.float32),
        sp_x=np.array(sp_x, dtype=np.float32),
        sp_z=np.array(sp_z, dtype=np.float32),
        sp_vx=np.array(sp_vx, dtype=np.float32),
        sp_vz=np.array(sp_vz, dtype=np.float32),
        sp_r=np.array(sp_r, dtype=np.float32),
        sp_life=np.array(sp_life, dtype=np.float32),
        sp_kind=np.array(sp_kind, dtype=np.int8),
    )


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/double_rings_2d/sim.npz")
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 8833
    out.parent.mkdir(parents=True, exist_ok=True)
    data = simulate(seed)
    np.savez_compressed(out, **data)
    print(f"Saved {out} | frames={int(data['n_frames'])} | final_balls={int(data['ball_count'][-1])}")
    print("Milestones:", list(zip(data["milestone_counts"].tolist(), np.round(data["milestone_t"], 2).tolist())))
    print("Ring shatters (s):", np.round(data["t_ring_shatter"], 2).tolist(), "frames:", data["ring_shatter_frame"].tolist())
    print("Hits:", len(data["hit_t"]), "Waves:", len(data["wave_t"]), "Sparks:", len(data["sp_t"]))
    assert not np.any(np.isnan(data["ball_pos"])), "NaN in ball_pos!"
    assert int(data["ball_count"][-1]) == 128, f"Expected 128 balls, got {data['ball_count'][-1]}"


if __name__ == "__main__":
    main()
