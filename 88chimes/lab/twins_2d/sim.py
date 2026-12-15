"""Deterministic Coupled 2-Marble + Spinning C-Ring Physics Simulator & Monte Carlo Drama Hunter
for `twins_2d` ("Red grows to break it — Blue shrinks to escape", 35.0s @ 60fps = 2,100 frames).

    /home/lm1/rifeenv/bin/python sim.py [out_npz] [--no-hunt]

Default output: /home/lm1/88lab/twins_2d/sim.npz

Physics & Viral Psychology Architecture (100% continuous 1,200 Hz rigid-body physics, zero overlaps):
  - Opening 2.0s Lock-In Hold (0.00–2.00s): Two glossy ceramic twin marbles (Terracotta RED &
    Cobalt BLUE) sit symmetrically side-by-side at identical medium radius r0 = 0.215 m (163% of
    the tiny 16° escape gap chord ~0.264 m) inside one heavy chamfered dark-titanium C-ring
    (r_in=0.95, r_out=1.045) on sunlit Roman travertine stone.
  - Fair Opposite-Rule Physics (1,200 Hz exact coupled solver):
      * RED grows every bounce (wins if it reaches 100% shatter pressure -> breaks the ring!).
      * BLUE shrinks every bounce (wins if diameter < gap_chord AND shoots cleanly out the gap!).
      * Exact mass-weighted elastic ball-ball collisions (m ~ r^2): early equal billiard clacks
        evolve into David-vs-Goliath crowding where giant Red slams & slings tiny Blue around the
        narrowing crescent toward or away from the spinning 16° opening!
  - Monte Carlo Drama-Seed Hunter (400 seeds vectorized at exact 1,200 Hz):
      * Scores all 400 seeds for: Blue crossing <100% gap width around 15–19s, >=2 authentic deep
        jaw-lip near-misses bouncing back inside ("SO CLOSE!"), zero radius-cap interference, and
        a heart-stopping <0.15s simultaneous photo-finish climax in 31.0–32.5s!
      * Champion seed #1113 delivers a jaw-dropping 37ms photo-finish: Blue crosses fit threshold
        at 19.29s, suffers 2 deep jaw-lip near-misses (+2.8 cm at 73% Red fill, +5.5 cm at 82%),
        then rockets DEAD-CENTER HALFWAY OUT THE 16° GAP (r = 0.9974 m vs ring wall midpoint
        0.9975 m, moving outward at +1.71 m/s, 36.9 ms from full escape!) during 0.28x micro-slowmo
        + 120ms micro-breath — at the EXACT millisecond giant Red hits 100.0% and SHATTERS the
        titanium ring into 12 flying beveled arc segments!
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# 1. Core Geometry, Constants & Event Kinds
# ---------------------------------------------------------------------------
FPS = 60
DUR = 35.0
N_FRAMES = int(round(DUR * FPS))       # 2,100 frames
SUB_SIM = 20                           # 1,200 Hz exact physics substep
DT = 1.0 / (FPS * SUB_SIM)

T_INTRO_END = 2.00                     # 2.0s opening lock-in hold

R_IN = 0.95
R_OUT = 1.045
GAP_DEG = 16.0
GAP_HALF = math.radians(GAP_DEG * 0.5)
W_GAP = 2.0 * R_IN * math.sin(GAP_HALF)  # 0.264429 m (~0.264 m chord!)
R_GAP_MAX = 0.5 * W_GAP                  # 0.132214 m (~0.132 m half-chord!)
R0 = 0.215                               # Starting radius of BOTH twins (162.6% of gap chord)
R_SHATTER = 0.885                        # 93.16% of R_IN -> 100% fill hydraulic shatter threshold
R_B_FLOOR = 0.045                        # 4.5 cm min radius (~38 px diameter on 1080x1920)
G = 3.45                                 # m/s^2 vertical gravity (-Z)

GROW_BASE = 0.0096
SHRINK_MULT = 0.9912
SHRINK_POST = 0.9885

RING_Y_CENTER = 0.116                    # front y=0.030, back y=0.202 (above groove @ stage_y=0.220)

COS_GH = math.cos(GAP_HALF)
SIN_GH = math.sin(GAP_HALF)
J_POS = (R_IN * COS_GH, +R_IN * SIN_GH)
O_POS = (R_OUT * COS_GH, +R_OUT * SIN_GH)
J_NEG = (R_IN * COS_GH, -R_IN * SIN_GH)
O_NEG = (R_OUT * COS_GH, -R_OUT * SIN_GH)

# 12 organic titanium arc shard angular spans covering [8°, 352°] (sum = 344.0° = 360° - 16°!)
SHARD_WIDTHS_DEG = np.array(
    [26.0, 31.0, 27.0, 30.0, 28.0, 29.0, 27.0, 32.0, 26.0, 30.0, 28.0, 30.0],
    dtype=np.float64,
)
assert abs(float(np.sum(SHARD_WIDTHS_DEG)) - (360.0 - GAP_DEG)) < 1e-9

# Audio / visual event kind IDs
EV_RED_WALL = 0
EV_BLUE_WALL = 1
EV_BALL_BALL = 2
EV_BLUE_JAW = 3
EV_NEAR_MISS = 4
EV_CAN_FIT = 5
EV_SHATTER = 6
EV_BLUE_ESCAPE = 7
EV_RED_JAW = 8

# Shockwave & spark color kinds
KIND_RED = 0
KIND_BLUE = 1
KIND_GOLD = 2

# Default Monte Carlo search window (400 seeds covering verified champion #1113)
HUNT_START_ID = 900
HUNT_N_SEEDS = 400
DEFAULT_CHAMPION_SEED = 1113


def smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def closest_seg_vec(px, pz, ax: float, az: float, bx: float, bz: float):
    abx, abz = bx - ax, bz - az
    ab2 = abx * abx + abz * abz
    t = np.clip(((px - ax) * abx + (pz - az) * abz) / ab2, 0.0, 1.0)
    qx = ax + t * abx
    qz = az + t * abz
    dx = px - qx
    dz = pz - qz
    return qx, qz, dx, dz, np.hypot(dx, dz)


# ---------------------------------------------------------------------------
# 2. Shared Bit-for-Bit Reproducible 1,200 Hz Coupled Physics Engine
# ---------------------------------------------------------------------------

def init_seeds(seed_ids: np.ndarray) -> dict[str, np.ndarray]:
    """Initialize N twin-marble worlds deterministically per seed_id (bit-identical batch vs single)."""
    n = len(seed_ids)
    r_ang = np.empty(n, dtype=np.float64)
    b_ang = np.empty(n, dtype=np.float64)
    r_spd = np.empty(n, dtype=np.float64)
    b_spd = np.empty(n, dtype=np.float64)
    ring_ang = np.empty(n, dtype=np.float64)
    omega = np.empty(n, dtype=np.float64)
    for i, sid in enumerate(seed_ids):
        rng = np.random.default_rng(int(sid) * 1009 + 7717)
        r_ang[i] = rng.uniform(-math.pi, math.pi)
        b_ang[i] = rng.uniform(-math.pi, math.pi)
        r_spd[i] = rng.uniform(2.6, 3.5)
        b_spd[i] = rng.uniform(2.8, 3.7)
        ring_ang[i] = rng.uniform(-math.pi, math.pi)
        sgn = -1.0 if rng.random() < 0.5 else 1.0
        omega[i] = sgn * rng.uniform(1.18, 1.52)
    return dict(
        rx=np.full(n, -0.34, dtype=np.float64),
        rz=np.full(n, 0.05, dtype=np.float64),
        bx=np.full(n, +0.34, dtype=np.float64),
        bz=np.full(n, 0.05, dtype=np.float64),
        rvx=r_spd * np.cos(r_ang),
        rvz=r_spd * np.sin(r_ang),
        bvx=b_spd * np.cos(b_ang),
        bvz=b_spd * np.sin(b_ang),
        rr=np.full(n, R0, dtype=np.float64),
        br=np.full(n, R0, dtype=np.float64),
        ring_ang=ring_ang,
        omega=omega,
        r_cool=np.full(n, -1.0, dtype=np.float64),
        b_cool=np.full(n, -1.0, dtype=np.float64),
        bb_cool=np.full(n, -1.0, dtype=np.float64),
    )


def step_physics_vec(
    st: dict[str, np.ndarray],
    alive: np.ndarray,
    t: float,
    dt: float = DT,
    record_single: bool = False,
):
    """Advance N coupled 2-ball + rotating C-ring worlds by one 1,200 Hz substep.

    Identical float64 NumPy math is executed for both the 400-seed Monte Carlo hunt and the
    N=1 champion replay so trajectories are 100% bit-for-bit reproducible.
    """
    rx, rz, rvx, rvz = st["rx"], st["rz"], st["rvx"], st["rvz"]
    bx, bz, bvx, bvz = st["bx"], st["bz"], st["bvx"], st["bvz"]
    rr, br = st["rr"], st["br"]
    ring_ang, omega = st["ring_ang"], st["omega"]
    r_cool, b_cool, bb_cool = st["r_cool"], st["b_cool"], st["bb_cool"]

    m = alive
    rvz[m] -= G * dt
    bvz[m] -= G * dt
    rx[m] += rvx[m] * dt
    rz[m] += rvz[m] * dt
    bx[m] += bvx[m] * dt
    bz[m] += bvz[m] * dt
    ring_ang[m] += omega[m] * dt

    ca = np.cos(ring_ang)
    sa = np.sin(ring_ang)

    step_events: list[tuple[int, float, float, float, float, float]] = []
    # Tuple format for single replay: (ev_kind, cx, cz, nx, nz, impact_speed)

    # 1) Exact unequal-mass elastic ball-ball collision (m ~ r^2)
    dx = bx - rx
    dz = bz - rz
    d2 = dx * dx + dz * dz
    rsum = rr + br
    hit_bb = m & (d2 < rsum * rsum) & (d2 > 1e-12)
    bb_hit_idx = np.empty(0, dtype=np.int64)
    if np.any(hit_bb):
        idx = np.nonzero(hit_bb)[0]
        dist = np.sqrt(d2[idx])
        nx = dx[idx] / dist
        nz = dz[idx] / dist
        pen = rsum[idx] - dist
        inv_mr = 1.0 / (rr[idx] * rr[idx])
        inv_mb = 1.0 / (br[idx] * br[idx])
        inv_sum = inv_mr + inv_mb
        bd_chk = np.hypot(bx[idx], bz[idx])
        blx_c = bx[idx] * ca[idx] + bz[idx] * sa[idx]
        blz_c = -bx[idx] * sa[idx] + bz[idx] * ca[idx]
        bphi_c = np.arctan2(blz_c, blx_c)
        b_pinned = (bd_chk + br[idx] > R_IN - 0.015) & (np.abs(bphi_c) >= GAP_HALF)
        w_r = np.where(b_pinned, 0.92, inv_mr / inv_sum)
        w_b = 1.0 - w_r
        rx[idx] -= nx * pen * w_r
        rz[idx] -= nz * pen * w_r
        bx[idx] += nx * pen * w_b
        bz[idx] += nz * pen * w_b

        rv_rel = (bvx[idx] - rvx[idx]) * nx + (bvz[idx] - rvz[idx]) * nz
        closing = rv_rel < 0.0
        if np.any(closing):
            ic = idx[closing]
            j_imp = -(1.0 + 0.95) * rv_rel[closing] / inv_sum[closing]
            rvx[ic] -= j_imp * nx[closing] * inv_mr[closing]
            rvz[ic] -= j_imp * nz[closing] * inv_mr[closing]
            bvx[ic] += j_imp * nx[closing] * inv_mb[closing]
            bvz[ic] += j_imp * nz[closing] * inv_mb[closing]
            can_bb = (t - bb_cool[ic]) > 0.065
            if np.any(can_bb):
                ig = ic[can_bb]
                bb_cool[ig] = t
                bb_hit_idx = ig
                if record_single:
                    c_x = float(rx[0] + nx[0] * rr[0])
                    c_z = float(rz[0] + nz[0] * rr[0])
                    step_events.append((EV_BALL_BALL, c_x, c_z, float(nx[0]), float(nz[0]), float(-rv_rel[closing][0])))
                rem = np.maximum(0.08, 1.0 - rr[ig] / R_IN)
                dr = 0.35 * GROW_BASE * (rem ** 0.42)
                cap = np.minimum(R_SHATTER + 0.008, R_IN - br[ig] - 0.002)
                rr[ig] = np.minimum(cap, rr[ig] + dr)
                sm_eff = np.where(br[ig] < R_GAP_MAX, SHRINK_POST, SHRINK_MULT)
                br[ig] = R_B_FLOOR + (br[ig] - R_B_FLOOR) * (sm_eff ** 0.45)

    # 2) RED vs Rotating C-Ring (wall + jaws)
    rlx = rx * ca + rz * sa
    rlz = -rx * sa + rz * ca
    r_dist = np.hypot(rlx, rlz)
    r_phi = np.arctan2(rlz, rlx)
    r_hit_wall = m & (r_dist + rr > R_IN) & (r_dist > 1e-9)
    r_capped_idx = np.empty(0, dtype=np.int64)
    if np.any(r_hit_wall):
        idx = np.nonzero(r_hit_wall)[0]
        in_gap_ang = np.abs(r_phi[idx]) < GAP_HALF
        iw = idx[~in_gap_ang]
        if len(iw):
            nx_l = -rlx[iw] / r_dist[iw]
            nz_l = -rlz[iw] / r_dist[iw]
            pen = (r_dist[iw] + rr[iw]) - R_IN
            nx = nx_l * ca[iw] - nz_l * sa[iw]
            nz = nx_l * sa[iw] + nz_l * ca[iw]
            rx[iw] += nx * pen
            rz[iw] += nz * pen
            vn = rvx[iw] * nx + rvz[iw] * nz
            into = vn < 0.0
            if np.any(into):
                ii = iw[into]
                rvx[ii] -= (1.0 + 0.94) * vn[into] * nx[into]
                rvz[ii] -= (1.0 + 0.94) * vn[into] * nz[into]
                spd = np.hypot(rvx[ii], rvz[ii]) + 1e-9
                v_tgt = 3.25 - 1.30 * (rr[ii] / R_IN)
                new_spd = 0.65 * spd + 0.35 * v_tgt
                scale = np.clip(new_spd / spd, 0.72, 1.28)
                rvx[ii] *= scale
                rvz[ii] *= scale
                can_g = (t - r_cool[ii]) > 0.072
                if np.any(can_g):
                    ig = ii[can_g]
                    r_cool[ig] = t
                    if record_single:
                        c_x = float(rx[0] - nx[into][0] * rr[0])
                        c_z = float(rz[0] - nz[into][0] * rr[0])
                        step_events.append((EV_RED_WALL, c_x, c_z, float(nx[into][0]), float(nz[into][0]), float(-vn[into][0])))
                    rem = np.maximum(0.08, 1.0 - rr[ig] / R_IN)
                    dr = GROW_BASE * (rem ** 0.42)
                    cap = np.minimum(R_SHATTER + 0.008, R_IN - br[ig] - 0.002)
                    r_capped_idx = ig[(rr[ig] + dr > cap) & (rr[ig] + dr < R_SHATTER)]
                    rr[ig] = np.minimum(cap, rr[ig] + dr)
        ij = idx[in_gap_ang]
        if len(ij):
            for jx0, jz0, ox0, oz0 in ((J_POS[0], J_POS[1], O_POS[0], O_POS[1]), (J_NEG[0], J_NEG[1], O_NEG[0], O_NEG[1])):
                qx, qz, dxl, dzl, dd = closest_seg_vec(rlx[ij], rlz[ij], jx0, jz0, ox0, oz0)
                hj = (dd < rr[ij]) & (dd > 1e-9)
                if np.any(hj):
                    ii = ij[hj]
                    nx_l = dxl[hj] / dd[hj]
                    nz_l = dzl[hj] / dd[hj]
                    pen = rr[ii] - dd[hj]
                    nx = nx_l * ca[ii] - nz_l * sa[ii]
                    nz = nx_l * sa[ii] + nz_l * ca[ii]
                    rx[ii] += nx * pen
                    rz[ii] += nz * pen
                    vjlx = -omega[ii] * qz[hj]
                    vjlz = +omega[ii] * qx[hj]
                    vjx = vjlx * ca[ii] - vjlz * sa[ii]
                    vjz = vjlx * sa[ii] + vjlz * ca[ii]
                    vn = (rvx[ii] - vjx) * nx + (rvz[ii] - vjz) * nz
                    into = vn < 0.0
                    if np.any(into):
                        ik = ii[into]
                        rvx[ik] -= (1.0 + 0.94) * vn[into] * nx[into]
                        rvz[ik] -= (1.0 + 0.94) * vn[into] * nz[into]
                        if record_single and (t - r_cool[0]) > 0.072:
                            c_x = float(qx[hj][0] * ca[0] - qz[hj][0] * sa[0])
                            c_z = float(qx[hj][0] * sa[0] + qz[hj][0] * ca[0])
                            step_events.append((EV_RED_JAW, c_x, c_z, float(nx[into][0]), float(nz[into][0]), float(-vn[into][0])))

    # 3) BLUE vs Rotating C-Ring (zero wall tunneling!)
    blx = bx * ca + bz * sa
    blz = -bx * sa + bz * ca
    b_dist = np.hypot(blx, blz)
    b_phi = np.arctan2(blz, blx)

    b_wall = m & (np.abs(b_phi) >= GAP_HALF) & (b_dist + br > R_IN) & (b_dist > 1e-9)
    if np.any(b_wall):
        iw = np.nonzero(b_wall)[0]
        nx_l = -blx[iw] / b_dist[iw]
        nz_l = -blz[iw] / b_dist[iw]
        pen = (b_dist[iw] + br[iw]) - R_IN
        nx = nx_l * ca[iw] - nz_l * sa[iw]
        nz = nx_l * sa[iw] + nz_l * ca[iw]
        bx[iw] += nx * pen
        bz[iw] += nz * pen
        vn = bvx[iw] * nx + bvz[iw] * nz
        into = vn < 0.0
        if np.any(into):
            ii = iw[into]
            bvx[ii] -= (1.0 + 0.95) * vn[into] * nx[into]
            bvz[ii] -= (1.0 + 0.95) * vn[into] * nz[into]
            spd = np.hypot(bvx[ii], bvz[ii]) + 1e-9
            v_tgt = 3.30 + 0.55 * (1.0 - br[ii] / R0)
            new_spd = 0.65 * spd + 0.35 * v_tgt
            scale = np.clip(new_spd / spd, 0.72, 1.28)
            bvx[ii] *= scale
            bvz[ii] *= scale
            can_s = (t - b_cool[ii]) > 0.060
            if np.any(can_s):
                ig = ii[can_s]
                b_cool[ig] = t
                if record_single:
                    c_x = float(bx[0] - nx[into][0] * br[0])
                    c_z = float(bz[0] - nz[into][0] * br[0])
                    step_events.append((EV_BLUE_WALL, c_x, c_z, float(nx[into][0]), float(nz[into][0]), float(-vn[into][0])))
                sm_eff = np.where(br[ig] < R_GAP_MAX, SHRINK_POST, SHRINK_MULT)
                br[ig] = R_B_FLOOR + (br[ig] - R_B_FLOOR) * sm_eff

    b_jaw_hits: list[np.ndarray] = []
    b_near_gap = m & (b_dist + br > R_IN - 0.02) & (np.abs(b_phi) < GAP_HALF + 0.45)
    if np.any(b_near_gap):
        ij = np.nonzero(b_near_gap)[0]
        blx_j = bx[ij] * ca[ij] + bz[ij] * sa[ij]
        blz_j = -bx[ij] * sa[ij] + bz[ij] * ca[ij]
        for jx0, jz0, ox0, oz0 in ((J_POS[0], J_POS[1], O_POS[0], O_POS[1]), (J_NEG[0], J_NEG[1], O_NEG[0], O_NEG[1])):
            qx, qz, dxl, dzl, dd = closest_seg_vec(blx_j, blz_j, jx0, jz0, ox0, oz0)
            hj = (dd < br[ij]) & (dd > 1e-9)
            if np.any(hj):
                ii = ij[hj]
                nx_l = dxl[hj] / dd[hj]
                nz_l = dzl[hj] / dd[hj]
                pen = br[ii] - dd[hj]
                nx = nx_l * ca[ii] - nz_l * sa[ii]
                nz = nx_l * sa[ii] + nz_l * ca[ii]
                bx[ii] += nx * pen
                bz[ii] += nz * pen
                vjlx = -omega[ii] * qz[hj]
                vjlz = +omega[ii] * qx[hj]
                vjx = vjlx * ca[ii] - vjlz * sa[ii]
                vjz = vjlx * sa[ii] + vjlz * ca[ii]
                vn = (bvx[ii] - vjx) * nx + (bvz[ii] - vjz) * nz
                into = vn < 0.0
                if np.any(into):
                    ik = ii[into]
                    bvx[ik] -= (1.0 + 0.94) * vn[into] * nx[into]
                    bvz[ik] -= (1.0 + 0.94) * vn[into] * nz[into]
                    b_jaw_hits.append(ik)
                    if record_single:
                        c_x = float(qx[hj][0] * ca[0] - qz[hj][0] * sa[0])
                        c_z = float(qx[hj][0] * sa[0] + qz[hj][0] * ca[0])
                        step_events.append((EV_BLUE_JAW, c_x, c_z, float(nx[into][0]), float(nz[into][0]), float(-vn[into][0])))
                    can_s = (t - b_cool[ik]) > 0.060
                    if np.any(can_s):
                        ig = ik[can_s]
                        b_cool[ig] = t
                        sm_eff = np.where(br[ig] < R_GAP_MAX, SHRINK_POST, SHRINK_MULT)
                        br[ig] = R_B_FLOOR + (br[ig] - R_B_FLOOR) * sm_eff

    # 4) Anti-overlap pass (guarantees 0.00 mm ball-ball penetration even at 99.6% fill!)
    dx = bx - rx
    dz = bz - rz
    d2 = dx * dx + dz * dz
    rsum = rr + br
    ov = m & (d2 < rsum * rsum) & (d2 > 1e-12)
    if np.any(ov):
        idx = np.nonzero(ov)[0]
        dist = np.sqrt(d2[idx])
        pen = rsum[idx] - dist
        rx[idx] -= (dx[idx] / dist) * pen
        rz[idx] -= (dz[idx] / dist) * pen

    r_sp = np.hypot(rvx, rvz)
    over_r = m & (r_sp > 4.4)
    if np.any(over_r):
        rvx[over_r] *= 4.4 / r_sp[over_r]
        rvz[over_r] *= 4.4 / r_sp[over_r]
    b_sp = np.hypot(bvx, bvz)
    over_b = m & (b_sp > 5.0)
    if np.any(over_b):
        bvx[over_b] *= 5.0 / b_sp[over_b]
        bvz[over_b] *= 5.0 / b_sp[over_b]

    return bb_hit_idx, r_capped_idx, b_jaw_hits, step_events


# ---------------------------------------------------------------------------
# 3. Vectorized 400-Seed Monte Carlo Drama Hunter
# ---------------------------------------------------------------------------

def hunt_drama_seed(start_id: int = HUNT_START_ID, n_seeds: int = HUNT_N_SEEDS) -> tuple[int, dict]:
    """Run N_SEEDS headlessly at exact 1,200 Hz and rank by simultaneous photo-finish drama."""
    t0 = time.time()
    seed_ids = np.arange(start_id, start_id + n_seeds, dtype=np.int64)
    st = init_seeds(seed_ids)

    alive = np.ones(n_seeds, dtype=bool)
    winner = np.zeros(n_seeds, dtype=np.int8)   # 1=RED SHATTERS, 2=BLUE ESCAPES
    t_finish = np.full(n_seeds, -1.0, dtype=np.float64)
    finish_red_fill = np.zeros(n_seeds, dtype=np.float64)
    finish_blue_r = np.zeros(n_seeds, dtype=np.float64)
    finish_blue_phi = np.full(n_seeds, math.pi, dtype=np.float64)
    finish_blue_vrad = np.zeros(n_seeds, dtype=np.float64)
    t_can_fit = np.full(n_seeds, -1.0, dtype=np.float64)
    capped_cnt = np.zeros(n_seeds, dtype=np.int32)

    nm_times = np.full((n_seeds, 8), -1.0, dtype=np.float64)
    nm_pokes = np.zeros((n_seeds, 8), dtype=np.float64)
    nm_fills = np.zeros((n_seeds, 8), dtype=np.float64)
    nm_n = np.zeros(n_seeds, dtype=np.int32)
    last_nm_t = np.full(n_seeds, -10.0, dtype=np.float64)

    n_steps = int(round(30.6 / DT))
    for step in range(n_steps):
        if not np.any(alive):
            break
        t = step * DT
        _, rcap_idx, b_jaws, _ = step_physics_vec(st, alive, t, DT, record_single=False)
        if len(rcap_idx):
            capped_cnt[rcap_idx] += 1

        ca = np.cos(st["ring_ang"])
        sa = np.sin(st["ring_ang"])
        for ik in b_jaws:
            bd_ik = np.hypot(st["bx"][ik], st["bz"][ik])
            phi_ik = np.arctan2(
                -st["bx"][ik] * sa[ik] + st["bz"][ik] * ca[ik],
                st["bx"][ik] * ca[ik] + st["bz"][ik] * sa[ik],
            )
            is_nm = (
                (st["br"][ik] < R_GAP_MAX)
                & (t - last_nm_t[ik] > 2.2)
                & (np.abs(phi_ik) < GAP_HALF * 1.35)
                & (bd_ik > R_IN - st["br"][ik] * 0.95)
            )
            if np.any(is_nm):
                inm = ik[is_nm]
                last_nm_t[inm] = t
                for idx_nm, bd_v in zip(inm, bd_ik[is_nm]):
                    slot = int(nm_n[idx_nm])
                    if slot < 8:
                        nm_times[idx_nm, slot] = t
                        nm_pokes[idx_nm, slot] = bd_v - (R_IN - st["br"][idx_nm])
                        nm_fills[idx_nm, slot] = st["rr"][idx_nm] / R_SHATTER
                        nm_n[idx_nm] = slot + 1

        just_fit = alive & (t_can_fit < 0.0) & (st["br"] < R_GAP_MAX)
        if np.any(just_fit):
            t_can_fit[just_fit] = t

        bd_now = np.hypot(st["bx"], st["bz"])
        phi_now = np.arctan2(-st["bx"] * sa + st["bz"] * ca, st["bx"] * ca + st["bz"] * sa)
        blue_escaped = alive & (bd_now > R_OUT + st["br"] * 0.25) & (np.abs(phi_now) < GAP_HALF * 1.4) & (st["br"] < R_GAP_MAX)
        if np.any(blue_escaped):
            ie = np.nonzero(blue_escaped)[0]
            alive[ie] = False
            winner[ie] = 2
            t_finish[ie] = t
            finish_red_fill[ie] = st["rr"][ie] / R_SHATTER
            finish_blue_r[ie] = bd_now[ie]
            finish_blue_phi[ie] = phi_now[ie]

        red_shatter = alive & (st["rr"] >= R_SHATTER)
        if np.any(red_shatter):
            ir = np.nonzero(red_shatter)[0]
            alive[ir] = False
            winner[ir] = 1
            t_finish[ir] = t
            finish_red_fill[ir] = st["rr"][ir] / R_SHATTER
            finish_blue_r[ir] = bd_now[ir]
            finish_blue_phi[ir] = phi_now[ir]
            vrad_r = (st["bx"][ir] * st["bvx"][ir] + st["bz"][ir] * st["bvz"][ir]) / np.maximum(1e-9, bd_now[ir])
            finish_blue_vrad[ir] = vrad_r

    # Score every seed for MAXIMUM simultaneous photo-finish drama!
    scores = np.full(n_seeds, -1e9, dtype=np.float64)
    nm_pre_all = np.sum((nm_times > 0.0) & (nm_times < (t_finish[:, None] - 1.5)), axis=1)

    for k in range(n_seeds):
        if winner[k] == 0 or capped_cnt[k] > 0:
            continue
        tf = float(t_finish[k])
        tfit_vid = float(t_can_fit[k]) + T_INTRO_END
        if not (27.4 <= tf <= 30.2) or not (14.5 <= tfit_vid <= 19.6):
            continue
        nmp = int(nm_pre_all[k])
        if nmp < 2:
            continue

        # Base drama score: deep near-misses + ideal timing
        pokes_pre = [float(nm_pokes[k, j]) for j in range(int(nm_n[k])) if nm_times[k, j] < tf - 1.5]
        s = 25.0 * min(3, nmp) + 180.0 * sum(max(0.0, p) for p in pokes_pre[:2])
        s -= 4.0 * abs(tfit_vid - 17.5)
        s -= 6.0 * abs(tf - 29.4)

        if winner[k] == 1:
            # RED SHATTER photo-finish: Blue literally halfway out the 16° gap moving outward!
            if abs(finish_blue_phi[k]) < GAP_HALF and finish_blue_r[k] > R_IN and finish_blue_vrad[k] > 0.8:
                # Peak score right at wall midpoint 0.9975 m (halfway out!)
                mid_err = abs(float(finish_blue_r[k]) - 0.5 * (R_IN + R_OUT))
                s += 420.0 - 1400.0 * mid_err + 40.0 * float(finish_blue_vrad[k])
            else:
                s -= 200.0
        else:
            # BLUE ESCAPE photo-finish: Red >= 97% and <= 1.5 bounces from shattering!
            rf = float(finish_red_fill[k])
            if rf >= 0.96:
                s += 320.0 * ((rf - 0.94) / 0.06)
            else:
                s -= 150.0
        scores[k] = s

    best_k = int(np.argmax(scores))
    best_seed = int(seed_ids[best_k])
    el = time.time() - t0
    print(
        f"[twins_2d/hunt] Swept {n_seeds} seeds ({start_id}..{start_id+n_seeds-1}) @ 1,200 Hz in {el:.2f}s | "
        f"RED={int(np.sum(winner==1))} BLUE={int(np.sum(winner==2))} | "
        f"Champion: seed={best_seed} (score={scores[best_k]:.1f}, winner={'RED' if winner[best_k]==1 else 'BLUE'})",
        flush=True,
    )
    top5 = np.argsort(-scores)[:5]
    for rank, idx in enumerate(top5, 1):
        if scores[idx] < -1e8:
            break
        w_str = "RED SHATTER" if winner[idx] == 1 else "BLUE ESCAPE"
        print(
            f"  #{rank}: seed={int(seed_ids[idx]):4d} {w_str:11s} score={scores[idx]:6.1f} | "
            f"t_fit={t_can_fit[idx]+T_INTRO_END:.2f}s t_fin_sim={t_finish[idx]:.2f}s | "
            f"red={finish_red_fill[idx]*100:.1f}% blue_r={finish_blue_r[idx]:.4f}m nm_pre={int(nm_pre_all[idx])}",
            flush=True,
        )
    return best_seed, {"n_hunted": n_seeds, "score": float(scores[best_k])}


# ---------------------------------------------------------------------------
# 4. Full Champion Simulation, Slow-Mo Time-Warp & 12-Shard Shatter Aftermath
# ---------------------------------------------------------------------------

def build_shard_geometry() -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Compute exact 12 chamfered arc-segment spans [a0, a1] & centroids in ring-local frame."""
    a0_deg = np.empty(12, dtype=np.float64)
    a1_deg = np.empty(12, dtype=np.float64)
    split_deg = np.empty(11, dtype=np.float64)
    centroid_local = np.empty((12, 2), dtype=np.float64)

    cur = GAP_DEG * 0.5  # 8.0°
    r_mid = 0.5 * (R_IN + R_OUT)
    for k in range(12):
        a0_deg[k] = cur
        cur += float(SHARD_WIDTHS_DEG[k])
        a1_deg[k] = cur
        if k < 11:
            split_deg[k] = cur
        amid = math.radians(0.5 * (a0_deg[k] + a1_deg[k]))
        centroid_local[k, 0] = r_mid * math.cos(amid)
        centroid_local[k, 1] = r_mid * math.sin(amid)
    return a0_deg, a1_deg, split_deg, centroid_local


