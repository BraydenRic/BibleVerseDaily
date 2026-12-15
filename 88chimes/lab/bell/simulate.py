"""Deform the bell for every frame: global squash/lean/ripple springs (damped, softer every hit),
a smoothed dent where the ball presses, and a melt to a puddle and back for 100%.

    python3 simulate.py <out_dir>     -> verts.npy (frames, verts, 3), faces.npy, ball.npy, drops.npy
"""
import sys
from pathlib import Path

import numpy as np

import timeline as tl

OUT = Path(sys.argv[1])
SEG, NO, NI = 160, 110, 40
SUB = 8                                  # spring substeps per frame

# --- bell profile (radius, height), knob to lip outside, then the inside back up -----------------
ctrl = np.array([[0, 1.0], [.034, .994], [.062, .972], [.074, .94], [.062, .908], [.045, .888], [.052, .872],
                 [.10, .860], [.18, .838], [.245, .79], [.283, .71], [.303, .62], [.322, .52], [.346, .42],
                 [.385, .315], [.44, .215], [.505, .125], [.56, .065], [.60, .03], [.607, .012], [.594, 0.0]])
inner = np.array([[.594, 0.0], [.562, .012], [.52, .055], [.465, .12], [.40, .21], [.345, .32], [.306, .42], [.282, .52],
                  [.262, .62], [.238, .70], [.20, .76], [.13, .795], [.0, .80]])


def resample(p, n):
    from scipy.interpolate import PchipInterpolator
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    q = np.linspace(0, s[-1], n)
    return np.c_[PchipInterpolator(s, p[:, 0])(q), PchipInterpolator(s, p[:, 1])(q)], q / s[-1]


po, so = resample(ctrl, NO)
pi_, si = resample(inner, NI)
# two raised bands round the waist and one by the lip, so it reads as a cast bell
for z0, w, a in ((.50, .011, .010), (.465, .011, .010), (.135, .013, .011), (.80, .010, .006)):
    po[:, 0] += a * np.exp(-((po[:, 1] - z0) / w) ** 2) * (po[:, 0] > .15)
prof = np.vstack([po, pi_[1:]])
NR = len(prof)
th = np.arange(SEG) * 2 * np.pi / SEG
C, S = np.cos(th), np.sin(th)
r0, z0 = prof[:, :1] * np.ones(SEG), prof[:, 1:] * np.ones(SEG)      # (NR, SEG)

# puddle target: outside -> top skin, inside -> underside, with a wavy rim
rng = np.random.default_rng(4)
rim = 1 + sum(a * np.cos(k * th + p) for k, a, p in ((2, .05, .6), (3, .07, 2.1), (5, .045, 4.0), (7, .022, 1.0)))
area = np.r_[0, np.cumsum(np.linalg.norm(np.diff(po, axis=0), axis=1) * (po[1:, 0] + po[:-1, 0]) / 2)]
fo = np.sqrt(area / area[-1])
fo = .25 * so + .75 * fo
RP = .80
pud_r = np.r_[RP * fo, RP * np.linspace(1, 0, NI)[1:]]
edge = np.clip(1 - fo, 0, 1)
pud_top = .012 + .062 * (1 - np.exp(-edge * 13)) - .012 * np.exp(-(fo / .28) ** 2)
pud_z = np.r_[pud_top, np.full(NI - 1, .001)]
lob = np.clip((pud_r / RP)[:, None], 0, 1) ** 1.5
PR = pud_r[:, None] * (1 + (rim - 1) * lob)
PZ = pud_z[:, None] * np.ones(SEG)

# --- springs: q squash, (ax, ay) lean, e2/e3 lip flutter, pw puddle wave ---------------------------
dt = 1 / tl.FPS / SUB
offs = [(0, 0), (.02, .0), (-.03, .01), (.04, -.01), (-.05, .02), (.06, .0), (-.06, -.02), (.07, .02), (-.07, 0), (.05, 0), (.0, 0)]
HISTORY = int(.35 / dt)
q = qv = 0.0
lean, leanv = np.zeros(2), np.zeros(2)
flut, flutv = np.zeros(2), np.zeros(2)
hist = np.zeros((HISTORY, 5))
smooth = lambda x: x * x * (3 - 2 * x)

verts = np.zeros((tl.NF, NR * SEG, 3), np.float32)
ball = np.zeros((tl.NF, 5), np.float32)          # x, y, z(centre), roll, percent
prev_phase = None


def ball_x(t):
    h = [tl.HITS[0] - tl.PF_LOOP] + tl.HITS + [tl.T_LAUNCH, tl.T_LAUNCH + tl.PF_LOOP]
    o = [(0, 0)] + offs + [(0, 0), (0, 0)]
    h[0], o[0] = tl.HITS[0] - tl.PF_LOOP, (0, 0)
    return np.array([np.interp(t, h, [a[k] for a in o]) for k in (0, 1)])


def stiffness(s):
    """rad/s and damping ratio of the body wobble at softness s (v2: visible wobble from 10%)."""
    return 2 * np.pi * (17.5 * (1 - s) ** 2.1 + 2.4), .045 + .055 * (1 - s) ** 1.8


