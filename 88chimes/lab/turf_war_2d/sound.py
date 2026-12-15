"""Broadcast-grade musical & ASMR audio renderer for `turf_war_2d` (4-Color Pong Wars, 36.00s).

Run with `/home/lm1/rifeenv/bin/python`:
    ~/rifeenv/bin/python sound.py [/home/lm1/88lab/turf_war_2d/sim.npz] [/home/lm1/88lab/turf_war_2d/turf_war_2d.wav]

Layers (100% frame-locked to `sim.npz` video timestamps, including 0.35x slowmo):
  1. Warm VSCO2 Stereo Marimba + Tactile Ceramic/Wood Tile Clicks on tile flips:
     D Lydian / Dmaj9 minimalist harmonic lattice, stereo-panned to board X-position,
     with smart per-ball & global polyphony rate-limiting so rapid surges shimmer cleanly
     like Steve Reich mallet music with ZERO mud or harshness.
  2. Shimmering Concert Celesta (FluidSynth GM 8) + VSCO2 Glockenspiel:
     Opening 2.0s lock-in pulse + launch chord, sparkling ascending arpeggios on Surge/Showdown
     shockwave splashes & severed-island domino cascades.
  3. Dramatic Deep Brass/Strings (FluidSynth GM 60 French Horn + GM 48 Strings) + Handchimes +
     Mono Sub-Bloom (`to_sub=True`) + Crystal Shatter Clinks on each of the 3 eliminations
     and phase-shift swells at SURGE MODE (10s) and FINAL SHOWDOWN (20s).
  4. Micro-Breath Inhale (`pedal_damper_breath`) entering 0.35x slowmo -> Radiant Triumphant
     Dmaj9 Victory Crown Chord (Steinway D Grand + Strings + Horn + Celesta + Handchimes + Sub)
     blooming into the 36.0s finale.
  5. `midnight_hall` True-Stereo Convolution Reverb + mobile-first `-14.0 LUFS / -1.0 dBTP`
     2-pass `linear` broadcast mastering -> 24-bit/48kHz WAV + 320 kbps MP3 preview!
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

LAB_DIR = Path(__file__).resolve().parent.parent
if str(LAB_DIR) not in sys.path:
    sys.path.insert(0, str(LAB_DIR))

import studio_audio as sa  # noqa: E402

SR = sa.SR


def make_ceramic_wood_click(rng: np.random.Generator, freq_hz: float, vel: float = 0.7) -> np.ndarray:
    """Crisp 16 ms tactile luxury ceramic/wood tile-flip click (mahjong/domino snap, zero harsh fizz)."""
    n = int(0.022 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    bp = butter(2, (1100.0, 3800.0), "band", fs=SR, output="sos")
    tap = sosfilt(bp, noise).astype(np.float32) * np.minimum(1.0, t / 0.001) * np.exp(-t * 240.0)
    # Warm resonant ceramic/wood body mode
    f_body = float(np.clip(freq_hz * 1.5, 520.0, 2200.0))
    body = np.sin(2.0 * math.pi * f_body * t) * np.minimum(1.0, t / 0.0008) * np.exp(-t * 175.0)
    sig = (tap * 0.95 + body * 0.55)
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.55 * vel).astype(np.float32)


def make_gold_rim_tick(rng: np.random.Generator, vel: float = 0.5) -> np.ndarray:
    """Ultra-delicate brushed-gold arena rim touch (subtle champagne-metal tactile micro-ping)."""
    n = int(0.040 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    sig = (
        0.55 * np.sin(2.0 * math.pi * 2180.0 * t) * np.exp(-t * 140.0)
        + 0.30 * np.sin(2.0 * math.pi * 3420.0 * t) * np.exp(-t * 195.0)
        + 0.15 * np.sin(2.0 * math.pi * 5110.0 * t) * np.exp(-t * 260.0)
    ) * np.minimum(1.0, t / 0.0007)
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.45 * vel).astype(np.float32)


def build_audio(sim_path: Path, out_wav: Path, mp3_preview: Path | None = None) -> dict[str, float]:
    d = np.load(sim_path)
    dur = float(d["dur"])
    t_launch = float(d["t_launch"])
    t_surge = float(d["t_surge"])
    t_showdown = float(d["t_showdown"])
    slowmo_start_t = float(d["slowmo_start_t"])

    flip_t = d["flip_t_vis"] if "flip_t_vis" in d else d["flip_t"]
    flip_row = d["flip_row"]
    flip_col = d["flip_col"]
    flip_new = d["flip_new"]
    flip_ball = d["flip_ball"]
    flip_is_splash = d["flip_is_splash"]
    flip_x = d["flip_x"]

    wall_t = d["wall_t"]
    wall_x = d["wall_x"]
    b2b_t = d["b2b_t"]
    b2b_x = d["b2b_x"]

    elim_t = d["elim_t"]
    elim_pos = d["elim_pos"]
    t_win = float(elim_t[2])
    arena_half_w = float(d["arena_w"]) * 0.5

    # Sort flip events by visual timestamp so rate-limiting is strictly chronological
    order = np.argsort(flip_t, kind="stable")
    flip_t = flip_t[order]
    flip_row = flip_row[order]
    flip_col = flip_col[order]
    flip_new = flip_new[order]
    flip_ball = flip_ball[order]
    flip_is_splash = flip_is_splash[order]
    flip_x = flip_x[order]

    print(
        f"[turf_war_2d/sound] Synthesizing {dur:.2f}s broadcast audio "
        f"({len(flip_t)} flips, elims={[round(float(x), 2) for x in elim_t]})...",
        flush=True,
    )

    rng = np.random.default_rng(int(d["seed"]) + 88)
    foley = sa.FoleySynth(seed=884)
    bank_marimba = sa.get_sample_bank("marimba")
    bank_glock = sa.get_sample_bank("glock")
    bank_chimes = sa.get_sample_bank("handchimes")

    tail_s = 3.2
    stem_dur = dur + tail_s
    mixer = sa.StudioMixer(duration_s=dur, tail_s=tail_s, loop_wrap=False)

    # Harmonic D Lydian / Dmaj9 scale lattices per phase (warm, hypnotic, zero dissonance!)
    scale_p1 = [57, 62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86]       # Dmaj9 (0..10s)
    scale_p2 = [59, 62, 64, 66, 67, 69, 71, 74, 76, 78, 81, 83, 86]   # Bm9 / Gmaj9 lift (10..20s)
    scale_p3 = [57, 61, 62, 64, 66, 68, 69, 71, 73, 74, 76, 78, 81, 83, 86]  # Radiant D Lydian (20s+)

    # Subtle per-faction register personality so viewers subconsciously hear all 4 colors!
    color_idx_bias = [0, 2, -1, 1]  # Amber warm, Cyan airy-high, Crimson bold-low, Emerald bright-mid

    def pick_midi(t_s: float, row: int, col: int, color_id: int) -> int:
        sc = scale_p1 if t_s < t_surge else (scale_p2 if t_s < t_showdown else scale_p3)
        # Higher on board (row 0 = top) + rightward gentle rise
        pos_norm = ((15 - row) * 0.78 + col * 0.22) / 15.0
        idx = int(round(pos_norm * (len(sc) - 3))) + 1 + color_idx_bias[color_id]
        idx = max(0, min(len(sc) - 1, idx))
        return int(sc[idx])

    celesta_notes: list[tuple[float, float, int, int]] = []
    celesta_pans: list[tuple[float, float]] = []
    strings_notes: list[tuple[float, float, int, int]] = []
    horn_notes: list[tuple[float, float, int, int]] = []
    piano_notes: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = [(0.0, 0)]

    # -----------------------------------------------------------------------
    # 1. Opening 2.0s Lock-In Hook ("Pick your color before it starts")
    # -----------------------------------------------------------------------
    # 3 inviting warm marimba + celesta shimmer pulses leading cleanly into Launch @ 2.00s!
    intro_beats = [
        (0.20, 62, 74, -0.35, 0.56),
        (0.78, 66, 78, +0.35, 0.62),
        (1.36, 69, 81, -0.18, 0.70),
    ]
    for tb, m_lo, m_hi, pan_b, vel_b in intro_beats:
        note_m = bank_marimba.render_note(m_lo, duration_s=0.95, fade_out_s=0.22)
        mixer.add_event(note_m, tb, gain=0.24 * vel_b, pan=pan_b, reverb_send=0.45, itd_ms=0.22)
        celesta_notes.append((tb, 0.75, m_hi, int(round(62 * vel_b))))
        celesta_pans.append((tb, -pan_b * 0.6))
        clk = make_ceramic_wood_click(rng, sa.midi_to_hz(m_lo), vel=0.38 * vel_b)
        mixer.add_event(clk, tb, gain=0.12, pan=pan_b, reverb_send=0.14)

    # Crisp Launch Chord at t = 2.00s (all 4 marbles fire out!)
    for k, mp in enumerate((62, 66, 69, 73, 76)):
        t_st = t_launch + k * 0.016
        nm = bank_marimba.render_note(mp, duration_s=0.85, fade_out_s=0.20)
        mixer.add_event(nm, t_st, gain=0.16, pan=-0.45 + 0.225 * k, reverb_send=0.42)
        celesta_notes.append((t_st, 0.85, mp + 12, 68))
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=1.1, vel=0.55), t_launch, gain=0.18, to_sub=True)

    # -----------------------------------------------------------------------
    # 2. Tile Flips: Polyphony-Balanced Marimba + Ceramic Click + Celesta Cascades
    # -----------------------------------------------------------------------
    # Pre-compute local event density in a 0.25s sliding window so bursts self-balance smoothly
    n_flips = len(flip_t)
    last_marimba_global = -1.0
    last_marimba_ball = [-1.0, -1.0, -1.0, -1.0]
    last_click_global = -1.0
    last_celesta_cascade = -1.0
    last_glock_splash = -1.0
    cascade_step = 0

    # Window density helper using two pointers
    left_p = 0
    marimba_count = 0
    click_count = 0
    celesta_count = 0

    for k in range(n_flips):
        t_s = float(flip_t[k])
        if t_s > t_win + 0.02:
            continue
        while left_p < k and float(flip_t[left_p]) < t_s - 0.28:
            left_p += 1
        local_dens = k - left_p  # flips in trailing 280ms
        dens_atten = 1.0 / math.sqrt(1.0 + 0.08 * local_dens)

        # Clean goosebump micro-breath pocket right before the winning knockout!
        if slowmo_start_t + 0.04 <= t_s < t_win - 0.005:
            continue

        row = int(flip_row[k])
        col = int(flip_col[k])
        col_id = int(flip_new[k])
        b_id = int(flip_ball[k])
        kind = int(flip_is_splash[k])  # 0=direct, 1=splash, 2=orphan cascade
        pan = float(np.clip(float(flip_x[k]) / arena_half_w * 0.68, -0.72, 0.72))
        midi = pick_midi(t_s, row, col, col_id)
        freq = sa.midi_to_hz(midi)

        # Dynamic velocity with humanization
        phase_boost = 1.0 if t_s < t_surge else (1.06 if t_s < t_showdown else 1.12)
        vel = sa.humanize_velocity(0.68 * phase_boost, jitter=0.04, rng=rng)

        if kind == 0:
            # Direct tile hit: Marimba (rate-limited for sparkling Steve Reich clarity!)
            min_global = 0.042 if t_s < t_showdown else 0.036
            min_ball = 0.082 if t_s < t_showdown else 0.068
            if (t_s - last_marimba_global) >= min_global and (t_s - last_marimba_ball[b_id]) >= min_ball:
                note_dur = 0.44 if local_dens < 12 else (0.34 if local_dens < 28 else 0.25)
                nm = bank_marimba.render_note(midi, duration_s=note_dur, fade_out_s=0.10)
                g_m = 0.235 * vel * dens_atten
                mixer.add_event(nm, t_s, gain=g_m, pan=pan, reverb_send=0.33, itd_ms=0.22)
                last_marimba_global = t_s
                last_marimba_ball[b_id] = t_s
                marimba_count += 1

                # Every 4th melodic direct hit gets a gentle airy Celesta overtone whisper!
                if marimba_count % 4 == 0 and (t_s - last_celesta_cascade) >= 0.075:
                    c_midi = min(88, midi + 12)
                    c_vel = int(np.clip(round(42 * vel * dens_atten), 18, 72))
                    celesta_notes.append((t_s, 0.34, c_midi, c_vel))
                    celesta_pans.append((t_s, pan))
                    celesta_count += 1

            # Tactile ceramic/wood tile-flip click (can fire denser than melodic marimba!)
            if (t_s - last_click_global) >= 0.025:
                clk = make_ceramic_wood_click(rng, freq, vel=vel * 0.72)
                mixer.add_event(clk, t_s, gain=0.115 * dens_atten, pan=pan, reverb_send=0.13)
                last_click_global = t_s
                click_count += 1

        else:
            # Splash (1) or Severed Orphan Domino Cascade (2): shimmering Celesta & Glockenspiel arpeggio!
            min_cel_gap = 0.062 if t_s < t_showdown else 0.072
            if (t_s - last_celesta_cascade) >= min_cel_gap:
                sc = scale_p2 if t_s < t_showdown else scale_p3
                arp_m = sc[(cascade_step % (len(sc) - 3)) + 2] + (12 if kind == 2 else 0)
                arp_m = int(min(90, arp_m))
                c_vel = int(np.clip(round((50 if kind == 1 else 54) * vel * dens_atten), 22, 80))
                celesta_notes.append((t_s, 0.36 if kind == 2 else 0.28, arp_m, c_vel))
                celesta_pans.append((t_s, pan))
                last_celesta_cascade = t_s
                cascade_step += 1
                celesta_count += 1

            # Sparkling Glockenspiel crown on splash bursts (well-spaced!)
            if kind == 1 and (t_s - last_glock_splash) >= 0.28:
                gm = bank_glock.render_note(min(90, midi + 12), duration_s=0.72, fade_out_s=0.22)
                mixer.add_event(gm, t_s, gain=0.068 * vel, pan=pan, reverb_send=0.46)
                last_glock_splash = t_s

            # Crisp micro domino click on cascade wave
            if (t_s - last_click_global) >= 0.024:
                clk = make_ceramic_wood_click(rng, freq * 1.12, vel=0.56 * vel)
                mixer.add_event(clk, t_s, gain=0.095 * dens_atten, pan=pan, reverb_send=0.15)
                last_click_global = t_s
                click_count += 1

    print(
        f"[turf_war_2d/sound] Musical events: marimba={marimba_count}, clicks={click_count}, celesta={celesta_count}",
        flush=True,
    )

    # -----------------------------------------------------------------------
    # 3. Subtle Gold Arena Rim Ticks & Marble-vs-Marble Crystal Clinks
    # -----------------------------------------------------------------------
    last_wall_t = -1.0
    for k in range(len(wall_t)):
        tw = float(wall_t[k])
        if tw - last_wall_t >= 0.11 and tw < t_win:
            pan_w = float(np.clip(float(wall_x[k]) / arena_half_w * 0.72, -0.78, 0.78))
            tick = make_gold_rim_tick(rng, vel=0.55)
            mixer.add_event(tick, tw, gain=0.045, pan=pan_w, reverb_send=0.18)
            last_wall_t = tw

    for k in range(len(b2b_t)):
        tb = float(b2b_t[k])
        pan_b = float(np.clip(float(b2b_x[k]) / arena_half_w * 0.65, -0.70, 0.70))
        clink = foley.glass_clink(freq_hz=2350.0 + float(rng.uniform(-180, 240)), vel=0.72)
        mixer.add_event(clink, tb, gain=0.11, pan=pan_b, reverb_send=0.36)

    # -----------------------------------------------------------------------
    # 4. Escalation Phase Swells (10.0s SURGE MODE & 20.0s FINAL SHOWDOWN)
    # -----------------------------------------------------------------------
    # SURGE MODE (10.0s): Warm Gmaj9 Strings + Handchimes harmonic lift
    for mp in (55, 62, 66, 71):
        strings_notes.append((t_surge, 1.55, mp, 62))
    for k, mp in enumerate((74, 78, 83)):
        ch = bank_chimes.render_note(mp, duration_s=1.5, fade_out_s=0.35)
        mixer.add_event(ch, t_surge + k * 0.035, gain=0.075, pan=-0.3 + 0.3 * k, reverb_send=0.55)
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(43), dur_s=1.4, vel=0.58), t_surge, gain=0.18, to_sub=True)

    # FINAL SHOWDOWN (20.0s): Dramatic A11/D Strings + French Horn tension lift
    for mp in (45, 57, 64, 69, 73):
        strings_notes.append((t_showdown, 1.85, mp, 72))
    for mp in (45, 52, 57):
        horn_notes.append((t_showdown, 1.45, mp, 68))
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(45), dur_s=1.7, vel=0.68), t_showdown, gain=0.22, to_sub=True)

    # -----------------------------------------------------------------------
    # 5. Dramatic Elimination Chords + Shatter Droplets (1st & 2nd Elims)
    # -----------------------------------------------------------------------
    elim_chords = [
        # 1st elimination: Deep Bm9 brass/strings resonance (F#2, B2, D3, F#3, A3, C#4)
        (47, [47, 54, 59, 62, 66, 69], [47, 54, 59], [71, 78, 83]),
        # 2nd elimination: Urgent F#m9/A tension chord launching FINAL 1v1!
        (42, [42, 49, 54, 57, 61, 64], [42, 49, 54], [69, 76, 81]),
    ]
    for k in range(2):
        te = float(elim_t[k])
        pan_e = float(np.clip(float(elim_pos[k, 0]) / arena_half_w * 0.65, -0.70, 0.70))
        sub_midi, str_chord, hrn_chord, chm_chord = elim_chords[k]

        # Deep warm sub impact
        mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(sub_midi), dur_s=2.0, vel=0.86), te, gain=0.30, to_sub=True)
        mixer.add_event(foley.felt_hammer_thump(vel=0.82, base_hz=86.0), te, gain=0.20, pan=pan_e * 0.3, reverb_send=0.20)

        # Warm brass + strings dramatic chord
        for mp in str_chord:
            strings_notes.append((te, 1.85, mp, 82))
        for mp in hrn_chord:
            horn_notes.append((te, 1.55, mp, 86))

        # Resonant handchimes elimination toll
        for idx_c, mp in enumerate(chm_chord):
            ch = bank_chimes.render_note(mp, duration_s=1.9, fade_out_s=0.45)
            mixer.add_event(ch, te + idx_c * 0.025, gain=0.10, pan=pan_e * 0.5 + (-0.25 + 0.25 * idx_c), reverb_send=0.58)

        # Shattering ceramic/crystal marble droplets radiating from elim_pos!
        for j in range(5):
            cl = foley.glass_clink(freq_hz=1850.0 + j * 420.0 + float(rng.uniform(-90, 90)), vel=0.72 - 0.09 * j)
            mixer.add_event(cl, te + j * 0.028, gain=0.11, pan=float(np.clip(pan_e + rng.uniform(-0.22, 0.22), -0.8, 0.8)), reverb_send=0.42)

    # -----------------------------------------------------------------------
    # 6. Micro-Breath Before Final Conquest + Radiant Triumphant Victory Chord!
    # -----------------------------------------------------------------------
    # Delicate felt damper breath + crystal shimmer inhale right as 0.35x micro-slowmo engages!
    breath_dur = max(0.20, t_win - slowmo_start_t)
    mixer.add_event(foley.pedal_damper_breath(dur_s=breath_dur, vel=0.78), slowmo_start_t, gain=0.26, pan=0.0, reverb_send=0.52)
    # Soft ascending Celesta inhale arpeggio right into the winning knockout!
    inhale_notes = (73, 76, 78, 81, 85)
    for idx_i, mp in enumerate(inhale_notes):
        t_in = slowmo_start_t + (idx_i / len(inhale_notes)) * (breath_dur * 0.85)
        celesta_notes.append((t_in, 0.55, mp, 52 + idx_i * 7))
        celesta_pans.append((t_in, -0.45 + 0.22 * idx_i))

    # RADIANT TRIUMPHANT Dmaj9 VICTORY CROWN CHORD @ t_win (33.07s -> 36.00s)!
    pan_win = float(np.clip(float(elim_pos[2, 0]) / arena_half_w * 0.55, -0.60, 0.60))
    win_dur = max(2.2, dur - t_win + 0.6)

    # Deep mono sub-fundamental (D2 = 73.42 Hz + D1 harmonic warmth via D2)
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=2.8, vel=0.95), t_win, gain=0.34, to_sub=True)
    mixer.add_event(foley.felt_hammer_thump(vel=0.90, base_hz=74.0), t_win, gain=0.22, pan=0.0, reverb_send=0.22)

    # Shatter droplets on final eliminated rival marble!
    for j in range(6):
        cl = foley.glass_clink(freq_hz=2050.0 + j * 390.0, vel=0.78 - 0.08 * j)
        mixer.add_event(cl, t_win + j * 0.032, gain=0.11, pan=float(np.clip(pan_win + rng.uniform(-0.3, 0.3), -0.82, 0.82)), reverb_send=0.46)

    # Grand rolled Steinway D Dmaj9 triumph chord (full sustain pedal!)
    piano_pedals.append((max(0.0, t_win - 0.04), 0))
    piano_pedals.append((t_win + 0.008, 127))
    grand_voicing = [38, 45, 50, 57, 62, 66, 69, 73, 76, 81, 86]
    for idx_p, mp in enumerate(grand_voicing):
        piano_notes.append((t_win + idx_p * 0.015, win_dur, mp, 96 if idx_p < 5 else 88))

    # Lush wide Strings Ensemble + French Horn triumph crown!
    for mp in (38, 45, 50, 57, 62, 66, 69, 73, 76, 81):
        strings_notes.append((t_win + 0.02, win_dur, mp, 90))
    for mp in (45, 50, 57, 62):
        horn_notes.append((t_win + 0.02, min(2.4, win_dur), mp, 88))

    # Sparkling Celesta + Handchimes + Glockenspiel golden victory wave cascade!
    crown_arp = [74, 76, 78, 81, 85, 86, 88, 90, 93]
    for idx_a, mp in enumerate(crown_arp):
        t_a = t_win + 0.04 + idx_a * 0.055
        celesta_notes.append((t_a, 1.8, mp, 82 - idx_a * 3))
        celesta_pans.append((t_a, -0.58 + 0.145 * idx_a))
        if idx_a % 2 == 0:
            ch = bank_chimes.render_note(min(93, mp), duration_s=2.2, fade_out_s=0.5)
            mixer.add_event(ch, t_a, gain=0.10, pan=-0.52 + 0.13 * idx_a, reverb_send=0.62)
    mixer.add_event(foley.brass_bridge_shimmer(sa.midi_to_hz(74), dur_s=2.4, vel=0.62), t_win + 0.08, gain=0.14, pan=0.0, reverb_send=0.55)

    # -----------------------------------------------------------------------
    # 7. Render Dry FluidSynth Stems & Mix Into StudioMixer
    # -----------------------------------------------------------------------
    if celesta_notes:
        print(f"[turf_war_2d/sound] Rendering Celesta stem ({len(celesta_notes)} notes)...", flush=True)
        st_cel = sa.render_fluidsynth_stem(
            celesta_notes, total_dur_s=stem_dur, program=8, pan_events=celesta_pans, gain=0.56,
        )
        mixer.add_stem(st_cel, gain=0.31, reverb_send=0.48)

    if strings_notes:
        print(f"[turf_war_2d/sound] Rendering Strings stem ({len(strings_notes)} notes)...", flush=True)
        st_str = sa.render_fluidsynth_stem(
            strings_notes, total_dur_s=stem_dur, program=48, gain=0.55,
        )
        mixer.add_stem(st_str, gain=0.34, reverb_send=0.56)

    if horn_notes:
        print(f"[turf_war_2d/sound] Rendering French Horn brass stem ({len(horn_notes)} notes)...", flush=True)
        st_hrn = sa.render_fluidsynth_stem(
            horn_notes, total_dur_s=stem_dur, program=60, gain=0.58,
        )
        mixer.add_stem(st_hrn, gain=0.28, reverb_send=0.48)

    if piano_notes:
        print(f"[turf_war_2d/sound] Rendering Victory Steinway D stem ({len(piano_notes)} notes)...", flush=True)
        st_pno = sa.render_fluidsynth_stem(
            piano_notes, total_dur_s=stem_dur, program=0, pedal_events=piano_pedals, gain=0.62,
        )
        mixer.add_stem(st_pno, gain=0.46, reverb_send=0.52)

    # -----------------------------------------------------------------------
    # 8. True-Stereo Convolution Reverb + Linear -14.0 LUFS / -1.0 dBTP Master
    # -----------------------------------------------------------------------
    qa = mixer.master_and_export(
        out_wav,
        reverb_preset="midnight_hall",
        rt60_s=2.05,
        predelay_ms=22.0,
        wet_gain=0.34,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=9.0,
        phone_bass_warmth=0.22,
        presence_db=1.2,
        end_fade_s=0.18,
    )

    if mp3_preview is not None:
        mp3_preview.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-i", str(out_wav),
                "-c:a", "libmp3lame", "-b:a", "320k", "-ar", "48000",
                str(mp3_preview),
            ],
            check=True,
        )
        print(f"[turf_war_2d/sound] Wrote 320k MP3 preview -> {mp3_preview}", flush=True)

    return qa


def main() -> None:
    sim_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/turf_war_2d/sim.npz")
    out_wav = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/turf_war_2d/turf_war_2d.wav")
    mp3_preview = out_wav.parent / "turf_war_2d_preview.mp3"
    qa = build_audio(sim_path, out_wav, mp3_preview)
    if qa.get("norm_type") != "linear":
        print(f"[WARN] Expected linear loudnorm, got {qa.get('norm_type')!r}", flush=True)


if __name__ == "__main__":
    main()
