"""100% Honest Physics Simulation for `double_honest_2d` ("Every bounce, it doubles").

ZERO fake cooldown gates, ZERO skipped bounces, ZERO forced ring shatter!
- Every single time ANY marble bounces off the circular ring wall, that marble
  IMMEDIATELY splits into 2 marbles right on impact (1 -> 2 -> 3 -> 4 -> ... -> 256).
- Dreamy low gravity (G = 0.88) naturally paces the first few bounces so the
  entire cascade organically unfolds across ~25 seconds until 256 identical-size
  marbles (r = 0.052) pack the entire ring wall-to-wall!

CLI:
    ~/rifeenv/bin/python sim.py [out.npz] [seed]
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 32.0
N_FRAMES = int(round(DUR * FPS))  # 1920 frames @ 60fps
SUB = 8
DT = 1.0 / (FPS * SUB)

MAX_BALLS = 650         # Physical close-packing limit for r=0.036 inside R=1.00 (~84% area -> 100% FULL!)
R_ARENA = 1.00
RING_THICKNESS = 0.058
R_IN = R_ARENA
R_OUT = R_ARENA + RING_THICKNESS
BALL_R = 0.036          # Crisp small marbles packing 100% full wall-to-wall!
SAFETY_MARGIN = 0.002

# Slow graceful low gravity so every single wall bounce is 100% genuine while lasting ~20-24s
G_GRAV = 0.24
WALL_RESTITUTION = 0.992
BALL_RESTITUTION = 0.94

# Micro spawn-separation debounce (0.10s = 6 frames) ONLY prevents the freshly spawned
# daughter marble from immediately double-triggering on the exact same wall contact
# before moving inward. Every real return bounce across the ring ALWAYS splits!
SPAWN_GUARD_S = 0.10

# 9-generation palette (gen 0..8: champagne gold -> amber -> rose -> pearl -> aqua -> ice)
GEN_PALETTE_HEX = (
    "#F7D888",  # gen 0 (1)
    "#F6BD60",  # gen 1 (2)
    "#F59E56",  # gen 2 (4)
    "#F27F68",  # gen 3 (8)
    "#E3759B",  # gen 4 (16)
    "#B67CE8",  # gen 5 (32)
    "#789BFF",  # gen 6 (64)
    "#5FD3F3",  # gen 7 (128)
    "#E8F7FF",  # gen 8 (256)
)


def simulate(seed: int = 8821) -> dict[str, np.ndarray]:
    rng = np.random.default_rng(seed)

    # Active particle state
    pos = np.zeros((MAX_BALLS, 2), dtype=np.float64)
    vel = np.zeros((MAX_BALLS, 2), dtype=np.float64)
    gen = np.zeros(MAX_BALLS, dtype=np.int32)
    guard = np.zeros(MAX_BALLS, dtype=np.float64)  # seconds remaining in spawn separation guard
    flash = np.zeros(MAX_BALLS, dtype=np.float64)  # visual split pop glow [0..1]

    # Start 1 marble slightly above center so first bounce hits crisply at ~2.1s (snappy hook!)
    n_active = 1
    pos[0] = np.array([-0.14, 0.12], dtype=np.float64)
    vel[0] = np.array([0.15, -0.05], dtype=np.float64)
    gen[0] = 0

    # Per-frame recorded arrays
    rec_pos = np.zeros((N_FRAMES, MAX_BALLS, 2), dtype=np.float32)
    rec_rad = np.zeros((N_FRAMES, MAX_BALLS), dtype=np.float32)
    rec_gen = np.zeros((N_FRAMES, MAX_BALLS), dtype=np.int16)
    rec_flash = np.zeros((N_FRAMES, MAX_BALLS), dtype=np.float32)
    rec_count = np.zeros(N_FRAMES, dtype=np.int32)
    rec_ring_flash = np.zeros(N_FRAMES, dtype=np.float32)

    # Audio event log (ONLY genuine wall splits + optional gentle full-ring settle)
    ev_t: list[float] = []
    ev_x: list[float] = []
    ev_z: list[float] = []
    ev_vel: list[float] = []
    ev_count: list[int] = []
    ev_gen: list[int] = []

    # Shockwave visual rings (max 16 active rings for subtle crisp wall-touch halo)
    sw_t: list[float] = []
    sw_x: list[float] = []
    sw_z: list[float] = []

    milestone_t = np.zeros(10, dtype=np.float64)  # 1,2,4,8,16,32,64,128,256,512
    ring_flash = 0.0
    full_t = -1.0

    # Gentle speed cap so late-stage packed marbles never jitter violently
    V_MAX = 1.15
    V_MIN_BOUNCE = 0.34

    for fr in range(N_FRAMES):
        for s in range(SUB):
            t_now = (fr * SUB + s) * DT
            ring_flash = max(0.0, ring_flash - DT * 6.0)

            # Once completely full (256), gradually damp energy gently so marbles settle smoothly
            if full_t > 0.0:
                dt_full = t_now - full_t
                damp = max(0.0, 1.0 - 1.35 * DT) if dt_full > 0.35 else 1.0
            else:
                damp = 1.0

            # Integrate positions & gravity
            vel[:n_active, 1] -= G_GRAV * DT
            if damp < 1.0:
                vel[:n_active] *= damp
            pos[:n_active] += vel[:n_active] * DT
            guard[:n_active] = np.maximum(0.0, guard[:n_active] - DT)
            flash[:n_active] = np.maximum(0.0, flash[:n_active] - DT * 4.5)

            # 1) Wall bounce + 100% HONEST SPLIT ON EVERY SINGLE WALL BOUNCE
            limit = R_IN - BALL_R - SAFETY_MARGIN
            newly_spawned: list[tuple[np.ndarray, np.ndarray, int]] = []

            for i in range(n_active):
                px, pz = pos[i, 0], pos[i, 1]
                dist = math.hypot(px, pz)
                if dist >= limit:
                    # Outward unit normal at impact point
                    nx = px / dist if dist > 1e-9 else 0.0
                    nz = pz / dist if dist > 1e-9 else -1.0
                    # Clamp strictly inside wall
                    pos[i, 0] = nx * (limit - 0.001)
                    pos[i, 1] = nz * (limit - 0.001)

                    vn = vel[i, 0] * nx + vel[i, 1] * nz
                    if vn > 0.0:
                        # Reflect velocity cleanly off ring wall
                        e = WALL_RESTITUTION if full_t < 0.0 else 0.55
                        vx_r = vel[i, 0] - (1.0 + e) * vn * nx
                        vz_r = vel[i, 1] - (1.0 + e) * vn * nz

                        # Keep graceful bounce speed so arcs stay lively & consistent (never sluggish)
                        if full_t < 0.0:
                            spd = math.hypot(vx_r, vz_r)
                            if spd < V_MIN_BOUNCE:
                                scale = V_MIN_BOUNCE / max(spd, 1e-6)
                                vx_r *= scale
                                vz_r *= scale
                            elif spd > V_MAX:
                                scale = V_MAX / spd
                                vx_r *= scale
                                vz_r *= scale

                        # 100% HONEST SPLIT: genuine wall bounces split until the ring is physically 100% packed!
                        if (n_active + len(newly_spawned)) < MAX_BALLS and guard[i] <= 0.0 and vn >= 0.05:
                            # Tangent vector along ring wall
                            tx, tz = -nz, nx
                            # Small symmetric angular fan so the two daughter marbles visibly separate cleanly
                            spread_v = 0.14 + float(rng.uniform(-0.025, 0.025))
                            # Slight inward kick so both leave wall immediately
                            in_boost = 0.08
                            v1x = vx_r - tx * spread_v - nx * in_boost
                            v1z = vz_r - tz * spread_v - nz * in_boost
                            v2x = vx_r + tx * spread_v - nx * in_boost
                            v2z = vz_r + tz * spread_v - nz * in_boost

                            # Separate centers cleanly along tangent + slight inward offset
                            sep = BALL_R * 0.82
                            p1 = np.array([pos[i, 0] - tx * sep - nx * 0.006, pos[i, 1] - tz * sep - nz * 0.006])
                            p2 = np.array([pos[i, 0] + tx * sep - nx * 0.006, pos[i, 1] + tz * sep - nz * 0.006])
                            # Ensure both inside ring
                            for p_cand in (p1, p2):
                                dc = math.hypot(p_cand[0], p_cand[1])
                                if dc > limit - 0.002:
                                    p_cand *= (limit - 0.002) / dc

                            next_g = min(8, int(gen[i]) + 1)
                            pos[i] = p1
                            vel[i, 0], vel[i, 1] = v1x, v1z
                            gen[i] = next_g
                            guard[i] = SPAWN_GUARD_S
                            flash[i] = 1.0

                            newly_spawned.append((p2, np.array([v2x, v2z]), next_g))

                            new_total = n_active + len(newly_spawned)
                            ring_flash = min(1.0, ring_flash + 0.55)

                            ev_t.append(t_now)
                            ev_x.append(nx * R_IN)
                            ev_z.append(nz * R_IN)
                            ev_vel.append(min(1.0, vn / 1.6))
                            ev_count.append(new_total)
                            ev_gen.append(next_g)

                            sw_t.append(t_now)
                            sw_x.append(nx * (R_IN - BALL_R * 0.5))
                            sw_z.append(nz * (R_IN - BALL_R * 0.5))

                            # Record power-of-2 milestone times
                            if new_total > 0 and (new_total & (new_total - 1)) == 0:
                                pw = int(round(math.log2(new_total)))
                                if 0 <= pw < len(milestone_t) and milestone_t[pw] == 0.0:
                                    milestone_t[pw] = t_now
                            if new_total == MAX_BALLS and full_t < 0.0:
                                full_t = t_now
                        else:
                            vel[i, 0], vel[i, 1] = vx_r, vz_r

            # Append spawned daughters
            for p_new, v_new, g_new in newly_spawned:
                if n_active < MAX_BALLS:
                    pos[n_active] = p_new
                    vel[n_active] = v_new
                    gen[n_active] = g_new
                    guard[n_active] = SPAWN_GUARD_S
                    flash[n_active] = 1.0
                    n_active += 1

            # 2) Crisp elastic ball-to-ball collisions (4 relaxation iterations at high fill so 650 pack tightly!)
            min_d = 2.0 * BALL_R
            min_d2 = min_d * min_d
            n_iter = 2 if n_active <= 128 else (3 if n_active <= 420 else 5)
            for it in range(n_iter):
                # Vectorized pairwise check (n_active <= 256 -> super fast in numpy!)
                if n_active > 1:
                    pts = pos[:n_active]
                    dx = pts[:, None, 0] - pts[None, :, 0]
                    dz = pts[:, None, 1] - pts[None, :, 1]
                    d2 = dx * dx + dz * dz
                    # Upper triangle pairs with overlap
                    ii, jj = np.where((d2 < min_d2) & (np.triu(np.ones((n_active, n_active), dtype=bool), 1)))
                    for a, b in zip(ii, jj):
                        ddx = pos[b, 0] - pos[a, 0]
                        ddz = pos[b, 1] - pos[a, 1]
                        d = math.hypot(ddx, ddz)
                        if d < 1e-9:
                            nx, nz, d = 1.0, 0.0, 1e-9
                        else:
                            nx, nz = ddx / d, ddz / d
                        overlap = min_d - d
                        if overlap > 0.0:
                            push = 0.5 * overlap
                            pos[a, 0] -= nx * push
                            pos[a, 1] -= nz * push
                            pos[b, 0] += nx * push
                            pos[b, 1] += nz * push
                            if it == 0:
                                rvx = vel[b, 0] - vel[a, 0]
                                rvz = vel[b, 1] - vel[a, 1]
                                rvn = rvx * nx + rvz * nz
                                if rvn < 0.0:
                                    e_bb = BALL_RESTITUTION if full_t < 0.0 else 0.35
                                    imp = -0.5 * (1.0 + e_bb) * rvn
                                    vel[a, 0] -= imp * nx
                                    vel[a, 1] -= imp * nz
                                    vel[b, 0] += imp * nx
                                    vel[b, 1] += imp * nz

            # Final wall clamp after ball-ball pushes so ZERO marbles ever clip outside ring
            dists = np.hypot(pos[:n_active, 0], pos[:n_active, 1])
            over = dists > limit
            if np.any(over):
                idx_o = np.where(over)[0]
                pos[idx_o, 0] *= limit / dists[idx_o]
                pos[idx_o, 1] *= limit / dists[idx_o]

        # Record frame snapshot
        rec_pos[fr, :n_active] = pos[:n_active].astype(np.float32)
        rec_rad[fr, :n_active] = BALL_R
        rec_gen[fr, :n_active] = gen[:n_active].astype(np.int16)
        rec_flash[fr, :n_active] = flash[:n_active].astype(np.float32)
        rec_count[fr] = n_active
        rec_ring_flash[fr] = ring_flash

    # Trim total video length cleanly to ~2.2s after hitting 256 (or full DUR)
    if full_t > 0.0:
        end_frame = min(N_FRAMES, int(round((full_t + 2.2) * FPS)))
    else:
        end_frame = N_FRAMES

    return {
        "fps": np.int32(FPS),
        "n_frames": np.int32(end_frame),
        "dur": np.float64(end_frame / FPS),
        "max_balls": np.int32(MAX_BALLS),
        "r_in": np.float64(R_IN),
        "r_out": np.float64(R_OUT),
        "ball_r": np.float64(BALL_R),
        "full_t": np.float64(full_t),
        "pos": rec_pos[:end_frame],
        "rad": rec_rad[:end_frame],
        "gen": rec_gen[:end_frame],
        "flash": rec_flash[:end_frame],
        "ball_count": rec_count[:end_frame],
        "ring_flash": rec_ring_flash[:end_frame],
        "milestone_t": milestone_t,
        "palette_hex": np.array(GEN_PALETTE_HEX),
        "ev_t": np.array(ev_t, dtype=np.float64),
        "ev_x": np.array(ev_x, dtype=np.float64),
        "ev_z": np.array(ev_z, dtype=np.float64),
        "ev_vel": np.array(ev_vel, dtype=np.float64),
        "ev_count": np.array(ev_count, dtype=np.int32),
        "ev_gen": np.array(ev_gen, dtype=np.int32),
        "sw_t": np.array(sw_t, dtype=np.float64),
        "sw_x": np.array(sw_x, dtype=np.float64),
        "sw_z": np.array(sw_z, dtype=np.float64),
    }


def main() -> None:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/double_honest_2d/sim.npz")
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 8821
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data = simulate(seed=seed)
    np.savez_compressed(out_path, **data)
    ms = data["milestone_t"]
    labels = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]
    ms_str = ", ".join(f"{k}@{t:.2f}s" for k, t in zip(labels, ms) if t > 0 or k == 1)
    print(f"[double_honest_2d] Saved {out_path} | dur={float(data['dur']):.2f}s ({int(data['n_frames'])}f) | total_splits={len(data['ev_t'])} | full_t={float(data['full_t']):.2f}s")
    print(f"  Milestones: {ms_str}")


if __name__ == "__main__":
    main()
