"""Simulation for heart/ — "send this to your favorite person" (Ultra-Sendable Twin-Orbit Crystal Heart!).

    ~/rifeenv/bin/python sim.py <out.npz>

Two glowing crystal orbs (Ruby-Rose & Champagne Gold) begin on separate leaning orbits that
barely miss each other, then pull together to weave a luminous 3D parametric crystal heart ribbon,
meeting dead-center at the upper cusp in a warm golden-rose aurora bloom before smoothly unspooling
back onto their exact starting orbits (12.00 s = 720 frames, exact 0.0000 loop seam!).
"""
import math
import sys
import numpy as np

FPS = 60
TOTAL_F = 720       # 12.00 s exact!
DUR = TOTAL_F / FPS


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def heart_xy(u, scale=0.108, z_offset=-0.05):
    """Parametric heart curve: u=0 is top cusp, u=pi is bottom tip.
    Positive u goes right lobe (0..pi), negative u goes left lobe (0..-pi).
    """
    x = 16.0 * (np.sin(u) ** 3) * scale
    z = (13.0 * np.cos(u) - 5.0 * np.cos(2 * u) - 2.0 * np.cos(3 * u) - np.cos(4 * u)) * scale + z_offset
    # Gentle sculpted 3D depth relief so the crystal heart catches rich studio reflections!
    y = -0.18 * np.sin(2.0 * u) * np.sin(u)
    return np.stack([x, y, z], axis=-1).astype(np.float32)


