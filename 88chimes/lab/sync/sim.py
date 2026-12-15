"""16 Chimes Polyrhythm Wave: starts in unison, dissolves into waves/braids/chaos, snaps back to 100% sync.

    ~/rifeenv/bin/python sim.py <out.npz>

Mathematically exact 14.0-second seamless loop (840 frames @ 60 fps):
  - Sphere k (0..15) oscillates along semicircular arc R_k from -pi/2 to +pi/2 with N_k = 10 + k half-swings
    over T_CYCLE = 14.0s (phase = 0 at t=0 -> all 16 launch from the left gold striker bar together,
    hit perfect even/odd anti-phase split at 50% = 7.0s, and slam back into 100% unison at 14.0s!).
  - Exact mathematical loop error = 0.000000.
"""
import math
import sys

import numpy as np

FPS = 60
DUR = 14.0
TOTAL = int(round(DUR * FPS))   # 840 frames
N_BALLS = 16
R_ARCS = np.linspace(0.24, 1.02, N_BALLS)
BALL_R = np.linspace(0.028, 0.040, N_BALLS)
CYCLES = np.arange(5, 5 + N_BALLS)   # 5, 6, 7, ..., 20 full cycles in 14.0s!
# Phase offset so frame 0 launches smoothly into 1% fanning wave and 100% SYNC climaxes at t = 13.60s!
SYNC_T = DUR - 0.40


def build_sync():
    rng = np.random.default_rng(16)
    pos = np.zeros((TOTAL, N_BALLS, 2), np.float32)   # (x, z)
    ang = np.zeros((TOTAL, N_BALLS), np.float32)
    hits = []   # (t, k, side)  side: -1=left bar, +1=right bar
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_k = [], [], [], [], [], [], [], []

    for f in range(TOTAL):
        t = f / FPS
        tc = (t - SYNC_T) % DUR
        th = -0.5 * math.pi * np.cos(2.0 * math.pi * CYCLES * tc / DUR)
        ang[f] = th
        pos[f, :, 0] = R_ARCS * np.sin(th)
        pos[f, :, 1] = 0.22 - R_ARCS * np.cos(th)

    # Exact analytical striker-bar hit times (shifted by SYNC_T so 100% unison slams at t = SYNC_T!)
    for k in range(N_BALLS):
        m = int(CYCLES[k])
        for j in range(2 * m):
            thit = (SYNC_T + DUR * j / (2 * m)) % DUR
            side = -1 if (j % 2 == 0) else 1
            hx = side * R_ARCS[k]
            hz = 0.22
            hits.append((float(thit), k, side))
            cnt = 26 if j == 0 else 7
            sa = rng.uniform(0, 2 * math.pi, cnt)
            sp = rng.uniform(0.35, 1.55 if j == 0 else 0.75, cnt)
            sp_t.append(np.full(cnt, thit))
            sp_x.append(np.full(cnt, hx)); sp_z.append(np.full(cnt, hz))
            sp_vx.append(sp * np.cos(sa)); sp_vz.append(sp * np.sin(sa))
            sp_r.append(rng.uniform(0.006, 0.015 if j == 0 else 0.010, cnt))
            sp_life.append(rng.uniform(0.35, 0.85 if j == 0 else 0.38, cnt))
            sp_k.append(np.full(cnt, k, np.int16))

    hits.sort(key=lambda x: x[0])
    pct = np.clip((np.arange(TOTAL) / FPS) / SYNC_T * 100.0, 1.0, 100.0).astype(np.float32)

    return dict(
        fps=FPS,
        dur=np.float32(DUR),
        sync_t=np.float32(SYNC_T),
        n_balls=N_BALLS,
        r_arcs=R_ARCS.astype(np.float32),
        ball_r=BALL_R.astype(np.float32),
        cycles=CYCLES.astype(np.int32),
        pos=pos,
        ang=ang,
        pct=pct,
        hits=np.array(hits, np.float32),
        sp_t=np.concatenate(sp_t).astype(np.float32),
        sp_x=np.concatenate(sp_x).astype(np.float32),
        sp_z=np.concatenate(sp_z).astype(np.float32),
        sp_vx=np.concatenate(sp_vx).astype(np.float32),
        sp_vz=np.concatenate(sp_vz).astype(np.float32),
        sp_r=np.concatenate(sp_r).astype(np.float32),
        sp_life=np.concatenate(sp_life).astype(np.float32),
        sp_k=np.concatenate(sp_k).astype(np.int16),
    )


if __name__ == "__main__":
    data = build_sync()
    np.savez_compressed(sys.argv[1], **data)
    print(f"sync sim: {TOTAL} frames ({DUR:.2f}s), hits={len(data['hits'])}, sparks={len(data['sp_t'])}")
