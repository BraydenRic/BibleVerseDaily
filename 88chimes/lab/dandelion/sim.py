"""Exact seamless simulation for dandelion/ — "1 wish · 400 glowing golden seeds".

    ~/rifeenv/bin/python sim.py <out.npz>

400 Fibonacci-phyllotaxis crystal dandelion seeds arranged on a luminous golden stem:
- 0.00 -> 2.00s: Full glowing spun-gold dandelion sphere shimmering gently in twilight breeze
- 2.00 -> 7.50s: Sweeping breeze peels seeds off in a hypnotic cascade into a soaring 3D golden wish spiral
- 7.50 -> 9.40s: All 400 glowing crystal parachutes dancing across the portrait sky ("WISH SENT")
- 9.40 -> 12.00s: Graceful magical coalescence smoothly back into exact Fibonacci dandelion clock (0.000000 seam!)
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_SEEDS = 400


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def main():
    out = sys.argv[1]
    t = np.arange(TOTAL, dtype=np.float64) / FPS

    # Exact Fibonacci sphere distribution for the 400 crystal dandelion pappus seeds!
    idx = np.arange(N_SEEDS, dtype=np.float64)
    phi = np.pi * (3.0 - np.sqrt(5.0))  # golden angle
    z_u = 1.0 - 2.0 * ((idx + 0.5) / N_SEEDS)
    r_xy = np.sqrt(np.maximum(0.0, 1.0 - z_u * z_u))
    th_u = phi * idx

    # Dandelion head center & radius (shifted slightly lower-left so the golden wish vortex sweeps up-right!)
    CENTER = np.array([-0.22, 0.0, -0.52], dtype=np.float64)
    R_HEAD = 1.38
    R_CORE = 0.24

    # Unit radial directions of all 400 seeds on the dandelion head
    dirs = np.stack([r_xy * np.cos(th_u), r_xy * np.sin(th_u), z_u], axis=-1)  # (400, 3)
    # Rest positions of pappus crown (outer tip) and seed stem base (on core)
    rest_tip = CENTER[None, :] + dirs * R_HEAD

    # Detach order: breeze sweeps gracefully from right-top to left-bottom (so visually it peels like a real dandelion!)
    peel_score = 0.65 * dirs[:, 0] + 0.45 * dirs[:, 2] + 0.20 * dirs[:, 1]
    order_rank = np.argsort(np.argsort(-peel_score)) / float(N_SEEDS - 1)  # 0 (first off) .. 1 (last off)

    T_BLOW0 = 1.95
    T_BLOW1 = 7.35
    T_RETURN0 = 9.35
    T_RETURN1 = 11.75

    # Individual detach times t_det[i] spanning 1.95 -> 6.80s
    t_det = T_BLOW0 + 4.85 * (order_rank ** 0.92)

    rng = np.random.default_rng(8901)
    # Per-seed soaring spiral wind trajectory parameters
    swirl_r = rng.uniform(0.65, 2.05, N_SEEDS)
    swirl_ph = rng.uniform(0.0, 2.0 * np.pi, N_SEEDS)
    swirl_spd = rng.uniform(1.15, 2.10, N_SEEDS)
    lift_z = rng.uniform(1.65, 3.65, N_SEEDS)
    drift_x = rng.uniform(-0.85, 1.85, N_SEEDS)
    drift_y = rng.uniform(-1.15, 1.15, N_SEEDS)

    tip_pos = np.zeros((TOTAL, N_SEEDS, 3), dtype=np.float32)
    base_pos = np.zeros((TOTAL, N_SEEDS, 3), dtype=np.float32)
    glow_arr = np.zeros((TOTAL, N_SEEDS), dtype=np.float32)
    attached_count = np.zeros(TOTAL, dtype=np.int32)
    stem_sway = np.zeros(TOTAL, dtype=np.float32)

    for f in range(TOTAL):
        tf = f / FPS
        om = 2.0 * np.pi * (tf / DUR)

        # Gentle breeze sway of the stem & dandelion head (exact periodic in om -> 0.000000 seam!)
        breeze = np.sin(om) * 0.08 + np.sin(2.0 * om) * 0.035
        stem_sway[f] = breeze
        sway_off = np.array([breeze * 1.4, 0.0, -abs(breeze) * 0.25])

        # Reassembly factor: 0 during flight, smoothly ramps 0 -> 1 over [9.35 .. 11.75s] back to rest!
        ret_f = smoothstep((tf - T_RETURN0) / (T_RETURN1 - T_RETURN0))

        # Per-seed flight progress u_fly in [0, 1]
        u_fly = smoothstep((tf - t_det) / 2.40)
        # Count still attached (before detach OR mostly reassembled)
        if tf < T_RETURN0:
            attached_count[f] = int(np.sum(tf < t_det))
        else:
            attached_count[f] = int(round(ret_f * N_SEEDS))

        # Attached state: tip at rest_tip + breeze wobble, base on core
        wobble = 0.035 * np.sin(4.0 * om + swirl_ph)[:, None] * dirs
        p_rest_tip = rest_tip + sway_off[None, :] + wobble
        p_rest_base = (CENTER + sway_off)[None, :] + dirs * R_CORE

        # Soaring 3D Golden Wish Vortex position!
        age = np.maximum(0.0, tf - t_det)
        ang_w = swirl_ph + swirl_spd * age
        # Sweeping rising portrait vortex spiraling gracefully up & across the 9:16 sky
        fx = p_rest_tip[:, 0] + (drift_x * 0.8 + swirl_r * 0.72 * np.cos(ang_w) - p_rest_tip[:, 0] * 0.35) * u_fly
        fy = p_rest_tip[:, 1] + (drift_y * 0.7 + swirl_r * 0.68 * np.sin(ang_w)) * u_fly
        fz = p_rest_tip[:, 2] + (lift_z * (0.45 * u_fly + 0.55 * np.sin(np.minimum(1.0, age / 4.2) * np.pi * 0.65))) * u_fly
        # Keep cleanly inside portrait frame Z in [-2.4, +2.05], X in [-2.2, +2.2]
        fx = np.clip(fx, -2.25, 2.25)
        fz = np.clip(fz, -2.45, 2.08)
        p_fly_tip = np.stack([fx, fy, fz], axis=-1)

        # Blend smoothly from flight back to rest_tip on ret_f -> 1 (exact 0.000000 seam at frame 0/720!)
        blend = u_fly * (1.0 - ret_f)
        cur_tip = (1.0 - blend)[:, None] * p_rest_tip + blend[:, None] * p_fly_tip

        # Seed tail hangs gracefully downward when airborne, or points radially to core when attached!
        tail_attached = p_rest_base
        tail_air = cur_tip + np.stack([
            -0.14 * np.cos(ang_w) * 0.5,
            -0.14 * np.sin(ang_w) * 0.5,
            np.full(N_SEEDS, -0.34),
        ], axis=-1)
        cur_base = (1.0 - blend)[:, None] * tail_attached + blend[:, None] * tail_air

        tip_pos[f] = cur_tip.astype(np.float32)
        base_pos[f] = cur_base.astype(np.float32)

        # Bioluminescent golden wish glow flares brightest as each seed detaches & dances in flight!
        det_flash = np.exp(-((tf - t_det) / 0.45) ** 2) * (1.0 - ret_f)
        twinkle = 0.65 + 0.35 * np.sin(6.0 * om + swirl_ph)
        glow_arr[f] = np.clip(0.32 + 0.58 * blend * twinkle + 0.65 * det_flash, 0.20, 1.45).astype(np.float32)

    # Exact seam error (at t=0 and t=DUR, blend=0 and sin(om)=0 -> identical!)
    seam_err = float(np.max(np.abs(tip_pos[0] - tip_pos[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        center=CENTER.astype(np.float32),
        t_det=t_det.astype(np.float32),
        t_blow0=np.float32(T_BLOW0),
        t_blow1=np.float32(T_BLOW1),
        t_return0=np.float32(T_RETURN0),
        tip_pos=tip_pos,
        base_pos=base_pos,
        glow=glow_arr,
        attached_count=attached_count,
        stem_sway=stem_sway,
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), {N_SEEDS} Fibonacci golden wish seeds, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
