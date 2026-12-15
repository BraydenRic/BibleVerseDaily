"""Dual-Voice Counterpoint Broadcast/ASMR Studio Audio Engine for `twins_2d`
("Red grows to break it — Blue shrinks to escape", 35.0s, `travertine_studio`).

    /home/lm1/rifeenv/bin/python sound.py [sim.npz] [out.wav] [out_preview.mp3]

Defaults:
    sim.npz         -> /home/lm1/88lab/twins_2d/sim.npz
    out.wav         -> /home/lm1/88lab/twins_2d/twins_2d.wav
    out_preview.mp3 -> /home/lm1/88lab/twins_2d/twins_2d_preview.mp3

Musical & Foley Architecture (frame-exact to `sim.npz` video timestamps):
  1. Opening Twin Signature (0.00–2.00s): Warm left-panned Felt Steinway/Marimba note (RED) paired
     with crystalline right-panned Celesta/Harp note (BLUE) on a sunlit D-major interval, followed
     by a crisp twin marble release double-tick right at launch (2.00s).
  2. Dual-Voice Opposite-Rule Counterpoint (2.00–32.33s):
     - RED voice (GROWS -> gets DEEPER & HEAVIER): Warm Felt Steinway Model D (GM 0) + VSCO2
       stereo Marimba descending smoothly from D4/A3 down into massive contrabass D2/B1 weight,
       paired with progressively deeper hollow terracotta ceramic thuds.
     - BLUE voice (SHRINKS -> gets HIGHER & TINIER): Crystalline Celesta (GM 8) + Concert Harp
       (GM 46) + VSCO2 stereo Glockenspiel ascending smoothly from F#4/A4 up into delicate
       music-box D6/F#6/A6/D7 sparkles, paired with bright tiny porcelain pings.
     - Marble-on-Marble Clacks: Crisp dual-ceramic billiard clack with dynamic weight ratio.
     - Near-Miss Jaw Pings (21.34s & 25.53s): Tense inharmonic dark-titanium metallic edge pings!
  3. Slow-Mo Entry (31.61s) + 120ms Micro-Breath Silence Pocket (32.330s -> 32.450s):
     Smooth downward time-dilation breath followed by clean -30 dB bus hush holding ONE fragile
     titanium hairline fracture tink right as Blue sits halfway out the 16° gap!
  4. Hydraulic Shatter Climax & Radiant Dmaj9 Resolution (32.450s -> 35.00s):
     Visceral hydraulic burst + Velvet Sub Bloom (D2 = 73.42 Hz) + 12 stereo-panned singing
     titanium shard rings + warm Felt Steinway D, Concert Harp & VCSL Handchimes Dmaj9 chord!
  5. Broadcast Mastering: Wooden-Chapel convolution hall reverb, mobile-first EQ & missing-
     fundamental bass exciter, 2-pass linear FFmpeg loudnorm (-14.0 LUFS / -1.0 dBTP).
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

# Event kinds (matching sim.py)
EV_RED_WALL = 0
EV_BLUE_WALL = 1
EV_BALL_BALL = 2
EV_BLUE_JAW = 3
EV_NEAR_MISS = 4
EV_CAN_FIT = 5
EV_SHATTER = 6
EV_BLUE_ESCAPE = 7
EV_RED_JAW = 8


# ---------------------------------------------------------------------------
# 1. Custom Tactile Dual-Ceramic & Dark-Titanium ASMR Foley
# ---------------------------------------------------------------------------

class TwinsFoley:
    """Physically modeled ceramic-on-titanium, dual-ceramic clack, and hydraulic shatter foley."""

    def __init__(self, seed: int = 8807):
        self.rng = np.random.default_rng(seed)
        self.base = sa.FoleySynth(seed=seed + 31)

    def red_ceramic_thud(self, fill_frac: float, vel: float = 0.75, stress: float = 0.0) -> np.ndarray:
        """Warm terracotta marble striking titanium wall — drops deeper & heavier as Red grows!"""
        n = int(0.125 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        u = float(np.clip(fill_frac, 0.20, 1.0))

        # Hollow kiln-ceramic body resonance lowers dramatically from 1,750 Hz -> 480 Hz!
        f_cer = 1750.0 * ((0.22 / max(0.22, u)) ** 0.85)
        f_cer = float(np.clip(f_cer, 460.0, 1950.0))
        cer = (
            0.72 * np.sin(2.0 * math.pi * f_cer * t) * np.exp(-t * (88.0 - 30.0 * u))
            + 0.34 * np.sin(2.0 * math.pi * (f_cer * 1.54) * t + 0.4) * np.exp(-t * 130.0)
        )

        # Heavy low-end mass thump grows progressively richer & deeper (155 Hz -> 68 Hz!)
        f_lo = 155.0 - 85.0 * (u ** 0.85)
        f_sweep = f_lo * (1.0 + 0.35 * np.exp(-t * 48.0))
        thump = np.sin(2.0 * math.pi * np.cumsum(f_sweep) / SR) * np.exp(-t * (38.0 - 16.0 * u)) * (0.38 + 0.82 * u)

        # Subtle titanium wall ring (tightens under stress!)
        f_ti = 2050.0 * (1.0 + 0.25 * stress)
        ti = 0.24 * np.sin(2.0 * math.pi * f_ti * t) * np.exp(-t * 54.0)

        # Crisp 2.5ms dry impact click
        noise = self.rng.standard_normal(n).astype(np.float32)
        tick = sosfilt(butter(2, (1200.0, 5600.0), "band", fs=SR, output="sos"), noise).astype(np.float32)
        tick *= np.exp(-t * 340.0)

        atk = np.minimum(1.0, t / 0.0008)
        sig = (cer * 0.52 + thump * 0.68 + ti + tick * 0.45) * atk
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.88 * vel).astype(np.float32)

    def blue_porcelain_ping(self, gap_ratio: float, vel: float = 0.70, is_jaw: bool = False) -> np.ndarray:
        """Glossy cobalt bead striking titanium wall — climbs brighter & tinier as Blue shrinks!"""
        n = int((0.16 if is_jaw else 0.095) * SR)
        t = np.arange(n, dtype=np.float32) / SR
        # gap_ratio shrinks from 1.63 -> 0.46 -> map smallness s in [0, 1]
        s = float(np.clip((1.65 - gap_ratio) / 1.25, 0.0, 1.0))

        # Porcelain bead pitch rises cleanly from 1,950 Hz -> 3,850 Hz as it shrinks tiny (silky, zero harshness!)
        f_por = 1950.0 + 1900.0 * (s ** 1.10)
        por = (
            0.70 * np.sin(2.0 * math.pi * f_por * t) * np.exp(-t * (72.0 + 35.0 * s))
            + 0.35 * np.sin(2.0 * math.pi * min(14500.0, f_por * 1.61) * t + 0.7) * np.exp(-t * 115.0)
        )

        # Metallic dark-titanium jaw edge overtone (extra tense & crystalline on jaw grazes!)
        if is_jaw:
            f_jaw = 2920.0 + 680.0 * s
            jaw = (
                0.75 * np.sin(2.0 * math.pi * f_jaw * t) * np.exp(-t * 28.0)
                + 0.45 * np.sin(2.0 * math.pi * (f_jaw * 1.645) * t + 1.2) * np.exp(-t * 38.0)
                + 0.25 * np.sin(2.0 * math.pi * (f_jaw * 2.38) * t + 2.1) * np.exp(-t * 58.0)
            )
        else:
            jaw = 0.22 * np.sin(2.0 * math.pi * 2420.0 * t) * np.exp(-t * 62.0)

        noise = self.rng.standard_normal(n).astype(np.float32)
        tick = sosfilt(butter(2, (2600.0, 9600.0), "band", fs=SR, output="sos"), noise).astype(np.float32)
        tick *= np.exp(-t * 420.0)

        atk = np.minimum(1.0, t / 0.0005)
        sig = (por * 0.58 + jaw * (0.72 if is_jaw else 0.26) + tick * 0.50) * atk
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.82 * vel).astype(np.float32)

    def marble_clack(self, fill_frac: float, gap_ratio: float, vel: float = 0.78) -> np.ndarray:
        """Tactile glossy ceramic-on-ceramic billiard clack (pair of contrasting resonant modes!)."""
        n = int(0.085 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        u = float(np.clip(fill_frac, 0.20, 1.0))
        s = float(np.clip((1.65 - gap_ratio) / 1.25, 0.0, 1.0))

        # Dual ceramic shell modes: Red's deeper dome + Blue's higher click!
        f_r = float(np.clip(1850.0 * ((0.22 / max(0.22, u)) ** 0.75), 520.0, 2000.0))
        f_b = 2250.0 + 2800.0 * (s ** 1.1)
        shell = (
            0.60 * np.sin(2.0 * math.pi * f_r * t) * np.exp(-t * 96.0)
            + 0.55 * np.sin(2.0 * math.pi * f_b * t + 0.5) * np.exp(-t * 115.0)
            + 0.28 * np.sin(2.0 * math.pi * min(13500.0, f_b * 1.48) * t + 1.3) * np.exp(-t * 165.0)
        )
        # Signature razor-crisp glazed ceramic-marble contact snap (1.8ms!)
        noise = self.rng.standard_normal(n).astype(np.float32)
        snap = sosfilt(butter(2, (2200.0, 8800.0), "band", fs=SR, output="sos"), noise).astype(np.float32)
        snap *= np.exp(-t * 480.0)
        body = np.sin(2.0 * math.pi * (140.0 - 55.0 * u) * t) * np.exp(-t * 55.0) * (0.28 + 0.45 * u)

        sig = (shell * 0.58 + snap * 0.78 + body * 0.36) * np.minimum(1.0, t / 0.0004)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.86 * vel).astype(np.float32)

    def nearmiss_jaw_sting(self, vel: float = 0.92) -> np.ndarray:
        """Heart-stopping metallic titanium jaw-lip ping + crystalline graze on 'SO CLOSE!'."""
        n = int(0.38 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        # Sharp resonant dark-titanium edge modes (tense minor-second metallic halo!)
        f0 = 3120.0
        ring = (
            0.80 * np.sin(2.0 * math.pi * f0 * t) * np.exp(-t * 14.0)
            + 0.52 * np.sin(2.0 * math.pi * (f0 * 1.498) * t + 0.4) * np.exp(-t * 19.0)
            + 0.32 * np.sin(2.0 * math.pi * (f0 * 2.135) * t + 1.1) * np.exp(-t * 28.0)
            + 0.20 * np.sin(2.0 * math.pi * 1180.0 * t + 0.8) * np.exp(-t * 22.0)
        )
        noise = self.rng.standard_normal(n).astype(np.float32)
        scrape = sosfilt(butter(2, (3400.0, 10800.0), "band", fs=SR, output="sos"), noise).astype(np.float32)
        scrape *= np.exp(-t * 165.0)
        sig = (ring * 0.72 + scrape * 0.58) * np.minimum(1.0, t / 0.0006)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.92 * vel).astype(np.float32)

    def fracture_crack_ping(self, intensity: float = 0.7) -> np.ndarray:
        """Brittle hairline titanium stress fracture ping."""
        n = int(0.14 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f0 = float(self.rng.uniform(2950.0, 4750.0))
        sig = (
            0.65 * np.sin(2.0 * math.pi * f0 * t) * np.exp(-t * 58.0)
            + 0.35 * np.sin(2.0 * math.pi * (f0 * 1.47) * t) * np.exp(-t * 82.0)
        )
        tick = sosfilt(butter(2, (4200.0, 11500.0), "band", fs=SR, output="sos"),
                       self.rng.standard_normal(n).astype(np.float32)) * np.exp(-t * 420.0)
        out = (sig * 0.55 + tick * 0.70) * np.minimum(1.0, t / 0.0005)
        peak = float(np.max(np.abs(out))) + 1e-9
        return (out / peak * 0.75 * intensity).astype(np.float32)

    def slowmo_entry_whoosh(self, dur_s: float = 0.45) -> np.ndarray:
        """Velvet cinematic downward time-dilation breath entering 0.28x photo-finish slowmo."""
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR
        u = t / dur_s
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        lo = sosfilt(butter(2, (85.0, 480.0), "band", fs=SR, output="sos"), noise, axis=0)
        f = 210.0 * ((76.0 / 210.0) ** u)
        tone = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * 0.45
        env = np.sin(math.pi * u) ** 1.4
        sig = (lo * 0.55 + tone[:, None] * 0.45) * env[:, None]
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.48).astype(np.float32)

    def hydraulic_shatter_burst(self) -> np.ndarray:
        """Massive visceral hydraulic ring-fracture snap + sub-punch release!"""
        n = int(0.68 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        crack = sosfilt(butter(2, (1300.0, 11200.0), "band", fs=SR, output="sos"), noise, axis=0)
        crack *= (np.minimum(1.0, t / 0.0006) * np.exp(-t * 30.0))[:, None]
        f_sub = 42.0 + 82.0 * np.exp(-t * 32.0)
        punch = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 10.5) * np.minimum(1.0, t / 0.002)
        sig = crack * 0.88 + punch[:, None] * 0.82
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.98).astype(np.float32)

    def titanium_shard_ring(self, freq_hz: float, dur_s: float = 1.45, vel: float = 0.75) -> np.ndarray:
        """Resonant chamfered titanium arc-segment singing & skittering across travertine stone."""
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR
        ratios = (1.0, 1.504, 2.268, 3.19)
        decays = (4.0, 6.5, 10.2, 15.5)
        amps = (1.0, 0.48, 0.24, 0.12)
        sig = np.zeros(n, dtype=np.float32)
        for r, d, a in zip(ratios, decays, amps):
            f = freq_hz * r
            if f < 16500.0:
                sig += a * np.sin(2.0 * math.pi * f * t + self.rng.uniform(0, 2 * math.pi)) * np.exp(-t * d)
        tick0 = sosfilt(butter(2, (2800.0, 9500.0), "band", fs=SR, output="sos"),
                        self.rng.standard_normal(n).astype(np.float32)) * np.exp(-t * 260.0)
        sig = sig * 0.70 + tick0 * 0.40
        for sk_t in (float(self.rng.uniform(0.16, 0.36)), float(self.rng.uniform(0.42, 0.72))):
            si = int(sk_t * SR)
            sn = int(0.022 * SR)
            if si + sn < n:
                tt = np.arange(sn, dtype=np.float32) / SR
                sk = np.sin(2.0 * math.pi * (freq_hz * 1.52) * tt) * np.exp(-tt * 130.0) * 0.28
                sig[si:si + sn] += sk
        sig *= np.minimum(1.0, t / 0.0008)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.80 * vel).astype(np.float32)


# ---------------------------------------------------------------------------
# 2. Musical Pitch Mapper (Dual-Voice D-Major / B-Minor Counterpoint)
# ---------------------------------------------------------------------------

# D Major / B Natural Minor scale pitch classes: D=2, E=4, F#=6, G=7, A=9, B=11, C#=1
D_MAJ_PC = [2, 4, 6, 7, 9, 11, 1]


def _scale_ladder(lo_midi: int, hi_midi: int, allowed_pcs: list[int]) -> list[int]:
    return [m for m in range(lo_midi, hi_midi + 1) if (m % 12) in allowed_pcs]


# Rich harmonic pools per dramatic phase (always consonant between Red bass & Blue treble!)
# Phase 0 (2.0..19.3s): Radiant Dmaj9 / Gmaj7 sunlit pentatonic (D, E, F#, A, B)
# Phase 1 (19.3..27.5s): Urgent Em9 / Bm7 chase (B, D, E, F#, A)
# Phase 2 (27.5..32.33s): High-stakes B-minor / A7sus4 tension (B, C#, D, E, F#, A)
RED_LADDERS = [
    _scale_ladder(38, 62, [2, 4, 6, 9, 11]),      # D2..D4 sunlit
    _scale_ladder(35, 57, [2, 4, 6, 9, 11]),      # B1..A3 chase
    _scale_ladder(35, 50, [2, 4, 6, 9, 11, 1]),   # B1..D3 colossal weight!
]
BLUE_LADDERS = [
    _scale_ladder(66, 86, [2, 4, 6, 9, 11]),      # F#4..D6 bright
    _scale_ladder(71, 90, [2, 4, 6, 9, 11]),      # B4..F#6 sparkling
    _scale_ladder(76, 93, [2, 4, 6, 9, 11, 1]),   # E5..A6 silky crystalline chimes!
]


def pick_red_midi(fill_frac: float, step_idx: int, phase: int) -> int:
    """Descending bass register as Red grows from 24% -> 100% (with musical melodic motion)."""
    lad = RED_LADDERS[phase]
    u = float(np.clip((fill_frac - 0.22) / 0.78, 0.0, 1.0))
    # Anchor slides from TOP of ladder (idx ~ len-1) down to BOTTOM (idx ~ 0) as Red grows massive!
    anchor = (1.0 - u) * (len(lad) - 1)
    # 4-note gentle baritone arpeggio contour around anchor so consecutive hits sound musical!
    motif = (0, -2, -1, +1)[step_idx % 4]
    idx = int(np.clip(round(anchor) + motif, 0, len(lad) - 1))
    return lad[idx]


def pick_blue_midi(gap_ratio: float, step_idx: int, phase: int) -> int:
    """Ascending treble register as Blue shrinks from 163% -> 46% of gap (with sparkling arpeggio)."""
    lad = BLUE_LADDERS[phase]
    s = float(np.clip((1.65 - gap_ratio) / 1.22, 0.0, 1.0))
    # Anchor climbs from BOTTOM of ladder (idx ~ 0) up to TOP (idx ~ len-1) as Blue shrinks tiny!
    anchor = s * (len(lad) - 1)
    motif = (0, +2, +1, +3, +1, -1)[step_idx % 6]
    idx = int(np.clip(round(anchor) + motif, 0, len(lad) - 1))
    return lad[idx]


# ---------------------------------------------------------------------------
# 3. Main Audio Builder
# ---------------------------------------------------------------------------

def build_audio(sim_path: Path, out_wav: Path, out_mp3: Path | None = None) -> dict[str, float]:
    d = np.load(str(sim_path))
    dur = float(d["dur"])
    fps = int(d["fps"])
    winner = int(d["winner"])
    t_intro_end = float(d["t_intro_end"])
    t_can_fit = float(d["t_can_fit"])
    t_nm1 = float(d["t_nm1"])
    t_nm2 = float(d["t_nm2"])
    t_slowmo = float(d["t_slowmo_start"])
    t_breath = float(d["t_breath_start"])
    t_shatter = float(d["t_shatter"])
    shatter_frame = int(d["shatter_frame"])

    ev_t = d["ev_t"]
    ev_kind = d["ev_kind"]
    ev_x = d["ev_x"]
    ev_spd = d["ev_spd"]
    ev_red_fill = d["ev_red_fill"]
    ev_blue_gap = d["ev_blue_gap"]
    ring_stress = d["ring_stress"]
    shard_pos = d["shard_pos"]

    rng = np.random.default_rng(20260711)
    foley = TwinsFoley(seed=8807)
    marimba = sa.get_sample_bank("marimba")
    glock = sa.get_sample_bank("glock")
    handchimes = sa.get_sample_bank("handchimes")

    mixer = sa.StudioMixer(duration_s=dur, tail_s=4.5, loop_wrap=False)
    total_stem_dur = dur + 2.5

    # FluidSynth note lists: (start_s, dur_s, midi, vel)
    red_piano_notes: list[tuple[float, float, int, int]] = []
    red_piano_pedals: list[tuple[float, int]] = [(0.0, 96)]
    blue_celesta_notes: list[tuple[float, float, int, int]] = []
    blue_celesta_pans: list[tuple[float, float]] = []
    blue_harp_notes: list[tuple[float, float, int, int]] = []
    blue_harp_pans: list[tuple[float, float]] = []
    strings_notes: list[tuple[float, float, int, int]] = []

    # -----------------------------------------------------------------------
    # A) Opening Twin Lock-In Hold (0.00 -> 2.00s): Dual-Voice Sonic Signature!
    # -----------------------------------------------------------------------
    # Warm Red D4 (left) + Crystalline Blue A4 (right) welcoming chord
    red_piano_notes.append((0.14, 1.75, 50, 74))  # D3
    red_piano_notes.append((0.18, 1.70, 62, 70))  # D4
    blue_harp_notes.append((0.36, 1.55, 69, 76))  # A4
    blue_harp_pans.append((0.36, 0.35))
    blue_celesta_notes.append((0.40, 1.45, 78, 72))  # F#5
    blue_celesta_pans.append((0.40, 0.40))
    # Subtle tactile double-release tick right at t = 2.00s launch!
    mixer.add_event(foley.red_ceramic_thud(0.24, vel=0.55), t_intro_end, gain=0.22, pan=-0.28, reverb_send=0.18)
    mixer.add_event(foley.blue_porcelain_ping(1.62, vel=0.55), t_intro_end + 0.015, gain=0.20, pan=+0.28, reverb_send=0.22)

    # -----------------------------------------------------------------------
    # B) Walk All Physics Events (2.00s -> t_breath): Dual-Voice Counterpoint!
    # -----------------------------------------------------------------------
    red_step = 0
    blue_step = 0
    last_red_note_t = -1.0
    last_blue_note_t = -1.0
    last_bb_foley_t = -1.0

    for i in range(len(ev_t)):
        tv = float(ev_t[i])
        if tv >= t_breath - 0.005:
            continue
        k = int(ev_kind[i])
        ex = float(ev_x[i])
        spd = float(ev_spd[i])
        rf = float(ev_red_fill[i])
        bg = float(ev_blue_gap[i])
        pan = float(np.clip(ex * 0.56, -0.78, 0.78))
        fr_i = max(0, min(len(ring_stress) - 1, int(round(tv * fps))))
        stress_now = float(ring_stress[fr_i])

        phase = 0 if tv < t_can_fit else (1 if tv < 27.5 else 2)
        vel_norm = float(np.clip(0.45 + 0.55 * (spd / 3.8), 0.38, 1.0))
        vel_hum = sa.humanize_velocity(vel_norm, jitter=0.04, rng=rng)

        if k in (EV_RED_WALL, EV_RED_JAW):
            # 1) Tactile deep terracotta ceramic thud
            thud = foley.red_ceramic_thud(rf, vel=vel_hum, stress=stress_now)
            mixer.add_event(thud, tv, gain=0.42 + 0.16 * rf, pan=pan, reverb_send=0.20, itd_ms=0.25)

            # 2) Warm descending Felt Steinway D + VSCO2 Marimba bass voice!
            min_gap = 0.105 if tv > 28.5 else 0.135
            if tv - last_red_note_t >= min_gap:
                last_red_note_t = tv
                m_red = pick_red_midi(rf, red_step, phase)
                red_step += 1
                midi_vel = int(np.clip(round(72 + 36 * vel_hum + 14 * rf), 48, 120))
                note_dur = 0.80 if tv < 28.0 else 0.48
                red_piano_notes.append((tv, note_dur, m_red, midi_vel))
                # Sub-octave reinforcement once giant Red crosses 70% fill!
                if rf >= 0.70 and m_red - 12 >= 28:
                    red_piano_notes.append((tv + 0.004, note_dur * 0.9, m_red - 12, max(46, midi_vel - 14)))
                # Subtle warm sub-weight thump as Red grows massive (>= 75% fill)
                if rf >= 0.75:
                    f_sub_r = sa.midi_to_hz(max(35, m_red))
                    if f_sub_r > 130.0:
                        f_sub_r *= 0.5
                    sub_hit = foley.base.velvet_sub_bloom(freq_hz=f_sub_r, dur_s=0.24, vel=0.55 * rf)
                    mixer.add_event(sub_hit, tv, gain=0.26 * rf, pan=0.0, reverb_send=0.0, to_sub=True)
                # Tactile VSCO2 wooden Marimba double for woody punch on iPhone speakers!
                m_mar = int(np.clip(m_red, 48, 74))
                msig = marimba.render_note(m_mar, duration_s=0.65)
                mixer.add_event(msig, tv, gain=0.30 * vel_hum, pan=pan * 0.85, reverb_send=0.28)
                # Refresh damper pedal periodically to stay lush without mud!
                if red_step % 5 == 0:
                    red_piano_pedals.append((max(0.0, tv - 0.015), 0))
                    red_piano_pedals.append((tv + 0.005, 102 if rf < 0.85 else 72))

            # Subtle hairline titanium stress crack ticks above 88% fill!
            if stress_now > 0.25 and rng.random() < (0.30 + 0.35 * stress_now):
                mixer.add_event(
                    foley.fracture_crack_ping(intensity=0.40 + 0.45 * stress_now),
                    tv + 0.008,
                    gain=0.14 * stress_now,
                    pan=pan,
                    reverb_send=0.20,
                )

        elif k in (EV_BLUE_WALL, EV_BLUE_JAW):
            is_jaw = (k == EV_BLUE_JAW)
            ping = foley.blue_porcelain_ping(bg, vel=vel_hum, is_jaw=is_jaw)
            mixer.add_event(ping, tv, gain=0.28 if is_jaw else 0.21, pan=pan, reverb_send=0.24, itd_ms=0.25)

            # Crystalline ascending Celesta + Concert Harp + Glockenspiel treble voice!
            min_gap = 0.125 if tv > 28.5 else 0.140
            if tv - last_blue_note_t >= min_gap or is_jaw:
                last_blue_note_t = tv
                m_blue = pick_blue_midi(bg, blue_step, phase)
                blue_step += 1
                midi_vel = int(np.clip(round(64 + 32 * vel_hum), 44, 108))
                blue_celesta_pans.append((tv, pan))
                blue_celesta_notes.append((tv, 0.55, m_blue, midi_vel))
                if blue_step % 2 == 0:
                    blue_harp_pans.append((tv, pan * 0.9))
                    blue_harp_notes.append((tv, 0.85, max(54, m_blue - 12), max(46, midi_vel - 8)))
                # Tiny crystalline Glockenspiel sparkle once Blue shrinks below 105% of gap!
                if bg <= 1.05 and (blue_step % 2 == 0 or is_jaw):
                    g_midi = int(np.clip(m_blue, 74, 93))
                    gsig = glock.render_note(g_midi, duration_s=0.75)
                    mixer.add_event(gsig, tv, gain=0.105 * vel_hum * (1.20 - 0.30 * bg), pan=pan, reverb_send=0.40)

        elif k == EV_BALL_BALL:
            # Tactile marble-on-marble billiard clack!
            if tv - last_bb_foley_t >= 0.055:
                last_bb_foley_t = tv
                clack = foley.marble_clack(rf, bg, vel=vel_hum)
                mixer.add_event(clack, tv, gain=0.44, pan=pan, reverb_send=0.22, itd_ms=0.22)
                # Brief musical interval spark when twin marbles collide!
                if tv - last_blue_note_t >= 0.12:
                    last_blue_note_t = tv
                    m_b = pick_blue_midi(bg, blue_step, phase)
                    blue_step += 1
                    blue_harp_pans.append((tv, pan))
                    blue_harp_notes.append((tv, 0.65, m_b, int(np.clip(round(66 + 26 * vel_hum), 48, 108))))

        elif k == EV_NEAR_MISS:
            # Heart-stopping metallic jaw sting + high tension harmonic chime!
            mixer.add_event(foley.nearmiss_jaw_sting(vel=0.96), tv, gain=0.58, pan=pan, reverb_send=0.38, itd_ms=0.30)
            # Tense sparkling Glockenspiel + Celesta double-ping (F#6 + E6)
            for j, m_nm in enumerate((90, 88)):
                gs = glock.render_note(m_nm, duration_s=1.10)
                mixer.add_event(gs, tv + j * 0.032, gain=0.24, pan=pan, reverb_send=0.48)
            blue_celesta_pans.append((tv, pan))
            blue_celesta_notes.append((tv, 0.90, 90, 104))

        elif k == EV_CAN_FIT:
            # Milestone chime ("BLUE CAN FIT NOW!"): luminous rising 3-note Harp + Celesta bloom!
            for j, m_cf in enumerate((81, 86, 90)):  # A5 -> D6 -> F#6
                t_j = tv + j * 0.055
                blue_harp_pans.append((t_j, pan * 0.6))
                blue_harp_notes.append((t_j, 1.35, m_cf, 92 - 4 * j))
                blue_celesta_pans.append((t_j, pan * 0.7))
                blue_celesta_notes.append((t_j, 1.15, m_cf, 88 - 4 * j))
                gs = glock.render_note(m_cf, duration_s=1.20)
                mixer.add_event(gs, t_j, gain=0.16, pan=pan * 0.5, reverb_send=0.48)

    # -----------------------------------------------------------------------
    # C) Late-Game Hydraulic String Swell (26.5s -> t_breath) & Slow-Mo Whoosh
    # -----------------------------------------------------------------------
    # Subtle warm rising String Ensemble building suspense from 85% -> 99.6% fill
    strings_notes.extend([
        (26.20, 3.20, 47, 56),  # B2
        (26.20, 3.20, 54, 54),  # F#3
        (29.10, 3.25, 45, 72),  # A2
        (29.10, 3.25, 52, 70),  # E3
        (29.10, 3.25, 57, 68),  # A3
        (30.60, 1.75, 61, 78),  # C#4 leading tone suspense!
    ])
    mixer.add_event(foley.slowmo_entry_whoosh(dur_s=0.46), max(0.0, t_slowmo - 0.05), gain=0.38, pan=0.0, reverb_send=0.25)

    # -----------------------------------------------------------------------
    # D) Render Dry FluidSynth Stems (Felt Steinway D, Celesta, Harp, Strings)
    # -----------------------------------------------------------------------
    stem_red_piano = sa.render_fluidsynth_stem(
        red_piano_notes, total_dur_s=total_stem_dur, program=0,
        pedal_events=red_piano_pedals, gain=0.68, felt_warmth=True,
    )
    stem_blue_celesta = sa.render_fluidsynth_stem(
        blue_celesta_notes, total_dur_s=total_stem_dur, program=8,
        pan_events=blue_celesta_pans, gain=0.68,
    )
    stem_blue_harp = sa.render_fluidsynth_stem(
        blue_harp_notes, total_dur_s=total_stem_dur, program=46,
        pan_events=blue_harp_pans, gain=0.64,
    )
    stem_strings = sa.render_fluidsynth_stem(
        strings_notes, total_dur_s=total_stem_dur, program=48,
        gain=0.44, expression_cc11=108,
    )

    mixer.add_stem(stem_red_piano, gain=0.72, reverb_send=0.32)
    mixer.add_stem(stem_blue_celesta, gain=0.58, reverb_send=0.40)
    mixer.add_stem(stem_blue_harp, gain=0.58, reverb_send=0.40)
    mixer.add_stem(stem_strings, gain=0.42, reverb_send=0.44)

    # -----------------------------------------------------------------------
    # E) 120ms Micro-Breath Silence Pocket (t_breath -> t_shatter) BEFORE Climax!
    # -----------------------------------------------------------------------
    i_b0 = int(round(t_breath * SR))
    i_b1 = int(round(t_shatter * SR))
    duck_fade_in = int(round(0.020 * SR))
    duck_floor = 0.032  # -30 dB eerie silence breath!
    env_duck = np.ones(mixer.n_buf, dtype=np.float64)
    if i_b1 > i_b0 + duck_fade_in:
        t_fi = np.linspace(0.0, 0.5 * math.pi, duck_fade_in)
        env_duck[i_b0:i_b0 + duck_fade_in] = duck_floor + (1.0 - duck_floor) * (np.cos(t_fi) ** 2)
        env_duck[i_b0 + duck_fade_in:i_b1] = duck_floor
        tail_cut = int(round(0.042 * SR))
        i_cut_end = min(mixer.n_buf, i_b1 + tail_cut)
        env_duck[i_b1:i_cut_end] = np.linspace(duck_floor, 0.0, i_cut_end - i_b1)
        env_duck[i_cut_end:] = 0.0

    mixer.dry *= env_duck[:, None]
    mixer.wet_send *= env_duck[:, None]
    mixer.sub *= env_duck[:, None]

    # Single razor-thin crystalline hairline stress tink suspended inside the 120ms silence breath!
    mixer.add_event(
        foley.fracture_crack_ping(intensity=0.60),
        t_breath + 0.055,
        gain=0.16,
        pan=-0.25,
        reverb_send=0.08,
    )

    # -----------------------------------------------------------------------
    # F) Climax & Triumphant Dmaj9 Resolution (t_shatter -> 35.00s)
    # -----------------------------------------------------------------------
    if winner == 1:
        # RED SHATTERS THE RING: Hydraulic explosion + 12 singing titanium shards + Dmaj9!
        mixer.add_event(foley.hydraulic_shatter_burst(), t_shatter, gain=0.68, pan=0.0, reverb_send=0.28)
        sub_bloom = foley.base.velvet_sub_bloom(freq_hz=73.42, dur_s=2.45, vel=0.95)  # D2
        mixer.add_event(sub_bloom, t_shatter, gain=0.68, pan=0.0, reverb_send=0.0, to_sub=True)

        SHARD_MIDI = [74, 76, 78, 81, 83, 86, 88, 90, 93, 81, 86, 90]  # Luminous Dmaj9 shimmer
        fr_ref = min(len(shard_pos) - 1, shatter_frame + 12)
        for k in range(12):
            dt_stag = 0.006 * k + float(rng.uniform(0.0, 0.030))
            sx = float(shard_pos[fr_ref, k, 0])
            s_pan = float(np.clip(sx * 0.65, -0.86, 0.86))
            freq_s = sa.midi_to_hz(SHARD_MIDI[k]) * float(rng.uniform(0.996, 1.004))
            sh_sig = foley.titanium_shard_ring(freq_hz=freq_s, dur_s=1.50, vel=0.82)
            mixer.add_event(sh_sig, t_shatter + dt_stag, gain=0.20, pan=s_pan, reverb_send=0.40, itd_ms=0.30)
            if k % 2 == 0:
                cl_t = t_shatter + 0.018 + 0.042 * (k // 2) + float(rng.uniform(0.0, 0.025))
                mixer.add_event(foley.base.glass_clink(freq_hz=freq_s * 2.0, vel=0.62), cl_t, gain=0.12, pan=s_pan, reverb_send=0.32)
    else:
        # BLUE ESCAPES: Crystalline freedom burst + upward celesta/harp cascade!
        sub_bloom = foley.base.velvet_sub_bloom(freq_hz=73.42, dur_s=2.45, vel=0.88)
        mixer.add_event(sub_bloom, t_shatter, gain=0.80, pan=0.0, reverb_send=0.0, to_sub=True)
        for j, m_e in enumerate((74, 78, 81, 86, 88, 90, 93, 98)):
            gs = glock.render_note(m_e, duration_s=1.80)
            mixer.add_event(gs, t_shatter + j * 0.028, gain=0.22, pan=float(np.clip(-0.5 + 0.14 * j, -0.8, 0.8)), reverb_send=0.48)

    # Radiant Dmaj9 Resolution Chord (Felt Steinway D + Concert Harp + Celesta + VCSL Handchimes!)
    res_piano = [
        (t_shatter + 0.000, 2.55, 50, 96),  # D3
        (t_shatter + 0.008, 2.55, 57, 88),  # A3
        (t_shatter + 0.016, 2.50, 62, 90),  # D4
        (t_shatter + 0.025, 2.45, 66, 92),  # F#4
        (t_shatter + 0.034, 2.40, 69, 86),  # A4
        (t_shatter + 0.046, 2.35, 76, 84),  # E5
        (t_shatter + 0.058, 2.30, 78, 86),  # F#5
    ]
    res_harp = [
        (t_shatter + 0.014 + 0.022 * j, 2.30, m, 92 - 2 * j)
        for j, m in enumerate((62, 66, 69, 74, 76, 78, 81, 86))
    ]
    res_cel = [
        (t_shatter + 0.020 + 0.030 * j, 2.10, m, 88 - 3 * j)
        for j, m in enumerate((74, 78, 81, 88, 90))
    ]
    stem_res_piano = sa.render_fluidsynth_stem(
        res_piano, total_dur_s=total_stem_dur, program=0,
        pedal_events=[(t_shatter, 127)], gain=0.74, felt_warmth=True,
    )
    stem_res_harp = sa.render_fluidsynth_stem(
        res_harp, total_dur_s=total_stem_dur, program=46, gain=0.66,
    )
    stem_res_cel = sa.render_fluidsynth_stem(
        res_cel, total_dur_s=total_stem_dur, program=8, gain=0.62,
    )
    mixer.add_stem(stem_res_piano, gain=0.56, reverb_send=0.40)
    mixer.add_stem(stem_res_harp, gain=0.44, reverb_send=0.46)
    mixer.add_stem(stem_res_cel, gain=0.36, reverb_send=0.48)

    # Shimmering VCSL Handchimes halo (D5, F#5, A5, E6)
    for j, (cm, cpan) in enumerate(((74, -0.45), (78, 0.45), (81, -0.25), (88, 0.25))):
        ch_sig = handchimes.render_note(cm, duration_s=2.35)
        mixer.add_event(ch_sig, t_shatter + 0.02 + 0.024 * j, gain=0.20, pan=cpan, reverb_send=0.50)

    # -----------------------------------------------------------------------
    # G) Studio Broadcast Mastering (-14.0 LUFS / -1.0 dBTP Linear) + 320k MP3
    # -----------------------------------------------------------------------
    qa = mixer.master_and_export(
        out_wav=out_wav,
        reverb_preset="wooden_chapel",
        rt60_s=1.85,
        predelay_ms=22.0,
        wet_gain=0.33,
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
        print(f"[twins_2d/sound] Wrote 320k MP3 preview -> {out_mp3}", flush=True)
    return qa


if __name__ == "__main__":
    sim_p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/twins_2d/sim.npz")
    wav_p = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/twins_2d/twins_2d.wav")
    mp3_p = Path(sys.argv[3]) if len(sys.argv) > 3 else wav_p.with_name(wav_p.stem + "_preview.mp3")
    build_audio(sim_p, wav_p, mp3_p)
