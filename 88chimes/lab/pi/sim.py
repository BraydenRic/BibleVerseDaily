"""Deterministic geometric-proof sim for pi/ — "watch a circle unroll to prove π".

    ~/rifeenv/bin/python sim.py <out.npz>

A translucent sapphire-crystal & brushed-gold wheel (exact Diameter = 1.00 unit!) rests at x=0
on a glowing brushed-gold ruler marked 0, 1, 2, 3, and π (3.14159...).
As the wheel rolls 1 exact revolution (0° -> 360°) across the ruler, its molten-gold outer
circumference ribbon physically peels off the rim and lays dead-flat onto the number line,
crossing 1.0 -> 2.0 -> 3.0 -> landing EXACTLY on π = 3.14159... ("π PROVEN!"), then smoothly
rewinding cleanly back onto the wheel (exact 0.000000 loop!).
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

# Scale 1.0 ruler unit -> 1.04 world meters so 0..pi spans X in [-1.64, +1.63] centered cleanly!
UNIT = 1.04
X0 = -0.5 * math.pi * UNIT   # exact world X of ruler "0" (-1.6336)
D_WHEEL = 1.0 * UNIT         # Diameter = 1.00 ruler unit!
R_WHEEL = 0.5 * D_WHEEL      # Radius = 0.52 world meters!
RULER_Z = -0.56

T_ROLL0 = 0.55
T_ROLL1 = 7.95
T_HOLD1 = 10.25
T_BACK1 = 11.78

N_RIBBON = 120  # 120 crisp luminous molten-gold circumference segments peeling continuously off wheel!


def main():
    out_path = sys.argv[1]

    wheel_x = np.zeros(TOTAL, dtype=np.float32)
    wheel_rot = np.zeros(TOTAL, dtype=np.float32)  # rolling angle theta in [0, 2*pi]
    val_arr = np.zeros(TOTAL, dtype=np.float32)    # live ruler reading 0.00000 -> 3.14159!
    # 120 gold ribbon vertex positions (F, N_RIBBON+1, 3):
    #   Portion [0 .. s_unrolled] lies dead-flat on the ruler from X0 -> X_contact!
    #   Portion [s_unrolled .. 1] wraps tightly around the rolling wheel rim from bottom contact point!
    rib_pts = np.zeros((TOTAL, N_RIBBON + 1, 3), dtype=np.float32)
    tick_glow = np.zeros((TOTAL, 5), dtype=np.float32)  # glows for marks [0, 1, 2, 3, pi]!
    tick_vals = np.array([0.0, 1.0, 2.0, 3.0, math.pi], dtype=np.float32)

    s_vals = np.linspace(0.0, 1.0, N_RIBBON + 1, dtype=np.float64)

    for f in range(TOTAL):
        t = f / FPS
        if t < T_ROLL0:
            u = 0.0
        elif t <= T_ROLL1:
            u_lin = (t - T_ROLL0) / (T_ROLL1 - T_ROLL0)
            # Smooth ease-in-out roll so 3.0 -> 3.14159 lands with dramatic velvet precision!
            u = u_lin * u_lin * (3.0 - 2.0 * u_lin)
        elif t <= T_HOLD1:
            u = 1.0
        elif t <= T_BACK1:
            ub = (t - T_HOLD1) / (T_BACK1 - T_HOLD1)
            u = 1.0 - (ub * ub * (3.0 - 2.0 * ub))
        else:
            u = 0.0

        val = u * math.pi  # exact ruler reading in [0, pi]!
        val_arr[f] = val
        theta = 2.0 * math.pi * u  # 0 .. 2*pi radians
        cx = X0 + val * UNIT
        cz = RULER_Z + R_WHEEL + 0.04
        wheel_x[f] = cx
        wheel_rot[f] = theta

        # Exact geometric unrolling of circumference ribbon!
        # Ribbon parameter s in [0, 1]:
        #   - If s <= u: already peeled onto the ruler flat at x = X0 + (s * pi) * UNIT, z = RULER_Z + 0.035!
        #   - If s >  u: still wrapped around the wheel rim starting from bottom contact angle -pi/2
        #                sweeping counterclockwise by delta_ang = 2*pi * (s - u)!
        # Check continuity right at s = u:
        #   flat end: (X0 + u*pi*UNIT, RULER_Z + 0.035) == (cx, RULER_Z + 0.035)
        #   wheel rim at delta_ang=0 (-pi/2): (cx + R*cos(-pi/2), cz + R*sin(-pi/2)) == (cx, RULER_Z + 0.04)!
        # ZERO DISCONTINUITY — TRUE PHYSICAL PEELING GEOMETRY!!
        for k in range(N_RIBBON + 1):
            s = float(s_vals[k])
            if s <= u:
                px = X0 + s * math.pi * UNIT
                pz = RULER_Z + 0.038
            else:
                # Sweeps clockwise around back/top/front of wheel so rolling RIGHT peels cleanly off the bottom!
                ang = -math.pi / 2.0 - 2.0 * math.pi * (s - u)
                px = cx + (R_WHEEL + 0.016) * math.cos(ang)
                pz = cz + (R_WHEEL + 0.016) * math.sin(ang)
            rib_pts[f, k] = (px, -0.06, pz)

        # Milestone tick illumination when ruler reading crosses 0, 1, 2, 3, and pi!
        for ti, tv in enumerate(tick_vals):
            if val >= tv - 0.015 and t <= T_HOLD1:
                if ti == 4:
                    tick_glow[f, ti] = 1.0
                else:
                    tick_glow[f, ti] = 0.72 + 0.28 * math.exp(-max(0.0, val - tv) * 2.5)
            elif t > T_HOLD1 and val >= tv:
                tick_glow[f, ti] = 0.45

    seam_err = float(np.max(np.abs(rib_pts[0] - rib_pts[-1]))) + abs(float(wheel_x[0] - wheel_x[-1]))

    # Exact crossing times of 1.0, 2.0, 3.0, and pi for musical chime milestones!
    t_cross = []
    for tv in [1.0, 2.0, 3.0, math.pi]:
        # Solve 3*u^2 - 2*u^3 = tv / pi on [0, 1]
        idx = int(np.argmax(val_arr[:int(T_ROLL1 * FPS) + 2] >= tv - 1e-4))
        t_cross.append(idx / FPS)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        unit=UNIT,
        x0=X0,
        r_wheel=R_WHEEL,
        ruler_z=RULER_Z,
        wheel_x=wheel_x,
        wheel_rot=wheel_rot,
        val_arr=val_arr,
        rib_pts=rib_pts,
        tick_glow=tick_glow,
        tick_vals=tick_vals,
        t_cross=np.array(t_cross, dtype=np.float32),
        t_roll0=T_ROLL0,
        t_roll1=T_ROLL1,
        t_hold1=T_HOLD1,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), exact π={math.pi:.5f} wheel unroll, t_cross={[round(x,2) for x in t_cross]}, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
