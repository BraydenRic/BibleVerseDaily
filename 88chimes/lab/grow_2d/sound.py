"""Broadcast/ASMR Studio Audio Renderer for `grow_2d`
("Every bounce it grows — can it escape?", 34.0s, travertine_studio).

    ~/rifeenv/bin/python sound.py [sim.npz] [out.wav] [out_preview.mp3]

Defaults:
    sim.npz        -> /home/lm1/88lab/grow_2d/sim.npz
    out.wav        -> /home/lm1/88lab/grow_2d/grow_2d.wav
    out_preview.mp3-> /home/lm1/88lab/grow_2d/grow_2d_preview.mp3

Layers (all frame-exact to `sim.npz` video timestamps & slow-mo curve!):
  1. Tactile Acoustic Foley: Physically modeled glossy terracotta-ceramic on anodized dark-titanium
     clicks (body resonance lowers naturally as marble grows from 11cm -> 95cm!), crystalline jaw
     edge grazes on both near-misses, tense metallic pinch crunch + titanium groan during 0.32x
     slow-mo wedge, explosive elastic pop-back, 11 hairline fracture stress pings, and 12 stereo-
     panned shattering titanium arc shards skittering across Roman travertine stone.
  2. Warm Rising Acoustic Melody (Zero Octave Bugs!): VSCO2 stereo Marimba (`roots.json` fine-tuned)
     + FluidSynth Concert Harp (GM 46) + Felt Steinway Model D Grand (GM 0) ascending a luminous
     D-Major motif in Act 1, pivoting to driving B-minor tension in Act 3.
  3. Claustrophobic Escalation Ensemble: Accelerating staccato Pizzicato Strings (GM 45) +
     swelling String Ensemble (GM 48) climbing smoothly into the frantic 24 hits/sec drumroll.
  4. 150ms Micro-Breath Silence Pocket (31.00s -> 31.15s): Clean bus duck to -30 dB leaving only
     a fragile crystalline stress tink right before the hydraulic shatter explodes!
  5. Hydraulic Shatter Climax (31.15s -> 34.0s): Resonant 12-shard metallic chord + radiant Dmaj9
     Steinway/Harp/Handchimes resolution + centered Velvet Sub Bloom (D2 = 73.42 Hz).
  6. Sunlit Wooden-Chapel Convolution Reverb + Mobile-First Mastering (-14.0 LUFS / -1.0 dBTP linear).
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

# Hit kind constants (matching sim.py)
HIT_WALL = 0
HIT_JAW = 1
HIT_NEAR_MISS = 2
HIT_WEDGE_HIT = 3
HIT_WEDGE_POP = 4
HIT_SHATTER = 5


class GrowFoley:
    """Custom tactile ceramic-on-titanium & hydraulic-fracture foley tailored for travertine_studio."""

    def __init__(self, seed: int = 8803):
        self.rng = np.random.default_rng(seed)
        self.base = sa.FoleySynth(seed=seed + 17)

    def ceramic_titanium_click(
        self,
        fill_frac: float,
        vel: float = 0.75,
        stress: float = 0.0,
        is_jaw: bool = False,
    ) -> np.ndarray:
        """Crisp ceramic marble striking anodized dark-titanium ring wall.

        - Ceramic marble knock lowers naturally as marble grows (smaller = crisp porcelain clink,
          larger = deeper hollow ceramic dome thock!).
        - Titanium ring overtone tightens slightly under Act 3 hydraulic strain!
        """
        n = int(0.11 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        u = float(np.clip(fill_frac, 0.10, 1.0))

        # 1) Glossy ceramic marble body knock (2650 Hz -> 680 Hz as marble grows!)
        f_cer = 2650.0 * ((0.12 / max(0.12, u)) ** 0.62)
        f_cer = float(np.clip(f_cer, 640.0, 2900.0))
        cer = (
            0.70 * np.sin(2.0 * math.pi * f_cer * t) * np.exp(-t * 95.0)
            + 0.35 * np.sin(2.0 * math.pi * (f_cer * 1.58) * t + 0.5) * np.exp(-t * 140.0)
        )

        # 2) Anodized titanium ring ping (crisp subtle metallic halo, rises with stress!)
        f_ti = (2180.0 if not is_jaw else 2840.0) * (1.0 + 0.24 * stress)
        ti = (
            0.42 * np.sin(2.0 * math.pi * f_ti * t) * np.exp(-t * 48.0)
            + 0.24 * np.sin(2.0 * math.pi * (f_ti * 1.675) * t + 1.1) * np.exp(-t * 72.0)
            + 0.12 * np.sin(2.0 * math.pi * (f_ti * 2.41) * t + 2.0) * np.exp(-t * 110.0)
        )

        # 3) Tactile dry impact micro-transient (3 ms crisp contact click)
        noise = self.rng.standard_normal(n).astype(np.float32)
        bp = butter(2, (1600.0, 7800.0), "band", fs=SR, output="sos")
        tick = sosfilt(bp, noise).astype(np.float32) * np.exp(-t * 360.0)

        # 4) Warm low body thump (scales up smoothly as marble gains mass!)
        f_lo = 175.0 - 68.0 * u
        thump = np.sin(2.0 * math.pi * f_lo * t) * np.exp(-t * 44.0) * (0.28 + 0.65 * u)

        atk = np.minimum(1.0, t / 0.0007)
        sig = (cer * 0.55 + ti * (0.48 if is_jaw else 0.30) + tick * 0.62 + thump * 0.45) * atk
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.85 * vel).astype(np.float32)

    def slowmo_entry_whoosh(self, dur_s: float = 0.42) -> np.ndarray:
        """Subtle cinematic downward time-dilation breath entering the 0.32x wedge."""
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR
        u = t / dur_s
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        # Warm band-limited airy sweep
        lo = sosfilt(butter(2, (90.0, 520.0), "band", fs=SR, output="sos"), noise, axis=0)
        # Pitch-dropping velvet tone (220 Hz -> 82 Hz)
        f = 220.0 * ((82.0 / 220.0) ** u)
        tone = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * 0.45
        env = np.sin(math.pi * u) ** 1.4
        sig = (lo * 0.55 + tone[:, None] * 0.45) * env[:, None]
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.50).astype(np.float32)

    def wedge_crunch_and_groan(self, dur_s: float = 1.60) -> np.ndarray:
        """Tense ceramic-on-titanium jaw pinch crunch + strained metallic groan + shudder creaks."""
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR
        u = t / dur_s

        # 1) Initial dual-jaw pinch impact crunch (first 75 ms)
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        crunch = sosfilt(butter(2, (650.0, 5200.0), "band", fs=SR, output="sos"), noise, axis=0)
        crunch *= (np.minimum(1.0, t / 0.002) * np.exp(-t * 28.0))[:, None] * 1.25

        # 2) Deep strained dark-titanium groan (inharmonic bowed metallic modes + shudder AM!)
        shudder_lfo = 0.65 + 0.35 * np.sin(2.0 * math.pi * 8.2 * t)
        groan_env = np.minimum(1.0, t / 0.055) * (0.45 + 0.65 * (u ** 0.7)) * np.minimum(1.0, (dur_s - t) / 0.06)
        # Slight upward stress pitch bend as pinch builds toward pop-back
        bend = 1.0 + 0.09 * (u ** 1.4)
        ph1 = np.cumsum(112.0 * bend) / SR
        ph2 = np.cumsum(174.5 * bend) / SR
        ph3 = np.cumsum(318.0 * bend) / SR
        ph4 = np.cumsum(542.0 * bend) / SR
        fm = 0.55 * np.sin(2.0 * math.pi * 56.0 * t)
        g_l = (
            0.55 * np.sin(2.0 * math.pi * ph1 + fm * 0.35)
            + 0.38 * np.sin(2.0 * math.pi * ph2 + fm * 0.55)
            + 0.22 * np.sin(2.0 * math.pi * ph3 + 0.4)
            + 0.14 * np.sin(2.0 * math.pi * ph4 + 1.2)
        )
        g_r = (
            0.55 * np.sin(2.0 * math.pi * (ph1 * 1.003) + fm * 0.35 + 0.3)
            + 0.38 * np.sin(2.0 * math.pi * (ph2 * 0.997) + fm * 0.55 + 0.8)
            + 0.22 * np.sin(2.0 * math.pi * (ph3 * 1.004) + 1.1)
            + 0.14 * np.sin(2.0 * math.pi * (ph4 * 0.996) + 2.0)
        )
        groan = np.stack([g_l, g_r], axis=1) * (groan_env * shudder_lfo)[:, None]

        # 3) Micro-creak ceramic friction ticks during shudder hold (0.35s .. 1.45s)
        creak = np.zeros((n, 2), dtype=np.float32)
        for ct in np.linspace(0.28, dur_s - 0.14, 11):
            c_idx = int(ct * SR)
            cn = int(0.028 * SR)
            if c_idx + cn < n:
                tt = np.arange(cn, dtype=np.float32) / SR
                f_c = float(self.rng.uniform(1150.0, 2600.0))
                burst = np.sin(2.0 * math.pi * f_c * tt) * np.exp(-tt * 145.0) * 0.22
                pan_l = float(self.rng.uniform(0.35, 0.85))
                creak[c_idx:c_idx + cn, 0] += burst * pan_l
                creak[c_idx:c_idx + cn, 1] += burst * (1.2 - pan_l)

        sig = crunch * 0.85 + groan * 0.72 + creak * 0.55
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.90).astype(np.float32)

    def wedge_elastic_pop(self) -> np.ndarray:
        """Crisp explosive elastic ceramic-jaw pop-back release!"""
        n = int(0.24 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        # Rapid upward elastic snap (140 Hz -> 520 Hz over 26ms)
        f = 140.0 + 380.0 * (1.0 - np.exp(-t * 90.0))
        pop_body = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * np.exp(-t * 28.0) * np.minimum(1.0, t / 0.0015)
        # Titanium jaw snap-back ring
        snap = (
            0.55 * np.sin(2.0 * math.pi * 1680.0 * t) * np.exp(-t * 36.0)
            + 0.35 * np.sin(2.0 * math.pi * 2760.0 * t) * np.exp(-t * 48.0)
        )
        noise = sosfilt(butter(2, (1200.0, 7500.0), "band", fs=SR, output="sos"),
                        self.rng.standard_normal(n).astype(np.float32)) * np.exp(-t * 240.0)
        sig = pop_body * 0.85 + snap * 0.45 + noise * 0.65
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.92).astype(np.float32)

    def fracture_crack_ping(self, intensity: float = 0.7) -> np.ndarray:
        """Razor-thin brittle titanium hairline fracture ping."""
        n = int(0.14 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f0 = float(self.rng.uniform(2900.0, 4800.0))
        sig = (
            0.65 * np.sin(2.0 * math.pi * f0 * t) * np.exp(-t * 58.0)
            + 0.35 * np.sin(2.0 * math.pi * (f0 * 1.47) * t) * np.exp(-t * 82.0)
        )
        tick = sosfilt(butter(2, (4200.0, 11500.0), "band", fs=SR, output="sos"),
                       self.rng.standard_normal(n).astype(np.float32)) * np.exp(-t * 420.0)
        out = (sig * 0.55 + tick * 0.70) * np.minimum(1.0, t / 0.0005)
        peak = float(np.max(np.abs(out))) + 1e-9
        return (out / peak * 0.75 * intensity).astype(np.float32)

    def hydraulic_shatter_burst(self) -> np.ndarray:
        """Massive visceral hydraulic ring-fracture snap + crystalline ceramic release!"""
        n = int(0.65 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        crack = sosfilt(butter(2, (1400.0, 11000.0), "band", fs=SR, output="sos"), noise, axis=0)
        crack *= (np.minimum(1.0, t / 0.0006) * np.exp(-t * 32.0))[:, None]
        # Deep punchy hydraulic release transient (110 Hz -> 42 Hz)
        f_sub = 42.0 + 78.0 * np.exp(-t * 34.0)
        punch = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 11.0) * np.minimum(1.0, t / 0.002)
        sig = crack * 0.90 + punch[:, None] * 0.78
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.98).astype(np.float32)

    def titanium_shard_ring(self, freq_hz: float, dur_s: float = 1.25, vel: float = 0.7) -> np.ndarray:
        """Resonant beveled titanium arc-segment singing & skittering on Roman travertine stone."""
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR
        # Curved titanium bar modal ratios (bright, musical, metallic)
        ratios = (1.0, 1.504, 2.268, 3.19)
        decays = (4.2, 6.8, 10.5, 16.0)
        amps = (1.0, 0.48, 0.24, 0.12)
        sig = np.zeros(n, dtype=np.float32)
        for r, d, a in zip(ratios, decays, amps):
            f = freq_hz * r
            if f < 16500.0:
                sig += a * np.sin(2.0 * math.pi * f * t + self.rng.uniform(0, 2 * math.pi)) * np.exp(-t * d)
        # Initial crisp metallic snap + 2-3 tiny stone-skitter ticks as shard slides across travertine
        tick0 = sosfilt(butter(2, (2800.0, 9500.0), "band", fs=SR, output="sos"),
                        self.rng.standard_normal(n).astype(np.float32)) * np.exp(-t * 260.0)
        sig = sig * 0.70 + tick0 * 0.40
        for sk_t in (float(self.rng.uniform(0.16, 0.34)), float(self.rng.uniform(0.40, 0.68))):
            si = int(sk_t * SR)
            sn = int(0.022 * SR)
            if si + sn < n:
                tt = np.arange(sn, dtype=np.float32) / SR
                sk = np.sin(2.0 * math.pi * (freq_hz * 1.52) * tt) * np.exp(-tt * 130.0) * 0.28
                sig[si:si + sn] += sk
        sig *= np.minimum(1.0, t / 0.0008)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.80 * vel).astype(np.float32)


def build_audio(sim_path: Path, out_wav: Path, out_mp3: Path | None = None) -> dict:
    d = np.load(str(sim_path))
    dur = float(d["dur"])
    r_in = float(d["r_in"])
    t_nm1 = float(d["t_nm1"])
    t_nm2 = float(d["t_nm2"])
    t_wedge_start = float(d["t_wedge_start"])
    t_wedge_hit = float(d["t_wedge_hit"])
    t_wedge_pop = float(d["t_wedge_pop"])
    t_wedge_end = float(d["t_wedge_end"])
    t_breath = float(d["t_breath_start"])
    t_shatter = float(d["t_shatter"])
    shatter_frame = int(d["shatter_frame"])

    hit_t = d["hit_t"]
    hit_x = d["hit_x"]
    hit_vn = d["hit_vn"]
    hit_r = d["hit_r"]
    hit_kind = d["hit_kind"]
    shard_pos = d["shard_pos"]

    print(f"[grow_2d/sound] Synthesizing studio audio ({dur:.2f}s, {len(hit_t)} events)...", flush=True)

    tail_s = 3.2
    total_stem_dur = dur + tail_s
    mixer = sa.StudioMixer(duration_s=dur, tail_s=tail_s, loop_wrap=False)
    foley = GrowFoley(seed=8803)
    rng = np.random.default_rng(8803)

    marimba = sa.get_sample_bank("marimba")
    glock = sa.get_sample_bank("glock")
    handchimes = sa.get_sample_bank("handchimes")

    # Musical Pitch Palettes (D Major sunlit Act 1 -> B Minor / Dsus tension Act 3 -> Dmaj9 Shatter!)
    # Act 1: warm ascending D-Major pentatonic/diatonic across 2.5 octaves (D4=62 .. F#6=90)
    ACT1_SCALE = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86, 88, 90]
    # Act 3: tense rising B-minor / Dorian -> Lydian climax climbing smoothly (B3=59 .. D6=86 -> F#6=90)
    ACT3_SCALE = [59, 61, 62, 64, 66, 67, 69, 71, 73, 74, 76, 78, 79, 81, 83, 85, 86, 88, 90]

    piano_notes: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = [(0.0, 127)]
    harp_notes: list[tuple[float, float, int, int]] = []
    harp_pans: list[tuple[float, float]] = []
    pizz_notes: list[tuple[float, float, int, int]] = []
    pizz_pans: list[tuple[float, float]] = []
    strings_notes: list[tuple[float, float, int, int]] = []

    act1_idx = 0
    act3_idx = 0
    last_pizz_t = -1.0
    last_harp_t = -1.0

    # Gentle opening piano pedal lift before Act 2 twist and before shatter
    piano_pedals.append((max(0.1, t_wedge_hit - 0.08), 0))
    piano_pedals.append((t_wedge_hit + 0.02, 127))
    piano_pedals.append((max(0.1, t_wedge_pop - 0.06), 0))
    piano_pedals.append((t_wedge_pop + 0.02, 127))
    piano_pedals.append((max(0.1, t_breath - 0.04), 0))
    piano_pedals.append((t_shatter + 0.01, 127))

    # -----------------------------------------------------------------------
    # 1. Per-Bounce Ceramic-on-Titanium Foley + Rising Musical Melody
    # -----------------------------------------------------------------------
    for i in range(len(hit_t)):
        t0 = float(hit_t[i])
        hx = float(hit_x[i])
        vn = float(hit_vn[i])
        hr = float(hit_r[i])
        kind = int(hit_kind[i])
        fill = min(1.0, hr / r_in)
        pan = float(np.clip(hx * 0.68, -0.78, 0.78))
        stress = max(0.0, (fill - 0.72) / 0.28) if t0 > t_wedge_end else 0.0

        if kind == HIT_SHATTER:
            continue  # handled in dedicated Hydraulic Shatter climax section!

        if kind == HIT_WEDGE_HIT:
            # Slow-mo entry breath + tense metallic jaw crunch & titanium groan!
            mixer.add_event(foley.slowmo_entry_whoosh(0.42), max(0.0, t_wedge_start - 0.02), gain=0.45, pan=pan * 0.5, reverb_send=0.25)
            groan_dur = max(0.95, (t_wedge_pop - t_wedge_hit) + 0.05)
            mixer.add_event(foley.wedge_crunch_and_groan(groan_dur), t0, gain=1.08, pan=pan * 0.55, reverb_send=0.28)
            # Dark dramatic low Steinway octave + subtle tension strings during wedge hold!
            piano_notes.append((t0 + 0.01, groan_dur * 0.95, 35, 76))  # B1
            piano_notes.append((t0 + 0.02, groan_dur * 0.95, 47, 74))  # B2
            piano_notes.append((t0 + 0.04, groan_dur * 0.90, 54, 62))  # F#3
            strings_notes.append((t0 + 0.06, groan_dur, 47, 72))       # B2
            strings_notes.append((t0 + 0.08, groan_dur, 59, 64))       # B3
            continue

        if kind == HIT_WEDGE_POP:
            # Explosive elastic pop-back + dramatic minor pivot chord!
            mixer.add_event(foley.wedge_elastic_pop(), t0, gain=0.96, pan=pan * 0.6, reverb_send=0.28)
            piano_notes.append((t0, 1.4, 47, 94))  # B2
            piano_notes.append((t0 + 0.008, 1.3, 54, 86))  # F#3
            piano_notes.append((t0 + 0.016, 1.2, 59, 82))  # B3
            piano_notes.append((t0 + 0.024, 1.1, 62, 78))  # D4
            harp_pans.append((max(0.0, t0 - 0.004), pan))
            harp_notes.append((t0, 1.2, 74, 88))
            continue

        # Normal Wall Bounce / Jaw Graze / Near-Miss
        is_nm = (kind == HIT_NEAR_MISS)
        is_jaw = (kind in (HIT_JAW, HIT_NEAR_MISS))
        vel_norm = sa.humanize_velocity(
            base=min(1.0, 0.58 + 0.08 * vn),
            phrase_weight=1.12 if is_nm else (1.0 + 0.15 * stress),
            jitter=0.03,
            rng=rng,
        )

        # Tactile ceramic-on-titanium click (ALWAYS present on every bounce!)
        clk = foley.ceramic_titanium_click(fill_frac=fill, vel=vel_norm, stress=stress, is_jaw=is_jaw)
        # Slightly tighten click gain in final 24 hits/sec drumroll so it stays razor-crisp & unclipped!
        dt_prev = (t0 - float(hit_t[i - 1])) if i > 0 else 0.35
        density_atten = min(1.0, max(0.56, dt_prev / 0.065))
        mixer.add_event(
            clk, t0,
            gain=(0.66 if is_nm else 0.44) * density_atten,
            pan=pan,
            reverb_send=0.14 if dt_prev < 0.07 else 0.22,
            itd_ms=0.25,
        )

        if t0 < t_wedge_hit:
            # --- ACT 1: Sunlit Rising D-Major Ceramic Marimba + Concert Harp + Felt Piano ---
            # 4-note lyrical climbing cellular pattern across ACT1_SCALE
            cell = (0, 1, 2, 1)[act1_idx % 4]
            base_deg = min(len(ACT1_SCALE) - 3, int(act1_idx * (len(ACT1_SCALE) - 3) / 45.0))
            midi_n = ACT1_SCALE[min(len(ACT1_SCALE) - 1, base_deg + cell)]
            if is_nm:
                # Near-miss lifts a sparkling interval higher + crystalline titanium clink!
                midi_n = min(90, midi_n + 5)
                mixer.add_event(foley.base.glass_clink(freq_hz=2950.0 if t0 < 9.0 else 3480.0, vel=0.88), t0, gain=0.46, pan=pan, reverb_send=0.38)
                gl = glock.render_note(midi_n, duration_s=1.4)
                mixer.add_event(gl, t0, gain=0.24, pan=pan, reverb_send=0.48)

            # Warm VSCO2 Marimba (exact pitch-calibrated!)
            m_sig = marimba.render_note(midi_n, duration_s=1.15)
            mixer.add_event(m_sig, t0, gain=0.36 * vel_norm, pan=pan, reverb_send=0.30, itd_ms=0.18)

            # Concert Harp bloom on every 2nd bounce & near-misses
            if is_nm or (act1_idx % 2 == 0 and t0 - last_harp_t > 0.18):
                last_harp_t = t0
                harp_pans.append((max(0.0, t0 - 0.004), pan * 0.85))
                harp_notes.append((t0, 1.35, midi_n, int(np.clip(round(vel_norm * (96 if is_nm else 76)), 42, 98))))

            # Soft Felt Steinway harmonic warmth every 4th bounce (D -> A -> Bm -> G sunlit progression!)
            if act1_idx % 4 == 0:
                prog_roots = (50, 57, 47, 55)  # D3, A3, B2, G3
                root = prog_roots[(act1_idx // 4) % 4]
                if act1_idx > 0 and act1_idx % 8 == 0:
                    piano_pedals.append((max(0.05, t0 - 0.04), 0))
                    piano_pedals.append((t0 + 0.015, 127))
                piano_notes.append((t0, 1.45, root, int(np.clip(round(vel_norm * 66), 38, 72))))
                piano_notes.append((t0 + 0.012, 1.30, root + 7, int(np.clip(round(vel_norm * 56), 34, 62))))

            act1_idx += 1

        else:
            # --- ACT 3: Claustrophobic Escalation (Rising Pitch + Staccato Strings + Drumroll!) ---
            u_a3 = float(np.clip((fill - 0.32) / (0.994 - 0.32), 0.0, 1.0))
            # Climbs steadily through ACT3_SCALE with tight rhythmic 3-note tension motif
            motif_off = (0, 1, 2)[act3_idx % 3] if u_a3 < 0.78 else (0, 1)[act3_idx % 2]
            deg = min(len(ACT3_SCALE) - 3, int(round((u_a3 ** 0.92) * (len(ACT3_SCALE) - 3))))
            midi_n = ACT3_SCALE[min(len(ACT3_SCALE) - 1, deg + motif_off)]

            # Tighter marimba decay as bounces accelerate into frantic drumroll (0.65s -> 0.16s!)
            m_dur = 0.65 - 0.48 * (u_a3 ** 1.1)
            m_sig = marimba.render_note(midi_n, duration_s=m_dur, fade_out_s=min(0.14, m_dur * 0.45))
            mixer.add_event(
                m_sig, t0,
                gain=0.33 * vel_norm * density_atten * (0.92 + 0.25 * u_a3),
                pan=pan,
                reverb_send=0.22 * (1.0 - 0.55 * u_a3),
                itd_ms=0.15,
            )

            # Driving staccato Pizzicato Strings (thin cleanly to >= 75ms spacing so drumroll stays ultra-crisp!)
            if t0 - last_pizz_t >= (0.14 if u_a3 < 0.55 else 0.075):
                last_pizz_t = t0
                pizz_pans.append((max(0.0, t0 - 0.004), pan * 0.75))
                pizz_midi = midi_n - 12 if u_a3 < 0.65 else midi_n
                pizz_vel = int(np.clip(round((68 + 38 * u_a3) * vel_norm), 54, 112))
                pizz_notes.append((t0, 0.22, pizz_midi, pizz_vel))

            # Punctuated low felt-piano pressure pulse every ~1.2s in Act 3
            if act3_idx % 10 == 0 and t0 < t_breath - 0.35:
                bass_walk = (47, 49, 50, 52, 54, 55, 57, 57)  # B2 -> C#3 -> D3 -> E3 -> F#3 -> G3 -> A3 (dominant!)
                bn = bass_walk[min(len(bass_walk) - 1, int(u_a3 * len(bass_walk)))]
                piano_notes.append((t0, 0.95, bn, int(70 + 26 * u_a3)))
                piano_notes.append((t0 + 0.008, 0.90, bn - 12, int(62 + 28 * u_a3)))

            act3_idx += 1

    # -----------------------------------------------------------------------
    # 2. Claustrophobic Rising String Ensemble Swell + 11 Hairline Stress Cracks (22s -> 30.98s)
    # -----------------------------------------------------------------------
    swell_chords = [
        (20.8, 3.2, (47, 54, 59, 62), 54),   # Bm
        (23.8, 3.0, (49, 55, 61, 64), 64),   # C#dim7
        (26.5, 2.5, (50, 57, 62, 66), 76),   # D/A tension
        (28.7, 2.26, (57, 64, 67, 73, 76), 92),  # A7 dominant climax straight into 31.00s breath!
    ]
    for st0, sdur, notes_c, svel in swell_chords:
        end_clip = min(sdur, max(0.2, t_breath - st0 - 0.015))
        for nm in notes_c:
            strings_notes.append((st0, end_clip, nm, svel))

    # 11 brittle metallic hairline fracture crack pings across 26.2s -> 30.97s!
    crack_times = np.geomspace(1.0, 5.8, 11)
    crack_times = t_breath - 0.03 - (crack_times - 1.0) / 4.8 * 4.65
    crack_times = np.sort(crack_times)
    for k, ct in enumerate(crack_times):
        inten = 0.35 + 0.65 * (k / 10.0)
        c_pan = float(rng.uniform(-0.75, 0.75))
        mixer.add_event(foley.fracture_crack_ping(intensity=inten), float(ct), gain=0.38 * inten, pan=c_pan, reverb_send=0.18)

    # -----------------------------------------------------------------------
    # 3. Render Dry FluidSynth Stems (Felt Steinway D, Concert Harp, Pizzicato, String Swell)
    # -----------------------------------------------------------------------
    stem_piano = sa.render_fluidsynth_stem(
        piano_notes, total_dur_s=total_stem_dur, program=0,
        pedal_events=piano_pedals, gain=0.68, felt_warmth=True,
    )
    stem_harp = sa.render_fluidsynth_stem(
        harp_notes, total_dur_s=total_stem_dur, program=46,
        pan_events=harp_pans, gain=0.62,
    )
    stem_pizz = sa.render_fluidsynth_stem(
        pizz_notes, total_dur_s=total_stem_dur, program=45,
        pan_events=pizz_pans, gain=0.64,
    )
    stem_strings = sa.render_fluidsynth_stem(
        strings_notes, total_dur_s=total_stem_dur, program=48,
        gain=0.46, expression_cc11=112,
    )

    mixer.add_stem(stem_piano, gain=0.56, reverb_send=0.34)
    mixer.add_stem(stem_harp, gain=0.48, reverb_send=0.40)
    mixer.add_stem(stem_pizz, gain=0.44, reverb_send=0.22)
    mixer.add_stem(stem_strings, gain=0.36, reverb_send=0.45)

    # -----------------------------------------------------------------------
    # 4. 150ms Micro-Breath Silence Pocket (31.00s -> 31.15s) BEFORE Adding Shatter!
    #    Silently ducks all pre-shatter energy & reverb sends so shatter hits 10x harder!
    # -----------------------------------------------------------------------
    i_b0 = int(round(t_breath * SR))
    i_b1 = int(round(t_shatter * SR))
    duck_fade_in = int(round(0.022 * SR))
    duck_floor = 0.032  # -30 dB eerie hush!
    env_duck = np.ones(mixer.n_buf, dtype=np.float64)
    if i_b1 > i_b0 + duck_fade_in:
        # Smooth cosine drop into breath pocket
        t_fi = np.linspace(0.0, 0.5 * math.pi, duck_fade_in)
        env_duck[i_b0:i_b0 + duck_fade_in] = duck_floor + (1.0 - duck_floor) * (np.cos(t_fi) ** 2)
        env_duck[i_b0 + duck_fade_in:i_b1] = duck_floor
        # Also kill lingering pre-shatter stems AFTER shatter so the Dmaj9 resolution is 100% pure!
        # (Wait: keep pre-shatter ducked after i_b1 -> fade smoothly to 0.0 over 40ms post-shatter!)
        tail_cut = int(round(0.045 * SR))
        env_duck[i_b1:min(mixer.n_buf, i_b1 + tail_cut)] = np.linspace(duck_floor, 0.0, min(tail_cut, mixer.n_buf - i_b1))
        env_duck[min(mixer.n_buf, i_b1 + tail_cut):] = 0.0

    mixer.dry *= env_duck[:, None]
    mixer.wet_send *= env_duck[:, None]
    mixer.sub *= env_duck[:, None]

    # Single fragile crystalline tension stress tink floating inside the 150ms silence breath!
    mixer.add_event(
        foley.fracture_crack_ping(intensity=0.55),
        t_breath + 0.068,
        gain=0.14,
        pan=0.0,
        reverb_send=0.08,
    )

    # -----------------------------------------------------------------------
    # 5. HYDRAULIC SHATTER CLIMAX (31.15s -> 34.00s): 12 Titanium Shards + Dmaj9 + Sub Bloom!
    # -----------------------------------------------------------------------
    # A) Explosive hydraulic crack + brittle release
    mixer.add_event(foley.hydraulic_shatter_burst(), t_shatter, gain=1.05, pan=0.0, reverb_send=0.32)

    # B) Warm mono Velvet Sub Bloom (D2 = 73.42 Hz — rich chest-thumping studio payoff!)
    sub_bloom = foley.base.velvet_sub_bloom(freq_hz=73.42, dur_s=2.65, vel=0.98)
    mixer.add_event(sub_bloom, t_shatter, gain=0.92, pan=0.0, reverb_send=0.0, to_sub=True)

    # C) 12 Resonant Titanium Arc-Shard Rings synced to exact shard X positions & musical Dmaj9 partials!
    SHARD_MIDI = [74, 76, 78, 81, 83, 86, 88, 90, 93, 81, 86, 90]  # Luminous Dmaj9 shimmer
    for k in range(12):
        dt_stagger = 0.005 * k + float(rng.uniform(0.0, 0.032))
        sx = float(shard_pos[min(len(shard_pos) - 1, shatter_frame + 12), k, 0])
        s_pan = float(np.clip(sx * 0.68, -0.88, 0.88))
        freq_s = sa.midi_to_hz(SHARD_MIDI[k]) * float(rng.uniform(0.996, 1.004))
        sh_sig = foley.titanium_shard_ring(freq_hz=freq_s, dur_s=1.55, vel=0.84)
        mixer.add_event(sh_sig, t_shatter + dt_stagger, gain=0.30, pan=s_pan, reverb_send=0.42, itd_ms=0.32)
        if k % 2 == 0:
            # Crisp crystalline metallic shard clink as segments separate & settle onto travertine
            cl_t = t_shatter + 0.018 + 0.045 * (k // 2) + float(rng.uniform(0.0, 0.03))
            mixer.add_event(foley.base.glass_clink(freq_hz=freq_s * 2.0, vel=0.65), cl_t, gain=0.18, pan=s_pan, reverb_send=0.35)

    # D) Radiant Resolving D-Major 9 Chord (Felt Steinway Grand + Concert Harp + VCSL Handchimes!)
    res_piano = [
        (t_shatter + 0.000, 2.75, 50, 96),  # D3
        (t_shatter + 0.008, 2.75, 57, 88),  # A3
        (t_shatter + 0.016, 2.70, 62, 90),  # D4
        (t_shatter + 0.026, 2.65, 66, 92),  # F#4
        (t_shatter + 0.036, 2.60, 69, 86),  # A4
        (t_shatter + 0.048, 2.55, 76, 84),  # E5
        (t_shatter + 0.062, 2.50, 78, 86),  # F#5
    ]
    res_harp = [
        (t_shatter + 0.015 + 0.022 * j, 2.4, m, 92 - 2 * j)
        for j, m in enumerate((62, 66, 69, 74, 76, 78, 81, 86))
    ]
    stem_res_piano = sa.render_fluidsynth_stem(
        res_piano, total_dur_s=total_stem_dur, program=0,
        pedal_events=[(t_shatter, 127)], gain=0.74, felt_warmth=True,
    )
    stem_res_harp = sa.render_fluidsynth_stem(
        res_harp, total_dur_s=total_stem_dur, program=46, gain=0.68,
    )
    mixer.add_stem(stem_res_piano, gain=0.66, reverb_send=0.42)
    mixer.add_stem(stem_res_harp, gain=0.52, reverb_send=0.48)

    # Shimmering VCSL Handchimes halo (D5, F#5, A5, E6)
    for j, (cm, cpan) in enumerate(((74, -0.45), (78, 0.45), (81, -0.25), (88, 0.25))):
        ch_sig = handchimes.render_note(cm, duration_s=2.45)
        mixer.add_event(ch_sig, t_shatter + 0.02 + 0.025 * j, gain=0.20, pan=cpan, reverb_send=0.52)

    # -----------------------------------------------------------------------
    # 6. Studio Mastering (-14.0 LUFS / -1.0 dBTP Linear 2-Pass!) + 320k MP3 Preview
    # -----------------------------------------------------------------------
    qa = mixer.master_and_export(
        out_wav=out_wav,
        reverb_preset="wooden_chapel",
        rt60_s=1.85,
        predelay_ms=22.0,
        wet_gain=0.34,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=9.0,
        phone_bass_warmth=0.22,
        presence_db=1.5,
        end_fade_s=0.22,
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
        print(f"[grow_2d/sound] Wrote 320k MP3 preview -> {out_mp3}", flush=True)
    return qa


if __name__ == "__main__":
    sim_p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/grow_2d/sim.npz")
    wav_p = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/grow_2d/grow_2d.wav")
    mp3_p = Path(sys.argv[3]) if len(sys.argv) > 3 else wav_p.with_name(wav_p.stem + "_preview.mp3")
    build_audio(sim_p, wav_p, mp3_p)
