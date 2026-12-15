"""Every bounce, it loses a side (24 -> 3 triangle -> shatter -> 24 seamless loop!).

    ~/rifeenv/bin/python sim.py <out.npz>

A luminous jewel orb bounces inside a gleaming brushed-gold regular N-gon starting at N=24
(near-circle). Every wall impact slices one side off (24 -> 23 -> ... -> 6 -> 5 -> 4 -> 3!),
morphing the gold polygon smoothly over 0.14s while rotating gently. Once it reaches a tight
3-sided triangle, 3 rapid final bounces shatter the triangle into 420 sparkling shards before
it smoothly re-forges into the 24-gon for frame 0!
"""
import math
import sys

import numpy as np

FPS = 60
SUB = 24
DT = 1.0 / (FPS * SUB)
N_START = 24
N_MIN = 3
R_POLY = 1.00         # circumradius of polygon
BALL_R = 0.068
TUBE = 0.024
G = 2.95
OMEGA = 0.42          # gentle hypnotic rotation rad/s


def poly_verts(n, rot, r=R_POLY):
    ang = rot + np.arange(n) * (2.0 * math.pi / n)
    return np.stack([r * np.sin(ang), -r * np.cos(ang)], 1)


def run_sides(seed=24, vx0=2.35, vz0=-1.65):
    rng = np.random.default_rng(seed)
    x = np.array([-0.18, 0.25], float)
    v = np.array([vx0, vz0], float)
    x0, v0 = x.copy(), v.copy()
    rot = 0.0
    n_sides = N_START
    tri_hits = 0          # 3 crisp final bounces inside the triangle -> SHATTER!
    hits = []             # (t, n_after, vn, hx, hz)
    pos_h, n_h, rot_h, tri_h = [], [], [], []
    hit_cd = 0.0
    t_shatter = -1.0

    max_f = int(15.0 * FPS)
    for fr in range(max_f):
        pos_h.append(x.copy())
        n_h.append(n_sides)
        rot_h.append(rot)
        tri_h.append(tri_hits)
        if t_shatter > 0:
            break
        for _ in range(SUB):
            t = fr / FPS + _ * DT
            rot += OMEGA * DT
            hit_cd = max(0.0, hit_cd - DT)
            v[1] -= G * DT
            x += v * DT
            # Exact convex N-gon wall collision (inward normals for all n_sides edges)
            vs = poly_verts(n_sides, rot, R_POLY - TUBE)
            best_pen = 0.0
            best_n = None
            for i in range(n_sides):
                p0 = vs[i]
                p1 = vs[(i + 1) % n_sides]
                edge = p1 - p0
                elen = math.hypot(edge[0], edge[1])
                # Inward normal (counter-clockwise vertices from (sin, -cos) -> (-ey, ex) points inward!)
                nx, ny = -edge[1] / elen, edge[0] / elen
                # Check orientation against center (0, 0)
                if nx * (-p0[0]) + ny * (-p0[1]) < 0:
                    nx, ny = -nx, -ny
                dist_in = (x[0] - p0[0]) * nx + (x[1] - p0[1]) * ny
                pen = BALL_R - dist_in
                if pen > best_pen:
                    best_pen = pen
                    best_n = (nx, ny)
            if best_pen > 0.0 and best_n is not None:
                nx, ny = best_n
                x[0] += nx * (best_pen + 1e-4)
                x[1] += ny * (best_pen + 1e-4)
                vn = v[0] * nx + v[1] * ny
                if vn < 0:
                    v[0] -= 2.0 * vn * nx
                    v[1] -= 2.0 * vn * ny
                    # Keep speed brisk & escalating as polygon tightens!
                    prog = (N_START - n_sides) / (N_START - N_MIN)
                    tgt = 2.45 + 1.15 * prog
                    cs = math.hypot(v[0], v[1])
                    if cs > 1e-6:
                        v *= tgt / cs
                    if hit_cd <= 0.0:
                        if n_sides > N_MIN:
                            n_sides -= 1
                            hits.append((t, n_sides, -vn, x[0] - nx * BALL_R, x[1] - ny * BALL_R))
                            # Safety clamp inside newly shrunken polygon!
                            ap = (R_POLY - TUBE) * math.cos(math.pi / n_sides) - BALL_R - 0.02
                            d_c = math.hypot(x[0], x[1])
                            if d_c > ap > 0.05:
                                x *= ap / d_c
                            hit_cd = 0.095
                        else:
                            tri_hits += 1
                            hits.append((t, 3 if tri_hits < 3 else 0, -vn, x[0] - nx * BALL_R, x[1] - ny * BALL_R))
                            hit_cd = 0.14
                            if tri_hits >= 3:
                                t_shatter = t
                                break
        if t_shatter > 0:
            break

    assert t_shatter > 0, "did not shatter triangle"
    shat_rot = rot

    # Climax shatter + seamless Hermite return to (x0, v0) + 24-gon re-bloom!
    FREE_F = int(0.45 * FPS)
    RET_F = int(1.35 * FPS)
    for _ in range(FREE_F):
        pos_h.append(x.copy()); n_h.append(0); rot_h.append(rot); tri_h.append(3)
        for _s in range(SUB):
            rot += OMEGA * DT
            v[1] -= G * 0.25 * DT
            x += v * DT
            v *= 0.9985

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
        rot_h.append(-OMEGA * rem)   # lands cleanly on rot = 0.0 at frame TOTAL!
        n_h.append(0 if u < 0.45 else N_START)
        tri_h.append(3 if u < 0.45 else 0)

    # Generate impact sparks + 420 golden triangle shatter shards!
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_c = [], [], [], [], [], [], [], []
    for (ht, na, hvn, hx, hz) in hits:
        cnt = 20
        sa = rng.uniform(0, 2 * math.pi, cnt)
        sp = rng.uniform(0.4, 1.3, cnt)
        sp_t.append(np.full(cnt, ht))
        sp_x.append(np.full(cnt, hx)); sp_z.append(np.full(cnt, hz))
        sp_vx.append(sp * np.cos(sa)); sp_vz.append(sp * np.sin(sa))
        sp_r.append(rng.uniform(0.007, 0.015, cnt))
        sp_life.append(rng.uniform(0.28, 0.55, cnt))
        sp_c.append(np.full(cnt, 1, np.int16))

    # Triangle shatter shards along the 3 edges of the triangle at t_shatter!
    tv = poly_verts(3, shat_rot, R_POLY)
    N_SH = 420
    per_e = N_SH // 3
    for ei in range(3):
        p0, p1 = tv[ei], tv[(ei + 1) % 3]
        uu = np.linspace(0, 1, per_e)
        px = p0[0] * (1 - uu) + p1[0] * uu + rng.uniform(-0.02, 0.02, per_e)
        pz = p0[1] * (1 - uu) + p1[1] * uu + rng.uniform(-0.02, 0.02, per_e)
        ang_o = np.arctan2(pz, px)
        sp = rng.uniform(0.7, 2.4, per_e)
        sp_t.append(np.full(per_e, t_shatter))
        sp_x.append(px); sp_z.append(pz)
        sp_vx.append(sp * np.cos(ang_o) + rng.uniform(-0.3, 0.3, per_e))
        sp_vz.append(sp * np.sin(ang_o) + rng.uniform(-0.3, 0.3, per_e))
        sp_r.append(rng.uniform(0.010, 0.024, per_e))
        sp_life.append(rng.uniform(0.85, 1.50, per_e))
        sp_c.append(np.where(rng.uniform(0, 1, per_e) < 0.7, 0, 1).astype(np.int16))

    return dict(
        fps=FPS, n_start=N_START, r_poly=np.float32(R_POLY), ball_r=np.float32(BALL_R),
        tube=np.float32(TUBE), t_shatter=np.float32(t_shatter),
        ret_start=np.int32(len(pos_h) - RET_F),
        pos=np.array(pos_h, np.float32), n_sides=np.array(n_h, np.int16),
        rot=np.array(rot_h, np.float32), hits=np.array(hits, np.float32),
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
    for vx0 in (2.15, 2.35, 2.55, 2.75, 2.90, -2.45, -2.65):
        for vz0 in (-1.35, -1.65, -1.95, 1.45, 1.85):
            try:
                cand = run_sides(seed=24, vx0=vx0, vz0=vz0)
            except AssertionError:
                continue
            ht = cand["hits"][:, 0]
            dts = np.diff(np.concatenate([[0.0], ht]))
            mx = float(dts.max())
            dur = len(cand["pos"]) / FPS
            if 10.5 <= dur <= 13.8:
                score = mx + abs(dur - 12.2) * 0.15
                if best is None or score < best[0]:
                    best = (score, mx, vx0, vz0, cand)
    assert best is not None, "no clean sides trajectory"
    _, mx, vx0, vz0, data = best
    np.savez_compressed(sys.argv[1], **data)
    fr = len(data["pos"])
    print(f"sides sim (vx={vx0}, vz={vz0}, max_dt={mx:.2f}s): {fr} frames ({fr/FPS:.2f}s), t_shatter={float(data['t_shatter']):.2f}s, hits={len(data['hits'])}, loop_err={float(np.linalg.norm(data['pos'][0]-data['pos'][-1])):.4f}")
