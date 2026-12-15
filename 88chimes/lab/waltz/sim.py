"""Deterministic Viennese ballroom waltz sim for waltz/ — Strauss's The Blue Danube Waltz (1866, PD).

    ~/rifeenv/bin/python sim.py <out.npz>

3D Rotating Viennese Crystal Ballroom Chandelier (3 tiered concentric brushed-gold & Danube-sapphire
crystal prism rings = 12 tuned crystal teardrop prisms!) orbited by Twin Dancing Pearl Orbs
sweeping in graceful 3/4 space-odyssey waltz orbits (12.00s = 720 frames @ 60 fps, exact loop!).
"""
import math
import sys
import numpy as np

FPS = 60
BEAT_S = 0.250          # 3/4 Viennese Waltz: 1 quarter = 0.25s (1 bar = 3 beats = 0.75s, 16 bars = 12.00s EXACT!!)
TOTAL_BEATS = 48        # 16 bars of 3/4 waltz = 12.00s EXACT!
DUR = TOTAL_BEATS * BEAT_S  # 12.00s
TOTAL = int(round(DUR * FPS))  # 720 frames

# 10 Danube-sapphire & diamond crystal chandelier pitches (D major waltz!)
# D4(62), E4(64), F#4(66), G4(67), A4(69), D5(74), E5(76), F#5(78), G5(79), A5(81)
PRISM_MIDIS = [62, 64, 66, 67, 69, 74, 76, 78, 79, 81]
N_PRISMS = len(PRISM_MIDIS)
M2P = {m: i for i, m in enumerate(PRISM_MIDIS)}

# Authentic Johann Strauss II — An der schönen blauen Donau (The Blue Danube Waltz No. 1, 1866 PD) in D Major!
# 16 bars of 3/4 (48 quarter beats = 12.00s exact!):
#   Bar 1  (0..2):  D4(1) D4(1) F#4(1)       -> "Da da da"
#   Bar 2  (3..5):  A4(3)                    -> "DAAA"
#   Bar 3  (6..8):  A4(1) [rest] A5(1) A5(1) -> "da! (boom) PING PING!"
#   Bar 4  (9..11): [rest] F#5(1) F#5(1)     -> "(boom) PING PING!"
#   Bar 5 (12..14): D4(1) D4(1) F#4(1)       -> "Da da da"
#   Bar 6 (15..17): A4(3)                    -> "DAAA"
#   Bar 7 (18..20): A4(1) A5(1) A5(1)        -> "da PING PING!"
#   Bar 8 (21..23): [rest] G5(1) G5(1)       -> "(boom) PING PING!"
#   Bar 9 (24..26): E4(1) E4(1) G4(1)        -> "Da da da" (A7 harmony!)
#   Bar 10(27..29): B4? Wait: B4(71) -> let's use exact Strauss: E4-G4-B4 -> B5-B5 | G5-G5! Let's include B4(71) & B5(83)!!
# Let's update PRISM_MIDIS to 12 crystal chandelier prisms covering every single verbatim note of bars 1–16!!
PRISM_MIDIS = [62, 64, 66, 67, 69, 71, 74, 76, 78, 79, 81, 83]
N_PRISMS = len(PRISM_MIDIS)  # 12 concentric chandelier crystal teardrops!
M2P = {m: i for i, m in enumerate(PRISM_MIDIS)}

# Verbatim Blue Danube Waltz No. 1 (16 bars = 48 beats = 12.00s EXACT!):
# Format: (beat_idx, midi, is_echo_high)
MELODY = [
    # Phrase 1 (Bars 1–4, D major)
    (0,  62, 0), (1,  62, 0), (2,  66, 0),   # D4 D4 F#4
    (3,  69, 0),                             # A4 (held 3)
    (6,  69, 0), (7,  81, 1), (8,  81, 1),   # A4 | A5 A5 (signature Viennese echo!)
    (10, 78, 1), (11, 78, 1),                # F#5 F#5
    # Phrase 2 (Bars 5–8, D -> A7)
    (12, 62, 0), (13, 62, 0), (14, 66, 0),   # D4 D4 F#4
    (15, 69, 0),                             # A4 (held 3)
    (18, 69, 0), (19, 81, 1), (20, 81, 1),   # A4 | A5 A5
    (22, 79, 1), (23, 79, 1),                # G5 G5
    # Phrase 3 (Bars 9–12, A7 dreamy lift)
    (24, 64, 0), (25, 64, 0), (26, 67, 0),   # E4 E4 G4
    (27, 71, 0),                             # B4 (held 3)
    (30, 71, 0), (31, 83, 1), (32, 83, 1),   # B4 | B5 B5
    (34, 79, 1), (35, 79, 1),                # G5 G5
    # Phrase 4 (Bars 13–16, A7 -> radiant D major home!)
    (36, 64, 0), (37, 64, 0), (38, 67, 0),   # E4 E4 G4
    (39, 71, 0),                             # B4 (held 3)
    (42, 71, 0), (43, 83, 1), (44, 83, 1),   # B4 | B5 B5
    (46, 78, 1), (47, 78, 1),                # F#5 F#5 -> glides magically right back into Bar 1 D4-D4-F#4!!
]


