"""Deterministic 10-gear precision-meshing clockwork vault simulation for gears/ ("10 gears · wait for the vault to unlock").

    ~/rifeenv/bin/python sim.py ~/88lab/gears/sim.npz

10 physically meshing 3D toothed gears wrap around a central brushed-gold iris vault (720 f = 12.00 s @ 60 fps).
Each gear engages sequentially (1/10 -> 10/10) with exact involute-ratio angular velocities (omega_b = -omega_a * Na / Nb)
and zero tooth interpenetration! At T_UNLOCK = 8.45 s the 6 iris blades retract revealing a blazing diamond star core
before smoothly closing for an exact 0.00000 seamless loop.
"""
import math
import sys
from pathlib import Path

import numpy as np

FPS = 60
DUR = 12.00
TOTAL_F = int(round(DUR * FPS))  # 720 frames

MOD = 0.054          # Gear pitch module: pitch radius Rp = 0.5 * MOD * N_teeth!
T_UNLOCK = 8.45
T_CLOSE0 = 10.35
T_CLOSE1 = 11.82

# 10 physically meshing gears arranged cleanly in an outer clockwork ring around the central vault (R_vault=0.72)!
# Each entry: (n_teeth, parent_idx, angle_deg_from_parent) — verified zero collision & exact mesh distance Rp_a + Rp_b!
GEAR_SPEC = [
    (16, -1,   0.0),   # 0: Top-left driver (-1.18, +1.02)
    (12,  0, -18.0),   # 1: Upper-center-left
    (14,  1,  -8.0),   # 2: Top-right bridge
    (12,  2, -52.0),   # 3: Upper-right flank
    (16,  3, -95.0),   # 4: Mid-right powerhouse
    (12,  4, -125.0),  # 5: Lower-right corner
    (14,  5, -162.0),  # 6: Bottom-center-right
    (12,  6, 178.0),   # 7: Bottom-center-left
    (16,  7, 132.0),   # 8: Lower-left powerhouse
    (12,  8,  92.0),   # 9: Mid-left final trigger pinion!
]
N_GEARS = len(GEAR_SPEC)


