"""Broadcast/ASMR 5-layer concert audio renderer for `moonlight_v2`
(Beethoven Piano Sonata No. 14, Op. 27 No. 2, Mvt. 1, mm. 1–15 + B-Major resolution).

    ~/rifeenv/bin/python sound.py <sim.npz> <out.wav>

Layers (all frame-exact to `sim.npz` rubato timestamps!):
  1. Felt Steinway Model D Grand Foundation (dry FluidSynth GM 0 + CC64 sustain re-pedaling
     on every chord change + warm felt spectral tilt) — bass octaves & murmuring triplets.
  2. 3D Spatial Concert Harp (dry FluidSynth GM 46 + stereo-panned VSCO2 soft marimba warmth
     with exact measured roots.json pitch calibration — zero octave bug!).
  3. Singing Soprano Celestial Melody Halo (cantabile Steinway D + 24-bit stereo VCSL Handchimes
     + delicate Celesta GM 8 shimmer) — strictly reserved for Bars 5–15 so its entrance gives chills!
  4. Tactile ASMR Mechanical Foley (-16 to -28 dB): pearl-on-crystal-string pluck transient,
     felt hammer thump on bass changes, whisper-quiet pedal damper breath, horological brass
     lock click right at Bar 5 beat 4 (T_AWAKEN!), and velvet sub-bass bloom on E-major & B-major!
  5. Midnight Wooden Concert Hall Convolution Reverb (28 ms pre-delay + Abbey Road EQ) +
     iPhone-first mastering (-14.0 LUFS linear 2-pass loudnorm, -1.0 dBTP, missing-fundamental bass).
"""
from __future__ import annotations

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
BASS_T = d["bass_t"]
BASS_DUR = d["bass_dur"]
BASS_NOTES = d["bass_notes"]
BASS_VEL = d["bass_vel"]
BASS_X = d["bass_x"]
BASS_IDX = d["bass_idx"]

TRIP_T = d["trip_t"]
TRIP_MIDI = d["trip_midi"]
TRIP_IDX = d["trip_idx"]
TRIP_VEL = d["trip_vel"]
HARP_X = d["harp_x"]

MEL_T = d["mel_t"]
MEL_DUR = d["mel_dur"]
MEL_MIDI = d["mel_midi"]
MEL_IDX = d["mel_idx"]
MEL_VEL = d["mel_vel"]
MEL_X = d["mel_x"]

T_AWAKEN = float(d["t_awaken"])
T_EMAJOR = float(d["t_emajor"])
T_CLIMAX = float(d["t_climax"])
T_BMAJOR = float(d["t_bmajor"])
T_RESOLVE = float(d["t_resolve"])

TAIL_S = 3.8
TOTAL_STEM_DUR = DUR + TAIL_S

print(f"[moonlight_v2/sound] Building 5-layer studio audio ({DUR:.2f}s)...", flush=True)

# ---------------------------------------------------------------------------
# 1. Build Clean Pedal Events (Re-pedal cleanly 35ms before each bass chord change!)
# ---------------------------------------------------------------------------
pedal_events: list[tuple[float, int]] = [(0.0, 127)]
for bt in BASS_T[1:]:
    t_lift = max(0.05, float(bt) - 0.045)
    t_down = float(bt) + 0.015
    pedal_events.append((t_lift, 0))
    pedal_events.append((t_down, 127))

# ---------------------------------------------------------------------------
# 2. Layer 1: Felt Steinway Model D Grand (Bass Octaves + Soft Inner Triplets)
# ---------------------------------------------------------------------------
piano_notes: list[tuple[float, float, int, int]] = []
for i in range(len(BASS_T)):
    t0 = float(BASS_T[i])
    dur_n = max(0.8, float(BASS_DUR[i]))
    v_midi = int(np.clip(round(float(BASS_VEL[i]) * 94.0), 42, 92))
    for m in BASS_NOTES[i]:
        if m > 0:
            # Slight natural bass roll (lower octave 8ms ahead of upper octave)
            roll = 0.0 if m == min(x for x in BASS_NOTES[i] if x > 0) else 0.008
            piano_notes.append((t0 + roll, dur_n, int(m), v_midi))

for i in range(len(TRIP_T)):
    t0 = float(TRIP_T[i])
    v_midi = int(np.clip(round(float(TRIP_VEL[i]) * 78.0), 30, 62))
    piano_notes.append((t0, 0.72, int(TRIP_MIDI[i]), v_midi))

# Final resolving B-major chord warmth on piano
for j, m in enumerate((59, 63, 66)):
    piano_notes.append((T_RESOLVE + 0.012 * j, 3.2, m, 64))

