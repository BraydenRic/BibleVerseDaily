"""10 spinning rings: every ring the orb breaks, it gets faster (seamless loop).

    ~/rifeenv/bin/python sim.py <out.npz>

Runs a fast deterministic seed search so every ring breaks crisply (no long stalls),
producing ~13.5-15.0 s of escalating bounces, shattering shards, and a seamless Hermite
return loop where the 10 rings smoothly re-bloom for frame 0.
"""
import math
import sys

import numpy as np

FPS = 60
SUB = 24
DT = 1.0 / (FPS * SUB)
N_RINGS = 10
R_RINGS = np.linspace(0.27, 1.05, N_RINGS)   # inner to outer
TUBE = 0.017
BALL_R = 0.048
GAP_HALF = np.linspace(0.47, 0.36, N_RINGS)  # slightly tighter gaps on outer rings
OMEGA = np.array([((-1) ** k) * (1.05 + 0.14 * k) for k in range(N_RINGS)])
G = 2.85
BOOST = 1.095
MAX_SPD = 4.6


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def simulate_escape(seed, record=False):
    rng = np.random.default_rng(seed)
    # Stagger ring phases so consecutive gaps don't trivially align (forces crisp bounces per ring!)
    phi = np.zeros(N_RINGS)
    phi[0] = rng.uniform(0, 2 * math.pi)
    for k in range(1, N_RINGS):
        phi[k] = (phi[k - 1] + math.pi + rng.uniform(-0.85, 0.85)) % (2 * math.pi)
    # Initial orb pose inside ring 0 (starts mid-action!)
    ang0 = rng.uniform(0.3, 1.1)
    x = np.array([0.05 * math.cos(ang0), 0.06 * math.sin(ang0)], float)
    v_ang = rng.uniform(-0.8, 0.8)
    spd = 1.42
    v = np.array([spd * math.sin(v_ang), -spd * math.cos(v_ang)], float)
    x0, v0 = x.copy(), v.copy()

    active = 0
    break_t = np.full(N_RINGS, -1.0)
    break_pos = np.zeros((N_RINGS, 2))
    break_phi = np.zeros(N_RINGS)
    hits = []         # (t, ring_k, vn, x, y)
    pos_hist = []
    act_hist = []
    phi_hist = []
    hit_cd = 0.0

    max_frames = int(16.0 * FPS)
    for fr in range(max_frames):
        if record:
            pos_hist.append(x.copy())
            act_hist.append(active)
            phi_hist.append(phi.copy())
        for _ in range(SUB):
            t = fr / FPS + _ * DT
            phi = phi + OMEGA * DT
            v[1] -= G * DT
            x += v * DT
            hit_cd = max(0.0, hit_cd - DT)
            if active >= N_RINGS:
                continue
            rk = R_RINGS[active]
            r_in = rk - TUBE - BALL_R
            d = math.hypot(x[0], x[1])
            if d >= r_in:
                nx, ny = x[0] / d, x[1] / d
                vr = v[0] * nx + v[1] * ny
                if vr > 0:
                    ang = math.atan2(x[0], -x[1])
                    da = abs(wrap(ang - phi[active]))
                    if da < GAP_HALF[active] - 0.035:
                        # Escaped through the gap!
                        break_t[active] = t
                        break_pos[active] = x.copy()
                        break_phi[active] = phi[active]
                        active += 1
                        cur_spd = math.hypot(v[0], v[1])
                        target_spd = min(MAX_SPD, max(cur_spd * BOOST, 1.38 * (BOOST ** active)))
                        v *= target_spd / max(cur_spd, 1e-6)
                        hit_cd = 0.015
                    else:
                        # Reflect inside ring
                        x[0], x[1] = nx * (r_in - 1e-4), ny * (r_in - 1e-4)
                        v[0] -= 2.0 * vr * nx
                        v[1] -= 2.0 * vr * ny
                        # subtle spin kick + keep energy lively
                        tx, ty = -ny, nx
                        v[0] += OMEGA[active] * 0.06 * tx
                        v[1] += OMEGA[active] * 0.06 * ty
                        cur_spd = math.hypot(v[0], v[1])
                        min_spd = min(MAX_SPD, 1.36 * (BOOST ** active))
                        if cur_spd < min_spd:
                            v *= min_spd / max(cur_spd, 1e-6)
                        elif cur_spd > MAX_SPD:
                            v *= MAX_SPD / cur_spd
                        if record and hit_cd <= 0.0:
                            hits.append((t, active, vr, x[0], x[1]))
                            hit_cd = 0.028
        if active >= N_RINGS:
            t_done = (fr + 1) / FPS
            if not record:
                gaps = np.diff(np.r_[0.0, break_t])
                return t_done, gaps.min(), gaps.max(), break_t
            break
    if active < N_RINGS:
        return None
    if not record:
        return None

    # Now add climax + seamless Hermite return to (x0, v0) and exact phase wrap
    t_esc = len(pos_hist) / FPS
    FREE_F = int(0.40 * FPS)     # triumph flight outward
    RET_F = int(1.25 * FPS)      # smooth return curve + rings re-bloom
    # Simulate free flight
    for _ in range(FREE_F):
        pos_hist.append(x.copy())
        act_hist.append(N_RINGS)
        phi_hist.append(phi.copy())
        for _s in range(SUB):
            phi = phi + OMEGA * DT
            v[1] -= G * 0.35 * DT
            x += v * DT
            v *= 0.9992

    # Hermite spline from (x_s, v_s) -> (x0, v0) over T_ret seconds
    x_s, v_s = x.copy(), v.copy()
    T_ret = RET_F / FPS
    phi0 = np.array(phi_hist[0])
    for i in range(RET_F):
        u = (i + 1) / RET_F
        h00 = 2 * u**3 - 3 * u**2 + 1
        h10 = u**3 - 2 * u**2 + u
        h01 = -2 * u**3 + 3 * u**2
        h11 = u**3 - u**2
        p = h00 * x_s + h10 * T_ret * v_s + h01 * x0 + h11 * T_ret * v0
        pos_hist.append(p)
        act_hist.append(N_RINGS)
        # During re-bloom (last 0.85s), snap rings cleanly to target phase phi0 - OMEGA * rem
        rem = (RET_F - (i + 1)) / FPS
        phi_hist.append(phi0 - OMEGA * rem)

    # Pre-generate shard bursts (ring breaks + impact sparks) deterministically
    srng = np.random.default_rng(seed + 999)
    # Break shards: (t0, x0, z0, vx, vz, r0, life, ring_k)
    sh_t, sh_x, sh_z, sh_vx, sh_vz, sh_r, sh_life, sh_k = [], [], [], [], [], [], [], []
    for k in range(N_RINGS):
        t0 = break_t[k]
        count = 420 if k == N_RINGS - 1 else int(140 + 18 * k)
        # distribute along the solid arc of ring k
        ang_local = np.linspace(GAP_HALF[k], 2 * math.pi - GAP_HALF[k], count) + srng.uniform(-0.02, 0.02, count)
        ang = break_phi[k] + ang_local
        rk = R_RINGS[k]
        px = rk * np.sin(ang)
        pz = -rk * np.cos(ang)
        rad_spd = srng.uniform(0.55, 1.85 if k < N_RINGS - 1 else 2.6, count)
        swirl = OMEGA[k] * rk * 0.45 + srng.uniform(-0.35, 0.35, count)
        vx = rad_spd * np.sin(ang) + swirl * np.cos(ang)
        vz = -rad_spd * np.cos(ang) + swirl * np.sin(ang)
        rr = srng.uniform(0.008, 0.019 if k < N_RINGS - 1 else 0.024, count)
        life = srng.uniform(0.65, 1.25 if k < N_RINGS - 1 else 1.50, count)
        sh_t.append(np.full(count, t0))
        sh_x.append(px); sh_z.append(pz)
        sh_vx.append(vx); sh_vz.append(vz)
        sh_r.append(rr); sh_life.append(life)
        sh_k.append(np.full(count, k, np.int16))

    # Impact sparks
    for (ht, hk, hvn, hx, hy) in hits:
        cnt = 18
        ang = srng.uniform(0, 2 * math.pi, cnt)
        sp = srng.uniform(0.35, 1.15, cnt)
        sh_t.append(np.full(cnt, ht))
        sh_x.append(np.full(cnt, hx)); sh_z.append(np.full(cnt, hy))
        sh_vx.append(sp * np.cos(ang)); sh_vz.append(sp * np.sin(ang))
        sh_r.append(srng.uniform(0.006, 0.013, cnt))
        sh_life.append(srng.uniform(0.28, 0.55, cnt))
        sh_k.append(np.full(cnt, hk, np.int16))

    return dict(
        fps=FPS,
        n_rings=N_RINGS,
        r_rings=R_RINGS.astype(np.float32),
        tube=np.float32(TUBE),
        ball_r=np.float32(BALL_R),
        gap_half=GAP_HALF.astype(np.float32),
        omega=OMEGA.astype(np.float32),
        pos=np.array(pos_hist, np.float32),
        active=np.array(act_hist, np.int16),
        phi=np.array(phi_hist, np.float32),
        break_t=break_t.astype(np.float32),
        break_pos=break_pos.astype(np.float32),
        hits=np.array(hits, np.float32) if hits else np.zeros((0, 5), np.float32),
        t_esc=np.float32(t_esc),
        ret_start=np.int32(len(pos_hist) - RET_F),
        sh_t=np.concatenate(sh_t).astype(np.float32),
        sh_x=np.concatenate(sh_x).astype(np.float32),
        sh_z=np.concatenate(sh_z).astype(np.float32),
        sh_vx=np.concatenate(sh_vx).astype(np.float32),
        sh_vz=np.concatenate(sh_vz).astype(np.float32),
        sh_r=np.concatenate(sh_r).astype(np.float32),
        sh_life=np.concatenate(sh_life).astype(np.float32),
        sh_k=np.concatenate(sh_k).astype(np.int16),
    )


