"""Elevated-2.5D Viral Pilot #2 — 8-Color Elimination Ring Race Simulator.

    /home/lm1/rifeenv/bin/python sim.py /home/lm1/88lab/race_2d/sim.npz

Physics & Retention Architecture (~35.0s @ 60fps = 2,100 frames):
  - 8 vivid ceramic/jewel marbles (Gold, Cyan, Rose, Mint, Violet, Coral, Azure, Pearl)
    inside 10 concentric rotating champagne-gold C-rings (r_in=0.22 -> r_out=1.02).
  - Phase 1 (0.0 - 2.0s): Tribal Lock-In — Ring 1 gate locked, 8 marbles gently pulse &
    orbit in crisp octagon formation while hook reads "Pick your color before it opens".
  - Phase 2 (2.0 - ~13.5s): Escalating Ring Escape — gate snaps open; alternating CW/CCW
    rings; leader breakthroughs trigger golden shockwaves & ascending pentatonic chimes.
  - Phase 3 (~13.5s, Mid-Video Twist): ELIMINATION SHUTTER — the instant the 4th marble
    clears Ring 5 (entering Rings 6-10), Ring 5 snaps shut behind the Top 4, eliminating
    the bottom 4 trailing marbles ("4 ELIMINATED — FINAL 4").
  - Phase 4 (~13.5 - ~30.5s): Razor-focused Final 4 chase through Rings 6-10 with genuine
    spinning-lip near-misses at Rings 7 and 9 ("SO CLOSE!").
  - Phase 5 (~30.5 - 35.0s): Underdog Photo-Finish — Top 2 sprint through Ring 10 within
    <0.18s; smooth 0.28x slow-mo ("PHOTO FINISH") with 120ms micro-breath before the
    early underdog breaks out first into a radiant golden + winner-color spark explosion!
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
# Constants & Geometry (strictly matches scene.py & elevated_2d_kit.py)
# ---------------------------------------------------------------------------
FPS = 60
SUB = 8
DT = 1.0 / (FPS * SUB)

N_ORBS = 8
NAMES = ["GOLD", "CYAN", "ROSE", "MINT", "VIOLET", "CORAL", "AZURE", "PEARL"]
SHORT_NAMES = ["GLD", "CYN", "ROS", "MNT", "VIO", "COR", "AZU", "PRL"]
ORB_HEX = [
    "#FFB64D",  # 0 GOLD   (deep warm amber-gold, distinct from champagne rings)
    "#36E2FF",  # 1 CYAN   (electric glacier cyan)
    "#FF4D7D",  # 2 ROSE   (vivid ruby-rose)
    "#2CE8A2",  # 3 MINT   (crisp jade-mint)
    "#A86BFF",  # 4 VIOLET (royal amethyst)
    "#FF6B3D",  # 5 CORAL  (fiery vermilion-coral)
    "#3D8BFF",  # 6 AZURE  (cobalt sapphire)
    "#F4F7FF",  # 7 PEARL  (luminous alabaster pearl)
]


def _hex_to_rgb01(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


ORB_RGB = np.array([_hex_to_rgb01(h) for h in ORB_HEX], dtype=np.float32)

# 10 concentric chamfered C-rings from r_inner=0.220 out to r_outer=1.020
N_RINGS = 10
RING_WALL = 0.015
HALF_W = 0.5 * RING_WALL  # 0.0075 m
R_RINGS = np.linspace(0.220 + HALF_W, 1.020 - HALF_W, N_RINGS).astype(np.float32)
# Spacing = 0.08722 m -> clear radial lane = 0.07222 m; BALL_R = 0.028 -> diam 0.056 m (16.2 mm play!)
BALL_R = 0.028

# Full angular gap per ring in degrees:
#   Rings 0..4 (inner pack): med_elim ~ 13.5s
#   Rings 5..8 (Final 4 crucible): tight gaps -> lip near-misses at R7 (ri=6) & R9 (ri=8)
#   Ring  9 (Ring 10 finish): 15.0 deg gap + majestic slow rotation (-0.36 rad/s) so trailing
#   finalists catch up inside Ring 10 for a genuine neck-and-neck <0.18s underdog photo-finish!
GAP_DEG = np.array([35.0, 26.0, 21.0, 17.2, 14.4, 10.8, 9.4, 9.0, 9.2, 15.0], dtype=np.float32)
GAP_HALF = np.radians(GAP_DEG * 0.5).astype(np.float32)

# Alternating CW / CCW angular velocities (rad/s) — larger outer rings carry more rotational inertia!
OMEGAS = np.array(
    [1.16, -1.06, 1.00, -0.94, 0.88, -0.66, 0.62, -0.58, 0.56, -0.36],
    dtype=np.float64,
)

G = 2.65
T_GATE = 2.00
ELIM_RING = 4  # 0-indexed Ring 4 = 1-indexed Ring 5 -> Final 4 race through Rings 6-10 (indices 5..9)
TARGET_TOTAL_S = 35.0
TARGET_FRAMES = int(round(TARGET_TOTAL_S * FPS))  # 2,100 frames


def wrap_pi(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def _rank_marbles(x: np.ndarray, ridx: np.ndarray, phi: np.ndarray, alive: np.ndarray) -> np.ndarray:
    """Return marble indices sorted best-to-worst by (alive, ring_idx, radial progress & gap alignment)."""
    scores = np.empty(N_ORBS, dtype=np.float64)
    for k in range(N_ORBS):
        ri = int(ridx[k])
        rc = math.hypot(float(x[k, 0]), float(x[k, 1]))
        ang = math.atan2(float(x[k, 1]), float(x[k, 0]))
        if ri < N_RINGS:
            r_prev = 0.0 if ri == 0 else float(R_RINGS[ri - 1])
            r_next = float(R_RINGS[ri])
            frac_r = max(0.0, min(1.0, (rc - r_prev) / max(1e-4, r_next - r_prev)))
            align = 1.0 - abs(wrap_pi(ang - float(phi[ri]))) / math.pi
            sub_score = 0.72 * frac_r + 0.28 * align
        else:
            sub_score = 1.0 + rc * 0.2
        scores[k] = (100.0 if alive[k] else 0.0) + ri * 2.0 + sub_score
    return np.argsort(-scores)


def simulate_race(seed: int, record_full: bool = False) -> Optional[dict]:
    """Run one complete 8-marble 10-ring physics simulation.

    When `record_full=False`, runs fast Monte Carlo screening and returns only drama metrics.
    When `record_full=True`, builds the complete time-warped 60fps telemetry, shockwaves, sparks & events.
    """
    rng = np.random.default_rng(seed)

    # Initial symmetrical octagon formation inside Ring 0 (r_in = 0.220)
    a0 = np.linspace(0.0, 2.0 * math.pi, N_ORBS, endpoint=False) + math.pi / 8.0
    r_init = 0.132
    x0 = np.stack([r_init * np.cos(a0), r_init * np.sin(a0)], axis=1).astype(np.float64)

    # Randomized launch velocity perturbations at gate open (t = T_GATE)
    launch_angles = a0 + rng.uniform(-0.85, 0.85, N_ORBS) + 0.55
    launch_speeds = rng.uniform(0.95, 1.45, N_ORBS)
    v_launch = np.stack(
        [launch_speeds * np.cos(launch_angles), launch_speeds * np.sin(launch_angles) + 0.35],
        axis=1,
    )

    # Initial ring angles (keep Ring 0 gap away from bottom at unlock so launch feels energetic)
    phi0 = rng.uniform(-math.pi, math.pi, N_RINGS).astype(np.float64)
    phi0[0] = rng.choice([-1.0, 1.0]) * rng.uniform(0.55, 1.45) + 0.5 * math.pi

    # Slight per-seed speed scale on rings so Monte Carlo covers rich pacing variety
    omega_scale = float(rng.uniform(0.90, 1.12))
    omegas = OMEGAS * omega_scale

    x = x0.copy()
    v = np.zeros((N_ORBS, 2), dtype=np.float64)
    phi = phi0.copy()

    ridx = np.zeros(N_ORBS, dtype=np.int32)
    alive = np.ones(N_ORBS, dtype=bool)
    esc_t = np.full(N_ORBS, -1.0, dtype=np.float64)
    ring_broken = np.zeros(N_RINGS, dtype=bool)
    ring_break_t = np.full(N_RINGS, -1.0, dtype=np.float64)
    ring_all_clear_t = np.full(N_RINGS, -1.0, dtype=np.float64)

    hit_cd = np.zeros(N_ORBS, dtype=np.float64)
    orb_cd = np.zeros((N_ORBS, N_ORBS), dtype=np.float64)
    lip_cd = np.zeros(N_ORBS, dtype=np.float64)

    t_elim = -1.0
    finalists: Optional[np.ndarray] = None
    t_final_ring = -1.0
    t_win = -1.0
    t_second = -1.0
    winner = -1
    runner_up = -1

    rank_at_10s: Optional[np.ndarray] = None
    leader_hist: list[int] = []
    last_leader = -1

    # Track real physical lip near-misses: (t, orb, ring_i, hx, hz, was_top_contender)
    nearmisses: list[tuple[float, int, int, float, float, bool]] = []
    # Full event log for audio/shockwaves/sparks: (t, kind, orb, ring_i, hx, hz, vel)
    events: list[tuple[float, int, int, int, float, float, float]] = []

    # High-res trajectory storage (only when record_full=True)
    # Sampled at 120 Hz (every 4 substeps at 480 Hz) so 0.28x slow-mo interpolates silky-smooth at 60fps!
    SAMPLE_STRIDE = 4  # 480 Hz / 4 = 120 Hz raw sim samples
    HIST_DT = DT * SAMPLE_STRIDE
    raw_t: list[float] = []
    raw_pos: list[np.ndarray] = []
    raw_vel: list[np.ndarray] = []
    raw_phi: list[np.ndarray] = []
    raw_ridx: list[np.ndarray] = []
    raw_alive: list[np.ndarray] = []
    raw_broken: list[np.ndarray] = []
    raw_leader: list[int] = []

    max_sim_s = 34.5
    max_steps = int(round(max_sim_s / DT))
    gate_opened = False

    # Pre-extract python floats for tight inner loop speed
    r_rings_f = [float(r) for r in R_RINGS]
    gap_half_f = [float(g) for g in GAP_HALF]
    min_d = 2.0 * BALL_R
    min_d2 = min_d * min_d
    cap_hit_d = BALL_R + HALF_W
    cap_hit_d2 = cap_hit_d * cap_hit_d

    for step in range(max_steps):
        t = step * DT

        if record_full and (step % SAMPLE_STRIDE == 0):
            raw_t.append(t)
            raw_pos.append(x.copy())
            raw_vel.append(v.copy())
            raw_phi.append(phi.copy())
            raw_ridx.append(ridx.copy())
            raw_alive.append(alive.copy())
            raw_broken.append(ring_broken.copy())
            if t < T_GATE:
                raw_leader.append(0)
            else:
                raw_leader.append(last_leader if last_leader >= 0 else 0)

        # Early screening cutoffs (zero effect on valid races!)
        if not record_full:
            if t_elim < 0.0 and t > 18.0:
                return None
            if t_win < 0.0 and t > 32.8:
                return None
        # Early exit after 2nd place finishes (or grace period after winner)
        if t_win > 0.0:
            if not record_full:
                # In screening mode, wait up to 0.24s for 2nd place then stop immediately!
                if t_second > 0.0 or t >= t_win + 0.24:
                    break
            else:
                if t >= t_win + 3.60:
                    break

        # ---- Phase 1: Tribal Lock-In (0.0 .. T_GATE) ----
        if t < T_GATE:
            # Outer rings glide serenely; Ring 0 holds position waiting to unlock
            phi[1:] += omegas[1:] * (0.42 * DT)
            # Gentle living breathing octagon orbit inside locked Ring 0
            orb_ang = a0 + 0.28 * t
            pulse = 1.0 + 0.045 * math.sin(2.0 * math.pi * 1.15 * t)
            r_cur = r_init * pulse
            x[:, 0] = r_cur * np.cos(orb_ang)
            x[:, 1] = r_cur * np.sin(orb_ang)
            v[:, 0] = -r_cur * 0.28 * np.sin(orb_ang)
            v[:, 1] = r_cur * 0.28 * np.cos(orb_ang)
            continue

        # Gate unlock burst at t == T_GATE
        if not gate_opened:
            gate_opened = True
            v[:] = v_launch
            if record_full:
                events.append((t, 5, -1, 0, 0.0, 0.0, 1.0))

        # ---- Active Physics Substep ----
        # Rings spin (locked shutter ring stops spinning once snapped shut!)
        if t_elim < 0.0:
            phi += omegas * DT
        else:
            for ri in range(N_RINGS):
                if ri != ELIM_RING:
                    phi[ri] += omegas[ri] * DT

        hit_cd -= DT
        lip_cd -= DT
        orb_cd -= DT

        # Gravity + integrate positions
        for k in range(N_ORBS):
            if alive[k]:
                if t_win > 0.0 and ridx[k] >= N_RINGS:
                    # Winner / runner-up festive outer flight with gentle gravity & air cushion
                    v[k, 1] -= (G * 0.28) * DT
                    v[k, 0] *= 0.9992
                    v[k, 1] *= 0.9992
                else:
                    v[k, 1] -= G * DT
                x[k, 0] += v[k, 0] * DT
                x[k, 1] += v[k, 1] * DT
            else:
                # Eliminated marbles lose energy rapidly and settle gently inside locked inner rings
                v[k, 1] -= (G * 0.45) * DT
                v[k, 0] *= 0.9945
                v[k, 1] *= 0.9945
                x[k, 0] += v[k, 0] * DT
                x[k, 1] += v[k, 1] * DT

        # Marble-marble elastic collisions (active-active and eliminated-eliminated)
        for i in range(N_ORBS):
            for j in range(i + 1, N_ORBS):
                if alive[i] != alive[j]:
                    continue
                dx = x[j, 0] - x[i, 0]
                dz = x[j, 1] - x[i, 1]
                d2 = dx * dx + dz * dz
                if 1e-12 < d2 < min_d2:
                    d = math.sqrt(d2)
                    nx, nz = dx / d, dz / d
                    ov = 0.5 * (min_d - d) + 1e-4
                    x[i, 0] -= nx * ov
                    x[i, 1] -= nz * ov
                    x[j, 0] += nx * ov
                    x[j, 1] += nz * ov
                    rvn = (v[j, 0] - v[i, 0]) * nx + (v[j, 1] - v[i, 1]) * nz
                    if rvn < 0.0:
                        rest = 0.96 if alive[i] else 0.55
                        imp = -0.5 * (1.0 + rest) * rvn
                        v[i, 0] -= imp * nx
                        v[i, 1] -= imp * nz
                        v[j, 0] += imp * nx
                        v[j, 1] += imp * nz
                        if record_full and alive[i] and orb_cd[i, j] <= 0.0 and abs(rvn) > 0.35:
                            events.append((
                                t, 1, i, int(ridx[i]),
                                0.5 * (x[i, 0] + x[j, 0]),
                                0.5 * (x[i, 1] + x[j, 1]),
                                min(1.0, abs(rvn) / 2.2),
                            ))
                            orb_cd[i, j] = 0.09

        # Concentric C-ring collisions, lip end-cap near-misses, and gap escapes
        for k in range(N_ORBS):
            ri = int(ridx[k])
            xk, zk = float(x[k, 0]), float(x[k, 1])
            rc = math.hypot(xk, zk)

            if not alive[k]:
                # Keep eliminated marbles contained cleanly inside locked Ring ELIM_RING!
                r_cap = r_rings_f[ELIM_RING] - HALF_W - BALL_R
                if rc > r_cap and rc > 1e-6:
                    nx, nz = -xk / rc, -zk / rc
                    x[k, 0] = -nx * r_cap
                    x[k, 1] = -nz * r_cap
                    vn = v[k, 0] * nx + v[k, 1] * nz
                    if vn < 0.0:
                        v[k, 0] -= 1.45 * vn * nx
                        v[k, 1] -= 1.45 * vn * nz
                continue

            # Already escaped Ring 10 -> gentle outer celebration bounds (inside camera viewport!)
            if ri >= N_RINGS:
                r_out_lim = 1.19
                if rc > r_out_lim and rc > 1e-6:
                    nx, nz = -xk / rc, -zk / rc
                    x[k, 0] = -nx * r_out_lim
                    x[k, 1] = -nz * r_out_lim
                    vn = v[k, 0] * nx + v[k, 1] * nz
                    if vn < 0.0:
                        v[k, 0] -= 1.55 * vn * nx
                        v[k, 1] -= 1.55 * vn * nz
                r_in_lim = r_rings_f[N_RINGS - 1] + HALF_W + BALL_R + 0.01
                if t_win > 0.0 and t < t_win + 0.55 and rc < r_in_lim and rc > 1e-6:
                    nx, nz = xk / rc, zk / rc
                    x[k, 0] = nx * r_in_lim
                    x[k, 1] = nz * r_in_lim
                    vn = v[k, 0] * nx + v[k, 1] * nz
                    if vn < 0.0:
                        v[k, 0] -= 1.75 * vn * nx
                        v[k, 1] -= 1.75 * vn * nz
                continue

            # Inner boundary (outer wall of ring ri - 1) so marbles never fall back inward
            if ri > 0:
                r_in_wall = r_rings_f[ri - 1] + HALF_W + BALL_R
                if rc < r_in_wall and rc > 1e-6:
                    nx, nz = xk / rc, zk / rc
                    x[k, 0] = nx * r_in_wall
                    x[k, 1] = nz * r_in_wall
                    vn = v[k, 0] * nx + v[k, 1] * nz
                    if vn < 0.0:
                        v[k, 0] -= 1.90 * vn * nx
                        v[k, 1] -= 1.90 * vn * nz
                    xk, zk = float(x[k, 0]), float(x[k, 1])
                    rc = r_in_wall

            # Outer boundary of current ring ri (with exact spinning gap & rounded lip end-caps!)
            r_ring = r_rings_f[ri]
            r_out_wall = r_ring - HALF_W - BALL_R
            if rc >= r_out_wall - 0.002 and rc > 1e-6:
                ang = math.atan2(zk, xk)
                da = wrap_pi(ang - float(phi[ri]))
                gh = gap_half_f[ri]
                abs_da = abs(da)

                # 1) Check exact rounded lip end-caps at phi +/- gap_half!
                hit_lip = False
                if abs_da < gh + 0.22:
                    for sgn in (-1.0, 1.0):
                        ca = float(phi[ri]) + sgn * gh
                        cx_l = r_ring * math.cos(ca)
                        cz_l = r_ring * math.sin(ca)
                        dx_l = xk - cx_l
                        dz_l = zk - cz_l
                        dl2 = dx_l * dx_l + dz_l * dz_l
                        if 1e-12 < dl2 < cap_hit_d2:
                            dl = math.sqrt(dl2)
                            nx, nz = dx_l / dl, dz_l / dl
                            x[k, 0] = cx_l + nx * (cap_hit_d + 1e-4)
                            x[k, 1] = cz_l + nz * (cap_hit_d + 1e-4)
                            # Rotating lip linear velocity
                            om = float(omegas[ri])
                            vlx, vlz = -om * cz_l, om * cx_l
                            rvx, rvz = v[k, 0] - vlx, v[k, 1] - vlz
                            rvn = rvx * nx + rvz * nz
                            if rvn < 0.0:
                                v[k, 0] -= 1.96 * rvn * nx
                                v[k, 1] -= 1.96 * rvn * nz
                            # Push slightly inward if it was barely grazing the lip from inside!
                            new_rc = math.hypot(x[k, 0], x[k, 1])
                            rad_dot = (v[k, 0] * x[k, 0] + v[k, 1] * x[k, 1]) / max(1e-6, new_rc)
                            if new_rc <= r_ring + 0.012 and rad_dot < -0.10 and lip_cd[k] <= 0.0:
                                # Genuine physical gap-lip near-miss!
                                is_top = (ri >= int(ridx[alive].max()) - 1) if np.any(alive) else False
                                nearmisses.append((t, k, ri, cx_l, cz_l, is_top))
                                if record_full:
                                    events.append((t, 4, k, ri, cx_l, cz_l, min(1.0, abs(rvn) / 1.8 + 0.35)))
                                lip_cd[k] = 0.45
                            hit_lip = True
                            break

                if hit_lip:
                    continue

                # 2) Clean passage through the spinning gap!
                if abs_da < gh:
                    if rc >= r_ring + 0.004:
                        ridx[k] = ri + 1
                        nx, nz = xk / rc, zk / rc
                        # Crisp outward momentum boost as marble clears the ring
                        v[k, 0] += nx * 0.36
                        v[k, 1] += nz * 0.36

                        first_break = not ring_broken[ri]
                        if first_break:
                            ring_broken[ri] = True
                            ring_break_t[ri] = t
                            if ri == N_RINGS - 2 and t_final_ring < 0.0:
                                t_final_ring = t

                        if ridx[k] == N_RINGS:
                            esc_t[k] = t
                            if t_win < 0.0:
                                t_win = t
                                winner = k
                                if record_full:
                                    events.append((t, 8, k, ri, xk, zk, 1.0))
                            elif t_second < 0.0:
                                t_second = t
                                runner_up = k
                                if record_full:
                                    events.append((t, 9, k, ri, xk, zk, 0.95))
                            else:
                                if record_full:
                                    events.append((t, 2, k, ri, xk, zk, 0.80))
                        else:
                            if record_full:
                                ev_k = 3 if first_break else 2
                                events.append((t, ev_k, k, ri, xk, zk, 0.92 if first_break else 0.65))

                        # Update leader tracking
                        if t_win < 0.0:
                            mx_r = int(ridx[alive].max())
                            top_ks = np.where(alive & (ridx == mx_r))[0]
                            if len(top_ks) == 1:
                                cur_l = int(top_ks[0])
                                if cur_l != last_leader:
                                    leader_hist.append(cur_l)
                                    last_leader = cur_l

                        # Check Mid-Video Twist: ELIMINATION SHUTTER!
                        # Triggers the exact instant the 4th marble clears ELIM_RING (Ring 5 -> entering Ring 6)!
                        if t_elim < 0.0 and ri == ELIM_RING:
                            past_cut = np.where(ridx > ELIM_RING)[0]
                            if len(past_cut) >= 4:
                                t_elim = t
                                finalists = past_cut[:4].copy()
                                alive[:] = False
                                alive[finalists] = True
                                # Mark rings 0..ELIM_RING-1 cleared
                                for rr in range(ELIM_RING):
                                    if ring_all_clear_t[rr] < 0.0:
                                        ring_all_clear_t[rr] = t
                                if record_full:
                                    events.append((t, 6, -1, ELIM_RING, 0.0, 0.0, 1.0))
                else:
                    # 3) Elastic bounce off solid inner arc of ring ri
                    if rc >= r_out_wall:
                        nx, nz = -xk / rc, -zk / rc
                        x[k, 0] = -nx * r_out_wall
                        x[k, 1] = -nz * r_out_wall
                        vn = v[k, 0] * nx + v[k, 1] * nz
                        if vn < 0.0:
                            v[k, 0] -= 1.96 * vn * nx
                            v[k, 1] -= 1.96 * vn * nz
                            # Maintain lively, rhythmic speed envelope (prevents bottom stalling!)
                            tx, tz = -nz, nx
                            vt = v[k, 0] * tx + v[k, 1] * tz
                            # Subtle angular sweep kick when too radial near the bottom
                            if abs(vt) < 0.45:
                                sgn_t = 1.0 if (vt >= 0.0) else -1.0
                                if abs(vt) < 0.05:
                                    sgn_t = 1.0 if ((k + ri) % 2 == 0) else -1.0
                                v[k, 0] += tx * (0.42 * sgn_t)
                                v[k, 1] += tz * (0.42 * sgn_t)
                            tgt = 1.50 + 0.075 * ri
                            sp = math.hypot(v[k, 0], v[k, 1])
                            if sp > 1e-6:
                                new_sp = 0.60 * sp + 0.40 * tgt
                                sc_v = new_sp / sp
                                v[k, 0] *= sc_v
                                v[k, 1] *= sc_v
                            if record_full and hit_cd[k] <= 0.0 and abs(vn) > 0.28:
                                events.append((
                                    t, 0, k, ri,
                                    -nx * r_ring, -nz * r_ring,
                                    min(1.0, abs(vn) / 1.85),
                                ))
                                hit_cd[k] = 0.095

        # Record cleared inner rings when ALL surviving marbles are past them
        for rr in range(N_RINGS - 1):
            if ring_all_clear_t[rr] < 0.0 and np.all(ridx[alive] > rr):
                ring_all_clear_t[rr] = t

        # Snapshot standings at t = 10.0s to measure underdog comeback!
        if rank_at_10s is None and t >= 10.0:
            rank_at_10s = _rank_marbles(x, ridx, phi, alive)

    # Validate race completed cleanly with elimination & photo-finish candidate
    if t_win < 0.0 or winner < 0 or t_elim < 0.0 or finalists is None or rank_at_10s is None:
        return None

    # Runner-up & photo-finish margin
    if t_second > 0.0:
        dt_photo_sim = float(t_second - t_win)
    else:
        dt_photo_sim = 9.99

    # Lead changes count
    lead_changes = max(0, len(leader_hist) - 1)
    # 1-indexed rank of eventual winner at t = 10.0s (4, 5, or 6 = true underdog!)
    winner_rank_10s = int(np.where(rank_at_10s == winner)[0][0]) + 1

    # Check lip near-misses specifically at Ring 7 (ri=6) and Ring 9 (ri=8)
    nm_r7 = [nm for nm in nearmisses if nm[2] == 6 and nm[0] > t_elim + 1.8 and nm[0] < t_win - 2.2]
    nm_r9 = [nm for nm in nearmisses if nm[2] == 8 and nm[0] > t_elim + 3.0 and nm[0] < t_win - 1.4]
    # Prefer top-contender near-misses (especially ones not by the eventual winner, or letting winner surge past!)
    nm_r7_top = [nm for nm in nm_r7 if nm[5]] or nm_r7
    nm_r9_top = [nm for nm in nm_r9 if nm[5]] or nm_r9

    if not record_full:
        return dict(
            seed=seed,
            t_elim=float(t_elim),
            t_win=float(t_win),
            t_second=float(t_second),
            dt_photo_sim=dt_photo_sim,
            winner=int(winner),
            runner_up=int(runner_up),
            winner_rank_10s=winner_rank_10s,
            lead_changes=lead_changes,
            has_nm_r7=len(nm_r7_top) > 0,
            has_nm_r9=len(nm_r9_top) > 0,
            n_nm_r7=len(nm_r7_top),
            n_nm_r9=len(nm_r9_top),
            t_final_ring=float(t_final_ring),
        )

    # -----------------------------------------------------------------------
    # Build Time-Warped 60fps Video Arrays (~35.0s = 2,100 frames)
    # -----------------------------------------------------------------------
    raw_t_arr = np.array(raw_t, dtype=np.float64)
    raw_pos_arr = np.array(raw_pos, dtype=np.float64)
    raw_vel_arr = np.array(raw_vel, dtype=np.float64)
    raw_phi_arr = np.array(raw_phi, dtype=np.float64)
    raw_ridx_arr = np.array(raw_ridx, dtype=np.int16)
    raw_alive_arr = np.array(raw_alive, dtype=bool)
    raw_broken_arr = np.array(raw_broken, dtype=bool)
    raw_leader_arr = np.array(raw_leader, dtype=np.int16)

    # Pick the two showcase lip near-misses (Ring 7 and Ring 9)
    # Prefer a contending non-winner grazing the lip so our underdog surges past!
    def _pick_nm(cands: list[tuple[float, int, int, float, float, bool]], fallback_ri: int) -> tuple[float, int]:
        if cands:
            non_win = [c for c in cands if c[1] != winner]
            chosen = non_win[0] if non_win else cands[0]
            return float(chosen[0]), int(chosen[1])
        # Fallback: pick closest lip graze near fallback_ri
        any_c = [nm for nm in nearmisses if abs(nm[2] - fallback_ri) <= 1 and nm[0] > t_elim + 0.4]
        if any_c:
            return float(any_c[0][0]), int(any_c[0][1])
        return -1.0, -1

    t_nm1_sim, nm1_orb = _pick_nm(nm_r7_top, 6)
    t_nm2_sim, nm2_orb = _pick_nm(nm_r9_top, 8)

    # Build smooth slow-mo warp: video_t -> sim_t
    # Slow-mo window in sim time: [s_a, s_b] spanning approach -> photo-finish breakout!
    s_a = max(t_elim + 1.0, t_win - 0.72)
    s_b = min(raw_t_arr[-1] - 0.5, max(t_win + 0.18, t_second + 0.10 if t_second > 0 else t_win + 0.18))

    # Build dense mapping s -> v_time by integrating dv/ds = 1 / speed(s)
    s_grid = np.linspace(0.0, float(raw_t_arr[-1]), 20000)
    spd_grid = np.ones_like(s_grid)
    # Smooth cosine ramp down to 0.28x over 0.12s sim time, and ramp back up over 0.14s sim time
    ramp_in = 0.11
    ramp_out = 0.14
    for idx_g, sg in enumerate(s_grid):
        if s_a <= sg <= s_b:
            if sg < s_a + ramp_in:
                u = (sg - s_a) / ramp_in
                w = 0.5 - 0.5 * math.cos(math.pi * u)
            elif sg > s_b - ramp_out:
                u = (s_b - sg) / ramp_out
                w = 0.5 - 0.5 * math.cos(math.pi * u)
            else:
                w = 1.0
            spd = 1.0 - w * (1.0 - 0.28)
            # 120ms micro-breath extra tension dip right before winner breaks Ring 10!
            breath_d = (sg - (t_win - 0.025)) / 0.028
            spd -= 0.07 * math.exp(-breath_d * breath_d)
            spd_grid[idx_g] = max(0.20, spd)

    ds = s_grid[1] - s_grid[0]
    dv = ds / spd_grid
    v_grid = np.concatenate([[0.0], np.cumsum(0.5 * (dv[:-1] + dv[1:]))])

    def sim_to_video(ts: float) -> float:
        if ts < 0.0:
            return -1.0
        return float(np.interp(ts, s_grid, v_grid))

    t_elim_v = sim_to_video(t_elim)
    t_nm1_v = sim_to_video(t_nm1_sim)
    t_nm2_v = sim_to_video(t_nm2_sim)
    t_final_ring_v = sim_to_video(t_final_ring)
    t_slowmo_start_v = sim_to_video(s_a)
    t_slowmo_end_v = sim_to_video(s_b)
    t_win_v = sim_to_video(t_win)
    t_second_v = sim_to_video(t_second) if t_second > 0 else t_win_v + 0.18

    # Total video length: winner breakout + ~3.0s celebration, targeting ~35.0s (2,100 frames)
    total_v_s = min(float(v_grid[-1]) - 0.05, max(t_win_v + 2.40, min(35.0, t_win_v + 3.45)))
    n_frames = int(round(total_v_s * FPS))

    video_t = np.arange(n_frames, dtype=np.float64) / FPS
    sim_t = np.interp(video_t, v_grid, s_grid)
    time_scale = np.interp(sim_t, s_grid, spd_grid).astype(np.float32)

    # Interpolate continuous state (pos, vel, phi) and sample discrete state at each video frame
    pos_f = np.empty((n_frames, N_ORBS, 2), dtype=np.float32)
    vel_f = np.empty((n_frames, N_ORBS, 2), dtype=np.float32)
    phi_f = np.empty((n_frames, N_RINGS), dtype=np.float32)
    ridx_f = np.empty((n_frames, N_ORBS), dtype=np.int16)
    alive_f = np.empty((n_frames, N_ORBS), dtype=bool)
    broken_f = np.empty((n_frames, N_RINGS), dtype=bool)
    leader_f = np.empty(n_frames, dtype=np.int16)

    idx_float = np.clip(sim_t / HIST_DT, 0.0, len(raw_t_arr) - 1.0001)
    i0 = np.floor(idx_float).astype(np.int32)
    i1 = np.minimum(i0 + 1, len(raw_t_arr) - 1)
    frac = (idx_float - i0).astype(np.float64)

    for k in range(N_ORBS):
        for ax in range(2):
            pos_f[:, k, ax] = ((1.0 - frac) * raw_pos_arr[i0, k, ax] + frac * raw_pos_arr[i1, k, ax]).astype(np.float32)
            vel_f[:, k, ax] = ((1.0 - frac) * raw_vel_arr[i0, k, ax] + frac * raw_vel_arr[i1, k, ax]).astype(np.float32)
    for ri in range(N_RINGS):
        phi_f[:, ri] = ((1.0 - frac) * raw_phi_arr[i0, ri] + frac * raw_phi_arr[i1, ri]).astype(np.float32)

    ridx_f[:] = raw_ridx_arr[i0]
    alive_f[:] = raw_alive_arr[i0]
    broken_f[:] = raw_broken_arr[i0]
    leader_f[:] = raw_leader_arr[i0]

    # Map ring break & clear times to video time
    ring_break_v = np.array([sim_to_video(float(tb)) for tb in ring_break_t], dtype=np.float64)
    ring_clear_v = np.array([sim_to_video(float(tc)) for tc in ring_all_clear_t], dtype=np.float64)

    # Derived per-frame visual animation curves (radii, glow, ring_scale, ring_flash, shutters, HUD)
    radii_f = np.full((n_frames, N_ORBS), BALL_R, dtype=np.float32)
    glow_f = np.ones((n_frames, N_ORBS), dtype=np.float32)
    ring_scale_f = np.ones((n_frames, N_RINGS), dtype=np.float32)
    ring_flash_f = np.zeros((n_frames, N_RINGS), dtype=np.float32)
    ring_locked_f = np.zeros((n_frames, N_RINGS), dtype=bool)
    gate_open_f = np.zeros(n_frames, dtype=np.float32)
    shutter_close_f = np.zeros(n_frames, dtype=np.float32)
    rings_left_f = np.full(n_frames, N_RINGS, dtype=np.int16)
    progress_f = np.zeros(n_frames, dtype=np.float32)
    banner_id_f = np.zeros(n_frames, dtype=np.int16)
    banner_alpha_f = np.zeros(n_frames, dtype=np.float32)
    banner_orb_f = np.full(n_frames, -1, dtype=np.int16)

    # Smooth banner helper
    def _banner_env(tv: float, t0: float, dur: float, fade: float = 0.22) -> float:
        if t0 < 0.0 or tv < t0 or tv > t0 + dur:
            return 0.0
        if tv < t0 + fade:
            return (tv - t0) / fade
        if tv > t0 + dur - fade:
            return (t0 + dur - tv) / fade
        return 1.0

    for fr in range(n_frames):
        tv = float(video_t[fr])

        # Gate open curve at t = T_GATE (2.0s)
        if tv < T_GATE:
            gate_open_f[fr] = 0.0
            ring_locked_f[fr, 0] = True
        else:
            u_g = min(1.0, (tv - T_GATE) / 0.22)
            gate_open_f[fr] = 1.0 - (1.0 - u_g) ** 3

        # Elimination shutter curve at t = t_elim_v
        if tv >= t_elim_v:
            u_s = min(1.0, (tv - t_elim_v) / 0.18)
            shutter_close_f[fr] = 1.0 - (1.0 - u_s) ** 3
            ring_locked_f[fr, ELIM_RING] = True

        # Per-marble radii & glow
        for k in range(N_ORBS):
            if tv < T_GATE:
                # Subtle inviting pulse during "Pick your color before it opens"
                ph = 2.0 * math.pi * (1.25 * tv - k * 0.125)
                radii_f[fr, k] = BALL_R * (1.0 + 0.055 * math.sin(ph))
                glow_f[fr, k] = 1.05 + 0.22 * math.sin(ph)
            elif not alive_f[fr, k]:
                # Dim immediately on elimination, then shrink away smoothly with locked inner rings
                dt_e = max(0.0, tv - t_elim_v)
                glow_f[fr, k] = max(0.04, 0.35 * math.exp(-dt_e * 3.5))
                if dt_e > 0.95:
                    u_sh = min(1.0, (dt_e - 0.95) / 0.65)
                    radii_f[fr, k] = BALL_R * max(0.0, 1.0 - u_sh * u_sh)
            else:
                if k == winner and tv >= t_win_v:
                    u_w = min(1.0, (tv - t_win_v) / 0.45)
                    radii_f[fr, k] = BALL_R * (1.0 + 0.28 * (1.0 - (1.0 - u_w) ** 2))
                    glow_f[fr, k] = 1.2 + 1.45 * (1.0 - (1.0 - u_w) ** 2)
                else:
                    # Slight pulse boost for current leader
                    glow_f[fr, k] = 1.28 if k == int(leader_f[fr]) else 1.0

        # Per-ring flash & dissolve-scale
        for ri in range(N_RINGS):
            # Flash on leader breakthrough
            if ring_break_v[ri] > 0.0 and tv >= ring_break_v[ri]:
                dt_b = tv - ring_break_v[ri]
                ring_flash_f[fr, ri] = max(ring_flash_f[fr, ri], math.exp(-dt_b * 5.2))
            # Flash on gate unlock (Ring 0)
            if ri == 0 and tv >= T_GATE:
                ring_flash_f[fr, ri] = max(ring_flash_f[fr, ri], 0.85 * math.exp(-(tv - T_GATE) * 6.0))
            # Flash on elimination shutter (Ring ELIM_RING)
            if ri == ELIM_RING and tv >= t_elim_v:
                ring_flash_f[fr, ri] = max(ring_flash_f[fr, ri], 1.0 * math.exp(-(tv - t_elim_v) * 3.8))

            # Dissolve inner rings 0..ELIM_RING-1 smoothly once cleared / after elimination
            if ri < ELIM_RING:
                t_dis = ring_clear_v[ri] if ring_clear_v[ri] > 0 else t_elim_v
                if tv >= t_dis + 0.55:
                    u_d = min(1.0, (tv - (t_dis + 0.55)) / 0.55)
                    ring_scale_f[fr, ri] = max(0.0, 1.0 - u_d * u_d)
            # Outer rings gently bloom/recede after celebration peak so winner shines
            if tv >= t_win_v + 0.65:
                u_end = min(1.0, (tv - (t_win_v + 0.65)) / 0.90)
                if ri >= ELIM_RING:
                    ring_scale_f[fr, ri] = max(0.0, 1.0 - u_end * u_end * (0.45 + 0.08 * (ri - ELIM_RING)))

        # HUD counter (RINGS LEFT: 10 -> 01 -> 00) & continuous progress 0..1
        mx_r = int(ridx_f[fr, alive_f[fr]].max()) if np.any(alive_f[fr]) else N_RINGS
        rings_left_f[fr] = max(0, N_RINGS - mx_r)
        if tv < T_GATE:
            progress_f[fr] = 0.0
        else:
            # Smooth radial progress within leader's current ring
            lk = int(leader_f[fr])
            l_ri = int(ridx_f[fr, lk])
            if l_ri >= N_RINGS:
                progress_f[fr] = 1.0
            else:
                l_rc = math.hypot(float(pos_f[fr, lk, 0]), float(pos_f[fr, lk, 1]))
                r0_l = 0.0 if l_ri == 0 else float(R_RINGS[l_ri - 1])
                r1_l = float(R_RINGS[l_ri])
                sub_p = max(0.0, min(0.98, (l_rc - r0_l) / max(1e-4, r1_l - r0_l)))
                raw_p = (l_ri + sub_p) / float(N_RINGS)
                progress_f[fr] = max(progress_f[fr - 1] if fr > 0 else 0.0, min(1.0, raw_p))

        # Tension Banner priority state machine (zero overlap with chips in hud_encode!)
        # 4: PHOTO FINISH (highest priority during slow-mo!)
        a_pf = _banner_env(tv, t_slowmo_start_v, (t_win_v - t_slowmo_start_v) + 0.45, fade=0.18)
        # 1: 4 ELIMINATED — FINAL 4
        a_el = _banner_env(tv, t_elim_v, 2.30, fade=0.20)
        # 2: SO CLOSE! (near-misses at Ring 7 & Ring 9)
        a_nm1 = _banner_env(tv, t_nm1_v, 1.45, fade=0.16)
        a_nm2 = _banner_env(tv, t_nm2_v, 1.45, fade=0.16)
        # 3: FINAL RING (when leader enters Ring 10, before slow-mo)
        a_fr = _banner_env(tv, t_final_ring_v, max(0.8, min(1.9, t_slowmo_start_v - t_final_ring_v - 0.15)), fade=0.18)

        if a_pf > 0.02:
            banner_id_f[fr] = 4
            banner_alpha_f[fr] = a_pf
            banner_orb_f[fr] = winner
        elif a_el > 0.02:
            banner_id_f[fr] = 1
            banner_alpha_f[fr] = a_el
            banner_orb_f[fr] = -1
        elif a_nm2 > 0.02:
            banner_id_f[fr] = 2
            banner_alpha_f[fr] = a_nm2
            banner_orb_f[fr] = nm2_orb
        elif a_nm1 > 0.02:
            banner_id_f[fr] = 2
            banner_alpha_f[fr] = a_nm1
            banner_orb_f[fr] = nm1_orb
        elif a_fr > 0.02:
            banner_id_f[fr] = 3
            banner_alpha_f[fr] = a_fr
            banner_orb_f[fr] = int(leader_f[fr])

    # -----------------------------------------------------------------------
    # Remap All Events to Video Time + Add Slow-Mo Trigger Event
    # -----------------------------------------------------------------------
    v_events: list[tuple[float, int, int, int, float, float, float]] = []
    for (ts, kind, orb, ri, hx, hz, ev_v) in events:
        tv = sim_to_video(ts)
        if 0.0 <= tv <= total_v_s:
            v_events.append((tv, kind, orb, ri, hx, hz, ev_v))
    # Explicit slow-mo photo-finish event for heartbeat sub-ticks in sound.py
    v_events.append((t_slowmo_start_v, 7, winner, N_RINGS - 1, 0.0, 0.0, 1.0))
    v_events.sort(key=lambda e: e[0])

    # -----------------------------------------------------------------------
    # Build Shockwave Pool & Spark Pool (all in VIDEO time!)
    # -----------------------------------------------------------------------
    sw_t, sw_x, sw_z, sw_r0, sw_r1, sw_life, sw_col = [], [], [], [], [], [], []
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_c = [], [], [], [], [], [], [], []
    rng_fx = np.random.default_rng(seed + 7777)

    # Gate unlock shockwave at t = T_GATE
    sw_t.append(T_GATE); sw_x.append(0.0); sw_z.append(0.0)
    sw_r0.append(float(R_RINGS[0])); sw_r1.append(float(R_RINGS[0]) + 0.34)
    sw_life.append(0.55); sw_col.append(8)  # 8 = champagne gold

    # Elimination shutter shockwave at t = t_elim_v
    sw_t.append(t_elim_v); sw_x.append(0.0); sw_z.append(0.0)
    sw_r0.append(float(R_RINGS[ELIM_RING])); sw_r1.append(float(R_RINGS[ELIM_RING]) + 0.42)
    sw_life.append(0.75); sw_col.append(9)  # 9 = warm alert crimson-gold

    for (tv, kind, orb, ri, hx, hz, ev_v) in v_events:
        if kind == 3:
            # Leader ring breakthrough -> expanding golden shockwave + crisp sparks!
            sw_t.append(tv); sw_x.append(0.0); sw_z.append(0.0)
            r_start = float(R_RINGS[ri]) if 0 <= ri < N_RINGS else 0.5
            sw_r0.append(r_start); sw_r1.append(r_start + 0.28)
            sw_life.append(0.55); sw_col.append(8)
            # Localized marble-color impact ring right at breakout point
            sw_t.append(tv); sw_x.append(hx); sw_z.append(hz)
            sw_r0.append(0.03); sw_r1.append(0.24)
            sw_life.append(0.42); sw_col.append(orb if 0 <= orb < N_ORBS else 8)

            cnt = 18
            sa = rng_fx.uniform(0.0, 2.0 * math.pi, cnt)
            spd = rng_fx.uniform(0.35, 1.05, cnt)
            sp_t.append(np.full(cnt, tv))
            sp_x.append(np.full(cnt, hx)); sp_z.append(np.full(cnt, hz))
            sp_vx.append(spd * np.cos(sa)); sp_vz.append(spd * np.sin(sa))
            sp_r.append(rng_fx.uniform(0.005, 0.011, cnt))
            sp_life.append(rng_fx.uniform(0.28, 0.55, cnt))
            sp_c.append(np.where(rng_fx.uniform(0, 1, cnt) < 0.55, orb, 8).astype(np.int16))

        elif kind == 4:
            # Lip near-miss -> sharp localized flash ring + metallic deflection sparks!
            sw_t.append(tv); sw_x.append(hx); sw_z.append(hz)
            sw_r0.append(0.025); sw_r1.append(0.22)
            sw_life.append(0.38); sw_col.append(orb if 0 <= orb < N_ORBS else 8)

            cnt = 22
            sa = rng_fx.uniform(0.0, 2.0 * math.pi, cnt)
            spd = rng_fx.uniform(0.45, 1.25, cnt)
            sp_t.append(np.full(cnt, tv))
            sp_x.append(np.full(cnt, hx)); sp_z.append(np.full(cnt, hz))
            sp_vx.append(spd * np.cos(sa)); sp_vz.append(spd * np.sin(sa))
            sp_r.append(rng_fx.uniform(0.005, 0.012, cnt))
            sp_life.append(rng_fx.uniform(0.30, 0.62, cnt))
            sp_c.append(np.where(rng_fx.uniform(0, 1, cnt) < 0.45, orb, 8).astype(np.int16))

        elif kind == 0 and ev_v > 0.58:
            # Subtle micro-sparks on harder ring bounces
            cnt = 4
            sa = rng_fx.uniform(0.0, 2.0 * math.pi, cnt)
            spd = rng_fx.uniform(0.18, 0.55, cnt)
            sp_t.append(np.full(cnt, tv))
            sp_x.append(np.full(cnt, hx)); sp_z.append(np.full(cnt, hz))
            sp_vx.append(spd * np.cos(sa)); sp_vz.append(spd * np.sin(sa))
            sp_r.append(rng_fx.uniform(0.004, 0.007, cnt))
            sp_life.append(rng_fx.uniform(0.14, 0.28, cnt))
            sp_c.append(np.full(cnt, orb if 0 <= orb < N_ORBS else 8, dtype=np.int16))

        elif kind == 6:
            # Elimination shutter ring sparks around Ring 5 perimeter
            cnt = 48
            angs = np.linspace(0.0, 2.0 * math.pi, cnt, endpoint=False)
            rr = float(R_RINGS[ELIM_RING])
            spd = rng_fx.uniform(0.25, 0.85, cnt)
            sp_t.append(np.full(cnt, tv))
            sp_x.append(rr * np.cos(angs)); sp_z.append(rr * np.sin(angs))
            sp_vx.append(spd * np.cos(angs + rng_fx.uniform(-0.3, 0.3, cnt)))
            sp_vz.append(spd * np.sin(angs + rng_fx.uniform(-0.3, 0.3, cnt)))
            sp_r.append(rng_fx.uniform(0.006, 0.012, cnt))
            sp_life.append(rng_fx.uniform(0.45, 0.85, cnt))
            sp_c.append(np.full(cnt, 8, dtype=np.int16))

        elif kind == 8:
            # WINNER RING 10 BREAKOUT -> triple golden shockwave + radiant 260-spark explosion!
            for off_t, r0_s, r1_s, lf, col_s in (
                (0.00, 0.04, 0.55, 0.72, orb),
                (0.04, float(R_RINGS[-1]), float(R_RINGS[-1]) + 0.40, 0.85, 8),
                (0.16, 0.08, 0.75, 0.90, 8),
            ):
                sw_t.append(tv + off_t)
                sw_x.append(hx if r0_s < 0.5 else 0.0)
                sw_z.append(hz if r0_s < 0.5 else 0.0)
                sw_r0.append(r0_s); sw_r1.append(r1_s)
                sw_life.append(lf); sw_col.append(col_s)

            cnt = 260
            sa = rng_fx.uniform(0.0, 2.0 * math.pi, cnt)
            spd = rng_fx.uniform(0.28, 1.95, cnt)
            sp_t.append(np.full(cnt, tv))
            sp_x.append(np.full(cnt, hx)); sp_z.append(np.full(cnt, hz))
            sp_vx.append(spd * np.cos(sa)); sp_vz.append(spd * np.sin(sa))
            sp_r.append(rng_fx.uniform(0.006, 0.017, cnt))
            sp_life.append(rng_fx.uniform(0.75, 1.85, cnt))
            # 55% radiant champagne gold, 45% winner jewel color
            sp_c.append(np.where(rng_fx.uniform(0, 1, cnt) < 0.45, orb, 8).astype(np.int16))

    # 6 Hero Stills covering the entire narrative arc!
    def _v_to_f(tv: float) -> int:
        return int(np.clip(round(tv * FPS), 0, n_frames - 1))

    nm_hero_t = t_nm2_v if t_nm2_v > 0 else (t_nm1_v if t_nm1_v > 0 else t_elim_v + 6.0)
    hero_stills = np.array([
        _v_to_f(0.80),                    # 0: Tribal Lock-In (all 8 marbles inside locked Ring 1)
        _v_to_f(min(t_elim_v - 2.0, 6.5)),# 1: Early Pack Escape across inner rings
        _v_to_f(t_elim_v + 0.14),         # 2: Elimination Shutter Twist ("4 ELIMINATED — FINAL 4")
        _v_to_f(nm_hero_t + 0.06),        # 3: Lip Near-Miss ("SO CLOSE!")
        _v_to_f(t_win_v - 0.14),          # 4: Slow-Mo Photo-Finish ("PHOTO FINISH")
        _v_to_f(t_win_v + 0.35),          # 5: Victory Golden Spark Explosion ("<COLOR> WINS!")
    ], dtype=np.int32)

    ev_arr_t = np.array([e[0] for e in v_events], dtype=np.float32)
    ev_arr_kind = np.array([e[1] for e in v_events], dtype=np.int16)
    ev_arr_orb = np.array([e[2] for e in v_events], dtype=np.int16)
    ev_arr_ring = np.array([e[3] for e in v_events], dtype=np.int16)
    ev_arr_x = np.array([e[4] for e in v_events], dtype=np.float32)
    ev_arr_z = np.array([e[5] for e in v_events], dtype=np.float32)
    ev_arr_vel = np.array([e[6] for e in v_events], dtype=np.float32)

    return dict(
        fps=np.int32(FPS),
        n_frames=np.int32(n_frames),
        n_orbs=np.int32(N_ORBS),
        n_rings=np.int32(N_RINGS),
        names=np.array(NAMES),
        short_names=np.array(SHORT_NAMES),
        orb_hex=np.array(ORB_HEX),
        orb_rgb=ORB_RGB,
        r_rings=R_RINGS,
        ring_wall=np.float32(RING_WALL),
        gap_deg=GAP_DEG,
        gap_half=GAP_HALF,
        ball_r=np.float32(BALL_R),
        seed=np.int32(seed),
        # Narrative timestamps (video time, seconds)
        t_gate=np.float32(T_GATE),
        t_elim=np.float32(t_elim_v),
        elim_ring=np.int32(ELIM_RING),
        t_nearmiss_1=np.float32(t_nm1_v),
        nearmiss_1_orb=np.int32(nm1_orb),
        t_nearmiss_2=np.float32(t_nm2_v),
        nearmiss_2_orb=np.int32(nm2_orb),
        t_final_ring=np.float32(t_final_ring_v),
        t_slowmo_start=np.float32(t_slowmo_start_v),
        t_slowmo_end=np.float32(t_slowmo_end_v),
        t_win=np.float32(t_win_v),
        t_second=np.float32(t_second_v),
        dt_photo_sim=np.float32(dt_photo_sim),
        winner=np.int32(winner),
        runner_up=np.int32(runner_up),
        underdog_rank_10s=np.int32(winner_rank_10s),
        lead_changes=np.int32(lead_changes),
        finalists=finalists.astype(np.int32),
        # Per-frame 60fps trajectories & state
        video_t=video_t.astype(np.float32),
        sim_t=sim_t.astype(np.float32),
        time_scale=time_scale,
        pos=pos_f,
        vel=vel_f,
        radii=radii_f,
        alive=alive_f,
        glow=glow_f,
        ridx=ridx_f,
        phi=phi_f,
        ring_broken=broken_f,
        ring_flash=ring_flash_f,
        ring_scale=ring_scale_f,
        ring_locked=ring_locked_f,
        gate_open=gate_open_f,
        shutter_close=shutter_close_f,
        leader=leader_f,
        rings_left=rings_left_f,
        progress=progress_f,
        banner_id=banner_id_f,
        banner_alpha=banner_alpha_f,
        banner_orb=banner_orb_f,
        # Shockwaves & sparks (video time)
        sw_t=np.array(sw_t, dtype=np.float32),
        sw_x=np.array(sw_x, dtype=np.float32),
        sw_z=np.array(sw_z, dtype=np.float32),
        sw_r0=np.array(sw_r0, dtype=np.float32),
        sw_r1=np.array(sw_r1, dtype=np.float32),
        sw_life=np.array(sw_life, dtype=np.float32),
        sw_col=np.array(sw_col, dtype=np.int16),
        sp_t=np.concatenate(sp_t).astype(np.float32) if sp_t else np.zeros(0, np.float32),
        sp_x=np.concatenate(sp_x).astype(np.float32) if sp_x else np.zeros(0, np.float32),
        sp_z=np.concatenate(sp_z).astype(np.float32) if sp_z else np.zeros(0, np.float32),
        sp_vx=np.concatenate(sp_vx).astype(np.float32) if sp_vx else np.zeros(0, np.float32),
        sp_vz=np.concatenate(sp_vz).astype(np.float32) if sp_vz else np.zeros(0, np.float32),
        sp_r=np.concatenate(sp_r).astype(np.float32) if sp_r else np.zeros(0, np.float32),
        sp_life=np.concatenate(sp_life).astype(np.float32) if sp_life else np.zeros(0, np.float32),
        sp_c=np.concatenate(sp_c).astype(np.int16) if sp_c else np.zeros(0, np.int16),
        # Audio & physics event log (video time)
        ev_t=ev_arr_t,
        ev_kind=ev_arr_kind,
        ev_orb=ev_arr_orb,
        ev_ring=ev_arr_ring,
        ev_x=ev_arr_x,
        ev_z=ev_arr_z,
        ev_vel=ev_arr_vel,
        hero_stills=hero_stills,
    )


def _screen_worker(seed: int) -> Optional[dict]:
    return simulate_race(seed, record_full=False)


def score_candidate(m: dict) -> float:
    """Score a Monte Carlo seed on all viral retention drama criteria."""
    tw = m["t_win"]          # sim time (video time adds ~1.5s from slow-mo -> target tw ~ 28.5..31.5s)
    te = m["t_elim"]         # target ~ 12.0..15.5s
    dt12 = m["dt_photo_sim"] # target < 0.18s (ideal ~ 0.04..0.11s)
    lc = m["lead_changes"]   # target >= 3
    ur = m["winner_rank_10s"]# target 4, 5, or 6 (early underdog!)

    # Hard gates for finish window, lead changes, photo finish
    if not (26.5 <= tw <= 32.8):
        return -1e9
    if lc < 3:
        return -1e9
    if dt12 > 0.18:
        return -1e9

    score = 0.0
    # 1) Total timing sweet spot (t_win_sim ~ 30.8s -> t_win_video ~ 32.4s -> total ~ 34.8..35.2s = ~2100f!)
    score -= abs(tw - 30.8) * 3.5
    if 29.2 <= tw <= 31.8:
        score += 22.0

    # 2) Elimination twist timing (~13.5s, ~40% progress)
    score -= abs(te - 13.5) * 2.2
    if 11.8 <= te <= 15.2:
        score += 12.0

    # 3) Photo-finish closeness (< 0.18s required; 0.03..0.09s jaw-dropping!)
    score += 25.0 + (0.18 - dt12) * 90.0
    if 0.03 <= dt12 <= 0.10:
        score += 18.0

    # 4) Early underdog comeback (4th-6th place at 10s wins!)
    if ur in (4, 5, 6):
        score += 40.0 + (3.0 if ur in (5, 6) else 0.0)
    elif ur in (3, 7):
        score += 5.0
    else:
        score -= 22.0

    # 5) Lead changes (>= 3)
    score += min(lc, 8) * 3.5

    # 6) Real physical lip near-misses at Rings 7 (ri=6) and 9 (ri=8)
    if m["has_nm_r7"]:
        score += 26.0
    if m["has_nm_r9"]:
        score += 26.0

    # 7) Bonus for vibrant non-gold jewel upset winner (Cyan/Rose/Mint/Violet/Coral/Azure)
    if m["winner"] in (1, 2, 3, 4, 5, 6):
        score += 4.0

    return score


def hunt_drama_seed(n_seeds: int = 800, seed_start: int = 1001) -> dict:
    """Parallel Monte Carlo drama-seed hunt across CPU cores."""
    seeds = list(range(seed_start, seed_start + n_seeds))
    workers = max(1, min(12, os.cpu_count() or 4))
    best_score = -1e18
    best_meta: Optional[dict] = None
    valid_count = 0
    photo_count = 0
    perfect_count = 0
    t_wins_all: list[float] = []
    t_elims_all: list[float] = []
    nm7_cnt = 0
    nm9_cnt = 0

    with ProcessPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(_screen_worker, seeds, chunksize=8):
            if res is None:
                continue
            valid_count += 1
            t_wins_all.append(res["t_win"])
            t_elims_all.append(res["t_elim"])
            if res["has_nm_r7"]:
                nm7_cnt += 1
            if res["has_nm_r9"]:
                nm9_cnt += 1
            if res["dt_photo_sim"] < 0.18:
                photo_count += 1
            sc = score_candidate(res)
            if (
                27.5 <= res["t_win"] <= 31.8
                and res["lead_changes"] >= 3
                and res["winner_rank_10s"] in (4, 5, 6)
                and res["dt_photo_sim"] < 0.18
                and res["has_nm_r7"]
                and res["has_nm_r9"]
            ):
                perfect_count += 1
            if sc > best_score:
                best_score = sc
                best_meta = res

    assert best_meta is not None, "Monte Carlo hunt failed to find any valid race seed!"
    med_te = float(np.median(t_elims_all)) if t_elims_all else 0.0
    med_tw = float(np.median(t_wins_all)) if t_wins_all else 0.0
    print(
        f"[hunt] scanned {n_seeds} seeds ({workers} workers): valid={valid_count}, "
        f"med_elim={med_te:.2f}s, med_win={med_tw:.2f}s, nm7={nm7_cnt}, nm9={nm9_cnt}, "
        f"photo<0.18s={photo_count}, all-criteria={perfect_count} | best_score={best_score:.1f}",
        flush=True,
    )
    print(
        f"[hunt] selected seed={best_meta['seed']}: winner={NAMES[best_meta['winner']]} "
        f"(rank@10s=#{best_meta['winner_rank_10s']}), runner_up={NAMES[best_meta['runner_up']]}, "
        f"t_elim={best_meta['t_elim']:.2f}s, t_win_sim={best_meta['t_win']:.2f}s, "
        f"dt_photo={best_meta['dt_photo_sim']:.3f}s, lead_changes={best_meta['lead_changes']}, "
        f"nm_r7={best_meta['n_nm_r7']}, nm_r9={best_meta['n_nm_r9']}",
        flush=True,
    )
    full = simulate_race(best_meta["seed"], record_full=True)
    assert full is not None
    return full


def main() -> None:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/race_2d/sim.npz")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    fixed_seed: Optional[int] = None
    n_seeds = 600
    args = sys.argv[2:]
    i = 0
    while i < len(args):
        if args[i] == "--seed" and i + 1 < len(args):
            fixed_seed = int(args[i + 1])
            i += 2
        else:
            n_seeds = int(args[i])
            i += 1

    if fixed_seed is not None:
        data = simulate_race(fixed_seed, record_full=True)
        assert data is not None, f"Fixed seed {fixed_seed} did not produce a valid race!"
    else:
        data = hunt_drama_seed(n_seeds=n_seeds)
    np.savez_compressed(str(out_path), **data)

    nf = int(data["n_frames"])
    print(
        f"[sim] saved {out_path} ({nf} frames = {nf / FPS:.2f}s @ {FPS}fps) | "
        f"winner={NAMES[int(data['winner'])]} (#{int(data['underdog_rank_10s'])} @ 10s) vs "
        f"{NAMES[int(data['runner_up'])]} (dt={float(data['dt_photo_sim']):.3f}s sim) | "
        f"t_gate={float(data['t_gate']):.2f}s, t_elim={float(data['t_elim']):.2f}s, "
        f"nm1={float(data['t_nearmiss_1']):.2f}s ({NAMES[int(data['nearmiss_1_orb'])] if int(data['nearmiss_1_orb']) >= 0 else '-'}), "
        f"nm2={float(data['t_nearmiss_2']):.2f}s ({NAMES[int(data['nearmiss_2_orb'])] if int(data['nearmiss_2_orb']) >= 0 else '-'}), "
        f"slowmo={float(data['t_slowmo_start']):.2f}..{float(data['t_slowmo_end']):.2f}s, "
        f"t_win={float(data['t_win']):.2f}s | "
        f"events={len(data['ev_t'])}, shockwaves={len(data['sw_t'])}, sparks={len(data['sp_t'])} | "
        f"hero_stills={data['hero_stills'].tolist()}",
        flush=True,
    )


if __name__ == "__main__":
    main()
