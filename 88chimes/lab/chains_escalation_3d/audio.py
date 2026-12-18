"""Crisp Solid-Gold Chain Metallic Clink & Pile Foley Audio Renderer for `chains_escalation_3d`.

    ~/rifeenv/bin/python audio.py <events.npz> <out.wav>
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


def gold_link_clink(rng: np.random.Generator, vel: float) -> np.ndarray:
    """Rich heavy 24k solid-gold chain link clink + wooden oak table tap."""
    n = int(0.085 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Gold metallic inharmonic ring (warm high chime, lower than steel!)
    f1 = rng.uniform(2600.0, 3900.0)
    f2 = f1 * rng.uniform(1.48, 1.78)
    f3 = f1 * rng.uniform(2.22, 2.55)
    metal = (
        0.65 * np.sin(2.0 * math.pi * f1 * t) * np.exp(-t * 95.0)
        + 0.42 * np.sin(2.0 * math.pi * f2 * t + 0.4) * np.exp(-t * 145.0)
        + 0.25 * np.sin(2.0 * math.pi * f3 * t + 1.0) * np.exp(-t * 210.0)
    )
    # Warm oak tabletop thud
    wood = np.sin(2.0 * math.pi * rng.uniform(180.0, 290.0) * t) * np.exp(-t * 95.0) * 0.42
    noise = rng.standard_normal(n).astype(np.float32)
    tick = sosfilt(butter(2, (2800.0, 12500.0), "band", fs=SR, output="sos"), noise).astype(np.float32) * np.exp(-t * 480.0)
    sig = (metal * 0.68 + wood * 0.35 + tick * 0.48) * np.minimum(1.0, t / 0.0004)
    sig = np.tanh(sig * 1.4)
    pk = float(np.max(np.abs(sig))) + 1e-9
    return (sig / pk * 0.72 * np.clip(vel, 0.25, 1.0)).astype(np.float32)


def main():
    ev_p = Path(sys.argv[1])
    out_w = Path(sys.argv[2])
    d = np.load(ev_p)
    fps = int(d["fps"])
    ch_fr = int(d["ch_frames"])
    tot_fr = int(d["total_frames"])
    dur = tot_fr / float(fps)
    ch_dur = ch_fr / float(fps)
    hit_t, hit_x, hit_v = d["hit_t"], d["hit_x"], d["hit_v"]

    n_samp = int(round(dur * SR))
    buf_l = np.zeros(n_samp, dtype=np.float32)
    buf_r = np.zeros(n_samp, dtype=np.float32)
    rng = np.random.default_rng(1988)
    kernels = [gold_link_clink(rng, rng.uniform(0.55, 1.0)) for _ in range(28)]

    for k in range(len(hit_t)):
        ts = float(hit_t[k])
        vel = float(np.clip(hit_v[k] / 1.8, 0.3, 1.0))
        pan = float(np.clip(0.5 + 0.35 * float(hit_x[k]), 0.15, 0.85))
        # Each landing link produces 1 main impact + 2 tiny micro-settle link rattles!
        for j, (dt_j, g_j) in enumerate(((0.0, 0.65), (rng.uniform(0.025, 0.065), 0.34), (rng.uniform(0.07, 0.14), 0.20))):
            i0 = int(round((ts + dt_j) * SR))
            if i0 < 0 or i0 >= n_samp:
                continue
            kr = kernels[int(rng.integers(0, len(kernels)))]
            ln = min(len(kr), n_samp - i0)
            gl = math.cos(pan * 0.5 * math.pi) * vel * g_j
            gr = math.sin(pan * 0.5 * math.pi) * vel * g_j
            buf_l[i0:i0 + ln] += kr[:ln] * gl
            buf_r[i0:i0 + ln] += kr[:ln] * gr

    stereo = np.stack([buf_l, buf_r], axis=1)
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
        "-af", "aecho=0.8:0.6:16|32:0.14|0.08,loudnorm=I=-15.0:TP=-1.0:LRA=10.0",
        "-ac", "2", "-ar", str(SR), str(out_w),
    ], check=True)
    raw_w.unlink(missing_ok=True)
    print(f"Mastered gold chains audio -> {out_w} ({out_w.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
