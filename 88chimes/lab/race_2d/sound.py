"""Broadcast-grade musical race score & ASMR foley for 88chimes/lab/race_2d/.

    /home/lm1/rifeenv/bin/python sound.py /home/lm1/88lab/race_2d/sim.npz /home/lm1/88lab/race_2d/race_2d.wav

Uses `studio_audio.py` (exact measured pitch tuning, zero octave bugs, VHQ soxr stereo samples,
dry 32-bit FluidSynth Steinway D / Concert Harp / Celesta / Strings stems, procedural tactile
foley, pre-delayed Abbey Road convolution hall reverb, and 2-pass linear FFmpeg loudnorm to
-14.0 LUFS / -1.0 dBTP) + writes a 320k MP3 preview alongside the master 24-bit WAV.
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import numpy as np

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import studio_audio as sa  # noqa: E402

# ---------------------------------------------------------------------------
# D Lydian / Major-9th Musical Palette (zero dissonance even under rapid hits!)
# ---------------------------------------------------------------------------
# Ascending leader ring-breakthrough fanfare pitches (Rings 1..10):
# D4, E4, F#4, A4, B4, C#5, D5, E5, F#5, A5 (pure radiant Lydian/Pentatonic ascent!)
RING_FANFARE_MIDI = [62, 64, 66, 69, 71, 73, 74, 76, 78, 81]

# Per-ring pentatonic/Lydian bounce pools (each ring rises organically in pitch & brightness)
RING_BOUNCE_POOLS = [
    [50, 57, 62, 64, 66],       # Ring 1: warm D3-F#4 Dmaj
    [52, 57, 62, 66, 69],       # Ring 2: Dmaj9 open
    [54, 57, 64, 66, 69],       # Ring 3: F#m7 / Dmaj9
    [55, 59, 62, 66, 69],       # Ring 4: Gmaj9 (Lydian lift!)
    [57, 61, 64, 66, 71],       # Ring 5: A6/9 tension before elimination
    [59, 62, 66, 69, 73],       # Ring 6: Bm11 post-elimination focus
    [55, 62, 66, 69, 73, 74],   # Ring 7: Gmaj9#11 soaring
    [57, 64, 66, 69, 73, 76],   # Ring 8: Aadd9 driving
    [59, 66, 69, 73, 74, 78],   # Ring 9: Bm9->A13 high tension
    [62, 66, 69, 73, 76, 78, 81],  # Ring 10: radiant Dmaj9 pinnacle!
]

# Marble voice offset (gives each of the 8 colors a slight melodic personality within the chord)
ORB_DEGREE_OFF = [0, 1, 2, 3, 4, 1, 2, 3]


def build_audio(sim_path: Path, out_wav: Path, out_mp3: Path | None = None) -> dict:
    d = np.load(str(sim_path))
    fps = int(d["fps"])
    n_frames = int(d["n_frames"])
    dur_s = n_frames / float(fps)

    t_gate = float(d["t_gate"])
    t_elim = float(d["t_elim"])
    t_nm1 = float(d["t_nearmiss_1"])
    t_nm2 = float(d["t_nearmiss_2"])
    t_slowmo_start = float(d["t_slowmo_start"])
    t_win = float(d["t_win"])
    t_second = float(d["t_second"])

    ev_t = d["ev_t"]
    ev_kind = d["ev_kind"]
    ev_orb = d["ev_orb"]
    ev_ring = d["ev_ring"]
    ev_x = d["ev_x"]
    ev_vel = d["ev_vel"]

    # Load exact pitch-corrected stereo sample banks via studio_audio
    marimba = sa.get_sample_bank("marimba")
    handchimes = sa.get_sample_bank("handchimes")
    glock = sa.get_sample_bank("glock")
    foley = sa.FoleySynth(seed=882)
    rng = np.random.default_rng(882)

    mixer = sa.StudioMixer(duration_s=dur_s, tail_s=4.5, loop_wrap=False)

    # Accumulate FluidSynth note lists for dry acoustic Concert Harp, Celesta, Steinway D, Strings
    harp_notes: list[tuple[float, float, int, int]] = []
    celesta_notes: list[tuple[float, float, int, int]] = []
    piano_notes: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = [(0.0, 110)]
    strings_notes: list[tuple[float, float, int, int]] = []

    def _pan_from_x(x_val: float) -> float:
        return float(np.clip(x_val / 1.05, -0.78, 0.78))

    # -----------------------------------------------------------------------
    # 1. Tribal Lock-In Intro (0.00s - 2.00s): Lush anticipation & countdown
    # -----------------------------------------------------------------------
    # Warm sustained obsidian-gold Dmaj9 foundation bloom
    piano_notes.extend([
        (0.04, 2.0, 38, 62),  # D2
        (0.06, 2.0, 50, 58),  # D3
        (0.10, 1.9, 57, 52),  # A3
        (0.14, 1.9, 64, 50),  # E4
    ])
    # Delicate ascending Concert Harp arpeggio across the 8 marbles waking up
    intro_arp = [62, 66, 69, 73, 74, 76, 78, 81]  # D4..A5 Dmaj9 shimmer
    for idx_a, midi_n in enumerate(intro_arp):
        ta = 0.12 + idx_a * 0.21
        vel_a = int(58 + idx_a * 4)
        harp_notes.append((ta, 1.45, midi_n, vel_a))
        pan_a = -0.55 + 1.10 * (idx_a / 7.0)
        mixer.add_event(
            foley.string_pluck_transient(sa.midi_to_hz(midi_n), vel=0.32, material="harp"),
            ta, gain=0.12, pan=pan_a, reverb_send=0.18,
        )
    # 3 subtle tactile countdown ticks at 0.50s, 1.00s, 1.50s
    for idx_c, tc in enumerate((0.50, 1.00, 1.50)):
        mixer.add_event(
            foley.felt_hammer_thump(vel=0.42 + 0.10 * idx_c, base_hz=88.0 + 8.0 * idx_c),
            tc, gain=0.22, pan=0.0, reverb_send=0.12,
        )
        celesta_notes.append((tc, 0.55, 74 + idx_c * 2, 48 + idx_c * 8))

    # Subtle damper lift breath right before gate snaps open
    mixer.add_event(foley.pedal_damper_breath(dur_s=0.24, vel=0.65), t_gate - 0.18, gain=0.28, reverb_send=0.15)

    # -----------------------------------------------------------------------
    # 2. Continuous Warm Harmonic Bed (subtle evolving piano/string resonances)
    #    Keeps the 35s race feeling like an authored studio score without masking hits!
    # -----------------------------------------------------------------------
    # Gentle harmonic anchor chords placed on key narrative chapters
    chapters = [
        (t_gate, 4.2, [38, 50, 57, 66], 64),          # Dmaj9 on Gate Open
        (t_gate + 4.4, 4.4, [43, 55, 62, 66], 56),    # Gmaj9
        (t_elim, 3.6, [35, 47, 54, 62, 64], 80),      # Bm11 dramatic shutter drop!
        (t_elim + 3.9, 4.8, [43, 55, 62, 66, 73], 58),# Gmaj9#11 Final 4 chase
        (t_elim + 9.0, 4.8, [45, 57, 64, 69, 73], 62),# Aadd9 rising drive
        (t_elim + 13.0, 3.8, [47, 54, 62, 66, 73], 56),  # Bm9 pre-climax continuity (no lull!)
        (t_slowmo_start - 0.15, 2.5, [45, 52, 57, 64], 56),  # A9sus4 slow-mo suspension!
    ]
    for tc, cdur, notes_c, cvel in chapters:
        if 0.0 <= tc < t_win - 0.25:
            piano_pedals.append((max(0.0, tc - 0.04), 0))
            piano_pedals.append((tc + 0.02, 118))
            for idx_n, mn in enumerate(notes_c):
                piano_notes.append((tc + idx_n * 0.022, cdur, mn, max(36, cvel - idx_n * 3)))
            # Subtle velvet string halo under Final 4 & slow-mo tension
            if tc >= t_elim + 3.0:
                for mn in notes_c[1:4]:
                    strings_notes.append((tc + 0.05, min(cdur, t_win - tc - 0.16), mn + 12, 46))

    # Subtle pulsing harp anticipation bridge between Final Ring entry and Slow-Mo so tension never dips!
    t_bridge = t_elim + 12.6
    bridge_pitches = [66, 69, 73, 74, 76, 73, 74, 78]
    b_idx = 0
    while t_bridge < t_slowmo_start - 0.35:
        mn_b = bridge_pitches[b_idx % len(bridge_pitches)]
        harp_notes.append((t_bridge, 0.95, mn_b, 48 + (b_idx % 3) * 5))
        t_bridge += 0.42
        b_idx += 1

    # -----------------------------------------------------------------------
    # 3. Physics-Driven Musical & Tactile Foley Events
    # -----------------------------------------------------------------------
    # Clean polyphonic density gates so rapid multi-ball bounces stay melodic & crisp!
    last_bounce_t = -1.0
    last_click_t = -1.0
    last_pass_t = -1.0
    bounce_step = 0

    # Micro-breath quiet window: 120ms right before t_win (breathless anticipation!)
    breath_start = t_win - 0.135
    breath_end = t_win - 0.008

    for idx_e in range(len(ev_t)):
        t = float(ev_t[idx_e])
        kind = int(ev_kind[idx_e])
        orb = int(ev_orb[idx_e])
        ri = int(ev_ring[idx_e])
        x_val = float(ev_x[idx_e])
        vel = float(np.clip(ev_vel[idx_e], 0.15, 1.0))
        pan = _pan_from_x(x_val)

        # Preserve the 120ms micro-breath before Ring 10 breakout by ducking minor chatter
        in_breath = (breath_start <= t <= breath_end) and kind in (0, 1, 2)
        if in_breath:
            continue

        # --- kind 5: GATE UNLOCK (t = 2.00s) ---
        if kind == 5:
            mixer.add_event(
                foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=1.4, vel=0.72),
                t, gain=0.45, pan=0.0, reverb_send=0.0, to_sub=True,
            )
            mixer.add_event(
                foley.brass_bridge_shimmer(sa.midi_to_hz(62), dur_s=1.5, vel=0.55),
                t, gain=0.22, pan=0.0, reverb_send=0.40,
            )
            for k_g, mn in enumerate([62, 66, 69, 74, 78]):
                harp_notes.append((t + k_g * 0.028, 1.35, mn, 82 + k_g * 4))
            celesta_notes.append((t + 0.04, 1.2, 81, 86))

        # --- kind 0: RING WALL BOUNCE (tuned marimba + harp/celesta musical pulses) ---
        elif kind == 0:
            # Slightly tighter gate during chaotic 8-ball phase, freer during Final 4
            min_gap = 0.072 if t < t_elim else (0.052 if t < t_slowmo_start else 0.095)
            if t - last_bounce_t < min_gap:
                continue
            last_bounce_t = t

            r_clamped = max(0, min(9, ri))
            pool = RING_BOUNCE_POOLS[r_clamped]
            deg = (bounce_step + ORB_DEGREE_OFF[orb % 8]) % len(pool)
            midi_n = pool[deg]
            bounce_step += 1

            # Soften bounces slightly during slow-mo photo finish so heartbeat shines
            sm_duck = 0.55 if (t_slowmo_start <= t < t_win) else 1.0
            h_vel = sa.humanize_velocity(0.42 + 0.45 * vel, rng=rng) * sm_duck

            # Primary voice: lush acoustic VSCO2 stereo marimba (strictly pitch-accurate!)
            m_sig = marimba.render_note(float(midi_n), duration_s=0.95, fade_out_s=0.16)
            mixer.add_event(
                m_sig, t,
                gain=0.30 * h_vel,
                pan=pan,
                reverb_send=0.34,
                itd_ms=0.35,
            )
            # Alternate delicate Concert Harp or Celesta harmonic doubling on accented bounces
            if vel > 0.52:
                if bounce_step % 2 == 0:
                    harp_notes.append((t, 0.95, midi_n + 12, int(44 + 44 * h_vel)))
                else:
                    celesta_notes.append((t, 0.70, min(93, midi_n + 12), int(38 + 38 * h_vel)))

            # Subtle wooden/ceramic tap micro-foley for tactile ASMR feel
            mixer.add_event(
                foley.string_pluck_transient(sa.midi_to_hz(midi_n), vel=0.35 * h_vel, material="harp"),
                t, gain=0.11 * h_vel, pan=pan, reverb_send=0.12,
            )

        # --- kind 1: MARBLE-ON-MARBLE CERAMIC CLICK ---
        elif kind == 1:
            if t - last_click_t < 0.065:
                continue
            last_click_t = t
            sm_duck = 0.55 if (t_slowmo_start <= t < t_win) else 1.0
            f_clink = 2450.0 + (orb % 8) * 185.0 + float(rng.uniform(-90.0, 90.0))
            mixer.add_event(
                foley.glass_clink(freq_hz=f_clink, vel=0.55 * vel),
                t, gain=0.13 * sm_duck, pan=pan, reverb_send=0.22, itd_ms=0.30,
            )

        # --- kind 2: SECONDARY MARBLE RING PASS (delicate harp/glock shimmer) ---
        elif kind == 2:
            if t - last_pass_t < 0.085:
                continue
            last_pass_t = t
            r_c = max(0, min(9, ri))
            midi_n = RING_FANFARE_MIDI[r_c]
            harp_notes.append((t, 1.15, midi_n, int(56 + 24 * vel)))
            g_sig = glock.render_note(float(midi_n + 12), duration_s=0.90, fade_out_s=0.18)
            mixer.add_event(g_sig, t, gain=0.10 * vel, pan=pan, reverb_send=0.45)

        # --- kind 3: LEADER RING BREAKTHROUGH (ascending Lydian fanfare chime!) ---
        elif kind == 3:
            r_c = max(0, min(9, ri))
            midi_root = RING_FANFARE_MIDI[r_c]
            # Luminous stereo Handchimes + Celesta octave + warm fifth harp sparkle + brass halo!
            hc_sig = handchimes.render_note(float(midi_root), duration_s=2.2, fade_out_s=0.35)
            mixer.add_event(hc_sig, t, gain=0.36, pan=pan * 0.65, reverb_send=0.50)

            hc_hi = handchimes.render_note(float(midi_root + 12), duration_s=1.8, fade_out_s=0.30)
            mixer.add_event(hc_hi, t + 0.018, gain=0.20, pan=-pan * 0.35, reverb_send=0.56)

            celesta_notes.append((t, 1.5, midi_root + 12, 86))
            harp_notes.append((t, 1.6, midi_root, 84))
            harp_notes.append((t + 0.045, 1.4, midi_root + 7, 74))

            mixer.add_event(
                foley.brass_bridge_shimmer(sa.midi_to_hz(midi_root), dur_s=1.4, vel=0.55),
                t, gain=0.18, pan=pan * 0.5, reverb_send=0.45,
            )
            # Crisp subtle sub-accent on outer ring breakthroughs (Rings 6..9)
            if r_c >= 5:
                sub_f = sa.midi_to_hz(midi_root - 24)
                mixer.add_event(
                    foley.velvet_sub_bloom(max(55.0, sub_f), dur_s=0.85, vel=0.48),
                    t, gain=0.26, pan=0.0, reverb_send=0.0, to_sub=True,
                )

        # --- kind 4: LIP NEAR-MISS GRAZE (sharp crystal edge-ping + tense deflection!) ---
        elif kind == 4:
            # Make the two showcase near-misses (Ring 7 & Ring 9) extra vivid & dramatic!
            is_hero_nm = (abs(t - t_nm1) < 0.08) or (abs(t - t_nm2) < 0.08)
            g_gain = 0.34 if is_hero_nm else 0.14
            mixer.add_event(
                foley.glass_clink(freq_hz=3180.0 if is_hero_nm else 2750.0, vel=0.88 if is_hero_nm else 0.55),
                t, gain=g_gain, pan=pan, reverb_send=0.32, itd_ms=0.35,
            )
            if is_hero_nm:
                # Lydian #4 crystal ping (G#5 = 80) + quick felt gasp thump!
                celesta_notes.append((t, 0.75, 80, 92))
                mixer.add_event(
                    foley.felt_hammer_thump(vel=0.68, base_hz=112.0),
                    t, gain=0.30, pan=pan * 0.4, reverb_send=0.15,
                )

        # --- kind 6: ELIMINATION SHUTTER TWIST (low damper-thump + dramatic lock!) ---
        elif kind == 6:
            # Pre-shutter breath
            mixer.add_event(
                foley.pedal_damper_breath(dur_s=0.22, vel=0.80),
                t - 0.14, gain=0.38, pan=0.0, reverb_send=0.18,
            )
            # Heavy, authoritative felt damper-thump + low sub-drop
            mixer.add_event(
                foley.felt_hammer_thump(vel=1.0, base_hz=70.0),
                t, gain=0.82, pan=0.0, reverb_send=0.20,
            )
            mixer.add_event(
                foley.velvet_sub_bloom(sa.midi_to_hz(35), dur_s=1.85, vel=0.95),  # B1 = 61.7 Hz!
                t, gain=0.68, pan=0.0, reverb_send=0.0, to_sub=True,
            )
            # Metallic shutter lock snap + low handchime toll
            mixer.add_event(
                foley.glass_clink(freq_hz=1520.0, vel=0.92),
                t + 0.006, gain=0.36, pan=0.0, reverb_send=0.35,
            )
            hc_low = handchimes.render_note(59.0, duration_s=2.4, fade_out_s=0.45)  # B3 toll
            mixer.add_event(hc_low, t + 0.015, gain=0.36, pan=0.0, reverb_send=0.52)

        # --- kind 7: SLOW-MO PHOTO-FINISH TRIGGER (heartbeat sub-ticks + 120ms micro-breath!) ---
        elif kind == 7:
            # Warm resonant slow-mo dive bloom
            mixer.add_event(
                foley.velvet_sub_bloom(sa.midi_to_hz(33), dur_s=1.6, vel=0.72),  # A1 = 55 Hz
                t, gain=0.48, pan=0.0, reverb_send=0.0, to_sub=True,
            )
            # High suspended string shimmer holding breath until 120ms micro-breath
            strings_notes.append((t + 0.06, max(0.4, (t_win - 0.14) - t), 76, 52))
            strings_notes.append((t + 0.25, max(0.4, (t_win - 0.14) - t - 0.19), 78, 48))

            # Heartbeat lub-dub sub-ticks leading right up to the 120ms micro-breath before t_win!
            hb_t = t + 0.16
            beat_idx = 0
            while hb_t < t_win - 0.24:
                intensity = 0.68 + 0.30 * min(1.0, (hb_t - t) / max(0.5, t_win - t))
                # "Lub" (deep warm sub-thump)
                mixer.add_event(
                    foley.felt_hammer_thump(vel=intensity, base_hz=66.0),
                    hb_t, gain=0.68, pan=0.0, reverb_send=0.10,
                )
                mixer.add_event(
                    foley.velvet_sub_bloom(62.0, dur_s=0.26, vel=0.58 * intensity),
                    hb_t, gain=0.42, pan=0.0, reverb_send=0.0, to_sub=True,
                )
                # "Dub" (softer, slightly higher 165ms later)
                if hb_t + 0.165 < t_win - 0.18:
                    mixer.add_event(
                        foley.felt_hammer_thump(vel=intensity * 0.74, base_hz=82.0),
                        hb_t + 0.165, gain=0.48, pan=0.0, reverb_send=0.10,
                    )
                # Subtle crystalline slow-mo pulse on top
                celesta_notes.append((hb_t, 0.45, 76 + (beat_idx % 2) * 2, int(46 + 18 * intensity)))
                hb_t += 0.54
                beat_idx += 1

            # 120ms Micro-Breath right before winner breaks Ring 10!
            mixer.add_event(
                foley.pedal_damper_breath(dur_s=0.14, vel=0.85),
                t_win - 0.125, gain=0.42, pan=0.0, reverb_send=0.20,
            )

        # --- kind 8: WINNER BREAKS RING 10! (Warm triumphant Dmaj9(#11) resolution!) ---
        elif kind == 8:
            # 1) Deep warm sub-fundamental bloom on D2 (73.4 Hz)
            mixer.add_event(
                foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=3.2, vel=0.95),
                t, gain=0.64, pan=0.0, reverb_send=0.0, to_sub=True,
            )
            # 2) Rich Steinway D Grand triumphant chord (D2, D3, A3, F#4, C#5, E5, A5)
            piano_pedals.append((max(0.0, t - 0.03), 0))
            piano_pedals.append((t + 0.01, 127))
            win_chord_p = [38, 50, 57, 66, 73, 76, 81]
            for i_c, mn in enumerate(win_chord_p):
                piano_notes.append((t + i_c * 0.014, 3.2, mn, min(115, 96 - i_c * 2)))
            # 3) Lush Strings Ensemble victory halo
            for mn in [50, 57, 66, 73, 78]:
                strings_notes.append((t + 0.04, 3.1, mn, 66))
            # 4) Sweeping radiant Concert Harp + Celesta golden spark cascade!
            sparkle_arp = [62, 66, 69, 73, 74, 76, 78, 81, 86, 88, 90]
            for i_s, mn in enumerate(sparkle_arp):
                ts_a = t + i_s * 0.042
                harp_notes.append((ts_a, 2.4, mn, 86))
                if i_s >= 4:
                    celesta_notes.append((ts_a + 0.015, 1.9, min(96, mn), 82))
            # 5) Handchimes & Glockenspiel crown chord + golden brass shimmer!
            for idx_h, mn in enumerate([74, 78, 81, 86]):
                hc_w = handchimes.render_note(float(mn), duration_s=3.0, fade_out_s=0.55)
                pan_w = -0.45 + 0.30 * idx_h
                mixer.add_event(hc_w, t + idx_h * 0.025, gain=0.30, pan=pan_w, reverb_send=0.58)
            gl_w = glock.render_note(86.0, duration_s=2.4, fade_out_s=0.50)
            mixer.add_event(gl_w, t + 0.05, gain=0.22, pan=0.0, reverb_send=0.60)
            mixer.add_event(
                foley.brass_bridge_shimmer(sa.midi_to_hz(74), dur_s=2.8, vel=0.72),
                t + 0.02, gain=0.26, pan=0.0, reverb_send=0.55,
            )

        # --- kind 9: RUNNER-UP PHOTO-FINISH CROSSING (delicate confirming sparkle) ---
        elif kind == 9:
            harp_notes.append((t, 1.8, 81, 74))
            celesta_notes.append((t, 1.5, 88, 72))

    # -----------------------------------------------------------------------
    # 4. Render Dry 32-Bit FluidSynth Stems & Sum into StudioMixer
    # -----------------------------------------------------------------------
    print(
        f"[sound] rendering FluidSynth stems: piano={len(piano_notes)}, harp={len(harp_notes)}, "
        f"celesta={len(celesta_notes)}, strings={len(strings_notes)}",
        flush=True,
    )
    if piano_notes:
        st_piano = sa.render_fluidsynth_stem(
            piano_notes, dur_s + 2.0, program=0, pedal_events=piano_pedals,
            gain=0.68, felt_warmth=True,
        )
        mixer.add_stem(st_piano, gain=0.54, reverb_send=0.40)

    if harp_notes:
        st_harp = sa.render_fluidsynth_stem(
            harp_notes, dur_s + 2.0, program=46, gain=0.65,
        )
        mixer.add_stem(st_harp, gain=0.46, reverb_send=0.44)

    if celesta_notes:
        st_cel = sa.render_fluidsynth_stem(
            celesta_notes, dur_s + 2.0, program=8, gain=0.62,
        )
        mixer.add_stem(st_cel, gain=0.38, reverb_send=0.48)

    if strings_notes:
        st_str = sa.render_fluidsynth_stem(
            strings_notes, dur_s + 2.0, program=48, gain=0.55,
        )
        mixer.add_stem(st_str, gain=0.26, reverb_send=0.52)

    # -----------------------------------------------------------------------
    # 5. Master to -14.0 LUFS / -1.0 dBTP (strict 2-pass linear loudnorm!)
    # -----------------------------------------------------------------------
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    qa = mixer.master_and_export(
        out_wav=out_wav,
        reverb_preset="crystal_vault",
        rt60_s=2.45,
        predelay_ms=24.0,
        wet_gain=0.40,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=9.0,
        phone_bass_warmth=0.24,
        presence_db=1.3,
        end_fade_s=0.40,
    )

    # Export 320k MP3 preview for direct listening audit
    mp3_path = out_mp3 if out_mp3 is not None else out_wav.with_name(out_wav.stem + "_preview.mp3")
    subprocess.run(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(out_wav),
            "-c:a", "libmp3lame", "-b:a", "320k", "-ar", "48000",
            str(mp3_path),
        ],
        check=True,
    )
    print(f"[sound] preview MP3 written: {mp3_path}", flush=True)
    return qa


def main() -> None:
    sim_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/race_2d/sim.npz")
    out_wav = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/race_2d/race_2d.wav")
    out_mp3 = Path(sys.argv[3]) if len(sys.argv) > 3 else out_wav.with_name("race_2d_preview.mp3")
    build_audio(sim_path, out_wav, out_mp3)


if __name__ == "__main__":
    main()
