"""Broadcast/ASMR 5-layer concert audio renderer for `campanella_v2`
(Franz Liszt / Niccolò Paganini — *La Campanella*, S. 141 No. 3, 36.00s).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Layers (100% frame-exact to `sim.npz` parabolic ricochet timestamps, `loop_wrap=False`):
  1. Virtuoso Steinway Model D Grand (dry FluidSynth GM 0, crisp articulate concert voicing):
     Right-hand leaping melody, crisp Liszt acciaccatura grace notes, left-hand G#-minor
     bouncing waltz bass, and the iconic Act III blazing D#–E bell trill!
  2. Silky Concert Celesta (dry FluidSynth GM 8):
     Luminous crystalline shimmer panning cleanly with the 19-bar amphitheater arc.
  3. Exclusive Apex Diamond Bell Crown (`D#6 = 87`):
     Real 24-bit stereo `vsco2ce` Glockenspiel + `vcsl/handchimes` exclusively crowning every
     strike on the suspended Apex Diamond Bell so "The Little Bell" rings with goosebump purity!
     (Plus subtle spatial `handchimes` whisper tucked -13 dB on the 19 lower quartz bars.)
  4. Tactile ASMR Micro-Foley (`FoleySynth`):
     Razor-crisp crystal strike clinks (`glass_clink`), brushed-brass sympathetic shimmer on
     peak strikes, soft bass hammer warmth, and mono sub-bloom on Act II/III landmarks.
  5. `midnight_hall` True-Stereo Convolution Reverb (rt60=2.3s, 24ms pre-delay, Abbey Road EQ)
     + mobile-first `-14.0 LUFS linear` 2-pass broadcast mastering -> 24-bit / 48 kHz WAV
     + 320 kbps MP3 preview for listening QA!
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import studio_audio as sa  # noqa: E402

SIM_PATH = Path(sys.argv[1])
OUT_WAV = Path(sys.argv[2])

d = np.load(SIM_PATH)
DUR = float(d["dur"])
APEX_MIDI = int(d["apex_midi"])
BAR_X = d["bar_x"]
MAX_BAR_X = float(np.max(np.abs(BAR_X))) + 1e-6

EV_T = d["ev_t"]
EV_IS_APEX = d["ev_is_apex"]
EV_BAR_IDX = d["ev_bar_idx"]
EV_MIDI = d["ev_midi"]
EV_VEL = d["ev_vel"]
EV_ACT = d["ev_act"]
EV_HIGH_DBL = d["ev_high_dbl"]
EV_GRACE1 = d["ev_grace1"]
EV_GRACE2 = d["ev_grace2"]

LH_T = d["lh_t"]
LH_DUR = d["lh_dur"]
LH_VEL = d["lh_vel"]
LH_REPEDAL = d["lh_repedal"]
LH_NOTES = d["lh_notes"]

TRILL_SPANS = d["trill_t_spans"]
T_ACT2_DEEP2OCT = float(d["t_act2_deep2oct"])
T_ACT3_CHROMATIC = float(d["t_act3_chromatic"])
T_ACT3_TRILL = float(d["t_act3_trill"])
T_FINAL_HIT = float(d["t_final_hit"])

TAIL_S = 3.2
TOTAL_STEM_DUR = DUR + TAIL_S

print(f"[campanella_v2/sound] Building 5-layer virtuoso audio ({DUR:.2f}s)...", flush=True)

rng = np.random.default_rng(1851)

# ---------------------------------------------------------------------------
# 1. Musical Pedaling (Crisp Leggiero Articulation + Lush Cadence & Crown Sustain!)
# ---------------------------------------------------------------------------
pedal_events: list[tuple[float, int]] = [(0.0, 0)]
# Short poetic half-pedal touches during Intro bells & Act I/II harmonic anchors;
# full lush concert pedal on M12/M13 cadence, Act III trill surge, and final G#m crown!
for i in range(len(LH_T)):
    t0 = float(LH_T[i])
    reped = int(LH_REPEDAL[i])
    if not reped:
        continue
    if t0 < 4.95:
        # Intro: dry staccato lower octaves, gentle pedal catch on high bell resonance!
        pedal_events.append((max(0.0, t0 - 0.02), 0))
    elif t0 >= T_FINAL_HIT - 0.08:
        # Final Monumental G#-Minor Crown Chord: full sustaining cathedral pedal!
        pedal_events.append((max(0.0, t0 - 0.03), 0))
        pedal_events.append((t0 + 0.008, 127))
    elif t0 >= T_ACT3_CHROMATIC - 0.05:
        # Act III: clean harmonic half-pedal re-catch on every chord change!
        pedal_events.append((max(0.0, t0 - 0.025), 0))
        pedal_events.append((t0 + 0.008, 92))
    else:
        # Act I & Act II: crisp light concert touch-pedal (55% sustain for sparkling clarity!)
        pedal_events.append((max(0.0, t0 - 0.025), 0))
        pedal_events.append((t0 + 0.010, 62))
        # Release cleanly before mid-bar dissonance so leaps stay razor-crisp!
        dur_p = min(0.45, float(LH_DUR[i]) * 0.65)
        pedal_events.append((t0 + dur_p, 0))

# Also catch the Intro high bell tolls slightly so they ring like crystal bells
for i in range(len(EV_T)):
    if int(EV_ACT[i]) == 0 and int(EV_IS_APEX[i]) == 1:
        t0 = float(EV_T[i])
        pedal_events.append((t0 + 0.005, 88))
        pedal_events.append((t0 + 0.32, 0))

pedal_events.sort(key=lambda x: x[0])

# ---------------------------------------------------------------------------
# 2. Layer 1: Virtuoso Steinway Model D Grand (RH Melody + Ornaments + LH Waltz + Trill)
# ---------------------------------------------------------------------------
piano_rh_notes: list[tuple[float, float, int, int]] = []
piano_lh_notes: list[tuple[float, float, int, int]] = []
celesta_notes: list[tuple[float, float, int, int]] = []
celesta_pans: list[tuple[float, float]] = []

for i in range(len(EV_T)):
    t0 = float(EV_T[i])
    is_apex = int(EV_IS_APEX[i])
    m = int(EV_MIDI[i])
    v = float(EV_VEL[i])
    act = int(EV_ACT[i])
    hdbl = int(EV_HIGH_DBL[i])
    g1 = int(EV_GRACE1[i])
    g2 = int(EV_GRACE2[i])

    # Subtle human velocity nuance (+/- 3%)
    v_hum = float(np.clip(v * (1.0 + rng.normal(0.0, 0.022)), 0.15, 1.0))

    # Crisp Liszt acciaccatura grace notes right ahead of the main melody beat!
    if g1 > 0 and g2 > 0:
        piano_rh_notes.append((max(0.0, t0 - 0.064), 0.055, g1, int(np.clip(round(v_hum * 74), 38, 86))))
        piano_rh_notes.append((max(0.0, t0 - 0.032), 0.055, g2, int(np.clip(round(v_hum * 80), 42, 92))))
    elif g1 > 0:
        piano_rh_notes.append((max(0.0, t0 - 0.034), 0.055, g1, int(np.clip(round(v_hum * 78), 40, 90))))

    if is_apex:
        # High Apex Diamond Bell (D#6) on Steinway + sparkling D#7 upper octave on Liszt bright phrases!
        # Keep fast alternating bells poised & silvery so melody sings ("sempre ben marcato il tema"!)
        is_final = (i == len(EV_T) - 1)
        dur_p = 2.6 if is_final else (0.55 if act == 0 else 0.22)
        bell_v_mul = 104.0 if (act == 0 or is_final) else (92.0 if act == 3 else 84.0)
        v_p = int(np.clip(round(v_hum * bell_v_mul), 42, 114))
        piano_rh_notes.append((t0, dur_p, m, v_p))
        if hdbl or is_final:
            # Liszt's iconic crystalline D#6+D#7 octave shimmer!
            piano_rh_notes.append((t0 + 0.002, dur_p, m + 12, int(np.clip(round(v_hum * (86.0 if act == 0 or is_final else 72.0)), 36, 98))))
        if is_final:
            # Crown chord soprano G#6 + D#7 radiance on final stroke!
            piano_rh_notes.append((t0 + 0.005, 2.8, 92, 110))  # G#6
            piano_rh_notes.append((t0 + 0.003, 2.8, 75, 100))  # D#5
            piano_rh_notes.append((t0 + 0.004, 2.8, 80, 102))  # G#5
            piano_rh_notes.append((t0 + 0.004, 2.8, 83, 102))  # B5
        celesta_pans.append((max(0.0, t0 - 0.003), 0.0))
        celesta_notes.append((t0, 1.8 if is_final else 0.58, m, int(np.clip(round(v_hum * (86.0 if act == 0 or is_final else 68.0)), 32, 96))))
    else:
        # Lower quartz bar melody note — "ma sempre ben marcato il tema" (clear singing prominence!)
        bi = int(EV_BAR_IDX[i])
        pan = float(np.clip((float(BAR_X[bi]) / MAX_BAR_X) * 0.72, -0.72, 0.72))
        dur_p = 0.32 if act <= 1 else 0.38
        v_p = int(np.clip(round(v_hum * 116.0), 58, 124))
        piano_rh_notes.append((t0, dur_p, m, v_p))
        # In Act III Blazing Trill Heroic Theme (Bars 18–19), double deep theme +12 on piano for Lisztian fire!
        if act == 3 and m <= 63 and t0 >= T_ACT3_TRILL - 0.05 and t0 < T_FINAL_HIT - 1.5:
            piano_rh_notes.append((t0, dur_p, m + 12, int(np.clip(round(v_hum * 104.0), 54, 116))))
        celesta_pans.append((max(0.0, t0 - 0.003), pan * 0.85))
        celesta_notes.append((t0, 0.55, m + 12 if m < 60 else m, int(np.clip(round(v_hum * 68.0), 32, 82))))

# Add Left-Hand G#-minor accompaniment chords & waltz bass!
for i in range(len(LH_T)):
    t0 = float(LH_T[i])
    dur_n = max(0.16, float(LH_DUR[i]))
    v = float(LH_VEL[i])
    notes = [int(x) for x in LH_NOTES[i] if x > 0]
    for j, m in enumerate(notes):
        roll = 0.005 * j if len(notes) >= 4 else 0.0
        # Deep bass roots slightly fuller, inner waltz chords feather-light so melody shines!
        is_root = (m == min(notes))
        v_m = int(np.clip(round(v * (96.0 if is_root else 82.0)), 34, 112))
        piano_lh_notes.append((t0 + roll, dur_n, m, v_m))

# Add Act III Iconic Blazing D#6–E6 / D#7–E7 Bell Trill (Bars 18–19 — Urtext MM 89–90!)
if TRILL_SPANS.shape[0] > 0:
    tr0, tr1 = float(TRILL_SPANS[0, 0]), float(TRILL_SPANS[0, 1])
    tr_dt = 0.058  # ~17.2 notes/sec sparkling Liszt virtuoso trill!
    t_tr = tr0
    step_k = 0
    while t_tr < tr1 - 0.02:
        p_tr = 88 if (step_k % 2 == 1) else 87  # E6 <-> D#6!
        # Gentle swell across the 2-bar trill phrase
        u_tr = (t_tr - tr0) / max(tr1 - tr0, 1e-4)
        v_tr = int(np.clip(round((64 + 24 * u_tr) * (1.0 + rng.normal(0.0, 0.04))), 52, 92))
        piano_rh_notes.append((t_tr, 0.065, p_tr + 12, v_tr))  # Sparkling high D#7–E7 trill!
        celesta_pans.append((max(0.0, t_tr - 0.002), 0.10 if step_k % 2 else -0.10))
        celesta_notes.append((t_tr, 0.08, p_tr, int(v_tr * 0.90)))
        t_tr += tr_dt
        step_k += 1

# Render crisp concert Steinway D stems (RH bright articulate + LH rich warm bass foundation!)
stem_piano_rh = sa.render_fluidsynth_stem(
    piano_rh_notes,
    total_dur_s=TOTAL_STEM_DUR,
    program=0,            # Steinway Model D Grand
    pedal_events=pedal_events,
    gain=0.70,
    felt_warmth=False,    # Sparkling, crystal-clear concert grand!
)
stem_piano_lh = sa.render_fluidsynth_stem(
    piano_lh_notes,
    total_dur_s=TOTAL_STEM_DUR,
    program=0,            # Steinway Model D Grand
    pedal_events=pedal_events,
    gain=0.66,
    felt_warmth=False,
)
stem_celesta = sa.render_fluidsynth_stem(
    celesta_notes,
    total_dur_s=TOTAL_STEM_DUR,
    program=8,            # Concert Celesta
    pan_events=celesta_pans,
    gain=0.58,
)

# ---------------------------------------------------------------------------
# 3. Assemble Multi-Bus StudioMixer + Exclusive Apex Diamond Bell Samples + ASMR Foley!
# ---------------------------------------------------------------------------
mixer = sa.StudioMixer(duration_s=DUR, tail_s=TAIL_S, loop_wrap=False)
foley = sa.FoleySynth(seed=1851)
bank_glock = sa.get_sample_bank("glock")
bank_chimes = sa.get_sample_bank("handchimes")

# Add calibrated concert stems
mixer.add_stem(stem_piano_rh, gain=0.90, reverb_send=0.34)
mixer.add_stem(stem_piano_lh, gain=0.76, reverb_send=0.28)
mixer.add_stem(stem_celesta,  gain=0.26, reverb_send=0.54)

# Layer real 24-bit stereo samples & hyper-tactile crystal foley on EVERY orb strike!
for i in range(len(EV_T)):
    t0 = float(EV_T[i])
    is_apex = int(EV_IS_APEX[i])
    m = int(EV_MIDI[i])
    v = float(EV_VEL[i])
    act = int(EV_ACT[i])
    is_final = (i == len(EV_T) - 1)

    if is_apex:
        # EXCLUSIVE CROWN VOICE FOR THE APEX DIAMOND BELL (D#6 = 87)!
        # Real 24-bit stereo VSCO2 Glockenspiel (crystalline diamond attack) +
        # Real 24-bit stereo VCSL Handchimes (singing liquid-gold bell sustain)!
        # Intro tolls & Final Crown ring gloriously front-and-center; rapid Act I/II alternating
        # bells sit slightly lighter so the singing G#-minor melody cuts through with Horowitz clarity!
        bell_boost = 1.24 if (act == 0 or is_final) else (0.86 if act == 3 else 0.66)
        dur_gl = 2.6 if is_final else (1.55 if act == 0 else 0.72)
        dur_ch = 3.0 if is_final else (1.90 if act == 0 else 0.95)

        gl = bank_glock.render_note(APEX_MIDI, duration_s=dur_gl, fade_out_s=0.28)
        ch = bank_chimes.render_note(APEX_MIDI, duration_s=dur_ch, fade_out_s=0.34)
        mixer.add_event(gl, t0, gain=0.23 * v * bell_boost, pan=0.0, reverb_send=0.52)
        mixer.add_event(ch, t0 + 0.003, gain=0.19 * v * bell_boost, pan=0.0, reverb_send=0.62)
        if is_final:
            # Radiant G#5 + D#6 cathedral bell fifth halo on final crown chord!
            ch_g = bank_chimes.render_note(80, duration_s=3.0, fade_out_s=0.55)
            mixer.add_event(ch_g, t0 + 0.008, gain=0.16 * v, pan=0.0, reverb_send=0.68)

        # Razor-crisp optical diamond strike micro-clink!
        clink = foley.glass_clink(freq_hz=3111.0, vel=v)  # near D#7 crystal modal partial!
        mixer.add_event(clink, max(0.0, t0 - 0.001), gain=0.036 * v * bell_boost, pan=0.0, reverb_send=0.18)

        # Sympathetic brushed-brass cathedral arch shimmer on accented/climax Apex Bell tolls!
        if is_final or (act == 0 and v >= 0.84) or (act >= 2 and v >= 0.92):
            shim = foley.brass_bridge_shimmer(sa.midi_to_hz(APEX_MIDI) * 0.5, dur_s=2.2 if is_final else 1.3, vel=v)
            mixer.add_event(shim, t0 + 0.010, gain=0.036 * v, pan=0.0, reverb_send=0.58)
    else:
        # 19 Curved Lower Lunar-Quartz Chime Bars (3D spatial ping-pong around dead-center bell!)
        bi = int(EV_BAR_IDX[i])
        pan = float(np.clip((float(BAR_X[bi]) / MAX_BAR_X) * 0.78, -0.78, 0.78))

        # Subtle real stereo crystal handchime body tucked cleanly behind Steinway
        ch_lo = bank_chimes.render_note(m, duration_s=1.05, fade_out_s=0.24)
        mixer.add_event(ch_lo, t0 + 0.002, gain=0.095 * v, pan=pan, reverb_send=0.34, itd_ms=0.18)

        # Tactile lunar-quartz bar strike micro-clink + delicate crystal pluck transient!
        clink_f = float(np.clip(sa.midi_to_hz(m) * 3.0, 1400.0, 4400.0))
        clink = foley.glass_clink(freq_hz=clink_f, vel=v)
        mixer.add_event(clink, max(0.0, t0 - 0.0015), gain=0.026 * v, pan=pan, reverb_send=0.14, itd_ms=0.20)

        pluck = foley.string_pluck_transient(sa.midi_to_hz(m), vel=v, material="crystal")
        mixer.add_event(pluck, max(0.0, t0 - 0.002), gain=0.022 * v, pan=pan, reverb_send=0.10, itd_ms=0.20)

# Soft Bass Felt Hammer Thump on downbeat chord anchors
for i in range(len(LH_T)):
    if not int(LH_REPEDAL[i]):
        continue
    t0 = float(LH_T[i])
    v = float(LH_VEL[i])
    notes = [int(x) for x in LH_NOTES[i] if x > 0]
    if not notes:
        continue
    root_m = min(notes)
    if root_m <= 52:
        thump = foley.felt_hammer_thump(vel=v, base_hz=float(np.clip(sa.midi_to_hz(root_m + 12), 72.0, 120.0)))
        mixer.add_event(thump, max(0.0, t0 - 0.002), gain=0.048 * v, pan=0.0, reverb_send=0.08)

# Velvet Mono Sub-Bass Blooms at Major Architectural Story Landmarks (G#1 = 51.91 Hz, D#2 = 77.78 Hz)!
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(32), dur_s=2.2, vel=0.72), T_ACT2_DEEP2OCT, gain=0.075, to_sub=True)
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(32), dur_s=2.4, vel=0.84), T_ACT3_TRILL, gain=0.088, to_sub=True)
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(32), dur_s=3.0, vel=0.96), T_FINAL_HIT, gain=0.115, to_sub=True)

# ---------------------------------------------------------------------------
# 4. Midnight Concert Hall Convolution Reverb + Broadcast -14 LUFS Linear Master!
# ---------------------------------------------------------------------------
qa = mixer.master_and_export(
    OUT_WAV,
    reverb_preset="midnight_hall",
    rt60_s=2.3,
    predelay_ms=24.0,
    wet_gain=0.38,
    target_lufs=-14.0,
    true_peak_db=-1.0,
    target_lra=9.5,
    phone_bass_warmth=0.22,
    presence_db=1.30,
    end_fade_s=0.35,
)

# Also encode 320 kbps MP3 preview alongside WAV for immediate listening verification!
mp3_path = OUT_WAV.with_name(OUT_WAV.stem + "_preview.mp3")
subprocess.run(
    [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(OUT_WAV),
        "-c:a", "libmp3lame", "-b:a", "320k",
        str(mp3_path),
    ],
    check=True,
)
print(f"[campanella_v2/sound] Complete -> {OUT_WAV} & {mp3_path}", flush=True)
