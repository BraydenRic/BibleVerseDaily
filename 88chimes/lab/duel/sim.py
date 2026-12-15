"""Every rally gets faster · Gold vs Cyan — Accelerating 3D Neon Pong Duel inside a Gold Ring!

    ~/rifeenv/bin/python sim.py <out.npz>

Two curved glowing bumper paddles (GOLD on left, CYAN on right) rally a luminous plasma orb
across a brushed-gold circular arena. Every paddle hit accelerates the orb by +5.5%, climbing
into blistering light-speed saves (rally 1 -> 42!) until GOLD rips a cross-court winner past
CYAN at rally 42, shattering CYAN's paddle into 360 crystal sparks before looping seamlessly!
"""
import math
import sys

import numpy as np

FPS = 60
SUB = 24
DT = 1.0 / (FPS * SUB)

R_RING = 1.00
R_PAD = 0.94
PAD_HALF = 0.27    # paddle angular half-width (rad)
BALL_R = 0.042
WIN_RALLY = 38     # blistering thrilling climax right around ~9.8s!


def wrap_pi(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def run_duel(seed=42):
    rng = np.random.default_rng(seed)
    # Initial orb in center shooting right toward Cyan paddle!
    x0 = np.array([0.0, 0.0], np.float64)
    ang0 = 0.24
    spd0 = 2.75
    v0 = np.array([spd0 * math.cos(ang0), spd0 * math.sin(ang0)], np.float64)

    x = x0.copy()
    v = v0.copy()
    # Left paddle (GOLD) centers around pi (range [pi-0.95, pi+0.95])
    # Right paddle (CYAN) centers around 0 (range [-0.95, +0.95])
    a_gold = math.pi
    a_cyan = 0.0
    rally = 0
    hits = []     # (t, side: 0=gold, 1=cyan, 2=win_miss, rally_cnt, hx, hz)

    pos_h, ag_h, ac_h, ral_h = [], [], [], []
    t_win = -1.0
    max_f = int(14.0 * FPS)

    for fr in range(max_f):
        pos_h.append(x.astype(np.float32).copy())
        ag_h.append(a_gold)
        ac_h.append(a_cyan)
        ral_h.append(rally)
        if t_win > 0:
            break

        for sub in range(SUB):
            t = fr / FPS + sub * DT
            x += v * DT
            rc = math.hypot(x[0], x[1])
            ball_ang = math.atan2(x[1], x[0])

            # Smooth predictive AI tracking for both paddles (on final shot rally == WIN_RALLY-1, Cyan dives
            # just barely too late by 0.34 rad so Gold scores an unmistakable clean winner!)
            tgt_gold = math.pi + np.clip(wrap_pi(ball_ang - math.pi), -0.92, 0.92) if v[0] < 0 else math.pi
            if rally >= WIN_RALLY - 1 and v[0] > 0:
                # Cyan dives slightly short of the corner laser!
                miss_off = -0.44 if ball_ang >= 0 else 0.44
                tgt_cyan = np.clip(ball_ang + miss_off, -0.95, 0.95)
            else:
                tgt_cyan = np.clip(ball_ang, -0.92, 0.92) if v[0] > 0 else 0.0

            track_spd = 7.5 + 0.32 * rally
            a_gold = math.pi + wrap_pi(a_gold - math.pi) + np.clip(wrap_pi(tgt_gold - a_gold), -track_spd * DT, track_spd * DT)
            a_cyan = a_cyan + np.clip(wrap_pi(tgt_cyan - a_cyan), -track_spd * DT, track_spd * DT)

            # Check inner paddle arc collision at R_PAD - BALL_R!
            if rc >= (R_PAD - BALL_R) and rc > 1e-6:
                # Top/bottom neutral gold walls (outside paddle hemispheres) bounce cleanly!
                in_cyan_hemi = abs(wrap_pi(ball_ang - 0.0)) < 1.05
                in_gold_hemi = abs(wrap_pi(ball_ang - math.pi)) < 1.05

                if in_cyan_hemi and v[0] > 0:
                    if abs(wrap_pi(ball_ang - a_cyan)) <= PAD_HALF + 0.04 and rally < WIN_RALLY - 1:
                        # CYAN SAVES! Bounce crisply left toward Gold with +5.2% speed boost!
                        rally += 1
                        spd = min(13.5, spd0 * (1.054 ** rally))
                        aim_a = math.pi + rng.uniform(-0.78, 0.78)
                        x[0] = (R_PAD - BALL_R - 0.005) * math.cos(ball_ang)
                        x[1] = (R_PAD - BALL_R - 0.005) * math.sin(ball_ang)
                        v = np.array([spd * math.cos(aim_a), spd * math.sin(aim_a)], np.float64)
                        hits.append((t, 1, rally, float(x[0]), float(x[1])))
                    elif rc >= R_RING - 0.01:
                        # GOLD SCORES THE WINNING SHOT PAST CYAN!!
                        t_win = t
                        rally = WIN_RALLY
                        hits.append((t, 2, rally, float(x[0]), float(x[1])))
                        break
                elif in_gold_hemi and v[0] < 0:
                    # GOLD SAVES! Aim sharper corner on the winning shot!
                    rally += 1
                    spd = min(13.5, spd0 * (1.054 ** rally))
                    aim_a = (0.68 if rng.uniform() < 0.5 else -0.68) if rally == WIN_RALLY - 1 else rng.uniform(-0.78, 0.78)
                    x[0] = (R_PAD - BALL_R - 0.005) * math.cos(ball_ang)
                    x[1] = (R_PAD - BALL_R - 0.005) * math.sin(ball_ang)
                    v = np.array([spd * math.cos(aim_a), spd * math.sin(aim_a)], np.float64)
                    hits.append((t, 0, rally, float(x[0]), float(x[1])))
                else:
                    # Clean elastic rail bounce off top/bottom rim
                    nx, nz = -x[0] / rc, -x[1] / rc
                    x[0] = -nx * (R_PAD - BALL_R - 0.005)
                    x[1] = -nz * (R_PAD - BALL_R - 0.005)
                    vn = v[0] * nx + v[1] * nz
                    if vn < 0:
                        v[0] -= 2.0 * vn * nx
                        v[1] -= 2.0 * vn * nz

    assert t_win > 0, f"did not reach win rally, got {rally}"

    # Celebration cruise (0.95s) + seamless Hermite return to (x0, v0) & centered paddles (1.35s)
    CELEB_F = int(0.95 * FPS)
    RET_F = int(1.35 * FPS)
    for _ in range(CELEB_F):
        pos_h.append(x.astype(np.float32).copy())
        ag_h.append(a_gold); ac_h.append(a_cyan); ral_h.append(rally)
        for _s in range(SUB):
            v *= 0.985
            x += v * DT
            rc = math.hypot(x[0], x[1])
            if rc > 1.25:
                v *= -0.6

    x_s, v_s = x.copy(), v.copy()
    ag_s, ac_s = a_gold, a_cyan
    T_ret = RET_F / FPS
    for i in range(RET_F):
        u = (i + 1) / RET_F
        h00 = 2 * u**3 - 3 * u**2 + 1
        h10 = u**3 - 2 * u**2 + u
        h01 = -2 * u**3 + 3 * u**2
        h11 = u**3 - u**2
        se = 3 * u**2 - 2 * u**3
        pos_h.append((h00 * x_s + h10 * T_ret * v_s + h01 * x0 + h11 * T_ret * v0).astype(np.float32))
        ag_h.append(ag_s * (1 - se) + math.pi * se)
        ac_h.append(ac_s * (1 - se) + 0.0 * se)
        ral_h.append(rally if u < 0.35 else 0)

    # Generate impact sparks + 360 cyan shatter sparks on winning shot!
    sp_t, sp_x, sp_z, sp_vx, sp_vz, sp_r, sp_life, sp_c = [], [], [], [], [], [], [], []
    for (ht, side, rcnt, hx, hz) in hits:
        cnt = 360 if side == 2 else 18
        sa = rng.uniform(0, 2 * math.pi, cnt)
        spd = rng.uniform(0.45, 2.55, cnt) if side == 2 else rng.uniform(0.35, 1.35, cnt)
        life = rng.uniform(0.85, 1.65, cnt) if side == 2 else rng.uniform(0.25, 0.50, cnt)
        rad = rng.uniform(0.008, 0.020, cnt) if side == 2 else rng.uniform(0.006, 0.013, cnt)
        sp_t.append(np.full(cnt, ht))
        sp_x.append(np.full(cnt, hx)); sp_z.append(np.full(cnt, hz))
        sp_vx.append(spd * np.cos(sa)); sp_vz.append(spd * np.sin(sa))
        sp_r.append(rad); sp_life.append(life)
        # color id: 0=gold, 1=cyan, 2=white-gold flash
        col = np.where(rng.uniform(0, 1, cnt) < 0.55, 1, 0).astype(np.int16) if side == 2 else np.full(cnt, side, np.int16)
        sp_c.append(col)

    return dict(
        fps=FPS, r_ring=np.float32(R_RING), r_pad=np.float32(R_PAD),
        pad_half=np.float32(PAD_HALF), ball_r=np.float32(BALL_R),
        t_win=np.float32(t_win), ret_start=np.int32(len(pos_h) - RET_F),
        pos=np.array(pos_h, np.float32), a_gold=np.array(ag_h, np.float32),
        a_cyan=np.array(ac_h, np.float32), rally=np.array(ral_h, np.int32),
        hits=np.array(hits, np.float32),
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
    data = run_duel(seed=42)
    np.savez_compressed(sys.argv[1], **data)
    fr = len(data["pos"])
    err = float(np.linalg.norm(data["pos"][0] - data["pos"][-1]))
    print(f"duel sim: {fr} frames ({fr/FPS:.2f}s), t_win={float(data['t_win']):.2f}s, "
          f"rallies={int(data['rally'].max())}, loop_err={err:.4f}")
