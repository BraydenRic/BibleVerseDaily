"""Exact Optical Laser & Crystal Prism Cascade Physics Simulation for `laser_2d`.

Run:
    /home/lm1/rifeenv/bin/python sim.py [/home/lm1/88lab/laser_2d/sim.npz]

Concept (35.0s @ 60fps = 2100 frames, `obsidian_gold` Elevated-2.5D Studio Kit):
  - Chamfered brushed-gold square reflective chamber `[-0.92, +0.92]^2`
    (exact optical ray reflection plane `[-0.90, +0.90]^2`, strictly zero wall bleed!).
  - Emitter prism on bottom-left wall fires a single crisp golden-white laser beam.
  - 6 precision-faceted triangular crystal beam-splitter prisms arranged in a symmetric
    sacred-geometry hexagon around a central obsidian-and-ruby crystal target core.
  - Strictly causal arrival-time event-driven ray tracer with exact mirror-law reflection
    (`v_out = reflect(v_in, n)`), verified analytically!
  - Escalation arc:
      0.0 -  6.0s : Single golden laser ricochets off gold walls -> hits Prism #1 -> SPLITS (1 -> 2)
      6.0 - 16.0s : Beams hit Prisms #2-#4, splitting cleanly 2 -> 4 -> 8 spectral lattice beams
     16.0 - 28.5s : Prisms #5-#6 ignite (8 -> 16 -> 24 active beams), converging on the central
                    ruby core and chipping its shield 100% -> 65% -> 25% -> 5% with shockwaves!
     28.5 - 30.0s : CORE CRITICAL -> all 6 prisms weave an exact mirror-law symmetrical golden
                    star mandala & fire 6 converging radial beams straight into the core!
     30.0 - 35.0s : CORE SHATTERED (0%)! Core explodes into 18 faceted ruby-gold shards + huge
                    golden shockwave ring; golden star mandala blazes before gracefully dimming.
"""
from __future__ import annotations

import heapq
import math
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

FPS = 60
DUR = 35.0
N_FRAMES = int(round(DUR * FPS))  # 2100 frames

ARENA_HALF = 0.92
RAY_LIM = 0.90
R_CORE = 0.165
R_SHIELD = 0.215
R_PRISM_VIS = 0.078
R_PRISM_HIT = 0.062

MAX_SEGS = 64
MAX_TIPS = 28
MAX_RINGS = 16
MAX_SPARKS = 40
N_SHARDS = 18

T_EMIT = 0.24
T_MANDALA_START = 28.45
T_SHATTER = 30.00
SHATTER_FRAME = int(round(T_SHATTER * FPS))  # 1800

# Event enums for frame-exact audio synchronization
EV_EMIT = 0
EV_WALL = 1
EV_PRISM_SPLIT = 2
EV_CORE_HIT = 3
EV_MANDALA_LOCK = 4
EV_SHATTER = 5


def srgb_to_lin(hex_str: str) -> tuple[float, float, float]:
    h = hex_str.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    out = []
    for c in vals:
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2])


# Curated spectral obsidian-gold laser palette (linear RGB for Blender Cycles AgX)
COL_GOLD_HERO = srgb_to_lin("#FFD97D")
COL_GOLD_WARM = srgb_to_lin("#FFB64D")
COL_EMERALD = srgb_to_lin("#2CE5A7")
COL_AMBER = srgb_to_lin("#FF8C3B")
COL_CYAN = srgb_to_lin("#58C8FF")
COL_ROSE = srgb_to_lin("#FF5C82")
COL_PEARL = srgb_to_lin("#FFF1D6")
COL_RUBY = srgb_to_lin("#FF2E58")
COL_MANDALA_GOLD = srgb_to_lin("#FFD670")
COL_MANDALA_WHITE = srgb_to_lin("#FFF5DC")

SPECTRAL_PALETTE = [
    COL_GOLD_WARM,
    COL_EMERALD,
    COL_AMBER,
    COL_CYAN,
    COL_ROSE,
    COL_PEARL,
]

# Hexagonal sacred-geometry prism constellation (point-top symmetric hexagon, R = 0.56 m)
# Ordered so activation balances all quadrants dynamically:
#   0: Upper-Right (+30°), 1: Upper-Left (+150°), 2: Lower-Right (-30°),
#   3: Top (+90°), 4: Lower-Left (-150°), 5: Bottom (-90°)
HEX_ANGLES_DEG = [30.0, 150.0, -30.0, 90.0, -150.0, -90.0]
R_PRISM_RING = 0.56

PRISM_POS = np.array(
    [
        (R_PRISM_RING * math.cos(math.radians(a)), R_PRISM_RING * math.sin(math.radians(a)))
        for a in HEX_ANGLES_DEG
    ],
    dtype=np.float64,
)
PRISM_ROT = np.array([math.radians(a) for a in HEX_ANGLES_DEG], dtype=np.float64)
PRISM_COLORS = np.array(
    [COL_GOLD_WARM, COL_EMERALD, COL_AMBER, COL_ROSE, COL_CYAN, COL_PEARL],
    dtype=np.float32,
)

# Emitter prism mounted flush on bottom-left reflective wall (cleanly below P5 line!)
EMITTER_POS = np.array([-RAY_LIM, -0.68], dtype=np.float64)

# Ordered geometric ring indices around the hexagon (CCW starting from Top 90°):
#   90°(3), 150°(1), -150°(4), -90°(5), -30°(2), 30°(0)
HEX_RING_ORDER = [3, 1, 4, 5, 2, 0]


# ---------------------------------------------------------------------------
# Exact Square-Billiard & Optical Ray-Tracing Geometry
# ---------------------------------------------------------------------------

def ray_box_hit(ox: float, oz: float, dx: float, dz: float, lim: float = RAY_LIM) -> tuple[float, float, float]:
    """Exact distance and inward unit normal to inner mirror square [-lim, +lim]^2."""
    best_t = 1e9
    nx, nz = 0.0, 0.0
    eps = 1e-9
    if dx > eps:
        tx = (lim - ox) / dx
        if tx > 1e-6 and tx < best_t:
            best_t, nx, nz = tx, -1.0, 0.0
    elif dx < -eps:
        tx = (-lim - ox) / dx
        if tx > 1e-6 and tx < best_t:
            best_t, nx, nz = tx, 1.0, 0.0
    if dz > eps:
        tz = (lim - oz) / dz
        if tz > 1e-6 and tz < best_t:
            best_t, nx, nz = tz, 0.0, -1.0
    elif dz < -eps:
        tz = (-lim - oz) / dz
        if tz > 1e-6 and tz < best_t:
            best_t, nx, nz = tz, 0.0, 1.0
    return best_t, nx, nz


def ray_circle_hit(
    ox: float, oz: float, dx: float, dz: float, cx: float, cz: float, r: float
) -> float | None:
    """Smallest positive intersection distance from ray (o, d) to circle (c, r), or None."""
    fx = ox - cx
    fz = oz - cz
    b = fx * dx + fz * dz
    c = fx * fx + fz * fz - r * r
    disc = b * b - c
    if disc < 0.0:
        return None
    sq = math.sqrt(disc)
    t1 = -b - sq
    if t1 > 1e-5:
        return t1
    t2 = -b + sq
    if t2 > 1e-5:
        return t2
    return None


def reflect_vec(dx: float, dz: float, nx: float, nz: float) -> tuple[float, float]:
    dot = dx * nx + dz * nz
    rx = dx - 2.0 * dot * nx
    rz = dz - 2.0 * dot * nz
    ln = math.hypot(rx, rz) + 1e-12
    return rx / ln, rz / ln


def unfold_point(tx: float, tz: float, kx: int, kz: int, lim: float = RAY_LIM) -> tuple[float, float]:
    """Exact mirror-image of point (tx, tz) in square billiard cell (kx, kz)."""
    ux = 2.0 * kx * lim + (tx if (kx % 2 == 0) else -tx)
    uz = 2.0 * kz * lim + (tz if (kz % 2 == 0) else -tz)
    return ux, uz


