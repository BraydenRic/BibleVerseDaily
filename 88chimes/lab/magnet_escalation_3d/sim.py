"""3-Chapter 3D Magnetic Sphere Swarm Physics for `magnet_escalation_3d`
("50 -> 250 -> 1000 Magnet Power", 21.0s @ 60fps = 1,260 frames).

    ~/rifeenv/bin/python sim.py [out.npz]
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
CH_DUR = 7.0
CH_FRAMES = int(round(CH_DUR * FPS))  # 420
N_CH = 3
TOTAL_FRAMES = CH_FRAMES * N_CH  # 1260
SUB = 8
DT = 1.0 / (FPS * SUB)

# 22 x 22 x 2 = 968 glossy gunmetal steel spheres
NX, NY, NZ = 22, 22, 2
N_BALLS = NX * NY * NZ
R_BALL = 0.036
MAG_R = 0.25
MAG_H = 0.56
MAG_TILT = math.radians(17.0)  # iconic diagonal wand angle!

# Tilt basis for magnet cylinder local axis (tilted along +X toward upper-right)
AX = np.array([math.sin(MAG_TILT), 0.0, math.cos(MAG_TILT)], dtype=np.float64)


def mag_center_at(t_local: float) -> np.ndarray:
    """Smooth wand descent from upper-right -> dip over grid -> lift back up."""
    # Wand slides along its tilted axis!
    # t=0.0..2.1: descend from s=2.15 down to s=0.38 (bottom of cylinder at z ~ 0.14)
    # t=2.1..3.5: hold/hover right above the grid letting swarm lock on
    # t=3.5..6.4: lift smoothly back up to s=1.35 showing off the huge attached cluster
    # t=6.4..7.0: gentle hold before next chapter cut
    if t_local < 2.1:
        u = t_local / 2.1
        e = u * u * (3.0 - 2.0 * u)
        s = 2.15 + (0.40 - 2.15) * e
    elif t_local < 3.4:
        s = 0.40 + 0.02 * math.sin((t_local - 2.1) * 3.0)
    elif t_local < 6.3:
        u = (t_local - 3.4) / 2.9
        e = u * u * (3.0 - 2.0 * u)
        s = 0.40 + (1.32 - 0.40) * e
    else:
        s = 1.32
    base = np.array([0.0, 0.0, 0.16], dtype=np.float64)
    return base + AX * s


def simulate_chapter(power_strength: float, reach_radius: float, chain_attach: bool, seed: int):
    rng = np.random.default_rng(seed)
    # Build neat 22x22x2 centered grid on floor z=0
    xs = (np.arange(NX) - 0.5 * (NX - 1)) * (2.04 * R_BALL)
    ys = (np.arange(NY) - 0.5 * (NY - 1)) * (2.04 * R_BALL)
    zs = np.array([R_BALL, R_BALL + 1.88 * R_BALL])
    gx, gy, gz = np.meshgrid(xs, ys, zs, indexing="ij")
    pos = np.stack([gx.ravel(), gy.ravel(), gz.ravel()], axis=1).astype(np.float64)
    pos[:, 0] += rng.uniform(-0.001, 0.001, N_BALLS)
    pos[:, 1] += rng.uniform(-0.001, 0.001, N_BALLS)
    vel = np.zeros_like(pos)
    attached = np.zeros(N_BALLS, dtype=bool)

    out_pos = np.zeros((CH_FRAMES, N_BALLS, 3), dtype=np.float32)
    out_mag = np.zeros((CH_FRAMES, 3), dtype=np.float32)
    snap_t: list[float] = []
    snap_v: list[float] = []
    snap_x: list[float] = []

    t = 0.0
    for fr in range(CH_FRAMES):
        mc = mag_center_at(t)
        out_pos[fr] = pos.astype(np.float32)
        out_mag[fr] = mc.astype(np.float32)
        if fr == CH_FRAMES - 1:
            break

        for _ in range(SUB):
            t += DT
            mc_prev = mc
            mc = mag_center_at(t)
            mag_v = (mc - mc_prev) / DT

            # Vector from magnet center to each ball
            rel = pos - mc[None, :]
            # Project onto tilted cylinder axis AX
            h_proj = rel @ AX  # scalar along cylinder axis
            h_clamped = np.clip(h_proj, -0.5 * MAG_H, 0.5 * MAG_H)
            axis_pt = mc[None, :] + h_clamped[:, None] * AX[None, :]
            rad_vec = pos - axis_pt
            rad_dist = np.linalg.norm(rad_vec, axis=1) + 1e-8

            # Closest point on cylinder surface (sides + endcaps)
            # Distance from cylinder surface
            dr = np.maximum(0.0, rad_dist - MAG_R)
            dh = np.maximum(0.0, np.abs(h_proj) - 0.5 * MAG_H)
            surf_dist = np.sqrt(dr * dr + dh * dh) + 1e-4

            # Gravity
            vel[:, 2] -= 9.81 * DT

            # Magnetic attraction (inverse-power falloff within reach_radius!)
            # Pulls smoothly toward magnet cylinder core + slightly stronger near bottom pole!
            pole_bias = mc[None, :] - 0.12 * MAG_H * AX[None, :]
            to_mag = pole_bias - pos
            d_mag = np.linalg.norm(to_mag, axis=1) + 1e-6
            dir_mag = to_mag / d_mag[:, None]

            env = np.clip(1.0 - (surf_dist / reach_radius) ** 3.0, 0.0, 1.0)
            force = power_strength * env / ((surf_dist + 0.16) ** 2.35)
            # Only balls within reach (or firmly attached under strong power) cling tightly!
            hold_f = 26.0 if power_strength < 20.0 else (42.0 if power_strength < 80.0 else 75.0)
            force = np.where(attached & (surf_dist < reach_radius * 1.15), np.maximum(force, hold_f), force)
            vel += dir_mag * (force[:, None] * DT)

            # Drag / damping when near or attached to magnet so cluster settles rock-solid!
            near_mag = surf_dist < min(reach_radius * 0.65, 0.42)
            rel_v = vel - mag_v[None, :]
            damp = np.where(near_mag | attached, 0.90, 0.992)
            vel = mag_v[None, :] + rel_v * damp[:, None]
            # Extra floor friction on resting balls
            on_floor = (pos[:, 2] <= R_BALL + 0.004) & (~near_mag)
            vel[on_floor, 0] *= 0.88
            vel[on_floor, 1] *= 0.88

            pos += vel * DT

            # Cylinder solid exclusion (hard metallic surface of magnet!)
            rel = pos - mc[None, :]
            h_proj = rel @ AX
            h_clamped = np.clip(h_proj, -0.5 * MAG_H, 0.5 * MAG_H)
            axis_pt = mc[None, :] + h_clamped[:, None] * AX[None, :]
            rad_vec = pos - axis_pt
            rad_dist = np.linalg.norm(rad_vec, axis=1) + 1e-8
            in_h = np.abs(h_proj) < (0.5 * MAG_H + R_BALL)
            in_r = rad_dist < (MAG_R + R_BALL)
            hit_cyl = in_h & in_r
            if np.any(hit_cyl):
                idxs = np.where(hit_cyl)[0]
                for i in idxs:
                    # Push out either radially or axially (whichever is closer)
                    pen_r = (MAG_R + R_BALL) - rad_dist[i]
                    pen_h = (0.5 * MAG_H + R_BALL) - abs(h_proj[i])
                    if pen_r < pen_h:
                        nrm = rad_vec[i] / rad_dist[i]
                        pos[i] += nrm * pen_r
                    else:
                        sgn = 1.0 if h_proj[i] >= 0 else -1.0
                        nrm = AX * sgn
                        pos[i] += nrm * pen_h
                    rvn = float(np.dot(vel[i] - mag_v, nrm))
                    if rvn < 0.0:
                        if (not attached[i]) and (-rvn) > 0.35:
                            snap_t.append(t)
                            snap_v.append(min(3.5, -rvn))
                            snap_x.append(float(pos[i, 0]))
                        vel[i] -= 1.08 * rvn * nrm
                    attached[i] = True

            # Floor collision z >= R_BALL
            below = pos[:, 2] < R_BALL
            if np.any(below):
                pos[below, 2] = R_BALL
                vel[below, 2] = np.maximum(0.0, -0.25 * vel[below, 2])

            # Fast 3D spatial-hash sphere-sphere collision (2 passes for rock-solid packing!)
            cell_sz = 2.05 * R_BALL
            min_d = 2.0 * R_BALL
            min_d2 = min_d * min_d
            for _pass in range(2):
                # Grid coordinates
                ci = np.floor(pos / cell_sz).astype(np.int32)
                buckets: dict[tuple[int, int, int], list[int]] = {}
                for bi in range(N_BALLS):
                    key = (int(ci[bi, 0]), int(ci[bi, 1]), int(ci[bi, 2]))
                    buckets.setdefault(key, []).append(bi)
                for (kx, ky, kz), lst in buckets.items():
                    # Check within cell and +half of 26 neighbors
                    for ox in (0, 1):
                        for oy in (-1, 0, 1) if ox == 1 else (0, 1):
                            for oz in (-1, 0, 1) if (ox == 1 or oy == 1) else (0, 1):
                                nb = buckets.get((kx + ox, ky + oy, kz + oz))
                                if not nb:
                                    continue
                                same = (ox == 0 and oy == 0 and oz == 0)
                                for a_idx, i in enumerate(lst):
                                    start_b = a_idx + 1 if same else 0
                                    for b_idx in range(start_b, len(nb)):
                                        j = nb[b_idx]
                                        dx = pos[i, 0] - pos[j, 0]
                                        dy = pos[i, 1] - pos[j, 1]
                                        dz = pos[i, 2] - pos[j, 2]
                                        d2 = dx * dx + dy * dy + dz * dz
                                        if 1e-10 < d2 < min_d2:
                                            d = math.sqrt(d2)
                                            nx, ny, nz = dx / d, dy / d, dz / d
                                            ov = 0.5 * (min_d - d)
                                            pos[i, 0] += nx * ov; pos[i, 1] += ny * ov; pos[i, 2] += nz * ov
                                            pos[j, 0] -= nx * ov; pos[j, 1] -= ny * ov; pos[j, 2] -= nz * ov
                                            rvn = (vel[i, 0] - vel[j, 0]) * nx + (vel[i, 1] - vel[j, 1]) * ny + (vel[i, 2] - vel[j, 2]) * nz
                                            if rvn < 0.0:
                                                imp = -0.62 * rvn
                                                vel[i, 0] += imp * nx; vel[i, 1] += imp * ny; vel[i, 2] += imp * nz
                                                vel[j, 0] -= imp * nx; vel[j, 1] -= imp * ny; vel[j, 2] -= imp * nz
                                                if _pass == 0 and chain_attach and (-rvn) > 0.55 and (attached[i] or attached[j]):
                                                    if not attached[i] and surf_dist[i] < reach_radius * 0.95:
                                                        attached[i] = True
                                                        snap_t.append(t); snap_v.append(min(3.0, -rvn)); snap_x.append(float(pos[i, 0]))
                                                    elif not attached[j] and surf_dist[j] < reach_radius * 0.95:
                                                        attached[j] = True
                                                        snap_t.append(t); snap_v.append(min(3.0, -rvn)); snap_x.append(float(pos[j, 0]))

    n_lifted = int(np.sum(pos[:, 2] > 0.55))
    return out_pos, out_mag, np.array(snap_t, np.float32), np.array(snap_v, np.float32), np.array(snap_x, np.float32), n_lifted


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/magnet_escalation_3d/sim.npz")
    out.parent.mkdir(parents=True, exist_ok=True)
    # 3 Chapters: (label, power_strength, reach_radius, chain_attach, seed)
    chapters = [
        ("50 Magnet Power",    9.5, 0.27, False, 1901),
        ("250 Magnet Power",  38.0, 0.58, True,  1902),
        ("1000 Magnet Power", 240.0, 2.25, True, 1903),
    ]
    all_pos = np.zeros((TOTAL_FRAMES, N_BALLS, 3), dtype=np.float32)
    all_mag = np.zeros((TOTAL_FRAMES, 3), dtype=np.float32)
    all_st, all_sv, all_sx = [], [], []
    labels = []
    for ci, (lbl, pwr, rch, ca, sd) in enumerate(chapters):
        p, m, st, sv, sx, nl = simulate_chapter(pwr, rch, ca, sd)
        f0 = ci * CH_FRAMES
        all_pos[f0:f0 + CH_FRAMES] = p
        all_mag[f0:f0 + CH_FRAMES] = m
        all_st.append(st + ci * CH_DUR)
        all_sv.append(sv)
        all_sx.append(sx)
        labels.append(lbl)
        print(f"Chapter {ci+1} ({lbl}): lifted={nl}/{N_BALLS} balls, snaps={len(st)}", flush=True)

    hero_stills = np.array([
        60, 180, 360,
        CH_FRAMES + 180, CH_FRAMES + 360,
        2 * CH_FRAMES + 150, 2 * CH_FRAMES + 360,
    ], dtype=np.int32)

    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        ch_frames=np.int32(CH_FRAMES),
        total_frames=np.int32(TOTAL_FRAMES),
        r_ball=np.float32(R_BALL),
        mag_r=np.float32(MAG_R),
        mag_h=np.float32(MAG_H),
        mag_tilt=np.float32(MAG_TILT),
        ball_pos=all_pos,
        mag_pos=all_mag,
        snap_t=np.concatenate(all_st) if all_st else np.zeros(0, np.float32),
        snap_v=np.concatenate(all_sv) if all_sv else np.zeros(0, np.float32),
        snap_x=np.concatenate(all_sx) if all_sx else np.zeros(0, np.float32),
        labels=np.array(labels),
        hero_stills=hero_stills,
    )
    print(f"Saved {out} ({out.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
