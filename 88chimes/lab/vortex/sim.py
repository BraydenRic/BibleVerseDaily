"""Deterministic 3D Hyperbolic Gravity-Well Funnel simulation for vortex/ ("120 marbles vs the golden funnel").

    ~/rifeenv/bin/python sim.py ~/88lab/vortex/sim.npz

120 vivid crystal marbles spiral smoothly down a 3D spun-gold hyperbolic charity vortex funnel
(720 f = 12.00 s @ 60 fps). Conserved angular momentum whips inner marbles faster and faster around
the golden throat (120 -> 1 -> 0 VORTEX CLEARED!) before a champagne fountain rebirth returns every
marble seamlessly to its exact frame-0 rim position (seam_err = 0.00000).
"""
import colorsys
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))
N_BALLS = 120

R_RIM = 2.08
R_THROAT = 0.28
R_BALL = 0.058

T_ZERO = 9.05
T_FOUNTAIN0 = 9.85
T_FOUNTAIN1 = 11.88


def funnel_z(r):
    """Smooth hyperbolic gravity-well profile: z=0 at R_RIM, drops to -1.78 at R_THROAT."""
    return -1.48 / (r + 0.34) + 1.48 / (R_RIM + 0.34)


def funnel_dz_dr(r):
    return 1.48 / ((r + 0.34) ** 2)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(4301)

    # Rich jewel-toned rainbow palette + final marble #119 is blazing royal gold!
    ball_rgb = np.zeros((N_BALLS, 3), dtype=np.float32)
    for i in range(N_BALLS):
        if i == N_BALLS - 1:
            ball_rgb[i] = (1.00, 0.80, 0.20)
        else:
            hue = (0.04 + 0.92 * (i / (N_BALLS - 1))) % 1.0
            r_c, g_c, b_c = colorsys.hsv_to_rgb(hue, 0.84, 0.98)
            ball_rgb[i] = (r_c, g_c, b_c)

    # Staggered rim starting positions & drop times (gentle -> accelerating cascade -> lone golden finale!)
    r0 = np.zeros(N_BALLS, dtype=np.float32)
    th0 = np.zeros(N_BALLS, dtype=np.float32)
    t_drop = np.zeros(N_BALLS, dtype=np.float32)

    u_idx = np.linspace(0.0, 1.0, N_BALLS - 1)
    # 119 marbles drop from 1.95s -> 8.38s (accelerating vortex wave!)
    t_drop[:N_BALLS - 1] = 1.95 + 6.43 * (u_idx ** 0.86)
    t_drop[N_BALLS - 1] = T_ZERO  # Final gleaming gold marble holds on for 0.67s solo throat whip!

    for i in range(N_BALLS):
        # Golden-angle azimuthal spread so frame 0 looks like a gorgeous jeweled galaxy ring!
        th0[i] = float((i * 2.39996323) % (2.0 * math.pi))
        r0[i] = float(1.56 + 0.44 * (i / (N_BALLS - 1)) + rng.uniform(-0.04, 0.04))
        r0[i] = min(max(r0[i], 1.48), 1.98)
    r0[N_BALLS - 1] = 1.96

    # Integrate angular trajectories smoothly on a 4x sub-stepped grid for silky angular momentum!
    SUB = 4
    dt_sub = 1.0 / (FPS * SUB)

    pos = np.zeros((TOTAL_F, N_BALLS, 3), dtype=np.float32)
    rad = np.full((TOTAL_F, N_BALLS), R_BALL, dtype=np.float32)
    ball_emit = np.zeros((TOTAL_F, N_BALLS), dtype=np.float32)
    left_count = np.zeros(TOTAL_F, dtype=np.int32)
    throat_flash = np.zeros(TOTAL_F, dtype=np.float32)
    drop_pan = np.zeros(N_BALLS, dtype=np.float32)

    # Precompute spiral phase per marble via sub-stepped conservation of angular momentum (omega ~ 1 / r^1.45)
    for i in range(N_BALLS):
        td = float(t_drop[i])
        ri0 = float(r0[i])
        th = float(th0[i])
        is_gold = (i == N_BALLS - 1)
        rb = R_BALL * (1.28 if is_gold else 1.0)
        # Base swirl rate tuned so outer rim moves gracefully and inner throat whips dramatically!
        omega_base = 2.65 if is_gold else (2.15 + 0.45 * (i % 5) / 4.0)

        # Track smooth rebirth departure from throat -> exact frame-0 rim landing!
        f_delay = 0.0052 * i
        t_f0 = T_FOUNTAIN0 + f_delay
        t_f1 = min(T_FOUNTAIN1, t_f0 + 1.38)
        dz_end = funnel_dz_dr(ri0)
        n_inv0 = 1.0 / math.sqrt(1.0 + dz_end * dz_end)
        r_end_off = ri0 - rb * dz_end * n_inv0 * 0.72
        x_end = r_end_off * math.cos(th0[i])
        y_end = r_end_off * math.sin(th0[i])
        z_end = funnel_z(ri0) + rb * n_inv0 * 0.92

        for f in range(TOTAL_F):
            t = f / FPS
            if t < td:
                u = t / td
                # Contract along funnel wall; final gold marble lingers near throat lip for dramatic last 0.6s!
                if is_gold and u > 0.88:
                    uu = (u - 0.88) / 0.12
                    r = R_THROAT + 0.16 * (1.0 - uu ** 1.7)
                else:
                    r = R_THROAT + 0.04 + (ri0 - (R_THROAT + 0.04)) * (1.0 - (u ** 1.48))
                # Sub-step angular advance
                if f > 0:
                    for _ in range(SUB):
                        omega = omega_base * ((1.80 / max(r, 0.28)) ** 1.38)
                        th += omega * dt_sub
                dz = funnel_dz_dr(r)
                n_inv = 1.0 / math.sqrt(1.0 + dz * dz)
                # Offset normal to the curved funnel wall so marbles sit visibly ON the golden slope!
                r_off = r - rb * dz * n_inv * 0.72
                z_off = funnel_z(r) + rb * n_inv * 0.92
                x = r_off * math.cos(th)
                y = r_off * math.sin(th)
                pos[f, i] = (x, y, z_off)
                rad[f, i] = rb
                # Glow intensifies as marble whips faster down into the golden throat!
                proximity = max(0.0, 1.0 - (r - R_THROAT) / (R_RIM - R_THROAT))
                ball_emit[f, i] = (0.85 if is_gold else 0.42) + (2.4 if is_gold else 1.55) * (proximity ** 2.0)
                if f == int(td * FPS) - 1:
                    drop_pan[i] = float(np.clip(x / 0.55, -0.85, 0.85))
            elif t < t_f0:
                # Plunging swiftly down through the dark golden throat!
                dt_d = t - td
                if dt_d < 0.36:
                    r = max(0.06, R_THROAT * (1.0 - dt_d * 1.4))
                    th += (omega_base * 6.5) * (1.0 / FPS)
                    z_drop = funnel_z(R_THROAT) - 0.10 - 6.8 * (dt_d ** 2)
                    pos[f, i] = (r * math.cos(th), r * math.sin(th), z_drop)
                    rad[f, i] = rb * max(0.0, 1.0 - (dt_d / 0.36) ** 2)
                    ball_emit[f, i] = 2.6
                else:
                    pos[f, i] = (0.0, 0.0, -5.0)
                    rad[f, i] = 0.0
                    ball_emit[f, i] = 0.0
            elif t < t_f1:
                # Silky champagne fountain launch out of the golden throat -> exact frame-0 rim landing!
                u_f = (t - t_f0) / (t_f1 - t_f0)
                s = u_f * u_f * (3.0 - 2.0 * u_f)
                # Spiral out from throat center to (x_end, y_end) with a graceful upward fountain arc!
                th_f = th0[i] - (1.0 - s) * 1.85
                r_f = 0.14 + (ri0 - 0.14) * s
                x = r_f * math.cos(th_f)
                y = r_f * math.sin(th_f)
                z_base = (1.0 - s) * (funnel_z(R_THROAT) - 0.25) + s * z_end
                z_arc = 1.65 * math.sin(math.pi * u_f)
                pos[f, i] = (x, y, z_base + z_arc)
                rad[f, i] = rb * min(1.0, u_f / 0.14)
                ball_emit[f, i] = (0.85 if is_gold else 0.42) + 1.4 * math.sin(math.pi * u_f)
            else:
                # Rest flush at exact frame-0 rim coordinates (0.00000 loop seam!)
                pos[f, i] = (x_end, y_end, z_end)
                rad[f, i] = rb
                ball_emit[f, i] = 0.85 if is_gold else 0.42

    for f in range(TOTAL_F):
        t = f / FPS
        if t < T_FOUNTAIN0:
            left_count[f] = int(np.sum(t_drop > t))
        else:
            u_r = min(1.0, (t - T_FOUNTAIN0) / (T_FOUNTAIN1 - T_FOUNTAIN0))
            left_count[f] = int(round(N_BALLS * u_r))
        # Throat ring pulses bright molten gold as marbles plunge & blazes at T_ZERO!
        fl = 0.0
        dt_z = t - T_ZERO
        if 0.0 <= dt_z < 1.1:
            fl += 1.0 * math.exp(-dt_z / 0.35)
        recent = np.sum(np.exp(-np.clip(t - t_drop, 0.0, 9.0) / 0.06) * (t >= t_drop))
        throat_flash[f] = float(min(1.5, fl + 0.18 * recent))

    # 280 Champagne-Gold Starburst Sparks erupting from the funnel throat right at T_ZERO!
    N_SP = 280
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    z_th = funnel_z(R_THROAT)
    for k in range(N_SP):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        v_r = rng.uniform(0.7, 2.9)
        v_z = rng.uniform(2.8, 6.2)
        delay = rng.uniform(0.0, 0.14)
        life = rng.uniform(0.75, 1.35)
        r_base = rng.uniform(0.016, 0.036)
        for f in range(TOTAL_F):
            dt = f / FPS - (T_ZERO + delay)
            if 0.0 <= dt < life:
                u = dt / life
                rad_xy = 0.14 + v_r * dt * (1.0 - 0.25 * u)
                sp_pos[f, k] = (rad_xy * math.cos(ang), rad_xy * math.sin(ang), z_th + v_z * dt - 2.6 * dt * dt)
                sp_rad[f, k] = r_base * (1.0 - u * u)

    seam_err = float(np.max(np.linalg.norm(pos[0] - pos[-1], axis=-1)))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        t_zero=np.float32(T_ZERO),
        t_fountain0=np.float32(T_FOUNTAIN0),
        pos=pos,
        rad=rad,
        ball_rgb=ball_rgb,
        ball_emit=ball_emit,
        left_count=left_count,
        throat_flash=throat_flash,
        t_drop=t_drop,
        drop_pan=drop_pan,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_BALLS} marbles, T_ZERO={T_ZERO:.2f}s, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
