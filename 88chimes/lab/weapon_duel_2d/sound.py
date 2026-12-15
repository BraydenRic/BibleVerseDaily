"""Broadcast/ASMR Multi-Layer Combat Audio Renderer for `weapon_duel_2d`.

Uses `studio_audio.py` (`SampleBank`, `render_fluidsynth_stem`, `FoleySynth`, `StudioMixer`):
  1. Weapon-on-Weapon PARRY: Custom FM metallic steel-clash transient + real 24-bit stereo
     `vcsl/handchimes` + `vsco2ce` Glockenspiel + `brass_bridge_shimmer` + spark hiss.
  2. Rising Harmonic Body Hits: Dry FluidSynth Steinway Model D Grand (SWORD power-fifths
     climbing as +DMG scales) + Concert Celesta & Concert Harp (SPEAR crystalline intervals
     climbing as +REACH scales & HP tension skyrockets).
  3. Tactile Arena Foley: Stereo-panned architectural wall thumps + subtle glass body bumps.
  4. Viral Climax Architecture:
       - 3-beat crystalline intro lock-in pulse (`0.0s .. 1.8s`).
       - Deep sub-bloom + dramatic dissonance on the `<= 7 HP` near-miss slowmo.
       - Crisp 120ms micro-breath vacuum dip right before the final strike.
       - Massive mono sub-bass punch + metallic shatter + triumphant D-major-9 victory chord on KO.
  5. Mobile-first 2-pass linear broadcast mastering: `-14.0 LUFS / -1.0 dBTP` (24-bit / 48 kHz WAV)
     + 320 kbps MP3 preview for listening QA.

Run:
    /home/lm1/rifeenv/bin/python sound.py <sim.npz> <out.wav> [preview.mp3]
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

# Event enums matching sim.py
EV_WALL = 0
EV_BALL_BUMP = 1
EV_PARRY = 2
EV_BODY_HIT = 3
EV_KO = 4


# ---------------------------------------------------------------------------
# Custom Combat Synthesis Primitives (FM Steel Parry, Punchy Impact, Sub Drop)
# ---------------------------------------------------------------------------

def synth_fm_metallic_parry(
    rng: np.random.Generator,
    tension: float = 0.0,
    vel: float = 1.0,
) -> np.ndarray:
    """Razor-crisp stereo FM metallic broadsword-vs-lance parry clang + spark crackle."""
    dur_s = 0.42
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR

    # Pitch rises subtly (+25%) as HP tension peaks in late game / sudden death
    pitch_mul = 1.0 + 0.24 * float(np.clip(tension, 0.0, 1.0))

    # 4 inharmonic FM steel blade modes (crisp lower-mid steel ring + sparkling upper edge!)
    modes = [
        (885.0 * pitch_mul, 1420.0 * pitch_mul, 4.0, 19.0, 0.48),
        (1460.0 * pitch_mul, 2295.0 * pitch_mul, 3.6, 23.0, 0.56),
        (2680.0 * pitch_mul, 4120.0 * pitch_mul, 2.8, 32.0, 0.42),
        (4620.0 * pitch_mul, 6890.0 * pitch_mul, 2.1, 45.0, 0.28),
    ]
    l = np.zeros(n, dtype=np.float32)
    r = np.zeros(n, dtype=np.float32)
    for fc, fm, idx0, dec, amp in modes:
        mod_env = idx0 * np.exp(-t * (dec * 2.2))
        amp_env = np.exp(-t * dec)
        ph_l = float(rng.uniform(0.0, 2.0 * math.pi))
        ph_r = ph_l + float(rng.uniform(0.35, 1.15))
        l += amp * np.sin(2.0 * math.pi * fc * t + mod_env * np.sin(2.0 * math.pi * fm * t) + ph_l) * amp_env
        r += amp * np.sin(2.0 * math.pi * (fc * 1.005) * t + mod_env * np.sin(2.0 * math.pi * (fm * 0.996) * t) + ph_r) * amp_env

    # Razor-crisp 18 ms steel-edge spark transient + metallic scrape ring
    noise = rng.standard_normal((n, 2)).astype(np.float32)
    bp_spark = butter(2, (3400.0, 11200.0), "band", fs=SR, output="sos")
    spark = sosfilt(bp_spark, noise, axis=0).astype(np.float32)
    spark *= (np.minimum(1.0, t / 0.0005) * np.exp(-t * 115.0))[:, None]

    # Tight mid-clang steel anvil bite (700-2400 Hz, 32 ms)
    bp_body = butter(2, (720.0, 2400.0), "band", fs=SR, output="sos")
    body = sosfilt(bp_body, rng.standard_normal((n, 2)).astype(np.float32), axis=0).astype(np.float32)
    body *= (np.minimum(1.0, t / 0.0006) * np.exp(-t * 72.0))[:, None]

    sig = np.stack([l, r], axis=1) * 0.68 + spark * 0.92 + body * 0.68
    atk = np.minimum(1.0, t / 0.0006)
    sig *= atk[:, None]
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.92 * vel).astype(np.float32)


def synth_body_impact_punch(
    rng: np.random.Generator,
    is_sword: bool,
    power_frac: float,
    vel: float = 1.0,
) -> np.ndarray:
    """Tactile kinetic hit thump (heavier warm low-punch for SWORD, crisp whip-snap for SPEAR)."""
    dur_s = 0.22 if is_sword else 0.16
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR

    if is_sword:
        # Deep kinetic broadsword weight: 135 Hz -> 52 Hz pitch drop + warm chest snap
        f_hi = 140.0 + 30.0 * power_frac
        f_lo = 52.0 - 6.0 * power_frac
        f = f_lo + (f_hi - f_lo) * np.exp(-t * 48.0)
        thump = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 18.0)
        snap = sosfilt(
            butter(2, (800.0, 3600.0), "band", fs=SR, output="sos"),
            rng.standard_normal(n).astype(np.float32),
        ) * np.exp(-t * 140.0)
        sig = (thump * 0.92 + snap * 0.48) * np.minimum(1.0, t / 0.0012)
    else:
        # Razor-fast glacier lance strike: tight 185 -> 78 Hz punch + crisp crystalline click
        f = 78.0 + 115.0 * np.exp(-t * 62.0)
        thump = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 25.0)
        snap = sosfilt(
            butter(2, (1800.0, 6800.0), "band", fs=SR, output="sos"),
            rng.standard_normal(n).astype(np.float32),
        ) * np.exp(-t * 185.0)
        sig = (thump * 0.72 + snap * 0.62) * np.minimum(1.0, t / 0.0009)

    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.88 * vel).astype(np.float32)


def synth_ko_sub_drop(dur_s: float = 1.65, vel: float = 1.0) -> np.ndarray:
    """Cinema-grade mono sub-bass impact punch & deep D1/D2 drop for the Killing Blow."""
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f = 44.0 + 110.0 * np.exp(-t * 22.0)
    phase = 2.0 * math.pi * np.cumsum(f) / SR
    # Fundamental + soft 2nd harmonic so mobile speakers feel the punch too!
    body = 0.78 * np.sin(phase) + 0.22 * np.sin(2.0 * phase)
    env = np.minimum(1.0, t / 0.003) * np.exp(-t * 2.2)
    fade = min(n, int(0.25 * SR))
    env[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return (body * env * vel).astype(np.float32)


def synth_breath_inhale(rng: np.random.Generator, dur_s: float = 0.125, vel: float = 0.85) -> np.ndarray:
    """Delicate reverse-air crystalline inhale during the 120ms micro-breath before KO."""
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(1e-6, dur_s)
    raw = rng.standard_normal((n, 2)).astype(np.float32)
    bp = butter(2, (480.0, 2600.0), "band", fs=SR, output="sos")
    air = sosfilt(bp, raw, axis=0).astype(np.float32)
    # Swells smoothly into the exact final moment, then cuts dead-clean 4ms before KO!
    env = (u ** 1.8) * np.minimum(1.0, (1.0 - u) / 0.06)
    peak = float(np.max(np.abs(air))) + 1e-9
    return (air / peak * env[:, None] * 0.32 * vel).astype(np.float32)


# ---------------------------------------------------------------------------
# Main Audio Renderer
# ---------------------------------------------------------------------------

def build_audio(sim_path: Path, out_wav: Path, out_mp3: Path | None = None) -> dict[str, float]:
    d = np.load(sim_path)
    dur_s = float(d["dur"])
    arena_half = float(d["arena_half"])
    t_fight_start = float(d["t_fight_start"])
    t_nearmiss = float(d["t_nearmiss"])
    t_breath_start = float(d["t_breath_start"])
    t_ko = float(d["t_ko"])
    winner = int(d["winner"])

    ev_t = d["ev_t"]
    ev_type = d["ev_type"]
    ev_actor = d["ev_actor"]
    ev_x = d["ev_x"]
    ev_intensity = d["ev_intensity"]
    ev_dmg = d["ev_dmg"]
    ev_vhp = d["ev_victim_hp"]

    print(
        f"[weapon_duel_2d/sound] Rendering broadcast audio ({dur_s:.2f}s) | "
        f"KO @ {t_ko:.2f}s (breath {t_breath_start:.2f}s) | near-miss @ {t_nearmiss:.2f}s",
        flush=True,
    )

    rng = np.random.default_rng(2026)
    foley = sa.FoleySynth(seed=88201)
    chimes = sa.get_sample_bank("handchimes")
    glock = sa.get_sample_bank("glock")

    tail_s = 3.2
    total_stem_dur = dur_s + tail_s
    mixer = sa.StudioMixer(duration_s=dur_s, tail_s=tail_s, loop_wrap=False)

    # Dry FluidSynth note schedules
    piano_notes: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = [(0.0, 0)]
    celesta_notes: list[tuple[float, float, int, int]] = []
    celesta_pans: list[tuple[float, float]] = []
    harp_notes: list[tuple[float, float, int, int]] = []

    # D-minor dramatic rising scales for SWORD (warm lower-mid) & SPEAR (crystalline upper)
    # D minor harmonic/natural ascending pools
    sword_scale = [50, 53, 55, 57, 58, 60, 62, 64, 65, 67, 69, 70, 72, 74]  # D3 .. D5
    spear_scale = [69, 72, 74, 76, 77, 79, 81, 82, 84, 86, 88, 89, 91, 93]  # A4 .. A6
    parry_scale = [74, 77, 79, 81, 84, 86, 88, 89, 91, 93]                  # D5 .. A6

    # -----------------------------------------------------------------------
    # 1) Intro Lock-In Pulse (0.0s .. 1.80s — zero dead silence, crisp stakes!)
    # -----------------------------------------------------------------------
    intro_ticks = [(0.22, 62, 68), (0.74, 65, 74), (1.26, 69, 82)]
    for t_i, m_i, v_i in intro_ticks:
        celesta_notes.append((t_i, 0.55, m_i + 12, v_i))
        piano_notes.append((t_i, 0.65, m_i - 12, int(v_i * 0.72)))
        hc = chimes.render_note(m_i + 12, duration_s=1.1)
        mixer.add_event(hc, t_i, gain=0.14, pan=0.0, reverb_send=0.45)
        mixer.add_event(foley.felt_hammer_thump(vel=0.42, base_hz=86.0), t_i, gain=0.20, pan=0.0, reverb_send=0.06)

    # Launch swell at t_fight_start = 1.80s
    piano_notes.append((t_fight_start, 0.90, 38, 92))  # D2 anchor
    piano_notes.append((t_fight_start, 0.90, 50, 88))  # D3
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=0.95, vel=0.58), t_fight_start, gain=0.55, to_sub=True)

    # -----------------------------------------------------------------------
    # 2) Combat Events Loop (100% Frame-Exact to sim.npz!)
    # -----------------------------------------------------------------------
    sw_hit_i = 0
    sp_hit_i = 0
    parry_i = 0

    for idx in range(len(ev_t)):
        t0 = float(ev_t[idx])
        tp = int(ev_type[idx])
        actor = int(ev_actor[idx])
        pan = float(np.clip(float(ev_x[idx]) / arena_half * 0.78, -0.82, 0.82))
        inten = float(ev_intensity[idx])
        dmg = int(ev_dmg[idx])
        vhp = int(ev_vhp[idx])

        # Tension rises smoothly 0 -> 1 as fight nears climax & HP drops
        time_prog = float(np.clip((t0 - t_fight_start) / max(1.0, t_ko - t_fight_start), 0.0, 1.0))
        hp_tension = float(np.clip((100.0 - vhp) / 95.0, 0.0, 1.0))
        tension = 0.45 * time_prog + 0.55 * hp_tension

        if tp == EV_WALL:
            # Tactile muted wall thump cleanly panned left/right, tucked cleanly below combat!
            base_hz = 108.0 if actor == 0 else 128.0
            th = foley.felt_hammer_thump(vel=0.40 + 0.42 * inten, base_hz=base_hz)
            mixer.add_event(th, t0, gain=0.15 * (0.65 + 0.35 * inten), pan=pan, reverb_send=0.07, itd_ms=0.22)

        elif tp == EV_BALL_BUMP:
            cl = foley.glass_clink(freq_hz=1750.0 + 350.0 * tension, vel=0.55 * inten)
            mixer.add_event(cl, t0, gain=0.14, pan=pan, reverb_send=0.18)

        elif tp == EV_PARRY:
            # Signature metallic blade clash: FM steel + handchimes + glock + brass shimmer!
            is_sudden_death = (vhp <= 15)
            p_vel = 1.0 if is_sudden_death else (0.86 + 0.14 * tension)

            clang = synth_fm_metallic_parry(rng, tension=tension + (0.18 if is_sudden_death else 0.0), vel=p_vel)
            mixer.add_event(clang, t0, gain=0.72 if is_sudden_death else 0.62, pan=pan, reverb_send=0.26, itd_ms=0.25)

            # Real stereo handchime + glockenspiel harmonic ring climbing with tension
            note_idx = min(len(parry_scale) - 1, int(round(tension * (len(parry_scale) - 2))) + (1 if is_sudden_death else 0))
            p_midi = parry_scale[note_idx]
            hc = chimes.render_note(p_midi, duration_s=1.45)
            gl = glock.render_note(p_midi + 12, duration_s=0.95)
            mixer.add_event(hc, t0, gain=0.34 if is_sudden_death else 0.25, pan=pan * 0.8, reverb_send=0.44)
            mixer.add_event(gl, t0 + 0.002, gain=0.22 if is_sudden_death else 0.16, pan=-pan * 0.4, reverb_send=0.38)

            shim = foley.brass_bridge_shimmer(sa.midi_to_hz(p_midi - 12), dur_s=1.15, vel=0.72 if is_sudden_death else 0.48)
            mixer.add_event(shim, t0 + 0.006, gain=0.28, pan=pan * 0.5, reverb_send=0.40)

            # Crisp dramatic accent octave in Celesta on clutch sudden-death parries!
            if is_sudden_death:
                celesta_notes.append((t0, 0.75, p_midi, 112))
                celesta_pans.append((t0, pan))
                mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=0.65, vel=0.52), t0, gain=0.45, to_sub=True)
            parry_i += 1

        elif tp == EV_BODY_HIT:
            is_sw = (actor == 0)
            power_frac = float(np.clip((dmg - 5.0) / 11.0, 0.0, 1.0)) if is_sw else float(np.clip(sp_hit_i / 12.0, 0.0, 1.0))

            # 1) Tactile kinetic body-hit impact punch
            punch = synth_body_impact_punch(rng, is_sword=is_sw, power_frac=power_frac, vel=0.92)
            mixer.add_event(punch, t0, gain=0.58 if is_sw else 0.46, pan=pan * 0.7, reverb_send=0.14)

            if is_sw:
                # SWORD: Warm powerful rising Steinway fifth/octave + growing sub weight!
                root = sword_scale[min(len(sword_scale) - 1, sw_hit_i)]
                vel_m = int(np.clip(86 + sw_hit_i * 3, 86, 122))
                piano_notes.append((t0, 0.85, root, vel_m))
                piano_notes.append((t0 + 0.006, 0.85, root + 7, int(vel_m * 0.90)))  # crisp power fifth!
                if sw_hit_i >= 5:
                    # As DMG crosses 10+, add deep bass octave reinforcement for boss-level weight!
                    piano_notes.append((t0, 0.95, max(36, root - 12), int(vel_m * 0.85)))
                    mixer.add_event(
                        foley.velvet_sub_bloom(sa.midi_to_hz(max(36, root - 12)), dur_s=0.55, vel=0.45 + 0.30 * power_frac),
                        t0, gain=0.46, to_sub=True,
                    )
                # Subtle golden crystal chime harmonic
                hc = chimes.render_note(root + 24, duration_s=1.0)
                mixer.add_event(hc, t0 + 0.004, gain=0.16 + 0.06 * power_frac, pan=pan * 0.6, reverb_send=0.38)
                sw_hit_i += 1
            else:
                # SPEAR: Crystalline rising Celesta + Concert Harp interval + crystal pluck transient!
                root = spear_scale[min(len(spear_scale) - 1, sp_hit_i)]
                vel_m = int(np.clip(84 + sp_hit_i * 3, 84, 120))
                celesta_notes.append((t0, 0.90, root, vel_m))
                celesta_notes.append((t0 + 0.008, 0.85, min(96, root + 5), int(vel_m * 0.82)))  # shimmering 4th/5th
                celesta_pans.append((t0, pan))
                harp_notes.append((t0, 1.10, root - 12, int(vel_m * 0.86)))
                harp_notes.append((t0 + 0.015, 1.05, root, int(vel_m * 0.78)))

                pluck = foley.string_pluck_transient(sa.midi_to_hz(root), vel=0.78, material="crystal")
                mixer.add_event(pluck, t0, gain=0.28, pan=pan, reverb_send=0.22)
                hc = chimes.render_note(min(93, root), duration_s=1.2)
                mixer.add_event(hc, t0, gain=0.20 + 0.08 * power_frac, pan=pan * 0.8, reverb_send=0.42)
                sp_hit_i += 1

            # Clean pedal catch & release on strong hits so piano stays articulate, never muddy
            piano_pedals.append((max(0.0, t0 - 0.015), 0))
            piano_pedals.append((t0 + 0.005, 76 if vhp > 15 else 96))
            piano_pedals.append((t0 + 0.55, 0))

            # Extra dramatic cinema swell on the Near-Miss Survival Strike (<= 7 HP)!
            if abs(t0 - t_nearmiss) < 0.05:
                # Deep dramatic D-minor tension bloom + glass shock shimmer!
                mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=1.55, vel=0.92), t0, gain=0.76, to_sub=True)
                piano_notes.append((t0, 1.85, 38, 118))  # D2
                piano_notes.append((t0, 1.85, 45, 110))  # A2
                piano_notes.append((t0, 1.85, 63, 102))  # Eb4 dramatic minor-9th tension!
                piano_notes.append((t0, 1.85, 69, 108))  # A4
                shim_nm = foley.brass_bridge_shimmer(sa.midi_to_hz(69), dur_s=1.6, vel=0.82)
                mixer.add_event(shim_nm, t0 + 0.01, gain=0.34, pan=0.0, reverb_send=0.52)

        elif tp == EV_KO:
            # ---------------------------------------------------------------
            # 3) THE KILLING BLOW FINALE (Sub-Bass Boom + Shatter + D-Maj9 Crown!)
            # ---------------------------------------------------------------
            # Massive mono-centered sub-bass punch (balanced for linear -14 LUFS mastering!)
            mixer.add_event(synth_ko_sub_drop(dur_s=1.85, vel=0.88), t0, gain=0.72, to_sub=True)
            mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(38), dur_s=2.40, vel=0.78), t0 + 0.02, gain=0.52, to_sub=True)

            # Explosive metallic steel + crystal shatter transient
            ko_clang = synth_fm_metallic_parry(rng, tension=1.0, vel=0.92)
            mixer.add_event(ko_clang, t0, gain=0.66, pan=pan * 0.4, reverb_send=0.36)
            ko_punch = synth_body_impact_punch(rng, is_sword=True, power_frac=1.0, vel=0.90)
            mixer.add_event(ko_punch, t0, gain=0.62, pan=0.0, reverb_send=0.15)

            # Sparkling crystal shatter droplets fanning across stereo field
            for k_sh in range(5):
                dt_sh = 0.012 + k_sh * 0.028
                f_sh = 2400.0 + k_sh * 680.0
                p_sh = -0.65 + k_sh * 0.32
                mixer.add_event(foley.glass_clink(freq_hz=f_sh, vel=0.85), t0 + dt_sh, gain=0.22, pan=p_sh, reverb_send=0.46)

            # Triumphant handchimes + glockenspiel D-Major-9 crown!
            for m_c, dt_c, g_c, p_c in (
                (74, 0.00, 0.36, -0.35),  # D5
                (81, 0.02, 0.34,  0.35),  # A5
                (86, 0.04, 0.32,  0.00),  # D6
                (90, 0.07, 0.28,  0.45),  # F#6 (radiant major third victory!)
            ):
                mixer.add_event(chimes.render_note(m_c, duration_s=2.6), t0 + dt_c, gain=g_c, pan=p_c, reverb_send=0.52)
                mixer.add_event(glock.render_note(m_c, duration_s=1.8), t0 + dt_c + 0.01, gain=g_c * 0.52, pan=-p_c * 0.6, reverb_send=0.45)

            mixer.add_event(foley.brass_bridge_shimmer(sa.midi_to_hz(62), dur_s=2.5, vel=0.85), t0 + 0.03, gain=0.36, pan=0.0, reverb_send=0.55)

            # Grand Steinway + Harp + Celesta D-Major-9 Resolution Chord sustaining cleanly!
            piano_pedals.append((max(0.0, t0 - 0.02), 0))
            piano_pedals.append((t0 + 0.005, 127))
            victory_piano = [(38, 124), (45, 114), (50, 118), (54, 108), (57, 112), (64, 106), (66, 112), (74, 114)]
            for k_v, (m_v, v_v) in enumerate(victory_piano):
                piano_notes.append((t0 + k_v * 0.008, 2.85, m_v, v_v))
            # Shimmering triumphant Harp arpeggio sweep
            victory_harp = [62, 66, 69, 74, 76, 78, 81, 86]
            for k_h, m_h in enumerate(victory_harp):
                harp_notes.append((t0 + 0.04 + k_h * 0.042, 2.4, m_h, 104 - k_h * 3))
            celesta_notes.append((t0 + 0.02, 2.5, 86 if winner == 1 else 74, 116))
            celesta_notes.append((t0 + 0.08, 2.4, 90 if winner == 1 else 78, 108))
            celesta_pans.append((t0, 0.0))

    # -----------------------------------------------------------------------
    # 4) Cinematic Tension Strings Bed (Builds Stealth Tension -> Ducks Cleanly on 120ms Breath!)
    # -----------------------------------------------------------------------
    strings_notes: list[tuple[float, float, int, int]] = [
        # Intro lock-in bed (velvety low D minor fifth)
        (0.05, t_fight_start + 0.3, 50, 44),
        (0.05, t_fight_start + 0.3, 57, 40),
        # Act I (1.8s .. 14.0s): subtle dark D minor tension
        (t_fight_start, 12.6, 38, 52),
        (t_fight_start, 12.6, 50, 50),
        (t_fight_start, 12.6, 53, 44),
        # Act II (14.0s .. near-miss): rising Bb/G minor suspension
        (13.8, max(2.0, t_nearmiss - 13.5), 38, 62),
        (13.8, max(2.0, t_nearmiss - 13.5), 46, 56),
        (13.8, max(2.0, t_nearmiss - 13.5), 57, 58),
        # Act III Sudden Death (near-miss .. breath): high-stakes dark string tension!
        (t_nearmiss, max(0.5, t_breath_start - t_nearmiss), 38, 76),
        (t_nearmiss, max(0.5, t_breath_start - t_nearmiss), 45, 70),
        (t_nearmiss, max(0.5, t_breath_start - t_nearmiss), 57, 74),
        (t_nearmiss, max(0.5, t_breath_start - t_nearmiss), 62, 68),
        # Victory Finale (t_ko .. end): glowing triumphant D-Major strings halo!
        (t_ko + 0.02, max(1.0, dur_s - t_ko + 1.0), 50, 74),
        (t_ko + 0.02, max(1.0, dur_s - t_ko + 1.0), 57, 70),
        (t_ko + 0.02, max(1.0, dur_s - t_ko + 1.0), 66, 66),
    ]

    # Render Dry FluidSynth Stems & Mix Into StudioMixer
    piano_pedals.sort(key=lambda x: x[0])
    celesta_pans.sort(key=lambda x: x[0])

    print(
        f"[weapon_duel_2d/sound] Rendering FluidSynth stems: "
        f"piano={len(piano_notes)} notes, celesta={len(celesta_notes)} notes, "
        f"harp={len(harp_notes)} notes, strings={len(strings_notes)} notes",
        flush=True,
    )

    stem_piano = sa.render_fluidsynth_stem(
        piano_notes, total_stem_dur, program=0, pedal_events=piano_pedals, gain=0.72, felt_warmth=False
    )
    stem_celesta = sa.render_fluidsynth_stem(
        celesta_notes, total_stem_dur, program=8, pan_events=celesta_pans, gain=0.68
    )
    stem_harp = sa.render_fluidsynth_stem(
        harp_notes, total_stem_dur, program=46, gain=0.68
    )
    stem_strings = sa.render_fluidsynth_stem(
        strings_notes, total_stem_dur, program=48, gain=0.52, felt_warmth=True
    )

    mixer.add_stem(stem_piano, gain=0.66, reverb_send=0.34)
    mixer.add_stem(stem_celesta, gain=0.62, reverb_send=0.44)
    mixer.add_stem(stem_harp, gain=0.56, reverb_send=0.42)
    # Tucked dark velvety tension strings (~ -17 dB under strikes -> zero mud, dramatic 120ms breath!)
    mixer.add_stem(stem_strings, gain=0.20, reverb_send=0.48)

    # -----------------------------------------------------------------------
    # 5) Crisp 120ms Micro-Breath Vacuum Dip Right Before the Final Strike!
    # -----------------------------------------------------------------------
    breath_dur = max(0.115, min(0.140, t_ko - t_breath_start))
    b_start = max(0.0, t_ko - breath_dur)
    b_end = max(b_start + 0.02, t_ko - 0.004)
    i0 = int(round(b_start * SR))
    i1 = int(round(b_end * SR))
    if 0 < i0 < i1 < mixer.n_buf:
        n_b = i1 - i0
        u = np.linspace(0.0, 1.0, n_b, dtype=np.float64)
        # Rapid 18ms dip down to -18 dB (0.12x), holding breath cleanly, snapping back at KO!
        down = np.minimum(1.0, u / 0.16)
        up = np.minimum(1.0, (1.0 - u) / 0.08)
        duck_shape = np.sin(0.5 * math.pi * np.minimum(down, up)) ** 1.3
        gain_env = 1.0 - 0.88 * duck_shape
        mixer.dry[i0:i1] *= gain_env[:, None]
        mixer.wet_send[i0:i1] *= (1.0 - 0.92 * duck_shape)[:, None]
        mixer.sub[i0:i1] *= gain_env[:, None]

        # Delicate tactile breath inhale tucked cleanly inside the 120ms vacuum
        inhale = synth_breath_inhale(rng, dur_s=(b_end - b_start), vel=0.92)
        mixer.add_event(inhale, b_start, gain=0.58, pan=0.0, reverb_send=0.10)

    # Gentle analog-style crest control on extreme micro-peaks so FFmpeg loudnorm locks 100% LINEAR!
    for bus in (mixer.dry, mixer.sub):
        p99 = float(np.percentile(np.abs(bus), 99.0)) + 1e-12
        ceil_v = p99 * 1.55
        bus[:] = np.tanh(bus / ceil_v) * ceil_v

    # -----------------------------------------------------------------------
    # 6) Broadcast Mastering (-14.0 LUFS / -1.0 dBTP linear) + 320k MP3 Preview
    # -----------------------------------------------------------------------
    qa = mixer.master_and_export(
        out_wav=out_wav,
        reverb_preset="midnight_hall",
        rt60_s=1.85,
        predelay_ms=22.0,
        wet_gain=0.32,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=9.0,
        phone_bass_warmth=0.25,
        presence_db=1.6,
        end_fade_s=0.38,
    )

    if out_mp3 is not None:
        out_mp3.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-i", str(out_wav),
            "-c:a", "libmp3lame", "-b:a", "320k", "-ar", str(SR),
            str(out_mp3),
        ]
        subprocess.run(cmd, check=True)
        print(f"[weapon_duel_2d/sound] Exported 320k MP3 preview: {out_mp3}", flush=True)

    return qa


def main() -> None:
    sim_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/weapon_duel_2d/sim.npz")
    out_wav = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/weapon_duel_2d/weapon_duel_2d.wav")
    if len(sys.argv) > 3:
        out_mp3 = Path(sys.argv[3])
    else:
        out_mp3 = out_wav.with_name("weapon_duel_2d_preview.mp3")
    build_audio(sim_path, out_wav, out_mp3)


if __name__ == "__main__":
    main()
