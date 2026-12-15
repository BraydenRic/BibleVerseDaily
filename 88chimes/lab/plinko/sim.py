"""Simulation for plinko/ — "128 balls vs the golden pyramid" (Luxury 3D Galton Bell-Curve Chime Board!).

    ~/rifeenv/bin/python sim.py <out.npz>

Real 2D elastic peg-bounce physics through 10 rows (55 brushed-gold pins) into 11 frosted
crystal bins, building an exact symmetric Gaussian Bell Curve ([1,3,7,14,23,32,23,14,7,3,1] = 128),
followed by a glowing golden Gaussian curve sweep and trapdoor release for an exact 0.0000 loop!
"""
import math
import sys
import numpy as np

FPS = 60
TOTAL_F = 720          # 12.00 s exact!
DUR = TOTAL_F / FPS

N_ROWS = 10            # 10 rows = 55 golden pegs -> 11 collector bins!
DX = 0.34              # horizontal spacing between pegs & bin centers
DY = 0.245             # vertical row spacing
Z_TOP_PEG = 1.46       # Row 0 peg Z
Z_NOZZLE = 1.88        # Pouring nozzle Z
Z_FLOOR = -2.50        # Golden trapdoor Z
Z_BIN_TOP = -0.92      # Top of vertical bin dividers
R_PEG = 0.038
R_BALL = 0.056

# Exact symmetric Gaussian target across 11 bins (sum = 128!)
TARGET_COUNTS = [1, 3, 7, 14, 23, 32, 23, 14, 7, 3, 1]
N_BALLS = sum(TARGET_COUNTS)  # 128

# Build 55 peg coordinates
PEGS = []
for r in range(N_ROWS):
    z = Z_TOP_PEG - r * DY
    for c in range(r + 1):
        x = (c - 0.5 * r) * DX
        PEGS.append((x, z, r))
PEGS = np.array(PEGS, dtype=np.float32)  # (55, 3) -> x, z, row
PEG_XY = PEGS[:, :2]
BIN_X = np.array([(b - 5.0) * DX for b in range(11)], dtype=np.float32)


def sim_single_ball(seed_val):
    """Run real 2D gravity + elastic circular peg collisions until ball enters bin top (z <= Z_BIN_TOP)."""
    rng = np.random.default_rng(seed_val)
    x = float(rng.uniform(-0.018, 0.018))
    z = Z_NOZZLE
    vx = float(rng.uniform(-0.08, 0.08))
    vz = float(rng.uniform(-0.45, -0.15))

    dt = 1.0 / (FPS * 6)
    g = 11.2
    rest = 0.44
    r_sum = R_PEG + R_BALL
    r_sum2 = r_sum * r_sum

    path = [(x, z)]
    hits = []  # (local_t, peg_idx, speed)
    t_loc = 0.0
    max_steps = int(3.8 / dt)

    for step in range(max_steps):
        vz -= g * dt
        # Subtle air drag so velocities stay crisp & legible
        vx *= (1.0 - 0.18 * dt)
        x += vx * dt
        z += vz * dt
        t_loc += dt

        # Check collisions against nearby pegs
        dx_a = x - PEG_XY[:, 0]
        dz_a = z - PEG_XY[:, 1]
        d2 = dx_a * dx_a + dz_a * dz_a
        hit_idxs = np.where(d2 < r_sum2)[0]
        for pi in hit_idxs:
            px, pz = float(PEG_XY[pi, 0]), float(PEG_XY[pi, 1])
            dx = x - px
            dz = z - pz
            dist = math.hypot(dx, dz)
            if dist < 1e-6:
                dx, dz, dist = 1e-3, 1.0, 1.0
            nx, nz = dx / dist, dz / dist
            # Push outside peg
            x = px + nx * (r_sum + 1e-4)
            z = pz + nz * (r_sum + 1e-4)
            vn = vx * nx + vz * nz
            if vn < 0.0:
                imp = -(1.0 + rest) * vn
                vx += imp * nx
                vz += imp * nz
                # Tiny authentic surface micro-imperfection so dead-center drops pick left/right cleanly
                if abs(nx) < 0.08:
                    vx += float(rng.choice([-1.0, 1.0])) * 0.22
                else:
                    vx += float(rng.uniform(-0.04, 0.04))
                # Gentle horizontal speed clamp so balls don't jump two bins
                vx = float(np.clip(vx, -1.65, 1.65))
                hits.append((t_loc, int(pi), abs(vn)))

        # Outer pyramid guide rails (keep stray balls inside the 11-bin board)
        x_lim = 5.45 * DX
        if abs(x) > x_lim:
            x = math.copysign(x_lim, x)
            vx = -abs(vx) * 0.5 * math.copysign(1.0, x)

        if step % 6 == 5:
            path.append((x, z))
        if z <= Z_BIN_TOP:
            break

    # Determine landing bin index 0..10
    b = int(np.clip(round(x / DX + 5.0), 0, 10))
    return b, np.array(path, dtype=np.float32), hits


