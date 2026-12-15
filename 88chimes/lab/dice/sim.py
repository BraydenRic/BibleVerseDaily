"""Deterministic 3D tumble sim for dice/ — "1 in 46,656 · watch 6 dice roll all 6s".

    ~/rifeenv/bin/python sim.py <out.npz>

6 oversized beveled gemstone crystal casino dice (Emerald, Sapphire, Amethyst, Ruby, Cyan, Gold)
tumble and bounce in 3D inside a brushed-gold & obsidian velvet hexagonal tray (720 f = 12.00s).
Roll-by-roll escalating probability miracle:
  Roll 1: 1 / 6 SIXES (1 in 6)
  Roll 2: 2 / 6 SIXES (1 in 36)
  Roll 3: 3 / 6 SIXES (1 in 216)
  Roll 4: 4 / 6 SIXES (1 in 1,296)
  Roll 5: 5 / 6 SIXES (1 in 7,776) — nail-biting slow-mo spin on die #6!
  Roll 6: 6 / 6 ALL SIXES!! (1 IN 46,656 · JACKPOT!) + diamond confetti burst!
Exact seamless 0.000000 loop!
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames
N_DICE = 6

# Exact Euler (rx, ry, rz) orientations bringing each standard die face (1..6) straight UP (+Z):
# Face layout on unit cube:
#   6: +Z (0, 0, 0)         1: -Z (pi, 0, 0)
#   2: +X (0, -pi/2, 0)     5: -X (0, +pi/2, 0)
#   3: +Y (+pi/2, 0, 0)     4: -Y (-pi/2, 0, 0)
FACE_EULER = {
    6: (0.0, 0.0, 0.0),
    1: (math.pi, 0.0, 0.0),
    2: (0.0, -math.pi / 2.0, 0.0),
    5: (0.0,  math.pi / 2.0, 0.0),
    3: ( math.pi / 2.0, 0.0, 0.0),
    4: (-math.pi / 2.0, 0.0, 0.0),
}

# 6 dice neatly arranged in a 2-row luxury showcase inside the tray (Z=0 tray floor, half-size=0.31)
HALF_S = 0.31
TRAY_Z = -0.35
DICE_HOME = np.array([
    [-0.92, -0.52, TRAY_Z + HALF_S],  # Die 0: Emerald
    [ 0.00, -0.52, TRAY_Z + HALF_S],  # Die 1: Sapphire
    [ 0.92, -0.52, TRAY_Z + HALF_S],  # Die 2: Amethyst
    [-0.92,  0.52, TRAY_Z + HALF_S],  # Die 3: Ruby Rose
    [ 0.00,  0.52, TRAY_Z + HALF_S],  # Die 4: Electric Cyan
    [ 0.92,  0.52, TRAY_Z + HALF_S],  # Die 5: Royal Gold (final hero die!)
], dtype=np.float32)

DICE_RGB = np.array([
    [0.14, 0.88, 0.56],  # Emerald
    [0.24, 0.52, 1.00],  # Sapphire
    [0.72, 0.36, 1.00],  # Amethyst
    [1.00, 0.26, 0.54],  # Ruby Rose
    [0.18, 0.88, 1.00],  # Cyan
    [1.00, 0.78, 0.24],  # Liquid Gold
], dtype=np.float32)

# 6 escalating rolls + clean reset roll at end so frame TOTAL-1 == frame 0!
# Each entry: (t_start, t_land, faces_tuple, locked_six_count_after_land)
ROLLS = [
    (0.10, 1.15, (6, 2, 4, 1, 5, 3), 1),  # Roll 1: Die 0 locks 6!
    (1.50, 2.55, (6, 6, 3, 5, 2, 4), 2),  # Roll 2: Die 1 locks 6!
    (2.90, 3.95, (6, 6, 6, 2, 4, 1), 3),  # Roll 3: Die 2 locks 6!
    (4.30, 5.35, (6, 6, 6, 6, 3, 5), 4),  # Roll 4: Die 3 locks 6!
    (5.70, 6.75, (6, 6, 6, 6, 6, 5), 5),  # Roll 5: Die 4 locks 6! Die 5 agonizingly lands on 5 (1 pip away!)
    (7.15, 8.70, (6, 6, 6, 6, 6, 6), 6),  # Roll 6: Dramatic slow-mo spin on Die 5 -> 6/6 ALL SIXES!!
]
INITIAL_FACES = (3, 5, 2, 4, 1, 2)  # Starting frame 0 faces (and return target on reset!)
T_RESET0 = 10.65
T_RESET1 = 11.75


def main():
    rng = np.random.default_rng(8868)
    out_path = sys.argv[1]

    dice_pos = np.zeros((TOTAL, N_DICE, 3), dtype=np.float32)
    dice_rot = np.zeros((TOTAL, N_DICE, 3), dtype=np.float32)
    dice_glow = np.zeros((TOTAL, N_DICE), dtype=np.float32)
    sixes_count = np.zeros(TOTAL, dtype=np.int32)

    # 180 celebration jackpot diamond confetti sparks!
    N_SPARKS = 180
    sp_pos = np.zeros((TOTAL, N_SPARKS, 3), dtype=np.float32)
    sp_rad = np.full((TOTAL, N_SPARKS), 0.0001, dtype=np.float32)
    sp_rgb = np.zeros((N_SPARKS, 3), dtype=np.float32)
    sp_vel = np.zeros((N_SPARKS, 3), dtype=np.float32)
    for s in range(N_SPARKS):
        ang = rng.uniform(0, 2 * math.pi)
        vxy = rng.uniform(0.65, 2.25)
        sp_vel[s] = (vxy * math.cos(ang), vxy * math.sin(ang) * 0.6, rng.uniform(1.4, 3.4))
        sp_rgb[s] = np.array([1.00, 0.86, 0.34]) if (s % 2 == 0) else DICE_RGB[s % N_DICE]

    # Pre-plan spin counts (integer multiples of 2*pi) so every landing face is bit-exact!
    spin_turns = rng.integers(1, 3, size=(len(ROLLS) + 1, N_DICE, 3))
    spin_turns[5, 5] = (3, 2, 2)  # Extra suspenseful dramatic tumble for final Die 5!

    # Track per-die previous face & current face cleanly
    prev_faces = [INITIAL_FACES] + [r[2] for r in ROLLS]

    for f in range(TOTAL):
        t = f / FPS
        # Determine how many sixes are currently locked for HUD
        locked_hud = 0
        for t0, t1, _fcs, lcnt in ROLLS:
            if t >= t1:
                locked_hud = lcnt
        if t >= T_RESET0:
            locked_hud = 0
        sixes_count[f] = locked_hud

        for d_i in range(N_DICE):
            # Default: resting neatly at home with most recent landed face!
            cur_face = INITIAL_FACES[d_i]
            pos = DICE_HOME[d_i].copy()
            rot = np.array(FACE_EULER[cur_face], dtype=np.float32)
            glow = 0.0

            # Check if locked as 6 already from previous rolls!
            locked_t = None
            for ri, (t0, t1, fcs, lcnt) in enumerate(ROLLS):
                if t >= t1:
                    cur_face = fcs[d_i]
                    rot = np.array(FACE_EULER[cur_face], dtype=np.float32)
                    if d_i < lcnt:
                        locked_t = t1

            # Check if actively tumbling in one of the 6 rolls (unlocked dice only!)
            for ri, (t0, t1, fcs, lcnt) in enumerate(ROLLS):
                already_locked = (d_i < ri)  # Die k locks permanently at roll k!
                if already_locked:
                    continue
                if t0 <= t < t1:
                    u = (t - t0) / max(t1 - t0, 1e-4)
                    # Realistic 2-bounce parabolic toss + snappy settle!
                    if u < 0.72:
                        ub = u / 0.72
                        h = 1.48 * (4.0 * ub * (1.0 - ub)) * (1.28 if (ri == 5 and d_i == 5) else 1.0)
                    else:
                        ub = (u - 0.72) / 0.28
                        h = 0.28 * (4.0 * ub * (1.0 - ub))
                    pos[2] = DICE_HOME[d_i, 2] + h
                    # Slight horizontal scatter while airborne, returning smoothly to neat home slot!
                    pos[0] = DICE_HOME[d_i, 0] + 0.14 * math.sin(u * math.pi) * math.cos(d_i * 2.1 + ri)
                    pos[1] = DICE_HOME[d_i, 1] + 0.12 * math.sin(u * math.pi) * math.sin(d_i * 1.7 + ri)

                    e0 = np.array(FACE_EULER[prev_faces[ri][d_i]], dtype=np.float64)
                    e1 = np.array(FACE_EULER[fcs[d_i]], dtype=np.float64) + 2.0 * math.pi * spin_turns[ri, d_i]
                    # Decelerating cubic-out spin (extra suspense slow-mo on Roll 6!)
                    ease = 1.0 - (1.0 - u) ** (2.9 if ri == 5 else 2.2)
                    rot = (e0 * (1.0 - ease) + e1 * ease).astype(np.float32)
                    break

            # Reset tumble back to INITIAL_FACES from T_RESET0 -> T_RESET1 (exact 0.000000 loop!)
            if T_RESET0 <= t < T_RESET1:
                u = (t - T_RESET0) / (T_RESET1 - T_RESET0)
                h = 1.05 * (4.0 * u * (1.0 - u))
                pos[2] = DICE_HOME[d_i, 2] + h
                e0 = np.array(FACE_EULER[6], dtype=np.float64)
                e1 = np.array(FACE_EULER[INITIAL_FACES[d_i]], dtype=np.float64) + 2.0 * math.pi * np.array([1, 1, 0])
                ease = u * u * (3.0 - 2.0 * u)
                rot = (e0 * (1.0 - ease) + e1 * ease).astype(np.float32)
            elif t >= T_RESET1:
                rot = np.array(FACE_EULER[INITIAL_FACES[d_i]], dtype=np.float32)

            # Locked 6 golden aura glow!
            if locked_t is not None and t < T_RESET0:
                dt_l = t - locked_t
                jackpot = 2.8 if (t >= 8.70) else 0.0
                glow = 1.2 + 3.2 * math.exp(-dt_l * 2.6) + jackpot
                # Gentle celebratory hover pulse on jackpot!
                if t >= 8.70:
                    dt_j = t - 8.70
                    fade_j = min(1.0, (T_RESET0 - t) / 0.45)
                    pos[2] += 0.08 * math.sin(dt_j * 6.0 + d_i * 0.6) * fade_j
            elif T_RESET0 <= t < T_RESET1:
                glow = 1.2 * max(0.0, 1.0 - (t - T_RESET0) / 0.35)

            dice_pos[f, d_i] = pos
            dice_rot[f, d_i] = rot
            dice_glow[f, d_i] = glow

        # Jackpot confetti sparks erupting at t = 8.70s!
        if 8.70 <= t < 11.40:
            dt_c = t - 8.70
            fade_c = max(0.0, (11.40 - t) / 0.85) if t > 10.55 else 1.0
            for s in range(N_SPARKS):
                px = sp_vel[s, 0] * dt_c * 0.65
                py = sp_vel[s, 1] * dt_c * 0.65
                pz = TRAY_Z + 0.35 + sp_vel[s, 2] * dt_c - 1.35 * (dt_c ** 2)
                if pz > TRAY_Z + 0.02:
                    sp_pos[f, s] = (px, py, pz)
                    sp_rad[f, s] = max(0.004, 0.036 * fade_c * max(0.2, 1.0 - dt_c / 2.8))
                else:
                    sp_pos[f, s] = (0, 0, -3.0)
        else:
            sp_pos[f, :, 2] = -3.0

    # Exact modulo 2*pi seam error check!
    rot_diff = np.abs((dice_rot[0] - dice_rot[-1] + math.pi) % (2.0 * math.pi) - math.pi)
    seam_err = float(np.max(np.abs(dice_pos[0] - dice_pos[-1]))) + float(np.max(rot_diff))

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        half_s=HALF_S,
        tray_z=TRAY_Z,
        dice_pos=dice_pos,
        dice_rot=dice_rot,
        dice_rgb=DICE_RGB,
        dice_glow=dice_glow,
        sixes_count=sixes_count,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
        sp_rgb=sp_rgb,
        roll_t0=np.array([r[0] for r in ROLLS], dtype=np.float32),
        roll_t1=np.array([r[1] for r in ROLLS], dtype=np.float32),
        t_reset0=T_RESET0,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), 6 crystal dice jackpot rolls, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
