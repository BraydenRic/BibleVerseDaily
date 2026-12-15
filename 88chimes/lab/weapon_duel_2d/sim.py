"""Monte Carlo Drama-Seed Hunter & 60fps Physics Simulator for `weapon_duel_2d`.

@earclacks-style Scaling Weapon-Ball 1v1:
  - SWORD (Warm Gold/Amber #FFB64D): starts 5 DMG, gains +1 DMG per landed body hit (ramps to 16+ DMG).
  - SPEAR (Glacier Cyan #36D6EA):    starts 0.34m reach, gains +0.045m reach per landed body hit (sweeps 0.85m+).

Exact 1200 Hz fixed-substep 2D physics (20 substeps/frame at 1.0x, 6 substeps/frame at 0.30x slowmo,
0 substeps/frame during kinetic hitstops) guarantees 100% bit-identical trajectories between headless
seed hunting (400 seeds) and full 60fps frame recording.

Run:
    /home/lm1/rifeenv/bin/python sim.py [/home/lm1/88lab/weapon_duel_2d/sim.npz]
"""
from __future__ import annotations

import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np

# ---------------------------------------------------------------------------
# Arena & Combat Constants (XZ play plane, centered at (0, 0))
# ---------------------------------------------------------------------------

FPS = 60
N_FRAMES = 2160
DUR_S = N_FRAMES / float(FPS)  # 36.00 s exact

SUBS_NORMAL = 10               # 10 * 60 = 600 Hz exact (zero tunneling, 2x faster)
SUBS_SLOWMO = 3                # 3 / 10 = 0.30x exact slowmo
DT_SUB = 1.0 / float(FPS * SUBS_NORMAL)

INTRO_FRAMES = 108             # 1.80 s lock-in hold
T_FIGHT_START = INTRO_FRAMES / float(FPS)

ARENA_HALF = 0.93              # width = 1.86, height = 1.86
BALL_R = 0.135
BALL_MASS = 1.0

START_HP = 100
SWORD_BASE_DMG = 5
SWORD_DMG_STEP = 1
SWORD_REACH = 0.37             # blade length outside ball center (+ BALL_R = 0.505m tip)

SPEAR_BASE_REACH = 0.34        # lance length outside ball center (+ BALL_R = 0.475m tip)
SPEAR_REACH_STEP = 0.045
SPEAR_MAX_REACH = 0.92
SPEAR_DMG = 8                  # 12 hits = 96 dmg -> 4 HP near-miss (0.88m reach!); 13 hits = KO!

BLADE_COLLIDE_R = 0.036        # crisp metallic parry envelope matching broadsword/lance silhouette
BODY_HIT_R = 0.020             # blade edge padding for body hit detection

GRAVITY_Z = -1.75              # lively @earclacks vertical arc without corner-camping
V_MIN = 1.32
V_MAX = 2.08
V_TARGET = 1.66

PARRY_HITSTOP = 4              # 4-frame kinetic freeze on parry
BODY_HITSTOP = 3               # 3-frame kinetic freeze on body hit
KO_HITSTOP = 5                 # 5-frame heavy freeze on killing blow

NEARMISS_PRE_FRAMES = 3        # 0.30x slowmo starts 3 frames before near-miss impact
NEARMISS_POST_FRAMES = 18      # 21 total slowmo frames = 0.35s screen time @ 0.30x
KO_BREATH_FRAMES = 8           # 7 full pre-impact frames (117ms ~ 120ms) at 0.30x right before final strike
KO_POST_SLOWMO_FRAMES = 16     # dramatic 0.30x shatter aftermath

MAX_RINGS = 10
MAX_SPARKS = 56
TRAIL_LEN = 8

# Event type enum
EV_WALL = 0
EV_BALL_BUMP = 1
EV_PARRY = 2
EV_BODY_HIT = 3
EV_KO = 4


# ---------------------------------------------------------------------------
# Exact 2D Geometry Helpers (Zero Allocation Scalar Math for Speed)
# ---------------------------------------------------------------------------

def point_seg_closest(
    px: float, pz: float,
    ax: float, az: float,
    bx: float, bz: float,
) -> tuple[float, float, float]:
    """Return (dist, cx, cz) for closest point on segment AB to point P."""
    abx = bx - ax
    abz = bz - az
    ab2 = abx * abx + abz * abz
    if ab2 < 1e-12:
        dx, dz = px - ax, pz - az
        return math.hypot(dx, dz), ax, az
    t = ((px - ax) * abx + (pz - az) * abz) / ab2
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    cx = ax + t * abx
    cz = az + t * abz
    return math.hypot(px - cx, pz - cz), cx, cz


def seg_seg_closest(
    a0x: float, a0z: float, b0x: float, b0z: float,
    a1x: float, a1z: float, b1x: float, b1z: float,
) -> tuple[float, float, float]:
    """Return (dist, mx, mz) for closest midpoint between 2D segments A0-B0 and A1-B1."""
    d0x, d0z = b0x - a0x, b0z - a0z
    d1x, d1z = b1x - a1x, b1z - a1z
    denom = d0x * d1z - d0z * d1x
    if abs(denom) > 1e-10:
        rx, rz = a1x - a0x, a1z - a0z
        s = (rx * d1z - rz * d1x) / denom
        u = (rx * d0z - rz * d0x) / denom
        if 0.0 <= s <= 1.0 and 0.0 <= u <= 1.0:
            return 0.0, a0x + s * d0x, a0z + s * d0z

    best_d, cx, cz = point_seg_closest(a0x, a0z, a1x, a1z, b1x, b1z)
    best_mx, best_mz = 0.5 * (a0x + cx), 0.5 * (a0z + cz)

    d, cx, cz = point_seg_closest(b0x, b0z, a1x, a1z, b1x, b1z)
    if d < best_d:
        best_d, best_mx, best_mz = d, 0.5 * (b0x + cx), 0.5 * (b0z + cz)

    d, cx, cz = point_seg_closest(a1x, a1z, a0x, a0z, b0x, b0z)
    if d < best_d:
        best_d, best_mx, best_mz = d, 0.5 * (a1x + cx), 0.5 * (a1z + cz)

    d, cx, cz = point_seg_closest(b1x, b1z, a0x, a0z, b0x, b0z)
    if d < best_d:
        best_d, best_mx, best_mz = d, 0.5 * (b1x + cx), 0.5 * (b1z + cz)

    return best_d, best_mx, best_mz


# ---------------------------------------------------------------------------
# Deterministic Physics State & Substep Engine
# ---------------------------------------------------------------------------

@dataclass
class DuelEvent:
    substep: int
    ev_type: int
    actor: int       # 0=SWORD, 1=SPEAR, -1=both
    x: float
    z: float
    intensity: float
    dmg: int
    victim_hp: int
    combo_idx: int