def main():
    out = sys.argv[1]
    # Harvest authentic simulated trajectories for each bin until every target slot is filled!
    buckets = [[] for _ in range(11)]
    seed = 100
    while any(len(buckets[b]) < TARGET_COUNTS[b] for b in range(11)):
        b, path, hits = sim_single_ball(seed)
        seed += 1
        if len(buckets[b]) < TARGET_COUNTS[b] and len(path) < 165:
            buckets[b].append((b, path, hits))
        if seed > 25000:
            raise RuntimeError("Could not fill all binomial buckets")

    # Interleave balls cleanly in realistic random pour order (deterministic seed!)
    rng = np.random.default_rng(2026)
    all_balls = []
    for b in range(11):
        all_balls.extend(buckets[b])
    rng.shuffle(all_balls)

    # Stagger release times from t = 0.08 s to t = 7.05 s so the final ball lands around t = 8.85 s!
    # Slight accelerating pour cadence (starts readable -> lush torrent -> clean final drops!)
    u_rel = np.linspace(0.0, 1.0, N_BALLS)
    release_t = 0.08 + 6.15 * (u_rel ** 0.90)

    # Precompute stacking slot coordinates inside each bin (2-wide hexagonal close pack!)
    bin_fill = [0] * 11
    pos = np.full((TOTAL_F, N_BALLS, 3), np.array([0.0, 0.0, -9.0], dtype=np.float32), dtype=np.float32)
    ball_bin = np.zeros(N_BALLS, dtype=np.int32)
    ball_land_t = np.zeros(N_BALLS, dtype=np.float32)

    all_hit_t = []
    all_hit_peg = []
    all_hit_spd = []

    T_OPEN = 10.45   # Golden trapdoor opens at 10.45 s -> balls cascade out cleanly by 11.88 s!
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    # Sort balls by landing time so stacking height order inside each bin is strictly physical (bottom-up)!
    prelim = []
    for idx in range(N_BALLS):
        b, path, hits = all_balls[idx]
        t_enter = float(release_t[idx]) + (len(path) - 1) / FPS
        prelim.append((t_enter, idx, b, path, hits))
    prelim.sort(key=lambda r: r[0])

    for t_enter, idx, b, path, hits in prelim:
        slot = bin_fill[b]
        bin_fill[b] += 1
        ball_bin[idx] = b

        # Hexagonal 2-column staggered rest coordinate inside bin b
        col_side = -1.0 if (slot % 2 == 0) else 1.0
        x_rest = float(BIN_X[b]) + col_side * 0.056
        # Slight vertical rise per ball in staggered pack (row_pair height = sqrt(3)/2 * 2R ≈ 0.097 -> 0.0485/ball)
        z_rest = Z_FLOOR + R_BALL + slot * 0.0475
        y_rest = 0.012 * (1.0 if (slot % 3 == 0) else (-1.0 if slot % 3 == 1 else 0.0))

        t0 = float(release_t[idx])
        f0 = int(round(t0 * FPS))
        n_p = len(path)

        # Record peg hits
        for ht_loc, pi, spd in hits:
            all_hit_t.append(t0 + ht_loc)
            all_hit_peg.append(pi)
            all_hit_spd.append(spd)

        # Free-fall from Z_BIN_TOP down to z_rest inside the bin!
        drop_h = max(Z_BIN_TOP - z_rest, 0.02)
        v_enter = 2.65
        t_drop = (-v_enter + math.sqrt(v_enter * v_enter + 2.0 * 11.2 * drop_h)) / 11.2
        f_drop = max(2, int(round(t_drop * FPS)))
        t_land = t0 + (n_p - 1 + f_drop) / FPS
        ball_land_t[idx] = t_land

        # 1. Trajectory through pegs
        for k in range(n_p):
            f = f0 + k
            if 0 <= f < TOTAL_F:
                pos[f, idx, 0] = path[k, 0]
                pos[f, idx, 1] = 0.0
                pos[f, idx, 2] = path[k, 1]

        # 2. Smooth funneling & drop inside bin walls to rest seat + crisp micro-settle bounce
        x_ent = float(path[-1, 0])
        z_ent = float(path[-1, 1])
        for k in range(1, f_drop + 1):
            f = f0 + n_p - 1 + k
            if 0 <= f < TOTAL_F:
                u = k / f_drop
                # Ease X cleanly into slot while accelerating Z with gravity
                s_x = u * u * (3.0 - 2.0 * u)
                pos[f, idx, 0] = (1.0 - s_x) * x_ent + s_x * x_rest
                pos[f, idx, 1] = s_x * y_rest
                pos[f, idx, 2] = z_ent - (v_enter * (k / FPS) + 0.5 * 11.2 * ((k / FPS) ** 2))
                if pos[f, idx, 2] < z_rest:
                    pos[f, idx, 2] = z_rest

        # 3. Rest inside bin with tiny 6-frame settle bounce, then trapdoor drop at T_OPEN!
        f_rest_start = f0 + n_p - 1 + f_drop
        for f in range(f_rest_start, TOTAL_F):
            t = f / FPS
            if t < T_OPEN:
                dt_s = t - t_land
                bounce = 0.045 * math.exp(-dt_s / 0.06) * abs(math.sin(math.pi * dt_s / 0.09)) if dt_s < 0.25 else 0.0
                pos[f, idx, 0] = x_rest
                pos[f, idx, 1] = y_rest
                pos[f, idx, 2] = z_rest + bounce
            else:
                # Bottom balls drop first, upper balls follow with tiny stagger -> waterfall release!
                dt_fall = max(0.0, (t - T_OPEN) - slot * 0.008)
                z_f = z_rest - 0.5 * 22.0 * dt_fall * dt_fall
                pos[f, idx, 0] = x_rest
                pos[f, idx, 1] = y_rest
                pos[f, idx, 2] = z_f

    # Peg glow matrix (55 pegs x 720 frames)
    peg_glow = np.zeros((TOTAL_F, len(PEGS)), dtype=np.float32)
    for ht, pi, spd in zip(all_hit_t, all_hit_peg, all_hit_spd):
        f_h = int(round(ht * FPS))
        for df in range(0, 18):
            f = f_h + df
            if 0 <= f < TOTAL_F:
                g = min(1.0, spd / 2.2) * math.exp(-df / 5.5)
                if g > peg_glow[f, pi]:
                    peg_glow[f, pi] = g

    # Count of balls landed by each frame (for crisp live HUD counter!)
    landed_count = np.zeros(TOTAL_F, dtype=np.int32)
    for f in range(TOTAL_F):
        t = f / FPS
        if t < T_OPEN:
            landed_count[f] = int(np.sum(ball_land_t <= t))
        else:
            # Smoothly clear counter during trapdoor drop
            landed_count[f] = N_BALLS

    t_complete = float(np.max(ball_land_t))

    # Trapdoor open angle (0 = closed flat, 1 = fully swung open, smoothly closes back right at 11.80..12.00 -> 0.0000 seam!)
    trap_open = np.zeros(TOTAL_F, dtype=np.float32)
    for f in range(TOTAL_F):
        t = f / FPS
        if T_OPEN <= t < 11.65:
            u = min(1.0, (t - T_OPEN) / 0.22)
            trap_open[f] = u * u * (3.0 - 2.0 * u)
        elif 11.65 <= t < DUR:
            u = min(1.0, (t - 11.65) / 0.30)
            trap_open[f] = 1.0 - (u * u * (3.0 - 2.0 * u))

    # Check exact loop seam (all balls hidden off-camera at f=0 and f=719!)
    vis0 = int(np.sum(pos[0, :, 2] > -3.6))
    vis_end = int(np.sum(pos[-1, :, 2] > -3.6))

    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        pos=pos,
        ball_bin=ball_bin,
        ball_land_t=ball_land_t,
        pegs=PEGS,
        peg_glow=peg_glow,
        bin_x=BIN_X,
        target_counts=np.array(TARGET_COUNTS, dtype=np.int32),
        landed_count=landed_count,
        trap_open=trap_open,
        t_complete=np.float32(t_complete),
        t_open=np.float32(T_OPEN),
        hit_t=np.array(all_hit_t, dtype=np.float32),
        hit_peg=np.array(all_hit_peg, dtype=np.int32),
        hit_spd=np.array(all_hit_spd, dtype=np.float32),
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_BALLS} balls, {len(all_hit_t)} peg hits, t_complete={t_complete:.2f}s, vis0={vis0}, vis_end={vis_end}")


if __name__ == "__main__":
    main()
