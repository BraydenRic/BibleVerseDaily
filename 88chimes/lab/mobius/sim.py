"""Deterministic topology sim for mobius/ — "1 marble · infinite Möbius strip".

    ~/rifeenv/bin/python sim.py <out.npz>

A blazing Liquid-Gold hero marble + 11 jewel companion beads race endlessly across
both apparent sides of a sculpted 3D brushed-gold & sapphire crystal Möbius strip
(u in [0, 4*pi]) — proving visually that it has 1 SURFACE & 0 EDGES, with exact 0.000000 loop!
"""
import math
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720 frames

R_MAJ = 1.32
HALF_W = 0.42
HALF_THICK = 0.036
R_HERO = 0.135
R_BEAD = 0.072
N_BALLS = 12  # 0 = Liquid-Gold hero marble; 1..11 = glowing jewel trail beads!

# Tilt Möbius sculpture elegantly toward camera so the 180-degree half-twist reads immediately!
TILT_X = math.radians(56.0)
TILT_Z = math.radians(-18.0)


def rot_world(p):
    """Apply fixed museum showcase tilt (Rx then Rz) to 3D point or vector."""
    cx, sx = math.cos(TILT_X), math.sin(TILT_X)
    cz, sz = math.cos(TILT_Z), math.sin(TILT_Z)
    x, y, z = p
    # Rx
    y1 = y * cx - z * sx
    z1 = y * sx + z * cx
    # Rz
    x2 = x * cz - y1 * sz
    y2 = x * sz + y1 * cz
    return np.array([x2, y2, z1], dtype=np.float64)


def mobius_pt_and_normal(u, v=0.0):
    """Exact parametric Möbius strip point & continuous 4pi-periodic unit normal!
    u in [0, 4*pi]: at u=2*pi, the point returns to the same centerline location,
    while the unit normal N(2*pi) = -N(0) — seamlessly flipping to the opposite side!
    """
    hu = 0.5 * u
    cu, su = math.cos(u), math.sin(u)
    chu, shu = math.cos(hu), math.sin(hu)

    r = R_MAJ + v * chu
    P = np.array([r * cu, r * su, v * shu], dtype=np.float64)

    # Partial derivatives dP/du and dP/dv
    dr_du = -0.5 * v * shu
    dP_du = np.array([
        dr_du * cu - r * su,
        dr_du * su + r * cu,
        0.5 * v * chu,
    ], dtype=np.float64)
    dP_dv = np.array([chu * cu, chu * su, shu], dtype=np.float64)

    # Cross product gives continuous 4pi-periodic normal!
    N = np.cross(dP_du, dP_dv)
    N /= np.linalg.norm(N) + 1e-12
    return rot_world(P), rot_world(N)


