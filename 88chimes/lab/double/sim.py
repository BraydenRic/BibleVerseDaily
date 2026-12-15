"""Doubling balls: physics for "every bounce, it doubles" (88chimes concept 1).

A gold ring stands upright with glass on both sides, so the balls move in one flat layer.
Every time a ball bounces hard enough (off the ring or off another ball) it splits in two.
At the target count the bottom of the ring opens, everything pours out, the ring closes and
one new ball drops in: the same state as the first frame, so the video loops.

    python3 sim.py <out.npz> [seed]

Units: ring inner radius = 1. Output is one sample per video frame: positions, radii,
generation, birth time, plus every hit (time, speed, generation, x) for the sound.
"""
import sys

import numpy as np
from numba import njit

FPS, SUB = 60, 16
DT = 1.0 / (FPS * SUB)
MAXN = 4096
R0, R_END = 0.135, 0.0142       # first ball, last generation (4096 of these pack the ring)
GENS = 12
G = 3.3                        # gravity in ring radii / s^2: floaty, readable
GATE_HALF = 0.50               # half angle of the opening at the bottom (rad)
SHRINK = (R_END / R0) ** (1 / GENS)


@njit(cache=True, fastmath=True)
def step_many(x, v, r, rt, gen, born, last, hue, n, t, nsteps, gate, split_on, rng_state, hits, nh, maxn, cooldown, vmin, shrink, speed):
    np.random.seed(rng_state)
    for _ in range(nsteps):
        t += DT
        for i in range(n):
            v[i, 1] -= G * DT
            x[i, 0] += v[i, 0] * DT
            x[i, 1] += v[i, 1] * DT
            if r[i] != rt[i]:                      # a newborn eases to its size
                r[i] += (rt[i] - r[i]) * min(1.0, DT * 30)
        # neighbour grid
        rmax = 0.0
        for i in range(n):
            rmax = max(rmax, r[i])
        cell = max(2.05 * rmax, 0.03)
        m = int(2.6 / cell) + 2
        my = int(6.0 / cell) + 2
        head = np.full(m * my, -1, np.int32)
        nxt = np.full(n, -1, np.int32)
        for i in range(n):
            cx = min(max(int((x[i, 0] + 1.3) / cell), 0), m - 1)
            cy = min(max(int((x[i, 1] + 4.5) / cell), 0), my - 1)
            nxt[i] = head[cy * m + cx]
            head[cy * m + cx] = i
        nstart = n
        for i in range(nstart):
            cx = min(max(int((x[i, 0] + 1.3) / cell), 0), m - 1)
            cy = min(max(int((x[i, 1] + 4.5) / cell), 0), my - 1)
            for oy in range(-1, 2):
                for ox in range(-1, 2):
                    ax, ay = cx + ox, cy + oy
                    if ax < 0 or ay < 0 or ax >= m or ay >= my:
                        continue
                    j = head[ay * m + ax]
                    while j >= 0:
                        if j > i:
                            dx, dy = x[j, 0] - x[i, 0], x[j, 1] - x[i, 1]
                            d2 = dx * dx + dy * dy
                            s = r[i] + r[j]
                            if d2 < s * s and d2 > 1e-12:
                                d = np.sqrt(d2)
                                nx, ny = dx / d, dy / d
                                mi, mj = r[i] ** 2, r[j] ** 2
                                w = 1.0 / (mi + mj)
                                pen = (s - d) * 0.5
                                x[i, 0] -= nx * pen * 2 * mj * w
                                x[i, 1] -= ny * pen * 2 * mj * w
                                x[j, 0] += nx * pen * 2 * mi * w
                                x[j, 1] += ny * pen * 2 * mi * w
                                vn = (v[j, 0] - v[i, 0]) * nx + (v[j, 1] - v[i, 1]) * ny
                                if vn < 0:
                                    e = 0.96 if not gate else 0.35
                                    J = -(1 + e) * vn * w
                                    v[i, 0] -= J * mj * nx
                                    v[i, 1] -= J * mj * ny
                                    v[j, 0] += J * mi * nx
                                    v[j, 1] += J * mi * ny
                                    if split_on and -vn > vmin:
                                        for k in (np.int64(i), np.int64(j)):
                                            if t - last[k] > cooldown and n < maxn:
                                                n, nh = split(x, v, r, rt, gen, born, last, hue, n, k, t, -vn, hits, nh, shrink, speed)
                        j = nxt[j]
        for i in range(nstart):                    # the ring
            px, py = x[i, 0], x[i, 1]
            d = np.sqrt(px * px + py * py)
            if d + r[i] > 1.0 and d < 1.12:
                ang = np.arctan2(px, -py)          # 0 at the bottom
                if gate and abs(ang) < GATE_HALF:
                    continue
                if x[i, 1] > 0.6 and t - born[i] < 0.6 and gen[i] == 0 and v[i, 1] < 0:
                    continue                       # the first ball enters through the top
                nx, ny = px / d, py / d
                x[i, 0], x[i, 1] = nx * (1.0 - r[i]), ny * (1.0 - r[i])
                vn = v[i, 0] * nx + v[i, 1] * ny
                if vn > 0:
                    e = 1.0 if not gate else 0.35
                    v[i, 0] -= (1 + e) * vn * nx
                    v[i, 1] -= (1 + e) * vn * ny
                    if split_on and vn > vmin and t - last[i] > cooldown and n < maxn:
                        n, nh = split(x, v, r, rt, gen, born, last, hue, n, i, t, vn, hits, nh, shrink, speed)
    return n, t, nh


