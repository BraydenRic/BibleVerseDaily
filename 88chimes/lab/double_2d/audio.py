"""Broadcast/ASMR Studio Audio Renderer for `double_2d`
("Every bounce, it doubles" — 35.00s, `obsidian_gold` theme).

    ~/rifeenv/bin/python audio.py [sim.npz] [out.wav] [out_preview.mp3]

Defaults:
    sim.npz         -> /home/lm1/88lab/double_2d/sim.npz
    out.wav         -> /home/lm1/88lab/double_2d/double_2d.wav
    out_preview.mp3 -> /home/lm1/88lab/double_2d/double_2d_preview.mp3

Layers (frame-exact to `sim.npz` physics & milestones):
  1. Tactile Gold-Ceramic Foley: Physically modeled lacquered-ceramic marble impacts on
     anodized 18k gold ring (body pitch rises gracefully as marbles scale down across
     generations 0..7), subtle porcelain ball-to-ball clacks, and 16 hairline stress cracks.
  2. Harmonic Pentatonic Arpeggio (D Major Pentatonic / Lydian Shimmer):
     VSCO2 stereo Marimba + FluidSynth Celesta (GM 8) + Glass-Harp harmonic overtone sheen,
     climbing smoothly in pitch & harmonic density from 1 -> 2 -> 4 -> 8 -> 16 -> 32 -> 64 -> 128
     with smart per-layer voice-limiting, adaptive note decay, and wide X-mapped stereo spread
     (ZERO mud, ZERO distortion!).
  3. Milestone Authority: Deep mono Sub-Thump + Felt Steinway Grand + Concert Harp bloom
     on every power-of-2 doubling milestone (2, 4, 8, 16, 32, 64, 128).
  4. 150ms Micro-Breath Silence Pocket right before Critical Overflow Shatter -> explosive
     crystalline brass-gold shatter burst + 16 stereo-panned resonant gold-obsidian shards +
     glittering scatter cascade + radiant Dmaj9 chord resolve & Velvet Sub Bloom.
  5. 2-Pass Linear FFmpeg Mastering: -14.0 +/- 0.4 LUFS | TP <= -1.0 dBTP | LRA ~ 9 LU.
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
HIT_SPLIT = 1
HIT_MILESTONE = 2
HIT_BALL = 3
HIT_SHATTER = 4


class DoubleFoley:
    """Custom lacquered gold-ceramic, glass-harp, and brass-gold shatter foley for `obsidian_gold`."""

    def __init__(self, seed: int = 8808):
        self.rng = np.random.default_rng(seed)
        self.base = sa.FoleySynth(seed=seed + 23)

    def gold_ceramic_click(
        self,
        gen_idx: int,
        vel: float = 0.75,
        is_split: bool = False,
        stress: float = 0.0,
    ) -> np.ndarray:
        """Crisp glossy gold-ceramic marble striking chamfered 18k brushed-gold ring."""
        n = int(0.095 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        g = float(np.clip(gen_idx, 0, 7)) / 7.0

        # Marble ceramic body pitch rises smoothly as marbles split smaller (1380 Hz -> 2780 Hz)
        f_cer = 1380.0 * (2.01 ** g) * float(self.rng.uniform(0.985, 1.015))
        cer = (
            0.72 * np.sin(2.0 * math.pi * f_cer * t) * np.exp(-t * (88.0 + 48.0 * g))
            + 0.34 * np.sin(2.0 * math.pi * (f_cer * 1.56) * t + 0.4) * np.exp(-t * (135.0 + 60.0 * g))
        )

        # Warm 18k brushed-gold ring overtone (rich bronze-gold bell ping, tightens under stress)
        f_au = (1960.0 if not is_split else 2480.0) * (1.0 + 0.18 * stress)
        au = (
            0.44 * np.sin(2.0 * math.pi * f_au * t) * np.exp(-t * 52.0)
            + 0.22 * np.sin(2.0 * math.pi * (f_au * 1.62) * t + 1.0) * np.exp(-t * 78.0)
        )

        # Ultra-crisp 2.5 ms tactile contact transient
        noise = self.rng.standard_normal(n).astype(np.float32)
        bp = butter(2, (1800.0, 8200.0), "band", fs=SR, output="sos")
        tick = sosfilt(bp, noise).astype(np.float32) * np.exp(-t * 380.0)

        # Warm wooden/stone stage resonance underneath (stronger when marbles are large in Act 1)
        f_lo = 155.0 + 70.0 * g
        thump = np.sin(2.0 * math.pi * f_lo * t) * np.exp(-t * 54.0) * (0.48 - 0.24 * g)

        atk = np.minimum(1.0, t / 0.0008)
        sig = (cer * 0.56 + au * (0.46 if is_split else 0.26) + tick * 0.42 + thump * 0.42) * atk
        # Gentle analog-style transient rounding keeps clicks crisp without spiky crest!
        sig = np.tanh(sig * 1.45)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.80 * vel).astype(np.float32)

    def marble_clack(self, gen_idx: int, vel: float = 0.55) -> np.ndarray:
        """Delicate porcelain-ceramic marble-to-marble clack for tactile swarm realism."""
        n = int(0.045 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        g = float(np.clip(gen_idx, 0, 7)) / 7.0
        f0 = (2250.0 + 1650.0 * g) * float(self.rng.uniform(0.95, 1.05))
        body = (
            0.68 * np.sin(2.0 * math.pi * f0 * t) * np.exp(-t * 170.0)
            + 0.32 * np.sin(2.0 * math.pi * (f0 * 1.41) * t + 0.7) * np.exp(-t * 230.0)
        )
        noise = self.rng.standard_normal(n).astype(np.float32)
        tick = sosfilt(butter(2, (2800.0, 9600.0), "band", fs=SR, output="sos"), noise).astype(np.float32)
        tick *= np.exp(-t * 480.0)
        sig = (body * 0.65 + tick * 0.55) * np.minimum(1.0, t / 0.0004)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.70 * vel).astype(np.float32)

    def glass_harp_shimmer(self, freq_hz: float, dur_s: float = 0.85, vel: float = 0.65) -> np.ndarray:
        """Silky singing glass-harp harmonic shimmer (smooth 14ms bloom, zero harsh click!)."""
        n = int(max(0.18, dur_s) * SR)
        t = np.arange(n, dtype=np.float32) / SR
        atk = np.minimum(1.0, t / 0.014) ** 1.3
        # Pure singing glass rim fundamental + delicate octave & crystalline 2.756 overtone
        sig = (
            0.78 * np.sin(2.0 * math.pi * freq_hz * t) * np.exp(-t * (2.6 / max(0.25, dur_s)))
            + 0.22 * np.sin(2.0 * math.pi * (freq_hz * 2.0) * t + 0.3) * np.exp(-t * (4.8 / max(0.25, dur_s)))
        )
        if freq_hz * 2.756 < 13500.0:
            sig += 0.09 * np.sin(2.0 * math.pi * (freq_hz * 2.756) * t + 1.1) * np.exp(-t * (7.5 / max(0.25, dur_s)))
        # Subtle airy vibrato shimmer
        vib = 1.0 + 0.06 * np.sin(2.0 * math.pi * 5.2 * t)
        # Smooth end cosine taper
        fade_n = min(n, int(0.08 * SR))
        env_end = np.ones(n, dtype=np.float32)
        if fade_n > 1:
            env_end[-fade_n:] = np.cos(np.linspace(0.0, 0.5 * math.pi, fade_n, dtype=np.float32)) ** 2
        out = sig * atk * vib * env_end
        peak = float(np.max(np.abs(out))) + 1e-9
        return (out / peak * 0.72 * vel).astype(np.float32)

    def milestone_sub_thump(self, freq_hz: float = 73.42, intensity: float = 0.80) -> np.ndarray:
        """Warm punchy chest-feel sub-thump on every power-of-2 doubling milestone."""
        dur_s = 0.52
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR
        # Subtle pitch drop from 1.65x -> 1.0x over first 28ms for tactile studio punch
        f_inst = freq_hz * (1.0 + 0.65 * np.exp(-t * 58.0))
        ph = 2.0 * math.pi * np.cumsum(f_inst) / SR
        body = np.sin(ph) * np.exp(-t * 7.5)
        # Gentle 2nd harmonic warmth so phone speakers feel the doubling thump cleanly!
        harm2 = 0.24 * np.sin(2.0 * ph) * np.exp(-t * 14.0)
        atk = np.minimum(1.0, t / 0.0025)
        sig = (body + harm2) * atk
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.92 * intensity).astype(np.float32)

    def crack_ping(self, intensity: float = 0.7) -> np.ndarray:
        """Brittle molten-gold / obsidian hairline fracture ping during critical overflow."""
        n = int(0.13 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f0 = float(self.rng.uniform(2800.0, 4900.0))
        sig = (
            0.62 * np.sin(2.0 * math.pi * f0 * t) * np.exp(-t * 62.0)
            + 0.38 * np.sin(2.0 * math.pi * (f0 * 1.49) * t + 0.5) * np.exp(-t * 88.0)
        )
        noise = self.rng.standard_normal(n).astype(np.float32)
        tick = sosfilt(butter(2, (3800.0, 11200.0), "band", fs=SR, output="sos"), noise).astype(np.float32)
        tick *= np.exp(-t * 420.0)
        out = (sig * 0.52 + tick * 0.68) * np.minimum(1.0, t / 0.0005)
        peak = float(np.max(np.abs(out))) + 1e-9
        return (out / peak * 0.76 * intensity).astype(np.float32)

    def brass_crystal_shatter(self) -> np.ndarray:
        """Exhilarating crystalline brass-gold ring shatter explosion (clean, punchy, zero harshness)."""
        n = int(0.85 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        noise = self.rng.standard_normal((n, 2)).astype(np.float32)
        # Sparkling glass-brass burst band-limited cleanly below 10.5 kHz so zero digital fizz!
        crackle = sosfilt(butter(2, (1500.0, 10200.0), "band", fs=SR, output="sos"), noise, axis=0)
        crackle *= (np.minimum(1.0, t / 0.0008) * np.exp(-t * 24.0))[:, None]

        # Warm brass-bell release resonance (D4 + A4 + F#5 tuned metallic ring)
        bell_l = np.zeros(n, dtype=np.float32)
        bell_r = np.zeros(n, dtype=np.float32)
        for f_b, amp, dec in ((293.66, 0.55, 4.5), (440.0, 0.42, 5.4), (739.99, 0.34, 6.8), (1174.66, 0.24, 8.2)):
            bell_l += amp * np.sin(2.0 * math.pi * f_b * t + 0.2) * np.exp(-t * dec)
            bell_r += amp * np.sin(2.0 * math.pi * (f_b * 1.003) * t + 1.1) * np.exp(-t * dec)

        # Punchy pressure release impact (115 Hz -> 48 Hz)
        f_p = 48.0 + 72.0 * np.exp(-t * 36.0)
        punch = np.sin(2.0 * math.pi * np.cumsum(f_p) / SR) * np.exp(-t * 10.5) * np.minimum(1.0, t / 0.002)

        sig = crackle * 0.68 + np.stack([bell_l, bell_r], axis=1) * 0.64 + punch[:, None] * 0.72
        sig = np.tanh(sig * 1.50)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.90).astype(np.float32)

    def gold_shard_chime(self, freq_hz: float, dur_s: float = 1.65, vel: float = 0.76) -> np.ndarray:
        """Resonant chamfered 18k-gold arc shard singing & shimmering as it tumbles outward."""
        n = int(dur_s * SR)
        t = np.arange(n, dtype=np.float32) / SR
        ratios = (1.0, 1.502, 2.005, 2.98)
        decays = (3.4, 5.6, 8.4, 12.5)
        amps = (1.0, 0.44, 0.22, 0.10)
        sig = np.zeros(n, dtype=np.float32)
        for r, dec, a in zip(ratios, decays, amps):
            f = freq_hz * r
            if f < 13800.0:
                sig += a * np.sin(2.0 * math.pi * f * t + self.rng.uniform(0.0, 2.0 * math.pi)) * np.exp(-t * dec)
        tick = sosfilt(
            butter(2, (2600.0, 8800.0), "band", fs=SR, output="sos"),
            self.rng.standard_normal(n).astype(np.float32),
        ) * np.exp(-t * 250.0)
        sig = (sig * 0.76 + tick * 0.30) * np.minimum(1.0, t / 0.001)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.80 * vel).astype(np.float32)


def build_audio(sim_path: Path, out_wav: Path, out_mp3: Path | None = None) -> dict[str, float]:
    d = np.load(str(sim_path))
    dur = float(d["dur"])
    t_128 = float(d["t_128"])
    t_breath = float(d["t_breath"])
    t_shatter = float(d["t_shatter"])
    shatter_frame = int(d["shatter_frame"])

    hit_t = d["hit_t"]
    hit_x = d["hit_x"]
    hit_vn = d["hit_vn"]
    hit_gen = d["hit_gen"]
    hit_count = d["hit_count"]
    hit_kind = d["hit_kind"]
    milestone_t = d["milestone_t"]
    shard_pos = d["shard_pos"]

    print(
        f"[double_2d/audio] Synthesizing studio audio ({dur:.2f}s, {len(hit_t)} physics events, "
        f"shatter@{t_shatter:.2f}s)...",
        flush=True,
    )

    tail_s = 3.2
    total_stem_dur = dur + tail_s
    mixer = sa.StudioMixer(duration_s=dur, tail_s=tail_s, loop_wrap=False)
    foley = DoubleFoley(seed=8808)
    rng = np.random.default_rng(8808)

    marimba = sa.get_sample_bank("marimba")
    glock = sa.get_sample_bank("glock")
    handchimes = sa.get_sample_bank("handchimes")

    # Luminous D Major Pentatonic + 9th/Maj7 extensions spanning 3.5 octaves (D4=62 .. A6=93)
    # Every note is 100% consonant together even during rapid 64->128 arpeggio cascades!
    PENT_SCALE = [
        62, 64, 66, 69, 71,  # D4, E4, F#4, A4, B4
        74, 76, 78, 81, 83,  # D5, E5, F#5, A5, B5
        86, 88, 90, 93,      # D6, E6, F#6, A6
    ]
    # Sub-thump fundamental progression across the 7 doubling milestones (2, 4, 8, 16, 32, 64, 128)
    MILESTONE_SUB_HZ = [73.42, 55.00, 61.74, 49.00, 73.42, 82.41, 73.42]  # D2, A1, B1, G1, D2, E2, D2
    MILESTONE_CHORDS = [
        (50, 57, 62, 66),        # 2:   D major
        (45, 52, 57, 64),        # 4:   A5/add9
        (47, 54, 59, 66),        # 8:   Bm7
        (43, 50, 55, 62),        # 16:  Gmaj9
        (50, 57, 62, 66, 76),    # 32:  Dmaj9
        (49, 57, 64, 69, 76),    # 64:  A/C# lift
        (50, 57, 62, 66, 73, 76),# 128: Dmaj9 triumphant surge!
    ]

    # FluidSynth MIDI stem event lists
    celesta_notes: list[tuple[float, float, int, int]] = []
    celesta_pans: list[tuple[float, float]] = []
    harp_notes: list[tuple[float, float, int, int]] = []
    harp_pans: list[tuple[float, float]] = []
    piano_notes: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = [(0.0, 127)]
    strings_notes: list[tuple[float, float, int, int]] = []

    # Lift piano damper cleanly right at the micro-breath pocket before shatter
    piano_pedals.append((max(0.1, t_breath - 0.04), 0))
    piano_pedals.append((t_shatter + 0.01, 127))

    # Smart per-layer voice-limiting trackers (zero mud even at 128-ball swarm!)
    last_click_t = -1.0
    last_marimba_t = -1.0
    last_celesta_t = -1.0
    last_glass_t = -1.0
    last_ball_clack_t = -1.0
    arp_step = 0
    milestone_idx = 0

    # -----------------------------------------------------------------------
    # 1. Physics-Driven Harmonic Pentatonic Arpeggio + Tactile Ceramic Foley
    # -----------------------------------------------------------------------
    for i in range(len(hit_t)):
        t0 = float(hit_t[i])
        if t0 >= t_breath - 0.01:
            continue  # leave breath pocket & shatter section crystal clean!

        hx = float(hit_x[i])
        vn = float(hit_vn[i])
        g_i = int(hit_gen[i])
        cnt = int(hit_count[i])
        kind = int(hit_kind[i])

        if kind == HIT_SHATTER:
            continue

        # Normalized progression 0.0 (1 ball) -> 1.0 (128 balls)
        u_prog = math.log2(max(1, cnt)) / 7.0
        u_ov = float(np.clip((t0 - t_128) / max(0.1, t_breath - t_128), 0.0, 1.0)) if (t_128 > 0 and t0 >= t_128) else 0.0
        pan = float(np.clip(hx * 0.80, -0.84, 0.84))

        # --- Ball-to-Ball Subtle Porcelain Clacks ---
        if kind == HIT_BALL:
            min_bdt = 0.085 if cnt < 32 else 0.065
            if t0 - last_ball_clack_t >= min_bdt:
                last_ball_clack_t = t0
                vel_b = float(np.clip(0.35 + 0.14 * vn, 0.30, 0.72))
                clk = foley.marble_clack(g_i, vel=vel_b)
                mixer.add_event(clk, t0, gain=0.14 * (1.0 - 0.25 * u_ov), pan=pan, reverb_send=0.15, itd_ms=0.20)
            continue

        is_ms = (kind == HIT_MILESTONE)
        is_split = (kind in (HIT_SPLIT, HIT_MILESTONE))

        # Density-aware spacing & gain scaling so 64->128 stays sparkling & pristine!
        vel_norm = sa.humanize_velocity(
            base=min(1.0, 0.56 + 0.11 * vn),
            phrase_weight=1.18 if is_ms else (1.05 if is_split else 0.84),
            jitter=0.03,
            rng=rng,
        )

        # A) Crisp Gold-Ceramic Click on Ring Impacts (voice-limited >= 24ms in swarm)
        min_click_dt = 0.015 if cnt <= 16 else (0.022 if cnt <= 64 else 0.028)
        if is_ms or (t0 - last_click_t >= min_click_dt):
            dt_c = max(0.020, t0 - last_click_t) if last_click_t > 0 else 0.40
            last_click_t = t0
            dens_c = min(1.0, max(0.36, dt_c / 0.085))
            clk = foley.gold_ceramic_click(gen_idx=g_i, vel=vel_norm, is_split=is_split, stress=u_ov)
            mixer.add_event(
                clk, t0,
                gain=(0.40 if is_ms else (0.30 if is_split else 0.20)) * dens_c,
                pan=pan,
                reverb_send=0.18 if cnt >= 32 else 0.25,
                itd_ms=0.22,
            )

        # B) Musical Pitch Selection: rises smoothly across PENT_SCALE as count doubles 1 -> 128!
        # Center of melodic window climbs monotonically with log2(count) + gentle 5-note arpeggio wave!
        window_lo = min(len(PENT_SCALE) - 5, int(round(u_prog * (len(PENT_SCALE) - 5) + 1.5 * u_ov)))
        arp_pattern = (0, 2, 1, 3, 2, 4, 3, 1)
        off = 4 if is_ms else arp_pattern[arp_step % len(arp_pattern)]
        midi_n = PENT_SCALE[min(len(PENT_SCALE) - 1, window_lo + off)]

        # C) Warm VSCO2 Marimba (smart voice-limiter + adaptive crisp decay!)
        min_mar_dt = 0.085 if cnt <= 16 else (0.068 if cnt <= 64 else 0.056)
        if is_ms or (t0 - last_marimba_t >= min_mar_dt):
            dt_m = max(0.050, t0 - last_marimba_t) if last_marimba_t > 0 else 0.50
            last_marimba_t = t0
            arp_step += 1
            dens_m = min(1.0, max(0.42, dt_m / 0.13))
            # Shorten marimba decay cleanly as harmonic density climbs (1.25s -> 0.24s)
            m_dur = 1.25 - 0.96 * (u_prog ** 0.85) - 0.08 * u_ov
            m_dur = max(0.20, m_dur)
            m_sig = marimba.render_note(midi_n, duration_s=m_dur, fade_out_s=min(0.16, m_dur * 0.42))
            mixer.add_event(
                m_sig, t0,
                gain=(0.40 if is_ms else (0.32 if is_split else 0.23)) * vel_norm * dens_m,
                pan=pan,
                reverb_send=0.32 * (1.0 - 0.40 * u_prog),
                itd_ms=0.18,
            )

        # D) Sparkling Celesta Arpeggio (GM 8 — enters from split #1, intensifies beautifully!)
        min_cel_dt = 0.14 if cnt <= 8 else (0.10 if cnt <= 32 else 0.075)
        if (is_split or u_ov > 0.20) and (is_ms or (t0 - last_celesta_t >= min_cel_dt)):
            last_celesta_t = t0
            cel_midi = min(98, midi_n + (12 if cnt >= 16 and arp_step % 3 == 0 else 0))
            cel_vel = int(np.clip(round((72 + 24 * u_prog) * vel_norm), 48, 108))
            cel_dur = max(0.22, 0.95 - 0.65 * u_prog)
            celesta_pans.append((max(0.0, t0 - 0.004), pan * 0.90))
            celesta_notes.append((t0, cel_dur, cel_midi, cel_vel))

        # E) Silky Glass-Harp Harmonic Halo on Splits & Milestones (voice-limited >= 0.15s!)
        min_gl_dt = 0.22 if cnt <= 16 else 0.15
        if is_split and (is_ms or (t0 - last_glass_t >= min_gl_dt)):
            last_glass_t = t0
            gh_freq = sa.midi_to_hz(min(93, midi_n + (0 if cnt < 8 else 12)))
            gh_dur = 0.95 if is_ms else max(0.32, 0.80 - 0.42 * u_prog)
            gh_sig = foley.glass_harp_shimmer(freq_hz=gh_freq, dur_s=gh_dur, vel=0.72 if is_ms else 0.48)
            mixer.add_event(
                gh_sig, t0,
                gain=(0.24 if is_ms else 0.14) * (1.0 - 0.30 * u_prog),
                pan=-pan * 0.65,  # complementary stereo width against dry marimba hit!
                reverb_send=0.45,
            )

        # F) DOUBLING MILESTONE AUTHORITY (2, 4, 8, 16, 32, 64, 128):
        #    Deep Mono Sub-Thump + Felt Steinway Chord + Concert Harp Flourish + Glock Sparkle!
        if is_ms:
            m_k = min(len(MILESTONE_SUB_HZ) - 1, milestone_idx)
            milestone_idx += 1

            # 1) Deep mono Sub-Thump scaling in authority as power of 2 climbs!
            sub_hz = MILESTONE_SUB_HZ[m_k]
            sub_inten = 0.74 + 0.26 * (m_k / 6.0)
            thump_sig = foley.milestone_sub_thump(freq_hz=sub_hz, intensity=sub_inten)
            mixer.add_event(thump_sig, t0, gain=0.28 + 0.12 * (m_k / 6.0), pan=0.0, reverb_send=0.0, to_sub=True)

            # 2) Warm Felt Steinway harmonic anchor chord (pedaled cleanly)
            if m_k > 0:
                piano_pedals.append((max(0.05, t0 - 0.04), 0))
                piano_pedals.append((t0 + 0.015, 127))
            chord = MILESTONE_CHORDS[m_k]
            for j, cm in enumerate(chord):
                p_vel = int(np.clip(round((66 + 22 * (m_k / 6.0)) - 2 * j), 48, 96))
                piano_notes.append((t0 + 0.010 * j, 1.85, cm, p_vel))

            # 3) Rising Concert Harp 3-note golden sweep
            for j, hm in enumerate((midi_n - 12, midi_n - 5, midi_n)):
                harp_pans.append((max(0.0, t0 + 0.022 * j - 0.004), float(np.clip(pan * 0.7 + (j - 1) * 0.25, -0.8, 0.8))))
                harp_notes.append((t0 + 0.022 * j, 1.35, max(50, hm), int(74 + 18 * (m_k / 6.0))))

            # 4) Crystalline Glockenspiel milestone ping
            gl_sig = glock.render_note(min(93, midi_n), duration_s=1.35)
            mixer.add_event(gl_sig, t0, gain=0.18 + 0.06 * (m_k / 6.0), pan=pan * 0.75, reverb_send=0.45)

    # -----------------------------------------------------------------------
    # 2. Critical Overflow Tension Swell + 16 Hairline Gold-Obsidian Crack Pings
    # -----------------------------------------------------------------------
    # Gentle warm strings enter around 64 balls (~20.8s) and swell into dominant A7 climax at t_breath!
    t_64 = float(milestone_t[6]) if milestone_t[6] > 0 else 20.8
    swell_chords = [
        (t_64,            max(1.0, t_128 - t_64 - 0.2),   (50, 57, 62, 66),     46),  # Dmaj gentle halo
        (t_128 - 0.15,    1.25,                           (47, 54, 59, 66, 69), 66),  # Bm9 rising tension
        (t_128 + 1.05,    max(0.4, t_breath - t_128 - 1.07), (45, 52, 57, 64, 67, 73), 88),  # A7 climax!
    ]
    for st0, sdur, notes_c, svel in swell_chords:
        end_clip = min(sdur, max(0.18, t_breath - st0 - 0.015))
        if end_clip > 0.15:
            for nm in notes_c:
                strings_notes.append((st0, end_clip, nm, svel))

    # 16 accelerating hairline obsidian-gold fracture crack pings across t_128+0.25 -> t_breath-0.02!
    crack_span = max(0.8, (t_breath - 0.02) - (t_128 + 0.25))
    crack_u = (np.geomspace(1.0, 6.2, 16) - 1.0) / 5.2
    crack_times = np.sort((t_breath - 0.02) - crack_u * crack_span)
    for k, ct in enumerate(crack_times):
        inten = 0.32 + 0.68 * (k / 15.0)
        c_pan = float(rng.uniform(-0.80, 0.80))
        mixer.add_event(foley.crack_ping(intensity=inten), float(ct), gain=0.34 * inten, pan=c_pan, reverb_send=0.18)

    # -----------------------------------------------------------------------
    # 3. Render Dry FluidSynth Stems (Celesta, Concert Harp, Felt Steinway, Strings)
    # -----------------------------------------------------------------------
    stem_celesta = sa.render_fluidsynth_stem(
        celesta_notes, total_dur_s=total_stem_dur, program=8,
        pan_events=celesta_pans, gain=0.68,
    )
    stem_harp = sa.render_fluidsynth_stem(
        harp_notes, total_dur_s=total_stem_dur, program=46,
        pan_events=harp_pans, gain=0.62,
    )
    stem_piano = sa.render_fluidsynth_stem(
        piano_notes, total_dur_s=total_stem_dur, program=0,
        pedal_events=piano_pedals, gain=0.66, felt_warmth=True,
    )
    stem_strings = sa.render_fluidsynth_stem(
        strings_notes, total_dur_s=total_stem_dur, program=48,
        gain=0.44, expression_cc11=114,
    )

    mixer.add_stem(stem_celesta, gain=0.56, reverb_send=0.42)
    mixer.add_stem(stem_harp, gain=0.52, reverb_send=0.44)
    mixer.add_stem(stem_piano, gain=0.62, reverb_send=0.36)
    mixer.add_stem(stem_strings, gain=0.46, reverb_send=0.48)

    # -----------------------------------------------------------------------
    # 4. 150ms Micro-Breath Silence Pocket right BEFORE Shatter!
    # -----------------------------------------------------------------------
    i_b0 = int(round(t_breath * SR))
    i_b1 = int(round(t_shatter * SR))
    duck_fi = int(round(0.020 * SR))
    duck_floor = 0.036  # -29 dB crisp tension hush!
    env_duck = np.ones(mixer.n_buf, dtype=np.float64)
    if i_b1 > i_b0 + duck_fi:
        t_fi = np.linspace(0.0, 0.5 * math.pi, duck_fi)
        env_duck[i_b0:i_b0 + duck_fi] = duck_floor + (1.0 - duck_floor) * (np.cos(t_fi) ** 2)
        env_duck[i_b0 + duck_fi:i_b1] = duck_floor
        tail_cut = int(round(0.045 * SR))
        n_tc = min(tail_cut, mixer.n_buf - i_b1)
        if n_tc > 0:
            env_duck[i_b1:i_b1 + n_tc] = np.linspace(duck_floor, 0.0, n_tc)
        env_duck[i_b1 + n_tc:] = 0.0

    mixer.dry *= env_duck[:, None]
    mixer.wet_send *= env_duck[:, None]
    mixer.sub *= env_duck[:, None]

    # Single fragile crystalline hairline crack tink floating inside the 150ms breath!
    mixer.add_event(
        foley.crack_ping(intensity=0.52),
        t_breath + 0.068,
        gain=0.14,
        pan=0.0,
        reverb_send=0.10,
    )

    # -----------------------------------------------------------------------
    # 5. CRYSTALLINE BRASS-GOLD SHATTER & RADIANT CHORD RESOLVE (t_shatter -> 35.00s)
    # -----------------------------------------------------------------------
    # A) Explosive brass-crystal shatter burst
    mixer.add_event(foley.brass_crystal_shatter(), t_shatter, gain=0.84, pan=0.0, reverb_send=0.36)

    # B) Deep Velvet Sub Bloom (D2 = 73.42 Hz)
    sub_bloom = foley.base.velvet_sub_bloom(freq_hz=73.42, dur_s=3.40, vel=0.98)
    mixer.add_event(sub_bloom, t_shatter, gain=0.54, pan=0.0, reverb_send=0.0, to_sub=True)

    # C) 16 Stereo-Panned Resonant 18k-Gold Shard Chimes synced to exact shard X positions!
    SHARD_MIDI = [74, 76, 78, 81, 83, 86, 88, 90, 93, 81, 86, 90, 78, 83, 88, 93]
    for k in range(16):
        dt_st = 0.004 * k + float(rng.uniform(0.0, 0.028))
        sx = float(shard_pos[min(len(shard_pos) - 1, shatter_frame + 14), k, 0])
        s_pan = float(np.clip(sx * 0.65, -0.88, 0.88))
        f_s = sa.midi_to_hz(SHARD_MIDI[k]) * float(rng.uniform(0.997, 1.003))
        sh_sig = foley.gold_shard_chime(freq_hz=f_s, dur_s=1.75, vel=0.80)
        mixer.add_event(sh_sig, t_shatter + dt_st, gain=0.22, pan=s_pan, reverb_send=0.44, itd_ms=0.28)

    # D) Sparkling 128-Marble Scatter Cascade (30 gracefully decelerating porcelain-celesta glints!)
    res_celesta: list[tuple[float, float, int, int]] = []
    res_cel_pans: list[tuple[float, float]] = []
    scatter_offsets = np.geomspace(0.04, 2.25, 30) - 0.04
    for j, off_s in enumerate(scatter_offsets):
        ts = t_shatter + 0.04 + float(off_s)
        if ts >= dur - 0.45:
            break
        u_sc = j / 29.0
        sc_pan = float(rng.uniform(-0.84, 0.84))
        # Soft sparkling marble scatter clink
        sc_clk = foley.marble_clack(7, vel=0.60 * (1.0 - 0.65 * u_sc))
        mixer.add_event(sc_clk, ts, gain=0.14 * (1.0 - 0.55 * u_sc), pan=sc_pan, reverb_send=0.35)
        # Delicate falling celesta starlight drop
        if j % 2 == 0:
            cm = PENT_SCALE[min(len(PENT_SCALE) - 1, 5 + (j % 9))]
            res_cel_pans.append((max(0.0, ts - 0.004), sc_pan))
            res_celesta.append((ts, 1.25, cm, int(round(78 * (1.0 - 0.48 * u_sc)))))

    # E) Glowing Resolving Dmaj9 Chord (Felt Steinway + Concert Harp + Celesta + VCSL Handchimes + Glass-Harp!)
    res_dur = max(2.2, dur - t_shatter - 0.25)
    res_piano = [
        (t_shatter + 0.000, res_dur, 50, 96),  # D3
        (t_shatter + 0.010, res_dur, 57, 88),  # A3
        (t_shatter + 0.020, res_dur, 62, 90),  # D4
        (t_shatter + 0.032, res_dur, 66, 92),  # F#4
        (t_shatter + 0.044, res_dur, 69, 86),  # A4
        (t_shatter + 0.056, res_dur, 76, 86),  # E5
        (t_shatter + 0.070, res_dur, 78, 84),  # F#5
    ]
    res_harp = [
        (t_shatter + 0.018 + 0.028 * j, res_dur * 0.92, m, 92 - 2 * j)
        for j, m in enumerate((62, 66, 69, 74, 76, 78, 81, 86, 90))
    ]
    stem_res_piano = sa.render_fluidsynth_stem(
        res_piano, total_dur_s=total_stem_dur, program=0,
        pedal_events=[(t_shatter, 127)], gain=0.74, felt_warmth=True,
    )
    stem_res_harp = sa.render_fluidsynth_stem(
        res_harp, total_dur_s=total_stem_dur, program=46, gain=0.68,
    )
    stem_res_cel = sa.render_fluidsynth_stem(
        res_celesta, total_dur_s=total_stem_dur, program=8,
        pan_events=res_cel_pans, gain=0.66,
    )
    mixer.add_stem(stem_res_piano, gain=0.64, reverb_send=0.44)
    mixer.add_stem(stem_res_harp, gain=0.52, reverb_send=0.48)
    mixer.add_stem(stem_res_cel, gain=0.42, reverb_send=0.52)

    # Shimmering VCSL Handchimes + Ethereal Glass-Harp Dmaj9 halo (D5, F#5, A5, E6)
    for j, (cm, cpan) in enumerate(((74, -0.48), (78, 0.48), (81, -0.24), (88, 0.24))):
        ch_sig = handchimes.render_note(cm, duration_s=min(3.6, res_dur))
        mixer.add_event(ch_sig, t_shatter + 0.025 + 0.030 * j, gain=0.22, pan=cpan, reverb_send=0.54)
        gh_sig = foley.glass_harp_shimmer(freq_hz=sa.midi_to_hz(cm), dur_s=min(3.2, res_dur), vel=0.58)
        mixer.add_event(gh_sig, t_shatter + 0.05 + 0.035 * j, gain=0.14, pan=-cpan, reverb_send=0.55)

    # -----------------------------------------------------------------------
    # 6. Gentle Pre-Master Bus Transient Tamer (ensures 100% LINEAR 2-pass loudnorm!)
    # -----------------------------------------------------------------------
    # Transparently rounds rare >11 dB momentary peaks without touching dynamics/LRA
    dry_rms = float(np.sqrt(np.mean(mixer.dry[:mixer.n_main] ** 2))) + 1e-12
    ceil_dry = dry_rms * 2.9
    mixer.dry = np.tanh(mixer.dry / ceil_dry) * ceil_dry
    ceil_sub = dry_rms * 2.1
    mixer.sub = np.tanh(mixer.sub / ceil_sub) * ceil_sub

    qa = mixer.master_and_export(
        out_wav=out_wav,
        reverb_preset="crystal_vault",
        rt60_s=2.20,
        predelay_ms=24.0,
        wet_gain=0.38,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=9.0,
        phone_bass_warmth=0.22,
        presence_db=1.3,
        end_fade_s=0.38,
    )

    assert abs(qa["output_i_lufs"] - (-14.0)) <= 0.4, (
        f"LUFS out of spec: {qa['output_i_lufs']:.2f} (expected -14.0 +/- 0.4)"
    )
    assert qa["output_tp_db"] <= -0.95, f"True Peak out of spec: {qa['output_tp_db']:.2f} dBTP"
    assert qa["norm_type"] == "linear", f"Expected linear loudnorm, got {qa['norm_type']!r}"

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
        print(f"[double_2d/audio] Wrote 320k MP3 preview -> {out_mp3}", flush=True)

    return qa


if __name__ == "__main__":
    sim_p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/double_2d/sim.npz")
    wav_p = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/double_2d/double_2d.wav")
    mp3_p = Path(sys.argv[3]) if len(sys.argv) > 3 else wav_p.with_name(wav_p.stem + "_preview.mp3")
    build_audio(sim_p, wav_p, mp3_p)
