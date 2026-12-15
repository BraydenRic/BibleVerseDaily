"""Elevated-2.5D Viral Pilot #5 — 20-Ring Escape + Twin-Split Twist + Solid Titanium Boss Ring.

    /home/lm1/rifeenv/bin/python sim.py [/home/lm1/88lab/escape_2d/sim.npz]

3-Act Psychological Arc (~35.0s @ 60fps = 2,100 frames, `obsidian_gold` theme):
  - 19 chamfered 18k champagne-gold C-rings (`r = 0.20..0.95`) + 1 heavy outer SOLID
    TITANIUM BOSS RING (`#5E6776`, `r = 0.99..1.06`, ZERO GAP!).
  - Act 1 (0-14s, Rings 1-10): Single dual-shell Amber Gold orb (`#FFB64D`). Every ring break
    shatters/fades outward with a golden shockwave + subtle speed ramp. Genuine physical
    grazing gap-lip near-miss around Ring 7 (~9.5s).
  - Act 2 (14-25s, TWIN SPLIT TWIST at Ring 10!): Breaking Ring 10 cleanly cleaves the Gold
    orb into Twin Orbs (Gold `#FFB64D` + Glacier Cyan `#36D6EA`), doubling bounce energy and
    stereo counterpoint as they tag-team shatter Rings 11-19.
  - Act 3 (25-35s, SOLID TITANIUM BOSS RING — NO GAP!): Both orbs slam into the solid outer
    titanium fortress ring (`BOSS HITS LEFT: 5 -> 0`). Progressive molten-gold fracture seams
    spread across Hits #1 -> #4 (`1 HIT LEFT!`), triggering 0.30x micro-slowmo + 130ms
    micro-breath right before the final twin impact (~32.0s) shatters the Boss Ring into 16
    chamfered metallic arc shards bursting across the honed obsidian stage, followed by a
    clean ~2.8s victory hold!
"""
from __future__ import annotations

import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Optional

import numpy as np

# ---------------------------------------------------------------------------
# 1. Geometry & Physics Constants (Strictly matched in scene.py & hud_encode.py)
# ---------------------------------------------------------------------------
FPS = 60
SUB = 16
DT = 1.0 / (FPS * SUB)  # 960 Hz physics substep -> zero tunneling!

TARGET_DUR_S = 35.0
TARGET_FRAMES = int(round(TARGET_DUR_S * FPS))  # 2,100 frames

N_GOLD_RINGS = 19
N_TOTAL_RINGS = 20
N_SHARDS = 16
TRAIL_LEN = 6

# 19 concentric champagne-gold C-rings from r=0.200 to r=0.950 (center-to-center = 41.67mm)
R_GOLD_MID = np.linspace(0.200, 0.950, N_GOLD_RINGS, dtype=np.float64)
GOLD_WALL = 0.0115
GOLD_HALF_W = 0.5 * GOLD_WALL  # 5.75mm -> clear obsidian gap between rings = 30.17mm!

# Heavy outer SOLID TITANIUM BOSS RING (ZERO GAP!)
BOSS_R_IN = 0.990
BOSS_R_OUT = 1.060
BOSS_OMEGA = 0.16  # ominous slow vault rotation (rad/s)
BOSS_Y_CENTER = 0.014
BOSS_THICK = 0.074

# Dual-shell jewel orbs (Gold + Glacier Cyan)
BALL_R = 0.034  # 68mm diameter (~28.7px on 1080x1920 — bold, tactile jewel orb)
BOSS_R_HIT = BOSS_R_IN - BALL_R  # 0.956m

# Angular gap profile (deg): calibrated so unconditional medians sit right on ~14.0s / ~25.0s!
GAP_DEG = np.concatenate([
    np.linspace(51.0, 43.0, 10, dtype=np.float64),  # Act 1 (single orb): ~1.35-1.45s/ring
    np.linspace(46.0, 39.0, 9, dtype=np.float64),   # Act 2 (twin orbs): ~1.10-1.25s/ring
])
# Slightly tighten Ring 7 (idx=6) so genuine gap-lip near-misses naturally occur around ~9.5s!
GAP_DEG[6] = 37.5
GAP_HALF = np.radians(GAP_DEG * 0.5)

# Alternating CW / CCW ring rotation speeds (rad/s)
OMEGA_BASE = np.array(
    [((-1) ** k) * (1.28 - 0.022 * k) for k in range(N_GOLD_RINGS)],
    dtype=np.float64,
)

G_ACT12 = 2.68
G_BOSS = 0.52

# Event kind codes (shared with sound.py)
EV_GOLD_BOUNCE = 0
EV_RING_BREAK = 1
EV_LIP_NEARMISS = 2
EV_TWIN_SPLIT = 3
EV_ORB_ORB = 4
EV_BOSS_HIT = 5
EV_BOSS_SHATTER = 6

# Dissolve duration of a broken gold C-ring (seconds in video time)
RING_DISSOLVE_DUR = 0.40


