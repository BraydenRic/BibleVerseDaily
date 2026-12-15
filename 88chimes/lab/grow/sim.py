"""Growing ball: every bounce it grows inside a gold ring (1% -> 100% full -> prism shatter loop).

    ~/rifeenv/bin/python sim.py <out.npz>

As the marble grows toward the ring's inner wall, free space shrinks to millimeters so the real
physical bounce frequency naturally accelerates from calm chimes into frantic high-speed vibration,
holds 0.42 s at 100% pressure, then shatters into 2,400 swirling prism spheres that coalesce right
back into the tiny 1% marble at frame 0.
"""
import math
import sys

import numpy as np

FPS = 60
SUB = 32
DT = 1.0 / (FPS * SUB)
R_RING = 1.0
R0 = 0.088
R_MAX = 0.996
G = 3.1
N_BOUNCES_TARGET = 52   # ~52 bounces to reach 100% full (~10.8-11.5s)


def run_grow(seed=11):
    rng = np.random.default_rng(seed)
    x = np.array([-0.22, 0.34], float)
    v = np.array([2.25, -1.65], float)
    x0 = x.copy()
    r = R0
    bounces = 0
    hits = []          # (t, pct, vn, nx, ny, r_after)
    pos_h, rad_h, pct_h = [], [], []
    hit_cd = 0.0
    t_full = -1.0

    # Smooth growth schedule: big enough early to see immediately, steady tension near 100%
    dr_base = (R_MAX - R0) / N_BOUNCES_TARGET

    max_f = int(14.0 * FPS)
    for fr in range(max_f):
        u = (r - R0) / (R_MAX - R0)
        pct = min(100.0, max(1.0, 1.0 + 99.0 * (u ** 1.15)))
        pos_h.append(x.copy())
        rad_h.append(r)
        pct_h.append(pct)
        if r >= R_MAX - 1e-4:
            t_full = fr / FPS
            break
        for _ in range(SUB):
            t = fr / FPS + _ * DT
            hit_cd = max(0.0, hit_cd - DT)
            v[1] -= G * DT
            x += v * DT
            lim = max(0.002, R_RING - r)
            d = math.hypot(x[0], x[1])
            if d >= lim:
                nx, ny = (x[0] / d, x[1] / d) if d > 1e-9 else (1.0, 0.0)
                vr = v[0] * nx + v[1] * ny
                if vr > 0:
                    x[0], x[1] = nx * (lim - 1e-4), ny * (lim - 1e-4)
                    v[0] -= 2.0 * vr * nx
                    v[1] -= 2.0 * vr * ny
                    # Keep motion energetic and varied (slight tangent nudge so it never traps vertically)
                    tx, ty = -ny, nx
                    nudge = 0.16 * (1 if bounces % 2 == 0 else -1)
                    v[0] += nudge * tx
                    v[1] += nudge * ty
                    # Escalate speed gently as it grows, tapering slightly only in final 2% so motion stays crisp
                    u_now = (r - R0) / (R_MAX - R0)
                    target_spd = 2.65 + 1.35 * (u_now ** 0.8)
                    cur_spd = math.hypot(v[0], v[1])
                    if cur_spd > 1e-6:
                        v *= target_spd / cur_spd
                    if hit_cd <= 0.0:
                        bounces += 1
                        # Growth step: slightly punchier early, tighter dramatic steps near 90-100%
                        step = dr_base * (1.28 - 0.52 * u_now)
                        r = min(R_MAX, r + step)
                        u_after = (r - R0) / (R_MAX - R0)
                        pct_after = min(100.0, max(1.0, 1.0 + 99.0 * (u_after ** 1.15)))
                        hits.append((t, pct_after, vr, nx, ny, r))
                        # Re-clamp position to new smaller lim
                        lim2 = max(0.001, R_RING - r)
                        d2 = math.hypot(x[0], x[1])
                        if d2 > lim2:
                            x *= lim2 / d2
                        hit_cd = 0.018 if u_after < 0.85 else 0.010

    assert t_full > 0, "did not reach 100%"
    # Hold at 100% full (straining + trembling) -> shatter burst -> swirl condense back to (x0, R0)!
    HOLD_F = int(0.45 * FPS)
    BURST_F = int(1.65 * FPS)
    for i in range(HOLD_F):
        # settle smoothly to center (0, 0) while at 100%
        u = (i + 1) / HOLD_F
        pos_h.append(x * (1 - u))
        rad_h.append(R_MAX)
        pct_h.append(100.0)
    t_burst = len(pos_h) / FPS

    # During burst + swirl, record final orb regrowth coordinates (last 0.45s snaps seamlessly to x0, R0)
    for i in range(BURST_F):
        pos_h.append(x0.copy())
        rad_h.append(R0)
        pct_h.append(100.0 if i < int(BURST_F * 0.65) else 1.0)

    TOTAL = len(pos_h)

    # Pre-generate 2,200 prism burst particles inside the 100% sphere!
    prng = np.random.default_rng(seed + 555)
    NP = 2200
    # Uniformly distributed inside disk of radius 0.96
    ang = prng.uniform(0, 2 * math.pi, NP)
    rr = 0.96 * np.sqrt(prng.uniform(0, 1, NP))
    px0 = rr * np.cos(ang)
    pz0 = rr * np.sin(ang)
    py0 = prng.uniform(-0.18, 0.18, NP)
    # Outward burst velocities
    bsp = prng.uniform(0.9, 2.8, NP)
    bvx = bsp * np.cos(ang) + prng.uniform(-0.4, 0.4, NP)
    bvz = bsp * np.sin(ang) + prng.uniform(-0.4, 0.4, NP)
    bvy = prng.uniform(-0.5, 0.5, NP)
    prad = prng.uniform(0.011, 0.028, NP)
    phue = (ang / (2 * math.pi) + rr * 0.45) % 1.0

    # Pre-generate impact sparks for every bounce
    st, sx, sz, svx, svz, sr, sl = [], [], [], [], [], [], []
    for (ht, hpct, hvn, nx, ny, hr) in hits:
        cnt = 14 if hpct < 85 else 20
        bx, bz = nx * (R_RING - 0.01), ny * (R_RING - 0.01)
        sa = prng.uniform(0, 2 * math.pi, cnt)
        sp = prng.uniform(0.45, 1.45, cnt)
        st.append(np.full(cnt, ht))
        sx.append(np.full(cnt, bx)); sz.append(np.full(cnt, bz))
        svx.append(sp * np.cos(sa) - nx * 0.4); svz.append(sp * np.sin(sa) - ny * 0.4)
        sr.append(prng.uniform(0.007, 0.015, cnt))
        sl.append(prng.uniform(0.24, 0.48, cnt))

    return dict(
        fps=FPS,
        r_ring=np.float32(R_RING),
        r0=np.float32(R0),
        r_max=np.float32(R_MAX),
        pos=np.array(pos_h, np.float32),
        rad=np.array(rad_h, np.float32),
        pct=np.array(pct_h, np.float32),
        hits=np.array(hits, np.float32),
        t_full=np.float32(t_full),
        t_burst=np.float32(t_burst),
        burst_dur=np.float32(BURST_F / FPS),
        p_x0=px0.astype(np.float32), p_y0=py0.astype(np.float32), p_z0=pz0.astype(np.float32),
        p_vx=bvx.astype(np.float32), p_vy=bvy.astype(np.float32), p_vz=bvz.astype(np.float32),
        p_r=prad.astype(np.float32), p_hue=phue.astype(np.float32),
        sp_t=np.concatenate(st).astype(np.float32),
        sp_x=np.concatenate(sx).astype(np.float32),
        sp_z=np.concatenate(sz).astype(np.float32),
        sp_vx=np.concatenate(svx).astype(np.float32),
        sp_vz=np.concatenate(svz).astype(np.float32),
        sp_r=np.concatenate(sr).astype(np.float32),
        sp_life=np.concatenate(sl).astype(np.float32),
    )


if __name__ == "__main__":
    data = run_grow(seed=11)
    np.savez_compressed(sys.argv[1], **data)
    fr = len(data["pos"])
    print(f"frames={fr} ({fr/FPS:.2f}s) t_full={float(data['t_full']):.2f}s t_burst={float(data['t_burst']):.2f}s "
          f"bounces={len(data['hits'])} last_r={float(data['rad'][int(data['t_full']*FPS)]):.3f}")