@njit(cache=True, fastmath=True)
def split(x, v, r, rt, gen, born, last, hue, n, k, t, vn, hits, nh, shrink, speed):
    """Ball k becomes two of the next generation, leaving at +-a around its own direction."""
    if nh < hits.shape[0]:
        hits[nh, 0], hits[nh, 1], hits[nh, 2], hits[nh, 3], hits[nh, 4], hits[nh, 5] = t, vn, gen[k], x[k, 0], n + 1, hue[k]
        nh += 1
    sp = np.sqrt(v[k, 0] ** 2 + v[k, 1] ** 2)
    sp = max(sp, speed) * (0.97 + 0.06 * np.random.random())
    a0 = np.arctan2(v[k, 1], v[k, 0])
    a = 0.30 + 0.25 * np.random.random()
    c = n
    gen[k] += 1
    gen[c] = gen[k]
    h = 0.25 / 2.0 ** (gen[k] - 1)
    hue[c] = hue[k] + h
    hue[k] = hue[k] - h
    rt[k] = rt[k] * shrink
    rt[c] = rt[k]
    r[c] = r[k] * 0.75
    r[k] = r[k] * 0.92
    px, py = -np.sin(a0), np.cos(a0)
    x[c, 0], x[c, 1] = x[k, 0] - px * r[k] * 0.5, x[k, 1] - py * r[k] * 0.5
    x[k, 0] += px * r[k] * 0.5
    x[k, 1] += py * r[k] * 0.5
    v[k, 0], v[k, 1] = sp * np.cos(a0 + a), sp * np.sin(a0 + a)
    v[c, 0], v[c, 1] = sp * np.cos(a0 - a), sp * np.sin(a0 - a)
    born[k] = t
    born[c] = t
    last[k] = t
    last[c] = t
    return n + 1, nh


def run(seed=3, cooldown=0.42, speed=1.9, hold=0.9, drain=2.6, x0=-0.24, verbose=True):
    x, v = np.zeros((MAXN, 2)), np.zeros((MAXN, 2))
    r, rt = np.zeros(MAXN), np.zeros(MAXN)
    gen, born, last = np.zeros(MAXN, np.int32), np.full(MAXN, -9.0), np.full(MAXN, -9.0)
    hits = np.zeros((20000, 6))
    hue = np.full(MAXN, 0.5)
    x[0], v[0] = (x0, 0.56), (0.0, 0.0)     # at rest: the last frames grow it here
    r[0] = rt[0] = R0
    n, t, nh, gate, full_t = 1, 0.0, 0, False, None
    X, RAD, GEN, N, BORN, HUE = [], [], [], [], [], []
    f = 0
    while True:
        X.append(x.astype(np.float32).copy()); RAD.append(r.astype(np.float32).copy())
        GEN.append(gen.astype(np.int8).copy()); N.append(n); BORN.append(born.astype(np.float32).copy()); HUE.append(hue.astype(np.float32).copy())
        if full_t is None and n >= MAXN:
            full_t = t
        gate = full_t is not None and t > full_t + hold
        if full_t is not None and t > full_t + hold + drain:
            break
        if t > 40:
            break
        n, t, nh = step_many(x, v, r, rt, gen, born, last, hue, n, t, SUB, gate, full_t is None,
                             seed * 1000 + f, hits, nh, MAXN, cooldown, 0.12, SHRINK, speed)
        f += 1
    if verbose:
        N_ = np.array(N)
        marks = {c: round(float(np.argmax(N_ >= c)) / FPS, 2) for c in (2, 4, 8, 16, 64, 256, 1024, 4096) if (N_ >= c).any()}
        print(f"seed {seed} cd {cooldown} sp {speed}: full at {full_t and round(full_t, 2)} s, frames {f}, hits {nh}", marks, flush=True)
    return dict(x=np.array(X), r=np.array(RAD), gen=np.array(GEN), n=np.array(N), born=np.array(BORN), hue=np.array(HUE),
                hits=hits[:nh], full=full_t or -1, hold=hold, drain=drain, fps=FPS)


if __name__ == "__main__":
    np.savez_compressed(sys.argv[1], **run(int(sys.argv[2]) if len(sys.argv) > 2 else 3))