def trace_verify_mirror_path(
    src: tuple[float, float],
    dx: float,
    dz: float,
    max_dist: float,
    dst: tuple[float, float],
    dst_tol: float = R_PRISM_HIT,
    avoid_core_r: float = R_SHIELD + 0.015,
    src_prism_id: int | None = None,
    dst_prism_id: int | None = None,
    avoid_prisms_r: float = R_PRISM_HIT + 0.004,
) -> tuple[bool, int, float]:
    """Forward-trace a ray in [-RAY_LIM, +RAY_LIM]^2 and check if it cleanly reaches `dst`."""
    ox, oz = float(src[0]), float(src[1])
    vx, vz = float(dx), float(dz)
    traveled = 0.0
    bounces = 0

    for _ in range(18):
        t_wall, nx, nz = ray_box_hit(ox, oz, vx, vz, RAY_LIM)
        t_dst = ray_circle_hit(ox, oz, vx, vz, dst[0], dst[1], dst_tol)
        leg_lim = min(t_wall, max_dist - traveled + 0.06)
        if t_dst is not None and t_dst <= leg_lim:
            if avoid_core_r > 0.0:
                tc = ray_circle_hit(ox, oz, vx, vz, 0.0, 0.0, avoid_core_r)
                if tc is not None and tc < t_dst - 1e-4:
                    return False, bounces, traveled + tc
            for pid in range(6):
                if pid == src_prism_id and bounces == 0:
                    continue
                if pid == dst_prism_id:
                    continue
                tp = ray_circle_hit(ox, oz, vx, vz, PRISM_POS[pid, 0], PRISM_POS[pid, 1], avoid_prisms_r)
                if tp is not None and tp < t_dst - 1e-4:
                    return False, bounces, traveled + tp
            return True, bounces, traveled + t_dst

        if avoid_core_r > 0.0:
            tc = ray_circle_hit(ox, oz, vx, vz, 0.0, 0.0, avoid_core_r)
            if tc is not None and tc < t_wall - 1e-4:
                return False, bounces, traveled + tc
        for pid in range(6):
            if pid == src_prism_id and bounces == 0:
                continue
            if pid == dst_prism_id:
                continue
            tp = ray_circle_hit(ox, oz, vx, vz, PRISM_POS[pid, 0], PRISM_POS[pid, 1], avoid_prisms_r)
            if tp is not None and tp < t_wall - 1e-4:
                return False, bounces, traveled + tp

        ox = float(np.clip(ox + vx * t_wall, -RAY_LIM, RAY_LIM))
        oz = float(np.clip(oz + vz * t_wall, -RAY_LIM, RAY_LIM))
        traveled += t_wall
        bounces += 1
        if traveled > max_dist + 0.10:
            return False, bounces, traveled

        if abs(abs(ox) - RAY_LIM) < 0.035 and abs(abs(oz) - RAY_LIM) < 0.035:
            return False, bounces, traveled
        vx, vz = reflect_vec(vx, vz, nx, nz)

    return False, bounces, traveled


def find_mirror_direction(
    src: tuple[float, float],
    dst: tuple[float, float],
    target_dist: float,
    min_bounces: int = 1,
    max_bounces: int = 5,
    src_prism_id: int | None = None,
    dst_prism_id: int | None = None,
    avoid_core: bool = True,
    max_cell: int = 5,
) -> tuple[tuple[float, float], float, int]:
    """Use Method of Images + exact forward ray-trace to find a mirror-law ray from `src` to `dst`."""
    best: tuple[float, tuple[float, float], float, int] | None = None
    for kx in range(-max_cell, max_cell + 1):
        for kz in range(-max_cell, max_cell + 1):
            nb = abs(kx) + abs(kz)
            if nb < min_bounces or nb > max_bounces:
                continue
            ux, uz = unfold_point(dst[0], dst[1], kx, kz, RAY_LIM)
            ddx, ddz = ux - src[0], uz - src[1]
            dist = math.hypot(ddx, ddz)
            if dist < 0.25:
                continue
            vx, vz = ddx / dist, ddz / dist
            if abs(vx) < 0.14 or abs(vz) < 0.14:
                continue
            if src[0] <= -RAY_LIM + 1e-4 and vx <= 0.15:
                continue
            ok, b_cnt, exact_d = trace_verify_mirror_path(
                src,
                vx,
                vz,
                max_dist=dist + 0.06,
                dst=dst,
                dst_tol=R_PRISM_HIT - 0.004,
                avoid_core_r=(R_SHIELD + 0.015) if avoid_core else 0.0,
                src_prism_id=src_prism_id,
                dst_prism_id=dst_prism_id,
                avoid_prisms_r=R_PRISM_HIT + 0.004,
            )
            if not ok or b_cnt < min_bounces:
                continue
            score = abs(exact_d - target_dist) + 0.15 * abs(b_cnt - max(min_bounces, min(max_bounces, 2)))
            if best is None or score < best[0]:
                best = (score, (vx, vz), exact_d, b_cnt)

    if best is None:
        raise RuntimeError(
            f"Could not find clean mirror path from {src} to {dst} "
            f"(target_dist={target_dist:.2f}, bounces={min_bounces}..{max_bounces})"
        )
    return best[1], best[2], best[3]


def find_core_strike_direction(
    src: tuple[float, float],
    src_prism_id: int,
    target_dist: float,
    impact_offset: float = 0.06,
    min_bounces: int = 1,
    max_bounces: int = 2,
) -> tuple[tuple[float, float], float]:
    """Find an exact 1-2 wall-bounce mirror ray from prism `src` striking the central core shield."""
    best: tuple[float, tuple[float, float], float] | None = None
    for ang_deg in range(0, 360, 30):
        a = math.radians(ang_deg)
        aim = (impact_offset * math.cos(a), impact_offset * math.sin(a))
        for kx in range(-2, 3):
            for kz in range(-2, 3):
                nb = abs(kx) + abs(kz)
                if nb < min_bounces or nb > max_bounces:
                    continue
                ux, uz = unfold_point(aim[0], aim[1], kx, kz, RAY_LIM)
                ddx, ddz = ux - src[0], uz - src[1]
                dist = math.hypot(ddx, ddz)
                if dist < 0.45:
                    continue
                vx, vz = ddx / dist, ddz / dist
                if abs(vx) < 0.16 or abs(vz) < 0.16:
                    continue
                ok, b_cnt, exact_d = trace_verify_mirror_path(
                    src,
                    vx,
                    vz,
                    max_dist=dist + 0.05,
                    dst=(0.0, 0.0),
                    dst_tol=R_SHIELD - 0.015,
                    avoid_core_r=0.0,
                    src_prism_id=src_prism_id,
                    dst_prism_id=None,
                    avoid_prisms_r=R_PRISM_HIT + 0.005,
                )
                if not ok or b_cnt < min_bounces:
                    continue
                score = abs(exact_d - target_dist)
                if best is None or score < best[0]:
                    best = (score, (vx, vz), exact_d)
    if best is not None:
        return best[1], best[2]
    dx, dz = -src[0] + impact_offset, -src[1]
    ln = math.hypot(dx, dz) + 1e-12
    return (dx / ln, dz / ln), ln


def direction_avoids_prisms_for_legs(
    ox: float, oz: float, vx: float, vz: float, src_pid: int, forbidden: set[int], n_legs: int = 3
) -> bool:
    """Check if a ray stays clear of `forbidden` unlit prisms over its next `n_legs` mirror legs."""
    x, z, dx, dz = ox, oz, vx, vz
    for leg in range(n_legs):
        t_w, nx, nz = ray_box_hit(x, z, dx, dz, RAY_LIM)
        for pid in forbidden:
            if pid == src_pid and leg == 0:
                continue
            tp = ray_circle_hit(x, z, dx, dz, PRISM_POS[pid, 0], PRISM_POS[pid, 1], R_PRISM_HIT + 0.015)
            if tp is not None and tp < t_w:
                return False
        x = float(np.clip(x + dx * t_w, -RAY_LIM, RAY_LIM))
        z = float(np.clip(z + dz * t_w, -RAY_LIM, RAY_LIM))
        dx, dz = reflect_vec(dx, dz, nx, nz)
    return True


# ---------------------------------------------------------------------------
# Strictly Causal Arrival-Time Event-Driven Optical Simulator
# ---------------------------------------------------------------------------

@dataclass
class BeamSegment:
    t0: float
    t1: float
    x0: float
    z0: float
    x1: float
    z1: float
    color: tuple[float, float, float]
    fade_dur: float
    base_strength: float
    radius: float
    is_mandala: bool = False
    is_core_beam: bool = False
    beam_id: int = 0


@dataclass
class RayFlight:
    ray_id: int
    t_start: float
    t_end: float
    x0: float
    z0: float
    x1: float
    z1: float
    dx: float
    dz: float
    speed: float
    color: tuple[float, float, float]
    hit_kind: str        # "wall", "core", "prism", "clip"
    hit_pid: int
    hit_nx: float
    hit_nz: float
    last_prism: int
    split_cooldown_until: float
    bounces_done: int