def main():
    out_path = sys.argv[1]

    # Build 24 sparkling chime gate markers spaced around the 4pi Möbius path (12 outer + 12 inner!)
    N_GATES = 24
    gate_u = np.linspace(0.0, 4.0 * math.pi, N_GATES, endpoint=False)
    gate_pos = np.zeros((N_GATES, 3), dtype=np.float32)
    gate_nrm = np.zeros((N_GATES, 3), dtype=np.float32)
    for k in range(N_GATES):
        p, n = mobius_pt_and_normal(float(gate_u[k]), 0.0)
        gate_pos[k] = (p + n * (HALF_THICK + 0.015)).astype(np.float32)
        gate_nrm[k] = n.astype(np.float32)

    ball_pos = np.zeros((TOTAL, N_BALLS, 3), dtype=np.float32)
    ball_rad = np.zeros(N_BALLS, dtype=np.float32)
    ball_rgb = np.zeros((N_BALLS, 3), dtype=np.float32)
    gate_glow = np.zeros((TOTAL, N_GATES), dtype=np.float32)
    u_hero = np.zeros(TOTAL, dtype=np.float32)
    strip_rot_z = np.zeros(TOTAL, dtype=np.float32)

    # Hero = blazing liquid gold; trail beads = iridescent cyan -> sapphire -> amethyst -> rose gold!
    TRAIL_PAL = [
        [1.00, 0.84, 0.28],  # Hero Liquid Gold
        [1.00, 0.72, 0.34],
        [0.98, 0.44, 0.64],
        [0.74, 0.42, 1.00],
        [0.36, 0.62, 1.00],
        [0.18, 0.88, 1.00],
        [0.24, 0.96, 0.72],
        [0.54, 0.96, 0.44],
        [0.98, 0.86, 0.34],
        [1.00, 0.56, 0.32],
        [0.94, 0.34, 0.66],
        [0.52, 0.54, 1.00],
    ]
    for b in range(N_BALLS):
        ball_rgb[b] = np.array(TRAIL_PAL[b], dtype=np.float32)
        ball_rad[b] = R_HERO if b == 0 else (R_BEAD * (1.0 - 0.038 * b))

    # Gentle continuous showcase yaw (full 360° or harmonic gentle rock — harmonic rock keeps twist super readable!)
    hit_t = []
    hit_gate = []
    # Exact times when hero marble crosses each of the 24 gates (with smooth speed modulation!)
    # Let u(t) = 4*pi * (t / DUR) + 0.16 * sin(4*pi * t / DUR) -> strictly monotonic, periodic velocity!
    for f in range(TOTAL):
        frac = f / TOTAL
        # Hero covers exact 4*pi in 12.0s (one full double-loop across both sides!)
        u0 = 4.0 * math.pi * frac
        u_hero[f] = u0
        # Gentle periodic 3D yaw breathing (exact 0.000000 loop!)
        yaw = 0.28 * math.sin(2.0 * math.pi * frac)
        strip_rot_z[f] = yaw
        cy, sy = math.cos(yaw), math.sin(yaw)

        for b in range(N_BALLS):
            # Trail beads follow tightly behind the hero marble like a luminous jeweled serpent!
            ub = (u0 - b * 0.24) % (4.0 * math.pi)
            vb = 0.0 if b == 0 else (0.14 * math.sin(ub * 1.5 + b * 0.45))
            p, n = mobius_pt_and_normal(ub, vb)
            p_surf = p + n * (HALF_THICK + float(ball_rad[b]) * 0.92)
            # Apply matching showcase yaw around world Z!
            ball_pos[f, b] = (
                p_surf[0] * cy - p_surf[1] * sy,
                p_surf[0] * sy + p_surf[1] * cy,
                p_surf[2],
            )

        # Gate illumination waves whenever the hero marble sweeps past each chime gate!
        for k in range(N_GATES):
            du = (u0 - float(gate_u[k])) % (4.0 * math.pi)
            dt_g = du / (4.0 * math.pi) * DUR
            if dt_g < 1.15:
                gate_glow[f, k] = math.exp(-dt_g * 3.8)

    for k in range(N_GATES):
        hit_t.append(k * DUR / N_GATES)
        hit_gate.append(k)

    # Check exact 1-step seamless wrap error (distance from frame TOTAL-1 to frame 0 vs frame 0 to 1)
    step0 = float(np.linalg.norm(ball_pos[1, 0] - ball_pos[0, 0]))
    step_wrap = float(np.linalg.norm(ball_pos[0, 0] - ball_pos[-1, 0]))
    seam_err = abs(step_wrap - step0)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        r_maj=R_MAJ,
        half_w=HALF_W,
        half_thick=HALF_THICK,
        tilt_x=TILT_X,
        tilt_z=TILT_Z,
        ball_pos=ball_pos,
        ball_rad=ball_rad,
        ball_rgb=ball_rgb,
        gate_pos=gate_pos,
        gate_nrm=gate_nrm,
        gate_glow=gate_glow,
        u_hero=u_hero,
        strip_rot_z=strip_rot_z,
        hit_t=np.array(hit_t, dtype=np.float32),
        hit_gate=np.array(hit_gate, dtype=np.int32),
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {N_BALLS} Möbius marbles + {N_GATES} gates, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