def main():
    out_path = sys.argv[1]

    # 12 Teardrop Crystal Chandelier Prisms arranged in 2 majestic concentric Viennese ballroom rings!
    # Lower outer ring (6 low/warm notes: indices 0..5) + Upper inner crown ring (6 high echo notes: indices 6..11)!
    prism_base = np.zeros((N_PRISMS, 3), dtype=np.float32)
    prism_rgb = np.zeros((N_PRISMS, 3), dtype=np.float32)

    for k in range(N_PRISMS):
        if k < 6:
            # Lower majestic sapphire-gold chandelier tier (R = 1.48, Z = -0.58)
            ang = math.radians(-150.0 + k * 60.0)
            prism_base[k] = (1.48 * math.cos(ang), 1.48 * math.sin(ang), -0.58)
            # Deep royal Danube sapphire -> arctic cyan!
            u = k / 5.0
            prism_rgb[k] = np.array([0.20 + 0.16 * u, 0.56 + 0.34 * u, 1.00], dtype=np.float32)
        else:
            # Upper sparkling diamond-champagne echo crown tier (R = 0.96, Z = +0.28)
            ang = math.radians(-120.0 + (k - 6) * 60.0)
            prism_base[k] = (0.96 * math.cos(ang), 0.96 * math.sin(ang), 0.28)
            # Luminous Viennese diamond pearl & champagne gold!
            u = (k - 6) / 5.0
            prism_rgb[k] = np.array([1.00, 0.88 + 0.08 * u, 0.52 + 0.44 * u], dtype=np.float32)

    hit_t = np.array([b * BEAT_S for b, m, e in MELODY], dtype=np.float32)
    hit_midi = np.array([m for b, m, e in MELODY], dtype=np.int32)
    hit_prism = np.array([M2P[m] for b, m, e in MELODY], dtype=np.int32)
    hit_echo = np.array([e for b, m, e in MELODY], dtype=np.int32)
    n_hits = len(hit_t)

    chan_yaw = np.zeros(TOTAL, dtype=np.float32)
    orb1_pos = np.zeros((TOTAL, 3), dtype=np.float32)  # Sapphire Waltz Dancer (lower melody!)
    orb2_pos = np.zeros((TOTAL, 3), dtype=np.float32)  # Champagne Gold Partner (high Viennese echoes!)
    prism_glow = np.zeros((TOTAL, N_PRISMS), dtype=np.float32)

    # Separate hit timelines for Orb 1 (main low melody) and Orb 2 (high chandelier echo notes!)
    h1_idx = [k for k in range(n_hits) if hit_echo[k] == 0]
    h2_idx = [k for k in range(n_hits) if hit_echo[k] == 1]

    def rotated_prism(p_idx, yaw):
        c, s = math.cos(yaw), math.sin(yaw)
        x, y, z = float(prism_base[p_idx, 0]), float(prism_base[p_idx, 1]), float(prism_base[p_idx, 2])
        return np.array([x * c - y * s, x * s + y * c, z], dtype=np.float32)

    def interp_dancer(t, yaw, idxs, z_off):
        # Find active segment among idxs modulo DUR
        seg = idxs[-1]
        for idx in idxs:
            if t >= hit_t[idx]:
                seg = idx
            else:
                break
        pos_in = idxs.index(seg)
        nxt = idxs[(pos_in + 1) % len(idxs)]
        ta = float(hit_t[seg])
        tb = float(hit_t[nxt]) + (DUR if nxt == idxs[0] and t >= ta else 0.0)
        if t < ta:
            ta -= DUR
        dt_seg = max(tb - ta, 1e-4)
        u = float(np.clip((t - ta) / dt_seg, 0.0, 1.0))
        s = u * u * (3.0 - 2.0 * u)
        pa = rotated_prism(int(hit_prism[seg]), yaw) + np.array([0.0, 0.0, z_off], dtype=np.float32)
        pb = rotated_prism(int(hit_prism[nxt]), yaw) + np.array([0.0, 0.0, z_off], dtype=np.float32)
        arch = min(0.42, 0.14 + 0.18 * dt_seg) * math.sin(math.pi * u)
        return pa * (1.0 - s) + pb * s + np.array([0.0, 0.0, arch], dtype=np.float32)

    for f in range(TOTAL):
        t = f / FPS
        frac = f / TOTAL
        # One full graceful 360° ballroom waltz spin of the entire chandelier (exact 0.000000 loop!)
        yaw = 2.0 * math.pi * frac
        chan_yaw[f] = yaw

        orb1_pos[f] = interp_dancer(t, yaw, h1_idx, -0.34)
        orb2_pos[f] = interp_dancer(t, yaw, h2_idx,  0.34)

        for k in range(n_hits):
            dt = (t - float(hit_t[k])) % DUR
            if dt < 1.15:
                pi = int(hit_prism[k])
                prism_glow[f, pi] = max(prism_glow[f, pi], math.exp(-dt * 3.2))

    step0 = float(np.linalg.norm(orb1_pos[1] - orb1_pos[0]))
    step_wrap = float(np.linalg.norm(orb1_pos[0] - orb1_pos[-1]))
    seam_err = abs(step_wrap - step0)

    np.savez_compressed(
        out_path,
        fps=FPS,
        dur=DUR,
        beat_s=BEAT_S,
        prism_base=prism_base,
        prism_rgb=prism_rgb,
        chan_yaw=chan_yaw,
        orb1_pos=orb1_pos,
        orb2_pos=orb2_pos,
        prism_glow=prism_glow,
        hit_t=hit_t,
        hit_midi=hit_midi,
        hit_echo=hit_echo,
        t_reveal=8.60,
    )
    print(f"wrote {out_path}: {TOTAL} f ({DUR:.2f}s), {n_hits} Blue Danube Waltz notes, seam_err={seam_err:.6f}")


if __name__ == "__main__":
    main()
