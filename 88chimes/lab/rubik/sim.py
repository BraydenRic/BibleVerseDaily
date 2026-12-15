"""Deterministic 3D 3x3x3 Crystal Rubik's Cube exact group-rotation simulation for rubik/ ("watch this crystal cube solve itself").

    ~/rifeenv/bin/python sim.py ~/88lab/rubik/sim.npz

27 beveled dark-gold & glowing gemstone-tile crystal cubies (720 f = 12.00 s @ 60 fps):
- Opens ALREADY SCRAMBLED by 8 exact 90° orthogonal moves (instant Zeigarnik hook on frame 0!)
- Executes the exact 8 inverse moves (8 -> 1 MOVES LEFT -> SOLVED!) with crisp mechanical easing
- At T_SOLVED = 8.15 s: locks all 6 solid gemstone faces, expands into a brief luxury exploded-view halo
  with 220 golden sparks, then snaps back and smoothly re-applies the 8 scramble moves (exact 0.000000 loop!).
"""
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames
N_CUBIES = 27

T_SOLVED = 8.15
T_SCRAM0 = 10.05
T_SCRAM1 = 11.82

# 8-move scramble sequence: (axis_idx 0=X,1=Y,2=Z, layer_val -1 or +1, sign_90 +1 or -1)
# Solving applies the exact reverse sequence with negated sign!
SCRAMBLE = [
    (0, +1, +1),  # R
    (2, +1, +1),  # U
    (1, -1, -1),  # F'
    (0, -1, +1),  # L
    (2, -1, +1),  # D
    (0, +1, -1),  # R'
    (1, +1, +1),  # B
    (2, +1, -1),  # U'
]
SOLVE_MOVES = [(ax, lay, -sgn) for ax, lay, sgn in reversed(SCRAMBLE)]


def rot_mat(axis, ang):
    c, s = math.cos(ang), math.sin(ang)
    if axis == 0:
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], dtype=np.float64)
    elif axis == 1:
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], dtype=np.float64)
    else:
        return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=np.float64)


