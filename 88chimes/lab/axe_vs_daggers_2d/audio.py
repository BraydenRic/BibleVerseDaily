"""Broadcast/ASMR Multi-Layer Combat Audio Renderer for `axe_vs_daggers_2d`.

Episode 2 (`obsidian_gold` theme, C minor -> radiant C Major 9 resolution):
  1. AXE Hits: Heavy resonant bronze-anvil low cleave (custom FM bronze anvil modes +
     deep sub-weight drop scaling with +2 DMG upgrades) + dark Steinway Model D power octaves/fifths.
  2. DAGGERS Hits: Razor-fast high crystalline blade slices (swept metallic edge slice +
     high crystalline ring pitching up as spin speed accelerates +12% per hit) + sparkling Celesta & Harp.
  3. Weapon-on-Weapon PARRY: Bright steel-ring FM clangs + stereo handchimes + glockenspiel +
     brass bridge shimmer (elevated urgency on the 4 clutch 1-HP parries!).
  4. Intense Low HEARTBEAT Sub-Pulse: Accelerating lub-dub cardiac sub-pulse triggered the instant
     either fighter hits <= 15 HP (26.20s -> cuts dead silent into the 125ms pre-KO breath!).
  5. 1-HP Clutch Knockout Finale: Thunderous sub-bass drop + cascading 8-shard crimson crystal shatter +
     triumphant C-Major-9 orchestral piano/harp/chime resolve as the emerald whirlwind coasts to a stop.
  6. Strictly mastered via 2-pass FFmpeg linear loudnorm (-14.0 LUFS / -1.0 dBTP / LRA 9) + 320k MP3 preview.

Run:
    /home/lm1/rifeenv/bin/python audio.py <sim.npz> <out.wav> [preview.mp3]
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
# Distinct Weapon Acoustic Identity Synthesis Primitives
# ---------------------------------------------------------------------------

def synth_axe_bronze_cleave(
    rng: np.random.Generator,
    power_frac: float,
    vel: float = 1.0,
) -> np.ndarray:
    """Heavy resonant bronze-anvil low cleave for Battle Axe hits (grows heavier with +2 DMG!)."""
    dur_s = 0.46
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR

    # 1) Massive heavy iron/chest sub-thump: 138 -> 44 Hz pitch drop
    f_hi = 138.0 + 28.0 * power_frac
    f_lo = 46.0 - 6.0 * power_frac
    f_drop = f_lo + (f_hi - f_lo) * np.exp(-t * 42.0)
    ph_sub = 2.0 * math.pi * np.cumsum(f_drop) / SR
    sub_body = (0.80 * np.sin(ph_sub) + 0.28 * np.sin(2.0 * ph_sub)) * np.exp(-t * 14.5)

    # 2) Resonant dark bronze-anvil modal ring (lower-mid warm metallic weight, stereo detuned!)
    #    Slightly darker pitch as the axe head grows heavier!
    scale_p = 1.0 - 0.08 * power_frac
    bronze_modes = [
        (196.0 * scale_p, 318.0 * scale_p, 3.2, 11.5, 0.54),
        (368.0 * scale_p, 594.0 * scale_p, 2.8, 15.0, 0.48),
        (618.0 * scale_p, 985.0 * scale_p, 2.4, 21.0, 0.36),
        (1080.0 * scale_p, 1690.0 * scale_p, 1.9, 29.0, 0.24),
    ]
    bl = np.zeros(n, dtype=np.float32)
    br = np.zeros(n, dtype=np.float32)
    for fc, fm, idx0, dec, amp in bronze_modes:
        m_env = idx0 * np.exp(-t * (dec * 2.0))
        a_env = np.exp(-t * dec)
        ph_l = float(rng.uniform(0.0, 2.0 * math.pi))
        ph_r = ph_l + float(rng.uniform(0.28, 0.85))
        bl += amp * np.sin(2.0 * math.pi * fc * t + m_env * np.sin(2.0 * math.pi * fm * t) + ph_l) * a_env
        br += amp * np.sin(2.0 * math.pi * (fc * 1.004) * t + m_env * np.sin(2.0 * math.pi * (fm * 0.996) * t) + ph_r) * a_env

    # 3) Heavy blade-cleave crunch transient (500-2200 Hz metallic bite)
    noise = rng.standard_normal((n, 2)).astype(np.float32)
    crunch = sosfilt(butter(2, (520.0, 2300.0), "band", fs=SR, output="sos"), noise, axis=0).astype(np.float32)
    crunch *= (np.minimum(1.0, t / 0.0008) * np.exp(-t * 82.0))[:, None]

    sig = sub_body[:, None] * 0.85 + np.stack([bl, br], axis=1) * (0.64 + 0.14 * power_frac) + crunch * 0.52
    sig *= np.minimum(1.0, t / 0.0010)[:, None]
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.92 * vel).astype(np.float32)


def synth_dagger_crystal_slice(
    rng: np.random.Generator,
    whirl_frac: float,
    vel: float = 1.0,
) -> np.ndarray:
    """Razor-fast high crystalline blade slice for Twin Daggers (pitches sharper with whirlwind speed!)."""
    dur_s = 0.24
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR

    # Pitch climbs crisply (+32%) as Daggers accelerates into the emerald whirlwind!
    pm = 1.0 + 0.32 * float(np.clip(whirl_frac, 0.0, 1.0))

    # 1) Razor high-frequency blade swish-cut transient (2.6 -> 11.5 kHz)
    noise = rng.standard_normal((n, 2)).astype(np.float32)
    slice_air = sosfilt(butter(2, (2800.0, 11400.0), "band", fs=SR, output="sos"), noise, axis=0).astype(np.float32)
    slice_env = np.minimum(1.0, t / 0.0004) * np.exp(-t * 145.0)
    slice_air *= slice_env[:, None]

    # 2) Bright crystalline blade harmonic zing (glass-steel curved dagger shimmer!)
    crystal_modes = [
        (1640.0 * pm, 2580.0 * pm, 2.2, 26.0, 0.46),
        (2760.0 * pm, 4310.0 * pm, 1.8, 34.0, 0.48),
        (4380.0 * pm, 6720.0 * pm, 1.4, 46.0, 0.34),
        (6420.0 * pm, 9540.0 * pm, 1.1, 62.0, 0.20),
    ]
    cl = np.zeros(n, dtype=np.float32)
    cr = np.zeros(n, dtype=np.float32)
    for fc, fm, idx0, dec, amp in crystal_modes:
        if fc >= SR * 0.44:
            continue
        m_env = idx0 * np.exp(-t * (dec * 2.4))
        a_env = np.exp(-t * dec)
        ph_l = float(rng.uniform(0.0, 2.0 * math.pi))
        ph_r = ph_l + float(rng.uniform(0.45, 1.25))
        cl += amp * np.sin(2.0 * math.pi * fc * t + m_env * np.sin(2.0 * math.pi * fm * t) + ph_l) * a_env
        cr += amp * np.sin(2.0 * math.pi * (fc * 1.006) * t + m_env * np.sin(2.0 * math.pi * (fm * 0.994) * t) + ph_r) * a_env

    # 3) Tight kinetic needle-snap punch (220 -> 96 Hz, crisp mobile-audible weight)
    f_sn = 96.0 + 135.0 * np.exp(-t * 68.0)
    snap_body = np.sin(2.0 * math.pi * np.cumsum(f_sn) / SR) * np.exp(-t * 26.0)

    sig = np.stack([cl, cr], axis=1) * 0.72 + slice_air * 0.86 + snap_body[:, None] * 0.56
    sig *= np.minimum(1.0, t / 0.0005)[:, None]
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.88 * vel).astype(np.float32)


def synth_steel_parry_clang(
    rng: np.random.Generator,
    tension: float = 0.0,
    vel: float = 1.0,
) -> np.ndarray:
    """Bright steel-ring clang + spark shower on weapon-on-weapon PARRY!"""
    dur_s = 0.44
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR

    pm = 1.0 + 0.25 * float(np.clip(tension, 0.0, 1.0))
    modes = [
        (940.0 * pm, 1510.0 * pm, 4.1, 18.0, 0.46),
        (1580.0 * pm, 2490.0 * pm, 3.6, 22.0, 0.56),
        (2890.0 * pm, 4460.0 * pm, 2.8, 30.0, 0.44),
        (4920.0 * pm, 7380.0 * pm, 2.0, 44.0, 0.28),
    ]
    l = np.zeros(n, dtype=np.float32)
    r = np.zeros(n, dtype=np.float32)
    for fc, fm, idx0, dec, amp in modes:
        if fc >= SR * 0.45:
            continue
        m_env = idx0 * np.exp(-t * (dec * 2.2))
        a_env = np.exp(-t * dec)
        ph_l = float(rng.uniform(0.0, 2.0 * math.pi))
        ph_r = ph_l + float(rng.uniform(0.35, 1.15))
        l += amp * np.sin(2.0 * math.pi * fc * t + m_env * np.sin(2.0 * math.pi * fm * t) + ph_l) * a_env
        r += amp * np.sin(2.0 * math.pi * (fc * 1.005) * t + m_env * np.sin(2.0 * math.pi * (fm * 0.995) * t) + ph_r) * a_env

    noise = rng.standard_normal((n, 2)).astype(np.float32)
    spark = sosfilt(butter(2, (3600.0, 11800.0), "band", fs=SR, output="sos"), noise, axis=0).astype(np.float32)
    spark *= (np.minimum(1.0, t / 0.0005) * np.exp(-t * 112.0))[:, None]

    body = sosfilt(
        butter(2, (760.0, 2500.0), "band", fs=SR, output="sos"),
        rng.standard_normal((n, 2)).astype(np.float32),
        axis=0,
    ).astype(np.float32)
    body *= (np.minimum(1.0, t / 0.0006) * np.exp(-t * 70.0))[:, None]

    sig = np.stack([l, r], axis=1) * 0.70 + spark * 0.92 + body * 0.65
    sig *= np.minimum(1.0, t / 0.0005)[:, None]
    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.92 * vel).astype(np.float32)


def synth_heartbeat_lub_dub(intensity: float = 1.0) -> np.ndarray:
    """Visceral low cardiac lub-dub sub-pulse (phone-speaker audible via warm 2nd harmonic!)."""
    dur_s = 0.34
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    sig = np.zeros(n, dtype=np.float32)

    # Beat 1: LUB (t=0.00s, deeper 54 -> 36 Hz chest thump)
    f1 = 36.0 + 30.0 * np.exp(-t * 36.0)
    ph1 = 2.0 * math.pi * np.cumsum(f1) / SR
    env1 = np.minimum(1.0, t / 0.012) * np.exp(-t * 24.0)
    sig += (0.76 * np.sin(ph1) + 0.24 * np.sin(2.0 * ph1)) * env1

    # Beat 2: DUB (t=0.125s, slightly tighter 62 -> 42 Hz snap)
    t2 = np.maximum(0.0, t - 0.125)
    m2 = (t >= 0.125).astype(np.float32)
    f2 = 42.0 + 34.0 * np.exp(-t2 * 44.0)
    ph2 = 2.0 * math.pi * np.cumsum(f2) / SR
    env2 = m2 * np.minimum(1.0, t2 / 0.010) * np.exp(-t2 * 30.0)
    sig += 0.78 * (0.74 * np.sin(ph2) + 0.26 * np.sin(2.0 * ph2)) * env2

    peak = float(np.max(np.abs(sig))) + 1e-9
    return (sig / peak * 0.90 * intensity).astype(np.float32)


def synth_ko_sub_drop(dur_s: float = 1.95, vel: float = 1.0) -> np.ndarray:
    """Thunderous mono sub-bass impact drop (C1/C2 anchor) for the 1-HP clutch knockout!"""
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Drops cleanly onto C1/C2 (~38-42 Hz)
    f = 41.2 + 118.0 * np.exp(-t * 21.0)
    phase = 2.0 * math.pi * np.cumsum(f) / SR
    body = 0.76 * np.sin(phase) + 0.24 * np.sin(2.0 * phase)
    env = np.minimum(1.0, t / 0.0025) * np.exp(-t * 2.0)
    fade = min(n, int(0.28 * SR))
    env[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)
    return (body * env * vel).astype(np.float32)


def synth_breath_inhale(rng: np.random.Generator, dur_s: float = 0.130, vel: float = 0.85) -> np.ndarray:
    """Taut reverse-air crystalline inhale during the 125ms vacuum breath right before the 1-HP KO."""
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    u = t / max(1e-6, dur_s)
    raw = rng.standard_normal((n, 2)).astype(np.float32)
    air = sosfilt(butter(2, (520.0, 2900.0), "band", fs=SR, output="sos"), raw, axis=0).astype(np.float32)
    env = (u ** 1.8) * np.minimum(1.0, (1.0 - u) / 0.06)
    peak = float(np.max(np.abs(air))) + 1e-9
    return (air / peak * env[:, None] * 0.34 * vel).astype(np.float32)


# ---------------------------------------------------------------------------
# Main Audio Renderer
# ---------------------------------------------------------------------------

def build_audio(sim_path: Path, out_wav: Path, out_mp3: Path | None = None) -> dict[str, float]:
    d = np.load(sim_path)
    dur_s = float(d["dur"])
    arena_half = float(d["arena_half"])
    t_fight_start = float(d["t_fight_start"])
    t_critical_15 = float(d["t_critical_15"])
    t_nearmiss = float(d["t_nearmiss"])
    t_breath_start = float(d["t_breath_start"])
    t_ko = float(d["t_ko"])
    winner = int(d["winner"])
    axe_base_dmg = int(d["axe_base_dmg"])
    dagger_base_omega = float(d["dagger_base_omega"])
    dagger_omega_mag = d["dagger_omega_mag"]

    ev_t = d["ev_t"]
    ev_fr = d["ev_fr"]
    ev_type = d["ev_type"]
    ev_actor = d["ev_actor"]
    ev_x = d["ev_x"]
    ev_intensity = d["ev_intensity"]
    ev_dmg = d["ev_dmg"]
    ev_vhp = d["ev_victim_hp"]

    print(
        f"[axe_vs_daggers_2d/audio] Rendering broadcast audio ({dur_s:.2f}s) | "
        f"crit15 @ {t_critical_15:.2f}s | 1-HP @ {t_nearmiss:.2f}s | "
        f"breath @ {t_breath_start:.2f}s | KO @ {t_ko:.2f}s",
        flush=True,
    )

    rng = np.random.default_rng(202602)
    foley = sa.FoleySynth(seed=88202)
    chimes = sa.get_sample_bank("handchimes")
    glock = sa.get_sample_bank("glock")

    tail_s = 3.2
    total_stem_dur = dur_s + tail_s
    mixer = sa.StudioMixer(duration_s=dur_s, tail_s=tail_s, loop_wrap=False)

    # Dry FluidSynth note schedules (C minor -> triumphant C Major 9!)
    piano_notes: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = [(0.0, 0)]
    celesta_notes: list[tuple[float, float, int, int]] = []
    celesta_pans: list[tuple[float, float]] = []
    harp_notes: list[tuple[float, float, int, int]] = []

    # C minor dramatic ascending harmonic pools:
    # AXE: deep bronze lower register (C3 .. G4)
    axe_scale = [48, 51, 53, 55, 56, 58, 60, 62, 63, 67]
    # DAGGERS: sparkling high crystalline upper register (G4 .. C7)
    dagger_scale = [67, 70, 72, 74, 75, 77, 79, 80, 82, 84, 86, 87, 89, 91, 92, 94, 96]
    # PARRY: soaring bright steel-chime octave (C5 .. G6)
    parry_scale = [72, 75, 77, 79, 82, 84, 86, 87, 91]

    # -----------------------------------------------------------------------
    # 1) Intro Lock-In Pulse (0.0s .. 1.80s — obsidian-gold stakes!)
    # -----------------------------------------------------------------------
    intro_ticks = [(0.18, 60, 82), (0.70, 63, 88), (1.22, 67, 96)]
    for t_i, m_i, v_i in intro_ticks:
        celesta_notes.append((t_i, 0.65, m_i + 12, v_i))
        piano_notes.append((t_i, 0.78, m_i - 12, int(v_i * 0.88)))
        hc = chimes.render_note(m_i + 12, duration_s=1.25)
        mixer.add_event(hc, t_i, gain=0.20, pan=0.0, reverb_send=0.45)
        mixer.add_event(foley.felt_hammer_thump(vel=0.55, base_hz=82.0), t_i, gain=0.28, pan=0.0, reverb_send=0.08)

    # Launch swell at t_fight_start = 1.80s (C2 + C3 bronze anchor)
    piano_notes.append((t_fight_start, 0.95, 36, 98))
    piano_notes.append((t_fight_start, 0.95, 48, 92))
    mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(36), dur_s=0.95, vel=0.62), t_fight_start, gain=0.52, to_sub=True)

    # -----------------------------------------------------------------------
    # 2) Combat Events Loop (100% Frame-Exact to sim.npz!)
    # -----------------------------------------------------------------------
    axe_hit_i = 0
    dag_hit_i = 0
    parry_i = 0

    for idx in range(len(ev_t)):
        t0 = float(ev_t[idx])
        fr0 = int(ev_fr[idx])
        tp = int(ev_type[idx])
        actor = int(ev_actor[idx])
        pan = float(np.clip(float(ev_x[idx]) / arena_half * 0.78, -0.82, 0.82))
        inten = float(ev_intensity[idx])
        dmg = int(ev_dmg[idx])
        vhp = int(ev_vhp[idx])

        time_prog = float(np.clip((t0 - t_fight_start) / max(1.0, t_ko - t_fight_start), 0.0, 1.0))
        hp_tension = float(np.clip((100.0 - vhp) / 99.0, 0.0, 1.0))
        tension = 0.42 * time_prog + 0.58 * hp_tension

        if tp == EV_WALL:
            base_hz = 98.0 if actor == 0 else 132.0
            th = foley.felt_hammer_thump(vel=0.38 + 0.42 * inten, base_hz=base_hz)
            mixer.add_event(th, t0, gain=0.14 * (0.65 + 0.35 * inten), pan=pan, reverb_send=0.07, itd_ms=0.22)

        elif tp == EV_BALL_BUMP:
            cl = foley.glass_clink(freq_hz=1820.0 + 360.0 * tension, vel=0.52 * inten)
            mixer.add_event(cl, t0, gain=0.13, pan=pan, reverb_send=0.18)

        elif tp == EV_PARRY:
            is_clutch = (t0 >= t_critical_15 - 0.02) or (vhp <= 15)
            p_vel = 1.0 if is_clutch else (0.86 + 0.14 * tension)

            clang = synth_steel_parry_clang(rng, tension=tension + (0.20 if is_clutch else 0.0), vel=p_vel)
            mixer.add_event(clang, t0, gain=0.74 if is_clutch else 0.62, pan=pan, reverb_send=0.26, itd_ms=0.26)

            note_idx = min(len(parry_scale) - 1, int(round(tension * (len(parry_scale) - 2))) + (1 if is_clutch else 0))
            p_midi = parry_scale[note_idx]
            hc = chimes.render_note(p_midi, duration_s=1.45)
            gl = glock.render_note(min(96, p_midi + 12), duration_s=0.95)
            mixer.add_event(hc, t0, gain=0.34 if is_clutch else 0.24, pan=pan * 0.8, reverb_send=0.44)
            mixer.add_event(gl, t0 + 0.002, gain=0.23 if is_clutch else 0.16, pan=-pan * 0.4, reverb_send=0.38)

            shim = foley.brass_bridge_shimmer(sa.midi_to_hz(p_midi - 12), dur_s=1.15, vel=0.74 if is_clutch else 0.48)
            mixer.add_event(shim, t0 + 0.006, gain=0.28, pan=pan * 0.5, reverb_send=0.40)

            if is_clutch:
                celesta_notes.append((t0, 0.72, p_midi, 114))
                celesta_pans.append((t0, pan))
                mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(36), dur_s=0.55, vel=0.50), t0, gain=0.42, to_sub=True)
            parry_i += 1

        elif tp == EV_BODY_HIT:
            if actor == 0:
                # HEAVY BATTLE AXE: Resonant bronze-anvil low cleave + dark Steinway power chord + sub boom!
                power_frac = float(np.clip((dmg - axe_base_dmg) / 12.0, 0.0, 1.0))
                cleave = synth_axe_bronze_cleave(rng, power_frac=power_frac, vel=0.96)
                mixer.add_event(cleave, t0, gain=0.74, pan=pan * 0.65, reverb_send=0.22, itd_ms=0.24)

                # Heavy bronze sub-weight bloom
                root = axe_scale[min(len(axe_scale) - 1, axe_hit_i)]
                vel_m = int(np.clip(92 + axe_hit_i * 5, 92, 124))
                piano_notes.append((t0, 0.95, root, vel_m))
                piano_notes.append((t0 + 0.005, 0.95, root + 7, int(vel_m * 0.92)))  # bronze power fifth
                piano_notes.append((t0, 1.05, max(36, root - 12), int(vel_m * 0.90)))  # deep bass octave!
                mixer.add_event(
                    foley.velvet_sub_bloom(sa.midi_to_hz(max(36, root - 12)), dur_s=0.68, vel=0.58 + 0.28 * power_frac),
                    t0, gain=0.56, to_sub=True,
                )
                # Warm low-brass shimmer accent on heavy axe impact
                shim_a = foley.brass_bridge_shimmer(sa.midi_to_hz(root), dur_s=0.95, vel=0.55 + 0.25 * power_frac)
                mixer.add_event(shim_a, t0 + 0.004, gain=0.22, pan=pan * 0.5, reverb_send=0.34)
                axe_hit_i += 1

            else:
                # TWIN DAGGERS: Razor-fast high crystalline blade slice + sparkling Celesta/Harp/Glock!
                cur_w = float(dagger_omega_mag[min(len(dagger_omega_mag) - 1, fr0)])
                whirl_frac = float(np.clip((cur_w - dagger_base_omega) / 24.0, 0.0, 1.0))
                sl = synth_dagger_crystal_slice(rng, whirl_frac=whirl_frac, vel=0.96)
                mixer.add_event(sl, t0, gain=0.72 + 0.10 * whirl_frac, pan=pan * 0.80, reverb_send=0.20, itd_ms=0.20)

                root = dagger_scale[min(len(dagger_scale) - 1, dag_hit_i)]
                vel_m = int(np.clip(92 + dag_hit_i * 2, 92, 122))
                celesta_notes.append((t0, 0.85, min(96, root), vel_m))
                celesta_notes.append((t0 + 0.008, 0.80, min(96, root + 5), int(vel_m * 0.84)))
                celesta_pans.append((t0, pan))
                harp_notes.append((t0, 1.05, root - 12, int(vel_m * 0.92)))
                harp_notes.append((t0 + 0.014, 1.00, min(96, root), int(vel_m * 0.84)))
                # Subtle mid-register piano reinforcement so Daggers flurry has rich body on phones
                piano_notes.append((t0, 0.55, max(48, root - 24), int(vel_m * 0.72)))

                pluck = foley.string_pluck_transient(sa.midi_to_hz(min(94, root)), vel=0.84, material="crystal")
                mixer.add_event(pluck, t0, gain=0.30, pan=pan, reverb_send=0.24)
                gl = glock.render_note(min(93, root), duration_s=0.90)
                mixer.add_event(gl, t0 + 0.002, gain=0.22 + 0.08 * whirl_frac, pan=pan * 0.75, reverb_send=0.40)
                dag_hit_i += 1

            # Articulated sustain pedal catch & release
            piano_pedals.append((max(0.0, t0 - 0.015), 0))
            piano_pedals.append((t0 + 0.005, 76 if vhp > 15 else 96))
            piano_pedals.append((t0 + 0.52, 0))

            # Dramatic tension shock-swell on the EXACT 1-HP Survival Strike (t_nearmiss)!
            if abs(t0 - t_nearmiss) < 0.05:
                mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(36), dur_s=1.45, vel=0.78), t0, gain=0.52, to_sub=True)
                piano_notes.append((t0, 1.65, 36, 108))  # C2
                piano_notes.append((t0, 1.65, 43, 102))  # G2
                piano_notes.append((t0, 1.65, 61, 98))   # Db4 searing minor-9th critical tension!
                piano_notes.append((t0, 1.65, 67, 102))  # G4
                shim_nm = foley.brass_bridge_shimmer(sa.midi_to_hz(67), dur_s=1.45, vel=0.72)
                mixer.add_event(shim_nm, t0 + 0.01, gain=0.28, pan=0.0, reverb_send=0.48)

        elif tp == EV_KO:
            # ---------------------------------------------------------------
            # 3) 1-HP CLUTCH KNOCKOUT FINALE (Thunderous Shatter + C-Maj9 Chime Resolve!)
            # ---------------------------------------------------------------
            mixer.add_event(synth_ko_sub_drop(dur_s=2.05, vel=0.86), t0, gain=0.62, to_sub=True)
            mixer.add_event(foley.velvet_sub_bloom(sa.midi_to_hz(36), dur_s=2.80, vel=0.72), t0 + 0.02, gain=0.46, to_sub=True)

            # Thunderous steel-bronze shatter impact
            ko_clang = synth_steel_parry_clang(rng, tension=1.0, vel=0.88)
            mixer.add_event(ko_clang, t0, gain=0.58, pan=pan * 0.35, reverb_send=0.38)
            ko_cleave = synth_axe_bronze_cleave(rng, power_frac=1.0, vel=0.86)
            mixer.add_event(ko_cleave, t0, gain=0.54, pan=0.0, reverb_send=0.22)
            ko_slice = synth_dagger_crystal_slice(rng, whirl_frac=1.0, vel=0.88)
            mixer.add_event(ko_slice, t0, gain=0.46, pan=pan * 0.5, reverb_send=0.26)

            # Cascading 8-shard crimson crystal shatter droplets fanning across stereo field!
            for k_sh in range(8):
                dt_sh = 0.014 + k_sh * 0.042
                f_sh = 2150.0 + k_sh * 540.0
                p_sh = -0.72 + (k_sh / 7.0) * 1.44
                mixer.add_event(foley.glass_clink(freq_hz=f_sh, vel=0.86 - 0.04 * k_sh), t0 + dt_sh, gain=0.22, pan=p_sh, reverb_send=0.48)

            # Radiant C-Major-9 Chime Resolve (Handchimes + Glockenspiel crown!)
            for m_c, dt_c, g_c, p_c in (
                (72, 0.00, 0.34, -0.38),  # C5
                (79, 0.02, 0.32,  0.38),  # G5
                (84, 0.05, 0.30,  0.00),  # C6
                (86, 0.08, 0.28, -0.45),  # D6 (luminous 9th!)
                (88, 0.11, 0.29,  0.45),  # E6 (victorious major 3rd!)
            ):
                mixer.add_event(chimes.render_note(m_c, duration_s=3.6), t0 + dt_c, gain=g_c, pan=p_c, reverb_send=0.54)
                mixer.add_event(glock.render_note(m_c, duration_s=2.4), t0 + dt_c + 0.01, gain=g_c * 0.52, pan=-p_c * 0.6, reverb_send=0.46)

            mixer.add_event(foley.brass_bridge_shimmer(sa.midi_to_hz(60), dur_s=3.4, vel=0.82), t0 + 0.03, gain=0.34, pan=0.0, reverb_send=0.56)

            # Grand Steinway + Harp + Celesta C-Major-9 Victory Chord sustaining into the serene finish!
            piano_pedals.append((max(0.0, t0 - 0.02), 0))
            piano_pedals.append((t0 + 0.005, 127))
            victory_piano = [(36, 118), (43, 110), (48, 114), (52, 106), (55, 110), (62, 104), (64, 110), (72, 112)]
            for k_v, (m_v, v_v) in enumerate(victory_piano):
                piano_notes.append((t0 + k_v * 0.008, 4.4, m_v, v_v))

            victory_harp = [60, 64, 67, 72, 74, 76, 79, 84, 88]
            for k_h, m_h in enumerate(victory_harp):
                harp_notes.append((t0 + 0.04 + k_h * 0.052, 3.8, m_h, 104 - k_h * 3))
            celesta_notes.append((t0 + 0.02, 3.8, 84 if winner == 1 else 72, 112))
            celesta_notes.append((t0 + 0.09, 3.6, 88 if winner == 1 else 76, 106))
            celesta_pans.append((t0, 0.0))

            # Gentle glowing celebratory chime & harp resolution as emerald whirlwind coasts to a stately stop
            if t0 + 1.8 < dur_s - 0.6:
                for k_f, (m_f, dt_f, p_f) in enumerate(((72, 1.75, -0.30), (79, 2.05, 0.30), (84, 2.38, -0.18), (88, 2.72, 0.18))):
                    if t0 + dt_f < dur_s - 0.45:
                        mixer.add_event(chimes.render_note(m_f, duration_s=2.4), t0 + dt_f, gain=0.22, pan=p_f, reverb_send=0.58)
                        harp_notes.append((t0 + dt_f, 2.2, m_f - 12, 86))

    # -----------------------------------------------------------------------
    # 4) Intense Low HEARTBEAT Sub-Pulse (t_critical_15 .. t_breath_start!)
    # -----------------------------------------------------------------------
    hb_t = t_critical_15 + 0.14
    hb_end = t_breath_start - 0.05
    hb_count = 0
    while hb_t < hb_end:
        prog_hb = float(np.clip((hb_t - t_critical_15) / max(0.5, hb_end - t_critical_15), 0.0, 1.0))
        hb_sig = synth_heartbeat_lub_dub(intensity=0.76 + 0.18 * prog_hb)
        # Send primarily to mono sub + subtle low-mid presence so mobile phones feel every throb!
        mixer.add_event(hb_sig, hb_t, gain=0.34 + 0.10 * prog_hb, to_sub=True)
        mixer.add_event(hb_sig, hb_t, gain=0.16 + 0.05 * prog_hb, pan=0.0, reverb_send=0.05)
        # Accelerates from 112 BPM (0.535s) up to 140 BPM (0.428s) right before the clutch KO!
        interval = 0.535 - 0.107 * prog_hb
        hb_t += interval
        hb_count += 1
    print(f"[axe_vs_daggers_2d/audio] Layered {hb_count} accelerating heartbeat sub-pulses ({t_critical_15:.2f}s..{hb_end:.2f}s)", flush=True)

    # Subtle rhythmic obsidian-gold pulse anchors in quiet gaps (keeps cinematic momentum & tight LRA!)
    for t_p, m_p, v_p in (
        (3.55, 48, 80), (4.30, 51, 82), (5.00, 55, 84),
        (12.35, 48, 82), (13.85, 51, 84), (18.60, 53, 84),
    ):
        piano_notes.append((t_p, 0.90, m_p, v_p))
        harp_notes.append((t_p, 1.15, m_p + 12, v_p))

    # -----------------------------------------------------------------------
    # 5) Cinematic Dark Obsidian-Gold Strings Tension Bed (C minor -> C Major!)
    # -----------------------------------------------------------------------
    strings_notes: list[tuple[float, float, int, int]] = [
        # Intro lock-in bed (dark C minor fifth)
        (0.02, t_fight_start + 0.3, 48, 66),
        (0.02, t_fight_start + 0.3, 55, 62),
        # Act I (Axe dominates): dark brooding C minor
        (t_fight_start, 11.4, 36, 70),
        (t_fight_start, 11.4, 48, 66),
        (t_fight_start, 11.4, 51, 60),
        # Act II (Daggers spins up): rising Ab / F minor suspension
        (13.0, max(2.0, t_critical_15 - 12.8), 36, 72),
        (13.0, max(2.0, t_critical_15 - 12.8), 44, 68),
        (13.0, max(2.0, t_critical_15 - 12.8), 55, 70),
        # Act III (CRITICAL — 1 HP Sudden Death!): searing high-stakes C minor/G pedal tension!
        (t_critical_15, max(0.5, t_breath_start - t_critical_15), 36, 76),
        (t_critical_15, max(0.5, t_breath_start - t_critical_15), 43, 72),
        (t_critical_15, max(0.5, t_breath_start - t_critical_15), 55, 74),
        (t_critical_15, max(0.5, t_breath_start - t_critical_15), 60, 68),
        # Finale (t_ko .. 36.0s): radiant triumphant C-Major-9 strings halo!
        (t_ko + 0.02, max(1.5, dur_s - t_ko + 1.0), 48, 76),
        (t_ko + 0.02, max(1.5, dur_s - t_ko + 1.0), 55, 72),
        (t_ko + 0.02, max(1.5, dur_s - t_ko + 1.0), 64, 70),
        (t_ko + 0.02, max(1.5, dur_s - t_ko + 1.0), 72, 64),
    ]

    piano_pedals.sort(key=lambda x: x[0])
    celesta_pans.sort(key=lambda x: x[0])

    print(
        f"[axe_vs_daggers_2d/audio] Rendering FluidSynth stems: "
        f"piano={len(piano_notes)}, celesta={len(celesta_notes)}, "
        f"harp={len(harp_notes)}, strings={len(strings_notes)}",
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

    mixer.add_stem(stem_piano, gain=0.68, reverb_send=0.34)
    mixer.add_stem(stem_celesta, gain=0.70, reverb_send=0.44)
    mixer.add_stem(stem_harp, gain=0.68, reverb_send=0.42)
    mixer.add_stem(stem_strings, gain=0.50, reverb_send=0.48)

    # -----------------------------------------------------------------------
    # 6) Crisp 125ms Micro-Breath Vacuum Dip Right Before the 1-HP Clutch KO!
    # -----------------------------------------------------------------------
    breath_dur = max(0.118, min(0.145, t_ko - t_breath_start))
    b_start = max(0.0, t_ko - breath_dur)
    b_end = max(b_start + 0.02, t_ko - 0.004)
    i0 = int(round(b_start * SR))
    i1 = int(round(b_end * SR))
    if 0 < i0 < i1 < mixer.n_buf:
        n_b = i1 - i0
        u = np.linspace(0.0, 1.0, n_b, dtype=np.float64)
        down = np.minimum(1.0, u / 0.16)
        up = np.minimum(1.0, (1.0 - u) / 0.08)
        duck_shape = np.sin(0.5 * math.pi * np.minimum(down, up)) ** 1.3
        gain_env = 1.0 - 0.89 * duck_shape
        mixer.dry[i0:i1] *= gain_env[:, None]
        mixer.wet_send[i0:i1] *= (1.0 - 0.93 * duck_shape)[:, None]
        mixer.sub[i0:i1] *= gain_env[:, None]

        inhale = synth_breath_inhale(rng, dur_s=(b_end - b_start), vel=0.94)
        mixer.add_event(inhale, b_start, gain=0.58, pan=0.0, reverb_send=0.10)

    # Transparent crest control on extreme micro-peaks so FFmpeg 2-pass loudnorm locks 100% LINEAR!
    for bus in (mixer.dry, mixer.sub):
        p97 = float(np.percentile(np.abs(bus), 97.5)) + 1e-12
        ceil_v = p97 * 1.32
        bus[:] = np.tanh(bus / ceil_v) * ceil_v

    # -----------------------------------------------------------------------
    # 7) Broadcast 2-Pass Linear Mastering (-14.0 LUFS / -1.0 dBTP / LRA 9) + 320k MP3 Preview
    # -----------------------------------------------------------------------
    qa = mixer.master_and_export(
        out_wav=out_wav,
        reverb_preset="midnight_hall",
        rt60_s=1.90,
        predelay_ms=22.0,
        wet_gain=0.32,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=9.0,
        phone_bass_warmth=0.28,
        presence_db=1.6,
        end_fade_s=0.42,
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
        print(f"[axe_vs_daggers_2d/audio] Exported 320k MP3 preview: {out_mp3}", flush=True)

    return qa


def main() -> None:
    sim_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/axe_vs_daggers_2d/sim.npz")
    out_wav = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/axe_vs_daggers_2d/axe_vs_daggers_2d.wav")
    if len(sys.argv) > 3:
        out_mp3 = Path(sys.argv[3])
    else:
        out_mp3 = out_wav.with_name("axe_vs_daggers_2d_preview.mp3")
    build_audio(sim_path, out_wav, out_mp3)


if __name__ == "__main__":
    main()