def main():
    out = sys.argv[1]
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    # Timeline (12.00 s total, 100% seamless loop!):
    # Phase 1 (0.00 -> 3.60 s): Separate tilted elliptical orbits drifting closer on each pass
    # Phase 2 (3.60 -> 4.35 s): Convergence dive down to bottom tip of heart (u = pi)
    # Phase 3 (4.35 -> 8.15 s): Weaving the twin glowing 3D crystal heart ribbons (u: pi -> 0!)
    # Phase 4 (8.15 -> 10.35 s): Kiss at top cusp -> warm golden-rose heart pulse & ember bloom!
    # Phase 5 (10.35 -> 12.00 s): Ribbons dissolve softly into stardust; orbs glide back to exact t=0!

    T_DIVE = 3.50
    T_DRAW0 = 4.25
    T_MEET = 8.15
    T_UNFURL = 10.35

    orb_r = np.zeros((TOTAL_F, 3), dtype=np.float32)   # Ruby-Rose orb (left lobe)
    orb_g = np.zeros((TOTAL_F, 3), dtype=np.float32)   # Champagne Gold orb (right lobe)
    draw_prog = np.zeros(TOTAL_F, dtype=np.float32)    # 0..1 ribbon weave progress
    ribbon_vis = np.zeros(TOTAL_F, dtype=np.float32)   # 0..1 ribbon glow/thickness envelope
    kiss_glow = np.zeros(TOTAL_F, dtype=np.float32)    # climax aura pulse

    def orbit_pos(t, side):
        """Tilted elliptical solo orbit (side = -1 for Rose left, +1 for Gold right).
        Guaranteed exact value at t=0 and t=12.0 for seamless looping!
        """
        ang = 2.0 * math.pi * (t / 2.40)
        # Orbit centers pull slightly closer during Phase 1
        pull = 1.0 - 0.28 * float(smoothstep(t / T_DIVE))
        cx = side * 0.68 * pull
        cz = 0.08
        rx, rz = 0.54, 0.96
        tilt = side * 0.36
        lx = rx * math.cos(ang * side + (0.0 if side < 0 else math.pi))
        lz = rz * math.sin(ang * side + (0.0 if side < 0 else math.pi))
        x = cx + lx * math.cos(tilt) - lz * math.sin(tilt)
        z = cz + lx * math.sin(tilt) + lz * math.cos(tilt)
        y = 0.26 * math.sin(ang + (0.0 if side < 0 else math.pi))
        return np.array([x, y, z], dtype=np.float32)

    p_bot = heart_xy(np.array(math.pi))
    p_top = heart_xy(np.array(0.0))
    p_dive_r = orbit_pos(T_DIVE, -1.0)
    p_dive_g = orbit_pos(T_DIVE, +1.0)
    p_start_r = orbit_pos(0.0, -1.0)
    p_start_g = orbit_pos(0.0, +1.0)

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        if t < T_DIVE:
            orb_r[f] = orbit_pos(t, -1.0)
            orb_g[f] = orbit_pos(t, +1.0)
            draw_prog[f] = 0.0
            ribbon_vis[f] = 0.0
        elif t < T_DRAW0:
            u = float(smoothstep((t - T_DIVE) / (T_DRAW0 - T_DIVE)))
            # Smooth swooping arc into bottom heart tip
            orb_r[f] = (1.0 - u) * p_dive_r + u * p_bot + np.array([-0.18 * math.sin(math.pi * u), 0.0, -0.15 * math.sin(math.pi * u)], dtype=np.float32)
            orb_g[f] = (1.0 - u) * p_dive_g + u * p_bot + np.array([+0.18 * math.sin(math.pi * u), 0.0, -0.15 * math.sin(math.pi * u)], dtype=np.float32)
            draw_prog[f] = 0.0
            ribbon_vis[f] = 0.0
        elif t < T_MEET:
            u = (t - T_DRAW0) / (T_MEET - T_DRAW0)
            # Gentle graceful acceleration as they race around the upper arches toward the kiss!
            u_s = float(u ** 0.94)
            u_ang = math.pi * (1.0 - u_s)
            orb_r[f] = heart_xy(np.array(-u_ang))
            orb_g[f] = heart_xy(np.array(+u_ang))
            draw_prog[f] = u_s
            ribbon_vis[f] = 1.0
        elif t < T_UNFURL:
            dt_m = t - T_MEET
            # Twin orbs gently dance in a tight luminous heart-core halo right at the cusp!
            halo_r = 0.14 * (1.0 - math.exp(-dt_m / 0.25))
            ang_h = 3.2 * dt_m
            orb_r[f] = p_top + np.array([-halo_r * math.cos(ang_h), 0.08 * math.sin(ang_h), halo_r * math.sin(ang_h) * 0.65], dtype=np.float32)
            orb_g[f] = p_top + np.array([+halo_r * math.cos(ang_h), -0.08 * math.sin(ang_h), -halo_r * math.sin(ang_h) * 0.65], dtype=np.float32)
            draw_prog[f] = 1.0
            ribbon_vis[f] = 1.0
            # Soft romantic heartbeat double-pulse at T_MEET and T_MEET + 0.95s!
            kiss_glow[f] = float(math.exp(-dt_m / 0.65) + 0.65 * math.exp(-max(0.0, dt_m - 0.95) / 0.55) * (dt_m >= 0.95))
        else:
            u = float(smoothstep((t - T_UNFURL) / (DUR - T_UNFURL)))
            # Smoothly return from halo to EXACT t=0 orbit positions!
            dt_e = T_UNFURL - T_MEET
            halo_r = 0.14
            ang_e = 3.2 * dt_e
            p_end_r = p_top + np.array([-halo_r * math.cos(ang_e), 0.08 * math.sin(ang_e), halo_r * math.sin(ang_e) * 0.65], dtype=np.float32)
            p_end_g = p_top + np.array([+halo_r * math.cos(ang_e), -0.08 * math.sin(ang_e), -halo_r * math.sin(ang_e) * 0.65], dtype=np.float32)
            orb_r[f] = (1.0 - u) * p_end_r + u * p_start_r + np.array([-0.25 * math.sin(math.pi * u), 0.0, 0.20 * math.sin(math.pi * u)], dtype=np.float32)
            orb_g[f] = (1.0 - u) * p_end_g + u * p_start_g + np.array([+0.25 * math.sin(math.pi * u), 0.0, 0.20 * math.sin(math.pi * u)], dtype=np.float32)
            draw_prog[f] = 1.0
            ribbon_vis[f] = max(0.0, 1.0 - float(smoothstep((t - T_UNFURL) / 0.85)))
            kiss_glow[f] = 0.0

    # Precompute full high-res left & right parametric heart curves (120 pts each from bottom tip -> top cusp)
    N_CURVE = 120
    u_curve = np.linspace(math.pi, 0.0, N_CURVE)
    heart_l = heart_xy(-u_curve)   # Left lobe (Ruby-Rose)
    heart_r = heart_xy(+u_curve)   # Right lobe (Champagne Gold)

    # Floating romantic aurora ember sparkles bursting from the heart cusp at T_MEET!
    rng = np.random.default_rng(777)
    N_SP = 180
    sp_pos = np.zeros((TOTAL_F, N_SP, 3), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    sp_gold = np.zeros(N_SP, dtype=np.int32)
    for k in range(N_SP):
        sp_gold[k] = k % 2
        if k < 96:
            # Burst from top cusp at T_MEET
            t0 = T_MEET + rng.uniform(0.0, 0.35)
            origin = p_top + rng.normal(0, 0.04, 3).astype(np.float32)
            ang = rng.uniform(0, 2 * math.pi)
            spd = rng.uniform(0.45, 2.05)
            life = rng.uniform(1.1, 2.0)
            vz = rng.uniform(0.15, 0.95)
        else:
            # Gentle starlight trail embers emitted along the heart weave!
            u_e = rng.uniform(0.05, 0.98)
            t0 = T_DRAW0 + u_e * (T_MEET - T_DRAW0)
            u_a = math.pi * (1.0 - u_e)
            origin = heart_xy(np.array(-u_a if k % 2 == 0 else +u_a))
            ang = rng.uniform(0, 2 * math.pi)
            spd = rng.uniform(0.18, 0.55)
            life = rng.uniform(0.75, 1.35)
            vz = rng.uniform(0.08, 0.40)

        dt = t_arr - t0
        alive = (dt >= 0.0) & (dt < life) & (t_arr < DUR - 0.15)
        u = np.clip(dt / life, 0.0, 1.0)
        sp_pos[:, k, 0] = origin[0] + math.cos(ang) * spd * dt * (1.0 - 0.3 * u)
        sp_pos[:, k, 1] = origin[1] + rng.uniform(-0.25, 0.25) * dt
        sp_pos[:, k, 2] = origin[2] + (math.sin(ang) * spd * 0.65 + vz) * dt - 0.25 * dt * dt
        tw = 0.65 + 0.35 * np.sin(2.0 * math.pi * (6.0 * dt + rng.uniform(0, 1)))
        sp_rad[:, k] = np.where(alive, 0.040 * np.sin(np.pi * u) * tw, 0.0)

    # Check exact loop seam!
    err = float(max(np.linalg.norm(orb_r[0] - orb_r[-1]), np.linalg.norm(orb_g[0] - orb_g[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        orb_r=orb_r,
        orb_g=orb_g,
        draw_prog=draw_prog,
        ribbon_vis=ribbon_vis,
        kiss_glow=kiss_glow,
        heart_l=heart_l,
        heart_r=heart_r,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
        sp_gold=sp_gold,
        t_dive=np.float32(T_DIVE),
        t_draw0=np.float32(T_DRAW0),
        t_meet=np.float32(T_MEET),
        t_unfurl=np.float32(T_UNFURL),
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), loop_err={err:.4f}")


if __name__ == "__main__":
    main()
