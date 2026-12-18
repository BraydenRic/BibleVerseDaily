"""Studio Broadcast/ASMR Audio Renderer for `double_rings_2d`
("Every bounce, it doubles · 3 Platinum Rings", 38.00s, `midnight_jewel` theme).

    ~/rifeenv/bin/python audio.py [sim.npz] [out.wav]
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
HIT_WALL = 0
HIT_SPLIT = 1
HIT_MILESTONE = 2
HIT_BALL = 3
HIT_SHATTER_R0 = 4
HIT_SHATTER_R1 = 5
HIT_SHATTER_R2 = 6

# Luminous F-Major / D-Minor crystal pentatonic scale (2 octaves + high shimmer)
SCALE_MIDI = [62, 65, 67, 69, 72, 74, 77, 79, 81, 84, 86, 89, 91, 93, 96]


def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def crystal_click(rng: np.random.Generator, gen_idx: int, vel: float, is_split: bool) -> np.ndarray:
    n = int(0.095 * SR)
    t = np.arange(n, dtype=np.float32) / SR
    g = float(np.clip(gen_idx, 0, 7)) / 7.0
    f0 = (1650.0 * (1.88 ** g)) * float(rng.uniform(0.985, 1.015))
    body = (
        0.65 * np.sin(2.0 * math.pi * f0 * t) * np.exp(-t * (75.0 + 40.0 * g))
        + 0.35 * np.sin(2.0 * math.pi * (f0 * 1.50) * t + 0.3) * np.exp(-t * (115.0 + 50.0 * g))
    )
    f_pt = 2680.0 if not is_split else 3340.0
    plat = 0.42 * np.sin(2.0 * math.pi * f_pt * t) * np.exp(-t * 48.0)
    noise = rng.standard_normal(n).astype(np.float32)
    tick = sosfilt(butter(2, (2400.0, 9500.0), "band", fs=SR, output="sos"), noise).astype(np.float32) * np.exp(-t * 420.0)
    thump = np.sin(2.0 * math.pi * (145.0 + 60.0 * g) * t) * np.exp(-t * 58.0) * (0.42 - 0.18 * g)
    sig = (body * 0.56 + plat * (0.48 if is_split else 0.24) + tick * 0.38 + thump * 0.35) * np.minimum(1.0, t / 0.0007)
    sig = np.tanh(sig * 1.4)
    return (sig / (float(np.max(np.abs(sig))) + 1e-9) * 0.80 * vel).astype(np.float32)


def celesta_note(freq: float, dur_s: float, vel: float) -> np.ndarray:
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float32) / SR
    sig = (
        0.70 * np.sin(2.0 * math.pi * freq * t) * np.exp(-t * (3.6 / max(0.35, dur_s)))
        + 0.28 * np.sin(2.0 * math.pi * freq * 2.0 * t + 0.2) * np.exp(-t * (8.5 / max(0.35, dur_s)))
        + 0.16 * np.sin(2.0 * math.pi * freq * 3.98 * t + 0.7) * np.exp(-t * (16.0 / max(0.35, dur_s)))
    )
    sig *= np.minimum(1.0, t / 0.004) * np.maximum(0.0, 1.0 - np.maximum(0.0, (t - (dur_s - 0.04)) / 0.04))
    return (sig * vel * 0.55).astype(np.float32)


def shatter_burst(rng: np.random.Generator, ring_idx: int) -> tuple[np.ndarray, np.ndarray]:
    dur = 1.65 if ring_idx < 2 else 3.20
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float32) / SR
    # Sub impact bloom
    f_sub = (74.0, 62.0, 48.0)[ring_idx]
    sub = np.sin(2.0 * math.pi * (f_sub * np.exp(-t * 0.45)) * t) * np.exp(-t * (2.6 if ring_idx < 2 else 1.4))
    sub *= np.minimum(1.0, t / 0.004)
    # Crystalline platinum shatter burst
    noise = rng.standard_normal(n).astype(np.float32)
    hi = sosfilt(butter(2, (2800.0, 12000.0), "band", fs=SR, output="sos"), noise).astype(np.float32) * np.exp(-t * 9.5)
    L = sub * 0.65 + hi * 0.55
    R = sub * 0.65 + np.roll(hi, 19) * 0.55
    # Shimmering cascading crystal shards panned L/R
    n_tink = 18 + 10 * ring_idx
    for k in range(n_tink):
        dt_k = rng.uniform(0.01, 0.55 + 0.25 * ring_idx)
        idx0 = int(dt_k * SR)
        fk = rng.uniform(2200.0, 6800.0)
        ln = min(n - idx0, int(0.35 * SR))
        if ln <= 16:
            continue
        tk = np.arange(ln, dtype=np.float32) / SR
        ping = (np.sin(2.0 * math.pi * fk * tk) + 0.4 * np.sin(2.0 * math.pi * fk * 1.41 * tk)) * np.exp(-tk * rng.uniform(12.0, 26.0))
        ping *= np.minimum(1.0, tk / 0.001) * rng.uniform(0.07, 0.16)
        pan = rng.uniform(0.08, 0.92)
        L[idx0:idx0 + ln] += ping * (1.0 - pan)
        R[idx0:idx0 + ln] += ping * pan
    # Harmonic chord resolve on final shatter
    if ring_idx == 2:
        for m_note in (50, 57, 62, 65, 69, 74, 76, 81):
            ch = celesta_note(midi_to_hz(m_note), 3.0, 0.32)
            ln = min(n, len(ch))
            L[:ln] += ch[:ln] * 0.72
            R[:ln] += ch[:ln] * 0.72
    gain = (0.72, 0.85, 1.00)[ring_idx]
    return (L * gain).astype(np.float32), (R * gain).astype(np.float32)


def add_stereo(buf_l: np.ndarray, buf_r: np.ndarray, sig: np.ndarray, t_s: float, pan: float = 0.5, gain: float = 1.0):
    i0 = int(round(t_s * SR))
    if i0 < 0 or i0 >= len(buf_l):
        return
    ln = min(len(sig), len(buf_l) - i0)
    gl = math.cos(pan * 0.5 * math.pi) * gain
    gr = math.sin(pan * 0.5 * math.pi) * gain
    buf_l[i0:i0 + ln] += sig[:ln] * gl
    buf_r[i0:i0 + ln] += sig[:ln] * gr


def render_audio(sim_path: Path, out_wav: Path):
    d = np.load(sim_path)
    dur = float(d["dur"])
    t_sh = d["t_ring_shatter"]
    hit_t, hit_x, hit_vn, hit_gen, hit_cnt, hit_kind = (
        d["hit_t"], d["hit_x"], d["hit_vn"], d["hit_gen"], d["hit_count"], d["hit_kind"]
    )
    n_samp = int(round(dur * SR))
    buf_l = np.zeros(n_samp, dtype=np.float32)
    buf_r = np.zeros(n_samp, dtype=np.float32)
    rng = np.random.default_rng(8833)

    t_breath_start = float(t_sh[2]) - 0.15
    t_breath_end = float(t_sh[2]) - 0.005

    note_idx = 0
    last_note_t = -1.0
    for k in range(len(hit_t)):
        ts = float(hit_t[k])
        kind = int(hit_kind[k])
        if kind < HIT_SHATTER_R0 and t_breath_start <= ts < t_breath_end:
            continue
        pan = float(np.clip(0.5 + 0.36 * float(hit_x[k]), 0.12, 0.88))
        vn = float(np.clip(hit_vn[k] / 2.2, 0.25, 1.0))
        g = int(hit_gen[k])
        cnt = int(hit_cnt[k])

        if kind in (HIT_SHATTER_R0, HIT_SHATTER_R1, HIT_SHATTER_R2):
            rk = kind - HIT_SHATTER_R0
            sl, sr = shatter_burst(rng, rk)
            i0 = int(round(ts * SR))
            ln = min(len(sl), n_samp - i0)
            if ln > 0:
                buf_l[i0:i0 + ln] += sl[:ln]
                buf_r[i0:i0 + ln] += sr[:ln]
            continue

        if kind == HIT_BALL:
            ck = crystal_click(rng, g, vn * 0.42, False)
            add_stereo(buf_l, buf_r, ck, ts, pan, 0.32 if cnt < 40 else 0.18)
            continue

        # Wall / split / milestone
        is_split = kind in (HIT_SPLIT, HIT_MILESTONE)
        ck = crystal_click(rng, g, vn * (0.95 if is_split else 0.65), is_split)
        att = 1.0 if cnt <= 16 else (0.72 if cnt <= 64 else 0.48)
        add_stereo(buf_l, buf_r, ck, ts, pan, att * (0.95 if kind == HIT_MILESTONE else 0.72))

        min_gap = 0.075 if cnt <= 16 else (0.065 if cnt <= 64 else 0.055)
        if is_split and (ts - last_note_t) >= min_gap:
            last_note_t = ts
            mi = SCALE_MIDI[min(len(SCALE_MIDI) - 1, (note_idx % 8) + g)]
            note_idx += 1
            ndur = 0.62 if cnt <= 16 else (0.42 if cnt <= 64 else 0.28)
            add_stereo(buf_l, buf_r, celesta_note(midi_to_hz(mi), ndur, 0.65 * att), ts, pan, 0.85)
        elif kind == HIT_WALL and (ts - last_note_t) >= 0.14 and cnt <= 16:
            last_note_t = ts
            mi = SCALE_MIDI[note_idx % 6]
            note_idx += 1
            add_stereo(buf_l, buf_r, celesta_note(midi_to_hz(mi), 0.55, 0.48), ts, pan, 0.72)

        if kind == HIT_MILESTONE:
            # Deep milestone sub-bloom + octave celesta
            sub_t = np.arange(int(0.45 * SR), dtype=np.float32) / SR
            sub = np.sin(2.0 * math.pi * 65.4 * sub_t) * np.exp(-sub_t * 6.5) * np.minimum(1.0, sub_t / 0.005)
            add_stereo(buf_l, buf_r, sub, ts, 0.5, 0.58)
            add_stereo(buf_l, buf_r, celesta_note(midi_to_hz(SCALE_MIDI[min(len(SCALE_MIDI) - 1, g + 5)]), 1.1, 0.75), ts, 0.5, 0.80)

    # Gentle stereo shimmer reverb + soft clip + 2-pass FFmpeg -14 LUFS loudness mastering
    stereo = np.stack([buf_l, buf_r], axis=1)
    # Clean fade-out last 0.8s
    fade_n = int(0.8 * SR)
    stereo[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
    peak = float(np.max(np.abs(stereo))) + 1e-9
    stereo = np.tanh((stereo / peak) * 1.15) * 0.90

    raw_wav = out_wav.with_suffix(".raw.wav")
    import wave
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)
    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-nostdin", "-y", "-v", "error", "-i", str(raw_wav),
        "-af", "aecho=0.8:0.7:28|52:0.22|0.14,loudnorm=I=-14.0:TP=-1.0:LRA=9.0",
        "-ac", "2", "-ar", str(SR), str(out_wav)
    ], check=True)
    raw_wav.unlink(missing_ok=True)
    print(f"Mastered audio -> {out_wav} ({out_wav.stat().st_size / 1e6:.2f} MB)")


def main():
    sim_p = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("/home/lm1/88lab/double_rings_2d/sim.npz")
    out_w = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/home/lm1/88lab/double_rings_2d/double_rings_2d.wav")
    render_audio(sim_p, out_w)


if __name__ == "__main__":
    main()
