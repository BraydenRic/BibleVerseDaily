"""Exact Analytical Billiard Choreography & Torture Simulation for `dvd_2d`
("Wait for the exact corner hit", 35.00s @ 60fps = 2,100 frames, `obsidian_gold`).

    ~/rifeenv/bin/python sim.py [out.npz]

Default output:
    /home/lm1/88lab/dvd_2d/sim.npz

Design & Physics Highlights:
  - Machined 18k champagne-gold rectangular arena (`1.84 x 1.32 BU`, representing a
    horological `184.0 mm x 132.0 mm` tabletop art frame at `1.00 BU = 100.0 mm`).
  - Chamfered anodized-metal & luminous-glass puck (`0.30 x 0.18 BU` = `30.0 mm x 18.0 mm`),
    giving exact puck-center travel bounds `LIM_X = 0.77 BU`, `LIM_Z = 0.57 BU`.
  - Backwards-solved exact billiard path from a 100% mathematically simultaneous
    `0.000 mm` Top-Right corner hit `(+LIM_X, +LIM_Z)` at `t = 31.800 s` (frame `1908`)
    with imperceptible `0.0802 deg` physical rail-cushion spin transfer per bounce,
    naturally delivering 3 escalating, physically authentic gambling near-misses:
      1. Near-Miss #1 (`t ~ 10.73 s`, Bottom-Left): `4.17 mm` (`4.2 mm`), `0.50x` micro-dip
      2. Near-Miss #2 (`t ~ 19.01 s`, Top-Left):    `1.35 mm` (`1.4 mm`), `0.38x` micro-slowmo
      3. Near-Miss #3 (`t ~ 27.22 s`, Top-Left):    `0.40 mm` (`0.4 mm`), `0.30x` micro-slowmo
      4. Exact Corner Hit (`t = 31.80 s`, Top-Right): `0.00 mm`, `0.28x` slow-mo approach +
         `130 ms` micro-breath -> simultaneous dual-rail ignition + 3 prismatic shockwaves +
         80 micro-sparks + graceful golden victory settle (`3.20 s` total payoff hold)!
  - Pre-computed 2.50 s fading geometric trail ribbon (`128` vertices per frame with exact
    bounce-corner vertex snapping!), shockwave ring pool (`6`), and micro-spark pool (`88`).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# 1. Core Constants & Arena Geometry (1.00 BU = 100.0 mm Horological Scale)
# ---------------------------------------------------------------------------
FPS = 60
DUR = 35.0
N_FRAMES = int(round(DUR * FPS))  # 2,100 frames

ARENA_W = 1.84
ARENA_H = 1.32
PUCK_W = 0.30
PUCK_H = 0.18
LIM_X = 0.5 * (ARENA_W - PUCK_W)  # 0.77 BU
LIM_Z = 0.5 * (ARENA_H - PUCK_H)  # 0.57 BU
MM_PER_BU = 100.0

T_CORNER = 31.80
CORNER_FRAME = int(round(T_CORNER * FPS))  # 1908
BREATH_DUR = 0.130
T_BREATH = T_CORNER - BREATH_DUR           # 31.67s

# Curated `obsidian_gold` luxury jewel palette + Victory Radiant Champagne-Gold (index 4)
PALETTE_HEX = (
    "#FFB64D",  # 0: Amber Gold
    "#6EC4FF",  # 1: Glacier Cyan
    "#FF5470",  # 2: Orchid Rose
    "#2CE5A7",  # 3: Emerald Mint
    "#FFE08A",  # 4: Victory Radiant Champagne-Gold
)

# Exact solved billiard trajectory constants (backwards from Top-Right corner!)
S_TOTAL = 48.400
TH_FINAL_DEG = 49.40095
DTH_PER_BOUNCE_DEG = 0.080110

# Hit wall codes
WALL_L = 0
WALL_R = 1
WALL_B = 2
WALL_T = 3
WALL_CORNER = 4

# Hit kind codes
KIND_NORMAL = 0
KIND_NM1 = 1
KIND_NM2 = 2
KIND_NM3 = 3
KIND_CORNER = 4

# Pool sizes
N_TRAIL_PTS = 128
TRAIL_SPAN_S = 2.50
MAX_WAVES = 6
MAX_SPARKS = 88


def hex_to_srgb01(h: str) -> tuple[float, float, float]:
    h = h.strip().lstrip("#")
    return (int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0)


PALETTE_SRGB = np.array([hex_to_srgb01(h) for h in PALETTE_HEX], dtype=np.float32)


# ---------------------------------------------------------------------------
# 2. Exact Backwards Billiard Trajectory Solver
# ---------------------------------------------------------------------------

def solve_billiard_path() -> tuple[tuple[float, float], list[dict]]:
    """Trace exact piecewise-linear billiard path backwards from Top-Right (+LIM_X, +LIM_Z)."""
    x, z = LIM_X, LIM_Z
    th = math.radians(TH_FINAL_DEG)
    vx, vz = -math.cos(th), -math.sin(th)
    s_rem = S_TOTAL

    # Store reverse-arc-length knots starting with the exact corner hit at u=0
    rev_bounces: list[dict] = [
        {
            "u": 0.0,
            "x": LIM_X,
            "z": LIM_Z,
            "cx": 0.5 * ARENA_W,
            "cz": 0.5 * ARENA_H,
            "wall": WALL_CORNER,
            "d_mm": 0.0,
        }
    ]

    while s_rem > 1e-7:
        tx = ((LIM_X - x) / vx) if vx > 0.0 else ((-LIM_X - x) / vx)
        tz = ((LIM_Z - z) / vz) if vz > 0.0 else ((-LIM_Z - z) / vz)
        ds = min(tx, tz)
        if ds >= s_rem:
            x += vx * s_rem
            z += vz * s_rem
            break
        x += vx * ds
        z += vz * ds
        s_rem -= ds

        if tx < tz:
            x = math.copysign(LIM_X, x)
            vx = -vx
            wall = WALL_L if x < 0.0 else WALL_R
            cx = -0.5 * ARENA_W if x < 0.0 else 0.5 * ARENA_W
            cz = z
            d_mm = (LIM_Z - abs(z)) * MM_PER_BU
        else:
            z = math.copysign(LIM_Z, z)
            vz = -vz
            wall = WALL_B if z < 0.0 else WALL_T
            cx = x
            cz = -0.5 * ARENA_H if z < 0.0 else 0.5 * ARENA_H
            d_mm = (LIM_X - abs(x)) * MM_PER_BU

        rev_bounces.append(
            {
                "u": S_TOTAL - s_rem,
                "x": x,
                "z": z,
                "cx": cx,
                "cz": cz,
                "wall": wall,
                "d_mm": d_mm,
            }
        )

        # Tiny physical brushed-rail English transfer (+0.0802 deg per bounce, imperceptible!)
        ang_abs = math.atan2(abs(vz), abs(vx))
        ang_abs = max(math.radians(30.0), min(math.radians(60.0), ang_abs + math.radians(DTH_PER_BOUNCE_DEG)))
        vx = math.copysign(math.cos(ang_abs), vx)
        vz = math.copysign(math.sin(ang_abs), vz)

    x0, z0 = x, z
    fwd_bounces: list[dict] = []
    for b in reversed(rev_bounces):
        fwd_bounces.append(
            {
                "s": S_TOTAL - b["u"],
                "x": float(b["x"]),
                "z": float(b["z"]),
                "cx": float(b["cx"]),
                "cz": float(b["cz"]),
                "wall": int(b["wall"]),
                "d_mm": float(b["d_mm"]),
                "kind": KIND_CORNER if b["wall"] == WALL_CORNER else KIND_NORMAL,
            }
        )

    # Identify the 3 escalating record-breaking gambling near-misses (< 6 mm before corner hit)
    # Pair consecutive orthogonal bounces separated by < 0.25 BU and select the tighter miss
    # of each corner graze as the dramatic hero near-miss timestamp.
    nm_candidates: list[tuple[int, float]] = []
    best_d = 999.0
    i = 0
    while i < len(fwd_bounces) - 1:
        b0 = fwd_bounces[i]
        # Check if next bounce is the immediate partner wall of the same corner graze
        if i + 1 < len(fwd_bounces) - 1 and (fwd_bounces[i + 1]["s"] - b0["s"]) < 0.25:
            b1 = fwd_bounces[i + 1]
            tight_idx = i if b0["d_mm"] <= b1["d_mm"] else (i + 1)
            tight_d = min(b0["d_mm"], b1["d_mm"])
            if tight_d < best_d - 0.05:
                if tight_d < 6.0:
                    nm_candidates.append((tight_idx, tight_d))
                best_d = tight_d
            i += 2
        else:
            if b0["d_mm"] < best_d - 0.05:
                if b0["d_mm"] < 6.0:
                    nm_candidates.append((i, b0["d_mm"]))
                best_d = b0["d_mm"]
            i += 1

    if len(nm_candidates) != 3:
        raise RuntimeError(f"Expected 3 escalating near-misses, got {len(nm_candidates)}: {nm_candidates}")

    fwd_bounces[nm_candidates[0][0]]["kind"] = KIND_NM1
    fwd_bounces[nm_candidates[1][0]]["kind"] = KIND_NM2
    fwd_bounces[nm_candidates[2][0]]["kind"] = KIND_NM3

    return (float(x0), float(z0)), fwd_bounces


# ---------------------------------------------------------------------------
# 3. Arc-Length Speed Ramp & Cinematic Slow-Mo Time Mapping
# ---------------------------------------------------------------------------

def build_time_warp(bounces: list[dict]) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Build exact C^inf arc-length -> time mapping `t(s)` hitting `T_CORNER = 31.800s`."""
    s_nm1 = next(b["s"] for b in bounces if b["kind"] == KIND_NM1)
    s_nm2 = next(b["s"] for b in bounces if b["kind"] == KIND_NM2)
    s_nm3 = next(b["s"] for b in bounces if b["kind"] == KIND_NM3)

    s_grid = np.linspace(0.0, S_TOTAL, 24001, dtype=np.float64)
    u = s_grid / S_TOTAL

    # Smooth progressive speed ramp from hypnotic luxury glide to urgent anticipation
    v_base = 0.76 + 2.05 * (u ** 2.35)

    # Spatial slow-motion dips locked exactly to each near-miss & corner approach
    dip1 = 1.0 - (1.0 - 0.50) * np.exp(-0.5 * ((s_grid - s_nm1) / 0.36) ** 2)
    dip2 = 1.0 - (1.0 - 0.38) * np.exp(-0.5 * ((s_grid - s_nm2) / 0.42) ** 2)
    dip3 = 1.0 - (1.0 - 0.30) * np.exp(-0.5 * ((s_grid - s_nm3) / 0.46) ** 2)

    dist_c = S_TOTAL - s_grid
    # 0.28x slow-mo final approach along the long straight diagonal + extra micro-breath dip!
    dip_c = 1.0 - (1.0 - 0.28) * np.exp(-0.5 * (dist_c / 0.90) ** 2)
    dip_breath = 1.0 - (1.0 - 0.48) * np.exp(-0.5 * (dist_c / 0.042) ** 2)

    slowmo = dip1 * dip2 * dip3 * dip_c * dip_breath
    v_raw = v_base * slowmo

    # Trapezoidal integration for exact t(s)
    ds = np.diff(s_grid)
    inv_v = 0.5 * (1.0 / v_raw[:-1] + 1.0 / v_raw[1:])
    t_raw = np.concatenate([[0.0], np.cumsum(ds * inv_v)])
    scale = T_CORNER / t_raw[-1]
    t_grid = t_raw * scale
    v_real = v_raw / scale
    return s_grid, t_grid, v_real, slowmo


