"""Broadcast/ASMR 6-layer Horology Concert Audio Renderer for `sugarplum_v2`
("The Fabergé Clockwork Celesta Tower" — Tchaikovsky *Dance of the Sugar Plum Fairy*,
 Op. 71, 1892 PD, E minor, 38.00s 3-Act Masterpiece, `loop_wrap=False`).

    /home/lm1/rifeenv/bin/python sound.py /home/lm1/88lab/sugarplum_v2/sim.npz /home/lm1/88lab/sugarplum_v2/sugarplum_v2.wav

Layers (100% frame-exact to `sim.npz` timestamps):
  1. Dry FluidSynth Celesta (GM 8) — shimmering hero voice panned 1-to-1 to the 16 Optical Sapphire icicles.
  2. Dry FluidSynth Music Box (GM 10) — subtle Swiss Fabergé tine overtone sheen (-14 dB below celesta).
  3. Dry FluidSynth Pizzicato Strings (GM 45) + calibrated 24-bit stereo VSCO2 Marimba warmth.
  4. Dry FluidSynth Concert Harp (GM 46) + Velvet Orchestral Bass Clarinet (GM 71 chalumeau EQ).
  5. Real 24-bit stereo VCSL Handchimes & VSCO2 Glockenspiel diamond sparkle on cadenza peaks & finale!
  6. Horology Atelier ASMR Micro-Foley (-18 to -28 dB):
     - Delicate 4 Hz Swiss watch escapement micro-ticks
     - Sapphire crystal strike micro-clinks + soft bass hammer thumps
     - Mechanical gear clutch snap at T_CLUTCH (12.90s)
     - Diegetic 8-petal ruby mechanical iris unlock click + golden shimmer at T_CADENZA (25.00s)
     - Velvet mono sub-bass E2 blooms at Act II, Act III Cadenza, Reprise, and Finale!
  7. True-stereo `midnight_hall` Abbey Road convolution reverb + iPhone-first 2-pass LINEAR
     `-14.0 LUFS / -1.0 dBTP` 24-bit/48kHz WAV master + 320 kbps MP3 preview!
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


def _make_watch_escapement_tick(rng: np.random.Generator, accent: bool = False) -> np.ndarray:
    """Ultra-crisp 10 ms Swiss mechanical lever-escapement micro-tick (no harsh click)."""
    n = int(0.014 * sa.SR)
    t = np.arange(n, dtype=np.float32) / sa.SR
    noise = rng.standard_normal(n).astype(np.float32)
    bp = butter(2, (3900.0, 8600.0), "band", fs=sa.SR, output="sos")
    imp = sosfilt(bp, noise).astype(np.float32) * np.exp(-t * 480.0)
    # Tiny ruby-pallet high resonance ring (tick vs tock pitch alternation)
    f_ring = 6150.0 if accent else 5480.0
    ring = 0.35 * np.sin(2.0 * math.pi * f_ring * t) * np.exp(-t * 360.0)
    sig = (imp * 1.2 + ring) * np.minimum(1.0, t / 0.0004)
    pk = float(np.max(np.abs(sig))) + 1e-9
    return (sig / pk * (1.0 if accent else 0.78)).astype(np.float32)


def _make_mechanical_clutch_click(rng: np.random.Generator) -> np.ndarray:
    """Precision horological double-detent clutch engagement snick (brushed titanium + ruby jewel)."""
    n = int(0.11 * sa.SR)
    t = np.arange(n, dtype=np.float32) / sa.SR
    sig = np.zeros(n, dtype=np.float32)
    # Two micro-clicks 24ms apart: pawl lift + detent lock!
    for delay_s, f0, amp in ((0.0, 2250.0, 0.72), (0.024, 3400.0, 1.00)):
        i0 = int(round(delay_s * sa.SR))
        m = n - i0
        tm = t[:m]
        click = (
            0.55 * np.sin(2.0 * math.pi * f0 * tm) * np.exp(-tm * 85.0)
            + 0.35 * np.sin(2.0 * math.pi * (f0 * 1.48) * tm) * np.exp(-tm * 130.0)
            + 0.25 * np.sin(2.0 * math.pi * 420.0 * tm) * np.exp(-tm * 52.0)
        )
        burst = sosfilt(
            butter(2, (1600.0, 6200.0), "band", fs=sa.SR, output="sos"),
            rng.standard_normal(m).astype(np.float32),
        ) * np.exp(-tm * 260.0)
        sig[i0:] += (click + 0.5 * burst) * np.minimum(1.0, tm / 0.0006) * amp
    pk = float(np.max(np.abs(sig))) + 1e-9
    return (sig / pk * 0.90).astype(np.float32)


def _make_iris_unlock_whir(rng: np.random.Generator, dur_s: float = 0.38) -> np.ndarray:
    """Silky jeweled 8-blade brass camera-iris glide + delicate ruby latch release."""
    n = int(round(dur_s * sa.SR))
    t = np.arange(n, dtype=np.float32) / sa.SR
    noise = rng.standard_normal((n, 2)).astype(np.float32)
    bp = butter(3, (1200.0, 4800.0), "band", fs=sa.SR, output="sos")
    whir = sosfilt(bp, noise, axis=0).astype(np.float32)
    env = (np.sin(math.pi * (t / dur_s)) ** 1.3)[:, None]
    # Soft rising brass-blade harmonic sweep
    f_sw = np.linspace(980.0, 2650.0, n, dtype=np.float32)
    ph = 2.0 * math.pi * np.cumsum(f_sw) / sa.SR
    tone = (0.28 * np.sin(ph) * np.exp(-t * 5.2))[:, None]
    sig = (whir * 0.48 + tone * 0.35) * env
    # Crisp jewel latch snick at start
    latch = _make_mechanical_clutch_click(rng)
    nl = min(n, len(latch))
    sig[:nl, 0] += latch[:nl] * 0.72
    sig[:nl, 1] += latch[:nl] * 0.72
    pk = float(np.max(np.abs(sig))) + 1e-9
    return (sig / pk * 0.85).astype(np.float32)


def main():
    sim_path = Path(sys.argv[1])
    out_wav = Path(sys.argv[2])

    d = np.load(sim_path)
    DUR = float(d["dur"])
    T_CLUTCH = float(d["t_clutch"])
    T_CADENZA = float(d["t_cadenza"])
    T_REPRISE = float(d["t_reprise"])
    T_FINALE = float(d["t_finale"])

    CHIME_X = d["chime_x"]
    BASS_X = d["bass_x"]

    HIT_T = d["hit_t"]
    HIT_MIDI = d["hit_midi"]
    HIT_IDX = d["hit_idx"]
    HIT_VEL = d["hit_vel"]
    HIT_DUR = d["hit_dur"]
    HIT_ORB = d["hit_orb"]
    HIT_ACT = d["hit_act"]

    BASS_T = d["bass_t"]
    BASS_MIDI = d["bass_midi"]
    BASS_IDX = d["bass_idx"]
    BASS_VEL = d["bass_vel"]
    BASS_DUR = d["bass_dur"]
    BASS_CHORDS = d["bass_chords"]

    BCL_T = d["bcl_t"]
    BCL_MIDI = d["bcl_midi"]
    BCL_VEL = d["bcl_vel"]
    BCL_DUR = d["bcl_dur"]
    BCL_BASS_IDX = d["bcl_bass_idx"]

    HARP_T = d["harp_t"]
    HARP_MIDI = d["harp_midi"]
    HARP_VEL = d["harp_vel"]
    HARP_DUR = d["harp_dur"]
    HARP_PAN = d["harp_pan"]

    TAIL_S = 3.6
    TOTAL_STEM_DUR = DUR + TAIL_S
    rng = np.random.default_rng(1892)

    print(f"[sugarplum_v2/sound] Building 6-layer Horology Concert audio ({DUR:.2f}s, loop_wrap=False)...", flush=True)

    # -----------------------------------------------------------------------
    # 1. Layer 1 & 2: Dry FluidSynth Celesta (GM 8) + Subtle Music Box (GM 10)
    # -----------------------------------------------------------------------
    cel_notes: list[tuple[float, float, int, int]] = []
    cel_pans: list[tuple[float, float]] = []
    mbox_notes: list[tuple[float, float, int, int]] = []
    mbox_pans: list[tuple[float, float]] = []

    for i in range(len(HIT_T)):
        t0 = float(HIT_T[i])
        m = int(HIT_MIDI[i])
        v = float(HIT_VEL[i])
        dur_n = float(HIT_DUR[i])
        act = int(HIT_ACT[i])
        orb = int(HIT_ORB[i])
        pan = float(np.clip((float(CHIME_X[int(HIT_IDX[i])]) / 0.88) * 0.64, -0.66, 0.66))

        # Calibrated concert dynamic arc: intimate Act I -> expressive Act II -> dazzling Act III!
        act_scale = {1: 0.90, 2: 0.95, 3: 0.98, 4: 0.98}.get(act, 0.94)
        vel_h = sa.humanize_velocity(v * act_scale, 1.0, 1.0, 0.025, rng)
        v_midi = int(np.clip(round(vel_h * 102.0), 48, 112))

        # Silky French Mustel celesta ring on Act I/II, lush ringing sustain on cadenza & finale!
        eff_dur = max(0.62, dur_n + 0.16) if act in (1, 2) else max(dur_n, 1.05 if act == 3 else 2.35)
        cel_pans.append((max(0.0, t0 - 0.003), pan))
        cel_notes.append((t0, eff_dur, m, v_midi))

        # Subtle Swiss Music Box (GM 10) crystalline tine shimmer on hero notes & cadenza
        if act in (1, 3, 4) or orb == 0:
            mb_v = int(np.clip(round(vel_h * (68.0 if act == 1 else (86.0 if act >= 3 else 56.0))), 30, 96))
            mbox_pans.append((max(0.0, t0 - 0.002), pan * 0.82))
            mbox_notes.append((t0 + 0.003, min(1.8, eff_dur + 0.25), m, mb_v))

    stem_celesta = sa.render_fluidsynth_stem(
        cel_notes,
        total_dur_s=TOTAL_STEM_DUR,
        program=8,           # Celesta (dry 32-bit float!)
        pan_events=cel_pans,
        gain=0.72,
    )
    stem_mbox = sa.render_fluidsynth_stem(
        mbox_notes,
        total_dur_s=TOTAL_STEM_DUR,
        program=10,          # Music Box (subtle crystalline Swiss overtone!)
        pan_events=mbox_pans,
        gain=0.55,
    )
    # Warmly shave extreme ice-pick hiss above 10 kHz on Music Box so it melts into Celesta like silk
    stem_mbox = sa._apply_sos(stem_mbox, sa._biquad_highshelf(8200.0, -4.0, slope=0.75), zero_phase=False)

    # -----------------------------------------------------------------------
    # 2. Layer 3: Dry FluidSynth Pizzicato Strings (GM 45)
    # -----------------------------------------------------------------------
    pizz_notes: list[tuple[float, float, int, int]] = []
    pizz_pans: list[tuple[float, float]] = []

    for i in range(len(BASS_T)):
        t0 = float(BASS_T[i])
        bm = int(BASS_MIDI[i])
        v = float(BASS_VEL[i])
        dur_b = float(BASS_DUR[i])
        bpan = float(np.clip((float(BASS_X[int(BASS_IDX[i])]) / 0.82) * 0.34, -0.35, 0.35))

        # Deep plucked cello/bass root
        v_root = int(np.clip(round(v * 102.0), 50, 114))
        pizz_pans.append((max(0.0, t0 - 0.003), bpan * 0.45))
        pizz_notes.append((t0, max(0.32, dur_b), bm, v_root))

        # Plucked viola/violin inner harmony chords (light micro-strum for realistic string section!)
        ch_notes = [int(x) for x in BASS_CHORDS[i] if int(x) > 0]
        for j, cm in enumerate(ch_notes):
            v_ch = int(np.clip(round(v * (74.0 if t0 < T_CLUTCH else 86.0)), 38, 96))
            pizz_notes.append((t0 + 0.005 * (j + 1), max(0.28, dur_b * 0.85), cm, v_ch))

    stem_pizz = sa.render_fluidsynth_stem(
        pizz_notes,
        total_dur_s=TOTAL_STEM_DUR,
        program=45,          # Pizzicato Strings (dry 32-bit float!)
        pan_events=pizz_pans,
        gain=0.72,
    )
    # Warm orchestral string body boost around 240 Hz & clean sheen
    stem_pizz = sa._apply_sos(
        stem_pizz,
        np.vstack([sa._biquad_peaking(230.0, +2.0, q=0.9), sa._biquad_highshelf(5500.0, -2.2, slope=0.8)]),
        zero_phase=False,
    )

    # -----------------------------------------------------------------------
    # 3. Layer 4A: Dry FluidSynth Concert Harp (GM 46)
    # -----------------------------------------------------------------------
    harp_notes: list[tuple[float, float, int, int]] = []
    harp_pans: list[tuple[float, float]] = []
    for i in range(len(HARP_T)):
        t0 = float(HARP_T[i])
        m = int(HARP_MIDI[i])
        v = float(HARP_VEL[i])
        dur_h = float(HARP_DUR[i])
        pan = float(HARP_PAN[i])
        v_midi = int(np.clip(round(v * 94.0), 40, 106))
        harp_pans.append((max(0.0, t0 - 0.003), pan))
        harp_notes.append((t0, max(0.75, dur_h), m, v_midi))

    stem_harp = sa.render_fluidsynth_stem(
        harp_notes,
        total_dur_s=TOTAL_STEM_DUR,
        program=46,          # Orchestral Concert Harp!
        pan_events=harp_pans,
        gain=0.62,
    )

    # -----------------------------------------------------------------------
    # 4. Layer 4B: Velvet Orchestral Bass Clarinet (GM 70 Bassoon + Warm Chalumeau GM 71!)
    # -----------------------------------------------------------------------
    # GM 70 Bassoon has authentic wooden resonance down to E2 (zero stretched-clarinet honk!),
    # blended with velvety low-passed Clarinet (GM 71, strictly >= E3) for dark chalumeau color!
    bsn_notes: list[tuple[float, float, int, int]] = []
    cl_notes: list[tuple[float, float, int, int]] = []
    bcl_pans: list[tuple[float, float]] = []
    for i in range(len(BCL_T)):
        t0 = float(BCL_T[i])
        m = int(BCL_MIDI[i])
        v = float(BCL_VEL[i])
        dur_c = float(BCL_DUR[i])
        pan = float(np.clip((float(BASS_X[int(BCL_BASS_IDX[i])]) / 0.82) * 0.28, -0.30, 0.30))
        v_midi = int(np.clip(round(v * 86.0), 44, 96))
        bcl_pans.append((max(0.0, t0 - 0.004), pan))
        bsn_notes.append((t0, max(0.18, dur_c), m, v_midi))
        if m >= 52:  # Native chalumeau clarinet register only!
            cl_notes.append((t0, max(0.18, dur_c), m, int(v_midi * 0.82)))

    stem_bsn = sa.render_fluidsynth_stem(
        bsn_notes,
        total_dur_s=TOTAL_STEM_DUR,
        program=70,          # Orchestral Bassoon (velvet wooden E2..G3 bore!)
        pan_events=bcl_pans,
        gain=0.64,
    )
    stem_cl = sa.render_fluidsynth_stem(
        cl_notes,
        total_dur_s=TOTAL_STEM_DUR,
        program=71,          # Chalumeau Clarinet warmth (native register >= E3)
        pan_events=bcl_pans,
        gain=0.46,
    )
    stem_bcl = stem_bsn * 0.72 + stem_cl * 0.42
    # Sculpt authentic dark wooden Bass Clarinet bore (velvet 220 Hz body, smooth 1.4 kHz roll-off!)
    stem_bcl = sa._apply_sos(
        stem_bcl,
        np.vstack([
            sa._biquad_peaking(225.0, +2.8, q=0.85),
            sa._biquad_peaking(980.0, -4.0, q=1.0),
            sa._biquad_highshelf(1550.0, -7.5, slope=0.75),
        ]),
        zero_phase=False,
    )

    # -----------------------------------------------------------------------
    # 5. Assemble Multi-Bus StudioMixer (`loop_wrap=False`) + 24-bit Stereo Samples + Foley!
    # -----------------------------------------------------------------------
    mixer = sa.StudioMixer(duration_s=DUR, tail_s=TAIL_S, loop_wrap=False)
    foley = sa.FoleySynth(seed=1892)
    bank_chimes = sa.get_sample_bank("handchimes")
    bank_glock = sa.get_sample_bank("glock")
    bank_marimba = sa.get_sample_bank("marimba")

    # Add dry FluidSynth stems with calibrated luxury hierarchy
    mixer.add_stem(stem_celesta, gain=0.90, reverb_send=0.48)
    mixer.add_stem(stem_mbox,    gain=0.14, reverb_send=0.54)
    mixer.add_stem(stem_pizz,    gain=0.72, reverb_send=0.28)
    mixer.add_stem(stem_harp,    gain=0.52, reverb_send=0.50)
    mixer.add_stem(stem_bcl,     gain=0.38, reverb_send=0.34)

    # Layer 5: Real 24-bit Stereo VCSL Handchimes & VSCO2 Glockenspiel Sparkle + Sapphire Clinks!
    for i in range(len(HIT_T)):
        t0 = float(HIT_T[i])
        m = int(HIT_MIDI[i])
        v = float(HIT_VEL[i])
        act = int(HIT_ACT[i])
        orb = int(HIT_ORB[i])
        pan = float(np.clip((float(CHIME_X[int(HIT_IDX[i])]) / 0.88) * 0.66, -0.68, 0.68))

        # (a) Real 24-bit stereo VCSL Handchimes ethereal crystal halo!
        if act == 1 and v >= 0.85:
            ch = bank_chimes.render_note(m, duration_s=1.8, fade_out_s=0.32)
            mixer.add_event(ch, t0 + 0.004, gain=0.08 * v, pan=pan, reverb_send=0.62)
        elif act == 2 and (orb == 1 or v >= 0.90):
            ch = bank_chimes.render_note(m, duration_s=2.0, fade_out_s=0.35)
            mixer.add_event(ch, t0 + 0.004, gain=0.12 * v, pan=pan, reverb_send=0.64)
        elif act == 3:
            # Cadenza waterfall: crystalline handchimes bloom on every 2nd note + soaring crests!
            if i % 2 == 0 or m >= 83:
                ch = bank_chimes.render_note(m, duration_s=2.2, fade_out_s=0.40)
                mixer.add_event(ch, t0 + 0.003, gain=0.13 * v, pan=pan, reverb_send=0.68)
        elif act == 4:
            # Reprise & Final E-Minor Fabergé Bell Chord: radiant full handchime cathedral sustain!
            is_fin = (orb == 2)
            ch = bank_chimes.render_note(m, duration_s=3.4 if is_fin else 2.0, fade_out_s=0.55)
            mixer.add_event(ch, t0 + 0.003, gain=(0.17 if is_fin else 0.13) * v, pan=pan, reverb_send=0.72)

        # (b) Real 24-bit stereo VSCO2 Glockenspiel diamond sparkle on Act III cadenza peaks & finale!
        if (act == 3 and m >= 81) or (act == 4 and (orb in (1, 2) or m >= 83)):
            gl_dur = 2.6 if orb == 2 else (1.1 if act == 3 else 1.4)
            gl = bank_glock.render_note(m, duration_s=gl_dur, fade_out_s=0.28)
            g_gain = 0.12 if orb == 2 else (0.10 if act == 3 else 0.11)
            mixer.add_event(gl, t0 + 0.002, gain=g_gain * v, pan=pan * 0.92, reverb_send=0.60)

        # (c) Tactile ASMR Sapphire Crystal Micro-Clink (1.5 ms pre-attack for hyper-real orb strike!)
        clink_hz = min(4600.0, max(1600.0, sa.midi_to_hz(m) * 2.5))
        clink = foley.glass_clink(freq_hz=clink_hz, vel=v)
        clink_g = 0.022 if act == 1 else (0.024 if act == 2 else (0.018 if act == 3 else 0.026))
        mixer.add_event(clink, max(0.0, t0 - 0.0015), gain=clink_g * v, pan=pan, reverb_send=0.16, itd_ms=0.20)

        # (d) Brushed-gold resonator sympathetic shimmer on peak cadenza crests & finale chord!
        if (act == 3 and m >= 87) or orb == 2:
            shim = foley.brass_bridge_shimmer(sa.midi_to_hz(m), dur_s=2.4 if orb == 2 else 1.5, vel=v)
            mixer.add_event(shim, t0 + 0.012, gain=(0.036 if orb == 2 else 0.022) * v, pan=pan * 0.5, reverb_send=0.62)

    # Layer 3B & Foley: Warm VSCO2 Marimba Acoustic Body + Soft Bronze Thump on Bass Pizzicato!
    for i in range(len(BASS_T)):
        t0 = float(BASS_T[i])
        bm = int(BASS_MIDI[i])
        v = float(BASS_VEL[i])
        bpan = float(np.clip((float(BASS_X[int(BASS_IDX[i])]) / 0.82) * 0.34, -0.35, 0.35))

        # Calibrated VSCO2 marimba resonant acoustic body (keep inside >= 42 F#2 native wood resonance)
        mm = bm + 12 if bm < 42 else bm
        mar = bank_marimba.render_note(mm, duration_s=1.25, fade_out_s=0.22)
        mixer.add_event(mar, t0, gain=0.11 * v, pan=bpan, reverb_send=0.22)

        # Soft tactile bronze-resonator thump
        thump = foley.felt_hammer_thump(vel=v, base_hz=min(118.0, max(76.0, sa.midi_to_hz(mm))))
        mixer.add_event(thump, max(0.0, t0 - 0.002), gain=0.048 * v, pan=bpan * 0.4, reverb_send=0.08)

    # Layer 6A: Delicate 4 Hz Swiss Watch Escapement Micro-Ticks (luxury ASMR watchmaker texture!)
    tick_hi = _make_watch_escapement_tick(rng, accent=True)
    tick_lo = _make_watch_escapement_tick(rng, accent=False)
    n_ticks = int(math.floor((DUR - 0.30) * 4.0))
    for tk_i in range(n_ticks):
        tt = 0.04 + tk_i * 0.25
        # Most audible during Act I intimacy & final decay tail; gently tucked back during loud cadenza
        if tt < T_CLUTCH:
            tg = 0.017
        elif tt < T_CADENZA - 0.25:
            tg = 0.012
        elif tt < T_FINALE + 0.35:
            tg = 0.006
        else:
            # Graceful luxury fade-out during final cathedral decay tail
            fade_t = max(0.0, 1.0 - (tt - (T_FINALE + 0.35)) / max(DUR - T_FINALE - 0.45, 0.5))
            tg = 0.013 * fade_t
        sig_tk = tick_hi if (tk_i % 2 == 0) else tick_lo
        pan_tk = -0.08 if (tk_i % 2 == 0) else +0.08
        mixer.add_event(sig_tk, tt, gain=tg, pan=pan_tk, reverb_send=0.10)

    # Layer 6B: Signature Horological Mechanical Landmarks!
    # 1) Mechanical Gear Clutch Engagement at T_CLUTCH = 12.90s
    clutch_sfx = _make_mechanical_clutch_click(rng)
    mixer.add_event(clutch_sfx, max(0.0, T_CLUTCH - 0.04), gain=0.042, pan=0.0, reverb_send=0.20)
    mixer.add_event(foley.brass_bridge_shimmer(sa.midi_to_hz(64), dur_s=1.8, vel=0.65), T_CLUTCH, gain=0.026, pan=0.0, reverb_send=0.52)

    # 2) Diegetic 8-Petal Ruby Mechanical Iris Unlock right before T_CADENZA = 25.00s!
    iris_sfx = _make_iris_unlock_whir(rng, dur_s=0.36)
    mixer.add_event(iris_sfx, max(0.0, T_CADENZA - 0.22), gain=0.056, pan=0.0, reverb_send=0.34)
    mixer.add_event(foley.brass_bridge_shimmer(sa.midi_to_hz(71), dur_s=2.4, vel=0.82), T_CADENZA - 0.04, gain=0.036, pan=0.0, reverb_send=0.62)

    # Layer 6C: Velvet Mono Sub-Bass Blooms at emotional architectural landmarks!
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(40), dur_s=2.2, vel=0.72), 13.02,     gain=0.082, to_sub=True)  # Act II Em
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(35), dur_s=2.4, vel=0.78), T_CADENZA, gain=0.088, to_sub=True)  # Act III B1/B7
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(40), dur_s=2.2, vel=0.80), T_REPRISE, gain=0.092, to_sub=True)  # Reprise Em
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(40), dur_s=2.8, vel=0.95), T_FINALE,  gain=0.115, to_sub=True)  # Finale E2!

    # Ultra-transparent soft-knee headroom guard on the raw dry bus (preserves crisp celesta
    # transients while ensuring FFmpeg 2-pass loudnorm stays 100% linear with zero pumping!)
    p995 = float(np.percentile(np.abs(mixer.dry), 99.6)) + 1e-12
    knee = p995 * 2.10
    mixer.dry = np.tanh((mixer.dry / knee) * 1.05) * (knee / 1.05)

    # -----------------------------------------------------------------------
    # 6. Midnight Hall Convolution Reverb + Broadcast Linear -14 LUFS Master!
    # -----------------------------------------------------------------------
    qa = mixer.master_and_export(
        out_wav,
        reverb_preset="midnight_hall",
        rt60_s=2.75,
        predelay_ms=26.0,
        wet_gain=0.46,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=11.0,
        phone_bass_warmth=0.24,
        presence_db=1.30,
        end_fade_s=0.35,
    )

    # Export 320 kbps MP3 preview alongside the 24-bit master WAV
    mp3_path = out_wav.with_name(out_wav.stem + "_preview.mp3")
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(out_wav),
            "-c:a", "libmp3lame", "-b:a", "320k",
            str(mp3_path),
        ],
        check=True,
    )
    print(f"[sugarplum_v2/sound] Complete -> {out_wav} & {mp3_path}", flush=True)
    print(f"[sugarplum_v2/sound] QA: {qa}", flush=True)


if __name__ == "__main__":
    main()
