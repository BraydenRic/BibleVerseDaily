"""Physics simulation for `double_2d` ("Every bounce, it doubles").

Elevated-2.5D Studio Kit (`obsidian_gold` theme, 35.00s @ 60fps = 2,100 frames).

    ~/rifeenv/bin/python sim.py [out.npz] [seed]

Defaults:
    out.npz -> /home/lm1/88lab/double_2d/sim.npz
    seed    -> 8808

Viral Pacing Architecture:
  - 0–5s   : Slow hypnotic solo & pair bounces -> 1 -> 2 -> 4 (instant rule lock).
  - 5–16s  : Escalating cascade 4 -> 8 -> 16 -> 32 with genuine elastic ball-to-ball
             collisions + subtle warm generation color progression.
  - 16–28s : Chaotic harmonic swarm 32 -> 64 -> 128 rattling dynamically around the
             obsidian-gold ring, building intense visual & acoustic pressure.
  - 28–32s : CRITICAL OVERFLOW — 128 marbles swell & hammer the walls; ring trembles,
             16 fracture seams glow molten gold -> 150ms micro-breath -> SHATTER at ~30.15s
             into 16 chamfered obsidian-gold shards as all 128 marbles explode radially!
  - 32–35s : Clean resonant release & graceful drifting settle (`OVERFLOW — 128`).

Guarantees:
  - Zero NaN / Inf anywhere.
  - Strict containment before shatter: `r_i + dist <= R_arena - 0.005` on EVERY active ball.
  - Pre-allocated arrays `(n_frames, 128, 2)` positions + `(n_frames, 128)` radii
    (inactive balls have `radius = 0.0`).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# Constants & Studio Arena Geometry
# ---------------------------------------------------------------------------
FPS = 60
DUR = 35.0
N_FRAMES = int(round(DUR * FPS))  # 2100 frames
SUB = 16
DT = 1.0 / (FPS * SUB)

MAX_BALLS = 128
R_ARENA = 1.00
RING_THICKNESS = 0.06
R_IN = R_ARENA
R_OUT = R_ARENA + RING_THICKNESS  # 1.06
SAFETY_MARGIN = 0.006  # strictly tighter than 0.005 requirement!
N_SHARDS = 16

G_NORMAL = 3.65

# Curated obsidian_gold 8-generation color warmth gradient (gen 0 -> gen 7):
# Champagne 18k gold -> Burnished gold -> Honey amber -> Sunset amber -> Coral-amber -> Pearl-ivory gold
GEN_PALETTE_HEX = (
    "#F6D582",  # gen 0 (1)   : champagne 18k gold
    "#F5C260",  # gen 1 (2)   : burnished gold
    "#F7AF46",  # gen 2 (4)   : warm honey amber
    "#F99A40",  # gen 3 (8)   : glowing sunset amber
    "#FA874B",  # gen 4 (16)  : molten apricot-gold
    "#FC8866",  # gen 5 (32)  : warm coral-gold
    "#FCC08C",  # gen 6 (64)  : champagne rose-ivory
    "#FFE5BC",  # gen 7 (128) : radiant pearl-ivory gold
)

# Hit event kind constants (shared with audio.py)
HIT_WALL = 0       # non-splitting ring bounce
HIT_SPLIT = 1      # ring bounce that splits 1 ball -> 2 balls
HIT_MILESTONE = 2  # split that completes a power-of-2 doubling milestone (2,4,8,16,32,64,128)
HIT_BALL = 3       # crisp elastic ball-to-ball clack (accent logged)
HIT_SHATTER = 4    # critical overflow ring shatter

# Generation wave schedule:
# (wave_idx, target_count, t_open, t_deadline, min_global_dt, ball_cd, v_min)
# Tuned so exact doubling milestones hit:
#   2 (~0.9s), 4 (~4.1s), 8 (~7.8s), 16 (~11.6s), 32 (~15.5s), 64 (~21.1s), 128 (~27.5s)
WAVE_SCHEDULE = (
    (0,   2,  0.00,  2.00, 0.30, 0.50, 0.45),
    (1,   4,  2.55,  4.85, 0.80, 1.25, 0.45),
    (2,   8,  5.70,  8.50, 0.45, 0.92, 0.40),
    (3,  16,  9.30, 12.25, 0.25, 0.70, 0.35),
    (4,  32, 13.05, 16.05, 0.130, 0.52, 0.32),
    (5,  64, 17.25, 21.75, 0.092, 0.36, 0.28),
    (6, 128, 22.85, 28.00, 0.060, 0.23, 0.25),
)


def target_radius_for_count(n_active: int, overflow_u: float = 0.0) -> float:
    """Smooth generation-scaled marble radius keeping 1..128 balls crisp & comfortably packed."""
    # log2(n): 0 -> 0.126, 7 -> 0.0655 (at 128: area fill = 54.9%, swells to 64.5% during overflow!)
    g = math.log2(max(1, n_active))
    r_base = 0.126 * ((0.0655 / 0.126) ** (g / 7.0))
    if overflow_u > 0.0:
        # Smooth thermal pressure swell right before shatter (0.0655 -> 0.0710)
        r_base *= 1.0 + 0.084 * (overflow_u ** 1.3)
    return float(r_base)


def build_shard_angles(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Generate 16 seamless contiguous chamfered arc shards around 0..360°."""
    base_splits = np.linspace(0.0, 360.0, N_SHARDS, endpoint=False)
    jitter = rng.uniform(-2.6, 2.6, size=N_SHARDS)
    jitter[0] = 0.0
    splits = np.sort((base_splits + jitter) % 360.0)
    a0 = splits.copy()
    a1 = np.empty(N_SHARDS, dtype=np.float64)
    a1[:-1] = splits[1:]
    a1[-1] = splits[0] + 360.0

    # Local centroid of each arc in XZ plane (matches scene.py shard mesh centering 1:1!)
    r_mid = 0.5 * (R_IN + R_OUT)
    centroids = np.zeros((N_SHARDS, 2), dtype=np.float64)
    for k in range(N_SHARDS):
        mid = math.radians(0.5 * (a0[k] + a1[k]))
        centroids[k, 0] = r_mid * math.cos(mid)
        centroids[k, 1] = r_mid * math.sin(mid)
    return a0, a1, splits, centroids


