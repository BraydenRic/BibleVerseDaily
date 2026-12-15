"""Pick your color before it starts — 4-orb jewel race through 6 spinning gold C-rings!

    ~/rifeenv/bin/python sim.py <out.npz>

4 vivid jewel orbs (Gold, Rose, Cyan, Emerald) start cleanly in the center of 6 concentric
spinning brushed-gold C-rings. Real 2D gravity, elastic wall & orb-orb collisions, ring-gap
escapes, thrilling lead changes, photo-finish breakout, celebratory spark explosion, and
exact Hermite seamless loop back to frame 0!
"""
import math
import sys

import numpy as np

FPS = 60
SUB = 24
DT = 1.0 / (FPS * SUB)

N_ORBS = 4
NAMES = ["GOLD", "ROSE", "CYAN", "EMERALD"]
# RGB (0..1) jewel palette for 4 racers
ORB_RGB = np.array([
    [1.00, 0.80, 0.28],  # 0 GOLD
    [1.00, 0.28, 0.56],  # 1 ROSE
    [0.20, 0.88, 1.00],  # 2 CYAN
    [0.24, 0.94, 0.54],  # 3 EMERALD
], np.float32)

N_RINGS = 6
R_RINGS = np.linspace(0.30, 1.02, N_RINGS).astype(np.float32)
TUBE = 0.017
BALL_R = 0.044
G = 2.65
GAP_HALF = np.array([0.46, 0.40, 0.36, 0.32, 0.29, 0.26], np.float32)  # tighter outer gaps = drama!
OMEGAS = np.array([1.25, -1.05, 1.18, -0.96, 1.12, -0.88], np.float32)


