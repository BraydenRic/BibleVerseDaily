"""Tactile Ceramic ASMR & Escalating Minor-Pentatonic Audio Engine for `infect_2d`
("1 red vs 60 blue — can one survive?", 35.0s, `travertine_studio`).

Usage:
    /home/lm1/rifeenv/bin/python audio.py [sim.npz] [out.wav] [out_preview.mp3]

Defaults:
    sim.npz         -> /home/lm1/88lab/infect_2d/sim.npz
    out.wav         -> /home/lm1/88lab/infect_2d/infect_2d.wav
    out_preview.mp3 -> /home/lm1/88lab/infect_2d/infect_2d_preview.mp3

Sonic Architecture (frame-exact to `sim.npz`):
  1. Tactile Ceramic & Obsidian Clicks: Physically modeled glazed ceramic marble-on-marble
     clacks + matte-obsidian rim knocks, density-gated and stereo-panned to collision X.
  2. Escalating D Minor-Pentatonic Conversion Plucks (1 -> 61): Real stereo VSCO2 Marimba +
     VCSL Kalimba climbing 3 octaves (`D3 -> F6`) as the crimson outbreak sweeps the arena!
  3. Nail-Biting Heartbeat Sub-Pulse (`BLUE <= 5`): Warm double-beat lub-DUB accelerating from
     78 BPM -> 148 BPM during `LAST SURVIVOR`, paired with crisp graze-whoosh shimmers on every
     verified near-miss dodge + a dark low orchestral tension pad!
  4. 100ms Micro-Breath -> 61st Final Capture Climax: Deep resonant bronze gong + mono Velvet
     Sub Bloom + rich D minor-9 chord swell (Steinway D Grand + Strings + VCSL Handchimes)
     resolving cleanly through the final sculptural settle.
  5. Broadcast Master: Wooden-Chapel convolution hall + mobile translation EQ + missing-
     fundamental bass exciter + 2-pass LINEAR FFmpeg loudnorm (`-14.0 LUFS | <= -1.0 dBTP`).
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

# Dark tense D minor-pentatonic ascending ladder (D3 -> F6, 17 steps across 3+ octaves)
D_MINOR_PENT = [
    50, 53, 55, 57, 60,  # D3, F3, G3, A3, C4
    62, 65, 67, 69, 72,  # D4, F4, G4, A4, C5
    74, 77, 79, 81, 84,  # D5, F5, G5, A5, C6
    86, 89,              # D6, F6
]


class InfectFoley:
    """Physically modeled ceramic clicks, obsidian knocks, heartbeat pulse, graze stings & gong."""

    def __init__(self, seed: int = 8861):
        self.rng = np.random.default_rng(seed)

    def ceramic_click(self, impact_spd: float, is_wall: bool = False) -> np.ndarray:
        """Crisp glazed-ceramic marble click (ball-ball) or matte-obsidian rim knock (wall)."""
        vel = float(np.clip((impact_spd - 0.12) / 0.85, 0.12, 1.0))
        n = int(0.068 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        jitter = float(self.rng.uniform(0.94, 1.06))

        if is_wall:
            # Matte-obsidian stone rim knock: warm compact stone body + crisp glaze tap
            f1 = 1320.0 * jitter
            f2 = 2140.0 * jitter
            body = (
                0.65 * np.sin(2.0 * math.pi * f1 * t) * np.exp(-t * 110.0)
                + 0.35 * np.sin(2.0 * math.pi * f2 * t + 0.5) * np.exp(-t * 155.0)
                + 0.32 * np.sin(2.0 * math.pi * 195.0 * t) * np.exp(-t * 62.0)
            )
            bp = butter(2, (1400.0, 6200.0), "band", fs=SR, output="sos")
        else:
            # Ceramic-on-ceramic billiard clack: bright paired porcelain shell modes + 1.5ms snap
            f1 = 2150.0 * jitter
            f2 = 3080.0 * jitter
            body = (
                0.62 * np.sin(2.0 * math.pi * f1 * t) * np.exp(-t * 135.0)
                + 0.46 * np.sin(2.0 * math.pi * f2 * t + 0.8) * np.exp(-t * 185.0)
                + 0.22 * np.sin(2.0 * math.pi * (f2 * 1.44) * t + 1.4) * np.exp(-t * 240.0)
            )
            bp = butter(2, (2400.0, 9000.0), "band", fs=SR, output="sos")

        snap = sosfilt(bp, self.rng.standard_normal(n).astype(np.float32)).astype(np.float32)
        snap *= np.exp(-t * 520.0)
        sig = (body * 0.64 + snap * 0.56) * np.minimum(1.0, t / 0.0007)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.72 * vel).astype(np.float32)

    def conversion_snap(self, progress: float, vel: float = 0.85) -> np.ndarray:
        """Signature terracotta-ignition tactile transient layered right onto each conversion pluck."""
        n = int(0.090 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        u = float(np.clip(progress, 0.0, 1.0))
        f_sh = 1650.0 + 1450.0 * u
        shell = (
            0.65 * np.sin(2.0 * math.pi * f_sh * t) * np.exp(-t * 95.0)
            + 0.35 * np.sin(2.0 * math.pi * (f_sh * 1.498) * t + 0.6) * np.exp(-t * 135.0)
        )
        # Subtle warm terracotta low pop for physical weight
        f_pop = (145.0 + 90.0 * u) * (0.65 + 0.35 * np.exp(-t * 55.0))
        pop = np.sin(2.0 * math.pi * np.cumsum(f_pop) / SR) * np.exp(-t * 48.0)
        tick = sosfilt(
            butter(2, (2200.0, 8200.0), "band", fs=SR, output="sos"),
            self.rng.standard_normal(n).astype(np.float32),
        ).astype(np.float32) * np.exp(-t * 440.0)
        sig = (shell * 0.52 + pop * 0.55 + tick * 0.58) * np.minimum(1.0, t / 0.0005)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.80 * vel).astype(np.float32)

    def heartbeat_lub_dub(self, intensity: float = 0.85, dub_delay_s: float = 0.165) -> np.ndarray:
        """Warm chest-thumping double-beat lub-DUB with iPhone-audible 2nd/3rd harmonics."""
        dur_s = dub_delay_s + 0.28
        n = int(round(dur_s * SR))
        out = np.zeros(n, dtype=np.float32)

        for idx_b, (offset_s, f_hi, f_lo, decay, amp) in enumerate((
            (0.0, 74.0, 46.0, 15.5, 0.92),
            (dub_delay_s, 86.0, 52.0, 19.5, 0.72),
        )):
            m = int(round(0.24 * SR))
            t = np.arange(m, dtype=np.float32) / SR
            f_inst = f_lo + (f_hi - f_lo) * np.exp(-t * 28.0)
            ph = 2.0 * math.pi * np.cumsum(f_inst) / SR
            # Fundamental + clean 2nd & 3rd harmonics so iPhone speakers feel the heartbeat too!
            beat = (
                0.76 * np.sin(ph)
                + 0.26 * np.sin(2.0 * ph + 0.3)
                + 0.09 * np.sin(3.0 * ph + 0.7)
            ) * np.minimum(1.0, t / 0.007) * np.exp(-t * decay)
            i0 = int(round(offset_s * SR))
            k = min(m, n - i0)
            if k > 0:
                out[i0:i0 + k] += beat[:k] * amp

        peak = float(np.max(np.abs(out))) + 1e-9
        return (out / peak * 0.88 * intensity).astype(np.float32)

    def nearmiss_dodge_whoosh(self, clearance_m: float, vel: float = 0.85) -> np.ndarray:
        """Velvety IMAX air-slip + crystalline cobalt graze shimmer on Last Survivor near-misses."""
        n = int(0.36 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        tightness = float(np.clip((0.035 - clearance_m) / 0.028, 0.25, 1.0))

        # Silky band-limited air-whoosh (650 Hz .. 3.2 kHz, smooth bell swell — zero harshness!)
        noise = self.rng.standard_normal(n).astype(np.float32)
        air = sosfilt(butter(3, (650.0, 3200.0), "band", fs=SR, output="sos"), noise).astype(np.float32)
        env_a = (np.maximum(0.0, np.sin(math.pi * np.clip(t / 0.26, 0.0, 1.0))) ** 2.2) * np.exp(-t * 3.8)
        air *= env_a

        # High cobalt crystalline graze shimmer (A5 / D6 / E6 subtle glassy glint)
        glint = (
            0.55 * np.sin(2.0 * math.pi * 1174.66 * t) * np.exp(-t * 11.0)
            + 0.38 * np.sin(2.0 * math.pi * 1760.00 * t + 0.5) * np.exp(-t * 15.0)
            + 0.20 * np.sin(2.0 * math.pi * 2349.32 * t + 1.1) * np.exp(-t * 21.0)
        ) * np.minimum(1.0, t / 0.022)

        sig = (air * 0.42 + glint * (0.58 + 0.30 * tightness)) * vel
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.65 * vel).astype(np.float32)

    def resonant_final_gong(self, root_hz: float = 73.416, dur_s: float = 4.4) -> np.ndarray:
        """Deep museum-grade resonant bronze/obsidian tam-tam gong in D2 (73.42 Hz) with stereo bloom."""
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float64) / SR

        # Initial mallet impact thump (warm low felt strike)
        f_th = root_hz * (1.0 + 0.45 * np.exp(-t * 32.0))
        thump = np.sin(2.0 * math.pi * np.cumsum(f_th) / SR) * np.minimum(1.0, t / 0.004) * np.exp(-t * 1.15)

        # Stretched metallic gong overtones with authentic nonlinear bloom peaking at ~0.18s!
        partials = [
            (1.000, 1.00, 0.52, 0.004),
            (1.498, 0.62, 0.68, 0.025),
            (2.004, 0.50, 0.85, 0.045),
            (2.612, 0.34, 1.08, 0.070),
            (3.195, 0.26, 1.25, 0.095),
            (4.020, 0.20, 1.50, 0.120),
            (5.140, 0.14, 1.85, 0.145),
            (6.480, 0.09, 2.30, 0.165),
            (8.220, 0.05, 2.90, 0.185),
        ]
        l_sig = thump * 0.55
        r_sig = thump * 0.55
        shimmer_l = 0.90 + 0.10 * np.sin(2.0 * math.pi * 2.1 * t)
        shimmer_r = 0.90 + 0.10 * np.sin(2.0 * math.pi * 2.1 * t + 1.4)

        for ratio, amp, dec, atk_s in partials:
            f_l = root_hz * ratio * (1.0 + 0.0009 * math.sin(ratio * 3.1))
            f_r = root_hz * ratio * (1.0 - 0.0011 * math.cos(ratio * 2.7))
            env = (1.0 - np.exp(-t / atk_s)) * np.exp(-t * dec)
            ph0 = float(self.rng.uniform(0.0, 2.0 * math.pi))
            l_sig += amp * np.sin(2.0 * math.pi * f_l * t + ph0) * env * shimmer_l
            r_sig += amp * np.sin(2.0 * math.pi * f_r * t + ph0 + 0.65) * env * shimmer_r

        # Warm bronze splash noise bloom (band-limited 420 Hz .. 4.6 kHz, silky zero harshness)
        splash = self.rng.standard_normal((n, 2)).astype(np.float32)
        splash = sosfilt(butter(2, (420.0, 4400.0), "band", fs=SR, output="sos"), splash, axis=0)
        sp_env = (1.0 - np.exp(-t / 0.045)) * np.exp(-t * 1.45)
        st = np.stack([l_sig, r_sig], axis=1) + splash * sp_env[:, None] * 0.28

        # Clean tail fade
        fn = min(n, int(0.45 * SR))
        st[-fn:] *= np.linspace(1.0, 0.0, fn)[:, None]
        peak = float(np.max(np.abs(st))) + 1e-9
        return (st / peak * 0.92).astype(np.float32)


def build_audio(sim_path: Path, out_wav: Path, out_mp3: Path | None = None) -> dict[str, float]:
    d = np.load(str(sim_path))
    dur_s = float(d["duration_s"])
    conv_events = d["conv_events"]
    click_events = d["click_events"]
    near_misses = d["near_misses"]
    t_last5 = float(d["t_last5"])
    t_last1 = float(d["t_last1"])
    t_all_red = float(d["t_all_red"])
    r_arena = float(d["r_arena"])

    marimba = sa.get_sample_bank("marimba")
    kalimba = sa.get_sample_bank("kalimba")
    handchimes = sa.get_sample_bank("handchimes")
    foley = InfectFoley(seed=8861)
    base_foley = sa.FoleySynth(seed=8862)
    rng = np.random.default_rng(8863)

    mixer = sa.StudioMixer(duration_s=dur_s, tail_s=4.5, loop_wrap=False)

    # 110ms dramatic micro-breath silence pocket right before 61st final capture!
    t_breath_start = max(0.0, t_all_red - 0.110)

    def pan_of_x(x: float) -> float:
        return float(np.clip((x / max(r_arena, 0.5)) * 0.72, -0.78, 0.78))

    # -----------------------------------------------------------------------
    # A) Opening Signature & Dark Minimalist Suspense Pulse (0.0s -> t_last5)
    #    Keeps 0-7s hypnotic & cinematic so loudness stays balanced (linear LRA!)
    # -----------------------------------------------------------------------
    open_m = marimba.render_note(50.0, duration_s=1.8)  # D3
    open_k = kalimba.render_note(62.0, duration_s=1.5)  # D4
    mixer.add_event(open_m, 0.04, gain=0.42, pan=-0.12, reverb_send=0.42)
    mixer.add_event(open_k, 0.08, gain=0.28, pan=+0.12, reverb_send=0.46)
    mixer.add_event(marimba.render_note(57.0, duration_s=1.4), 0.34, gain=0.26, pan=0.0, reverb_send=0.44)  # A3 fifth

    # Subtle rhythmic felt-marimba dark tick pulse (D3 / A2 / F3) during suspense opening (0..12s)
    # Gives an immediate Hans-Zimmer-style ticking suspense clock while Patient Zero hunts!
    pulse_pattern = (50, 57, 53, 50, 55, 57, 50, 53)
    t_p = 0.60
    p_step = 0
    while t_p < min(t_last5, 13.5):
        fade_p = 1.0 if t_p < 7.5 else max(0.0, 1.0 - (t_p - 7.5) / 6.0)
        if fade_p > 0.05:
            pm = pulse_pattern[p_step % len(pulse_pattern)]
            psig = marimba.render_note(float(pm), duration_s=0.65)
            ppan = -0.22 if (p_step % 2 == 0) else +0.22
            mixer.add_event(psig, t_p, gain=0.17 * fade_p, pan=ppan, reverb_send=0.34)
        p_step += 1
        t_p += 0.50

    # -----------------------------------------------------------------------
    # B) Tactile Glazed-Ceramic Marble & Matte-Obsidian Wall Clicks
    #    Rate-limited cleanly so the arena breathes with crisp ASMR tactility!
    # -----------------------------------------------------------------------
    last_click_t = -1.0
    click_cnt = 0
    if len(click_events) > 0:
        order = np.argsort(click_events[:, 0])
        for idx_c in order:
            ct = float(click_events[idx_c, 0])
            cx = float(click_events[idx_c, 1])
            spd = float(click_events[idx_c, 3])
            is_wall = bool(int(click_events[idx_c, 4]) == 1)

            if t_breath_start <= ct < t_all_red:
                continue
            # Cleanly spaced tactile ceramic clicks; pull back gently during LAST SURVIVOR
            # so heartbeat, tension strings & near-miss whooshes command the mix!
            in_surv = (t_last1 > 0.0) and (t_last1 <= ct < t_all_red)
            min_gap = 0.115 if in_surv else (0.068 if spd < 0.45 else 0.052)
            if ct - last_click_t < min_gap:
                continue
            post_fade = 1.0 if ct < t_all_red else math.exp(-(ct - t_all_red) * 1.15)
            if post_fade < 0.08:
                continue

            ck_sig = foley.ceramic_click(spd, is_wall=is_wall)
            surv_duck = 0.50 if in_surv else 1.0
            g_ck = (0.115 if is_wall else 0.095) * post_fade * surv_duck
            mixer.add_event(ck_sig, ct, gain=g_ck, pan=pan_of_x(cx), reverb_send=0.14)
            last_click_t = ct
            click_cnt += 1

    # -----------------------------------------------------------------------
    # C) Musical Infection Conversion Cascade (60 events, red 2 -> 61!)
    #    Climbing dark tense D minor-pentatonic Marimba + Kalimba plucks!
    # -----------------------------------------------------------------------
    n_conv = len(conv_events)
    recent_conv_times: list[float] = []
    piano_accent_notes: list[tuple[float, float, int, int]] = []
    # Subtle opening dark bass note right at t=0.05s to anchor the D-minor atmosphere!
    piano_accent_notes.append((0.05, 2.4, 38, 72))

    for k in range(n_conv):
        ct = float(conv_events[k, 0])
        hx = float(conv_events[k, 3])
        red_after = int(conv_events[k, 5])
        blue_after = int(conv_events[k, 6])

        prog = k / max(1.0, float(n_conv - 1))
        pan = pan_of_x(hx)

        recent_conv_times = [rt for rt in recent_conv_times if (ct - rt) < 0.22]
        density = len(recent_conv_times)
        recent_conv_times.append(ct)
        dens_gain = 1.0 / math.sqrt(1.0 + 0.55 * density)

        base_deg = prog * (len(D_MINOR_PENT) - 2.0)
        motif_off = (0, 1, 0, 2, 1)[k % 5] * 0.45
        deg_idx = int(np.clip(round(base_deg + motif_off), 0, len(D_MINOR_PENT) - 1))
        midi_note = D_MINOR_PENT[deg_idx]

        is_final_capture = (blue_after == 0)

        if not is_final_capture:
            snap = foley.conversion_snap(prog, vel=0.72 + 0.16 * prog)
            mixer.add_event(snap, ct, gain=0.17 * dens_gain, pan=pan, reverb_send=0.18)

            mar_dur = 1.25 if blue_after > 5 else 1.65
            mar_sig = marimba.render_note(float(midi_note), duration_s=mar_dur)
            mar_g = (0.48 + 0.08 * prog) * dens_gain
            mixer.add_event(mar_sig, ct, gain=mar_g, pan=pan, reverb_send=0.35, itd_ms=0.25)

            kal_midi = min(91, midi_note + (12 if prog > 0.25 else 0))
            kal_sig = kalimba.render_note(float(kal_midi), duration_s=1.10)
            kal_g = (0.22 + 0.22 * prog) * dens_gain
            mixer.add_event(kal_sig, ct + 0.004, gain=kal_g, pan=pan * 0.85, reverb_send=0.40)

            if red_after in (2, 4, 6, 12, 20, 31, 45, 56, 58, 59, 60):
                bass_m = 38 if red_after < 56 else (41 if red_after == 58 else (43 if red_after == 59 else 45))
                vel_p = 74 if red_after < 56 else 86
                piano_accent_notes.append((ct, 1.95, bass_m, vel_p))
                if red_after == 60:
                    piano_accent_notes.append((ct, 2.2, 50, 84))
                    piano_accent_notes.append((ct + 0.02, 2.2, 57, 80))

    # -----------------------------------------------------------------------
    # D) Nail-Biting Heartbeat Sub-Pulse (`BLUE <= 5` -> `t_all_red - 0.11s`)
    #    Accelerates from 78 BPM -> 148 BPM during Last Survivor thriller!
    # -----------------------------------------------------------------------
    hb_times: list[float] = []
    if t_last5 > 0.0 and t_all_red > t_last5:
        t_cur = t_last5 + 0.08
        while t_cur < t_breath_start - 0.16:
            if t_cur < t_last1:
                u = (t_cur - t_last5) / max(0.5, t_last1 - t_last5)
                bpm = 78.0 + 22.0 * u
                inten = 0.60 + 0.20 * u
                dub_d = 0.175
            else:
                u = (t_cur - t_last1) / max(0.5, t_all_red - t_last1)
                bpm = 104.0 + 46.0 * (u ** 1.15)
                inten = 0.82 + 0.18 * u
                dub_d = 0.155 - 0.032 * u

            hb_sig = foley.heartbeat_lub_dub(intensity=inten, dub_delay_s=dub_d)
            mixer.add_event(hb_sig, t_cur, gain=0.42 * inten, pan=0.0, reverb_send=0.0, to_sub=True)
            mixer.add_event(hb_sig, t_cur, gain=0.24 * inten, pan=0.0, reverb_send=0.06, to_sub=False)
            hb_times.append(t_cur)
            t_cur += 60.0 / bpm

    # -----------------------------------------------------------------------
    # E) Last Survivor Near-Miss Whoosh/Graze Shimmers (`near_misses`)
    # -----------------------------------------------------------------------
    for nm in near_misses:
        nt = float(nm[0])
        nclr = float(nm[1])
        nx = float(nm[2])
        if nt >= t_breath_start:
            continue
        whoosh = foley.nearmiss_dodge_whoosh(nclr, vel=0.82)
        mixer.add_event(whoosh, max(0.0, nt - 0.065), gain=0.24, pan=pan_of_x(nx), reverb_send=0.42)
        k_ping = kalimba.render_note(86.0 if nclr > 0.016 else 89.0, duration_s=0.75)
        mixer.add_event(k_ping, nt, gain=0.20, pan=pan_of_x(nx), reverb_send=0.48)

    # -----------------------------------------------------------------------
    # F) Dark Orchestral Atmosphere & Tension Strings Swell (`0.0s -> t_breath_start`)
    #    Whisper-warm dark D-minor bed (0..t_last1) swelling into high-tension
    #    Last Survivor climax, then carving sharply to silence 110ms before gong!
    # -----------------------------------------------------------------------
    total_stem_dur = dur_s + 3.5
    if t_last1 > 0.0 and t_all_red > t_last1:
        str_notes = [
            # Subtle ominous D2 + A2 atmospheric pedal throughout the outbreak
            (0.05, max(0.5, t_breath_start - 0.05), 38, 48),
            (0.05, max(0.5, t_breath_start - 0.05), 45, 42),
            # Dark minor 3rd F3 enters as exponential outbreak accelerates (~7s)
            (7.0, max(0.5, t_breath_start - 7.0), 53, 44),
            # Last Survivor tense cluster (D2 + A2 + F3 + suspended E4 edge!)
            (t_last1, max(0.5, t_breath_start - t_last1), 38, 66),
            (t_last1, max(0.5, t_breath_start - t_last1), 45, 62),
            (t_last1 + 0.8, max(0.4, t_breath_start - t_last1 - 0.8), 53, 58),
            (t_last1 + 2.2, max(0.4, t_breath_start - t_last1 - 2.2), 64, 56),
        ]
        stem_tension = sa.render_fluidsynth_stem(
            str_notes, total_dur_s=total_stem_dur, program=48, gain=0.52,
        )
        t_ax = np.arange(stem_tension.shape[0], dtype=np.float32) / SR
        env_t = np.zeros_like(t_ax)
        # Gentle breathing warm floor during 0..t_last1, then strong crescendo during Last Survivor!
        m_pre = (t_ax >= 0.05) & (t_ax < t_last1)
        env_t[m_pre] = 0.24 + 0.16 * (t_ax[m_pre] / max(1.0, t_last1))
        surv_dur = max(0.5, t_breath_start - t_last1)
        m_sw = (t_ax >= t_last1) & (t_ax < t_breath_start)
        env_t[m_sw] = 0.44 + 0.62 * ((t_ax[m_sw] - t_last1) / surv_dur) ** 1.20
        i_cut0 = max(0, int(round((t_breath_start - 0.030) * SR)))
        i_cut1 = min(len(env_t), int(round(t_breath_start * SR)))
        if i_cut1 > i_cut0:
            env_t[i_cut0:i_cut1] *= np.linspace(1.0, 0.0, i_cut1 - i_cut0, dtype=np.float32)
        stem_tension *= env_t[:, None]
        mixer.add_stem(stem_tension, gain=0.34, reverb_send=0.42)

    # -----------------------------------------------------------------------
    # G) 61st Final Capture (`t_all_red`): Deep Resonant Gong + Dm9 Chord Swell!
    # -----------------------------------------------------------------------
    if t_all_red > 0.0:
        hx_fin = float(conv_events[-1, 3]) if len(conv_events) > 0 else 0.0
        gong = foley.resonant_final_gong(root_hz=73.416, dur_s=min(4.6, dur_s - t_all_red + 1.2))
        mixer.add_event(gong, t_all_red, gain=0.60, pan=pan_of_x(hx_fin) * 0.25, reverb_send=0.48)

        sub_b = base_foley.velvet_sub_bloom(73.416, dur_s=3.4, vel=0.86)
        mixer.add_event(sub_b, t_all_red, gain=0.40, pan=0.0, reverb_send=0.0, to_sub=True)

        mixer.add_event(foley.conversion_snap(1.0, vel=0.85), t_all_red, gain=0.22, pan=pan_of_x(hx_fin), reverb_send=0.22)
        mixer.add_event(marimba.render_note(86.0, duration_s=2.0), t_all_red, gain=0.30, pan=0.0, reverb_send=0.44)

        chord_dur = max(2.8, dur_s - t_all_red + 0.6)
        for j, m_note in enumerate((38, 45, 50, 53, 57, 60, 64, 69)):
            piano_accent_notes.append((t_all_red + 0.015 * j, chord_dur, m_note, 90 - 3 * j))

        res_str_notes = [
            (t_all_red + 0.06, chord_dur, m, vel_s)
            for m, vel_s in ((38, 78), (45, 74), (53, 72), (57, 74), (64, 68), (69, 64))
        ]
        stem_res_str = sa.render_fluidsynth_stem(
            res_str_notes, total_dur_s=total_stem_dur, program=48, gain=0.56,
        )
        t_ax2 = np.arange(stem_res_str.shape[0], dtype=np.float32) / SR
        u_sw = np.clip((t_ax2 - t_all_red) / 0.55, 0.0, 1.0)
        sw_env = (u_sw ** 1.4) * np.exp(-np.maximum(0.0, t_ax2 - (t_all_red + 1.2)) * 0.42)
        stem_res_str *= sw_env[:, None]
        mixer.add_stem(stem_res_str, gain=0.36, reverb_send=0.48)

        for j, (cm, cpan) in enumerate(((74, -0.48), (81, 0.48), (77, -0.22), (88, 0.22))):
            ch_sig = handchimes.render_note(float(cm), duration_s=3.1)
            mixer.add_event(ch_sig, t_all_red + 0.03 + 0.038 * j, gain=0.20, pan=cpan, reverb_send=0.52)

    # Render combined Felt Steinway D stem (milestone bass accents + final Dm9 chord!)
    if piano_accent_notes:
        pedal_evts = [(0.0, 64)]
        if t_all_red > 0.0:
            pedal_evts.append((t_breath_start, 0))
            pedal_evts.append((t_all_red, 127))
        stem_piano = sa.render_fluidsynth_stem(
            piano_accent_notes,
            total_dur_s=total_stem_dur,
            program=0,
            pedal_events=pedal_evts,
            gain=0.68,
            felt_warmth=True,
        )
        if t_all_red > 0.0:
            i_b0 = max(0, int(round(t_breath_start * SR)))
            i_b1 = min(stem_piano.shape[0], int(round(t_all_red * SR)))
            if i_b1 > i_b0:
                stem_piano[i_b0:i_b1] *= 0.03
        mixer.add_stem(stem_piano, gain=0.42, reverb_send=0.38)

    assert np.all(np.isfinite(mixer.dry)) and np.all(np.isfinite(mixer.wet_send)) and np.all(np.isfinite(mixer.sub)), "Non-finite samples in audio bus!"

    # Transparent analog-tape transient rounder on dry percussive bus so spiky 2ms marimba/ceramic
    # peaks sit within ~11.5 dB crest factor -> 2-pass FFmpeg loudnorm stays 100% LINEAR!
    dry_rms = float(np.sqrt(np.mean(mixer.dry[: mixer.n_main] ** 2))) + 1e-9
    ceil_d = dry_rms * 2.85
    mixer.dry = np.tanh(mixer.dry / ceil_d) * ceil_d
    sub_rms = float(np.sqrt(np.mean(mixer.sub[: mixer.n_main] ** 2))) + 1e-9
    if sub_rms > 1e-6:
        ceil_s = sub_rms * 3.1
        mixer.sub = np.tanh(mixer.sub / ceil_s) * ceil_s

    # -----------------------------------------------------------------------
    # H) Studio Broadcast Mastering: 2-Pass LINEAR -14.0 LUFS / -1.0 dBTP!
    # -----------------------------------------------------------------------
    qa = mixer.master_and_export(
        out_wav=out_wav,
        reverb_preset="wooden_chapel",
        rt60_s=1.95,
        predelay_ms=22.0,
        wet_gain=0.34,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=9.0,
        phone_bass_warmth=0.24,
        presence_db=1.5,
        end_fade_s=0.25,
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
        print(
            f"[infect_2d/audio] Wrote {out_mp3} | clicks={click_cnt} | conv={n_conv} | "
            f"heartbeats={len(hb_times)} | near_misses={len(near_misses)}",
            flush=True,
        )

    assert abs(qa["output_i_lufs"] - (-14.0)) <= 0.4, f"LUFS out of spec: {qa['output_i_lufs']:.2f}"
    assert qa["output_tp_db"] <= -0.95, f"True peak out of spec: {qa['output_tp_db']:.2f}"
    assert qa["norm_type"] == "linear", f"Expected linear loudnorm, got {qa['norm_type']!r}"
    return qa


def main() -> None:
    sim_p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/infect_2d/sim.npz")
    wav_p = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/infect_2d/infect_2d.wav")
    mp3_p = Path(sys.argv[3]) if len(sys.argv) > 3 else wav_p.with_name(wav_p.stem + "_preview.mp3")
    build_audio(sim_p, wav_p, mp3_p)


if __name__ == "__main__":
    main()
