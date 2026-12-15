"""Every touch turns it to gold — 1 gold orb vs 199 obsidian orbs chain-reaction loop!

    ~/rifeenv/bin/python sim.py <out.npz>

200 sleek matte-obsidian spheres bounce elastically inside a brushed-gold ring. At t=0, a
single radiant golden orb launches into the crowd; every collision instantly converts an
obsidian sphere into luminous liquid gold (1 -> 2 -> 5 -> 18 -> 94 -> 199 -> 200!). Subtle
endgame homing for the last 8 dark spheres guarantees zero dead stalls, culminating in a
blinding golden pulse wave and seamless reset to frame 0!
"""
import math
import sys

import numpy as np

FPS = 60
SUB = 8
DT = 1.0 / (FPS * SUB)

N_BALLS = 200
R_RING = 1.00
BALL_R = 0.031
INFECT_CD = 0.88    # newly converted sphere charges for 0.88s before it can infect neighbors!


def run_infect(seed=77):
    rng = np.random.default_rng(seed)
    # Place 200 non-overlapping spheres in a clean uniform Fibonacci disk inside R_RING
    idx = np.arange(N_BALLS, dtype=np.float64)
    golden = math.pi * (3.0 - math.sqrt(5.0))
    # Ball 0 = the lone golden spark perched dramatically near the top!
    pos = np.zeros((N_BALLS, 2), np.float64)
    vel = np.zeros((N_BALLS, 2), np.float64)

    # Pack remaining 199 obsidian spheres across the arena
    ang = idx[1:] * golden
    rr = 0.90 * np.sqrt((idx[1:] - 0.5) / (N_BALLS - 1))
    pos[1:, 0] = rr * np.cos(ang)
    pos[1:, 1] = rr * np.sin(ang) - 0.04
    # Clamp strictly inside arena
    d_c = np.hypot(pos[1:, 0], pos[1:, 1])
    over = d_c > (R_RING - BALL_R - 0.02)
    pos[1:][over] *= ((R_RING - BALL_R - 0.02) / d_c[over])[:, None]

    # Put Ball 0 cleanly near top center with a clear pocket around it
    pos[0] = np.array([0.0, 0.76], np.float64)
    # Gently nudge any obsidian sphere overlapping Ball 0 away
    for _ in range(12):
        for i in range(N_BALLS):
            for j in range(i + 1, N_BALLS):
                dx = pos[j, 0] - pos[i, 0]
                dz = pos[j, 1] - pos[i, 1]
                d2 = dx * dx + dz * dz
                md = 2.08 * BALL_R
                if 1e-12 < d2 < md * md:
                    d = math.sqrt(d2)
                    nx, nz = dx / d, dz / d
                    push = 0.5 * (md - d)
                    if i == 0:
                        pos[j, 0] += nx * (2.0 * push); pos[j, 1] += nz * (2.0 * push)
                    else:
                        pos[i, 0] -= nx * push; pos[i, 1] -= nz * push
                        pos[j, 0] += nx * push; pos[j, 1] += nz * push
        r_all = np.hypot(pos[:, 0], pos[:, 1])
        m_o = r_all > (R_RING - BALL_R - 0.015)
        pos[m_o] *= ((R_RING - BALL_R - 0.015) / r_all[m_o])[:, None]

    # Initial velocities: obsidian gently drifting, gold orb 0 shooting briskly downward into crowd!
    va = rng.uniform(0, 2 * math.pi, N_BALLS)
    vs = rng.uniform(0.18, 0.34, N_BALLS)
    vel[:, 0] = vs * np.cos(va)
    vel[:, 1] = vs * np.sin(va)
    vel[0] = np.array([0.18, -0.78], np.float64)

    pos0 = pos.copy()
    vel0 = vel.copy()

    t_gold = np.full(N_BALLS, -1.0, np.float32)
    t_gold[0] = -1.0  # already charged at t=0!
    is_gold = np.zeros(N_BALLS, dtype=bool)
    is_gold[0] = True
    gold_cnt = 1

    pos_h = []
    cnt_h = []
    hits = []     # (t, ball_id, hx, hz, count_after)
    t_full = -1.0

    max_f = int(14.0 * FPS)
    min_d = 2.0 * BALL_R
    min_d2 = min_d * min_d

    for fr in range(max_f):
        pos_h.append(pos.astype(np.float32).copy())
        cnt_h.append(gold_cnt)
        if t_full > 0:
            break

        for sub in range(SUB):
            t = fr / FPS + sub * DT
            pos += vel * DT

            # Keep gold orbs briskly energized; subtle homing when <= 12 dark orbs remain!
            dark_idx = np.where(~is_gold)[0]
            if 0 < len(dark_idx) <= 14:
                gold_idx = np.where(is_gold)[0]
                # Pull nearest 8 gold orbs smoothly toward surviving dark orbs so climax is crisp & thrilling!
                for di in dark_idx:
                    dx_g = pos[di, 0] - pos[gold_idx, 0]
                    dz_g = pos[di, 1] - pos[gold_idx, 1]
                    d_g = np.hypot(dx_g, dz_g)
                    k_near = gold_idx[int(np.argmin(d_g))]
                    dd = float(d_g.min())
                    if dd > 1e-4:
                        pull = 4.5 if len(dark_idx) > 4 else 11.0
                        vel[k_near, 0] += (pos[di, 0] - pos[k_near, 0]) / dd * (pull * DT)
                        vel[k_near, 1] += (pos[di, 1] - pos[k_near, 1]) / dd * (pull * DT)

            # Outer ring elastic reflection
            rc = np.hypot(pos[:, 0], pos[:, 1])
            lim = R_RING - BALL_R - 0.008
            hit_w = rc > lim
            if np.any(hit_w):
                nx = pos[hit_w, 0] / rc[hit_w]
                nz = pos[hit_w, 1] / rc[hit_w]
                pos[hit_w, 0] = nx * lim
                pos[hit_w, 1] = nz * lim
                vn = vel[hit_w, 0] * nx + vel[hit_w, 1] * nz
                out_m = vn > 0
                if np.any(out_m):
                    wi = np.where(hit_w)[0][out_m]
                    vel[wi, 0] -= 2.0 * vn[out_m] * nx[out_m]
                    vel[wi, 1] -= 2.0 * vn[out_m] * nz[out_m]

            # Vectorized pairwise collision detection (200x200 = 40k pairs -> blazing fast in numpy!)
            dx = pos[:, None, 0] - pos[None, :, 0]
            dz = pos[:, None, 1] - pos[None, :, 1]
            d2 = dx * dx + dz * dz
            ii, jj = np.where(np.triu(d2 < min_d2, k=1))
            for a, b in zip(ii, jj):
                dd = math.sqrt(float(d2[a, b]))
                if dd < 1e-9:
                    nx, nz = 1.0, 0.0
                else:
                    nx, nz = float(dx[a, b]) / dd, float(dz[a, b]) / dd
                ov = 0.5 * (min_d - dd) + 1e-4
                pos[a, 0] += nx * ov; pos[a, 1] += nz * ov
                pos[b, 0] -= nx * ov; pos[b, 1] -= nz * ov
                rvn = (vel[a, 0] - vel[b, 0]) * nx + (vel[a, 1] - vel[b, 1]) * nz
                if rvn < 0:
                    vel[a, 0] -= rvn * nx; vel[a, 1] -= rvn * nz
                    vel[b, 0] += rvn * nx; vel[b, 1] += rvn * nz

                # Contagion! Charged gold sphere touches Obsidian -> instant liquid gold conversion!
                can_a = is_gold[a] and (a == 0 or (t - float(t_gold[a])) >= INFECT_CD)
                can_b = is_gold[b] and (b == 0 or (t - float(t_gold[b])) >= INFECT_CD)
                if can_a and not is_gold[b]:
                    is_gold[b] = True
                    t_gold[b] = t
                    gold_cnt += 1
                    hits.append((t, int(b), float(pos[b, 0]), float(pos[b, 1]), gold_cnt))
                elif can_b and not is_gold[a]:
                    is_gold[a] = True
                    t_gold[a] = t
                    gold_cnt += 1
                    hits.append((t, int(a), float(pos[a, 0]), float(pos[a, 1]), gold_cnt))

            # Speed clamp so motion stays smooth and kinetic
            sp = np.hypot(vel[:, 0], vel[:, 1])
            g_sp = np.where(is_gold, np.clip(sp, 0.52, 0.92), np.clip(sp, 0.16, 0.36))
            nz_sp = sp > 1e-6
            vel[nz_sp] *= (g_sp[nz_sp] / sp[nz_sp])[:, None]

            if gold_cnt >= N_BALLS:
                t_full = t
                break

    assert t_full > 0, f"did not reach 200 gold, got {gold_cnt}"

    # Radiant 100% golden triumph hold (0.85s) + seamless Hermite glide back to frame-0 positions (1.45s)
    HOLD_F = int(0.85 * FPS)
    RET_F = int(1.45 * FPS)
    for _ in range(HOLD_F):
        pos_h.append(pos.astype(np.float32).copy())
        cnt_h.append(N_BALLS)
        for _s in range(SUB):
            vel *= 0.994
            pos += vel * DT
            rc = np.hypot(pos[:, 0], pos[:, 1])
            lim = R_RING - BALL_R - 0.008
            hit_w = rc > lim
            if np.any(hit_w):
                pos[hit_w] *= (lim / rc[hit_w])[:, None]
                vel[hit_w] *= -0.7

    x_s = pos.copy()
    v_s = vel.copy()
    T_ret = RET_F / FPS
    for i in range(RET_F):
        u = (i + 1) / RET_F
        h00 = 2 * u**3 - 3 * u**2 + 1
        h10 = u**3 - 2 * u**2 + u
        h01 = -2 * u**3 + 3 * u**2
        h11 = u**3 - u**2
        cur_p = h00 * x_s + h10 * T_ret * v_s + h01 * pos0 + h11 * T_ret * vel0
        pos_h.append(cur_p.astype(np.float32))
        cnt_h.append(N_BALLS if u < 0.30 else max(1, int(round(N_BALLS * (1.0 - (u - 0.30) / 0.65)))))

    # Spark bursts on every conversion + 260 golden celebration sparks at 200/200!
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life = [], [], [], [], [], [], []
    for (ht, bid, hx, hz, ca) in hits:
        cnt = 260 if ca == N_BALLS else 5
        sa = rng.uniform(0, 2 * math.pi, cnt)
        spd = rng.uniform(0.35, 2.25, cnt) if ca == N_BALLS else rng.uniform(0.25, 0.85, cnt)
        life = rng.uniform(0.80, 1.50, cnt) if ca == N_BALLS else rng.uniform(0.22, 0.45, cnt)
        rad = rng.uniform(0.007, 0.018, cnt) if ca == N_BALLS else rng.uniform(0.005, 0.010, cnt)
        sp_t.append(np.full(cnt, ht))
        sp_x.append(np.full(cnt, hx)); sp_z.append(np.full(cnt, hz))
        sp_vx.append(spd * np.cos(sa)); sp_vz.append(spd * np.sin(sa))
        sp_r.append(rad); sp_life.append(life)

    return dict(
        fps=FPS, n_balls=np.int32(N_BALLS), r_ring=np.float32(R_RING), ball_r=np.float32(BALL_R),
        t_full=np.float32(t_full), ret_start=np.int32(len(pos_h) - RET_F),
        t_gold=t_gold, pos=np.array(pos_h, np.float32), count=np.array(cnt_h, np.int32),
        hits=np.array(hits, np.float32),
        sp_t=np.concatenate(sp_t).astype(np.float32),
        sp_x=np.concatenate(sp_x).astype(np.float32),
        sp_z=np.concatenate(sp_z).astype(np.float32),
        sp_vx=np.concatenate(sp_vx).astype(np.float32),
        sp_vz=np.concatenate(sp_vz).astype(np.float32),
        sp_r=np.concatenate(sp_r).astype(np.float32),
        sp_life=np.concatenate(sp_life).astype(np.float32),
    )


if __name__ == "__main__":
    best = None
    for s in range(1, 25):
        try:
            cand = run_infect(seed=s)
        except AssertionError:
            continue
        tf = float(cand["t_full"])
        if 7.5 <= tf <= 11.2:
            score = -abs(tf - 9.4)
            if best is None or score > best[0]:
                best = (score, s, cand)
    assert best is not None, "no clean infect seed found"
    _, best_s, data = best
    np.savez_compressed(sys.argv[1], **data)
    fr = len(data["pos"])
    err = float(np.max(np.linalg.norm(data["pos"][0] - data["pos"][-1], axis=1)))
    print(f"infect sim (seed={best_s}): {fr} frames ({fr/FPS:.2f}s), t_full={float(data['t_full']):.2f}s, "
          f"hits={len(data['hits'])}, max_loop_err={err:.4f}")
