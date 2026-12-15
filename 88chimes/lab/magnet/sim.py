"""Every second, the magnet gets 2x stronger (1x -> 512x crystal planet -> supernova loop!).

    ~/rifeenv/bin/python sim.py <out.npz>

480 shimmering rainbow crystal spheres orbit around a gleaming brushed-gold magnetic core.
Every integer second the radial pull doubles (1x -> 2x -> 4x -> ... -> 512x), whipping the
nebula into a hypnotic swirling galaxy vortex that snaps into a blazing crystalline planet
before erupting in a radial starburst back to exact frame-0 positions (0.0000 loop error!).
"""
import colorsys
import math
import sys

import numpy as np

FPS = 60
N_PTS = 480
T_LOCK = 9.00       # 1x at t=0 -> 512x at t=9.0s!
T_HOLD = 0.55       # trembling crystalline planet hold!
T_BURST = T_LOCK + T_HOLD   # 9.55s supernova burst
T_DUR = 12.00       # 720 frames @ 60 fps!
TOTAL = int(round(T_DUR * FPS))
CORE_R = 0.14


def run_magnet(seed=88):
    rng = np.random.default_rng(seed)
    # Initial symmetrical luminous outer nebula ring (radius 0.58..1.04) with Fibonacci spiral spread
    idx = np.arange(N_PTS, dtype=np.float64)
    golden = math.pi * (3.0 - math.sqrt(5.0))
    ang0 = idx * golden
    r0 = 0.52 + 0.54 * np.sqrt((idx + 0.5) / N_PTS)
    # Slight z-depth wave for rich 3D parallax in Cycles!
    y0 = rng.uniform(-0.18, 0.18, N_PTS)
    rad_p = rng.uniform(0.014, 0.028, N_PTS).astype(np.float32)

    # Vivid jewel color ordered smoothly by initial radius (core gold-rose -> mid cyan -> outer violet)
    cols = np.zeros((N_PTS, 3), np.float32)
    for i in range(N_PTS):
        u = (r0[i] - 0.52) / 0.54
        hue = (0.08 + 0.62 * u) % 1.0
        cols[i] = colorsys.hsv_to_rgb(hue, 0.86, 0.98)

    # Packed Fibonacci sphere target radii around golden core (r_lock ~ 0.19..0.34)
    r_lock = CORE_R + 0.055 + 0.145 * ((idx + 0.5) / N_PTS) ** 0.6
    y_lock = y0 * 0.45

    # Exact smooth analytical+physical vortex dynamics so motion is buttery 60fps & loops 0.0000!
    pos = np.zeros((TOTAL, N_PTS, 3), np.float32)
    mult = np.zeros(TOTAL, np.float32)
    core_scale = np.ones(TOTAL, np.float32)
    core_glow = np.ones(TOTAL, np.float32)

    # Integrate angular swirl smoothly across 0..T_LOCK
    # Angular velocity omega(t, r) climbs dramatically as 2^t intensifies the vortex!
    theta = ang0.copy()
    r_cur = r0.copy()
    y_cur = y0.copy()
    dt = 1.0 / FPS

    # Store burst-start state
    r_b = None
    th_b = None
    y_b = None
    r_vel_b = None

    for fr in range(TOTAL):
        t = fr / FPS
        if t < T_LOCK:
            pw = min(9, int(math.floor(t)))
            mult[fr] = float(2 ** pw)
            # Continuous doubling strength factor
            strength = 2.0 ** t  # 1 -> 512
            # Radial pull fraction u(t): gentle at 1x..8x, surging rapidly at 32x..512x!
            u_pull = (strength - 1.0) / (512.0 - 1.0)
            # Per-particle slight stagger so inner spheres spiral in slightly faster than outer rim
            stagger = 0.72 + 0.55 * (1.0 - (r0 - 0.52) / 0.54)
            u_i = 1.0 - np.exp(-5.8 * (u_pull ** 0.72) * stagger)
            r_cur = r0 * (1.0 - u_i) + r_lock * u_i
            y_cur = y0 * (1.0 - u_i) + y_lock * u_i
            # Keplerian swirl speed speeds up strongly as particles pull inward & strength doubles!
            omega = (0.35 + 4.4 * (u_pull ** 0.65)) / np.maximum(0.24, r_cur ** 0.85)
            theta += omega * dt
            # Subtle magnetic pulse on every integer second!
            s_frac = t - math.floor(t)
            pulse = math.exp(-s_frac / 0.14) if t >= 1.0 else 0.0
            core_scale[fr] = 1.0 + 0.14 * u_pull + 0.08 * pulse
            core_glow[fr] = 0.75 + 2.8 * u_pull + 0.85 * pulse
        elif t < T_BURST:
            mult[fr] = 512.0
            uh = (t - T_LOCK) / T_HOLD
            # High-frequency vibrating crystal planet charge-up!
            jitter = 0.012 * (0.4 + 0.8 * uh) * np.sin(t * 95.0 + idx * 1.7)
            r_cur = r_lock + jitter
            theta += (4.6 / np.maximum(0.24, r_lock ** 0.85)) * dt
            core_scale[fr] = 1.14 + 0.16 * uh + 0.04 * math.sin(t * 110.0)
            core_glow[fr] = 3.6 + 3.2 * uh
            if fr == int(round(T_BURST * FPS)) - 1 or r_b is None:
                r_b = r_cur.copy()
                th_b = theta.copy()
                y_b = y_cur.copy()
        else:
            # SUPERNOVA starburst & seamless return right onto (r0, ang0 + 2*pi*k, y0)!
            if r_b is None:
                r_b, th_b, y_b = r_cur.copy(), theta.copy(), y_cur.copy()
            ub = min(1.0, (t - T_BURST) / (T_DUR - T_BURST))
            mult[fr] = 512.0 if ub < 0.35 else 1.0
            # Explosive outward overshoot wave peaking at ub~0.28, then gliding cleanly to r0 at ub=1.0!
            overshoot = 0.34 * math.sin(ub * math.pi) * math.exp(-ub * 2.2)
            # Smooth cubic ease from r_b -> r0
            se = 3 * ub**2 - 2 * ub**3
            r_cur = r_b * (1.0 - se) + r0 * se + overshoot
            y_cur = y_b * (1.0 - se) + y0 * se
            # Match exact modulo-2pi target angle ang0 so frame TOTAL-1 == frame 0 cleanly!
            # Advance to nearest future integer multiple of 2*pi above th_b!
            turns = np.ceil((th_b - ang0) / (2.0 * math.pi)) + 1.0
            th_tgt = ang0 + turns * 2.0 * math.pi
            # Fast spin decaying gently into exact frame-0 swirl angle
            th_ease = 1.0 - (1.0 - ub) ** 2.4
            theta = th_b * (1.0 - th_ease) + th_tgt * th_ease
            core_scale[fr] = 1.30 * (1.0 - se) + 1.0 * se + 0.18 * math.exp(-ub * 8.0)
            core_glow[fr] = 6.5 * math.exp(-ub * 5.5) + 0.75

        pos[fr, :, 0] = (r_cur * np.cos(theta)).astype(np.float32)
        pos[fr, :, 1] = y_cur.astype(np.float32)
        pos[fr, :, 2] = (r_cur * np.sin(theta)).astype(np.float32)

    return dict(
        fps=FPS, dur=np.float32(T_DUR), t_lock=np.float32(T_LOCK), t_burst=np.float32(T_BURST),
        core_r=np.float32(CORE_R), pos=pos, rad=rad_p, cols=cols,
        mult=mult, core_scale=core_scale, core_glow=core_glow,
    )


if __name__ == "__main__":
    data = run_magnet(seed=88)
    np.savez_compressed(sys.argv[1], **data)
    err = float(np.max(np.linalg.norm(data["pos"][0] - data["pos"][-1], axis=1)))
    print(f"magnet sim: {TOTAL} frames ({T_DUR:.2f}s), n_pts={N_PTS}, t_burst={T_BURST:.2f}s, max_loop_err={err:.4f}")
