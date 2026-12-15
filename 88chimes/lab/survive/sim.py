"""100 balls enter. only 1 survives — Battle-Royale spinning-gap elimination loop!

    ~/rifeenv/bin/python sim.py <out.npz>

100 vivid rainbow jewel spheres bounce inside a brushed-gold ring with a spinning exit gap.
Balls that slip through the gap fall away in a shimmering sparkle cascade (100 -> 50 -> 12
-> 3 -> 2 -> 1 SURVIVOR!), ending in a thrilling last-two showdown before the lone victor
glides to center and 99 orbs bloom back into exact frame-0 positions (0.0000 loop error!).
"""
import colorsys
import math
import sys

import numpy as np

FPS = 60
SUB = 10
DT = 1.0 / (FPS * SUB)

N_BALLS = 100
R_RING = 1.00
BALL_R = 0.040
TUBE = 0.022
G = 2.85
GAP_HALF = 0.74   # crisp wide spinning elimination gate!
OMEGA = 2.05


def wrap_pi(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def run_survive(seed=100):
    rng = np.random.default_rng(seed)
    idx = np.arange(N_BALLS, dtype=np.float64)
    golden = math.pi * (3.0 - math.sqrt(5.0))
    ang = idx * golden
    rr = 0.80 * np.sqrt((idx + 0.5) / N_BALLS)
    pos = np.stack([rr * np.cos(ang), rr * np.sin(ang) + 0.04], 1)

    # Vivid jewel color per contestant
    cols = np.zeros((N_BALLS, 3), np.float32)
    for i in range(N_BALLS):
        cols[i] = colorsys.hsv_to_rgb((i / N_BALLS) % 1.0, 0.86, 0.98)

    va = rng.uniform(0, 2 * math.pi, N_BALLS)
    vs = rng.uniform(0.65, 1.35, N_BALLS)
    vel = np.stack([vs * np.cos(va), vs * np.sin(va)], 1)

    pos0 = pos.copy()
    vel0 = vel.copy()
    phi0 = math.pi * 0.5   # gap starts cleanly at top so nobody falls out on frame 0!
    phi = phi0

    alive = np.ones(N_BALLS, dtype=bool)
    t_elim = np.full(N_BALLS, -1.0, np.float32)
    n_alive = N_BALLS

    pos_h, alive_h, phi_h, cnt_h = [], [], [], []
    elims = []    # (t, ball_id, hx, hz, alive_after)
    t_win = -1.0
    winner = -1

    min_d = 2.0 * BALL_R
    min_d2 = min_d * min_d
    max_f = int(15.0 * FPS)

    for fr in range(max_f):
        pos_h.append(pos.astype(np.float32).copy())
        alive_h.append(alive.copy())
        phi_h.append(phi)
        cnt_h.append(n_alive)
        if t_win > 0:
            break

        for sub in range(SUB):
            t = fr / FPS + sub * DT
            phi += OMEGA * DT

            # Alive balls experience gravity inside arena; eliminated balls fall smoothly downward offscreen!
            vel[alive, 1] -= G * DT
            vel[~alive, 1] -= G * 1.45 * DT
            pos += vel * DT

            # Elastic pairwise collisions among alive balls
            a_idx = np.where(alive)[0]
            if len(a_idx) > 1:
                pa = pos[a_idx]
                dx = pa[:, None, 0] - pa[None, :, 0]
                dz = pa[:, None, 1] - pa[None, :, 1]
                d2 = dx * dx + dz * dz
                ii, jj = np.where(np.triu(d2 < min_d2, k=1))
                for u_i, u_j in zip(ii, jj):
                    a, b = a_idx[u_i], a_idx[u_j]
                    dd = math.sqrt(float(d2[u_i, u_j]))
                    nx, nz = (float(dx[u_i, u_j]) / dd, float(dz[u_i, u_j]) / dd) if dd > 1e-8 else (1.0, 0.0)
                    ov = 0.5 * (min_d - dd) + 1e-4
                    pos[a, 0] += nx * ov; pos[a, 1] += nz * ov
                    pos[b, 0] -= nx * ov; pos[b, 1] -= nz * ov
                    rvn = (vel[a, 0] - vel[b, 0]) * nx + (vel[a, 1] - vel[b, 1]) * nz
                    if rvn < 0:
                        imp = -0.96 * rvn
                        vel[a, 0] += imp * nx; vel[a, 1] += imp * nz
                        vel[b, 0] -= imp * nx; vel[b, 1] -= imp * nz

            # Ring boundary + spinning elimination gap!
            r_lim = R_RING - TUBE - BALL_R
            for k in a_idx:
                rc = math.hypot(pos[k, 0], pos[k, 1])
                if rc >= r_lim and rc > 1e-6:
                    ang_k = math.atan2(pos[k, 1], pos[k, 0])
                    if abs(wrap_pi(ang_k - phi)) < GAP_HALF * 0.92 and n_alive > 1:
                        # Eliminated when crossing outside the ring!
                        if rc > R_RING + 0.01:
                            alive[k] = False
                            t_elim[k] = t
                            n_alive -= 1
                            elims.append((t, int(k), float(pos[k, 0]), float(pos[k, 1]), n_alive))
                            if n_alive == 1:
                                t_win = t
                                winner = int(np.where(alive)[0][0])
                                break
                    else:
                        # Bounce off brushed-gold ring!
                        nx, nz = -pos[k, 0] / rc, -pos[k, 1] / rc
                        pos[k, 0] = -nx * r_lim; pos[k, 1] = -nz * r_lim
                        vn = vel[k, 0] * nx + vel[k, 1] * nz
                        if vn < 0:
                            vel[k, 0] -= 1.98 * vn * nx
                            vel[k, 1] -= 1.98 * vn * nz
                            # Keep lively energetic bounce so finals stay exciting!
                            sp = math.hypot(vel[k, 0], vel[k, 1])
                            tgt = 1.65 if n_alive > 5 else 2.25
                            if sp > 1e-6:
                                vel[k] *= (0.6 * sp + 0.4 * tgt) / sp
            if t_win > 0:
                break

    if t_win < 0 or winner < 0:
        return None

    # Winner celebration (1.05s) + seamless re-bloom of all 100 balls back to exact pos0 (1.35s)
    CELEB_F = int(1.05 * FPS)
    RET_F = int(1.35 * FPS)
    for _ in range(CELEB_F):
        pos_h.append(pos.astype(np.float32).copy())
        alive_h.append(alive.copy())
        phi_h.append(phi)
        cnt_h.append(1)
        for _s in range(SUB):
            phi += OMEGA * DT
            # Pull lone survivor gracefully to center (0, 0) as a triumphant jewel crown!
            vel[winner] += (-pos[winner] * 6.5 - vel[winner] * 3.2) * DT
            pos[winner] += vel[winner] * DT
            vel[~alive, 1] -= G * 1.45 * DT
            pos[~alive] += vel[~alive] * DT

    x_w, v_w = pos[winner].copy(), vel[winner].copy()
    T_ret = RET_F / FPS
    for i in range(RET_F):
        u = (i + 1) / RET_F
        h00 = 2 * u**3 - 3 * u**2 + 1
        h10 = u**3 - 2 * u**2 + u
        h01 = -2 * u**3 + 3 * u**2
        h11 = u**3 - u**2
        se = 3 * u**2 - 2 * u**3
        cur_p = pos0.copy()
        # Winner Hermite-glides straight to its exact frame-0 spot; others bloom from center outward!
        cur_p[winner] = h00 * x_w + h10 * T_ret * v_w + h01 * pos0[winner] + h11 * T_ret * vel0[winner]
        for k in range(N_BALLS):
            if k != winner:
                cur_p[k] = pos0[k] * (0.25 + 0.75 * se)
        pos_h.append(cur_p.astype(np.float32))
        alive_h.append(np.ones(N_BALLS, dtype=bool) if u >= 0.30 else alive.copy())
        rem = (RET_F - (i + 1)) / FPS
        phi_h.append(phi0 - OMEGA * rem)
        cnt_h.append(1 if u < 0.30 else int(round(1 + 99 * min(1.0, (u - 0.30) / 0.65))))

    # Spark bursts on every elimination + 380 celebratory survivor sparks!
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_rgb = [], [], [], [], [], [], [], []
    for (ht, bid, hx, hz, al) in elims:
        cnt = 380 if al == 1 else 6
        sa = rng.uniform(0, 2 * math.pi, cnt)
        spd = rng.uniform(0.35, 2.35, cnt) if al == 1 else rng.uniform(0.25, 0.90, cnt)
        life = rng.uniform(0.85, 1.65, cnt) if al == 1 else rng.uniform(0.22, 0.45, cnt)
        rad = rng.uniform(0.008, 0.020, cnt) if al == 1 else rng.uniform(0.005, 0.011, cnt)
        ox = 0.0 if al == 1 else hx
        oz = 0.0 if al == 1 else hz
        sp_t.append(np.full(cnt, ht))
        sp_x.append(np.full(cnt, ox)); sp_z.append(np.full(cnt, oz))
        sp_vx.append(spd * np.cos(sa)); sp_vz.append(spd * np.sin(sa))
        sp_r.append(rad); sp_life.append(life)
        c = np.tile(cols[winner] if al == 1 else cols[bid], (cnt, 1))
        if al == 1:
            gm = rng.uniform(0, 1, cnt) < 0.55
            c[gm] = np.array([1.0, 0.85, 0.38], np.float32)
        sp_rgb.append(c)

    # Measure final-3 showdown tension duration!
    t_3 = next((e[0] for e in elims if e[4] == 3), t_win)
    tension = t_win - t_3

    return dict(
        fps=FPS, n_balls=np.int32(N_BALLS), r_ring=np.float32(R_RING), ball_r=np.float32(BALL_R),
        tube=np.float32(TUBE), gap_half=np.float32(GAP_HALF),
        t_win=np.float32(t_win), winner=np.int32(winner), tension=np.float32(tension),
        ret_start=np.int32(len(pos_h) - RET_F),
        cols=cols, pos=np.array(pos_h, np.float32), alive=np.array(alive_h, np.bool_),
        phi=np.array(phi_h, np.float32), count=np.array(cnt_h, np.int32),
        elims=np.array(elims, np.float32),
        sp_t=np.concatenate(sp_t).astype(np.float32),
        sp_x=np.concatenate(sp_x).astype(np.float32),
        sp_z=np.concatenate(sp_z).astype(np.float32),
        sp_vx=np.concatenate(sp_vx).astype(np.float32),
        sp_vz=np.concatenate(sp_vz).astype(np.float32),
        sp_r=np.concatenate(sp_r).astype(np.float32),
        sp_life=np.concatenate(sp_life).astype(np.float32),
        sp_rgb=np.vstack(sp_rgb).astype(np.float32),
    )


if __name__ == "__main__":
    best = None
    for s in range(1, 35):
        cand = run_survive(seed=s)
        if cand is None:
            continue
        tw = float(cand["t_win"])
        tens = float(cand["tension"])
        if 7.5 <= tw <= 11.2 and tens >= 0.8:
            score = tens * 2.0 - abs(tw - 9.5) * 0.6
            if best is None or score > best[0]:
                best = (score, s, cand)
    assert best is not None, "no thrilling survive seed found"
    _, best_s, data = best
    np.savez_compressed(sys.argv[1], **data)
    fr = len(data["pos"])
    err = float(np.max(np.linalg.norm(data["pos"][0] - data["pos"][-1], axis=1)))
    print(f"survive sim (seed={best_s}): {fr} frames ({fr/FPS:.2f}s), t_win={float(data['t_win']):.2f}s, "
          f"final3_tension={float(data['tension']):.2f}s, max_loop_err={err:.4f}")
