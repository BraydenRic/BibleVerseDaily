"""100-Ball Shrinking Dual-Gate Survival + Rotating Laser Final 5 Physics & Drama-Seed Hunter.

Wave 2 Elevated-2.5D viral psychology pilot #6 (`88chimes/lab/survive_2d/`, `midnight_jewel` theme):
  "100 marbles enter — only 1 survives" (36.00s @ 60fps = 2,160 frames).

3-Act Survival Escalation:
  - Act 1 (0–12s, Rapid Cull 100 -> ~35): 1.5s locked hold ("100 marbles. Only 1 survives.") ->
    dual opposite 26° platinum drain gates slide open -> chaotic elastic bouncing & rain drops.
  - Act 2 (12–22s, Shrinking Arena ~35 -> 5): Banner "RING SHRINKING". Dual-gate ring smoothly
    shrinks r=1.02 -> 0.72 while accelerating spin, compressing survivors until exactly 5 remain.
  - Act 3 (22–36s, Final 5 — Laser Active!): Both gate shutters snap shut, central platinum emitter
    hub rises, and a gleaming crimson-rose rotating laser beam sweeps center-to-rim. Includes >=2
    heart-stopping millimeter near-misses before FINAL 2, a 0.30x slow-mo Final 2 laser dodge +
    120ms micro-breath around ~32.5s, and a lone survivor victory ("1 / 100 SURVIVED!") with halo!

Run with `/home/lm1/rifeenv/bin/python`:
    ~/rifeenv/bin/python sim.py [out_npz] [--seeds 220]
"""
from __future__ import annotations

import argparse
import math
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# Global Geometry & Timeline Constants
# ---------------------------------------------------------------------------
FPS = 60
DUR = 36.0
N_FRAMES = int(round(DUR * FPS))  # 2,160 frames

N_BALLS = 100
N_TRIBES = 5
TRIBE_NAMES = ["CYAN", "ROSE", "GOLD", "MINT", "VIOLET"]
TRIBE_HEX = ["#36D6EA", "#F04E98", "#FFD166", "#3EF0A2", "#A875FF"]
TRIBE_RGB = np.array(
    [
        [54, 214, 234],
        [240, 78, 152],
        [255, 209, 102],
        [62, 240, 162],
        [168, 117, 255],
    ],
    dtype=np.int16,
)

R_START = 1.02
R_END = 0.72
RING_WALL = 0.052
GATE_DEG = 26.0
HALF_GATE_RAD = math.radians(GATE_DEG * 0.5)

R_BALL = 0.044
R_HUB = 0.072
R_LASER_KILL = 0.008
KILL_DIST = R_BALL + R_LASER_KILL  # 0.052m (razor-crisp beam!)

T_HOLD = 1.50
T_SHRINK_START = 12.00
T_SHRINK_END = 21.00

DT_SIM = 1.0 / 240.0  # 4 substeps per 60fps frame


