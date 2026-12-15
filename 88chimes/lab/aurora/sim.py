"""Deterministic wave-curtain sim for aurora/ — "watch 12 ribbons weave the northern lights".

    ~/rifeenv/bin/python sim.py <out.npz>

12 undulating vertical iridescent Aurora Borealis crystal-light ribbons (36 columns x 24 height layers
per wave via 1,440 luminous vertical light crystals!) blooming smoothly from 1 emerald spark
-> 3 ribbons -> 6 ribbons -> 12 RIBBONS FULL NORTHERN LIGHTS OVER ARCTIC MIRROR LAKE!
Exact seamless 0.000000 loop!
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

N_RIBBONS = 12
COLS_PER_RIBBON = 24
ROWS_PER_COL = 5  # vertical filament gradient (bright emerald base -> cyan mid -> violet-rose tips!)
N_PTS = N_RIBBONS * COLS_PER_RIBBON * ROWS_PER_COL  # 1,440 luminous aurora crystal light beads!

LAKE_Z = -1.78

# Ribbon emergence times (escalating 1 -> 2 -> 3 -> ... -> 12!)
RIBBON_T0 = np.array([
    0.15, 1.05, 1.85, 2.55,
    3.20, 3.80, 4.35, 4.90,
    5.45, 5.95, 6.45, 6.95,
], dtype=np.float32)

T_PEAK0 = 7.45
T_FADE0 = 10.45


def main():
    out_path = sys.argv[1]

    pos = np.zeros((TOTAL, N_PTS, 3), dtype=np.float32)
    rad = np.full((TOTAL, N_PTS), 0.0001, dtype=np.float32)
    emit = np.zeros((TOTAL, N_PTS), dtype=np.float32)
    pt_rgb = np.zeros((N_PTS, 3), dtype=np.float32)
    ribbons_active = np.zeros(TOTAL, dtype=np.int32)

    # Precompute aurora ribbon palette: glowing Arctic emerald base -> glacial cyan -> royal violet -> magenta-gold tips!
    ROW_COLS = np.array([
        [0.14, 1.00, 0.56],  # Row 0: blazing Arctic emerald base curtain
        [0.16, 0.94, 0.78],  # Row 1: bright glacial aqua
        [0.24, 0.74, 1.00],  # Row 2: celestial northern cyan-sapphire
        [0.62, 0.40, 1.00],  # Row 3: royal aurora violet
        [0.98, 0.36, 0.78],  # Row 4: high-altitude solar magenta-rose tip!
    ], dtype=np.float32)

    # Unique sweeping S-curve path parameters for each of the 12 ribbons!
    r_y_base = np.linspace(-0.45, 1.35, N_RIBBONS)
    r_z_base = np.array([-0.52, -0.34, -0.18, -0.44, -0.22, -0.05, -0.38, -0.12, 0.06, -0.28, -0.02, 0.14])
    r_phase = np.linspace(0.0, 2.0 * math.pi, N_RIBBONS, endpoint=False) * 1.7
    r_amp_x = np.linspace(1.42, 1.88, N_RIBBONS)
    r_freq = np.array([1.2, 1.5, 1.8, 1.3, 1.6, 2.0, 1.4, 1.7, 2.1, 1.5, 1.9, 2.2])

    for r in range(N_RIBBONS):
        # Give ribbons subtle gold/emerald tint variation
        tint = np.array([1.0, 1.0, 1.0], dtype=np.float32) if (r % 4 != 3) else np.array([1.0, 0.95, 0.72], dtype=np.float32)
        for c in range(COLS_PER_RIBBON):
            for h in range(ROWS_PER_COL):
                idx = (r * COLS_PER_RIBBON + c) * ROWS_PER_COL + h
                pt_rgb[idx] = np.clip(ROW_COLS[h] * tint, 0.0, 1.0)

    u_cols = np.linspace(-1.0, 1.0, COLS_PER_RIBBON)

    for f in range(TOTAL):
        t = f / FPS
        frac = f / TOTAL
        # Exact 2*pi periodic aurora wind undulation so frame TOTAL-1 wraps smoothly to frame 0!
        w_phase = 2.0 * math.pi * frac * 2.0

        # Smooth fade-out back to calm midnight sky from T_FADE0 -> 11.78s!
        end_fade = 1.0 if t <= T_FADE0 else max(0.0, (11.78 - t) / (11.78 - T_FADE0))
        cnt = int(np.sum(RIBBON_T0 <= t)) if t <= T_FADE0 else int(round(N_RIBBONS * end_fade))
        ribbons_active[f] = max(0, min(N_RIBBONS, cnt))

        for r in range(N_RIBBONS):
            t0 = float(RIBBON_T0[r])
            if t < t0 or end_fade <= 0.001:
                # Park hidden points beneath dark mirror fjord
                i0 = r * COLS_PER_RIBBON * ROWS_PER_COL
                i1 = i0 + COLS_PER_RIBBON * ROWS_PER_COL
                pos[f, i0:i1, 2] = LAKE_Z - 0.65
                continue

            appear = min(1.0, (t - t0) / 0.65)
            # Smoothstep bloom!
            env_r = (appear * appear * (3.0 - 2.0 * appear)) * end_fade
            yb = float(r_y_base[r])
            zb = float(r_z_base[r])
            ph = float(r_phase[r])
            ax = float(r_amp_x[r])
            fq = float(r_freq[r])

            for c in range(COLS_PER_RIBBON):
                uc = float(u_cols[c])
                # Curtain sweeps across X with graceful organic undulating folds in Y and Z!
                fold = math.sin(uc * fq * math.pi + w_phase + ph)
                fold2 = math.cos(uc * 2.3 + w_phase * 1.0 - ph * 0.7)
                px = uc * ax + 0.16 * fold2
                py = yb + 0.34 * fold
                # Arch center higher, taper softly at left/right edges!
                edge_taper = math.cos(uc * 0.48 * math.pi) ** 0.65
                z_curtain_base = zb + 0.24 * math.sin(uc * 1.9 + w_phase + ph) - 0.28 * (uc ** 2)
                curtain_h = (0.85 + 0.35 * abs(fold)) * edge_taper * env_r

                for h in range(ROWS_PER_COL):
                    uh = h / (ROWS_PER_COL - 1)
                    idx = (r * COLS_PER_RIBBON + c) * ROWS_PER_COL + h
                    pz = z_curtain_base + uh * curtain_h
                    # Subtle shimmering vertical ray wave!
                    shimmer = 0.72 + 0.28 * math.sin(w_phase * 2.0 + c * 0.75 + r * 1.3 - h * 0.5)
                    pos[f, idx] = (px, py, pz)
                    # Brighter, tighter glowing base -> soft ethereal upper mist tips!
                    rad[f, idx] = max(0.004, (0.044 - 0.008 * uh) * (0.45 + 0.55 * edge_taper) * (0.35 + 0.65 * env_r))
                    peak_boost = 1.45 if (T_PEAK0 <= t <= T_FADE0) else 1.0
                    emit[f, idx] = (4.2 - 1.3 * uh) * shimmer * edge_taper * env_r * peak_boost

    seam_err = float(np.max(np.abs(pos[0] - pos[-1]))) + float(np.max(np.abs(rad[0] - rad[-1])))

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        pos=pos,
        rad=rad,
        emit=emit,
        pt_rgb=pt_rgb,
        ribbons_active=ribbons_active,
        ribbon_t0=RIBBON_T0,
        t_peak0=T_PEAK0,
        t_fade0=T_FADE0,
        lake_z=LAKE_Z,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {N_RIBBONS} aurora ribbons ({N_PTS} pts), seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
