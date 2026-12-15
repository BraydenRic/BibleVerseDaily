"""Simulation for clair/ — "can you guess the song?" (Debussy's Clair de Lune, 1905, Public Domain).

    ~/rifeenv/bin/python sim.py <out.npz>

Verbatim Bars 1–4 in original D-flat Major (9/8 time = 36 eighth pulses @ 20 frames/eighth =
720 frames = 12.00 s exact, 0.0000 circular loop!):
Luminous silver-moonlight & champagne-gold crystal raindrops descend smoothly onto a circular
dark-sapphire mirror pond framed in antique gold, each impact spawning concentric expanding 3D
glowing silver-gold water ripples timed to the exact millisecond of Debussy's ethereal chords!
"""
import math
import sys
import numpy as np

FPS = 60
STEP_F = 20          # 20 frames per eighth pulse = 0.3333 s -> ethereal Rubato Andante!
TOTAL_STEPS = 36     # 4 bars of 9/8 = 36 eighth pulses!
TOTAL_F = TOTAL_STEPS * STEP_F   # 720 frames = 12.00 s EXACT!
DUR = TOTAL_F / FPS

# Verbatim Bars 1–4 of Claude Debussy's Clair de Lune (Db Major):
# (eighth_step, [chord_midis], bass_midis, (pond_x, pond_y))
EVENTS = [
    # Bar 1 (Db maj -> Fm7): ethereal high F5+Db5 sigh down to Db5+Ab4!
    (0,  [65, 68],     [49, 56], (-0.75, +0.42)),   # soft F4+Ab4 / Db3+Ab3 moonrise pickup
    (2,  [73, 77],     [],       (+0.18, +0.58)),   # iconic F5 + Db5!
    (6,  [68, 73],     [],       (-0.28, +0.18)),   # Db5 + Ab4 sigh!
    # Bar 2 (Bbm7 -> Fm7 -> Gbmaj7): iconic stepwise sigh C5 - Db5 - C5 - Bb4!
    (9,  [68, 72],     [46, 53], (+0.55, +0.15)),   # C5 + Ab4 (Bb2+F3)
    (11, [70, 73],     [],       (+0.78, -0.22)),   # Db5 + Bb4
    (12, [68, 72],     [],       (+0.22, -0.35)),   # C5 + Ab4
    (15, [66, 70],     [42, 49], (-0.42, -0.45)),   # Bb4 + Gb4 (Gb2+Db3)
    # Bar 3 (Gbmaj7 -> Ebm7): C5 - Bb4 - Ab4 - Gb4!
    (18, [68, 72],     [],       (-0.82, -0.10)),   # C5 + Ab4 bloom
    (20, [66, 70],     [],       (-0.55, +0.52)),   # Bb4 + Gb4
    (21, [65, 68],     [44, 51], (+0.02, +0.02)),   # Ab4 + F4 (Ab2+Eb3)
    (24, [63, 66],     [],       (+0.62, +0.48)),   # Gb4 + Eb4
    # Bar 4 (Ebm7 -> Ab7 -> melting seamlessly back into Db!):
    (27, [65, 68],     [44, 51], (+0.35, -0.62)),   # Ab4 + F4
    (29, [63, 66],     [],       (-0.15, -0.72)),   # Gb4 + Eb4
    (30, [61, 65],     [49, 56], (-0.62, -0.28)),   # F4 + Db4 sweet home Db!
    (33, [60, 63],     [44],     (+0.05, +0.32)),   # Eb4 + C4 gentle Ab7 suspension -> loops into Bar 1!
]

N_EV = len(EVENTS)   # 15 iconic Debussy moonlit chord drops!


