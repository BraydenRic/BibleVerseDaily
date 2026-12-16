"""Monte Carlo Drama-Seed Hunter & 60fps Physics Simulator for `axe_vs_daggers_2d`.

Episode 2 of the Elevated-2.5D Weapon Versus Series (`obsidian_gold` theme, 36.0s @ 60fps = 2160 frames):
  - AXE (Molten Crimson-Gold #E2583E):
      Starts 100 HP, slower heavy spin, heavy bearded battle-axe cleaves starting at 12 DMG (+2 DMG per hit!),
      strong knockback burst, and axe head visibly scales up on every landed hit!
  - DAGGERS (Luminous Jade-Emerald #2DD4A4):
      Starts 100 HP, twin opposite-mounted curved medieval daggers (0 deg & 180 deg), light 6 DMG hits,
      and SPIN SPEED accelerates +12% on EVERY landed hit until becoming a gleaming emerald whirlwind!

Exact 600 Hz fixed-substep 2D physics (10 substeps/frame at 1.0x, 3 substeps/frame at 0.30x slowmo,
0 substeps/frame during kinetic hitstops) guarantees 100% bit-identical trajectories between headless
seed hunting and full 60fps frame recording — engineered to discover an authentic 1-HP clutch comeback!

Run:
    /home/lm1/rifeenv/bin/python sim.py [/home/lm1/88lab/axe_vs_daggers_2d/sim.npz]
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

SUBS_NORMAL = 10               # 10 * 60 = 600 Hz exact (zero tunneling even at 32 rad/s whirlwind!)
SUBS_SLOWMO = 3                # 3 / 10 = 0.30x exact slowmo
DT_SUB = 1.0 / float(FPS * SUBS_NORMAL)

INTRO_FRAMES = 108             # 1.80 s opening lock-in hold
T_FIGHT_START = INTRO_FRAMES / float(FPS)

ARENA_HALF = 0.94              # square arena [-0.94, 0.94] x [-0.94, 0.94]
ARENA_LIM = 0.908              # strict inner weapon-tip visual/trail clamp (zero bezel protrusion!)
BALL_R = 0.132

START_HP = 100

# Fighter 0: HEAVY BATTLE AXE
AXE_BASE_DMG = 12
AXE_DMG_STEP = 2               # +2 DMG on every landed hit!
AXE_BASE_REACH = 0.410         # blade tip beyond ball center (+ BALL_R = 0.542m base tip)
AXE_REACH_STEP = 0.014         # subtle menacing reach growth as axe head scales up
AXE_MAX_REACH = 0.510
AXE_BASE_OMEGA = 3.85          # slower, deliberate heavy two-handed cleave
AXE_HEAD_SCALE_STEP = 0.085    # axe head visibly grows +8.5% per landed hit!

# Fighter 1: TWIN DAGGERS (0 deg and 180 deg opposite curved blades)
DAGGER_DMG = 6                 # light rapid slices (16 hits = 96 dmg -> 4 HP; 17 hits = KO!)
DAGGER_REACH = 0.275           # each opposite dagger extends 0.275m beyond ball surface (0.407m tip)
DAGGER_BASE_OMEGA = 4.35       # starts nimble; * 1.12 on EVERY hit -> gleaming whirlwind!
DAGGER_OMEGA_MULT = 1.12       # +12% spin speed per landed hit!
DAGGER_MAX_OMEGA = 34.0        # cap safely inside 600 Hz stability (~3.2 deg/substep)

BLADE_COLLIDE_R = 0.036        # crisp metallic parry envelope
AXE_BODY_HIT_R = 0.034         # broad crescent double-blade envelope
DAGGER_BODY_HIT_R = 0.020      # razor curved dagger edge envelope

GRAVITY_Z = -1.68
V_MIN = 1.30
V_MAX = 2.08
V_TARGET = 1.65

PARRY_HITSTOP = 4              # 4-frame kinetic freeze on metallic parry
BODY_HITSTOP = 3               # 3-frame kinetic freeze on body hit
KO_HITSTOP = 6                 # 6-frame heavy freeze on 1-HP clutch killing blow

NEARMISS_PRE_FRAMES = 3        # 0.30x slowmo starts 3 frames before 1-HP survival strike
NEARMISS_POST_FRAMES = 18      # 21 total slowmo frames = 0.35s screen time
KO_BREATH_FRAMES = 8           # 7-8 pre-impact frames (~125ms) at 0.30x right before killing blow
KO_POST_SLOWMO_FRAMES = 18     # dramatic 0.30x shatter aftermath

MAX_RINGS = 12
MAX_SPARKS = 64
N_SHARDS = 28
TRAIL_LEN = 9

# Event type enum
EV_WALL = 0
EV_BALL_BUMP = 1
EV_PARRY = 2
EV_BODY_HIT = 3
EV_KO = 4


# ---------------------------------------------------------------------------
# Exact 2D Geometry Helpers (Zero Allocation Scalar Math)
# ---------------------------------------------------------------------------

def point_seg_closest_t(
    px: float, pz: float,
    ax: float, az: float,
    bx: float, bz: float,
) -> tuple[float, float, float, float]:
    """Return (dist, cx, cz, t) for closest point on segment AB to point P."""
    abx = bx - ax
    abz = bz - az
    ab2 = abx * abx + abz * abz
    if ab2 < 1e-12:
        dx, dz = px - ax, pz - az
        return math.hypot(dx, dz), ax, az, 0.0
    t = ((px - ax) * abx + (pz - az) * abz) / ab2
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    cx = ax + t * abx
    cz = az + t * abz
    return math.hypot(px - cx, pz - cz), cx, cz, t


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

    best_d, cx, cz, _ = point_seg_closest_t(a0x, a0z, a1x, a1z, b1x, b1z)
    best_mx, best_mz = 0.5 * (a0x + cx), 0.5 * (a0z + cz)

    d, cx, cz, _ = point_seg_closest_t(b0x, b0z, a1x, a1z, b1x, b1z)
    if d < best_d:
        best_d, best_mx, best_mz = d, 0.5 * (b0x + cx), 0.5 * (b0z + cz)

    d, cx, cz, _ = point_seg_closest_t(a1x, a1z, a0x, a0z, b0x, b0z)
    if d < best_d:
        best_d, best_mx, best_mz = d, 0.5 * (a1x + cx), 0.5 * (a1z + cz)

    d, cx, cz, _ = point_seg_closest_t(b1x, b1z, a0x, a0z, b0x, b0z)
    if d < best_d:
        best_d, best_mx, best_mz = d, 0.5 * (b1x + cx), 0.5 * (b1z + cz)

    return best_d, best_mx, best_mz


def clamp_point_arena(x: float, z: float, lim: float = ARENA_LIM) -> tuple[float, float]:
    return (max(-lim, min(lim, x)), max(-lim, min(lim, z)))


def ray_box_max_dist(ox: float, oz: float, dx: float, dz: float, lim: float = ARENA_LIM) -> float:
    t_max = 10.0
    if abs(dx) > 1e-6:
        tx = ((lim if dx > 0.0 else -lim) - ox) / dx
        if tx > 0.0:
            t_max = min(t_max, tx)
    if abs(dz) > 1e-6:
        tz = ((lim if dz > 0.0 else -lim) - oz) / dz
        if tz > 0.0:
            t_max = min(t_max, tz)
    return t_max


def smooth_min(a: float, b: float, k: float = 0.042) -> float:
    if k <= 1e-6:
        return min(a, b)
    h = max(k - abs(a - b), 0.0) / k
    return min(a, b) - h * h * k * 0.25


# ---------------------------------------------------------------------------
# Deterministic Physics State & Substep Engine
# ---------------------------------------------------------------------------

@dataclass
class DuelEvent:
    substep: int
    ev_type: int
    actor: int       # 0=AXE, 1=DAGGERS, -1=both
    x: float
    z: float
    intensity: float
    dmg: int
    victim_hp: int
    combo_idx: int


class AxeVsDaggersPhysics:
    """Bit-exact deterministic 600 Hz 2D physics engine for HEAVY BATTLE AXE vs TWIN DAGGERS."""

    def __init__(self, seed: int):
        self.seed = int(seed)
        self.rng = np.random.default_rng(self.seed)

        # Balanced ceremonial opening poise facing each other
        self.x = [-0.46, 0.46]
        self.z = [0.00, 0.00]

        ang0 = float(self.rng.uniform(-0.72, 0.72))
        ang1 = math.pi + float(self.rng.uniform(-0.72, 0.72))
        spd0 = float(self.rng.uniform(1.42, 1.70))
        spd1 = float(self.rng.uniform(1.42, 1.70))
        self.vx = [math.cos(ang0) * spd0, math.cos(ang1) * spd1]
        self.vz = [math.sin(ang0) * spd0 + 0.34, math.sin(ang1) * spd1 + 0.34]

        # Starting weapon poses: Axe points right-ish, Twin Daggers angled dynamically
        self.theta = [
            float(self.rng.uniform(-0.35, 0.35)),
            math.pi + float(self.rng.uniform(-0.45, 0.45)),
        ]
        s0 = 1.0 if self.rng.random() < 0.5 else -1.0
        s1 = -s0 if self.rng.random() < 0.65 else s0
        self.spin_dir = [s0, s1]

        self.hp = [START_HP, START_HP]
        self.axe_dmg = AXE_BASE_DMG
        self.axe_reach = AXE_BASE_REACH
        self.axe_head_scale = 1.0
        self.dagger_hits = 0
        self.axe_hits = 0
        self.hits_landed = [0, 0]

        self.omega = [s0 * self._axe_omega_mag(), s1 * self._dagger_omega_mag()]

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

    def _axe_omega_mag(self) -> float:
        # Heavy battle axe spins deliberately; gains slight momentum as its crimson fury escalates
        return min(4.65, AXE_BASE_OMEGA + 0.12 * self.axe_hits)

    def _dagger_omega_mag(self) -> float:
        # EXACT +12% spin acceleration on every landed dagger hit!
        return min(DAGGER_MAX_OMEGA, DAGGER_BASE_OMEGA * (DAGGER_OMEGA_MULT ** self.dagger_hits))

    def axe_segment(self) -> tuple[float, float, float, float]:
        c = math.cos(self.theta[0])
        s = math.sin(self.theta[0])
        a_off = BALL_R * 0.88
        b_off = BALL_R + self.axe_reach
        return (
            self.x[0] + c * a_off,
            self.z[0] + s * a_off,
            self.x[0] + c * b_off,
            self.z[0] + s * b_off,
        )

    def dagger_segments(self) -> tuple[tuple[float, float, float, float], tuple[float, float, float, float]]:
        """Twin opposite curved daggers mounted at 0 deg (+1) and 180 deg (-1)."""
        c = math.cos(self.theta[1])
        s = math.sin(self.theta[1])
        a_off = BALL_R * 0.88
        b_off = BALL_R + DAGGER_REACH
        seg_pos = (
            self.x[1] + c * a_off,
            self.z[1] + s * a_off,
            self.x[1] + c * b_off,
            self.z[1] + s * b_off,
        )
        seg_neg = (
            self.x[1] - c * a_off,
            self.z[1] - s * a_off,
            self.x[1] - c * b_off,
            self.z[1] - s * b_off,
        )
        return seg_pos, seg_neg

    def clamped_weapon_tips(self) -> tuple[tuple[float, float], tuple[float, float], tuple[float, float]]:
        """Return strictly clamped (<= ARENA_LIM) tips: (axe_tip, dagger_pos_tip, dagger_neg_tip)."""
        # Axe tip
        c0, s0 = math.cos(self.theta[0]), math.sin(self.theta[0])
        d0_wall = ray_box_max_dist(self.x[0], self.z[0], c0, s0, ARENA_LIM)
        d0 = min(smooth_min(BALL_R + self.axe_reach, d0_wall, k=0.042), d0_wall)
        axe_tip = clamp_point_arena(self.x[0] + c0 * d0, self.z[0] + s0 * d0, ARENA_LIM)

        # Twin Daggers (+ and - opposite blades)
        c1, s1 = math.cos(self.theta[1]), math.sin(self.theta[1])
        dp_wall = ray_box_max_dist(self.x[1], self.z[1], c1, s1, ARENA_LIM)
        dp = min(smooth_min(BALL_R + DAGGER_REACH, dp_wall, k=0.036), dp_wall)
        dag_p = clamp_point_arena(self.x[1] + c1 * dp, self.z[1] + s1 * dp, ARENA_LIM)

        dn_wall = ray_box_max_dist(self.x[1], self.z[1], -c1, -s1, ARENA_LIM)
        dn = min(smooth_min(BALL_R + DAGGER_REACH, dn_wall, k=0.036), dn_wall)
        dag_n = clamp_point_arena(self.x[1] - c1 * dn, self.z[1] - s1 * dn, ARENA_LIM)

        return axe_tip, dag_p, dag_n

    def step_substep(self) -> list[DuelEvent]:
        """Advance physics by exactly one DT_SUB (1/600 s). Returns any events triggered."""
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

        # Active dueling engagement pull so fighters stay locked in electrifying exchanges
        dx_f = self.x[1] - self.x[0]
        dz_f = self.z[1] - self.z[0]
        dist_f = math.hypot(dx_f, dz_f) + 1e-9
        nx_f, nz_f = dx_f / dist_f, dz_f / dist_f

        # As Daggers spins up into whirlwind mode, it presses inside Axe's heavy guard more aggressively!
        whirl_ratio = (self._dagger_omega_mag() - DAGGER_BASE_OMEGA) / max(1.0, DAGGER_MAX_OMEGA - DAGGER_BASE_OMEGA)
        engage_axe = 0.72 if dist_f > 0.70 else (0.24 if dist_f > 0.48 else 0.0)
        engage_dag = (0.76 + 0.52 * whirl_ratio) if dist_f > 0.56 else (0.36 * whirl_ratio if dist_f > 0.38 else 0.0)

        if engage_axe > 0.0:
            self.vx[0] += nx_f * engage_axe * dt
            self.vz[0] += nz_f * engage_axe * dt
        if engage_dag > 0.0:
            self.vx[1] -= nx_f * engage_dag * dt
            self.vz[1] -= nz_f * engage_dag * dt

        # Integrate velocities & positions + speed regulation band
        lim = ARENA_HALF - BALL_R
        for i in (0, 1):
            self.vz[i] += GRAVITY_Z * dt

            v_min_i = V_MIN + (0.20 * whirl_ratio if i == 1 else 0.0)
            v_max_i = V_MAX + (0.28 * whirl_ratio if i == 1 else 0.0)
            v_tgt_i = V_TARGET + (0.22 * whirl_ratio if i == 1 else 0.0)

            spd = math.hypot(self.vx[i], self.vz[i])
            if spd > 1e-6:
                if spd < v_min_i:
                    scale = 1.0 + (v_tgt_i - spd) * 1.65 * dt
                    self.vx[i] *= scale
                    self.vz[i] *= scale
                elif spd > v_max_i:
                    scale = 1.0 - (spd - v_max_i) * 3.4 * dt
                    self.vx[i] *= scale
                    self.vz[i] *= scale

            self.x[i] += self.vx[i] * dt
            self.z[i] += self.vz[i] * dt

            # Spin weapon smoothly toward target magnitude
            tgt_mag = self._axe_omega_mag() if i == 0 else self._dagger_omega_mag()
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
                self.vz[i] += float(self.rng.uniform(-0.07, 0.07))
                wx = -ARENA_HALF
                hit_wall = True
            elif self.x[i] > lim:
                self.x[i] = lim
                imp_v = max(imp_v, abs(self.vx[i]))
                self.vx[i] = -abs(self.vx[i]) * 0.992
                self.vz[i] += float(self.rng.uniform(-0.07, 0.07))
                wx = ARENA_HALF
                hit_wall = True

            if self.z[i] < -lim:
                self.z[i] = -lim
                imp_v = max(imp_v, abs(self.vz[i]))
                self.vz[i] = max(1.04, abs(self.vz[i]) * 0.995)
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
                self.wall_cd[i] = 0.078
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
                    self.bump_cd = 0.095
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

        # 1) Weapon-on-Weapon PARRY Check (Axe vs BOTH opposite Twin Daggers — checked before body hit!)
        a0x, a0z, b0x, b0z = self.axe_segment()
        dag_segs = self.dagger_segments()
        parried_now = False
        if self.parry_cd <= 0.0:
            best_pd = 1e9
            best_pmx, best_pmz = 0.0, 0.0
            for d_ax, d_az, d_bx, d_bz in dag_segs:
                pd, pmx, pmz = seg_seg_closest(a0x, a0z, b0x, b0z, d_ax, d_az, d_bx, d_bz)
                if pd < best_pd:
                    best_pd, best_pmx, best_pmz = pd, pmx, pmz

            # Faster dagger whirlwind has slightly tighter parry reaction window (more late-game sparks!)
            parry_thresh = 2.0 * BLADE_COLLIDE_R + 0.008 * whirl_ratio
            if best_pd < parry_thresh:
                parried_now = True
                self.parry_cd = max(0.095, 0.145 - 0.045 * whirl_ratio)
                self.total_parries += 1

                # Reverse BOTH spin directions crisply!
                self.spin_dir[0] = -self.spin_dir[0]
                self.spin_dir[1] = -self.spin_dir[1]
                self.omega[0] = self.spin_dir[0] * self._axe_omega_mag() * 1.12
                self.omega[1] = self.spin_dir[1] * self._dagger_omega_mag() * 1.08
                self.theta[0] += self.spin_dir[0] * 0.09
                self.theta[1] += self.spin_dir[1] * 0.08

                # Crisp kinetic recoil apart
                rx, rz = self.x[1] - self.x[0], self.z[1] - self.z[0]
                rd = math.hypot(rx, rz) + 1e-9
                rx, rz = rx / rd, rz / rd
                self.vx[0] -= rx * 0.56
                self.vz[0] -= rz * 0.56
                self.vx[1] += rx * 0.64
                self.vz[1] += rz * 0.64

                pmx_c, pmz_c = clamp_point_arena(best_pmx, best_pmz, ARENA_LIM)
                events.append(DuelEvent(
                    substep=self.substep,
                    ev_type=EV_PARRY,
                    actor=-1,
                    x=pmx_c,
                    z=pmz_c,
                    intensity=1.0,
                    dmg=0,
                    victim_hp=min(self.hp[0], self.hp[1]),
                    combo_idx=self.total_parries,
                ))

        # 2) Weapon-on-Body HIT Check (if not parried on this substep)
        if not parried_now:
            order = (0, 1) if (self.substep & 1) == 0 else (1, 0)
            for att in order:
                vic = 1 - att
                if self.body_cd[att] > 0.0 or self.invuln[vic] > 0.0:
                    continue

                if att == 0:
                    # HEAVY BATTLE AXE strike check
                    d_body, cx, cz, t_seg = point_seg_closest_t(self.x[1], self.z[1], a0x, a0z, b0x, b0z)
                    # Crescent axe head lives on outer half (t_seg >= 0.50); haft on inner half
                    eff_r = BALL_R + (AXE_BODY_HIT_R * (0.95 + 0.14 * (self.axe_head_scale - 1.0)) if t_seg >= 0.48 else 0.015)
                    if d_body < eff_r:
                        # True physical swing-alignment check: direct crescent chop = 100% full cleave;
                        # oblique glancing edge or haft strike = natural partial damage (enables authentic 1-HP clutches!)
                        vbx = self.vx[0] - self.omega[0] * (cz - self.z[0])
                        vbz = self.vz[0] + self.omega[0] * (cx - self.x[0])
                        vb_mag = math.hypot(vbx, vbz) + 1e-6
                        cnx = self.x[1] - cx
                        cnz = self.z[1] - cz
                        c_mag = math.hypot(cnx, cnz) + 1e-6
                        align = (vbx * cnx + vbz * cnz) / (vb_mag * c_mag)

                        if t_seg >= 0.50 and align >= 0.38:
                            dmg = self.axe_dmg
                        elif t_seg >= 0.48:
                            u_al = max(0.0, min(1.0, (align + 0.25) / 0.63))
                            graze_fac = 0.64 + 0.32 * u_al
                            dmg = max(1, int(round(self.axe_dmg * graze_fac)))
                        else:
                            # Leather haft slap
                            haft_fac = 0.52 + 0.24 * (t_seg / 0.48)
                            dmg = max(1, int(round(self.axe_dmg * haft_fac)))

                        self.hp[1] = max(0, self.hp[1] - dmg)
                        self.axe_hits += 1
                        self.hits_landed[0] += 1
                        self.total_body_hits += 1

                        # Upgrade AXE on every hit: +2 DMG & visibly bigger crescent axe head!
                        self.axe_dmg += AXE_DMG_STEP
                        self.axe_reach = min(AXE_MAX_REACH, self.axe_reach + AXE_REACH_STEP)
                        self.axe_head_scale = min(1.62, 1.0 + AXE_HEAD_SCALE_STEP * self.axe_hits)

                        # Heavy knockback burst!
                        kx, kz = self.x[1] - self.x[0], self.z[1] - self.z[0]
                        kd = math.hypot(kx, kz) + 1e-9
                        kx, kz = kx / kd, kz / kd
                        punch = 1.48 + 0.045 * max(0, dmg - AXE_BASE_DMG)
                        self.vx[1] += kx * punch
                        self.vz[1] += kz * punch + 0.22
                        self.vx[0] -= kx * 0.52
                        self.vz[0] -= kz * 0.52

                        self.spin_dir[0] = -self.spin_dir[0]
                        self.omega[0] = self.spin_dir[0] * self._axe_omega_mag()
                        self.theta[0] += self.spin_dir[0] * 0.11

                        # Heavy axe recovery cooldown (deliberate follow-through lets whirlwind Daggers counter!)
                        self.body_cd[0] = 0.46
                        self.invuln[1] = 0.26

                        vx_c = cx - self.x[1]
                        vz_c = cz - self.z[1]
                        vd = math.hypot(vx_c, vz_c) + 1e-9
                        hx = self.x[1] + (vx_c / vd) * BALL_R
                        hz = self.z[1] + (vz_c / vd) * BALL_R
                        hx, hz = clamp_point_arena(hx, hz, ARENA_LIM)

                        is_ko = self.hp[1] <= 0
                        events.append(DuelEvent(
                            substep=self.substep,
                            ev_type=EV_KO if is_ko else EV_BODY_HIT,
                            actor=0,
                            x=hx,
                            z=hz,
                            intensity=1.0 if is_ko else float(np.clip(0.62 + dmg / 28.0, 0.65, 1.0)),
                            dmg=dmg,
                            victim_hp=self.hp[1],
                            combo_idx=self.total_body_hits,
                        ))
                        if is_ko:
                            self.ko = True
                            self.winner = 0
                            break

                else:
                    # TWIN DAGGERS strike check (either opposite curved blade!)
                    best_d = 1e9
                    best_cx, best_cz = 0.0, 0.0
                    for d_ax, d_az, d_bx, d_bz in dag_segs:
                        d_b, cx, cz, _ = point_seg_closest_t(self.x[0], self.z[0], d_ax, d_az, d_bx, d_bz)
                        if d_b < best_d:
                            best_d, best_cx, best_cz = d_b, cx, cz

                    if best_d < BALL_R + DAGGER_BODY_HIT_R:
                        dmg = DAGGER_DMG
                        self.hp[0] = max(0, self.hp[0] - dmg)
                        self.dagger_hits += 1
                        self.hits_landed[1] += 1
                        self.total_body_hits += 1

                        # Crisp nimble rebound (less knockback than heavy axe -> allows whirlwind flurry pressure!)
                        kx, kz = self.x[0] - self.x[1], self.z[0] - self.z[1]
                        kd = math.hypot(kx, kz) + 1e-9
                        kx, kz = kx / kd, kz / kd
                        punch = 1.05 - 0.18 * whirl_ratio
                        self.vx[0] += kx * punch
                        self.vz[0] += kz * punch + 0.14
                        self.vx[1] -= kx * (0.62 - 0.14 * whirl_ratio)
                        self.vz[1] -= kz * (0.62 - 0.14 * whirl_ratio)

                        # Reverse spin crisply at the NEW +12% faster whirlwind speed!
                        self.spin_dir[1] = -self.spin_dir[1]
                        self.omega[1] = self.spin_dir[1] * self._dagger_omega_mag()
                        self.theta[1] += self.spin_dir[1] * 0.10

                        # Flurry cadence accelerates as Daggers spins faster!
                        new_whirl = (self._dagger_omega_mag() - DAGGER_BASE_OMEGA) / max(1.0, DAGGER_MAX_OMEGA - DAGGER_BASE_OMEGA)
                        self.body_cd[1] = max(0.21, 0.39 - 0.18 * new_whirl)
                        self.invuln[0] = max(0.16, 0.25 - 0.09 * new_whirl)

                        vx_c = best_cx - self.x[0]
                        vz_c = best_cz - self.z[0]
                        vd = math.hypot(vx_c, vz_c) + 1e-9
                        hx = self.x[0] + (vx_c / vd) * BALL_R
                        hz = self.z[0] + (vz_c / vd) * BALL_R
                        hx, hz = clamp_point_arena(hx, hz, ARENA_LIM)

                        is_ko = self.hp[0] <= 0
                        events.append(DuelEvent(
                            substep=self.substep,
                            ev_type=EV_KO if is_ko else EV_BODY_HIT,
                            actor=1,
                            x=hx,
                            z=hz,
                            intensity=1.0 if is_ko else float(np.clip(0.55 + 0.42 * new_whirl, 0.55, 0.98)),
                            dmg=dmg,
                            victim_hp=self.hp[0],
                            combo_idx=self.total_body_hits,
                        ))
                        if is_ko:
                            self.ko = True
                            self.winner = 1
                            break

        return events


# ---------------------------------------------------------------------------
# Pass 1: Fast Headless Monte Carlo 1-HP Clutch Comeback Seed Hunter
# ---------------------------------------------------------------------------

@dataclass
class SeedScore:
    seed: int
    score: float
    winner: int
    winner_final_hp: int
    fight_screen_s: float
    ko_screen_s: float
    early_axe_hp: int
    early_dag_hp: int
    mid_axe_hp: int
    mid_dag_hp: int
    pre_ko_axe_hp: int
    nearmiss_substep: int
    nearmiss_prog: float
    nearmiss_hp: int
    ko_substep: int
    has_clutch_parry: bool
    n_clutch_parries: int
    n_parries: int
    n_body_hits: int
    final_axe_dmg: int
    final_dagger_omega: float
    max_quiet_gap_s: float


def evaluate_seed(seed: int) -> Optional[SeedScore]:
    """Run headless physics until KO and score for the engineered 1-HP Daggers clutch comeback arc!"""
    sim = AxeVsDaggersPhysics(seed)
    max_substeps = int(34.0 * FPS * SUBS_NORMAL)

    events: list[DuelEvent] = []
    # Track HP snapshots at early (~10s of physics) and mid (~20s of physics)
    early_sub = int(9.5 * FPS * SUBS_NORMAL)
    mid_sub = int(19.5 * FPS * SUBS_NORMAL)
    early_hp = (START_HP, START_HP)
    mid_hp = (START_HP, START_HP)
    captured_early = False
    captured_mid = False

    for _ in range(max_substeps):
        evs = sim.step_substep()
        if evs:
            events.extend(evs)
        if not captured_early and sim.substep >= early_sub:
            early_hp = (sim.hp[0], sim.hp[1])
            captured_early = True
        if not captured_mid and sim.substep >= mid_sub:
            mid_hp = (sim.hp[0], sim.hp[1])
            captured_mid = True
        if sim.ko:
            break

    if not sim.ko or sim.winner != 1:
        # We specifically want the thrilling DAGGERS 1-HP comeback clutch!
        return None

    winner_final_hp = sim.hp[1]
    # STRICT 1-HP (or 2-HP fallback) miracle threshold!
    if not (1 <= winner_final_hp <= 2):
        return None

    ko_substep = sim.substep

    # Find exact substep when Daggers dropped to its critical 1-2 HP survival threshold
    nearmiss_substep = -1
    nearmiss_hp = 100
    for e in events:
        if e.ev_type == EV_BODY_HIT and e.actor == 0 and e.victim_hp <= winner_final_hp:
            nearmiss_substep = e.substep
            nearmiss_hp = e.victim_hp
            break
    if nearmiss_substep < 0:
        return None

    nearmiss_prog = nearmiss_substep / float(max(1, ko_substep))

    # Count clutch parries after Daggers hits 1-2 HP (and before KO!)
    n_clutch_parries = sum(
        1 for e in events
        if e.ev_type == EV_PARRY and nearmiss_substep < e.substep < ko_substep
    )
    has_clutch_parry = n_clutch_parries >= 1

    # Exact screen-time calculation (matching Pass 2 frame stepping!)
    n_parries = sum(1 for e in events if e.ev_type == EV_PARRY)
    n_body = sum(1 for e in events if e.ev_type == EV_BODY_HIT)

    slow_pre_ko_subs = min(ko_substep, (NEARMISS_PRE_FRAMES + NEARMISS_POST_FRAMES + KO_BREATH_FRAMES) * SUBS_SLOWMO)
    normal_subs = max(0, ko_substep - slow_pre_ko_subs)
    slow_frames = (NEARMISS_PRE_FRAMES + NEARMISS_POST_FRAMES + KO_BREATH_FRAMES)
    hitstop_frames = n_parries * PARRY_HITSTOP + n_body * BODY_HITSTOP
    fight_frames = (normal_subs / float(SUBS_NORMAL)) + slow_frames + hitstop_frames
    fight_screen_s = fight_frames / float(FPS)
    ko_screen_s = T_FIGHT_START + fight_screen_s

    # Target KO at t ≈ 30.0s .. 32.4s -> leaves 3.6s .. 6.0s for explosive shatter + emerald whirlwind deceleration!
    if ko_screen_s < 28.5 or ko_screen_s > 33.2:
        return None

    # Act I check: AXE MUST dominate early!
    early_lead_axe = early_hp[0] - early_hp[1]
    if early_lead_axe < 14:
        return None

    # Check longest quiet gap between action events
    action_subs = [0] + [e.substep for e in events if e.ev_type in (EV_PARRY, EV_BODY_HIT, EV_KO)]
    max_gap_s = max(
        (action_subs[k] - action_subs[k - 1]) * DT_SUB for k in range(1, len(action_subs))
    )

    # Check Axe's HP right before the killing blow (should be <= 6 HP since Dagger deals 6 DMG!)
    pre_ko_axe_hp = 100
    for e in events:
        if e.ev_type == EV_BODY_HIT and e.actor == 1:
            pre_ko_axe_hp = e.victim_hp

    # Check Axe's HP right at the moment Daggers dropped to 1-2 HP!
    axe_hp_at_nm = START_HP
    for e in events:
        if e.substep > nearmiss_substep:
            break
        if e.ev_type == EV_BODY_HIT and e.actor == 1:
            axe_hp_at_nm = e.victim_hp

    # Score viral drama richly!
    score = 0.0

    # 1) EXACT 1 HP is PURE GOLD!!
    if winner_final_hp == 1:
        score += 140.0
    else:
        score += 35.0

    # 2) KO landing sweet spot: 31.3s (range 30.2..32.2s -> 3.8..5.8s finale!)
    score -= abs(ko_screen_s - 31.3) * 18.0
    if 30.0 <= ko_screen_s <= 32.3:
        score += 40.0

    # 3) Act I Axe domination (ideal: Axe leads by 30..50 HP around t~11.3s!)
    if 26 <= early_lead_axe <= 56:
        score += 42.0
    elif early_lead_axe >= 20:
        score += 22.0

    # 4) Act II tightening (mid-game closes dramatically!)
    mid_gap = abs(mid_hp[0] - mid_hp[1])
    if mid_gap <= 22 and mid_hp[0] <= 64:
        score += 36.0
    elif mid_gap <= 32:
        score += 18.0

    # 5) Near-miss climax timing (ideal: 76%..93% of fight -> intense 2.0..6.5s 1-HP sudden death!)
    if 0.76 <= nearmiss_prog <= 0.93:
        score += 62.0 - abs(nearmiss_prog - 0.85) * 90.0
    elif 0.68 <= nearmiss_prog <= 0.96:
        score += 24.0
    else:
        score -= 45.0

    # 6) Double-Critical tension at near-miss: Axe is ALSO low (4..18 HP) when Daggers hits 1 HP!
    if 4 <= axe_hp_at_nm <= 16:
        score += 48.0
    elif axe_hp_at_nm <= 28:
        score += 24.0

    # 7) Clutch parries AFTER hitting 1 HP (Daggers literally deflecting death!)
    if n_clutch_parries >= 2:
        score += 60.0
    elif n_clutch_parries == 1:
        score += 42.0
    else:
        score -= 25.0

    # 8) Action density & crisp metallic parries (zero dead lulls)
    if 12 <= n_parries <= 38:
        score += 22.0
    if max_gap_s > 2.4:
        score -= (max_gap_s - 2.4) * 18.0

    return SeedScore(
        seed=seed,
        score=score,
        winner=1,
        winner_final_hp=winner_final_hp,
        fight_screen_s=fight_screen_s,
        ko_screen_s=ko_screen_s,
        early_axe_hp=early_hp[0],
        early_dag_hp=early_hp[1],
        mid_axe_hp=mid_hp[0],
        mid_dag_hp=mid_hp[1],
        pre_ko_axe_hp=pre_ko_axe_hp,
        nearmiss_substep=nearmiss_substep,
        nearmiss_prog=nearmiss_prog,
        nearmiss_hp=nearmiss_hp,
        ko_substep=ko_substep,
        has_clutch_parry=has_clutch_parry,
        n_clutch_parries=n_clutch_parries,
        n_parries=n_parries,
        n_body_hits=n_body,
        final_axe_dmg=sim.axe_dmg,
        final_dagger_omega=sim._dagger_omega_mag(),
        max_quiet_gap_s=max_gap_s,
    )


def hunt_best_seed(n_seeds: int = 2400) -> SeedScore:
    t0 = time.time()
    candidates: list[SeedScore] = []
    exact_1hp = 0

    n_workers = max(1, min(8, (os.cpu_count() or 4)))
    with ProcessPoolExecutor(max_workers=n_workers) as pool:
        for res in pool.map(evaluate_seed, range(n_seeds), chunksize=16):
            if res is not None:
                candidates.append(res)
                if res.winner_final_hp == 1:
                    exact_1hp += 1

    dt = time.time() - t0
    if not candidates:
        raise RuntimeError(f"No qualifying 1-2 HP Daggers clutch seed found in {n_seeds} seeds!")

    candidates.sort(key=lambda c: c.score, reverse=True)
    best = candidates[0]
    print(
        f"[axe_vs_daggers_2d/sim] Hunted {n_seeds} seeds in {dt:.2f}s ({n_workers} CPU workers) | "
        f"{len(candidates)} clutch qualifiers (EXACT 1-HP miracles: {exact_1hp})",
        flush=True,
    )
    for rank, cand in enumerate(candidates[:6], start=1):
        print(
            f"  #{rank} seed={cand.seed:4d}: score={cand.score:5.1f} | "
            f"DAGGERS WIN ({cand.winner_final_hp} HP) | KO={cand.ko_screen_s:5.2f}s | "
            f"early={cand.early_axe_hp}:{cand.early_dag_hp} | mid={cand.mid_axe_hp}:{cand.mid_dag_hp} | "
            f"nm={cand.nearmiss_hp}HP@{cand.nearmiss_prog*100:4.1f}% | "
            f"c_parries={cand.n_clutch_parries} | parries={cand.n_parries:2d} | "
            f"axeDMG={cand.final_axe_dmg:2d} | dagW={cand.final_dagger_omega:4.1f} | gap={cand.max_quiet_gap_s:.2f}s",
            flush=True,
        )
    return best


# ---------------------------------------------------------------------------
# Pass 2: Full 60fps Frame Recording + Pre-Simulated VFX & Shatter Shard Pools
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
    color_id: int  # 0=crimson-gold, 1=emerald, 2=obsidian-gold/white-hot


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
    color_id: int  # 0=crimson-gold, 1=emerald, 2=white-gold


@dataclass
class ActiveShard:
    x: float
    y: float
    z: float
    vx: float
    vy: float
    vz: float
    rx: float
    ry: float
    rz: float
    vrx: float
    vry: float
    vrz: float
    age: float
    dur: float
    size0: float
    color_id: int  # 0=molten crimson, 1=champagne gold, 2=white-hot core


def record_full_simulation(best: SeedScore, out_npz: Path) -> dict:
    sim = AxeVsDaggersPhysics(best.seed)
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
    axe_dmg = np.zeros(N_FRAMES, dtype=np.int16)
    axe_reach = np.zeros(N_FRAMES, dtype=np.float32)
    axe_head_scale = np.ones(N_FRAMES, dtype=np.float32)
    dagger_omega_mag = np.zeros(N_FRAMES, dtype=np.float32)
    dagger_hits_arr = np.zeros(N_FRAMES, dtype=np.int16)
    axe_hits_arr = np.zeros(N_FRAMES, dtype=np.int16)
    alive_scale = np.ones((N_FRAMES, 2), dtype=np.float32)
    hit_flash = np.zeros((N_FRAMES, 2), dtype=np.float32)
    parry_flash = np.zeros(N_FRAMES, dtype=np.float32)
    cam_shake = np.zeros((N_FRAMES, 2), dtype=np.float32)
    # 3 trails: 0 = Axe blade tip, 1 = Dagger+ tip (0 deg), 2 = Dagger- tip (180 deg)
    trail_pts = np.zeros((N_FRAMES, 3, TRAIL_LEN, 2), dtype=np.float32)

    ring_active = np.zeros((N_FRAMES, MAX_RINGS), dtype=np.uint8)
    ring_pos = np.zeros((N_FRAMES, MAX_RINGS, 2), dtype=np.float32)
    ring_radius = np.zeros((N_FRAMES, MAX_RINGS), dtype=np.float32)
    ring_strength = np.zeros((N_FRAMES, MAX_RINGS), dtype=np.float32)
    ring_color_id = np.zeros((N_FRAMES, MAX_RINGS), dtype=np.uint8)

    spark_pos = np.zeros((N_FRAMES, MAX_SPARKS, 3), dtype=np.float32)
    spark_scale = np.zeros((N_FRAMES, MAX_SPARKS), dtype=np.float32)
    spark_color_id = np.zeros((N_FRAMES, MAX_SPARKS), dtype=np.uint8)

    shard_pos = np.zeros((N_FRAMES, N_SHARDS, 3), dtype=np.float32)
    shard_rot = np.zeros((N_FRAMES, N_SHARDS, 3), dtype=np.float32)
    shard_scale = np.zeros((N_FRAMES, N_SHARDS), dtype=np.float32)
    shard_color_id = np.zeros((N_FRAMES, N_SHARDS), dtype=np.uint8)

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
    shards: list[Optional[ActiveShard]] = [None] * N_SHARDS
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
            vy = float(vfx_rng.uniform(-0.36, 0.06))
            dur = float(vfx_rng.uniform(0.24, 0.50))
            c = cid if vfx_rng.random() < 0.72 else 2
            sparks[spark_cursor % MAX_SPARKS] = ActiveSpark(
                x=x, y=-0.025, z=z,
                vx=math.cos(a) * spd, vy=vy, vz=math.sin(a) * spd,
                age=0.0, dur=dur,
                size0=size0 * float(vfx_rng.uniform(0.75, 1.35)),
                color_id=c,
            )
            spark_cursor += 1

    def spawn_crimson_shatter_shards(cx: float, cz: float) -> None:
        """Shatter the molten crimson-gold Axe core into 28 tumbling glowing 3D shards!"""
        for k in range(N_SHARDS):
            a = (2.0 * math.pi * k / N_SHARDS) + float(vfx_rng.uniform(-0.18, 0.18))
            rad_off = float(vfx_rng.uniform(0.015, BALL_R * 0.85))
            spd = float(vfx_rng.uniform(0.65, 2.45))
            vy = float(vfx_rng.uniform(-0.32, 0.10))
            dur = float(vfx_rng.uniform(1.65, 3.20))
            # Mix glowing crimson shards (65%), champagne gold (25%), and incandescent white-hot core (10%)
            r_col = float(vfx_rng.random())
            cid = 0 if r_col < 0.65 else (1 if r_col < 0.90 else 2)
            shards[k] = ActiveShard(
                x=cx + math.cos(a) * rad_off,
                y=-0.018 + float(vfx_rng.uniform(-0.02, 0.02)),
                z=cz + math.sin(a) * rad_off,
                vx=math.cos(a) * spd,
                vy=vy,
                vz=math.sin(a) * spd + float(vfx_rng.uniform(0.15, 0.55)),
                rx=float(vfx_rng.uniform(0.0, 6.28)),
                ry=float(vfx_rng.uniform(0.0, 6.28)),
                rz=float(vfx_rng.uniform(0.0, 6.28)),
                vrx=float(vfx_rng.uniform(-11.0, 11.0)),
                vry=float(vfx_rng.uniform(-11.0, 11.0)),
                vrz=float(vfx_rng.uniform(-11.0, 11.0)),
                age=0.0,
                dur=dur,
                size0=float(vfx_rng.uniform(0.70, 1.48)),
                color_id=cid,
            )

    # Exact slowmo substep trigger boundaries from Pass 1!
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
    fr_critical_15 = -1  # First frame either fighter drops to <= 15 HP (heartbeat trigger!)

    flash_env = [0.0, 0.0]
    parry_env = 0.0
    shake_mag = 0.0

    # Initialize 3 clamped weapon tip trails
    t0_axe, t0_dp, t0_dn = sim.clamped_weapon_tips()
    tip_hist = [
        [t0_axe] * TRAIL_LEN,
        [t0_dp] * TRAIL_LEN,
        [t0_dn] * TRAIL_LEN,
    ]

    launch_theta = list(sim.theta)
    launch_pos = [list(sim.x), list(sim.z)]

    ko_elapsed = 0.0
    victor_omega = 0.0
    max_tip_abs = 0.0

    for fr in range(N_FRAMES):
        t_now = fr / float(FPS)

        # ----- PHASE 1: 1.80s Opening Lock-In Hold ("Pick your weapon. Every hit upgrades it.") -----
        if fr < INTRO_FRAMES:
            u = fr / float(INTRO_FRAMES)
            ease_out = math.sin(u * math.pi)
            bob0 = 0.022 * math.sin(2.0 * math.pi * 1.25 * t_now) * ease_out
            bob1 = 0.022 * math.sin(2.0 * math.pi * 1.25 * t_now + math.pi) * ease_out
            sway0 = 0.28 * math.sin(2.0 * math.pi * 1.0 * t_now) * (1.0 - u * u)
            sway1 = -0.45 * math.sin(2.0 * math.pi * 1.25 * t_now) * (1.0 - u * u)

            cur_x = [launch_pos[0][0], launch_pos[0][1]]
            cur_z = [launch_pos[1][0] + bob0, launch_pos[1][1] + bob1]
            cur_th = [launch_theta[0] + sway0, launch_theta[1] + sway1]

            pos[fr, 0] = (cur_x[0], cur_z[0])
            pos[fr, 1] = (cur_x[1], cur_z[1])
            angle[fr, 0] = cur_th[0]
            angle[fr, 1] = cur_th[1]
            omega[fr, 0] = 0.0
            omega[fr, 1] = 0.0
            hp[fr] = (START_HP, START_HP)
            axe_dmg[fr] = AXE_BASE_DMG
            axe_reach[fr] = AXE_BASE_REACH
            axe_head_scale[fr] = 1.0
            dagger_omega_mag[fr] = DAGGER_BASE_OMEGA
            dagger_hits_arr[fr] = 0
            axe_hits_arr[fr] = 0
            time_scale[fr] = 1.0

            if fr == INTRO_FRAMES - 1:
                spawn_ring(cur_x[0], cur_z[0], 0.14, 0.36, 0.30, 2.4, 0)
                spawn_ring(cur_x[1], cur_z[1], 0.14, 0.36, 0.30, 2.4, 1)

            # Update intro tip histories cleanly clamped inside ARENA_LIM
            c0, s0 = math.cos(cur_th[0]), math.sin(cur_th[0])
            c1, s1 = math.cos(cur_th[1]), math.sin(cur_th[1])
            intro_tips = (
                clamp_point_arena(cur_x[0] + c0 * (BALL_R + AXE_BASE_REACH), cur_z[0] + s0 * (BALL_R + AXE_BASE_REACH)),
                clamp_point_arena(cur_x[1] + c1 * (BALL_R + DAGGER_REACH), cur_z[1] + s1 * (BALL_R + DAGGER_REACH)),
                clamp_point_arena(cur_x[1] - c1 * (BALL_R + DAGGER_REACH), cur_z[1] - s1 * (BALL_R + DAGGER_REACH)),
            )
            for ti in range(3):
                tip_hist[ti].pop(0)
                tip_hist[ti].append(intro_tips[ti])
                trail_pts[fr, ti] = np.array(tip_hist[ti], dtype=np.float32)
                max_tip_abs = max(max_tip_abs, abs(intro_tips[ti][0]), abs(intro_tips[ti][1]))

        # ----- PHASE 2: Active Duel (Hitstops, 1-HP Near-Miss Slowmo & KO Micro-Breath) -----
        elif not sim.ko or hitstop_rem > 0:
            if hitstop_rem > 0:
                n_subs = 0
                time_scale[fr] = 0.0
                hitstop_active[fr] = hitstop_kind
                hitstop_rem -= 1
            else:
                if (not nm_triggered) and sim.substep >= nm_start_sub:
                    nm_triggered = True
                    nm_slowmo_rem = NEARMISS_PRE_FRAMES + NEARMISS_POST_FRAMES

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
                    shake_mag = max(shake_mag, 0.016)
                    spawn_ring(e.x, e.z, 0.05, 0.46, 0.30, 4.0, 2)
                    spawn_sparks(e.x, e.z, 20, 0.90, 2.45, 2, size0=1.08)
                elif e.ev_type == EV_BODY_HIT:
                    vic = 1 - e.actor
                    hitstop_rem = max(hitstop_rem, BODY_HITSTOP)
                    hitstop_kind = 1
                    flash_env[vic] = 1.0
                    shake_mag = max(shake_mag, 0.014 + (0.0008 * e.dmg if e.actor == 0 else 0.005))
                    spawn_ring(e.x, e.z, 0.07, 0.44 if e.actor == 0 else 0.36, 0.32, 3.6 if e.actor == 0 else 3.1, e.actor)
                    spawn_sparks(e.x, e.z, 16 if e.actor == 0 else 12, 0.72, 2.05, e.actor, size0=1.0 if e.actor == 0 else 0.88)
                    if e.victim_hp <= 15 and fr_critical_15 < 0:
                        fr_critical_15 = fr
                    if e.substep == best.nearmiss_substep:
                        fr_nearmiss = fr
                        # Dramatic double critical shockwave ring on 1-HP survival!
                        spawn_ring(sim.x[vic], sim.z[vic], 0.12, 0.68, 0.48, 4.6, vic)
                        spawn_ring(e.x, e.z, 0.06, 0.52, 0.38, 4.2, 2)
                elif e.ev_type == EV_KO:
                    vic = 1 - e.actor
                    fr_ko = fr
                    hitstop_rem = KO_HITSTOP
                    hitstop_kind = 3
                    ko_post_slowmo_rem = KO_POST_SLOWMO_FRAMES
                    victor_omega = sim.omega[e.actor]
                    flash_env[vic] = 1.0
                    shake_mag = 0.040
                    # Explosive obsidian-gold shockwave burst + crimson core shatter!
                    spawn_ring(e.x, e.z, 0.08, 1.24, 0.72, 5.4, 2)             # obsidian-gold crown wave
                    spawn_ring(sim.x[vic], sim.z[vic], 0.12, 0.96, 0.58, 4.8, 0)  # molten crimson core wave
                    spawn_ring(sim.x[e.actor], sim.z[e.actor], 0.14, 0.82, 0.54, 4.2, 1)  # emerald victor burst
                    spawn_sparks(sim.x[vic], sim.z[vic], 38, 0.95, 3.25, 0, size0=1.28)
                    spawn_sparks(e.x, e.z, 22, 0.85, 2.75, 2, size0=1.18)
                    spawn_crimson_shatter_shards(sim.x[vic], sim.z[vic])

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

            tips_now = sim.clamped_weapon_tips()
            for ti in range(3):
                if hitstop_active[fr] == 0:
                    tip_hist[ti].pop(0)
                    tip_hist[ti].append(tips_now[ti])
                trail_pts[fr, ti] = np.array(tip_hist[ti], dtype=np.float32)
                max_tip_abs = max(max_tip_abs, abs(tips_now[ti][0]), abs(tips_now[ti][1]))

            hp[fr] = (sim.hp[0], sim.hp[1])
            axe_dmg[fr] = sim.axe_dmg
            axe_reach[fr] = sim.axe_reach
            axe_head_scale[fr] = sim.axe_head_scale
            dagger_omega_mag[fr] = sim._dagger_omega_mag()
            dagger_hits_arr[fr] = sim.dagger_hits
            axe_hits_arr[fr] = sim.axe_hits

        # ----- PHASE 3: 31.5-36.0s Finale (Crimson Shatter + Emerald Whirlwind Graceful Stop!) -----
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

            # Emerald whirlwind glides smoothly to center AND decelerates gracefully to a victorious stop!
            sim.x[win] += (0.0 - sim.x[win]) * min(1.0, 2.3 * dt_c)
            sim.z[win] += (0.0 - sim.z[win]) * min(1.0, 2.3 * dt_c)
            # Smooth exponential spin-down from ~30 rad/s -> crisp stately halt by t ~ 35.5s!
            victor_omega *= math.exp(-1.35 * dt_c)
            if abs(victor_omega) < 0.08:
                victor_omega = 0.0
            sim.theta[win] += victor_omega * dt_c
            sim.omega[win] = victor_omega

            # Crimson Axe core shatters/dissolves crisply within 0.16s (shards carry its volume!)
            dissolve = max(0.0, 1.0 - ko_elapsed / 0.16)
            alive_scale[fr, lose] = dissolve ** 1.8
            alive_scale[fr, win] = 1.0 + 0.07 * math.exp(-ko_elapsed * 2.8)

            # Secondary obsidian-gold celebratory halo pulse at 0.60s after KO
            if 0.58 <= ko_elapsed < 0.58 + dt_c:
                spawn_ring(sim.x[win], sim.z[win], 0.14, 0.78, 0.62, 3.2, 2)
                spawn_ring(sim.x[win], sim.z[win], 0.12, 0.64, 0.54, 2.8, win)

            for i in (0, 1):
                pos[fr, i] = (sim.x[i], sim.z[i])
                vel[fr, i] = (0.0, 0.0)
                angle[fr, i] = sim.theta[i]
                omega[fr, i] = sim.omega[i]

            tips_now = sim.clamped_weapon_tips()
            for ti in range(3):
                tip_hist[ti].pop(0)
                tip_hist[ti].append(tips_now[ti])
                trail_pts[fr, ti] = np.array(tip_hist[ti], dtype=np.float32)
                max_tip_abs = max(max_tip_abs, abs(tips_now[ti][0]), abs(tips_now[ti][1]))

            hp[fr] = (sim.hp[0], sim.hp[1])
            axe_dmg[fr] = sim.axe_dmg
            axe_reach[fr] = sim.axe_reach
            axe_head_scale[fr] = sim.axe_head_scale
            dagger_omega_mag[fr] = abs(victor_omega)
            dagger_hits_arr[fr] = sim.dagger_hits
            axe_hits_arr[fr] = sim.axe_hits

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

        # Advance Pre-Simulated VFX Pools (Shockwaves, Sparks, Shatter Shards)
        dt_vfx = (0.42 / float(FPS)) if time_scale[fr] < 0.5 else (1.0 / float(FPS))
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
            sp.vz = sp.vz * 0.94 - 1.35 * dt_vfx
            # Keep sparks gracefully inside the obsidian-gold arena frame
            if sp.x < -ARENA_LIM:
                sp.x = -ARENA_LIM
                sp.vx = abs(sp.vx) * 0.65
            elif sp.x > ARENA_LIM:
                sp.x = ARENA_LIM
                sp.vx = -abs(sp.vx) * 0.65
            if sp.z < -ARENA_LIM:
                sp.z = -ARENA_LIM
                sp.vz = abs(sp.vz) * 0.65
            elif sp.z > ARENA_LIM:
                sp.z = ARENA_LIM
                sp.vz = -abs(sp.vz) * 0.65
            u = sp.age / sp.dur
            spark_pos[fr, k] = (sp.x, sp.y, sp.z)
            spark_scale[fr, k] = sp.size0 * ((1.0 - u) ** 1.3)
            spark_color_id[fr, k] = sp.color_id

        for k, sh in enumerate(shards):
            if sh is None:
                continue
            sh.age += dt_vfx
            if sh.age >= sh.dur:
                shards[k] = None
                continue
            sh.x += sh.vx * dt_vfx
            sh.y += sh.vy * dt_vfx
            sh.z += sh.vz * dt_vfx
            sh.vx *= 0.965
            sh.vy *= 0.94
            sh.vz = sh.vz * 0.965 - 1.15 * dt_vfx
            # Keep shards cleanly inside the obsidian-gold arena bezel with crisp ricochets
            s_lim = ARENA_LIM - 0.025
            if sh.x < -s_lim:
                sh.x = -s_lim
                sh.vx = abs(sh.vx) * 0.62
            elif sh.x > s_lim:
                sh.x = s_lim
                sh.vx = -abs(sh.vx) * 0.62
            if sh.z < -s_lim:
                sh.z = -s_lim
                sh.vz = abs(sh.vz) * 0.55
            elif sh.z > s_lim:
                sh.z = s_lim
                sh.vz = -abs(sh.vz) * 0.55
            sh.y = max(-0.075, min(0.055, sh.y))
            sh.rx += sh.vrx * dt_vfx
            sh.ry += sh.vry * dt_vfx
            sh.rz += sh.vrz * dt_vfx
            sh.vrx *= 0.98
            sh.vry *= 0.98
            sh.vrz *= 0.98
            u = sh.age / sh.dur
            fade = 1.0 if u < 0.55 else max(0.0, 1.0 - (u - 0.55) / 0.45)
            shard_pos[fr, k] = (sh.x, sh.y, sh.z)
            shard_rot[fr, k] = (sh.rx, sh.ry, sh.rz)
            shard_scale[fr, k] = sh.size0 * (fade ** 1.25)
            shard_color_id[fr, k] = sh.color_id

    if fr_critical_15 < 0:
        fr_critical_15 = fr_nearmiss

    # -----------------------------------------------------------------------
    # Pick 6 Signature Hero Stills:
    #   0: Intro face-off (fr 48)
    #   1: Early Axe domination heavy cleave
    #   2: Mid-fight metallic PARRY sparks
    #   3: Emerald whirlwind flurry (high spin speed)
    #   4: CRITICAL — 1 HP miracle survival frame
    #   5: Killing Blow crimson shatter explosion
    # -----------------------------------------------------------------------
    ev_fr_arr = np.array(rec_fr, dtype=np.int32)
    ev_type_arr = np.array(rec_type, dtype=np.int8)

    fr_intro = 48

    early_axe_hits = [int(f) for f, tp, act in zip(rec_fr, rec_type, rec_actor) if tp == EV_BODY_HIT and act == 0 and 180 <= f <= 720]
    fr_early = (early_axe_hits[0] + 1) if early_axe_hits else 360

    mid_parries = [int(f) for f, tp in zip(rec_fr, rec_type) if tp == EV_PARRY and 720 <= f <= 1560]
    if not mid_parries:
        mid_parries = [int(f) for f, tp in zip(rec_fr, rec_type) if tp == EV_PARRY]
    fr_mid_parry = (mid_parries[len(mid_parries) // 2] + 1) if mid_parries else 1080

    whirl_hits = [
        int(f) for f, tp, act in zip(rec_fr, rec_type, rec_actor)
        if tp == EV_BODY_HIT and act == 1 and f < fr_ko - 30 and abs(f - fr_nearmiss) > 20 and f >= 1100
    ]
    fr_whirl = (whirl_hits[-1] + 1) if whirl_hits else max(1200, fr_nearmiss - 90)

    fr_nm_still = min(N_FRAMES - 1, (fr_nearmiss + 2) if fr_nearmiss >= 0 else 1680)
    fr_ko_still = min(N_FRAMES - 1, (fr_ko + 8) if fr_ko >= 0 else 1920)

    hero_stills = np.array(
        sorted([fr_intro, fr_early, fr_mid_parry, fr_whirl, fr_nm_still, fr_ko_still]),
        dtype=np.int32,
    )

    out_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        out_npz,
        fps=np.int32(FPS),
        n_frames=np.int32(N_FRAMES),
        dur=np.float32(DUR_S),
        arena_half=np.float32(ARENA_HALF),
        arena_lim=np.float32(ARENA_LIM),
        ball_r=np.float32(BALL_R),
        axe_base_dmg=np.int16(AXE_BASE_DMG),
        axe_dmg_step=np.int16(AXE_DMG_STEP),
        axe_base_reach=np.float32(AXE_BASE_REACH),
        dagger_dmg=np.int16(DAGGER_DMG),
        dagger_reach=np.float32(DAGGER_REACH),
        dagger_base_omega=np.float32(DAGGER_BASE_OMEGA),
        dagger_omega_mult=np.float32(DAGGER_OMEGA_MULT),
        seed=np.int32(best.seed),
        winner=np.int8(sim.winner),
        winner_final_hp=np.int16(sim.hp[sim.winner]),
        intro_frames=np.int32(INTRO_FRAMES),
        t_fight_start=np.float32(T_FIGHT_START),
        fr_critical_15=np.int32(fr_critical_15),
        t_critical_15=np.float32(fr_critical_15 / float(FPS)),
        fr_nearmiss=np.int32(fr_nearmiss),
        t_nearmiss=np.float32(fr_nearmiss / float(FPS)),
        fr_breath_start=np.int32(fr_breath_start),
        t_breath_start=np.float32(fr_breath_start / float(FPS)),
        fr_ko=np.int32(fr_ko),
        t_ko=np.float32(fr_ko / float(FPS)),
        n_parries=np.int32(best.n_parries),
        n_clutch_parries=np.int32(best.n_clutch_parries),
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
        axe_dmg=axe_dmg,
        axe_reach=axe_reach,
        axe_head_scale=axe_head_scale,
        dagger_omega_mag=dagger_omega_mag,
        dagger_hits=dagger_hits_arr,
        axe_hits=axe_hits_arr,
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
        shard_pos=shard_pos,
        shard_rot=shard_rot,
        shard_scale=shard_scale,
        shard_color_id=shard_color_id,
    )

    # Print rich beat-by-beat fight telemetry for verification
    fr_12 = min(N_FRAMES - 1, int(12.0 * FPS))
    fr_24 = min(N_FRAMES - 1, int(24.0 * FPS))
    summary = {
        "seed": best.seed,
        "winner": "DAGGERS" if sim.winner == 1 else "AXE",
        "winner_final_hp": int(sim.hp[sim.winner]),
        "hp_12s": (int(hp[fr_12, 0]), int(hp[fr_12, 1])),
        "hp_24s": (int(hp[fr_24, 0]), int(hp[fr_24, 1])),
        "hp_at_nm": (int(hp[fr_nearmiss, 0]), int(hp[fr_nearmiss, 1])),
        "t_critical_15": fr_critical_15 / float(FPS),
        "t_nearmiss": fr_nearmiss / float(FPS),
        "fr_nearmiss": fr_nearmiss,
        "t_breath_start": fr_breath_start / float(FPS),
        "t_ko": fr_ko / float(FPS),
        "fr_ko": fr_ko,
        "celebration_s": (N_FRAMES - fr_ko) / float(FPS),
        "n_parries": best.n_parries,
        "n_clutch_parries": best.n_clutch_parries,
        "n_body_hits": best.n_body_hits,
        "final_axe_dmg": int(sim.axe_dmg),
        "peak_dagger_omega": float(np.max(dagger_omega_mag)),
        "end_dagger_omega": float(dagger_omega_mag[-1]),
        "max_tip_abs": float(max_tip_abs),
        "hero_stills": [int(x) for x in hero_stills],
    }
    print(f"[axe_vs_daggers_2d/sim] Saved {out_npz} ({out_npz.stat().st_size / 1024:.1f} KB)", flush=True)
    print(
        f"[axe_vs_daggers_2d/sim] Arc Check: 12s=AXE {summary['hp_12s'][0]} vs DAG {summary['hp_12s'][1]} | "
        f"24s=AXE {summary['hp_24s'][0]} vs DAG {summary['hp_24s'][1]} | "
        f"NM@{summary['t_nearmiss']:.2f}s=AXE {summary['hp_at_nm'][0]} vs DAG {summary['hp_at_nm'][1]} | "
        f"KO@{summary['t_ko']:.2f}s -> DAGGERS WIN ({summary['winner_final_hp']} HP)! | "
        f"celebration={summary['celebration_s']:.2f}s | max_tip={summary['max_tip_abs']:.4f}m (<= {ARENA_LIM:.3f}m)",
        flush=True,
    )
    print(
        f"[axe_vs_daggers_2d/sim] Scaling: AXE final DMG={summary['final_axe_dmg']} (head {sim.axe_head_scale:.2f}x) | "
        f"DAGGERS peak omega={summary['peak_dagger_omega']:.1f} rad/s -> end stop={summary['end_dagger_omega']:.2f} rad/s | "
        f"crit15@{summary['t_critical_15']:.2f}s | clutch_parries={summary['n_clutch_parries']} | "
        f"hero_stills={summary['hero_stills']}",
        flush=True,
    )
    return summary


def main() -> None:
    args = sys.argv[1:]
    fixed_seed = None
    pos_args = []
    i = 0
    while i < len(args):
        if args[i] == "--seed" and i + 1 < len(args):
            fixed_seed = int(args[i + 1])
            i += 2
        else:
            pos_args.append(args[i])
            i += 1
    out_npz = Path(pos_args[0]) if pos_args else Path("/home/lm1/88lab/axe_vs_daggers_2d/sim.npz")
    if fixed_seed is not None:
        best = evaluate_seed(fixed_seed)
        if best is None:
            raise RuntimeError(f"Seed {fixed_seed} did not pass clutch evaluation!")
    else:
        best = hunt_best_seed(n_seeds=3200)
    record_full_simulation(best, out_npz)


if __name__ == "__main__":
    main()