def mat_to_euler_xyz(R):
    """Exact rotation matrix -> XYZ Euler angles (compatible with Blender default XYZ Euler)."""
    sy = max(-1.0, min(1.0, float(-R[2, 0])))
    if abs(sy) < 0.99999:
        y = math.asin(sy)
        x = math.atan2(float(R[2, 1]), float(R[2, 2]))
        z = math.atan2(float(R[1, 0]), float(R[0, 0]))
    else:
        y = math.copysign(math.pi / 2.0, sy)
        x = math.atan2(float(-R[1, 2]), float(R[1, 1]))
        z = 0.0
    return (x, y, z)


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1974)  # Year Erno Rubik invented the cube!

    # Home integer grid coordinates (-1, 0, +1)^3 for all 27 cubies
    home_ijk = np.array([(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)], dtype=np.int32)

    # Apply the 8 scramble moves cleanly to get exact frame-0 state!
    cur_pos = home_ijk.astype(np.float64).copy()
    cur_rot = np.array([np.eye(3, dtype=np.float64) for _ in range(N_CUBIES)])

    def apply_discrete_move(p_arr, r_arr, ax, lay, sgn):
        M = rot_mat(ax, sgn * math.pi * 0.5)
        for ci in range(N_CUBIES):
            if int(round(p_arr[ci, ax])) == lay:
                p_arr[ci] = np.round(M @ p_arr[ci])
                r_arr[ci] = np.round(M @ r_arr[ci])

    for ax, lay, sgn in SCRAMBLE:
        apply_discrete_move(cur_pos, cur_rot, ax, lay, sgn)

    # Precompute exact discrete checkpoints before each solve move (0..8) and before each re-scramble move (0..8)!
    solve_states = [(cur_pos.copy(), cur_rot.copy())]
    sp, sr = cur_pos.copy(), cur_rot.copy()
    for ax, lay, sgn in SOLVE_MOVES:
        apply_discrete_move(sp, sr, ax, lay, sgn)
        solve_states.append((sp.copy(), sr.copy()))
    # Verify exact identity solved state!
    assert np.max(np.abs(solve_states[-1][0] - home_ijk)) < 1e-6

    scram_states = [(solve_states[-1][0].copy(), solve_states[-1][1].copy())]
    cp, cr = solve_states[-1][0].copy(), solve_states[-1][1].copy()
    for ax, lay, sgn in SCRAMBLE:
        apply_discrete_move(cp, cr, ax, lay, sgn)
        scram_states.append((cp.copy(), cr.copy()))
    # Verify exact return to frame-0 scrambled state!
    assert np.max(np.abs(scram_states[-1][0] - solve_states[0][0])) < 1e-6

    # Solving move schedule: 8 crisp accelerating turns from t = 0.45 s -> T_SOLVED = 8.15 s!
    # Durations shrink smoothly from 0.94s -> 0.56s (total = 6.08s turning + crisp 0.20s mechanical pauses!)
    move_durs = np.array([0.82, 0.78, 0.74, 0.70, 0.66, 0.62, 0.58, 0.56], dtype=np.float64)
    move_gaps = np.array([0.22, 0.20, 0.19, 0.18, 0.17, 0.16, 0.15, 0.00], dtype=np.float64)
    t_mv_start = np.zeros(8, dtype=np.float32)
    t_mv_end = np.zeros(8, dtype=np.float32)
    t_cur = 0.42
    for m in range(8):
        t_mv_start[m] = t_cur
        t_mv_end[m] = t_cur + move_durs[m]
        t_cur = t_mv_end[m] + move_gaps[m]
    # Scale cleanly so final move locks EXACTLY at T_SOLVED = 8.15 s!
    scale_t = (T_SOLVED - 0.42) / (float(t_mv_end[-1]) - 0.42)
    t_mv_start = 0.42 + (t_mv_start - 0.42) * scale_t
    t_mv_end = 0.42 + (t_mv_end - 0.42) * scale_t

    # Fast re-scramble schedule (8 quick 0.22s turns from T_SCRAM0 = 10.05 -> T_SCRAM1 = 11.81 s!)
    t_sc_start = np.linspace(T_SCRAM0, T_SCRAM1 - 0.22, 8, dtype=np.float32)
    t_sc_end = t_sc_start + 0.215

    SPACING = 0.64  # Center-to-center distance between cubies -> full 3x3x3 cube spans ~1.92 units!

    cubie_pos = np.zeros((TOTAL_F, N_CUBIES, 3), dtype=np.float32)
    cubie_eul = np.zeros((TOTAL_F, N_CUBIES, 3), dtype=np.float32)
    moves_left = np.zeros(TOTAL_F, dtype=np.int32)
    solved_glow = np.zeros(TOTAL_F, dtype=np.float32)
    cube_yaw = np.zeros(TOTAL_F, dtype=np.float32)

    for f in range(TOTAL_F):
        t = f / FPS
        # Continuous 360° majestic gallery rotation around Z across 720 frames -> exact 0.00000 seam!
        cube_yaw[f] = float(2.0 * math.pi * (f / TOTAL_F) + 0.68)

        explode = 0.0
        if t < T_SOLVED:
            # Find active solve move or pause state
            p_base, r_base = solve_states[0]
            act_mv = -1
            done_cnt = 0
            for m in range(8):
                if t >= float(t_mv_end[m]):
                    done_cnt = m + 1
                    p_base, r_base = solve_states[m + 1]
                elif t >= float(t_mv_start[m]):
                    act_mv = m
                    p_base, r_base = solve_states[m]
                    break
            moves_left[f] = 8 - done_cnt

            if act_mv >= 0:
                ax, lay, sgn = SOLVE_MOVES[act_mv]
                u = (t - float(t_mv_start[act_mv])) / max(1e-5, float(t_mv_end[act_mv] - t_mv_start[act_mv]))
                # Crisp mechanical detent curve with subtle snap settle!
                s = smoothstep(u) + 0.035 * math.sin(math.pi * u)
                M = rot_mat(ax, sgn * (math.pi * 0.5) * s)
                for ci in range(N_CUBIES):
                    if int(round(p_base[ci, ax])) == lay:
                        p_c = M @ p_base[ci]
                        r_c = M @ r_base[ci]
                    else:
                        p_c = p_base[ci]
                        r_c = r_base[ci]
                    cubie_pos[f, ci] = (p_c * SPACING).astype(np.float32)
                    cubie_eul[f, ci] = mat_to_euler_xyz(r_c)
            else:
                for ci in range(N_CUBIES):
                    cubie_pos[f, ci] = (p_base[ci] * SPACING).astype(np.float32)
                    cubie_eul[f, ci] = mat_to_euler_xyz(r_base[ci])
        elif t < T_SCRAM0:
            # SOLVED CELEBRATION: Luxury CAD exploded-view radial breath & golden gleam!
            moves_left[f] = 0
            dt_s = t - T_SOLVED
            u_e = dt_s / (T_SCRAM0 - T_SOLVED)
            explode = 0.24 * math.sin(math.pi * u_e)
            solved_glow[f] = float(1.0 + 1.4 * math.exp(-dt_s / 0.40))
            p_base, r_base = solve_states[8]
            for ci in range(N_CUBIES):
                cubie_pos[f, ci] = (p_base[ci] * SPACING * (1.0 + explode)).astype(np.float32)
                cubie_eul[f, ci] = mat_to_euler_xyz(r_base[ci])
        else:
            # Rapid silky re-scramble back to exact frame-0 state!
            p_base, r_base = scram_states[0]
            act_sc = -1
            done_sc = 0
            for m in range(8):
                if t >= float(t_sc_end[m]):
                    done_sc = m + 1
                    p_base, r_base = scram_states[m + 1]
                elif t >= float(t_sc_start[m]):
                    act_sc = m
                    p_base, r_base = scram_states[m]
                    break
            moves_left[f] = done_sc

            if act_sc >= 0:
                ax, lay, sgn = SCRAMBLE[act_sc]
                u = (t - float(t_sc_start[act_sc])) / max(1e-5, float(t_sc_end[act_sc] - t_sc_start[act_sc]))
                s = smoothstep(u)
                M = rot_mat(ax, sgn * (math.pi * 0.5) * s)
                for ci in range(N_CUBIES):
                    if int(round(p_base[ci, ax])) == lay:
                        p_c = M @ p_base[ci]
                        r_c = M @ r_base[ci]
                    else:
                        p_c = p_base[ci]
                        r_c = r_base[ci]
                    cubie_pos[f, ci] = (p_c * SPACING).astype(np.float32)
                    cubie_eul[f, ci] = mat_to_euler_xyz(r_c)
            else:
                for ci in range(N_CUBIES):
                    cubie_pos[f, ci] = (p_base[ci] * SPACING).astype(np.float32)
                    cubie_eul[f, ci] = mat_to_euler_xyz(r_base[ci])

    # 220 Celebration Golden Sparks bursting around the solved crystal cube at T_SOLVED!
    N_SP = 220
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        el = rng.uniform(-0.85, 0.85)
        spd = rng.uniform(1.3, 3.6)
        delay = rng.uniform(0.0, 0.14)
        life = rng.uniform(0.75, 1.35)
        rb = rng.uniform(0.015, 0.032)
        for f in range(TOTAL_F):
            dt = f / FPS - (T_SOLVED + delay)
            if 0.0 <= dt < life:
                u = dt / life
                rr = 0.85 + spd * dt * (1.0 - 0.30 * u)
                sp_pos[f, k] = (rr * math.cos(el) * math.cos(ang), rr * math.cos(el) * math.sin(ang), rr * math.sin(el))
                sp_rad[f, k] = rb * (1.0 - u * u)

    seam_err = float(np.max(np.linalg.norm(cubie_pos[0] - cubie_pos[-1], axis=-1)))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        t_solved=np.float32(T_SOLVED),
        t_scram0=np.float32(T_SCRAM0),
        home_ijk=home_ijk,
        cubie_pos=cubie_pos,
        cubie_eul=cubie_eul,
        cube_yaw=cube_yaw,
        moves_left=moves_left,
        solved_glow=solved_glow,
        t_mv_start=t_mv_start,
        t_mv_end=t_mv_end,
        t_sc_start=t_sc_start,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), 27 crystal cubies (8-move solve), seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
