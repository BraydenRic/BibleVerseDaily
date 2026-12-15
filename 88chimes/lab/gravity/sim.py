"""Gravity doubles every second (1x -> 1,024x): jewel orb hammers a brushed gold plate until 1,024x shatters it!

    ~/rifeenv/bin/python sim.py <out.npz>

13.0 s (780 frames @ 60 fps), exact seamless loop:
  - 0.0 .. 10.0 s: g(t) = G0 * 2^t doubles every second (1x -> 2x -> 4x -> ... -> 512x -> 1,024x!).
    To keep the orb's bounce visibly readable all the way to 1,024x, energy maintains a vivid bounce arc
    while frequency accelerates dramatically (from ~1.2 Hz calm hops -> ~36 Hz incandescent hammering!),
    causing the gold plate to visibly sag/vibrate and glow hotter under extreme G-force.
  - 10.0 s (1,024x!): CRITICAL SHATTER! The orb punches clean through the plate, shattering it into
    550 gleaming gold shards, rockets down, and floats weightlessly back into exact frame-0 pose while
    the gold plate smoothly re-forges!
"""
import math
import sys

import numpy as np

FPS = 60
DUR = 13.0
TOTAL = int(round(DUR * FPS))     # 780 frames
T_BREAK = 10.00                   # exact 1,024x shatter moment!
PLATE_Z = -0.52
PLATE_R = 0.88
ORB_R = 0.125


def ease(u):
    u = float(np.clip(u, 0.0, 1.0))
    return u * u * (3 - 2 * u)


