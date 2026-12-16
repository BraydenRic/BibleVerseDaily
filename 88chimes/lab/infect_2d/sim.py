"""1 Red vs 60 Blue — Viral Elevated-2.5D Infection Arena Simulation (`infect_2d`).

Usage:
    /home/lm1/rifeenv/bin/python sim.py [out.npz]

Default output: /home/lm1/88lab/infect_2d/sim.npz

Physics & Viral Pacing Arc (35.0s @ 60fps = 2,100 frames):
  - Sunlit travertine arena enclosed by a sleek matte-obsidian chamfered ring (`R_arena = 1.00`).
  - 60 cobalt-ceramic marbles (`r = 0.044`, ids 1..60) + 1 terracotta-crimson Patient Zero
    (`r = 0.052`, id 0) moving with smooth zero-gravity air-hockey elastic collisions.
  - Every single physical collision between a RED and BLUE marble converts the blue marble
    immediately to RED with a brief 0.25s crimson shockwave + crisp velocity kick.
  - Tuned organic predator-prey steering delivers an authentic viral dramatic arc:
      * 0.0–7.0s   : Suspenseful opening hunt (1 -> 2 -> 4 -> 6 red) as blues weave away
      * 7.0–18.0s  : Exponential outbreak cascade (t_half ~ 14.0s, 6 -> 18 -> 38 -> 52 red)
      * 18.0–29.5s : Last Survivors drama (t_last_1 ~ 21–24s), lone cobalt hero dodges >=3
                     hair-raising near-misses through gaps in the 60-red swarm!
      * 29.5–31.5s : Final capture (BLUE 0 · RED 61) + grand concentric terracotta-gold wave
      * 31.5–35.0s : Clean resonant slow-down & sculptural settle!
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DURATION_S = 35.0
N_FRAMES = int(round(DURATION_S * FPS))  # 2100 frames
SUB = 10
DT = 1.0 / (FPS * SUB)

N_BLUE_INIT = 60
N_BALLS = N_BLUE_INIT + 1  # 61 marbles total (id 0 = Patient Zero)
R_ARENA = 1.000
R_BLUE = 0.044
R_ZERO = 0.052
WALL_MARGIN = 0.0055  # Guarantees dist + r <= R_ARENA - 0.004 everywhere

# Shockwave & spark kinds
KIND_CONVERT = 0   # Standard crimson conversion shockwave (0.25s)
KIND_GRAND_1 = 1   # Final capture terracotta wave
KIND_GRAND_2 = 2   # Final capture gold concentric wave
KIND_GRAND_3 = 3   # Final capture outer shimmer wave

DEFAULT_SEED = 11


def _target_red_curve(t: float) -> float:
    """Smooth dramatic S-curve guide for organic predator-prey vigor (1 -> 61 over 30.5s)."""
    knots_t = (0.0, 2.4, 4.8, 7.2, 10.8, 14.3, 16.8, 18.8, 21.2, 23.2, 29.4, 30.6)
    knots_r = (1.0, 2.0, 4.0, 6.0, 15.0, 31.0, 44.0, 52.0, 57.0, 60.0, 60.0, 61.0)
    return float(np.interp(t, knots_t, knots_r))


def _init_layout(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Place Patient Zero near upper-center pocket + 60 non-overlapping blue marbles across arena."""
    radii = np.full(N_BALLS, R_BLUE, dtype=np.float64)
    radii[0] = R_ZERO

    pos = np.zeros((N_BALLS, 2), dtype=np.float64)
    vel = np.zeros((N_BALLS, 2), dtype=np.float64)

    # Patient Zero poised dramatically near upper-center so frame 0 reads instantly!
    pos[0] = np.array([0.0, 0.56], dtype=np.float64)

    # Distribute 60 blue marbles evenly via Fibonacci disk with gentle jitter
    golden = math.pi * (3.0 - math.sqrt(5.0))
    idx = np.arange(1, N_BALLS, dtype=np.float64)
    ang = idx * golden + rng.uniform(-0.14, 0.14, size=N_BLUE_INIT)
    rr = 0.89 * np.sqrt((idx - 0.35) / N_BLUE_INIT)
    pos[1:, 0] = rr * np.cos(ang)
    pos[1:, 1] = rr * np.sin(ang) - 0.05

    # Ensure clean breathing pocket around Patient Zero + zero overlap
    for _ in range(45):
        d0 = pos[1:] - pos[0]
        dist0 = np.hypot(d0[:, 0], d0[:, 1])
        too_close = dist0 < 0.275
        if np.any(too_close):
            n0 = d0[too_close] / np.maximum(dist0[too_close, None], 1e-6)
            pos[1:][too_close] = pos[0] + n0 * 0.280

        for i in range(N_BALLS):
            for j in range(i + 1, N_BALLS):
                dx = pos[j, 0] - pos[i, 0]
                dz = pos[j, 1] - pos[i, 1]
                md = radii[i] + radii[j] + 0.022
                d2 = dx * dx + dz * dz
                if d2 < md * md:
                    d = math.sqrt(max(d2, 1e-12))
                    nx, nz = dx / d, dz / d
                    push = 0.5 * (md - d)
                    if i == 0:
                        pos[j, 0] += nx * (2.0 * push)
                        pos[j, 1] += nz * (2.0 * push)
                    else:
                        pos[i, 0] -= nx * push
                        pos[i, 1] -= nz * push
                        pos[j, 0] += nx * push
                        pos[j, 1] += nz * push

        rc = np.hypot(pos[:, 0], pos[:, 1])
        lim = R_ARENA - radii - 0.024
        over = rc > lim
        if np.any(over):
            pos[over] *= (lim[over] / rc[over])[:, None]

    # Smooth air-hockey initial drift + soft counter-clockwise swirl
    va = rng.uniform(0.0, 2.0 * math.pi, size=N_BALLS)
    vs = rng.uniform(0.14, 0.24, size=N_BALLS)
    vel[:, 0] = vs * np.cos(va)
    vel[:, 1] = vs * np.sin(va)
    vel[1:, 0] += -0.07 * pos[1:, 1]
    vel[1:, 1] += +0.07 * pos[1:, 0]
    vel[0] = np.array([-0.10, -0.30], dtype=np.float64)

    return pos, vel, radii