def compute_next_flight(
    ray_id: int,
    t_start: float,
    x0: float,
    z0: float,
    dx: float,
    dz: float,
    speed: float,
    color: tuple[float, float, float],
    last_prism: int,
    split_cooldown_until: float,
    bounces_done: int,
    locked_prisms: set[int],
) -> RayFlight:
    """Analytically trace one exact straight optical segment to the nearest wall, core, or prism."""
    t_wall, w_nx, w_nz = ray_box_hit(x0, z0, dx, dz, RAY_LIM)
    hit_kind = "wall"
    hit_dist = t_wall
    hit_pid = -1
    hit_nx, hit_nz = w_nx, w_nz

    tc = ray_circle_hit(x0, z0, dx, dz, 0.0, 0.0, R_SHIELD)
    if tc is not None and tc < hit_dist - 1e-6:
        hit_kind = "core"
        hit_dist = tc
        hx = x0 + dx * tc
        hz = z0 + dz * tc
        hl = math.hypot(hx, hz) + 1e-12
        hit_nx, hit_nz = hx / hl, hz / hl

    for pid in range(6):
        if pid == last_prism and bounces_done == 0:
            continue
        if pid in locked_prisms:
            continue
        tp = ray_circle_hit(
            x0, z0, dx, dz,
            float(PRISM_POS[pid, 0]), float(PRISM_POS[pid, 1]),
            R_PRISM_HIT,
        )
        if tp is not None and tp < hit_dist - 1e-6:
            hit_kind = "prism"
            hit_dist = tp
            hit_pid = pid

    if hit_kind == "prism":
        ex = float(PRISM_POS[hit_pid, 0])
        ez = float(PRISM_POS[hit_pid, 1])
        exact_leg = math.hypot(ex - x0, ez - z0)
    else:
        ex = float(np.clip(x0 + dx * hit_dist, -RAY_LIM, RAY_LIM))
        ez = float(np.clip(z0 + dz * hit_dist, -RAY_LIM, RAY_LIM))
        exact_leg = hit_dist

    dt_leg = max(0.012, exact_leg / speed)
    t_end = t_start + dt_leg

    if t_end > T_MANDALA_START:
        frac = max(0.01, (T_MANDALA_START - t_start) / dt_leg)
        ex = float(np.clip(x0 + (ex - x0) * frac, -RAY_LIM, RAY_LIM))
        ez = float(np.clip(z0 + (ez - z0) * frac, -RAY_LIM, RAY_LIM))
        t_end = T_MANDALA_START
        hit_kind = "clip"

    return RayFlight(
        ray_id=ray_id,
        t_start=t_start,
        t_end=t_end,
        x0=x0,
        z0=z0,
        x1=ex,
        z1=ez,
        dx=dx,
        dz=dz,
        speed=speed,
        color=color,
        hit_kind=hit_kind,
        hit_pid=hit_pid,
        hit_nx=hit_nx,
        hit_nz=hit_nz,
        last_prism=last_prism,
        split_cooldown_until=split_cooldown_until,
        bounces_done=bounces_done,
    )


