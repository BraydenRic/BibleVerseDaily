"""Simulation for spiral/ — "1,000 stars vs a black hole" (Relativistic Accretion Disk + Big Bang Rebirth!).

    ~/rifeenv/bin/python sim.py <out.npz>

1,000 glowing crystal stars swirl in a tilted 3D Keplerian accretion disk around a pitch-black
Event Horizon + blazing golden Einstein Photon Ring (12.00 s = 720 frames, 0.0000 loop!):
- 0.00–8.95 s: stars spiral inexorably inward, accelerating & heating from deep cosmic sapphire
  (outer rim) -> rose violet -> blazing molten gold (ISCO) before vanishing into the Event Horizon
  (live counter 1,000 -> 0 SINGULARITY!)
- 8.95–9.45 s: tense eerie 0.50 s Singularity breath as the photon ring blazes blinding gold
- 9.45–12.00 s: WHITE-GOLD BIG BANG REBIRTH launching all 1,000 stars smoothly back out to their
  EXACT t=0 orbital positions -> 0.0000 loop seam!
"""
import math
import sys
import numpy as np

FPS = 60
TOTAL_F = 720       # 12.00 s exact!
DUR = TOTAL_F / FPS
N_STARS = 1000
R_BH = 0.44         # Pitch-black Event Horizon radius!


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def main():
    out = sys.argv[1]
    rng = np.random.default_rng(2014)   # Interstellar year!
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    T_SING = 8.90    # Final star crosses Event Horizon -> 0 SINGULARITY!
    T_BANG = 9.42    # Explosive Big Bang Rebirth!

    # Initial 3D tilted accretion-disk distribution (r0 in [0.95, 2.35], spiral arm clustering!)
    u_r = np.linspace(0.0, 1.0, N_STARS, dtype=np.float32)
    rng.shuffle(u_r)
    r0 = 0.96 + 1.48 * (u_r ** 0.85)
    # 2 subtle logarithmic spiral arms + organic scatter
    arm = (np.arange(N_STARS) % 2) * math.pi
    theta0 = arm + 2.6 * np.log(r0 / 0.95) + rng.normal(0.0, 0.58, N_STARS).astype(np.float32)
    z_off0 = rng.normal(0.0, 0.065, N_STARS).astype(np.float32) * (r0 / 1.5)
    base_rad = rng.uniform(0.014, 0.036, N_STARS).astype(np.float32)

    # Scheduled swallow time per star (inner stars fall earlier, outer stars hold until T_SING!)
    # Smooth accelerating drain curve: starts gentle, cascades faster, final 10 stars dramatic finish at T_SING!
    rank_r = np.argsort(r0)
    t_fall = np.zeros(N_STARS, dtype=np.float32)
    u_order = np.linspace(0.0, 1.0, N_STARS, dtype=np.float32)
    # Power 0.72 so stars begin crossing around t=0.45s and speed up cleanly to T_SING = 8.90s!
    t_fall[rank_r] = 0.45 + (T_SING - 0.45) * (u_order ** 0.78)
    # Add tiny organic jitter so swallows look naturally fluid
    t_fall = np.clip(t_fall + rng.normal(0.0, 0.06, N_STARS).astype(np.float32), 0.35, T_SING)
    t_fall[rank_r[-1]] = T_SING

    # Tilt the accretion disk gracefully toward camera so viewer sees 3D ring depth + photon halo!
    TILT_X = math.radians(66.0)
    TILT_Z = math.radians(-14.0)
    cx_t, sx_t = math.cos(TILT_X), math.sin(TILT_X)
    cz_t, sz_t = math.cos(TILT_Z), math.sin(TILT_Z)

    def disk_to_world(x, y, z):
        # Rotate around X by TILT_X, then slightly around Y/Z for cinematic Interstellar tilt!
        y1 = y * cx_t - z * sx_t
        z1 = y * sx_t + z * cx_t
        x2 = x * cz_t - z1 * sz_t
        z2 = x * sz_t + z1 * cz_t
        return x2, y1, z2

    pos = np.zeros((TOTAL_F, N_STARS, 3), dtype=np.float32)
    rad = np.zeros((TOTAL_F, N_STARS), dtype=np.float32)
    rgb = np.zeros((TOTAL_F, N_STARS, 3), dtype=np.float32)
    stars_left = np.zeros(TOTAL_F, dtype=np.int32)
    bh_pulse = np.zeros(TOTAL_F, dtype=np.float32)

    COL_BLUE = np.array([0.14, 0.56, 1.00], dtype=np.float32)
    COL_ROSE = np.array([0.96, 0.32, 0.78], dtype=np.float32)
    COL_GOLD = np.array([1.00, 0.78, 0.22], dtype=np.float32)
    COL_HOT  = np.array([1.00, 0.96, 0.76], dtype=np.float32)

    # Precompute exact t=0 world positions for guaranteed 0.0000 Big Bang return seam!
    x0_d = r0 * np.cos(theta0)
    y0_d = r0 * np.sin(theta0)
    wx0, wy0, wz0 = disk_to_world(x0_d, y0_d, z_off0)
    pos0 = np.stack([wx0, wy0, wz0], axis=1).astype(np.float32)

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        if t < T_BANG:
            # Progress u in [0..1] toward each star's swallow time t_fall!
            u = np.clip(t / t_fall, 0.0, 1.0)
            alive = t < t_fall
            stars_left[f] = int(np.sum(alive))

            # Radius spirals from r0 -> R_BH * 0.85 accelerating quadratically as gravity deepens!
            r = r0 * (1.0 - (u ** 1.65)) + (R_BH * 0.85) * (u ** 1.65)
            # Keplerian orbital speed whips faster and faster as r shrinks!
            ang_spin = 1.65 * t + 7.2 * (u ** 2.2) / np.maximum(r0, 0.7)
            th = theta0 + ang_spin
            # Disk flattens razor-thin right near the photon sphere!
            zf = z_off0 * (1.0 - 0.85 * u)

            xd = r * np.cos(th)
            yd = r * np.sin(th)
            wx, wy, wz = disk_to_world(xd, yd, zf)
            pos[f, :, 0] = wx
            pos[f, :, 1] = wy
            pos[f, :, 2] = wz

            # Stars brighten & slightly spaghettify/pop right before crossing Event Horizon, then vanish!
            near_eh = np.clip((u - 0.88) / 0.12, 0.0, 1.0)
            rad[f] = np.where(alive, base_rad * (1.0 + 0.55 * np.sin(math.pi * near_eh)), 0.0)

            # Thermal black-hole Doppler color shift: cool blue outer -> orchid mid -> molten gold ISCO -> white-hot!
            heat = np.clip((2.15 - r) / (2.15 - R_BH), 0.0, 1.0)
            c = np.zeros((N_STARS, 3), dtype=np.float32)
            m1 = heat < 0.45
            u1 = np.clip(heat / 0.45, 0.0, 1.0)[:, None]
            m2 = (heat >= 0.45) & (heat < 0.82)
            u2 = np.clip((heat - 0.45) / 0.37, 0.0, 1.0)[:, None]
            u3 = np.clip((heat - 0.82) / 0.18, 0.0, 1.0)[:, None]
            c = np.where(m1[:, None], COL_BLUE * (1.0 - u1) + COL_ROSE * u1,
                np.where(m2[:, None], COL_ROSE * (1.0 - u2) + COL_GOLD * u2,
                                      COL_GOLD * (1.0 - u3) + COL_HOT * u3))
            rgb[f] = c

            # Photon ring intensifies as stars pour in and blazes during the Singularity hold!
            if t >= T_SING:
                bh_pulse[f] = 1.0 + 0.8 * math.sin(math.pi * (t - T_SING) / (T_BANG - T_SING))
            else:
                bh_pulse[f] = 0.25 + 0.75 * ((t / T_SING) ** 2.0)
        else:
            # BIG BANG REBIRTH (T_BANG -> DUR): explosive radial bloom from Singularity straight back to exact pos0!
            u_b = (t - T_BANG) / (DUR - T_BANG)
            # Fast explosive pop-out easing smoothly into exact orbital positions at t = 12.00 s!
            s = 1.0 - ((1.0 - u_b) ** 2.4)
            # Subtle vortex twist unwinding smoothly to 0 right at u_b = 1.0 -> EXACT 0.0000 seam!
            twist = (1.0 - s) * 2.2
            r_cur = (R_BH * 0.65) * (1.0 - s) + r0 * s
            th_cur = theta0 - twist
            zf_cur = z_off0 * s
            wx, wy, wz = disk_to_world(r_cur * np.cos(th_cur), r_cur * np.sin(th_cur), zf_cur)
            pos[f, :, 0] = wx
            pos[f, :, 1] = wy
            pos[f, :, 2] = wz

            rad[f] = base_rad * (0.25 + 0.75 * min(1.0, u_b / 0.22))
            # Cool smoothly from blinding white-gold Big Bang flash back to exact frame-0 thermal colors!
            flash = max(0.0, 1.0 - u_b / 0.45)
            heat0 = np.clip((2.15 - r0) / (2.15 - R_BH), 0.0, 1.0)
            m1 = heat0 < 0.45
            u1 = np.clip(heat0 / 0.45, 0.0, 1.0)[:, None]
            m2 = (heat0 >= 0.45) & (heat0 < 0.82)
            u2 = np.clip((heat0 - 0.45) / 0.37, 0.0, 1.0)[:, None]
            u3 = np.clip((heat0 - 0.82) / 0.18, 0.0, 1.0)[:, None]
            c0 = np.where(m1[:, None], COL_BLUE * (1.0 - u1) + COL_ROSE * u1,
                 np.where(m2[:, None], COL_ROSE * (1.0 - u2) + COL_GOLD * u2,
                                       COL_GOLD * (1.0 - u3) + COL_HOT * u3))
            rgb[f] = c0 * (1.0 - flash) + COL_HOT[None, :] * flash
            stars_left[f] = int(round(N_STARS * min(1.0, u_b / 0.35)))
            bh_pulse[f] = float(2.4 * math.exp(-(t - T_BANG) / 0.40) + 0.25)

    seam_err = float(np.max(np.abs(pos[0] - pos[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        pos=pos,
        rad=rad,
        rgb=rgb,
        stars_left=stars_left,
        bh_pulse=bh_pulse,
        r_bh=np.float32(R_BH),
        t_sing=np.float32(T_SING),
        t_bang=np.float32(T_BANG),
        t_fall=t_fall,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_STARS} stars, t_sing={T_SING:.2f}s, t_bang={T_BANG:.2f}s, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