def wrap_pi(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _target_speed_bounds(active_ring: int) -> tuple[float, float]:
    """Subtle, musical speed ramp across Acts 1 & 2 (keeps every bounce crisp and energetic)."""
    if active_ring < 10:
        # Act 1 (Rings 1..10): 1.54 -> 2.48 m/s
        u = active_ring / 9.0
        lo = 1.54 + 0.86 * u
        hi = 2.12 + 0.96 * u
        return lo, hi
    # Act 2 (Rings 11..19, Twin Orbs): 2.55 -> 3.25 m/s
    u = min(1.0, (active_ring - 10) / 8.0)
    lo = 2.55 + 0.50 * u
    hi = 3.18 + 0.55 * u
    return lo, hi


def _build_boss_shards_geom() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Partition the 360-deg Solid Titanium Boss Ring into 16 organic chamfered metallic arc shards."""
    rng = np.random.default_rng(8805)
    raw_spans = rng.uniform(19.0, 26.0, N_SHARDS)
    spans = raw_spans * (360.0 / float(np.sum(raw_spans)))
    splits = np.zeros(N_SHARDS, dtype=np.float64)
    a0 = np.zeros(N_SHARDS, dtype=np.float64)
    a1 = np.zeros(N_SHARDS, dtype=np.float64)
    cur = 7.5  # slight aesthetic rotation offset off cardinal axes
    for k in range(N_SHARDS):
        splits[k] = cur % 360.0
        a0[k] = cur
        a1[k] = cur + spans[k]
        cur += spans[k]

    r_mid = 0.5 * (BOSS_R_IN + BOSS_R_OUT)
    centroids = np.zeros((N_SHARDS, 2), dtype=np.float64)
    for k in range(N_SHARDS):
        am = math.radians(0.5 * (a0[k] + a1[k]))
        centroids[k, 0] = r_mid * math.cos(am)
        centroids[k, 1] = r_mid * math.sin(am)
    return a0, a1, splits, centroids


def _build_time_map(
    boss_hit_sim_t: np.ndarray,
    sim_end_t: float,
) -> tuple[np.ndarray, np.ndarray, float, float, float, float]:
    """Build smooth monotonic mapping video_t -> sim_t with:
      - 1.00x real-time across Acts 1 & 2 (0 .. boss_hit_sim_t[0])
      - Subtle 0.62x heavy-impact accent windows on Boss Hits #1..#3 (tactile weight!)
      - Smooth 0.30x cinematic micro-slowmo right after Boss Hit #4 ('1 HIT LEFT!')
        culminating in Hit #5 (shatter) at ~32.0-32.3s!
      - Clean 1.00x return right at shatter for the 2.8s shard-burst victory hold!

    Returns:
      sim_t_frames (TARGET_FRAMES,), time_scale_frames (TARGET_FRAMES,),
      t_slowmo_start_v, t_breath_v, t_shatter_v, total_needed_sim_t
    """
    t_h1, t_h2, t_h3, t_h4, t_h5 = [float(v) for v in boss_hit_sim_t]

    # Fine integration grid in simulation time (ds = 1/480s) -> compute video_t(s)
    # where dv/ds = 1 / speed(s).
    # We choose the exact slow-mo valley depth/width between t_h4 and t_h5 so that:
    #   - minimum speed hits exact 0.30x
    #   - t_shatter_v lands cleanly inside [31.90, 32.35] (leaving ~2.65..3.10s victory hold!)
    ds = 1.0 / 480.0
    max_s = max(sim_end_t, t_h5 + 3.6)
    n_s = int(math.ceil(max_s / ds)) + 2
    s_grid = np.arange(n_s, dtype=np.float64) * ds

    # Build speed(s) curve in simulation-time domain
    spd = np.ones(n_s, dtype=np.float64)

    # 1) Heavy-anvil tactile impact accents on Boss Hits #1..#3 (crisp 0.34s sim dip to 0.46x)
    for th in (t_h1, t_h2, t_h3):
        dt_h = s_grid - th
        mask = (dt_h >= -0.02) & (dt_h <= 0.36)
        u = np.clip((dt_h[mask] + 0.02) / 0.38, 0.0, 1.0)
        dip = np.sin(math.pi * u) ** 1.05
        spd[mask] = np.minimum(spd[mask], 1.0 - 0.54 * dip)

    # First measure un-slowmo'd Hit #5 video time so our studio-editor 0.30x slow-mo cue point
    # between Hit #4 and Hit #5 lands shatter cleanly near target 32.15s (clean ~2.85s victory hold)!
    inv_pre = 1.0 / np.clip(spd, 0.30, 1.0)
    v_pre = np.zeros(n_s, dtype=np.float64)
    v_pre[1:] = np.cumsum(0.5 * (inv_pre[:-1] + inv_pre[1:]) * ds)
    t_h5_pre_v = float(np.interp(t_h5, s_grid, v_pre))

    # Each 1.0s sim spent at 0.30x adds ~(1/0.30 - 1) = 2.333s of video time (slightly less w/ ramp)
    target_shatter_v = 32.15
    need_extra_v = max(0.90, target_shatter_v - t_h5_pre_v)
    avail_45 = max(0.20, t_h5 - (t_h4 + 0.02))
    # Clamp slow-mo sim window cleanly within [0.55s, min(avail_45, 1.38s)] -> genuine 2.0-4.0s 0.30x slow-mo!
    slow_span = float(np.clip(need_extra_v / 2.18, 0.55, min(avail_45, 1.38)))

    # 2) Dramatic 0.30x micro-slowmo on final '1 HIT LEFT!' approach right into Hit #5!
    s_slow_start = t_h5 - slow_span
    s_slow_end = t_h5
    ramp_in = min(0.11, slow_span * 0.16)

    for i in range(n_s):
        sv = s_grid[i]
        if s_slow_start <= sv < s_slow_end:
            if sv < s_slow_start + ramp_in:
                u = (sv - s_slow_start) / max(ramp_in, 1e-4)
                sm = u * u * (3.0 - 2.0 * u)
                spd[i] = min(spd[i], 1.0 - 0.70 * sm)
            else:
                spd[i] = min(spd[i], 0.30)
        elif s_slow_end <= sv < s_slow_end + 0.06:
            u = (sv - s_slow_end) / 0.06
            sm = u * u * (3.0 - 2.0 * u)
            spd[i] = 0.30 + 0.70 * sm

    # Integrate video_t(s) = integral(ds / spd(s))
    inv_spd = 1.0 / np.clip(spd, 0.25, 1.0)
    v_grid = np.zeros(n_s, dtype=np.float64)
    v_grid[1:] = np.cumsum(0.5 * (inv_spd[:-1] + inv_spd[1:]) * ds)

    t_slowmo_start_v = float(np.interp(s_slow_start, s_grid, v_grid))
    t_shatter_v = float(np.interp(t_h5, s_grid, v_grid))
    t_breath_v = t_shatter_v - 0.130  # exact 130ms micro-breath silence pocket!

    # Invert video_t -> sim_t for each 60fps video frame (0..TARGET_FRAMES-1)
    v_frames = np.arange(TARGET_FRAMES, dtype=np.float64) / float(FPS)
    sim_t_frames = np.interp(v_frames, v_grid, s_grid)
    time_scale_frames = np.interp(sim_t_frames, s_grid, spd)
    total_needed_sim_t = float(sim_t_frames[-1]) + 0.05
    return sim_t_frames, time_scale_frames, t_slowmo_start_v, t_breath_v, t_shatter_v, total_needed_sim_t


def simulate_escape(seed: int, record_full: bool = False) -> Optional[dict]:
    """Run one deterministic 20-ring + Twin-Split + Solid Titanium Boss Ring simulation."""
    rng = np.random.default_rng(seed)

    # Stagger initial ring phases so consecutive rings never trivially line up
    phi = np.zeros(N_GOLD_RINGS, dtype=np.float64)
    phi[0] = rng.uniform(-math.pi, math.pi)
    for k in range(1, N_GOLD_RINGS):
        phi[k] = wrap_pi(phi[k - 1] + math.pi + rng.uniform(-0.95, 0.95))
    boss_phi = float(rng.uniform(-math.pi, math.pi))

    omega_scale = float(rng.uniform(0.90, 1.12))
    omegas = OMEGA_BASE * omega_scale

    # Initial Gold orb inside Ring 1 (r_in = 0.194)
    ang0 = rng.uniform(0.25, 1.25)
    pos = np.zeros((2, 2), dtype=np.float64)
    vel = np.zeros((2, 2), dtype=np.float64)
    orb_active = np.array([True, False], dtype=bool)

    pos[0, 0] = 0.045 * math.cos(ang0)
    pos[0, 1] = 0.050 * math.sin(ang0)
    v_ang = rng.uniform(-0.95, 0.95)
    spd0 = float(rng.uniform(1.52, 1.72))
    vel[0, 0] = spd0 * math.sin(v_ang)
    vel[0, 1] = -spd0 * math.cos(v_ang)

    active_ring = 0  # 0..18 = gold rings, 19 = solid titanium boss ring, 20 = shattered!
    ring_break_sim_t = np.full(N_GOLD_RINGS, -1.0, dtype=np.float64)
    ring_break_orb = np.full(N_GOLD_RINGS, -1, dtype=np.int32)
    ring_break_pos = np.zeros((N_GOLD_RINGS, 2), dtype=np.float64)

    t_split_sim = -1.0
    split_pos = np.zeros(2, dtype=np.float64)
    t_boss_enter_sim = -1.0

    boss_hits = 0
    boss_hit_sim_t = np.full(5, -1.0, dtype=np.float64)
    boss_hit_orb = np.full(5, -1, dtype=np.int32)
    boss_hit_pos = np.zeros((5, 2), dtype=np.float64)
    boss_hit_norm = np.zeros((5, 2), dtype=np.float64)
    boss_shattered = False
    t_shatter_sim = -1.0

    # Cooldowns
    bounce_cd = np.zeros(2, dtype=np.float64)
    lip_cd = np.zeros(2, dtype=np.float64)
    orb_cd = 0.0
    boss_hit_cd = np.zeros(2, dtype=np.float64)

    # Track physical lip near-misses: (sim_t, ring_k, orb_i, hx, hz)
    nearmisses: list[tuple[float, int, int, float, float]] = []
    # Full event log (in sim_t): (sim_t, kind, orb_i, ring_k, hx, hz, vn)
    events: list[tuple[float, int, int, int, float, float, float]] = []

    # High-res 120 Hz raw recording buffer (only when record_full=True)
    # 960 Hz / 8 = 120 Hz -> super-smooth interpolation even during 0.30x slow-mo!
    SAMPLE_STRIDE = 8
    raw_t: list[float] = []
    raw_pos: list[np.ndarray] = []
    raw_vel: list[np.ndarray] = []
    raw_active: list[np.ndarray] = []
    raw_phi: list[np.ndarray] = []
    raw_boss_phi: list[float] = []
    raw_active_ring: list[int] = []
    raw_boss_hits: list[int] = []

    max_sim_s = 34.0
    max_steps = int(round(max_sim_s / DT))

    min_orb_d = 2.0 * BALL_R
    min_orb_d2 = min_orb_d * min_orb_d
    cap_d = BALL_R + GOLD_HALF_W
    cap_d2 = cap_d * cap_d

    r_gold_f = [float(r) for r in R_GOLD_MID]
    gap_half_f = [float(g) for g in GAP_HALF]

    # Pre-check timing cutoffs for fast Monte Carlo screening
    for step in range(max_steps):
        t = step * DT

        if record_full and (step % SAMPLE_STRIDE == 0):
            raw_t.append(t)
            raw_pos.append(pos.copy())
            raw_vel.append(vel.copy())
            raw_active.append(orb_active.copy())
            raw_phi.append(phi.copy())
            raw_boss_phi.append(boss_phi)
            raw_active_ring.append(active_ring)
            raw_boss_hits.append(boss_hits)

        if not record_full:
            if t_split_sim < 0.0 and t > 16.0:
                return None
            if t_boss_enter_sim < 0.0 and t > 27.0:
                return None
            if boss_shattered:
                break
        else:
            if boss_shattered and t >= t_shatter_sim + 3.60:
                break

        # Advance ring angles
        phi += omegas * DT
        boss_phi += BOSS_OMEGA * DT

        # Decrement cooldowns
        bounce_cd[0] = max(0.0, bounce_cd[0] - DT)
        bounce_cd[1] = max(0.0, bounce_cd[1] - DT)
        lip_cd[0] = max(0.0, lip_cd[0] - DT)
        lip_cd[1] = max(0.0, lip_cd[1] - DT)
        boss_hit_cd[0] = max(0.0, boss_hit_cd[0] - DT)
        boss_hit_cd[1] = max(0.0, boss_hit_cd[1] - DT)
        orb_cd = max(0.0, orb_cd - DT)

        # Gravity + position integration
        g_cur = G_BOSS if active_ring >= N_GOLD_RINGS else G_ACT12
        if boss_shattered:
            g_cur = 0.55  # dreamy triumphant floating victory glide after shatter!
        n_act_orbs = 2 if orb_active[1] else 1
        for oi in range(n_act_orbs):
            vel[oi, 1] -= g_cur * DT
            if boss_shattered:
                vel[oi] *= (1.0 - 0.35 * DT)  # gentle silk air drag during victory hold
            pos[oi, 0] += vel[oi, 0] * DT
            pos[oi, 1] += vel[oi, 1] * DT
        # Keep Cyan orb cleanly co-located with Gold pre-split so interpolation NEVER jumps from (0,0)!
        if not orb_active[1]:
            pos[1, 0] = pos[0, 0]
            pos[1, 1] = pos[0, 1]
            vel[1, 0] = vel[0, 0]
            vel[1, 1] = vel[0, 1]

        # Elastic Twin Orb-Orb collision (Act 2 & Act 3)
        if n_act_orbs == 2:
            dx = pos[1, 0] - pos[0, 0]
            dz = pos[1, 1] - pos[0, 1]
            d2 = dx * dx + dz * dz
            if 1e-10 < d2 < min_orb_d2:
                d = math.sqrt(d2)
                nx, nz = dx / d, dz / d
                ov = 0.5 * (min_orb_d - d + 1e-4)
                pos[0, 0] -= nx * ov
                pos[0, 1] -= nz * ov
                pos[1, 0] += nx * ov
                pos[1, 1] += nz * ov
                rvn = (vel[1, 0] - vel[0, 0]) * nx + (vel[1, 1] - vel[0, 1]) * nz
                if rvn < 0.0:
                    imp = -1.0 * rvn
                    vel[0, 0] -= imp * nx
                    vel[0, 1] -= imp * nz
                    vel[1, 0] += imp * nx
                    vel[1, 1] += imp * nz
                    if orb_cd <= 0.0:
                        if record_full:
                            mx = 0.5 * (pos[0, 0] + pos[1, 0])
                            mz = 0.5 * (pos[0, 1] + pos[1, 1])
                            events.append((t, EV_ORB_ORB, 0, active_ring, mx, mz, abs(rvn)))
                        orb_cd = 0.06

        # ---- Case 1: Active Gold C-Ring (Rings 1..19, idx 0..18) ----
        if active_ring < N_GOLD_RINGS:
            k = active_ring
            rk = r_gold_f[k]
            gh = gap_half_f[k]
            pk = float(phi[k])
            r_in_hit = rk - GOLD_HALF_W - BALL_R
            spd_lo, spd_hi = _target_speed_bounds(k)

            # Precompute end-cap lip centers for C-ring k
            a_p = pk + gh
            a_m = pk - gh
            lip_px, lip_pz = rk * math.cos(a_p), rk * math.sin(a_p)
            lip_mx, lip_mz = rk * math.cos(a_m), rk * math.sin(a_m)
            lip_v_scale = float(omegas[k]) * rk

            for oi in range(n_act_orbs):
                if active_ring != k:
                    break  # ring k was just broken by orb 0!
                ox, oz = float(pos[oi, 0]), float(pos[oi, 1])
                r = math.hypot(ox, oz)
                if r < r_in_hit - 0.01:
                    continue

                nx, nz = ox / max(r, 1e-8), oz / max(r, 1e-8)
                vr = vel[oi, 0] * nx + vel[oi, 1] * nz
                ang = math.atan2(oz, ox)
                da = wrap_pi(ang - pk)
                ada = abs(da)

                # First test exact circular end-cap lips near the gap edges!
                hit_lip = False
                if ada < gh + 0.25:
                    for lx, lz, l_ang in ((lip_px, lip_pz, a_p), (lip_mx, lip_mz, a_m)):
                        dlx = ox - lx
                        dlz = oz - lz
                        dl2 = dlx * dlx + dlz * dlz
                        if 1e-12 < dl2 < cap_d2:
                            dl = math.sqrt(dl2)
                            lnx, lnz = dlx / dl, dlz / dl
                            # Moving lip velocity
                            lvx = -lip_v_scale * math.sin(l_ang)
                            lvz = lip_v_scale * math.cos(l_ang)
                            rvx = vel[oi, 0] - lvx
                            rvz = vel[oi, 1] - lvz
                            rvn = rvx * lnx + rvz * lnz
                            # Push out cleanly so orb stays inside or bounces cleanly off lip
                            pos[oi, 0] = lx + lnx * (cap_d + 2e-4)
                            pos[oi, 1] = lz + lnz * (cap_d + 2e-4)
                            if rvn < 0.0:
                                vel[oi, 0] -= 1.92 * rvn * lnx
                                vel[oi, 1] -= 1.92 * rvn * lnz
                                # Keep speed in lively band
                                cur_s = math.hypot(vel[oi, 0], vel[oi, 1])
                                if cur_s < spd_lo:
                                    vel[oi] *= spd_lo / max(cur_s, 1e-6)
                                elif cur_s > spd_hi:
                                    vel[oi] *= spd_hi / cur_s
                                # If deflected back inward after grazing the gap lip -> genuine NEAR-MISS!
                                new_vr = vel[oi, 0] * nx + vel[oi, 1] * nz
                                if new_vr < -0.15 and lip_cd[oi] <= 0.0:
                                    nearmisses.append((t, k, oi, lx, lz))
                                    if record_full:
                                        events.append((t, EV_LIP_NEARMISS, oi, k, lx, lz, abs(rvn)))
                                    lip_cd[oi] = 0.22
                                    bounce_cd[oi] = 0.045
                                hit_lip = True
                                break
                if hit_lip:
                    continue

                # Clean escape check inside gap angular window!
                # Physical end-cap lip collision above already enforces exact BALL_R + GOLD_HALF_W clearance.
                clear_margin = 0.025
                if ada < max(0.04, gh - clear_margin):
                    # Break ring as orb crosses the ring centerline outward!
                    if r >= rk - BALL_R * 0.45 and vr > 0.0:
                        ring_break_sim_t[k] = t
                        ring_break_orb[k] = oi
                        ring_break_pos[k, 0] = ox
                        ring_break_pos[k, 1] = oz
                        active_ring += 1
                        if record_full:
                            events.append((t, EV_RING_BREAK, oi, k, ox, oz, vr))

                        # Subtle speed ramp on break (capped nicely)
                        cur_s = math.hypot(vel[oi, 0], vel[oi, 1])
                        n_lo, n_hi = _target_speed_bounds(min(active_ring, N_GOLD_RINGS - 1))
                        tgt_s = min(n_hi, max(n_lo, cur_s * 1.045))
                        vel[oi] *= tgt_s / max(cur_s, 1e-6)

                        # ACT 2 TWIST: TWIN SPLIT at Ring 10 (k == 9)!
                        if k == 9:
                            t_split_sim = t
                            split_pos[0] = ox
                            split_pos[1] = oz
                            orb_active[1] = True
                            # Symmetric +/- 28 deg split perpendicular to travel direction (zero overlap!)
                            vx0, vz0 = float(vel[0, 0]), float(vel[0, 1])
                            sp0 = max(1e-5, math.hypot(vx0, vz0))
                            ux, uz = vx0 / sp0, vz0 / sp0
                            px_u, pz_u = -uz, ux
                            sep = BALL_R * 1.08
                            # Clamp both cleanly inside Ring 11 (r_in = R_GOLD_MID[10] - GOLD_HALF_W - BALL_R)
                            r_safe = r_gold_f[10] - GOLD_HALF_W - BALL_R - 0.005
                            p0x, p0z = ox + px_u * sep, oz + pz_u * sep
                            p1x, p1z = ox - px_u * sep, oz - pz_u * sep
                            for idx_s, (sx, sz) in ((0, (p0x, p0z)), (1, (p1x, p1z))):
                                rs = math.hypot(sx, sz)
                                if rs > r_safe:
                                    sx *= r_safe / rs
                                    sz *= r_safe / rs
                                pos[idx_s, 0] = sx
                                pos[idx_s, 1] = sz
                            split_ang = math.radians(28.0)
                            cs, sn = math.cos(split_ang), math.sin(split_ang)
                            sp_out = min(3.15, sp0 * 1.08)
                            vel[0, 0] = (ux * cs - uz * sn) * sp_out
                            vel[0, 1] = (ux * sn + uz * cs) * sp_out
                            vel[1, 0] = (ux * cs + uz * sn) * sp_out
                            vel[1, 1] = (-ux * sn + uz * cs) * sp_out
                            if record_full:
                                events.append((t, EV_TWIN_SPLIT, 0, k, ox, oz, sp_out))
                            orb_cd = 0.08
                            bounce_cd[:] = 0.04

                        # ACT 3 ENTRY: Ring 19 broken -> SOLID TITANIUM BOSS RING!
                        elif k == N_GOLD_RINGS - 1:
                            t_boss_enter_sim = t
                        break
                    continue

                # Solid C-ring arc reflection (strictly prevents tunneling!)
                if r >= r_in_hit:
                    pos[oi, 0] = nx * (r_in_hit - 1.5e-4)
                    pos[oi, 1] = nz * (r_in_hit - 1.5e-4)
                    if vr > 0.0:
                        vel[oi, 0] -= 2.0 * vr * nx
                        vel[oi, 1] -= 2.0 * vr * nz
                        # Tangential friction spin transfer from rotating gold ring
                        tx, tz = -nz, nx
                        vel[oi, 0] += float(omegas[k]) * rk * 0.09 * tx
                        vel[oi, 1] += float(omegas[k]) * rk * 0.09 * tz
                        cur_s = math.hypot(vel[oi, 0], vel[oi, 1])
                        if cur_s < spd_lo:
                            vel[oi] *= spd_lo / max(cur_s, 1e-6)
                        elif cur_s > spd_hi:
                            vel[oi] *= spd_hi / cur_s
                        if bounce_cd[oi] <= 0.0:
                            # If orb just missed the gap opening (grazed within ~10 deg of lip!), log as near-miss!
                            if ada < gh + 0.17 and lip_cd[oi] <= 0.0:
                                nearmisses.append((t, k, oi, ox, oz))
                                if record_full:
                                    events.append((t, EV_LIP_NEARMISS, oi, k, ox, oz, vr))
                                lip_cd[oi] = 0.25
                            elif record_full:
                                events.append((t, EV_GOLD_BOUNCE, oi, k, ox, oz, vr))
                            bounce_cd[oi] = 0.042

        # ---- Case 2: Solid Titanium Boss Ring (ZERO GAP! 5 Heavy Hits -> Shatter!) ----
        elif active_ring == N_GOLD_RINGS and not boss_shattered:
            for oi in range(2):
                ox, oz = float(pos[oi, 0]), float(pos[oi, 1])
                r = math.hypot(ox, oz)
                if r >= BOSS_R_HIT:
                    nx, nz = ox / max(r, 1e-8), oz / max(r, 1e-8)
                    pos[oi, 0] = nx * (BOSS_R_HIT - 2e-4)
                    pos[oi, 1] = nz * (BOSS_R_HIT - 2e-4)
                    vr = vel[oi, 0] * nx + vel[oi, 1] * nz
                    if vr > 0.0:
                        tx, tz = -nz, nx
                        vt = vel[oi, 0] * tx + vel[oi, 1] * tz
                        # Massive armored titanium wall absorbs glancing spin & dead-blow rebounds
                        # cleanly across the full 1.98m chamber for bold, rhythmic ~1.1s Boss Hits!
                        vr_out = -float(np.clip(vr * 0.44, 0.90, 1.16))
                        vt_out = vt * 0.22 + BOSS_OMEGA * BOSS_R_IN * 0.10
                        vel[oi, 0] = vr_out * nx + vt_out * tx
                        vel[oi, 1] = vr_out * nz + vt_out * tz

                        if boss_hit_cd[oi] <= 0.0 and not boss_shattered:
                            boss_hit_sim_t[boss_hits] = t
                            boss_hit_orb[boss_hits] = oi
                            boss_hit_pos[boss_hits, 0] = nx * BOSS_R_IN
                            boss_hit_pos[boss_hits, 1] = nz * BOSS_R_IN
                            boss_hit_norm[boss_hits, 0] = nx
                            boss_hit_norm[boss_hits, 1] = nz
                            boss_hits += 1
                            boss_hit_cd[oi] = 0.18

                            if boss_hits >= 5:
                                boss_shattered = True
                                t_shatter_sim = t
                                active_ring = N_TOTAL_RINGS
                                # On shatter, let the breaking orb blast OUTWARD through the shattered wall!
                                vel[oi, 0] = (1.65 * nx + 0.55 * vt_out * tx)
                                vel[oi, 1] = (1.65 * nz + 0.55 * vt_out * tz)
                                # Also give twin orb an energetic triumphant outward glide
                                other = 1 - oi
                                o_r = math.hypot(pos[other, 0], pos[other, 1]) + 1e-6
                                onx, onz = pos[other, 0] / o_r, pos[other, 1] / o_r
                                vel[other, 0] = 0.65 * vel[other, 0] + 0.75 * onx
                                vel[other, 1] = 0.65 * vel[other, 1] + 0.75 * onz
                                if record_full:
                                    events.append((t, EV_BOSS_SHATTER, oi, 5, nx * BOSS_R_IN, nz * BOSS_R_IN, vr))
                                break
                            else:
                                if record_full:
                                    events.append((t, EV_BOSS_HIT, oi, boss_hits, nx * BOSS_R_IN, nz * BOSS_R_IN, vr))

        # ---- Case 3: Post-Shatter Victory Hold (keep orbs cleanly framed on obsidian stage) ----
        elif boss_shattered:
            for oi in range(2):
                ox, oz = float(pos[oi, 0]), float(pos[oi, 1])
                r = math.hypot(ox, oz)
                # Gentle soft boundary near stage perimeter (r=1.32) so twin orbs glide gracefully in frame!
                if r > 1.24:
                    nx, nz = ox / r, oz / r
                    vr = vel[oi, 0] * nx + vel[oi, 1] * nz
                    if vr > 0.0:
                        vel[oi, 0] -= 1.35 * vr * nx
                        vel[oi, 1] -= 1.35 * vr * nz
                    pos[oi, 0] = nx * 1.24
                    pos[oi, 1] = nz * 1.24

    if not boss_shattered or np.any(ring_break_sim_t < 0.0) or np.any(boss_hit_sim_t < 0.0):
        return None

    # Compute mapped video timeline to evaluate exact Act timings!
    sim_t_frames, time_scale_frames, t_slowmo_v, t_breath_v, t_shatter_v, _ = _build_time_map(
        boss_hit_sim_t, t_shatter_sim + 3.5
    )

    # Helper: convert sim_t -> video_t via exact inverse lookup on the smooth time map
    v_frames_arr = np.arange(TARGET_FRAMES, dtype=np.float64) / float(FPS)

    def sim_to_vid(st: float) -> float:
        return float(np.interp(st, sim_t_frames, v_frames_arr))

    ring_break_v = np.array([sim_to_vid(float(v)) for v in ring_break_sim_t], dtype=np.float64)
    boss_hit_v = np.array([sim_to_vid(float(v)) for v in boss_hit_sim_t], dtype=np.float64)
    t_split_v = float(ring_break_v[9])
    t_boss_enter_v = float(ring_break_v[18])

    # Evaluate Ring 7 (idx=6) or Ring 6/8 near-misses!
    r7_nms = [nm for nm in nearmisses if nm[1] == 6]
    r678_nms = [nm for nm in nearmisses if nm[1] in (5, 6, 7)]
    chosen_nm = r7_nms[-1] if r7_nms else (r678_nms[-1] if r678_nms else None)

    act1_gaps = np.diff(np.r_[0.0, ring_break_v[:10]])
    act2_gaps = np.diff(np.r_[ring_break_v[9], ring_break_v[10:]])
    boss_gaps_14 = np.diff(boss_hit_v[:4])
    boss_gap_45_sim = float(boss_hit_sim_t[4] - boss_hit_sim_t[3])
    boss_entry_delay = float(boss_hit_v[0] - t_boss_enter_v)

    gold_act2_breaks = int(np.sum(ring_break_orb[10:] == 0))
    cyan_act2_breaks = int(np.sum(ring_break_orb[10:] == 1))
    gold_boss_hits = int(np.sum(boss_hit_orb == 0))
    cyan_boss_hits = int(np.sum(boss_hit_orb == 1))

    metrics = dict(
        seed=seed,
        t_split=t_split_v,
        t_boss_enter=t_boss_enter_v,
        t_shatter=t_shatter_v,
        t_first_break=float(ring_break_v[0]),
        act1_gap_min=float(np.min(act1_gaps)),
        act1_gap_max=float(np.max(act1_gaps)),
        act2_gap_min=float(np.min(act2_gaps)),
        act2_gap_max=float(np.max(act2_gaps)),
        boss_entry_delay=boss_entry_delay,
        boss_gap_min=float(np.min(boss_gaps_14)),
        boss_gap_max=float(np.max(boss_gaps_14)),
        boss_gap_45_sim=boss_gap_45_sim,
        has_r7_nm=bool(len(r7_nms) > 0),
        t_nm=sim_to_vid(chosen_nm[0]) if chosen_nm is not None else -1.0,
        nm_ring=int(chosen_nm[1]) if chosen_nm is not None else -1,
        gold_act2=gold_act2_breaks,
        cyan_act2=cyan_act2_breaks,
        gold_boss=gold_boss_hits,
        cyan_boss=cyan_boss_hits,
    )

    if not record_full:
        return metrics

    # -----------------------------------------------------------------------
    # 2. Record Full 60fps Time-Warped Trajectories, Shards, Cracks, VFX & HUD
    # -----------------------------------------------------------------------
    raw_t_arr = np.asarray(raw_t, dtype=np.float64)
    raw_pos_arr = np.asarray(raw_pos, dtype=np.float64)        # (M, 2, 2)
    raw_vel_arr = np.asarray(raw_vel, dtype=np.float64)        # (M, 2, 2)
    raw_act_arr = np.asarray(raw_active, dtype=bool)           # (M, 2)
    raw_phi_arr = np.asarray(raw_phi, dtype=np.float64)        # (M, 19)
    raw_bphi_arr = np.asarray(raw_boss_phi, dtype=np.float64)  # (M,)

    # Interpolate continuous state cleanly onto TARGET_FRAMES (2,100 frames)
    orb_pos = np.zeros((TARGET_FRAMES, 2, 2), dtype=np.float32)
    orb_vel = np.zeros((TARGET_FRAMES, 2, 2), dtype=np.float32)
    orb_act_f = np.zeros((TARGET_FRAMES, 2), dtype=bool)
    ring_phi = np.zeros((TARGET_FRAMES, N_GOLD_RINGS), dtype=np.float32)
    boss_phi_f = np.interp(sim_t_frames, raw_t_arr, raw_bphi_arr).astype(np.float32)

    for oi in range(2):
        for ax in range(2):
            orb_pos[:, oi, ax] = np.interp(sim_t_frames, raw_t_arr, raw_pos_arr[:, oi, ax]).astype(np.float32)
            orb_vel[:, oi, ax] = np.interp(sim_t_frames, raw_t_arr, raw_vel_arr[:, oi, ax]).astype(np.float32)
    for k in range(N_GOLD_RINGS):
        ring_phi[:, k] = np.interp(sim_t_frames, raw_t_arr, raw_phi_arr[:, k]).astype(np.float32)

    split_frame = int(round(t_split_v * FPS))
    boss_enter_frame = int(round(t_boss_enter_v * FPS))
    shatter_frame = int(round(t_shatter_v * FPS))
    orb_act_f[:, 0] = True
    orb_act_f[split_frame:, 1] = True
    # Ensure Orb 1 pre-split matches Orb 0 cleanly so trail interpolation never jumps!
    if split_frame > 0:
        orb_pos[:split_frame, 1] = orb_pos[:split_frame, 0]
        orb_vel[:split_frame, 1] = orb_vel[:split_frame, 0]

    # Silky luminous motion trails (6 receding frames behind each orb)
    orb_trail = np.zeros((TARGET_FRAMES, 2, TRAIL_LEN, 2), dtype=np.float32)
    for fr in range(TARGET_FRAMES):
        for oi in range(2):
            min_f = split_frame if oi == 1 else 0
            for ti in range(TRAIL_LEN):
                src_f = max(min_f, fr - (ti + 1))
                orb_trail[fr, oi, ti] = orb_pos[src_f, oi]

    # Convert all events from sim_t -> exact video_t!
    ev_t = np.array([sim_to_vid(e[0]) for e in events], dtype=np.float32)
    ev_kind = np.array([e[1] for e in events], dtype=np.int16)
    ev_orb = np.array([e[2] for e in events], dtype=np.int16)
    ev_ring = np.array([e[3] for e in events], dtype=np.int16)
    ev_x = np.array([e[4] for e in events], dtype=np.float32)
    ev_z = np.array([e[5] for e in events], dtype=np.float32)
    ev_vn = np.array([e[6] for e in events], dtype=np.float32)

    # Ring alive / dissolve / flash states
    ring_state = np.zeros((TARGET_FRAMES, N_GOLD_RINGS), dtype=np.int8)
    ring_dissolve = np.zeros((TARGET_FRAMES, N_GOLD_RINGS), dtype=np.float32)
    ring_flash = np.zeros((TARGET_FRAMES, N_GOLD_RINGS), dtype=np.float32)

    for k in range(N_GOLD_RINGS):
        tb = float(ring_break_v[k])
        for fr in range(TARGET_FRAMES):
            tv = fr / float(FPS)
            if tv < tb:
                ring_state[fr, k] = 0
                ring_dissolve[fr, k] = 0.0
            elif tv < tb + RING_DISSOLVE_DUR:
                ring_state[fr, k] = 1
                u = (tv - tb) / RING_DISSOLVE_DUR
                ring_dissolve[fr, k] = float(u)
                ring_flash[fr, k] = max(ring_flash[fr, k], float((1.0 - u) ** 1.4))
            else:
                ring_state[fr, k] = 2
                ring_dissolve[fr, k] = 1.0

    # Orb squash-and-stretch + core glow pulses + gold ring bounce flashes
    orb_squash = np.zeros((TARGET_FRAMES, 2), dtype=np.float32)
    orb_squash_ang = np.zeros((TARGET_FRAMES, 2), dtype=np.float32)
    orb_glow = np.zeros((TARGET_FRAMES, 2), dtype=np.float32)

    for i in range(len(ev_t)):
        t0 = float(ev_t[i])
        kd = int(ev_kind[i])
        oi = int(ev_orb[i])
        rk = int(ev_ring[i])
        hx, hz = float(ev_x[i]), float(ev_z[i])
        ang = math.atan2(hz, hx)
        f0 = int(round(t0 * FPS))

        if kd in (EV_GOLD_BOUNCE, EV_LIP_NEARMISS) and 0 <= rk < N_GOLD_RINGS:
            for df in range(0, 12):
                f = f0 + df
                if 0 <= f < TARGET_FRAMES:
                    ring_flash[f, rk] = max(ring_flash[f, rk], float(math.exp(-df * 0.35) * (0.95 if kd == EV_LIP_NEARMISS else 0.55)))

        if kd in (EV_GOLD_BOUNCE, EV_LIP_NEARMISS, EV_BOSS_HIT, EV_BOSS_SHATTER) and 0 <= oi < 2:
            amp = 0.22 if kd in (EV_BOSS_HIT, EV_BOSS_SHATTER) else 0.14
            for df in range(0, 8):
                f = f0 + df
                if 0 <= f < TARGET_FRAMES:
                    sq = amp * math.sin(math.pi * min(1.0, (df + 0.5) / 6.0)) * math.exp(-df * 0.28)
                    if sq > orb_squash[f, oi]:
                        orb_squash[f, oi] = float(sq)
                        orb_squash_ang[f, oi] = float(ang)
            for df in range(0, 14):
                f = f0 + df
                if 0 <= f < TARGET_FRAMES:
                    gl = (1.0 if kd in (EV_BOSS_HIT, EV_BOSS_SHATTER) else 0.65) * math.exp(-df * 0.24)
                    orb_glow[f, oi] = max(orb_glow[f, oi], float(gl))
        elif kd in (EV_RING_BREAK, EV_TWIN_SPLIT):
            targets = (0, 1) if kd == EV_TWIN_SPLIT else (oi,)
            for t_o in targets:
                for df in range(0, 18):
                    f = f0 + df
                    if 0 <= f < TARGET_FRAMES:
                        orb_glow[f, t_o] = max(orb_glow[f, t_o], float(math.exp(-df * 0.18)))

    # -----------------------------------------------------------------------
    # 3. Boss Ring Progressive Cracks, Recoil Jitter & 16-Shard Shatter Physics
    # -----------------------------------------------------------------------
    shard_a0_deg, shard_a1_deg, shard_split_deg, shard_centroid_local = _build_boss_shards_geom()

    # Determine crack unlock order so fracture seams radiate naturally from each Boss Hit location!
    crack_unlock_hit = np.full(N_SHARDS, 4, dtype=np.int32)  # 1..4 (which hit activates crack)
    assigned = np.zeros(N_SHARDS, dtype=bool)
    counts_per_hit = [3, 4, 4, 5]  # cumulative: 3 -> 7 -> 11 -> 16!
    for hi in range(4):
        bh_t = float(boss_hit_v[hi])
        bh_f = max(0, min(TARGET_FRAMES - 1, int(round(bh_t * FPS))))
        bphi_at_hit = float(boss_phi_f[bh_f])
        hit_ang_local = wrap_pi(math.atan2(float(boss_hit_pos[hi, 1]), float(boss_hit_pos[hi, 0])) - bphi_at_hit)
        dists = []
        for si in range(N_SHARDS):
            if not assigned[si]:
                sa_rad = math.radians(float(shard_split_deg[si]))
                dists.append((abs(wrap_pi(sa_rad - hit_ang_local)), si))
        dists.sort(key=lambda pair: pair[0])
        for _, si in dists[: counts_per_hit[hi]]:
            crack_unlock_hit[si] = hi + 1
            assigned[si] = True

    boss_hits_done_f = np.zeros(TARGET_FRAMES, dtype=np.int16)
    boss_jitter = np.zeros((TARGET_FRAMES, 2), dtype=np.float32)
    boss_flash = np.zeros(TARGET_FRAMES, dtype=np.float32)
    boss_crack_glow = np.zeros((TARGET_FRAMES, N_SHARDS), dtype=np.float32)
    boss_stress = np.zeros(TARGET_FRAMES, dtype=np.float32)

    jrng = np.random.default_rng(seed + 777)
    for fr in range(TARGET_FRAMES):
        tv = fr / float(FPS)
        h_done = int(np.sum(boss_hit_v <= tv))
        boss_hits_done_f[fr] = h_done

        if fr < shatter_frame:
            # Recoil impulse from each Boss Hit #1..#4
            jx = jz = 0.0
            fl = 0.0
            for hi in range(4):
                age = tv - float(boss_hit_v[hi])
                if 0.0 <= age < 0.35:
                    dec = math.exp(-age * 16.0)
                    osc = math.cos(2.0 * math.pi * 24.0 * age)
                    amp = (0.015 + 0.004 * hi) * dec * osc
                    jx += float(boss_hit_norm[hi, 0]) * amp
                    jz += float(boss_hit_norm[hi, 1]) * amp
                    fl = max(fl, float(math.exp(-age * 14.0)))

            # Urgent micro-tremor during 1 HIT LEFT slow-mo right before shatter!
            if h_done >= 4:
                u_pre = max(0.0, min(1.0, (tv - float(boss_hit_v[3])) / max(0.1, t_shatter_v - float(boss_hit_v[3]))))
                trem = 0.0055 * (0.35 + 0.65 * u_pre)
                jx += float(jrng.uniform(-trem, trem))
                jz += float(jrng.uniform(-trem, trem))
                boss_stress[fr] = float(0.55 + 0.45 * u_pre)
            else:
                boss_stress[fr] = float(h_done * 0.14)

            boss_jitter[fr, 0] = jx
            boss_jitter[fr, 1] = jz
            boss_flash[fr] = fl

            # Per-crack golden emission intensity
            for si in range(N_SHARDS):
                req_h = int(crack_unlock_hit[si])
                if h_done >= req_h:
                    age_c = max(0.0, tv - float(boss_hit_v[req_h - 1]))
                    surge = 1.0 + 0.85 * math.exp(-age_c * 9.0)
                    base_g = 0.35 + 0.16 * h_done
                    if h_done >= 4:
                        pulse = 0.90 + 0.16 * math.sin(2.0 * math.pi * 5.2 * tv + si * 0.4)
                        base_g = 1.05 * pulse
                    boss_crack_glow[fr, si] = float(min(1.6, base_g * surge))

    # 16 Chamfered Metallic Arc Shard Shatter Physics (1:1 exact continuity at shatter_frame!)
    shard_pos = np.zeros((TARGET_FRAMES, N_SHARDS, 3), dtype=np.float32)
    shard_rot = np.zeros((TARGET_FRAMES, N_SHARDS, 3), dtype=np.float32)
    shard_ember = np.zeros(TARGET_FRAMES, dtype=np.float32)

    sh_rng = np.random.default_rng(seed + 5050)
    bphi_sh = float(boss_phi_f[min(TARGET_FRAMES - 1, shatter_frame)])
    hit5_ang = math.atan2(float(boss_hit_pos[4, 1]), float(boss_hit_pos[4, 0]))

    # Initial world transforms of all 16 shards at shatter_frame (matches BossRing 1:1!)
    sh_p = np.zeros((N_SHARDS, 3), dtype=np.float64)
    sh_v = np.zeros((N_SHARDS, 3), dtype=np.float64)
    sh_r = np.zeros((N_SHARDS, 3), dtype=np.float64)
    sh_w = np.zeros((N_SHARDS, 3), dtype=np.float64)

    cb, sb = math.cos(bphi_sh), math.sin(bphi_sh)
    for k in range(N_SHARDS):
        cxl, czl = float(shard_centroid_local[k, 0]), float(shard_centroid_local[k, 1])
        wx = cxl * cb - czl * sb
        wz = cxl * sb + czl * cb
        sh_p[k] = [wx, BOSS_Y_CENTER, wz]
        # Exact inverse of Blender Y-rotation: rot_y = -bphi_sh matches BossRing!
        sh_r[k] = [0.0, -bphi_sh, 0.0]

        ang_w = math.atan2(wz, wx)
        # Shards near Hit #5 blast slightly harder for authentic directional impact shock!
        prox = 0.5 + 0.5 * math.cos(wrap_pi(ang_w - hit5_ang))
        rad_spd = float(sh_rng.uniform(0.75, 1.45)) * (0.78 + 0.55 * prox)
        tang_spd = BOSS_OMEGA * 1.02 + float(sh_rng.uniform(-0.35, 0.35))
        sh_v[k, 0] = rad_spd * math.cos(ang_w) - tang_spd * math.sin(ang_w)
        sh_v[k, 1] = float(sh_rng.uniform(-0.22, -0.05))  # slight lift toward camera off obsidian backplate!
        sh_v[k, 2] = rad_spd * math.sin(ang_w) + tang_spd * math.cos(ang_w)
        # Tactile metallic tumble (dominant in-plane Y spin + subtle 2.5D bevel tilt!)
        sh_w[k, 0] = float(sh_rng.uniform(-1.3, 1.3))
        sh_w[k, 1] = float(sh_rng.uniform(-3.8, 3.8))
        sh_w[k, 2] = float(sh_rng.uniform(-1.3, 1.3))

    dt_f = 1.0 / float(FPS)
    for fr in range(shatter_frame, TARGET_FRAMES):
        age = (fr - shatter_frame) / float(FPS)
        shard_ember[fr] = float(math.exp(-age * 1.45))
        shard_pos[fr] = sh_p.astype(np.float32)
        shard_rot[fr] = sh_r.astype(np.float32)

        # Integrate shard flight across the obsidian stage with viscous slide drag & gentle floor bounce
        drag = math.exp(-1.55 * dt_f)
        sh_v[:, 0] *= drag
        sh_v[:, 2] *= drag
        sh_v[:, 2] -= 0.42 * dt_f  # subtle downward drift across stage
        # Gentle Y spring back onto the obsidian stage surface (y = BOSS_Y_CENTER) so shards never clip!
        sh_v[:, 1] += 2.2 * (BOSS_Y_CENTER - sh_p[:, 1]) * dt_f
        sh_v[:, 1] *= math.exp(-3.0 * dt_f)
        sh_p += sh_v * dt_f
        sh_p[:, 1] = np.clip(sh_p[:, 1], -0.055, 0.032)  # strictly clear of stage backplate!
        sh_w *= math.exp(-1.15 * dt_f)
        sh_r += sh_w * dt_f

    # -----------------------------------------------------------------------
    # 4. Shockwave & Micro-Spark Pools (All timestamps in video seconds)
    # -----------------------------------------------------------------------
    w_t, w_x, w_z, w_r0, w_r1, w_dur, w_kind = [], [], [], [], [], [], []
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_kind = [], [], [], [], [], [], [], []
    vrng = np.random.default_rng(seed + 9090)

    for i in range(len(ev_t)):
        t0 = float(ev_t[i])
        kd = int(ev_kind[i])
        oi = int(ev_orb[i])
        rk = int(ev_ring[i])
        hx, hz = float(ev_x[i]), float(ev_z[i])

        if kd == EV_RING_BREAK and 0 <= rk < N_GOLD_RINGS:
            # Centered golden (or cyan-tinted in Act 2!) ring-break shockwave!
            w_t.append(t0); w_x.append(0.0); w_z.append(0.0)
            w_r0.append(float(R_GOLD_MID[rk]))
            w_r1.append(float(R_GOLD_MID[rk]) + 0.28)
            w_dur.append(0.42)
            w_kind.append(1 if oi == 1 else 0)
            # 12 golden sparks spraying cleanly along the ring circumference
            cnt = 12
            angs = np.linspace(0.0, 2.0 * math.pi, cnt, endpoint=False) + vrng.uniform(-0.18, 0.18, cnt)
            r_b = float(R_GOLD_MID[rk])
            spd_sp = vrng.uniform(0.45, 1.25, cnt)
            for a_s, sp_s in zip(angs, spd_sp):
                sp_t.append(t0)
                sp_x.append(r_b * math.cos(a_s)); sp_z.append(r_b * math.sin(a_s))
                sp_vx.append(sp_s * math.cos(a_s)); sp_vz.append(sp_s * math.sin(a_s))
                sp_r.append(float(vrng.uniform(0.008, 0.014)))
                sp_life.append(float(vrng.uniform(0.32, 0.58)))
                sp_kind.append(1 if (oi == 1 and vrng.random() < 0.45) else 0)

        elif kd == EV_TWIN_SPLIT:
            # Twin Split luminous cyan + gold expansion rings!
            w_t.append(t0); w_x.append(hx); w_z.append(hz)
            w_r0.append(0.04); w_r1.append(0.65); w_dur.append(0.55); w_kind.append(1)
            w_t.append(t0 + 0.02); w_x.append(0.0); w_z.append(0.0)
            w_r0.append(float(R_GOLD_MID[9])); w_r1.append(float(R_GOLD_MID[9]) + 0.44); w_dur.append(0.58); w_kind.append(2)
            for _ in range(18):
                a_s = float(vrng.uniform(0.0, 2.0 * math.pi))
                sp_s = float(vrng.uniform(0.7, 2.1))
                sp_t.append(t0); sp_x.append(hx); sp_z.append(hz)
                sp_vx.append(sp_s * math.cos(a_s)); sp_vz.append(sp_s * math.sin(a_s))
                sp_r.append(float(vrng.uniform(0.010, 0.018)))
                sp_life.append(float(vrng.uniform(0.42, 0.78)))
                sp_kind.append(1 if vrng.random() < 0.55 else 0)

        elif kd == EV_LIP_NEARMISS:
            w_t.append(t0); w_x.append(hx); w_z.append(hz)
            w_r0.append(0.03); w_r1.append(0.30); w_dur.append(0.35); w_kind.append(0)
            for _ in range(10):
                a_s = float(vrng.uniform(0.0, 2.0 * math.pi))
                sp_s = float(vrng.uniform(0.55, 1.55))
                sp_t.append(t0); sp_x.append(hx); sp_z.append(hz)
                sp_vx.append(sp_s * math.cos(a_s)); sp_vz.append(sp_s * math.sin(a_s))
                sp_r.append(float(vrng.uniform(0.008, 0.014)))
                sp_life.append(float(vrng.uniform(0.28, 0.50)))
                sp_kind.append(2 if vrng.random() < 0.4 else 0)

        elif kd == EV_BOSS_HIT:
            # Localized heavy titanium-anvil impact wave + white-hot/gold spark shower!
            w_t.append(t0); w_x.append(hx); w_z.append(hz)
            w_r0.append(0.04); w_r1.append(0.42 + 0.06 * rk); w_dur.append(0.42); w_kind.append(1 if oi == 1 else 0)
            in_ang = math.atan2(-hz, -hx)
            for _ in range(14):
                a_s = in_ang + float(vrng.uniform(-1.15, 1.15))
                sp_s = float(vrng.uniform(0.85, 2.35))
                sp_t.append(t0); sp_x.append(hx); sp_z.append(hz)
                sp_vx.append(sp_s * math.cos(a_s)); sp_vz.append(sp_s * math.sin(a_s))
                sp_r.append(float(vrng.uniform(0.010, 0.018)))
                sp_life.append(float(vrng.uniform(0.36, 0.72)))
                sp_kind.append(2 if vrng.random() < 0.45 else (1 if oi == 1 else 0))

        elif kd == EV_BOSS_SHATTER:
            # Massive double shatter shockwave (molten gold + glacier cyan!) + 44 celebratory sparks!
            w_t.append(t0); w_x.append(0.0); w_z.append(0.0)
            w_r0.append(1.00); w_r1.append(1.85); w_dur.append(0.75); w_kind.append(2)
            w_t.append(t0 + 0.03); w_x.append(hx); w_z.append(hz)
            w_r0.append(0.08); w_r1.append(1.25); w_dur.append(0.62); w_kind.append(1)
            for j in range(44):
                a_s = (2.0 * math.pi * j / 44.0) + float(vrng.uniform(-0.08, 0.08))
                r_s = float(vrng.uniform(BOSS_R_IN, BOSS_R_OUT))
                sp_s = float(vrng.uniform(0.9, 2.8))
                sp_t.append(t0)
                sp_x.append(r_s * math.cos(a_s)); sp_z.append(r_s * math.sin(a_s))
                sp_vx.append(sp_s * math.cos(a_s)); sp_vz.append(sp_s * math.sin(a_s))
                sp_r.append(float(vrng.uniform(0.010, 0.020)))
                sp_life.append(float(vrng.uniform(0.55, 1.35)))
                sp_kind.append(j % 3)

        elif kd == EV_GOLD_BOUNCE:
            # Subtle 3-spark tactile bounce pop
            in_ang = math.atan2(-hz, -hx)
            for _ in range(3):
                a_s = in_ang + float(vrng.uniform(-0.9, 0.9))
                sp_s = float(vrng.uniform(0.35, 0.95))
                sp_t.append(t0); sp_x.append(hx); sp_z.append(hz)
                sp_vx.append(sp_s * math.cos(a_s)); sp_vz.append(sp_s * math.sin(a_s))
                sp_r.append(float(vrng.uniform(0.006, 0.010)))
                sp_life.append(float(vrng.uniform(0.18, 0.34)))
                sp_kind.append(1 if oi == 1 else 0)

    # Sort shockwaves by start time
    w_ord = np.argsort(np.asarray(w_t, dtype=np.float64)) if w_t else np.array([], dtype=np.int64)

    # -----------------------------------------------------------------------
    # 5. Per-Frame HUD Telemetry & 6 Hero Stills
    # -----------------------------------------------------------------------
    hud_rings_left = np.zeros(TARGET_FRAMES, dtype=np.int16)
    hud_boss_hits_left = np.full(TARGET_FRAMES, 5, dtype=np.int16)
    hud_in_boss = np.zeros(TARGET_FRAMES, dtype=bool)

    for fr in range(TARGET_FRAMES):
        tv = fr / float(FPS)
        gold_broken = int(np.sum(ring_break_v <= tv))
        if fr < boss_enter_frame:
            hud_in_boss[fr] = False
            hud_rings_left[fr] = max(1, N_TOTAL_RINGS - gold_broken)
            hud_boss_hits_left[fr] = 5
        else:
            hud_in_boss[fr] = True
            h_left = max(0, 5 - int(boss_hits_done_f[fr]))
            hud_boss_hits_left[fr] = h_left
            hud_rings_left[fr] = 0 if h_left == 0 else 1

    t_nm_v = float(metrics["t_nm"]) if chosen_nm is not None else float(ring_break_v[6] - 0.55)
    nm_ring = int(metrics["nm_ring"]) if chosen_nm is not None else 6
    nm_pos = np.array([chosen_nm[3], chosen_nm[4]], dtype=np.float32) if chosen_nm is not None else np.array([0.45, 0.0], dtype=np.float32)

    hero_stills = np.array([
        int(round(1.50 * FPS)),                                                              # 1: Act 1 pristine 20-ring hook
        max(1, min(TARGET_FRAMES - 1, int(round(t_nm_v * FPS)))),                            # 2: Act 1 Ring 7 gap-lip near-miss
        max(1, min(TARGET_FRAMES - 1, split_frame + 8)),                                     # 3: Act 2 Twin Split! (Gold + Cyan)
        max(1, min(TARGET_FRAMES - 1, int(round(0.5 * (t_split_v + t_boss_enter_v) * FPS)))),# 4: Act 2 Twin tag-team
        max(1, min(TARGET_FRAMES - 1, int(round((t_shatter_v - 0.42) * FPS)))),              # 5: Act 3 '1 HIT LEFT!' slow-mo peak
        max(1, min(TARGET_FRAMES - 1, shatter_frame + 20)),                                  # 6: Act 3 Boss Shatter (16 shards!)
    ], dtype=np.int32)

    return dict(
        fps=np.int32(FPS),
        n_frames=np.int32(TARGET_FRAMES),
        dur=np.float32(TARGET_DUR_S),
        seed=np.int32(seed),
        n_gold_rings=np.int32(N_GOLD_RINGS),
        n_total_rings=np.int32(N_TOTAL_RINGS),
        n_shards=np.int32(N_SHARDS),
        r_gold_mid=R_GOLD_MID.astype(np.float32),
        gold_wall=np.float32(GOLD_WALL),
        gap_deg=GAP_DEG.astype(np.float32),
        omega_gold=omegas.astype(np.float32),
        boss_r_in=np.float32(BOSS_R_IN),
        boss_r_out=np.float32(BOSS_R_OUT),
        boss_omega=np.float32(BOSS_OMEGA),
        boss_y_center=np.float32(BOSS_Y_CENTER),
        boss_thick=np.float32(BOSS_THICK),
        ball_r=np.float32(BALL_R),
        t_nearmiss=np.float32(t_nm_v),
        nearmiss_ring=np.int32(nm_ring),
        nearmiss_pos=nm_pos,
        t_split=np.float32(t_split_v),
        split_frame=np.int32(split_frame),
        split_pos=split_pos.astype(np.float32),
        t_boss_enter=np.float32(t_boss_enter_v),
        boss_enter_frame=np.int32(boss_enter_frame),
        boss_hit_t=boss_hit_v.astype(np.float32),
        boss_hit_orb=boss_hit_orb.astype(np.int16),
        boss_hit_pos=boss_hit_pos.astype(np.float32),
        t_slowmo_start=np.float32(t_slowmo_v),
        t_breath_start=np.float32(t_breath_v),
        t_shatter=np.float32(t_shatter_v),
        shatter_frame=np.int32(shatter_frame),
        hero_stills=hero_stills,
        sim_t=sim_t_frames.astype(np.float32),
        time_scale=time_scale_frames.astype(np.float32),
        orb_pos=orb_pos,
        orb_vel=orb_vel,
        orb_active=orb_act_f,
        orb_squash=orb_squash,
        orb_squash_ang=orb_squash_ang,
        orb_glow=orb_glow,
        orb_trail=orb_trail,
        ring_phi=ring_phi,
        ring_state=ring_state,
        ring_dissolve=ring_dissolve,
        ring_flash=ring_flash,
        ring_break_t=ring_break_v.astype(np.float32),
        ring_break_orb=ring_break_orb.astype(np.int16),
        boss_phi=boss_phi_f,
        boss_hits_done=boss_hits_done_f,
        boss_jitter=boss_jitter,
        boss_flash=boss_flash,
        boss_crack_glow=boss_crack_glow,
        boss_stress=boss_stress,
        hud_rings_left=hud_rings_left,
        hud_boss_hits_left=hud_boss_hits_left,
        hud_in_boss=hud_in_boss,
        shard_a0_deg=shard_a0_deg.astype(np.float32),
        shard_a1_deg=shard_a1_deg.astype(np.float32),
        shard_split_deg=shard_split_deg.astype(np.float32),
        shard_centroid_local=shard_centroid_local.astype(np.float32),
        shard_pos=shard_pos,
        shard_rot=shard_rot,
        shard_ember=shard_ember,
        ev_t=ev_t,
        ev_kind=ev_kind,
        ev_orb=ev_orb,
        ev_ring=ev_ring,
        ev_x=ev_x,
        ev_z=ev_z,
        ev_vn=ev_vn,
        wave_t=np.asarray(w_t, dtype=np.float32)[w_ord] if len(w_ord) else np.zeros(0, np.float32),
        wave_x=np.asarray(w_x, dtype=np.float32)[w_ord] if len(w_ord) else np.zeros(0, np.float32),
        wave_z=np.asarray(w_z, dtype=np.float32)[w_ord] if len(w_ord) else np.zeros(0, np.float32),
        wave_r0=np.asarray(w_r0, dtype=np.float32)[w_ord] if len(w_ord) else np.zeros(0, np.float32),
        wave_r1=np.asarray(w_r1, dtype=np.float32)[w_ord] if len(w_ord) else np.zeros(0, np.float32),
        wave_dur=np.asarray(w_dur, dtype=np.float32)[w_ord] if len(w_ord) else np.zeros(0, np.float32),
        wave_kind=np.asarray(w_kind, dtype=np.int16)[w_ord] if len(w_ord) else np.zeros(0, np.int16),
        sp_t=np.asarray(sp_t, dtype=np.float32),
        sp_x=np.asarray(sp_x, dtype=np.float32),
        sp_z=np.asarray(sp_z, dtype=np.float32),
        sp_vx=np.asarray(sp_vx, dtype=np.float32),
        sp_vz=np.asarray(sp_vz, dtype=np.float32),
        sp_r=np.asarray(sp_r, dtype=np.float32),
        sp_life=np.asarray(sp_life, dtype=np.float32),
        sp_kind=np.asarray(sp_kind, dtype=np.int16),
        metrics_summary=metrics,
    )


def _screen_worker(seed: int) -> Optional[dict]:
    return simulate_escape(seed, record_full=False)


def score_candidate(m: dict) -> Optional[float]:
    """Score a Monte Carlo seed on viral psychology timing, near-miss drama, and Twin tag-team balance."""
    t_split = m["t_split"]
    t_boss = m["t_boss_enter"]
    t_sh = m["t_shatter"]

    # Hard viral-arc timing gates!
    if not (13.0 <= t_split <= 15.1):
        return None
    if not (24.0 <= t_boss <= 26.15):
        return None
    if not (31.80 <= t_sh <= 32.45):
        return None
    if m["t_first_break"] > 2.4:
        return None
    if m["act1_gap_max"] > 4.2 or m["act2_gap_max"] > 4.0:
        return None
    if m["boss_gap_min"] < 0.38 or m["boss_gap_45_sim"] < 0.65:
        return None
    if m["gold_act2"] < 3 or m["cyan_act2"] < 3:
        return None
    if m["gold_boss"] < 1 or m["cyan_boss"] < 1:
        return None

    score = 0.0
    # Ideal beat targets: Split ~14.0s, Boss ~25.0s, Shatter ~32.15s (2.85s clean victory hold!)
    score += 1.5 * abs(t_split - 14.0)
    score += 1.5 * abs(t_boss - 25.0)
    score += 3.0 * abs(t_sh - 32.15)
    # Strongly prefer genuine Ring 7 (~9.5s) gap-lip near-miss!
    if m["has_r7_nm"]:
        score -= 4.5
        score += 0.7 * abs(m["t_nm"] - 9.5)
    elif m["nm_ring"] in (5, 7):
        score -= 1.2
        score += 0.5 * abs(m["t_nm"] - 9.5)
    else:
        score += 5.0
    # Reward clean distinct breaks (avoid back-to-back 0.02s double-skips) & balanced Twin tag-team!
    score += 0.45 * abs(m["gold_act2"] - m["cyan_act2"])
    score += 0.50 * m["act1_gap_max"] + 0.50 * m["act2_gap_max"]
    score -= 2.50 * min(0.45, m["act1_gap_min"])
    score -= 2.00 * min(0.35, m["act2_gap_min"])
    score -= 0.95 * min(1.05, m["boss_gap_min"])
    score += 0.9 * abs(m["boss_gap_45_sim"] - 0.95)
    return float(score)


def main() -> None:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/escape_2d/sim.npz")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    # Also prevent trivial instant 0.01s double-ring pass-through: if the orb just broke ring k,
    # ensure ring k+1's phase didn't accidentally align within 0.02s — handled naturally by scoring,
    # and we search 300 seeds (1..300) cleanly on CPU in ~3s!
    n_seeds = 300
    print(f"[escape_2d/sim] Running Monte Carlo search across {n_seeds} seeds (CPU parallel)...", flush=True)
    seeds = list(range(1, 1 + n_seeds))
    n_workers = max(1, min(12, os.cpu_count() or 4))

    candidates: list[tuple[float, dict]] = []
    valid_raw: list[dict] = []
    with ProcessPoolExecutor(max_workers=n_workers) as ex:
        for res in ex.map(_screen_worker, seeds, chunksize=8):
            if res is None:
                continue
            valid_raw.append(res)
            sc_val = score_candidate(res)
            if sc_val is not None:
                candidates.append((sc_val, res))

    print(
        f"[escape_2d/sim] Screened {n_seeds} seeds -> {len(valid_raw)} completed all 20 rings, "
        f"{len(candidates)} passed strict 3-Act drama gates.",
        flush=True,
    )

    if not candidates:
        # Print diagnostic stats so we immediately see which gates filtered seeds
        if valid_raw:
            ts = [r["t_split"] for r in valid_raw]
            tb = [r["t_boss_enter"] for r in valid_raw]
            tsh = [r["t_shatter"] for r in valid_raw]
            bgmin = [r["boss_gap_min"] for r in valid_raw]
            bg45 = [r["boss_gap_45_sim"] for r in valid_raw]
            n_sp = sum(13.0 <= r["t_split"] <= 15.1 for r in valid_raw)
            n_bo = sum(24.0 <= r["t_boss_enter"] <= 26.2 for r in valid_raw)
            n_sh = sum(31.75 <= r["t_shatter"] <= 32.45 for r in valid_raw)
            n_bg = sum(r["boss_gap_min"] >= 0.45 for r in valid_raw)
            n_45 = sum(r["boss_gap_45_sim"] >= 0.55 for r in valid_raw)
            print(
                f"[escape_2d/sim] DIAGNOSTICS ({len(valid_raw)} valid):\n"
                f"  t_split=[{min(ts):.2f}..{max(ts):.2f} med {np.median(ts):.2f}] (in gate: {n_sp})\n"
                f"  t_boss=[{min(tb):.2f}..{max(tb):.2f} med {np.median(tb):.2f}] (in gate: {n_bo})\n"
                f"  t_shatter=[{min(tsh):.2f}..{max(tsh):.2f} med {np.median(tsh):.2f}] (in gate: {n_sh})\n"
                f"  boss_gap_min=[{min(bgmin):.2f}..{max(bgmin):.2f} med {np.median(bgmin):.2f}] (>=0.45: {n_bg})\n"
                f"  boss_gap_45_sim=[{min(bg45):.2f}..{max(bg45):.2f} med {np.median(bg45):.2f}] (>=0.55: {n_45})",
                flush=True,
            )
        raise RuntimeError("No seed passed strict drama gates; adjust pacing constants and re-run.")

    candidates.sort(key=lambda pair: pair[0])
    best_score, best_m = candidates[0]
    best_seed = int(best_m["seed"])
    print(f"[escape_2d/sim] Selected best seed={best_seed} (score={best_score:.3f}), recording full 60fps sim...", flush=True)

    full = simulate_escape(best_seed, record_full=True)
    assert full is not None
    m = full.pop("metrics_summary")

    np.savez_compressed(str(out_path), **full)

    # Physics sanity verification: zero tunneling, zero NaN, exact framing
    orb_pos = full["orb_pos"]
    assert np.all(np.isfinite(orb_pos)), "NaN/Inf detected in orb_pos!"
    max_step_0 = float(np.max(np.linalg.norm(np.diff(orb_pos[:, 0], axis=0), axis=1)))
    sf = int(full["split_frame"])
    max_step_1 = float(np.max(np.linalg.norm(np.diff(orb_pos[sf:, 1], axis=0), axis=1)))
    r_pre_shatter_0 = float(np.max(np.linalg.norm(orb_pos[: int(full["shatter_frame"]), 0], axis=1)))
    r_pre_shatter_1 = float(np.max(np.linalg.norm(orb_pos[sf : int(full["shatter_frame"]), 1], axis=1)))

    print(
        f"[escape_2d/sim] Saved {out_path} ({full['n_frames']} frames = {float(full['dur']):.2f}s @ {int(full['fps'])}fps)\n"
        f"  Act 1 (Rings 1-10): first_break={m['t_first_break']:.2f}s, Ring7 NM={m['has_r7_nm']} @ t={m['t_nm']:.2f}s (ring #{m['nm_ring']+1}), "
        f"TWIN SPLIT @ {m['t_split']:.2f}s (gaps {m['act1_gap_min']:.2f}..{m['act1_gap_max']:.2f}s)\n"
        f"  Act 2 (Rings 11-19): Gold={m['gold_act2']} / Cyan={m['cyan_act2']} breaks, BOSS REACHED @ {m['t_boss_enter']:.2f}s "
        f"(gaps {m['act2_gap_min']:.2f}..{m['act2_gap_max']:.2f}s)\n"
        f"  Act 3 (SOLID BOSS RING): entry_delay={m['boss_entry_delay']:.2f}s, "
        f"Boss Hits @ {[round(float(v), 2) for v in full['boss_hit_t']]} (orbs={[int(o) for o in full['boss_hit_orb']]})\n"
        f"  Slow-Mo 0.30x @ {float(full['t_slowmo_start']):.2f}s -> Breath 130ms @ {float(full['t_breath_start']):.2f}s -> "
        f"SHATTER @ {float(full['t_shatter']):.2f}s (victory hold {TARGET_DUR_S - float(full['t_shatter']):.2f}s)\n"
        f"  Sanity: max_frame_step=(Gold {max_step_0:.4f}m, Cyan {max_step_1:.4f}m), "
        f"max_r_pre_shatter=(Gold {r_pre_shatter_0:.4f}m, Cyan {r_pre_shatter_1:.4f}m <= {BOSS_R_HIT+0.002:.4f}m)\n"
        f"  Events={len(full['ev_t'])}, Waves={len(full['wave_t'])}, Sparks={len(full['sp_t'])}, Hero stills={full['hero_stills'].tolist()}",
        flush=True,
    )


if __name__ == "__main__":
    main()
