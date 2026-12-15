"""Deterministic physics sim for fountain/ — "every burst doubles the fireworks".

    ~/rifeenv/bin/python sim.py <out.npz>

6 escalating crystal firework barrages (1 -> 2 -> 4 -> 8 -> 16 -> 32 GRAND FINALE = 63 bursts)
launching from a dark midnight mirror lake and blossoming into 882 luminous jewel sparks
with parabolic gravity droop and exact 0.000000 seamless loop!
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

# 6 stages: (burst_count, launch_t, burst_t, spread_x, z_lo, z_hi, radius_scale)
STAGES = [
    (1,  0.10, 0.72, 0.00,  0.52,  0.52, 1.28),   # 1x Gold solitary hero burst
    (2,  1.50, 2.08, 0.96,  0.24,  0.76, 1.12),   # 2x Twin sapphire & rose bursts
    (4,  2.95, 3.50, 1.40, -0.04,  0.98, 0.98),   # 4x Emerald / cyan / gold / amethyst
    (8,  4.45, 4.98, 1.56, -0.24,  1.12, 0.88),   # 8x Rainbow cathedral volley
    (16, 6.05, 6.56, 1.66, -0.38,  1.24, 0.78),   # 16x Sky-filling jewel cascade
    (32, 7.65, 8.20, 1.76, -0.48,  1.34, 0.86),   # 32x GRAND FINALE golden willow shower!
]

JEWEL_PAL = np.array([
    [1.00, 0.80, 0.24],  # Liquid Gold
    [0.22, 0.86, 1.00],  # Electric Cyan
    [1.00, 0.30, 0.58],  # Ruby Rose
    [0.26, 0.96, 0.60],  # Emerald
    [0.74, 0.44, 1.00],  # Royal Amethyst
    [0.34, 0.58, 1.00],  # Sapphire
    [1.00, 0.58, 0.22],  # Sunset Amber
], dtype=np.float32)

SPARKS_PER_BURST = 32
TRAIL_SUBS = 2  # crisp head spark + 1 trailing comet ember per ray!
GRAV = 0.52
LAKE_Z = -1.78


def fib_sphere(n, rng):
    """Fibonacci unit sphere with gentle jitter for realistic firework chrysanthemum shells."""
    idx = np.arange(n, dtype=np.float64) + 0.5
    phi = np.arccos(1.0 - 2.0 * idx / n)
    theta = np.pi * (1.0 + 5.0 ** 0.5) * idx + rng.uniform(0, 2 * np.pi)
    dirs = np.stack([
        np.sin(phi) * np.cos(theta),
        np.sin(phi) * np.sin(theta) * 0.45,  # flatter in Y so bursts stay crisp inside depth-of-field
        np.cos(phi),
    ], axis=1)
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    return dirs.astype(np.float32)


def main():
    rng = np.random.default_rng(8861)
    out_path = sys.argv[1]

    # Build all 63 bursts deterministically
    bursts = []  # (launch_t, burst_t, cx, cy, cz, speed, rgb, stage_idx)
    for si, (cnt, t_l0, t_b0, sx, zlo, zhi, rsc) in enumerate(STAGES):
        for k in range(cnt):
            frac = 0.5 if cnt == 1 else k / (cnt - 1)
            # Stagger launch & burst slightly within each stage for crackling cascade!
            stagger = 0.0 if cnt == 1 else (0.14 * (k / max(cnt - 1, 1)) if si < 4 else 0.32 * (k / (cnt - 1)))
            tl = t_l0 + stagger * 0.85
            tb = t_b0 + stagger
            if cnt == 1:
                cx, cy, cz = 0.0, 0.0, 0.50
            elif cnt == 2:
                cx = -0.82 if k == 0 else 0.82
                cy = 0.08 if k == 0 else -0.08
                cz = 0.58 if k == 0 else 0.34
            else:
                # Golden-angle spread inside the vertical sky window
                ang = k * 2.3999632 + si * 0.85
                rad_n = math.sqrt((k + 0.5) / cnt)
                cx = float(np.clip(rad_n * sx * math.cos(ang), -1.72, 1.72))
                cz = float(np.clip(0.5 * (zlo + zhi) + 0.5 * (zhi - zlo) * rad_n * math.sin(ang) * 1.15, zlo, zhi))
                cy = float(rng.uniform(-0.42, 0.42))
            if si == 0:
                rgb = JEWEL_PAL[0]
            elif si == 5:
                # Grand Finale: lush golden champagne + jewel accents!
                rgb = JEWEL_PAL[0] if (k % 3 != 2) else JEWEL_PAL[(k // 3) % len(JEWEL_PAL)]
            else:
                rgb = JEWEL_PAL[(si + k) % len(JEWEL_PAL)]
            spd = rsc * float(rng.uniform(0.92, 1.14))
            bursts.append((tl, tb, cx, cy, cz, spd, rgb, si))

    N_BURSTS = len(bursts)  # 63
    N_RAYS = N_BURSTS * SPARKS_PER_BURST  # 2016 firework rays!
    N_PTS = N_BURSTS + N_RAYS * TRAIL_SUBS  # 63 mortars + 4032 crisp pinpoint sparks & willow trail embers!

    pos = np.zeros((TOTAL, N_PTS, 3), dtype=np.float32)
    rad = np.full((TOTAL, N_PTS), 0.0001, dtype=np.float32)
    emit = np.zeros((TOTAL, N_PTS), dtype=np.float32)
    pt_rgb = np.zeros((N_PTS, 3), dtype=np.float32)

    # Precompute spark directions & speed jitter per burst
    spark_dirs = np.zeros((N_BURSTS, SPARKS_PER_BURST, 3), dtype=np.float32)
    spark_spd = np.zeros((N_BURSTS, SPARKS_PER_BURST), dtype=np.float32)
    spark_life = np.zeros((N_BURSTS, SPARKS_PER_BURST), dtype=np.float32)

    for b, (tl, tb, cx, cy, cz, spd, rgb, si) in enumerate(bursts):
        pt_rgb[b] = np.array([1.00, 0.90, 0.56], dtype=np.float32)  # golden rocket mortar
        dirs = fib_sphere(SPARKS_PER_BURST, rng)
        spark_dirs[b] = dirs
        # Inner + outer dual-shell firework burst radii!
        shell_f = np.where((np.arange(SPARKS_PER_BURST) % 3) == 0, 0.62, 1.0)
        spark_spd[b] = spd * shell_f * rng.uniform(0.84, 1.16, size=SPARKS_PER_BURST).astype(np.float32)
        spark_life[b] = (2.45 if si == 5 else 1.85) * rng.uniform(0.84, 1.12, size=SPARKS_PER_BURST).astype(np.float32)
        for s in range(SPARKS_PER_BURST):
            mix_g = 0.30 if (s % 3 == 0) else 0.0
            c_head = rgb * (1.0 - mix_g) + np.array([1.0, 0.95, 0.74]) * mix_g
            idx0 = N_BURSTS + (b * SPARKS_PER_BURST + s) * TRAIL_SUBS
            pt_rgb[idx0] = c_head
            pt_rgb[idx0 + 1] = c_head * 0.72 + np.array([1.0, 0.72, 0.30]) * 0.28  # warm golden trail ember!

    # HUD timeline arrays
    stage_count = np.zeros(TOTAL, dtype=np.int32)
    stage_idx_arr = np.zeros(TOTAL, dtype=np.int32)
    lake_glow = np.zeros(TOTAL, dtype=np.float32)

    # Park hidden points safely beneath the dark lake floor
    pos[:, :, 2] = LAKE_Z - 0.60

    for f in range(TOTAL):
        t = f / FPS
        active_stage = 0
        active_cnt = 1
        glow = 0.0
        for si, (cnt, tl0, tb0, *_rest) in enumerate(STAGES):
            if t >= tl0:
                active_stage = si
                active_cnt = cnt
        stage_idx_arr[f] = active_stage
        stage_count[f] = active_cnt

        for b, (tl, tb, cx, cy, cz, spd, rgb, si) in enumerate(bursts):
            # 1. Rocket mortar ascent from lake center (0, 0, LAKE_Z) -> (cx, cy, cz)
            if tl <= t < tb:
                u = (t - tl) / max(tb - tl, 1e-4)
                # Fast launch, decelerating smoothly to apex!
                e = 1.0 - (1.0 - u) ** 2.1
                pos[f, b, 0] = cx * e
                pos[f, b, 1] = cy * e
                pos[f, b, 2] = LAKE_Z + (cz - LAKE_Z) * e
                rad[f, b] = 0.036 * (1.0 - 0.28 * u)
                emit[f, b] = 4.2 + 2.5 * u
                glow += 0.03

            # 2. Chrysanthemum 3D jewel burst after tb!
            dt = t - tb
            if dt >= 0.0:
                # Hard fade to zero by t = DUR - 0.25 so frame TOTAL-1 == frame 0 cleanly!
                end_fade = 1.0 if t < 11.20 else max(0.0, (11.75 - t) / 0.55)
                if end_fade <= 0.0:
                    continue
                base = N_BURSTS + b * SPARKS_PER_BURST * TRAIL_SUBS
                # Air-drag exponential expansion + realistic willow gravity droop!
                drag = 1.65
                disp_f = (1.0 - math.exp(-drag * dt)) / drag
                drop_z = 0.5 * GRAV * (dt ** 2) * (0.72 if si == 5 else 0.85)
                dt_tr = max(0.0, dt - 0.085)
                disp_tr = (1.0 - math.exp(-drag * dt_tr)) / drag
                drop_tr = 0.5 * GRAV * (dt_tr ** 2) * (0.72 if si == 5 else 0.85)
                if dt < 0.35:
                    glow += (1.0 - dt / 0.35) * (0.14 if si < 5 else 0.08)

                for s in range(SPARKS_PER_BURST):
                    life = float(spark_life[b, s])
                    if dt >= life:
                        continue
                    v = float(spark_spd[b, s])
                    dvec = spark_dirs[b, s]
                    px = cx + dvec[0] * v * disp_f
                    py = cy + dvec[1] * v * disp_f
                    pz = cz + dvec[2] * v * disp_f - drop_z
                    if pz < LAKE_Z + 0.03:
                        continue
                    lf = dt / life
                    twinkle = 0.76 + 0.24 * math.sin(dt * 28.0 + b * 1.7 + s * 2.9)
                    fade = ((1.0 - lf) ** 1.30) * end_fade
                    i_head = base + s * TRAIL_SUBS
                    pos[f, i_head] = (px, py, pz)
                    r_base = 0.028 if si <= 1 else (0.024 if si <= 3 else 0.020)
                    rad[f, i_head] = max(0.004, r_base * (1.15 - 0.48 * lf) * (0.45 + 0.55 * end_fade))
                    emit[f, i_head] = (7.8 * math.exp(-dt * 2.1) + 3.4 * twinkle) * fade
                    # Shimmering willow tail ember trailing gracefully behind head!
                    if dt > 0.05:
                        tx = cx + dvec[0] * v * disp_tr
                        ty = cy + dvec[1] * v * disp_tr
                        tz = cz + dvec[2] * v * disp_tr - drop_tr
                        if tz >= LAKE_Z + 0.03:
                            pos[f, i_head + 1] = (tx, ty, tz)
                            rad[f, i_head + 1] = max(0.003, rad[f, i_head] * 0.65)
                            emit[f, i_head + 1] = emit[f, i_head] * 0.58

        lake_glow[f] = min(1.0, glow)

    # Exact seamless loop check (frame 0 and frame TOTAL-1 are both calm pre-launch dark lake!)
    seam_err = float(np.max(np.abs(pos[0] - pos[-1]))) + float(np.max(np.abs(rad[0] - rad[-1])))

    burst_launch_t = np.array([b[0] for b in bursts], dtype=np.float32)
    burst_t = np.array([b[1] for b in bursts], dtype=np.float32)
    burst_x = np.array([b[2] for b in bursts], dtype=np.float32)
    burst_stage = np.array([b[7] for b in bursts], dtype=np.int32)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        pos=pos,
        rad=rad,
        emit=emit,
        pt_rgb=pt_rgb,
        stage_count=stage_count,
        stage_idx=stage_idx_arr,
        lake_glow=lake_glow,
        burst_launch_t=burst_launch_t,
        burst_t=burst_t,
        burst_x=burst_x,
        burst_stage=burst_stage,
        lake_z=LAKE_Z,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {N_BURSTS} firework bursts ({N_PTS} pts), seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