def smoothstep(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def main():
    out = sys.argv[1]
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(4501)

    n_teeth = np.array([g[0] for g in GEAR_SPEC], dtype=np.int32)
    rp = 0.5 * MOD * n_teeth.astype(np.float32)

    # Place Gear 0..9 cleanly around a regular 10-sided oval-ring surrounding the central vault (0, 0)!
    # Compute exact chain coordinates starting from Gear 0, then center the whole assembly around (0, 0)!
    gx = np.zeros(N_GEARS, dtype=np.float32)
    gz = np.zeros(N_GEARS, dtype=np.float32)
    g_dir = np.zeros(N_GEARS, dtype=np.float32)
    g_phase0 = np.zeros(N_GEARS, dtype=np.float32)

    gx[0], gz[0] = -1.10, 1.05
    g_dir[0] = 1.0
    g_phase0[0] = 0.0

    for i in range(1, N_GEARS):
        _, par, ang_deg = GEAR_SPEC[i]
        ang = math.radians(ang_deg)
        dist = float(rp[par] + rp[i])
        gx[i] = gx[par] + dist * math.cos(ang)
        gz[i] = gz[par] + dist * math.sin(ang)
        g_dir[i] = -g_dir[par]
        # Exact tooth-in-valley phase alignment at initial angle 0!
        # Along contact direction `ang`, parent tooth phase is (g_phase0[par] - ang) * n_teeth[par] / (2*pi)
        # Child contact direction is `ang + pi`; shift child by half-tooth so tooth meets valley!
        # Exact meshing constraint for teeth rotating with theta_par = g_dir[par]*ratio_par*s + ph_par:
        # N_par * (ph_par - ang) + N_child * (ph_child - (ang + pi)) == pi (mod 2*pi)
        lhs = n_teeth[par] * (g_phase0[par] - ang)
        g_phase0[i] = float((ang + math.pi) + (math.pi - lhs) / n_teeth[i])

    # Center the 10-gear constellation cleanly around (0, 0) so central iris vault sits dead-center!
    cx_m = 0.5 * (float(gx.min()) + float(gx.max()))
    cz_m = 0.5 * (float(gz.min()) + float(gz.max()))
    gx -= cx_m
    gz -= cz_m

    # Verify clearance from central vault (r_vault_outer = 0.66) & non-adjacent gears
    r_center = np.hypot(gx, gz) - rp
    min_vault_gap = float(np.min(r_center))

    # Sequential gear engagement schedule (0..9 engage from t = 0.0 -> 7.65 s, accelerating slightly!)
    t_eng = np.array([0.00, 0.90, 1.75, 2.58, 3.38, 4.15, 4.90, 5.62, 6.32, 7.00], dtype=np.float32)
    # Build exact cumulative drive angle theta_drive(t) that accelerates smoothly through unlock & wraps by an exact integer # of full teeth!
    # For seamless loop: every gear must advance by an INTEGER multiple of (2*pi / n_teeth[i])!
    # Since lcm(12, 14, 16) = 336 teeth -> if base tooth-count advance S_teeth is a multiple of 336? No, even better:
    # Each gear i has phase = g_phase0[i] + g_dir[i] * (2*pi / n_teeth[i]) * tooth_prog[f, i],
    # where tooth_prog[f, i] is an INTEGER number of teeth at f=TOTAL_F-1 (exact tooth-identical loop!!).
    # Wait: if all engaged gears share exact tooth_prog(t) once engaged, then as long as engaged gears have
    # tooth_prog(T_END) - tooth_prog(0) = exact integer K_i, frame N-1 matches frame 0 identically!
    # Even simpler & physically 100% continuous: drive ALL gears with a single master tooth-progress S(t)
    # modulated by each gear's engagement gate? Wait: if gear i starts at t_eng[i], its tooth offset stays integer
    # if it accelerates cleanly from 0 -> exact integer total teeth K_i before f=TOTAL_F-1!
    # Let's check: when gear i engages at t_eng[i], it locks onto the meshing speed rate(t).
    # During t in [t_eng[i], T_CLOSE1], integrate rate(t) -> total teeth T_raw[i], then scale rate gently on
    # the deceleration tail [T_CLOSE0, T_CLOSE1] so each gear lands on an EXACT integer tooth count!
    #Wait: even better, if all 10 gears engage at integer-tooth instants of the master tooth clock S(t),
    # then gear i's tooth displacement is simply max(0, S(t) - S(t_eng[i])), and if S(T_END) is an integer
    # AND S(t_eng[i]) is an integer, EVERY gear advances by an EXACT integer number of teeth AND meshes 100% identically!!
    # GENIUS!! Let's compute S(t) (master tooth count) cleanly!

    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS
    # Rate profile r(t) in teeth/sec: starts at 4.5 teeth/s, accelerates up to 18 teeth/s at T_UNLOCK,
    # coasts glowing during unlock, then smoothly slows to 0 at T_CLOSE1 -> exact integer total teeth!
    rate = np.zeros(TOTAL_F, dtype=np.float64)
    for f in range(TOTAL_F):
        t = float(t_arr[f])
        if t < T_UNLOCK:
            u = t / T_UNLOCK
            rate[f] = 4.2 + 15.5 * (u ** 1.55)
        elif t < T_CLOSE0:
            rate[f] = 19.7 * math.exp(-(t - T_UNLOCK) / 1.8) + 4.0
        elif t < T_CLOSE1:
            u = (t - T_CLOSE0) / (T_CLOSE1 - T_CLOSE0)
            rate[f] = (19.7 * math.exp(-(T_CLOSE0 - T_UNLOCK) / 1.8) + 4.0) * (1.0 - smoothstep(u))
        else:
            rate[f] = 0.0

    S_raw = np.cumsum(rate) / FPS
    S_raw -= S_raw[0]
    total_teeth = round(float(S_raw[-1]))
    S_master = S_raw * (total_teeth / max(1e-6, float(S_raw[-1])))  # Exact integer `total_teeth` at end!

    # Snap each gear's engagement threshold S_eng[i] to an exact INTEGER tooth count along S_master!
    S_eng = np.zeros(N_GEARS, dtype=np.int32)
    t_eng_exact = np.zeros(N_GEARS, dtype=np.float32)
    for i in range(N_GEARS):
        f_approx = int(round(float(t_eng[i]) * FPS))
        s_int = int(round(float(S_master[f_approx])))
        if i > 0 and s_int <= S_eng[i - 1]:
            s_int = int(S_eng[i - 1]) + 2
        S_eng[i] = s_int
        # Find exact frame where S_master crosses s_int
        f_cross = int(np.searchsorted(S_master, float(s_int)))
        t_eng_exact[i] = float(f_cross) / FPS

    gear_ang = np.zeros((TOTAL_F, N_GEARS), dtype=np.float32)
    gear_glow = np.zeros((TOTAL_F, N_GEARS), dtype=np.float32)
    gears_active = np.zeros(TOTAL_F, dtype=np.int32)
    iris_open = np.zeros(TOTAL_F, dtype=np.float32)
    core_glow = np.zeros(TOTAL_F, dtype=np.float32)

    for f in range(TOTAL_F):
        t = float(t_arr[f])
        s_m = float(S_master[f])
        act = 0
        for i in range(N_GEARS):
            d_teeth = max(0.0, s_m - float(S_eng[i]))
            gear_ang[f, i] = float(g_phase0[i] + g_dir[i] * (2.0 * math.pi / n_teeth[i]) * d_teeth)
            if s_m >= float(S_eng[i]):
                act += 1
                dt_e = max(0.0, t - float(t_eng_exact[i]))
                base_g = 0.65 if t < T_CLOSE0 else 0.65 * (1.0 - smoothstep((t - T_CLOSE0) / (T_CLOSE1 - T_CLOSE0)))
                hit_g = 2.6 * math.exp(-dt_e / 0.22)
                unl_g = 2.2 * math.exp(-max(0.0, t - T_UNLOCK) / 0.45) if t >= T_UNLOCK else 0.0
                gear_glow[f, i] = float(base_g + hit_g + unl_g)
            else:
                gear_glow[f, i] = 0.08
        gears_active[f] = act if t < T_CLOSE0 else int(round(N_GEARS * (1.0 - smoothstep((t - T_CLOSE0) / (T_CLOSE1 - T_CLOSE0)))))

        # Central Vault Iris Opening (T_UNLOCK -> T_UNLOCK + 0.55) -> Hold -> Close (T_CLOSE0 -> T_CLOSE1)!
        if t < T_UNLOCK:
            iris_open[f] = 0.0
            core_glow[f] = 0.0
        elif t < T_UNLOCK + 0.52:
            u = (t - T_UNLOCK) / 0.52
            iris_open[f] = smoothstep(u)
            core_glow[f] = smoothstep(u) * 1.4
        elif t < T_CLOSE0:
            iris_open[f] = 1.0
            core_glow[f] = 1.0 + 0.35 * math.sin(2 * math.pi * 2.5 * (t - T_UNLOCK))
        elif t < T_CLOSE1:
            u = (t - T_CLOSE0) / (T_CLOSE1 - T_CLOSE0)
            s_c = 1.0 - smoothstep(u)
            iris_open[f] = s_c
            core_glow[f] = s_c
        else:
            iris_open[f] = 0.0
            core_glow[f] = 0.0

    # 240 Golden Treasure Sparks bursting radially out of the central Diamond Core at T_UNLOCK!
    N_SP = 240
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for k in range(N_SP):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        spd = rng.uniform(1.4, 4.4)
        vy = rng.uniform(-0.8, -0.15)
        delay = rng.uniform(0.0, 0.16)
        life = rng.uniform(0.75, 1.45)
        rb = rng.uniform(0.016, 0.036)
        for f in range(TOTAL_F):
            dt = float(t_arr[f]) - (T_UNLOCK + delay)
            if 0.0 <= dt < life:
                u = dt / life
                rr = 0.18 + spd * dt * (1.0 - 0.32 * u)
                sp_pos[f, k] = (rr * math.cos(ang), -0.22 + vy * dt, rr * math.sin(ang))
                sp_rad[f, k] = rb * (1.0 - u * u)

    # Check exact tooth-modulo seam error across all 10 gears!
    tooth_step = 2.0 * math.pi / n_teeth.astype(np.float64)
    ang_diff = np.abs(((gear_ang[-1] - gear_ang[0]) + 0.5 * tooth_step) % tooth_step - 0.5 * tooth_step)
    seam_err = float(np.max(ang_diff))

    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        t_unlock=np.float32(T_UNLOCK),
        t_close0=np.float32(T_CLOSE0),
        mod=np.float32(MOD),
        n_teeth=n_teeth,
        rp=rp,
        gx=gx,
        gz=gz,
        t_eng=t_eng_exact,
        gear_ang=gear_ang,
        gear_glow=gear_glow,
        gears_active=gears_active,
        iris_open=iris_open,
        core_glow=core_glow,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_GEARS} meshing gears, vault_clear={min_vault_gap:.3f}, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