cur_s = resid = 0.0
roll = 0.0
last_xy = ball_x(0)
warm = int(1.2 / dt)
total = tl.NF * SUB
ptr = 0
for step in range(-warm, total):
    t = step * dt
    tt = t if t >= 0 else t + tl.DUR_RAW          # warm-up runs the end of the loop, so frame 0 is settled
    z, phase, k = tl.ball_z(tt)
    s = tl.soft(k) if k >= 0 else 0.0
    if tt > tl.T_LAUNCH or k < 0:
        s = .30 if k == 10 else 0.0
        if k == 10:
            s = .42 * max(0, 1 - (tt - tl.T_LAUNCH) / .45)
        elif tt < tl.HITS[0]:
            s = 0.0
    w, zeta = stiffness(min(s, .95))
    depth = max(0.0, tl.H - z) if phase in ("touch", "splat", "reform") else 0.0
    if phase != prev_phase or k != cur_s:
        if phase == "touch":
            resid = q                                 # still wobbling when hit again: ease it out, no jump
            kick = s ** .72 if s > 0 else 0.0         # v2: visible lean & rim flutter from 10% onward
            sgn = 1 if k % 2 else -1
            leanv += kick * np.array([sgn * 4.4, 2.0 * np.cos(k * 2.1)])
            flutv += kick * np.array([5.8, 4.6 * sgn])
        prev_phase, cur_s = phase, k
    # progressive resting slump: by 50-90% the bell visibly sags & droops even between hits
    slump_q = .17 * (s ** 1.55) if (0 < k < 10 and phase in ("fly", "touch")) else 0.0
    slump_l = (.13 * (s ** 1.75) * (1 if k % 2 else -1)) if (0 < k < 10 and phase in ("fly", "touch")) else 0.0
    if phase == "touch":
        f = .92 - .16 * s                         # share of the press taken by the whole body
        target = max(slump_q, f * depth + resid * np.exp(-((tt - tl.HITS[k]) / .07) ** 2))
        nv = (target - q) / dt
        qv = np.clip(nv * (1 + 1.45 * (s ** .8)), -10, 10)  # softer = a bigger rebound wobble
        q = target
    elif phase in ("splat", "rest"):
        q += (0 - q) * .03
        qv = 0
    elif phase == "reform":
        q, qv = 0.0, -2.6
    else:
        qv += (-w * w * (q - slump_q) - 2 * zeta * w * qv) * dt
        q += qv * dt
    lean_eq = np.array([slump_l, .25 * slump_l])
    for a, eq, v, wk, zk in ((lean, lean_eq, leanv, .72 * w, zeta * .9), (flut, np.zeros(2), flutv, 1.32 * w, zeta)):
        v += (-wk * wk * (a - eq) - 2 * zk * wk * v) * dt
        a += v * dt
    q = np.clip(q, -.42, .78)
    ptr = (ptr + 1) % HISTORY
    hist[ptr] = (q, lean[0], lean[1], flut[0], flut[1])
    if step < 0 or step % SUB:
        continue
    fr = step // SUB

    # each height sees the springs a moment later: the wobble travels down the bell like jelly
    lag = (1 - z0[:, 0]) * .058 * (s ** .75 if s > 0 else 0.0)
    back, frac = np.divmod(lag / dt, 1)             # interpolated: whole steps left rings in the gold
    back = back.astype(int)
    qz, lx, ly, f2, f3 = (hist[(ptr - back) % HISTORY] * (1 - frac[:, None]) + hist[(ptr - back - 1) % HISTORY] * frac[:, None]).T[:, :, None]
    if phase == "touch":
        qz = np.full_like(qz, q) * .5 + qz * .5
    bulge = 4 * z0 * (1 - z0)
    R_ = r0 * (1 + qz * (1.20 * bulge + .34))
    R_ = R_ * (1 + (1 - z0) ** 2 * (f2 * np.cos(2 * th + .4) + .7 * f3 * np.cos(3 * th)))
    Z_ = z0 * (1 - qz)
    Z_ = Z_ + (1 - z0) ** 3 * np.abs(f3 * .26 * (1 + np.cos(3 * th)))
    X = R_ * C + lx * z0 ** 1.5
    Y = R_ * S + ly * z0 ** 1.5

    # melt to the puddle and back
    m = 0.0
    if phase == "rest":
        m = 1.0
    elif phase in ("splat", "reform"):              # tied to the ball, so they never part
        m = max(smooth(np.clip((1 - z / tl.H - .18) / .74, 0, 1)), 1e-4)
    if m > 0:
        ts = tt - tl.T_SPLAT
        ring = .30 * np.exp(-3.4 * max(0, ts - .12)) * np.sin(13 * max(0, ts - .12))
        rr = pud_r[:, None] / RP
        wave = .030 * np.exp(-2.6 * max(0, ts - .1)) * np.sin(17 * rr - 21 * ts) * np.clip(rr * 3, 0, 1) * np.clip((1 - rr) * 5, 0, 1)
        gather = 1.0
        if phase == "rest" and tt > tl.T_REFORM - .22:          # draws itself in before it jumps
            gather = 1 - .16 * smooth((tt - tl.T_REFORM + .22) / .22)
        if phase == "reform":
            gather = .84
        pr = PR * (1 + .42 * ring) * gather
        top = np.arange(NR)[:, None] < NO
        pz = PZ * (1 + .5 * (1 - gather) / .16) + wave * top * (ts > .1)
        # the bell keeps contact with the ball while it collapses or rises
        hgt = max(z, .02) / tl.H
        br = r0 * (1 + (1 - hgt) * (.55 * bulge + .35))
        rad = br * (1 - m) + pr * m
        kn = min(1.0, (1 - hgt) * 3.5)              # the knob sinks into the body first
        zk = np.where(z0 > .87, .87 + (z0 - .87) * (1 - .9 * kn), z0)
        zz = zk / zk.max() * max(0.0, hgt - m * float(PZ[0, 0])) + pz * m
        mm = min(1, m * 1.6)
        X = rad * C
        Y = rad * S
        Z_ = np.maximum(zz, PZ * .2 * mm)

    # local dent: push everything out of the ball, then spread that push smoothly over the skin
    bx = ball_x(tt)
    if phase in ("rest",):
        bx = np.zeros(2)
    cz = z + tl.R
    if phase != "fly" or z < 1.35:
        P = np.stack([X, Y, Z_], -1)
        D = np.zeros_like(P)
        c = np.array([bx[0], bx[1], cz])
        its = int(10 + 90 * (s if phase in ("touch", "fly") else 1))
        for it in range(its):
            v = P + D - c
            d = np.linalg.norm(v, axis=-1, keepdims=True)
            pen = np.maximum(0, (tl.R + .004) - d)
            n = v / np.maximum(d, 1e-6)
            n[..., 2] = np.minimum(n[..., 2], -.05)          # always downward, never over the ball
            n /= np.linalg.norm(n, axis=-1, keepdims=True)
            D += n * pen
            if it < its - 1:
                A = D.copy()
                A[1:-1] = .5 * D[1:-1] + .125 * (D[2:] + D[:-2] + np.roll(D, 1, 1)[1:-1] + np.roll(D, -1, 1)[1:-1])
                A[0] = A[1].mean(0)
                D = A * .999
        P = P + D
        X, Y, Z_ = P[..., 0], P[..., 1], P[..., 2]
    top_ring = np.arange(NR)[:, None] < NO
    Z_ = np.where(top_ring, np.maximum(Z_, .004), np.maximum(Z_, .0005))
    verts[fr] = np.stack([X, Y, Z_], -1).reshape(-1, 3)
    dx = bx - last_xy
    last_xy = bx
    ball[fr] = (bx[0], bx[1], cz, 0, tl.percent(tt))