def simulate(seed: int = 8808) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)

    # Active simulation state (pre-allocated up to 128 balls)
    x = np.zeros((MAX_BALLS, 2), dtype=np.float64)
    v = np.zeros((MAX_BALLS, 2), dtype=np.float64)
    r = np.zeros(MAX_BALLS, dtype=np.float64)
    rt = np.zeros(MAX_BALLS, dtype=np.float64)
    gen = np.zeros(MAX_BALLS, dtype=np.int32)
    last_split = np.full(MAX_BALLS, -10.0, dtype=np.float64)
    flash = np.zeros(MAX_BALLS, dtype=np.float64)

    # Initial solo luminous gold ceramic marble (high, slightly off-center for organic arc!)
    n = 1
    x[0] = (-0.18, 0.56)
    v[0] = (0.42, 0.0)
    r[0] = target_radius_for_count(1)
    rt[0] = r[0]
    gen[0] = 0
    flash[0] = 0.25

    # Pre-allocated per-frame outputs
    ball_pos = np.zeros((N_FRAMES, MAX_BALLS, 2), dtype=np.float32)
    ball_rad = np.zeros((N_FRAMES, MAX_BALLS), dtype=np.float32)
    ball_gen = np.zeros((N_FRAMES, MAX_BALLS), dtype=np.int8)
    ball_flash = np.zeros((N_FRAMES, MAX_BALLS), dtype=np.float32)
    ball_count = np.zeros(N_FRAMES, dtype=np.int32)

    ring_jitter = np.zeros((N_FRAMES, 2), dtype=np.float32)
    ring_stress = np.zeros(N_FRAMES, dtype=np.float32)
    ring_flash = np.zeros(N_FRAMES, dtype=np.float32)
    ring_rot = np.zeros(N_FRAMES, dtype=np.float32)

    # Shard state (16 shards, initialized at shatter_frame)
    shard_a0, shard_a1, shard_splits, shard_centroids = build_shard_angles(rng)
    shard_pos = np.zeros((N_FRAMES, N_SHARDS, 3), dtype=np.float32)
    shard_rot = np.zeros((N_FRAMES, N_SHARDS, 3), dtype=np.float32)
    shard_ember = np.zeros(N_FRAMES, dtype=np.float32)

    sh_p = np.zeros((N_SHARDS, 3), dtype=np.float64)
    sh_v = np.zeros((N_SHARDS, 3), dtype=np.float64)
    sh_r = np.zeros((N_SHARDS, 3), dtype=np.float64)
    sh_w = np.zeros((N_SHARDS, 3), dtype=np.float64)

    # Event logs (for audio.py & scene.py shockwave/spark pools)
    hit_t: list[float] = []
    hit_x: list[float] = []
    hit_z: list[float] = []
    hit_vn: list[float] = []
    hit_gen: list[int] = []
    hit_count: list[int] = []
    hit_kind: list[int] = []

    wave_t: list[float] = []
    wave_x: list[float] = []
    wave_z: list[float] = []
    wave_r0: list[float] = []
    wave_r1: list[float] = []
    wave_dur: list[float] = []
    wave_kind: list[int] = []

    sp_t: list[float] = []
    sp_x: list[float] = []
    sp_z: list[float] = []
    sp_vx: list[float] = []
    sp_vz: list[float] = []
    sp_r: list[float] = []
    sp_life: list[float] = []
    sp_kind: list[int] = []

    milestone_counts = np.array([1, 2, 4, 8, 16, 32, 64, 128], dtype=np.int32)
    milestone_t = np.full(8, -1.0, dtype=np.float64)
    milestone_frames = np.full(8, -1, dtype=np.int32)
    milestone_t[0] = 0.0
    milestone_frames[0] = 0

    def emit_sparks(
        t_now: float,
        px: float,
        pz: float,
        nx_in: float,
        nz_in: float,
        count: int,
        speed_lo: float,
        speed_hi: float,
        r_lo: float,
        r_hi: float,
        life_lo: float,
        life_hi: float,
        kind_weights: tuple[float, float, float] = (0.65, 0.25, 0.10),
        omni: bool = False,
    ) -> None:
        base_a = math.atan2(nz_in, nx_in)
        for _ in range(count):
            ang = rng.uniform(0.0, 2.0 * math.pi) if omni else (base_a + rng.uniform(-1.15, 1.15))
            spd = rng.uniform(speed_lo, speed_hi)
            sp_t.append(t_now)
            sp_x.append(px)
            sp_z.append(pz)
            sp_vx.append(spd * math.cos(ang))
            sp_vz.append(spd * math.sin(ang))
            sp_r.append(rng.uniform(r_lo, r_hi))
            sp_life.append(rng.uniform(life_lo, life_hi))
            u_k = rng.random()
            if u_k < kind_weights[0]:
                sp_kind.append(0)
            elif u_k < kind_weights[0] + kind_weights[1]:
                sp_kind.append(1)
            else:
                sp_kind.append(2)

    def emit_wave(t_now: float, px: float, pz: float, r0: float, r1: float, wdur: float, wkind: int) -> None:
        wave_t.append(t_now)
        wave_x.append(px)
        wave_z.append(pz)
        wave_r0.append(r0)
        wave_r1.append(r1)
        wave_dur.append(wdur)
        wave_kind.append(wkind)

    # Wave tracking state
    wave_idx = 0
    last_global_split = -10.0
    last_ball_hit_log = -10.0
    last_wall_hit_log = -10.0
    ring_flash_val = 0.0

    t_128 = -1.0
    t_shatter = 30.15  # updated cleanly once 128 is hit (clamped to ~29.8..30.6s)
    t_breath = t_shatter - 0.15
    shattered = False
    shatter_frame = int(round(t_shatter * FPS))

    # Pre-allocated scratch for fast pairwise collisions
    t = 0.0
    RING_Y_CENTER = 0.076  # matches scene.py Y-layering
    STAGE_Y = 0.165

    for fr in range(N_FRAMES):
        # Record exact frame snapshot BEFORE advancing substeps (frame 0 = t=0.00s)
        ball_pos[fr, :n] = x[:n].astype(np.float32)
        ball_rad[fr, :n] = r[:n].astype(np.float32)
        ball_gen[fr, :n] = gen[:n].astype(np.int8)
        ball_flash[fr, :n] = np.clip(flash[:n], 0.0, 1.0).astype(np.float32)
        ball_count[fr] = n

        # Ring stress & jitter state
        if not shattered:
            if t_128 >= 0.0 and t >= t_128:
                u_ov = float(np.clip((t - t_128) / max(0.1, t_shatter - t_128), 0.0, 1.0))
                stress = float(u_ov ** 1.35)
                # Multi-frequency harmonic tremor ramping smoothly to critical overflow!
                amp = 0.0155 * (u_ov ** 1.65)
                jx = amp * (0.62 * math.sin(2.0 * math.pi * 29.0 * t) + 0.38 * math.cos(2.0 * math.pi * 47.0 * t + 0.7))
                jz = amp * (0.58 * math.cos(2.0 * math.pi * 33.0 * t + 1.1) + 0.42 * math.sin(2.0 * math.pi * 53.0 * t))
                ring_jitter[fr] = (jx, jz)
                ring_stress[fr] = stress
            else:
                # Subtle micro-tremor hint once swarm hits 64+
                if n >= 64:
                    u_pre = float(np.clip((n - 64) / 64.0, 0.0, 1.0)) * 0.14
                    ring_stress[fr] = u_pre
                    amp = 0.0022 * u_pre
                    ring_jitter[fr] = (
                        amp * math.sin(2.0 * math.pi * 24.0 * t),
                        amp * math.cos(2.0 * math.pi * 27.0 * t),
                    )
            ring_flash[fr] = float(np.clip(ring_flash_val, 0.0, 1.0))
            ring_rot[fr] = float(0.06 * t)  # ultra-subtle architectural brushed-gold sheen rotation
        else:
            ring_stress[fr] = 0.0
            ring_flash[fr] = 0.0
            dt_sh = max(0.0, t - t_shatter)
            shard_ember[fr] = float(math.exp(-dt_sh * 1.45))
            shard_pos[fr] = sh_p.astype(np.float32)
            shard_rot[fr] = sh_r.astype(np.float32)

        # Advance SUB physics substeps for next frame
        if fr == N_FRAMES - 1:
            break

        for _ in range(SUB):
            t += DT
            ring_flash_val *= math.exp(-DT * 9.5)
            flash[:n] *= math.exp(-DT * 6.0)

            # Check shatter trigger!
            if (not shattered) and t_128 >= 0.0 and t >= t_shatter:
                shattered = True
                shatter_frame = fr + 1
                t_shatter = t
                t_breath = t_shatter - 0.15

                # Log shatter audio event + triple radial gold-ivory shockwave + rich sparks!
                hit_t.append(t)
                hit_x.append(0.0)
                hit_z.append(0.0)
                hit_vn.append(5.0)
                hit_gen.append(7)
                hit_count.append(n)
                hit_kind.append(HIT_SHATTER)

                emit_wave(t, 0.0, 0.0, 0.96, 2.35, 0.72, 2)
                emit_wave(t + 0.035, 0.0, 0.0, 0.85, 1.95, 0.58, 1)
                emit_wave(t + 0.080, 0.0, 0.0, 0.72, 1.60, 0.48, 0)

                # Spark corona all around the fracturing gold ring!
                for k in range(N_SHARDS):
                    mid_a = math.radians(0.5 * (shard_a0[k] + shard_a1[k])) + ring_rot[fr]
                    ca, sa = math.cos(mid_a), math.sin(mid_a)
                    emit_sparks(
                        t, R_IN * ca, R_IN * sa, ca, sa,
                        count=4, speed_lo=1.8, speed_hi=4.2,
                        r_lo=0.012, r_hi=0.026, life_lo=0.45, life_hi=1.05,
                        kind_weights=(0.55, 0.30, 0.15), omni=False,
                    )

                # Launch 16 chamfered obsidian-gold shards radially outward!
                # Asymmetric vertical scale keeps top HUD safe zone (Y <= 440px / z >= +1.36m)
                # pure dark obsidian behind OVERFLOW / 128 while lower shards cascade dramatically!
                rot_now = float(ring_rot[fr])
                ca_r, sa_r = math.cos(rot_now), math.sin(rot_now)
                for k in range(N_SHARDS):
                    cxl, czl = shard_centroids[k, 0], shard_centroids[k, 1]
                    wx = cxl * ca_r - czl * sa_r
                    wz = cxl * sa_r + czl * ca_r
                    dist_c = math.hypot(wx, wz) + 1e-9
                    ux, uz = wx / dist_c, wz / dist_c
                    sh_p[k] = (wx, RING_Y_CENTER, wz)
                    spd = rng.uniform(1.00, 1.55)
                    tang = rng.uniform(-0.22, 0.22)
                    z_mult = 0.42 if uz > 0.0 else 1.25
                    sh_v[k] = (
                        ux * spd * 0.80 - uz * tang,
                        rng.uniform(-0.18, -0.04),  # lift subtly toward camera (never clipping stage!)
                        uz * spd * z_mult + ux * tang,
                    )
                    sh_r[k] = (0.0, -rot_now, 0.0)
                    sh_w[k] = (
                        rng.uniform(-1.6, 1.6),
                        rng.uniform(-3.0, 3.0),
                        rng.uniform(-1.6, 1.6),
                    )

                # Launch ALL 128 glowing marbles in an exhilarating radial supernova burst!
                for i in range(n):
                    px, pz = x[i, 0], x[i, 1]
                    d = math.hypot(px, pz)
                    if d < 1e-5:
                        ang = rng.uniform(0.0, 2.0 * math.pi)
                        ux, uz = math.cos(ang), math.sin(ang)
                    else:
                        ux, uz = px / d, pz / d
                    radial_spd = 0.65 + 1.22 * (d / R_ARENA) + rng.uniform(-0.12, 0.16)
                    swirl = rng.uniform(-0.26, 0.26)
                    # Keep upward burst cleanly below top HUD safe zone (z < +1.30m) so OVERFLOW/128 stays razor-clean!
                    z_mult = 0.48 if uz > 0.0 else 1.32
                    v[i, 0] = 0.16 * v[i, 0] + (ux * radial_spd * 0.80) - uz * swirl
                    v[i, 1] = 0.12 * v[i, 1] + (uz * radial_spd * z_mult) + ux * swirl - 0.14
                    flash[i] = 1.0

            # Compute current overflow pressure fraction (0..1 across t_128 .. t_shatter)
            if (not shattered) and t_128 >= 0.0:
                overflow_u = float(np.clip((t - t_128) / max(0.1, t_shatter - t_128), 0.0, 1.0))
            else:
                overflow_u = 0.0

            # Smoothly ease all active balls' target radii toward current count/pressure radius
            r_goal = target_radius_for_count(n, overflow_u=overflow_u if not shattered else 0.0)
            if not shattered:
                rt[:n] = r_goal
            r[:n] += (rt[:n] - r[:n]) * min(1.0, DT * 14.0)

            # Integrate ball positions & velocities
            if not shattered:
                v[:n, 1] -= G_NORMAL * DT
                # Gentle energetic swirl + kinetic agitation in high-density swarm & overflow!
                if n >= 16:
                    # Slight upward thermal buoyancy + orbital swirl keeps entire ring alive & buzzing!
                    agitation = 0.45 * min(1.0, (n - 16) / 112.0) + 1.55 * (overflow_u ** 1.2)
                    if agitation > 0.0:
                        pxs = x[:n, 0]
                        pzs = x[:n, 1]
                        # Gentle tangential circulation so marbles dance around all 360 degrees
                        v[:n, 0] += (-pzs * 0.55 * agitation) * DT
                        v[:n, 1] += (pxs * 0.55 * agitation + 0.95 * agitation) * DT
                x[:n] += v[:n] * DT
            else:
                # Post-shatter poetic radial burst + smooth velvet air drag so 128 marbles
                # fill the 9:16 obsidian canvas and settle into a radiant constellation!
                dt_sh = t - t_shatter
                g_post = 0.56 * math.exp(-dt_sh * 0.90)
                drag = 1.55 + 1.65 * min(1.0, dt_sh / 2.2)
                damp = math.exp(-drag * DT)
                v[:n, 1] -= g_post * DT
                v[:n] *= damp
                x[:n] += v[:n] * DT

                # Integrate 16 shattered chamfered obsidian-gold shards
                sh_drag = math.exp(-(1.45 + 1.35 * min(1.0, dt_sh / 2.2)) * DT)
                sh_v[:, 2] -= (0.62 * math.exp(-dt_sh * 0.85)) * DT
                sh_v *= sh_drag
                sh_p += sh_v * DT
                # Keep shards strictly clear of obsidian backplate (STAGE_Y=0.165) and camera!
                sh_p[:, 1] = np.clip(sh_p[:, 1], -0.45, STAGE_Y - 0.068)
                sh_w *= math.exp(-(0.85 + 0.95 * min(1.0, dt_sh / 2.2)) * DT)
                sh_r += sh_w * DT

            # --- Pairwise Elastic Ball-to-Ball Collisions (Vectorized Upper Triangle for N <= 128!) ---
            if n > 1:
                iters = 3 if (not shattered and n >= 32) else 2
                e_ball = 0.985 if not shattered else 0.86
                for it in range(iters):
                    dx = x[:n, 0:1] - x[:n, 0:1].T  # x[i] - x[j]
                    dz = x[:n, 1:2] - x[:n, 1:2].T
                    d2 = dx * dx + dz * dz
                    rsum = r[:n, None] + r[None, :n]
                    # Strictly upper triangle (i < j) overlaps
                    iu, ju = np.where(np.triu(d2 < (rsum * rsum), k=1))
                    if len(iu) == 0:
                        break
                    for idx_p in range(len(iu)):
                        i = int(iu[idx_p])
                        j = int(ju[idx_p])
                        dxij = x[j, 0] - x[i, 0]
                        dzij = x[j, 1] - x[i, 1]
                        dist2 = dxij * dxij + dzij * dzij
                        s = r[i] + r[j]
                        if dist2 >= s * s:
                            continue
                        if dist2 < 1e-12:
                            ang_r = rng.uniform(0.0, 2.0 * math.pi)
                            nx, nz = math.cos(ang_r), math.sin(ang_r)
                            dist = 1e-6
                        else:
                            dist = math.sqrt(dist2)
                            nx, nz = dxij / dist, dzij / dist
                        pen = (s - dist) * 0.52
                        x[i, 0] -= nx * pen
                        x[i, 1] -= nz * pen
                        x[j, 0] += nx * pen
                        x[j, 1] += nz * pen

                        if it == 0:
                            vn = (v[j, 0] - v[i, 0]) * nx + (v[j, 1] - v[i, 1]) * nz
                            if vn < 0.0:
                                imp = -0.5 * (1.0 + e_ball) * vn
                                v[i, 0] -= imp * nx
                                v[i, 1] -= imp * nz
                                v[j, 0] += imp * nx
                                v[j, 1] += imp * nz
                                # Log selected crisp ball-to-ball clacks for subtle audio texture
                                if (not shattered) and (-vn > 1.15) and (t - last_ball_hit_log > 0.045):
                                    last_ball_hit_log = t
                                    mx = 0.5 * (x[i, 0] + x[j, 0])
                                    mz = 0.5 * (x[i, 1] + x[j, 1])
                                    hit_t.append(t)
                                    hit_x.append(mx)
                                    hit_z.append(mz)
                                    hit_vn.append(-vn)
                                    hit_gen.append(int(max(gen[i], gen[j])))
                                    hit_count.append(n)
                                    hit_kind.append(HIT_BALL)

            # --- Outer Gold Arena Ring Collisions + Doubling Splits (strictly before shatter!) ---
            if not shattered:
                # Advance wave pointer if current wave target already met
                while wave_idx < len(WAVE_SCHEDULE) and n >= WAVE_SCHEDULE[wave_idx][1]:
                    wave_idx += 1

                can_split_now = False
                cur_wave = None
                if wave_idx < len(WAVE_SCHEDULE) and n < MAX_BALLS:
                    cur_wave = WAVE_SCHEDULE[wave_idx]
                    _, w_target, w_open, w_deadline, w_gdt, w_bcd, w_vmin = cur_wave
                    if t >= w_open and (t - last_global_split) >= w_gdt:
                        can_split_now = True

                n_before = n
                v_max_cap = 3.25 + 1.35 * overflow_u
                v_floor_min = 1.95 + 0.55 * (math.log2(max(1, n)) / 7.0) + 0.85 * overflow_u

                for i in range(n_before):
                    px, pz = x[i, 0], x[i, 1]
                    dist = math.hypot(px, pz)
                    max_dist = R_ARENA - SAFETY_MARGIN - r[i]
                    if dist > max_dist and dist > 1e-9:
                        nx, nz = px / dist, pz / dist
                        x[i, 0] = nx * max_dist
                        x[i, 1] = nz * max_dist
                        vn = v[i, 0] * nx + v[i, 1] * nz
                        if vn > 0.0:
                            # Crisp energetic restitution off machined obsidian-gold ring!
                            e_wall = 1.012 if n < 64 else (1.022 + 0.03 * overflow_u)
                            v[i, 0] -= (1.0 + e_wall) * vn * nx
                            v[i, 1] -= (1.0 + e_wall) * vn * nz

                            # Keep velocity lively & bounded (never dead slump, never supersonic!)
                            spd = math.hypot(v[i, 0], v[i, 1])
                            if spd < v_floor_min:
                                scale_v = v_floor_min / max(spd, 1e-5)
                                v[i, 0] *= scale_v
                                v[i, 1] *= scale_v
                            elif spd > v_max_cap:
                                scale_v = v_max_cap / spd
                                v[i, 0] *= scale_v
                                v[i, 1] *= scale_v

                            # Slight organic tangential variation so solo & early balls never lock into a 1D vertical line!
                            if abs(nx) < 0.08 and n <= 4:
                                v[i, 0] += (0.28 if (i % 2 == 0) else -0.28)

                            # Determine whether this wall hit triggers a doubling split!
                            did_split = False
                            if can_split_now and cur_wave is not None and n < cur_wave[1]:
                                w_id, w_target, w_open, w_deadline, w_gdt, w_bcd, w_vmin = cur_wave
                                # Prefer balls from lower generation first; open to all balls past cooldown near deadline!
                                wave_prog = (t - w_open) / max(0.25, w_deadline - w_open)
                                gen_ok = (gen[i] <= w_id) or (wave_prog >= 0.55)
                                cd_ok = (t - last_split[i]) >= (w_bcd if wave_prog < 0.85 else w_bcd * 0.45)
                                if gen_ok and cd_ok and vn >= w_vmin:
                                    # SPLIT ball i -> ball i + newborn ball c!
                                    c = n
                                    n += 1
                                    did_split = True
                                    last_global_split = t
                                    can_split_now = False  # respect min_global_dt between splits!

                                    new_gen = min(7, w_id + 1)
                                    # Parent keeps its heritage color; newborn takes next generation warmth!
                                    gen[c] = new_gen
                                    last_split[i] = t
                                    last_split[c] = t
                                    flash[i] = 1.0
                                    flash[c] = 1.0

                                    # Compute new target radius & smooth newborn pop-in
                                    r_new = target_radius_for_count(n)
                                    rt[i] = r_new
                                    rt[c] = r_new
                                    r[i] = min(r[i], r_new * 0.94)
                                    r[c] = r_new * 0.78

                                    # Separate cleanly along ring tangent + tucked safely inside R_ARENA!
                                    tx, tz = -nz, nx
                                    inward_d = R_ARENA - SAFETY_MARGIN - r_new * 1.08
                                    sep_off = r_new * 0.68
                                    x[i, 0] = nx * inward_d + tx * sep_off
                                    x[i, 1] = nz * inward_d + tz * sep_off
                                    x[c, 0] = nx * inward_d - tx * sep_off
                                    x[c, 1] = nz * inward_d - tz * sep_off

                                    # Clamp both strictly inside arena!
                                    for idx_b in (i, c):
                                        db = math.hypot(x[idx_b, 0], x[idx_b, 1])
                                        lim_b = R_ARENA - SAFETY_MARGIN - max(r[idx_b], rt[idx_b])
                                        if db > lim_b and db > 1e-9:
                                            x[idx_b, 0] *= lim_b / db
                                            x[idx_b, 1] *= lim_b / db

                                    # Symmetric diverging launch velocities pointing cleanly inward!
                                    base_a = math.atan2(v[i, 1], v[i, 0])
                                    inward_a = math.atan2(-nz, -nx)
                                    # Blend reflected direction slightly toward inward normal so daughter balls never scrape along wall
                                    da_in = (inward_a - base_a + math.pi) % (2.0 * math.pi) - math.pi
                                    launch_a = base_a + 0.28 * da_in
                                    spread = rng.uniform(0.30, 0.44)
                                    launch_spd = max(2.10, min(2.95, math.hypot(v[i, 0], v[i, 1]) * 1.04))
                                    v[i, 0] = launch_spd * math.cos(launch_a + spread)
                                    v[i, 1] = launch_spd * math.sin(launch_a + spread)
                                    v[c, 0] = launch_spd * math.cos(launch_a - spread)
                                    v[c, 1] = launch_spd * math.sin(launch_a - spread)

                                    # Check if this split completed a power-of-2 doubling milestone!
                                    is_milestone = (n == w_target)
                                    if is_milestone:
                                        m_idx = w_id + 1
                                        milestone_t[m_idx] = t
                                        milestone_frames[m_idx] = fr
                                        if n == MAX_BALLS:
                                            t_128 = t
                                            # Schedule shatter cleanly ~2.60s after hitting 128 (target 29.8..30.8s!)
                                            t_shatter = float(np.clip(t_128 + 2.60, 29.80, 30.85))
                                            t_breath = t_shatter - 0.15

                                    # Visual & audio impact feedback!
                                    ring_flash_val = min(1.0, ring_flash_val + (0.95 if is_milestone else 0.48))
                                    wx_rim, wz_rim = nx * R_IN, nz * R_IN
                                    hit_t.append(t)
                                    hit_x.append(wx_rim)
                                    hit_z.append(wz_rim)
                                    hit_vn.append(vn)
                                    hit_gen.append(new_gen)
                                    hit_count.append(n)
                                    hit_kind.append(HIT_MILESTONE if is_milestone else HIT_SPLIT)

                                    if is_milestone:
                                        # Radiant milestone shockwave at impact + subtle arena-wide gold halo!
                                        emit_wave(t, wx_rim, wz_rim, r_new * 0.9, 0.52, 0.42, 1)
                                        emit_wave(t, 0.0, 0.0, 0.96, 1.24, 0.36, 1)
                                        emit_sparks(
                                            t, wx_rim, wz_rim, -nx, -nz,
                                            count=10 if n <= 16 else 8,
                                            speed_lo=1.1, speed_hi=2.6,
                                            r_lo=0.011, r_hi=0.021, life_lo=0.30, life_hi=0.62,
                                            kind_weights=(0.60, 0.30, 0.10),
                                        )
                                    else:
                                        # Crisp gold split shockwave + spark burst (throttled cleanly at high count!)
                                        emit_wave(t, wx_rim, wz_rim, r_new * 0.8, 0.34 if n <= 32 else 0.24, 0.28, 0)
                                        n_sp = 6 if n <= 16 else (4 if n <= 64 else 2)
                                        emit_sparks(
                                            t, wx_rim, wz_rim, -nx, -nz,
                                            count=n_sp,
                                            speed_lo=0.9, speed_hi=2.2,
                                            r_lo=0.009, r_hi=0.017, life_lo=0.22, life_hi=0.48,
                                        )

                            if not did_split and vn > 0.42:
                                flash[i] = max(flash[i], min(0.75, vn * 0.22))
                                ring_flash_val = min(1.0, ring_flash_val + min(0.28, vn * 0.08))
                                # Log wall bounces (throttle mildly during 64-128 swarm so event log stays crisp)
                                min_wlog = 0.012 if n <= 16 else (0.022 if n <= 64 else 0.028)
                                if (t - last_wall_hit_log) >= min_wlog:
                                    last_wall_hit_log = t
                                    wx_rim, wz_rim = nx * R_IN, nz * R_IN
                                    hit_t.append(t)
                                    hit_x.append(wx_rim)
                                    hit_z.append(wz_rim)
                                    hit_vn.append(vn)
                                    hit_gen.append(int(gen[i]))
                                    hit_count.append(n)
                                    hit_kind.append(HIT_WALL)
                                    if n <= 8 or overflow_u > 0.35:
                                        emit_wave(t, wx_rim, wz_rim, r[i] * 0.65, 0.22, 0.20, 0)
                                        if overflow_u > 0.45:
                                            emit_sparks(
                                                t, wx_rim, wz_rim, -nx, -nz,
                                                count=2, speed_lo=0.8, speed_hi=1.9,
                                                r_lo=0.008, r_hi=0.015, life_lo=0.18, life_hi=0.38,
                                                kind_weights=(0.45, 0.25, 0.30),
                                            )

                # Safety-net deadline trigger: if a wave reaches deadline and still hasn't hit target,
                # split the ball closest to the outer ring immediately (only happens if RNG somehow delayed).
                if wave_idx < len(WAVE_SCHEDULE) and n < MAX_BALLS:
                    w_id, w_target, w_open, w_deadline, w_gdt, w_bcd, w_vmin = WAVE_SCHEDULE[wave_idx]
                    if t >= w_deadline and n < w_target and (t - last_global_split) >= max(0.025, w_gdt * 0.45):
                        dists = np.hypot(x[:n, 0], x[:n, 1])
                        k_rim = int(np.argmax(dists))
                        px, pz = x[k_rim, 0], x[k_rim, 1]
                        d_k = max(1e-6, math.hypot(px, pz))
                        nx, nz = px / d_k, pz / d_k
                        c = n
                        n += 1
                        last_global_split = t
                        new_gen = min(7, w_id + 1)
                        gen[c] = new_gen
                        last_split[k_rim] = t
                        last_split[c] = t
                        flash[k_rim] = 1.0
                        flash[c] = 1.0
                        r_new = target_radius_for_count(n)
                        rt[k_rim] = r_new
                        rt[c] = r_new
                        r[k_rim] = min(r[k_rim], r_new * 0.94)
                        r[c] = r_new * 0.78
                        tx, tz = -nz, nx
                        inward_d = min(d_k, R_ARENA - SAFETY_MARGIN - r_new * 1.15)
                        x[k_rim, 0] = nx * inward_d + tx * (r_new * 0.62)
                        x[k_rim, 1] = nz * inward_d + tz * (r_new * 0.62)
                        x[c, 0] = nx * inward_d - tx * (r_new * 0.62)
                        x[c, 1] = nz * inward_d - tz * (r_new * 0.62)
                        inward_a = math.atan2(-nz, -nx)
                        v[k_rim, 0] = 2.25 * math.cos(inward_a + 0.36)
                        v[k_rim, 1] = 2.25 * math.sin(inward_a + 0.36)
                        v[c, 0] = 2.25 * math.cos(inward_a - 0.36)
                        v[c, 1] = 2.25 * math.sin(inward_a - 0.36)
                        is_milestone = (n == w_target)
                        if is_milestone:
                            milestone_t[w_id + 1] = t
                            milestone_frames[w_id + 1] = fr
                            if n == MAX_BALLS:
                                t_128 = t
                                t_shatter = float(np.clip(t_128 + 2.60, 29.80, 30.85))
                                t_breath = t_shatter - 0.15
                        hit_t.append(t)
                        hit_x.append(nx * R_IN)
                        hit_z.append(nz * R_IN)
                        hit_vn.append(2.0)
                        hit_gen.append(new_gen)
                        hit_count.append(n)
                        hit_kind.append(HIT_MILESTONE if is_milestone else HIT_SPLIT)
                        emit_wave(t, nx * R_IN, nz * R_IN, r_new * 0.85, 0.44 if is_milestone else 0.26, 0.34, 1 if is_milestone else 0)

                # FINAL STRICT CONTAINMENT GUARD: guarantee r_i + dist <= R_ARENA - SAFETY_MARGIN on ALL active balls!
                dists = np.hypot(x[:n, 0], x[:n, 1])
                lims = R_ARENA - SAFETY_MARGIN - r[:n]
                over = dists > lims
                if np.any(over):
                    idx_over = np.nonzero(over)[0]
                    scale_c = lims[idx_over] / np.maximum(dists[idx_over], 1e-9)
                    x[idx_over, 0] *= scale_c
                    x[idx_over, 1] *= scale_c

    # Verify strict simulation invariants before saving!
    assert np.all(np.isfinite(ball_pos)), "NaN/Inf detected in ball_pos!"
    assert np.all(np.isfinite(ball_rad)), "NaN/Inf detected in ball_rad!"
    assert np.all(np.isfinite(shard_pos)), "NaN/Inf detected in shard_pos!"
    assert shattered, "Ring shatter never triggered!"
    assert int(ball_count[-1]) == MAX_BALLS, f"Expected 128 balls at end, got {ball_count[-1]}"

    # Strict pre-shatter containment verification (r_i + dist <= R_arena - 0.005)
    pre_pos = ball_pos[:shatter_frame]
    pre_rad = ball_rad[:shatter_frame]
    pre_active = pre_rad > 0.0
    pre_dist = np.hypot(pre_pos[:, :, 0], pre_pos[:, :, 1])
    max_reach = float(np.max((pre_dist + pre_rad)[pre_active]))
    assert max_reach <= R_ARENA - 0.005 + 1e-6, (
        f"Containment violated before shatter! max(dist+r)={max_reach:.6f} > {R_ARENA - 0.005:.6f}"
    )

    # Curate 5 Hero Stills for GPU still-test verification:
    #   1) Early 1->2 split with hook & gold shockwave
    #   2) 16-ball cascade with warm gradient
    #   3) ~96-ball high-energy swarm
    #   4) 128-ball critical overflow + glowing gold fracture seams
    #   5) Shatter explosion (+0.45s post-shatter: 16 shards + 128 marbles radial burst!)
    f_still_1 = int(np.clip(milestone_frames[1] + 4, 10, N_FRAMES - 1))
    f_still_2 = int(np.clip(milestone_frames[4] + 8, 10, N_FRAMES - 1))
    f_still_3 = int(np.clip(int(round(0.5 * (milestone_t[6] + milestone_t[7]) * FPS)), 10, N_FRAMES - 1))
    f_still_4 = int(np.clip(shatter_frame - 12, 10, N_FRAMES - 1))
    f_still_5 = int(np.clip(shatter_frame + 28, 10, N_FRAMES - 1))
    hero_stills = np.array([f_still_1, f_still_2, f_still_3, f_still_4, f_still_5], dtype=np.int32)

    out = dict(
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        n_frames=np.int32(N_FRAMES),
        max_balls=np.int32(MAX_BALLS),
        r_arena=np.float32(R_ARENA),
        r_in=np.float32(R_IN),
        r_out=np.float32(R_OUT),
        ring_thickness=np.float32(RING_THICKNESS),
        ring_y_center=np.float32(RING_Y_CENTER),
        stage_y=np.float32(STAGE_Y),
        n_shards=np.int32(N_SHARDS),
        seed=np.int32(seed),
        t_128=np.float32(t_128),
        t_breath=np.float32(t_breath),
        t_shatter=np.float32(t_shatter),
        shatter_frame=np.int32(shatter_frame),
        max_pre_shatter_reach=np.float32(max_reach),
        gen_palette_hex=np.array(GEN_PALETTE_HEX),
        hero_stills=hero_stills,
        # Core per-frame arrays (pre-allocated (n_frames, 128, 2) & (n_frames, 128)!)
        ball_pos=ball_pos,
        ball_rad=ball_rad,
        ball_gen=ball_gen,
        ball_flash=ball_flash,
        ball_count=ball_count,
        milestone_counts=milestone_counts,
        milestone_t=milestone_t.astype(np.float32),
        milestone_frames=milestone_frames,
        ring_jitter=ring_jitter,
        ring_stress=ring_stress,
        ring_flash=ring_flash,
        ring_rot=ring_rot,
        # 16 Chamfered Obsidian-Gold Shards
        shard_a0_deg=shard_a0.astype(np.float32),
        shard_a1_deg=shard_a1.astype(np.float32),
        shard_split_deg=shard_splits.astype(np.float32),
        shard_centroid_local=shard_centroids.astype(np.float32),
        shard_pos=shard_pos,
        shard_rot=shard_rot,
        shard_ember=shard_ember,
        # Audio & FX event logs
        hit_t=np.array(hit_t, dtype=np.float32),
        hit_x=np.array(hit_x, dtype=np.float32),
        hit_z=np.array(hit_z, dtype=np.float32),
        hit_vn=np.array(hit_vn, dtype=np.float32),
        hit_gen=np.array(hit_gen, dtype=np.int32),
        hit_count=np.array(hit_count, dtype=np.int32),
        hit_kind=np.array(hit_kind, dtype=np.int32),
        wave_t=np.array(wave_t, dtype=np.float32),
        wave_x=np.array(wave_x, dtype=np.float32),
        wave_z=np.array(wave_z, dtype=np.float32),
        wave_r0=np.array(wave_r0, dtype=np.float32),
        wave_r1=np.array(wave_r1, dtype=np.float32),
        wave_dur=np.array(wave_dur, dtype=np.float32),
        wave_kind=np.array(wave_kind, dtype=np.int32),
        sp_t=np.array(sp_t, dtype=np.float32),
        sp_x=np.array(sp_x, dtype=np.float32),
        sp_z=np.array(sp_z, dtype=np.float32),
        sp_vx=np.array(sp_vx, dtype=np.float32),
        sp_vz=np.array(sp_vz, dtype=np.float32),
        sp_r=np.array(sp_r, dtype=np.float32),
        sp_life=np.array(sp_life, dtype=np.float32),
        sp_kind=np.array(sp_kind, dtype=np.int32),
    )
    return out


