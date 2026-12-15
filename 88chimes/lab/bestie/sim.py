"""You and your best friend: two glowing jewel marbles (rose + sky) in an emotional 14.8s story loop.

    ~/rifeenv/bin/python sim.py <out.npz>

Story beats (60 fps, 888 frames, seamless loop):
  0.0 - 3.0 s  "always in sync"        Twin rose + sky orbs orbit & chime harmonious 3rds/5ths.
  3.0 - 5.6 s  "one gets trapped"      A gold cage ring snaps around Rose; Rose pings frantically inside.
  5.6 - 7.8 s  "the other breaks you out"  Sky pulls back and rams the cage 3 times -> SHATTER (360 gold shards!).
  7.8 - 11.2 s "catches you every time"    Rose drops toward the floor; Sky dives under with blazing comet trail,
                                           catches Rose cleanly in mid-air, and boosts both soaring upward!
 11.2 - 14.8 s "never leaving you behind"  Both weave a radiant double-helix spiral, bloom a glowing golden halo
                                           heart-spark burst, and return seamlessly to frame 0's twin orbit!
"""
import math
import sys

import numpy as np

FPS = 60
DUR = 14.8
TOTAL = int(round(DUR * FPS))   # 888 frames
R_ARENA = 1.0
R_ORB = 0.072

# Story timestamps
T_TRAP = 3.00
T_RAM1 = 5.75
T_RAM2 = 6.50
T_SHATTER = 7.35
T_DROP_START = 8.15
T_CATCH = 9.55
T_SPIRAL = 11.15
T_HEART = 12.60


def ease(u):
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = np.clip(u, 0.0, 1.0)
    return 1 - (1 - u) ** 3


def hermite(p0, v0, p1, v1, u, T):
    u = float(np.clip(u, 0.0, 1.0))
    h00 = 2 * u**3 - 3 * u**2 + 1
    h10 = u**3 - 2 * u**2 + u
    h01 = -2 * u**3 + 3 * u**2
    h11 = u**3 - u**2
    return h00 * p0 + h10 * T * v0 + h01 * p1 + h11 * T * v1