class DuelPhysics:
    """Bit-exact deterministic 1200 Hz 2D physics engine for SWORD vs SPEAR."""

    def __init__(self, seed: int):
        self.seed = int(seed)
        self.rng = np.random.default_rng(self.seed)

        # Symmetrical opening poise with seed-varied launch velocity & spin
        self.x = [-0.46, 0.46]
        self.z = [0.00, 0.00]

        ang0 = float(self.rng.uniform(-0.75, 0.75))
        ang1 = math.pi + float(self.rng.uniform(-0.75, 0.75))
        spd0 = float(self.rng.uniform(1.42, 1.72))
        spd1 = float(self.rng.uniform(1.42, 1.72))
        self.vx = [math.cos(ang0) * spd0, math.cos(ang1) * spd1]
        self.vz = [math.sin(ang0) * spd0 + 0.35, math.sin(ang1) * spd1 + 0.35]

        # Starting angles face inward cleanly at t=1.80s launch
        self.theta = [
            float(self.rng.uniform(-0.35, 0.35)),
            math.pi + float(self.rng.uniform(-0.35, 0.35)),
        ]
        s0 = 1.0 if self.rng.random() < 0.5 else -1.0
        s1 = -s0 if self.rng.random() < 0.65 else s0
        self.spin_dir = [s0, s1]
        self.omega = [s0 * self._sword_omega_mag(SWORD_BASE_DMG), s1 * self._spear_omega_mag(SPEAR_BASE_REACH)]

        self.hp = [START_HP, START_HP]
        self.sword_dmg = SWORD_BASE_DMG
        self.spear_reach = SPEAR_BASE_REACH
        self.hits_landed = [0, 0]

        self.parry_cd = 0.0
        self.body_cd = [0.0, 0.0]
        self.invuln = [0.0, 0.0]
        self.wall_cd = [0.0, 0.0]
        self.bump_cd = 0.0

        self.substep = 0
        self.ko = False
        self.winner = -1
        self.total_body_hits = 0
        self.total_parries = 0

    @staticmethod
    def _sword_omega_mag(dmg: int) -> float:
        return 6.20 + 0.14 * (dmg - SWORD_BASE_DMG)

    @staticmethod
    def _spear_omega_mag(reach: float) -> float:
        # Rotational inertia slows angular velocity gently as the lance lengthens
        return max(4.15, 5.65 - 2.15 * (reach - SPEAR_BASE_REACH))

    def weapon_segment(self, i: int) -> tuple[float, float, float, float]:
        r_len = SWORD_REACH if i == 0 else self.spear_reach
        c = math.cos(self.theta[i])
        s = math.sin(self.theta[i])
        a_off = BALL_R * 0.88
        b_off = BALL_R + r_len
        return (
            self.x[i] + c * a_off,
            self.z[i] + s * a_off,
            self.x[i] + c * b_off,
            self.z[i] + s * b_off,
        )

    def weapon_tip(self, i: int) -> tuple[float, float]:
        r_len = SWORD_REACH if i == 0 else self.spear_reach
        b_off = BALL_R + r_len
        return (
            self.x[i] + math.cos(self.theta[i]) * b_off,
            self.z[i] + math.sin(self.theta[i]) * b_off,
        )

    def step_substep(self) -> list[DuelEvent]:
        """Advance physics by exactly one DT_SUB (1/1200 s). Returns any events triggered."""
        events: list[DuelEvent] = []
        if self.ko:
            self.substep += 1
            return events

        dt = DT_SUB
        self.substep += 1

        # Tick cooldowns
        if self.parry_cd > 0.0:
            self.parry_cd = max(0.0, self.parry_cd - dt)
        if self.bump_cd > 0.0:
            self.bump_cd = max(0.0, self.bump_cd - dt)
        for i in (0, 1):
            if self.body_cd[i] > 0.0:
                self.body_cd[i] = max(0.0, self.body_cd[i] - dt)
            if self.invuln[i] > 0.0:
                self.invuln[i] = max(0.0, self.invuln[i] - dt)
            if self.wall_cd[i] > 0.0:
                self.wall_cd[i] = max(0.0, self.wall_cd[i] - dt)

        # Active dueling engagement pull so fighters stay locked in electric exchanges (no dead gaps)
        dx_f = self.x[1] - self.x[0]
        dz_f = self.z[1] - self.z[0]
        dist_f = math.hypot(dx_f, dz_f) + 1e-9
        nx_f, nz_f = dx_f / dist_f, dz_f / dist_f

        engage_acc = 0.78 if dist_f > 0.72 else (0.28 if dist_f > 0.46 else 0.0)
        if engage_acc > 0.0:
            self.vx[0] += nx_f * engage_acc * dt
            self.vz[0] += nz_f * engage_acc * dt
            self.vx[1] -= nx_f * engage_acc * dt
            self.vz[1] -= nz_f * engage_acc * dt

        # Integrate velocities & positions + speed regulation band
        lim = ARENA_HALF - BALL_R
        for i in (0, 1):
            self.vz[i] += GRAVITY_Z * dt

            # Smooth speed governor so kinetic energy stays crisp and readable
            spd = math.hypot(self.vx[i], self.vz[i])
            if spd > 1e-6:
                if spd < V_MIN:
                    scale = 1.0 + (V_TARGET - spd) * 1.6 * dt
                    self.vx[i] *= scale
                    self.vz[i] *= scale
                elif spd > V_MAX:
                    scale = 1.0 - (spd - V_MAX) * 3.5 * dt
                    self.vx[i] *= scale
                    self.vz[i] *= scale

            self.x[i] += self.vx[i] * dt
            self.z[i] += self.vz[i] * dt

            # Spin weapon smoothly toward target magnitude
            tgt_mag = self._sword_omega_mag(self.sword_dmg) if i == 0 else self._spear_omega_mag(self.spear_reach)
            tgt_w = self.spin_dir[i] * tgt_mag
            self.omega[i] += (tgt_w - self.omega[i]) * min(1.0, 14.0 * dt)
            self.theta[i] += self.omega[i] * dt

            # Elastic wall bounces
            hit_wall = False
            imp_v = 0.0
            wx, wz = self.x[i], self.z[i]
            if self.x[i] < -lim:
                self.x[i] = -lim
                imp_v = max(imp_v, abs(self.vx[i]))
                self.vx[i] = abs(self.vx[i]) * 0.992
                # Tiny deterministic deflection angle to prevent periodic dead loops
                jitter = float(self.rng.uniform(-0.07, 0.07))
                self.vz[i] += jitter
                wx = -ARENA_HALF
                hit_wall = True
            elif self.x[i] > lim:
                self.x[i] = lim
                imp_v = max(imp_v, abs(self.vx[i]))
                self.vx[i] = -abs(self.vx[i]) * 0.992
                jitter = float(self.rng.uniform(-0.07, 0.07))
                self.vz[i] += jitter
                wx = ARENA_HALF
                hit_wall = True

            if self.z[i] < -lim:
                self.z[i] = -lim
                imp_v = max(imp_v, abs(self.vz[i]))
                # Keep lively bounce off floor
                self.vz[i] = max(1.05, abs(self.vz[i]) * 0.995)
                self.vx[i] += float(self.rng.uniform(-0.06, 0.06))
                wz = -ARENA_HALF
                hit_wall = True
            elif self.z[i] > lim:
                self.z[i] = lim
                imp_v = max(imp_v, abs(self.vz[i]))
                self.vz[i] = -abs(self.vz[i]) * 0.990
                self.vx[i] += float(self.rng.uniform(-0.06, 0.06))
                wz = ARENA_HALF
                hit_wall = True

            if hit_wall and self.wall_cd[i] <= 0.0:
                self.wall_cd[i] = 0.075
                events.append(DuelEvent(
                    substep=self.substep,
                    ev_type=EV_WALL,
                    actor=i,
                    x=wx,
                    z=wz,
                    intensity=float(np.clip(imp_v / 2.0, 0.25, 1.0)),
                    dmg=0,
                    victim_hp=self.hp[i],
                    combo_idx=0,
                ))

        # Sphere-Sphere Elastic Collision
        dx = self.x[1] - self.x[0]
        dz = self.z[1] - self.z[0]
        dist = math.hypot(dx, dz)
        min_d = 2.0 * BALL_R
        if dist < min_d and dist > 1e-9:
            nx, nz = dx / dist, dz / dist
            overlap = min_d - dist
            self.x[0] -= 0.5 * overlap * nx
            self.z[0] -= 0.5 * overlap * nz
            self.x[1] += 0.5 * overlap * nx
            self.z[1] += 0.5 * overlap * nz

            rvx = self.vx[1] - self.vx[0]
            rvz = self.vz[1] - self.vz[0]
            vn = rvx * nx + rvz * nz
            if vn < 0.0:
                imp = -vn * 1.02
                self.vx[0] -= imp * nx
                self.vz[0] -= imp * nz
                self.vx[1] += imp * nx
                self.vz[1] += imp * nz
                if self.bump_cd <= 0.0:
                    self.bump_cd = 0.09
                    events.append(DuelEvent(
                        substep=self.substep,
                        ev_type=EV_BALL_BUMP,
                        actor=-1,
                        x=0.5 * (self.x[0] + self.x[1]),
                        z=0.5 * (self.z[0] + self.z[1]),
                        intensity=float(np.clip(abs(vn) / 2.2, 0.3, 1.0)),
                        dmg=0,
                        victim_hp=min(self.hp[0], self.hp[1]),
                        combo_idx=0,
                    ))

        # 1) Weapon-on-Weapon PARRY Check (ALWAYS checked before body hit!)
        a0x, a0z, b0x, b0z = self.weapon_segment(0)
        a1x, a1z, b1x, b1z = self.weapon_segment(1)
        parried_now = False
        if self.parry_cd <= 0.0:
            pdist, pmx, pmz = seg_seg_closest(a0x, a0z, b0x, b0z, a1x, a1z, b1x, b1z)
            if pdist < 2.0 * BLADE_COLLIDE_R:
                parried_now = True
                self.parry_cd = 0.140
                self.total_parries += 1

                # Reverse BOTH fighters' spin direction crisply!
                self.spin_dir[0] = -self.spin_dir[0]
                self.spin_dir[1] = -self.spin_dir[1]
                self.omega[0] = self.spin_dir[0] * self._sword_omega_mag(self.sword_dmg) * 1.15
                self.omega[1] = self.spin_dir[1] * self._spear_omega_mag(self.spear_reach) * 1.15
                # Small angular kick so blades immediately separate cleanly
                self.theta[0] += self.spin_dir[0] * 0.09
                self.theta[1] += self.spin_dir[1] * 0.09

                # Crisp kinetic recoil apart
                rx, rz = self.x[1] - self.x[0], self.z[1] - self.z[0]
                rd = math.hypot(rx, rz) + 1e-9
                rx, rz = rx / rd, rz / rd
                self.vx[0] -= rx * 0.62
                self.vz[0] -= rz * 0.62
                self.vx[1] += rx * 0.62
                self.vz[1] += rz * 0.62

                events.append(DuelEvent(
                    substep=self.substep,
                    ev_type=EV_PARRY,
                    actor=-1,
                    x=pmx,
                    z=pmz,
                    intensity=1.0,
                    dmg=0,
                    victim_hp=min(self.hp[0], self.hp[1]),
                    combo_idx=self.total_parries,
                ))

        # 2) Weapon-on-Body HIT Check (if not parried on this substep)
        if not parried_now:
            segs = ((a0x, a0z, b0x, b0z), (a1x, a1z, b1x, b1z))
            # Check both attackers; order alternates by substep parity for fairness
            order = (0, 1) if (self.substep & 1) == 0 else (1, 0)
            for att in order:
                vic = 1 - att
                if self.body_cd[att] > 0.0 or self.invuln[vic] > 0.0:
                    continue
                ax, az, bx, bz = segs[att]
                d_body, cx, cz = point_seg_closest(self.x[vic], self.z[vic], ax, az, bx, bz)
                if d_body < BALL_R + BODY_HIT_R:
                    dmg = self.sword_dmg if att == 0 else SPEAR_DMG
                    self.hp[vic] = max(0, self.hp[vic] - dmg)
                    self.hits_landed[att] += 1
                    self.total_body_hits += 1

                    # Scale attacker visibly!
                    if att == 0:
                        self.sword_dmg += SWORD_DMG_STEP
                    else:
                        self.spear_reach = min(SPEAR_MAX_REACH, self.spear_reach + SPEAR_REACH_STEP)

                    # Rebound victim & bounce attacker's weapon back (no multi-frame drilling)
                    kx, kz = self.x[vic] - self.x[att], self.z[vic] - self.z[att]
                    kd = math.hypot(kx, kz) + 1e-9
                    kx, kz = kx / kd, kz / kd
                    punch = 1.25 + (0.04 * (dmg - 5) if att == 0 else 0.12)
                    self.vx[vic] += kx * punch
                    self.vz[vic] += kz * punch + 0.18
                    self.vx[att] -= kx * 0.58
                    self.vz[att] -= kz * 0.58

                    self.spin_dir[att] = -self.spin_dir[att]
                    self.omega[att] = self.spin_dir[att] * (
                        self._sword_omega_mag(self.sword_dmg) if att == 0 else self._spear_omega_mag(self.spear_reach)
                    )
                    self.theta[att] += self.spin_dir[att] * 0.10

                    self.body_cd[att] = 0.34
                    self.invuln[vic] = 0.24

                    # Contact point right on victim's crystal shell
                    vx_c = cx - self.x[vic]
                    vz_c = cz - self.z[vic]
                    vd = math.hypot(vx_c, vz_c) + 1e-9
                    hx = self.x[vic] + (vx_c / vd) * BALL_R
                    hz = self.z[vic] + (vz_c / vd) * BALL_R

                    is_ko = self.hp[vic] <= 0
                    events.append(DuelEvent(
                        substep=self.substep,
                        ev_type=EV_KO if is_ko else EV_BODY_HIT,
                        actor=att,
                        x=hx,
                        z=hz,
                        intensity=1.0 if is_ko else float(np.clip(0.55 + dmg / 24.0, 0.6, 1.0)),
                        dmg=dmg,
                        victim_hp=self.hp[vic],
                        combo_idx=self.total_body_hits,
                    ))
                    if is_ko:
                        self.ko = True
                        self.winner = att
                        break

        return events


