"""Broadcast/ASMR escalating concert orchestra & optical-crystal shatter audio renderer for
`mountain_king_v2` (Edvard Grieg — *In the Hall of the Mountain King*, Peer Gynt Op. 46 No. 4, 1875 PD).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Escalating 7-Layer Acoustic Architecture (frame-exact to `sim.npz` accelerando & shatter events, loop_wrap=False):
  1. Stealth Foundation (Pass 1..6): 24-bit Stereo VSCO2 Bass Marimba (exact roots.json pitch!) +
     Dry FluidSynth Pizzicato Strings (GM 45) + Felt Steinway Model D (GM 0, felt_warmth=True).
  2. Concert Harp & Grand Expansion (Pass 2..6): 3D Stereo-Panned Orchestral Concert Harp (GM 46) +
     Bright Steinway Model D Concert Grand (GM 0) with escalating octaves & Urtext rhythmic chords.
  3. Orchestral Surge (Pass 3..6): Tight Spiccato Strings Ensemble (GM 48) + Orchestral Timpani (GM 47) +
     Celesta (GM 8) + 24-bit Stereo VCSL Handchimes halo on accented melodic crests.
  4. Heroic Brass & Sparkling Crown (Pass 4..6): French Horns (GM 60) harmonic stabs +
     24-bit Stereo VSCO2 Glockenspiel (Pass 5..6) + Tubular Bells (GM 14) on the Cathedral Finale Slam!
  5. Tactile Bounce & Near-Miss ASMR Foley: Orb-on-crystal micro-clinks synced to every Grieg note,
     felt hammer thumps on bass beats, and razor-sharp brass-gate zings on Pass 4 near-miss grazes!
  6. Modal Crystal-Ring Shatter Cascades (6 escalating breaks!): Tuned B-minor/F#-major crystal fracture
     bursts + velvet sub-bass impact booms + brushed-brass gimbal shimmer + frame-synced 3D shard-on-obsidian
     plinth bounce clinks driven directly by `shard_bounce_t` from `sim.npz`!
  7. Crystal Vault True-Stereo Convolution Reverb (26 ms pre-delay + Abbey Road EQ) + iPhone-first
     two-pass LINEAR loudnorm (-14.0 LUFS / -1.0 dBTP, 24-bit / 48 kHz WAV).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import studio_audio as sa  # noqa: E402

SIM_PATH = Path(sys.argv[1])
OUT_WAV = Path(sys.argv[2])

d = np.load(SIM_PATH)
DUR = float(d["dur"])
VAULT_CENTER = d["vault_center"]
RING_RADII = d["ring_radii"]
T_BREAK = d["t_break"]
PASS_START_T = d["pass_start_t"]

MEL_T = d["mel_t"]
MEL_MIDI = d["mel_midi"]
MEL_DUR = d["mel_dur"]
MEL_VEL = d["mel_vel"]
MEL_PASS = d["mel_pass"]
MEL_SLOT = d["mel_slot"]
MEL_KIND = d["mel_chord_kind"]
MEL_HIT_POS = d["mel_hit_pos"]
MEL_NEARMISS = d["mel_is_nearmiss"]

BASS_T = d["bass_t"]
BASS_MIDI = d["bass_midi"]
BASS_DUR = d["bass_dur"]
BASS_VEL = d["bass_vel"]
BASS_PASS = d["bass_pass"]

SHARD_BOUNCE_T = d["shard_bounce_t"]
SHARD_BOUNCE_X = d["shard_bounce_x"]
SHARD_BOUNCE_VEL = d["shard_bounce_vel"]
SHARD_BOUNCE_RING = d["shard_bounce_ring"]

TAIL_S = 4.2
TOTAL_STEM_DUR = DUR + TAIL_S
N_MEL = len(MEL_T)
N_BASS = len(BASS_T)

print(f"[mountain_king_v2/sound] Building 7-layer escalating Grieg orchestra + crystal shatters ({DUR:.2f}s)...", flush=True)


def _pan_from_x(x: float, max_r: float = 1.18, spread: float = 0.68) -> float:
    return float(np.clip((x / max(max_r, 0.25)) * spread, -spread, spread))


# ---------------------------------------------------------------------------
# 1. Build Exact Dry FluidSynth MIDI Event Lists for Each Orchestral Section
# ---------------------------------------------------------------------------
pizz_notes: list[tuple[float, float, int, int]] = []
felt_piano_notes: list[tuple[float, float, int, int]] = []
grand_piano_notes: list[tuple[float, float, int, int]] = []
grand_pedal: list[tuple[float, int]] = [(0.0, 0)]
harp_notes: list[tuple[float, float, int, int]] = []
harp_pans: list[tuple[float, float]] = []
celesta_notes: list[tuple[float, float, int, int]] = []
celesta_pans: list[tuple[float, float]] = []
strings_notes: list[tuple[float, float, int, int]] = []
brass_notes: list[tuple[float, float, int, int]] = []
timpani_notes: list[tuple[float, float, int, int]] = []
tubular_notes: list[tuple[float, float, int, int]] = []

# A) Bass Ostinato across all 6 passes (B-F#-D-A / F#-C#-D-A#!)
for j in range(N_BASS):
    t0 = float(BASS_T[j])
    m = int(BASS_MIDI[j])
    p = int(BASS_PASS[j])
    v = float(BASS_VEL[j])
    stac = min(0.24, max(0.08, float(BASS_DUR[j]) * 0.58))

    # Calibrated mobile-friendly escalation curve (rich intimate pp -> thunderous ff, ~11 LU linear LRA!)
    # Pass 1-4: Eerie cello/contrabass pizzicato pulse!
    if p <= 3:
        vp = int(np.clip(round((70 + 11 * p) * (0.48 + 0.52 * v)), 48, 108))
        pizz_notes.append((t0, stac + 0.06, m, vp))
        if p >= 1:
            pizz_notes.append((t0, stac + 0.05, m + 12, int(vp * (0.65 if p == 1 else 0.84))))

    # Pass 1-2: Rich warm felt piano low bass anchor (audible on iPhone speakers from Frame 1!)
    if p <= 1:
        vf = int(np.clip(round((68 + 14 * p) * (0.50 + 0.50 * v)), 46, 92))
        felt_piano_notes.append((t0, stac + 0.09, m, vf))
        felt_piano_notes.append((t0 + 0.004, stac + 0.07, m + 12, int(vf * (0.72 if p == 0 else 0.84))))

    # Pass 2-6: Crisp Steinway Model D Concert Grand bass octaves!
    if p >= 1:
        vg = int(np.clip(round((68 + 11 * p) * (0.52 + 0.48 * v)), 54, 122))
        grand_piano_notes.append((t0, stac + 0.08, m, vg))
        grand_piano_notes.append((t0 + 0.004, stac + 0.08, m + 12, int(vg * 0.90)))
        # Pass 3+: Add Grieg's driving harmonic fifth/triad chord punch in mid-low register!
        if p >= 2 and p <= 4:
            pc = m % 12
            if pc == 11:    # B minor
                ch = (47, 50, 54)
            elif pc == 2:   # D major (A-phrase m.4) or D aug (B-phrase m.6/8)
                ch = (50, 54, 58) if (p in (1, 3)) else (50, 54, 57)
            elif pc == 6:   # F# major (B-phrase) or Bm/F#
                ch = (49, 54, 58) if (p in (1, 3)) else (47, 50, 54)
            elif pc == 10:  # A# (F# major / D aug)
                ch = (46, 50, 54)
            else:
                ch = (m + 12, m + 19)
            vch = int(np.clip(round(vg * (0.58 + 0.07 * (p - 2))), 42, 106))
            for cm in ch:
                grand_piano_notes.append((t0, stac * 0.85, cm, vch))

    # Pass 2+: Concert Harp resonant bass pluck on strong beats
    if p >= 1 and (j % 2 == 0 or p >= 3):
        vh = int(np.clip(round((72 + 9 * p) * (0.50 + 0.50 * v)), 54, 114))
        harp_notes.append((t0, 0.78, m + 12, vh))

    # Pass 3+: Crisp Spiccato Orchestral Basses/Cellos
    if p >= 2:
        vs = int(np.clip(round((62 + 12 * (p - 2)) * (0.52 + 0.48 * v)), 50, 116))
        strings_notes.append((t0, min(0.16, stac * 0.78), m, vs))
        strings_notes.append((t0, min(0.16, stac * 0.78), m + 12, int(vs * 0.86)))

    # Pass 3+: Orchestral Timpani on strong beats (every downbeat in Pass 3, beats 1&3 in Pass 4, all beats Pass 5+!)
    if (p == 2 and j % 4 == 0) or (p == 3 and j % 2 == 0) or (p >= 4):
        vt = int(np.clip(round((58 + 16 * (p - 2)) * (0.55 + 0.45 * v)), 50, 122))
        tm = m if m >= 35 else (m + 12)
        if tm > 47:
            tm -= 12
        timpani_notes.append((t0, 0.42, tm, vt))

    # Pass 4+: Heroic French Horns punctuating beats 1 & 3!
    if p >= 3 and (j % 2 == 0 or p == 5):
        vb = int(np.clip(round((66 + 15 * (p - 3)) * (0.55 + 0.45 * v)), 56, 118))
        pc = m % 12
        if p in (1, 3):  # F# major / D aug
            bch = (54, 58, 61) if pc in (6, 1) else (50, 54, 58)
        else:            # B minor / F#7
            bch = (47, 50, 54) if pc != 6 else (49, 54, 58)
        for bm_n in bch:
            brass_notes.append((t0, min(0.22, stac * 0.95), bm_n, vb))

# B) Main Grieg Melody Across All 6 Passes + Iconic Crashing Coda!
for i in range(N_MEL):
    t0 = float(MEL_T[i])
    m = int(MEL_MIDI[i])
    dur_n = float(MEL_DUR[i])
    v = float(MEL_VEL[i])
    p = int(MEL_PASS[i])
    kind = int(MEL_KIND[i])
    slot = int(MEL_SLOT[i])
    pan = _pan_from_x(float(MEL_HIT_POS[i, 0]), max_r=max(0.38, float(RING_RADII[p])))

    # Crisp staccato articulation (Grieg's "sempre staccato"!), longer on held half-notes & slams!
    is_held = (slot == 28 and kind == 0) or (kind >= 2)
    stac = min(dur_n * 0.85, 0.55 if is_held else 0.14)

    # ---- Normal Melody Notes (Passes 1..5 & Coda Rush kind=1) ----
    if kind <= 1:
        # Pass 1-3: Stealthy Pizzicato Strings
        if p <= 2:
            vp = int(np.clip(round((78 + 11 * p) * (0.52 + 0.48 * v)), 54, 110))
            pizz_notes.append((t0, max(0.08, stac), m, vp))

        # Pass 1: Intimate Felt Piano whisper doubling Marimba (present & woody from beat 1!)
        if p == 0:
            vf = int(np.clip(round(82 * (0.52 + 0.48 * v)), 50, 88))
            felt_piano_notes.append((t0, max(0.11, stac * 1.15), m, vf))

        # Pass 2..6: Steinway Model D Concert Grand (escalates single -> octaves!)
        if p >= 1:
            vg = int(np.clip(round((76 + 9 * p) * (0.54 + 0.46 * v)), 60, 122))
            grand_piano_notes.append((t0, max(0.08, stac * 1.12), m, vg))
            if p >= 2:
                grand_piano_notes.append((t0, max(0.08, stac * 1.10), m - 12, int(vg * 0.86)))

        # Pass 2..6: Spatial Stereo Concert Harp!
        if p >= 1:
            vh = int(np.clip(round((76 + 8 * p) * (0.54 + 0.46 * v)), 58, 118))
            harp_pans.append((max(0.0, t0 - 0.003), pan))
            harp_notes.append((t0, max(0.30, min(0.88, dur_n * 1.5)), m, vh))

        # Pass 3..6: Spiccato Orchestral Strings driving the melody!
        if p >= 2:
            vs = int(np.clip(round((68 + 11 * (p - 2)) * (0.54 + 0.46 * v)), 54, 118))
            strings_notes.append((t0, max(0.06, min(0.14, stac * 0.85)), m, vs))
            if p >= 4:
                strings_notes.append((t0, max(0.06, min(0.14, stac * 0.85)), m - 12, int(vs * 0.84)))

        # Pass 3..6: Celesta sparkling accents on metric & phrase crests!
        if p >= 2 and (v >= 0.66 or p >= 4):
            vc = int(np.clip(round((68 + 11 * (p - 2)) * (0.54 + 0.46 * v)), 52, 118))
            celesta_pans.append((max(0.0, t0 - 0.003), pan * 0.85))
            celesta_notes.append((t0, max(0.24, min(0.68, dur_n * 1.2)), m, vc))

        # Pass 5 & Coda Rush: French Horns double key accents for fiery troll-king urgency!
        if p >= 4 and (slot % 4 == 0 or slot in (6, 8, 10, 12, 14, 23, 28) or kind == 1):
            vb = int(np.clip(round((84 + 12 * (p - 4)) * (0.58 + 0.42 * v)), 68, 120))
            brass_notes.append((t0, max(0.08, min(0.18, stac)), m - 12, vb))

    # ---- Grieg Iconic Crashing Finale Chords (kind 2, 3, 4, 5) ----
    else:
        # Hold sustain pedal open during final Cathedral Slam for titanic resonance!
        if kind == 5:
            grand_pedal.append((max(0.0, t0 - 0.03), 127))
        elif kind == 2:
            grand_pedal.append((max(0.0, t0 - 0.02), 64))
            grand_pedal.append((t0 + 0.24, 0))

        # Grieg's signature rapid chromatic grace flourish (G#5-A5-A#5 -> B5) on kind 3 & kind 5!
        if kind in (3, 5):
            for gi, gm in enumerate((80, 81, 82)):  # G#5, A5, A#5
                tg = max(0.0, t0 - 0.072 + gi * 0.023)
                grand_piano_notes.append((tg, 0.04, gm, 110))
                strings_notes.append((tg, 0.04, gm, 108))
                celesta_notes.append((tg, 0.06, gm, 104))

        # Pre-climax dramatic B1/B2 timpani + piano tremolo roll right before Final Cathedral Slam (kind == 5)!
        if kind == 5:
            t_roll_start = t0 - 0.36
            n_roll = 10
            for ri in range(n_roll):
                tr = t_roll_start + ri * (0.31 / n_roll)
                ur = ri / max(1, n_roll - 1)
                vr = int(round(68 + 54 * ur))
                timpani_notes.append((tr, 0.07, 35 if ri % 2 == 0 else 47, vr))
                grand_piano_notes.append((tr, 0.05, 35 if ri % 2 == 0 else 47, int(vr * 0.85)))

        # Chord voicings verbatim from Grieg Urtext (Lines 140-156 & 308-327)
        if kind == 2:    # Slam 1: Crashing B minor
            ch_piano = (35, 47, 50, 54, 59, 62, 66, 71, 74, 83)
            ch_brass = (47, 50, 54, 59, 62)
            ch_str   = (47, 54, 59, 62, 66, 71, 74, 83)
            ch_dur   = 0.26
        elif kind == 3:  # Slam 2 & 4: Grieg sfz diminished slash (B1-B2 + D-E#-G#-B!)
            ch_piano = (35, 47, 50, 53, 56, 59, 62, 65, 68, 74, 83)
            ch_brass = (47, 50, 53, 56, 59)
            ch_str   = (50, 53, 56, 59, 62, 68, 74, 83)
            ch_dur   = 0.25
        elif kind == 4:  # Slam 3: Dominant F#7 clash!
            ch_piano = (30, 42, 46, 49, 52, 54, 58, 61, 64, 66, 70, 78)
            ch_brass = (42, 46, 49, 54, 58)
            ch_str   = (42, 49, 54, 58, 61, 66, 70, 78)
            ch_dur   = 0.25
        else:            # kind == 5: ULTIMATE CATHEDRAL B-MINOR FINALE SLAM!
            ch_piano = (23, 35, 42, 47, 50, 54, 59, 62, 66, 71, 74, 78, 83)
            ch_brass = (35, 42, 47, 50, 54, 59, 62, 66)
            ch_str   = (35, 47, 50, 54, 59, 62, 66, 71, 74, 78, 83)
            ch_dur   = 2.20
            # Cathedral Tubular Bells ringing B minor triumph!
            for tm_n in (59, 66, 71):
                tubular_notes.append((t0, 2.5, tm_n, 118))

        for cm in ch_piano:
            grand_piano_notes.append((t0, ch_dur, cm, 126 if kind == 5 else 118))
        for cm in ch_brass:
            brass_notes.append((t0, min(1.8, ch_dur), cm, 124 if kind == 5 else 114))
        for cm in ch_str:
            strings_notes.append((t0, min(1.9, ch_dur), cm, 122 if kind == 5 else 114))
        for cm in ch_piano[-4:]:
            harp_notes.append((t0, min(2.0, ch_dur + 0.5), cm, 120))
            celesta_notes.append((t0, min(2.0, ch_dur + 0.6), cm, 118))
        timpani_notes.append((t0, 1.4 if kind == 5 else 0.35, 35 if kind != 4 else 42, 127 if kind == 5 else 116))

# ---------------------------------------------------------------------------
# 2. Render Dry 32-Bit Float FluidSynth Stems (Zero GM Reverb/Chorus!)
# ---------------------------------------------------------------------------
print("  Rendering dry FluidSynth orchestral stems...", flush=True)
stem_pizz = sa.render_fluidsynth_stem(pizz_notes, TOTAL_STEM_DUR, program=45, gain=0.68)
stem_felt = sa.render_fluidsynth_stem(felt_piano_notes, TOTAL_STEM_DUR, program=0, gain=0.64, felt_warmth=True)
stem_grand = sa.render_fluidsynth_stem(grand_piano_notes, TOTAL_STEM_DUR, program=0, pedal_events=grand_pedal, gain=0.72)
stem_harp = sa.render_fluidsynth_stem(harp_notes, TOTAL_STEM_DUR, program=46, pan_events=harp_pans, gain=0.64)
stem_celesta = sa.render_fluidsynth_stem(celesta_notes, TOTAL_STEM_DUR, program=8, pan_events=celesta_pans, gain=0.60)
stem_strings = sa.render_fluidsynth_stem(strings_notes, TOTAL_STEM_DUR, program=48, gain=0.60)
stem_brass = sa.render_fluidsynth_stem(brass_notes, TOTAL_STEM_DUR, program=60, gain=0.58)
stem_timpani = sa.render_fluidsynth_stem(timpani_notes, TOTAL_STEM_DUR, program=47, gain=0.74)
stem_tubular = sa.render_fluidsynth_stem(tubular_notes, TOTAL_STEM_DUR, program=14, gain=0.62)

# Sculpt string & brass EQ gently so they sit cleanly with cinema clarity (never boxy or harsh!)
sos_str = np.vstack([sa._biquad_peaking(420.0, -2.0, q=1.0), sa._biquad_highshelf(6800.0, -2.5, slope=0.75)])
stem_strings = sa._apply_sos(stem_strings, sos_str, zero_phase=False)
sos_brs = np.vstack([sa._biquad_peaking(340.0, -2.2, q=1.1), sa._biquad_highshelf(4800.0, -3.0, slope=0.75)])
stem_brass = sa._apply_sos(stem_brass, sos_brs, zero_phase=False)

# ---------------------------------------------------------------------------
# 3. Assemble Multi-Bus StudioMixer + Real 24-Bit CC0 Samples + Crystal Shatters!
# ---------------------------------------------------------------------------
mixer = sa.StudioMixer(duration_s=DUR, tail_s=TAIL_S, loop_wrap=False)
foley = sa.FoleySynth(seed=1875)
rng = np.random.default_rng(1875)

bank_marimba = sa.get_sample_bank("marimba")
bank_chimes = sa.get_sample_bank("handchimes")
bank_glock = sa.get_sample_bank("glock")

# Calibrated concert hierarchy across stems (mobile-ready stealth pp -> cathedral ff, 100% linear LUFS!)
mixer.add_stem(stem_pizz,    gain=0.86, reverb_send=0.28)
mixer.add_stem(stem_felt,    gain=0.92, reverb_send=0.26)
mixer.add_stem(stem_grand,   gain=0.82, reverb_send=0.34)
mixer.add_stem(stem_harp,    gain=0.54, reverb_send=0.44)
mixer.add_stem(stem_celesta, gain=0.32, reverb_send=0.54)
mixer.add_stem(stem_strings, gain=0.38, reverb_send=0.42)
mixer.add_stem(stem_brass,   gain=0.34, reverb_send=0.46)
mixer.add_stem(stem_timpani, gain=0.50, reverb_send=0.32)
mixer.add_stem(stem_tubular, gain=0.36, reverb_send=0.62)

# A) Real 24-Bit Stereo Samples + Tactile Bounce Micro-Foley on Every Melody Hit!
for i in range(N_MEL):
    t0 = float(MEL_T[i])
    m = int(MEL_MIDI[i])
    v = float(MEL_VEL[i])
    p = int(MEL_PASS[i])
    kind = int(MEL_KIND[i])
    slot = int(MEL_SLOT[i])
    pan = _pan_from_x(float(MEL_HIT_POS[i, 0]), max_r=max(0.38, float(RING_RADII[p])))

    # 1. VSCO2 Stereo Bass Marimba: rich tactile hero voice in Pass 1 (stealth!), woody anchor in Pass 2-4!
    if p <= 3 and kind == 0:
        mar_dur = 0.72 if slot == 28 else 0.44
        mar_g = (0.78 if p == 0 else (0.38 if p == 1 else (0.20 if p == 2 else 0.12))) * (0.55 + 0.45 * v)
        mar = bank_marimba.render_note(m, duration_s=mar_dur, fade_out_s=0.12)
        mixer.add_event(mar, t0, gain=mar_g, pan=pan, reverb_send=0.26)

    # 2. VCSL 24-bit Stereo Handchimes: enters Pass 3+ on accented crests & Finale slams!
    if (p == 2 and v >= 0.68) or (p == 3 and v >= 0.74) or (p >= 4 and (slot % 2 == 0 or kind >= 1)):
        ch_m = m if m <= 84 else (m - 12)
        ch_dur = 2.6 if kind == 5 else (1.3 if slot == 28 else 0.75)
        ch_g = (0.12 if p == 2 else (0.15 if p == 3 else (0.19 if p == 4 else 0.24))) * v
        ch = bank_chimes.render_note(ch_m, duration_s=ch_dur, fade_out_s=0.25)
        mixer.add_event(ch, t0 + 0.004, gain=ch_g, pan=pan * 0.85, reverb_send=0.58)
        if kind == 5:
            for hm in (71, 74, 78, 83):
                ch_f = bank_chimes.render_note(hm, duration_s=3.0, fade_out_s=0.50)
                mixer.add_event(ch_f, t0 + 0.008, gain=0.18, pan=rng.uniform(-0.55, 0.55), reverb_send=0.68)

    # 3. VSCO2 Stereo Glockenspiel: crystalline sparkle in Pass 5 & Finale!
    if p >= 4 and (v >= 0.80 or kind >= 2):
        gm = m if m >= 67 else (m + 12)
        gl = bank_glock.render_note(min(96, gm), duration_s=1.8 if kind == 5 else 0.65, fade_out_s=0.18)
        mixer.add_event(gl, t0 + 0.002, gain=0.14 * v, pan=pan * 0.9, reverb_send=0.48)

    # 4. Tactile ASMR Gold-Orb-on-Lunar-Quartz Bounce Micro-Clink (1ms pre-attack for snappy lock!)
    clink_hz = min(4600.0, max(1450.0, sa.midi_to_hz(m) * (6.0 if m < 58 else 3.0)))
    clink = foley.glass_clink(freq_hz=clink_hz, vel=0.60 + 0.40 * v)
    mixer.add_event(clink, max(0.0, t0 - 0.001), gain=(0.055 if p == 0 else (0.044 + 0.006 * p)) * v, pan=pan, reverb_send=0.20, itd_ms=0.24)

    # 5. Thrilling Near-Miss Brass Acoustic-Gate Graze Zing!
    if int(MEL_NEARMISS[i]) == 1:
        zing = foley.glass_clink(freq_hz=4150.0, vel=0.96)
        mixer.add_event(zing, max(0.0, t0 - 0.002), gain=0.115, pan=pan, reverb_send=0.30)
        bshim = foley.brass_bridge_shimmer(sa.midi_to_hz(m), dur_s=0.90, vel=0.86)
        mixer.add_event(bshim, t0 + 0.008, gain=0.072, pan=pan * 0.7, reverb_send=0.48)

# B) Tactile Felt Hammer Thump on Bass Beats (intimate stealth weight in Pass 1-3!)
for j in range(N_BASS):
    t0 = float(BASS_T[j])
    p = int(BASS_PASS[j])
    v = float(BASS_VEL[j])
    bm = int(BASS_MIDI[j])
    if p <= 3:
        th = foley.felt_hammer_thump(vel=v, base_hz=min(115.0, max(68.0, sa.midi_to_hz(bm + 12))))
        mixer.add_event(th, max(0.0, t0 - 0.002), gain=(0.095 if p == 0 else 0.056) * v, pan=0.0, reverb_send=0.10)

# ---------------------------------------------------------------------------
# 4. Modal Optical-Crystal Ring Shatter Cascades (6 Unmistakable Luxury Breaks!)
# ---------------------------------------------------------------------------
BM_SHATTER_HZ = [sa.midi_to_hz(n) for n in (83, 86, 90, 95, 98, 102, 107)]   # B5, D6, F#6, B6, D7, F#7, B7
FM_SHATTER_HZ = [sa.midi_to_hz(n) for n in (78, 82, 85, 90, 94, 97, 102)]    # F#5, A#5, C#6, F#6, A#6, C#7, F#7


def _fracture_snap(intensity: float = 1.0) -> np.ndarray:
    """Crisp multi-impulse optical-quartz fracture crack (real cut-crystal stress snap!)."""
    n = int(0.075 * sa.SR)
    t = np.arange(n, dtype=np.float32) / sa.SR
    noise = rng.standard_normal((n, 2)).astype(np.float32)
    bp = butter(2, (2600.0, 11800.0), "band", fs=sa.SR, output="sos")
    crack = sosfilt(bp, noise, axis=0).astype(np.float32)
    # 3 staggered micro-fracture impulses over 22 ms as cracks race around the ring!
    env = np.minimum(1.0, t / 0.0005) * np.exp(-t * 145.0)
    for delay_ms, wt in ((6.5, 0.72), (14.5, 0.52), (23.0, 0.36)):
        n_d = int((delay_ms / 1000.0) * sa.SR)
        if n_d < n:
            env[n_d:] += np.exp(-(t[:n - n_d]) * 185.0) * wt
    # High-Q sparkling crystal fracture ring overtones layered inside the snap!
    sparkle = np.zeros((n, 2), dtype=np.float32)
    for f_sp in (4186.0, 5274.0, 6644.0, 8372.0):
        sparkle[:, 0] += np.sin(2.0 * math.pi * f_sp * t + rng.uniform(0, 6.28)) * np.exp(-t * 58.0) * 0.25
        sparkle[:, 1] += np.sin(2.0 * math.pi * (f_sp * 1.006) * t + rng.uniform(0, 6.28)) * np.exp(-t * 58.0) * 0.25
    sig = crack * env[:, None] + sparkle * 0.35
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.92 * intensity).astype(np.float32)


for k in range(6):
    tb = float(T_BREAK[k])
    is_cathedral = (k == 5)
    # Escalating shatter power: unmistakable crystalline burst on Ring 1 -> cataclysmic cathedral storm on Ring 6!
    pwr = (0.82 + 0.10 * k) * (1.30 if is_cathedral else 1.0)

    # 1) Velvet mono sub-bass impact boom (locked to B1=61.74Hz or F#2=92.5Hz!)
    sub_midi = 42 if k in (0, 2) else 35
    sub_dur = 2.6 if is_cathedral else (1.15 + 0.12 * k)
    sub_boom = foley.velvet_sub_bloom(sa.midi_to_hz(sub_midi), dur_s=sub_dur, vel=min(1.0, 0.76 + 0.05 * k))
    mixer.add_event(sub_boom, max(0.0, tb - 0.004), gain=0.20 * pwr, to_sub=True)

    # 2) Sharp physical quartz fracture crack snap right on exact shatter frame!
    snap = _fracture_snap(intensity=pwr)
    mixer.add_event(snap, max(0.0, tb - 0.002), gain=0.34 * pwr, pan=0.0, reverb_send=0.34)

    # 3) Tuned Stereo Crystal Shatter Burst (18..36 overlapping modal quartz pings cutting cleanly in stereo!)
    hz_pool = FM_SHATTER_HZ if k in (0, 2) else BM_SHATTER_HZ
    n_burst = 18 + 3 * k + (10 if is_cathedral else 0)
    spread_s = 0.34 if not is_cathedral else 0.62
    for b_i in range(n_burst):
        dt_b = float((b_i / n_burst) ** 1.30 * spread_s + rng.uniform(0.0, 0.016))
        f_hz = float(hz_pool[b_i % len(hz_pool)] * rng.uniform(0.990, 1.010))
        pan_b = float(rng.uniform(-0.92, 0.92))
        vel_b = float(rng.uniform(0.62, 1.0) * (1.0 - 0.38 * (b_i / n_burst)))
        clk = foley.glass_clink(freq_hz=min(8600.0, f_hz), vel=vel_b)
        mixer.add_event(clk, tb + dt_b, gain=(0.095 * pwr) * vel_b, pan=pan_b, reverb_send=0.52, itd_ms=0.28)

    # 4) Brushed Champagne-Brass Gimbal Sympathetic Halo after ring release!
    shim_hz = sa.midi_to_hz(59 if sub_midi == 35 else 54)
    shim = foley.brass_bridge_shimmer(shim_hz, dur_s=2.4 if is_cathedral else 1.40, vel=0.85)
    mixer.add_event(shim, tb + 0.012, gain=0.078 * pwr, pan=0.0, reverb_send=0.60)

# C) Exact 3D-Synced Falling Quartz Shard Bounces on the Honed Obsidian Plinth!
for k in range(6):
    idxs = [bi for bi in range(len(SHARD_BOUNCE_T)) if int(SHARD_BOUNCE_RING[bi]) == k]
    idxs.sort(key=lambda bi: float(SHARD_BOUNCE_VEL[bi]), reverse=True)
    max_keep = 30 if k == 5 else 18
    hz_pool = FM_SHATTER_HZ if k in (0, 2) else BM_SHATTER_HZ
    for rank, bi in enumerate(idxs[:max_keep]):
        bt = float(SHARD_BOUNCE_T[bi])
        if bt >= DUR - 0.14:
            continue
        bx = float(SHARD_BOUNCE_X[bi])
        bv = float(SHARD_BOUNCE_VEL[bi])
        pan_s = float(np.clip(bx / 1.45, -0.90, 0.90))
        f_hz = float(hz_pool[rank % len(hz_pool)] * rng.uniform(1.18, 1.62))
        clk = foley.glass_clink(freq_hz=min(8800.0, f_hz), vel=bv)
        g_s = (0.072 if k == 5 else (0.048 if k == 0 else 0.042)) * bv
        mixer.add_event(clk, bt, gain=g_s, pan=pan_s, reverb_send=0.46, itd_ms=0.26)

# ---------------------------------------------------------------------------
# 5. Crystal Vault Convolution Reverb + Broadcast Mobile Master (-14 LUFS Linear!)
# ---------------------------------------------------------------------------
qa = mixer.master_and_export(
    OUT_WAV,
    reverb_preset="crystal_vault",
    rt60_s=2.55,
    predelay_ms=26.0,
    wet_gain=0.38,
    target_lufs=-14.0,
    true_peak_db=-1.0,
    target_lra=14.0,     # Locks FFmpeg 2-pass loudnorm to 100% LINEAR while keeping full pp -> ff arc!
    phone_bass_warmth=0.26,
    presence_db=1.55,
    end_fade_s=0.35,
)
print(f"[mountain_king_v2/sound] Complete -> {OUT_WAV}", flush=True)
print(f"[mountain_king_v2/sound] QA Summary: {qa}", flush=True)
