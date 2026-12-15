"""Exact seamless simulation for universe/ — MILESTONE #100: "13.8 billion years in 12s · wait for the end".

    ~/rifeenv/bin/python sim.py <out.npz>

600 cosmic crystal stars + sculpted Sapphire-Emerald Earth Jewel tracing the entire history of the Universe:
- 0.00 -> 1.40s: SINGULARITY (0.000s — 600 stars compressed into a trembling white-gold pinpoint)
- 1.40 -> 4.20s: BIG BANG INFLATION (explosive 3D golden-violet-sapphire cosmic expansion!)
- 4.20 -> 7.35s: GALAXIES & EARTH BORN (gravity forms a 2-arm crystal Milky Way + glowing sapphire Earth!)
- 7.35 -> 10.25s: 13.8 BILLION YEARS · AND HERE YOU ARE (600 stars bloom into a 3D golden celestial heart halo framing Earth!)
- 10.25 -> 12.00s: Cosmic convergence smoothly closing back into singularity (0.000000 seam)!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_STARS = 600


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def main():
    out = sys.argv[1]
    rng = np.random.default_rng(10001)

    CENTER = np.array([0.0, 0.0, -0.52], dtype=np.float64)

    # 1. Primordial Singularity (tiny dense humming core r < 0.09)
    idx = np.arange(N_STARS, dtype=np.float64)
    phi_g = np.pi * (3.0 - np.sqrt(5.0))
    z_u = 1.0 - 2.0 * ((idx + 0.5) / N_STARS)
    r_xy = np.sqrt(np.maximum(0.0, 1.0 - z_u * z_u))
    th_u = phi_g * idx
    unit_dir = np.stack([r_xy * np.cos(th_u), r_xy * np.sin(th_u), z_u], axis=-1)

    p_sing = CENTER[None, :] + unit_dir * rng.uniform(0.02, 0.09, (N_STARS, 1))

    # 2. Big Bang Inflation Blast Shell (expanding 3D fiery plasma sphere r = 1.1..2.35!)
    r_blast = rng.uniform(1.05, 2.35, N_STARS)
    p_blast = CENTER[None, :] + unit_dir * r_blast[:, None]

    # 3. 2-Arm Tilted Spiral Galaxy Vortex (r = 0.52..2.18)
    arm_id = (np.arange(N_STARS) % 2) * np.pi
    r_gal = 0.55 + 1.65 * (rng.uniform(0.0, 1.0, N_STARS) ** 0.72)
    th_gal0 = arm_id + 2.4 * r_gal + rng.normal(0.0, 0.24, N_STARS)
    z_gal_off = rng.normal(0.0, 0.14, N_STARS) * (1.2 - 0.35 * r_gal)

    # 4. Finale 3D Golden Celestial Heart Halo framing the Sapphire Earth!
    # 420 stars form a lush luminous 3D golden heart contour + 180 distant background starfield ring!
    p_heart = np.zeros((N_STARS, 3), dtype=np.float64)
    is_heart = np.zeros(N_STARS, dtype=np.float32)
    for i in range(N_STARS):
        if i < 420:
            is_heart[i] = 1.0
            u_h = (i / 420.0) * 2.0 * np.pi
            # Classic iconic parametric heart scaled cleanly to frame Earth inside [-1.85, +1.85]!
            hx = 16.0 * (np.sin(u_h) ** 3)
            hz = 13.0 * np.cos(u_h) - 5.0 * np.cos(2 * u_h) - 2.0 * np.cos(3 * u_h) - np.cos(4 * u_h)
            layer = rng.uniform(0.88, 1.12)
            p_heart[i, 0] = (hx / 16.0) * 1.92 * layer
            p_heart[i, 1] = rng.normal(0.0, 0.18)
            p_heart[i, 2] = CENTER[2] + (hz / 16.0) * 1.92 * layer + 0.16
        else:
            # Outer celestial halo constellation crown
            ang_o = ((i - 420) / 180.0) * 2.0 * np.pi
            ro = rng.uniform(2.05, 2.65)
            p_heart[i, 0] = ro * np.cos(ang_o)
            p_heart[i, 1] = rng.uniform(0.4, 1.8)
            p_heart[i, 2] = CENTER[2] + ro * np.sin(ang_o) * 1.15

    T_BANG = 1.40
    T_GAL = 4.20
    T_HEART = 7.35
    T_END_HOLD = 10.25

    pos = np.zeros((TOTAL, N_STARS, 3), dtype=np.float32)
    star_col = np.zeros((TOTAL, N_STARS, 3), dtype=np.float32)
    earth_scale = np.zeros(TOTAL, dtype=np.float32)
    earth_rot = np.zeros(TOTAL, dtype=np.float32)
    years_b = np.zeros(TOTAL, dtype=np.float32)  # cosmic clock 0.00 -> 13.80 billion years!
    flash_core = np.zeros(TOTAL, dtype=np.float32)

    # Cosmic star palette (violet-sapphire-cyan-gold nebula!)
    star_hue_t = rng.uniform(0.0, 1.0, N_STARS)
    star_size = rng.uniform(0.024, 0.056, N_STARS).astype(np.float32)

    for f in range(TOTAL):
        tf = f / FPS
        om = 2.0 * np.pi * (tf / DUR)  # 1 exact period -> 0.000000 seam!

        # Rotating tilted galaxy snapshot at time tf
        th_g = th_gal0 + 2.0 * om  # 2 full galactic turns!
        gx0 = r_gal * np.cos(th_g)
        gy0 = r_gal * np.sin(th_g)
        gz0 = z_gal_off
        # Tilt galaxy 52° toward camera so spiral arms shine gloriously in portrait!
        tilt = np.radians(52.0)
        p_gal = np.stack([
            gx0,
            gy0 * np.cos(tilt) - gz0 * np.sin(tilt),
            CENTER[2] + gy0 * np.sin(tilt) + gz0 * np.cos(tilt),
        ], axis=-1)

        # Gentle breathing rotation on final celestial heart
        h_sway = 0.16 * np.sin(2.0 * om)
        ch, sh_ = np.cos(h_sway), np.sin(h_sway)
        p_h_now = np.stack([
            p_heart[:, 0] * ch - p_heart[:, 1] * sh_,
            p_heart[:, 0] * sh_ + p_heart[:, 1] * ch,
            p_heart[:, 2],
        ], axis=-1)

        # Phase weights
        w_bang = smoothstep((tf - T_BANG) / 1.15)
        w_gal = smoothstep((tf - T_GAL) / 1.95)
        w_hrt = smoothstep((tf - T_HEART) / 1.55)
        w_ret = smoothstep((tf - T_END_HOLD) / (DUR - T_END_HOLD - 0.10))

        # Blend: Singularity -> Big Bang Blast -> Spiral Galaxy -> Celestial Heart -> Singularity!
        p_stage1 = (1.0 - w_bang) * p_sing + w_bang * p_blast
        p_stage2 = (1.0 - w_gal) * p_stage1 + w_gal * p_gal
        p_stage3 = (1.0 - w_hrt) * p_stage2 + w_hrt * p_h_now
        p_now = (1.0 - w_ret) * p_stage3 + w_ret * p_sing
        pos[f] = p_now.astype(np.float32)

        # Cosmic color evolution:
        # Singularity/Bang = blinding white-gold plasma -> Galaxy = electric sapphire/violet/cyan/gold -> Heart = radiant rose-gold & champagne!
        # Galaxy nebula colors
        r_g = np.where(star_hue_t < 0.45, 0.28, np.where(star_hue_t < 0.75, 0.68, 1.0))
        g_g = np.where(star_hue_t < 0.45, 0.72, np.where(star_hue_t < 0.75, 0.36, 0.78))
        b_g = np.where(star_hue_t < 0.45, 1.00, np.where(star_hue_t < 0.75, 1.00, 0.30))

        # Celestial Heart colors (warm golden heart + sapphire outer stars!)
        r_h = np.where(is_heart > 0.5, 1.00, 0.45)
        g_h = np.where(is_heart > 0.5, 0.72 + 0.14 * star_hue_t, 0.78)
        b_h = np.where(is_heart > 0.5, 0.24 + 0.20 * star_hue_t, 1.00)

        # Plasma gold-white at Singularity & Bang!
        plasma = (1.0 - w_gal) + w_ret
        plasma = np.clip(plasma, 0.0, 1.0)
        rc = plasma * 1.0 + (1.0 - plasma) * ((1.0 - w_hrt) * r_g + w_hrt * r_h)
        gc = plasma * 0.86 + (1.0 - plasma) * ((1.0 - w_hrt) * g_g + w_hrt * g_h)
        bc = plasma * 0.52 + (1.0 - plasma) * ((1.0 - w_hrt) * b_g + w_hrt * b_h)
        star_col[f, :, 0] = rc
        star_col[f, :, 1] = gc
        star_col[f, :, 2] = bc

        # Sapphire-Emerald Earth sphere emerges smoothly during Galaxy phase (9.2B yrs = 4.5B yrs ago!)
        e_in = smoothstep((tf - 5.20) / 1.45)
        e_out = 1.0 - smoothstep((tf - T_END_HOLD) / 1.10)
        earth_scale[f] = float(e_in * e_out)
        earth_rot[f] = float(2.0 * om)

        # Singularity/Bang flash core glow
        bang_flash = np.exp(-((tf - T_BANG) / 0.35) ** 2)
        sing_glow = (1.0 - w_bang) + w_ret
        flash_core[f] = float(np.clip(0.85 * sing_glow + 1.5 * bang_flash, 0.0, 2.0))

        # Cosmic timeline clock (0.00 -> 13.80 billion years!)
        if tf < T_BANG:
            years_b[f] = 0.0
        elif tf <= T_HEART + 0.45:
            u_y = np.clip((tf - T_BANG) / (T_HEART + 0.45 - T_BANG), 0.0, 1.0)
            years_b[f] = float(13.80 * (u_y ** 1.15))
        elif tf <= T_END_HOLD:
            years_b[f] = 13.80
        else:
            years_b[f] = float(13.80 * (1.0 - w_ret))

    seam_err = float(np.max(np.abs(pos[0] - pos[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        center=CENTER.astype(np.float32),
        pos=pos,
        star_col=star_col,
        star_size=star_size,
        earth_scale=earth_scale,
        earth_rot=earth_rot,
        years_b=years_b,
        flash_core=flash_core,
        t_bang=np.float32(T_BANG),
        t_gal=np.float32(T_GAL),
        t_heart=np.float32(T_HEART),
        t_end_hold=np.float32(T_END_HOLD),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), MILESTONE #100 UNIVERSE ({N_STARS} stars + Earth + Celestial Heart), seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
