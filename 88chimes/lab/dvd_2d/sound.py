"""Broadcast/ASMR Studio Audio Renderer for `dvd_2d`
("Wait for the exact corner hit", 35.00s @ 60fps, `obsidian_gold`).

    ~/rifeenv/bin/python sound.py [sim.npz] [out.wav] [out_preview.mp3]

Defaults:
    sim.npz         -> /home/lm1/88lab/dvd_2d/sim.npz
    out.wav         -> /home/lm1/88lab/dvd_2d/dvd_2d.wav
    out_preview.mp3 -> /home/lm1/88lab/dvd_2d/dvd_2d_preview.mp3

Audio Architecture (studio_audio.py, -14.0 LUFS / -1.0 dBTP linear 2-pass):
  1. Tactile 18k Gold Rail Clack Foley: Warm machined anodized-metal-on-gold impact clacks
     on every wall bounce with true stereo panning matching exact X rail contact coordinates!
  2. Hypnotic Rhodes + Felt Steinway + Concert Harp Progression: Velvety Dmaj9 / Bm9 / Gmaj7
     / A13sus4 harmonic cycle locked 1:1 to every wall impact, smoothly building density and
     register as the puck accelerates from hypnotic glide to urgent anticipation.
  3. Escalating Gambling Near-Miss Torture: Rising cinematic String Ensemble swells, downward
     slow-mo time-dilation breaths, and increasingly tense dissonant metallic chimes at:
       - NM1 (4.2 mm, ~10.73s): tense minor-second metallic graze
       - NM2 (1.4 mm, ~19.01s): tight rapid double-clack + sharp minor-9th suspension chime
       - NM3 (0.4 mm, ~27.22s): gasp-inducing crystalline harmonic suspension & shock sigh!
  4. 130 ms Dead-Silent Vacuum Breath (31.67s -> 31.80s): Ducks all pre-climax buses to -38 dB
     pure obsidian silence right before the exact 0.00 mm dual-rail lock.
  5. Ecstatic Exact Corner Hit Payoff (31.80s -> 35.00s): Simultaneous dual-rail gold chime,
     centered mono Velvet Sub-Bloom (D2 = 73.42 Hz), radiant Dmaj9 Felt Steinway + Rhodes +
     rippling Concert Harp glissando + stereo VCSL Handchimes + 80-spark crystal shimmer!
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

WALL_L, WALL_R, WALL_B, WALL_T, WALL_CORNER = 0, 1, 2, 3, 4
KIND_NORMAL, KIND_NM1, KIND_NM2, KIND_NM3, KIND_CORNER = 0, 1, 2, 3, 4


class DvdFoley:
    """Luxury horological 18k gold bezel & anodized-metal puck tactile ASMR foley."""

    def __init__(self, seed: int = 8808):
        self.rng = np.random.default_rng(seed)
        self.base = sa.FoleySynth(seed=seed + 29)

    def gold_rail_clack(
        self,
        vel: float = 0.75,
        is_vert: bool = True,
        tension: float = 0.0,
    ) -> np.ndarray:
        """Warm machined-metal puck striking a chamfered 18k champagne-gold rail."""
        n = int(0.115 * SR)
        t = np.arange(n, dtype=np.float32) / SR

        # 1) Crisp 2 ms mechanical metal-on-gold contact transient
        noise = self.rng.standard_normal(n).astype(np.float32)
        bp = butter(2, (1900.0, 8600.0), "band", fs=SR, output="sos")
        tick = sosfilt(bp, noise).astype(np.float32) * np.exp(-t * 380.0)

        # 2) Warm brushed-gold bar resonance (subtle pitch difference between side vs top/bottom rails!)
        f_gold = (1760.0 if is_vert else 1540.0) * (1.0 + 0.16 * tension) * float(self.rng.uniform(0.992, 1.008))
        gold = (
            0.55 * np.sin(2.0 * math.pi * f_gold * t) * np.exp(-t * 58.0)
            + 0.30 * np.sin(2.0 * math.pi * (f_gold * 1.618) * t + 0.7) * np.exp(-t * 92.0)
            + 0.14 * np.sin(2.0 * math.pi * (f_gold * 2.58) * t + 1.5) * np.exp(-t * 145.0)
        )

        # 3) Honed obsidian stage body thock (warm low-mid grounding so it sounds weighty & luxury)
        f_body = 148.0 if is_vert else 128.0
        body = np.sin(2.0 * math.pi * f_body * t) * np.exp(-t * 52.0) * 0.45

        atk = np.minimum(1.0, t / 0.0007)
        sig = (tick * 0.48 + gold * 0.48 + body * 0.52) * atk
        # Gentle transient taming preserves crisp metallic click without spiky peak waste
        sig = np.tanh(sig * 1.45) / 1.45
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.78 * vel).astype(np.float32)

    def slowmo_breath(self, dur_s: float = 0.50, depth: float = 0.6) -> np.ndarray:
        """Silky downward time-dilation whoosh entering a slow-motion near-miss."""
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR
        u = t / dur_s
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        air = sosfilt(butter(2, (110.0, 680.0), "band", fs=SR, output="sos"), noise, axis=0)
        # Smooth downward velvet sine glide
        f_lo = 195.0 - 90.0 * depth
        f = 240.0 * ((f_lo / 240.0) ** (u ** 1.1))
        tone = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * 0.40
        env = (np.sin(math.pi * u) ** 1.35) * depth
        sig = (air * 0.58 + tone[:, None] * 0.42) * env[:, None]
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.42 * depth).astype(np.float32)

    def near_miss_dissonant_chime(self, level: int = 1) -> np.ndarray:
        """Tense metallic-glass harmonic suspension chime for NM1 (4.2mm), NM2 (1.4mm), NM3 (0.4mm).

        level=1: Subtle minor-2nd gold rail tension (A5 + Bb5)
        level=2: Sharper crystalline minor-9th suspension (E6 + F6)
        level=3: Gasp-inducing glassy major-7th/tritone suspension + airy sigh release!
        """
        dur_s = 1.05 if level == 1 else (1.35 if level == 2 else 1.75)
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR

        if level == 1:
            freqs = (880.0, 932.33, 1760.0, 2349.3)  # A5, Bb5, A6, D7
            amps = (0.55, 0.48, 0.24, 0.12)
            decays = (4.2, 4.8, 7.5, 11.0)
        elif level == 2:
            freqs = (1174.66, 1244.51, 1661.22, 2489.0)  # D6, Eb6, G#6, Eb7
            amps = (0.52, 0.54, 0.30, 0.16)
            decays = (3.4, 3.8, 6.2, 9.5)
        else:
            # Peak 0.4 mm torture: crystal-clear shimmering tritone + minor-2nd suspension!
            freqs = (1108.73, 1174.66, 1567.98, 2217.46, 3135.96)  # C#6, D6, G6, C#7, G7
            amps = (0.56, 0.52, 0.36, 0.22, 0.12)
            decays = (2.6, 2.9, 4.5, 6.8, 10.5)

        l_ch = np.zeros(n, dtype=np.float32)
        r_ch = np.zeros(n, dtype=np.float32)
        for k, (f, a, d) in enumerate(zip(freqs, amps, decays)):
            ph = float(self.rng.uniform(0.0, 2.0 * math.pi))
            det = 1.0018 if (k % 2 == 0) else 0.9983
            l_ch += a * np.sin(2.0 * math.pi * f * t + ph) * np.exp(-t * d)
            r_ch += a * np.sin(2.0 * math.pi * (f * det) * t + ph + 0.6) * np.exp(-t * d)

        atk = np.minimum(1.0, t / 0.012)
        sig = np.stack([l_ch, r_ch], axis=1) * atk[:, None]

        # On NM3 (0.4 mm), layer a delicate airy crystal gasp sigh right after impact
        if level == 3:
            air = self.rng.standard_normal((n, 2)).astype(np.float32)
            air = sosfilt(butter(2, (1600.0, 5400.0), "band", fs=SR, output="sos"), air, axis=0)
            gasp_env = np.minimum(1.0, t / 0.035) * np.exp(-t * 5.2)
            sig += air * gasp_env[:, None] * 0.28

        peak = float(np.max(np.abs(sig))) + 1e-9
        gain_lvl = 0.58 if level == 1 else (0.72 if level == 2 else 0.88)
        return (sig / peak * gain_lvl).astype(np.float32)

    def corner_lock_impact(self) -> np.ndarray:
        """Simultaneous dual-gold-rail lock + crystalline harmonic bloom at exact 0.00 mm hit!"""
        dur_s = 2.45
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR

        # 1) Crisp simultaneous twin-rail mechanical snap (zero smear!)
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        snap = sosfilt(butter(2, (1500.0, 9800.0), "band", fs=SR, output="sos"), noise, axis=0)
        snap *= (np.minimum(1.0, t / 0.0005) * np.exp(-t * 220.0))[:, None] * 0.85

        # 2) Radiant resonant 18k gold frame chord (D5, A5, F#6, E7 pure consonant partials!)
        partials = (
            (587.33, 0.55, 1.55),   # D5
            (880.00, 0.42, 1.85),   # A5
            (1174.66, 0.34, 2.25),  # D6
            (1479.98, 0.28, 2.60),  # F#6
            (2637.02, 0.16, 3.60),  # E7
        )
        l_ch = np.zeros(n, dtype=np.float32)
        r_ch = np.zeros(n, dtype=np.float32)
        for k, (f, a, d) in enumerate(partials):
            det = 1.0011 if k % 2 == 0 else 0.9989
            l_ch += a * np.sin(2.0 * math.pi * f * t) * np.exp(-t * d)
            r_ch += a * np.sin(2.0 * math.pi * (f * det) * t + 0.35) * np.exp(-t * d)

        # 3) Warm tactile punch (D3 = 146.83 Hz body bloom)
        punch = np.sin(2.0 * math.pi * 146.83 * t) * np.exp(-t * 16.0) * 0.55

        atk = np.minimum(1.0, t / 0.0012)
        sig = (snap + np.stack([l_ch + punch, r_ch + punch], axis=1)) * atk[:, None]
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.95).astype(np.float32)


def build_audio(sim_path: Path, out_wav: Path, out_mp3: Path | None = None) -> dict[str, float]:
    sim = np.load(str(sim_path))
    dur_s = float(sim["dur"])
    t_corner = float(sim["t_corner"])
    t_breath = float(sim["t_breath"])
    t_nm1 = float(sim["t_nm1"])
    t_nm2 = float(sim["t_nm2"])
    t_nm3 = float(sim["t_nm3"])

    hit_t = sim["hit_t"]
    hit_cx = sim["hit_cx"]
    hit_wall = sim["hit_wall"]
    hit_kind = sim["hit_kind"]
    hit_speed = sim["hit_speed"]
    arena_w = float(sim["arena_w"])

    rng = np.random.default_rng(202608)
    foley = DvdFoley(seed=8808)
    handchimes = sa.get_sample_bank("handchimes")
    glock = sa.get_sample_bank("glock")

    mixer = sa.StudioMixer(duration_s=dur_s, tail_s=4.5, loop_wrap=False)
    total_stem_dur = dur_s + 3.0

    # -----------------------------------------------------------------------
    # 1. Hypnotic Harmonic Progression (Dmaj9 -> Bm9 -> Gmaj7 -> A13sus4)
    #    Synced to EVERY wall bounce across all 3 escalating acts!
    # -----------------------------------------------------------------------
    # Curated luxury D-major / B-minor voicings (zero harsh clashing notes!)
    CHORDS = [
        # (name, bass, mid_voicing, arp_high)
        ("Dmaj9",   [50, 57], [62, 66, 69, 73, 76], [74, 76, 78, 81, 85, 88]),
        ("Bm9",     [47, 54], [59, 62, 66, 69, 73], [73, 74, 78, 81, 83, 86]),
        ("Gmaj7#11",[43, 50], [55, 59, 62, 66, 73], [71, 74, 78, 81, 85, 86]),
        ("A13sus4", [45, 52], [57, 62, 64, 67, 74], [74, 76, 79, 81, 85, 88]),
    ]

    rhodes_notes: list[tuple[float, float, int, int]] = []
    rhodes_pans: list[tuple[float, float]] = []
    piano_notes: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = [(0.0, 110)]
    harp_notes: list[tuple[float, float, int, int]] = []
    harp_pans: list[tuple[float, float]] = []
    vibe_notes: list[tuple[float, float, int, int]] = []
    strings_notes: list[tuple[float, float, int, int]] = []

    # Warm ambient Rhodes luxury pad bed across Acts 1-2 so early sparse bounces feel plush
    for j, m in enumerate((50, 57, 64, 66, 69, 73)):
        rhodes_notes.append((0.04 + 0.035 * j, 3.9, m, 64 - 2 * j))
    for j, m in enumerate((47, 54, 62, 66, 69)):
        rhodes_notes.append((3.95 + 0.03 * j, 3.8, m, 62))
    for j, m in enumerate((43, 50, 59, 66, 71)):
        rhodes_notes.append((7.55 + 0.03 * j, 3.5, m, 62))
    for j, m in enumerate((45, 52, 62, 64, 69)):
        rhodes_notes.append((11.10 + 0.03 * j, 3.6, m, 60))
    for j, m in enumerate((50, 57, 66, 69, 73)):
        rhodes_notes.append((14.80 + 0.03 * j, 3.5, m, 60))

    # Process every pre-corner wall bounce (#0 .. #51)
    n_pre = len(hit_t) - 1
    for i in range(n_pre):
        bt = float(hit_t[i])
        if bt >= t_breath - 0.01:
            continue
        cx = float(hit_cx[i])
        w = int(hit_wall[i])
        kind = int(hit_kind[i])
        spd = float(hit_speed[i])

        # Clean stereo pan directly matching horizontal wall impact coordinate!
        pan = float(np.clip((cx / (0.5 * arena_w)) * 0.80, -0.82, 0.82))
        prog_u = float(np.clip(bt / t_corner, 0.0, 1.0))
        spd_norm = float(np.clip((spd - 0.55) / 2.8, 0.0, 1.0))
        vel_f = sa.humanize_velocity(0.62 + 0.28 * spd_norm, phrase_weight=0.92 + 0.16 * prog_u, rng=rng)

        # A) Crisp tactile 18k gold rail clack (every bounce!)
        is_vert = w in (WALL_L, WALL_R)
        clack = foley.gold_rail_clack(vel=vel_f, is_vert=is_vert, tension=prog_u)
        clack_gain = 0.21 + 0.07 * prog_u
        if kind in (KIND_NM1, KIND_NM2, KIND_NM3):
            clack_gain *= 1.15
        mixer.add_event(clack, bt, gain=clack_gain, pan=pan, reverb_send=0.18, itd_ms=0.28)

        # Subtle warm felt-hammer body thud on deeper bounces
        if i % 2 == 0 or kind != KIND_NORMAL:
            thump = foley.base.felt_hammer_thump(vel=0.45 + 0.30 * prog_u, base_hz=92.0 if is_vert else 78.0)
            mixer.add_event(thump, bt, gain=0.20 + 0.10 * prog_u, pan=pan * 0.55, reverb_send=0.10)

        # B) Harmonic Chord Selection & Expressive Arpeggiation
        chord_idx = (i // 3) % len(CHORDS)
        # During final tension surge (t > 24.5s), pivot onto suspended A13sus4 dominant tension!
        if bt > 24.5:
            chord_idx = 3
        _, bass_p, mid_p, hi_p = CHORDS[chord_idx]

        # Rhodes Electric Piano (primary hypnotic ambient bed across Acts 1-3!)
        note_m = mid_p[(i * 2 + (1 if is_vert else 0)) % len(mid_p)]
        if prog_u > 0.55:
            note_m = hi_p[i % len(hi_p)] - 12
        vel_midi = int(np.clip(round(58 + 34 * vel_f + (10 if kind != KIND_NORMAL else 0)), 44, 108))
        note_dur = min(1.85, max(0.45, (t_breath - bt) * 0.95))
        rhodes_pans.append((max(0.0, bt - 0.004), pan * 0.72))
        rhodes_notes.append((bt, note_dur, note_m, vel_midi))
        # Warm root bass tone every 3rd bounce on Rhodes + Piano
        if i % 3 == 0:
            b_note = bass_p[(i // 3) % len(bass_p)]
            rhodes_notes.append((bt, min(2.4, max(0.5, t_breath - bt)), b_note, max(44, vel_midi - 14)))

        # Concert Harp crystalline pluck blooming 6 ms after mechanical rail clack (zero peak stack!)
        h_note = hi_p[(i + (2 if is_vert else 0)) % len(hi_p)]
        if bt < 11.0:
            h_note -= 12  # warm mid-register in Act 1
        harp_pans.append((max(0.0, bt + 0.002), pan * 0.85))
        harp_notes.append((bt + 0.006, min(1.5, max(0.35, t_breath - bt)), h_note, int(np.clip(vel_midi - 6, 42, 98))))

        # Felt Steinway Model D enters from Act 2 onward (t >= 9.5s) for cinematic weight!
        if bt >= 9.5:
            p_note = mid_p[i % len(mid_p)]
            piano_notes.append((bt + 0.004, min(1.7, max(0.35, t_breath - bt)), p_note, int(np.clip(vel_midi - 4, 46, 100))))
            if i % 4 == 0:
                # Refresh damper pedal gently on harmonic pivots
                piano_pedals.append((max(0.0, bt - 0.03), 0))
                piano_pedals.append((bt + 0.01, 118))
                piano_notes.append((bt, min(2.3, max(0.4, t_breath - bt)), bass_p[0], int(np.clip(vel_midi - 8, 44, 96))))

        # Shimmering Vibraphone accents in Act 3 urgency (t >= 20.5s)
        if bt >= 20.5:
            v_note = hi_p[(i * 3) % len(hi_p)]
            vibe_notes.append((bt, min(1.1, max(0.25, t_breath - bt)), v_note, int(np.clip(vel_midi - 10, 42, 92))))

    # -----------------------------------------------------------------------
    # 2. Escalating Near-Miss Suspense Swells & Dissonant Metallic Chimes
    # -----------------------------------------------------------------------
    # A) NM1 (4.2 mm @ ~10.73s): brief slow-mo breath + rising low string swell + minor-2nd metallic chime
    mixer.add_event(foley.slowmo_breath(dur_s=0.52, depth=0.52), max(0.0, t_nm1 - 0.36), gain=0.45, pan=-0.45, reverb_send=0.30)
    mixer.add_event(foley.near_miss_dissonant_chime(level=1), t_nm1 + 0.010, gain=0.28, pan=-0.58, reverb_send=0.44)
    for m, v in ((57, 52), (64, 50), (69, 54)):  # A3, E4, A4 soft anticipation swell
        strings_notes.append((t_nm1 - 1.55, 1.75, m, v))

    # B) NM2 (1.4 mm @ ~19.01s): deeper slow-mo breath + darker string tension + sharp minor-9th metallic chime
    mixer.add_event(foley.slowmo_breath(dur_s=0.64, depth=0.70), t_nm2 - 0.44, gain=0.56, pan=-0.52, reverb_send=0.35)
    mixer.add_event(foley.near_miss_dissonant_chime(level=2), t_nm2 + 0.010, gain=0.34, pan=-0.65, reverb_send=0.48)
    for m, v in ((54, 60), (61, 58), (66, 64), (73, 60)):  # F#m9 tense build into 1.4 mm miss!
        strings_notes.append((t_nm2 - 2.10, 2.30, m, v))

    # C) NM3 (0.4 mm @ ~27.22s — Peak Torture!):
    #    Deep slow-mo swell + urgent rising string cluster + gasp-inducing harmonic suspension!
    mixer.add_event(foley.slowmo_breath(dur_s=0.78, depth=0.88), t_nm3 - 0.54, gain=0.68, pan=-0.58, reverb_send=0.38)
    mixer.add_event(foley.near_miss_dissonant_chime(level=3), t_nm3 + 0.010, gain=0.42, pan=-0.68, reverb_send=0.54)
    for m, v in ((45, 70), (57, 68), (64, 72), (71, 70), (73, 74)):  # High-tension A13sus4/#9 swell
        strings_notes.append((t_nm3 - 2.65, 2.80, m, v))
    # Fragile high crystal glink punctuating the microscopic 0.4 mm rail kiss
    mixer.add_event(foley.base.glass_clink(freq_hz=3136.0, vel=0.78), t_nm3 + 0.018, gain=0.18, pan=-0.72, reverb_send=0.45)

    # D) Final Corner-Lock Crescendo (28.60s -> 31.67s):
    #    Soaring dominant A13sus4 -> A7 string riser climbing straight into the 130 ms vacuum breath!
    riser_dur = max(0.5, t_breath - 28.55)
    for j, (m, v) in enumerate(((45, 72), (52, 70), (57, 74), (64, 78), (69, 82), (73, 84), (76, 86))):
        st_t = 28.55 + 0.34 * j
        if st_t < t_breath - 0.12:
            strings_notes.append((st_t, t_breath - st_t, m, v))
    # Final slow-mo approach air-pull right before the vacuum breath (30.85s -> 31.67s)
    mixer.add_event(foley.slowmo_breath(dur_s=0.82, depth=0.92), 30.85, gain=0.65, pan=0.42, reverb_send=0.32)
    # Subtle brass bridge shimmer building along the final laser diagonal
    mixer.add_event(foley.base.brass_bridge_shimmer(freq_hz=440.0, dur_s=1.05, vel=0.70), 30.65, gain=0.32, pan=0.45, reverb_send=0.45)

    # -----------------------------------------------------------------------
    # 3. Render Dry 32-Bit Float FluidSynth Stems (Zero GM Reverb/Chorus)
    # -----------------------------------------------------------------------
    stem_rhodes = sa.render_fluidsynth_stem(
        rhodes_notes, total_dur_s=total_stem_dur, program=4,
        pan_events=rhodes_pans, gain=0.68,
    )
    stem_piano = sa.render_fluidsynth_stem(
        piano_notes, total_dur_s=total_stem_dur, program=0,
        pedal_events=piano_pedals, gain=0.66, felt_warmth=True,
    )
    stem_harp = sa.render_fluidsynth_stem(
        harp_notes, total_dur_s=total_stem_dur, program=46,
        pan_events=harp_pans, gain=0.62,
    )
    stem_vibe = sa.render_fluidsynth_stem(
        vibe_notes, total_dur_s=total_stem_dur, program=11, gain=0.52,
    )
    stem_strings = sa.render_fluidsynth_stem(
        strings_notes, total_dur_s=total_stem_dur, program=48,
        gain=0.48, expression_cc11=114,
    )

    mixer.add_stem(stem_rhodes, gain=0.80, reverb_send=0.38)
    mixer.add_stem(stem_piano, gain=0.58, reverb_send=0.34)
    mixer.add_stem(stem_harp, gain=0.48, reverb_send=0.44)
    mixer.add_stem(stem_vibe, gain=0.34, reverb_send=0.40)
    mixer.add_stem(stem_strings, gain=0.56, reverb_send=0.50)

    # -----------------------------------------------------------------------
    # 4. 130 ms Dead-Silent Vacuum Breath (31.67s -> 31.80s) BEFORE Corner Hit!
    #    Drops all pre-climax sound to -38 dB so the 0.00 mm release hits 10x harder!
    # -----------------------------------------------------------------------
    i_b0 = int(round(t_breath * SR))
    i_b1 = int(round(t_corner * SR))
    fade_in_n = int(round(0.018 * SR))
    vac_floor = 0.012  # -38.4 dB obsidian vacuum silence!
    env_duck = np.ones(mixer.n_buf, dtype=np.float64)
    if i_b1 > i_b0 + fade_in_n:
        t_fi = np.linspace(0.0, 0.5 * math.pi, fade_in_n)
        env_duck[i_b0 : i_b0 + fade_in_n] = vac_floor + (1.0 - vac_floor) * (np.cos(t_fi) ** 2)
        env_duck[i_b0 + fade_in_n : i_b1] = vac_floor
        tail_cut = int(round(0.035 * SR))
        end_c = min(mixer.n_buf, i_b1 + tail_cut)
        env_duck[i_b1:end_c] = np.linspace(vac_floor, 0.0, end_c - i_b1)
        env_duck[end_c:] = 0.0

    mixer.dry *= env_duck[:, None]
    mixer.wet_send *= env_duck[:, None]
    mixer.sub *= env_duck[:, None]

    # -----------------------------------------------------------------------
    # 5. ECSTATIC EXACT CORNER HIT PAYOFF (31.80s -> 35.00s):
    #    Dual-Rail Gold Lock + Velvet Sub-Bloom + Dmaj9 Grand + Harp + Handchimes!
    # -----------------------------------------------------------------------
    # A) Simultaneous Dual-Rail 18k Gold Lock Chime
    mixer.add_event(foley.corner_lock_impact(), t_corner, gain=0.50, pan=0.22, reverb_send=0.44)

    # B) Lush Centered Mono Velvet Sub-Bloom (D2 = 73.42 Hz)
    sub_bloom = foley.base.velvet_sub_bloom(freq_hz=73.42, dur_s=2.95, vel=0.92)
    mixer.add_event(sub_bloom, t_corner, gain=0.60, pan=0.0, reverb_send=0.0, to_sub=True)

    # C) Radiant Dmaj9 Resolution (Felt Steinway Grand + Warm Rhodes + Concert Harp Glissando!)
    res_piano = [
        (t_corner + 0.000, 3.05, 50, 96),  # D3
        (t_corner + 0.008, 3.05, 57, 88),  # A3
        (t_corner + 0.016, 3.00, 62, 92),  # D4
        (t_corner + 0.024, 2.95, 66, 94),  # F#4
        (t_corner + 0.034, 2.90, 69, 88),  # A4
        (t_corner + 0.044, 2.85, 73, 90),  # C#5
        (t_corner + 0.056, 2.80, 76, 86),  # E5
        (t_corner + 0.070, 2.75, 78, 88),  # F#5
    ]
    res_rhodes = [
        (t_corner + 0.004, 3.00, 50, 82),
        (t_corner + 0.012, 2.98, 61, 78),  # C#4
        (t_corner + 0.020, 2.95, 66, 84),  # F#4
        (t_corner + 0.028, 2.90, 69, 82),  # A4
        (t_corner + 0.038, 2.85, 76, 80),  # E5
    ]
    res_harp_notes = [
        (t_corner + 0.012 + 0.024 * j, 2.70, m, 94 - 2 * j)
        for j, m in enumerate((62, 66, 69, 73, 76, 78, 81, 86, 88))
    ]
    res_harp_pans = [
        (t_corner + 0.008 + 0.024 * j, float(0.65 - 0.14 * j))
        for j in range(len(res_harp_notes))
    ]

    stem_res_piano = sa.render_fluidsynth_stem(
        res_piano, total_dur_s=total_stem_dur, program=0,
        pedal_events=[(t_corner, 127)], gain=0.74, felt_warmth=True,
    )
    stem_res_rhodes = sa.render_fluidsynth_stem(
        res_rhodes, total_dur_s=total_stem_dur, program=4, gain=0.66,
    )
    stem_res_harp = sa.render_fluidsynth_stem(
        res_harp_notes, total_dur_s=total_stem_dur, program=46,
        pan_events=res_harp_pans, gain=0.68,
    )

    mixer.add_stem(stem_res_piano, gain=0.44, reverb_send=0.46)
    mixer.add_stem(stem_res_rhodes, gain=0.34, reverb_send=0.44)
    mixer.add_stem(stem_res_harp, gain=0.35, reverb_send=0.50)

    # D) Shimmering Stereo VCSL Handchimes Halo (D5, F#5, A5, C#6, E6)
    for j, (cm, cpan) in enumerate(((74, -0.52), (78, 0.52), (81, -0.28), (85, 0.34), (88, 0.0))):
        ch_sig = handchimes.render_note(cm, duration_s=2.80)
        mixer.add_event(ch_sig, t_corner + 0.018 + 0.032 * j, gain=0.15, pan=cpan, reverb_send=0.56)

    # E) Prismatic Sparkle Micro-Glints (synced to the 80 golden sparks bursting from Top-Right!)
    sparkle_midis = (86, 88, 90, 93, 97, 98, 93, 90)
    for j, sm in enumerate(sparkle_midis):
        t_sp = t_corner + 0.06 + 0.085 * j + float(rng.uniform(0.0, 0.035))
        sp_pan = float(0.68 - 0.16 * j)
        gl_sig = glock.render_note(sm, duration_s=1.15)
        mixer.add_event(gl_sig, t_sp, gain=0.075 * (0.92 ** j), pan=sp_pan, reverb_send=0.58)
        if j % 2 == 0:
            mixer.add_event(
                foley.base.glass_clink(freq_hz=sa.midi_to_hz(sm), vel=0.52),
                t_sp + 0.015, gain=0.08, pan=sp_pan, reverb_send=0.45,
            )

    # -----------------------------------------------------------------------
    # 6. Midnight-Hall Convolution Reverb & Broadcast Mastering (-14 LUFS / -1 dBTP)
    # -----------------------------------------------------------------------
    qa = mixer.master_and_export(
        out_wav=out_wav,
        reverb_preset="midnight_hall",
        rt60_s=2.35,
        predelay_ms=26.0,
        wet_gain=0.40,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=9.0,
        phone_bass_warmth=0.24,
        presence_db=1.4,
        end_fade_s=0.28,
    )

    if out_mp3 is not None:
        out_mp3.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-i", str(out_wav),
                "-c:a", "libmp3lame", "-b:a", "320k", "-ar", str(SR),
                str(out_mp3),
            ],
            check=True,
        )
        print(f"[dvd_2d/sound] Wrote 320k MP3 preview -> {out_mp3}", flush=True)

    return qa


if __name__ == "__main__":
    sim_p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/dvd_2d/sim.npz")
    wav_p = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/dvd_2d/dvd_2d.wav")
    mp3_p = Path(sys.argv[3]) if len(sys.argv) > 3 else wav_p.with_name(wav_p.stem + "_preview.mp3")
    build_audio(sim_p, wav_p, mp3_p)