def wrap_pi(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def run_race(seed=100):
    rng = np.random.default_rng(seed)
    # 4 orbs in a crisp symmetrical diamond inside Ring 0 (R=0.30)
    a0 = np.array([0.25, 0.75, 1.25, 1.75]) * math.pi
    x0 = np.stack([0.115 * np.cos(a0), 0.115 * np.sin(a0)], 1)
    # Tiny deterministic launch velocities so everyone sees all 4 colors clearly for 0.4s
    v0 = np.stack([
        0.55 * np.cos(a0 + 0.9) + rng.uniform(-0.18, 0.18, N_ORBS),
        0.55 * np.sin(a0 + 0.9) + 0.35 + rng.uniform(-0.18, 0.18, N_ORBS),
    ], 1)
    x = x0.copy()
    v = v0.copy()

    # Initial gap angles (offset so ring 0 gap isn't right under an orb at t=0)
    phi0 = rng.uniform(-math.pi, math.pi, N_RINGS).astype(np.float64)
    phi0[0] = math.pi * 0.5 + rng.uniform(-0.5, 0.5)
    phi = phi0.copy()

    ring_idx = np.zeros(N_ORBS, np.int32)   # 0..5 = inside ring i; 6 = escaped all rings!
    esc_t = np.full(N_ORBS, -1.0)           # time orb escaped ring 5 (finished!)
    leader_hist = []
    hits = []     # (t, orb_id, kind: 0=bounce, 1=ring_pass, 2=win, ring_i, hx, hz)
    hit_cd = np.zeros(N_ORBS)

    pos_h, phi_h, ridx_h = [], [], []
    t_win = -1.0
    winner = -1

    max_f = int(14.5 * FPS)
    for fr in range(max_f):
        pos_h.append(x.copy())
        phi_h.append(phi.copy())
        ridx_h.append(ring_idx.copy())
        if t_win > 0 and (fr / FPS) >= t_win + 0.65:
            break

        for sub in range(SUB):
            t = fr / FPS + sub * DT
            phi += OMEGAS * DT
            hit_cd = np.maximum(0.0, hit_cd - DT)

            # Gravity & move
            v[:, 1] -= G * DT
            x += v * DT

            # Gentle orb-orb elastic collisions (creates awesome overtakes & jostling!)
            for i in range(N_ORBS):
                for j in range(i + 1, N_ORBS):
                    dx = x[j, 0] - x[i, 0]
                    dz = x[j, 1] - x[i, 1]
                    d2 = dx * dx + dz * dz
                    min_d = 2.0 * BALL_R
                    if 1e-10 < d2 < min_d * min_d:
                        d = math.sqrt(d2)
                        nx, nz = dx / d, dz / d
                        ov = 0.5 * (min_d - d) + 1e-4
                        x[i, 0] -= nx * ov; x[i, 1] -= nz * ov
                        x[j, 0] += nx * ov; x[j, 1] += nz * ov
                        rvn = (v[j, 0] - v[i, 0]) * nx + (v[j, 1] - v[i, 1]) * nz
                        if rvn < 0:
                            imp = -0.98 * rvn
                            v[i, 0] -= imp * nx; v[i, 1] -= imp * nz
                            v[j, 0] += imp * nx; v[j, 1] += imp * nz

            # Ring collisions & gap escapes for each orb
            for k in range(N_ORBS):
                ri = int(ring_idx[k])
                r_c = math.hypot(x[k, 0], x[k, 1])
                ang = math.atan2(x[k, 1], x[k, 0])

                # Keep orb outside previous ring if it already escaped it (until t_win)
                if ri > 0 and ri < N_RINGS and t_win < 0:
                    r_in = float(R_RINGS[ri - 1]) + TUBE + BALL_R
                    if r_c < r_in and r_c > 1e-6:
                        nx, nz = x[k, 0] / r_c, x[k, 1] / r_c
                        x[k, 0] = nx * r_in; x[k, 1] = nz * r_in
                        vn = v[k, 0] * nx + v[k, 1] * nz
                        if vn < 0:
                            v[k, 0] -= 1.92 * vn * nx
                            v[k, 1] -= 1.92 * vn * nz

                if ri < N_RINGS and t_win < 0:
                    r_out = float(R_RINGS[ri]) - TUBE - BALL_R
                    if r_c >= r_out and r_c > 1e-6:
                        d_gap = abs(wrap_pi(ang - phi[ri]))
                        # Check if orb passes cleanly through the spinning gap!
                        if d_gap < float(GAP_HALF[ri]) * 0.88:
                            if r_c > float(R_RINGS[ri]) + 0.005:
                                ring_idx[k] = ri + 1
                                # Crisp outward speed boost on breakthrough!
                                nx, nz = x[k, 0] / r_c, x[k, 1] / r_c
                                v[k, 0] += nx * 0.45
                                v[k, 1] += nz * 0.45
                                if ring_idx[k] == N_RINGS:
                                    esc_t[k] = t
                                    if t_win < 0:
                                        t_win = t
                                        winner = k
                                        hits.append((t, k, 2, ri, x[k, 0], x[k, 1]))
                                    else:
                                        hits.append((t, k, 1, ri, x[k, 0], x[k, 1]))
                                else:
                                    hits.append((t, k, 1, ri, x[k, 0], x[k, 1]))
                                    # Track who leads by max ring_idx
                                    mx_r = int(ring_idx.max())
                                    leaders = np.where(ring_idx == mx_r)[0]
                                    if len(leaders) == 1:
                                        leader_hist.append(int(leaders[0]))
                        else:
                            # Elastic bounce off inner wall of ring ri
                            nx, nz = -x[k, 0] / r_c, -x[k, 1] / r_c
                            x[k, 0] = -nx * r_out; x[k, 1] = -nz * r_out
                            vn = v[k, 0] * nx + v[k, 1] * nz
                            if vn < 0:
                                v[k, 0] -= 2.0 * vn * nx
                                v[k, 1] -= 2.0 * vn * nz
                                # Keep energetic racing speed (no sluggish stalling!)
                                tgt = 1.85 + 0.16 * ri
                                sp = math.hypot(v[k, 0], v[k, 1])
                                if sp > 1e-6:
                                    v[k] *= (0.55 * sp + 0.45 * tgt) / sp
                                if hit_cd[k] <= 0.0:
                                    hits.append((t, k, 0, ri, -nx * float(R_RINGS[ri]), -nz * float(R_RINGS[ri])))
                                    hit_cd[k] = 0.085
                else:
                    # Free flight after winner breaks out! Gentle pull toward festive outer orbit
                    v[k] *= 0.9992
                    if r_c > 1.38:
                        nx, nz = -x[k, 0] / r_c, -x[k, 1] / r_c
                        x[k, 0] = -nx * 1.38; x[k, 1] = -nz * 1.38
                        vn = v[k, 0] * nx + v[k, 1] * nz
                        if vn < 0:
                            v[k, 0] -= 1.6 * vn * nx; v[k, 1] -= 1.6 * vn * nz

    if t_win < 0 or winner < 0:
        return None

    # Count distinct lead changes & check photo-finish closeness!
    dedup_leads = [l for i, l in enumerate(leader_hist) if i == 0 or l != leader_hist[i - 1]]
    lead_changes = max(0, len(dedup_leads) - 1)
    # Closest runner-up at moment of finish (ring_idx >= 4)
    others = [int(ring_idx[k]) for k in range(N_ORBS) if k != winner]
    runner_max = max(others)

    # Celebration cruise (0.80s) + seamless Hermite return to (x0, v0) (1.35s)
    CELEB_F = int(0.80 * FPS)
    RET_F = int(1.35 * FPS)
    for _ in range(CELEB_F):
        pos_h.append(x.copy()); phi_h.append(phi.copy()); ridx_h.append(ring_idx.copy())
        for _s in range(SUB):
            phi += OMEGAS * DT
            v *= 0.9985
            v[:, 1] -= G * 0.15 * DT
            x += v * DT

    x_s, v_s = x.copy(), v.copy()
    T_ret = RET_F / FPS
    for i in range(RET_F):
        u = (i + 1) / RET_F
        h00 = 2 * u**3 - 3 * u**2 + 1
        h10 = u**3 - 2 * u**2 + u
        h01 = -2 * u**3 + 3 * u**2
        h11 = u**3 - u**2
        pos_h.append(h00 * x_s + h10 * T_ret * v_s + h01 * x0 + h11 * T_ret * v0)
        rem = (RET_F - (i + 1)) / FPS
        # Land rings smoothly back on exact phi0 at frame TOTAL!
        phi_h.append(phi0 - OMEGAS * rem)
        ridx_h.append(ring_idx.copy() if u < 0.45 else np.zeros(N_ORBS, np.int32))

    # Build spark & celebratory confetti burst arrays
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_c = [], [], [], [], [], [], [], []
    for (ht, k, kind, ri, hx, hz) in hits:
        if kind == 0:
            cnt = 5
            sa = rng.uniform(0, 2 * math.pi, cnt)
            sp = rng.uniform(0.25, 0.75, cnt)
            life = rng.uniform(0.18, 0.35, cnt)
            rad = rng.uniform(0.005, 0.010, cnt)
        elif kind == 1:
            cnt = 26
            sa = rng.uniform(0, 2 * math.pi, cnt)
            sp = rng.uniform(0.45, 1.35, cnt)
            life = rng.uniform(0.35, 0.65, cnt)
            rad = rng.uniform(0.008, 0.016, cnt)
        else:
            # Winner breakout -> massive 480-spark celebratory jewel burst!
            cnt = 480
            sa = rng.uniform(0, 2 * math.pi, cnt)
            sp = rng.uniform(0.40, 2.35, cnt)
            life = rng.uniform(0.85, 1.75, cnt)
            rad = rng.uniform(0.009, 0.022, cnt)
        sp_t.append(np.full(cnt, ht))
        sp_x.append(np.full(cnt, hx)); sp_z.append(np.full(cnt, hz))
        sp_vx.append(sp * np.cos(sa)); sp_vz.append(sp * np.sin(sa))
        sp_r.append(rad); sp_life.append(life)
        # Mix of orb's jewel color (0..3) and gold (4)
        col = np.where(rng.uniform(0, 1, cnt) < 0.72, k, 4).astype(np.int16)
        sp_c.append(col)

    return dict(
        fps=FPS, n_orbs=N_ORBS, n_rings=N_RINGS, r_rings=R_RINGS, gap_half=GAP_HALF,
        tube=np.float32(TUBE), ball_r=np.float32(BALL_R), orb_rgb=ORB_RGB,
        t_win=np.float32(t_win), winner=np.int32(winner),
        lead_changes=np.int32(lead_changes), runner_max=np.int32(runner_max),
        ret_start=np.int32(len(pos_h) - RET_F),
        pos=np.array(pos_h, np.float32), phi=np.array(phi_h, np.float32),
        ridx=np.array(ridx_h, np.int16), hits=np.array(hits, np.float32),
        sp_t=np.concatenate(sp_t).astype(np.float32),
        sp_x=np.concatenate(sp_x).astype(np.float32),
        sp_z=np.concatenate(sp_z).astype(np.float32),
        sp_vx=np.concatenate(sp_vx).astype(np.float32),
        sp_vz=np.concatenate(sp_vz).astype(np.float32),
        sp_r=np.concatenate(sp_r).astype(np.float32),
        sp_life=np.concatenate(sp_life).astype(np.float32),
        sp_c=np.concatenate(sp_c).astype(np.int16),
    )


if __name__ == "__main__":
    best = None
    for s in range(1, 220):
        cand = run_race(seed=s)
        if cand is None:
            continue
        tw = float(cand["t_win"])
        lc = int(cand["lead_changes"])
        rm = int(cand["runner_max"])
        win = int(cand["winner"])
        # Want thrilling race: winner at 9.0..11.2s, >=2 lead changes, runner-up at ring 4 or 5 (photo finish!),
        # and prefer vibrant upset winner (Cyan=2 or Rose=1 or Emerald=3)!
        if 8.5 <= tw <= 11.4 and lc >= 2 and rm >= 4:
            bonus = 2.0 if win in (1, 2, 3) else 0.0
            score = lc * 2.0 + rm * 1.5 + bonus - abs(tw - 10.2) * 0.6
            if best is None or score > best[0]:
                best = (score, s, cand)
    assert best is not None, "no thrilling race seed found"
    _, best_s, data = best
    np.savez_compressed(sys.argv[1], **data)
    fr = len(data["pos"])
    err = float(np.linalg.norm(data["pos"][0] - data["pos"][-1]))
    print(f"race sim (seed={best_s}): {fr} frames ({fr/FPS:.2f}s), winner={NAMES[int(data['winner'])]} at {float(data['t_win']):.2f}s, "
          f"lead_changes={int(data['lead_changes'])}, runner_up_ring={int(data['runner_max'])}, loop_err={err:.4f}")