def build_gravity():
    rng = np.random.default_rng(1024)

    # Exact physical bounce schedule from t=0 to T_BREAK=10.0s!
    # Under doubling gravity g_eff = G0 * 2^(t), a bounce of height h has period T_b = sqrt(8*h / g).
    # Keeping apex height scaling gently (h ~ 1.25 -> 0.42) gives dramatic, readable acceleration:
    # 1x: ~1.05s hop -> 2x: 0.78s -> 4x: 0.58s -> 8x: 0.42s -> 16x: 0.30s -> 32x: 0.21s ->
    # 64x: 0.145s -> 128x: 0.098s -> 256x: 0.068s -> 512x: 0.048s -> final smash at 10.00s!
    hits_t = [0.05]
    hits_h = []
    t = 0.05
    while True:
        # Smooth continuous period decreasing as 2^(-0.46 * t) so bounce rate surges ~24x by t=10s!
        period = 1.08 * (2.0 ** (-0.455 * t))
        period = max(0.044, period)
        if t + period >= T_BREAK - 0.02:
            # Final hop lands squarely on T_BREAK = 10.00s!
            h_last = 0.48
            hits_h.append(h_last)
            hits_t.append(T_BREAK)
            break
        # Bounce height decreases gracefully under crushing G-force (1.32 -> 0.42)
        h = 1.32 * (1.0 - 0.68 * (t / T_BREAK) ** 0.75)
        hits_h.append(h)
        t += period
        hits_t.append(t)

    hits_t = np.array(hits_t, np.float32)
    hits_h = np.array(hits_h, np.float32)

    orb_z = np.zeros(TOTAL, np.float32)
    orb_squash = np.ones(TOTAL, np.float32)    # vertical scale for snappy impact squash
    plate_dip = np.zeros(TOTAL, np.float32)    # downward sag of the gold plate
    plate_glow = np.zeros(TOTAL, np.float32)
    plate_vis = np.ones(TOTAL, np.float32)     # 1=solid, 0=shattered, ramps back 0->1 during re-forge
    grav_mult = np.ones(TOTAL, np.float32)     # exact power-of-2 displayed multiplier

    # Frame 0 starting z (just about to hit at t=0.05s)
    def pre_hit0_z(t_):
        u = t_ / 0.05
        return PLATE_Z + ORB_R + 0.05 * (1 - u) ** 2

    z0 = pre_hit0_z(0.0)

    for f in range(TOTAL):
        t = f / FPS
        if t < T_BREAK:
            pw = min(10, int(t))
            grav_mult[f] = float(2 ** pw)
            if t < hits_t[0]:
                orb_z[f] = pre_hit0_z(t)
            else:
                k = int(np.searchsorted(hits_t, t, side="right")) - 1
                k = max(0, min(k, len(hits_h) - 1))
                t0, t1 = float(hits_t[k]), float(hits_t[k + 1])
                dt_b = max(1e-4, t1 - t0)
                u = (t - t0) / dt_b
                h = float(hits_h[k])
                # Crisp parabolic arc: 4 * h * u * (1 - u)
                arc = 4.0 * h * u * (1.0 - u)
                # Plate sags deeper with both transient hit kick AND sustained high-G weight!
                g_frac = (t / T_BREAK) ** 2.2
                kick = math.exp(- (t - t0) / min(0.09, dt_b * 0.45))
                dip = 0.035 * kick * (0.4 + 2.2 * g_frac) + 0.14 * (g_frac ** 1.6)
                plate_dip[f] = dip
                plate_glow[f] = 0.10 + 0.75 * kick * (0.5 + 1.8 * g_frac) + 2.6 * (g_frac ** 2.0)
                orb_z[f] = PLATE_Z - dip + ORB_R + arc
                # Subtle contact squash right at impact
                orb_squash[f] = 1.0 - 0.18 * math.exp(- (t - t0) / 0.025) * (0.4 + 0.6 * g_frac)
        else:
            # SHATTER & PUNCH-THROUGH -> WEIGHTLESS RISE BACK TO FRAME 0!
            tb = t - T_BREAK
            grav_mult[f] = 1024.0 if tb < 1.85 else 1.0
            if tb < 0.72:
                # Blazing slam straight down through the shattered plate!
                plate_vis[f] = 0.0
                orb_z[f] = PLATE_Z + ORB_R - 4.6 * (tb ** 1.35)
                orb_squash[f] = 1.28   # vertical speed stretch!
            elif tb < 1.35:
                # Deep bottom turn-around (off-screen below frame) -> floats gracefully back into frame!
                plate_vis[f] = 0.0
                orb_z[f] = -2.65
            else:
                # Weightless rise from below up to apex and gently settling onto frame 0's exact drop!
                u = (tb - 1.35) / (DUR - T_BREAK - 1.35)
                # Plate smoothly re-forges during 1.45..2.50s
                plate_vis[f] = ease((tb - 1.45) / 0.85)
                plate_glow[f] = 1.8 * (1.0 - plate_vis[f]) * (1.0 if tb > 1.45 else 0.0) + 0.10
                # Orb rises from bottom -> arcs over PLATE_Z -> lands seamlessly at z0!
                if u < 0.55:
                    w = ease(u / 0.55)
                    orb_z[f] = -2.45 * (1 - w) + (PLATE_Z + ORB_R + 0.85) * w
                else:
                    w = (u - 0.55) / 0.45
                    # Parabolic drop onto exact frame 0 pose z0!
                    z_top = PLATE_Z + ORB_R + 0.85
                    orb_z[f] = z_top - (z_top - z0) * (w ** 2.0)

    # Pre-generate impact spark bursts + MASSIVE 550-shard gold plate explosion at T_BREAK!
    sp_t, sp_x, sp_y, sp_z, sp_vx, sp_vy, sp_vz, sp_r, sp_life, sp_c = [], [], [], [], [], [], [], [], [], []
    for idx, ht in enumerate(hits_t[:-1]):
        ht = float(ht)
        g_frac = (ht / T_BREAK) ** 1.6
        cnt = int(10 + 18 * g_frac)
        ang = rng.uniform(0, 2 * math.pi, cnt)
        rad_p = rng.uniform(0.05, 0.22 + 0.35 * g_frac, cnt)
        spd = rng.uniform(0.45, 1.35 + 1.4 * g_frac, cnt)
        sp_t.append(np.full(cnt, ht))
        sp_x.append(rad_p * np.cos(ang))
        sp_y.append(rad_p * np.sin(ang) * 0.5)
        sp_z.append(np.full(cnt, PLATE_Z + 0.02))
        sp_vx.append(spd * np.cos(ang))
        sp_vy.append(spd * np.sin(ang) * 0.5)
        sp_vz.append(rng.uniform(0.35, 1.2 + 0.8 * g_frac, cnt))
        sp_r.append(rng.uniform(0.007, 0.015 + 0.006 * g_frac, cnt))
        sp_life.append(rng.uniform(0.22, 0.45, cnt))
        sp_c.append(np.full(cnt, 1 if g_frac > 0.55 else 0, np.int16))

    # 550 gold + molten-ember plate shards exploding at T_BREAK = 10.0s!
    N_SH = 550
    ang = rng.uniform(0, 2 * math.pi, N_SH)
    rr = PLATE_R * np.sqrt(rng.uniform(0, 1, N_SH))
    sp_t.append(np.full(N_SH, T_BREAK))
    sp_x.append(rr * np.cos(ang))
    sp_y.append(rr * np.sin(ang) * 0.6)
    sp_z.append(np.full(N_SH, PLATE_Z - 0.14) + rng.uniform(-0.04, 0.04, N_SH))
    out_sp = rng.uniform(0.65, 2.8, N_SH)
    sp_vx.append(out_sp * np.cos(ang))
    sp_vy.append(out_sp * np.sin(ang) * 0.6)
    sp_vz.append(rng.uniform(-2.2, 1.8, N_SH))
    sp_r.append(rng.uniform(0.012, 0.032, N_SH))
    sp_life.append(rng.uniform(0.95, 1.75, N_SH))
    sp_c.append(np.where(rng.uniform(0, 1, N_SH) < 0.65, 0, 1).astype(np.int16))

    return dict(
        fps=FPS, dur=np.float32(DUR), t_break=np.float32(T_BREAK),
        plate_z=np.float32(PLATE_Z), plate_r=np.float32(PLATE_R), orb_r=np.float32(ORB_R),
        orb_z=orb_z, orb_squash=orb_squash, plate_dip=plate_dip, plate_glow=plate_glow,
        plate_vis=plate_vis, grav_mult=grav_mult, hits_t=hits_t,
        sp_t=np.concatenate(sp_t).astype(np.float32),
        sp_x=np.concatenate(sp_x).astype(np.float32),
        sp_y=np.concatenate(sp_y).astype(np.float32),
        sp_z=np.concatenate(sp_z).astype(np.float32),
        sp_vx=np.concatenate(sp_vx).astype(np.float32),
        sp_vy=np.concatenate(sp_vy).astype(np.float32),
        sp_vz=np.concatenate(sp_vz).astype(np.float32),
        sp_r=np.concatenate(sp_r).astype(np.float32),
        sp_life=np.concatenate(sp_life).astype(np.float32),
        sp_c=np.concatenate(sp_c).astype(np.int16),
    )


if __name__ == "__main__":
    data = build_gravity()
    np.savez_compressed(sys.argv[1], **data)
    print(f"gravity sim: {TOTAL} frames ({DUR:.2f}s), bounces={len(data['hits_t'])-1}, shards={len(data['sp_t'])}, loop_z_err={abs(data['orb_z'][0]-data['orb_z'][-1]):.4f}")