# gold droplets thrown by the splat, drawn back in when it re-forms
ND = 16
limit = rng.uniform(.86, .96, ND)       # they all stay on the pedestal
drops = np.zeros((tl.NF, ND, 4), np.float32)
a = np.arange(ND) * 2 * np.pi / ND + rng.uniform(-.15, .15, ND)
vz, rd = rng.uniform(1.7, 3.3, ND), rng.uniform(.018, .042, ND)
for fr in range(tl.NF):
    tau = fr / tl.FPS - (tl.T_SPLAT + .10)
    if tau < 0 or fr / tl.FPS > tl.T_REFORM + .18:
        continue
    land = 2 * vz / tl.G
    x = np.minimum(tau, land)
    rad = .72 + (limit - .72) * x / land                  # they leave from the rim
    z = vz * x - tl.G * x * x / 2 + rd
    flat = np.where(tau > land, .55, 1.0)
    back = np.clip((fr / tl.FPS - (tl.T_REFORM - .22)) / .40, 0, 1) ** 2
    rad = rad * (1 - back) + .2 * back
    drops[fr] = np.stack([rad * np.cos(a), rad * np.sin(a), np.maximum(z * np.where(tau > land, .6, 1), rd * .5), rd * np.clip(tau / .05, 0, 1) * (1 - back)], -1)

i, j = np.meshgrid(np.arange(NR - 1), np.arange(SEG), indexing="ij")
v = lambda a, b: a * SEG + b % SEG
faces = np.stack([v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)], -1).reshape(-1, 4).astype(np.int32)
OUT.mkdir(exist_ok=True, parents=True)
np.save(OUT / "verts.npy", verts); np.save(OUT / "faces.npy", faces); np.save(OUT / "ball.npy", ball); np.save(OUT / "drops.npy", drops)
jump = np.abs(np.diff(verts, axis=0)).max((1, 2))
print("frames", tl.NF, "verts", verts.shape[1], "max step", jump.max().round(3), "at", jump.argmax(), "loop gap", np.abs(verts[0] - verts[-1]).max().round(4), "nan", np.isnan(verts).any())