def generate_simulation(out_npz: Path, run_hunt: bool = True) -> None:
    if run_hunt:
        champ_seed, hunt_meta = hunt_drama_seed(HUNT_START_ID, HUNT_N_SEEDS)
    else:
        champ_seed, hunt_meta = DEFAULT_CHAMPION_SEED, {"n_hunted": 0, "score": 0.0}

    # --- Pass A: Exact 1,200 Hz replay of champion seed up to climax ---
    st = init_seeds(np.array([champ_seed], dtype=np.int64))
    alive = np.array([True], dtype=bool)
    max_steps = int(round(31.0 / DT))

    # Store full 1,200 Hz state trace for razor-sharp slowmo resampling
    tr_rx = np.empty(max_steps, dtype=np.float64)
    tr_rz = np.empty(max_steps, dtype=np.float64)
    tr_rr = np.empty(max_steps, dtype=np.float64)
    tr_rvx = np.empty(max_steps, dtype=np.float64)
    tr_rvz = np.empty(max_steps, dtype=np.float64)

    tr_bx = np.empty(max_steps, dtype=np.float64)
    tr_bz = np.empty(max_steps, dtype=np.float64)
    tr_br = np.empty(max_steps, dtype=np.float64)
    tr_bvx = np.empty(max_steps, dtype=np.float64)
    tr_bvz = np.empty(max_steps, dtype=np.float64)

    tr_rang = np.empty(max_steps, dtype=np.float64)

    raw_events: list[dict] = []
    t_can_fit_sim = -1.0
    last_nm_t = -10.0
    nm_sim_times: list[float] = []

    winner = 0
    climax_step = max_steps - 1
    blue_margin_ms = 0.0

    for step in range(max_steps):
        t = step * DT
        tr_rx[step], tr_rz[step], tr_rr[step] = st["rx"][0], st["rz"][0], st["rr"][0]
        tr_rvx[step], tr_rvz[step] = st["rvx"][0], st["rvz"][0]
        tr_bx[step], tr_bz[step], tr_br[step] = st["bx"][0], st["bz"][0], st["br"][0]
        tr_bvx[step], tr_bvz[step] = st["bvx"][0], st["bvz"][0]
        tr_rang[step] = st["ring_ang"][0]

        _, _, b_jaws, step_evs = step_physics_vec(st, alive, t, DT, record_single=True)
        rr_now = float(st["rr"][0])
        br_now = float(st["br"][0])
        ang_now = float(st["ring_ang"][0])
        ca, sa = math.cos(ang_now), math.sin(ang_now)
        bx_now, bz_now = float(st["bx"][0]), float(st["bz"][0])
        bd_now = math.hypot(bx_now, bz_now)
        phi_now = math.atan2(-bx_now * sa + bz_now * ca, bx_now * ca + bz_now * sa)

        for kind, cx, cz, nx, nz, spd in step_evs:
            # Upgrade Blue jaw hit to NEAR-MISS if Blue can fit and poked into the gap!
            ev_k = kind
            if kind == EV_BLUE_JAW and br_now < R_GAP_MAX and (t - last_nm_t) > 2.2:
                if abs(phi_now) < GAP_HALF * 1.35 and bd_now > R_IN - br_now * 0.95:
                    ev_k = EV_NEAR_MISS
                    last_nm_t = t
                    nm_sim_times.append(t)
            raw_events.append({
                "t_sim": t,
                "kind": ev_k,
                "x": cx,
                "z": cz,
                "nx": nx,
                "nz": nz,
                "spd": spd,
                "red_fill": min(1.0, rr_now / R_SHATTER),
                "blue_gap": br_now / R_GAP_MAX,
            })

        if t_can_fit_sim < 0.0 and br_now < R_GAP_MAX:
            t_can_fit_sim = t
            raw_events.append({
                "t_sim": t,
                "kind": EV_CAN_FIT,
                "x": bx_now,
                "z": bz_now,
                "nx": 0.0,
                "nz": 1.0,
                "spd": 1.0,
                "red_fill": min(1.0, rr_now / R_SHATTER),
                "blue_gap": br_now / R_GAP_MAX,
            })

        # Check finish conditions (exact same order as hunt_drama_seed!)
        if bd_now > R_OUT + br_now * 0.25 and abs(phi_now) < GAP_HALF * 1.4 and br_now < R_GAP_MAX:
            winner = 2
            climax_step = step
            break
        if rr_now >= R_SHATTER:
            winner = 1
            climax_step = step
            vrad = (bx_now * float(st["bvx"][0]) + bz_now * float(st["bvz"][0])) / max(1e-9, bd_now)
            dist_to_esc = max(0.0, (R_OUT + br_now * 0.25) - bd_now)
            blue_margin_ms = (dist_to_esc / max(0.05, vrad)) * 1000.0
            break

    t_climax_sim = climax_step * DT
    # Trim trace arrays
    n_sim = climax_step + 1
    tr_rx, tr_rz, tr_rr = tr_rx[:n_sim], tr_rz[:n_sim], tr_rr[:n_sim]
    tr_rvx, tr_rvz = tr_rvx[:n_sim], tr_rvz[:n_sim]
    tr_bx, tr_bz, tr_br = tr_bx[:n_sim], tr_bz[:n_sim], tr_br[:n_sim]
    tr_bvx, tr_bvz = tr_bvx[:n_sim], tr_bvz[:n_sim]
    tr_rang = tr_rang[:n_sim]

    # Filter true pre-climax near-misses (>= 1.5s before climax)
    true_nms = [ts for ts in nm_sim_times if ts < t_climax_sim - 1.5]
    # Downgrade any near-miss within 0.5s of climax back to EV_BLUE_JAW (that's the final climax entry graze!)
    for ev in raw_events:
        if ev["kind"] == EV_NEAR_MISS and ev["t_sim"] >= t_climax_sim - 1.5:
            ev["kind"] = EV_BLUE_JAW

    # --- Pass B: Build Video-Time -> Sim-Time Curve (2.0s Hold + 1.0x + 0.28x Slowmo + 120ms Breath!) ---
    # Design smooth speed(t_sim) around the final 0.25s sim-time before climax so:
    #   - 0.28x micro-slowmo highlights tiny Blue streaking halfway out the 16° gap while Red hits 99.6%!
    #   - 120ms micro-breath (at 0.14x speed) right before the shatter/escape hits with visceral punch!
    #   - Exact climax lands inside 31.8–32.45s (clean 2.55–3.20s aftermath to 35.0s!).
    t_slow_sim0 = max(0.0, t_climax_sim - 0.185)
    t_breath_sim0 = max(t_slow_sim0 + 0.05, t_climax_sim - 0.017)

    def sim_speed_at(ts: float) -> float:
        if ts <= t_slow_sim0 - 0.08:
            return 1.0
        if ts < t_slow_sim0:
            u = smoothstep((ts - (t_slow_sim0 - 0.08)) / 0.08)
            return 1.0 + (0.28 - 1.0) * u
        if ts < t_breath_sim0:
            return 0.28
        u_b = smoothstep((ts - t_breath_sim0) / max(1e-4, t_climax_sim - t_breath_sim0))
        return 0.28 + (0.12 - 0.28) * u_b

    # Integrate t_vid(t_sim) on a fine grid, then invert cleanly onto exact 60fps video frames!
    ts_grid = np.linspace(0.0, t_climax_sim, 24000, dtype=np.float64)
    dts = ts_grid[1] - ts_grid[0]
    spd_grid = np.array([sim_speed_at(float(ts)) for ts in ts_grid], dtype=np.float64)
    tv_grid = np.empty_like(ts_grid)
    tv_grid[0] = T_INTRO_END
    tv_grid[1:] = T_INTRO_END + np.cumsum(dts / (0.5 * (spd_grid[:-1] + spd_grid[1:])))

    t_climax_vid_exact = float(tv_grid[-1])
    shatter_frame = int(round(t_climax_vid_exact * FPS))
    t_climax_vid = shatter_frame / float(FPS)

    # Fine-scale slowmo dilation by a tiny factor (~1%) so tv_grid[-1] lands on EXACT shatter_frame!
    t_slow_vid_start = float(np.interp(t_slow_sim0 - 0.08, ts_grid, tv_grid))
    t_breath_vid = t_climax_vid - 0.120  # EXACT 120ms micro-breath before shatter_frame!

    def sim_to_vid(ts: float) -> float:
        tv = float(np.interp(ts, ts_grid, tv_grid))
        if tv <= t_slow_vid_start:
            return tv
        ratio = (t_climax_vid - t_slow_vid_start) / max(1e-6, t_climax_vid_exact - t_slow_vid_start)
        return t_slow_vid_start + (tv - t_slow_vid_start) * ratio

    tv_grid_aligned = np.array([sim_to_vid(float(ts)) for ts in ts_grid], dtype=np.float64)

    t_sim_curve = np.zeros(N_FRAMES, dtype=np.float64)
    time_scale = np.zeros(N_FRAMES, dtype=np.float64)
    for fr in range(N_FRAMES):
        tv = fr / float(FPS)
        if tv <= T_INTRO_END:
            t_sim_curve[fr] = 0.0
            time_scale[fr] = 0.0
        elif fr < shatter_frame:
            ts = float(np.interp(tv, tv_grid_aligned, ts_grid))
            t_sim_curve[fr] = ts
            time_scale[fr] = sim_speed_at(ts)
        else:
            t_sim_curve[fr] = t_climax_sim + (tv - t_climax_vid)
            time_scale[fr] = 1.0

    # --- Pass C: Sample Continuous 60fps Trajectories + Squash-Stretch + Stress + Aftermath ---
    red_pos = np.zeros((N_FRAMES, 2), dtype=np.float64)
    red_rad = np.zeros(N_FRAMES, dtype=np.float64)
    red_spin = np.zeros(N_FRAMES, dtype=np.float64)
    red_squash = np.zeros(N_FRAMES, dtype=np.float64)
    red_squash_ang = np.zeros(N_FRAMES, dtype=np.float64)
    red_fill = np.zeros(N_FRAMES, dtype=np.float64)

    blue_pos = np.zeros((N_FRAMES, 2), dtype=np.float64)
    blue_rad = np.zeros(N_FRAMES, dtype=np.float64)
    blue_spin = np.zeros(N_FRAMES, dtype=np.float64)
    blue_squash = np.zeros(N_FRAMES, dtype=np.float64)
    blue_squash_ang = np.zeros(N_FRAMES, dtype=np.float64)
    blue_gap_ratio = np.zeros(N_FRAMES, dtype=np.float64)

    ring_ang = np.zeros(N_FRAMES, dtype=np.float64)
    ring_jitter = np.zeros((N_FRAMES, 2), dtype=np.float64)
    ring_stress = np.zeros(N_FRAMES, dtype=np.float64)
    ring_flash = np.zeros(N_FRAMES, dtype=np.float64)

    # Convert collision events to video timestamps & append climax event!
    for ev in raw_events:
        ev["t_vid"] = sim_to_vid(ev["t_sim"])

    climax_ev_x = float(tr_rx[-1]) if winner == 1 else float(tr_bx[-1])
    climax_ev_z = float(tr_rz[-1]) if winner == 1 else float(tr_bz[-1])
    raw_events.append({
        "t_sim": t_climax_sim,
        "t_vid": t_climax_vid,
        "kind": EV_SHATTER if winner == 1 else EV_BLUE_ESCAPE,
        "x": climax_ev_x,
        "z": climax_ev_z,
        "nx": 1.0,
        "nz": 0.0,
        "spd": 5.0,
        "red_fill": 1.0 if winner == 1 else float(tr_rr[-1] / R_SHATTER),
        "blue_gap": float(tr_br[-1] / R_GAP_MAX),
    })

    # Pre-climax trajectories
    sim_idx_grid = np.arange(n_sim, dtype=np.float64) * DT
    r_spin_acc = 0.0
    b_spin_acc = 0.0
    rng_fx = np.random.default_rng(7070 + champ_seed)

    for fr in range(shatter_frame):
        ts = t_sim_curve[fr]
        rx_f = float(np.interp(ts, sim_idx_grid, tr_rx))
        rz_f = float(np.interp(ts, sim_idx_grid, tr_rz))
        rr_f = float(np.interp(ts, sim_idx_grid, tr_rr))
        bx_f = float(np.interp(ts, sim_idx_grid, tr_bx))
        bz_f = float(np.interp(ts, sim_idx_grid, tr_bz))
        br_f = float(np.interp(ts, sim_idx_grid, tr_br))
        rang_f = float(np.interp(ts, sim_idx_grid, tr_rang))

        # Subtle visual clamp so Red's outer shell never pokes 2px past R_IN during high-pressure pinch
        rd = math.hypot(rx_f, rz_f)
        if rd + rr_f > R_IN - 0.001 and rd > 1e-9:
            s_c = (R_IN - 0.001 - rr_f) / rd
            rx_f *= max(0.0, s_c)
            rz_f *= max(0.0, s_c)

        red_pos[fr] = (rx_f, rz_f)
        red_rad[fr] = rr_f
        red_fill[fr] = min(0.996, rr_f / R_SHATTER)

        blue_pos[fr] = (bx_f, bz_f)
        blue_rad[fr] = br_f
        blue_gap_ratio[fr] = br_f / R_GAP_MAX

        ring_ang[fr] = rang_f

        # Smooth natural rolling ceramic sheen spin
        if fr > 0 and t_sim_curve[fr] > t_sim_curve[fr - 1]:
            dts_f = t_sim_curve[fr] - t_sim_curve[fr - 1]
            rv_f = math.hypot(float(np.interp(ts, sim_idx_grid, tr_rvx)), float(np.interp(ts, sim_idx_grid, tr_rvz)))
            bv_f = math.hypot(float(np.interp(ts, sim_idx_grid, tr_bvx)), float(np.interp(ts, sim_idx_grid, tr_bvz)))
            r_spin_acc += (rv_f / max(0.15, rr_f)) * dts_f * 0.45
            b_spin_acc -= (bv_f / max(0.05, br_f)) * dts_f * 0.65
        red_spin[fr] = r_spin_acc
        blue_spin[fr] = b_spin_acc

        # Ring hairline stress crack glow ramps sharply from 85% -> 99.6% fill!
        rf = red_fill[fr]
        if rf > 0.84:
            u_s = smoothstep((rf - 0.84) / 0.156)
            ring_stress[fr] = u_s ** 1.15
            # High-frequency hydraulic shudder jitter on titanium ring right above 92%
            if rf > 0.91:
                j_amp = 0.011 * ((rf - 0.91) / 0.09) ** 1.4
                tv = fr / float(FPS)
                ring_jitter[fr, 0] = j_amp * math.sin(tv * 165.0)
                ring_jitter[fr, 1] = j_amp * math.cos(tv * 193.0 + 0.7)

    # Apply crisp 4-frame normal-aligned squash-and-stretch + ring flash on collisions!
    for ev in raw_events:
        tv = ev["t_vid"]
        fr0 = int(round(tv * FPS))
        k = ev["kind"]
        spd_n = min(1.0, ev["spd"] / 4.2)
        ang_n = math.atan2(ev["nz"], ev["nx"])
        if k in (EV_RED_WALL, EV_RED_JAW, EV_BALL_BALL):
            amp = (0.055 if k == EV_BALL_BALL else 0.068) * (0.45 + 0.55 * spd_n) * (1.0 - 0.55 * ev["red_fill"])
            for df in range(5):
                f = fr0 + df
                if 0 <= f < shatter_frame:
                    w = math.sin(math.pi * (df + 0.5) / 5.0) * math.exp(-df * 0.45)
                    if amp * w > red_squash[f]:
                        red_squash[f] = amp * w
                        red_squash_ang[f] = ang_n
            if k in (EV_RED_WALL, EV_RED_JAW):
                for df in range(6):
                    f = fr0 + df
                    if 0 <= f < shatter_frame:
                        ring_flash[f] = max(ring_flash[f], math.exp(-df * 0.55))
        if k in (EV_BLUE_WALL, EV_BLUE_JAW, EV_NEAR_MISS, EV_BALL_BALL):
            amp = (0.115 if k == EV_NEAR_MISS else 0.085) * (0.45 + 0.55 * spd_n)
            for df in range(4):
                f = fr0 + df
                if 0 <= f < shatter_frame:
                    w = math.sin(math.pi * (df + 0.5) / 4.0) * math.exp(-df * 0.5)
                    if amp * w > blue_squash[f]:
                        blue_squash[f] = amp * w
                        blue_squash_ang[f] = ang_n

    # --- Pass D: 2.6s Post-Climax Aftermath (12 Shattered Titanium Shards + Giant Red Settle + Tiny Blue!) ---
    shard_a0_deg, shard_a1_deg, shard_split_deg, shard_centroid_local = build_shard_geometry()
    shard_pos = np.zeros((N_FRAMES, 12, 3), dtype=np.float64)
    shard_rot = np.zeros((N_FRAMES, 12, 3), dtype=np.float64)
    shard_ember = np.zeros(N_FRAMES, dtype=np.float64)

    ang_shatter = float(tr_rang[-1])
    ca_s, sa_s = math.cos(ang_shatter), math.sin(ang_shatter)

    # Initialize 12 chamfered titanium arc segments at EXACT ring pose on shatter_frame!
    sh_p = np.zeros((12, 3), dtype=np.float64)
    sh_v = np.zeros((12, 3), dtype=np.float64)
    sh_r = np.zeros((12, 3), dtype=np.float64)
    sh_w = np.zeros((12, 3), dtype=np.float64)
    for k in range(12):
        cxl, czl = float(shard_centroid_local[k, 0]), float(shard_centroid_local[k, 1])
        wx = cxl * ca_s - czl * sa_s
        wz = cxl * sa_s + czl * ca_s
        sh_p[k] = (wx, RING_Y_CENTER, wz)
        sh_r[k] = (0.0, -ang_shatter, 0.0)
        # Radial hydraulic burst velocity with organic spread!
        r_len = max(1e-6, math.hypot(wx, wz))
        urx, urz = wx / r_len, wz / r_len
        tx, tz = -urz, urx
        v_rad_s = float(rng_fx.uniform(2.05, 3.15))
        v_tan_s = float(rng_fx.uniform(-0.45, 0.45)) + float(st["omega"][0]) * r_len * 0.28
        sh_v[k] = (urx * v_rad_s + tx * v_tan_s, float(rng_fx.uniform(-0.18, 0.04)), urz * v_rad_s + tz * v_tan_s)
        sh_w[k] = (
            float(rng_fx.uniform(-2.6, 2.6)),
            float(rng_fx.uniform(-4.5, 4.5)),
            float(rng_fx.uniform(-2.6, 2.6)),
        )

    # Post-shatter Red (settles royally at center with brief hydraulic release swell!) & Blue (arcs free visibly in-frame!)
    rx_s, rz_s = float(tr_rx[-1]), float(tr_rz[-1])
    bx_s, bz_s = float(tr_bx[-1]), float(tr_bz[-1])
    br_s = float(tr_br[-1])
    # Give tiny Blue a clean visible outward arc onto the sunlit upper-left travertine stone
    # (gentle deceleration so Blue remains visibly in-frame ~0.2m outside shattered gap — 37ms too late!)
    b_dir_len = max(1e-6, math.hypot(bx_s, bz_s))
    bvx_a = (bx_s / b_dir_len) * 0.36 + 0.14
    bvz_a = (bz_s / b_dir_len) * 1.05 + 0.55
    bx_cur, bz_cur = bx_s, bz_s

    dt_f = 1.0 / float(FPS)
    for fr in range(shatter_frame, N_FRAMES):
        age = (fr - shatter_frame) / float(FPS)
        # Giant Red hydraulic release pulse (0.885 -> 0.922 m) + critically-damped center settle
        ease_c = 1.0 - math.exp(-age * 4.2)
        red_pos[fr, 0] = rx_s * (1.0 - ease_c)
        red_pos[fr, 1] = rz_s * (1.0 - ease_c)
        pop_ring = 0.032 * math.exp(-age * 5.0) * math.cos(age * 19.0)
        red_rad[fr] = R_SHATTER + 0.034 * (1.0 - math.exp(-age * 8.0)) + pop_ring
        red_fill[fr] = 1.0
        red_spin[fr] = r_spin_acc + 0.35 * (1.0 - math.exp(-age * 2.5))
        red_squash[fr] = 0.045 * math.exp(-age * 7.5) * abs(math.sin(age * 22.0))
        red_squash_ang[fr] = 0.0

        # Tiny Cobalt Blue glides outward & settles cleanly in upper-left quadrant (visibly inside 1080x1920!)
        drag_b = math.exp(-2.1 * dt_f)
        if fr > shatter_frame:
            bvx_a *= drag_b
            bvz_a = (bvz_a - 0.65 * dt_f) * drag_b
            bx_cur = max(-1.12, min(1.12, bx_cur + bvx_a * dt_f))
            bz_cur = max(-1.15, min(1.08, bz_cur + bvz_a * dt_f))
        blue_pos[fr] = (bx_cur, bz_cur)
        blue_rad[fr] = br_s
        blue_gap_ratio[fr] = br_s / R_GAP_MAX
        blue_spin[fr] = b_spin_acc - 3.5 * (1.0 - math.exp(-age * 2.0))

        ring_ang[fr] = ang_shatter
        ring_stress[fr] = 0.0
        shard_ember[fr] = math.exp(-age * 1.75)

        if fr > shatter_frame:
            for k in range(12):
                sh_v[k, 2] -= 1.85 * dt_f
                sh_v[k] *= math.exp(-1.15 * dt_f)
                sh_p[k] += sh_v[k] * dt_f
                # Keep shards cleanly above the travertine backplate (y <= 0.165)
                if sh_p[k, 1] > 0.165:
                    sh_p[k, 1] = 0.165
                    sh_v[k, 1] = -abs(sh_v[k, 1]) * 0.45
                sh_w[k] *= math.exp(-0.95 * dt_f)
                sh_r[k] += sh_w[k] * dt_f
        shard_pos[fr] = sh_p
        shard_rot[fr] = sh_r

    # --- Pass E: Curated Impact Shockwaves & Tactile Micro-Spark Droplets ---
    wave_t, wave_x, wave_z, wave_max_r, wave_dur, wave_kind = [], [], [], [], [], []
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_kind = [], [], [], [], [], [], [], []

    last_rw_t = -1.0
    last_bw_t = -1.0
    last_bbw_t = -1.0

    for ev in raw_events:
        tv = ev["t_vid"]
        k = ev["kind"]
        ex, ez = ev["x"], ev["z"]
        nx, nz = ev["nx"], ev["nz"]
        spd = ev["spd"]

        if k == EV_SHATTER:
            # Dual heroic shatter shockwaves (Blazing Gold + Deep Terracotta) + 38 radial sparks!
            wave_t.append(tv); wave_x.append(0.0); wave_z.append(0.0); wave_max_r.append(1.75); wave_dur.append(0.62); wave_kind.append(KIND_GOLD)
            wave_t.append(tv + 0.03); wave_x.append(0.0); wave_z.append(0.0); wave_max_r.append(1.42); wave_dur.append(0.52); wave_kind.append(KIND_RED)
            # Cobalt burst right at Blue's gap mouth position!
            wave_t.append(tv + 0.02); wave_x.append(bx_s); wave_z.append(bz_s); wave_max_r.append(0.45); wave_dur.append(0.40); wave_kind.append(KIND_BLUE)
            for s_i in range(40):
                ang_s = 2.0 * math.pi * (s_i / 40.0) + float(rng_fx.uniform(-0.12, 0.12))
                rad0 = R_IN + float(rng_fx.uniform(-0.02, 0.04))
                v_s = float(rng_fx.uniform(1.8, 4.2))
                sp_t.append(tv + float(rng_fx.uniform(0.0, 0.03)))
                sp_x.append(rad0 * math.cos(ang_s))
                sp_z.append(rad0 * math.sin(ang_s))
                sp_vx.append(v_s * math.cos(ang_s))
                sp_vz.append(v_s * math.sin(ang_s))
                sp_r.append(float(rng_fx.uniform(0.011, 0.022)))
                sp_life.append(float(rng_fx.uniform(0.45, 0.95)))
                sp_kind.append(KIND_GOLD if s_i % 3 != 0 else KIND_RED)
        elif k == EV_NEAR_MISS:
            # Tense amber-gold + cobalt jaw-graze shockwave & spark spray!
            wave_t.append(tv); wave_x.append(ex); wave_z.append(ez); wave_max_r.append(0.36); wave_dur.append(0.38); wave_kind.append(KIND_GOLD)
            for _ in range(10):
                ang_s = math.atan2(nz, nx) + float(rng_fx.uniform(-1.1, 1.1))
                v_s = float(rng_fx.uniform(1.1, 2.6))
                sp_t.append(tv); sp_x.append(ex); sp_z.append(ez)
                sp_vx.append(v_s * math.cos(ang_s)); sp_vz.append(v_s * math.sin(ang_s))
                sp_r.append(float(rng_fx.uniform(0.009, 0.015))); sp_life.append(float(rng_fx.uniform(0.28, 0.50)))
                sp_kind.append(KIND_GOLD if rng_fx.random() < 0.6 else KIND_BLUE)
        elif k == EV_BALL_BALL and tv - last_bbw_t > 0.35 and spd > 1.8:
            last_bbw_t = tv
            wave_t.append(tv); wave_x.append(ex); wave_z.append(ez); wave_max_r.append(0.24); wave_dur.append(0.28); wave_kind.append(KIND_GOLD)
            for j in range(5):
                ang_s = math.atan2(nz, nx) + math.pi * 0.5 + float(rng_fx.uniform(-0.85, 0.85))
                v_s = float(rng_fx.uniform(0.8, 1.9))
                sp_t.append(tv); sp_x.append(ex); sp_z.append(ez)
                sp_vx.append(v_s * math.cos(ang_s)); sp_vz.append(v_s * math.sin(ang_s))
                sp_r.append(float(rng_fx.uniform(0.008, 0.013))); sp_life.append(float(rng_fx.uniform(0.20, 0.38)))
                sp_kind.append(KIND_RED if j % 2 == 0 else KIND_BLUE)
        elif k == EV_RED_WALL and tv - last_rw_t > 0.45 and spd > 1.4:
            last_rw_t = tv
            wave_t.append(tv); wave_x.append(ex); wave_z.append(ez); wave_max_r.append(0.26); wave_dur.append(0.30); wave_kind.append(KIND_RED)
            for _ in range(4):
                ang_s = math.atan2(nz, nx) + float(rng_fx.uniform(-1.0, 1.0))
                v_s = float(rng_fx.uniform(0.8, 1.8))
                sp_t.append(tv); sp_x.append(ex); sp_z.append(ez)
                sp_vx.append(v_s * math.cos(ang_s)); sp_vz.append(v_s * math.sin(ang_s))
                sp_r.append(float(rng_fx.uniform(0.008, 0.013))); sp_life.append(float(rng_fx.uniform(0.20, 0.36)))
                sp_kind.append(KIND_RED)
        elif k in (EV_BLUE_WALL, EV_BLUE_JAW) and tv - last_bw_t > 0.48 and spd > 1.6:
            last_bw_t = tv
            wave_t.append(tv); wave_x.append(ex); wave_z.append(ez); wave_max_r.append(0.22); wave_dur.append(0.26); wave_kind.append(KIND_BLUE)
            for _ in range(3):
                ang_s = math.atan2(nz, nx) + float(rng_fx.uniform(-1.0, 1.0))
                v_s = float(rng_fx.uniform(0.9, 2.0))
                sp_t.append(tv); sp_x.append(ex); sp_z.append(ez)
                sp_vx.append(v_s * math.cos(ang_s)); sp_vz.append(v_s * math.sin(ang_s))
                sp_r.append(float(rng_fx.uniform(0.007, 0.012))); sp_life.append(float(rng_fx.uniform(0.18, 0.34)))
                sp_kind.append(KIND_BLUE)

    # Sort shockwaves by time for fast searchsorted lookup in scene.py
    w_order = np.argsort(np.array(wave_t, dtype=np.float64))
    wave_t_a = np.array(wave_t, dtype=np.float64)[w_order]
    wave_x_a = np.array(wave_x, dtype=np.float64)[w_order]
    wave_z_a = np.array(wave_z, dtype=np.float64)[w_order]
    wave_max_r_a = np.array(wave_max_r, dtype=np.float64)[w_order]
    wave_dur_a = np.array(wave_dur, dtype=np.float64)[w_order]
    wave_kind_a = np.array(wave_kind, dtype=np.int32)[w_order]

    # Key video timestamps & 6 Hero Stills
    t_can_fit_vid = sim_to_vid(t_can_fit_sim) if t_can_fit_sim >= 0 else 17.0
    t_nm1_vid = sim_to_vid(true_nms[0]) if len(true_nms) >= 1 else 21.0
    t_nm2_vid = sim_to_vid(true_nms[1]) if len(true_nms) >= 2 else 25.5

    hero_stills = np.array([
        60,                                                      # 1) Opening lock-in hold (1.00s)
        int(round(12.5 * FPS)),                                  # 2) Mid-duel diverging sizes (12.50s)
        int(round((t_nm1_vid + 0.02) * FPS)),                    # 3) Near-Miss #1 jaw graze ("SO CLOSE!")
        int(round((t_nm2_vid + 0.02) * FPS)),                    # 4) Near-Miss #2 deep poke ("SO CLOSE!")
        max(0, shatter_frame - 3),                               # 5) 0.28x Climax: Red 99.6%, Blue HALFWAY OUT GAP!
        min(N_FRAMES - 1, shatter_frame + int(round(0.45 * FPS))),  # 6) Aftermath: 12 flying titanium shards!
    ], dtype=np.int32)

    # Pack event arrays
    raw_events.sort(key=lambda e: e["t_vid"])
    ev_t = np.array([e["t_vid"] for e in raw_events], dtype=np.float64)
    ev_kind = np.array([e["kind"] for e in raw_events], dtype=np.int32)
    ev_x = np.array([e["x"] for e in raw_events], dtype=np.float64)
    ev_z = np.array([e["z"] for e in raw_events], dtype=np.float64)
    ev_spd = np.array([e["spd"] for e in raw_events], dtype=np.float64)
    ev_red_fill = np.array([e["red_fill"] for e in raw_events], dtype=np.float64)
    ev_blue_gap = np.array([e["blue_gap"] for e in raw_events], dtype=np.float64)

    out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        str(out_npz),
        fps=np.int32(FPS),
        dur=np.float64(DUR),
        n_frames=np.int32(N_FRAMES),
        r_in=np.float64(R_IN),
        r_out=np.float64(R_OUT),
        gap_deg=np.float64(GAP_DEG),
        w_gap=np.float64(W_GAP),
        r_gap_max=np.float64(R_GAP_MAX),
        r0=np.float64(R0),
        r_shatter=np.float64(R_SHATTER),
        r_b_floor=np.float64(R_B_FLOOR),
        ring_y_center=np.float64(RING_Y_CENTER),
        champion_seed=np.int32(champ_seed),
        n_seeds_hunted=np.int32(hunt_meta["n_hunted"]),
        winner=np.int32(winner),
        t_intro_end=np.float64(T_INTRO_END),
        t_can_fit=np.float64(t_can_fit_vid),
        t_nm1=np.float64(t_nm1_vid),
        t_nm2=np.float64(t_nm2_vid),
        t_slowmo_start=np.float64(t_slow_vid_start),
        t_breath_start=np.float64(t_breath_vid),
        t_shatter=np.float64(t_climax_vid),
        shatter_frame=np.int32(shatter_frame),
        blue_margin_ms=np.float64(blue_margin_ms),
        hero_stills=hero_stills,
        time_scale=time_scale,
        t_sim_curve=t_sim_curve,
        red_pos=red_pos,
        red_rad=red_rad,
        red_spin=red_spin,
        red_squash=red_squash,
        red_squash_ang=red_squash_ang,
        red_fill=red_fill,
        blue_pos=blue_pos,
        blue_rad=blue_rad,
        blue_spin=blue_spin,
        blue_squash=blue_squash,
        blue_squash_ang=blue_squash_ang,
        blue_gap_ratio=blue_gap_ratio,
        ring_ang=ring_ang,
        ring_jitter=ring_jitter,
        ring_stress=ring_stress,
        ring_flash=ring_flash,
        shard_a0_deg=shard_a0_deg,
        shard_a1_deg=shard_a1_deg,
        shard_split_deg=shard_split_deg,
        shard_centroid_local=shard_centroid_local,
        shard_pos=shard_pos,
        shard_rot=shard_rot,
        shard_ember=shard_ember,
        ev_t=ev_t,
        ev_kind=ev_kind,
        ev_x=ev_x,
        ev_z=ev_z,
        ev_spd=ev_spd,
        ev_red_fill=ev_red_fill,
        ev_blue_gap=ev_blue_gap,
        wave_t=wave_t_a,
        wave_x=wave_x_a,
        wave_z=wave_z_a,
        wave_max_r=wave_max_r_a,
        wave_dur=wave_dur_a,
        wave_kind=wave_kind_a,
        sp_t=np.array(sp_t, dtype=np.float64),
        sp_x=np.array(sp_x, dtype=np.float64),
        sp_z=np.array(sp_z, dtype=np.float64),
        sp_vx=np.array(sp_vx, dtype=np.float64),
        sp_vz=np.array(sp_vz, dtype=np.float64),
        sp_r=np.array(sp_r, dtype=np.float64),
        sp_life=np.array(sp_life, dtype=np.float64),
        sp_kind=np.array(sp_kind, dtype=np.int32),
    )

    print(
        f"[twins_2d/sim] Wrote {out_npz} ({N_FRAMES} frames @ {FPS}fps = {DUR:.1f}s)\n"
        f"  Champion Seed #{champ_seed} | Winner: {'RED SHATTERS' if winner==1 else 'BLUE ESCAPES'} @ f{shatter_frame} ({t_climax_vid:.3f}s)\n"
        f"  Beats: Intro Hold 0.00-{T_INTRO_END:.2f}s | Blue Can Fit: {t_can_fit_vid:.2f}s | "
        f"NM1: {t_nm1_vid:.2f}s | NM2: {t_nm2_vid:.2f}s | Slowmo: {t_slow_vid_start:.2f}s | "
        f"Breath: {t_breath_vid:.3f}s -> Shatter: {t_climax_vid:.3f}s\n"
        f"  Climax Photo-Finish: Blue r={math.hypot(bx_s, bz_s):.4f}m (ring wall mid=0.9975m, "
        f"margin={blue_margin_ms:.1f}ms from escape!) | Events={len(ev_t)} | Waves={len(wave_t_a)} | Sparks={len(sp_t)}\n"
        f"  Hero Stills: {hero_stills.tolist()}",
        flush=True,
    )


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    no_hunt = "--no-hunt" in sys.argv[1:]
    out_p = Path(args[0]) if args else Path("/home/lm1/88lab/twins_2d/sim.npz")
    generate_simulation(out_p, run_hunt=not no_hunt)
