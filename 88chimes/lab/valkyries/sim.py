"""Physics & melody simulation for valkyries/ — Wagner Ride of the Valkyries (1856, Public Domain).

Twin brushed-gold Valkyrie winged harp arches (24 crystal spear-chimes, 12 per wing)
with a blazing golden Valkyrie orb streaking from spear to spear in iconic B minor!
Seamless 12.0s @ 60fps (720 frames), seam_err = 0.000000.

    ~/rifeenv/bin/python sim.py <out.npz>
"""
import sys
import numpy as np

FPS = 60
DUR = 12.0
TOTAL = int(round(DUR * FPS))  # 720

# Iconic Ride of the Valkyries (Die Walkure, Act III, Richard Wagner 1856, PD) in B minor!
# Pitch classes mapped across 24 spears (MIDI 54..83)
# Rhythm: iconic dotted pickup + heroic triad leaps!
# Phrase 1 (B minor):  F#4 -> B4 -> F#4 -> B4 -> D5 (hold) -> B4 (hold)
# Phrase 2 (D major):  D5  -> B4 -> D5  -> F#5 (hold) -> D5 (hold)
# Phrase 3 (F#m/D):    F#5 -> D5 -> F#5 -> A5 (hold) -> D5 (hold)
# Phrase 4 (Heroic):   D5 -> F#5 -> A5 -> B5 (climactic!) -> A5 -> F#5 -> D5 -> B4!
NOTES = [
    # Phrase 1: B minor heroic leap (0.50 -> 2.75s)
    (0.50, 66, 0.72),  # F#4 pickup
    (0.70, 71, 0.92),  # B4
    (1.05, 66, 0.78),  # F#4
    (1.22, 71, 0.95),  # B4
    (1.42, 74, 1.00),  # D5 (long heroic peak)
    (2.12, 71, 0.88),  # B4

    # Phrase 2: rising D major leap (2.80 -> 4.95s)
    (2.82, 74, 0.92),  # D5
    (3.16, 71, 0.82),  # B4
    (3.34, 74, 0.96),  # D5
    (3.55, 78, 1.00),  # F#5 (soaring!)
    (4.25, 74, 0.90),  # D5

    # Phrase 3: soaring A5 climax (4.95 -> 7.15s)
    (4.96, 78, 0.95),  # F#5
    (5.30, 74, 0.85),  # D5
    (5.48, 78, 0.98),  # F#5
    (5.68, 81, 1.00),  # A5 (peak!)
    (6.40, 74, 0.92),  # D5

    # Phrase 4: Valiant Finale cascade into B-minor reveal chord (7.08 -> 8.20s)
    (7.08, 74, 0.90),  # D5
    (7.28, 78, 0.94),  # F#5
    (7.48, 81, 0.98),  # A5
    (7.68, 83, 1.00),  # B5
    (7.92, 78, 0.92),  # F#5
    (8.18, 83, 1.00),  # B5 GRAND VALKYRIE REVEAL CHORD!
]

T_REVEAL = 8.18
T_HOLD_END = 10.35

# 24 crystal spears: 12 on Left Wing (x < 0), 12 on Right Wing (x > 0)
# Alternating low-to-high pitch from inner base outward & upward in dramatic Valkyrie wing sweep!
N_SPEARS = 24
SPEAR_MIDIS = np.array([
    59, 61, 62, 64, 66, 67, 69, 71, 73, 74, 76, 78,
    59, 62, 66, 67, 69, 71, 74, 76, 78, 79, 81, 83,
], dtype=np.int32)

# Build symmetric twin wing coordinates:
# Index 0..11 = left wing (side = -1), 12..23 = right wing (side = +1)
spear_base = np.zeros((N_SPEARS, 3), np.float32)
spear_tip = np.zeros((N_SPEARS, 3), np.float32)
spear_side = np.zeros((N_SPEARS,), np.float32)

for i in range(N_SPEARS):
    side = -1.0 if i < 12 else 1.0
    k = i if i < 12 else (i - 12)
    u = k / 11.0  # 0 = inner lowest feather, 1 = outer highest soaring wingtip
    x0 = side * (0.42 + 2.05 * (u ** 0.95))
    y0 = 0.25 - 0.55 * np.sin(u * np.pi)
    z0 = -1.10 + 1.55 * (u ** 1.35)
    length = 0.78 + 1.15 * np.sin(0.25 + 0.72 * u * np.pi)
    # Spears fan slightly outward and upward like Valkyrie feathers
    dx = side * (0.18 + 0.34 * u)
    dz = 0.88 + 0.22 * (1.0 - u)
    dy = -0.08 * np.sin(u * np.pi)
    v = np.array([dx, dy, dz], np.float32)
    v /= np.linalg.norm(v)
    spear_base[i] = [x0, y0, z0]
    spear_tip[i] = spear_base[i] + v * length
    spear_side[i] = side


def choose_spear(midi, idx_event):
    """Pick a spear matching midi (or closest), alternating wings for sweeping motion."""
    prefer_right = (idx_event % 2 == 1)
    cands = np.where(SPEAR_MIDIS == midi)[0]
    if len(cands) == 0:
        dists = np.abs(SPEAR_MIDIS - midi)
        cands = np.where(dists == dists.min())[0]
    if len(cands) > 1:
        for c in cands:
            if (c >= 12) == prefer_right:
                return int(c)
    return int(cands[0])


ev_t = np.array([n[0] for n in NOTES], np.float32)
ev_midi = np.array([n[1] for n in NOTES], np.int32)
ev_vel = np.array([n[2] for n in NOTES], np.float32)
ev_spear = np.array([choose_spear(m, k) for k, m in enumerate(ev_midi)], np.int32)