def _wrap_pi(a: np.ndarray | float):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def _init_balls(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate 100 zero-overlap jewel marbles in 5 vivid color sectors inside r = 1.02."""
    pos = np.zeros((N_BALLS, 2), dtype=np.float64)
    vel = np.zeros((N_BALLS, 2), dtype=np.float64)
    golden = math.pi * (3.0 - math.sqrt(5.0))
    phase0 = rng.uniform(0.0, 2.0 * math.pi)

    # Golden-angle phyllotaxis guarantees generous spacing (~0.17m vs 0.088m diameter!)
    for i in range(N_BALLS):
        rr = 0.925 * math.sqrt((i + 0.55) / N_BALLS)
        ang = phase0 + i * golden + rng.uniform(-0.04, 0.04)
        pos[i, 0] = rr * math.cos(ang)
        pos[i, 1] = rr * math.sin(ang)

    # Assign 5 jewel tribes (20 each) by angular pie sector so Frame 0 looks iconic & tribal!
    angles = np.arctan2(pos[:, 1], pos[:, 0])
    order = np.argsort(angles)
    tribe = np.zeros(N_BALLS, dtype=np.int8)
    for rank, idx in enumerate(order):
        tribe[idx] = rank // (N_BALLS // N_TRIBES)

    # Initial lively swirl + chaotic bounce velocity (graceful, luxury-paced Act 1!)
    for i in range(N_BALLS):
        r = math.hypot(pos[i, 0], pos[i, 1]) + 1e-6
        tx, tz = -pos[i, 1] / r, pos[i, 0] / r
        swirl = rng.uniform(0.42, 0.76)
        jx, jz = rng.normal(0.0, 0.34, size=2)
        vel[i, 0] = tx * swirl + jx
        vel[i, 1] = tz * swirl + jz

    return pos, vel, tribe


def _ring_radius_and_dr(t: float, act3_locked: bool, r_lock_start: float, t_final5: float) -> tuple[float, float]:
    """Smooth arena radius r(t): 1.02 -> 0.72 across Act 2, cleanly settled at 0.72 for Act 3."""
    if act3_locked:
        dt3 = t - t_final5
        if dt3 >= 0.35 or abs(r_lock_start - R_END) < 1e-4:
            return R_END, 0.0
        u = _smoothstep(dt3 / 0.35)
        r = r_lock_start + (R_END - r_lock_start) * u
        du_dt = (6.0 * (dt3 / 0.35) * (1.0 - dt3 / 0.35)) / 0.35
        return r, (R_END - r_lock_start) * du_dt

    if t <= T_SHRINK_START:
        return R_START, 0.0
    if t >= T_SHRINK_END:
        return R_END, 0.0
    dur = T_SHRINK_END - T_SHRINK_START
    u = (t - T_SHRINK_START) / dur
    s = u * u * (3.0 - 2.0 * u)
    ds_dt = (6.0 * u * (1.0 - u)) / dur
    return R_START + (R_END - R_START) * s, (R_END - R_START) * ds_dt


def _ring_omega(t: float, act3_locked: bool, t_final5: float) -> float:
    """Dual-gate ring angular velocity (rad/s): steady Act 1 -> accelerates in Act 2 -> stately in Act 3."""
    if act3_locked:
        u = _smoothstep((t - t_final5) / 0.65)
        return 1.75 * (1.0 - u) + 0.35 * u
    if t < T_HOLD:
        return 0.45
    if t < T_SHRINK_START:
        return 0.72
    u = min(1.0, (t - T_SHRINK_START) / (T_SHRINK_END - T_SHRINK_START))
    return 0.72 + 1.03 * _smoothstep(u)


def _step_ball_ball(pos: np.ndarray, vel: np.ndarray, idx: np.ndarray, e_ball: float = 0.94) -> None:
    """Vectorized elastic 2D circle-circle collisions among active alive marbles."""
    m = len(idx)
    if m < 2:
        return
    p = pos[idx]
    v = vel[idx]
    min_d = 2.0 * R_BALL
    min_d2 = min_d * min_d

    dx = p[:, 0:1] - p[None, :, 0]
    dz = p[:, 1:2] - p[None, :, 1]
    d2 = dx * dx + dz * dz
    # Upper triangle strictly overlapping pairs
    ii, jj = np.where(np.triu(d2 < min_d2, k=1))
    if len(ii) == 0:
        return

    for a, b in zip(ii, jj):
        rx = p[a, 0] - p[b, 0]
        rz = p[a, 1] - p[b, 1]
        dist = math.hypot(rx, rz)
        if dist < 1e-7:
            nx, nz = 1.0, 0.0
            dist = 1e-7
        else:
            nx, nz = rx / dist, rz / dist
        overlap = 0.5 * (min_d - dist)
        p[a, 0] += nx * overlap
        p[a, 1] += nz * overlap
        p[b, 0] -= nx * overlap
        p[b, 1] -= nz * overlap

        rvx = v[a, 0] - v[b, 0]
        rvz = v[a, 1] - v[b, 1]
        vn = rvx * nx + rvz * nz
        if vn < 0.0:
            imp = -(1.0 + e_ball) * 0.5 * vn
            v[a, 0] += imp * nx
            v[a, 1] += imp * nz
            v[b, 0] -= imp * nx
            v[b, 1] -= imp * nz

    pos[idx] = p
    vel[idx] = v


def _step_ring_and_gates(
    pos: np.ndarray,
    vel: np.ndarray,
    alive: np.ndarray,
    falling: np.ndarray,
    idx: np.ndarray,
    r_ring: float,
    dr_dt: float,
    ring_ang: float,
    omega: float,
    gates_open: bool,
    act2: bool,
    act3: bool,
    t_sim: float,
    tribe: np.ndarray,
    drop_events: list[tuple[float, int, int, float, float, float]],
) -> int:
    """Resolve circular dual-gate wall, 4 gate-lip end-caps, and clean gate escapes."""
    if len(idx) == 0:
        return 0

    r_max_in = r_ring - R_BALL
    u2 = max(0.0, min(1.0, (t_sim - T_SHRINK_START) / (T_SHRINK_END - T_SHRINK_START))) if act2 else 0.0
    e_wall = 0.985 if act3 else 0.925
    min_bounce = 0.92 if act3 else (0.28 + 0.42 * u2)
    max_speed = 2.28 if act3 else (1.12 + 0.78 * u2)
    tang_grip = 0.045 if act3 else (0.075 + 0.085 * u2)

    # 4 gate-lip rounded end-caps (radius 0.024) at gate boundaries when gates are open
    if gates_open:
        r_cap_orbit = r_ring + 0.022
        r_cap = 0.022
        cap_angles = (
            ring_ang + HALF_GATE_RAD,
            ring_ang - HALF_GATE_RAD,
            ring_ang + math.pi + HALF_GATE_RAD,
            ring_ang + math.pi - HALF_GATE_RAD,
        )
        caps = [(r_cap_orbit * math.cos(a), r_cap_orbit * math.sin(a)) for a in cap_angles]
        cap_min_d = R_BALL + r_cap
    else:
        caps = ()
        cap_min_d = 0.0

    dropped_now = 0
    for i in idx:
        x, z = float(pos[i, 0]), float(pos[i, 1])
        vx, vz = float(vel[i, 0]), float(vel[i, 1])
        r = math.hypot(x, z)
        if r < r_max_in - 0.002:
            continue

        ang = math.atan2(z, x)
        rel = _wrap_pi(ang - ring_ang)
        in_gate = gates_open and (
            abs(rel) < HALF_GATE_RAD or abs(_wrap_pi(rel - math.pi)) < HALF_GATE_RAD
        )

        if in_gate:
            # First check 4 chamfered gate-lip end-caps so marbles never clip wall tips!
            hit_lip = False
            for cx, cz in caps:
                dx, dz = x - cx, z - cz
                dc = math.hypot(dx, dz)
                if dc < cap_min_d and dc > 1e-7:
                    nx, nz = dx / dc, dz / dc
                    x = cx + nx * cap_min_d
                    z = cz + nz * cap_min_d
                    # Cap tangential velocity from spinning ring
                    cvx = -omega * cz
                    cvz = omega * cx
                    rvn = (vx - cvx) * nx + (vz - cvz) * nz
                    if rvn < 0.0:
                        vx -= (1.0 + 0.90) * rvn * nx
                        vz -= (1.0 + 0.90) * rvn * nz
                    hit_lip = True

            r_new = math.hypot(x, z)
            if r_new > r_ring + 0.026:
                # Cleanly shot out of the spinning drain gate!
                alive[i] = False
                falling[i] = True
                nx, nz = x / r_new, z / r_new
                v_out = vx * nx + vz * nz
                if v_out < 0.55:
                    vx += (0.55 - v_out) * nx
                    vz += (0.55 - v_out) * nz
                pos[i, 0], pos[i, 1] = x, z
                vel[i, 0], vel[i, 1] = vx, vz
                drop_events.append((t_sim, int(i), int(tribe[i]), x, z, math.hypot(vx, vz)))
                dropped_now += 1
                continue
            elif hit_lip:
                pos[i, 0], pos[i, 1] = x, z
                vel[i, 0], vel[i, 1] = vx, vz
                continue
            else:
                continue

        # Solid brushed-platinum wall bounce
        nx, nz = x / (r + 1e-9), z / (r + 1e-9)
        x = nx * r_max_in
        z = nz * r_max_in
        vn = vx * nx + vz * nz - dr_dt
        if vn > 0.0:
            v_reflect = max(min_bounce, e_wall * vn)
            vx -= (vn + v_reflect) * nx
            vz -= (vn + v_reflect) * nz
            # Tangential swirl from spinning platinum wall
            tx, tz = -nz, nx
            vt = vx * tx + vz * tz
            vt_wall = omega * r_ring
            vx += tang_grip * (vt_wall - vt) * tx
            vz += tang_grip * (vt_wall - vt) * tz

        spd = math.hypot(vx, vz)
        if spd > max_speed:
            sc = max_speed / spd
            vx *= sc
            vz *= sc
        pos[i, 0], pos[i, 1] = x, z
        vel[i, 0], vel[i, 1] = vx, vz

    return dropped_now


@dataclass
class Act12State:
    seed: int
    n_at_12: int
    t_final5: float
    r_at_final5: float
    ring_ang_at_final5: float
    n_tribes_f5: int
    final5_ids: list[int]
    pos_f5: np.ndarray
    vel_f5: np.ndarray
    alive_f5: np.ndarray
    falling_f5: np.ndarray
    tribe: np.ndarray


@dataclass
class Act3Result:
    seed: int
    laser_dir: int
    laser_omega0: float
    laser_acc: float
    laser_phase_off: float
    laser_ang0: float
    t_final5: float
    t_laser_on: float
    t_kills: list[float]       # 4 sim timestamps (5->4, 4->3, 3->2, 2->1)
    kill_ids: list[int]
    kill_tribes: list[int]
    winner_id: int
    winner_tribe: int
    nm_pre_f2: list[tuple[float, int, float]]     # (t_sim, ball_id, clearance)
    nm_f2_winner: list[tuple[float, int, float]]  # Winner's close dodges in Final 2!
    t_slow_center_sim: float
    t_win_vid: float
    score: float


def run_act12_probe(seed: int) -> Act12State | None:
    """Fast Stage-1 probe of Acts 1 & 2 (0..23.2s) to find clean 100->~35->5 candidates."""
    rng = np.random.default_rng(seed)
    pos, vel, tribe = _init_balls(rng)
    alive = np.ones(N_BALLS, dtype=bool)
    falling = np.zeros(N_BALLS, dtype=bool)
    ring_ang = rng.uniform(0.0, 2.0 * math.pi)
    drops: list = []

    n_at_12 = -1
    step_12 = int(round(T_SHRINK_START / DT_SIM))
    max_steps = int(round(23.2 / DT_SIM))

    for step in range(max_steps):
        t = step * DT_SIM
        r_ring, dr_dt = _ring_radius_and_dr(t, False, R_START, 99.0)
        omega = _ring_omega(t, False, 99.0)
        ring_ang += omega * DT_SIM

        idx = np.flatnonzero(alive)
        n_al = len(idx)

        if step == step_12:
            n_at_12 = n_al
            if n_at_12 < 28 or n_at_12 > 44:
                return None

        # Gravity ramps gracefully from Act 1 (100->~35) into Act 2 compression (~35->5)
        u2 = max(0.0, min(1.0, (t - T_SHRINK_START) / (T_SHRINK_END - T_SHRINK_START))) if t >= T_SHRINK_START else 0.0
        g = 0.80 if t < T_HOLD else (1.02 + 1.18 * u2)
        vel[idx, 1] -= g * DT_SIM
        pos[idx] += vel[idx] * DT_SIM

        # Advance falling marbles cleanly
        f_idx = np.flatnonzero(falling)
        if len(f_idx) > 0:
            vel[f_idx, 1] -= 5.8 * DT_SIM
            pos[f_idx] += vel[f_idx] * DT_SIM
            gone = f_idx[pos[f_idx, 1] < -2.65]
            falling[gone] = False

        _step_ball_ball(pos, vel, idx, e_ball=0.92)
        _step_ring_and_gates(
            pos, vel, alive, falling, idx,
            r_ring, dr_dt, ring_ang, omega,
            gates_open=(t >= T_HOLD),
            act2=(t >= T_SHRINK_START),
            act3=False,
            t_sim=t,
            tribe=tribe,
            drop_events=drops,
        )

        n_after = int(np.sum(alive))
        if n_after < 5:
            # Skipped 5 via simultaneous exit — reject!
            return None
        if n_after == 5:
            if t < 20.5 or t > 23.0:
                return None
            f5_ids = [int(k) for k in np.flatnonzero(alive)]
            n_tr = len(set(int(tribe[k]) for k in f5_ids))
            if n_tr < 3:
                return None
            return Act12State(
                seed=seed,
                n_at_12=n_at_12,
                t_final5=t,
                r_at_final5=r_ring,
                ring_ang_at_final5=ring_ang,
                n_tribes_f5=n_tr,
                final5_ids=f5_ids,
                pos_f5=pos.copy(),
                vel_f5=vel.copy(),
                alive_f5=alive.copy(),
                falling_f5=falling.copy(),
                tribe=tribe.copy(),
            )

    return None


def _pick_fair_laser_angle(pos: np.ndarray, alive_ids: np.ndarray) -> float:
    """Start laser centered in the largest empty angular sector among Final 5 (100% fair!)."""
    angs = np.sort(np.arctan2(pos[alive_ids, 1], pos[alive_ids, 0]))
    if len(angs) == 0:
        return 0.0
    diffs = np.diff(np.append(angs, angs[0] + 2.0 * math.pi))
    best_i = int(np.argmax(diffs))
    return float(_wrap_pi(angs[best_i] + 0.5 * diffs[best_i]))


def _point_to_laser_dist(x: float, z: float, r_ring: float, laser_ang: float) -> float:
    """Exact distance from marble center (x, z) to center-to-rim laser segment [R_HUB, r_ring]."""
    ca, sa = math.cos(laser_ang), math.sin(laser_ang)
    s = x * ca + z * sa
    s_clamped = max(R_HUB, min(r_ring, s))
    dx = x - s_clamped * ca
    dz = z - s_clamped * sa
    return math.hypot(dx, dz)


def _compute_slowmo_warp(t_sim_end: float, t_slow_center: float, half_sim_win: float = 0.28) -> tuple[np.ndarray, np.ndarray]:
    """Build smooth monotonic mapping from video_t (0..36s) -> sim_t with 0.30x slow-mo window.

    Returns (sim_t_per_frame, time_scale_per_frame) for all N_FRAMES = 2,160 video frames.
    """
    # Integrate dt_sim = time_scale(s) * dt_vid using exact 0.30x cosine-smooth plateau around t_slow_center!
    # Smooth window in sim time: ramp down 0.14s, plateau 0.28s at 0.30x, ramp up 0.14s
    sim_t = np.zeros(N_FRAMES, dtype=np.float64)
    ts_arr = np.ones(N_FRAMES, dtype=np.float64)
    cur_s = 0.0
    dt_vid = 1.0 / FPS
    ramp = 0.14
    plat = half_sim_win * 0.50

    for fr in range(N_FRAMES):
        sim_t[fr] = cur_s
        dist = abs(cur_s - t_slow_center)
        if dist <= plat:
            ts = 0.30
        elif dist < plat + ramp:
            u = (dist - plat) / ramp
            ts = 0.30 + 0.70 * _smoothstep(u)
        else:
            ts = 1.0
        ts_arr[fr] = ts
        # 4-substep RK2 integration of sim time per video frame for rock-solid smoothness
        sub_dt = dt_vid * 0.25
        for _ in range(4):
            d_mid = abs(cur_s - t_slow_center)
            if d_mid <= plat:
                ts_m = 0.30
            elif d_mid < plat + ramp:
                ts_m = 0.30 + 0.70 * _smoothstep((d_mid - plat) / ramp)
            else:
                ts_m = 1.0
            cur_s += ts_m * sub_dt

    return sim_t, ts_arr


def _sim_to_vid_time(t_s: float, sim_t_arr: np.ndarray) -> float:
    idx = int(np.searchsorted(sim_t_arr, t_s))
    if idx <= 0:
        return 0.0
    if idx >= len(sim_t_arr):
        return (len(sim_t_arr) - 1) / float(FPS)
    s0, s1 = float(sim_t_arr[idx - 1]), float(sim_t_arr[idx])
    frac = (t_s - s0) / max(1e-9, s1 - s0)
    return (idx - 1 + frac) / float(FPS)


LASER_COOLDOWN_S = 1.05  # Crisp 1.05s crimson capacitor recharge pulse after each vaporization (prevents double-kills!)


def _step_act3_balls(
    pos: np.ndarray,
    vel: np.ndarray,
    active_ids: list[int],
    t: float,
    t_final5: float,
    r_ring: float,
    dr_dt: float,
) -> None:
    """Shared Act-3 pure elastic 2D gravity + hub + wall physics (fast pure-scalar for <=5 balls!)."""
    m = len(active_ids)
    # 1) Gravity + Euler position advance
    for i in active_ids:
        vz = float(vel[i, 1]) - 2.20 * DT_SIM
        vx = float(vel[i, 0])
        vel[i, 1] = vz
        pos[i, 0] = float(pos[i, 0]) + vx * DT_SIM
        pos[i, 1] = float(pos[i, 1]) + vz * DT_SIM

    # 2) Central platinum emitter hub bumper (smoothly engages over 0.45s at Final 5 start)
    hub_r_eff = R_HUB * _smoothstep((t - t_final5) / 0.45)
    hub_min_d = hub_r_eff + R_BALL
    for i in active_ids:
        x, z = float(pos[i, 0]), float(pos[i, 1])
        rh = math.hypot(x, z)
        if 1e-6 < rh < hub_min_d:
            nx, nz = x / rh, z / rh
            pos[i, 0], pos[i, 1] = nx * hub_min_d, nz * hub_min_d
            vx, vz = float(vel[i, 0]), float(vel[i, 1])
            vn = vx * nx + vz * nz
            if vn < 0.0:
                vel[i, 0] = vx - 1.96 * vn * nx
                vel[i, 1] = vz - 1.96 * vn * nz

    # 3) Pairwise elastic ball-ball collisions (<= 10 pairs for 5 balls!)
    min_d = 2.0 * R_BALL
    min_d2 = min_d * min_d
    for a_k in range(m):
        ia = active_ids[a_k]
        ax, az = float(pos[ia, 0]), float(pos[ia, 1])
        for b_k in range(a_k + 1, m):
            ib = active_ids[b_k]
            rx = ax - float(pos[ib, 0])
            rz = az - float(pos[ib, 1])
            d2 = rx * rx + rz * rz
            if d2 < min_d2:
                dist = math.sqrt(d2) if d2 > 1e-14 else 1e-7
                nx, nz = rx / dist, rz / dist
                ov = 0.5 * (min_d - dist)
                ax += nx * ov
                az += nz * ov
                pos[ia, 0], pos[ia, 1] = ax, az
                pos[ib, 0] = float(pos[ib, 0]) - nx * ov
                pos[ib, 1] = float(pos[ib, 1]) - nz * ov
                rvx = float(vel[ia, 0]) - float(vel[ib, 0])
                rvz = float(vel[ia, 1]) - float(vel[ib, 1])
                vn = rvx * nx + rvz * nz
                if vn < 0.0:
                    imp = -0.98 * vn  # e_ball = 0.96 -> (1+0.96)*0.5 = 0.98
                    vel[ia, 0] = float(vel[ia, 0]) + imp * nx
                    vel[ia, 1] = float(vel[ia, 1]) + imp * nz
                    vel[ib, 0] = float(vel[ib, 0]) - imp * nx
                    vel[ib, 1] = float(vel[ib, 1]) - imp * nz

    # 4) Closed brushed-platinum wall bounce (both gates locked!)
    r_max = r_ring - R_BALL
    for i in active_ids:
        x, z = float(pos[i, 0]), float(pos[i, 1])
        vx, vz = float(vel[i, 0]), float(vel[i, 1])
        r = math.hypot(x, z)
        if r >= r_max and r > 1e-9:
            nx, nz = x / r, z / r
            pos[i, 0], pos[i, 1] = nx * r_max, nz * r_max
            vn = vx * nx + vz * nz - dr_dt
            if vn > 0.0:
                v_ref = max(1.10, 0.96 * vn)
                vx -= (vn + v_ref) * nx
                vz -= (vn + v_ref) * nz
                tx, tz = -nz, nx
                vt = vx * tx + vz * tz
                vx += 0.14 * (1.20 - vt) * tx
                vz += 0.14 * (1.20 - vt) * tz
        spd = math.hypot(vx, vz)
        if spd > 2.35:
            sc = 2.35 / spd
            vx *= sc
            vz *= sc
        vel[i, 0], vel[i, 1] = vx, vz


def _laser_omega(elapsed: float, n_alive: int, l_dir: int, om0: float, acc: float) -> float:
    return l_dir * (om0 + acc * elapsed + (0.14 if n_alive == 2 else 0.0))


def _laser_beam_reach(t: float, t_laser_on: float, last_kill_t: float, won: bool, t_win: float) -> float:
    """Return normalized visual & lethal laser reach in [0, 1] (cleanly retracts briefly during 0.55s discharge!)."""
    if t < t_laser_on:
        return 0.0
    if won:
        return max(0.0, 1.0 - _smoothstep((t - t_win) / 0.22))
    # Initial extension
    ext = _smoothstep((t - t_laser_on) / 0.14)
    # Brief crisp capacitor recharge pulse right after each vaporization
    dt_k = t - last_kill_t
    if 0.0 <= dt_k < LASER_COOLDOWN_S:
        if dt_k < 0.14:
            rec = 1.0 - 0.85 * _smoothstep(dt_k / 0.14)
        elif dt_k < LASER_COOLDOWN_S - 0.22:
            rec = 0.15
        else:
            rec = 0.15 + 0.85 * _smoothstep((dt_k - (LASER_COOLDOWN_S - 0.22)) / 0.22)
        return ext * rec
    return ext


def run_act3_probe(
    st: Act12State,
    laser_dir: int,
    laser_omega0: float,
    laser_acc: float,
    laser_phase_off: float,
) -> Act3Result | None:
    """Fast Stage-2 probe of Act 3 (Final 5 vs continuous center-to-rim rotating laser)."""
    pos = st.pos_f5.copy()
    vel = st.vel_f5.copy()
    active_ids = list(st.final5_ids)
    tribe = st.tribe
    t_final5 = st.t_final5
    t_laser_on = t_final5 + 0.65

    laser_ang = 0.0
    laser_ang0 = 0.0
    laser_started = False
    last_kill_t = -99.0

    t_kills: list[float] = []
    kill_ids: list[int] = []
    kill_tribes: list[int] = []

    nm_in: dict[int, bool] = {i: False for i in active_ids}
    nm_min_clr: dict[int, float] = {i: 9.9 for i in active_ids}
    nm_min_t: dict[int, float] = {i: 0.0 for i in active_ids}
    nm_min_al: dict[int, int] = {i: 5 for i in active_ids}
    near_misses: list[tuple[float, int, float, int]] = []

    max_t = 34.0
    n_steps = int(round((max_t - t_final5) / DT_SIM))

    for step in range(n_steps):
        t = t_final5 + step * DT_SIM
        r_ring, dr_dt = _ring_radius_and_dr(t, True, st.r_at_final5, t_final5)

        n_al = len(active_ids)
        if n_al <= 1:
            break

        _step_act3_balls(pos, vel, active_ids, t, t_final5, r_ring, dr_dt)

        if t >= t_laser_on:
            if not laser_started:
                laser_ang = _wrap_pi(_pick_fair_laser_angle(pos, np.array(active_ids)) + laser_phase_off)
                laser_ang0 = laser_ang
                laser_started = True
            laser_ang += _laser_omega(t - t_laser_on, n_al, laser_dir, laser_omega0, laser_acc) * DT_SIM

            if (t - last_kill_t) < LASER_COOLDOWN_S:
                continue

            killed_i = -1
            for i in active_ids:
                d_b = _point_to_laser_dist(float(pos[i, 0]), float(pos[i, 1]), r_ring, laser_ang)
                clr = d_b - KILL_DIST
                if clr <= 0.0:
                    killed_i = i
                    break
                else:
                    if clr < 0.072:
                        if not nm_in[i] or clr < nm_min_clr[i]:
                            nm_in[i] = True
                            nm_min_clr[i] = clr
                            nm_min_t[i] = t
                            nm_min_al[i] = n_al
                    elif nm_in[i] and clr > 0.092:
                        if nm_min_clr[i] < 0.048:
                            near_misses.append((nm_min_t[i], i, nm_min_clr[i], nm_min_al[i]))
                        nm_in[i] = False
                        nm_min_clr[i] = 9.9

            if killed_i >= 0:
                active_ids.remove(killed_i)
                nm_in[killed_i] = False
                # Flush any close pass recorded on remaining finalists right before capacitor discharge!
                for rem_i in active_ids:
                    if nm_in[rem_i]:
                        if nm_min_clr[rem_i] < 0.048:
                            near_misses.append((nm_min_t[rem_i], rem_i, nm_min_clr[rem_i], nm_min_al[rem_i]))
                        nm_in[rem_i] = False
                        nm_min_clr[rem_i] = 9.9
                last_kill_t = t
                t_kills.append(t)
                kill_ids.append(killed_i)
                kill_tribes.append(int(tribe[killed_i]))

    if len(t_kills) != 4 or len(active_ids) != 1:
        return None

    gaps = [t_kills[k + 1] - t_kills[k] for k in range(3)]
    if min(gaps) < 1.05 or max(gaps) > 5.20:
        return None
    if t_kills[0] - t_laser_on < 0.55 or t_kills[0] - t_laser_on > 4.20:
        return None

    winner_id = active_ids[0]
    winner_tribe = int(tribe[winner_id])

    if nm_in[winner_id] and nm_min_clr[winner_id] < 0.050:
        near_misses.append((nm_min_t[winner_id], winner_id, nm_min_clr[winner_id], nm_min_al[winner_id]))

    t_f2 = t_kills[2]
    t_win_sim = t_kills[3]
    nm_pre_f2 = [(tm, bid, c) for (tm, bid, c, na) in near_misses if tm < t_f2 - 0.10 and c < 0.046]
    nm_f2_win = [
        (tm, bid, c)
        for (tm, bid, c, na) in near_misses
        if bid == winner_id and t_f2 + 0.10 <= tm <= t_win_sim - 0.05 and c < 0.048
    ]
    nm_climax = [
        (tm, bid, c)
        for (tm, bid, c, na) in near_misses
        if (t_win_sim - 2.20) <= tm <= (t_win_sim - 0.05) and c < 0.048
    ]

    if len(nm_pre_f2) < 2:
        return None

    if nm_f2_win:
        close_win = [x for x in nm_f2_win if (t_win_sim - x[0]) <= 1.80]
        anchor = min(close_win, key=lambda x: x[2]) if close_win else min(nm_f2_win, key=lambda x: x[2])
        has_winner_dodge = True
        t_slow_center = anchor[0]
        anchor_clr = anchor[2]
    elif nm_climax:
        anchor = min(nm_climax, key=lambda x: x[2])
        has_winner_dodge = False
        t_slow_center = anchor[0]
        anchor_clr = anchor[2]
    else:
        return None

    sim_t_arr, _ = _compute_slowmo_warp(t_win_sim, t_slow_center, half_sim_win=0.28)
    t_win_vid = _sim_to_vid_time(t_win_sim, sim_t_arr)

    if t_win_vid < 31.80 or t_win_vid > 33.90:
        return None

    score = 100.0
    score -= abs(st.n_at_12 - 35) * 1.4
    score -= abs(st.t_final5 - 21.8) * 6.0
    score += st.n_tribes_f5 * 5.0
    score -= abs(t_win_vid - 32.85) * 12.0
    ideal_gaps = [2.4, 2.5, 2.7]
    for g, ig in zip(gaps, ideal_gaps):
        score -= abs(g - ig) * 3.5
    best_pre_2 = sorted(nm_pre_f2, key=lambda x: x[2])[:2]
    score += (0.048 - best_pre_2[0][2]) * 260.0 + (0.048 - best_pre_2[1][2]) * 220.0
    if has_winner_dodge:
        score += 22.0
    score += (0.048 - anchor_clr) * 400.0
    dt_dodge_to_ko = t_win_sim - t_slow_center
    if 0.14 <= dt_dodge_to_ko <= 0.85:
        score += 24.0 - abs(dt_dodge_to_ko - 0.36) * 20.0

    return Act3Result(
        seed=st.seed,
        laser_dir=laser_dir,
        laser_omega0=laser_omega0,
        laser_acc=laser_acc,
        laser_phase_off=laser_phase_off,
        laser_ang0=laser_ang0,
        t_final5=t_final5,
        t_laser_on=t_laser_on,
        t_kills=t_kills,
        kill_ids=kill_ids,
        kill_tribes=kill_tribes,
        winner_id=winner_id,
        winner_tribe=winner_tribe,
        nm_pre_f2=nm_pre_f2,
        nm_f2_winner=nm_f2_win,
        t_slow_center_sim=t_slow_center,
        t_win_vid=t_win_vid,
        score=score,
    )


def hunt_best_seed(n_seeds: int = 200) -> tuple[Act12State, Act3Result]:
    """Monte Carlo Drama-Seed Hunter over 100-ball physics."""
    t0 = time.time()
    act12_hits: list[Act12State] = []
    for s in range(1001, 1001 + n_seeds):
        st = run_act12_probe(s)
        if st is not None:
            act12_hits.append(st)

    t1 = time.time()
    print(
        f"[survive_2d/sim] Stage-1 hunted {n_seeds} seeds in {t1 - t0:.1f}s -> "
        f"{len(act12_hits)} Act 1+2 finalists (100->~35->5 cleanly).",
        flush=True,
    )

    best_pair: tuple[Act12State, Act3Result] | None = None
    act3_valid = 0
    laser_grid = [
        (l_dir, om0, acc, ph)
        for l_dir in (1, -1)
        for om0 in (0.45, 0.56, 0.68, 0.82, 0.98, 1.15)
        for acc in (0.04, 0.07)
        for ph in (-0.35, 0.0, +0.35)
    ]
    for st in act12_hits:
        for l_dir, om0, acc, ph in laser_grid:
            res = run_act3_probe(st, l_dir, om0, acc, ph)
            if res is not None:
                act3_valid += 1
                if best_pair is None or res.score > best_pair[1].score:
                    best_pair = (st, res)

    t2 = time.time()
    print(
        f"[survive_2d/sim] Stage-2 probed {len(act12_hits) * len(laser_grid)} Act-3 arcs in {t2 - t1:.1f}s -> "
        f"{act3_valid} valid cinema drama arcs.",
        flush=True,
    )
    if best_pair is None:
        raise RuntimeError("No valid drama seed found — widen seed count or physics tolerances!")
    return best_pair


def generate_full_sim(st: Act12State, res: Act3Result, out_npz: Path) -> None:
    """Re-run winning seed at full precision, apply 0.30x slow-mo time-warp, synthesize VFX & save sim.npz."""
    seed = res.seed
    rng = np.random.default_rng(seed)
    vfx_rng = np.random.default_rng(seed + 888)
    pos, vel, tribe = _init_balls(rng)
    alive = np.ones(N_BALLS, dtype=bool)
    falling = np.zeros(N_BALLS, dtype=bool)
    ring_ang = rng.uniform(0.0, 2.0 * math.pi)

    # Pre-build exact 2,160-frame video_t -> sim_t mapping
    sim_t_frames, time_scale_frames = _compute_slowmo_warp(
        res.t_kills[3], res.t_slow_center_sim, half_sim_win=0.28
    )
    video_t_frames = np.arange(N_FRAMES, dtype=np.float32) / float(FPS)
    t_sim_max = float(sim_t_frames[-1]) + 0.05

    # Allocate 60fps output arrays
    out_pos = np.zeros((N_FRAMES, N_BALLS, 2), dtype=np.float32)
    out_alive = np.zeros((N_FRAMES, N_BALLS), dtype=np.uint8)
    out_falling = np.zeros((N_FRAMES, N_BALLS), dtype=np.uint8)
    out_glow = np.zeros((N_FRAMES, N_BALLS), dtype=np.float32)
    out_alive_cnt = np.zeros(N_FRAMES, dtype=np.int16)
    out_tribe_alive = np.zeros((N_FRAMES, N_TRIBES), dtype=np.int16)

    out_ring_rad = np.zeros(N_FRAMES, dtype=np.float32)
    out_ring_ang = np.zeros(N_FRAMES, dtype=np.float32)
    out_ring_flash = np.zeros(N_FRAMES, dtype=np.float32)
    out_shutter_close = np.zeros(N_FRAMES, dtype=np.float32)
    out_hub_rise = np.zeros(N_FRAMES, dtype=np.float32)
    out_hub_charge = np.zeros(N_FRAMES, dtype=np.float32)
    out_laser_active = np.zeros(N_FRAMES, dtype=np.float32)
    out_laser_ang = np.zeros(N_FRAMES, dtype=np.float32)
    out_laser_flash = np.zeros(N_FRAMES, dtype=np.float32)
    out_vic_halo = np.zeros(N_FRAMES, dtype=np.float32)

    # Event recorders (in sim time initially, converted cleanly to video time!)
    drop_events_sim: list[tuple[float, int, int, float, float, float]] = []
    kill_events_sim: list[tuple[float, int, int, float, float, float, int]] = []
    nm_events_sim: list[tuple[float, int, int, float, float, float, int]] = []

    act3_locked = False
    t_final5_sim = -1.0
    r_lock_start = R_START
    t_laser_on_sim = 999.0
    laser_started = False
    laser_ang = 0.0
    last_kill_t_sim = -99.0
    won = False
    t_win_sim = 999.0
    winner_id = res.winner_id
    act3_active_ids: list[int] = []

    # Near-miss tracker
    nm_in = np.zeros(N_BALLS, dtype=bool)
    nm_min_clr = np.full(N_BALLS, 9.9, dtype=np.float64)
    nm_min_t = np.zeros(N_BALLS, dtype=np.float64)
    nm_min_pos = np.zeros((N_BALLS, 2), dtype=np.float64)
    nm_min_al = np.zeros(N_BALLS, dtype=np.int32)
    ball_nm_flash = np.zeros(N_BALLS, dtype=np.float64)

    ring_flash_cur = 0.0
    laser_flash_cur = 0.0
    gate_unlocked_flag = False
    shrink_flash_flag = False

    # Step simulation forward, sampling frames whenever sim_t crosses sim_t_frames[next_fr]
    next_fr = 0
    total_steps = int(math.ceil(t_sim_max / DT_SIM)) + 4

    # Previous snapshot for crisp linear interpolation onto exact sub-frame sim_t_frames[fr]
    prev_pos = pos.copy()
    prev_ring_rad = R_START
    prev_ring_ang = ring_ang
    prev_laser_ang = 0.0

    for step in range(total_steps):
        t = step * DT_SIM

        # Sample any video frames whose sim_t falls in [t - DT_SIM, t]
        while next_fr < N_FRAMES and sim_t_frames[next_fr] <= t + 1e-9:
            alpha = 1.0 if step == 0 else max(0.0, min(1.0, (sim_t_frames[next_fr] - (t - DT_SIM)) / DT_SIM))
            p_interp = prev_pos * (1.0 - alpha) + pos * alpha
            r_interp = prev_ring_rad * (1.0 - alpha) + _ring_radius_and_dr(t, act3_locked, r_lock_start, t_final5_sim)[0] * alpha
            ra_interp = prev_ring_ang * (1.0 - alpha) + ring_ang * alpha
            la_interp = prev_laser_ang * (1.0 - alpha) + laser_ang * alpha

            out_pos[next_fr] = p_interp.astype(np.float32)
            out_alive[next_fr] = alive.astype(np.uint8)
            out_falling[next_fr] = falling.astype(np.uint8)
            out_alive_cnt[next_fr] = int(np.sum(alive))
            for tr_i in range(N_TRIBES):
                out_tribe_alive[next_fr, tr_i] = int(np.sum(alive & (tribe == tr_i)))

            # Per-marble ceramic luster glow
            g_arr = np.full(N_BALLS, 0.04, dtype=np.float32)
            al_m = alive
            if won:
                g_arr[winner_id] = 0.62
            elif act3_locked:
                g_arr[al_m] = 0.36 + 0.42 * ball_nm_flash[al_m].astype(np.float32)
            else:
                g_arr[al_m] = 0.19
            # Subtle dim fade as fallen marbles drop off bottom
            fal_m = falling
            if np.any(fal_m):
                z_drop = np.clip((p_interp[fal_m, 1] + 2.4) / 1.4, 0.0, 1.0)
                g_arr[fal_m] = (0.04 + 0.07 * z_drop).astype(np.float32)
            out_glow[next_fr] = g_arr

            out_ring_rad[next_fr] = float(r_interp)
            out_ring_ang[next_fr] = float(ra_interp)
            out_ring_flash[next_fr] = float(ring_flash_cur)

            # Shutter close state (1=closed, 0=open)
            if t < T_HOLD:
                sh_c = 1.0
            elif not act3_locked:
                sh_c = 1.0 - _smoothstep((t - T_HOLD) / 0.22)
            else:
                sh_c = _smoothstep((t - t_final5_sim) / 0.22)
            out_shutter_close[next_fr] = float(sh_c)

            # Central hub & laser beam state
            if act3_locked:
                hr = _smoothstep((t - t_final5_sim) / 0.48)
                l_act = _laser_beam_reach(t, t_laser_on_sim, last_kill_t_sim, won, t_win_sim)
                if won:
                    hc = max(0.0, 1.0 - _smoothstep((t - t_win_sim) / 0.40))
                    vh = _smoothstep((t - t_win_sim - 0.06) / 0.38)
                else:
                    hc = _smoothstep((t - t_final5_sim - 0.08) / 0.55)
                    vh = 0.0
            else:
                hr = hc = l_act = vh = 0.0

            out_hub_rise[next_fr] = float(hr)
            out_hub_charge[next_fr] = float(hc)
            out_laser_active[next_fr] = float(l_act)
            out_laser_ang[next_fr] = float(la_interp)
            out_laser_flash[next_fr] = float(laser_flash_cur)
            out_vic_halo[next_fr] = float(vh)
            next_fr += 1

        if next_fr >= N_FRAMES:
            break

        # Save previous state before advancing substep
        prev_pos[:] = pos
        prev_ring_rad, dr_dt = _ring_radius_and_dr(t, act3_locked, r_lock_start, t_final5_sim)
        prev_ring_ang = ring_ang
        prev_laser_ang = laser_ang

        # Decay flashes
        ring_flash_cur *= math.exp(-DT_SIM * 5.2)
        laser_flash_cur *= math.exp(-DT_SIM * 6.5)
        ball_nm_flash *= math.exp(-DT_SIM * 4.5)

        if not gate_unlocked_flag and t >= T_HOLD:
            gate_unlocked_flag = True
            ring_flash_cur = 1.0
        if not shrink_flash_flag and t >= T_SHRINK_START:
            shrink_flash_flag = True
            ring_flash_cur = 0.85

        r_ring, dr_dt = _ring_radius_and_dr(t, act3_locked, r_lock_start, t_final5_sim)
        omega = _ring_omega(t, act3_locked, t_final5_sim)
        ring_ang += omega * DT_SIM

        idx = np.flatnonzero(alive)
        n_al = len(idx)

        # Falling marbles keep plummeting cleanly off-frame
        f_idx = np.flatnonzero(falling)
        if len(f_idx) > 0:
            vel[f_idx, 1] -= 5.8 * DT_SIM
            pos[f_idx] += vel[f_idx] * DT_SIM
            gone = f_idx[pos[f_idx, 1] < -2.65]
            falling[gone] = False

        if won:
            # Post-victory graceful winner glide toward poised hero pedestal position (0.0, +0.26)
            target_x, target_z = 0.0, 0.24
            wx, wz = float(pos[winner_id, 0]), float(pos[winner_id, 1])
            wvx, wvz = float(vel[winner_id, 0]), float(vel[winner_id, 1])
            # Critically damped spring toward hero spot + gentle organic bobbing
            t_post = t - t_win_sim
            bob_z = 0.022 * math.sin(2.0 * math.pi * 0.65 * t_post)
            ax = 5.5 * (target_x - wx) - 4.2 * wvx
            az = 5.5 * (target_z + bob_z - wz) - 4.2 * wvz
            vel[winner_id, 0] += ax * DT_SIM
            vel[winner_id, 1] += az * DT_SIM
            pos[winner_id] += vel[winner_id] * DT_SIM
            continue

        if not act3_locked:
            u2 = max(0.0, min(1.0, (t - T_SHRINK_START) / (T_SHRINK_END - T_SHRINK_START))) if t >= T_SHRINK_START else 0.0
            g = 0.80 if t < T_HOLD else (1.02 + 1.18 * u2)
            vel[idx, 1] -= g * DT_SIM
            pos[idx] += vel[idx] * DT_SIM
            _step_ball_ball(pos, vel, idx, e_ball=0.92)
            _step_ring_and_gates(
                pos, vel, alive, falling, idx,
                r_ring, dr_dt, ring_ang, omega,
                gates_open=(t >= T_HOLD),
                act2=(t >= T_SHRINK_START),
                act3=False,
                t_sim=t,
                tribe=tribe,
                drop_events=drop_events_sim,
            )
            if int(np.sum(alive)) == 5:
                act3_locked = True
                t_final5_sim = t
                r_lock_start = r_ring
                t_laser_on_sim = t_final5_sim + 0.65
                ring_flash_cur = 1.25
                act3_active_ids = [int(k) for k in np.flatnonzero(alive)]
        else:
            # Act 3: Final 5 vs Rotating Crimson-Rose Laser Beam (100% bit-identical to Stage-2 probe!)
            _step_act3_balls(pos, vel, act3_active_ids, t, t_final5_sim, r_ring, dr_dt)

            if t >= t_laser_on_sim:
                if not laser_started:
                    laser_ang = _wrap_pi(_pick_fair_laser_angle(pos, np.array(act3_active_ids)) + res.laser_phase_off)
                    prev_laser_ang = laser_ang
                    laser_started = True
                    laser_flash_cur = 1.15
                om_l = _laser_omega(
                    t - t_laser_on_sim, len(act3_active_ids),
                    res.laser_dir, res.laser_omega0, res.laser_acc,
                )
                laser_ang += om_l * DT_SIM

                if (t - last_kill_t_sim) >= LASER_COOLDOWN_S:
                    killed_i = -1
                    for i in act3_active_ids:
                        d_b = _point_to_laser_dist(float(pos[i, 0]), float(pos[i, 1]), r_ring, laser_ang)
                        clr = d_b - KILL_DIST
                        if clr <= 0.0:
                            killed_i = i
                            break
                        else:
                            if clr < 0.072:
                                if not nm_in[i] or clr < nm_min_clr[i]:
                                    nm_in[i] = True
                                    nm_min_clr[i] = clr
                                    nm_min_t[i] = t
                                    nm_min_pos[i] = pos[i]
                                    nm_min_al[i] = len(act3_active_ids)
                                ball_nm_flash[i] = max(ball_nm_flash[i], max(0.0, 1.0 - clr / 0.072))
                            elif nm_in[i] and clr > 0.092:
                                if nm_min_clr[i] < 0.048:
                                    nm_events_sim.append((
                                        nm_min_t[i], int(i), int(tribe[i]),
                                        float(nm_min_pos[i, 0]), float(nm_min_pos[i, 1]),
                                        float(nm_min_clr[i]), int(nm_min_al[i]),
                                    ))
                                nm_in[i] = False
                                nm_min_clr[i] = 9.9

                    if killed_i >= 0:
                        act3_active_ids.remove(killed_i)
                        alive[killed_i] = False
                        nm_in[killed_i] = False
                        for rem_i in act3_active_ids:
                            if nm_in[rem_i]:
                                if nm_min_clr[rem_i] < 0.048:
                                    nm_events_sim.append((
                                        nm_min_t[rem_i], int(rem_i), int(tribe[rem_i]),
                                        float(nm_min_pos[rem_i, 0]), float(nm_min_pos[rem_i, 1]),
                                        float(nm_min_clr[rem_i]), int(nm_min_al[rem_i]),
                                    ))
                                nm_in[rem_i] = False
                                nm_min_clr[rem_i] = 9.9
                        last_kill_t_sim = t
                        rem = len(act3_active_ids)
                        kill_events_sim.append(
                            (t, int(killed_i), int(tribe[killed_i]), float(pos[killed_i, 0]), float(pos[killed_i, 1]), float(laser_ang), rem)
                        )
                        laser_flash_cur = 1.5
                        ring_flash_cur = 1.1
                        if rem == 1:
                            won = True
                            t_win_sim = t
                            winner_id = act3_active_ids[0]
                            if nm_in[winner_id] and nm_min_clr[winner_id] < 0.050:
                                nm_events_sim.append((
                                    nm_min_t[winner_id], winner_id, int(tribe[winner_id]),
                                    float(nm_min_pos[winner_id, 0]), float(nm_min_pos[winner_id, 1]),
                                    float(nm_min_clr[winner_id]), int(nm_min_al[winner_id]),
                                ))

    # -----------------------------------------------------------------------
    # Convert all event timestamps from sim_t -> exact video_t!
    # -----------------------------------------------------------------------
    def s2v(ts: float) -> float:
        return _sim_to_vid_time(ts, sim_t_frames)

    t_final5_vid = s2v(t_final5_sim)
    t_laser_on_vid = s2v(t_laser_on_sim)
    t_final2_vid = s2v(kill_events_sim[2][0])
    t_win_vid = s2v(t_win_sim)
    t_slowmo_peak_vid = s2v(res.t_slow_center_sim)
    t_slowmo_start_vid = s2v(res.t_slow_center_sim - 0.28)
    t_slowmo_end_vid = s2v(res.t_slow_center_sim + 0.28)
    t_breath_start_vid = max(t_slowmo_start_vid, t_win_vid - 0.120)  # Exact 120ms micro-breath!

    drop_t = np.array([s2v(e[0]) for e in drop_events_sim], dtype=np.float32)
    drop_ball = np.array([e[1] for e in drop_events_sim], dtype=np.int16)
    drop_tribe = np.array([e[2] for e in drop_events_sim], dtype=np.int8)
    drop_x = np.array([e[3] for e in drop_events_sim], dtype=np.float32)
    drop_z = np.array([e[4] for e in drop_events_sim], dtype=np.float32)
    drop_spd = np.array([e[5] for e in drop_events_sim], dtype=np.float32)

    kill_t = np.array([s2v(e[0]) for e in kill_events_sim], dtype=np.float32)
    kill_ball = np.array([e[1] for e in kill_events_sim], dtype=np.int16)
    kill_tribe = np.array([e[2] for e in kill_events_sim], dtype=np.int8)
    kill_x = np.array([e[3] for e in kill_events_sim], dtype=np.float32)
    kill_z = np.array([e[4] for e in kill_events_sim], dtype=np.float32)
    kill_ang = np.array([e[5] for e in kill_events_sim], dtype=np.float32)
    kill_rem = np.array([e[6] for e in kill_events_sim], dtype=np.int16)

    # Deduplicate/sort near-misses chronologically in video time
    nm_events_sim.sort(key=lambda e: e[0])
    nm_t = np.array([s2v(e[0]) for e in nm_events_sim], dtype=np.float32)
    nm_ball = np.array([e[1] for e in nm_events_sim], dtype=np.int16)
    nm_tribe = np.array([e[2] for e in nm_events_sim], dtype=np.int8)
    nm_x = np.array([e[3] for e in nm_events_sim], dtype=np.float32)
    nm_z = np.array([e[4] for e in nm_events_sim], dtype=np.float32)
    nm_clr = np.array([e[5] for e in nm_events_sim], dtype=np.float32)
    nm_alive = np.array([e[6] for e in nm_events_sim], dtype=np.int16)

    # -----------------------------------------------------------------------
    # Synthesize Shockwaves & Luminous Micro-Sparks (in Video Time!)
    # Palette indices: 0..4 = 5 jewel tribes, 5 = crimson laser, 6 = champagne gold, 7 = icy platinum
    # -----------------------------------------------------------------------
    sw_list: list[tuple[float, float, float, float, float, float, int]] = []
    sp_list: list[tuple[float, float, float, float, float, float, float, int]] = []

    # 1) Gate unlock pulse @ 1.50s
    sw_list.append((T_HOLD, 0.0, 0.0, 0.98, 1.18, 0.42, 7))
    # 2) Shrink start pulse @ 12.00s
    sw_list.append((T_SHRINK_START, 0.0, 0.0, 1.00, 1.16, 0.45, 7))
    # 3) Final 5 gate-lock + hub ignition shockwave
    sw_list.append((t_final5_vid, 0.0, 0.0, 0.70, 0.96, 0.50, 5))
    sw_list.append((t_laser_on_vid, 0.0, 0.0, 0.08, 0.76, 0.45, 5))

    # 4) Subtle platinum micro-sparks on select gate exits (clean, never cluttered!)
    for idx_d in range(0, len(drop_t), 3):
        dt_v = float(drop_t[idx_d])
        dx, dz = float(drop_x[idx_d]), float(drop_z[idx_d])
        tr = int(drop_tribe[idx_d])
        for _ in range(3):
            a = float(vfx_rng.uniform(0, 2 * math.pi))
            spd = float(vfx_rng.uniform(0.35, 0.95))
            sp_list.append((dt_v, dx, dz, math.cos(a) * spd, math.sin(a) * spd, 0.011, 0.34, tr))

    # 5) Laser near-miss subtle crystalline graze sparks!
    for k_nm in range(len(nm_t)):
        if nm_clr[k_nm] < 0.036:
            tn = float(nm_t[k_nm])
            nx, nz = float(nm_x[k_nm]), float(nm_z[k_nm])
            tr = int(nm_tribe[k_nm])
            sw_list.append((tn, nx, nz, 0.05, 0.22, 0.32, tr))
            for _ in range(8):
                a = float(vfx_rng.uniform(0, 2 * math.pi))
                spd = float(vfx_rng.uniform(0.45, 1.15))
                sp_list.append((tn, nx, nz, math.cos(a) * spd, math.sin(a) * spd, 0.010, 0.38, 5 if _ % 3 == 0 else tr))

    # 6) Explosive luminous micro-sparks + twin shockwaves on each of the 4 Final-5 Laser Eliminations!
    for k_kl in range(len(kill_t)):
        tk = float(kill_t[k_kl])
        kx, kz = float(kill_x[k_kl]), float(kill_z[k_kl])
        tr = int(kill_tribe[k_kl])
        is_final = (k_kl == 3)
        sw_list.append((tk, kx, kz, 0.05, 0.44 if is_final else 0.34, 0.55 if is_final else 0.44, tr))
        sw_list.append((tk + 0.02, kx, kz, 0.05, 0.62 if is_final else 0.46, 0.62 if is_final else 0.48, 5))

        n_sp = 36 if is_final else 26
        for j in range(n_sp):
            a = (2.0 * math.pi * j / n_sp) + float(vfx_rng.uniform(-0.14, 0.14))
            spd = float(vfx_rng.uniform(0.65, 2.25 if is_final else 1.85))
            sr = float(vfx_rng.uniform(0.010, 0.020))
            sl = float(vfx_rng.uniform(0.45, 0.95 if is_final else 0.72))
            col = 5 if (j % 3 == 0) else (6 if (is_final and j % 5 == 0) else tr)
            sp_list.append((tk, kx, kz, math.cos(a) * spd, math.sin(a) * spd, sr, sl, col))

    # 7) Celebratory Victory Crown Shockwave & Shimmer Sparks for the Lone Survivor!
    win_tr = int(tribe[winner_id])
    fr_win = min(N_FRAMES - 1, int(round(t_win_vid * FPS)))
    wx_0, wz_0 = float(out_pos[fr_win, winner_id, 0]), float(out_pos[fr_win, winner_id, 1])
    sw_list.append((t_win_vid + 0.06, wx_0, wz_0, 0.08, 0.88, 0.85, 6))
    sw_list.append((t_win_vid + 0.16, 0.0, 0.0, 0.12, 0.94, 0.95, win_tr))
    for j in range(32):
        t_s = t_win_vid + 0.08 + float(vfx_rng.uniform(0.0, 1.45))
        a = float(vfx_rng.uniform(0, 2 * math.pi))
        rad0 = float(vfx_rng.uniform(0.06, 0.42))
        spd = float(vfx_rng.uniform(0.35, 1.25))
        col = 6 if (j % 2 == 0) else win_tr
        sp_list.append((t_s, rad0 * math.cos(a), 0.24 + rad0 * math.sin(a), math.cos(a) * spd, math.sin(a) * spd + 0.35, 0.013, 0.85, col))

    sw_list.sort(key=lambda e: e[0])
    sp_list.sort(key=lambda e: e[0])

    # 6 Curated Hero Still Frame Indices covering all 3 Acts + Climax + Victory
    hero_stills = np.array(
        [
            int(round(0.65 * FPS)),                                   # 1) Opening hold: 100 jewel marbles locked
            int(round(6.20 * FPS)),                                   # 2) Act 1 Rapid Cull: marbles streaming out dual gates
            int(round(16.60 * FPS)),                                  # 3) Act 2 Shrinking Arena: compressed inside r~0.83
            int(round(min(t_laser_on_vid + 0.75, t_kills_vid := float(kill_t[0]) - 0.35) * FPS)),  # 4) Final 5 Laser Active
            int(round(t_slowmo_peak_vid * FPS)),                      # 5) 0.30x Slow-Mo Millimeter Laser Dodge!
            int(round(min(DUR - 0.8, t_win_vid + 1.15) * FPS)),       # 6) 1/100 Survived Victory Halo!
        ],
        dtype=np.int32,
    )
    hero_stills = np.clip(hero_stills, 0, N_FRAMES - 1)

    out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        str(out_npz),
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        n_frames=np.int32(N_FRAMES),
        n_balls=np.int32(N_BALLS),
        n_tribes=np.int32(N_TRIBES),
        tribe_names=np.array(TRIBE_NAMES),
        tribe_hex=np.array(TRIBE_HEX),
        tribe_rgb=TRIBE_RGB,
        r_start=np.float32(R_START),
        r_end=np.float32(R_END),
        ring_wall=np.float32(RING_WALL),
        gate_deg=np.float32(GATE_DEG),
        ball_r=np.float32(R_BALL),
        hub_r=np.float32(R_HUB),
        seed=np.int32(seed),
        laser_dir=np.int32(res.laser_dir),
        laser_omega0=np.float32(res.laser_omega0),
        laser_acc=np.float32(res.laser_acc),
        laser_phase_off=np.float32(res.laser_phase_off),
        winner_id=np.int32(winner_id),
        winner_tribe=np.int32(win_tr),
        final5_ids=np.array(st.final5_ids, dtype=np.int16),
        final5_tribes=np.array([int(tribe[k]) for k in st.final5_ids], dtype=np.int8),
        ball_tribe=tribe,
        # 60fps per-frame trajectories
        video_t=video_t_frames,
        sim_t=sim_t_frames.astype(np.float32),
        time_scale=time_scale_frames.astype(np.float32),
        ball_pos=out_pos,
        ball_alive=out_alive,
        ball_falling=out_falling,
        ball_glow=out_glow,
        alive_count=out_alive_cnt,
        tribe_alive=out_tribe_alive,
        ring_rad=out_ring_rad,
        ring_ang=out_ring_ang,
        ring_flash=out_ring_flash,
        shutter_close=out_shutter_close,
        hub_rise=out_hub_rise,
        hub_charge=out_hub_charge,
        laser_active=out_laser_active,
        laser_ang=out_laser_ang,
        laser_flash=out_laser_flash,
        victory_halo_alpha=out_vic_halo,
        # Milestones in video time
        t_hold=np.float32(T_HOLD),
        t_shrink_start=np.float32(T_SHRINK_START),
        t_final5=np.float32(t_final5_vid),
        t_laser_on=np.float32(t_laser_on_vid),
        t_final2=np.float32(t_final2_vid),
        t_slowmo_start=np.float32(t_slowmo_start_vid),
        t_slowmo_peak=np.float32(t_slowmo_peak_vid),
        t_slowmo_end=np.float32(t_slowmo_end_vid),
        t_breath_start=np.float32(t_breath_start_vid),
        t_win=np.float32(t_win_vid),
        # Event arrays (video time)
        drop_t=drop_t,
        drop_ball=drop_ball,
        drop_tribe=drop_tribe,
        drop_x=drop_x,
        drop_z=drop_z,
        drop_spd=drop_spd,
        kill_t=kill_t,
        kill_ball=kill_ball,
        kill_tribe=kill_tribe,
        kill_x=kill_x,
        kill_z=kill_z,
        kill_ang=kill_ang,
        kill_rem=kill_rem,
        nm_t=nm_t,
        nm_ball=nm_ball,
        nm_tribe=nm_tribe,
        nm_x=nm_x,
        nm_z=nm_z,
        nm_clr=nm_clr,
        nm_alive=nm_alive,
        # VFX arrays (video time)
        sw_t=np.array([e[0] for e in sw_list], dtype=np.float32),
        sw_x=np.array([e[1] for e in sw_list], dtype=np.float32),
        sw_z=np.array([e[2] for e in sw_list], dtype=np.float32),
        sw_r0=np.array([e[3] for e in sw_list], dtype=np.float32),
        sw_r1=np.array([e[4] for e in sw_list], dtype=np.float32),
        sw_life=np.array([e[5] for e in sw_list], dtype=np.float32),
        sw_col=np.array([e[6] for e in sw_list], dtype=np.int8),
        sp_t=np.array([e[0] for e in sp_list], dtype=np.float32),
        sp_x=np.array([e[1] for e in sp_list], dtype=np.float32),
        sp_z=np.array([e[2] for e in sp_list], dtype=np.float32),
        sp_vx=np.array([e[3] for e in sp_list], dtype=np.float32),
        sp_vz=np.array([e[4] for e in sp_list], dtype=np.float32),
        sp_r=np.array([e[5] for e in sp_list], dtype=np.float32),
        sp_life=np.array([e[6] for e in sp_list], dtype=np.float32),
        sp_col=np.array([e[7] for e in sp_list], dtype=np.int8),
        hero_stills=hero_stills,
    )

    print(
        f"\n[survive_2d/sim] SAVED {out_npz} ({out_npz.stat().st_size / 1e6:.2f} MB)\n"
        f"  Winner Seed    : {seed} (score={res.score:.1f}, dir={res.laser_dir:+d}, om0={res.laser_omega0:.2f}, acc={res.laser_acc:.2f}, ph={res.laser_phase_off:+.2f})\n"
        f"  Act 1 @ 12.0s  : {st.n_at_12} alive (drops={len(drop_t)})\n"
        f"  Act 2 Final 5  : t={t_final5_vid:.2f}s | Laser ON @ {t_laser_on_vid:.2f}s | {st.n_tribes_f5} tribes: "
        f"{[TRIBE_NAMES[int(tribe[k])] for k in st.final5_ids]}\n"
        f"  Laser Kills (v): {[round(float(x), 2) for x in kill_t]} "
        f"(FINAL 2 @ {t_final2_vid:.2f}s, KO @ {t_win_vid:.2f}s)\n"
        f"  Near-Misses    : {len(nm_t)} total | pre-F2={len(res.nm_pre_f2)} | F2-winner={len(res.nm_f2_winner)} | "
        f"min_clr={float(np.min(nm_clr))*1000:.1f}mm\n"
        f"  Slow-Mo 0.30x  : {t_slowmo_start_vid:.2f}s .. {t_slowmo_peak_vid:.2f}s .. {t_slowmo_end_vid:.2f}s | "
        f"120ms breath @ {t_breath_start_vid:.2f}s -> {t_win_vid:.2f}s\n"
        f"  Champion       : Ball #{winner_id} ({TRIBE_NAMES[win_tr]})\n"
        f"  Hero Stills    : {hero_stills.tolist()} (t={[round(f/FPS, 2) for f in hero_stills]})\n"
        f"  VFX Pools      : {len(sw_list)} shockwaves, {len(sp_list)} sparks\n",
        flush=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="100-ball dual-gate survival + rotating laser Final 5 sim.")
    parser.add_argument("out_npz", nargs="?", default="/home/lm1/88lab/survive_2d/sim.npz")
    parser.add_argument("--seeds", type=int, default=220, help="Number of Monte Carlo seeds to hunt.")
    ns = parser.parse_args()

    st, res = hunt_best_seed(n_seeds=ns.seeds)
    generate_full_sim(st, res, Path(ns.out_npz))


if __name__ == "__main__":
    main()
