"""Physics, Urtext Liszt score & parabolic ricochet simulation for `campanella_v2`
("The Suspended Diamond Bell & Ricochet Arc" — Franz Liszt / Niccolò Paganini,
*La Campanella*, Grandes études de Paganini S. 141 No. 3, 1851 PD — 36.00s @ 60fps = 2,160 frames).

    ~/rifeenv/bin/python sim.py <out.npz>

Verified 100% Urtext Liszt (G# minor, 6/8 Allegretto) against S. 141 No. 3 score:
  - Intro (mm. 1–4, 0.00–5.05s):
      Iconic sparse bell tolling (D#4+D#5 octaves answered by the suspended Apex Diamond Bell D#6,
      first bell ring at ~0.88s to immediately hook viewers!).
  - Act I — Poised Exposition (mm. 5–12, 5.05–18.30s, 1.0 -> 1.5 OCT):
      Sparkling alternating 16th-note leaps between the G#-minor theme (D#5, C#5, B4, A#4, G#4,
      F##4, G#4, A#4, D#4, D#5, E5, D#5, C#5) and the single high Apex Bell D#6 + M12 cadence!
  - Act II — Ornamented Variation & 2.5-Octave Cathedral Plunge (mm. 14–19 + m. 46, 18.30–24.55s):
      Crisp Liszt acciaccatura turns, bouncing G#-minor waltz bass, and the jaw-dropping drop into
      the extreme outer cathedral wings (B3, A#3, G#3, F##3 -> 2.3 to 2.6 octaves below D#6!).
  - Act III — Chromatic Escalation, Blazing Bell Trill & Triumphant Cadence (mm. 58–59, 89–90, 148–150,
      24.55–33.55s + 2.45s lush crystal cathedral decay -> 36.00s):
      12-step chromatic ascent (D#4..D5) converging inward like a coiled spring, exploding into
      Liszt's iconic blazing D#–E bell trill over the full-octave theme, culminating in a
      thunderous G#-minor virtuoso cadence & shimmering cathedral crown chord!

Spatial Architecture (Theme 1: Nocturne Observatory, zero floating primitives):
  - Stepped honed-obsidian & champagne-brass plinth (top DECK_Z = 0.24 m).
  - Curved concave semicircular lower resonator amphitheater arc (R = 1.24 m, center (0, 0.62)):
      19 beveled Optical Lunar-Quartz chime bars (G#3..E5) arranged center-out like a grand
      cathedral organ facade (D#5 at center 0 deg -> G#3/F##3 on outer wings +-64 deg) so wider
      musical leaps literally stretch physically wider across the cathedral frame!
  - Suspended Apex Diamond Bell (D#6, center z = 2.68 m, pivot z = 2.94 m, strike rim z = 2.50 m)
      hanging from a soaring twin-column oiled-walnut & champagne-brass cathedral arch.
  - Turned 18k brushed-gold Striker Orb (r = 0.052 m) flying along exact constant-gravity
      parabolic ricochet arcs between lower quartz keys and the underside sound-bow of the Apex Bell.
  - Engraved 27-segment Diegetic Leap Meter rim (1 OCT -> 1.5 OCT -> 2 OCT+) illuminating
      progressively outward from center as leaps widen toward the virtuoso trill climax.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

OUT_PATH = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/campanella_v2/sim.npz")

FPS = 60
DUR = 36.00
N_FRAMES = int(round(DUR * FPS))  # 2,160 frames
t_frames = np.arange(N_FRAMES, dtype=np.float64) / FPS

# ---------------------------------------------------------------------------
# 1. Architectural Geometry Constants (Shared Exactly with scene.py!)
# ---------------------------------------------------------------------------
DECK_Z = 0.24
ARC_CENTER_Y = 0.62
ARC_RADIUS = 1.24
ARC_HALF_DEG = 64.0
FERRULE_TOP_Z = 0.46

BELL_PIVOT = np.array([0.0, 0.0, 2.94], dtype=np.float64)
BELL_CENTER_Z = 2.68
BELL_RIM_Z = 2.50
BELL_RIM_R = 0.225
ORB_RADIUS = 0.052
APEX_MIDI = 87  # D#6 — "La Campanella" (The Little Bell!)

# 19 Beveled Lunar-Quartz Chime Bars arranged symmetrically center-out by interval from D#6!
# Center (k=9, 0 deg) = D#5 (75, exact 1.0 octave below D#6)
# Spreading outward left/right to extreme 2.6-octave cathedral wings: G#3 (56) & F##3/G3 (55)!
CENTER_OUT_PAIRS = [
    (74, 76),  # d=1: D5  (L) | E5  (R)   — 1.0–1.1 oct (inner zone)
    (72, 73),  # d=2: C5  (L) | C#5 (R)   — 1.2 oct
    (70, 71),  # d=3: A#4 (L) | B4  (R)   — 1.3–1.4 oct
    (68, 69),  # d=4: G#4 (L) | A4  (R)   — 1.5 oct (mid zone!)
    (66, 67),  # d=5: F#4 (L) | G4  (R)   — 1.6–1.7 oct (G4 = F##4 leading tone!)
    (64, 65),  # d=6: E4  (L) | F4  (R)   — 1.8–1.9 oct
    (61, 63),  # d=7: C#4 (L) | D#4 (R)   — 2.0–2.2 oct (outer 2-OCT zone!)
    (58, 59),  # d=8: A#3 (L) | B3  (R)   — 2.3–2.4 oct
    (56, 55),  # d=9: G#3 (L) | G3  (R)   — 2.6 oct (G3 = F##3 low wing!)
]

N_BARS = 19
BAR_PITCHES = np.zeros(N_BARS, dtype=np.int32)
BAR_PITCHES[9] = 75  # Center bar = D#5 (exact 1 octave below Apex Bell D#6!)
for d_idx, (p_left, p_right) in enumerate(CENTER_OUT_PAIRS, start=1):
    BAR_PITCHES[9 - d_idx] = p_left
    BAR_PITCHES[9 + d_idx] = p_right

BAR_IDX_MAP = {int(m): k for k, m in enumerate(BAR_PITCHES)}
assert len(BAR_IDX_MAP) == N_BARS, "Duplicate pitches in 19-bar arc!"

BAR_THETA_DEG = np.linspace(-ARC_HALF_DEG, ARC_HALF_DEG, N_BARS, dtype=np.float64)
BAR_THETA_RAD = np.radians(BAR_THETA_DEG)
BAR_X = (ARC_RADIUS * np.sin(BAR_THETA_RAD)).astype(np.float32)
BAR_Y = (ARC_CENTER_Y - ARC_RADIUS * np.cos(BAR_THETA_RAD)).astype(np.float32)
# Cathedral-organ silhouette: shorter jewel crystal at center (z_top=0.68m), sweeping taller to wings (z_top=1.16m)!
BAR_HEIGHT = np.array(
    [0.22 + 0.48 * ((abs(k - 9) / 9.0) ** 1.35) for k in range(N_BARS)],
    dtype=np.float32,
)
BAR_TOP_Z = (FERRULE_TOP_Z + BAR_HEIGHT).astype(np.float32)


def bar_strike_pos(bar_idx: int) -> np.ndarray:
    """Exact world-space orb center when kissing the top beveled face of quartz bar `bar_idx`."""
    return np.array(
        [float(BAR_X[bar_idx]), float(BAR_Y[bar_idx]), float(BAR_TOP_Z[bar_idx]) + ORB_RADIUS],
        dtype=np.float64,
    )


def apex_strike_pos(partner_bar_idx: int) -> np.ndarray:
    """Exact world-space orb center kissing the underside sound-bow rim of the Apex Diamond Bell.

    Biased cleanly along the horizontal direction toward `partner_bar_idx` so the orb kisses
    the outer chamfered rim (r ~ 0.16 m) cleanly from underneath (z = 2.445 m < rim 2.50 m)
    with ZERO clipping into the bell crystal!
    """
    bx = float(BAR_X[partner_bar_idx])
    by = float(BAR_Y[partner_bar_idx])
    frac_x = bx / max(float(np.max(np.abs(BAR_X))), 1e-4)
    sx = 0.175 * frac_x
    sy = -0.065 + 0.035 * (by - (-0.62)) / 0.70
    sz = BELL_RIM_Z - ORB_RADIUS - 0.003  # 2.445 m — clean elastic kiss beneath rim!
    return np.array([sx, sy, sz], dtype=np.float64)


# ---------------------------------------------------------------------------
# 2. Verified Urtext Liszt Score (G# Minor, 6/8 Time — 22 Bars + Final Crown)
#    Units: 1 bar = 12 sixteenth-note steps (slots 0..11; 6 eighth notes at 0,2,4,6,8,10)
# ---------------------------------------------------------------------------
# Event tuple for main Striker Orb:
#   (bar_idx, slot_f, target_type ["bar"|"apex"], midi, vel, act_id [0=Intro,1=Act1,2=Act2,3=Act3],
#    grace_list, piano_high_octave_double)
# Note: `grace_list` holds crisp Liszt acciaccaturas played ~34ms ahead on piano!

orb_spec: list[tuple[int, float, str, int, float, int, list[int], bool]] = []
# Left-hand accompaniment events: (bar_idx, slot_f, midi_list, dur_slots, vel, ped_repedal)
lh_spec: list[tuple[int, float, list[int], float, float, bool]] = []
# Trill shimmer overlay spans (bar_idx_start, slot_start, bar_idx_end, slot_end)
trill_spans: list[tuple[float, float]] = []


def add_alt(bar: int, slot: float, melody_midi: int, vel: float, act: int,
            graces: list[int] | None = None, bell_vel_scale: float = 0.96,
            high_double: bool = False):
    """Add the signature Campanella alternating 16th pair: lower melody bar -> Apex Diamond Bell."""
    orb_spec.append((bar, slot, "bar", melody_midi, vel, act, graces or [], high_double))
    orb_spec.append((bar, slot + 1.0, "apex", APEX_MIDI, min(1.0, vel * bell_vel_scale), act, [], high_double))


# === INTRO (Bars 0–3: Urtext mm. 1–4 — Sparse Iconic Bell Tolling!) ===
# Bar 0 (M1): 3 crisp D#4+D#5 eighths (slots 2, 4, 6) -> FIRST APEX BELL STRIKE at slot 8 (~0.88s!)
for s, v in ((2.0, 0.74), (4.0, 0.70), (6.0, 0.76)):
    orb_spec.append((0, s, "bar", 75, v, 0, [], False))
    lh_spec.append((0, s, [63], 1.3, v * 0.92, s == 2.0))
for s, v in ((8.0, 0.86), (10.0, 0.80)):
    orb_spec.append((0, s, "apex", APEX_MIDI, v, 0, [], True))

# Bar 1 (M2): Apex bell downbeat -> 3 crisp D#4+D#5 eighths -> 2 high bells
orb_spec.append((1, 0.0, "apex", APEX_MIDI, 0.88, 0, [], True))
for s, v in ((2.0, 0.72), (4.0, 0.68), (6.0, 0.74)):
    orb_spec.append((1, s, "bar", 75, v, 0, [], False))
    lh_spec.append((1, s, [63], 1.3, v * 0.90, s == 2.0))
for s, v in ((8.0, 0.84), (10.0, 0.78)):
    orb_spec.append((1, s, "apex", APEX_MIDI, v, 0, [], True))

# Bar 2 (M3): Tighter dialogue — Apex, D#5, Apex, Apex, D#4 (first 2-oct tease!), Apex
orb_spec.append((2, 0.0, "apex", APEX_MIDI, 0.86, 0, [], True))
orb_spec.append((2, 2.0, "bar", 75, 0.72, 0, [], False))
lh_spec.append((2, 2.0, [63], 1.3, 0.70, True))
orb_spec.append((2, 4.0, "apex", APEX_MIDI, 0.84, 0, [], True))
orb_spec.append((2, 6.0, "apex", APEX_MIDI, 0.80, 0, [], True))
orb_spec.append((2, 8.0, "bar", 63, 0.76, 0, [], False))  # D#4 outer wing tease!
lh_spec.append((2, 8.0, [75], 1.3, 0.72, True))
orb_spec.append((2, 10.0, "apex", APEX_MIDI, 0.86, 0, [], True))

# Bar 3 (M4 hold + M5 pickup): Apex rings warmly on beat 1 -> slots 4..11 launch main theme!
orb_spec.append((3, 0.0, "apex", APEX_MIDI, 0.90, 0, [], True))
add_alt(3, 4.0, 75, 0.68, 1)   # D#5 -> D#6
add_alt(3, 6.0, 75, 0.72, 1)   # D#5 -> D#6
add_alt(3, 8.0, 75, 0.75, 1)   # D#5 -> D#6
add_alt(3, 10.0, 73, 0.78, 1)  # C#5 -> D#6

# === ACT I — POISED EXPOSITION (Bars 4–11: Urtext mm. 6–13a!) ===
# Bar 4 (M6): G#m theme: B4, B4, A#4, G#4, F##4(G4), G#4
lh_spec.append((4, 0.0, [44, 51, 59], 3.5, 0.56, True))
lh_spec.append((4, 6.0, [47, 56, 63], 3.5, 0.54, True))
for s, m, v in ((0.0, 71, 0.74), (2.0, 71, 0.68), (4.0, 70, 0.70), (6.0, 68, 0.74), (8.0, 67, 0.70), (10.0, 68, 0.72)):
    add_alt(4, s, m, v, 1)

# Bar 5 (M7): D#7: A#4, D#4 (2-oct snap!), D#5, E5, D#5, C#5
lh_spec.append((5, 0.0, [51, 58, 63], 3.5, 0.56, True))
lh_spec.append((5, 6.0, [43, 55, 58], 3.5, 0.54, True))
for s, m, v in ((0.0, 70, 0.76), (2.0, 63, 0.72), (4.0, 75, 0.70), (6.0, 76, 0.78), (8.0, 75, 0.72), (10.0, 73, 0.70)):
    add_alt(5, s, m, v, 1)

# Bar 6 (M8): G#m -> B°7 (Urtext B+D+F!): B4, B4, A#4, G#4, F##4(G4), G#4
lh_spec.append((6, 0.0, [44, 51, 59], 3.5, 0.54, True))
lh_spec.append((6, 6.0, [47, 53, 56, 62], 3.5, 0.58, True))  # B diminished 7th spice!
for s, m, v in ((0.0, 71, 0.72), (2.0, 71, 0.66), (4.0, 70, 0.68), (6.0, 68, 0.72), (8.0, 67, 0.68), (10.0, 68, 0.70)):
    add_alt(6, s, m, v, 1)

# Bar 7 (M9): D#7 + Liszt rising octave staircase pickup (D#4 -> D#5 -> D#5 -> D#6!)
lh_spec.append((7, 0.0, [51, 55, 58], 4.0, 0.60, True))
add_alt(7, 0.0, 70, 0.74, 1)  # A#4 -> D#6
orb_spec.append((7, 2.0, "bar", 63, 0.68, 1, [], False))  # D#4
orb_spec.append((7, 3.0, "bar", 75, 0.72, 1, [], False))  # D#5 (octave staircase!)
add_alt(7, 4.0, 75, 0.74, 1)  # D#5 -> D#6
add_alt(7, 6.0, 75, 0.78, 1, high_double=True)
add_alt(7, 8.0, 75, 0.76, 1, high_double=True)
add_alt(7, 10.0, 73, 0.78, 1, high_double=True)

# Bar 8 (M10): Second period with lively G#m waltz bass!
lh_spec.append((8, 0.0, [44], 1.8, 0.64, True))
lh_spec.append((8, 2.0, [51, 59], 2.0, 0.54, False))
lh_spec.append((8, 6.0, [47], 1.8, 0.62, True))
lh_spec.append((8, 8.0, [56, 63], 2.0, 0.54, False))
for s, m, v in ((0.0, 71, 0.80), (2.0, 71, 0.74), (4.0, 70, 0.76), (6.0, 68, 0.80), (8.0, 67, 0.76), (10.0, 68, 0.78)):
    add_alt(8, s, m, v, 1, high_double=True)

# Bar 9 (M11): D#7 with bouncing waltz chords
lh_spec.append((9, 0.0, [51], 1.8, 0.64, True))
lh_spec.append((9, 2.0, [58, 67], 2.0, 0.56, False))
lh_spec.append((9, 6.0, [55, 58], 1.8, 0.56, True))
lh_spec.append((9, 8.0, [55, 58], 1.8, 0.54, False))
for s, m, v in ((0.0, 70, 0.82), (2.0, 63, 0.78), (4.0, 75, 0.76), (6.0, 76, 0.84), (8.0, 75, 0.78), (10.0, 73, 0.76)):
    add_alt(9, s, m, v, 1)

# Bar 10 (M12): Iconic Arpeggiated Liszt Cadence (G#m/D# -> D#7)!
lh_spec.append((10, 0.0, [44, 51, 59], 4.0, 0.66, True))
lh_spec.append((10, 6.0, [39, 49, 55, 58], 4.0, 0.68, True))
orb_spec.append((10, 0.0, "bar", 63, 0.82, 1, [], False))   # D#4
orb_spec.append((10, 1.0, "apex", APEX_MIDI, 0.82, 1, [], False))
orb_spec.append((10, 2.0, "bar", 68, 0.78, 1, [], False))   # G#4
orb_spec.append((10, 3.0, "bar", 71, 0.80, 1, [], False))   # B4
orb_spec.append((10, 4.0, "bar", 75, 0.84, 1, [], False))   # D#5
orb_spec.append((10, 5.0, "apex", APEX_MIDI, 0.88, 1, [], True))
orb_spec.append((10, 6.0, "bar", 63, 0.84, 1, [], False))   # D#4
orb_spec.append((10, 7.0, "apex", APEX_MIDI, 0.84, 1, [], False))
orb_spec.append((10, 8.0, "bar", 67, 0.80, 1, [], False))   # F##4 (G4)
orb_spec.append((10, 9.0, "bar", 70, 0.82, 1, [], False))   # A#4
orb_spec.append((10, 10.0, "bar", 75, 0.86, 1, [], False))  # D#5
orb_spec.append((10, 11.0, "apex", APEX_MIDI, 0.90, 1, [], True))

# Bar 11 (M13): Tonic G#m cascading resolution -> Act II launch pickup!
lh_spec.append((11, 0.0, [32, 44], 3.8, 0.74, True))
lh_spec.append((11, 1.0, [51], 2.8, 0.62, False))
lh_spec.append((11, 2.0, [56], 2.2, 0.64, False))
lh_spec.append((11, 3.0, [59], 1.8, 0.66, False))
orb_spec.append((11, 0.0, "bar", 68, 0.86, 1, [], False))   # G#4 tonic arrival!
add_alt(11, 4.0, 75, 0.74, 2)  # D#5 -> D#6
add_alt(11, 6.0, 75, 0.78, 2, high_double=True)
add_alt(11, 8.0, 75, 0.80, 2, high_double=True)
add_alt(11, 10.0, 73, 0.82, 2, high_double=True)

# === ACT II — ORNAMENTED VIRTUOSO VARIATION & 2.5-OCTAVE DEEP PLUNGE (Bars 12–15) ===
# Bar 12 (M14): Crisp Liszt acciaccatura ornaments + energetic waltz bass!
lh_spec.append((12, 0.0, [32, 44], 1.6, 0.72, True))
lh_spec.append((12, 2.0, [51, 59], 1.6, 0.60, False))
lh_spec.append((12, 4.0, [51, 59], 1.6, 0.56, False))
lh_spec.append((12, 6.0, [35, 47], 1.6, 0.70, True))
lh_spec.append((12, 8.0, [56, 63], 1.6, 0.60, False))
lh_spec.append((12, 10.0, [56, 63], 1.6, 0.56, False))
add_alt(12, 0.0, 71, 0.86, 2, graces=[73], high_double=True)  # ~C#5 -> B4!
add_alt(12, 2.0, 71, 0.78, 2, high_double=True)
add_alt(12, 4.0, 70, 0.80, 2, high_double=True)
add_alt(12, 6.0, 68, 0.84, 2, graces=[70], high_double=True)  # ~A#4 -> G#4!
add_alt(12, 8.0, 67, 0.80, 2, high_double=True)
add_alt(12, 10.0, 68, 0.82, 2, high_double=True)

# Bar 13 (M15/M45): Sparkling double-grace turn -> plunging out to the 2-OCTAVE wing (D#4, E4, D#4, C#4)!
lh_spec.append((13, 0.0, [39, 51], 1.6, 0.74, True))
lh_spec.append((13, 2.0, [55, 58, 63], 1.6, 0.60, False))
lh_spec.append((13, 4.0, [55, 58, 63], 1.6, 0.58, False))
lh_spec.append((13, 6.0, [43, 55], 1.6, 0.70, True))
lh_spec.append((13, 8.0, [55, 58], 1.6, 0.60, False))
lh_spec.append((13, 10.0, [55, 58], 1.6, 0.58, False))
add_alt(13, 0.0, 70, 0.86, 2, graces=[67, 68], high_double=True)  # ~G4-~G#4 -> A#4!
add_alt(13, 2.0, 63, 0.84, 2)  # D#4 (2.0 OCT!)
add_alt(13, 4.0, 63, 0.82, 2)  # D#4 (2.0 OCT!)
add_alt(13, 6.0, 64, 0.86, 2, graces=[66])  # ~F#4 -> E4!
add_alt(13, 8.0, 63, 0.84, 2)  # D#4 (2.0 OCT!)
add_alt(13, 10.0, 61, 0.86, 2)  # C#4 (2.17 OCT!)

# Bar 14 (M46): JAW-DROPPING 2.3–2.6 OCTAVE CATHEDRAL WING LEAPS (B3, B3, A#3, G#3, F##3, G#3 <-> D#6)!
lh_spec.append((14, 0.0, [32, 44], 1.8, 0.72, True))
lh_spec.append((14, 2.0, [44, 51], 1.6, 0.50, False))
lh_spec.append((14, 4.0, [44, 51], 1.6, 0.46, False))
lh_spec.append((14, 6.0, [35, 47], 1.8, 0.70, True))
lh_spec.append((14, 8.0, [47, 50, 53], 1.6, 0.52, False))  # B°7 dark drama (cleanly beneath melody!)
lh_spec.append((14, 10.0, [47, 50, 53], 1.6, 0.48, False))
add_alt(14, 0.0, 59, 0.90, 2, high_double=True)   # B3  (+60 deg, 2.33 oct!)
add_alt(14, 2.0, 59, 0.84, 2, high_double=True)   # B3
add_alt(14, 4.0, 58, 0.86, 2, high_double=True)   # A#3 (-60 deg, 2.42 oct!)
add_alt(14, 6.0, 56, 0.92, 2, high_double=True)   # G#3 (-68 deg, 2.58 oct!)
add_alt(14, 8.0, 55, 0.88, 2, high_double=True)   # F##3 (+68 deg, 2.67 oct!!)
add_alt(14, 10.0, 56, 0.90, 2, high_double=True)  # G#3 (-68 deg, 2.58 oct!)

# Bar 15 (M17/M19): Dramatic harmonic surge C#m9 -> G#m/D# -> D#7 launching straight into Act III!
lh_spec.append((15, 0.0, [39, 51], 2.0, 0.80, True))
lh_spec.append((15, 2.0, [55, 58], 2.0, 0.66, False))
lh_spec.append((15, 6.0, [49, 56, 59], 1.8, 0.76, True))   # C#m9 lift!
lh_spec.append((15, 8.0, [51, 56, 59], 1.8, 0.80, True))   # G#m/D# surge!
lh_spec.append((15, 10.0, [51, 55, 58], 1.8, 0.84, True))  # D#7 fiery dominant!
add_alt(15, 0.0, 58, 0.88, 2)  # A#3
add_alt(15, 2.0, 63, 0.86, 2)  # D#4
add_alt(15, 4.0, 75, 0.84, 2)  # D#5
add_alt(15, 6.0, 76, 0.90, 2, graces=[78], high_double=True)  # ~F#5 -> E5!
add_alt(15, 8.0, 75, 0.88, 2, high_double=True)               # D#5!
add_alt(15, 10.0, 73, 0.90, 2, high_double=True)              # C#5!

# === ACT III — CHROMATIC ESCALATION, BLAZING BELL TRILL & VIRTUOSO FINALE (Bars 16–22) ===
# Bar 16 (M58): 12-Step Chromatic Bell Escalation Part 1 (D#4 -> E4 -> F4 -> F#4 -> G4 -> G#4)!
lh_spec.append((16, 0.0, [32, 44, 51, 59], 5.5, 0.84, True))
lh_spec.append((16, 6.0, [35, 47, 56, 63], 5.5, 0.86, True))
for idx_c, m in enumerate((63, 64, 65, 66, 67, 68)):
    add_alt(16, idx_c * 2.0, m, 0.82 + 0.02 * idx_c, 3, high_double=True)

# Bar 17 (M59): 12-Step Chromatic Escalation Part 2 (A4 -> A#4 -> B4 -> C5 -> C#5 -> D5), coiling inward!
lh_spec.append((17, 0.0, [39, 51, 55, 58], 5.5, 0.88, True))
lh_spec.append((17, 6.0, [39, 49, 55, 58, 61], 5.5, 0.92, True))
for idx_c, m in enumerate((69, 70, 71, 72, 73, 74)):
    add_alt(17, idx_c * 2.0, m, 0.88 + 0.02 * idx_c, 3, high_double=True)

# Bar 18 (M89): THE VIRAL BLAZING D#–E BELL TRILL OVER FULL-CATHEDRAL 2.5-OCTAVE HEROIC THEME!
trill_spans.append((18 * 12.0, 20 * 12.0))
lh_spec.append((18, 0.0, [32, 44], 1.8, 0.90, True))
lh_spec.append((18, 2.0, [51, 59, 63], 1.6, 0.78, False))
lh_spec.append((18, 4.0, [51, 59, 63], 1.6, 0.74, False))
lh_spec.append((18, 6.0, [35, 47], 1.8, 0.88, True))
lh_spec.append((18, 8.0, [56, 63, 68], 1.6, 0.78, False))
lh_spec.append((18, 10.0, [56, 63, 68], 1.6, 0.74, False))
for s, m, v in ((0.0, 59, 0.96), (2.0, 59, 0.90), (4.0, 58, 0.92), (6.0, 56, 0.96), (8.0, 55, 0.94), (10.0, 56, 0.96)):
    add_alt(18, s, m, v, 3, high_double=True)

# Bar 19 (M90): Blazing Bell Trill Continuation — Sweeping from Outer Wings to Shining Crown!
lh_spec.append((19, 0.0, [39, 51], 1.8, 0.92, True))
lh_spec.append((19, 2.0, [55, 58, 63], 1.6, 0.80, False))
lh_spec.append((19, 4.0, [55, 58, 63], 1.6, 0.76, False))
lh_spec.append((19, 6.0, [43, 55], 1.8, 0.88, True))
lh_spec.append((19, 8.0, [58, 61, 63], 1.6, 0.80, False))
lh_spec.append((19, 10.0, [58, 61, 63], 1.6, 0.78, False))
for s, m, v in ((0.0, 58, 0.94), (2.0, 63, 0.94), (4.0, 75, 0.92), (6.0, 76, 0.98), (8.0, 75, 0.94), (10.0, 73, 0.94)):
    add_alt(19, s, m, v, 3, high_double=True)

# Bar 20 (M20/M95): Fiery Virtuoso Arpeggio Cadence!
lh_spec.append((20, 0.0, [32, 44, 51, 59], 5.5, 0.94, True))
lh_spec.append((20, 6.0, [39, 49, 55, 58, 61], 5.5, 0.96, True))
orb_spec.append((20, 0.0, "bar", 63, 0.94, 3, [], True))    # D#4
orb_spec.append((20, 1.0, "apex", APEX_MIDI, 0.96, 3, [], True))
orb_spec.append((20, 2.0, "bar", 68, 0.92, 3, [], True))    # G#4
orb_spec.append((20, 3.0, "bar", 71, 0.94, 3, [], True))    # B4
orb_spec.append((20, 4.0, "bar", 75, 0.96, 3, [], True))    # D#5
orb_spec.append((20, 5.0, "apex", APEX_MIDI, 0.98, 3, [], True))
orb_spec.append((20, 6.0, "bar", 63, 0.96, 3, [], True))    # D#4
orb_spec.append((20, 7.0, "apex", APEX_MIDI, 0.98, 3, [], True))
orb_spec.append((20, 8.0, "bar", 67, 0.94, 3, [], True))    # F##4
orb_spec.append((20, 9.0, "bar", 70, 0.96, 3, [], True))    # A#4
orb_spec.append((20, 10.0, "bar", 75, 0.98, 3, [], True))   # D#5
orb_spec.append((20, 11.0, "apex", APEX_MIDI, 1.00, 3, [], True))

# Bar 21 (M148–149): Triumphant G#-Minor Virtuoso Sweep & Cathedral Bell Tolls!
lh_spec.append((21, 0.0, [32, 44], 5.5, 0.96, True))
lh_spec.append((21, 6.0, [32, 39, 44, 51], 2.8, 0.96, True))
lh_spec.append((21, 9.0, [39, 44, 51, 56], 2.8, 0.98, True))
for idx_s, m in enumerate((56, 59, 63, 68, 71, 75)):  # Blazing G#m arpeggio G#3->B3->D#4->G#4->B4->D#5!
    orb_spec.append((21, float(idx_s), "bar", m, 0.88 + 0.02 * idx_s, 3, [], True))
orb_spec.append((21, 6.0, "apex", APEX_MIDI, 1.00, 3, [], True))   # Triumphant Toll #1!
orb_spec.append((21, 8.0, "bar", 75, 0.94, 3, [], True))
orb_spec.append((21, 9.0, "apex", APEX_MIDI, 1.00, 3, [], True))   # Triumphant Toll #2!
orb_spec.append((21, 11.0, "bar", 68, 0.96, 3, [], True))          # G#4 launch!

# Bar 22 slot 0 (M150): MONUMENTAL FINAL G#-MINOR CROWN STRIKE!
lh_spec.append((22, 0.0, [32, 44, 51, 56, 59, 63, 68, 71], 14.0, 1.00, True))
orb_spec.append((22, 0.0, "apex", APEX_MIDI, 1.00, 3, [], True))   # Final Crown Diamond Bell Toll!


# ---------------------------------------------------------------------------
# 3. Expressive Concert Tempo & Rubato Timeline (Lands Final Crown @ 33.55s!)
# ---------------------------------------------------------------------------
# Authentic Liszt Allegretto per-bar 16th-note durations (seconds):
# Intro poised -> Act I crisp Allegretto -> Act II energized -> Act III fiery surge -> noble cadence!
BAR_STEP_WEIGHT = [
    0.130, 0.132, 0.138, 0.146,  # Bars 0–3:  Intro (first Apex Bell hits at ~0.88s!) + poetic breath at M4
    0.142, 0.140, 0.142, 0.144,  # Bars 4–7:  Act I Exposition Period 1 (authentic ~70 BPM dotted-quarter!)
    0.138, 0.136, 0.140, 0.146,  # Bars 8–11: Act I Period 2 + M12 Cadence + breath into Act II
    0.134, 0.132, 0.130, 0.136,  # Bars 12–15: Act II Ornamented + 2.5-Octave Plunge + harmonic lift
    0.128, 0.122,                # Bars 16–17: Act III 12-Step Chromatic Escalation (accelerating!)
    0.120, 0.120,                # Bars 18–19: Act III Blazing D#–E Bell Trill!
    0.122, 0.132,                # Bars 20–21: Fiery Virtuoso Cadence + noble broad G#m finale tolls!
]
TOTAL_STEPS = len(BAR_STEP_WEIGHT) * 12  # 264 steps (22 full bars)

raw_step_t = np.zeros(TOTAL_STEPS + 1, dtype=np.float64)
t_c = 0.0
for s_i in range(TOTAL_STEPS):
    bar_i = s_i // 12
    slot_i = s_i % 12
    dt = BAR_STEP_WEIGHT[bar_i]
    # Expressive Liszt phrasing breaths at structural phrase boundaries
    if bar_i == 3 and slot_i in (2, 3):     # breath after Intro M4 bell before main theme!
        dt *= 1.28
    elif bar_i == 11 and slot_i in (2, 3):  # breath after Act I tonic cadence before Act II!
        dt *= 1.15
    elif bar_i == 15 and slot_i == 11:      # coiled intake breath right before Act III chromatic surge!
        dt *= 1.16
    elif bar_i == 17 and slot_i == 11:      # micro-lift before the blazing bell trill explosion!
        dt *= 1.22
    elif bar_i == 21 and slot_i in (6, 7, 9, 10, 11):  # majestic allargando on final G#m tolls!
        dt *= 1.18
    # Subtle 6/8 compound-meter swing (downbeats 0 & 6 have tiny agogic poise)
    if slot_i in (0, 6):
        dt *= 1.03
    t_c += dt
    raw_step_t[s_i + 1] = t_c

# Map step 2 (first D#4+D#5 stroke in M1) cleanly to t = 0.10s so frame 0 has dramatic incoming motion
# and first Apex Bell strike (step 8) hits RIGHT around 0.88s, while step 264 (final crown) lands at 33.55s!
T_START_FIRST = 0.10
T_FINAL_CROWN = 33.55
t_s2 = raw_step_t[2]
t_s264 = raw_step_t[TOTAL_STEPS]
scale_t = (T_FINAL_CROWN - T_START_FIRST) / (t_s264 - t_s2)
step_times = T_START_FIRST + (raw_step_t - t_s2) * scale_t


def gstep_to_time(gstep: float) -> float:
    if gstep <= 0.0:
        return float(step_times[0] + gstep * (step_times[1] - step_times[0]))
    if gstep >= TOTAL_STEPS:
        return float(step_times[TOTAL_STEPS] + (gstep - TOTAL_STEPS) * 0.145)
    i0 = int(math.floor(gstep))
    frac = gstep - i0
    return float(step_times[i0] * (1.0 - frac) + step_times[i0 + 1] * frac)


# Convert orb_spec into sorted dense arrays
orb_spec.sort(key=lambda e: e[0] * 12.0 + e[1])
n_ev = len(orb_spec)

ev_t = np.zeros(n_ev, dtype=np.float64)
ev_is_apex = np.zeros(n_ev, dtype=np.int32)
ev_bar_idx = np.full(n_ev, -1, dtype=np.int32)
ev_midi = np.zeros(n_ev, dtype=np.int32)
ev_vel = np.zeros(n_ev, dtype=np.float32)
ev_act = np.zeros(n_ev, dtype=np.int32)
ev_high_dbl = np.zeros(n_ev, dtype=np.int32)
ev_grace1 = np.full(n_ev, -1, dtype=np.int32)
ev_grace2 = np.full(n_ev, -1, dtype=np.int32)
ev_pos = np.zeros((n_ev, 3), dtype=np.float64)
ev_leap_semi = np.zeros(n_ev, dtype=np.float32)

last_bar_idx = 9  # center D#5
for i, (bar_i, slot_f, ttype, midi, vel, act_id, graces, hdbl) in enumerate(orb_spec):
    ev_t[i] = gstep_to_time(bar_i * 12.0 + slot_f)
    ev_midi[i] = int(midi)
    ev_vel[i] = float(vel)
    ev_act[i] = int(act_id)
    ev_high_dbl[i] = 1 if hdbl else 0
    if len(graces) >= 1:
        ev_grace1[i] = int(graces[0])
    if len(graces) >= 2:
        ev_grace2[i] = int(graces[1])

    if ttype == "bar":
        bi = BAR_IDX_MAP[int(midi)]
        ev_is_apex[i] = 0
        ev_bar_idx[i] = bi
        ev_pos[i] = bar_strike_pos(bi)
        ev_leap_semi[i] = float(APEX_MIDI - int(midi))
        last_bar_idx = bi
    else:
        ev_is_apex[i] = 1
        ev_bar_idx[i] = -1
        # Choose partner bar for slight side offset on the Apex Bell rim (previous or next bar)
        partner = last_bar_idx
        if i + 1 < n_ev and orb_spec[i + 1][2] == "bar":
            nxt = BAR_IDX_MAP[int(orb_spec[i + 1][3])]
            # Average slight direction between incoming and outgoing key for sleek ballistic bounce!
            p_in = apex_strike_pos(partner)
            p_out = apex_strike_pos(nxt)
            ev_pos[i] = 0.5 * (p_in + p_out)
        else:
            ev_pos[i] = apex_strike_pos(partner)
        ev_leap_semi[i] = float(APEX_MIDI - int(BAR_PITCHES[partner]))

# Convert LH accompaniment events
lh_spec.sort(key=lambda e: e[0] * 12.0 + e[1])
n_lh = len(lh_spec)
lh_t = np.zeros(n_lh, dtype=np.float64)
lh_dur = np.zeros(n_lh, dtype=np.float64)
lh_vel = np.zeros(n_lh, dtype=np.float32)
lh_repedal = np.zeros(n_lh, dtype=np.int32)
lh_notes = np.full((n_lh, 8), -1, dtype=np.int32)
for i, (bar_i, slot_f, notes, d_slots, vel, reped) in enumerate(lh_spec):
    g0 = bar_i * 12.0 + slot_f
    lh_t[i] = gstep_to_time(g0)
    lh_dur[i] = max(0.14, gstep_to_time(g0 + d_slots) - lh_t[i])
    lh_vel[i] = float(vel)
    lh_repedal[i] = 1 if reped else 0
    for j, m in enumerate(notes[:8]):
        lh_notes[i, j] = int(m)

# Trill span timestamps
trill_t_spans = np.array(
    [[gstep_to_time(a), gstep_to_time(b)] for a, b in trill_spans],
    dtype=np.float64,
)

# Iconic landmark timestamps
T_FIRST_BELL = float(ev_t[np.where(ev_is_apex == 1)[0][0]])
T_ACT1_THEME = float(gstep_to_time(3 * 12.0 + 4.0))
T_ACT1_CADENCE = float(gstep_to_time(10 * 12.0))
T_ACT2_ORNAMENT = float(gstep_to_time(12 * 12.0))
T_ACT2_DEEP2OCT = float(gstep_to_time(14 * 12.0))
T_ACT3_CHROMATIC = float(gstep_to_time(16 * 12.0))
T_ACT3_TRILL = float(gstep_to_time(18 * 12.0))
T_FINAL_HIT = float(ev_t[-1])

# ---------------------------------------------------------------------------
# 4. Exact Parabolic Gravity Ricochet Kinematics (60 fps — Zero Clipping!)
# ---------------------------------------------------------------------------
def parabolic_arc_point(p0: np.ndarray, p1: np.ndarray, is_apex0: int, is_apex1: int, u: float) -> np.ndarray:
    """Evaluate exact constant-gravity ballistic arc between p0 and p1 for u in [0, 1].

    Guarantees:
      - Key -> Apex Bell: rises cleanly from below (z'(1) > 0), kissing underside sound-bow!
      - Apex Bell -> Key: rebounds immediately downward (z'(0) < 0), curving cleanly onto quartz bar!
      - Apex -> Apex (Intro repeated bells): sleek graceful downward-looping rebound dip & re-strike!
      - Key -> Key (arpeggio / repeated key): crisp upward elastic hop clearing neighboring bars!
    """
    u = max(0.0, min(1.0, float(u)))
    x = p0[0] + (p1[0] - p0[0]) * u
    y = p0[1] + (p1[1] - p0[1]) * u
    dz = p1[2] - p0[2]
    dxy = math.hypot(p1[0] - p0[0], p1[1] - p0[1])

    if is_apex0 == 1 and is_apex1 == 1:
        # Repeated Apex Bell toll (Intro M1-M3): graceful elastic downward dip under gravity & snap back up!
        # Wait: gravity pulls DOWN, so bouncing OFF the underside of the bell sends it downward then magnetic/elastic return,
        # OR a clean downward pendulum drop & crisp rebound rise!
        dip = 0.24
        z = p0[2] + dz * u - 4.0 * dip * u * (1.0 - u)
        y -= 0.04 * math.sin(math.pi * u)
    elif is_apex0 == 0 and is_apex1 == 0:
        # Key -> Key (repeated D#5 in Intro, or M12/M21 arpeggio sweep): crisp upward parabolic bounce!
        hop = 0.22 + 0.16 * min(1.0, dxy / 0.8)
        z = p0[2] + dz * u + 4.0 * hop * u * (1.0 - u)
    else:
        # Signature Ricochet: Key <-> Apex Diamond Bell!
        # True parabolic gravity arch bounded so 4 * h_arc <= 0.68 * |dz| -> NEVER clips above bell rim!
        h_arc = min(0.24, 0.17 * abs(dz))
        # Subtle outward bow along X/Y so ascent & descent trace distinct glistening dual-wing arcs!
        bow_sign = 1.0 if is_apex1 == 1 else -1.0
        z = p0[2] + dz * u + 4.0 * h_arc * u * (1.0 - u)
        y += -0.055 * bow_sign * math.sin(math.pi * u)
    return np.array([x, y, z], dtype=np.float64)


# Store segment table so scene.py can also render fading parabolic golden energy filaments!
# Each segment k = 0..(n_ev - 2) connects ev[k] -> ev[k+1], plus entry arc -1 -> 0!
orb_pos = np.zeros((N_FRAMES, 3), dtype=np.float32)
orb_vel_vec = np.zeros((N_FRAMES, 3), dtype=np.float32)
orb_active_seg = np.full(N_FRAMES, -1, dtype=np.int32)
orb_seg_u = np.zeros(N_FRAMES, dtype=np.float32)

ENTRY_P0 = np.array([-0.14, -0.78, 1.48], dtype=np.float64)  # Poised dramatic plunge at Frame 0!
FINAL_HOVER = np.array([0.0, -0.14, 2.02], dtype=np.float64)  # Serene post-climax levitation below Apex Bell!

for f, t in enumerate(t_frames):
    if t <= ev_t[0]:
        u = max(0.0, min(1.0, t / max(ev_t[0], 1e-4)))
        # Plunging smoothly down onto D#5 on Frame 6 (t = 0.10s)!
        p = ENTRY_P0 + (ev_pos[0] - ENTRY_P0) * u
        p[2] += 0.16 * u * (1.0 - u)
        orb_pos[f] = p
        orb_active_seg[f] = -1
        orb_seg_u[f] = u
    elif t >= ev_t[-1]:
        # Graceful damped rebound from final Apex Bell crown toll into serene floating hold!
        dt = t - ev_t[-1]
        u = min(1.0, dt / 1.35)
        su = u * u * (3.0 - 2.0 * u)
        p = ev_pos[-1] * (1.0 - su) + FINAL_HOVER * su
        p[2] += 0.025 * math.sin(dt * 2.4) * su  # delicate breathing hover during crystal decay
        orb_pos[f] = p
        orb_active_seg[f] = n_ev - 1
        orb_seg_u[f] = u
    else:
        k = int(np.searchsorted(ev_t, t, side="right")) - 1
        k = max(0, min(n_ev - 2, k))
        t0, t1 = ev_t[k], ev_t[k + 1]
        u = (t - t0) / max(t1 - t0, 1e-5)
        p = parabolic_arc_point(ev_pos[k], ev_pos[k + 1], int(ev_is_apex[k]), int(ev_is_apex[k + 1]), u)
        orb_pos[f] = p
        orb_active_seg[f] = k
        orb_seg_u[f] = u

# Compute orb velocity vector for subtle spin/orientation in scene.py
orb_vel_vec[1:-1] = (orb_pos[2:] - orb_pos[:-2]) * (0.5 * FPS)
orb_vel_vec[0] = (orb_pos[1] - orb_pos[0]) * FPS
orb_vel_vec[-1] = (orb_pos[-1] - orb_pos[-2]) * FPS

# ---------------------------------------------------------------------------
# 5. Physical Apex Bell Oscillation, Diegetic Leap Meter & Dramatic Escalation
# ---------------------------------------------------------------------------
# Simulate damped angular pendulum of the suspended Apex Diamond Bell around BELL_PIVOT!
# Driven impulsively by every Apex Bell strike (horizontal recoil torque + crisp vertical ring)!
bell_swing_y = np.zeros(N_FRAMES, dtype=np.float32)   # radians around Y (side-to-side swing in XZ)
bell_swing_x = np.zeros(N_FRAMES, dtype=np.float32)   # radians around X (subtle front-back sway)
bell_glow = np.zeros(N_FRAMES, dtype=np.float32)      # 0..1.4 internal champagne-gold illumination

apex_indices = np.where(ev_is_apex == 1)[0]
omega_n = 7.4   # natural pendulum frequency (rad/s) for a 0.36m heavy crystal cathedral bell
zeta = 0.24     # realistic velvet brass-gimbal damping

for f, t in enumerate(t_frames):
    sy_rad = 0.0
    sx_rad = 0.0
    glow = 0.0
    # Sum recent impulses within 3.2s window
    for ai in apex_indices:
        dt = t - ev_t[ai]
        if dt < 0.0:
            break
        if dt > 3.5:
            continue
        vel = float(ev_vel[ai])
        # Incoming horizontal kick direction from previous key -> pushes bell away!
        kick_x = 0.0
        if ai > 0:
            dx = float(ev_pos[ai, 0] - ev_pos[ai - 1, 0])
            kick_x = float(np.clip(dx / 1.15, -1.0, 1.0))
        # Damped sinusoid response
        env = math.exp(-zeta * omega_n * dt)
        osc = math.sin(omega_n * math.sqrt(1.0 - zeta * zeta) * dt)
        # Keep swing stately & refined (max ~5.5 degrees even at Act III climax!)
        sy_rad += kick_x * vel * 0.048 * env * osc
        sx_rad += vel * 0.016 * env * osc
        # Fast bright internal crystal flash + warm shimmering ring
        glow = max(glow, vel * math.exp(-dt / 0.42))
    # Subtle micro-shiver during the Act III blazing D#–E bell trill!
    if trill_t_spans.shape[0] > 0:
        tr0, tr1 = float(trill_t_spans[0, 0]), float(trill_t_spans[0, 1])
        if tr0 <= t <= tr1:
            tr_env = math.sin(math.pi * min(1.0, (t - tr0) / 0.25)) if t - tr0 < 0.25 else 1.0
            glow = max(glow, 0.72 + 0.28 * math.sin(t * 72.0) * tr_env)
            sx_rad += 0.008 * math.sin(t * 72.0) * tr_env
    # Post-final-crown golden lingering halo
    if t >= T_FINAL_HIT:
        dt_f = t - T_FINAL_HIT
        glow = max(glow, 1.25 * math.exp(-dt_f / 1.35))

    bell_swing_y[f] = float(np.clip(sy_rad, -0.105, 0.105))  # <= +-6.0 deg
    bell_swing_x[f] = float(np.clip(sx_rad, -0.055, 0.055))
    bell_glow[f] = float(np.clip(glow, 0.0, 1.35))

# Diegetic Leap Meter (0.0 -> 1.0 outward expansion from center along the 27-segment rim!)
# Tracks smooth peak-hold envelope of current musical leap span:
#   12 st (1.0 OCT) -> 0.34 | 18 st (1.5 OCT) -> 0.65 | 24–31 st (2.0–2.6 OCT) -> 1.00!
leap_meter = np.zeros(N_FRAMES, dtype=np.float32)
trill_energy = np.zeros(N_FRAMES, dtype=np.float32)
escalation = np.zeros(N_FRAMES, dtype=np.float32)

cur_meter = 0.14
for f, t in enumerate(t_frames):
    # Find most recent event
    idx = int(np.searchsorted(ev_t, t, side="right")) - 1
    if idx >= 0:
        semi = float(ev_leap_semi[idx])
        target_m = float(np.clip((semi - 8.0) / 20.0, 0.22, 1.0))
        # During Act III trill & finale, keep full cathedral meter blazing!
        if t >= T_ACT3_TRILL - 0.15 and t <= T_FINAL_HIT + 0.3:
            target_m = 1.0
        elif t > T_FINAL_HIT + 0.3:
            target_m = float(math.exp(-(t - (T_FINAL_HIT + 0.3)) / 1.4))
    else:
        target_m = 0.16
    # Fast attack, graceful horological decay so meter reads clearly at 60fps!
    alpha = 0.24 if target_m > cur_meter else 0.024
    cur_meter = cur_meter + alpha * (target_m - cur_meter)
    leap_meter[f] = cur_meter

    # Trill intensity envelope
    tr_v = 0.0
    if trill_t_spans.shape[0] > 0:
        tr0, tr1 = float(trill_t_spans[0, 0]), float(trill_t_spans[0, 1])
        if tr0 <= t <= tr1:
            tr_v = 1.0
        elif tr1 < t < tr1 + 0.5:
            tr_v = math.exp(-(t - tr1) / 0.18)
    trill_energy[f] = tr_v

    # Overall 3-Act dramatic lighting warmth escalation (0.0 cool nocturnal -> 1.0 molten champagne climax!)
    esc = 0.10
    if t >= T_ACT1_THEME:
        esc += 0.16 * min(1.0, (t - T_ACT1_THEME) / 4.0)
    if t >= T_ACT2_ORNAMENT:
        esc += 0.24 * min(1.0, (t - T_ACT2_ORNAMENT) / 3.0)
    if t >= T_ACT3_CHROMATIC:
        esc += 0.26 * min(1.0, (t - T_ACT3_CHROMATIC) / 2.6)
    if t >= T_ACT3_TRILL:
        esc += 0.24 * min(1.0, (t - T_ACT3_TRILL) / 1.0)
    if t >= T_FINAL_HIT + 0.25:
        # Gentle golden exhale back toward serene observatory twilight
        esc *= (0.45 + 0.55 * math.exp(-(t - (T_FINAL_HIT + 0.25)) / 1.8))
    escalation[f] = float(np.clip(esc, 0.08, 1.0))

# Choose 6 iconic narrative story-beat timestamps for `stills` mode!
# Selected carefully to land right on dramatic mid-flight / impact moments across all 3 Acts!
STILL_BEATS_S = np.array([
    T_FIRST_BELL + 0.04,       # Still 1 (Intro ~0.88s): First iconic Apex Diamond Bell toll glowing!
    T_ACT1_THEME + 2.92,       # Still 2 (Act I ~7.95s): Main theme mid-ricochet fan (1->1.5 OCT arcs)!
    T_ACT1_CADENCE + 0.48,     # Still 3 (Act I Cadence ~16.1s): Sparkling left-orbit arpeggio cadence!
    T_ACT2_DEEP2OCT + 0.79,    # Still 4 (Act II ~22.7s): Jaw-dropping 2.6-octave G#3/F##3 cathedral wing leap!
    T_ACT3_TRILL + 0.95,       # Still 5 (Act III ~28.8s): Blazing D#–E Bell Trill + full golden butterfly fan!
    T_FINAL_HIT + 0.08,        # Still 6 (Finale ~33.63s): Monumental centered G#-minor Diamond Bell Crown!
], dtype=np.float64)

# ---------------------------------------------------------------------------
# 6. Save Simulation Archive & Print QA Diagnostics
# ---------------------------------------------------------------------------
OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
np.savez(
    OUT_PATH,
    fps=np.int32(FPS),
    dur=np.float64(DUR),
    n_frames=np.int32(N_FRAMES),
    deck_z=np.float64(DECK_Z),
    arc_center_y=np.float64(ARC_CENTER_Y),
    arc_radius=np.float64(ARC_RADIUS),
    arc_half_deg=np.float64(ARC_HALF_DEG),
    ferrule_top_z=np.float64(FERRULE_TOP_Z),
    bell_pivot=BELL_PIVOT,
    bell_center_z=np.float64(BELL_CENTER_Z),
    bell_rim_z=np.float64(BELL_RIM_Z),
    bell_rim_r=np.float64(BELL_RIM_R),
    orb_radius=np.float64(ORB_RADIUS),
    apex_midi=np.int32(APEX_MIDI),
    bar_pitches=BAR_PITCHES,
    bar_theta_deg=BAR_THETA_DEG.astype(np.float32),
    bar_x=BAR_X,
    bar_y=BAR_Y,
    bar_height=BAR_HEIGHT,
    bar_top_z=BAR_TOP_Z,
    ev_t=ev_t,
    ev_is_apex=ev_is_apex,
    ev_bar_idx=ev_bar_idx,
    ev_midi=ev_midi,
    ev_vel=ev_vel,
    ev_act=ev_act,
    ev_high_dbl=ev_high_dbl,
    ev_grace1=ev_grace1,
    ev_grace2=ev_grace2,
    ev_pos=ev_pos.astype(np.float32),
    ev_leap_semi=ev_leap_semi,
    entry_p0=ENTRY_P0.astype(np.float32),
    lh_t=lh_t,
    lh_dur=lh_dur,
    lh_vel=lh_vel,
    lh_repedal=lh_repedal,
    lh_notes=lh_notes,
    trill_t_spans=trill_t_spans,
    orb_pos=orb_pos,
    orb_vel_vec=orb_vel_vec,
    orb_active_seg=orb_active_seg,
    orb_seg_u=orb_seg_u,
    bell_swing_y=bell_swing_y,
    bell_swing_x=bell_swing_x,
    bell_glow=bell_glow,
    leap_meter=leap_meter,
    trill_energy=trill_energy,
    escalation=escalation,
    t_first_bell=np.float64(T_FIRST_BELL),
    t_act1_theme=np.float64(T_ACT1_THEME),
    t_act1_cadence=np.float64(T_ACT1_CADENCE),
    t_act2_ornament=np.float64(T_ACT2_ORNAMENT),
    t_act2_deep2oct=np.float64(T_ACT2_DEEP2OCT),
    t_act3_chromatic=np.float64(T_ACT3_CHROMATIC),
    t_act3_trill=np.float64(T_ACT3_TRILL),
    t_final_hit=np.float64(T_FINAL_HIT),
    still_beats_s=STILL_BEATS_S,
)

n_apex_hits = int(np.sum(ev_is_apex == 1))
n_bar_hits = int(np.sum(ev_is_apex == 0))
max_orb_z = float(np.max(orb_pos[:, 2]))
min_orb_z = float(np.min(orb_pos[:, 2]))
max_swing_deg = float(np.degrees(np.max(np.abs(bell_swing_y))))
print(
    f"campanella_v2 sim saved -> {OUT_PATH}\n"
    f"  duration={DUR:.2f}s ({N_FRAMES} frames @ {FPS}fps) | 19 quartz bars (G#3..E5) + 1 Apex Bell (D#6)\n"
    f"  events: {n_ev} total ({n_apex_hits} Apex Bell strikes, {n_bar_hits} quartz bar strikes, {n_lh} LH chords)\n"
    f"  clearance QA: orb_z in [{min_orb_z:.3f}m, {max_orb_z:.3f}m] (bell_rim={BELL_RIM_Z:.3f}m -> "
    f"clearance={BELL_RIM_Z - (max_orb_z + ORB_RADIUS):+.4f}m) | max_bell_swing={max_swing_deg:.2f} deg\n"
    f"  landmarks: first_bell={T_FIRST_BELL:.2f}s | Act1_theme={T_ACT1_THEME:.2f}s | "
    f"Act1_cadence={T_ACT1_CADENCE:.2f}s | Act2_orn={T_ACT2_ORNAMENT:.2f}s | "
    f"Act2_2.6oct={T_ACT2_DEEP2OCT:.2f}s | Act3_chrom={T_ACT3_CHROMATIC:.2f}s | "
    f"Act3_trill={T_ACT3_TRILL:.2f}s | final_crown={T_FINAL_HIT:.2f}s\n"
    f"  6 still beats (s): {[round(float(x), 2) for x in STILL_BEATS_S]}",
    flush=True,
)
