"""Hypnotic 24-Orb Polyrhythm Orbital Chime Sync Simulation (`sync_2d`).

Mathematically exact 35.0-second simulation (2100 frames @ 60 fps):
  - 24 concentric brushed-sapphire/platinum tracks (r_k = 0.18 .. 0.94 m inside R = 1.02 m bezel).
  - Harmonic angular frequencies omega_k = 2*pi * (10 + k) / T_period with T_period = 33.0 s
    and initial offset t_offset = 2.0 s so:
      * t =  0.00 s: Tight unwinding spiral immediately in hypnotic motion (NOT static!)
      * t =  6.25 s (1/4): 4-arm cross symmetry
      * t =  9.00 s (1/3): 3-arm star symmetry
      * t = 14.50 s (1/2): 2-WAVE Yin-Yang symmetry (12 simultaneous meridian strikes!)
      * t = 20.00 s (2/3): 3-STAR triangle symmetry (8 simultaneous meridian strikes!)
      * t = 22.75 s (3/4): 4-arm cross symmetry (6 simultaneous meridian strikes!)
      * t = 24.40 s (4/5): 5-petal flower symmetry
      * t = 30.00..31.00 s: Natural 1.00 s silent converging spiral inhale (0 crossings!)
      * t = 31.00 s (1/1, frame 1860): ALL 24 ORBS SNAP INTO DEAD-STRAIGHT 12 O'CLOCK VERTICAL
        LINE (coherence = 1.000000 = 100.0%), striking the meridian chime bar simultaneously!
      * t = 31.00..35.00 s: C1-smooth slow harmonic bloom & serene unwinding spiral.

Run:
    ~/rifeenv/bin/python sim.py [/home/lm1/88lab/sync_2d/sim.npz]
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

FPS = 60
DUR = 35.0
N_FRAMES = int(round(DUR * FPS))   # 2100 frames
N_ORBS = 24

T_PERIOD = 33.0
T_OFFSET = 2.0
T_UNISON = T_PERIOD - T_OFFSET     # 31.000 s exactly!
UNISON_FRAME = int(round(T_UNISON * FPS))  # 1860
N_BASE = 10                        # Inner orb: 10 laps, outer orb: 33 laps in 33.0 s

R_MIN = 0.18
R_MAX = 0.94
BEZEL_R_IN = 0.992
BEZEL_R_OUT = 1.056

# Post-unison C1-smooth slowdown parameters (31.0s .. 35.0s serene spiral bloom)
SLOW_MIN_SPEED = 0.36
SLOW_TAU = 1.15

# Jewel palette stops (inner moonlit sapphire/cyan -> pearlescent ice -> outer silver-gold)
PALETTE_STOPS = (
    (0.00, (0x2E / 255.0, 0x7B / 255.0, 0xFF / 255.0)),  # #2E7BFF moonlit sapphire
    (0.36, (0x36 / 255.0, 0xD6 / 255.0, 0xEA / 255.0)),  # #36D6EA glacier cyan
    (0.72, (0xC6 / 255.0, 0xE2 / 255.0, 0xFF / 255.0)),  # #C6E2FF pearlescent silver-ice
    (1.00, (0xFF / 255.0, 0xDE / 255.0, 0x86 / 255.0)),  # #FFDE86 luminous silver-gold
)

MAX_SHOCK = 12
MAX_HALOS = 20


def build_orb_palette(n: int = N_ORBS) -> np.ndarray:
    """Interpolate smooth 4-stop sRGB palette across the 24 concentric rings."""
    cols = np.zeros((n, 3), dtype=np.float32)
    for k in range(n):
        u = k / max(1, n - 1)
        for i in range(len(PALETTE_STOPS) - 1):
            u0, c0 = PALETTE_STOPS[i]
            u1, c1 = PALETTE_STOPS[i + 1]
            if u <= u1 + 1e-9:
                f = (u - u0) / max(1e-9, u1 - u0)
                f = f * f * (3.0 - 2.0 * f)
                cols[k] = [c0[j] + (c1[j] - c0[j]) * f for j in range(3)]
                break
    return cols


def eval_tau(t: float) -> float:
    """C1-continuous orbital phase-time tau(t): linear up to unison, serene bloom after."""
    if t <= T_UNISON:
        return t + T_OFFSET
    s = t - T_UNISON
    return T_PERIOD + SLOW_MIN_SPEED * s + (1.0 - SLOW_MIN_SPEED) * SLOW_TAU * (1.0 - math.exp(-s / SLOW_TAU))


def eval_speed(t: float) -> float:
    """Instantaneous d(tau)/dt (exact 1.0 up to 31.0s, smooth C1 decay to 0.36x after)."""
    if t <= T_UNISON:
        return 1.0
    s = t - T_UNISON
    return SLOW_MIN_SPEED + (1.0 - SLOW_MIN_SPEED) * math.exp(-s / SLOW_TAU)


def invert_tau(target_tau: float) -> float:
    """Exact inverse of strictly monotonic tau(t) for post-unison crossing times."""
    if target_tau <= T_PERIOD + 1e-12:
        return target_tau - T_OFFSET
    lo, hi = T_UNISON, DUR + 2.0
    for _ in range(56):
        mid = 0.5 * (lo + hi)
        if eval_tau(mid) < target_tau:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def build_sim() -> dict[str, np.ndarray]:
    r_tracks = np.linspace(R_MIN, R_MAX, N_ORBS, dtype=np.float64)
    orb_r = np.linspace(0.0110, 0.0134, N_ORBS, dtype=np.float64)
    laps = np.arange(N_BASE, N_BASE + N_ORBS, dtype=np.int32)
    orb_srgb = build_orb_palette(N_ORBS)

    # Verify crisp visual clearance between adjacent orbs when dead-vertical
    min_gap = float(np.min(np.diff(r_tracks) - (orb_r[:-1] + orb_r[1:])))
    assert min_gap > 0.005, f"Orb gap too tight: {min_gap:.5f} m"

    times = np.arange(N_FRAMES, dtype=np.float64) / float(FPS)
    taus = np.array([eval_tau(float(t)) for t in times], dtype=np.float64)
    speeds = np.array([eval_speed(float(t)) for t in times], dtype=np.float64)

    # Clockwise orbital angle: theta_k(t) = pi/2 - 2*pi * laps[k] * (tau(t) / T_PERIOD)
    # At t = T_UNISON (31.000s, frame 1860): tau = T_PERIOD -> theta_k ≡ +pi/2 (12 o'clock!)
    u_phase = taus[:, None] / T_PERIOD
    theta = (0.5 * math.pi) - (2.0 * math.pi) * laps[None, :] * u_phase
    pos = np.empty((N_FRAMES, N_ORBS, 2), dtype=np.float32)
    pos[:, :, 0] = (r_tracks[None, :] * np.cos(theta)).astype(np.float32)
    pos[:, :, 1] = (r_tracks[None, :] * np.sin(theta)).astype(np.float32)

    # Exact circular resultant lengths R_m(t) = |mean(exp(i * m * theta_k))|
    z1 = np.exp(1j * theta)
    r1 = np.abs(np.mean(z1, axis=1))
    r2 = np.abs(np.mean(np.exp(2j * theta), axis=1))
    r3 = np.abs(np.mean(np.exp(3j * theta), axis=1))
    r4 = np.abs(np.mean(np.exp(4j * theta), axis=1))
    r5 = np.abs(np.mean(np.exp(5j * theta), axis=1))

    # Smooth display coherence derived from circular resultant length:
    # - Never flatlines to 0% on stunning 2-wave / 3-star milestones (peaks ~54% at 2-WAVE!)
    # - Zero-phase smoothed so it hits exact 100.0% right on frame 1860 (t = 31.00s) with crisp peak hold!
    raw_hud = np.maximum.reduce([r1, 0.54 * r2, 0.39 * r3, 0.29 * r4, 0.24 * r5])
    smooth_hud = gaussian_filter1d(raw_hud, sigma=8.0, mode="nearest")
    coherence_hud = np.maximum(r1, smooth_hud)
    # Blend smoothly into pure exact R1 during final convergence (t >= 29.5s) & hold 100% cleanly for 0.30s
    conv_w = np.clip((times - 29.4) / 0.8, 0.0, 1.0)
    coherence_hud = (1.0 - conv_w) * coherence_hud + conv_w * r1
    coherence_hud[UNISON_FRAME] = 1.0
    # Crisp 0.32s peak hold right at 100% on impact, then graceful decay matching serene unwind
    hold_end = min(N_FRAMES, UNISON_FRAME + int(round(0.32 * FPS)))
    coherence_hud[UNISON_FRAME:hold_end] = 1.0
    if hold_end < N_FRAMES:
        # Smooth release bridge from 1.0 back into exact r1 over 0.45s
        rel_n = min(N_FRAMES - hold_end, int(round(0.45 * FPS)))
        w_rel = np.linspace(1.0, 0.0, rel_n, dtype=np.float64) ** 1.6
        coherence_hud[hold_end:hold_end + rel_n] = (
            w_rel * 1.0 + (1.0 - w_rel) * r1[hold_end:hold_end + rel_n]
        )
    coherence_hud = np.clip(coherence_hud, 0.0, 1.0).astype(np.float32)

    # Exact analytical meridian chime crossings (theta_k ≡ pi/2 mod 2*pi <=> laps[k] * tau / T_PERIOD = m)
    tau_start = eval_tau(0.0)
    tau_end = eval_tau(DUR - 1.0 / FPS)
    raw_hits: list[tuple[float, int, int]] = []
    for k in range(N_ORBS):
        nk = int(laps[k])
        m_min = int(math.floor(nk * tau_start / T_PERIOD + 1e-9)) + 1
        m_max = int(math.floor(nk * tau_end / T_PERIOD + 1e-9))
        for m in range(m_min, m_max + 1):
            tau_h = m * T_PERIOD / float(nk)
            t_h = invert_tau(tau_h)
            if 0.0 <= t_h < DUR - 0.02:
                is_uni = 1 if (m == nk) else 0
                raw_hits.append((float(t_h), int(k), is_uni))

    raw_hits.sort(key=lambda item: (item[0], item[1]))
    hit_t = np.array([h[0] for h in raw_hits], dtype=np.float32)
    hit_k = np.array([h[1] for h in raw_hits], dtype=np.int32)
    hit_is_unison = np.array([h[2] for h in raw_hits], dtype=np.int8)

    # Count simultaneous meridian cluster size within ±15 ms for every hit
    hit_cluster = np.zeros(len(hit_t), dtype=np.int32)
    for i, th in enumerate(hit_t):
        lo = int(np.searchsorted(hit_t, th - 0.015, side="left"))
        hi = int(np.searchsorted(hit_t, th + 0.015, side="right"))
        hit_cluster[i] = hi - lo

    # Exact mathematical symmetry timestamps (t = (p/q)*T_PERIOD - T_OFFSET)
    t_sym_4a = T_PERIOD * 0.25 - T_OFFSET          #  6.250 s (4-arm cross)
    t_sym_3a = T_PERIOD / 3.0 - T_OFFSET           #  9.000 s (3-arm star)
    t_sym_2 = T_PERIOD * 0.50 - T_OFFSET           # 14.500 s (2-WAVE Yin-Yang, 12 strikes!)
    t_sym_3b = T_PERIOD * (2.0 / 3.0) - T_OFFSET   # 20.000 s (3-STAR triangle, 8 strikes!)
    t_sym_4b = T_PERIOD * 0.75 - T_OFFSET          # 22.750 s (4-arm cross, 6 strikes!)
    t_sym_5 = T_PERIOD * 0.80 - T_OFFSET           # 24.400 s (5-petal flower)

    # Per-frame orb & meridian-fret radial pulse flashes (100% synced to hit_t!)
    orb_flash = np.zeros((N_FRAMES, N_ORBS), dtype=np.float32)
    fret_flash = np.zeros((N_FRAMES, N_ORBS), dtype=np.float32)
    bar_glow = np.full(N_FRAMES, 0.14, dtype=np.float32)

    for th_f, k, is_uni, clus in zip(hit_t, hit_k, hit_is_unison, hit_cluster):
        th = float(th_f)
        f0 = int(math.floor(th * FPS))
        tau_orb = 0.88 if is_uni else 0.22
        tau_fret = 1.25 if is_uni else 0.28
        win_f = int(math.ceil((4.5 * tau_fret) * FPS))
        f1 = min(N_FRAMES, f0 + win_f + 1)
        if f0 >= N_FRAMES:
            continue
        f_start = max(0, f0)
        dt = times[f_start:f1] - th
        valid = dt >= -0.002
        dt_p = np.maximum(0.0, dt)
        amp_o = 1.0 if is_uni else min(0.95, 0.62 + 0.03 * clus)
        amp_f = 1.0 if is_uni else min(0.95, 0.58 + 0.035 * clus)

        fo_vals = np.where(valid, amp_o * np.exp(-dt_p / tau_orb), 0.0).astype(np.float32)
        ff_vals = np.where(valid, amp_f * np.exp(-dt_p / tau_fret), 0.0).astype(np.float32)
        orb_flash[f_start:f1, k] = np.maximum(orb_flash[f_start:f1, k], fo_vals)
        fret_flash[f_start:f1, k] = np.maximum(fret_flash[f_start:f1, k], ff_vals)

        # Meridian bar responsive ignition
        if is_uni:
            # Handled cleanly as unified blaze below
            continue
        bar_amp = min(0.58, 0.07 + 0.042 * clus)
        bar_tau = 0.34 if clus >= 6 else 0.14
        b_vals = np.where(valid, bar_amp * np.exp(-dt_p / bar_tau), 0.0).astype(np.float32)
        bar_glow[f_start:f1] = np.maximum(bar_glow[f_start:f1], 0.14 + b_vals)

    # Pre-unison tension glow ramp (29.8s .. 31.0s) + BLAZING GOLD-WHITE UNISON IGNITION (31.0s!)
    unison_bloom = np.zeros(N_FRAMES, dtype=np.float32)
    for f in range(N_FRAMES):
        t = float(times[f])
        if 29.6 <= t < T_UNISON:
            u = (t - 29.6) / (T_UNISON - 29.6)
            bar_glow[f] = max(bar_glow[f], float(0.14 + 0.34 * (u ** 2.4)))
            unison_bloom[f] = float(0.18 * (u ** 3.0))
        elif t >= T_UNISON:
            dt = t - T_UNISON
            blaze = math.exp(-dt / 1.45)
            bar_glow[f] = max(bar_glow[f], float(0.14 + 0.86 * blaze))
            unison_bloom[f] = float(math.exp(-dt / 1.85))

    # Silky 1.3% telephoto breath zoom-in during final spiral convergence -> release on unison!
    cam_zoom = np.zeros(N_FRAMES, dtype=np.float32)
    for f in range(N_FRAMES):
        t = float(times[f])
        if 27.5 <= t <= T_UNISON:
            u = (t - 27.5) / (T_UNISON - 27.5)
            cam_zoom[f] = float(-0.155 * (u * u * (3.0 - 2.0 * u)))
        elif t > T_UNISON:
            dt = t - T_UNISON
            cam_zoom[f] = float(-0.155 * math.exp(-dt / 1.05))

    # -----------------------------------------------------------------------
    # Center Expanding Shockwave Ring Pool (Major Symmetry Beats & Triple Unison Blast!)
    # color_id: 0=glacier cyan, 1=pearlescent ice, 2=radiant gold, 3=blazing gold-white
    # -----------------------------------------------------------------------
    shock_events = [
        (t_sym_4a, 0.85, 0.16, 1.04, 2.4, 0),
        (t_sym_3a, 0.92, 0.16, 1.06, 2.8, 0),
        (t_sym_2,  1.10, 0.15, 1.12, 4.4, 0),
        (t_sym_2 + 0.11, 0.95, 0.15, 1.06, 3.0, 1),
        (t_sym_3b, 1.05, 0.15, 1.10, 4.0, 1),
        (t_sym_3b + 0.10, 0.92, 0.15, 1.05, 2.8, 2),
        (t_sym_4b, 0.88, 0.16, 1.06, 3.0, 0),
        (t_sym_5,  0.90, 0.16, 1.08, 3.4, 2),
        # Triple Grand Unison Shockwave at t = 31.000s!
        (T_UNISON,        1.55, 0.12, 1.32, 6.0, 3),
        (T_UNISON + 0.11, 1.45, 0.12, 1.24, 4.8, 2),
        (T_UNISON + 0.24, 1.35, 0.14, 1.16, 3.8, 0),
    ]
    assert len(shock_events) <= MAX_SHOCK
    shock_active = np.zeros((N_FRAMES, MAX_SHOCK), dtype=np.int8)
    shock_radius = np.zeros((N_FRAMES, MAX_SHOCK), dtype=np.float32)
    shock_strength = np.zeros((N_FRAMES, MAX_SHOCK), dtype=np.float32)
    shock_color_id = np.zeros((N_FRAMES, MAX_SHOCK), dtype=np.int8)

    for s_idx, (t0, dur_s, r0, r1_end, peak_str, cid) in enumerate(shock_events):
        f0 = max(0, int(math.floor(t0 * FPS)))
        f1 = min(N_FRAMES, int(math.ceil((t0 + dur_s) * FPS)) + 1)
        for f in range(f0, f1):
            dt = float(times[f]) - t0
            if 0.0 <= dt <= dur_s:
                u = dt / dur_s
                ease = 1.0 - (1.0 - u) ** 2.6
                shock_active[f, s_idx] = 1
                shock_radius[f, s_idx] = float(r0 + (r1_end - r0) * ease)
                shock_strength[f, s_idx] = float(peak_str * ((1.0 - u) ** 1.75))
                shock_color_id[f, s_idx] = cid

    # -----------------------------------------------------------------------
    # Localized Meridian Hit-Halo Micro-Ring Pool (pops right at (0, r_k) on crossings!)
    # -----------------------------------------------------------------------
    halo_active = np.zeros((N_FRAMES, MAX_HALOS), dtype=np.int8)
    halo_z = np.zeros((N_FRAMES, MAX_HALOS), dtype=np.float32)
    halo_radius = np.zeros((N_FRAMES, MAX_HALOS), dtype=np.float32)
    halo_strength = np.zeros((N_FRAMES, MAX_HALOS), dtype=np.float32)
    halo_k = np.zeros((N_FRAMES, MAX_HALOS), dtype=np.int32)

    slot_free_t = np.full(MAX_HALOS, -1.0, dtype=np.float64)
    for th_f, k, is_uni, clus in zip(hit_t, hit_k, hit_is_unison, hit_cluster):
        th = float(th_f)
        # Prioritize unison & cluster hits plus clean steady individual hits
        dur_h = 0.42 if is_uni else 0.24
        # Pick oldest free slot (or least remaining time if all busy during 24-orb unison)
        slot = int(np.argmin(slot_free_t))
        if slot_free_t[slot] > th and not is_uni and clus < 4:
            continue
        slot_free_t[slot] = th + dur_h
        f0 = max(0, int(math.floor(th * FPS)))
        f1 = min(N_FRAMES, int(math.ceil((th + dur_h) * FPS)) + 1)
        r_start = float(orb_r[k]) * 1.15
        r_end = float(orb_r[k]) * (5.2 if is_uni else 3.4)
        peak_h = 5.4 if is_uni else (3.6 if clus >= 6 else 2.5)
        for f in range(f0, f1):
            dt = float(times[f]) - th
            if 0.0 <= dt <= dur_h:
                u = dt / dur_h
                ease = 1.0 - (1.0 - u) ** 2.2
                halo_active[f, slot] = 1
                halo_z[f, slot] = float(r_tracks[k])
                halo_radius[f, slot] = float(r_start + (r_end - r_start) * ease)
                halo_strength[f, slot] = float(peak_h * ((1.0 - u) ** 1.6))
                halo_k[f, slot] = int(k)

    # Curated hero stills for GPU lookdev & HUD inspection
    hero_stills = np.array([
        30,                                  # 0.50s: Opening tight unwinding spiral + hook
        int(round(t_sym_2 * FPS)),           # 14.50s (f0870): 2-WAVE Yin-Yang symmetry
        int(round(t_sym_3b * FPS)),          # 20.00s (f1200): 3-STAR triangle symmetry
        int(round(t_sym_5 * FPS)),           # 24.40s (f1464): 5-PETAL flower symmetry
        UNISON_FRAME,                        # 31.00s (f1860): ALL 24 PERFECT UNISON!
        int(round((T_UNISON + 1.25) * FPS)), # 32.25s (f1935): Serene golden spiral bloom
    ], dtype=np.int32)

    return dict(
        fps=np.int32(FPS),
        dur=np.float32(DUR),
        n_frames=np.int32(N_FRAMES),
        n_orbs=np.int32(N_ORBS),
        t_period=np.float32(T_PERIOD),
        t_offset=np.float32(T_OFFSET),
        t_unison=np.float32(T_UNISON),
        unison_frame=np.int32(UNISON_FRAME),
        n_base=np.int32(N_BASE),
        t_sym_4a=np.float32(t_sym_4a),
        t_sym_3a=np.float32(t_sym_3a),
        t_sym_2=np.float32(t_sym_2),
        t_sym_3b=np.float32(t_sym_3b),
        t_sym_4b=np.float32(t_sym_4b),
        t_sym_5=np.float32(t_sym_5),
        r_tracks=r_tracks.astype(np.float32),
        orb_r=orb_r.astype(np.float32),
        bezel_r_in=np.float32(BEZEL_R_IN),
        bezel_r_out=np.float32(BEZEL_R_OUT),
        laps=laps,
        orb_srgb=orb_srgb,
        theta=theta.astype(np.float32),
        pos=pos,
        speed_factor=speeds.astype(np.float32),
        coherence=r1.astype(np.float32),
        coherence_r2=r2.astype(np.float32),
        coherence_r3=r3.astype(np.float32),
        coherence_r4=r4.astype(np.float32),
        coherence_r5=r5.astype(np.float32),
        coherence_hud=coherence_hud,
        hit_t=hit_t,
        hit_k=hit_k,
        hit_is_unison=hit_is_unison,
        hit_cluster=hit_cluster,
        orb_flash=orb_flash,
        fret_flash=fret_flash,
        bar_glow=bar_glow,
        unison_bloom=unison_bloom,
        cam_zoom=cam_zoom,
        shock_active=shock_active,
        shock_radius=shock_radius,
        shock_strength=shock_strength,
        shock_color_id=shock_color_id,
        halo_active=halo_active,
        halo_z=halo_z,
        halo_radius=halo_radius,
        halo_strength=halo_strength,
        halo_k=halo_k,
        hero_stills=hero_stills,
    )


def main() -> None:
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/sync_2d/sim.npz")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    data = build_sim()
    np.savez_compressed(str(out_path), **data)

    uf = int(data["unison_frame"])
    pos_u = data["pos"][uf]
    max_x_err = float(np.max(np.abs(pos_u[:, 0])))
    min_z_u = float(np.min(pos_u[:, 1]))
    coh_u = float(data["coherence"][uf])
    coh_hud_u = float(data["coherence_hud"][uf])
    uni_hits = int(np.sum(data["hit_is_unison"]))

    f2 = int(round(float(data["t_sym_2"]) * FPS))
    f3 = int(round(float(data["t_sym_3b"]) * FPS))
    f5 = int(round(float(data["t_sym_5"]) * FPS))

    # Measure natural silent inhale right before unison
    pre_hits = data["hit_t"][data["hit_t"] < float(data["t_unison"]) - 1e-3]
    silent_gap = float(data["t_unison"]) - float(pre_hits[-1])

    print(
        f"[sync_2d/sim] Wrote {out_path} ({int(data['n_frames'])} frames @ {FPS}fps = {float(data['dur']):.2f}s)\n"
        f"  Orbs: {N_ORBS} tracks r=[{R_MIN:.2f}..{R_MAX:.2f}]m | laps=[{N_BASE}..{N_BASE+N_ORBS-1}] | total_hits={len(data['hit_t'])}\n"
        f"  Milestones:\n"
        f"    t= 0.00s (f0000): opening spiral | R1={float(data['coherence'][0])*100:.1f}% | HUD={float(data['coherence_hud'][0])*100:.1f}%\n"
        f"    t={float(data['t_sym_4a']):5.2f}s (4-ARM): R4={float(data['coherence_r4'][int(round(float(data['t_sym_4a'])*FPS))])*100:.1f}%\n"
        f"    t={float(data['t_sym_3a']):5.2f}s (3-ARM): R3={float(data['coherence_r3'][int(round(float(data['t_sym_3a'])*FPS))])*100:.1f}%\n"
        f"    t={float(data['t_sym_2']):5.2f}s (2-WAVE, f{f2:04d}): R2={float(data['coherence_r2'][f2])*100:.1f}% | HUD={float(data['coherence_hud'][f2])*100:.1f}%\n"
        f"    t={float(data['t_sym_3b']):5.2f}s (3-STAR, f{f3:04d}): R3={float(data['coherence_r3'][f3])*100:.1f}% | HUD={float(data['coherence_hud'][f3])*100:.1f}%\n"
        f"    t={float(data['t_sym_4b']):5.2f}s (4-CROSS)\n"
        f"    t={float(data['t_sym_5']):5.2f}s (5-PETAL, f{f5:04d}): R5={float(data['coherence_r5'][f5])*100:.1f}% | HUD={float(data['coherence_hud'][f5])*100:.1f}%\n"
        f"    t={float(data['t_unison']):5.2f}s (UNISON, f{uf:04d}): R1={coh_u*100:.4f}% | HUD={coh_hud_u*100:.2f}% | "
        f"max|x|={max_x_err:.2e}m | min_z={min_z_u:.3f}m | unison_hits={uni_hits}/24 | pre_unison_gap={silent_gap:.3f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