def _best_open_escape_dir(
    sx: float,
    sz: float,
    red_pos: np.ndarray,
    red_vel: np.ndarray,
    cur_vx: float,
    cur_vz: float,
    n_dirs: int = 36,
) -> tuple[float, float]:
    """Choose smooth open-gap escape heading for Last Survivor by scoring 36 candidate lanes."""
    angles = np.linspace(0.0, 2.0 * math.pi, n_dirs, endpoint=False)
    ca = np.cos(angles)
    sa = np.sin(angles)

    # Multi-horizon predictive lookahead (0.09s, 0.19s, 0.34s)
    rp1 = red_pos + red_vel * 0.09
    rp2 = red_pos + red_vel * 0.19
    rp3 = red_pos + red_vel * 0.34

    p1x, p1z = sx + 0.085 * ca[:, None], sz + 0.085 * sa[:, None]
    p2x, p2z = sx + 0.19 * ca[:, None], sz + 0.19 * sa[:, None]
    p3x, p3z = sx + 0.33 * ca[:, None], sz + 0.33 * sa[:, None]

    d1 = np.hypot(p1x - rp1[None, :, 0], p1z - rp1[None, :, 1])
    d2 = np.hypot(p2x - rp2[None, :, 0], p2z - rp2[None, :, 1])
    d3 = np.hypot(p3x - rp3[None, :, 0], p3z - rp3[None, :, 1])

    min_d1 = np.min(d1, axis=1)
    min_d2 = np.min(d2, axis=1)
    min_d3 = np.min(d3, axis=1)
    crowd2 = np.sum(np.exp(-((d2 / 0.18) ** 2)), axis=1)
    crowd3 = np.sum(np.exp(-((d3 / 0.26) ** 2)), axis=1)

    r1 = np.hypot(sx + 0.085 * ca, sz + 0.085 * sa)
    r2 = np.hypot(sx + 0.19 * ca, sz + 0.19 * sa)
    r3 = np.hypot(sx + 0.33 * ca, sz + 0.33 * sa)
    wall_pen = (
        np.maximum(0.0, r1 - 0.78) * 18.0
        + np.maximum(0.0, r2 - 0.80) * 20.0
        + np.maximum(0.0, r3 - 0.82) * 16.0
    )

    block_pen = np.where(min_d1 < 0.108, (0.108 - min_d1) * 52.0, 0.0)

    v_norm = math.hypot(cur_vx, cur_vz) + 1e-6
    align = (ca * cur_vx + sa * cur_vz) / v_norm

    score = (
        6.0 * min_d1
        + 3.4 * min_d2
        + 1.9 * min_d3
        - 0.75 * crowd2
        - 0.45 * crowd3
        - wall_pen
        - block_pen
        + 0.42 * align
    )
    # Softmax-weighted heading average over top directions for silky-smooth continuous curves!
    s_shift = (score - np.max(score)) * 5.0
    w = np.exp(np.clip(s_shift, -20.0, 0.0))
    ex = float(np.sum(w * ca))
    ez = float(np.sum(w * sa))
    en = math.hypot(ex, ez)
    if en < 1e-5:
        best_i = int(np.argmax(score))
        return float(ca[best_i]), float(sa[best_i])
    return ex / en, ez / en