stem_felt_piano = sa.render_fluidsynth_stem(
    piano_notes,
    total_dur_s=TOTAL_STEM_DUR,
    program=0,           # Steinway Model D Grand in MuseScore_General.sf2
    pedal_events=pedal_events,
    gain=0.68,
    felt_warmth=True,    # Velvet felt hammer tone — warm body, zero harshness!
)

# ---------------------------------------------------------------------------
# 3. Layer 2: 3D Spatial Concert Harp (FluidSynth GM 46 + Stereo VSCO2 Marimba)
# ---------------------------------------------------------------------------
harp_notes: list[tuple[float, float, int, int]] = []
harp_pans: list[tuple[float, float]] = []
for i in range(len(TRIP_T)):
    t0 = float(TRIP_T[i])
    pan = float(np.clip(HARP_X[TRIP_IDX[i]] * 0.72, -0.72, 0.72))
    v_midi = int(np.clip(round(float(TRIP_VEL[i]) * 96.0), 36, 78))
    harp_pans.append((max(0.0, t0 - 0.004), pan))
    harp_notes.append((t0, 1.35, int(TRIP_MIDI[i]), v_midi))

for j, m in enumerate((59, 63, 66, 71)):
    harp_notes.append((T_RESOLVE + 0.018 * j, 3.2, m, 76))

stem_harp = sa.render_fluidsynth_stem(
    harp_notes,
    total_dur_s=TOTAL_STEM_DUR,
    program=46,          # Orchestral Concert Harp
    pan_events=harp_pans,
    gain=0.62,
    felt_warmth=False,
)

# ---------------------------------------------------------------------------
# 4. Layer 3: Singing Soprano Celestial Melody (Cantabile Steinway + Celesta + VCSL Handchimes)
# ---------------------------------------------------------------------------
mel_piano_notes: list[tuple[float, float, int, int]] = []
mel_celesta_notes: list[tuple[float, float, int, int]] = []
mel_pans: list[tuple[float, float]] = []
for i in range(len(MEL_T)):
    t0 = float(MEL_T[i])
    dur_n = max(0.55, float(MEL_DUR[i]) + 0.35)
    m = int(MEL_MIDI[i])
    v = float(MEL_VEL[i])
    pan = float(np.clip(MEL_X[MEL_IDX[i]] * 0.42 + 0.08, -0.45, 0.48))
    mel_pans.append((max(0.0, t0 - 0.004), pan))
    mel_piano_notes.append((t0, dur_n, m, int(np.clip(round(v * 98.0), 58, 102))))
    # Celesta octave shimmer enters softly for luminous magic (+12 only on delicate shimmer)
    cel_vel = int(np.clip(round(v * 74.0), 40, 82))
    mel_celesta_notes.append((t0 + 0.005, min(2.8, dur_n + 0.6), m, cel_vel))

stem_mel_piano = sa.render_fluidsynth_stem(
    mel_piano_notes,
    total_dur_s=TOTAL_STEM_DUR,
    program=0,
    pedal_events=pedal_events,
    pan_events=mel_pans,
    gain=0.72,
    felt_warmth=False,   # Bright, singing cantabile tone floating clearly above felt triplets!
)
stem_mel_celesta = sa.render_fluidsynth_stem(
    mel_celesta_notes,
    total_dur_s=TOTAL_STEM_DUR,
    program=8,           # Celesta (silky crystalline bell-piano!)
    pan_events=mel_pans,
    gain=0.58,
)

# ---------------------------------------------------------------------------
# 5. Assemble Multi-Bus StudioMixer + Real 24-Bit Stereo Samples + ASMR Foley!
# ---------------------------------------------------------------------------
mixer = sa.StudioMixer(duration_s=DUR, tail_s=TAIL_S, loop_wrap=False)
foley = sa.FoleySynth(seed=1801)
bank_marimba = sa.get_sample_bank("marimba")
bank_chimes = sa.get_sample_bank("handchimes")

# Add dry FluidSynth stems with calibrated concert hierarchy
mixer.add_stem(stem_felt_piano, gain=0.88, reverb_send=0.30)
mixer.add_stem(stem_harp,       gain=0.50, reverb_send=0.44)
mixer.add_stem(stem_mel_piano,  gain=0.90, reverb_send=0.46)
mixer.add_stem(stem_mel_celesta, gain=0.28, reverb_send=0.58)