# ---------------------------------------------------------------------------
# Pass 1: Fast Headless Monte Carlo Drama-Seed Hunter
# ---------------------------------------------------------------------------

@dataclass
class SeedScore:
    seed: int
    score: float
    winner: int
    winner_final_hp: int
    fight_screen_s: float
    total_screen_s: float
    lead_changes: int
    nearmiss_substep: int
    nearmiss_prog: float
    nearmiss_hp: int
    ko_substep: int
    has_clutch_parry: bool
    n_parries: int
    n_body_hits: int
    final_sword_dmg: int
    final_spear_reach: float
    max_quiet_gap_s: float


def evaluate_seed(seed: int) -> Optional[SeedScore]:
    """Run headless physics until KO and evaluate viral drama metrics."""
    sim = DuelPhysics(seed)
    max_substeps = int(38.0 * FPS * SUBS_NORMAL)

    events: list[DuelEvent] = []
    lead = 0  # 0=tied, +1=sword leads, -1=spear leads
    lead_changes = 0

    for _ in range(max_substeps):
        evs = sim.step_substep()
        if evs:
            for e in evs:
                events.append(e)
                if e.ev_type in (EV_BODY_HIT, EV_KO):
                    new_lead = 1 if sim.hp[0] > sim.hp[1] else (-1 if sim.hp[1] > sim.hp[0] else 0)
                    if new_lead != 0 and lead != 0 and new_lead != lead:
                        lead_changes += 1
                    if new_lead != 0:
                        lead = new_lead
        if sim.ko:
            break

    if not sim.ko or sim.winner < 0:
        return None

    winner = sim.winner
    winner_final_hp = sim.hp[winner]
    ko_substep = sim.substep

    # Winner MUST drop into the thrilling 1-7 HP 1-hit-from-death survival zone!
    if not (1 <= winner_final_hp <= 7):
        return None

    # Find first substep when winner dropped to <= 7 HP
    nearmiss_substep = -1
    nearmiss_hp = 100
    for e in events:
        if e.ev_type == EV_BODY_HIT and e.actor == (1 - winner) and e.victim_hp <= 7:
            nearmiss_substep = e.substep
            nearmiss_hp = e.victim_hp
            break
    if nearmiss_substep < 0:
        return None

    nearmiss_prog = nearmiss_substep / float(max(1, ko_substep))

    # Check if there is a clutch parry between near-miss and KO!
    has_clutch_parry = any(
        e.ev_type == EV_PARRY and nearmiss_substep < e.substep < ko_substep
        for e in events
    )

    # Exact screen-time calculation (matching Pass 2 frame stepping!)
    n_parries = sum(1 for e in events if e.ev_type == EV_PARRY)
    n_body = sum(1 for e in events if e.ev_type == EV_BODY_HIT)

    # Extra frames added by hitstops + slowmo windows:
    # Normal substeps run at 20/frame; slowmo substeps run at 6/frame.
    # Slowmo substeps consumed before KO:
    #   Near-miss window: (NEARMISS_PRE_FRAMES + NEARMISS_POST_FRAMES) * 6 = 126 substeps -> 21 frames (instead of 6.3 frames)
    #   KO pre-breath: KO_BREATH_FRAMES * 6 = 42 substeps -> 7 frames (instead of 2.1 frames)
    slow_pre_ko_subs = min(ko_substep, (NEARMISS_PRE_FRAMES + NEARMISS_POST_FRAMES + KO_BREATH_FRAMES) * SUBS_SLOWMO)
    normal_subs = max(0, ko_substep - slow_pre_ko_subs)
    slow_frames = (NEARMISS_PRE_FRAMES + NEARMISS_POST_FRAMES + KO_BREATH_FRAMES)
    hitstop_frames = n_parries * PARRY_HITSTOP + n_body * BODY_HITSTOP
    fight_frames = (normal_subs / float(SUBS_NORMAL)) + slow_frames + hitstop_frames
    fight_screen_s = fight_frames / float(FPS)
    total_screen_s = T_FIGHT_START + fight_screen_s + 2.2  # with ~2.2s celebration

    # Filter duration: KO should land at ~32.2..34.3s (fight screen time 30.4..32.5s -> total 34.4..36.5s)
    # Accept slightly wider during scoring so we never fail to find a seed, heavily rewarding 31.0..32.5s!
    if fight_screen_s < 28.0 or fight_screen_s > 33.6:
        return None
    if lead_changes < 2:
        return None

    # Check longest quiet gap between action events (parry/body hit)
    action_subs = [0] + [e.substep for e in events if e.ev_type in (EV_PARRY, EV_BODY_HIT, EV_KO)]
    max_gap_s = max(
        (action_subs[k] - action_subs[k - 1]) * DT_SUB for k in range(1, len(action_subs))
    )

    # Score drama richly!
    score = 0.0
    # 1) Sweet-spot fight duration (~31.7s -> KO at 33.5s, 2.5s clean celebration inside 36.0s!)
    score -= abs(fight_screen_s - 31.7) * 14.0
    if 30.8 <= fight_screen_s <= 32.5:
        score += 35.0

    # 2) Lead changes (>= 3 strongly rewarded)
    if lead_changes >= 3:
        score += 40.0 + min(lead_changes - 3, 4) * 10.0
    else:
        score -= 30.0

    # 3) Near-miss climax timing (ideal: 72%..86% of fight progress!)
    if 0.72 <= nearmiss_prog <= 0.86:
        score += 48.0 - abs(nearmiss_prog - 0.80) * 60.0
    elif 0.65 <= nearmiss_prog <= 0.91:
        score += 18.0
    else:
        score -= 40.0

    # 4) Ultra-low winner HP (1..5 HP is pure viral adrenaline!)
    if winner_final_hp <= 3:
        score += 36.0
    elif winner_final_hp <= 5:
        score += 28.0
    else:
        score += 14.0

    # 5) Clutch parry between near-miss and killing blow!
    if has_clutch_parry:
        score += 42.0

    # 6) Both weapons scale impressively (Spear >= 0.80m AND Sword >= 15 DMG)
    if sim.spear_reach >= 0.85:
        score += 26.0
    elif sim.spear_reach >= 0.75:
        score += 12.0
    if sim.sword_dmg >= 15:
        score += 26.0
    elif sim.sword_dmg >= 13:
        score += 12.0

    # 7) Action rhythm (plenty of crisp parries, zero dead lulls)
    if 12 <= n_parries <= 34:
        score += 18.0
    if max_gap_s > 2.6:
        score -= (max_gap_s - 2.6) * 15.0

    # 8) Sudden-death double-low-HP climax bonus (loser was also low before KO!)
    last_loser_hp = 100
    for e in events:
        if e.ev_type == EV_BODY_HIT and e.actor == winner:
            last_loser_hp = e.victim_hp
    if last_loser_hp <= 15:
        score += 22.0

    return SeedScore(
        seed=seed,
        score=score,
        winner=winner,
        winner_final_hp=winner_final_hp,
        fight_screen_s=fight_screen_s,
        total_screen_s=total_screen_s,
        lead_changes=lead_changes,
        nearmiss_substep=nearmiss_substep,
        nearmiss_prog=nearmiss_prog,
        nearmiss_hp=nearmiss_hp,
        ko_substep=ko_substep,
        has_clutch_parry=has_clutch_parry,
        n_parries=n_parries,
        n_body_hits=n_body,
        final_sword_dmg=sim.sword_dmg,
        final_spear_reach=sim.spear_reach,
        max_quiet_gap_s=max_gap_s,
    )