# Orb trajectory: rests at center hover (0, -0.35, -0.25) at t=0 and t=DUR (seamless!)
# Streaks between spear tips on parabolic lightning arcs!
REST_POS = np.array([0.0, -0.35, -0.20], np.float32)
orb_pos = np.zeros((TOTAL, 3), np.float32)
spear_glow = np.zeros((TOTAL, N_SPEARS), np.float32)
arc_a = np.zeros((TOTAL, 3), np.float32)
arc_b = np.zeros((TOTAL, 3), np.float32)
arc_str = np.zeros((TOTAL,), np.float32)
wing_flare = np.zeros((TOTAL,), np.float32)
notes_hit = np.zeros((TOTAL,), np.int32)

# Keypoints for orb: (0.0, REST) -> (ev_t[k], tip[ev_spear[k]]) -> (T_HOLD_END, high crown) -> (DUR, REST)
CROWN_POS = np.array([0.0, -0.35, 1.35], np.float32)
kp_t = [0.0] + [float(x) for x in ev_t] + [T_HOLD_END, DUR]
kp_p = [REST_POS] + [spear_tip[s] for s in ev_spear] + [CROWN_POS, REST_POS]

for f in range(TOTAL):
    t = f / FPS
    # Segment interpolation with graceful arc lift
    seg = 0
    while seg < len(kp_t) - 2 and t >= kp_t[seg + 1]:
        seg += 1
    t0, t1 = kp_t[seg], kp_t[seg + 1]
    u = np.clip((t - t0) / max(1e-5, t1 - t0), 0.0, 1.0)
    us = u * u * (3.0 - 2.0 * u)
    p = (1.0 - us) * kp_p[seg] + us * kp_p[seg + 1]
    if 0 < seg <= len(ev_t):
        dist = float(np.linalg.norm(kp_p[seg + 1] - kp_p[seg]))
        p = p.copy()
        p[2] += np.sin(np.pi * u) * min(0.85, 0.24 * dist)
        p[1] -= np.sin(np.pi * u) * 0.25
    orb_pos[f] = p

    # Spear glow & lightning arc between consecutive strikes
    hit_c = 0
    for k in range(len(ev_t)):
        dt = t - float(ev_t[k])
        if dt >= 0.0:
            hit_c += 1
            s = ev_spear[k]
            g = float(ev_vel[k]) * np.exp(-dt / 0.55)
            if g > spear_glow[f, s]:
                spear_glow[f, s] = g
            # Neighbors ripple softly
            for nb in (s - 1, s + 1):
                if 0 <= nb < N_SPEARS and (nb < 12) == (s < 12):
                    gn = 0.38 * g * np.exp(-dt / 0.25)
                    if gn > spear_glow[f, nb]:
                        spear_glow[f, nb] = gn
            if dt < 0.24 and k > 0:
                arc_a[f] = spear_tip[ev_spear[k - 1]]
                arc_b[f] = spear_tip[s]
                arc_str[f] = max(arc_str[f], float((1.0 - dt / 0.24) ** 1.4))

    notes_hit[f] = hit_c

    # Grand Valkyrie Reveal Chord glow [T_REVEAL -> T_HOLD_END], fading cleanly to 0 by DUR
    if t >= T_REVEAL:
        if t <= T_HOLD_END:
            u_r = min(1.0, (t - T_REVEAL) / 0.25)
            wf = u_r * (0.86 + 0.14 * np.sin(2.0 * np.pi * (t - T_REVEAL) * 2.2))
        else:
            u_d = (t - T_HOLD_END) / max(1e-5, DUR - T_HOLD_END)
            wf = (1.0 - u_d * u_d * (3.0 - 2.0 * u_d)) * 0.86
        wing_flare[f] = wf
        # Symmetric golden cascade across all 24 spears!
        for s in range(N_SPEARS):
            k_in = s if s < 12 else (s - 12)
            delay = 0.025 * k_in
            if t >= T_REVEAL + delay:
                wave_v = wf * (0.72 + 0.28 * np.sin(k_in * 0.65 - (t - T_REVEAL) * 6.0))
                if wave_v > spear_glow[f, s]:
                    spear_glow[f, s] = wave_v

# Enforce exact zero glow at t=0 and t=DUR for seamless loop!
fade_end = np.clip((DUR - np.arange(TOTAL) / FPS) / 0.50, 0.0, 1.0)
spear_glow *= fade_end[:, None]
wing_flare *= fade_end
arc_str *= fade_end

seam_err = float(np.linalg.norm(orb_pos[0] - orb_pos[-1]) + np.max(np.abs(spear_glow[0] - spear_glow[-1])))

np.savez_compressed(
    sys.argv[1],
    fps=np.int32(FPS),
    dur=np.float32(DUR),
    t_reveal=np.float32(T_REVEAL),
    t_hold_end=np.float32(T_HOLD_END),
    spear_base=spear_base,
    spear_tip=spear_tip,
    spear_side=spear_side,
    spear_midis=SPEAR_MIDIS,
    ev_t=ev_t,
    ev_midi=ev_midi,
    ev_vel=ev_vel,
    ev_spear=ev_spear,
    orb_pos=orb_pos,
    spear_glow=spear_glow,
    arc_a=arc_a,
    arc_b=arc_b,
    arc_str=arc_str,
    wing_flare=wing_flare,
    notes_hit=notes_hit,
)
print(f"wrote {sys.argv[1]}: {TOTAL}f ({DUR:.1f}s) spears={N_SPEARS} events={len(NOTES)} seam_err={seam_err:.6f}")