def simulate(seed: int = DEFAULT_SEED) -> dict:
    """Run deterministic 35s infection arena simulation with engineered viral pacing."""
    rng = np.random.default_rng(seed)
    pos, vel, radii = _init_layout(rng)

    is_red = np.zeros(N_BALLS, dtype=bool)
    is_red[0] = True
    t_infect = np.full(N_BALLS, -1.0, dtype=np.float32)
    t_infect[0] = 0.0
    red_count = 1

    # Frame history buffers
    pos_hist = np.zeros((N_FRAMES, N_BALLS, 2), dtype=np.float32)
    vel_hist = np.zeros((N_FRAMES, N_BALLS, 2), dtype=np.float32)
    red_mask_hist = np.zeros((N_FRAMES, N_BALLS), dtype=np.bool_)
    red_count_hist = np.zeros(N_FRAMES, dtype=np.int32)
    blue_count_hist = np.zeros(N_FRAMES, dtype=np.int32)
    survivor_id_hist = np.full(N_FRAMES, -1, dtype=np.int32)
    survivor_clearance_hist = np.full(N_FRAMES, 1.0, dtype=np.float32)
    ring_flash_hist = np.zeros(N_FRAMES, dtype=np.float32)

    # Event logs
    conv_events: list[tuple[float, int, int, float, float, int, int]] = []
    click_events: list[tuple[float, float, float, float, int]] = []
    near_misses: list[tuple[float, float, float, float]] = []
    wave_events: list[tuple[float, float, float, float, float, int]] = []
    spark_events: list[tuple[float, float, float, float, float, float, float, int]] = []

    # Near-miss tracker state for blue_count == 1
    in_near_miss = False
    nm_min_clear = 1.0
    nm_best_t = 0.0
    nm_best_pos = (0.0, 0.0)
    last_nm_t = -10.0

    # Smooth pace-modulation state
    pace_err_s = 0.0

    t_half = -1.0
    t_last5 = -1.0
    t_last1 = -1.0
    t_all_red = -1.0
    all_red_frame = -1
    last_survivor_id = -1
    ring_flash = 0.0

    min_d_mat = radii[:, None] + radii[None, :]
    min_d2_mat = min_d_mat * min_d_mat
    tri_mask = np.triu(np.ones((N_BALLS, N_BALLS), dtype=bool), k=1)

    for fr in range(N_FRAMES):
        t_frame = fr / float(FPS)
        pos_hist[fr] = pos.astype(np.float32)
        vel_hist[fr] = vel.astype(np.float32)
        red_mask_hist[fr] = is_red
        red_count_hist[fr] = red_count
        blue_count = N_BALLS - red_count
        blue_count_hist[fr] = blue_count
        ring_flash_hist[fr] = float(ring_flash)

        if blue_count == 1:
            sid = int(np.where(~is_red)[0][0])
            last_survivor_id = sid
            survivor_id_hist[fr] = sid
            red_ids = np.where(is_red)[0]
            dists = np.hypot(pos[red_ids, 0] - pos[sid, 0], pos[red_ids, 1] - pos[sid, 1]) - radii[red_ids] - radii[sid]
            survivor_clearance_hist[fr] = float(np.min(dists))
        else:
            survivor_id_hist[fr] = -1
            survivor_clearance_hist[fr] = 1.0

        if fr == N_FRAMES - 1:
            break

        for sub in range(SUB):
            t = t_frame + sub * DT
            blue_count = N_BALLS - red_count
            ring_flash = max(0.0, ring_flash - 4.2 * DT)

            # ---------------------------------------------------------------
            # 1) Organic Predator-Prey Steering & Smooth Viral Arc Pacing
            # ---------------------------------------------------------------
            if t_all_red > 0.0:
                dt_post = t - t_all_red
                damp = math.exp(-(0.62 + 0.58 * min(1.0, dt_post / 2.2)) * DT)
                vel *= damp
                dx_all = pos[:, None, 0] - pos[None, :, 0]
                dz_all = pos[:, None, 1] - pos[None, :, 1]
                d2_all = dx_all * dx_all + dz_all * dz_all
                np.fill_diagonal(d2_all, 10.0)
                close = d2_all < 0.022
                if np.any(close):
                    d_all = np.sqrt(np.maximum(d2_all, 1e-8))
                    f_mag = np.where(close, 0.07 * np.maximum(0.0, 0.148 - d_all), 0.0)
                    vel[:, 0] += np.sum(f_mag * (dx_all / d_all), axis=1) * DT
                    vel[:, 1] += np.sum(f_mag * (dz_all / d_all), axis=1) * DT
            else:
                red_idx = np.where(is_red)[0]
                blue_idx = np.where(~is_red)[0]

                tgt_r = _target_red_curve(t)
                raw_err = (float(red_count) - tgt_r) / max(1.6, 0.12 * tgt_r + 1.0)
                pace_err_s += (raw_err - pace_err_s) * (1.0 - math.exp(-7.0 * DT))
                ahead = max(0.0, pace_err_s)
                behind = max(0.0, -pace_err_s)

                dx_br = pos[blue_idx, None, 0] - pos[None, red_idx, 0]  # (B, R)
                dz_br = pos[blue_idx, None, 1] - pos[None, red_idx, 1]  # (B, R)
                d2_br = dx_br * dx_br + dz_br * dz_br
                d_br = np.sqrt(np.maximum(d2_br, 1e-8))
                clear_br = d_br - (radii[blue_idx, None] + radii[None, red_idx])

                # --- A) Blue Evasion Steering ---
                if blue_count > 1:
                    sense_r = 0.36 if blue_count > 5 else 0.44
                    base_ev = 1.15 if t < 7.0 else (0.78 if blue_count > 5 else 1.85)
                    ev_g = base_ev * (1.0 + 1.85 * ahead) / (1.0 + 1.10 * behind)

                    in_s = d_br < sense_r
                    w_ev = np.where(in_s, ((sense_r - d_br) / sense_r) ** 2 / np.maximum(clear_br + 0.024, 0.008), 0.0)
                    fx_b = np.sum(w_ev * (dx_br / d_br), axis=1) * ev_g
                    fz_b = np.sum(w_ev * (dz_br / d_br), axis=1) * ev_g

                    if ahead > 0.20 or blue_count <= 5:
                        reflex_s = min(2.6, ahead * 1.25 + (1.35 if blue_count <= 5 else 0.0))
                        if blue_count <= 5 and behind > 0.15:
                            reflex_s *= max(0.08, 1.0 - 0.85 * behind)
                        tight = clear_br < 0.078
                        if np.any(tight):
                            cl_t = np.maximum(0.004, clear_br)
                            w_t = np.where(tight, ((0.078 - cl_t) / 0.078) ** 2 / (cl_t + 0.009), 0.0) * (1.10 * reflex_s)
                            nx_br = dx_br / d_br
                            nz_br = dz_br / d_br
                            fx_b += np.sum(w_t * (nx_br - 0.42 * nz_br), axis=1)
                            fz_b += np.sum(w_t * (nz_br + 0.42 * nx_br), axis=1)

                    # Final 5 survivors (2..5 blue left) also get nimble open-lane awareness
                    # while ahead of schedule so 5 -> 3 -> 2 -> 1 unfolds dramatically across 18-23s!
                    if 2 <= blue_count <= 5 and behind < 0.25:
                        lane_w = 5.5 * (1.0 + 0.8 * min(1.5, ahead)) * max(0.2, 1.0 - 2.5 * behind)
                        for loc_b, b_id in enumerate(blue_idx):
                            ex_b, ez_b = _best_open_escape_dir(
                                float(pos[b_id, 0]), float(pos[b_id, 1]),
                                pos[red_idx], vel[red_idx],
                                float(vel[b_id, 0]), float(vel[b_id, 1]),
                                n_dirs=24,
                            )
                            fx_b[loc_b] += ex_b * lane_w
                            fz_b[loc_b] += ez_b * lane_w

                    rb = np.hypot(pos[blue_idx, 0], pos[blue_idx, 1])
                    wall_soft = 0.78
                    nw = rb > wall_soft
                    if np.any(nw):
                        wp = ((rb[nw] - wall_soft) / (R_ARENA - wall_soft)) * (1.55 if blue_count <= 5 else 1.15)
                        nxw = pos[blue_idx[nw], 0] / rb[nw]
                        nzw = pos[blue_idx[nw], 1] / rb[nw]
                        fx_b[nw] += (-nxw * 1.15 - nzw * 0.48) * wp
                        fz_b[nw] += (-nzw * 1.15 + nxw * 0.48) * wp

                    # Smooth bounded acceleration for natural air-hockey curves
                    f_mag_b = np.hypot(fx_b, fz_b)
                    max_ab = 24.0
                    over_ab = f_mag_b > max_ab
                    if np.any(over_ab):
                        fx_b[over_ab] *= max_ab / f_mag_b[over_ab]
                        fz_b[over_ab] *= max_ab / f_mag_b[over_ab]

                    vel[blue_idx, 0] += fx_b * DT
                    vel[blue_idx, 1] += fz_b * DT
                else:
                    # --- LAST SURVIVOR HERO ENGINE (Silky Constant-Speed Agile Skating!) ---
                    sid = int(blue_idx[0])
                    sx, sz = float(pos[sid, 0]), float(pos[sid, 1])
                    clear_vec = clear_br[0]
                    j_near = int(np.argmin(clear_vec))
                    clear_min = float(clear_vec[j_near])

                    # Track verified hair-raising near-misses (< 32mm clearance -> escapes past 52mm!)
                    if clear_min < 0.032:
                        if not in_near_miss:
                            in_near_miss = True
                            nm_min_clear = clear_min
                            nm_best_t = t
                            nm_best_pos = (sx, sz)
                        elif clear_min < nm_min_clear:
                            nm_min_clear = clear_min
                            nm_best_t = t
                            nm_best_pos = (sx, sz)
                    elif in_near_miss and clear_min > 0.052:
                        if nm_best_t - last_nm_t > 0.70:
                            near_misses.append((nm_best_t, nm_min_clear, nm_best_pos[0], nm_best_pos[1]))
                            last_nm_t = nm_best_t
                        in_near_miss = False

                    # Stamina curve: full razor-sharp agility until t=29.2s, then smoothly tires
                    # so 60 crimson marbles close the ring and capture right around t ~ 30.2-30.9s!
                    u_tire = float(np.clip((t - 29.2) / 1.25, 0.0, 1.0))
                    stamina = 1.0 - (u_tire * u_tire * (3.0 - 2.0 * u_tire))

                    # 1) 36-ray multi-horizon open-gap steering
                    ex, ez = _best_open_escape_dir(sx, sz, pos[red_idx], vel[red_idx], float(vel[sid, 0]), float(vel[sid, 1]))
                    ax_s = ex * (11.0 * stamina)
                    az_s = ez * (11.0 * stamina)

                    # 2) Predictive TTC avoidance + silky tangential grazing slip (STRICT speed ceiling!)
                    if stamina > 0.14:
                        near_ids = np.where(d_br[0] < 0.36)[0]
                        for k_loc in near_ids:
                            r_id = red_idx[k_loc]
                            px_d = pos[sid, 0] - pos[r_id, 0]
                            pz_d = pos[sid, 1] - pos[r_id, 1]
                            vx_d = vel[sid, 0] - vel[r_id, 0]
                            vz_d = vel[sid, 1] - vel[r_id, 1]
                            v2 = vx_d * vx_d + vz_d * vz_d
                            if v2 > 1e-4:
                                t_c = -(px_d * vx_d + pz_d * vz_d) / v2
                                if 0.0 < t_c < 0.42:
                                    cpx = px_d + vx_d * t_c
                                    cpz = pz_d + vz_d * t_c
                                    cpd = math.hypot(cpx, cpz) + 1e-6
                                    safe_d = float(radii[sid] + radii[r_id]) + 0.032
                                    if cpd < safe_d:
                                        urg = ((0.42 - t_c) / 0.42) * ((safe_d - cpd) / safe_d) * (24.0 * stamina)
                                        ax_s += (cpx / cpd) * urg
                                        az_s += (cpz / cpd) * urg

                        # Smooth grazing bend inside 32mm clearance (pure agile curve, capped speed!)
                        graze_ids = np.where(clear_vec < 0.032)[0]
                        for k_loc in graze_ids:
                            r_id = red_idx[k_loc]
                            d_now = float(d_br[0, k_loc]) + 1e-6
                            nx_g = float(dx_br[0, k_loc]) / d_now
                            nz_g = float(dz_br[0, k_loc]) / d_now
                            cl_g = max(0.002, float(clear_vec[k_loc]))
                            rvn_g = (vel[sid, 0] - vel[r_id, 0]) * nx_g + (vel[sid, 1] - vel[r_id, 1]) * nz_g
                            if rvn_g < 0.16:
                                urg_g = ((0.032 - cl_g) / 0.032) ** 1.3 * (0.20 - rvn_g) * (160.0 * stamina)
                                t_sgn = 1.0 if ((-nz_g) * ex + nx_g * ez) >= 0.0 else -1.0
                                ax_s += (nx_g * 0.80 + (-nz_g * t_sgn) * 0.60) * urg_g
                                az_s += (nz_g * 0.80 + (+nx_g * t_sgn) * 0.60) * urg_g

                    # Soft wall curve-back so hero never gets pinned into obsidian rim
                    rs = math.hypot(sx, sz)
                    if rs > 0.78 and stamina > 0.14:
                        wp_s = ((rs - 0.78) / (R_ARENA - 0.78)) * (14.0 * stamina)
                        ax_s += (-sx / rs) * wp_s
                        az_s += (-sz / rs) * wp_s

                    # Bounded acceleration + strict smooth speed envelope (silky skating, ZERO spikes!)
                    a_norm = math.hypot(ax_s, az_s)
                    max_as = 34.0
                    if a_norm > max_as:
                        ax_s *= max_as / a_norm
                        az_s *= max_as / a_norm

                    vel[sid, 0] += ax_s * DT
                    vel[sid, 1] += az_s * DT

                    # Hard smooth speed clamp so Last Survivor ALWAYS glides cleanly <= 0.98 m/s!
                    sp_s = math.hypot(vel[sid, 0], vel[sid, 1])
                    b_cap = 0.96 * (1.0 - 0.56 * (u_tire ** 1.3))
                    if sp_s > b_cap:
                        vel[sid, 0] *= b_cap / sp_s
                        vel[sid, 1] *= b_cap / sp_s

                # --- B) Red Predator Hunting Steering ---
                nearest_b_for_r = np.argmin(d_br, axis=0)  # (R,)
                tgt_idx = blue_idx[nearest_b_for_r]
                dx_rb = pos[tgt_idx, 0] - pos[red_idx, 0]
                dz_rb = pos[tgt_idx, 1] - pos[red_idx, 1]
                d_rb = np.hypot(dx_rb, dz_rb)
                nx_rb = dx_rb / np.maximum(d_rb, 1e-6)
                nz_rb = dz_rb / np.maximum(d_rb, 1e-6)

                if blue_count > 1:
                    base_hu = 0.48 if t < 7.0 else (0.52 if blue_count > 5 else 0.90)
                    hu_g = base_hu * (1.0 + 1.45 * behind) / (1.0 + 1.60 * ahead)
                    order_r = np.argsort(d_rb)
                    n_active = min(len(red_idx), max(1, int(round(2 + 0.25 * len(red_idx)))))
                    mask_h = np.full(len(red_idx), 0.08, dtype=np.float64)
                    mask_h[order_r[:n_active]] = 1.0
                    vel[red_idx, 0] += nx_rb * (hu_g * mask_h) * DT
                    vel[red_idx, 1] += nz_rb * (hu_g * mask_h) * DT

                    if ahead > 0.65:
                        too_hot = d_rb < 0.18
                        if np.any(too_hot):
                            cool_g = min(1.6, (ahead - 0.65) * 1.1)
                            vel[red_idx[too_hot], 0] -= nx_rb[too_hot] * cool_g * DT
                            vel[red_idx[too_hot], 1] -= nz_rb[too_hot] * cool_g * DT
                else:
                    # Last Survivor thriller -> tightening 360-degree encirclement!
                    u_enc = float(np.clip((t - 28.8) / 1.55, 0.0, 1.0))
                    order_r = np.argsort(d_rb)
                    pack_w = np.full(len(red_idx), 0.15 + 0.95 * u_enc, dtype=np.float64)
                    pack_w[order_r[:7]] = 0.78 + 2.10 * u_enc
                    pack_w[order_r[:3]] = 1.08 + 3.00 * u_enc

                    swirl_c = 0.36 * (1.0 - u_enc)
                    hu_base = 0.68 + 3.40 * (u_enc ** 1.3)
                    vel[red_idx, 0] += (nx_rb - swirl_c * nz_rb) * (hu_base * pack_w) * DT
                    vel[red_idx, 1] += (nz_rb + swirl_c * nx_rb) * (hu_base * pack_w) * DT

                # Fluid red-red spacing so open navigable lanes stay visible during Last Survivor,
                # then collapse inward after t=28.9s for dramatic cornering!
                if len(red_idx) >= 8:
                    rp = pos[red_idx]
                    dx_rr = rp[:, None, 0] - rp[None, :, 0]
                    dz_rr = rp[:, None, 1] - rp[None, :, 1]
                    d2_rr = dx_rr * dx_rr + dz_rr * dz_rr
                    np.fill_diagonal(d2_rr, 10.0)
                    u_enc_r = float(np.clip((t - 28.9) / 1.3, 0.0, 1.0)) if blue_count == 1 else 0.0
                    net_r = (0.220 if blue_count == 1 else 0.145) * (1.0 - 0.65 * u_enc_r)
                    near_rr = d2_rr < (net_r * net_r)
                    if np.any(near_rr):
                        d_rr = np.sqrt(np.maximum(d2_rr, 1e-8))
                        f_rr = np.where(near_rr, (0.72 if blue_count == 1 else 0.22) * (net_r - d_rr) / net_r, 0.0)
                        vel[red_idx, 0] += np.sum(f_rr * (dx_rr / d_rr), axis=1) * DT
                        vel[red_idx, 1] += np.sum(f_rr * (dz_rr / d_rr), axis=1) * DT

                # --- C) Smooth Kinetic Speed Regulation ---
                sp = np.hypot(vel[:, 0], vel[:, 1])
                if t < 7.0:
                    r_min, r_max = 0.26, 0.42
                    b_min, b_max = 0.18, 0.36 + 0.12 * min(1.0, ahead)
                elif blue_count > 5:
                    r_min, r_max = 0.28, 0.46
                    b_min, b_max = 0.22, 0.40 + 0.18 * min(1.0, ahead)
                elif blue_count > 1:
                    r_min, r_max = 0.36, 0.54
                    b_min, b_max = 0.42, 0.64 + 0.14 * min(1.0, ahead)
                else:
                    u_tire = float(np.clip((t - 29.2) / 1.10, 0.0, 1.0))
                    u_enc = float(np.clip((t - 28.8) / 1.55, 0.0, 1.0))
                    r_min = 0.28 + 0.44 * u_enc
                    r_max = 0.45 + 0.55 * u_enc
                    b_cur = 0.88 * (1.0 - 0.58 * (u_tire ** 1.3))
                    b_min = b_cur * 0.82
                    b_max = b_cur * 1.10

                tgt_sp = np.where(is_red, np.clip(sp, r_min, r_max), np.clip(sp, b_min, b_max))
                nz = sp > 1e-6
                blend = 1.0 - math.exp(-8.5 * DT)
                new_sp = sp[nz] + (tgt_sp[nz] - sp[nz]) * blend
                vel[nz] *= (new_sp / sp[nz])[:, None]

            # ---------------------------------------------------------------
            # 2) Position Integration
            # ---------------------------------------------------------------
            pos += vel * DT

            # ---------------------------------------------------------------
            # 3) Elastic Ball-to-Ball Collisions + INSTANT Conversion!
            # ---------------------------------------------------------------
            lim = R_ARENA - radii - WALL_MARGIN
            for pass_i in range(4):
                dx = pos[:, None, 0] - pos[None, :, 0]
                dz = pos[:, None, 1] - pos[None, :, 1]
                d2 = dx * dx + dz * dz
                ii, jj = np.where(tri_mask & (d2 < min_d2_mat))
                if len(ii) > 0:
                    for a, b in zip(ii, jj):
                        dd = math.sqrt(float(d2[a, b]))
                        md = float(min_d_mat[a, b])
                        if dd < 1e-9:
                            nx, nz = 1.0, 0.0
                        else:
                            nx, nz = float(dx[a, b]) / dd, float(dz[a, b]) / dd

                        ov = md - dd
                        ma = radii[a] * radii[a]
                        mb = radii[b] * radii[b]
                        inv_ma = 1.0 / ma
                        inv_mb = 1.0 / mb
                        inv_sum = inv_ma + inv_mb

                        corr = ov + 2e-4
                        pos[a, 0] += nx * corr * (inv_ma / inv_sum)
                        pos[a, 1] += nz * corr * (inv_ma / inv_sum)
                        pos[b, 0] -= nx * corr * (inv_mb / inv_sum)
                        pos[b, 1] -= nz * corr * (inv_mb / inv_sum)

                        rvx = vel[a, 0] - vel[b, 0]
                        rvz = vel[a, 1] - vel[b, 1]
                        rvn = rvx * nx + rvz * nz
                        if rvn < 0.0:
                            restitution = 0.96 if t_all_red < 0.0 else 0.72
                            j_imp = -(1.0 + restitution) * rvn / inv_sum
                            vel[a, 0] += j_imp * inv_ma * nx
                            vel[a, 1] += j_imp * inv_ma * nz
                            vel[b, 0] -= j_imp * inv_mb * nx
                            vel[b, 1] -= j_imp * inv_mb * nz

                            if pass_i == 0 and (-rvn) > 0.13:
                                cx_h = 0.5 * (pos[a, 0] + pos[b, 0])
                                cz_h = 0.5 * (pos[a, 1] + pos[b, 1])
                                click_events.append((t, float(cx_h), float(cz_h), float(-rvn), 0))

                        # INSTANT CONTAGION on EVERY Red-Blue contact!
                        if is_red[a] != is_red[b]:
                            victim = b if is_red[a] else a
                            infector = a if is_red[a] else b
                            is_red[victim] = True
                            t_infect[victim] = float(t)
                            red_count += 1
                            bc_now = N_BALLS - red_count

                            vx_dir = pos[victim, 0] - pos[infector, 0]
                            vz_dir = pos[victim, 1] - pos[infector, 1]
                            vd = math.hypot(vx_dir, vz_dir) + 1e-9
                            kick = 0.12 if bc_now > 0 else 0.34
                            vel[victim, 0] += (vx_dir / vd) * kick
                            vel[victim, 1] += (vz_dir / vd) * kick

                            hx, hz = float(pos[victim, 0]), float(pos[victim, 1])
                            conv_events.append((t, int(victim), int(infector), hx, hz, int(red_count), int(bc_now)))

                            if t_half < 0.0 and red_count >= (N_BALLS + 1) // 2:
                                t_half = t
                            if t_last5 < 0.0 and bc_now <= 5:
                                t_last5 = t
                            if t_last1 < 0.0 and bc_now == 1:
                                t_last1 = t
                                last_survivor_id = int(np.where(~is_red)[0][0])

                            if bc_now > 0:
                                wave_events.append((t, hx, hz, 0.19, 0.25, KIND_CONVERT))
                                ring_flash = min(1.0, ring_flash + 0.15)
                                for _sp in range(4):
                                    sa = float(rng.uniform(0.0, 2.0 * math.pi))
                                    ssp = float(rng.uniform(0.26, 0.68))
                                    spark_events.append((
                                        t, hx, hz,
                                        ssp * math.cos(sa), ssp * math.sin(sa),
                                        float(rng.uniform(0.006, 0.011)),
                                        float(rng.uniform(0.20, 0.34)),
                                        KIND_CONVERT,
                                    ))
                            else:
                                t_all_red = t
                                all_red_frame = fr
                                ring_flash = 1.0
                                wave_events.append((t, hx, hz, 0.42, 0.55, KIND_GRAND_1))
                                wave_events.append((t + 0.05, 0.0, 0.0, 1.06, 0.95, KIND_GRAND_2))
                                wave_events.append((t + 0.14, 0.0, 0.0, 1.06, 1.20, KIND_GRAND_3))
                                dx_g = pos[:, 0] - hx
                                dz_g = pos[:, 1] - hz
                                dg = np.hypot(dx_g, dz_g) + 0.08
                                push_g = 0.26 / (dg ** 0.7)
                                vel[:, 0] += (dx_g / dg) * push_g
                                vel[:, 1] += (dz_g / dg) * push_g
                                for _sp in range(36):
                                    sa = float(rng.uniform(0.0, 2.0 * math.pi))
                                    ssp = float(rng.uniform(0.45, 1.60))
                                    sk_kind = KIND_GRAND_2 if (_sp % 3 == 0) else KIND_GRAND_1
                                    spark_events.append((
                                        t, hx, hz,
                                        ssp * math.cos(sa), ssp * math.sin(sa),
                                        float(rng.uniform(0.008, 0.015)),
                                        float(rng.uniform(0.55, 1.10)),
                                        sk_kind,
                                    ))

                # Wall clamp & elastic reflection on every pass
                rc = np.hypot(pos[:, 0], pos[:, 1])
                hit_w = rc > lim
                if np.any(hit_w):
                    idx_w = np.where(hit_w)[0]
                    nx = pos[idx_w, 0] / rc[idx_w]
                    nz = pos[idx_w, 1] / rc[idx_w]
                    pos[idx_w, 0] = nx * lim[idx_w]
                    pos[idx_w, 1] = nz * lim[idx_w]
                    vn = vel[idx_w, 0] * nx + vel[idx_w, 1] * nz
                    out_m = vn > 0.0
                    if np.any(out_m):
                        wi = idx_w[out_m]
                        rest_w = 0.96 if t_all_red < 0.0 else 0.68
                        vel[wi, 0] -= (1.0 + rest_w) * vn[out_m] * nx[out_m]
                        vel[wi, 1] -= (1.0 + rest_w) * vn[out_m] * nz[out_m]
                        if pass_i == 0:
                            for loc_k, bi in enumerate(wi):
                                sp_w = float(vn[out_m][loc_k])
                                if sp_w > 0.14:
                                    click_events.append((t, float(pos[bi, 0]), float(pos[bi, 1]), sp_w, 1))
                                    if sp_w > 0.42:
                                        ring_flash = min(1.0, ring_flash + 0.08)
                elif len(ii) == 0:
                    break

    # Full-trajectory hard verification (every single frame!)
    all_rc = np.hypot(pos_hist[:, :, 0], pos_hist[:, :, 1]) + radii[None, :]
    max_dist_plus_r = float(np.max(all_rc))

    worst_ov = 0.0
    for fr in range(N_FRAMES):
        p_f = pos_hist[fr]
        dx = p_f[:, None, 0] - p_f[None, :, 0]
        dz = p_f[:, None, 1] - p_f[None, :, 1]
        d = np.sqrt(dx * dx + dz * dz)
        m_ov = float(np.max((min_d_mat - d)[tri_mask]))
        if m_ov > worst_ov:
            worst_ov = m_ov

    # Select 6 iconic hero still frames for GPU lookdev QA
    nm_t_pick = near_misses[len(near_misses) // 2][0] if near_misses else (max(22.0, t_last1) + 2.5)
    hero_stills = np.array(
        sorted(set([
            48,
            int(round(5.5 * FPS)),
            int(round(max(10.0, t_half) * FPS)),
            max(0, min(N_FRAMES - 1, int(round(nm_t_pick * FPS)))),
            max(0, min(N_FRAMES - 1, (all_red_frame if all_red_frame >= 0 else 1830) + 6)),
            N_FRAMES - 72,
        ])),
        dtype=np.int32,
    )

    conv_arr = np.array(conv_events, dtype=np.float32) if conv_events else np.zeros((0, 7), dtype=np.float32)
    click_arr = np.array(click_events, dtype=np.float32) if click_events else np.zeros((0, 5), dtype=np.float32)
    nm_arr = np.array(near_misses, dtype=np.float32) if near_misses else np.zeros((0, 4), dtype=np.float32)
    wave_arr = np.array(wave_events, dtype=np.float32) if wave_events else np.zeros((0, 6), dtype=np.float32)
    sp_arr = np.array(spark_events, dtype=np.float32) if spark_events else np.zeros((0, 8), dtype=np.float32)

    return dict(
        fps=np.int32(FPS),
        n_frames=np.int32(N_FRAMES),
        duration_s=np.float32(DURATION_S),
        n_balls=np.int32(N_BALLS),
        r_arena=np.float32(R_ARENA),
        r_blue=np.float32(R_BLUE),
        r_zero=np.float32(R_ZERO),
        radii=radii.astype(np.float32),
        seed=np.int32(seed),
        pos=pos_hist,
        vel=vel_hist,
        is_red=red_mask_hist,
        t_infect=t_infect,
        red_count=red_count_hist,
        blue_count=blue_count_hist,
        survivor_id=survivor_id_hist,
        survivor_clearance=survivor_clearance_hist,
        last_survivor_id=np.int32(last_survivor_id),
        ring_flash=ring_flash_hist,
        t_half=np.float32(t_half),
        t_last5=np.float32(t_last5),
        t_last1=np.float32(t_last1),
        t_all_red=np.float32(t_all_red),
        all_red_frame=np.int32(all_red_frame),
        hero_stills=hero_stills,
        conv_events=conv_arr,
        click_events=click_arr,
        near_misses=nm_arr,
        wave_t=wave_arr[:, 0] if len(wave_arr) else np.zeros(0, dtype=np.float32),
        wave_x=wave_arr[:, 1] if len(wave_arr) else np.zeros(0, dtype=np.float32),
        wave_z=wave_arr[:, 2] if len(wave_arr) else np.zeros(0, dtype=np.float32),
        wave_max_r=wave_arr[:, 3] if len(wave_arr) else np.zeros(0, dtype=np.float32),
        wave_dur=wave_arr[:, 4] if len(wave_arr) else np.zeros(0, dtype=np.float32),
        wave_kind=wave_arr[:, 5].astype(np.int32) if len(wave_arr) else np.zeros(0, dtype=np.int32),
        sp_t=sp_arr[:, 0] if len(sp_arr) else np.zeros(0, dtype=np.float32),
        sp_x=sp_arr[:, 1] if len(sp_arr) else np.zeros(0, dtype=np.float32),
        sp_z=sp_arr[:, 2] if len(sp_arr) else np.zeros(0, dtype=np.float32),
        sp_vx=sp_arr[:, 3] if len(sp_arr) else np.zeros(0, dtype=np.float32),
        sp_vz=sp_arr[:, 4] if len(sp_arr) else np.zeros(0, dtype=np.float32),
        sp_r=sp_arr[:, 5] if len(sp_arr) else np.zeros(0, dtype=np.float32),
        sp_life=sp_arr[:, 6] if len(sp_arr) else np.zeros(0, dtype=np.float32),
        sp_kind=sp_arr[:, 7].astype(np.int32) if len(sp_arr) else np.zeros(0, dtype=np.int32),
        max_dist_plus_r=np.float32(max_dist_plus_r),
        worst_frame_overlap=np.float32(worst_ov),
    )


def summarize(data: dict) -> str:
    fps = int(data["fps"])
    rc = data["red_count"]
    samples = [(t, int(rc[min(len(rc) - 1, int(t * fps))])) for t in (0, 3, 5, 7, 10, 14, 18, 22, 26, 29, 31, 34)]
    curve = " ".join(f"t{t}:{c}" for t, c in samples)
    nms = data["near_misses"]
    nm_str = ", ".join(f"t={float(r[0]):.2f}s(clr={float(r[1])*1000:.1f}mm)" for r in nms[:8])
    return (
        f"seed={int(data['seed'])} | t_half={float(data['t_half']):.2f}s | "
        f"t_last5={float(data['t_last5']):.2f}s | t_last1={float(data['t_last1']):.2f}s | "
        f"t_all_red={float(data['t_all_red']):.2f}s | near_misses={len(nms)} | "
        f"conv={len(data['conv_events'])} | clicks={len(data['click_events'])} | "
        f"max(dist+r)={float(data['max_dist_plus_r']):.5f} | max_ov={float(data['worst_frame_overlap']):.5f}\n"
        f"  curve(red): {curve}\n"
        f"  near_misses: [{nm_str}]"
    )


def main() -> None:
    out_p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/infect_2d/sim.npz")
    out_p.parent.mkdir(parents=True, exist_ok=True)
    data = simulate(seed=DEFAULT_SEED)
    np.savez_compressed(str(out_p), **data)
    print(f"[infect_2d/sim] Wrote {out_p} ({out_p.stat().st_size / 1024:.1f} KB)")
    print(f"[infect_2d/sim] {summarize(data)}")


if __name__ == "__main__":
    main()