# Stereo VSCO2 Marimba soft woody warmth + Pearl-on-Crystal Pluck Micro-Foley on every triplet!
for i in range(len(TRIP_T)):
    t0 = float(TRIP_T[i])
    m = int(TRIP_MIDI[i])
    v = float(TRIP_VEL[i])
    pan = float(np.clip(HARP_X[TRIP_IDX[i]] * 0.72, -0.72, 0.72))

    # Real stereo marimba acoustic body tucked softly beneath harp (exact pitch!)
    mar = bank_marimba.render_note(m, duration_s=1.1, fade_out_s=0.18)
    mixer.add_event(mar, t0, gain=0.10 * v, pan=pan, reverb_send=0.25)

    # ASMR tactile string pluck micro-transient (2ms pre-attack for hyper-real physics!)
    pluck = foley.string_pluck_transient(sa.midi_to_hz(m), vel=v, material="crystal")
    mixer.add_event(pluck, max(0.0, t0 - 0.002), gain=0.042 * v, pan=pan, reverb_send=0.12, itd_ms=0.22)

# Real 24-bit Stereo VCSL Handchimes Halo + Glass Micro-Clink on Soprano Melody notes!
for i in range(len(MEL_T)):
    t0 = float(MEL_T[i])
    m = int(MEL_MIDI[i])
    v = float(MEL_VEL[i])
    pan = float(np.clip(MEL_X[MEL_IDX[i]] * 0.45 + 0.08, -0.50, 0.52))

    # Real 24-bit stereo crystal handchime sustain floating as ethereal halo around Steinway!
    ch = bank_chimes.render_note(m, duration_s=3.2, fade_out_s=0.45)
    mixer.add_event(ch, t0 + 0.006, gain=0.18 * v, pan=pan, reverb_send=0.64)

    # Subtle tactile crystal-on-gold chime attack clink
    clink = foley.glass_clink(freq_hz=min(4200.0, sa.midi_to_hz(m) * 4.0), vel=v)
    mixer.add_event(clink, max(0.0, t0 - 0.001), gain=0.030 * v, pan=pan, reverb_send=0.16)

    # Brushed-gold bridge sympathetic shimmer on peak melody notes
    if v >= 0.86:
        shim = foley.brass_bridge_shimmer(sa.midi_to_hz(m), dur_s=2.0, vel=v)
        mixer.add_event(shim, t0 + 0.015, gain=0.036 * v, pan=pan * 0.5, reverb_send=0.55)

# Felt Hammer Thump + Damper Pedal Breath on Bass Chord Changes!
for i in range(len(BASS_T)):
    t0 = float(BASS_T[i])
    v = float(BASS_VEL[i])
    pan = float(np.clip(BASS_X[BASS_IDX[i]] * 0.35, -0.35, 0.35))
    root_m = int(min(x for x in BASS_NOTES[i] if x > 0))

    thump = foley.felt_hammer_thump(vel=v, base_hz=min(115.0, max(72.0, sa.midi_to_hz(root_m + 12))))
    mixer.add_event(thump, max(0.0, t0 - 0.003), gain=0.068 * v, pan=pan * 0.4, reverb_send=0.10)

    if i > 0:
        breath = foley.pedal_damper_breath(dur_s=0.20, vel=0.55)
        mixer.add_event(breath, max(0.0, t0 - 0.075), gain=0.028, pan=0.0, reverb_send=0.14)

# Whisper-delicate Horological Brass Lock Click right as the Lunar Ring snaps shut before Bar 5 b4!
lock_snick = foley.glass_clink(freq_hz=2600.0, vel=0.55)
mixer.add_event(lock_snick, max(0.0, T_AWAKEN - 0.24), gain=0.024, pan=0.0, reverb_send=0.20)
lock_shim = foley.brass_bridge_shimmer(sa.midi_to_hz(68), dur_s=2.4, vel=0.72)
mixer.add_event(lock_shim, max(0.0, T_AWAKEN - 0.22), gain=0.036, pan=0.0, reverb_send=0.58)

# Velvet Mono Sub-Bass Blooms at emotional architectural landmarks!
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(40), dur_s=2.8, vel=0.75), T_EMAJOR, gain=0.095, to_sub=True)
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(35), dur_s=2.4, vel=0.80), T_CLIMAX, gain=0.085, to_sub=True)
mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(35), dur_s=3.4, vel=0.90), T_BMAJOR, gain=0.110, to_sub=True)

# ---------------------------------------------------------------------------
# 6. Midnight Wooden Concert Hall Convolution Reverb + Broadcast Mobile Master!
# ---------------------------------------------------------------------------
qa = mixer.master_and_export(
    OUT_WAV,
    reverb_preset="midnight_hall",
    rt60_s=2.7,
    predelay_ms=28.0,
    wet_gain=0.42,
    target_lufs=-14.0,
    true_peak_db=-1.0,
    target_lra=9.5,
    phone_bass_warmth=0.24,
    presence_db=1.35,
    end_fade_s=0.35,
)
print(f"[moonlight_v2/sound] Complete -> {OUT_WAV}", flush=True)