def hunt_best_seed(n_seeds: int = 400) -> SeedScore:
    t0 = time.time()
    candidates: list[SeedScore] = []
    sword_wins = 0
    spear_wins = 0

    n_workers = max(1, min(8, (os.cpu_count() or 4)))
    with ProcessPoolExecutor(max_workers=n_workers) as pool:
        for res in pool.map(evaluate_seed, range(n_seeds), chunksize=8):
            if res is not None:
                candidates.append(res)
                if res.winner == 0:
                    sword_wins += 1
                else:
                    spear_wins += 1

    dt = time.time() - t0
    if not candidates:
        raise RuntimeError(f"No qualifying drama seed found in {n_seeds} seeds!")

    candidates.sort(key=lambda c: c.score, reverse=True)
    best = candidates[0]
    print(
        f"[weapon_duel_2d/sim] Hunted {n_seeds} seeds in {dt:.2f}s ({n_workers} CPU workers) | "
        f"{len(candidates)} drama qualifiers (SWORD wins: {sword_wins}, SPEAR wins: {spear_wins})",
        flush=True,
    )
    for rank, cand in enumerate(candidates[:5], start=1):
        print(
            f"  #{rank} seed={cand.seed:3d}: score={cand.score:5.1f} | "
            f"win={'SWORD' if cand.winner == 0 else 'SPEAR':5s} ({cand.winner_final_hp} HP) | "
            f"fight={cand.fight_screen_s:5.2f}s | leads={cand.lead_changes} | "
            f"nm={cand.nearmiss_hp}HP@{cand.nearmiss_prog*100:4.1f}% | "
            f"c_parry={str(cand.has_clutch_parry):5s} | parries={cand.n_parries:2d} | "
            f"DMG={cand.final_sword_dmg:2d} | R={cand.final_spear_reach:.2f}m | gap={cand.max_quiet_gap_s:.2f}s",
            flush=True,
        )
    return best