def main() -> None:
    out_p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/double_2d/sim.npz")
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 8808
    out_p.parent.mkdir(parents=True, exist_ok=True)

    res = simulate(seed=seed)
    np.savez_compressed(str(out_p), **res)

    ms_str = " | ".join(
        f"{int(c)}@{float(t):.2f}s"
        for c, t in zip(res["milestone_counts"], res["milestone_t"])
    )
    print(f"[double_2d/sim] Wrote {out_p} ({out_p.stat().st_size / 1024:.1f} KB)", flush=True)
    print(f"[double_2d/sim] Milestones: {ms_str}", flush=True)
    print(
        f"[double_2d/sim] Breath={float(res['t_breath']):.2f}s | Shatter={float(res['t_shatter']):.2f}s "
        f"(f{int(res['shatter_frame']):04d}) | Max pre-shatter dist+r={float(res['max_pre_shatter_reach']):.5f} "
        f"(limit {R_ARENA - 0.005:.5f})",
        flush=True,
    )
    print(
        f"[double_2d/sim] Events: hits={len(res['hit_t'])} waves={len(res['wave_t'])} "
        f"sparks={len(res['sp_t'])} | hero_stills={res['hero_stills'].tolist()}",
        flush=True,
    )


if __name__ == "__main__":
    main()
