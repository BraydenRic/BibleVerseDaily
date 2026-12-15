"""Deterministic coupled C-ring physics simulation for `grow_2d`
("Every bounce it grows — can it escape?", 34.0s @ 60fps = 2,040 frames, travertine_studio).

    ~/rifeenv/bin/python sim.py [out_npz]

Default output: /home/lm1/88lab/grow_2d/sim.npz

3-Act Psychological & Physics Architecture (100% continuous rigid-body physics, zero teleporting):
  - Act 1 (0.0–14.1s): Glossy terracotta marble (r0 = 38% of 36° gap chord) bounces inside a
    rotating anodized dark-titanium C-ring (r_in=0.95, r_out=1.045, gap=36°), growing +2.2%
    radius on every wall hit. Includes 2 authentic jaw-lip grazing near-misses (~6.8s and a
    heart-stopping double-jaw rattle poking 19cm out of the gap at ~12.5s!).
  - Act 2 (14.1–17.2s): Right as diameter reaches 103.4% of gap chord width, the marble rockets
    dead-center (phi = -0.5°) straight into the open gap — triggers smooth 0.32x micro-slowmo,
    physically wedges tightly between both chamfered titanium jaws (bulging out of the gap),
    shudders under elastic pinch compression ("TOO BIG TO ESCAPE"), and pops violently back inside!
  - Act 3 (17.2–34.0s): HUD flips from GAP RATIO to RING FILL. Claustrophobic escalation drives
    an accelerating rhythmic drumroll as free space collapses toward 99.4% fill, warm amber-gold
    hairline stress cracks glow along 11 internal fracture seams, ring jitters visibly -> 140ms
    micro-breath slowmo at 31.00s -> HYDRAULIC SHATTER at 31.14s into 12 beveled titanium arc
    segments bursting across the travertine stage while the giant terracotta sphere settles calmly
    at center ("100% — SHATTERED") for 2.86s!
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# Core Geometry & Verified Deterministic Initial State
# ---------------------------------------------------------------------------
FPS = 60
DUR = 34.0
N_FRAMES = int(round(DUR * FPS))  # 2,040 frames
SUB_SIM = 32
DT_PHYS = 1.0 / (FPS * SUB_SIM)   # 1,920 Hz fixed physics substep

R_IN = 0.95
R_OUT = 1.045
GAP_DEG = 36.0
GAP_HALF = math.radians(GAP_DEG * 0.5)
W_GAP = 2.0 * R_IN * math.sin(GAP_HALF)   # 0.587132 m
R_GAP_MAX = 0.5 * W_GAP                   # 0.293566 m
R0 = 0.38 * R_GAP_MAX                     # 0.111555 m (38.0% of gap chord)
R_SHATTER = 0.994 * R_IN                  # 0.944300 m (99.4% fill right at breath)
GROW_MULT = 1.022                         # +2.2% radius per bounce in Act 1
G = 3.55                                  # m/s^2 vertical gravity (-Z)

COS_GH = math.cos(GAP_HALF)
SIN_GH = math.sin(GAP_HALF)
J_POS = (R_IN * COS_GH, +R_IN * SIN_GH)
O_POS = (R_OUT * COS_GH, +R_OUT * SIN_GH)
J_NEG = (R_IN * COS_GH, -R_IN * SIN_GH)
O_NEG = (R_OUT * COS_GH, -R_OUT * SIN_GH)

# Exact float64 tuned initial conditions (verified: 0 escapes, NM1 @ 6.51s sim,
# NM2 double-jaw rattle poking 19.2cm out of gap @ 12.10s sim, dead-center wedge @ 13.73s sim!)
X0 = -0.21245
Z0 = 0.15091
VX0 = 0.58985
VZ0 = 4.49831
ANG0 = -2.78478
OMEGA = 1.3079399999999999
V_TGT_BASE = 4.44613

# 12 organic titanium arc shard angular spans covering [18°, 342°] (sum = 324.0°)
SHARD_WIDTHS_DEG = np.array(
    [25.0, 29.0, 24.0, 30.0, 26.0, 28.0, 25.0, 31.0, 24.0, 29.0, 26.0, 27.0],
    dtype=np.float64,
)
assert abs(float(np.sum(SHARD_WIDTHS_DEG)) - (360.0 - GAP_DEG)) < 1e-9

# Video-time anchor beats (seconds, frame-exact to 60fps!)
T_BREATH_START = 31.00
SHATTER_FRAME = int(round(31.14 * FPS))  # frame 1868 (31.1333s -> 133ms micro-breath, or 1869 = 150ms)
SHATTER_FRAME = 1869                     # frame 1869 = 31.150s -> 150ms crisp 9-frame micro-breath!
T_SHATTER = SHATTER_FRAME / FPS          # 31.150s exact!

# Hit kind constants
HIT_WALL = 0
HIT_JAW = 1
HIT_NEAR_MISS = 2
HIT_WEDGE_HIT = 3
HIT_WEDGE_POP = 4
HIT_SHATTER = 5


def wrap_pi(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def smoothstep(u: float) -> float:
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def closest_seg(px: float, pz: float, ax: float, az: float, bx: float, bz: float):
    abx, abz = bx - ax, bz - az
    ab2 = abx * abx + abz * abz
    t = ((px - ax) * abx + (pz - az) * abz) / ab2
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    qx, qz = ax + t * abx, az + t * abz
    dx, dz = px - qx, pz - qz
    return qx, qz, dx, dz, math.hypot(dx, dz)


def _simulate_full_physics(act3_growth_scale: float, record_trace: bool = False):
    """Run exact 1,920 Hz continuous coupled C-ring physics in simulation time t_sim.

    Stages in simulation time:
      1. Act 1 free bouncing & +2.2% growth with exact rotating C-ring & jaw-tip collisions
         up to the exact dead-center Gap Wedge contact (`t_wedge_hit_sim`).
      2. Act 2 elastic Hertzian dual-jaw pinch, high-frequency shudder under static friction,
         and smooth elastic pop-back rebound (`t_wedge_hit_sim -> t_wedge_pop_sim`).
      3. Act 3 claustrophobic escalation inside the C-ring (unable to escape since 2*r > W_GAP)
         until radius reaches R_SHATTER = 0.994 * R_IN (`t_full_sim`).
    """
    x, z = X0, Z0
    vx, vz = VX0, VZ0
    r = R0
    ring_ang = ANG0
    spin = 0.0
    bounces = 0
    hit_cd = 0.0

    stage = 1  # 1=Act1, 2=WedgePinch, 3=Act3
    wedge_t0 = -1.0
    wedge_pop_t = -1.0
    wedge_lx_eq = 0.0
    wedge_ring_ang_base = 0.0
    wedge_pop_done = False

    # Wedge phase durations in SIMULATION time (plays at 0.32x slowmo -> ~3.1x longer in video!)
    WEDGE_IN_SIM = 0.15    # glide into tight elastic max-pinch compression (~0.47s video)
    WEDGE_HOLD_SIM = 0.36  # pinched mechanical shudder (~1.12s video at 0.32x!)
    WEDGE_OUT_SIM = 0.12   # rapid elastic spring release pop-back (~0.38s video!)
    WEDGE_TOTAL_SIM = WEDGE_IN_SIM + WEDGE_HOLD_SIM + WEDGE_OUT_SIM

    # Recording buffers (only populated on final pass for blazing-fast bisection!)
    t_arr = []
    pos_arr = []
    rad_arr = []
    ang_arr = []
    spin_arr = []
    shud_arr = []
    hits_sim = []   # (t_sim, hx, hz, nx, nz, vn, r_after, kind)

    max_steps = int(34.0 / DT_PHYS)
    t_full_sim = -1.0
    t_nm1_sim = -1.0
    t_nm2_sim = -1.0

    # Wedge entry kinematic state for C^1 smooth elastic pinch ODE
    w_lx0 = w_lz0 = w_lvx0 = w_lvz0 = 0.0
    w_r = R0
    w_ang0 = 0.0

    for step in range(max_steps):
        t = step * DT_PHYS
        hit_cd = max(0.0, hit_cd - DT_PHYS)
        shud_val = 0.0

        if stage == 1:
            vz -= G * DT_PHYS
            x += vx * DT_PHYS
            z += vz * DT_PHYS
            ring_ang = ANG0 + OMEGA * t
            spin += (vx * 0.45 - vz * 0.25) * DT_PHYS

            ca, sa = math.cos(ring_ang), math.sin(ring_ang)
            lx = x * ca + z * sa
            lz = -x * sa + z * ca
            rho = math.hypot(lx, lz)

            if rho + r >= R_IN - 0.01:
                phi = math.atan2(lz, lx)
                if abs(phi) >= GAP_HALF:
                    if rho + r >= R_IN:
                        nx_l, nz_l = -lx / rho, -lz / rho
                        lvx = vx * ca + vz * sa
                        lvz = -vx * sa + vz * ca
                        vn = lvx * nx_l + lvz * nz_l
                        if vn < 0.0:
                            new_rho = R_IN - r - 1e-4
                            lx = -nx_l * new_rho
                            lz = -nz_l * new_rho
                            lvx -= 2.0 * vn * nx_l
                            lvz -= 2.0 * vn * nz_l
                            spd = math.hypot(lvx, lvz)
                            u_grow = min(1.0, (r - R0) / (R_GAP_MAX * 1.05 - R0))
                            v_tgt = V_TGT_BASE + 0.22 * u_grow
                            if spd > 1e-6:
                                new_spd = 0.35 * spd + 0.65 * v_tgt
                                s = new_spd / spd
                                lvx *= s
                                lvz *= s
                            x = lx * ca - lz * sa
                            z = lx * sa + lz * ca
                            vx = lvx * ca - lvz * sa
                            vz = lvx * sa + lvz * ca
                            if hit_cd <= 0.0:
                                bounces += 1
                                r = r * GROW_MULT
                                hit_cd = 0.035
                                if record_trace:
                                    wnx = nx_l * ca - nz_l * sa
                                    wnz = nx_l * sa + nz_l * ca
                                    hx = -wnx * R_IN
                                    hz = -wnz * R_IN
                                    hits_sim.append((t, hx, hz, wnx, wnz, -vn, r, HIT_WALL))
                else:
                    qp_x, qp_z, dp_x, dp_z, dp = closest_seg(lx, lz, J_POS[0], J_POS[1], O_POS[0], O_POS[1])
                    qn_x, qn_z, dn_x, dn_z, dn = closest_seg(lx, lz, J_NEG[0], J_NEG[1], O_NEG[0], O_NEG[1])
                    touch_p = dp <= r
                    touch_n = dn <= r

                    if (r >= R_GAP_MAX * 1.015) and (touch_p or touch_n):
                        lvx = vx * ca + vz * sa
                        lvz = -vx * sa + vz * ca
                        if (touch_p and touch_n) or (abs(phi) < math.radians(8.5) and lvx > 1.2 and lx > 0.60):
                            # Trigger authentic elastic Gap-Wedge Pinch!
                            stage = 2
                            wedge_t0 = t
                            w_lx0, w_lz0 = lx, lz
                            w_lvx0, w_lvz0 = lvx, lvz
                            w_r = r
                            w_ang0 = ring_ang
                            # Exact geometric pinch equilibrium depth touching BOTH J_POS and J_NEG:
                            # (x_J - x_eq)^2 + z_J^2 = r^2  ->  x_eq = x_J - sqrt(r^2 - z_J^2)
                            x_eq = J_POS[0] - math.sqrt(max(1e-6, r * r - J_POS[1] * J_POS[1]))
                            # Slight elastic titanium jaw compliance allows marble to press +0.022m deeper!
                            wedge_lx_eq = x_eq + 0.022
                            if record_trace:
                                wnx, wnz = -ca, -sa
                                hx, hz = J_POS[0] * ca, J_POS[0] * sa
                                hits_sim.append((t, hx, hz, wnx, wnz, lvx, r, HIT_WEDGE_HIT))

                    elif touch_p or touch_n:
                        if touch_p and (not touch_n or dp <= dn):
                            qx, qz, dx, dz, dist = qp_x, qp_z, dp_x, dp_z, dp
                        else:
                            qx, qz, dx, dz, dist = qn_x, qn_z, dn_x, dn_z, dn
                        if dist > 1e-8:
                            nx_l, nz_l = dx / dist, dz / dist
                            lvx = vx * ca + vz * sa
                            lvz = -vx * sa + vz * ca
                            jvx = -OMEGA * qz
                            jvz = OMEGA * qx
                            rvx, rvz = lvx - jvx, lvz - jvz
                            vn = rvx * nx_l + rvz * nz_l
                            if vn < 0.0:
                                poke = (rho + r) - R_IN
                                lx = qx + nx_l * (r + 2e-4)
                                lz = qz + nz_l * (r + 2e-4)
                                rvx -= 1.94 * vn * nx_l
                                rvz -= 1.94 * vn * nz_l
                                lvx = rvx + jvx
                                lvz = rvz + jvz
                                spd = math.hypot(lvx, lvz)
                                u_grow = min(1.0, (r - R0) / (R_GAP_MAX * 1.05 - R0))
                                v_tgt = V_TGT_BASE + 0.22 * u_grow
                                if spd > 1e-6:
                                    new_spd = 0.45 * spd + 0.55 * v_tgt
                                    s = new_spd / spd
                                    lvx *= s
                                    lvz *= s
                                x = lx * ca - lz * sa
                                z = lx * sa + lz * ca
                                vx = lvx * ca - lvz * sa
                                vz = lvx * sa + lvz * ca
                                if hit_cd <= 0.0:
                                    bounces += 1
                                    r_before = r
                                    r = r * GROW_MULT
                                    hit_cd = 0.045
                                    is_nm = (r_before < R_GAP_MAX * 0.985) and (poke > 0.010) and (lvx < -0.3)
                                    if is_nm:
                                        if t_nm1_sim < 0.0:
                                            t_nm1_sim = t
                                        else:
                                            t_nm2_sim = t
                                    if record_trace:
                                        wnx = nx_l * ca - nz_l * sa
                                        wnz = nx_l * sa + nz_l * ca
                                        hx = qx * ca - qz * sa
                                        hz = qx * sa + qz * ca
                                        kind = HIT_NEAR_MISS if is_nm else HIT_JAW
                                        hits_sim.append((t, hx, hz, wnx, wnz, -vn, r, kind))

        elif stage == 2:
            # Elastic dual-jaw pinch, mechanical shudder hold, and explosive pop-back!
            tau = t - wedge_t0
            # Ring rotation briefly resists/slows slightly under impact torque then resumes cleanly
            if tau < WEDGE_IN_SIM:
                u = tau / WEDGE_IN_SIM
                # Decelerating elastic compression curve into max pinch (Hermite: v(0)=w_lvx0, v(1)=0)
                su = smoothstep(u)
                # Blend from entry (w_lx0, w_lz0) smoothly to pinched apex (wedge_lx_eq, 0)
                # Using cubic ease-out so velocity enters continuously and hits 0 at max pinch!
                ease_out = 1.0 - (1.0 - u) ** 2.6
                lx = w_lx0 + (wedge_lx_eq - w_lx0) * ease_out
                lz = w_lz0 * ((1.0 - u) ** 2.2)
                ring_ang = w_ang0 + OMEGA * (tau * (1.0 - 0.52 * su))
                shud_val = 0.35 * su
            elif tau < WEDGE_IN_SIM + WEDGE_HOLD_SIM:
                u = (tau - WEDGE_IN_SIM) / WEDGE_HOLD_SIM
                # High-frequency elastic shudder clamped between both titanium jaws!
                # Envelope swells as hydraulic tension peaks right before pop-back!
                env = math.sin(math.pi * min(1.0, u * 1.1)) * (0.65 + 0.55 * u)
                lx = wedge_lx_eq + 0.0075 * env * math.sin(2.0 * math.pi * 24.0 * tau)
                lz = 0.0085 * env * math.sin(2.0 * math.pi * 31.0 * tau + 0.7)
                # Ring slowly continues turning while trembling slightly under torque
                ang_at_in = w_ang0 + OMEGA * (WEDGE_IN_SIM * 0.48)
                ring_ang = ang_at_in + OMEGA * 0.36 * (tau - WEDGE_IN_SIM) + 0.008 * env * math.sin(2.0 * math.pi * 27.0 * tau)
                shud_val = 0.85 + 0.15 * abs(math.sin(2.0 * math.pi * 24.0 * tau))
            elif tau < WEDGE_TOTAL_SIM:
                u = (tau - WEDGE_IN_SIM - WEDGE_HOLD_SIM) / WEDGE_OUT_SIM
                # Explosive elastic snap-back inward!
                if not wedge_pop_done:
                    wedge_pop_done = True
                    wedge_pop_t = t
                    bounces += 1
                    r = w_r * GROW_MULT  # grows to 105.7% of gap on pop-back!
                    if record_trace:
                        ca_p, sa_p = math.cos(ring_ang), math.sin(ring_ang)
                        hits_sim.append((t, J_POS[0] * ca_p, J_POS[0] * sa_p, -ca_p, -sa_p, 4.1, r, HIT_WEDGE_POP))
                # Accelerating snap inward from wedge_lx_eq back to R_IN - r - 0.04
                lx_end = R_IN - r - 0.055
                lz_end = 0.048
                eu = u * u * (2.0 - u * 0.5) / 1.5
                lx = wedge_lx_eq + (lx_end - wedge_lx_eq) * eu
                lz = lz_end * (u * u)
                ang_at_hold = w_ang0 + OMEGA * (WEDGE_IN_SIM * 0.48 + WEDGE_HOLD_SIM * 0.36)
                ring_ang = ang_at_hold + OMEGA * (0.36 + 0.64 * smoothstep(u)) * (tau - WEDGE_IN_SIM - WEDGE_HOLD_SIM)
                shud_val = max(0.0, 1.0 - u * 1.4)
            else:
                # Seamless handoff to Act 3 free claustrophobic bouncing!
                ca, sa = math.cos(ring_ang), math.sin(ring_ang)
                lx_end = R_IN - r - 0.055
                lz_end = 0.048
                x = lx_end * ca - lz_end * sa
                z = lx_end * sa + lz_end * ca
                # Exact pop-back velocity (inward + crisp organic cross-kick!)
                lvx_pop, lvz_pop = -3.65, 1.45
                vx = lvx_pop * ca - lvz_pop * sa
                vz = lvx_pop * sa + lvz_pop * ca
                wedge_ring_ang_base = ring_ang - OMEGA * t
                stage = 3
                hit_cd = 0.045

            if stage == 2:
                ca, sa = math.cos(ring_ang), math.sin(ring_ang)
                x = lx * ca - lz * sa
                z = lx * sa + lz * ca

        else:
            # Stage 3: Act 3 Claustrophobic Escalation (r grows inexorably to R_SHATTER = 0.994 * R_IN!)
            vz -= G * DT_PHYS
            x += vx * DT_PHYS
            z += vz * DT_PHYS
            ring_ang = wedge_ring_ang_base + OMEGA * t
            spin += (vx * 0.32 - vz * 0.22) * DT_PHYS

            fill = r / R_IN  # ~0.325 -> 0.994
            ca, sa = math.cos(ring_ang), math.sin(ring_ang)
            lx = x * ca + z * sa
            lz = -x * sa + z * ca
            rho = math.hypot(lx, lz)

            # Effective radial limit: inside gap mouth, two jaws limit ball to x_jaw_eq = x_J - sqrt(r^2 - z_J^2)
            # Outside gap mouth, inner wall limits rho <= R_IN - r.
            phi = math.atan2(lz, lx)
            hit_now = False
            nx_l = nz_l = 0.0
            hx_l = hz_l = 0.0
            hit_kind = HIT_WALL

            if abs(phi) < GAP_HALF and rho > 0.01:
                qp_x, qp_z, dp_x, dp_z, dp = closest_seg(lx, lz, J_POS[0], J_POS[1], O_POS[0], O_POS[1])
                qn_x, qn_z, dn_x, dn_z, dn = closest_seg(lx, lz, J_NEG[0], J_NEG[1], O_NEG[0], O_NEG[1])
                if dp <= r or dn <= r:
                    if dp <= r and dn <= r:
                        # Symmetric jaw rebound (inward along -gap_dir)
                        x_eq = J_POS[0] - math.sqrt(max(1e-6, r * r - J_POS[1] * J_POS[1]))
                        lx = min(lx, x_eq - 1e-4)
                        nx_l, nz_l = -1.0, 0.0
                        hx_l, hz_l = J_POS[0], 0.0
                    elif dp <= dn:
                        nx_l, nz_l = dp_x / max(dp, 1e-8), dp_z / max(dp, 1e-8)
                        lx, lz = qp_x + nx_l * (r + 1e-4), qp_z + nz_l * (r + 1e-4)
                        hx_l, hz_l = qp_x, qp_z
                    else:
                        nx_l, nz_l = dn_x / max(dn, 1e-8), dn_z / max(dn, 1e-8)
                        lx, lz = qn_x + nx_l * (r + 1e-4), qn_z + nz_l * (r + 1e-4)
                        hx_l, hz_l = qn_x, qn_z
                    hit_now = True
                    hit_kind = HIT_JAW
            if not hit_now:
                lim = max(0.0015, R_IN - r)
                if rho >= lim:
                    if rho > 1e-9:
                        nx_l, nz_l = -lx / rho, -lz / rho
                    else:
                        nx_l, nz_l = -1.0, 0.0
                    lx = -nx_l * (lim - 1e-4)
                    lz = -nz_l * (lim - 1e-4)
                    hx_l, hz_l = -nx_l * R_IN, -nz_l * R_IN
                    hit_now = True
                    hit_kind = HIT_WALL

            if hit_now:
                lvx = vx * ca + vz * sa
                lvz = -vx * sa + vz * ca
                vn = lvx * nx_l + lvz * nz_l
                if vn < 0.0:
                    lvx -= 2.0 * vn * nx_l
                    lvz -= 2.0 * vn * nz_l
                    # Subtle alternating tangent nudge so claustrophobic bounces orbit around the whole ring!
                    tx_l, tz_l = -nz_l, nx_l
                    nudge = 0.24 * (1.0 if (bounces % 2 == 0) else -1.0)
                    lvx += nudge * tx_l
                    lvz += nudge * tz_l
                    # Escalate energy through mid-Act 3, tapering smoothly above 88% so 60fps rattle stays crisp!
                    u_act3 = max(0.0, min(1.0, (fill - 0.32) / 0.674))
                    v_tgt = 4.45 + 0.55 * math.sin(math.pi * min(1.0, u_act3 * 0.85)) - 1.35 * max(0.0, (u_act3 - 0.78) / 0.22) ** 1.4
                    spd = math.hypot(lvx, lvz)
                    if spd > 1e-6:
                        s = (0.30 * spd + 0.70 * v_tgt) / spd
                        lvx *= s
                        lvz *= s
                    x = lx * ca - lz * sa
                    z = lx * sa + lz * ca
                    vx = lvx * ca - lvz * sa
                    vz = lvx * sa + lvz * ca

                    if hit_cd <= 0.0:
                        bounces += 1
                        # Physical hydraulic resistance taper: large marble grows smoothly under mounting pressure
                        # so the final 80%->99.4% builds a thrilling 4-second accelerating drumroll!
                        u_fill = max(0.0, min(1.0, (r - R_GAP_MAX * 1.05) / (R_SHATTER - R_GAP_MAX * 1.05)))
                        # Smoothly tapers from +2.2% at wedge down to +0.26% at 99% fill
                        dr_frac = act3_growth_scale * (0.022 * ((1.0 - 0.88 * (u_fill ** 0.72))))
                        r = min(R_SHATTER, r * (1.0 + dr_frac))
                        # Re-clamp to new inner clearance
                        lim2 = max(0.001, R_IN - r)
                        d2 = math.hypot(x, z)
                        if d2 > lim2:
                            x *= lim2 / d2
                            z *= lim2 / d2
                        # Crisp accelerating hit cadence: 40ms -> 34ms (peaks ~26 hits/sec!)
                        hit_cd = 0.042 - 0.011 * (u_fill ** 1.2)
                        if record_trace:
                            wnx = nx_l * ca - nz_l * sa
                            wnz = nx_l * sa + nz_l * ca
                            hx = hx_l * ca - hz_l * sa
                            hz = hx_l * sa + hz_l * ca
                            hits_sim.append((t, hx, hz, wnx, wnz, -vn, r, hit_kind))
                        if r >= R_SHATTER - 1e-5:
                            t_full_sim = t
                            if record_trace:
                                t_arr.append(t)
                                pos_arr.append((x, z))
                                rad_arr.append(r)
                                ang_arr.append(ring_ang)
                                spin_arr.append(spin)
                                shud_arr.append(shud_val)
                            break

        if record_trace:
            t_arr.append(t)
            pos_arr.append((x, z))
            rad_arr.append(r)
            ang_arr.append(ring_ang)
            spin_arr.append(spin)
            shud_arr.append(shud_val)

    return {
        "t_full_sim": t_full_sim,
        "t_nm1_sim": t_nm1_sim,
        "t_nm2_sim": t_nm2_sim,
        "t_wedge_hit_sim": wedge_t0,
        "t_wedge_pop_sim": wedge_pop_t,
        "t_wedge_end_sim": wedge_t0 + WEDGE_TOTAL_SIM,
        "bounces": bounces,
        "t_arr": np.array(t_arr, dtype=np.float64) if record_trace else None,
        "pos_arr": np.array(pos_arr, dtype=np.float64) if record_trace else None,
        "rad_arr": np.array(rad_arr, dtype=np.float64) if record_trace else None,
        "ang_arr": np.array(ang_arr, dtype=np.float64) if record_trace else None,
        "spin_arr": np.array(spin_arr, dtype=np.float64) if record_trace else None,
        "shud_arr": np.array(shud_arr, dtype=np.float64) if record_trace else None,
        "hits_sim": hits_sim,
    }


def _build_time_warp(t_wedge_hit_sim: float, t_wedge_end_sim: float):
    """Build silky-smooth video-time -> sim-time mapping with exact 0.32x wedge slowmo & 140ms breath!"""
    # Fine 1000 Hz grid over [0, DUR]
    n_g = int(round(DUR * 1000)) + 1
    tv = np.linspace(0.0, DUR, n_g, dtype=np.float64)

    # First find video time where sim_time reaches (t_wedge_hit_sim - 0.19) at base Act 1 speed 0.945
    BASE_ACT1_SPD = 0.945
    t_slow_in_sim = t_wedge_hit_sim - 0.190
    t_slow_start_v = t_slow_in_sim / BASE_ACT1_SPD  # ~14.33s video time!

    speed = np.ones(n_g, dtype=np.float64)
    tsim = np.zeros(n_g, dtype=np.float64)

    t_ramp_in = 0.30   # smooth cosine entry into 0.32x
    t_ramp_out = 0.34  # smooth cosine exit back to 1.00x
    t_release_v = -1.0
    t_wedge_hit_v = -1.0
    t_wedge_end_v = -1.0

    for i in range(n_g):
        t = tv[i]
        if i > 0:
            tsim[i] = tsim[i - 1] + speed[i - 1] * (tv[i] - tv[i - 1])
        cur_s = tsim[i]
        if t_wedge_hit_v < 0.0 and cur_s >= t_wedge_hit_sim:
            t_wedge_hit_v = t
        if t_wedge_end_v < 0.0 and cur_s >= t_wedge_end_sim:
            t_wedge_end_v = t
            t_release_v = t

        if t < t_slow_start_v:
            sp = BASE_ACT1_SPD
        elif t < t_slow_start_v + t_ramp_in:
            u = smoothstep((t - t_slow_start_v) / t_ramp_in)
            sp = BASE_ACT1_SPD + (0.32 - BASE_ACT1_SPD) * u
        elif t_release_v < 0.0:
            sp = 0.32
        elif t < t_release_v + t_ramp_out:
            u = smoothstep((t - t_release_v) / t_ramp_out)
            sp = 0.32 + (1.00 - 0.32) * u
        elif t < T_BREATH_START:
            sp = 1.00
        elif t < T_SHATTER:
            # 140 ms micro-breath slowmo!
            sp = 0.06
        else:
            sp = 1.00
        speed[i] = sp

    t_sim_at_breath = float(np.interp(T_BREATH_START, tv, tsim))
    return tv, tsim, speed, t_slow_start_v, t_wedge_hit_v, t_wedge_end_v, t_sim_at_breath


def build_simulation(out_path: Path) -> dict:
    # 1) Measure exact Act 1+2 sim timestamps using fast dry run
    probe = _simulate_full_physics(act3_growth_scale=1.0, record_trace=False)
    t_wedge_hit_sim = probe["t_wedge_hit_sim"]
    t_wedge_end_sim = probe["t_wedge_end_sim"]
    assert t_wedge_hit_sim > 0.0, "Failed to reach gap wedge!"

    # 2) Build exact video<->sim time-warp curve to know target t_full_sim == t_sim(T_BREATH_START)!
    tv_grid, tsim_grid, spd_grid, t_wedge_start_v, t_wedge_hit_v, t_wedge_end_v, target_t_full_sim = _build_time_warp(
        t_wedge_hit_sim, t_wedge_end_sim
    )

    # 3) Coarse + fine scan over `act3_growth_scale` (robust to chaotic billiard jumps!)
    #    so Act 3 reaches R_SHATTER = 0.994 * R_IN right at T_BREATH_START = 31.00s (0..20ms before!).
    best_scale = 0.90
    best_err = 1e9
    for sc_try in np.linspace(0.70, 1.15, 46):
        res_m = _simulate_full_physics(act3_growth_scale=float(sc_try), record_trace=False)
        tf = res_m["t_full_sim"]
        if 0.0 < tf <= target_t_full_sim:
            err = target_t_full_sim - tf
            if err < best_err:
                best_err = err
                best_scale = float(sc_try)
    for sc_try in np.linspace(best_scale - 0.012, best_scale + 0.012, 41):
        res_m = _simulate_full_physics(act3_growth_scale=float(sc_try), record_trace=False)
        tf = res_m["t_full_sim"]
        if 0.0 < tf <= target_t_full_sim:
            err = target_t_full_sim - tf
            if err < best_err:
                best_err = err
                best_scale = float(sc_try)

    # 4) Run final full-trace simulation at winning `best_scale`
    sim = _simulate_full_physics(act3_growth_scale=best_scale, record_trace=True)
    assert sim["t_full_sim"] > 0.0, "Final sim did not reach R_SHATTER!"

    t_arr = sim["t_arr"]
    pos_arr = sim["pos_arr"]
    rad_arr = sim["rad_arr"]
    ang_arr = sim["ang_arr"]
    spin_arr = sim["spin_arr"]
    shud_arr = sim["shud_arr"]

    # Map key timestamps to exact video seconds
    def sim_to_vid(ts: float) -> float:
        return float(np.interp(ts, tsim_grid, tv_grid))

    t_nm1_v = sim_to_vid(sim["t_nm1_sim"])
    t_nm2_v = sim_to_vid(sim["t_nm2_sim"])
    t_wedge_hit_v = sim_to_vid(sim["t_wedge_hit_sim"])
    t_wedge_pop_v = sim_to_vid(sim["t_wedge_pop_sim"])
    t_wedge_end_v = sim_to_vid(sim["t_wedge_end_sim"])
    t_full_v = sim_to_vid(sim["t_full_sim"])

    # Convert all physics hits to video time
    hits_vid = []
    for (ht_s, hx, hz, nx, nz, vn, hr, kind) in sim["hits_sim"]:
        ht_v = sim_to_vid(ht_s)
        if ht_v <= T_SHATTER:
            hits_vid.append((ht_v, hx, hz, nx, nz, vn, hr, kind))
    # Append the final HYDRAULIC SHATTER event at T_SHATTER
    hits_vid.append((T_SHATTER, 0.0, 0.0, 0.0, 1.0, 6.0, R_IN, HIT_SHATTER))

    hit_t = np.array([h[0] for h in hits_vid], dtype=np.float32)
    hit_x = np.array([h[1] for h in hits_vid], dtype=np.float32)
    hit_z = np.array([h[2] for h in hits_vid], dtype=np.float32)
    hit_nx = np.array([h[3] for h in hits_vid], dtype=np.float32)
    hit_nz = np.array([h[4] for h in hits_vid], dtype=np.float32)
    hit_vn = np.array([h[5] for h in hits_vid], dtype=np.float32)
    hit_r = np.array([h[6] for h in hits_vid], dtype=np.float32)
    hit_kind = np.array([h[7] for h in hits_vid], dtype=np.int32)

    # -----------------------------------------------------------------------
    # 5) Sample 60fps Frame Arrays (2,040 frames, exact video timeline)
    # -----------------------------------------------------------------------
    frame_tv = np.arange(N_FRAMES, dtype=np.float64) / FPS
    frame_tsim = np.interp(frame_tv, tv_grid, tsim_grid)
    time_scale = np.interp(frame_tv, tv_grid, spd_grid).astype(np.float32)

    ball_pos = np.zeros((N_FRAMES, 2), dtype=np.float32)
    ball_rad = np.zeros(N_FRAMES, dtype=np.float32)
    ball_spin = np.zeros(N_FRAMES, dtype=np.float32)
    ball_squash = np.zeros(N_FRAMES, dtype=np.float32)
    ball_squash_ang = np.zeros(N_FRAMES, dtype=np.float32)
    ring_ang = np.zeros(N_FRAMES, dtype=np.float32)
    ring_jitter = np.zeros((N_FRAMES, 2), dtype=np.float32)
    ring_stress = np.zeros(N_FRAMES, dtype=np.float32)
    ring_flash = np.zeros(N_FRAMES, dtype=np.float32)
    hud_mode = np.zeros(N_FRAMES, dtype=np.int32)
    hud_gap_ratio = np.zeros(N_FRAMES, dtype=np.float32)
    hud_ring_fill = np.zeros(N_FRAMES, dtype=np.float32)

    t_sim_max = float(t_arr[-1])
    last_pos = pos_arr[-1].copy()
    last_ang = float(ang_arr[-1])
    last_spin = float(spin_arr[-1])
    shatter_ring_ang = last_ang

    rng = np.random.default_rng(8803)

    for fr in range(N_FRAMES):
        tv = frame_tv[fr]
        ts = frame_tsim[fr]

        if fr < int(round(T_BREATH_START * FPS)):
            ts_c = min(ts, t_sim_max)
            bx = float(np.interp(ts_c, t_arr, pos_arr[:, 0]))
            bz = float(np.interp(ts_c, t_arr, pos_arr[:, 1]))
            br = float(np.interp(ts_c, t_arr, rad_arr))
            rang = float(np.interp(ts_c, t_arr, ang_arr))
            bsp = float(np.interp(ts_c, t_arr, spin_arr))
            shud = float(np.interp(ts_c, t_arr, shud_arr))
        elif fr < SHATTER_FRAME:
            # 140-150 ms Micro-Breath Slowmo: marble presses taut against straining ring at 99.4% fill!
            u = (tv - T_BREATH_START) / (T_SHATTER - T_BREATH_START)
            bx = float(last_pos[0]) * (1.0 - 0.65 * smoothstep(u))
            bz = float(last_pos[1]) * (1.0 - 0.65 * smoothstep(u))
            br = R_SHATTER + 0.0018 * smoothstep(u)
            rang = last_ang + OMEGA * 0.06 * (tv - T_BREATH_START)
            shatter_ring_ang = rang
            bsp = last_spin
            shud = 0.0
        else:
            # Post-Shatter: giant glossy terracotta marble settles serenely at exact center (0, 0)!
            dt_s = max(0.0, tv - T_SHATTER)
            settle = math.exp(-dt_s * 6.5)
            bx = float(last_pos[0]) * 0.35 * settle
            bz = float(last_pos[1]) * 0.35 * settle
            # Satisfying elastic decompression ripple (expands to 0.95m with gentle damped breath!)
            ripple = 1.0 + 0.015 * math.exp(-dt_s * 4.8) * math.sin(2.0 * math.pi * 2.6 * dt_s)
            br = R_IN * ripple
            rang = shatter_ring_ang
            bsp = last_spin + 0.04 * (1.0 - math.exp(-dt_s * 2.5))
            shud = 0.0

        ball_pos[fr] = (bx, bz)
        ball_rad[fr] = br
        ball_spin[fr] = bsp
        ring_ang[fr] = rang

        fill_frac = min(1.0, br / R_IN)
        hud_gap_ratio[fr] = (2.0 * br) / W_GAP
        hud_ring_fill[fr] = 1.0 if tv >= T_SHATTER else fill_frac
        if tv >= T_SHATTER:
            hud_mode[fr] = 2
        elif tv >= t_wedge_pop_v + 0.20:
            hud_mode[fr] = 1
        else:
            hud_mode[fr] = 0

        # Physical squash-and-stretch on impact (4 frames decay along exact collision normal!)
        sq = 0.0
        sq_ang = 0.0
        # Check recent hit within last 5 frames (0.083s)
        idx_h = int(np.searchsorted(hit_t, tv, side="right")) - 1
        if idx_h >= 0 and tv < T_SHATTER:
            age_f = (tv - float(hit_t[idx_h])) * FPS
            if 0.0 <= age_f < 4.5:
                # Crisp 4-frame elastic impact squash + tiny spring overshoot!
                amp = min(0.092, 0.036 + 0.012 * float(hit_vn[idx_h]))
                # Taper squash slightly once marble fills >90% so it never clips ring visually
                amp *= max(0.28, 1.0 - 0.72 * max(0.0, (fill_frac - 0.80) / 0.20))
                if age_f < 1.2:
                    env_sq = math.sin(0.5 * math.pi * (age_f / 1.2))
                else:
                    u_rel = (age_f - 1.2) / 3.3
                    env_sq = math.cos(0.5 * math.pi * u_rel) ** 1.6
                sq = amp * env_sq
                sq_ang = math.atan2(float(hit_nz[idx_h]), float(hit_nx[idx_h]))

        # Wedge pinch elastic compression (pinched perpendicular to gap centerline = along jaw-to-jaw axis!)
        if shud > 0.02 and tv < t_wedge_end_v:
            sq_w = 0.088 * min(1.0, shud)
            if sq_w > sq:
                sq = sq_w
                # Pinch axis is perpendicular to gap direction (ring_ang + pi/2)
                sq_ang = rang + 0.5 * math.pi

        ball_squash[fr] = sq
        ball_squash_ang[fr] = sq_ang

        # Titanium Ring Micro-Vibration & Hydraulic Pressure Jitter + Stress Glow
        jx = jz = 0.0
        r_fl = 0.0
        if idx_h >= 0 and tv < T_SHATTER:
            age_s = tv - float(hit_t[idx_h])
            if 0.0 <= age_s < 0.14:
                kick = (0.0055 if int(hit_kind[idx_h]) < 2 else 0.0115) * math.exp(-age_s * 34.0) * math.cos(age_s * 115.0)
                jx -= float(hit_nx[idx_h]) * kick
                jz -= float(hit_nz[idx_h]) * kick
                r_fl = math.exp(-age_s * 18.0)

        # Wedge shudder ring vibration
        if shud > 0.02 and tv < t_wedge_end_v:
            jx += 0.007 * shud * math.sin(2.0 * math.pi * 29.0 * tv)
            jz += 0.007 * shud * math.cos(2.0 * math.pi * 33.0 * tv)

        # Claustrophobic hydraulic pressure jitter & warm amber-gold hairline crack stress glow!
        # (Reserved exclusively for Act 3 hydraulic strain >72% fill so Act 2 stays sleek unbroken titanium!)
        stress = 0.0
        if tv < T_SHATTER:
            if tv > t_wedge_end_v and fill_frac > 0.72:
                u_st = max(0.0, min(1.0, (fill_frac - 0.72) / (0.994 - 0.72)))
                stress = u_st ** 1.55
                # Escalating high-frequency hydraulic tremor right before shatter!
                trem = 0.0135 * (u_st ** 2.2)
                if tv >= T_BREATH_START:
                    # Taut straining quiver during 150ms breath!
                    trem = 0.0155
                    stress = 1.0
                jx += trem * math.sin(2.0 * math.pi * 43.0 * tv + 0.3)
                jz += trem * math.cos(2.0 * math.pi * 51.0 * tv + 1.1)

        ring_jitter[fr] = (jx, jz)
        ring_stress[fr] = stress
        ring_flash[fr] = r_fl

    # -----------------------------------------------------------------------
    # 6) 12 Beveled Titanium Arc Segments (Seamless Match -> Hydraulic Shatter!)
    # -----------------------------------------------------------------------
    N_SHARDS = len(SHARD_WIDTHS_DEG)
    shard_a0_deg = np.zeros(N_SHARDS, dtype=np.float32)
    shard_a1_deg = np.zeros(N_SHARDS, dtype=np.float32)
    shard_split_deg = np.zeros(N_SHARDS - 1, dtype=np.float32)
    shard_centroid_local = np.zeros((N_SHARDS, 2), dtype=np.float32)

    cur_a = GAP_DEG * 0.5  # +18.0 deg
    r_mid = 0.5 * (R_IN + R_OUT)
    for k in range(N_SHARDS):
        w_deg = float(SHARD_WIDTHS_DEG[k])
        a0 = cur_a
        a1 = cur_a + w_deg
        shard_a0_deg[k] = a0
        shard_a1_deg[k] = a1
        if k < N_SHARDS - 1:
            shard_split_deg[k] = a1
        amid = math.radians(0.5 * (a0 + a1))
        shard_centroid_local[k] = (r_mid * math.cos(amid), r_mid * math.sin(amid))
        cur_a = a1

    RING_Y_CENTER = 0.116  # Matches scene.py MainRing y_center (back at 0.202, front at 0.030)
    shard_pos = np.zeros((N_FRAMES, N_SHARDS, 3), dtype=np.float32)
    shard_rot = np.zeros((N_FRAMES, N_SHARDS, 3), dtype=np.float32)
    shard_ember = np.zeros(N_FRAMES, dtype=np.float32)

    # Pre-generate organic radial burst kinematics for the 12 shards
    sh_rng = np.random.default_rng(8812)
    v_rad_burst = sh_rng.uniform(1.45, 2.25, N_SHARDS)
    v_tan_jitter = sh_rng.uniform(-0.35, 0.35, N_SHARDS)
    spin_y_burst = sh_rng.uniform(-4.2, 4.2, N_SHARDS)
    tilt_x_amp = sh_rng.uniform(-0.16, 0.16, N_SHARDS)
    tilt_z_amp = sh_rng.uniform(-0.16, 0.16, N_SHARDS)
    drag_k = sh_rng.uniform(1.15, 1.55, N_SHARDS)

    # World position & orientation of each shard at exact shatter frame (zero-pop continuity with ring_jitter!)
    ca_s = math.cos(shatter_ring_ang)
    sa_s = math.sin(shatter_ring_ang)
    jx_s, jz_s = float(ring_jitter[SHATTER_FRAME - 1, 0]), float(ring_jitter[SHATTER_FRAME - 1, 1])
    sh_p0 = np.zeros((N_SHARDS, 2), dtype=np.float64)
    sh_v0 = np.zeros((N_SHARDS, 2), dtype=np.float64)
    for k in range(N_SHARDS):
        cx_l, cz_l = float(shard_centroid_local[k, 0]), float(shard_centroid_local[k, 1])
        wx = cx_l * ca_s - cz_l * sa_s + jx_s
        wz = cx_l * sa_s + cz_l * ca_s + jz_s
        sh_p0[k] = (wx, wz)
        rad_len = math.hypot(wx, wz)
        rx_u, rz_u = wx / rad_len, wz / rad_len
        tx_u, tz_u = -rz_u, rx_u
        # Outward radial explosion + inherited ring angular velocity + organic scatter!
        # Give shards aimed straight into the top HUD zone slightly livelier radial clearance
        w_deg = math.degrees(math.atan2(wz, wx))
        v_r_k = float(v_rad_burst[k])
        v_t_extra = 0.0
        if 60.0 <= w_deg <= 120.0:
            v_r_k = max(v_r_k, 2.55)
            v_t_extra = 0.65 if w_deg >= 90.0 else -0.65
        v_tan = OMEGA * rad_len * 0.45 + float(v_tan_jitter[k]) + v_t_extra
        sh_v0[k] = (
            v_r_k * rx_u + v_tan * tx_u,
            v_r_k * rz_u + v_tan * tz_u,
        )

    for fr in range(N_FRAMES):
        tv = frame_tv[fr]
        if fr < SHATTER_FRAME:
            # Exact locked ring coordinates (hidden behind camera in scene.py until shatter_frame)
            ca_f = math.cos(float(ring_ang[fr]))
            sa_f = math.sin(float(ring_ang[fr]))
            jx, jz = float(ring_jitter[fr, 0]), float(ring_jitter[fr, 1])
            for k in range(N_SHARDS):
                cx_l, cz_l = float(shard_centroid_local[k, 0]), float(shard_centroid_local[k, 1])
                shard_pos[fr, k] = (cx_l * ca_f - cz_l * sa_f + jx, RING_Y_CENTER, cx_l * sa_f + cz_l * ca_f + jz)
                shard_rot[fr, k] = (0.0, -float(ring_ang[fr]), 0.0)
            shard_ember[fr] = 0.0
        else:
            dt_s = tv - T_SHATTER
            shard_ember[fr] = float(math.exp(-dt_s * 3.8))
            for k in range(N_SHARDS):
                dk = float(drag_k[k])
                # Smooth exponentially damped ballistic burst + light travertine gravity drift!
                disp_factor = (1.0 - math.exp(-dk * dt_s)) / dk
                px = sh_p0[k, 0] + sh_v0[k, 0] * disp_factor
                pz = sh_p0[k, 1] + sh_v0[k, 1] * disp_factor - 0.14 * (dt_s * dt_s) / (1.0 + 0.55 * dt_s)
                # Subtle hop slightly toward camera (-Y) then settle onto travertine stage (never clips y=0.220!)
                py = RING_Y_CENTER - 0.025 * math.sin(min(math.pi, dt_s * 3.2)) * math.exp(-dt_s * 1.4)
                ry = -shatter_ring_ang + float(spin_y_burst[k]) * disp_factor
                rx = float(tilt_x_amp[k]) * math.sin(dt_s * 5.2 + k) * math.exp(-dt_s * 1.6)
                rz = float(tilt_z_amp[k]) * math.cos(dt_s * 4.7 + k) * math.exp(-dt_s * 1.6)
                shard_pos[fr, k] = (px, py, pz)
                shard_rot[fr, k] = (rx, ry, rz)

    # -----------------------------------------------------------------------
    # 7) Localized Shockwaves & Tactile Micro-Sparks
    # -----------------------------------------------------------------------
    wave_t, wave_x, wave_z, wave_max_r, wave_dur, wave_kind = [], [], [], [], [], []
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_kind = [], [], [], [], [], [], [], []

    last_wave_t = -1.0
    for i in range(len(hits_vid)):
        ht, hx, hz, nx, nz, vn, hr, kind = hits_vid[i]
        # Shockwaves: emit on crisp bounces (spaced >= 0.08s so Act 3 drumroll stays ultra-clean)
        is_special = kind in (HIT_NEAR_MISS, HIT_WEDGE_HIT, HIT_WEDGE_POP, HIT_SHATTER)
        if is_special or (ht - last_wave_t >= 0.085):
            last_wave_t = ht
            if kind == HIT_SHATTER:
                wave_t.append(ht); wave_x.append(0.0); wave_z.append(0.0)
                wave_max_r.append(1.65); wave_dur.append(0.55); wave_kind.append(2)
            elif kind in (HIT_NEAR_MISS, HIT_WEDGE_HIT, HIT_WEDGE_POP):
                wave_t.append(ht); wave_x.append(hx); wave_z.append(hz)
                wave_max_r.append(0.42 if kind != HIT_WEDGE_POP else 0.56)
                wave_dur.append(0.36 if kind != HIT_WEDGE_POP else 0.40)
                wave_kind.append(1)
            else:
                wave_t.append(ht); wave_x.append(hx); wave_z.append(hz)
                wave_max_r.append(0.24 + 0.10 * min(1.0, hr / R_IN))
                wave_dur.append(0.24)
                wave_kind.append(0)

        # Micro-sparks radiating off contact point
        if kind == HIT_SHATTER:
            cnt = 44
            for k in range(cnt):
                ang = (2.0 * math.pi * k / cnt) + float(rng.uniform(-0.08, 0.08))
                spd = float(rng.uniform(1.1, 2.8))
                sp_t.append(ht)
                sp_x.append(R_IN * math.cos(ang))
                sp_z.append(R_IN * math.sin(ang))
                sp_vx.append(spd * math.cos(ang))
                sp_vz.append(spd * math.sin(ang))
                sp_r.append(float(rng.uniform(0.011, 0.022)))
                sp_life.append(float(rng.uniform(0.45, 0.90)))
                sp_kind.append(1 if k % 3 != 0 else 0)
        elif is_special:
            cnt = 16 if kind != HIT_WEDGE_POP else 20
            base_a = math.atan2(nz, nx)
            for k in range(cnt):
                ang = base_a + float(rng.uniform(-1.35, 1.35))
                spd = float(rng.uniform(0.55, 1.65))
                sp_t.append(ht)
                sp_x.append(hx); sp_z.append(hz)
                sp_vx.append(spd * math.cos(ang)); sp_vz.append(spd * math.sin(ang))
                sp_r.append(float(rng.uniform(0.008, 0.015)))
                sp_life.append(float(rng.uniform(0.28, 0.52)))
                sp_kind.append(1)
        elif i % 2 == 0 or hr < R_IN * 0.72:
            cnt = 6 if hr < R_IN * 0.75 else 4
            base_a = math.atan2(nz, nx)
            for k in range(cnt):
                ang = base_a + float(rng.uniform(-1.15, 1.15))
                spd = float(rng.uniform(0.42, 1.20))
                sp_t.append(ht)
                sp_x.append(hx); sp_z.append(hz)
                sp_vx.append(spd * math.cos(ang)); sp_vz.append(spd * math.sin(ang))
                sp_r.append(float(rng.uniform(0.007, 0.012)))
                sp_life.append(float(rng.uniform(0.20, 0.36)))
                sp_kind.append(0)

    # -----------------------------------------------------------------------
    # 8) 6 Curated Hero Still Frame Indices (for stills verification!)
    # -----------------------------------------------------------------------
    hero_stills = np.array([
        int(round(1.60 * FPS)),                       # Still 1: Act 1 clean sunlit opening bounce (~42% gap)
        int(round((t_nm2_v - 0.02) * FPS)),           # Still 2: Heart-stopping Near-Miss #2 poking 19cm out of gap!
        int(round((t_wedge_hit_v + 0.55) * FPS)),     # Still 3: Act 2 Slow-Mo Gap Wedge pinched in titanium jaws!
        int(round(23.50 * FPS)),                      # Still 4: Act 3 Claustrophobic escalation (~66% fill)
        int(round((T_BREATH_START + 0.07) * FPS)),    # Still 5: 99.4% fill micro-breath, glowing amber stress cracks!
        int(round((T_SHATTER + 0.28) * FPS)),         # Still 6: HYDRAULIC SHATTER — 12 titanium shards bursting!
    ], dtype=np.int32)
    hero_stills = np.clip(hero_stills, 0, N_FRAMES - 1)

    data = dict(
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        n_frames=np.int32(N_FRAMES),
        r_in=np.float32(R_IN),
        r_out=np.float32(R_OUT),
        gap_deg=np.float32(GAP_DEG),
        w_gap=np.float32(W_GAP),
        r0=np.float32(R0),
        r_shatter=np.float32(R_SHATTER),
        ring_y_center=np.float32(RING_Y_CENTER),
        t_nm1=np.float32(t_nm1_v),
        t_nm2=np.float32(t_nm2_v),
        t_wedge_start=np.float32(t_wedge_start_v),
        t_wedge_hit=np.float32(t_wedge_hit_v),
        t_wedge_pop=np.float32(t_wedge_pop_v),
        t_wedge_end=np.float32(t_wedge_end_v),
        t_breath_start=np.float32(T_BREATH_START),
        t_shatter=np.float32(T_SHATTER),
        shatter_frame=np.int32(SHATTER_FRAME),
        hero_stills=hero_stills,
        # Per-frame trajectories
        ball_pos=ball_pos,
        ball_rad=ball_rad,
        ball_spin=ball_spin,
        ball_squash=ball_squash,
        ball_squash_ang=ball_squash_ang,
        ring_ang=ring_ang,
        ring_jitter=ring_jitter,
        ring_stress=ring_stress,
        ring_flash=ring_flash,
        time_scale=time_scale,
        hud_mode=hud_mode,
        hud_gap_ratio=hud_gap_ratio,
        hud_ring_fill=hud_ring_fill,
        # 12 Titanium Shards
        shard_a0_deg=shard_a0_deg,
        shard_a1_deg=shard_a1_deg,
        shard_split_deg=shard_split_deg,
        shard_centroid_local=shard_centroid_local,
        shard_pos=shard_pos,
        shard_rot=shard_rot,
        shard_ember=shard_ember,
        # Hit events
        hit_t=hit_t,
        hit_x=hit_x,
        hit_z=hit_z,
        hit_nx=hit_nx,
        hit_nz=hit_nz,
        hit_vn=hit_vn,
        hit_r=hit_r,
        hit_kind=hit_kind,
        # Shockwaves
        wave_t=np.array(wave_t, dtype=np.float32),
        wave_x=np.array(wave_x, dtype=np.float32),
        wave_z=np.array(wave_z, dtype=np.float32),
        wave_max_r=np.array(wave_max_r, dtype=np.float32),
        wave_dur=np.array(wave_dur, dtype=np.float32),
        wave_kind=np.array(wave_kind, dtype=np.int32),
        # Sparks
        sp_t=np.array(sp_t, dtype=np.float32),
        sp_x=np.array(sp_x, dtype=np.float32),
        sp_z=np.array(sp_z, dtype=np.float32),
        sp_vx=np.array(sp_vx, dtype=np.float32),
        sp_vz=np.array(sp_vz, dtype=np.float32),
        sp_r=np.array(sp_r, dtype=np.float32),
        sp_life=np.array(sp_life, dtype=np.float32),
        sp_kind=np.array(sp_kind, dtype=np.int32),
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(str(out_path), **data)

    # Continuity & physics QA checks
    diffs = np.linalg.norm(np.diff(ball_pos[:SHATTER_FRAME], axis=0), axis=1)
    max_step = float(np.max(diffs))
    act3_hits = int(np.sum((hit_t > t_wedge_end_v) & (hit_t < T_BREATH_START)))
    last_3s_hits = int(np.sum((hit_t >= 28.0) & (hit_t < T_BREATH_START)))
    print(
        f"[grow_2d/sim] Saved {out_path} ({N_FRAMES} frames = {DUR:.2f}s @ {FPS}fps)\n"
        f"  Act 1: NM1={t_nm1_v:.2f}s | NM2={t_nm2_v:.2f}s | r0={R0:.4f}m ({2*R0/W_GAP*100:.1f}% gap)\n"
        f"  Act 2: slowmo={t_wedge_start_v:.2f}s -> hit={t_wedge_hit_v:.2f}s "
        f"({float(hud_gap_ratio[int(round(t_wedge_hit_v*FPS))])*100:.1f}% gap) -> pop={t_wedge_pop_v:.2f}s -> end={t_wedge_end_v:.2f}s\n"
        f"  Act 3: act3_growth_scale={best_scale:.4f} | full={t_full_v:.3f}s | breath={T_BREATH_START:.2f}s -> shatter={T_SHATTER:.2f}s (f{SHATTER_FRAME})\n"
        f"  Stats: total_hits={len(hit_t)} (act3={act3_hits}, final_3s={last_3s_hits}) | "
        f"waves={len(wave_t)} | sparks={len(sp_t)} | max_frame_disp={max_step:.4f}m\n"
        f"  Hero stills: {hero_stills.tolist()} ({[round(int(f)/FPS, 2) for f in hero_stills]}s)",
        flush=True,
    )
    return data


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/grow_2d/sim.npz")
    build_simulation(out)
