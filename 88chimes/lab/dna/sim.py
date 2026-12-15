"""Simulation for dna/ — "watch 24 crystal pairs build DNA" (Vertical 3D Double-Helix Assembly!).

    ~/rifeenv/bin/python sim.py <out.npz>

24 jewel-colored base-pair rungs (A-T Emerald/Amber & C-G Ruby/Sapphire) fly in from left &
right and snap together mid-air along two intertwined growing Molten-Gold & Electric-Cyan
3D helical backbones (0.20–8.15 s), locking at 24/24 ("DOUBLE HELIX!") with an upward energy
pulse before gracefully unzipping cleanly back to frame 0 (12.00 s = 720 f, 0.0000 loop!).
"""
import math
import sys
import numpy as np

FPS = 60
TOTAL_F = 720       # 12.00 s exact!
DUR = TOTAL_F / FPS
N_RUNGS = 24
R_HELIX = 0.84
Z_BOT = -1.96
Z_TOP = +1.76
TURNS = 2.0         # 2.0 exact full helical turns!


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def main():
    out = sys.argv[1]
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    T_BUILD0 = 0.20
    T_DONE = 8.25      # Final rung #24 snaps together!
    T_UNZIP0 = 10.45   # Graceful unzip fade back to frame 0!

    # Deterministic A-T / C-G sequence for vivid alternating biological crystal jewel palette!
    rng = np.random.default_rng(1953)   # 1953 DNA double helix discovery year!
    pair_type = rng.integers(0, 4, N_RUNGS, dtype=np.int32)  # 0:A-T, 1:T-A, 2:C-G, 3:G-C
    # Base jewel colors (Left half, Right half):
    HALF_COLS = {
        0: ((0.10, 0.90, 0.60), (1.00, 0.72, 0.14)),  # A (emerald) - T (amber gold)
        1: ((1.00, 0.72, 0.14), (0.10, 0.90, 0.60)),  # T - A
        2: ((0.98, 0.16, 0.48), (0.16, 0.48, 1.00)),  # C (ruby rose) - G (sapphire)
        3: ((0.16, 0.48, 1.00), (0.98, 0.16, 0.48)),  # G - C
    }

    rung_z = np.linspace(Z_BOT, Z_TOP, N_RUNGS).astype(np.float32)
    rung_phi0 = np.linspace(0.0, TURNS * 2.0 * math.pi, N_RUNGS).astype(np.float32)
    snap_t = np.linspace(T_BUILD0 + 0.52, T_DONE, N_RUNGS).astype(np.float32)

    # Global majestic double-helix spin: exact 2*pi over 12.00 s -> 0.0000 rotational loop seam!
    spin_ang = (t_arr / DUR) * (2.0 * math.pi)

    # Precompute 48 half-rung transforms: (F, 48, 3) center pos, (F, 48) yaw angle, (F, 48) scale, (F, 48) emit
    half_pos = np.zeros((TOTAL_F, N_RUNGS * 2, 3), dtype=np.float32)
    half_yaw = np.zeros((TOTAL_F, N_RUNGS * 2), dtype=np.float32)
    half_scale = np.zeros((TOTAL_F, N_RUNGS * 2), dtype=np.float32)
    half_emit = np.zeros((TOTAL_F, N_RUNGS * 2), dtype=np.float32)
    half_rgb = np.zeros((N_RUNGS * 2, 3), dtype=np.float32)

    for k in range(N_RUNGS):
        c_a, c_b = HALF_COLS[int(pair_type[k])]
        half_rgb[2 * k] = c_a
        half_rgb[2 * k + 1] = c_b

    # Backbone growing curve progress & visibility
    helix_prog = np.zeros(TOTAL_F, dtype=np.float32)
    helix_vis = np.zeros(TOTAL_F, dtype=np.float32)
    pairs_done = np.zeros(TOTAL_F, dtype=np.int32)
    pulse_z = np.full(TOTAL_F, -9.0, dtype=np.float32)

    FLY_DUR = 0.48
    for f in range(TOTAL_F):
        t = float(t_arr[f])
        sp = float(spin_ang[f])
        pairs_done[f] = int(np.sum(snap_t <= t)) if t < T_UNZIP0 else N_RUNGS

        # Backbone grows smoothly up to 1.0 by T_DONE, then fades out during unzip!
        if t < T_BUILD0:
            helix_prog[f] = 0.0; helix_vis[f] = 0.0
        elif t < T_DONE:
            helix_prog[f] = float(np.clip((t - T_BUILD0) / (T_DONE - T_BUILD0), 0.0, 1.0))
            helix_vis[f] = 1.0
        elif t < T_UNZIP0:
            helix_prog[f] = 1.0; helix_vis[f] = 1.0
            # Radiant golden energy wave sweeping from Z_BOT -> Z_TOP after completion!
            u_p = (t - T_DONE) / (T_UNZIP0 - T_DONE)
            pulse_z[f] = Z_BOT + (Z_TOP - Z_BOT + 1.2) * (u_p * 1.4)
        else:
            u_u = float(smoothstep((t - T_UNZIP0) / (DUR - T_UNZIP0)))
            helix_prog[f] = 1.0
            helix_vis[f] = max(0.0, 1.0 - u_u)

        for k in range(N_RUNGS):
            z = float(rung_z[k])
            phi = float(rung_phi0[k]) + sp
            ts = float(snap_t[k])
            t0 = ts - FLY_DUR
            # Two opposite unit radial directions along this rung!
            dx, dy = math.cos(phi), math.sin(phi)
            # Final center of half-bar A (from r=0 to r=R_HELIX -> center at +0.5*R_HELIX) and B (-0.5*R_HELIX)
            if t < t0:
                half_scale[f, 2 * k] = 0.0
                half_scale[f, 2 * k + 1] = 0.0
            elif t < ts:
                u = (t - t0) / FLY_DUR
                s = 1.0 - ((1.0 - u) ** 2.6)   # crisp magnetic snap-in!
                r_off = 0.5 * R_HELIX + (1.0 - s) * 1.45
                sc_v = min(1.0, u / 0.25)
                half_pos[f, 2 * k] = (+r_off * dx, +r_off * dy, z)
                half_pos[f, 2 * k + 1] = (-r_off * dx, -r_off * dy, z)
                half_yaw[f, 2 * k] = phi
                half_yaw[f, 2 * k + 1] = phi
                half_scale[f, 2 * k] = sc_v
                half_scale[f, 2 * k + 1] = sc_v
                half_emit[f, 2 * k] = 0.85
                half_emit[f, 2 * k + 1] = 0.85
            elif t < T_UNZIP0:
                dt_s = t - ts
                snap_fl = 2.6 * math.exp(-dt_s / 0.18)
                # Upward golden completion wave glow!
                wave_fl = 2.8 * math.exp(-((z - pulse_z[f]) / 0.42) ** 2) if pulse_z[f] > -5.0 else 0.0
                r_off = 0.48 * R_HELIX
                half_pos[f, 2 * k] = (+r_off * dx, +r_off * dy, z)
                half_pos[f, 2 * k + 1] = (-r_off * dx, -r_off * dy, z)
                half_yaw[f, 2 * k] = phi
                half_yaw[f, 2 * k + 1] = phi
                half_scale[f, 2 * k] = 1.0
                half_scale[f, 2 * k + 1] = 1.0
                e_v = 0.45 + snap_fl + wave_fl
                half_emit[f, 2 * k] = e_v
                half_emit[f, 2 * k + 1] = e_v
            else:
                # Top-to-bottom staggered unzip & radial drift fade -> exact 0.0000 seam at frame 719!
                delay = (N_RUNGS - 1 - k) * 0.028
                dt_u = t - (T_UNZIP0 + delay)
                if dt_u <= 0.0:
                    r_off = 0.48 * R_HELIX
                    sc_v = 1.0
                    e_v = 0.65
                elif dt_u < 0.68:
                    u_u = dt_u / 0.68
                    r_off = 0.48 * R_HELIX + 1.15 * (u_u ** 1.8)
                    sc_v = max(0.0, 1.0 - u_u * u_u)
                    e_v = 0.65 + 1.8 * math.sin(math.pi * u_u)
                else:
                    r_off = 2.0
                    sc_v = 0.0
                    e_v = 0.0
                half_pos[f, 2 * k] = (+r_off * dx, +r_off * dy, z)
                half_pos[f, 2 * k + 1] = (-r_off * dx, -r_off * dy, z)
                half_yaw[f, 2 * k] = phi
                half_yaw[f, 2 * k + 1] = phi
                half_scale[f, 2 * k] = sc_v
                half_scale[f, 2 * k + 1] = sc_v
                half_emit[f, 2 * k] = e_v
                half_emit[f, 2 * k + 1] = e_v

    # Backbone high-res template points (unrotated, rotated live in Blender by spin_ang!)
    N_BB = 140
    u_bb = np.linspace(0.0, 1.0, N_BB, dtype=np.float32)
    z_bb = Z_BOT + (Z_TOP - Z_BOT) * u_bb
    ph_bb = u_bb * TURNS * 2.0 * math.pi
    bb_a = np.stack([R_HELIX * np.cos(ph_bb), R_HELIX * np.sin(ph_bb), z_bb], axis=1).astype(np.float32)
    bb_b = np.stack([-R_HELIX * np.cos(ph_bb), -R_HELIX * np.sin(ph_bb), z_bb], axis=1).astype(np.float32)

    # Sparkles emitted right at the center hydrogen-bond snap point (0, 0, rung_z[k]) on each lock-in!
    N_SP = 192
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for j in range(N_SP):
        rk = j % N_RUNGS
        ts = float(snap_t[rk])
        origin = np.array([0.0, 0.0, float(rung_z[rk])], dtype=np.float32)
        ang = rng.uniform(0, 2 * math.pi)
        spd = rng.uniform(0.35, 1.35)
        vz = rng.uniform(-0.35, 0.65)
        life = rng.uniform(0.60, 1.20)
        dt = t_arr - ts
        alive = (dt >= 0.0) & (dt < life) & (t_arr < DUR - 0.15)
        u = np.clip(dt / life, 0.0, 1.0)
        sp_pos[:, j, 0] = origin[0] + math.cos(ang) * spd * dt
        sp_pos[:, j, 1] = origin[1] + math.sin(ang) * spd * dt
        sp_pos[:, j, 2] = origin[2] + vz * dt
        sp_rad[:, j] = np.where(alive, 0.032 * np.sin(np.pi * u), 0.0)

    seam_err = float(np.max(np.abs(half_scale[0] - half_scale[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        half_pos=half_pos,
        half_yaw=half_yaw,
        half_scale=half_scale,
        half_emit=half_emit,
        half_rgb=half_rgb,
        bb_a=bb_a,
        bb_b=bb_b,
        spin_ang=spin_ang,
        helix_prog=helix_prog,
        helix_vis=helix_vis,
        pairs_done=pairs_done,
        snap_t=snap_t,
        r_helix=np.float32(R_HELIX),
        t_done=np.float32(T_DONE),
        t_unzip0=np.float32(T_UNZIP0),
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_RUNGS} DNA base pairs, t_done={T_DONE:.2f}s, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
