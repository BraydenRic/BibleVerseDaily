"""Simulation for newton/ — "what if Newton's cradle escalated?" (7-Crystal Luxury Kinetic Cradle!).

    ~/rifeenv/bin/python sim.py <out.npz>

7 suspended rainbow crystal spheres on hairline gold wires (12.00 s = 720 frames, 0.0000 loop!):
- Phase 1 (0.00–2.40 s): 1-ball classic Newton's cradle (2 crisp full swings)
- Phase 2 (2.40–4.80 s): 2-ball double momentum transfer (2 swings)
- Phase 3 (4.80–7.20 s): 3-ball triple harmonic surge (2 swings)
- Phase 4 (7.20–10.40 s): SYMMETRIC COLLISION (3 left + 3 right slam center crystal #4 -> 7-crystal
  rainbow ripple & sparkling energy burst!)
- Phase 5 (10.40–12.00 s): Smooth energy transfer back into Ball #1's exact frame-0 release angle!
"""
import colorsys
import math
import sys
import numpy as np

FPS = 60
TOTAL_F = 720       # 12.00 s exact!
DUR = TOTAL_F / FPS

N_BALLS = 7
R_BALL = 0.205
SPACING = 2.0 * R_BALL + 0.004   # razor-tight kiss at rest!
L_WIRE = 2.35                    # pendulum wire length
Z_PIVOT = 2.55                   # upper brushed-gold beam Z
PIVOT_X = np.array([(i - 3) * SPACING for i in range(N_BALLS)], dtype=np.float32)


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def main():
    out = sys.argv[1]
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    # Angles theta[f, i] (radians: negative = swung left, positive = swung right!)
    theta = np.zeros((TOTAL_F, N_BALLS), dtype=np.float32)
    glow = np.zeros((TOTAL_F, N_BALLS), dtype=np.float32)
    mode_id = np.zeros(TOTAL_F, dtype=np.int32)  # 1, 2, 3, 4 (symmetric clash!), 5 (return)

    # Exact half-period T_HALF = 0.60 s (36 frames per half-swing -> super crisp rhythmic pulse!)
    # Every impact happens at an EXACT half-swing zero-crossing!
    T_H = 0.60
    AMP1 = 0.66
    AMP2 = 0.62
    AMP3 = 0.58
    AMP4 = 0.64

    hit_t = []
    hit_mode = []
    hit_side = []   # -1 left, +1 right, 0 center!

    # Schedule of half-swings (each 0.60 s = 36 frames, 20 half-swings = 12.00 s EXACT!):
    # s=0 (0.00..0.60): Ball 0 falls from -AMP1 -> hits at t=0.30 -> Ball 6 kicks out to +AMP1 at t=0.60!
    # Wait: let's track exact phase phi = pi * (t / T_H) so cos(phi) starts at +1 (held out at t=0!)
    # Check:
    #   t=0.00 (s=0, phi=0): Ball 0 is at -AMP1 (peak left!) -> swings down -> IMPACTS at t=0.30!
    #   t=0.30..0.90: Ball 6 swings 0 -> +AMP1 (peak at 0.60) -> 0 (IMPACTS at t=0.90!)
    #   t=0.90..1.50: Ball 0 swings 0 -> -AMP1 (peak at 1.20) -> 0 (IMPACTS at t=1.50!)
    #   t=1.50..2.10: Ball 6 swings 0 -> +AMP1 (peak at 1.80) -> 0 (IMPACTS at t=2.10!)
    #   t=2.10..2.70 (TRANSITION TO 2 BALLS!): Balls 0,1 swing 0 -> -AMP2 (peak at 2.40) -> 0 (IMPACTS at t=2.70!)
    #   t=2.70..3.30: Balls 5,6 swing 0 -> +AMP2 (peak at 3.00) -> 0 (IMPACTS at t=3.30!)
    #   t=3.30..3.90: Balls 0,1 swing 0 -> -AMP2 (peak at 3.60) -> 0 (IMPACTS at t=3.90!)
    #   t=3.90..4.50: Balls 5,6 swing 0 -> +AMP2 (peak at 4.20) -> 0 (IMPACTS at t=4.50!)
    #   t=4.50..5.10 (TRANSITION TO 3 BALLS!): Balls 0,1,2 swing 0 -> -AMP3 (peak at 4.80) -> 0 (IMPACTS at t=5.10!)
    #   t=5.10..5.70: Balls 4,5,6 swing 0 -> +AMP3 (peak at 5.40) -> 0 (IMPACTS at t=5.70!)
    #   t=5.70..6.30: Balls 0,1,2 swing 0 -> -AMP3 (peak at 6.00) -> 0 (IMPACTS at t=6.30!)
    #   t=6.30..6.90: Balls 4,5,6 swing 0 -> +AMP3 (peak at 6.60) -> 0 (IMPACTS at t=6.90!)
    #   t=6.90..7.50 (SYMMETRIC CLASH!): Balls 0,1,2 swing LEFT AND Balls 4,5,6 swing RIGHT (peaks at 7.20) -> SLAM CENTER #3 at t=7.50!!
    #   t=7.50..8.10: Rebound out BOTH sides (peaks at 7.80) -> SLAM CENTER #3 at t=8.10!!
    #   t=8.10..8.70: Rebound out BOTH sides BIGGER (peaks at 8.40) -> GRAND CLIMAX SLAM CENTER #3 at t=8.70!!
    #   t=8.70..10.50 (ALL-7 HARMONIC RAINBOW WAVE!): All 7 balls swing together in a breathtaking
    #                 phase-rippling golden wave, then funnel cleanly into:
    #   t=11.10..11.70: Ball 6 swings 0 -> +AMP1 (peak at 11.40) -> IMPACTS at t=11.70!
    #   t=11.70..12.00: Ball 0 swings 0 -> -AMP1 (exact peak at t=12.00 == t=0.00 -> 0.0000 LOOP SEAM!!)

    # Verify every segment seamlessly connects at theta=0 on exact 0.30 + 0.60*k impact times!
    # Impact times: 0.3, 0.9, 1.5, 2.1, 2.7, 3.3, 3.9, 4.5, 5.1, 5.7, 6.3, 6.9, 7.5, 8.1, 8.7, (wave), 11.7!
    def seg_sin(t, t_a, t_b):
        return math.sin(math.pi * (t - t_a) / (t_b - t_a))

    impacts = [
        (0.30, 1, +1), (0.90, 1, -1), (1.50, 1, +1), (2.10, 2, -1),
        (2.70, 2, +1), (3.30, 2, -1), (3.90, 2, +1), (4.50, 3, -1),
        (5.10, 3, +1), (5.70, 3, -1), (6.30, 3, +1), (6.90, 4, 0),
        (7.50, 4, 0),  (8.10, 4, 0),  (8.70, 5, 0),  (11.70, 1, -1),
    ]
    for it, im, isd in impacts:
        hit_t.append(it)
        hit_mode.append(im)
        hit_side.append(isd)

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        if t < 0.30:
            # First quarter-swing from peak left (-AMP1) down to 0
            theta[f, 0] = -AMP1 * math.cos(0.5 * math.pi * (t / 0.30))
            mode_id[f] = 1
        elif t < 0.90:
            theta[f, 6] = +AMP1 * seg_sin(t, 0.30, 0.90)
            mode_id[f] = 1
        elif t < 1.50:
            theta[f, 0] = -AMP1 * seg_sin(t, 0.90, 1.50)
            mode_id[f] = 1
        elif t < 2.10:
            theta[f, 6] = +AMP1 * seg_sin(t, 1.50, 2.10)
            mode_id[f] = 1
        elif t < 2.70:
            s = -AMP2 * seg_sin(t, 2.10, 2.70)
            theta[f, 0] = s; theta[f, 1] = s
            mode_id[f] = 2
        elif t < 3.30:
            s = +AMP2 * seg_sin(t, 2.70, 3.30)
            theta[f, 5] = s; theta[f, 6] = s
            mode_id[f] = 2
        elif t < 3.90:
            s = -AMP2 * seg_sin(t, 3.30, 3.90)
            theta[f, 0] = s; theta[f, 1] = s
            mode_id[f] = 2
        elif t < 4.50:
            s = +AMP2 * seg_sin(t, 3.90, 4.50)
            theta[f, 5] = s; theta[f, 6] = s
            mode_id[f] = 2
        elif t < 5.10:
            s = -AMP3 * seg_sin(t, 4.50, 5.10)
            theta[f, 0:3] = s
            mode_id[f] = 3
        elif t < 5.70:
            s = +AMP3 * seg_sin(t, 5.10, 5.70)
            theta[f, 4:7] = s
            mode_id[f] = 3
        elif t < 6.30:
            s = -AMP3 * seg_sin(t, 5.70, 6.30)
            theta[f, 0:3] = s
            mode_id[f] = 3
        elif t < 6.90:
            s = +AMP3 * seg_sin(t, 6.30, 6.90)
            theta[f, 4:7] = s
            mode_id[f] = 3
        elif t < 7.50:
            # SYMMETRIC CLASH #1: 3 left & 3 right fly out simultaneously -> slam center #3!
            s = AMP4 * seg_sin(t, 6.90, 7.50)
            theta[f, 0:3] = -s; theta[f, 4:7] = +s
            mode_id[f] = 4
        elif t < 8.10:
            # SYMMETRIC CLASH #2: Faster intense split (balls 0,1,2 fan out with tiny aesthetic fan!)
            s = (AMP4 * 1.04) * seg_sin(t, 7.50, 8.10)
            theta[f, 0] = -s * 1.08; theta[f, 1] = -s * 1.02; theta[f, 2] = -s * 0.96
            theta[f, 4] = +s * 0.96; theta[f, 5] = +s * 1.02; theta[f, 6] = +s * 1.08
            mode_id[f] = 4
        elif t < 8.70:
            # SYMMETRIC CLASH #3 -> GRAND CLIMAX IMPACT at t = 8.70!
            s = (AMP4 * 1.12) * seg_sin(t, 8.10, 8.70)
            theta[f, 0:3] = -s; theta[f, 4:7] = +s
            mode_id[f] = 4
        elif t < 11.10:
            # ALL-7 SYNCHRONIZED HARMONIC SINE WAVE! (2.40 s = 2 full majestic harmonic sweeps, zero ball overlap!)
            # All 7 balls swing in unison together with subtle shimmering micro-fan, settling to 0 at t=11.10!
            u_w = (t - 8.70) / 2.40
            # Exact 2 full cosine-sine cycles: starts at 0 at 8.70, ends at 0 at 11.10!
            env_w = math.sin(math.pi * u_w) ** 0.55
            base_ang = 0.56 * env_w * math.sin(2.0 * math.pi * 2.0 * u_w)
            # Subtle graceful fan only on the outer side of swing direction so balls NEVER interpenetrate!
            for i in range(N_BALLS):
                spread = 0.045 * (i - 3) * abs(math.sin(2.0 * math.pi * 2.0 * u_w)) * env_w
                theta[f, i] = base_ang + spread
            mode_id[f] = 5
        elif t < 11.70:
            # Clean transfer into Ball 6 -> impacts at t = 11.70 -> lifts Ball 0 to exact frame-0 peak!
            theta[f, 6] = +AMP1 * seg_sin(t, 11.10, 11.70)
            mode_id[f] = 1
        else:
            theta[f, 0] = -AMP1 * math.sin(0.5 * math.pi * ((t - 11.70) / 0.30))
            mode_id[f] = 1

    # Impact glow pulse propagating across all 7 crystal balls on every single impact!
    for it, im, isd in impacts:
        for f in range(TOTAL_F):
            dt = (float(t_arr[f]) - it) % DUR
            if dt < 1.2:
                for i in range(N_BALLS):
                    # Shockwave travels from impact side across the 7 spheres at blazing speed!
                    dist_i = abs(i - 3) if isd == 0 else (i if isd > 0 else (6 - i))
                    lag = dist_i * 0.018
                    if dt >= lag:
                        g_v = (1.35 if im >= 4 else 0.95) * math.exp(-(dt - lag) / (0.28 if im < 5 else 0.65))
                        if g_v > glow[f, i]:
                            glow[f, i] = g_v

    # Compute exact 3D ball centers (x, y=0, z)
    pos = np.zeros((TOTAL_F, N_BALLS, 3), dtype=np.float32)
    for i in range(N_BALLS):
        pos[:, i, 0] = PIVOT_X[i] + L_WIRE * np.sin(theta[:, i])
        pos[:, i, 1] = 0.0
        pos[:, i, 2] = Z_PIVOT - L_WIRE * np.cos(theta[:, i])

    # Sparkling golden shockwave stardust emitted on every collision (extra explosive at t = 8.70!)
    rng = np.random.default_rng(1687)
    N_SP = 220
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        if k < 120:
            # Grand clash burst at t = 8.70 from center crystal #3!
            it = 8.70
            origin = np.array([0.0, 0.0, Z_PIVOT - L_WIRE], dtype=np.float32)
            spd = rng.uniform(0.9, 3.8)
            life = rng.uniform(0.85, 1.85)
            r0 = rng.uniform(0.024, 0.052)
        else:
            ev = impacts[(k - 120) % len(impacts)]
            it = ev[0]
            origin = np.array([0.0 if ev[2] == 0 else (ev[2] * 0.3), 0.0, Z_PIVOT - L_WIRE], dtype=np.float32)
            spd = rng.uniform(0.4, 1.8)
            life = rng.uniform(0.35, 0.70)
            r0 = rng.uniform(0.018, 0.036)
        ang = rng.uniform(0, 2 * math.pi)
        vy = rng.uniform(-0.45, 0.45)
        dt = (t_arr - it) % DUR
        alive = dt < life
        u = np.clip(dt / life, 0.0, 1.0)
        sp_pos[:, k, 0] = origin[0] + math.cos(ang) * spd * dt * (1.0 - 0.35 * u)
        sp_pos[:, k, 1] = vy * dt
        sp_pos[:, k, 2] = origin[2] + math.sin(ang) * spd * dt - 0.9 * dt * dt
        sp_rad[:, k] = np.where(alive, r0 * np.sin(np.pi * u), 0.0)

    seam_err = float(np.max(np.abs(pos[0] - pos[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        pos=pos,
        theta=theta,
        glow=glow,
        mode_id=mode_id,
        pivot_x=PIVOT_X,
        z_pivot=np.float32(Z_PIVOT),
        r_ball=np.float32(R_BALL),
        hit_t=np.array(hit_t, dtype=np.float32),
        hit_mode=np.array(hit_mode, dtype=np.int32),
        hit_side=np.array(hit_side, dtype=np.int32),
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {len(impacts)} cradle impacts, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