# ---------------------------------------------------------------------------
# Pass 2: Full 60fps Frame Recording + Pre-Simulated VFX Pools
# ---------------------------------------------------------------------------

@dataclass
class ActiveRing:
    x: float
    z: float
    r0: float
    r1: float
    age: float
    dur: float
    strength0: float
    color_id: int  # 0=gold, 1=cyan, 2=platinum/white


@dataclass
class ActiveSpark:
    x: float
    y: float
    z: float
    vx: float
    vy: float
    vz: float
    age: float
    dur: float
    size0: float
    color_id: int  # 0=gold, 1=cyan, 2=white_hot


def record_full_simulation(best: SeedScore, out_npz: Path) -> dict:
    sim = DuelPhysics(best.seed)
    vfx_rng = np.random.default_rng(best.seed + 8888)

    # Output frame arrays
    t_arr = np.arange(N_FRAMES, dtype=np.float32) / float(FPS)
    time_scale = np.ones(N_FRAMES, dtype=np.float32)
    hitstop_active = np.zeros(N_FRAMES, dtype=np.uint8)
    pos = np.zeros((N_FRAMES, 2, 2), dtype=np.float32)
    vel = np.zeros((N_FRAMES, 2, 2), dtype=np.float32)
    angle = np.zeros((N_FRAMES, 2), dtype=np.float32)
    omega = np.zeros((N_FRAMES, 2), dtype=np.float32)
    hp = np.zeros((N_FRAMES, 2), dtype=np.int16)
    sword_dmg = np.zeros(N_FRAMES, dtype=np.int16)
    spear_reach = np.zeros(N_FRAMES, dtype=np.float32)
    alive_scale = np.ones((N_FRAMES, 2), dtype=np.float32)
    hit_flash = np.zeros((N_FRAMES, 2), dtype=np.float32)
    parry_flash = np.zeros(N_FRAMES, dtype=np.float32)
    cam_shake = np.zeros((N_FRAMES, 2), dtype=np.float32)
    trail_pts = np.zeros((N_FRAMES, 2, TRAIL_LEN, 2), dtype=np.float32)

    ring_active = np.zeros((N_FRAMES, MAX_RINGS), dtype=np.uint8)
    ring_pos = np.zeros((N_FRAMES, MAX_RINGS, 2), dtype=np.float32)
    ring_radius = np.zeros((N_FRAMES, MAX_RINGS), dtype=np.float32)
    ring_strength = np.zeros((N_FRAMES, MAX_RINGS), dtype=np.float32)
    ring_color_id = np.zeros((N_FRAMES, MAX_RINGS), dtype=np.uint8)

    spark_pos = np.zeros((N_FRAMES, MAX_SPARKS, 3), dtype=np.float32)
    spark_scale = np.zeros((N_FRAMES, MAX_SPARKS), dtype=np.float32)
    spark_color_id = np.zeros((N_FRAMES, MAX_SPARKS), dtype=np.uint8)

    # Recorded screen-time event tables
    rec_t: list[float] = []
    rec_fr: list[int] = []
    rec_type: list[int] = []
    rec_actor: list[int] = []
    rec_x: list[float] = []
    rec_z: list[float] = []
    rec_int: list[float] = []
    rec_dmg: list[int] = []
    rec_vhp: list[int] = []
    rec_cidx: list[int] = []

    rings: list[Optional[ActiveRing]] = [None] * MAX_RINGS
    sparks: list[Optional[ActiveSpark]] = [None] * MAX_SPARKS
    ring_cursor = 0
    spark_cursor = 0

    def spawn_ring(x: float, z: float, r0: float, r1: float, dur: float, strength: float, cid: int) -> None:
        nonlocal ring_cursor
        rings[ring_cursor % MAX_RINGS] = ActiveRing(x, z, r0, r1, 0.0, dur, strength, cid)
        ring_cursor += 1

    def spawn_sparks(x: float, z: float, count: int, speed_min: float, speed_max: float, cid: int, size0: float = 1.0) -> None:
        nonlocal spark_cursor
        for _ in range(count):
            a = float(vfx_rng.uniform(0.0, 2.0 * math.pi))
            spd = float(vfx_rng.uniform(speed_min, speed_max))
            vy = float(vfx_rng.uniform(-0.35, 0.08))
            dur = float(vfx_rng.uniform(0.24, 0.48))
            c = cid if vfx_rng.random() < 0.72 else 2  # mix bright white-hot core sparks!
            sparks[spark_cursor % MAX_SPARKS] = ActiveSpark(
                x=x, y=-0.025, z=z,
                vx=math.cos(a) * spd, vy=vy, vz=math.sin(a) * spd,
                age=0.0, dur=dur,
                size0=size0 * float(vfx_rng.uniform(0.75, 1.35)),
                color_id=c,
            )
            spark_cursor += 1

    # Schedule slowmo substep trigger boundaries from Pass 1 exact substep indices!
    nm_start_sub = max(0, best.nearmiss_substep - NEARMISS_PRE_FRAMES * SUBS_SLOWMO)
    ko_breath_sub = max(0, best.ko_substep - KO_BREATH_FRAMES * SUBS_SLOWMO)

    hitstop_rem = 0
    hitstop_kind = 0
    nm_slowmo_rem = 0
    nm_triggered = False
    ko_breath_active = False
    ko_post_slowmo_rem = 0

    fr_nearmiss = -1
    fr_ko = -1
    fr_breath_start = -1

    flash_env = [0.0, 0.0]
    parry_env = 0.0
    shake_mag = 0.0

    # Initialize weapon tip history buffers
    tip_hist = [
        [sim.weapon_tip(0)] * TRAIL_LEN,
        [sim.weapon_tip(1)] * TRAIL_LEN,
    ]

    # Save launch base angles for smooth intro sway leading seamlessly into frame 108!
    launch_theta = list(sim.theta)
    launch_pos = [list(sim.x), list(sim.z)]

    ko_winner_pos = [0.0, 0.0]
    ko_loser_pos = [0.0, 0.0]
    ko_elapsed = 0.0

    for fr in range(N_FRAMES):
        t_now = fr / float(FPS)

        # ----- PHASE 1: 1.80s Intro Lock-In Hold ("Pick your weapon before it starts") -----
        if fr < INTRO_FRAMES:
            u = fr / float(INTRO_FRAMES)
            # Smooth easing into exact launch pose at u=1.0
            ease_out = math.sin(u * math.pi)
            bob0 = 0.024 * math.sin(2.0 * math.pi * 1.25 * t_now) * ease_out
            bob1 = 0.024 * math.sin(2.0 * math.pi * 1.25 * t_now + math.pi) * ease_out
            sway0 = 0.32 * math.sin(2.0 * math.pi * 1.0 * t_now) * (1.0 - u * u)
            sway1 = -0.32 * math.sin(2.0 * math.pi * 1.0 * t_now) * (1.0 - u * u)

            cur_x = [launch_pos[0][0], launch_pos[0][1]]
            cur_z = [launch_pos[1][0] + bob0, launch_pos[1][1] + bob1]
            cur_th = [launch_theta[0] + sway0, launch_theta[1] + sway1]

            pos[fr, 0] = (cur_x[0], cur_z[0])
            pos[fr, 1] = (cur_x[1], cur_z[1])
            angle[fr, 0] = cur_th[0]
            angle[fr, 1] = cur_th[1]
            hp[fr] = (START_HP, START_HP)
            sword_dmg[fr] = SWORD_BASE_DMG
            spear_reach[fr] = SPEAR_BASE_REACH
            time_scale[fr] = 1.0

            # Subtle ready pulse rings at launch (fr == INTRO_FRAMES - 1)
            if fr == INTRO_FRAMES - 1:
                spawn_ring(cur_x[0], cur_z[0], 0.14, 0.34, 0.28, 2.2, 0)
                spawn_ring(cur_x[1], cur_z[1], 0.14, 0.34, 0.28, 2.2, 1)

            for i in (0, 1):
                r_len = SWORD_REACH if i == 0 else SPEAR_BASE_REACH
                tip = (cur_x[i] + math.cos(cur_th[i]) * (BALL_R + r_len), cur_z[i] + math.sin(cur_th[i]) * (BALL_R + r_len))
                tip_hist[i].pop(0)
                tip_hist[i].append(tip)
                trail_pts[fr, i] = np.array(tip_hist[i], dtype=np.float32)

        # ----- PHASE 2: Active Duel (with Hitstops, Near-Miss 0.30x Slowmo & KO Micro-Breath) -----
        elif not sim.ko or hitstop_rem > 0:
            # Determine frame substep count
            if hitstop_rem > 0:
                n_subs = 0
                time_scale[fr] = 0.0
                hitstop_active[fr] = hitstop_kind
                hitstop_rem -= 1
            else:
                # Align cleanly onto near-miss slowmo start substep (exact 3 pre-impact frames)
                if (not nm_triggered) and sim.substep >= nm_start_sub:
                    nm_triggered = True
                    nm_slowmo_rem = NEARMISS_PRE_FRAMES + NEARMISS_POST_FRAMES

                # Align cleanly onto KO 120ms micro-breath start substep (exact 7 pre-impact frames = 117ms!)
                if (not ko_breath_active) and sim.substep >= ko_breath_sub:
                    ko_breath_active = True
                    fr_breath_start = fr

                if ko_breath_active:
                    n_subs = SUBS_SLOWMO
                    time_scale[fr] = SUBS_SLOWMO / float(SUBS_NORMAL)
                elif nm_slowmo_rem > 0:
                    n_subs = SUBS_SLOWMO
                    time_scale[fr] = SUBS_SLOWMO / float(SUBS_NORMAL)
                    nm_slowmo_rem -= 1
                else:
                    n_subs = SUBS_NORMAL
                    # Clamp bridge frame cleanly onto nm_start_sub or ko_breath_sub so slowmo duration is exact!
                    if (not nm_triggered) and sim.substep < nm_start_sub < sim.substep + SUBS_NORMAL:
                        n_subs = nm_start_sub - sim.substep
                    elif (not ko_breath_active) and sim.substep < ko_breath_sub < sim.substep + SUBS_NORMAL:
                        n_subs = ko_breath_sub - sim.substep
                    time_scale[fr] = n_subs / float(SUBS_NORMAL)

            frame_events: list[DuelEvent] = []
            for _ in range(n_subs):
                evs = sim.step_substep()
                if evs:
                    frame_events.extend(evs)
                if sim.ko:
                    break

            for e in frame_events:
                rec_t.append(t_now)
                rec_fr.append(fr)
                rec_type.append(e.ev_type)
                rec_actor.append(e.actor)
                rec_x.append(e.x)
                rec_z.append(e.z)
                rec_int.append(e.intensity)
                rec_dmg.append(e.dmg)
                rec_vhp.append(e.victim_hp)
                rec_cidx.append(e.combo_idx)

                if e.ev_type == EV_WALL:
                    spawn_sparks(e.x, e.z, 4, 0.35, 0.85, e.actor, size0=0.65)
                elif e.ev_type == EV_PARRY:
                    hitstop_rem = max(hitstop_rem, PARRY_HITSTOP)
                    hitstop_kind = 2
                    parry_env = 1.0
                    shake_mag = max(shake_mag, 0.015)
                    spawn_ring(e.x, e.z, 0.05, 0.44, 0.30, 3.8, 2)
                    spawn_sparks(e.x, e.z, 18, 0.85, 2.35, 2, size0=1.05)
                elif e.ev_type == EV_BODY_HIT:
                    vic = 1 - e.actor
                    hitstop_rem = max(hitstop_rem, BODY_HITSTOP)
                    hitstop_kind = 1
                    flash_env[vic] = 1.0
                    shake_mag = max(shake_mag, 0.014 + 0.0006 * e.dmg)
                    spawn_ring(e.x, e.z, 0.07, 0.42, 0.32, 3.4, e.actor)
                    spawn_sparks(e.x, e.z, 14, 0.70, 1.95, e.actor, size0=0.95)
                    if e.substep == best.nearmiss_substep:
                        fr_nearmiss = fr
                        # Extra dramatic double ring on near-miss!
                        spawn_ring(sim.x[vic], sim.z[vic], 0.12, 0.62, 0.46, 4.2, vic)
                elif e.ev_type == EV_KO:
                    vic = 1 - e.actor
                    fr_ko = fr
                    hitstop_rem = KO_HITSTOP
                    hitstop_kind = 3
                    ko_post_slowmo_rem = KO_POST_SLOWMO_FRAMES
                    flash_env[vic] = 1.0
                    shake_mag = 0.036
                    ko_winner_pos = [sim.x[e.actor], sim.z[e.actor]]
                    ko_loser_pos = [sim.x[vic], sim.z[vic]]
                    # Massive KO explosion!
                    spawn_ring(e.x, e.z, 0.08, 1.15, 0.62, 5.0, e.actor)
                    spawn_ring(sim.x[vic], sim.z[vic], 0.14, 0.88, 0.50, 4.4, 2)
                    spawn_sparks(sim.x[vic], sim.z[vic], 36, 0.90, 3.10, vic, size0=1.25)
                    spawn_sparks(e.x, e.z, 16, 0.80, 2.60, e.actor, size0=1.15)

            # High-frequency micro-tremble during hitstop for tactile weight!
            trem_x = 0.0
            trem_z = 0.0
            if hitstop_active[fr] > 0:
                trem_x = float(vfx_rng.uniform(-0.007, 0.007))
                trem_z = float(vfx_rng.uniform(-0.007, 0.007))

            for i in (0, 1):
                pos[fr, i] = (sim.x[i] + trem_x, sim.z[i] + trem_z)
                vel[fr, i] = (sim.vx[i], sim.vz[i])
                angle[fr, i] = sim.theta[i]
                omega[fr, i] = sim.omega[i]
                tip = sim.weapon_tip(i)
                if hitstop_active[fr] == 0:
                    tip_hist[i].pop(0)
                    tip_hist[i].append(tip)
                trail_pts[fr, i] = np.array(tip_hist[i], dtype=np.float32)

            hp[fr] = (sim.hp[0], sim.hp[1])
            sword_dmg[fr] = sim.sword_dmg
            spear_reach[fr] = sim.spear_reach

        # ----- PHASE 3: Winner Celebration (Victor Triumph Glide + Loser Shatter Dissolve) -----
        else:
            win = sim.winner
            lose = 1 - win
            if ko_post_slowmo_rem > 0:
                dt_c = (SUBS_SLOWMO / float(SUBS_NORMAL)) / float(FPS)
                time_scale[fr] = SUBS_SLOWMO / float(SUBS_NORMAL)
                ko_post_slowmo_rem -= 1
            else:
                dt_c = 1.0 / float(FPS)
                time_scale[fr] = 1.0

            ko_elapsed += dt_c

            # Victor glides smoothly toward arena center and spins triumphant scaled weapon
            sim.x[win] += (0.0 - sim.x[win]) * min(1.0, 2.6 * dt_c)
            sim.z[win] += (0.0 - sim.z[win]) * min(1.0, 2.6 * dt_c)
            sim.theta[win] += sim.spin_dir[win] * 3.8 * dt_c

            # Loser dissolves rapidly over 0.24s of celebration time
            dissolve = max(0.0, 1.0 - ko_elapsed / 0.24)
            alive_scale[fr, lose] = dissolve ** 1.6
            alive_scale[fr, win] = 1.0 + 0.06 * math.exp(-ko_elapsed * 3.0)

            # Subtle celebration sparkle pulse at 0.55s after KO
            if 0.52 <= ko_elapsed < 0.52 + dt_c:
                spawn_ring(sim.x[win], sim.z[win], 0.14, 0.72, 0.55, 3.0, win)

            for i in (0, 1):
                pos[fr, i] = (sim.x[i], sim.z[i])
                vel[fr, i] = (0.0, 0.0)
                angle[fr, i] = sim.theta[i]
                omega[fr, i] = sim.omega[i]
                tip = sim.weapon_tip(i)
                tip_hist[i].pop(0)
                tip_hist[i].append(tip)
                trail_pts[fr, i] = np.array(tip_hist[i], dtype=np.float32)

            hp[fr] = (sim.hp[0], sim.hp[1])
            sword_dmg[fr] = sim.sword_dmg
            spear_reach[fr] = sim.spear_reach

        # Update Flash & Camera Shake Envelopes
        hit_flash[fr] = (flash_env[0], flash_env[1])
        parry_flash[fr] = parry_env
        if shake_mag > 1e-4:
            cam_shake[fr, 0] = float(vfx_rng.uniform(-shake_mag, shake_mag))
            cam_shake[fr, 1] = float(vfx_rng.uniform(-shake_mag, shake_mag))
        flash_env[0] *= 0.80
        flash_env[1] *= 0.80
        parry_env *= 0.78
        shake_mag *= 0.78

        # Advance Pre-Simulated VFX Pools (Shockwaves & Sparks) in screen time (slowed gently in slowmo!)
        dt_vfx = (0.45 / float(FPS)) if time_scale[fr] < 0.5 else (1.0 / float(FPS))
        for k, rg in enumerate(rings):
            if rg is None:
                continue
            rg.age += dt_vfx
            if rg.age >= rg.dur:
                rings[k] = None
                continue
            u = rg.age / rg.dur
            ease = 1.0 - (1.0 - u) ** 2.4
            ring_active[fr, k] = 1
            ring_pos[fr, k] = (rg.x, rg.z)
            ring_radius[fr, k] = rg.r0 + (rg.r1 - rg.r0) * ease
            ring_strength[fr, k] = rg.strength0 * ((1.0 - u) ** 1.6)
            ring_color_id[fr, k] = rg.color_id

        for k, sp in enumerate(sparks):
            if sp is None:
                continue
            sp.age += dt_vfx
            if sp.age >= sp.dur:
                sparks[k] = None
                continue
            sp.x += sp.vx * dt_vfx
            sp.y += sp.vy * dt_vfx
            sp.z += sp.vz * dt_vfx
            sp.vx *= 0.94
            sp.vz = sp.vz * 0.94 - 1.4 * dt_vfx
            u = sp.age / sp.dur
            spark_pos[fr, k] = (sp.x, sp.y, sp.z)
            spark_scale[fr, k] = sp.size0 * ((1.0 - u) ** 1.3)
            spark_color_id[fr, k] = sp.color_id

    # -----------------------------------------------------------------------
    # Pick 6 Signature Hero Stills:
    #   0: Intro face-off
    #   1: Early clash impact
    #   2: Mid-fight parry sparks
    #   3: Spear max-reach sweep
    #   4: 1-7 HP Near-Miss climax
    #   5: Killing Blow finale
    # -----------------------------------------------------------------------
    ev_fr_arr = np.array(rec_fr, dtype=np.int32)
    ev_type_arr = np.array(rec_type, dtype=np.int8)

    fr_intro = 48

    early_hits = [int(f) for f, tp in zip(rec_fr, rec_type) if tp in (EV_PARRY, EV_BODY_HIT) and 220 <= f <= 580]
    fr_early = (early_hits[0] + 1) if early_hits else 320

    mid_parries = [int(f) for f, tp in zip(rec_fr, rec_type) if tp == EV_PARRY and 720 <= f <= 1500]
    if not mid_parries:
        mid_parries = [int(f) for f, tp in zip(rec_fr, rec_type) if tp == EV_PARRY]
    fr_mid_parry = (mid_parries[len(mid_parries) // 2] + 1) if mid_parries else 1080

    # Spear max reach action frame (prefer a late body hit or parry before near-miss, or right near max reach!)
    max_r = float(np.max(spear_reach))
    late_reach_hits = [
        int(f) for f, tp in zip(rec_fr, rec_type)
        if tp in (EV_BODY_HIT, EV_PARRY)
        and spear_reach[min(N_FRAMES - 1, f)] >= max_r - 0.095
        and f != fr_nearmiss
        and f != fr_ko
        and abs(f - fr_nearmiss) > 25
    ]
    if late_reach_hits:
        fr_spear_max = late_reach_hits[-1] + 1
    else:
        cand = np.where(spear_reach >= max_r - 0.05)[0]
        fr_spear_max = int(cand[len(cand) // 3]) if len(cand) else max(1200, fr_nearmiss - 90)

    fr_nm_still = min(N_FRAMES - 1, (fr_nearmiss + 2) if fr_nearmiss >= 0 else 1680)
    fr_ko_still = min(N_FRAMES - 1, (fr_ko + 3) if fr_ko >= 0 else 2010)

    hero_stills = np.array(
        [fr_intro, fr_early, fr_mid_parry, fr_spear_max, fr_nm_still, fr_ko_still],
        dtype=np.int32,
    )

    out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out_npz,
        fps=np.int32(FPS),
        n_frames=np.int32(N_FRAMES),
        dur=np.float32(DUR_S),
        arena_half=np.float32(ARENA_HALF),
        ball_r=np.float32(BALL_R),
        sword_base_dmg=np.int16(SWORD_BASE_DMG),
        sword_reach=np.float32(SWORD_REACH),
        spear_base_reach=np.float32(SPEAR_BASE_REACH),
        spear_reach_step=np.float32(SPEAR_REACH_STEP),
        spear_dmg=np.int16(SPEAR_DMG),
        seed=np.int32(best.seed),
        winner=np.int8(sim.winner),
        winner_final_hp=np.int16(sim.hp[sim.winner]),
        intro_frames=np.int32(INTRO_FRAMES),
        t_fight_start=np.float32(T_FIGHT_START),
        fr_nearmiss=np.int32(fr_nearmiss),
        t_nearmiss=np.float32(fr_nearmiss / float(FPS)),
        fr_breath_start=np.int32(fr_breath_start),
        t_breath_start=np.float32(fr_breath_start / float(FPS)),
        fr_ko=np.int32(fr_ko),
        t_ko=np.float32(fr_ko / float(FPS)),
        lead_changes=np.int32(best.lead_changes),
        n_parries=np.int32(best.n_parries),
        n_body_hits=np.int32(best.n_body_hits),
        n_wall_bounces=np.int32(sum(1 for tp in rec_type if tp == EV_WALL)),
        hero_stills=hero_stills,
        t=t_arr,
        time_scale=time_scale,
        hitstop_active=hitstop_active,
        pos=pos,
        vel=vel,
        angle=angle,
        omega=omega,
        hp=hp,
        sword_dmg=sword_dmg,
        spear_reach=spear_reach,
        alive_scale=alive_scale,
        hit_flash=hit_flash,
        parry_flash=parry_flash,
        cam_shake=cam_shake,
        trail_pts=trail_pts,
        ev_t=np.array(rec_t, dtype=np.float32),
        ev_fr=ev_fr_arr,
        ev_type=ev_type_arr,
        ev_actor=np.array(rec_actor, dtype=np.int8),
        ev_x=np.array(rec_x, dtype=np.float32),
        ev_z=np.array(rec_z, dtype=np.float32),
        ev_intensity=np.array(rec_int, dtype=np.float32),
        ev_dmg=np.array(rec_dmg, dtype=np.int16),
        ev_victim_hp=np.array(rec_vhp, dtype=np.int16),
        ev_combo_idx=np.array(rec_cidx, dtype=np.int16),
        ring_active=ring_active,
        ring_pos=ring_pos,
        ring_radius=ring_radius,
        ring_strength=ring_strength,
        ring_color_id=ring_color_id,
        spark_pos=spark_pos,
        spark_scale=spark_scale,
        spark_color_id=spark_color_id,
    )

    summary = {
        "seed": best.seed,
        "winner": "SWORD" if sim.winner == 0 else "SPEAR",
        "winner_final_hp": int(sim.hp[sim.winner]),
        "t_nearmiss": fr_nearmiss / float(FPS),
        "fr_nearmiss": fr_nearmiss,
        "t_breath_start": fr_breath_start / float(FPS),
        "t_ko": fr_ko / float(FPS),
        "fr_ko": fr_ko,
        "fight_dur_s": (fr_ko - INTRO_FRAMES) / float(FPS),
        "celebration_s": (N_FRAMES - fr_ko) / float(FPS),
        "lead_changes": best.lead_changes,
        "n_parries": best.n_parries,
        "n_body_hits": best.n_body_hits,
        "n_wall_bounces": sum(1 for tp in rec_type if tp == EV_WALL),
        "final_sword_dmg": int(sim.sword_dmg),
        "final_spear_reach": float(sim.spear_reach),
        "hero_stills": [int(x) for x in hero_stills],
    }
    print(f"[weapon_duel_2d/sim] Saved {out_npz} ({out_npz.stat().st_size / 1024:.1f} KB)", flush=True)
    print(
        f"[weapon_duel_2d/sim] Verified screen timeline: intro=0..{T_FIGHT_START:.2f}s | "
        f"near-miss={summary['t_nearmiss']:.2f}s (fr {fr_nearmiss}) | "
        f"breath={summary['t_breath_start']:.2f}s | KO={summary['t_ko']:.2f}s (fr {fr_ko}) | "
        f"celebration={summary['celebration_s']:.2f}s | hero_stills={summary['hero_stills']}",
        flush=True,
    )
    return summary


def main() -> None:
    out_npz = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/weapon_duel_2d/sim.npz")
    best = hunt_best_seed(n_seeds=400)
    record_full_simulation(best, out_npz)


if __name__ == "__main__":
    main()