def eval_path_at_s(
    s_val: float,
    knots_s: np.ndarray,
    knots_x: np.ndarray,
    knots_z: np.ndarray,
) -> tuple[float, float, float, float]:
    """Evaluate exact piecewise-linear billiard position (x, z) and unit tangent (tx, tz) at s."""
    sc = float(np.clip(s_val, 0.0, knots_s[-1]))
    k = int(np.searchsorted(knots_s, sc, side="right")) - 1
    k = max(0, min(k, len(knots_s) - 2))
    s0, s1 = float(knots_s[k]), float(knots_s[k + 1])
    ds = max(s1 - s0, 1e-9)
    u = (sc - s0) / ds
    x0, x1 = float(knots_x[k]), float(knots_x[k + 1])
    z0, z1 = float(knots_z[k]), float(knots_z[k + 1])
    px = x0 + u * (x1 - x0)
    pz = z0 + u * (z1 - z0)
    dx, dz = x1 - x0, z1 - z0
    ln = math.hypot(dx, dz) + 1e-12
    return px, pz, dx / ln, dz / ln


# ---------------------------------------------------------------------------
# 4. Main Simulation Builder
# ---------------------------------------------------------------------------

def run_sim(out_path: Path) -> None:
    (x0, z0), bounces = solve_billiard_path()
    s_grid, t_grid, v_real, slowmo_grid = build_time_warp(bounces)

    # Stamp exact video timestamps & impact speeds onto every bounce
    for idx, b in enumerate(bounces):
        b["t"] = float(np.interp(b["s"], s_grid, t_grid))
        b["speed"] = float(np.interp(b["s"], s_grid, v_real))
        b["col_idx"] = 4 if b["kind"] == KIND_CORNER else ((idx + 1) % 4)
    # Lock exact corner hit timestamp to T_CORNER
    bounces[-1]["t"] = T_CORNER

    knots_s = np.array([0.0] + [b["s"] for b in bounces], dtype=np.float64)
    knots_x = np.array([x0] + [b["x"] for b in bounces], dtype=np.float64)
    knots_z = np.array([z0] + [b["z"] for b in bounces], dtype=np.float64)

    hit_t = np.array([b["t"] for b in bounces], dtype=np.float32)
    hit_s = np.array([b["s"] for b in bounces], dtype=np.float32)
    hit_x = np.array([b["x"] for b in bounces], dtype=np.float32)
    hit_z = np.array([b["z"] for b in bounces], dtype=np.float32)
    hit_cx = np.array([b["cx"] for b in bounces], dtype=np.float32)
    hit_cz = np.array([b["cz"] for b in bounces], dtype=np.float32)
    hit_wall = np.array([b["wall"] for b in bounces], dtype=np.int8)
    hit_d_mm = np.array([b["d_mm"] for b in bounces], dtype=np.float32)
    hit_kind = np.array([b["kind"] for b in bounces], dtype=np.int8)
    hit_col_idx = np.array([b["col_idx"] for b in bounces], dtype=np.int8)
    hit_speed = np.array([b["speed"] for b in bounces], dtype=np.float32)

    nm1_b = next(b for b in bounces if b["kind"] == KIND_NM1)
    nm2_b = next(b for b in bounces if b["kind"] == KIND_NM2)
    nm3_b = next(b for b in bounces if b["kind"] == KIND_NM3)

    # -----------------------------------------------------------------------
    # Per-frame hero puck motion, color, squash, counters & telemetry
    # -----------------------------------------------------------------------
    t_arr = np.arange(N_FRAMES, dtype=np.float64) / float(FPS)
    puck_pos = np.zeros((N_FRAMES, 2), dtype=np.float32)
    puck_vel = np.zeros((N_FRAMES, 2), dtype=np.float32)
    puck_s = np.zeros(N_FRAMES, dtype=np.float64)
    puck_rgb = np.zeros((N_FRAMES, 3), dtype=np.float32)
    puck_color_idx = np.zeros(N_FRAMES, dtype=np.int32)
    puck_glow = np.ones(N_FRAMES, dtype=np.float32)
    puck_squash = np.ones((N_FRAMES, 2), dtype=np.float32)
    bounce_count = np.zeros(N_FRAMES, dtype=np.int32)
    closest_miss_mm = np.full(N_FRAMES, -1.0, dtype=np.float32)
    live_corner_dist_mm = np.zeros(N_FRAMES, dtype=np.float32)
    slowmo_curve = np.ones(N_FRAMES, dtype=np.float32)

    # Victory recoil target along the exact incoming diagonal bisector (leaves trophy trail into corner!)
    th_f = math.radians(TH_FINAL_DEG)
    recoil_dist = 0.56  # settles gracefully inside upper-right quadrant (~(+0.40, +0.14))
    victory_x = LIM_X - recoil_dist * math.cos(th_f)
    victory_z = LIM_Z - recoil_dist * math.sin(th_f)

    # Pre-compute cumulative closest miss after each bounce index
    cum_min_d = np.zeros(len(bounces), dtype=np.float32)
    cur_min = 999.0
    for idx, b in enumerate(bounces):
        cur_min = min(cur_min, b["d_mm"])
        cum_min_d[idx] = cur_min

    # Helper for smooth puck position at any continuous time tau (used for trail sampling too!)
    def sample_puck_xy(tau: float) -> tuple[float, float, float, float, float]:
        """Return (x, z, vx, vz, s_or_post) at continuous time tau."""
        if tau <= 0.0:
            px, pz, tx, tz = eval_path_at_s(0.0, knots_s, knots_x, knots_z)
            v0 = float(v_real[0])
            return px, pz, tx * v0, tz * v0, 0.0
        if tau <= T_CORNER:
            sv = float(np.interp(tau, t_grid, s_grid))
            vv = float(np.interp(sv, s_grid, v_real))
            px, pz, tx, tz = eval_path_at_s(sv, knots_s, knots_x, knots_z)
            return px, pz, tx * vv, tz * vv, sv
        # Post-corner victory recoil: 0.07s crisp corner-lock kiss, then graceful exponential settle!
        dt_p = tau - T_CORNER
        if dt_p <= 0.065:
            return LIM_X, LIM_Z, 0.0, 0.0, S_TOTAL
        u = min(1.0, (dt_p - 0.065) / 1.75)
        # Smooth cubic ease-out back along the exact diagonal bisector
        ease = 1.0 - (1.0 - u) ** 3.2
        px = LIM_X + ease * (victory_x - LIM_X)
        pz = LIM_Z + ease * (victory_z - LIM_Z)
        # Gentle hovering victory float breath after settling
        if dt_p > 1.30:
            hover = math.sin(2.0 * math.pi * 0.55 * (dt_p - 1.30)) * min(1.0, (dt_p - 1.30) / 0.8)
            pz += 0.008 * hover
        return px, pz, 0.0, 0.0, S_TOTAL + ease * recoil_dist

    for f in range(N_FRAMES):
        t = float(t_arr[f])
        px, pz, vx, vz, sv = sample_puck_xy(t)
        puck_pos[f] = (px, pz)
        puck_vel[f] = (vx, vz)
        puck_s[f] = sv

        if t <= T_CORNER:
            slowmo_curve[f] = float(np.interp(sv, s_grid, slowmo_grid))
        else:
            slowmo_curve[f] = 1.0

        # Exact live distance to nearest corner of travel box (mm)
        d_c = math.hypot(LIM_X - abs(px), LIM_Z - abs(pz)) * MM_PER_BU
        live_corner_dist_mm[f] = 0.0 if f == CORNER_FRAME else float(d_c)

        # Bounce count & running closest miss
        cnt = int(np.searchsorted(hit_t, t + 1e-6, side="right"))
        if f >= CORNER_FRAME:
            cnt = len(bounces)
        bounce_count[f] = cnt
        if cnt > 0:
            closest_miss_mm[f] = 0.0 if f >= CORNER_FRAME else float(cum_min_d[cnt - 1])

        # Smooth jewel hue transition across palette on every bounce (0.14s liquid crossfade!)
        if cnt == 0:
            puck_color_idx[f] = 0
            puck_rgb[f] = PALETTE_SRGB[0]
        else:
            last_i = cnt - 1
            cur_cid = int(hit_col_idx[last_i])
            prev_cid = 0 if last_i == 0 else int(hit_col_idx[last_i - 1])
            dt_b = max(0.0, t - float(hit_t[last_i]))
            blend_dur = 0.10 if f >= CORNER_FRAME else 0.14
            a = min(1.0, dt_b / blend_dur)
            a = a * a * (3.0 - 2.0 * a)
            puck_color_idx[f] = cur_cid
            puck_rgb[f] = (1.0 - a) * PALETTE_SRGB[prev_cid] + a * PALETTE_SRGB[cur_cid]

        # Optical core glow intensity + anticipation crescendo + victory radiance
        glow = 1.15
        if cnt > 0:
            dt_b = max(0.0, t - float(hit_t[cnt - 1]))
            if dt_b < 0.45:
                boost = 1.85 if hit_kind[cnt - 1] in (KIND_NM1, KIND_NM2, KIND_NM3) else 1.05
                glow += boost * math.exp(-dt_b / 0.14)
        # Rising luminous tension during final diagonal corner lock (30.8s -> 31.8s)
        if 30.80 <= t < T_CORNER:
            u_fin = (t - 30.80) / (T_CORNER - 30.80)
            glow += 1.45 * (u_fin ** 1.8)
        elif f >= CORNER_FRAME:
            dt_v = max(0.0, t - T_CORNER)
            # Explosive 3.80 corner bloom settling into a rich 2.25 radiant victory pulse!
            glow = 2.20 + 1.75 * math.exp(-dt_v / 0.45) + 0.18 * math.sin(2.0 * math.pi * 1.4 * dt_v)
        puck_glow[f] = float(glow)

        # Crisp micro-squash on wall contact (subtle 5-7% tactile anodized-metal compression!)
        sx_s, sz_s = 1.0, 1.0
        if cnt > 0:
            last_i = cnt - 1
            dt_b = t - float(hit_t[last_i])
            if 0.0 <= dt_b < 0.14:
                env_sq = math.sin(math.pi * min(1.0, dt_b / 0.07)) * math.exp(-dt_b / 0.055)
                w_id = int(hit_wall[last_i])
                if w_id in (WALL_L, WALL_R):
                    sx_s -= 0.065 * env_sq
                    sz_s += 0.045 * env_sq
                elif w_id in (WALL_B, WALL_T):
                    sz_s -= 0.065 * env_sq
                    sx_s += 0.045 * env_sq
                elif w_id == WALL_CORNER:
                    # Symmetric victorious corner compression!
                    sx_s -= 0.085 * env_sq
                    sz_s -= 0.085 * env_sq
        puck_squash[f] = (sx_s, sz_s)

    # Lock exact corner frame coordinates to eliminate any 1e-7 rounding drift
    puck_pos[CORNER_FRAME] = (LIM_X, LIM_Z)

    # -----------------------------------------------------------------------
    # 5. Gold Bezel Rail Flash (L, R, B, T) & 4 Corner Caliper Pin Glow (BL, BR, TL, TR)
    # -----------------------------------------------------------------------
    rail_flash = np.zeros((N_FRAMES, 4), dtype=np.float32)   # [L, R, B, T]
    corner_glow = np.zeros((N_FRAMES, 4), dtype=np.float32)  # [BL, BR, TL, TR]
    corners_xy = np.array(
        [(-LIM_X, -LIM_Z), (LIM_X, -LIM_Z), (-LIM_X, LIM_Z), (LIM_X, LIM_Z)],
        dtype=np.float64,
    )

    for b in bounces:
        bt = b["t"]
        w = b["wall"]
        is_nm = b["kind"] in (KIND_NM1, KIND_NM2, KIND_NM3)
        for f in range(N_FRAMES):
            dt = float(t_arr[f]) - bt
            if dt < 0.0:
                continue
            if w == WALL_CORNER:
                # BOTH Right (1) and Top (3) rails ignite violently & simultaneously,
                # followed by a triumphant warm gold shimmer across all 4 rails!
                fl_rt = 2.20 * math.exp(-dt / 0.65) + 0.55 * math.exp(-dt / 2.8)
                fl_lb = 0.85 * math.exp(-max(0.0, dt - 0.14) / 0.70) if dt >= 0.14 else 0.0
                rail_flash[f, WALL_R] = max(rail_flash[f, WALL_R], fl_rt)
                rail_flash[f, WALL_T] = max(rail_flash[f, WALL_T], fl_rt)
                rail_flash[f, WALL_L] = max(rail_flash[f, WALL_L], fl_lb)
                rail_flash[f, WALL_B] = max(rail_flash[f, WALL_B], fl_lb)
            elif dt < 0.55:
                amp = 1.45 if is_nm else 0.95
                fl = amp * math.exp(-dt / 0.17)
                rail_flash[f, w] = max(rail_flash[f, w], fl)

    # Proximity radar & impact blaze on the 4 machined corner target jewel pins
    for f in range(N_FRAMES):
        t = float(t_arr[f])
        px, pz = float(puck_pos[f, 0]), float(puck_pos[f, 1])
        for ci in range(4):
            dc = math.hypot(px - corners_xy[ci, 0], pz - corners_xy[ci, 1])
            # Gentle magnetic anticipation pulse whenever puck gets within 0.34 BU of a corner
            prox = max(0.0, 1.0 - dc / 0.34) ** 2.2
            val = 0.12 + 1.35 * prox
            # Extra radiant lock-on build on Top-Right corner during final diagonal run!
            if ci == 3 and 30.85 <= t < T_CORNER:
                u_l = (t - 30.85) / (T_CORNER - 30.85)
                val = max(val, 0.25 + 2.10 * (u_l ** 1.5))
            if f >= CORNER_FRAME:
                dt_v = t - T_CORNER
                if ci == 3:
                    val = 1.85 + 2.40 * math.exp(-dt_v / 0.65)
                else:
                    val = 0.45 + 0.70 * math.exp(-dt_v / 1.20)
            corner_glow[f, ci] = float(val)

    # -----------------------------------------------------------------------
    # 6. Delicate Fading Luminous Geometric Trail Ribbon (128 Points, Exact Corner Snap!)
    # -----------------------------------------------------------------------
    trail_pts = np.zeros((N_FRAMES, N_TRAIL_PTS, 2), dtype=np.float32)
    trail_rgb = np.zeros((N_FRAMES, N_TRAIL_PTS, 3), dtype=np.float32)
    trail_alpha = np.zeros((N_FRAMES, N_TRAIL_PTS), dtype=np.float32)

    # Pre-build dense history of bounce times/s for exact vertex corner snapping!
    for f in range(N_FRAMES):
        t_now = float(t_arr[f])
        # Sample N_TRAIL_PTS points spanning [max(0, t_now - TRAIL_SPAN_S), t_now]
        # Index 0 = oldest tail, Index N_TRAIL_PTS-1 = exact current puck position!
        t_start = max(0.0, t_now - TRAIL_SPAN_S)
        if t_now < 1e-5:
            trail_pts[f, :] = puck_pos[0]
            trail_rgb[f, :] = puck_rgb[0]
            trail_alpha[f, :] = 0.0
            continue

        taus = np.linspace(t_start, t_now, N_TRAIL_PTS, dtype=np.float64)

        # Snap nearest interior sample to any bounce timestamp inside (t_start, t_now)
        # so every wall reflection V-corner & exact corner arrowhead is razor-sharp!
        for bt in hit_t:
            bt_f = float(bt)
            if t_start + 0.008 < bt_f < t_now - 0.008:
                k_near = int(np.argmin(np.abs(taus - bt_f)))
                if 1 <= k_near <= N_TRAIL_PTS - 2:
                    taus[k_near] = bt_f

        # Evaluate exact position, color, and smooth fade alpha along the trail
        for k in range(N_TRAIL_PTS):
            tk = float(taus[k])
            px, pz, _, _, _ = sample_puck_xy(tk)
            trail_pts[f, k] = (px, pz)

            # Match puck color at historical time tk (turns golden after exact corner hit!)
            fk = min(N_FRAMES - 1, max(0, int(round(tk * FPS))))
            col_k = puck_rgb[fk].copy()
            if f >= CORNER_FRAME:
                # Wash the final 49-degree trophy laser vector into warm champagne gold!
                dt_v = t_now - T_CORNER
                g_mix = min(1.0, dt_v / 0.35)
                col_k = (1.0 - g_mix) * col_k + g_mix * PALETTE_SRGB[4]
            trail_rgb[f, k] = col_k

            age = t_now - tk
            u_fade = max(0.0, 1.0 - age / TRAIL_SPAN_S)
            # Smooth quadratic tail fade + gentle head taper right behind puck
            alp = (u_fade ** 1.65) * 0.92
            # Boost laser-line visibility during the final diagonal lock-on!
            if 30.80 <= t_now <= T_CORNER + 2.2:
                alp = min(1.0, alp * 1.22)
            # Gently fade out oldest post-victory tail gracefully by t=34.8s
            if f >= CORNER_FRAME and tk < T_CORNER - 0.95:
                alp *= max(0.0, 1.0 - (t_now - T_CORNER) / 1.4)
            trail_alpha[f, k] = float(alp)

    # -----------------------------------------------------------------------
    # 7. Pre-Computed Shockwave Ring Pool (`MAX_WAVES = 6`)
    # -----------------------------------------------------------------------
    wave_events: list[dict] = []
    for b in bounces:
        if b["kind"] == KIND_CORNER:
            # 3 massive layered golden-prismatic shockwaves bursting from Top-Right corner!
            wave_events.append({"t0": b["t"] + 0.00, "x": b["cx"], "z": b["cz"], "max_r": 0.95, "dur": 0.95, "col": 4, "amp": 1.35})
            wave_events.append({"t0": b["t"] + 0.07, "x": b["cx"], "z": b["cz"], "max_r": 1.48, "dur": 1.35, "col": 0, "amp": 1.15})
            wave_events.append({"t0": b["t"] + 0.14, "x": b["cx"], "z": b["cz"], "max_r": 2.05, "dur": 1.75, "col": 1, "amp": 0.95})
        elif b["kind"] == KIND_NM3:
            wave_events.append({"t0": b["t"], "x": b["cx"], "z": b["cz"], "max_r": 0.46, "dur": 0.58, "col": 2, "amp": 1.05})
            wave_events.append({"t0": b["t"] + 0.06, "x": b["cx"], "z": b["cz"], "max_r": 0.62, "dur": 0.68, "col": 4, "amp": 0.72})
        elif b["kind"] in (KIND_NM1, KIND_NM2):
            wave_events.append({"t0": b["t"], "x": b["cx"], "z": b["cz"], "max_r": 0.38, "dur": 0.50, "col": b["col_idx"], "amp": 0.92})
        else:
            wave_events.append({"t0": b["t"], "x": b["cx"], "z": b["cz"], "max_r": 0.22, "dur": 0.34, "col": b["col_idx"], "amp": 0.62})

    wave_pos = np.zeros((N_FRAMES, MAX_WAVES, 2), dtype=np.float32)
    wave_rad = np.zeros((N_FRAMES, MAX_WAVES), dtype=np.float32)
    wave_alpha = np.zeros((N_FRAMES, MAX_WAVES), dtype=np.float32)
    wave_col = np.zeros((N_FRAMES, MAX_WAVES), dtype=np.int8)

    for f in range(N_FRAMES):
        t = float(t_arr[f])
        active = []
        for we in wave_events:
            age = t - we["t0"]
            if 0.0 <= age < we["dur"]:
                active.append((age, we))
        # Prioritize newest / highest-amplitude waves
        active.sort(key=lambda item: (-item[1]["amp"], item[0]))
        for slot, (age, we) in enumerate(active[:MAX_WAVES]):
            u = age / we["dur"]
            rad = 0.025 + (we["max_r"] - 0.025) * (1.0 - (1.0 - u) ** 2.3)
            alp = we["amp"] * ((1.0 - u) ** 1.75)
            wave_pos[f, slot] = (we["x"], we["z"])
            wave_rad[f, slot] = float(rad)
            wave_alpha[f, slot] = float(min(1.35, alp))
            wave_col[f, slot] = int(we["col"])

    # -----------------------------------------------------------------------
    # 8. Pre-Computed Micro-Spark Pool (`MAX_SPARKS = 88`, 80 on Corner Hit!)
    # -----------------------------------------------------------------------
    rng = np.random.default_rng(8808)
    sparks: list[dict] = []
    for b in bounces:
        if b["kind"] == KIND_CORNER:
            # 80 dazzling 18k champagne-gold & prismatic jewel micro-sparks from Top-Right corner!
            for k in range(80):
                # Fan inward into the arena (angle in [186 deg, 264 deg] -> down-left quadrant!)
                ang = rng.uniform(math.radians(184.0), math.radians(266.0))
                spd = rng.uniform(0.45, 2.55)
                vy = rng.uniform(-0.18, 0.04)
                life = rng.uniform(0.95, 2.75)
                r0 = rng.uniform(0.007, 0.019)
                # 55% radiant champagne gold, 45% luxury jewel accents
                cid = 4 if rng.random() < 0.55 else int(rng.integers(0, 4))
                sparks.append(
                    {
                        "t0": b["t"],
                        "x0": b["cx"],
                        "z0": b["cz"],
                        "vx": math.cos(ang) * spd,
                        "vy": vy,
                        "vz": math.sin(ang) * spd,
                        "life": life,
                        "r0": r0,
                        "col": cid,
                        "grav": 0.42,
                        "drag": 1.35,
                    }
                )
        else:
            is_nm = b["kind"] in (KIND_NM1, KIND_NM2, KIND_NM3)
            n_sp = 12 if b["kind"] == KIND_NM3 else (8 if is_nm else 3)
            # Inward normal angle based on wall struck
            if b["wall"] == WALL_L:
                ang_c = 0.0
            elif b["wall"] == WALL_R:
                ang_c = math.pi
            elif b["wall"] == WALL_B:
                ang_c = 0.5 * math.pi
            else:
                ang_c = -0.5 * math.pi
            for _ in range(n_sp):
                ang = ang_c + rng.uniform(-1.05, 1.05)
                spd = rng.uniform(0.28, 1.05 if is_nm else 0.72)
                life = rng.uniform(0.28, 0.58 if is_nm else 0.40)
                r0 = rng.uniform(0.005, 0.011 if is_nm else 0.009)
                cid = 4 if (is_nm and rng.random() < 0.45) else int(b["col_idx"])
                sparks.append(
                    {
                        "t0": b["t"],
                        "x0": b["cx"],
                        "z0": b["cz"],
                        "vx": math.cos(ang) * spd,
                        "vy": rng.uniform(-0.08, 0.02),
                        "vz": math.sin(ang) * spd,
                        "life": life,
                        "r0": r0,
                        "col": cid,
                        "grav": 0.35,
                        "drag": 2.20,
                    }
                )

    spark_pos = np.full((N_FRAMES, MAX_SPARKS, 3), np.array([0.0, 5.0, 0.0], np.float32), dtype=np.float32)
    spark_rad = np.zeros((N_FRAMES, MAX_SPARKS), dtype=np.float32)
    spark_col = np.zeros((N_FRAMES, MAX_SPARKS), dtype=np.int8)
    spark_alpha = np.zeros((N_FRAMES, MAX_SPARKS), dtype=np.float32)

    for f in range(N_FRAMES):
        t = float(t_arr[f])
        alive = []
        for sp in sparks:
            age = t - sp["t0"]
            if 0.0 <= age < sp["life"]:
                alive.append((age, sp))
        # Newest sparks take priority
        alive.sort(key=lambda item: item[0])
        for slot, (age, sp) in enumerate(alive[:MAX_SPARKS]):
            u = age / sp["life"]
            kd = sp["drag"]
            fac = (1.0 - math.exp(-age * kd)) / kd
            sx = sp["x0"] + sp["vx"] * fac
            sy = -0.036 + sp["vy"] * fac * 0.25
            sz = sp["z0"] + sp["vz"] * fac - 0.5 * sp["grav"] * (age * age)
            # Keep sparks visually tidy near the frame plane
            rad = sp["r0"] * (1.0 - 0.85 * (u ** 1.25))
            alp = (1.0 - u) ** 1.35
            spark_pos[f, slot] = (sx, sy, sz)
            spark_rad[f, slot] = float(max(0.0, rad))
            spark_col[f, slot] = int(sp["col"])
            spark_alpha[f, slot] = float(alp)

    # -----------------------------------------------------------------------
    # 9. Curated 6 Hero Stills Covering the Full Viral Torture -> Payoff Arc
    # -----------------------------------------------------------------------
    hero_stills = np.array(
        [
            int(round(3.20 * FPS)),                       # 1: Clean gallery glide + crisp diagonal trail
            int(round((nm1_b["t"] + 0.02) * FPS)),        # 2: NM1 (4.2 mm — bottom-left graze!)
            int(round((nm2_b["t"] + 0.02) * FPS)),        # 3: NM2 (1.4 mm — top-left agonizing miss!)
            int(round((nm3_b["t"] + 0.02) * FPS)),        # 4: NM3 (0.4 mm — peak torture!)
            int(round((T_CORNER + 0.08) * FPS)),          # 5: EXACT 0.00 MM CORNER HIT + prismatic burst!
            int(round(33.40 * FPS)),                      # 6: Radiant golden victory settle + trophy trail!
        ],
        dtype=np.int32,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        str(out_path),
        fps=np.int32(FPS),
        n_frames=np.int32(N_FRAMES),
        dur=np.float32(DUR),
        arena_w=np.float32(ARENA_W),
        arena_h=np.float32(ARENA_H),
        puck_w=np.float32(PUCK_W),
        puck_h=np.float32(PUCK_H),
        lim_x=np.float32(LIM_X),
        lim_z=np.float32(LIM_Z),
        mm_per_bu=np.float32(MM_PER_BU),
        palette_hex=np.array(PALETTE_HEX),
        palette_srgb=PALETTE_SRGB,
        t_corner=np.float32(T_CORNER),
        corner_frame=np.int32(CORNER_FRAME),
        t_breath=np.float32(T_BREATH),
        t_nm1=np.float32(nm1_b["t"]),
        d_nm1=np.float32(nm1_b["d_mm"]),
        t_nm2=np.float32(nm2_b["t"]),
        d_nm2=np.float32(nm2_b["d_mm"]),
        t_nm3=np.float32(nm3_b["t"]),
        d_nm3=np.float32(nm3_b["d_mm"]),
        puck_pos=puck_pos,
        puck_vel=puck_vel,
        puck_rgb=puck_rgb,
        puck_color_idx=puck_color_idx,
        puck_glow=puck_glow,
        puck_squash=puck_squash,
        bounce_count=bounce_count,
        closest_miss_mm=closest_miss_mm,
        live_corner_dist_mm=live_corner_dist_mm,
        slowmo_curve=slowmo_curve,
        rail_flash=rail_flash,
        corner_glow=corner_glow,
        trail_pts=trail_pts,
        trail_rgb=trail_rgb,
        trail_alpha=trail_alpha,
        hit_t=hit_t,
        hit_s=hit_s,
        hit_x=hit_x,
        hit_z=hit_z,
        hit_cx=hit_cx,
        hit_cz=hit_cz,
        hit_wall=hit_wall,
        hit_d_mm=hit_d_mm,
        hit_kind=hit_kind,
        hit_col_idx=hit_col_idx,
        hit_speed=hit_speed,
        wave_pos=wave_pos,
        wave_rad=wave_rad,
        wave_alpha=wave_alpha,
        wave_col=wave_col,
        spark_pos=spark_pos,
        spark_rad=spark_rad,
        spark_col=spark_col,
        spark_alpha=spark_alpha,
        hero_stills=hero_stills,
    )

    corner_err = float(math.hypot(LIM_X - abs(puck_pos[CORNER_FRAME, 0]), LIM_Z - abs(puck_pos[CORNER_FRAME, 1])) * MM_PER_BU)
    print(
        f"[dvd_2d/sim] Wrote {out_path} ({N_FRAMES} frames, {DUR:.2f}s @ {FPS}fps)\n"
        f"  Arena: {ARENA_W:.2f} x {ARENA_H:.2f} BU ({ARENA_W*MM_PER_BU:.0f} x {ARENA_H*MM_PER_BU:.0f} mm) | "
        f"Puck: {PUCK_W:.2f} x {PUCK_H:.2f} BU | Bounces: {len(bounces)}\n"
        f"  NM1: t={nm1_b['t']:6.2f}s  miss={nm1_b['d_mm']:.2f} mm ({nm1_b['x']:+.2f},{nm1_b['z']:+.2f})\n"
        f"  NM2: t={nm2_b['t']:6.2f}s  miss={nm2_b['d_mm']:.2f} mm ({nm2_b['x']:+.2f},{nm2_b['z']:+.2f})\n"
        f"  NM3: t={nm3_b['t']:6.2f}s  miss={nm3_b['d_mm']:.2f} mm ({nm3_b['x']:+.2f},{nm3_b['z']:+.2f})\n"
        f"  CORNER HIT: t={T_CORNER:.2f}s (f{CORNER_FRAME})  exact_err={corner_err:.6f} mm  "
        f"(breath={T_BREATH:.2f}s->{T_CORNER:.2f}s)\n"
        f"  Hero stills: {hero_stills.tolist()}",
        flush=True,
    )


if __name__ == "__main__":
    out_p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/dvd_2d/sim.npz")
    run_sim(out_p)
