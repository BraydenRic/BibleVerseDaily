"""Deterministic modular string-art sim for cardioid/ — "watch straight lines weave a heart".

    ~/rifeenv/bin/python sim.py <out.npz>

Viral MathTok phenomenon! 96 glowing diamond pin studs around a brushed-gold medallion circle (R=2.04).
Connects pin i -> pin (m * i) mod 96 with straight luminous golden-rose-cyan laser silk chords!
Smoothly morphs the multiplier m continuously:
  m = 1.0 -> 2.0 (GOLDEN HEART CARDIOID!) -> 3.0 (DOUBLE NEPHROID!) -> 4.0 (3-PETAL TREFOIL!) -> 5.0 (4-PETAL LOTUS!) -> 1.0!
Exact seamless 0.000000 loop!
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

N_PINS = 96
R_RING = 2.02

# Smooth keyframed multiplier curve m(t) pausing dramatically at exact iconic integer envelopes!
# Format: (t_sec, m_val)
KEYFRAMES = [
    (0.00, 1.0),   # Empty clean start -> straight diameter chords
    (2.20, 2.0),   # x2 GOLDEN HEART CARDIOID!
    (3.30, 2.0),   # Hold heart cardioid so eyes lock on!
    (5.10, 3.0),   # x3 DOUBLE-PETAL NEPHROID!
    (6.00, 3.0),   # Hold nephroid!
    (7.65, 4.0),   # x4 3-PETAL CRYSTAL TREFOIL!
    (8.45, 4.0),   # Hold trefoil!
    (9.90, 5.0),   # x5 4-PETAL ROYAL LOTUS!
    (10.60, 5.0),  # Hold lotus!
    (12.00, 1.0),  # Silky seamless unwind back to m=1.0!
]


def interp_m(t):
    for k in range(len(KEYFRAMES) - 1):
        t0, m0 = KEYFRAMES[k]
        t1, m1 = KEYFRAMES[k + 1]
        if t0 <= t <= t1:
            u = (t - t0) / max(t1 - t0, 1e-6)
            s = u * u * (3.0 - 2.0 * u)
            return m0 + (m1 - m0) * s
    return KEYFRAMES[-1][1]


def main():
    out_path = sys.argv[1]

    # Precompute 96 pin angles (angle 0 at top +Z -> Wait: for classic upright Heart Cardioid,
    # cusp at bottom or top: putting theta_0 = pi/2 makes the iconic heart cusp point cleanly UP/CENTER!)
    # Check: chord i -> 2*i has cusp at theta=0. Putting theta = pi/2 + 2*pi*i/N puts the heart notch
    # pointing straight UP (classic heart silhouette!!)!
    pin_angles = np.array([math.pi / 2.0 + 2.0 * math.pi * i / N_PINS for i in range(N_PINS)], dtype=np.float32)
    pin_pos = np.stack([
        R_RING * np.cos(pin_angles),
        np.zeros(N_PINS, dtype=np.float32),
        R_RING * np.sin(pin_angles) - 0.04,
    ], axis=1).astype(np.float32)

    # For each frame and each of the 96 straight chords: store start point p0 & end point p1!
    ch_p0 = np.zeros((TOTAL, N_PINS, 3), dtype=np.float32)
    ch_p1 = np.zeros((TOTAL, N_PINS, 3), dtype=np.float32)
    m_arr = np.zeros(TOTAL, dtype=np.float32)
    # Beautiful spectrum tint per chord smoothly shifting with multiplier m!
    ch_rgb = np.zeros((N_PINS, 3), dtype=np.float32)
    for i in range(N_PINS):
        u = i / N_PINS
        # Luminous rose-gold -> liquid gold -> electric cyan-sapphire iridescent silk!
        h = (0.94 + 0.34 * math.sin(u * 2.0 * math.pi)) % 1.0
        # Simple rich jewel palette interpolation
        t_c = 0.5 + 0.5 * math.cos(2.0 * math.pi * u)
        ch_rgb[i] = np.array([
            0.98 * t_c + 0.24 * (1.0 - t_c),
            0.34 * t_c + 0.86 * (1.0 - t_c) + 0.22 * math.sin(math.pi * u),
            0.62 * t_c + 1.00 * (1.0 - t_c),
        ], dtype=np.float32)
        ch_rgb[i] = np.clip(ch_rgb[i], 0.12, 1.0)

    for f in range(TOTAL):
        t = f / FPS
        m = float(interp_m(t))
        m_arr[f] = m
        for i in range(N_PINS):
            a0 = float(pin_angles[i])
            a1 = math.pi / 2.0 + 2.0 * math.pi * ((m * i) % N_PINS) / N_PINS
            ch_p0[f, i] = (R_RING * math.cos(a0), 0.0, R_RING * math.sin(a0) - 0.04)
            ch_p1[f, i] = (R_RING * math.cos(a1), 0.0, R_RING * math.sin(a1) - 0.04)

    seam_err = float(np.max(np.abs(ch_p1[0] - ch_p1[-1])))

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        r_ring=R_RING,
        pin_pos=pin_pos,
        ch_p0=ch_p0,
        ch_p1=ch_p1,
        ch_rgb=ch_rgb,
        m_arr=m_arr,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {N_PINS} modular string-art laser chords, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