def main():
    out = sys.argv[1]
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    hit_t = np.array([e[0] * STEP_F / FPS for e in EVENTS], dtype=np.float32)
    pond_xy = np.array([e[3] for e in EVENTS], dtype=np.float32)
    # Store melody top & inner midi notes cleanly for sound.py
    top_midi = np.array([e[1][-1] for e in EVENTS], dtype=np.int32)
    in_midi = np.array([e[1][0] for e in EVENTS], dtype=np.int32)
    bass1 = np.array([e[2][0] if len(e[2]) > 0 else 0 for e in EVENTS], dtype=np.int32)
    bass2 = np.array([e[2][1] if len(e[2]) > 1 else 0 for e in EVENTS], dtype=np.int32)

    # Falling Crystal Raindrops (15 cyclic drops descending from z=+2.80 -> z=0.00 right on hit_t!)
    DROP_DUR = 0.85
    drop_pos = np.full((TOTAL_F, N_EV, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    drop_scale = np.zeros((TOTAL_F, N_EV), dtype=np.float32)

    # Expanding Concentric Water Ripples: 2 concentric rings per drop (30 rings total, cyclic!)
    N_RIP = N_EV * 2
    rip_xy = np.zeros((N_RIP, 2), dtype=np.float32)
    rip_rad = np.zeros((TOTAL_F, N_RIP), dtype=np.float32)
    rip_emit = np.zeros((TOTAL_F, N_RIP), dtype=np.float32)
    rip_vis = np.zeros((TOTAL_F, N_RIP), dtype=np.float32)

    for k in range(N_EV):
        ht = float(hit_t[k])
        px, py = float(pond_xy[k, 0]), float(pond_xy[k, 1])

        # Cyclic drop descent leading right into ht!
        dt_before = (ht - t_arr) % DUR   # time remaining before impact!
        falling = (dt_before > 0.0) & (dt_before <= DROP_DUR)
        u_fall = np.clip(1.0 - dt_before / DROP_DUR, 0.0, 1.0)
        z_drop = 2.85 * (1.0 - u_fall * u_fall)
        drop_pos[:, k, 0] = px
        drop_pos[:, k, 1] = py
        drop_pos[:, k, 2] = np.where(falling, z_drop, -9.0)
        drop_scale[:, k] = np.where(falling, np.minimum(1.0, u_fall / 0.18), 0.0)

        # 2 expanding concentric water ripples spawned after impact (ring 0 fast bright, ring 1 trailing soft!)
        for r_i, (delay, life, max_r, gain) in enumerate([(0.0, 2.35, 1.35, 3.6), (0.20, 2.55, 1.15, 2.2)]):
            ri = 2 * k + r_i
            rip_xy[ri] = (px, py)
            dt_after = (t_arr - (ht + delay)) % DUR
            alive = dt_after < life
            u_r = np.clip(dt_after / life, 0.0, 1.0)
            rip_rad[:, ri] = np.where(alive, 0.05 + max_r * (u_r ** 0.72), 0.05)
            fade = (np.sin(math.pi * np.minimum(u_r / 0.08, 0.5))) * ((1.0 - u_r) ** 1.6)
            rip_emit[:, ri] = np.where(alive, gain * fade, 0.0)
            rip_vis[:, ri] = np.where(alive & (fade > 0.03), 1.0, 0.0)

    # Cyclic splash droplets popping upward from each moonlit water impact!
    rng = np.random.default_rng(1905)
    N_SP = 150
    sp_pos = np.full((TOTAL_F, N_SP, 3), np.array([0.0, 0.0, -9.0], np.float32), dtype=np.float32)
    sp_rad = np.zeros((TOTAL_F, N_SP), dtype=np.float32)
    for j in range(N_SP):
        ek = j % N_EV
        ht = float(hit_t[ek])
        px, py = float(pond_xy[ek, 0]), float(pond_xy[ek, 1])
        ang = rng.uniform(0, 2 * math.pi)
        spd = rng.uniform(0.18, 0.62)
        vz = rng.uniform(0.55, 1.15)
        life = rng.uniform(0.55, 0.95)
        dt = (t_arr - ht) % DUR
        alive = dt < life
        u = np.clip(dt / life, 0.0, 1.0)
        sp_pos[:, j, 0] = px + math.cos(ang) * spd * dt
        sp_pos[:, j, 1] = py + math.sin(ang) * spd * dt
        sp_pos[:, j, 2] = vz * dt - 1.35 * dt * dt
        sp_rad[:, j] = np.where(alive & (sp_pos[:, j, 2] >= 0.0), 0.026 * np.sin(np.pi * u), 0.0)

    seam_err = float(np.max(np.abs(rip_emit[0] - rip_emit[-1])))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        hit_t=hit_t,
        pond_xy=pond_xy,
        top_midi=top_midi,
        in_midi=in_midi,
        bass1=bass1,
        bass2=bass2,
        drop_pos=drop_pos,
        drop_scale=drop_scale,
        rip_xy=rip_xy,
        rip_rad=rip_rad,
        rip_emit=rip_emit,
        rip_vis=rip_vis,
        sp_pos=sp_pos,
        sp_rad=sp_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_EV} Clair de Lune moonlit drops, seam_err={seam_err:.5f}")


if __name__ == "__main__":
    main()
