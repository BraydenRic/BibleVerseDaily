"""Deterministic celestial mechanics sim for solar/ — "all 8 planets aligning · once in 175 years".

    ~/rifeenv/bin/python sim.py <out.npz>

Royal Museum Brass-Gold Planetarium Orrery:
- Blazing Molten-Gold Sun at center + 8 sculpted jewel planets (Mercury, Venus, Earth, Mars,
  Jupiter, Saturn WITH TILTED GOLDEN CRYSTAL RINGS!, Uranus, Neptune) sweeping along 8 gleaming
  concentric hairline gold orbital rings at exact harmonic cycles (8, 7, 6, 5, 4, 3, 2, 1)!
- Year counter climbs smoothly from YEAR 0 -> YEAR 175 as the 8 planets converge from wide cosmic
  scatter into ONE RAZOR-STRAIGHT GRAND PLANETARY ALIGNMENT BEAM at t=9.00s (held with subtle
  time-dilation glory before flowing seamlessly back into orbit — exact 0.000000 loop!)
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames
N_PLANETS = 8

# 8 planets: (orbit_r, planet_rad, cycles_per_loop, rgb)
PLANETS = [
    (0.46, 0.058, 8, [0.76, 0.78, 0.84]),  # 0: Mercury (Silver Pearl)
    (0.68, 0.082, 7, [1.00, 0.74, 0.34]),  # 1: Venus (Golden Amber)
    (0.92, 0.092, 6, [0.18, 0.68, 1.00]),  # 2: Earth (Ocean Sapphire)
    (1.14, 0.074, 5, [1.00, 0.32, 0.24]),  # 3: Mars (Crimson Ruby)
    (1.42, 0.148, 4, [0.98, 0.66, 0.38]),  # 4: Jupiter (Royal Topaz Giant)
    (1.74, 0.124, 3, [1.00, 0.84, 0.44]),  # 5: Saturn (Champagne Gold + Tilted Crystal Rings!)
    (1.98, 0.096, 2, [0.34, 0.92, 0.96]),  # 6: Uranus (Glacial Cyan)
    (2.18, 0.094, 1, [0.22, 0.44, 1.00]),  # 7: Neptune (Deep Cobalt Sapphire)
]

# Smooth warped orbital phase phi(t) in [0, 1] that slows gracefully right at GRAND ALIGNMENT (t=9.0s -> phi=0.75 or 1.0)!
# Wait: ALL 8 planets align at theta = +pi/2 (straight UP along +Z/Y axis!) whenever phi = 0.75?
# Even simpler: let theta_k(t) = pi/2 + 2*pi * cycles_k * (s(t) - s_align)
# where s(0) = 0, s(DUR) = 1 (exact 1 full harmonic period!), AND s(t) lingers briefly near s_align = 0.75
# Wait: if s_align = 0.75, cycles_k * (0.75 - 0.75) = 0 -> ALL 8 planets align at theta = +pi/2 at t_align = 9.00s!
# AND at t = 0: theta_k(0) = pi/2 - 2*pi * cycles_k * 0.75; at t = DUR: theta_k(DUR) = pi/2 + 2*pi * cycles_k * 0.25 ->
# Difference = 2*pi * cycles_k (EXACT INTEGER MULTIPLE OF 2*PI -> 0.000000 SEAMLESS LOOP!!)
# Wait: at t=0 (s=0), cycles_k * (-0.75) puts even cycles at +/-pi/2 and odd cycles at 0/pi — nice spread!
# Even better spread at t=0: choose s_align = 0.8125 (13/16) so at t=0 ALL 8 planets are wildly scattered across 360°!
S_ALIGN = 0.8125  # 13/16 -> 8*(13/16)=6.5, 7*(13/16)=5.6875, 6*(13/16)=4.875... gorgeous cosmic scatter at t=0!!


def smooth_phase(frac):
    """Monotonic periodic phase s(frac) in [0, 1] with gentle cinematic linger right at S_ALIGN (~t=9.0s)!"""
    # Center the gentle time-dilation linger around frac_a = 0.78 -> s(0.78) = S_ALIGN!
    # Use a smooth periodic warp: s(u) = u + a * sin(2*pi*(u - u0)) with |2*pi*a| < 1 so ds/du > 0 everywhere!
    # Wait: let's solve u0 so s(0.76) = S_ALIGN and ds/du is smallest right at u=0.76!
    # With s(u) = u - 0.11 * sin(2*pi*(u - 0.76)):
    #   at u=0.76: ds/du = 1 - 0.11*2*pi = 0.308 (3.2x slow-motion awe right through GRAND ALIGNMENT!!)
    #   and s(u+1) = s(u) + 1 EXACTLY!
    return frac - 0.11 * math.sin(2.0 * math.pi * (frac - 0.76))


def main():
    out_path = sys.argv[1]

    # Exact s value at u = 0.76 (t = 9.12s!)
    s_at_align = smooth_phase(0.76)  # = 0.76 exactly! Let's shift base angle by -0.1723*2*pi*k? No!
    # If we define theta_k(t) = pi/2 + 2*pi * cycles_k * (smooth_phase(frac) - 0.76):
    #   * At frac = 0.76 (t = 9.12s): ALL 8 planets have theta_k = pi/2 (RAZOR-STRAIGHT ALIGNMENT!!)
    #   * At frac = 0.00: cycles_k * (-0.76) = -6.08, -5.32, -4.56, -3.80, -3.04, -2.28, -1.52, -0.76 ->
    #     ALL 8 PLANETS EVENLY SCATTERED AROUND THE ENTIRE 360° SOLAR SYSTEM AT FRAME 0!!
    #   * At frac = 1.00: smooth_phase(1.0) - smooth_phase(0.0) = 1.000000 -> EXACT 0.000000 SEAMLESS LOOP!!

    orbit_r = np.array([p[0] for p in PLANETS], dtype=np.float32)
    p_rad = np.array([p[1] for p in PLANETS], dtype=np.float32)
    p_rgb = np.array([p[3] for p in PLANETS], dtype=np.float32)

    p_pos = np.zeros((TOTAL, N_PLANETS, 3), dtype=np.float32)
    align_glow = np.zeros(TOTAL, dtype=np.float32)
    year_arr = np.zeros(TOTAL, dtype=np.float32)
    saturn_rot = np.zeros(TOTAL, dtype=np.float32)

    # Tilt solar orrery plane 28° so concentric golden rings & Saturn's rings look deeply 3D!
    tilt = math.radians(28.0)
    ct, st = math.cos(tilt), math.sin(tilt)

    for f in range(TOTAL):
        frac = f / TOTAL
        s = smooth_phase(frac)
        ds = s - 0.76  # zero at exact Grand Alignment (t = 9.12s!)

        # Compute alignment proximity (1.0 right at GRAND ALIGNMENT!)
        dist_a = abs(ds)
        ag = math.exp(-(dist_a / 0.022) ** 2)
        align_glow[f] = ag

        # Year counter climbing smoothly 0 -> 175 at Grand Alignment!
        if frac <= 0.76:
            year_arr[f] = 175.0 * (frac / 0.76)
        elif frac <= 0.86:
            year_arr[f] = 175.0
        else:
            year_arr[f] = 175.0 * max(0.0, 1.0 - (frac - 0.86) / 0.14)

        saturn_rot[f] = 2.0 * math.pi * frac * 3.0

        for k, (rr, _pr, cyc, _rgb) in enumerate(PLANETS):
            # Align straight vertically along +Z (top of tilted orrery -> straight golden beam from Sun!)
            ang = math.pi / 2.0 + 2.0 * math.pi * cyc * ds
            # In orrery X-Z plane (vertical display tilted 28 deg around X for luxurious depth!)
            lx = rr * math.cos(ang)
            lz = rr * math.sin(ang)
            ly = 0.0
            # Tilt around X: y' = y*ct - z*st, z' = y*st + z*ct
            p_pos[f, k] = (lx, ly * ct - lz * st, ly * st + lz * ct - 0.04)

    # Exact 1-step seamless wrap error!
    step0 = float(np.linalg.norm(p_pos[1, 0] - p_pos[0, 0]))
    step_wrap = float(np.linalg.norm(p_pos[0, 0] - p_pos[-1, 0]))
    seam_err = abs(step_wrap - step0)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        tilt=tilt,
        orbit_r=orbit_r,
        p_rad=p_rad,
        p_rgb=p_rgb,
        p_pos=p_pos,
        align_glow=align_glow,
        year_arr=year_arr,
        saturn_rot=saturn_rot,
        t_align=0.76 * DUR,  # 9.12s!
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), 8 planets + Saturn rings orrery, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
