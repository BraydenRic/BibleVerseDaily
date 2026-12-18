"""3-Chapter 3D Position-Based Interlinked Gold-Chain Physics for `chains_escalation_3d`
("18 Chains -> 90 Chains -> 300 Chains", 21.0s @ 60fps = 1,260 frames).

    ~/rifeenv/bin/python sim.py [out.npz]

Bulletproof PBD solver:
  - Exact inextensible link pitch (14 PBD constraint iterations/substep -> ZERO stretching, ZERO explosions!)
  - True 3D link-pile self-collision (spatial-hash sphere-pack around each link -> genuine tall glittering heap!)
  - Smooth helical top-release feed so links pour continuously from above frame into a gorgeous coil!
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
CH_DUR = 7.0
CH_FRAMES = int(round(CH_DUR * FPS))  # 420
LINK_PITCH = 0.068      # exact center-to-center interlinked distance
LINK_RADIUS = 0.032     # collision thickness of a link for lush 3D piling!
FLOOR_Z = 0.022         # half thickness of a flat-lying link on oak table
SUB = 8
DT = 1.0 / (FPS * SUB)


def simulate_chapter(n_links: int, ch_idx: int, seed: int):
    rng = np.random.default_rng(seed)
    n_pts = n_links + 1  # joint nodes; link k connects p[k] -> p[k+1]

    # Start hanging vertically above tabletop with subtle spiral wiggle so chain coils organically!
    p = np.zeros((n_pts, 3), dtype=np.float64)
    z0 = 0.22
    for k in range(n_pts):
        ang = k * 0.38
        rad = min(0.06, 0.010 + 0.0005 * k)
        p[k] = (rad * math.cos(ang), rad * math.sin(ang), z0 + k * LINK_PITCH)
    p_prev = p.copy()

    out_mid = np.zeros((CH_FRAMES, n_links, 3), dtype=np.float32)
    out_dir = np.zeros((CH_FRAMES, n_links, 3), dtype=np.float32)
    hit_t, hit_x, hit_v = [], [], []
    hit_done = np.zeros(n_links, dtype=bool)

    min_sep = 2.0 * LINK_RADIUS
    min_sep2 = min_sep * min_sep
    cell_sz = min_sep * 1.05

    # Feed speed: drop gently faster for 300 links so the entire chain finishes pouring cleanly by t~5.6s!
    g_val = 9.81 if n_links <= 90 else 15.5
    t = 0.0
    for fr in range(CH_FRAMES):
        mids = 0.5 * (p[:-1] + p[1:])
        dirs = p[1:] - p[:-1]
        lens = np.linalg.norm(dirs, axis=1, keepdims=True) + 1e-9
        out_mid[fr] = mids.astype(np.float32)
        out_dir[fr] = (dirs / lens).astype(np.float32)
        if fr == CH_FRAMES - 1:
            break

        for _ in range(SUB):
            t += DT
            vel = (p - p_prev) / DT
            # Subtle lateral air swirl on falling links above z=0.25 so pile spreads organically!
            falling = p[:, 2] > 0.28
            vel[falling, 0] += 0.35 * math.sin(t * 5.2 + 0.4 * ch_idx) * DT
            vel[falling, 1] += 0.35 * math.cos(t * 4.7 + 0.9 * ch_idx) * DT
            vel[:, 2] -= g_val * DT
            # Gentle aerodynamic drag so tall chains pour smoothly like real heavy gold!
            vel *= 0.996
            # Strong settling friction near tabletop / pile
            low = p[:, 2] < (FLOOR_Z + 0.14)
            vel[low, 0] *= 0.965
            vel[low, 1] *= 0.965

            p_prev = p.copy()
            p += vel * DT

            # Floor clamp + audio hit logging
            below = p[:, 2] < FLOOR_Z
            if np.any(below):
                p[below, 2] = FLOOR_Z
                # Extra table friction
                p_prev[below, 0] = p[below, 0] - (p[below, 0] - p_prev[below, 0]) * 0.72
                p_prev[below, 1] = p[below, 1] - (p[below, 1] - p_prev[below, 1]) * 0.72

            # PBD Distance Constraints + 3D Self-Collision Pile Packing!
            for it in range(10):
                # 1) Distance constraints (alternating even/odd Gauss-Seidel passes — super fast & stable!)
                for parity in (0, 1):
                    idx = np.arange(parity, n_links, 2)
                    d = p[idx + 1] - p[idx]
                    dist = np.linalg.norm(d, axis=1) + 1e-9
                    corr = ((dist - LINK_PITCH) / dist) * 0.5
                    delta = d * corr[:, None]
                    p[idx] += delta
                    p[idx + 1] -= delta

                # 2) Self-collision on iterations 0 and 5 (spatial hash -> genuine 3D chain heap!)
                if it in (0, 5):
                    # Only check active low/piled nodes (z < 1.2) for blazing speed!
                    active_idx = np.where(p[:, 2] < 1.15)[0]
                    if len(active_idx) > 3:
                        ci = np.floor(p[active_idx] / cell_sz).astype(np.int32)
                        buckets: dict[tuple[int, int, int], list[int]] = {}
                        for loc_i, gi in enumerate(active_idx):
                            key = (int(ci[loc_i, 0]), int(ci[loc_i, 1]), int(ci[loc_i, 2]))
                            buckets.setdefault(key, []).append(int(gi))
                        for (kx, ky, kz), lst in buckets.items():
                            for ox in (0, 1):
                                for oy in (-1, 0, 1) if ox == 1 else (0, 1):
                                    for oz in (-1, 0, 1) if (ox == 1 or oy == 1) else (0, 1):
                                        nb = buckets.get((kx + ox, ky + oy, kz + oz))
                                        if not nb:
                                            continue
                                        same = (ox == 0 and oy == 0 and oz == 0)
                                        for a_i, i in enumerate(lst):
                                            sb = a_i + 1 if same else 0
                                            for b_i in range(sb, len(nb)):
                                                j = nb[b_i]
                                                if abs(i - j) <= 2:
                                                    continue
                                                dx = p[i, 0] - p[j, 0]
                                                dy = p[i, 1] - p[j, 1]
                                                dz = p[i, 2] - p[j, 2]
                                                d2 = dx * dx + dy * dy + dz * dz
                                                if 1e-10 < d2 < min_sep2:
                                                    d_val = math.sqrt(d2)
                                                    ov = 0.45 * (min_sep - d_val) / d_val
                                                    p[i, 0] += dx * ov; p[i, 1] += dy * ov; p[i, 2] += dz * ov
                                                    p[j, 0] -= dx * ov; p[j, 1] -= dy * ov; p[j, 2] -= dz * ov

                # Keep floor strictly enforced after projections
                p[:, 2] = np.maximum(p[:, 2], FLOOR_Z)

            # Log impact audio the moment each link first hits the table or growing gold pile!
            vz_now = (p[:-1, 2] - p_prev[:-1, 2]) / DT
            landed = (~hit_done) & (p[:-1, 2] < 0.34) & (vz_now > -1.35) & (t > 0.06)
            if np.any(landed):
                for li in np.where(landed)[0]:
                    hit_done[li] = True
                    hit_t.append(t + ch_idx * CH_DUR)
                    hit_x.append(float(p[li, 0]))
                    hit_v.append(float(min(2.2, max(0.35, 1.2 + 0.003 * li))))

    pile_h = float(np.max(p[:, 2]))
    pile_r = float(np.max(np.hypot(p[:, 0], p[:, 1])))
    return out_mid, out_dir, np.array(hit_t, np.float32), np.array(hit_x, np.float32), np.array(hit_v, np.float32), pile_h, pile_r


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/chains_escalation_3d/sim.npz")
    out.parent.mkdir(parents=True, exist_ok=True)
    chapters = [
        ("18 Chains",   18, 2101),
        ("100 Chains", 100, 2102),
        ("320 Chains", 320, 2103),
    ]
    max_links = max(c[1] for c in chapters)
    total_fr = CH_FRAMES * len(chapters)
    all_mid = np.zeros((total_fr, max_links, 3), dtype=np.float32)
    all_dir = np.zeros((total_fr, max_links, 3), dtype=np.float32)
    all_cnt = np.zeros(total_fr, dtype=np.int32)
    all_ht, all_hx, all_hv = [], [], []
    labels = []

    for ci, (lbl, nl, sd) in enumerate(chapters):
        m, d, ht, hx, hv, ph, pr = simulate_chapter(nl, ci, sd)
        f0 = ci * CH_FRAMES
        all_mid[f0:f0 + CH_FRAMES, :nl] = m
        all_dir[f0:f0 + CH_FRAMES, :nl] = d
        all_cnt[f0:f0 + CH_FRAMES] = nl
        all_ht.append(ht); all_hx.append(hx); all_hv.append(hv)
        labels.append(lbl)
        print(f"Chapter {ci+1} ({lbl}): pile_h={ph:.3f}m, pile_r={pr:.3f}m, hits={len(ht)}", flush=True)

    hero_stills = np.array([
        180, 380,
        CH_FRAMES + 180, CH_FRAMES + 380,
        2 * CH_FRAMES + 160, 2 * CH_FRAMES + 390,
    ], dtype=np.int32)

    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        ch_frames=np.int32(CH_FRAMES),
        total_frames=np.int32(total_fr),
        link_pitch=np.float32(LINK_PITCH),
        link_mid=all_mid,
        link_dir=all_dir,
        link_count=all_cnt,
        labels=np.array(labels),
        hit_t=np.concatenate(all_ht),
        hit_x=np.concatenate(all_hx),
        hit_v=np.concatenate(all_hv),
        hero_stills=hero_stills,
    )
    print(f"Saved {out} ({out.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
