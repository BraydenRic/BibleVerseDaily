"""Hyper-Crisp Steel-Sphere Magnetic Swarm Foley Renderer for `magnet_escalation_3d`.

    ~/rifeenv/bin/python audio.py [sim.npz] [out.wav]
"""
from __future__ import annotations

import math
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000


def steel_snap(rng: np.random.Generator, intensity: float) -> np.ndarray:
    """Hyper-realistic chrome steel ball bearing magnetic snap-click."""
    n = int(0.055 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    f1 = rng.uniform(3400.0, 5200.0)
    f2 = f1 * rng.uniform(1.62, 1.94)
    f3 = f1 * rng.uniform(2.35, 2.75)
    ring = (
        0.65 * np.sin(2.0 * math.pi * f1 * t) * np.exp(-t * 140.0)
        + 0.42 * np.sin(2.0 * math.pi * f2 * t + 0.5) * np.exp(-t * 210.0)
        + 0.28 * np.sin(2.0 * math.pi * f3 * t + 1.1) * np.exp(-t * 280.0)
    )
    noise = rng.standard_normal(n).astype(np.float32)
    click = sosfilt(butter(2, (3200.0, 14000.0), "band", fs=SR, output="sos"), noise).astype(np.float32) * np.exp(-t * 580.0)
    thump = np.sin(2.0 * math.pi * rng.uniform(210.0, 320.0) * t) * np.exp(-t * 120.0) * 0.35
    sig = (ring * 0.65 + click * 0.62 + thump) * np.minimum(1.0, t / 0.00035)
    sig = np.tanh(sig * 1.5)
    pk = float(np.max(np.abs(sig))) + 1e-9
    return (sig / pk * 0.72 * np.clip(intensity, 0.2, 1.0)).astype(np.float32)


def main():
    sim_p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/magnet_escalation_3d/sim.npz")
    out_w = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/magnet_escalation_3d/magnet_escalation_3d.wav")
    d = np.load(sim_p)
    fps = int(d["fps"])
    total_fr = int(d["total_frames"])
    ch_fr = int(d["ch_frames"])
    dur = total_fr / float(fps)
    ch_dur = ch_fr / float(fps)
    snap_t, snap_v, snap_x = d["snap_t"], d["snap_v"], d["snap_x"]

    n_samp = int(round(dur * SR))
    buf_l = np.zeros(n_samp, dtype=np.float32)
    buf_r = np.zeros(n_samp, dtype=np.float32)
    rng = np.random.default_rng(1909)

    # Subtle low electromagnetic hum ramping slightly when magnet approaches each chapter
    t_all = np.arange(n_samp, dtype=np.float32) / SR
    for ci, hum_gain in enumerate((0.025, 0.055, 0.10)):
        t0 = ci * ch_dur
        tl = t_all - t0
        mask = (tl >= 0.3) & (tl <= ch_dur - 0.3)
        env = np.zeros_like(t_all)
        env[mask] = np.sin(np.clip((tl[mask] - 0.3) / (ch_dur - 0.6), 0.0, 1.0) * math.pi) ** 1.4
        hum = (0.7 * np.sin(2.0 * math.pi * (58.0 + 6.0 * ci) * t_all) + 0.3 * np.sin(2.0 * math.pi * (116.0 + 12.0 * ci) * t_all)) * env * hum_gain
        buf_l += hum; buf_r += hum

    # Synthesize crisp metallic steel-bearing snap storm (rate-limited gently only against absurd pileups)
    order = np.argsort(snap_t)
    # Pre-render 24 varied steel snap kernels for ultra-fast realistic dense swarming!
    kernels = [steel_snap(rng, rng.uniform(0.55, 1.0)) for _ in range(24)]
    for idx in order:
        ts = float(snap_t[idx])
        i0 = int(round(ts * SR))
        if i0 < 0 or i0 >= n_samp:
            continue
        k = kernels[int(rng.integers(0, len(kernels)))]
        vel = float(np.clip(snap_v[idx] / 2.2, 0.25, 1.0))
        pan = float(np.clip(0.5 + 0.38 * float(snap_x[idx]), 0.12, 0.88))
        ln = min(len(k), n_samp - i0)
        gl = math.cos(pan * 0.5 * math.pi) * vel * 0.45
        gr = math.sin(pan * 0.5 * math.pi) * vel * 0.45
        buf_l[i0:i0 + ln] += k[:ln] * gl
        buf_r[i0:i0 + ln] += k[:ln] * gr

    stereo = np.stack([buf_l, buf_r], axis=1)
    # Soft chapter-transition micro-fade (25ms) so chapter cuts never click
    mf = int(0.025 * SR)
    for ci in (1, 2):
        ic = int(round(ci * ch_dur * SR))
        if ic - mf >= 0 and ic + mf < n_samp:
            stereo[ic - mf:ic] *= np.linspace(1.0, 0.0, mf, dtype=np.float32)[:, None]
            stereo[ic:ic + mf] *= np.linspace(0.0, 1.0, mf, dtype=np.float32)[:, None]

    pk = float(np.max(np.abs(stereo))) + 1e-9
    stereo = np.tanh((stereo / pk) * 1.25) * 0.90

    raw_w = out_w.with_suffix(".raw.wav")
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(raw_w), "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())
    subprocess.run([
        "ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(raw_w),
        "-af", "aecho=0.8:0.6:18|34:0.14|0.08,loudnorm=I=-15.0:TP=-1.0:LRA=10.0",
        "-ac", "2", "-ar", str(SR), str(out_w),
    ], check=True)
    raw_w.unlink(missing_ok=True)
    print(f"Mastered magnet audio -> {out_w} ({out_w.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
