"""Simulation for silent/ — "can you guess the song?" (Silent Night, Franz Xaver Gruber 1818, Public Domain).

    ~/rifeenv/bin/python sim.py <out.npz>

Verbatim Bars 1–8 ("Silent night, holy night, all is calm, all is bright") in serene C Major
(6/8 lullaby time = 48 eighth pulses @ 16 frames/eighth = 768 frames = 12.80 s exact!):
12 floating faceted warm-amber & winter-sapphire crystal candlelight lanterns suspended at
graduated heights around a glowing 8-pointed Golden Star of Bethlehem, touched gracefully in
lullaby arcs by a warm starlight comet orb (0.0000 circular loop!).
"""
import math
import sys
import numpy as np

FPS = 60
STEP_F = 16          # 16 frames per eighth note = 0.2667 s -> dotted quarter = 75 BPM exact lullaby!
TOTAL_STEPS = 48     # 8 bars of 6/8 = 48 eighth notes!
TOTAL_F = TOTAL_STEPS * STEP_F   # 768 frames = 12.80 s EXACT!
DUR = TOTAL_F / FPS

# Verbatim Bars 1–8 of Silent Night (C Major, celesta register E5..D6):
# (eighth_step, melody_midi, chord_tag)
MELODY = [
    (0,  79, "C"),   # Si- (G5, 3)
    (3,  81, ""),    # -lent (A5, 1)
    (4,  79, ""),    # night (G5, 2)
    (6,  76, "C2"),  # (hold E5, 6)
    (12, 79, "C"),   # Ho- (G5, 3)
    (15, 81, ""),    # -ly (A5, 1)
    (16, 79, ""),    # night (G5, 2)
    (18, 76, "C2"),  # (hold E5, 6)
    (24, 86, "G7"),  # All (D6, 4)
    (28, 86, ""),    # is (D6, 2)
    (30, 83, "G72"), # calm (B5, 6)
    (36, 84, "C"),   # All (C6, 4)
    (40, 84, ""),    # is (C6, 2)
    (42, 79, "Cend"),# bright (G5, 6 -> seamless circular resolution back to Bar 1!)
]

# 6 unique melody pitches mapped across 6 hero crystal lanterns arranged in a serene crescent constellation!
PITCHES = [76, 79, 81, 83, 84, 86]   # E5, G5, A5, B5, C6, D6
# Graceful floating lantern constellation (X, Y, Z) framing the glowing Golden Bethlehem Star at (0, 0.4, 1.35)!
LANTERN_XYZ = np.array([
    [-1.42,  0.10, -0.78],   # E5 (low warm left)
    [-0.86, -0.18, -0.22],   # G5 (mid-low left)
    [-0.22, -0.28,  0.22],   # A5 (center-left)
    [+0.36, -0.25,  0.56],   # B5 (center-right)
    [+0.96, -0.12,  0.84],   # C6 (upper-right)
    [+1.48,  0.12,  1.12],   # D6 (high golden apex!)
], dtype=np.float32)


def smoothstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def main():
    out = sys.argv[1]
    hit_t = np.array([e[0] * STEP_F / FPS for e in MELODY], dtype=np.float32)
    hit_midi = np.array([e[1] for e in MELODY], dtype=np.int32)
    hit_idx = np.array([PITCHES.index(e[1]) for e in MELODY], dtype=np.int32)
    hit_tag = [e[2] for e in MELODY]

    N_HITS = len(MELODY)
    N_LAN = len(PITCHES)
    t_arr = np.arange(TOTAL_F, dtype=np.float32) / FPS

    # Cyclic gentle lantern bobbing (exact 1 sine cycle over 12.80 s -> 0.0000 seam!)
    lan_pos = np.zeros((TOTAL_F, N_LAN, 3), dtype=np.float32)
    for i in range(N_LAN):
        ph = i * 1.15
        lan_pos[:, i, 0] = LANTERN_XYZ[i, 0]
        lan_pos[:, i, 1] = LANTERN_XYZ[i, 1]
        lan_pos[:, i, 2] = LANTERN_XYZ[i, 2] + 0.045 * np.sin(2.0 * math.pi * (t_arr / DUR) + ph)

    # Smooth starry lullaby comet orb gliding gracefully from lantern to lantern on exact Silent Night beats!
    orb = np.zeros((TOTAL_F, 3), dtype=np.float32)
    for f in range(TOTAL_F):
        t = float(t_arr[f])
        idx_next = int(np.searchsorted(hit_t, t, side="right"))
        if idx_next == 0:
            i0, i1 = N_HITS - 1, 0
            t0, t1 = float(hit_t[i0]) - DUR, float(hit_t[i1])
        elif idx_next >= N_HITS:
            i0, i1 = N_HITS - 1, 0
            t0, t1 = float(hit_t[i0]), float(hit_t[i1]) + DUR
        else:
            i0, i1 = idx_next - 1, idx_next
            t0, t1 = float(hit_t[i0]), float(hit_t[i1])
        span = max(t1 - t0, 1e-4)
        u = float(np.clip((t - t0) / span, 0.0, 1.0))
        l0, l1 = int(hit_idx[i0]), int(hit_idx[i1])
        p0 = lan_pos[f, l0].copy(); p0[1] -= 0.24
        p1 = lan_pos[f, l1].copy(); p1[1] -= 0.24
        if l0 == l1:
            # Repeated note (D6-D6, C6-C6): graceful hovering figure-8 halo around the lantern!
            pos = p0.copy()
            pos[0] += 0.22 * math.sin(2.0 * math.pi * u)
            pos[2] += 0.26 * math.sin(math.pi * u)
        else:
            s = float(smoothstep(u))
            pos = (1.0 - s) * p0 + s * p1
            pos[2] += (0.20 + 0.22 * min(span, 1.4)) * math.sin(math.pi * u)
            pos[1] -= 0.14 * math.sin(math.pi * u)
        orb[f] = pos

    # Cyclic warm candlelight flare on each touched lantern!
    lan_glow = np.zeros((TOTAL_F, N_LAN), dtype=np.float32)
    for ht, li in zip(hit_t, hit_idx):
        dt = (t_arr - float(ht)) % DUR
        g = np.exp(-dt / 0.85) * (dt < 4.5)
        lan_glow[:, int(li)] = np.maximum(lan_glow[:, int(li)], g)

    # Gently drifting cyclic winter snowfall & golden embers across the starry night sky!
    rng = np.random.default_rng(1818)
    N_SNOW = 160
    snow_pos = np.zeros((TOTAL_F, N_SNOW, 3), dtype=np.float32)
    snow_rad = np.zeros((TOTAL_F, N_SNOW), dtype=np.float32)
    sx0 = rng.uniform(-2.3, 2.3, N_SNOW).astype(np.float32)
    sy0 = rng.uniform(-0.8, 1.6, N_SNOW).astype(np.float32)
    sz0 = rng.uniform(-2.0, 2.4, N_SNOW).astype(np.float32)
    sp_r = rng.uniform(0.012, 0.032, N_SNOW).astype(np.float32)
    sp_ph = rng.uniform(0, 2 * math.pi, N_SNOW).astype(np.float32)
    for f in range(TOTAL_F):
        u = f / TOTAL_F
        # Wrap vertical drift across [-2.0, +2.4] seamlessly -> 0.0000 loop!
        z_cur = -2.0 + ((sz0 - 2.0 * 2.2 * u + 2.0) % 4.4)
        snow_pos[f, :, 0] = sx0 + 0.12 * np.sin(2.0 * math.pi * u + sp_ph)
        snow_pos[f, :, 1] = sy0
        snow_pos[f, :, 2] = z_cur
        # Smooth fade right near wrap boundary so zero particles pop!
        edge = np.clip((z_cur + 2.0) / 0.4, 0, 1) * np.clip((2.4 - z_cur) / 0.4, 0, 1)
        tw = 0.6 + 0.4 * np.sin(2.0 * math.pi * (3.0 * u) + sp_ph)
        snow_rad[f] = sp_r * edge * tw

    seam_err = float(np.linalg.norm(orb[0] - orb[-1]))
    np.savez_compressed(
        out,
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        orb=orb,
        lan_pos=lan_pos,
        lan_glow=lan_glow,
        hit_t=hit_t,
        hit_midi=hit_midi,
        hit_idx=hit_idx,
        hit_tag=np.array(hit_tag),
        snow_pos=snow_pos,
        snow_rad=snow_rad,
    )
    print(f"wrote {out}: {TOTAL_F} f ({DUR:.2f}s), {N_HITS} Silent Night notes, seam_err={seam_err:.4f}")


if __name__ == "__main__":
    main()