if __name__ == "__main__":
    best = None
    for s in range(1, 700):
        res = simulate_escape(s, record=False)
        if res is None:
            continue
        t_done, gmin, gmax, bt = res
        # Ideal viral pacing: first break <1.6s, EVERY ring has distinct tension (gmin >= 0.42s), no dead stalls (gmax <= 2.3s)
        if 10.5 <= t_done <= 14.0 and bt[0] <= 1.65 and gmin >= 0.42 and gmax <= 2.35:
            score = abs(t_done - 12.2) + 0.55 * gmax - 0.8 * gmin + 0.35 * bt[0]
            if best is None or score < best[0]:
                best = (score, s, t_done, gmin, gmax, bt)
    if best is None:
        for s in range(1, 1200):
            res = simulate_escape(s, record=False)
            if res is None:
                continue
            t_done, gmin, gmax, bt = res
            if 9.5 <= t_done <= 14.8 and gmin >= 0.28 and gmax <= 2.9:
                score = abs(t_done - 12.2) + 0.6 * gmax - 0.9 * gmin
                if best is None or score < best[0]:
                    best = (score, s, t_done, gmin, gmax, bt)
    assert best is not None, "no suitable seed found"
    _, seed, t_done, gmin, gmax, bt = best
    data = simulate_escape(seed, record=True)
    out = sys.argv[1]
    np.savez_compressed(out, **data)
    fr = len(data["pos"])
    loop_err = float(np.linalg.norm(data["pos"][0] - data["pos"][-1]))
    print(f"seed={seed} frames={fr} ({fr/FPS:.2f}s) t_esc={t_done:.2f}s hits={len(data['hits'])} "
          f"gaps=[{gmin:.2f}..{gmax:.2f}s] breaks={[round(float(v),2) for v in bt]} loop_pos_err={loop_err:.4f}")