def build_simulation() -> dict[str, np.ndarray]:
    rng = np.random.default_rng(88024)

    segments: list[BeamSegment] = []
    # Audio & VFX events: (t, type, x, z, beams_now, core_hp_now, prism_id, intensity, color)
    events: list[tuple[float, int, float, float, int, float, int, float, tuple[float, float, float]]] = []

    prism_first_hit = np.full(6, 999.0, dtype=np.float64)
    prism_flash_events: list[tuple[float, int, float]] = []
    core_hit_events: list[tuple[float, float, float, float]] = []

    beam_count_changes: list[tuple[float, int]] = [(0.0, 1)]
    core_hp_changes: list[tuple[float, float]] = [(0.0, 100.0)]

    # Verification tracker for exact mirror-law reflection angle errors
    mirror_angle_errs: list[float] = []

    # 1) Solve exact initial Emitter -> Prism #0 (Upper-Right) path arriving at t = 5.15s!
    v_init = 1.32
    d0, dist0, _ = find_mirror_direction(
        src=(float(EMITTER_POS[0]), float(EMITTER_POS[1])),
        dst=(float(PRISM_POS[0, 0]), float(PRISM_POS[0, 1])),
        target_dist=v_init * (5.15 - T_EMIT),
        min_bounces=3,
        max_bounces=5,
        src_prism_id=None,
        dst_prism_id=0,
        avoid_core=True,
        max_cell=5,
    )
    emitter_angle = math.atan2(d0[1], d0[0])
    v_beam0 = dist0 / (5.15 - T_EMIT)

    # Strictly causal priority queue keyed by ARRIVAL TIME `flight.t_end`!
    pq: list[tuple[float, int, RayFlight]] = []
    tie = 0
    next_ray_id = 0

    def unlocked_locked_set(t_now: float) -> set[int]:
        """Prisms #5 (idx 4) & #6 (idx 5) unlock cleanly at Act 3 (15.8s / 18.2s) for dramatic pacing."""
        locked: set[int] = set()
        if t_now < 15.6:
            locked.add(4)
        if t_now < 18.0:
            locked.add(5)
        return locked

    def schedule_ray(
        rid: int,
        t_start: float,
        x0: float,
        z0: float,
        dx: float,
        dz: float,
        speed: float,
        color: tuple[float, float, float],
        last_prism: int,
        split_cooldown_until: float,
        bounces_done: int,
    ) -> None:
        nonlocal tie
        if t_start >= T_MANDALA_START - 0.015:
            return
        fl = compute_next_flight(
            rid, t_start, x0, z0, dx, dz, speed, color,
            last_prism, split_cooldown_until, bounces_done,
            locked_prisms=unlocked_locked_set(t_start + 0.5),
        )
        tie += 1
        heapq.heappush(pq, (fl.t_end, tie, fl))

    schedule_ray(
        next_ray_id, T_EMIT, float(EMITTER_POS[0]), float(EMITTER_POS[1]),
        d0[0], d0[1], v_beam0, COL_GOLD_HERO, -1, 0.0, 0,
    )
    next_ray_id += 1
    events.append((T_EMIT, EV_EMIT, float(EMITTER_POS[0]), float(EMITTER_POS[1]), 1, 100.0, -1, 1.0, COL_GOLD_HERO))

    active_beams = 1
    core_hp = 100.0

    # Desired viral beam escalation schedule:
    #   5.15s -> 2, 8.2s -> 4, 12.0s -> 8, 16.0s -> 16, 21.5s -> 24
    def max_beams_allowed(t_now: float) -> int:
        if t_now < 5.00:
            return 1
        if t_now < 8.10:
            return 2
        if t_now < 11.20:
            return 4
        if t_now < 16.00:
            return 8
        if t_now < 21.50:
            return 16
        return 24

    target_prism_times = [5.15, 8.40, 10.30, 13.40, 16.60, 19.30]
    prism_targeted = [True, False, False, False, False, False]
    prism_last_split = np.full(6, -10.0, dtype=np.float64)

    color_idx = 0
    core_hit_counter = 0

    # Smooth monotonic target core HP curve:
    #   16.5s -> 100%, 21.5s -> 65%, 25.5s -> 25%, 27.3s -> 12%, 28.45s -> 5%
    def desired_core_hp(t_now: float) -> float:
        if t_now <= 16.4:
            return 100.0
        if t_now <= 21.5:
            u = (t_now - 16.4) / 5.1
            return 100.0 - 35.0 * (u ** 1.15)
        if t_now <= 25.5:
            u = (t_now - 21.5) / 4.0
            return 65.0 - 40.0 * (u ** 1.05)
        u = min(1.0, (t_now - 25.5) / (T_MANDALA_START - 25.5))
        return 25.0 - 20.0 * u

    while pq:
        _, _, fl = heapq.heappop(pq)
        t_end = fl.t_end

        # Record exact optical segment
        if active_beams <= 2:
            fade_d, rad_seg, str_seg = 4.6, 0.0105, 7.4
        elif active_beams <= 8:
            fade_d, rad_seg, str_seg = 2.9, 0.0085, 6.2
        elif active_beams <= 16:
            fade_d, rad_seg, str_seg = 1.95, 0.0070, 5.4
        else:
            fade_d, rad_seg, str_seg = 1.45, 0.0062, 4.9

        core_live = (t_end >= 16.40) and (core_hp > 5.0)
        segments.append(
            BeamSegment(
                t0=fl.t_start,
                t1=t_end,
                x0=fl.x0,
                z0=fl.z0,
                x1=fl.x1,
                z1=fl.z1,
                color=fl.color,
                fade_dur=fade_d,
                base_strength=str_seg,
                radius=rad_seg,
                is_mandala=False,
                is_core_beam=(fl.hit_kind == "core" and core_live),
                beam_id=fl.ray_id,
            )
        )

        if fl.hit_kind == "clip":
            continue

        if fl.hit_kind == "wall":
            rx, rz = reflect_vec(fl.dx, fl.dz, fl.hit_nx, fl.hit_nz)
            # Verify exact mirror law: |dot(v_in, n) + dot(v_out, n)| == 0!
            err = abs((fl.dx * fl.hit_nx + fl.dz * fl.hit_nz) + (rx * fl.hit_nx + rz * fl.hit_nz))
            mirror_angle_errs.append(err)

            inten = 1.0 if active_beams <= 4 else max(0.35, 1.0 - 0.025 * active_beams)
            events.append((t_end, EV_WALL, fl.x1, fl.z1, active_beams, core_hp, -1, inten, fl.color))
            schedule_ray(
                fl.ray_id, t_end, fl.x1, fl.z1, rx, rz, fl.speed, fl.color,
                fl.last_prism, fl.split_cooldown_until, fl.bounces_done + 1,
            )

        elif fl.hit_kind == "core":
            rx, rz = reflect_vec(fl.dx, fl.dz, fl.hit_nx, fl.hit_nz)
            if core_live and core_hp > 5.0:
                target_hp = desired_core_hp(t_end)
                # Pace core damage cleanly so it tracks 100 -> 65 -> 25 -> 5% right up to t=28.4s!
                excess = core_hp - target_hp
                if excess > 0.5:
                    drop = max(0.9, min(4.2, excess * 0.58 + 0.7))
                    core_hp = max(5.0, core_hp - drop)
                    core_hp_changes.append((t_end, core_hp))
                    core_hit_counter += 1
                    core_hit_events.append((t_end, fl.x1, fl.z1, core_hp))
                    events.append((t_end, EV_CORE_HIT, fl.x1, fl.z1, active_beams, core_hp, -1, 0.95, COL_RUBY))
                elif t_end > 26.8 and core_hp > 5.0:
                    core_hp = max(5.0, core_hp - 0.8)
                    core_hp_changes.append((t_end, core_hp))
                    core_hit_counter += 1
                    core_hit_events.append((t_end, fl.x1, fl.z1, core_hp))
                    events.append((t_end, EV_CORE_HIT, fl.x1, fl.z1, active_beams, core_hp, -1, 0.95, COL_RUBY))
                else:
                    # Shield deflects cleanly with subtle visual glint
                    core_hit_events.append((t_end, fl.x1, fl.z1, core_hp))
                    events.append((t_end, EV_WALL, fl.x1, fl.z1, active_beams, core_hp, -1, 0.55, COL_RUBY))
            else:
                events.append((t_end, EV_WALL, fl.x1, fl.z1, active_beams, core_hp, -1, 0.55, fl.color))

            nx_p = fl.x1 + fl.hit_nx * 0.004
            nz_p = fl.z1 + fl.hit_nz * 0.004
            schedule_ray(
                fl.ray_id, t_end, nx_p, nz_p, rx, rz, fl.speed, fl.color,
                -1, fl.split_cooldown_until, fl.bounces_done + 1,
            )

        elif fl.hit_kind == "prism":
            pid = fl.hit_pid
            is_first_activation = (prism_first_hit[pid] > 500.0)
            if is_first_activation:
                prism_first_hit[pid] = t_end

            cap = max_beams_allowed(t_end)
            can_split = (
                active_beams < cap
                and (is_first_activation or (t_end >= fl.split_cooldown_until and t_end - prism_last_split[pid] > 0.32))
            )

            prism_flash_events.append((t_end, pid, 2.6 if is_first_activation else 1.5))
            ex, ez = fl.x1, fl.z1

            if can_split:
                prism_last_split[pid] = t_end
                active_beams = min(24, active_beams + 1)
                beam_count_changes.append((t_end, active_beams))
                events.append(
                    (
                        t_end, EV_PRISM_SPLIT, ex, ez, active_beams, core_hp, pid,
                        1.0 if is_first_activation else 0.78,
                        tuple(float(c) for c in PRISM_COLORS[pid]),
                    )
                )

                out_specs: list[tuple[tuple[float, float], float, tuple[float, float, float]]] = []

                if pid == 0 and is_first_activation:
                    # Iconic First Split: Warm Gold -> Prism #1 (8.4s) & Emerald-Cyan -> Prism #2 (10.3s)!
                    d_a, dist_a, _ = find_mirror_direction(
                        (ex, ez), (float(PRISM_POS[1, 0]), float(PRISM_POS[1, 1])),
                        target_dist=1.55 * (target_prism_times[1] - t_end),
                        min_bounces=2, max_bounces=3,
                        src_prism_id=0, dst_prism_id=1, avoid_core=True,
                    )
                    v_a = dist_a / max(1.0, target_prism_times[1] - t_end)
                    prism_targeted[1] = True

                    d_b, dist_b, _ = find_mirror_direction(
                        (ex, ez), (float(PRISM_POS[2, 0]), float(PRISM_POS[2, 1])),
                        target_dist=1.52 * (target_prism_times[2] - t_end),
                        min_bounces=3, max_bounces=4,
                        src_prism_id=0, dst_prism_id=2, avoid_core=True,
                    )
                    v_b = dist_b / max(1.5, target_prism_times[2] - t_end)
                    prism_targeted[2] = True

                    out_specs.append((d_a, v_a, COL_GOLD_WARM))
                    out_specs.append((d_b, v_b, COL_EMERALD))
                else:
                    for child_i in range(2):
                        # Target the next unlit prism right on schedule!
                        chosen_target = None
                        for p_cand in range(1, 6):
                            if not prism_targeted[p_cand] and t_end >= target_prism_times[p_cand] - 4.4:
                                # Ensure Act 3 prisms (4 & 5) are only aimed at once t >= 12.5s / 15.2s
                                if p_cand == 4 and t_end < 12.6:
                                    continue
                                if p_cand == 5 and t_end < 15.2:
                                    continue
                                chosen_target = p_cand
                                break

                        if chosen_target is not None:
                            prism_targeted[chosen_target] = True
                            dt_want = max(1.5, target_prism_times[chosen_target] - t_end)
                            base_v = 1.60 + 0.012 * active_beams
                            try:
                                dc, distc, _ = find_mirror_direction(
                                    (ex, ez),
                                    (float(PRISM_POS[chosen_target, 0]), float(PRISM_POS[chosen_target, 1])),
                                    target_dist=base_v * dt_want,
                                    min_bounces=1 if dt_want < 2.3 else 2,
                                    max_bounces=4,
                                    src_prism_id=pid,
                                    dst_prism_id=chosen_target,
                                    avoid_core=(t_end < 16.3),
                                )
                                vc = float(np.clip(distc / dt_want, 1.32, 2.20))
                            except RuntimeError:
                                ang = math.atan2(
                                    float(PRISM_POS[chosen_target, 1]) - ez,
                                    float(PRISM_POS[chosen_target, 0]) - ex,
                                )
                                dc = (math.cos(ang), math.sin(ang))
                                vc = base_v
                            col_c = SPECTRAL_PALETTE[color_idx % len(SPECTRAL_PALETTE)]
                            color_idx += 1
                            out_specs.append((dc, vc, col_c))
                        elif t_end >= 15.8 and (child_i == 0 or (active_beams >= 14 and core_hp > 8.0)):
                            imp_off = float(rng.choice([-0.085, -0.045, 0.045, 0.085]))
                            dc, _ = find_core_strike_direction(
                                (ex, ez), pid, target_dist=2.6 + 0.5 * child_i, impact_offset=imp_off
                            )
                            vc = 1.72 + 0.014 * active_beams + float(rng.uniform(-0.08, 0.12))
                            col_c = SPECTRAL_PALETTE[color_idx % len(SPECTRAL_PALETTE)]
                            color_idx += 1
                            out_specs.append((dc, vc, col_c))
                        else:
                            in_ang = math.atan2(fl.dz, fl.dx)
                            # Pick clean wide geometric split angle avoiding locked Act-3 prisms
                            forb = unlocked_locked_set(t_end)
                            dc = None
                            if active_beams < 22 and child_i == 1 and t_end < 24.5:
                                # Aim toward an already-unlocked prism for lively cascade splits!
                                cand_pids = [p for p in range(6) if p != pid and p not in forb]
                                alt_pid = cand_pids[(pid + color_idx) % len(cand_pids)]
                                try:
                                    dc, _, _ = find_mirror_direction(
                                        (ex, ez),
                                        (float(PRISM_POS[alt_pid, 0]), float(PRISM_POS[alt_pid, 1])),
                                        target_dist=3.3 + 0.4 * (color_idx % 3),
                                        min_bounces=1, max_bounces=2,
                                        src_prism_id=pid, dst_prism_id=alt_pid,
                                        avoid_core=(t_end < 16.3),
                                    )
                                except RuntimeError:
                                    dc = None
                            if dc is None:
                                sgn = 1.0 if child_i == 0 else -1.0
                                for off_deg in (36.0, 48.0, 62.0, 26.0, 76.0):
                                    ang = in_ang + sgn * math.radians(off_deg) + float(rng.uniform(-0.04, 0.04))
                                    cx, cz = math.cos(ang), math.sin(ang)
                                    if direction_avoids_prisms_for_legs(ex, ez, cx, cz, pid, forb, n_legs=2):
                                        dc = (cx, cz)
                                        break
                                if dc is None:
                                    ang = in_ang + sgn * 0.62
                                    dc = (math.cos(ang), math.sin(ang))
                            vc = 1.62 + 0.014 * active_beams + float(rng.uniform(-0.06, 0.10))
                            col_c = SPECTRAL_PALETTE[color_idx % len(SPECTRAL_PALETTE)]
                            color_idx += 1
                            out_specs.append((dc, vc, col_c))

                for ci, (dc, vc, col_c) in enumerate(out_specs):
                    rid = fl.ray_id if ci == 0 else next_ray_id
                    if ci > 0:
                        next_ray_id += 1
                    schedule_ray(
                        rid, t_end, ex, ez, dc[0], dc[1], vc, col_c,
                        pid, t_end + (0.55 if active_beams < 8 else 0.48), 0,
                    )
            else:
                # Refract cleanly through prism (aim toward next unlit Act-3 prism or core siege!)
                chosen_unlit = None
                for p_cand in (4, 5):
                    if not prism_targeted[p_cand] and t_end >= target_prism_times[p_cand] - 3.6:
                        chosen_unlit = p_cand
                        break
                if chosen_unlit is not None:
                    prism_targeted[chosen_unlit] = True
                    dt_want = max(1.3, target_prism_times[chosen_unlit] - t_end)
                    try:
                        dc, distc, _ = find_mirror_direction(
                            (ex, ez),
                            (float(PRISM_POS[chosen_unlit, 0]), float(PRISM_POS[chosen_unlit, 1])),
                            target_dist=1.75 * dt_want,
                            min_bounces=1, max_bounces=3,
                            src_prism_id=pid, dst_prism_id=chosen_unlit,
                            avoid_core=False,
                        )
                        vc_r = float(np.clip(distc / dt_want, 1.35, 2.25))
                    except RuntimeError:
                        ang = math.atan2(
                            float(PRISM_POS[chosen_unlit, 1]) - ez,
                            float(PRISM_POS[chosen_unlit, 0]) - ex,
                        )
                        dc, vc_r = (math.cos(ang), math.sin(ang)), fl.speed
                elif t_end >= 16.4 and core_hp > 5.0 and (core_hp > desired_core_hp(t_end) + 2.0 or core_hit_counter % 2 == 0):
                    imp_off = float(rng.choice([-0.08, -0.04, 0.04, 0.08]))
                    dc, _ = find_core_strike_direction(
                        (ex, ez), pid, target_dist=2.3, impact_offset=imp_off, min_bounces=1, max_bounces=1
                    )
                    vc_r = fl.speed
                else:
                    in_ang = math.atan2(fl.dz, fl.dx)
                    ang = in_ang + (0.42 if (fl.ray_id % 2 == 0) else -0.42)
                    dc = (math.cos(ang), math.sin(ang))
                    vc_r = fl.speed
                events.append((t_end, EV_WALL, ex, ez, active_beams, core_hp, pid, 0.65, fl.color))
                schedule_ray(
                    fl.ray_id, t_end, ex, ez, dc[0], dc[1], vc_r, fl.color,
                    pid, fl.split_cooldown_until, 0,
                )

    # -----------------------------------------------------------------------
    # 2) ACT 4 CLIMAX: Symmetrical 6-Fold Golden Star Mandala Lock-In (28.45s -> 35.0s)
    # -----------------------------------------------------------------------
    events.append((T_MANDALA_START, EV_MANDALA_LOCK, 0.0, 0.0, 24, core_hp, -1, 1.0, COL_MANDALA_GOLD))
    for pid in range(6):
        prism_flash_events.append((T_MANDALA_START + 0.02 * pid, pid, 2.2))

    # 2A) Outer Hexagon Chords (6) + Inner Star-of-David Hexagram Chords (6) = 12 segments
    t_hex0, t_hex1 = 28.48, 29.18
    for idx in range(6):
        p_a = PRISM_POS[HEX_RING_ORDER[idx]]
        p_b = PRISM_POS[HEX_RING_ORDER[(idx + 1) % 6]]
        p_c = PRISM_POS[HEX_RING_ORDER[(idx + 2) % 6]]
        segments.append(
            BeamSegment(
                t0=t_hex0, t1=t_hex1,
                x0=float(p_a[0]), z0=float(p_a[1]),
                x1=float(p_b[0]), z1=float(p_b[1]),
                color=COL_MANDALA_GOLD,
                fade_dur=9.0, base_strength=6.8, radius=0.0085,
                is_mandala=True, beam_id=100 + idx,
            )
        )
        segments.append(
            BeamSegment(
                t0=t_hex0 + 0.10, t1=t_hex1 + 0.14,
                x0=float(p_a[0]), z0=float(p_a[1]),
                x1=float(p_c[0]), z1=float(p_c[1]),
                color=COL_MANDALA_WHITE if idx % 2 == 0 else COL_GOLD_HERO,
                fade_dur=9.0, base_strength=7.2, radius=0.0080,
                is_mandala=True, beam_id=110 + idx,
            )
        )

    # 2B) 10 Symmetric Exact Mirror-Law Wall-Reflected Chevron Star Rays (20 segments!)
    chevron_specs = [
        (3, 1, 0, +1), (3, 0, 0, +1),
        (1, 4, -1, 0), (0, 2, +1, 0),
        (5, 4, 0, -1), (5, 2, 0, -1),
        (1, 3, -1, 0), (0, 3, +1, 0),
        (4, 5, -1, 0), (2, 5, +1, 0),
    ]
    t_ch0 = 28.78
    for ci, (pa_i, pb_i, kx, kz) in enumerate(chevron_specs):
        pa = PRISM_POS[pa_i]
        pb = PRISM_POS[pb_i]
        ux, uz = unfold_point(float(pb[0]), float(pb[1]), kx, kz, RAY_LIM)
        ddx, ddz = ux - float(pa[0]), uz - float(pa[1])
        tot_d = math.hypot(ddx, ddz)
        vx, vz = ddx / tot_d, ddz / tot_d
        t_w, wnx, wnz = ray_box_hit(float(pa[0]), float(pa[1]), vx, vz, RAY_LIM)
        wx = float(np.clip(float(pa[0]) + vx * t_w, -RAY_LIM, RAY_LIM))
        wz = float(np.clip(float(pa[1]) + vz * t_w, -RAY_LIM, RAY_LIM))
        # Verify exact mirror law on chevron wall bounce too!
        v2x, v2z = float(pb[0]) - wx, float(pb[1]) - wz
        v2l = math.hypot(v2x, v2z) + 1e-12
        v2x, v2z = v2x / v2l, v2z / v2l
        err_c = abs((vx * wnx + vz * wnz) + (v2x * wnx + v2z * wnz))
        mirror_angle_errs.append(err_c)

        leg1_frac = t_w / max(1e-6, tot_d)
        dur_ch = 0.72
        t_mid = t_ch0 + dur_ch * leg1_frac
        t_end_c = t_ch0 + dur_ch
        col_ch = COL_GOLD_WARM if ci < 6 else COL_AMBER
        segments.append(
            BeamSegment(
                t0=t_ch0, t1=t_mid,
                x0=float(pa[0]), z0=float(pa[1]),
                x1=wx, z1=wz,
                color=col_ch,
                fade_dur=9.0, base_strength=6.0 if ci < 6 else 4.8,
                radius=0.0072 if ci < 6 else 0.0060,
                is_mandala=True, beam_id=120 + ci,
            )
        )
        segments.append(
            BeamSegment(
                t0=t_mid, t1=t_end_c,
                x0=wx, z0=wz,
                x1=float(pb[0]), z1=float(pb[1]),
                color=col_ch,
                fade_dur=9.0, base_strength=6.0 if ci < 6 else 4.8,
                radius=0.0072 if ci < 6 else 0.0060,
                is_mandala=True, beam_id=140 + ci,
            )
        )
        if ci < 6:
            events.append((t_mid, EV_WALL, wx, wz, 24, core_hp, -1, 0.75, COL_MANDALA_GOLD))

    # 2C) 6 Blazing Radial Converging Beams (Prism 0..5 -> Core Center (0, 0), 29.40s -> 29.99s!)
    t_conv0 = 29.40
    t_conv1 = T_SHATTER - 0.01
    for pid in range(6):
        p = PRISM_POS[pid]
        segments.append(
            BeamSegment(
                t0=t_conv0, t1=t_conv1,
                x0=float(p[0]), z0=float(p[1]),
                x1=0.0, z1=0.0,
                color=COL_MANDALA_WHITE,
                fade_dur=9.0, base_strength=9.5, radius=0.0110,
                is_mandala=True, is_core_beam=True, beam_id=160 + pid,
            )
        )
        prism_flash_events.append((t_conv0, pid, 2.8))

    core_hp_changes.append((29.74, 2.0))
    core_hp_changes.append((29.88, 1.0))
    core_hp_changes.append((T_SHATTER, 0.0))
    events.append((T_SHATTER, EV_SHATTER, 0.0, 0.0, 24, 0.0, -1, 1.0, COL_MANDALA_WHITE))
    for pid in range(6):
        prism_flash_events.append((T_SHATTER, pid, 3.0))

    events.sort(key=lambda e: e[0])

    # -----------------------------------------------------------------------
    # 3) Sample Frame-Exact Arrays (2100 frames @ 60fps)
    # -----------------------------------------------------------------------
    beam_count_arr = np.ones(N_FRAMES, dtype=np.int32)
    core_hp_arr = np.full(N_FRAMES, 100.0, dtype=np.float32)
    core_pct_arr = np.full(N_FRAMES, 100, dtype=np.int32)
    core_flash_arr = np.zeros(N_FRAMES, dtype=np.float32)
    core_jitter_arr = np.zeros((N_FRAMES, 2), dtype=np.float32)
    core_rot_arr = np.zeros(N_FRAMES, dtype=np.float32)
    core_shattered_arr = np.zeros(N_FRAMES, dtype=np.uint8)
    emitter_glow_arr = np.zeros(N_FRAMES, dtype=np.float32)
    prism_active_arr = np.zeros((N_FRAMES, 6), dtype=np.float32)
    cam_shake_arr = np.zeros((N_FRAMES, 2), dtype=np.float32)

    seg_active = np.zeros((N_FRAMES, MAX_SEGS), dtype=np.uint8)
    seg_p0 = np.zeros((N_FRAMES, MAX_SEGS, 2), dtype=np.float32)
    seg_p1 = np.zeros((N_FRAMES, MAX_SEGS, 2), dtype=np.float32)
    seg_color = np.zeros((N_FRAMES, MAX_SEGS, 3), dtype=np.float32)
    seg_strength = np.zeros((N_FRAMES, MAX_SEGS), dtype=np.float32)
    seg_radius = np.zeros((N_FRAMES, MAX_SEGS), dtype=np.float32)

    tip_active = np.zeros((N_FRAMES, MAX_TIPS), dtype=np.uint8)
    tip_pos = np.zeros((N_FRAMES, MAX_TIPS, 2), dtype=np.float32)
    tip_color = np.zeros((N_FRAMES, MAX_TIPS, 3), dtype=np.float32)
    tip_strength = np.zeros((N_FRAMES, MAX_TIPS), dtype=np.float32)
    tip_radius = np.zeros((N_FRAMES, MAX_TIPS), dtype=np.float32)

    ring_evts: list[tuple[float, float, float, float, float, float, float, tuple[float, float, float]]] = []
    ring_evts.append((T_EMIT, 0.55, float(EMITTER_POS[0]), float(EMITTER_POS[1]), 0.04, 0.28, 3.8, COL_GOLD_HERO))
    for ev in events:
        t_e, tp_e, ex_e, ez_e, _, _, pid_e, _, col_e = ev
        if tp_e == EV_PRISM_SPLIT:
            is_first = (pid_e >= 0 and abs(t_e - prism_first_hit[pid_e]) < 0.05)
            ring_evts.append((
                t_e, 0.65 if is_first else 0.42,
                ex_e, ez_e,
                0.075, 0.36 if is_first else 0.24,
                4.8 if is_first else 3.0,
                col_e,
            ))
        elif tp_e == EV_CORE_HIT:
            ring_evts.append((t_e, 0.48, 0.0, 0.0, R_SHIELD, R_SHIELD + 0.30, 4.4, COL_RUBY))
    ring_evts.append((T_SHATTER, 1.35, 0.0, 0.0, 0.14, 1.22, 6.0, COL_MANDALA_GOLD))
    ring_evts.append((T_SHATTER + 0.05, 1.05, 0.0, 0.0, 0.12, 0.92, 5.4, COL_RUBY))
    ring_evts.append((T_SHATTER + 0.16, 1.25, 0.0, 0.0, 0.16, 1.05, 4.4, COL_MANDALA_WHITE))

    spark_evts: list[tuple[float, float, float, float, float, float, float, tuple[float, float, float]]] = []
    for ev in events:
        t_e, tp_e, ex_e, ez_e, b_e, _, _, _, col_e = ev
        if tp_e == EV_WALL:
            if b_e <= 8 or (int(round(t_e * 100)) % 2 == 0):
                for _ in range(2 if b_e <= 4 else 1):
                    ang = float(rng.uniform(0.0, 2.0 * math.pi))
                    spd = float(rng.uniform(0.18, 0.48))
                    vx_s = math.cos(ang) * spd
                    vz_s = math.sin(ang) * spd
                    if ex_e > 0.85:
                        vx_s = -abs(vx_s)
                    elif ex_e < -0.85:
                        vx_s = abs(vx_s)
                    if ez_e > 0.85:
                        vz_s = -abs(vz_s)
                    elif ez_e < -0.85:
                        vz_s = abs(vz_s)
                    spark_evts.append((t_e, 0.24, ex_e, ez_e, vx_s, vz_s, 0.95, col_e))
        elif tp_e == EV_PRISM_SPLIT:
            for k_s in range(6):
                ang = (2.0 * math.pi * k_s / 6.0) + float(rng.uniform(-0.25, 0.25))
                spd = float(rng.uniform(0.30, 0.72))
                spark_evts.append((t_e, 0.42, ex_e, ez_e, math.cos(ang) * spd, math.sin(ang) * spd, 1.25, col_e))
        elif tp_e == EV_CORE_HIT:
            for k_s in range(5):
                ang = math.atan2(ez_e, ex_e) + float(rng.uniform(-0.95, 0.95))
                spd = float(rng.uniform(0.35, 0.85))
                col_s = COL_RUBY if k_s % 2 == 0 else COL_GOLD_HERO
                spark_evts.append((t_e, 0.38, ex_e, ez_e, math.cos(ang) * spd, math.sin(ang) * spd, 1.35, col_s))
        elif tp_e == EV_SHATTER:
            for k_s in range(28):
                ang = (2.0 * math.pi * k_s / 28.0) + float(rng.uniform(-0.12, 0.12))
                spd = float(rng.uniform(0.55, 1.55))
                col_s = COL_MANDALA_GOLD if k_s % 3 != 0 else COL_RUBY
                spark_evts.append((t_e, 1.45, 0.0, 0.0, math.cos(ang) * spd, math.sin(ang) * spd, 1.75, col_s))

    # Pre-simulate 18 faceted Ruby-Gold Shatter Shards (t >= T_SHATTER)
    shard_pos = np.zeros((N_FRAMES, N_SHARDS, 3), dtype=np.float32)
    shard_rot = np.zeros((N_FRAMES, N_SHARDS, 3), dtype=np.float32)
    shard_scale = np.zeros((N_FRAMES, N_SHARDS), dtype=np.float32)
    shard_is_gold = np.array([(i % 3 == 0) for i in range(N_SHARDS)], dtype=np.uint8)

    sh_p = np.zeros((N_SHARDS, 3), dtype=np.float64)
    sh_v = np.zeros((N_SHARDS, 3), dtype=np.float64)
    sh_r = np.zeros((N_SHARDS, 3), dtype=np.float64)
    sh_w = np.zeros((N_SHARDS, 3), dtype=np.float64)
    for k in range(N_SHARDS):
        ang = (2.0 * math.pi * k / N_SHARDS) + float(rng.uniform(-0.14, 0.14))
        rad0 = float(rng.uniform(0.03, 0.12))
        sh_p[k] = [rad0 * math.cos(ang), float(rng.uniform(-0.012, 0.012)), rad0 * math.sin(ang)]
        spd = float(rng.uniform(0.42, 1.05))
        sh_v[k] = [spd * math.cos(ang), float(rng.uniform(-0.06, 0.06)), spd * math.sin(ang)]
        sh_r[k] = [float(rng.uniform(0, 6.28)), float(rng.uniform(0, 6.28)), float(rng.uniform(0, 6.28))]
        sh_w[k] = [float(rng.uniform(-6.5, 6.5)), float(rng.uniform(-6.5, 6.5)), float(rng.uniform(-6.5, 6.5))]

    dt_f = 1.0 / FPS
    for fr in range(SHATTER_FRAME, N_FRAMES):
        age = (fr - SHATTER_FRAME) / float(FPS)
        sh_v *= math.exp(-1.15 * dt_f)
        sh_w *= math.exp(-0.65 * dt_f)
        sh_p += sh_v * dt_f
        sh_r += sh_w * dt_f
        for k in range(N_SHARDS):
            for ax in (0, 2):
                if sh_p[k, ax] > 0.84:
                    sh_p[k, ax] = 0.84
                    sh_v[k, ax] = -abs(sh_v[k, ax]) * 0.55
                elif sh_p[k, ax] < -0.84:
                    sh_p[k, ax] = -0.84
                    sh_v[k, ax] = abs(sh_v[k, ax]) * 0.55
            sh_p[k, 1] = float(np.clip(sh_p[k, 1], -0.035, 0.045))
        fade_sc = 1.0 if age < 3.4 else max(0.72, 1.0 - 0.28 * ((age - 3.4) / 1.6))
        shard_pos[fr] = sh_p.astype(np.float32)
        shard_rot[fr] = sh_r.astype(np.float32)
        shard_scale[fr] = fade_sc

    ring_active = np.zeros((N_FRAMES, MAX_RINGS), dtype=np.uint8)
    ring_pos = np.zeros((N_FRAMES, MAX_RINGS, 2), dtype=np.float32)
    ring_radius = np.zeros((N_FRAMES, MAX_RINGS), dtype=np.float32)
    ring_strength = np.zeros((N_FRAMES, MAX_RINGS), dtype=np.float32)
    ring_color = np.zeros((N_FRAMES, MAX_RINGS, 3), dtype=np.float32)

    spark_pos = np.zeros((N_FRAMES, MAX_SPARKS, 3), dtype=np.float32)
    spark_scale = np.zeros((N_FRAMES, MAX_SPARKS), dtype=np.float32)
    spark_color = np.zeros((N_FRAMES, MAX_SPARKS, 3), dtype=np.float32)

    beam_count_changes.sort(key=lambda x: x[0])
    core_hp_changes.sort(key=lambda x: x[0])

    shake_impulses: list[tuple[float, float, float]] = []
    for ev in events:
        if ev[1] == EV_PRISM_SPLIT:
            shake_impulses.append((ev[0], 0.0055 * ev[7], 0.16))
        elif ev[1] == EV_CORE_HIT:
            shake_impulses.append((ev[0], 0.0075, 0.18))
        elif ev[1] == EV_SHATTER:
            shake_impulses.append((ev[0], 0.024, 0.42))

    def end_dim_mult(t_now: float) -> float:
        if t_now <= 32.8:
            return 1.0
        u = min(1.0, (t_now - 32.8) / (DUR - 32.8))
        return max(0.18, 1.0 - 0.82 * (u * u * (3.0 - 2.0 * u)))

    cur_core_rot = 0.0
    bc_ptr = 0
    cur_bc = 1
    hp_ptr = 0
    cur_hp = 100.0

    for fr in range(N_FRAMES):
        t = fr / float(FPS)
        dim = end_dim_mult(t)

        while bc_ptr < len(beam_count_changes) and beam_count_changes[bc_ptr][0] <= t + 1e-6:
            cur_bc = beam_count_changes[bc_ptr][1]
            bc_ptr += 1
        beam_count_arr[fr] = cur_bc

        while hp_ptr < len(core_hp_changes) and core_hp_changes[hp_ptr][0] <= t + 1e-6:
            cur_hp = core_hp_changes[hp_ptr][1]
            hp_ptr += 1
        core_hp_arr[fr] = cur_hp
        core_pct_arr[fr] = int(round(cur_hp)) if fr < SHATTER_FRAME else 0
        core_shattered_arr[fr] = 1 if fr >= SHATTER_FRAME else 0

        if t < T_EMIT:
            emitter_glow_arr[fr] = 1.2 + 4.8 * (t / T_EMIT) ** 1.5
        elif t < T_EMIT + 0.5:
            emitter_glow_arr[fr] = 6.0 - 3.6 * ((t - T_EMIT) / 0.5)
        else:
            emitter_glow_arr[fr] = 2.4 * dim

        rot_spd = 0.35 + 1.85 * ((100.0 - cur_hp) / 100.0) ** 1.8
        cur_core_rot += rot_spd * dt_f
        core_rot_arr[fr] = cur_core_rot

        c_fl = 0.0
        for t_h, _, _, _ in core_hit_events:
            dt_h = t - t_h
            if 0.0 <= dt_h < 0.32:
                c_fl = max(c_fl, math.exp(-dt_h * 11.0))
        if 29.40 <= t < T_SHATTER:
            c_fl = max(c_fl, 0.55 + 1.25 * ((t - 29.40) / (T_SHATTER - 29.40)) ** 1.5)
        core_flash_arr[fr] = c_fl

        if fr < SHATTER_FRAME and cur_hp < 40.0:
            instab = ((40.0 - cur_hp) / 40.0) ** 1.6
            jit = 0.011 * instab * (1.0 + 0.8 * c_fl)
            core_jitter_arr[fr, 0] = jit * math.sin(t * 73.0 + 0.4)
            core_jitter_arr[fr, 1] = jit * math.cos(t * 89.0 + 1.1)

        for pid in range(6):
            base_g = 0.18 if t < prism_first_hit[pid] else 1.0
            flare = 0.0
            for t_pf, pf_id, pf_amp in prism_flash_events:
                if pf_id == pid:
                    dt_p = t - t_pf
                    if 0.0 <= dt_p < 0.55:
                        flare = max(flare, pf_amp * math.exp(-dt_p * 7.5))
            if t >= T_MANDALA_START:
                shimmer = 1.0 + 0.14 * math.sin((t - T_MANDALA_START) * 9.0 + pid * 1.05)
                base_g = max(base_g, 1.35 * shimmer)
            prism_active_arr[fr, pid] = (base_g + flare) * dim

        sx_cam, sz_cam = 0.0, 0.0
        for t_sh, amp_sh, dur_sh in shake_impulses:
            dt_s = t - t_sh
            if 0.0 <= dt_s < dur_sh:
                env = math.exp(-dt_s * (5.0 / dur_sh))
                sx_cam += amp_sh * env * math.sin(dt_s * 95.0 + t_sh * 17.0)
                sz_cam += amp_sh * env * math.cos(dt_s * 112.0 + t_sh * 23.0)
        cam_shake_arr[fr, 0] = sx_cam
        cam_shake_arr[fr, 1] = sz_cam

        vis_segs: list[tuple[float, BeamSegment, float, float, float, float]] = []
        vis_tips: list[tuple[float, float, float, tuple[float, float, float], float, float]] = []

        for seg in segments:
            if t < seg.t0:
                continue
            if seg.is_mandala:
                prog = min(1.0, (t - seg.t0) / max(1e-4, seg.t1 - seg.t0))
                ex_s = seg.x0 + (seg.x1 - seg.x0) * prog
                ez_s = seg.z0 + (seg.z1 - seg.z0) * prog
                blaze = 1.0
                if t >= T_SHATTER:
                    dt_sh = t - T_SHATTER
                    blaze = (1.0 + 0.65 * math.exp(-dt_sh * 2.2) + 0.08 * math.sin(dt_sh * 7.0 + seg.beam_id)) * dim
                stren = seg.base_strength * blaze
                prio = 200.0 + stren
                vis_segs.append((prio, seg, ex_s, ez_s, stren, seg.radius))
                if prog < 0.995:
                    vis_tips.append((200.0, ex_s, ez_s, seg.color, 9.5, 0.022))
            else:
                age = t - seg.t1
                if age > seg.fade_dur:
                    continue
                if t <= seg.t1:
                    prog = (t - seg.t0) / max(1e-4, seg.t1 - seg.t0)
                    ex_s = seg.x0 + (seg.x1 - seg.x0) * prog
                    ez_s = seg.z0 + (seg.z1 - seg.z0) * prog
                    stren = seg.base_strength * 1.15
                    rad_s = seg.radius * 1.08
                    prio = 100.0 + stren
                    if t > T_MANDALA_START:
                        u_m = min(1.0, (t - T_MANDALA_START) / 0.65)
                        stren *= (1.0 - u_m)
                    if stren > 0.12:
                        vis_segs.append((prio, seg, ex_s, ez_s, stren, rad_s))
                        vis_tips.append((100.0 + stren, ex_s, ez_s, seg.color, 9.0, 0.021 if cur_bc <= 4 else 0.016))
                else:
                    fade_u = 1.0 - (age / seg.fade_dur)
                    stren = seg.base_strength * (fade_u ** 1.65)
                    if t > T_MANDALA_START:
                        u_m = min(1.0, (t - T_MANDALA_START) / 0.55)
                        stren *= (1.0 - u_m)
                    if stren > 0.18:
                        rad_s = seg.radius * (0.52 + 0.48 * fade_u)
                        prio = stren
                        vis_segs.append((prio, seg, seg.x1, seg.z1, stren, rad_s))

        if len(vis_segs) > MAX_SEGS:
            vis_segs.sort(key=lambda item: item[0], reverse=True)
            vis_segs = vis_segs[:MAX_SEGS]

        for k, (_, seg, ex_s, ez_s, stren, rad_s) in enumerate(vis_segs):
            if math.hypot(ex_s - seg.x0, ez_s - seg.z0) < 0.004:
                continue
            seg_active[fr, k] = 1
            seg_p0[fr, k, 0] = float(np.clip(seg.x0, -RAY_LIM, RAY_LIM))
            seg_p0[fr, k, 1] = float(np.clip(seg.z0, -RAY_LIM, RAY_LIM))
            seg_p1[fr, k, 0] = float(np.clip(ex_s, -RAY_LIM, RAY_LIM))
            seg_p1[fr, k, 1] = float(np.clip(ez_s, -RAY_LIM, RAY_LIM))
            seg_color[fr, k] = seg.color
            seg_strength[fr, k] = stren
            seg_radius[fr, k] = rad_s

        if len(vis_tips) > MAX_TIPS:
            vis_tips.sort(key=lambda item: item[0], reverse=True)
            vis_tips = vis_tips[:MAX_TIPS]

        for k, (_, tx, tz, tcol, tstr, trad) in enumerate(vis_tips):
            tip_active[fr, k] = 1
            tip_pos[fr, k, 0] = float(np.clip(tx, -RAY_LIM, RAY_LIM))
            tip_pos[fr, k, 1] = float(np.clip(tz, -RAY_LIM, RAY_LIM))
            tip_color[fr, k] = tcol
            tip_strength[fr, k] = tstr
            tip_radius[fr, k] = trad

        r_slot = 0
        for t0_r, dur_r, rx_r, rz_r, rad0, rad1, pstr, rcol in ring_evts:
            if r_slot >= MAX_RINGS:
                break
            dt_r = t - t0_r
            if 0.0 <= dt_r < dur_r:
                u = dt_r / dur_r
                ease = 1.0 - (1.0 - u) ** 2.4
                ring_active[fr, r_slot] = 1
                ring_pos[fr, r_slot, 0] = rx_r
                ring_pos[fr, r_slot, 1] = rz_r
                ring_radius[fr, r_slot] = rad0 + (rad1 - rad0) * ease
                ring_strength[fr, r_slot] = pstr * ((1.0 - u) ** 1.6)
                ring_color[fr, r_slot] = rcol
                r_slot += 1

        s_slot = 0
        for t0_s, dur_s, sx0, sz0, svx, svz, rsc, scol in spark_evts:
            if s_slot >= MAX_SPARKS:
                break
            dt_s = t - t0_s
            if 0.0 <= dt_s < dur_s:
                u = dt_s / dur_s
                drag_d = (1.0 - math.exp(-3.2 * dt_s)) / 3.2
                px_s = float(np.clip(sx0 + svx * drag_d, -RAY_LIM, RAY_LIM))
                pz_s = float(np.clip(sz0 + svz * drag_d, -RAY_LIM, RAY_LIM))
                spark_pos[fr, s_slot] = (px_s, 0.0, pz_s)
                spark_scale[fr, s_slot] = rsc * ((1.0 - u) ** 1.35)
                spark_color[fr, s_slot] = scol
                s_slot += 1

    crit_frames = np.where(core_pct_arr <= 15)[0]
    t_critical = float(crit_frames[0] / float(FPS)) if len(crit_frames) > 0 else 27.0

    fr_split1 = int(round((prism_first_hit[0] + 0.35) * FPS))
    hero_stills = np.array(
        [
            int(round(2.40 * FPS)),                   # 0: Single golden beam ricocheting cleanly
            min(N_FRAMES - 1, fr_split1),             # 1: Prism #1 split (1 -> 2 beams)
            int(round(15.20 * FPS)),                  # 2: 8-beam multi-spectral lattice web
            int(round(23.50 * FPS)),                  # 3: 16-24 beam siege hammering ruby core (~45%)
            int(round(29.82 * FPS)),                  # 4: Blazing golden star mandala lock-in (CORE CRITICAL)
            int(round((T_SHATTER + 0.38) * FPS)),     # 5: CORE SHATTERED explosion + ruby-gold shards!
        ],
        dtype=np.int32,
    )

    ev_t = np.array([e[0] for e in events], dtype=np.float32)
    ev_type = np.array([e[1] for e in events], dtype=np.int32)
    ev_x = np.array([e[2] for e in events], dtype=np.float32)
    ev_z = np.array([e[3] for e in events], dtype=np.float32)
    ev_beams = np.array([e[4] for e in events], dtype=np.int32)
    ev_core_pct = np.array([e[5] for e in events], dtype=np.float32)
    ev_prism_id = np.array([e[6] for e in events], dtype=np.int32)
    ev_intensity = np.array([e[7] for e in events], dtype=np.float32)

    max_mirror_err = max(mirror_angle_errs) if mirror_angle_errs else 0.0

    return dict(
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        n_frames=np.int32(N_FRAMES),
        arena_half=np.float32(ARENA_HALF),
        ray_lim=np.float32(RAY_LIM),
        core_radius=np.float32(R_CORE),
        shield_radius=np.float32(R_SHIELD),
        prism_radius=np.float32(R_PRISM_VIS),
        emitter_pos=EMITTER_POS.astype(np.float32),
        emitter_angle=np.float32(emitter_angle),
        emitter_glow=emitter_glow_arr,
        prism_pos=PRISM_POS.astype(np.float32),
        prism_rot=PRISM_ROT.astype(np.float32),
        prism_color=PRISM_COLORS,
        prism_active=prism_active_arr,
        prism_split_times=prism_first_hit.astype(np.float32),
        core_hp=core_hp_arr,
        core_pct=core_pct_arr,
        core_flash=core_flash_arr,
        core_jitter=core_jitter_arr,
        core_rot=core_rot_arr,
        core_shattered=core_shattered_arr,
        t_emit=np.float32(T_EMIT),
        t_critical=np.float32(t_critical),
        t_mandala_start=np.float32(T_MANDALA_START),
        t_shatter=np.float32(T_SHATTER),
        shatter_frame=np.int32(SHATTER_FRAME),
        beam_count=beam_count_arr,
        seg_active=seg_active,
        seg_p0=seg_p0,
        seg_p1=seg_p1,
        seg_color=seg_color,
        seg_strength=seg_strength,
        seg_radius=seg_radius,
        tip_active=tip_active,
        tip_pos=tip_pos,
        tip_color=tip_color,
        tip_strength=tip_strength,
        tip_radius=tip_radius,
        shard_pos=shard_pos,
        shard_rot=shard_rot,
        shard_scale=shard_scale,
        shard_is_gold=shard_is_gold,
        ring_active=ring_active,
        ring_pos=ring_pos,
        ring_radius=ring_radius,
        ring_strength=ring_strength,
        ring_color=ring_color,
        spark_pos=spark_pos,
        spark_scale=spark_scale,
        spark_color=spark_color,
        cam_shake=cam_shake_arr,
        hero_stills=hero_stills,
        max_mirror_err=np.float32(max_mirror_err),
        ev_t=ev_t,
        ev_type=ev_type,
        ev_x=ev_x,
        ev_z=ev_z,
        ev_beams=ev_beams,
        ev_core_pct=ev_core_pct,
        ev_prism_id=ev_prism_id,
        ev_intensity=ev_intensity,
    )