def build_sim():
    rng = np.random.default_rng(88)
    pos_a = np.zeros((TOTAL, 2), np.float32)   # Rose ("you")
    pos_b = np.zeros((TOTAL, 2), np.float32)   # Sky ("your best friend")
    cage_c = np.array([-0.26, 0.14], float)    # Gold cage center
    cage_r = 0.30
    cage_scale = np.zeros(TOTAL, np.float32)
    cage_shake = np.zeros(TOTAL, np.float32)
    cage_crack = np.zeros(TOTAL, np.float32)   # 0, 1, 2 cracks -> shattered!
    phase_id = np.zeros(TOTAL, np.int16)       # 0..4 caption beats

    # Event lists for audio + sparks
    # chimes: (t, kind, x, y, val)  kind: 0=sync, 1=trapped_ping, 2=ram, 3=shatter, 4=catch, 5=helix_chime, 6=heart_bloom
    events = []
    # particles: (t0, x0, z0, vx, vz, r0, life, col_id)  col_id: 0=gold, 1=rose, 2=sky, 3=white-gold
    pt_t, pt_x, pt_z, pt_vx, pt_vz, pt_r, pt_life, pt_c = [], [], [], [], [], [], [], []

    def add_burst(t0, cx, cz, cnt, spd_lo, spd_hi, r_lo, r_hi, l_lo, l_hi, col_id, grav=0.75):
        ang = rng.uniform(0, 2 * math.pi, cnt)
        sp = rng.uniform(spd_lo, spd_hi, cnt)
        pt_t.append(np.full(cnt, t0))
        pt_x.append(np.full(cnt, cx)); pt_z.append(np.full(cnt, cz))
        pt_vx.append(sp * np.cos(ang)); pt_vz.append(sp * np.sin(ang))
        pt_r.append(rng.uniform(r_lo, r_hi, cnt))
        pt_life.append(rng.uniform(l_lo, l_hi, cnt))
        pt_c.append(np.full(cnt, col_id, np.int16))

    # --- Orbit helper (used at start 0..3.0s AND seamlessly rejoined at end 13.5..14.8s) ---
    # Twin figure-8 / braided orbit inside R=0.58 so frame 0 and frame TOTAL match identically!
    def orbit_a(t):
        w = 2 * math.pi / 3.0
        return np.array([0.56 * math.cos(w * t), 0.42 * math.sin(w * t) + 0.10 * math.sin(2 * w * t)])

    def orbit_b(t):
        w = 2 * math.pi / 3.0
        return np.array([0.56 * math.cos(w * t + math.pi), 0.42 * math.sin(w * t + math.pi) - 0.10 * math.sin(2 * w * t)])

    def orbit_vel(fn, t):
        eps = 1e-4
        return (fn(t + eps) - fn(t - eps)) / (2 * eps)

    # Pre-record sync chimes during 0..2.9s
    for idx, tc in enumerate(np.linspace(0.25, 2.75, 7)):
        p = orbit_a(tc) if idx % 2 == 0 else orbit_b(tc)
        events.append((float(tc), 0, float(p[0]), float(p[1]), float(idx)))
        add_burst(float(tc), float(p[0]), float(p[1]), 14, 0.25, 0.75, 0.007, 0.013, 0.3, 0.55, 1 if idx % 2 == 0 else 2)

    # Pre-simulate Rose frantic trapped pings inside cage (3.15s .. 7.25s)
    ping_times = np.linspace(3.45, 7.05, 11)
    ping_angles = np.array([0.4, 2.3, 4.1, 0.8, 2.8, 4.9, 1.3, 3.4, 5.5, 1.9, 4.0])
    inner_r = cage_r - 0.028 - R_ORB   # ~0.20
    for idx, (ptm, pang) in enumerate(zip(ping_times, ping_angles)):
        px = cage_c[0] + inner_r * math.cos(pang)
        pz = cage_c[1] + inner_r * math.sin(pang)
        events.append((float(ptm), 1, float(px), float(pz), float(idx)))
        add_burst(float(ptm), float(px), float(pz), 12, 0.2, 0.65, 0.006, 0.011, 0.22, 0.42, 1)

    # Ram 1, Ram 2, Shatter events!
    # Contact point on right side of cage
    hit_pt = cage_c + np.array([cage_r + R_ORB, -0.02])
    for idx, tr in enumerate((T_RAM1, T_RAM2)):
        events.append((float(tr), 2, float(hit_pt[0]), float(hit_pt[1]), float(idx + 1)))
        add_burst(float(tr), float(cage_c[0] + cage_r), float(cage_c[1]), 48 + 24 * idx, 0.5, 1.8, 0.008, 0.016, 0.35, 0.70, 0)
        add_burst(float(tr), float(cage_c[0] + cage_r), float(cage_c[1]), 22, 0.4, 1.3, 0.007, 0.014, 0.30, 0.55, 2)

    # Shatter event at T_SHATTER: 360 gold ring shards!
    events.append((float(T_SHATTER), 3, float(cage_c[0]), float(cage_c[1]), 0.0))
    ang_s = np.linspace(0, 2 * math.pi, 360) + rng.uniform(-0.02, 0.02, 360)
    sp_s = rng.uniform(0.7, 2.4, 360)
    pt_t.append(np.full(360, T_SHATTER))
    pt_x.append(cage_c[0] + cage_r * np.cos(ang_s))
    pt_z.append(cage_c[1] + cage_r * np.sin(ang_s))
    pt_vx.append(sp_s * np.cos(ang_s))
    pt_vz.append(sp_s * np.sin(ang_s))
    pt_r.append(rng.uniform(0.009, 0.022, 360))
    pt_life.append(rng.uniform(0.65, 1.35, 360))
    pt_c.append(np.zeros(360, np.int16))
    add_burst(T_SHATTER, float(cage_c[0]), float(cage_c[1]), 60, 0.6, 2.1, 0.009, 0.018, 0.5, 0.95, 3)

    # Catch event at T_CATCH!
    catch_pt = np.array([-0.06, -0.66])
    events.append((float(T_CATCH), 4, float(catch_pt[0]), float(catch_pt[1]), 0.0))
    add_burst(T_CATCH, float(catch_pt[0]), float(catch_pt[1]), 75, 0.5, 1.8, 0.008, 0.017, 0.45, 0.85, 2)
    add_burst(T_CATCH, float(catch_pt[0]), float(catch_pt[1]), 55, 0.4, 1.5, 0.008, 0.016, 0.45, 0.85, 1)

    # Heart/halo bloom burst at T_HEART (400 glowing heart-shaped sparks!)
    events.append((float(T_HEART), 6, 0.0, 0.16, 0.0))
    th_h = np.linspace(0, 2 * math.pi, 360)
    hx = 0.036 * (16 * np.sin(th_h) ** 3)
    hz = 0.036 * (13 * np.cos(th_h) - 5 * np.cos(2 * th_h) - 2 * np.cos(3 * th_h) - np.cos(4 * th_h)) + 0.14
    pt_t.append(np.full(360, T_HEART))
    pt_x.append(hx); pt_z.append(hz)
    pt_vx.append(hx * 0.45 + rng.uniform(-0.15, 0.15, 360))
    pt_vz.append((hz - 0.14) * 0.45 + rng.uniform(-0.15, 0.15, 360))
    pt_r.append(rng.uniform(0.010, 0.020, 360))
    pt_life.append(rng.uniform(0.85, 1.45, 360))
    pt_c.append(np.where(np.arange(360) % 3 == 0, 0, np.where(np.arange(360) % 2 == 0, 1, 2)).astype(np.int16))

    # Helix chimes during 11.3..12.4s
    for idx, tc in enumerate(np.linspace(11.35, 12.40, 5)):
        events.append((float(tc), 5, 0.0, 0.0, float(idx)))

    # Key waypoints for smooth physical trajectories
    pA_trap0 = orbit_a(T_TRAP)
    vA_trap0 = orbit_vel(orbit_a, T_TRAP)
    pB_trap0 = orbit_b(T_TRAP)
    vB_trap0 = orbit_vel(orbit_b, T_TRAP)

    pA_0, vA_0 = orbit_a(0.0), orbit_vel(orbit_a, 0.0)
    pB_0, vB_0 = orbit_b(0.0), orbit_vel(orbit_b, 0.0)

    # Frame-by-frame trajectories
    for f in range(TOTAL):
        t = f / FPS
        # Caption phases
        if t < T_TRAP:
            phase_id[f] = 0
        elif t < T_RAM1 - 0.35:
            phase_id[f] = 1
        elif t < T_DROP_START:
            phase_id[f] = 2
        elif t < T_SPIRAL:
            phase_id[f] = 3
        else:
            phase_id[f] = 4

        # Cage state
        if T_TRAP <= t < T_SHATTER:
            u_in = ease((t - T_TRAP) / 0.32)
            cage_scale[f] = u_in + 0.09 * math.sin(u_in * math.pi) * (1 - u_in)
            sh = 0.0
            for tr in (T_RAM1, T_RAM2):
                if t >= tr:
                    sh = max(sh, math.exp(-(t - tr) / 0.16) * math.sin((t - tr) * 70))
            cage_shake[f] = sh
            cage_crack[f] = 0.0 if t < T_RAM1 else (1.0 if t < T_RAM2 else 2.0)

        # --- ORB A (Rose / "you") ---
        if t < T_TRAP:
            pos_a[f] = orbit_a(t)
        elif t < T_TRAP + 0.45:
            u = (t - T_TRAP) / 0.45
            p_first = cage_c + inner_r * np.array([math.cos(ping_angles[0]), math.sin(ping_angles[0])])
            pos_a[f] = hermite(pA_trap0, vA_trap0, p_first, np.array([-0.5, 0.3]), u, 0.45)
        elif t < T_SHATTER:
            # Frantic sharp bounces between ping_times inside the gold cage!
            k = int(np.searchsorted(ping_times, t, side="right")) - 1
            k = max(0, min(k, len(ping_times) - 2))
            t0_, t1_ = ping_times[k], ping_times[k + 1]
            u = np.clip((t - t0_) / max(0.01, t1_ - t0_), 0, 1)
            p0 = cage_c + inner_r * np.array([math.cos(ping_angles[k]), math.sin(ping_angles[k])])
            p1 = cage_c + inner_r * np.array([math.cos(ping_angles[k + 1]), math.sin(ping_angles[k + 1])])
            pos_a[f] = p0 * (1 - u) + p1 * u
        elif t < T_DROP_START:
            # Floats free slightly left-up after cage shatters!
            u = ease((t - T_SHATTER) / (T_DROP_START - T_SHATTER))
            p_free0 = cage_c + inner_r * np.array([math.cos(ping_angles[-1]), math.sin(ping_angles[-1])])
            p_drop0 = np.array([-0.22, 0.42])
            pos_a[f] = p_free0 * (1 - u) + p_drop0 * u
        elif t < T_CATCH:
            # Dramatic accelerating fall toward the floor!
            u = (t - T_DROP_START) / (T_CATCH - T_DROP_START)
            p_drop0 = np.array([-0.22, 0.42])
            x_a = p_drop0[0] + (catch_pt[0] - p_drop0[0]) * u
            z_a = p_drop0[1] - (p_drop0[1] - (catch_pt[1] + 0.08)) * (u ** 1.85)
            pos_a[f] = np.array([x_a, z_a])
        elif t < T_SPIRAL:
            # Cushioned dip then joyful soaring bounce up together!
            u = (t - T_CATCH) / (T_SPIRAL - T_CATCH)
            # Small bounce cushion dip in first 0.25s
            dip = -0.11 * math.sin(min(1.0, u / 0.22) * math.pi)
            p_c = np.array([catch_pt[0], catch_pt[1] + 0.08])
            p_sp = np.array([-0.14, 0.08])
            pos_a[f] = hermite(p_c, np.array([0.05, -0.5]), p_sp, np.array([0.2, 0.9]), u, T_SPIRAL - T_CATCH) + np.array([0.0, dip])
        elif t < T_HEART + 0.45:
            # Radiant double-helix dance upward together!
            u = (t - T_SPIRAL) / (T_HEART + 0.45 - T_SPIRAL)
            ang = 2 * math.pi * 2.5 * u
            rad_h = 0.22 * (1 - 0.35 * ease((u - 0.65) / 0.35))
            cy = 0.08 + 0.24 * math.sin(u * math.pi * 0.85)
            pos_a[f] = np.array([rad_h * math.cos(ang), cy + 0.14 * math.sin(ang)])
        else:
            # Smooth Hermite return to exact frame 0 orbit pose & velocity!
            T_r = DUR - (T_HEART + 0.45)
            u = (t - (T_HEART + 0.45)) / T_r
            ang_e = 2 * math.pi * 2.5
            p_s = np.array([0.22 * 0.65 * math.cos(ang_e), 0.08 + 0.24 * math.sin(math.pi * 0.85) + 0.14 * math.sin(ang_e)])
            pos_a[f] = hermite(p_s, np.array([0.0, 0.5]), pA_0, vA_0, u, T_r)

        # --- ORB B (Sky / "your best friend") ---
        if t < T_TRAP:
            pos_b[f] = orbit_b(t)
        elif t < T_TRAP + 1.25:
            # Notices Rose is trapped, pauses & hovers alertly on the right!
            u = (t - T_TRAP) / 1.25
            p_watch = np.array([0.62, 0.12])
            pos_b[f] = hermite(pB_trap0, vB_trap0, p_watch, np.array([0.0, 0.0]), u, 1.25)
        elif t < T_RAM1:
            # Pulls back like a slingshot, then ROCKETS into Ram 1!
            u = (t - (T_TRAP + 1.25)) / (T_RAM1 - (T_TRAP + 1.25))
            if u < 0.72:
                w = ease(u / 0.72)
                pos_b[f] = np.array([0.62 + 0.24 * w, 0.12 - 0.08 * math.sin(w * math.pi)])
            else:
                w = ((u - 0.72) / 0.28) ** 2.1
                pos_b[f] = np.array([0.86, 0.12]) * (1 - w) + hit_pt * w
        elif t < T_RAM2:
            # Recoils back fast and slams Ram 2!
            u = (t - T_RAM1) / (T_RAM2 - T_RAM1)
            if u < 0.62:
                w = ease_out(u / 0.62)
                pos_b[f] = hit_pt * (1 - w) + np.array([0.88, 0.18]) * w
            else:
                w = ((u - 0.62) / 0.38) ** 2.2
                pos_b[f] = np.array([0.88, 0.18]) * (1 - w) + hit_pt * w
        elif t < T_SHATTER:
            # Big slingshot windup + FULL POWER SHATTER CHARGE!
            u = (t - T_RAM2) / (T_SHATTER - T_RAM2)
            if u < 0.60:
                w = ease_out(u / 0.60)
                pos_b[f] = hit_pt * (1 - w) + np.array([0.90, 0.10]) * w
            else:
                w = ((u - 0.60) / 0.40) ** 2.4
                pos_b[f] = np.array([0.90, 0.10]) * (1 - w) + (cage_c + np.array([0.08, 0.0])) * w
        elif t < T_DROP_START:
            # Celebratory loop right beside Rose!
            u = ease((t - T_SHATTER) / (T_DROP_START - T_SHATTER))
            pos_b[f] = (cage_c + np.array([0.08, 0.0])) * (1 - u) + np.array([0.42, 0.36]) * u
        elif t < T_CATCH:
            # Sees Rose falling -> DIVES like a comet straight underneath to catch Rose!
            u = (t - T_DROP_START) / (T_CATCH - T_DROP_START)
            p_start = np.array([0.42, 0.36])
            p_under = np.array([catch_pt[0], catch_pt[1] - 0.08])
            pos_b[f] = hermite(p_start, np.array([0.4, -0.2]), p_under, np.array([-1.4, -0.3]), u, T_CATCH - T_DROP_START)
        elif t < T_SPIRAL:
            # Absorbs the catch bounce and rockets upward right beside Rose!
            u = (t - T_CATCH) / (T_SPIRAL - T_CATCH)
            dip = -0.11 * math.sin(min(1.0, u / 0.22) * math.pi)
            p_c = np.array([catch_pt[0], catch_pt[1] - 0.08])
            p_sp = np.array([0.14, 0.08])
            pos_b[f] = hermite(p_c, np.array([-0.05, -0.5]), p_sp, np.array([-0.2, 0.9]), u, T_SPIRAL - T_CATCH) + np.array([0.0, dip])
        elif t < T_HEART + 0.45:
            # Opposite phase of the double-helix!
            u = (t - T_SPIRAL) / (T_HEART + 0.45 - T_SPIRAL)
            ang = 2 * math.pi * 2.5 * u + math.pi
            rad_h = 0.22 * (1 - 0.35 * ease((u - 0.65) / 0.35))
            cy = 0.08 + 0.24 * math.sin(u * math.pi * 0.85)
            pos_b[f] = np.array([rad_h * math.cos(ang), cy + 0.14 * math.sin(ang)])
        else:
            T_r = DUR - (T_HEART + 0.45)
            u = (t - (T_HEART + 0.45)) / T_r
            ang_e = 2 * math.pi * 2.5 + math.pi
            p_s = np.array([0.22 * 0.65 * math.cos(ang_e), 0.08 + 0.24 * math.sin(math.pi * 0.85) + 0.14 * math.sin(ang_e)])
            pos_b[f] = hermite(p_s, np.array([0.0, -0.5]), pB_0, vB_0, u, T_r)

    return dict(
        fps=FPS,
        r_arena=np.float32(R_ARENA),
        r_orb=np.float32(R_ORB),
        pos_a=pos_a,
        pos_b=pos_b,
        cage_c=cage_c.astype(np.float32),
        cage_r=np.float32(cage_r),
        cage_scale=cage_scale,
        cage_shake=cage_shake,
        cage_crack=cage_crack,
        phase_id=phase_id,
        t_shatter=np.float32(T_SHATTER),
        t_catch=np.float32(T_CATCH),
        t_heart=np.float32(T_HEART),
        events=np.array(events, np.float32),
        pt_t=np.concatenate(pt_t).astype(np.float32),
        pt_x=np.concatenate(pt_x).astype(np.float32),
        pt_z=np.concatenate(pt_z).astype(np.float32),
        pt_vx=np.concatenate(pt_vx).astype(np.float32),
        pt_vz=np.concatenate(pt_vz).astype(np.float32),
        pt_r=np.concatenate(pt_r).astype(np.float32),
        pt_life=np.concatenate(pt_life).astype(np.float32),
        pt_c=np.concatenate(pt_c).astype(np.int16),
    )


if __name__ == "__main__":
    data = build_sim()
    np.savez_compressed(sys.argv[1], **data)
    la = float(np.linalg.norm(data["pos_a"][0] - data["pos_a"][-1]))
    lb = float(np.linalg.norm(data["pos_b"][0] - data["pos_b"][-1]))
    print(f"bestie sim: {TOTAL} frames ({DUR:.2f}s), events={len(data['events'])}, particles={len(data['pt_t'])}, loop_err=({la:.4f}, {lb:.4f})")
