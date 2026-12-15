"""Broadcast/ASMR Studio Audio Renderer for `escape_2d`
("20 rings — wait for the final one", 35.0s, `obsidian_gold`).

    /home/lm1/rifeenv/bin/python sound.py [sim.npz] [out.wav] [out_preview.mp3]

Defaults:
    sim.npz         -> /home/lm1/88lab/escape_2d/sim.npz
    out.wav         -> /home/lm1/88lab/escape_2d/escape_2d.wav
    out_preview.mp3 -> /home/lm1/88lab/escape_2d/escape_2d_preview.mp3

3-Act Musical & Foley Architecture (frame-exact to `sim.npz` video timestamps):
  1. Act 1 (0-13.89s, Rings 1-10): Ascending D-Lydian VSCO2 stereo Marimba + FluidSynth
     Concert Harp (GM 46) & Felt Steinway Grand (GM 0) bounces & breaks, warm brushed-gold
     ring foley, plus a sharp metallic gap-lip graze near-miss at Ring 7 (~8.96s).
  2. Act 2 (13.89-24.06s, TWIN SPLIT!): Lush stereo Twin-Split harmonic bloom at Ring 10,
     unlocking Gold (Marimba + Concert Harp) vs. Glacier Cyan (FluidSynth Celesta + VSCO2
     Glockenspiel) stereo counterpoint as they tag-team shatter Rings 11-19.
  3. Act 3 (24.06-35.00s, SOLID TITANIUM BOSS RING): Heavy forged-titanium anvil + Timpani
     (GM 47) + Steinway bass octave impacts on Boss Hits #1..#4 with progressive fracture
     crackles -> slow-mo suspension swell during 0.30x '1 HIT LEFT!' -> clean 130ms silence
     breath (-30 dB duck) -> thunderous 16-shard titanium shatter + massive radiant Dmaj9
     Steinway/Harp/Celesta/Strings/Handchimes resolution + centered Velvet Sub Bloom (D2)!
  4. Mastered with `studio_audio.py` (`midnight_hall` convolution reverb, mobile-first EQ &
     missing-fundamental bass exciter, two-pass linear loudnorm -14.0 LUFS / -1.0 dBTP).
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

# Event kind constants (matching sim.py)
EV_GOLD_BOUNCE = 0
EV_RING_BREAK = 1
EV_LIP_NEARMISS = 2
EV_TWIN_SPLIT = 3
EV_ORB_ORB = 4
EV_BOSS_HIT = 5
EV_BOSS_SHATTER = 6


class EscapeFoley:
    """Custom tactile 18k-gold, crystal-orb, and forged-titanium anvil foley for `obsidian_gold`."""

    def __init__(self, seed: int = 8805):
        self.rng = np.random.default_rng(seed)
        self.base = sa.FoleySynth(seed=seed + 23)

    def gold_ring_tap(self, ring_idx: int, vel: float = 0.7, is_cyan: bool = False) -> np.ndarray:
        """Crisp jewel-orb tapping a brushed 18k champagne-gold chamfered C-ring."""
        n = int(0.085 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        u = float(np.clip(ring_idx / 18.0, 0.0, 1.0))
        # Inner smaller rings ring slightly brighter; outer rings slightly warmer brassy body
        f_ring = (2950.0 - 950.0 * u) * (1.14 if is_cyan else 1.0)
        metal = (
            0.62 * np.sin(2.0 * math.pi * f_ring * t) * np.exp(-t * 68.0)
            + 0.30 * np.sin(2.0 * math.pi * (f_ring * 1.56) * t + 0.7) * np.exp(-t * 95.0)
            + 0.14 * np.sin(2.0 * math.pi * (f_ring * 2.38) * t + 1.4) * np.exp(-t * 140.0)
        )
        noise = self.rng.standard_normal(n).astype(np.float32)
        tick = sosfilt(butter(2, (2200.0, 8600.0), "band", fs=SR, output="sos"), noise).astype(np.float32)
        tick *= np.exp(-t * 360.0)
        body = np.sin(2.0 * math.pi * (240.0 - 60.0 * u) * t) * np.exp(-t * 58.0) * 0.25
        sig = (metal * 0.50 + tick * 0.58 + body) * np.minimum(1.0, t / 0.0007)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.72 * vel).astype(np.float32)

    def gold_ring_break_shimmer(self, freq_hz: float, ring_idx: int, vel: float = 0.8) -> np.ndarray:
        """Tactile champagne-gold ring release + bright metallic shimmer dissolve."""
        n = int(0.42 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        # Bright metallic snap + upward airy metallic shimmer
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        sh = sosfilt(butter(2, (2600.0, 9400.0), "band", fs=SR, output="sos"), noise, axis=0).astype(np.float32)
        sh *= (np.minimum(1.0, t / 0.004) * np.exp(-t * 14.0))[:, None]
        f1 = min(6800.0, max(950.0, freq_hz * 2.0))
        f2 = min(9800.0, f1 * 1.502)
        ch_l = (
            0.60 * np.sin(2.0 * math.pi * f1 * t) * np.exp(-t * 10.5)
            + 0.35 * np.sin(2.0 * math.pi * f2 * t + 0.5) * np.exp(-t * 14.5)
        )
        ch_r = (
            0.60 * np.sin(2.0 * math.pi * (f1 * 1.0025) * t + 0.9) * np.exp(-t * 10.5)
            + 0.35 * np.sin(2.0 * math.pi * (f2 * 0.9975) * t + 1.7) * np.exp(-t * 14.5)
        )
        chime = np.stack([ch_l, ch_r], axis=1).astype(np.float32)
        # Tiny low release thump so every ring pop feels physically grounded on phone speakers
        th = np.sin(2.0 * math.pi * (145.0 - 2.0 * ring_idx) * t) * np.exp(-t * 36.0) * 0.38
        sig = chime * 0.58 + sh * 0.48 + th[:, None] * 0.45
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.82 * vel).astype(np.float32)

    def lip_graze_scrape(self, vel: float = 0.85) -> np.ndarray:
        """Sharp, heart-skipping chamfered gold gap-lip graze on Ring 7 near-miss!"""
        n = int(0.24 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        # Rising tense crystalline edge ping (2480 -> 3920 Hz quick glint)
        f_gl = 2480.0 + 1440.0 * (1.0 - np.exp(-t * 28.0))
        ring = np.sin(2.0 * math.pi * np.cumsum(f_gl) / SR) * np.exp(-t * 20.0)
        ring += 0.45 * np.sin(2.0 * math.pi * 4420.0 * t + 0.4) * np.exp(-t * 26.0)
        noise = self.rng.standard_normal(n).astype(np.float32)
        scrape = sosfilt(butter(2, (3200.0, 10800.0), "band", fs=SR, output="sos"), noise).astype(np.float32)
        scrape *= np.minimum(1.0, t / 0.0012) * np.exp(-t * 38.0)
        sig = (ring * 0.65 + scrape * 0.72) * np.minimum(1.0, t / 0.0008)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.86 * vel).astype(np.float32)

    def twin_split_bloom(self, dur_s: float = 0.95) -> np.ndarray:
        """Silky stereo crystal cleavage + widening harmonic air bloom when Gold splits into Twin Orbs!"""
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR
        u = t / dur_s
        # Crisp crystal split click at t=0
        cl = self.base.glass_clink(freq_hz=2349.3, vel=0.95)  # D7 crystal sheen
        # Widening stereo shimmer sweep (center -> wide L/R!)
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        air = sosfilt(butter(2, (1600.0, 7400.0), "band", fs=SR, output="sos"), noise, axis=0).astype(np.float32)
        air_env = (np.minimum(1.0, t / 0.015) * np.exp(-t * 4.5))
        air *= air_env[:, None]
        # Twin diverging harmonic glints (Left = Gold warmth A5=880Hz, Right = Cyan crystal D6=1174.7Hz)
        l_gl = (
            0.55 * np.sin(2.0 * math.pi * 880.0 * t) * np.exp(-t * 3.8)
            + 0.35 * np.sin(2.0 * math.pi * 1760.0 * t + 0.3) * np.exp(-t * 5.2)
        )
        r_gl = (
            0.55 * np.sin(2.0 * math.pi * 1174.66 * t + 0.6) * np.exp(-t * 3.8)
            + 0.35 * np.sin(2.0 * math.pi * 2349.32 * t + 1.1) * np.exp(-t * 5.2)
        )
        # Smoothly pan apart over first 180ms
        w = np.minimum(1.0, u / 0.22)
        sig = np.zeros((n, 2), dtype=np.float32)
        sig[:, 0] = (0.7 * l_gl + (1.0 - 0.6 * w) * 0.3 * r_gl) * np.minimum(1.0, t / 0.008)
        sig[:, 1] = (0.7 * r_gl + (1.0 - 0.6 * w) * 0.3 * l_gl) * np.minimum(1.0, t / 0.008)
        sig += air * 0.42
        m_cl = min(n, len(cl))
        sig[:m_cl, 0] += cl[:m_cl] * 0.62
        sig[:m_cl, 1] += cl[:m_cl] * 0.62
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.90).astype(np.float32)

    def titanium_anvil_impact(self, hit_num: int, vel: float = 0.92) -> np.ndarray:
        """Heavy forged-titanium anvil clang + deep chest sub-thump + spreading fracture crackle!"""
        n = int(0.85 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        # Pitch tightens subtly from Hit #1 -> Hit #4 as structural stress climbs!
        stress = (hit_num - 1) / 3.0
        f0 = 385.0 * (1.0 + 0.14 * stress)
        # Forged metallic anvil inharmonic partials
        ratios = (1.0, 1.542, 2.285, 3.17, 4.42, 6.18)
        decays = (4.8, 6.2, 8.5, 12.0, 18.0, 26.0)
        amps = (1.0, 0.78, 0.56, 0.40, 0.25, 0.14)
        l_m = np.zeros(n, dtype=np.float32)
        r_m = np.zeros(n, dtype=np.float32)
        for r, d, a in zip(ratios, decays, amps):
            f = f0 * r
            ph = float(self.rng.uniform(0.0, 2.0 * math.pi))
            l_m += a * np.sin(2.0 * math.pi * f * t + ph) * np.exp(-t * d)
            r_m += a * np.sin(2.0 * math.pi * (f * 1.0032) * t + ph + 0.4) * np.exp(-t * d)
        metal = np.stack([l_m, r_m], axis=1)

        # Massive forged hammer transient crunch (first 35ms)
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        slam = sosfilt(butter(2, (650.0, 7200.0), "band", fs=SR, output="sos"), noise, axis=0).astype(np.float32)
        slam *= (np.minimum(1.0, t / 0.0008) * np.exp(-t * 48.0))[:, None]

        # Heavy anvil-bass body punch (128 Hz -> 52 Hz pitch drop!)
        f_sub = 52.0 + 76.0 * np.exp(-t * 32.0)
        sub_p = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 10.5) * np.minimum(1.0, t / 0.0015)

        # Brittle fracture crackle ticks right after impact (more ticks on Hits #3 & #4!)
        crack = np.zeros((n, 2), dtype=np.float32)
        for j in range(2 + hit_num * 2):
            ct = 0.015 + 0.022 * j + float(self.rng.uniform(0.0, 0.018))
            ci = int(ct * SR)
            cn = int(0.026 * SR)
            if ci + cn < n:
                tt = np.arange(cn, dtype=np.float32) / SR
                fc = float(self.rng.uniform(3100.0, 5800.0))
                bt = np.sin(2.0 * math.pi * fc * tt) * np.exp(-tt * 155.0) * 0.35
                pl = float(self.rng.uniform(0.3, 0.9))
                crack[ci:ci + cn, 0] += bt * pl
                crack[ci:ci + cn, 1] += bt * (1.2 - pl)

        sig = metal * 0.56 + slam * 0.72 + sub_p[:, None] * 0.85 + crack * (0.35 + 0.12 * hit_num)
        sig *= np.minimum(1.0, t / 0.0006)[:, None]
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.95 * vel).astype(np.float32)

    def slowmo_breath_drop(self, dur_s: float = 0.55) -> np.ndarray:
        """Cinematic bass time-dilation whoosh entering 0.30x micro-slowmo on '1 HIT LEFT!'."""
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR
        u = t / dur_s
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        lo = sosfilt(butter(2, (75.0, 440.0), "band", fs=SR, output="sos"), noise, axis=0).astype(np.float32)
        f = 195.0 * ((68.0 / 195.0) ** u)
        tone = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * 0.55
        env = np.sin(math.pi * u) ** 1.3
        sig = (lo * 0.50 + tone[:, None] * 0.50) * env[:, None]
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.55).astype(np.float32)

    def fracture_crack_ping(self, intensity: float = 0.7) -> np.ndarray:
        """Delicate molten-gold hairline fracture ping inside the slow-mo & 130ms silence breath."""
        n = int(0.13 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f0 = float(self.rng.uniform(2950.0, 4650.0))
        sig = (
            0.65 * np.sin(2.0 * math.pi * f0 * t) * np.exp(-t * 58.0)
            + 0.35 * np.sin(2.0 * math.pi * (f0 * 1.49) * t) * np.exp(-t * 82.0)
        )
        tick = sosfilt(
            butter(2, (4200.0, 11200.0), "band", fs=SR, output="sos"),
            self.rng.standard_normal(n).astype(np.float32),
        ) * np.exp(-t * 420.0)
        out = (sig * 0.58 + tick * 0.65) * np.minimum(1.0, t / 0.0005)
        peak = float(np.max(np.abs(out))) + 1e-9
        return (out / peak * 0.72 * intensity).astype(np.float32)

    def boss_shatter_burst(self) -> np.ndarray:
        """Massive visceral titanium fortress detonation + brittle crystal-metal release!"""
        n = int(0.80 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        crack = sosfilt(butter(2, (1100.0, 11500.0), "band", fs=SR, output="sos"), noise, axis=0).astype(np.float32)
        crack *= (np.minimum(1.0, t / 0.0005) * np.exp(-t * 24.0))[:, None]
        # Deep anvil-burst sub transient (125 Hz -> 40 Hz)
        f_sub = 40.0 + 85.0 * np.exp(-t * 28.0)
        punch = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 9.5) * np.minimum(1.0, t / 0.0015)
        # Resonant forged-titanium fracture ring
        ring = (
            0.48 * np.sin(2.0 * math.pi * 587.33 * t) * np.exp(-t * 7.5)
            + 0.32 * np.sin(2.0 * math.pi * 1174.66 * t + 0.5) * np.exp(-t * 11.0)
        )
        sig = crack * 0.88 + punch[:, None] * 0.85 + ring[:, None] * 0.42
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.98).astype(np.float32)

    def titanium_shard_ring(self, freq_hz: float, dur_s: float = 1.45, vel: float = 0.75) -> np.ndarray:
        """Resonant chamfered titanium arc-shard singing & skittering across honed obsidian stone."""
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR
        ratios = (1.0, 1.503, 2.265, 3.18)
        decays = (4.0, 6.6, 10.2, 15.5)
        amps = (1.0, 0.48, 0.24, 0.12)
        sig = np.zeros(n, dtype=np.float32)
        for r, d, a in zip(ratios, decays, amps):
            f = freq_hz * r
            if f < 16500.0:
                sig += a * np.sin(2.0 * math.pi * f * t + self.rng.uniform(0.0, 2.0 * math.pi)) * np.exp(-t * d)
        tick0 = sosfilt(
            butter(2, (2800.0, 9600.0), "band", fs=SR, output="sos"),
            self.rng.standard_normal(n).astype(np.float32),
        ) * np.exp(-t * 260.0)
        sig = sig * 0.70 + tick0 * 0.38
        # Obsidian skitter micro-taps as shard slides across the stage
        for sk_t in (float(self.rng.uniform(0.18, 0.38)), float(self.rng.uniform(0.45, 0.82))):
            si = int(sk_t * SR)
            sn = int(0.022 * SR)
            if si + sn < n:
                tt = np.arange(sn, dtype=np.float32) / SR
                sig[si:si + sn] += np.sin(2.0 * math.pi * (freq_hz * 1.51) * tt) * np.exp(-tt * 125.0) * 0.26
        sig *= np.minimum(1.0, t / 0.0008)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.80 * vel).astype(np.float32)


def build_audio(sim_path: Path, out_wav: Path, out_mp3: Path | None = None) -> dict:
    d = np.load(str(sim_path))
    dur = float(d["dur"])
    t_nm = float(d["t_nearmiss"])
    t_split = float(d["t_split"])
    t_boss_enter = float(d["t_boss_enter"])
    boss_hit_t = d["boss_hit_t"]
    t_slowmo = float(d["t_slowmo_start"])
    t_breath = float(d["t_breath_start"])
    t_shatter = float(d["t_shatter"])
    shatter_frame = int(d["shatter_frame"])

    ev_t = d["ev_t"]
    ev_kind = d["ev_kind"]
    ev_orb = d["ev_orb"]
    ev_ring = d["ev_ring"]
    ev_x = d["ev_x"]
    ev_vn = d["ev_vn"]
    shard_pos = d["shard_pos"]

    print(f"[escape_2d/sound] Synthesizing broadcast studio audio ({dur:.2f}s, {len(ev_t)} events)...", flush=True)

    tail_s = 3.2
    total_stem_dur = dur + tail_s
    mixer = sa.StudioMixer(duration_s=dur, tail_s=tail_s, loop_wrap=False)
    foley = EscapeFoley(seed=8805)
    rng = np.random.default_rng(8805)

    marimba = sa.get_sample_bank("marimba")
    glock = sa.get_sample_bank("glock")
    handchimes = sa.get_sample_bank("handchimes")

    # D Lydian ascending palette across 3 full octaves (D4=62 .. A6=93):
    # D, E, F#, G#, A, B, C# -> magical shimmering watchmaker ascent!
    LYDIAN_BREAK = [
        62, 64, 66, 68, 69, 71, 73, 74, 76, 78,   # Rings 1..10 (D4 -> F#5!)
        76, 78, 80, 81, 83, 85, 86, 88, 90,       # Rings 11..19 (E5 -> F#6!)
    ]
    LYDIAN_BOUNCE_GOLD = [57, 62, 64, 66, 68, 69, 71, 73, 74, 76, 78, 81]
    LYDIAN_BOUNCE_CYAN = [69, 73, 74, 76, 78, 80, 81, 83, 85, 86, 88, 90]

    # FluidSynth dry stem note collectors
    piano_notes: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = [(0.0, 127)]
    harp_notes: list[tuple[float, float, int, int]] = []
    harp_pans: list[tuple[float, float]] = []
    celesta_notes: list[tuple[float, float, int, int]] = []
    celesta_pans: list[tuple[float, float]] = []
    timpani_notes: list[tuple[float, float, int, int]] = []
    strings_notes: list[tuple[float, float, int, int]] = []

    # Gentle warm harmonic bed under Act 1 & Act 2 (subtle low D-Lydian Steinway bass anchors)
    piano_notes.append((0.02, 4.5, 50, 56))   # D3 warm opening anchor
    piano_notes.append((0.04, 4.5, 57, 52))   # A3 open fifth

    gold_b_idx = 0
    cyan_b_idx = 0

    # -----------------------------------------------------------------------
    # 1. Process All Pre-Shatter Physics Events (Acts 1, 2 & Boss Hits #1..#4)
    # -----------------------------------------------------------------------
    for i in range(len(ev_t)):
        t = float(ev_t[i])
        kd = int(ev_kind[i])
        oi = int(ev_orb[i])
        rk = int(ev_ring[i])
        hx = float(ev_x[i])
        vn = float(ev_vn[i])

        if t >= t_breath - 0.015 and kd != EV_BOSS_SHATTER:
            continue

        # Stereo pan tracks orb X position cleanly (+ gentle L/R stereo split bias in Act 2!)
        base_pan = float(np.clip(hx * 0.68, -0.78, 0.78))
        if t >= t_split and kd in (EV_GOLD_BOUNCE, EV_RING_BREAK):
            pan = float(np.clip(base_pan + (-0.16 if oi == 0 else +0.16), -0.86, 0.86))
        else:
            pan = base_pan

        vel_n = float(np.clip(0.45 + 0.18 * vn, 0.45, 0.96))

        if kd == EV_GOLD_BOUNCE:
            # Subtle brushed-gold contact tap
            tap = foley.gold_ring_tap(max(0, min(18, rk)), vel=vel_n * 0.72, is_cyan=(oi == 1))
            mixer.add_event(tap, t, gain=0.19, pan=pan, reverb_send=0.14)

            if oi == 0:
                # Gold orb: VSCO2 Marimba + Concert Harp ascending D Lydian
                deg = min(len(LYDIAN_BOUNCE_GOLD) - 1, (rk // 2) + (gold_b_idx % 4))
                midi = LYDIAN_BOUNCE_GOLD[deg]
                gold_b_idx += 1
                m_sig = marimba.render_note(midi, duration_s=1.15)
                v_h = sa.humanize_velocity(0.46 + 0.28 * vel_n, rng=rng)
                mixer.add_event(m_sig, t, gain=0.45 * v_h, pan=pan, reverb_send=0.28, itd_ms=0.22)
                harp_pans.append((max(0.0, t - 0.003), pan))
                harp_notes.append((t, 0.85, midi + 12 if midi < 66 else midi, int(62 + 34 * vel_n)))
            else:
                # Glacier Cyan orb: Sparkling Celesta + VSCO2 Glockenspiel stereo counterpoint!
                deg = min(len(LYDIAN_BOUNCE_CYAN) - 1, ((rk - 9) // 2) + (cyan_b_idx % 4))
                midi = LYDIAN_BOUNCE_CYAN[max(0, deg)]
                cyan_b_idx += 1
                celesta_pans.append((max(0.0, t - 0.003), pan))
                celesta_notes.append((t, 0.78, midi, int(58 + 34 * vel_n)))
                g_sig = glock.render_note(midi, duration_s=0.95)
                mixer.add_event(g_sig, t, gain=0.14 * vel_n, pan=pan, reverb_send=0.36, itd_ms=0.25)

        elif kd == EV_RING_BREAK and 0 <= rk < 19:
            midi = LYDIAN_BREAK[rk]
            # 1) Champagne-gold shimmer shatter foley
            sh_sig = foley.gold_ring_break_shimmer(sa.midi_to_hz(midi), rk, vel=0.88)
            mixer.add_event(sh_sig, t, gain=0.34, pan=pan * 0.6, reverb_send=0.34)

            # 2) Ascending Lydian VSCO2 Marimba + Glockenspiel bell accent
            m_sig = marimba.render_note(midi, duration_s=1.65)
            mixer.add_event(m_sig, t, gain=0.48, pan=pan, reverb_send=0.34)
            g_sig = glock.render_note(min(96, midi + 12), duration_s=1.45)
            mixer.add_event(g_sig, t, gain=0.20 if oi == 0 else 0.27, pan=pan, reverb_send=0.45)

            # 3) FluidSynth Felt Steinway + Concert Harp / Celesta harmonic ring-break bloom
            v_p = int(76 + min(30, rk * 1.6))
            piano_notes.append((t, 1.55, midi, v_p))
            if rk % 3 == 0:
                # Warm bass foundation stepping upward subtly across the 19 rings
                bass_m = [50, 52, 54, 57, 59, 61, 62][min(6, rk // 3)]
                piano_notes.append((t, 2.1, bass_m, 68))
            harp_pans.append((max(0.0, t - 0.003), pan))
            harp_notes.append((t, 1.35, midi, min(110, v_p + 6)))
            if oi == 1:
                celesta_pans.append((max(0.0, t - 0.003), pan))
                celesta_notes.append((t + 0.012, 1.25, min(96, midi + 7), 86))

            # Clean pedal refresh every few breaks so Lydian sparkle never muddies
            if rk in (4, 9, 14, 18):
                piano_pedals.append((max(0.0, t - 0.04), 0))
                piano_pedals.append((t, 127))

        elif kd == EV_LIP_NEARMISS:
            # Heart-skipping Ring 7 gap-lip graze!
            is_hero_nm = abs(t - t_nm) < 0.08
            gr_sig = foley.lip_graze_scrape(vel=0.95 if is_hero_nm else 0.65)
            mixer.add_event(gr_sig, t, gain=0.44 if is_hero_nm else 0.22, pan=pan, reverb_send=0.26)
            if is_hero_nm:
                # Rising suspended Lydian G#5 -> A5 unresolved glint!
                celesta_pans.append((max(0.0, t - 0.003), pan))
                celesta_notes.append((t, 0.65, 80, 96))       # G#5 tension
                harp_notes.append((t + 0.04, 0.85, 81, 84))   # A5 glimmer

        elif kd == EV_TWIN_SPLIT:
            # ACT 2 SIGNATURE MOMENT: Wide Stereo Twin Split Bloom at Ring 10!
            bl_sig = foley.twin_split_bloom(dur_s=1.05)
            mixer.add_event(bl_sig, t, gain=0.66, pan=0.0, reverb_send=0.42)
            # Warm sub-octave lift welcoming the Cyan twin!
            sub_sp = foley.base.velvet_sub_bloom(freq_hz=sa.midi_to_hz(50), dur_s=1.35, vel=0.68)  # D3
            mixer.add_event(sub_sp, t, gain=0.45, pan=0.0, reverb_send=0.0, to_sub=True)
            # Sweeping stereo Steinway + Harp + Celesta + Handchimes Dmaj7(#11) twin chord!
            for j, (cm, cpan) in enumerate(((62, -0.55), (69, 0.55), (74, -0.40), (78, 0.40), (81, -0.25), (85, 0.65))):
                piano_notes.append((t + 0.015 * j, 2.2, cm, 84))
                if j >= 2:
                    ch_s = handchimes.render_note(cm, duration_s=1.9)
                    mixer.add_event(ch_s, t + 0.02 * j, gain=0.16, pan=cpan, reverb_send=0.48)
                celesta_pans.append((t + 0.018 * j, cpan))
                celesta_notes.append((t + 0.018 * j, 1.35, cm + 12 if cm < 76 else cm, 88))

        elif kd == EV_ORB_ORB:
            # Crisp tactile crystal-on-crystal clink when Gold & Cyan bounce off each other!
            cl_sig = foley.base.glass_clink(freq_hz=2637.0, vel=0.72 * vel_n)
            mixer.add_event(cl_sig, t, gain=0.22, pan=pan, reverb_send=0.30)

        elif kd == EV_BOSS_HIT:
            # ACT 3: Heavy Metallic Titanium Anvil + Orchestral Timpani + Bass Octave Impact (Hits #1..#4)!
            hit_num = max(1, min(4, rk))
            anv = foley.titanium_anvil_impact(hit_num=hit_num, vel=0.90 + 0.02 * hit_num)
            mixer.add_event(anv, t, gain=0.62 + 0.04 * hit_num, pan=pan * 0.55, reverb_send=0.34)

            # Deep chest sub-impact punch
            sub_hz = [73.42, 69.30, 65.41, 61.74][hit_num - 1]  # D2 -> C#2 -> C2 -> B1 darkening weight!
            sub_h = foley.base.velvet_sub_bloom(freq_hz=sub_hz, dur_s=0.85, vel=0.72 + 0.05 * hit_num)
            mixer.add_event(sub_h, t, gain=0.52, pan=0.0, reverb_send=0.0, to_sub=True)

            # FluidSynth Orchestral Timpani (GM 47) + Fortissimo Steinway Bass Octaves!
            timp_midi = [38, 40, 42, 45][hit_num - 1]  # D2 -> E2 -> F#2 -> A2 climbing dominant tension!
            timpani_notes.append((t, 1.20, timp_midi, int(102 + 6 * hit_num)))
            timpani_notes.append((t + 0.01, 1.15, timp_midi + 12, int(86 + 5 * hit_num)))

            piano_pedals.append((max(0.0, t - 0.03), 0))
            piano_pedals.append((t, 127))
            p_bass = [38, 40, 42, 45][hit_num - 1]
            piano_notes.append((t, 1.85, p_bass, int(100 + 6 * hit_num)))
            piano_notes.append((t + 0.006, 1.85, p_bass + 12, int(96 + 6 * hit_num)))
            # Dramatic tense upper chord tone stabbing on each crack
            p_top = [69, 71, 73, 76][hit_num - 1]  # A4 -> B4 -> C#5 -> E5!
            piano_notes.append((t + 0.012, 1.45, p_top, 92))
            harp_notes.append((t + 0.015, 1.10, p_top + 12, 86))

    # -----------------------------------------------------------------------
    # 2. Act 3 Boss Ring Tension Swell & 0.30x Micro-Slowmo Build ('1 HIT LEFT!')
    # -----------------------------------------------------------------------
    # Ominous low Strings pedal from Boss Entry -> Hit #4, surging into intense dominant suspension during 0.30x slow-mo!
    boss_span_14 = max(0.5, float(boss_hit_t[3]) - t_boss_enter)
    for m_str, v_str in ((50, 62), (57, 58), (62, 54)):  # D3, A3, D4 dark vault pedal
        strings_notes.append((t_boss_enter, boss_span_14 + 0.2, m_str, v_str))

    # Slow-mo entry downward cinematic breath right at t_slowmo
    mixer.add_event(foley.slowmo_breath_drop(dur_s=0.62), t_slowmo, gain=0.46, pan=0.0, reverb_send=0.25)

    # Swelling suspended dominant Strings (A3, E4, A4, C#5, G#5) climbing straight into the 130ms breath!
    slow_dur = max(0.4, t_breath - t_slowmo)
    for idx_s, (m_s, v_s) in enumerate(((45, 76), (52, 74), (57, 78), (61, 80), (68, 72), (73, 70))):
        t_st = t_slowmo + 0.08 * idx_s
        if t_st < t_breath - 0.15:
            strings_notes.append((t_st, max(0.2, t_breath - t_st), m_s, v_s))

    # Accelerating molten-gold hairline fracture stress pings across the 16 spiderweb seams during 0.30x slow-mo!
    n_pings = 12
    for j in range(n_pings):
        # Accelerating ease-in spacing toward t_breath!
        u = (j / max(1, n_pings - 1)) ** 0.72
        tp = t_slowmo + 0.35 + u * max(0.2, (t_breath - t_slowmo - 0.45))
        if tp < t_breath - 0.03:
            ping_pan = float(rng.uniform(-0.75, 0.75))
            mixer.add_event(
                foley.fracture_crack_ping(intensity=0.48 + 0.45 * u),
                tp,
                gain=0.16 + 0.14 * u,
                pan=ping_pan,
                reverb_send=0.28,
            )

    # Render pre-shatter dry FluidSynth stems and mix them into the buses BEFORE the 130ms silence duck!
    stem_piano = sa.render_fluidsynth_stem(
        piano_notes, total_dur_s=total_stem_dur, program=0,
        pedal_events=piano_pedals, gain=0.68, felt_warmth=True,
    )
    stem_harp = sa.render_fluidsynth_stem(
        harp_notes, total_dur_s=total_stem_dur, program=46,
        pan_events=harp_pans, gain=0.64,
    )
    stem_celesta = sa.render_fluidsynth_stem(
        celesta_notes, total_dur_s=total_stem_dur, program=8,
        pan_events=celesta_pans, gain=0.66,
    )
    stem_timpani = sa.render_fluidsynth_stem(
        timpani_notes, total_dur_s=total_stem_dur, program=47, gain=0.80,
    )
    stem_strings = sa.render_fluidsynth_stem(
        strings_notes, total_dur_s=total_stem_dur, program=48, gain=0.52,
    )

    mixer.add_stem(stem_piano, gain=0.72, reverb_send=0.38)
    mixer.add_stem(stem_harp, gain=0.66, reverb_send=0.42)
    mixer.add_stem(stem_celesta, gain=0.64, reverb_send=0.44)
    mixer.add_stem(stem_timpani, gain=0.64, reverb_send=0.26)
    mixer.add_stem(stem_strings, gain=0.54, reverb_send=0.48)

    # -----------------------------------------------------------------------
    # 3. 130ms Micro-Breath Silence Pocket (t_breath -> t_shatter)
    # -----------------------------------------------------------------------
    i_b0 = int(round(t_breath * SR))
    i_b1 = int(round(t_shatter * SR))
    duck_fade_in = int(round(0.020 * SR))
    duck_floor = 0.032  # -30 dB eerie hush right before twin impact!
    env_duck = np.ones(mixer.n_buf, dtype=np.float64)
    if i_b1 > i_b0 + duck_fade_in:
        t_fi = np.linspace(0.0, 0.5 * math.pi, duck_fade_in)
        env_duck[i_b0 : i_b0 + duck_fade_in] = duck_floor + (1.0 - duck_floor) * (np.cos(t_fi) ** 2)
        env_duck[i_b0 + duck_fade_in : i_b1] = duck_floor
        # Cleanly silence pre-shatter tension right after shatter so Dmaj9 rings out 100% pure!
        tail_cut = int(round(0.040 * SR))
        cut_end = min(mixer.n_buf, i_b1 + tail_cut)
        env_duck[i_b1:cut_end] = np.linspace(duck_floor, 0.0, cut_end - i_b1)
        env_duck[cut_end:] = 0.0

    mixer.dry *= env_duck[:, None]
    mixer.wet_send *= env_duck[:, None]
    mixer.sub *= env_duck[:, None]

    # Single delicate golden fracture-snap ping floating inside the 130ms silence breath!
    mixer.add_event(
        foley.fracture_crack_ping(intensity=0.60),
        t_breath + 0.058,
        gain=0.14,
        pan=0.0,
        reverb_send=0.08,
    )

    # -----------------------------------------------------------------------
    # 4. BOSS SHATTER CLIMAX (t_shatter -> 35.0s): 16 Shards + Massive Dmaj9!
    # -----------------------------------------------------------------------
    # A) Thunderous titanium fortress shatter burst
    mixer.add_event(foley.boss_shatter_burst(), t_shatter, gain=0.78, pan=0.0, reverb_send=0.34)

    # B) Warm mono Velvet Sub Bloom (D2 = 73.42 Hz — massive chest-thumping payoff!)
    sub_fin = foley.base.velvet_sub_bloom(freq_hz=73.42, dur_s=2.75, vel=0.95)
    mixer.add_event(sub_fin, t_shatter, gain=0.80, pan=0.0, reverb_send=0.0, to_sub=True)

    # C) 16 Resonant Titanium Arc-Shard Rings synced to exact shard X positions & luminous Dmaj9 partials!
    SHARD_MIDI = [69, 73, 74, 76, 78, 81, 83, 85, 86, 88, 90, 93, 74, 78, 81, 88]
    ref_f = min(len(shard_pos) - 1, shatter_frame + 14)
    for k in range(16):
        dt_st = 0.004 * k + float(rng.uniform(0.0, 0.028))
        sx = float(shard_pos[ref_f, k, 0])
        s_pan = float(np.clip(sx * 0.72, -0.90, 0.90))
        f_sh = sa.midi_to_hz(SHARD_MIDI[k]) * float(rng.uniform(0.996, 1.004))
        sh_sig = foley.titanium_shard_ring(freq_hz=f_sh, dur_s=1.60, vel=0.82)
        mixer.add_event(sh_sig, t_shatter + dt_st, gain=0.24, pan=s_pan, reverb_send=0.44, itd_ms=0.32)
        if k % 3 == 0:
            cl_t = t_shatter + 0.02 + 0.05 * (k // 3) + float(rng.uniform(0.0, 0.025))
            mixer.add_event(
                foley.base.glass_clink(freq_hz=min(7500.0, f_sh * 2.0), vel=0.65),
                cl_t, gain=0.16, pan=s_pan, reverb_send=0.38,
            )

    # D) Massive Radiant Resolving Dmaj9 Chord (Steinway Grand + Concert Harp + Celesta + Strings + Handchimes!)
    res_piano = [
        (t_shatter + 0.000, 2.85, 38, 108),  # D2 thunderous root
        (t_shatter + 0.004, 2.85, 45, 96),   # A2
        (t_shatter + 0.008, 2.82, 50, 100),  # D3
        (t_shatter + 0.014, 2.80, 57, 92),   # A3
        (t_shatter + 0.020, 2.75, 62, 94),   # D4
        (t_shatter + 0.028, 2.70, 66, 96),   # F#4
        (t_shatter + 0.036, 2.65, 69, 90),   # A4
        (t_shatter + 0.044, 2.60, 73, 88),   # C#5 (maj7!)
        (t_shatter + 0.054, 2.55, 76, 92),   # E5  (maj9!)
        (t_shatter + 0.066, 2.50, 78, 90),   # F#5
    ]
    res_harp = [
        (t_shatter + 0.012 + 0.020 * j, 2.45, m, 96 - 2 * j)
        for j, m in enumerate((62, 66, 69, 73, 74, 76, 78, 81, 85, 88))
    ]
    res_celesta = [
        (t_shatter + 0.030 + 0.024 * j, 2.20, m, 88)
        for j, m in enumerate((74, 78, 81, 85, 88, 90))
    ]
    res_strings = [
        (t_shatter + 0.010, 2.75, m, v)
        for m, v in ((50, 82), (57, 78), (66, 80), (73, 74), (76, 76), (78, 74))
    ]
    res_timp = [(t_shatter, 1.60, 38, 122), (t_shatter + 0.01, 1.50, 50, 108)]

    mixer.add_stem(
        sa.render_fluidsynth_stem(res_piano, total_stem_dur, program=0, pedal_events=[(t_shatter, 127)], gain=0.76, felt_warmth=True),
        gain=0.64, reverb_send=0.44,
    )
    mixer.add_stem(
        sa.render_fluidsynth_stem(res_harp, total_stem_dur, program=46, gain=0.70),
        gain=0.50, reverb_send=0.50,
    )
    mixer.add_stem(
        sa.render_fluidsynth_stem(res_celesta, total_stem_dur, program=8, gain=0.64),
        gain=0.38, reverb_send=0.54,
    )
    mixer.add_stem(
        sa.render_fluidsynth_stem(res_strings, total_stem_dur, program=48, gain=0.56),
        gain=0.50, reverb_send=0.52,
    )
    mixer.add_stem(
        sa.render_fluidsynth_stem(res_timp, total_stem_dur, program=47, gain=0.80),
        gain=0.48, reverb_send=0.28,
    )

    # Shimmering VCSL Handchimes Dmaj9 crown halo (D5, F#5, A5, C#6, E6)
    for j, (cm, cpan) in enumerate(((74, -0.55), (78, 0.55), (81, -0.32), (85, 0.32), (88, 0.0))):
        ch_sig = handchimes.render_note(cm, duration_s=2.55)
        mixer.add_event(ch_sig, t_shatter + 0.02 + 0.022 * j, gain=0.20, pan=cpan, reverb_send=0.54)

    # -----------------------------------------------------------------------
    # 5. Broadcast Mastering (-14.0 LUFS / -1.0 dBTP Linear) + 320k MP3 Preview
    # -----------------------------------------------------------------------
    qa = mixer.master_and_export(
        out_wav=out_wav,
        reverb_preset="midnight_hall",
        rt60_s=2.30,
        predelay_ms=24.0,
        wet_gain=0.38,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=9.5,
        phone_bass_warmth=0.22,
        presence_db=1.5,
        end_fade_s=0.24,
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
        print(f"[escape_2d/sound] Wrote 320k MP3 preview -> {out_mp3}", flush=True)
    return qa


if __name__ == "__main__":
    sim_p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/escape_2d/sim.npz")
    wav_p = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/escape_2d/escape_2d.wav")
    mp3_p = Path(sys.argv[3]) if len(sys.argv) > 3 else wav_p.with_name(wav_p.stem + "_preview.mp3")
    build_audio(sim_p, wav_p, mp3_p)