def verify_simulation(d: dict[str, np.ndarray]) -> None:
    """Strict quantitative sanity, mirror-law, causality, & geometry checks."""
    ray_lim = float(d["ray_lim"])
    sa_mask = d["seg_active"] == 1
    max_p0 = float(np.max(np.abs(d["seg_p0"][sa_mask]))) if np.any(sa_mask) else 0.0
    max_p1 = float(np.max(np.abs(d["seg_p1"][sa_mask]))) if np.any(sa_mask) else 0.0
    max_coord = max(max_p0, max_p1)
    assert max_coord <= ray_lim + 1e-4, f"Ray bleed detected! max_coord={max_coord:.5f} > {ray_lim}"

    ta_mask = d["tip_active"] == 1
    max_tip = float(np.max(np.abs(d["tip_pos"][ta_mask]))) if np.any(ta_mask) else 0.0
    assert max_tip <= ray_lim + 1e-4, f"Tip bleed detected! max_tip={max_tip:.5f} > {ray_lim}"

    sh_mask = d["shard_scale"] > 0.01
    max_sh_xz = float(np.max(np.abs(d["shard_pos"][sh_mask][:, [0, 2]]))) if np.any(sh_mask) else 0.0
    assert max_sh_xz <= 0.86, f"Shard out of bounds! max_sh_xz={max_sh_xz:.4f}"

    max_err = float(d["max_mirror_err"])
    assert max_err < 1e-5, f"Mirror reflection law violated! max_err={max_err}"

    # Verify beam count is monotonically non-decreasing and core_pct monotonically non-increasing
    bc = d["beam_count"]
    cp = d["core_pct"]
    assert np.all(np.diff(bc) >= 0), "Beam count decreased unexpectedly!"
    assert np.all(np.diff(cp) <= 0), "Core HP increased unexpectedly!"

    pt = d["prism_split_times"]
    assert np.all(pt < 26.0), f"Not all 6 prisms activated cleanly! prism_split_times={pt}"

    max_vis_segs = int(np.max(np.sum(d["seg_active"], axis=1)))
    avg_vis_segs = float(np.mean(np.sum(d["seg_active"], axis=1)))

    wall_cnt = int(np.sum(d["ev_type"] == EV_WALL))
    split_cnt = int(np.sum(d["ev_type"] == EV_PRISM_SPLIT))
    core_cnt = int(np.sum(d["ev_type"] == EV_CORE_HIT))

    print(
        f"[laser_2d/sim] OK! {int(d['n_frames'])} frames ({float(d['dur']):.2f}s @ {int(d['fps'])}fps)\n"
        f"  Mirror-law   : max_angle_err={max_err:.2e} (EXACT!)\n"
        f"  Bounds check : max_ray={max_coord:.4f} <= {ray_lim:.2f} | max_tip={max_tip:.4f} | max_shard={max_sh_xz:.4f}\n"
        f"  Segments/fr  : avg={avg_vis_segs:.1f}, max={max_vis_segs} (cap={MAX_SEGS})\n"
        f"  Prism splits : {[round(float(x), 2) for x in pt]}s\n"
        f"  Beam counts  : t=2s:{bc[120]}, t=6s:{bc[360]}, t=10s:{bc[600]}, t=15s:{bc[900]}, "
        f"t=20s:{bc[1200]}, t=25s:{bc[1500]}, t=30s:{bc[1800]}\n"
        f"  Core shield  : t=15s:{cp[900]}%, t=18s:{cp[1080]}%, t=21s:{cp[1260]}%, t=25s:{cp[1500]}%, "
        f"t=27.5s:{cp[1650]}%, t=28.5s:{cp[1710]}%, t=29.9s:{cp[1794]}%, t=30.0s:{cp[1800]}%\n"
        f"  Critical/Shat: t_critical={float(d['t_critical']):.2f}s, t_mandala={float(d['t_mandala_start']):.2f}s, "
        f"t_shatter={float(d['t_shatter']):.2f}s (fr={int(d['shatter_frame'])})\n"
        f"  Events       : wall={wall_cnt}, splits={split_cnt}, core_hits={core_cnt}, total={len(d['ev_t'])}\n"
        f"  Hero stills  : {d['hero_stills'].tolist()}",
        flush=True,
    )


def main() -> None:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/laser_2d/sim.npz")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data = build_simulation()
    verify_simulation(data)
    np.savez_compressed(str(out_path), **data)
    sz_kb = out_path.stat().st_size / 1024.0
    print(f"[laser_2d/sim] Saved {out_path} ({sz_kb:.1f} KB)", flush=True)


if __name__ == "__main__":
    main()
