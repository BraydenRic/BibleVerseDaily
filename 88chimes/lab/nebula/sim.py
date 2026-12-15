"""Exact seamless simulation for nebula/ — "from 1 atom to a golden nebula · as above, so below".

    ~/rifeenv/bin/python sim.py <out.npz>

500 luminous cosmic crystal particles + 3 tilting brushed-gold quantum/orbital rings tracing
a mesmerizing Powers-of-10 cosmic scale shift over 12.00s (0.000000 seam):
- 0.00 -> 2.75s: 1 SINGLE ATOM (10^-10 m) — golden nucleus + 3 intersecting 3D quantum electron rings!
- 2.75 -> 6.10s: SOLAR SYSTEM (10^11 m) — orbital rings flatten into ecliptic plane with glowing orbiting worlds!
- 6.10 -> 9.80s: GOLDEN NEBULA (10^21 m) — 500 sapphire-amethyst-gold stars swirl in a vast cosmic spiral ("AS ABOVE, SO BELOW")!
- 9.80 -> 12.00s: Seamless reverse zoom collapsing right back into 1 spinning crystal atom!
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(FPS * DUR)  # 720 frames
N_PTS = 500


def smoothstep(x):
    c = np.clip(x, 0.0, 1.0)
    return c * c * (3.0 - 2.0 * c)


def main():
    out = sys.argv[1]
    rng = np.random.default_rng(10601)
    CENTER = np.array([0.0, 0.0, -0.52], dtype=np.float64)

    # First 18 particles = quantum electrons -> planets -> bright nebula anchor stars!
    # Next 482 particles = compact atomic nucleus halo -> asteroid belt -> 500-star amethyst-gold spiral nebula!
    idx = np.arange(N_PTS)
    ring_id = idx % 3  # 0, 1, 2 for the 3 intersecting Bohr orbital rings!
    ph0 = rng.uniform(0.0, 2.0 * np.pi, N_PTS)

    # 3 Bohr orbital ring tilts (60° symmetrical trefoil atom!)
    RING_TILTS = [
        (np.radians(62.0), np.radians(0.0)),
        (np.radians(62.0), np.radians(120.0)),
        (np.radians(62.0), np.radians(240.0)),
    ]

    # Atom rest radii: first 18 orbit on r=1.52 shells; remaining 482 form shimmering proton/neutron core (r=0.08..0.38)!
    r_atom_core = rng.uniform(0.08, 0.38, N_PTS)
    phi_g = np.pi * (3.0 - np.sqrt(5.0))
    z_u = 1.0 - 2.0 * ((idx + 0.5) / N_PTS)
    r_xy = np.sqrt(np.maximum(0.0, 1.0 - z_u * z_u))
    th_u = phi_g * idx
    unit_s = np.stack([r_xy * np.cos(th_u), r_xy * np.sin(th_u), z_u], axis=-1)

    # Nebula spiral galaxy target parameters (3 luminous sweeping cosmic arms!)
    arm_k = (idx % 3) * (2.0 * np.pi / 3.0)
    r_neb = 0.25 + 2.05 * (rng.uniform(0.0, 1.0, N_PTS) ** 0.78)
    th_neb0 = arm_k + 2.2 * r_neb + rng.normal(0.0, 0.28, N_PTS)
    z_neb_off = rng.normal(0.0, 0.22, N_PTS) * (1.25 - 0.35 * r_neb)

    T_SOL = 2.70
    T_NEB = 6.00
    T_RET = 9.75

    pos = np.zeros((TOTAL, N_PTS, 3), dtype=np.float32)
    col = np.zeros((TOTAL, N_PTS, 3), dtype=np.float32)
    pt_size = np.where(idx < 18, 0.095, rng.uniform(0.026, 0.058, N_PTS)).astype(np.float32)
    ring_tilt_fac = np.zeros(TOTAL, dtype=np.float32)  # 1=Bohr 3D atom, 0=flat solar plane
    ring_scale = np.zeros(TOTAL, dtype=np.float32)
    exp_pow = np.zeros(TOTAL, dtype=np.float32)        # log10(meters): -10 -> +11 -> +21!

    hue_t = rng.uniform(0.0, 1.0, N_PTS)

    for f in range(TOTAL):
        tf = f / FPS
        om = 2.0 * np.pi * (tf / DUR)  # exact 1 full period -> 0.000000 seam!

        w_sol = smoothstep((tf - T_SOL) / 2.20)
        w_neb = smoothstep((tf - T_NEB) / 2.30)
        w_ret = smoothstep((tf - T_RET) / (DUR - T_RET - 0.12))

        # Scale transitions cleanly back to 0 at seam!
        s_sol = w_sol * (1.0 - w_ret)
        s_neb = w_neb * (1.0 - w_ret)

        ring_tilt_fac[f] = float(1.0 - s_sol)
        ring_scale[f] = float(1.0 + 0.15 * s_sol - 0.85 * s_neb)

        # Powers-of-10 exponent (-10 -> +11 -> +21 -> -10!)
        exp_pow[f] = float(-10.0 + 21.0 * s_sol + 10.0 * s_neb)

        # 1. Atom state (18 electrons zipping 4x around 3 Bohr shells + 482 tightly clustered glowing nucleus particles!)
        p_atom = np.zeros((N_PTS, 3), dtype=np.float64)
        # Nucleus cluster spins slowly
        c_n, s_n = np.cos(om), np.sin(om)
        p_atom[:, 0] = (unit_s[:, 0] * c_n - unit_s[:, 1] * s_n) * r_atom_core
        p_atom[:, 1] = (unit_s[:, 0] * s_n + unit_s[:, 1] * c_n) * r_atom_core
        p_atom[:, 2] = CENTER[2] + unit_s[:, 2] * r_atom_core

        for i in range(18):
            rk = ring_id[i]
            tx, tz = RING_TILTS[rk]
            ang_e = ph0[i] + 4.0 * om  # 4 exact electron orbits -> 0.000000 seam!
            r_sh = 1.52
            ex0, ey0, ez0 = r_sh * np.cos(ang_e), r_sh * np.sin(ang_e), 0.0
            # Tilt X by tx, then Z by tz
            ey1 = ey0 * np.cos(tx) - ez0 * np.sin(tx)
            ez1 = ey0 * np.sin(tx) + ez0 * np.cos(tx)
            ex2 = ex0 * np.cos(tz) - ey1 * np.sin(tz)
            ey2 = ex0 * np.sin(tz) + ey1 * np.cos(tz)
            p_atom[i] = [ex2, ey2, CENTER[2] + ez1]

        # 2. Solar System state (flattened ecliptic disk tilted 32° toward camera!)
        r_pl = np.where(idx < 18, 0.55 + 1.45 * (idx / 17.0), 0.65 + 1.45 * (rng.uniform(0, 1) if False else (r_neb - 0.25) / 2.05))
        ang_s = ph0 + np.where(idx < 18, 3.0, 1.0) * om
        sx0 = r_pl * np.cos(ang_s)
        sy0 = r_pl * np.sin(ang_s)
        sz0 = np.where(idx < 18, 0.0, z_neb_off * 0.25)
        t_sol_ang = np.radians(48.0)
        p_sol = np.stack([
            sx0,
            sy0 * np.cos(t_sol_ang) - sz0 * np.sin(t_sol_ang),
            CENTER[2] + sy0 * np.sin(t_sol_ang) + sz0 * np.cos(t_sol_ang),
        ], axis=-1)

        # 3. Swirling 3-Arm Golden-Amethyst Cosmic Nebula (tilted 54° toward camera!)
        th_n = th_neb0 + 2.0 * om
        nx0 = r_neb * np.cos(th_n)
        ny0 = r_neb * np.sin(th_n)
        nz0 = z_neb_off
        t_neb_ang = np.radians(56.0)
        p_neb = np.stack([
            nx0,
            ny0 * np.cos(t_neb_ang) - nz0 * np.sin(t_neb_ang),
            CENTER[2] + ny0 * np.sin(t_neb_ang) + nz0 * np.cos(t_neb_ang),
        ], axis=-1)

        # Smooth blend Atom -> Solar System -> Nebula -> Atom!
        p_mid = (1.0 - s_sol) * p_atom + s_sol * p_sol
        p_now = (1.0 - s_neb) * p_mid + s_neb * p_neb
        pos[f] = p_now.astype(np.float32)

        # Color evolution:
        # Atom: molten-gold nucleus + electric cyan electrons
        c_atom = np.where(
            (idx < 18)[:, None],
            np.array([[0.22, 0.88, 1.0]]),
            np.array([[1.0, 0.72, 0.20]]),
        )
        # Nebula: royal amethyst-violet, sapphire cyan & 24K liquid gold stardust!
        r_c = np.where(hue_t < 0.35, 0.68, np.where(hue_t < 0.68, 0.24, 1.00))
        g_c = np.where(hue_t < 0.35, 0.28, np.where(hue_t < 0.68, 0.76, 0.74))
        b_c = np.where(hue_t < 0.35, 1.00, np.where(hue_t < 0.68, 1.00, 0.22))
        c_neb = np.stack([r_c, g_c, b_c], axis=-1)

        col[f] = ((1.0 - s_neb) * c_atom + s_neb * c_neb).astype(np.float32)

    seam_err = float(np.max(np.abs(pos[0] - pos[-1])))

    np.savez_compressed(
        out,
        fps=FPS,
        dur=DUR,
        center=CENTER.astype(np.float32),
        pos=pos,
        col=col,
        pt_size=pt_size,
        ring_tilt_fac=ring_tilt_fac,
        ring_scale=ring_scale,
        exp_pow=exp_pow,
        t_sol=np.float32(T_SOL),
        t_neb=np.float32(T_NEB),
        t_ret=np.float32(T_RET),
    )
    print(f"wrote {out}: {TOTAL} f ({DUR:.2f}s), Powers-of-10 Atom->Solar->Golden Nebula ({N_PTS} pts), seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
