#!/usr/bin/env python3
"""Broadcast-grade audio & score pipeline for AI Historical Documentary Pilot #1:
Alexander the Great — "The Three Wives".

Architecture:
  - Runs DSP, FluidSynth scoring (via 88chimes/lab/studio_audio.py), sidechain
    ducking, and 2-pass linear FFmpeg loudnorm under ~/rifeenv/bin/python.
  - Invokes ~/miniconda3/bin/python with CUDA_VISIBLE_DEVICES="" in a lightweight
    --tts-worker subprocess for CPU-only Kokoro ONNX (and optional edge-tts samples)
    so ZERO GPU VRAM is touched.

Usage:
  CUDA_VISIBLE_DEVICES="" ~/rifeenv/bin/python make_audio.py
  CUDA_VISIBLE_DEVICES="" ~/rifeenv/bin/python make_audio.py --samples
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

# Force CPU-only execution (never touch RTX GPU VRAM!)
os.environ["CUDA_VISIBLE_DEVICES"] = ""

HERE = Path(__file__).resolve().parent
SCRIPT_JSON = HERE / "script.json"
OUT_DIR = Path("/home/lm1/88lab/history_alexander")
WIN_SAMPLES_DIR = Path("/mnt/c/Users/brays/Downloads/HISTORY_VOICE_SAMPLES")

MINICONDA_PY = Path("/home/lm1/miniconda3/bin/python")
RIFE_PY = Path("/home/lm1/rifeenv/bin/python")
KOKORO_DIR = Path("/home/lm1/Hypothetical/models/kokoro")
STUDIO_AUDIO_DIR = Path("/home/lm1/BibleVerseDaily/88chimes/lab")


# ===========================================================================
# TTS WORKER (runs under miniconda3/bin/python on CPU)
# ===========================================================================

def _run_tts_worker_shots(script_path: Path, raw_dir: Path) -> None:
    import numpy as np
    from scipy.io import wavfile
    from kokoro_onnx import Kokoro

    raw_dir.mkdir(parents=True, exist_ok=True)
    for stale in raw_dir.glob("shot_*.wav"):
        stale.unlink()

    spec = json.loads(script_path.read_text())
    vc = spec["voice_config"]
    k = Kokoro(str(KOKORO_DIR / "kokoro-v1.0.onnx"), str(KOKORO_DIR / "voices-v1.0.bin"))

    voice_vec = None
    for vname, weight in vc["blend"].items():
        vec = k.get_voice_style(vname) * float(weight)
        voice_vec = vec if voice_vec is None else (voice_vec + vec)

    speed = float(vc.get("speed", 1.10))
    lang = str(vc.get("lang", "en-gb"))
    sp = float(vc.get("sentence_pause", 0.10))
    cp = float(vc.get("clause_pause", 0.05))

    meta = []
    for shot in spec["shots"]:
        sid = int(shot["id"])
        say = shot.get("say", shot["text"])
        wav, sr = k.create(say, voice=voice_vec, speed=speed, lang=lang, sentence_pause=sp, clause_pause=cp)
        wav = wav.astype(np.float32)
        idx = np.where(np.abs(wav) > 0.008)[0]
        if len(idx):
            s0 = max(0, int(idx[0]) - int(0.015 * sr))
            s1 = min(len(wav), int(idx[-1]) + int(0.035 * sr))
            wav = wav[s0:s1]
        # Clean 6 ms micro-fades on ends
        fn = min(len(wav) // 4, int(0.006 * sr))
        if fn > 1:
            wav[:fn] *= np.linspace(0.0, 1.0, fn, dtype=np.float32)
            wav[-fn:] *= np.linspace(1.0, 0.0, fn, dtype=np.float32)
        out_wav = raw_dir / f"shot_{sid:02d}.wav"
        wavfile.write(str(out_wav), sr, np.clip(wav * 32767.0, -32768, 32767).astype(np.int16))
        meta.append({"id": sid, "sr": int(sr), "speech_s": round(len(wav) / sr, 4), "file": out_wav.name})
        print(f"[tts] shot_{sid:02d}: {len(wav)/sr:.3f}s | {say}", flush=True)

    (raw_dir / "raw_meta.json").write_text(json.dumps(meta, indent=2))


def _run_tts_worker_samples(raw_samples_dir: Path) -> None:
    import numpy as np
    from scipy.io import wavfile
    from kokoro_onnx import Kokoro

    raw_samples_dir.mkdir(parents=True, exist_ok=True)
    sample_text = (
        "Alexander the Great took three wives — two in one afternoon — "
        "and one murdered the other. "
        "In three twenty-seven BC, cliffside rebels laughed: bring winged soldiers."
    )
    k = Kokoro(str(KOKORO_DIR / "kokoro-v1.0.onnx"), str(KOKORO_DIR / "voices-v1.0.bin"))
    mixes = {
        "01_kokoro_bbc_velvet": (
            0.65 * k.get_voice_style("bm_george") + 0.35 * k.get_voice_style("bm_daniel"),
            0.90, "en-gb",
        ),
        "02_kokoro_transatlantic": (
            0.55 * k.get_voice_style("bm_george") + 0.45 * k.get_voice_style("am_michael"),
            0.90, "en-us",
        ),
        "03_kokoro_warm_baritone": (
            0.55 * k.get_voice_style("am_michael")
            + 0.30 * k.get_voice_style("am_fenrir")
            + 0.15 * k.get_voice_style("am_onyx"),
            0.89, "en-us",
        ),
    }
    for name, (vec, spd, lang) in mixes.items():
        wav, sr = k.create(sample_text, voice=vec, speed=spd, lang=lang)
        wavfile.write(str(raw_samples_dir / f"{name}.wav"), sr, np.clip(wav * 32767.0, -32768, 32767).astype(np.int16))
        print(f"[sample-tts] {name}: {len(wav)/sr:.2f}s", flush=True)

    try:
        import edge_tts

        async def _edge():
            for name, voice, rate in [
                ("04_edge_gb_ryan", "en-GB-RyanNeural", "-8%"),
                ("05_edge_us_andrew", "en-US-AndrewMultilingualNeural", "-7%"),
            ]:
                mp3 = raw_samples_dir / f"{name}.mp3"
                wav = raw_samples_dir / f"{name}.wav"
                await edge_tts.Communicate(sample_text, voice, rate=rate).save(str(mp3))
                subprocess.run(
                    ["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ar", "48000", "-ac", "1", "-c:a", "pcm_f32le", str(wav)],
                    check=True,
                )
                mp3.unlink()
                print(f"[sample-tts] {name} ({voice} {rate})", flush=True)

        asyncio.run(_edge())
    except Exception as exc:
        print(f"[sample-tts] edge-tts skipped: {exc}", flush=True)


# ===========================================================================
# DSP, SCORE, FOLEY & BROADCAST MASTERING (runs under rifeenv/bin/python)
# ===========================================================================

def _import_dsp():
    sys.path.insert(0, str(STUDIO_AUDIO_DIR))
    import numpy as np
    import soundfile as sf
    import soxr
    from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt
    import studio_audio as sa
    return np, sf, soxr, butter, fftconvolve, sosfilt, sosfiltfilt, sa


def build_studio_booth_ir(rt60_s: float = 0.38, seed: int = 42):
    """Tiny treated wood-and-wool voiceover booth IR (0.38s) for natural studio intimacy."""
    np, _, _, butter, _, sosfilt, _, sa = _import_dsp()
    SR = sa.SR
    rng = np.random.default_rng(seed)
    n = int(round(rt60_s * 1.3 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    ir = np.zeros((n, 2), dtype=np.float32)

    early = [0.0045, 0.0082, 0.0125, 0.0178, 0.0240]
    for k, dt in enumerate(early):
        il = int(round(dt * SR))
        ir_i = int(round((dt + (0.0009 if k % 2 == 0 else -0.0007)) * SR))
        amp = 0.38 * (0.72 ** k)
        if il < n:
            ir[il, 0] += amp
        if 0 <= ir_i < n:
            ir[ir_i, 1] += amp * 0.92

    noise = rng.standard_normal((n, 2)).astype(np.float32)
    lo = sosfilt(butter(2, 1200.0, "low", fs=SR, output="sos"), noise, axis=0)
    hi = sosfilt(butter(2, (1200.0, 5200.0), "band", fs=SR, output="sos"), noise, axis=0)
    k_lo = 6.907755 / rt60_s
    k_hi = 6.907755 / (rt60_s * 0.65)
    bloom = 1.0 - np.exp(-t / 0.008)
    ir += (lo * np.exp(-k_lo * t)[:, None] * 0.85 + hi * np.exp(-k_hi * t)[:, None] * 0.55) * bloom[:, None]
    ir = sosfilt(butter(2, (220.0, 5800.0), "band", fs=SR, output="sos"), ir, axis=0).astype(np.float32)
    ir /= np.sqrt(np.sum(ir ** 2, axis=0))[None, :] + 1e-12
    return ir


def velvet_documentary_voice_chain(dry_mono_48k, booth_ir):
    """Velvet Documentary Voice Chain (zero nonlinear bass exciter / phone_bass_warmth=0.0):
      1) 80 Hz 4th-order zero-phase HPF
      2) +2.0 dB @ 135 Hz chest warmth
      3) -2.0 dB @ 310 Hz de-box
      4) +1.0 dB @ 2.4 kHz clarity
      5) -1.2 dB @ 3.8 kHz anti-vocoder smooth
      6) -2.0 dB ribbon high-shelf @ 8.5 kHz
      7) FFmpeg gentle de-esser
      8) Gentle optical vocal glue (2:1, 22 ms atk / 170 ms rel)
      9) Tiny 0.38s studio-booth IR @ -29 dB
    """
    np, sf, _, butter, fftconvolve, sosfilt, sosfiltfilt, sa = _import_dsp()
    SR = sa.SR
    y = dry_mono_48k.astype(np.float32)

    # 1) 80 Hz HPF
    y = sosfiltfilt(butter(4, 80.0, "high", fs=SR, output="sos"), y).astype(np.float32)

    # 2-6) Velvet ribbon-mic EQ stack
    sos_eq = np.vstack([
        sa._biquad_peaking(135.0, +2.0, q=0.9),
        sa._biquad_peaking(310.0, -2.0, q=1.2),
        sa._biquad_peaking(2400.0, +1.0, q=1.0),
        sa._biquad_peaking(3800.0, -1.2, q=1.3),
        sa._biquad_highshelf(8500.0, -2.0, slope=0.75),
    ])
    y = sosfilt(sos_eq, y).astype(np.float32)

    # 7) FFmpeg musical de-esser
    with tempfile.TemporaryDirectory() as td:
        w_in = Path(td) / "v_in.wav"
        w_out = Path(td) / "v_out.wav"
        sf.write(str(w_in), y, SR, subtype="FLOAT")
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-i", str(w_in),
            "-af", "deesser=i=0.22:m=0.45:f=0.55:s=o",
            "-ar", str(SR), "-c:a", "pcm_f32le", str(w_out),
        ], check=True)
        y, _ = sf.read(str(w_out), dtype="float32")

    # 8) Gentle opto glue (broadcast vocal smoothing)
    st = np.stack([y, y], axis=1)
    st = sa.StudioMixer._opto_glue(st, threshold_db=-17.0, ratio=2.4, atk_ms=14.0, rel_ms=155.0)

    # 9) Subtle 0.38s studio-booth IR @ -29 dB
    wet_gain = 10.0 ** (-29.0 / 20.0)
    rev_l = fftconvolve(st[:, 0], booth_ir[:, 0], mode="full")[:st.shape[0]]
    rev_r = fftconvolve(st[:, 1], booth_ir[:, 1], mode="full")[:st.shape[0]]
    st = (st + np.stack([rev_l, rev_r], axis=1).astype(np.float32) * wet_gain).astype(np.float32)
    return st


def make_room_air(n_samples: int, level_dbfs: float = -54.0, seed: int = 77):
    """Continuous warm treated-studio room air floor so pauses never drop to dead digital silence."""
    np, _, _, butter, _, sosfilt, _, sa = _import_dsp()
    SR = sa.SR
    rng = np.random.default_rng(seed)
    air = rng.standard_normal((n_samples, 2)).astype(np.float32)
    air = sosfilt(butter(2, (110.0, 2400.0), "band", fs=SR, output="sos"), air, axis=0).astype(np.float32)
    # Soft tilt toward warmth
    air = sosfilt(sa._biquad_highshelf(900.0, -4.0, slope=0.7), air, axis=0).astype(np.float32)
    rms = float(np.sqrt(np.mean(air ** 2))) + 1e-12
    target_lin = 10.0 ** (level_dbfs / 20.0)
    return (air * (target_lin / rms)).astype(np.float32)


# ===========================================================================
# BESPOKE DIEGETIC ERA FOLEY GENERATORS
# ===========================================================================

class EraFoley:
    """Delicate, historically grounded diegetic micro-foley for ancient-world cinema."""

    def __init__(self, seed: int = 327):
        np, _, _, butter, fftconvolve, sosfilt, _, sa = _import_dsp()
        self.np = np
        self.butter = butter
        self.sosfilt = sosfilt
        self.fftconvolve = fftconvolve
        self.sa = sa
        self.SR = sa.SR
        self.rng = np.random.default_rng(seed)
        self.base = sa.FoleySynth(seed=seed)

    def mountain_wind(self, dur_s: float, intensity: float = 0.55):
        """Stereo high-altitude icy alpine wind across Sogdian Rock."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / SR
        raw = self.rng.standard_normal((n, 2)).astype(np.float32)
        # Dual resonant wind layers (low ridge moan + icy high whistle)
        lo = self.sosfilt(self.butter(2, (190.0, 520.0), "band", fs=SR, output="sos"), raw, axis=0)
        hi = self.sosfilt(self.butter(3, (780.0, 1850.0), "band", fs=SR, output="sos"), raw, axis=0)
        gust_l = 0.55 + 0.45 * np.sin(2.0 * math.pi * 0.24 * t + 0.3) * np.sin(2.0 * math.pi * 0.11 * t + 1.1)
        gust_r = 0.55 + 0.45 * np.sin(2.0 * math.pi * 0.21 * t + 1.4) * np.sin(2.0 * math.pi * 0.13 * t + 0.4)
        env = np.minimum(1.0, t / 0.8) * np.minimum(1.0, (dur_s - t) / 1.0)
        env = np.clip(env, 0.0, 1.0)
        sig_l = (lo[:, 0] * 0.85 + hi[:, 0] * 0.42) * gust_l * env
        sig_r = (lo[:, 1] * 0.85 + hi[:, 1] * 0.42) * gust_r * env
        st = np.stack([sig_l, sig_r], axis=1).astype(np.float32)
        peak = float(np.max(np.abs(st))) + 1e-9
        return (st / peak * intensity * 0.26).astype(np.float32)

    def iron_peg_clink(self, pitch_scale: float = 1.0, vel: float = 0.7):
        """Hammered iron tent peg biting into frozen granite rock."""
        np, SR = self.np, self.SR
        n = int(0.45 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        # Inharmonic forged-iron partials
        freqs = [1680.0, 2790.0, 4120.0, 5860.0]
        decays = [11.0, 16.0, 24.0, 36.0]
        amps = [0.85, 0.55, 0.35, 0.18]
        ring = np.zeros(n, dtype=np.float32)
        for f, d, a in zip(freqs, decays, amps):
            ring += a * np.sin(2.0 * math.pi * (f * pitch_scale) * t + self.rng.uniform(0, 6.28)) * np.exp(-t * d)
        # Crisp rock-chip strike transient
        noise = self.rng.standard_normal(n).astype(np.float32)
        strike = self.sosfilt(self.butter(2, (1200.0, 6400.0), "band", fs=SR, output="sos"), noise) * np.exp(-t * 140.0)
        thud = np.sin(2.0 * math.pi * 165.0 * t) * np.exp(-t * 42.0) * 0.45
        sig = (ring * 0.55 + strike * 0.70 + thud * 0.40) * np.minimum(1.0, t / 0.0007)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.42 * vel).astype(np.float32)

    def blade_whisper(self, dur_s: float = 0.55, vel: float = 0.5):
        """Ultra-delicate ceremonial bronze/steel sword slice whisper."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / SR
        raw = self.rng.standard_normal(n).astype(np.float32)
        swish = self.sosfilt(self.butter(2, (1800.0, 5400.0), "band", fs=SR, output="sos"), raw)
        shimmer = np.sin(2.0 * math.pi * (3100.0 - 450.0 * t) * t) * 0.20 * np.exp(-t * 6.0)
        env = np.sin(math.pi * np.clip(t / dur_s, 0.0, 1.0)) ** 1.7
        sig = (swish * 0.65 + shimmer) * env
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.25 * vel).astype(np.float32)

    def golden_pavilion_chime(self, base_hz: float = 587.33, dur_s: float = 2.6, vel: float = 0.55):
        """Warm ancient Persian bronze chime & silk-pavilion shimmer (D5 / A5)."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / SR
        # Warm bronze partials
        partials = [(1.0, 1.0, 1.3), (2.003, 0.42, 2.0), (2.756, 0.24, 2.8), (4.01, 0.12, 4.2)]
        l = np.zeros(n, dtype=np.float32)
        r = np.zeros(n, dtype=np.float32)
        for ratio, amp, dec in partials:
            f = base_hz * ratio
            l += amp * np.sin(2.0 * math.pi * f * t + 0.1) * np.exp(-t * dec)
            r += amp * np.sin(2.0 * math.pi * (f * 1.0018) * t + 0.9) * np.exp(-t * dec)
        atk = 1.0 - np.exp(-t / 0.018)
        st = np.stack([l, r], axis=1) * atk[:, None]
        st = self.sosfilt(self.butter(2, 5200.0, "low", fs=SR, output="sos"), st, axis=0).astype(np.float32)
        peak = float(np.max(np.abs(st))) + 1e-9
        return (st / peak * 0.28 * vel).astype(np.float32)

    def signet_ring_clink(self, vel: float = 0.55):
        """Subtle solid-gold signet ring metallic contact clink."""
        np, SR = self.np, self.SR
        n = int(0.38 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        freqs = [2920.0, 4480.0, 6840.0]
        amps = [0.85, 0.48, 0.22]
        decays = [14.0, 21.0, 32.0]
        sig = np.zeros(n, dtype=np.float32)
        for f, a, d in zip(freqs, amps, decays):
            sig += a * np.sin(2.0 * math.pi * f * t) * np.exp(-t * d)
        sig *= np.minimum(1.0, t / 0.0006)
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.30 * vel).astype(np.float32)

    def oil_lamp_crackle(self, dur_s: float = 4.2, vel: float = 0.55):
        """Intimate ancient olive-oil lamp flame hiss & delicate organic ember pops."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / SR
        # Warm subtle flame flicker bed
        bed = self.rng.standard_normal((n, 2)).astype(np.float32)
        bed = self.sosfilt(self.butter(2, (240.0, 1400.0), "band", fs=SR, output="sos"), bed, axis=0)
        flicker = 0.65 + 0.35 * np.sin(2.0 * math.pi * 4.3 * t) * np.sin(2.0 * math.pi * 1.9 * t + 0.7)
        st = bed * flicker[:, None] * 0.14
        # 18 delicate organic oil pops across the shot
        n_pops = max(8, int(dur_s * 4.5))
        for _ in range(n_pops):
            pos = int(self.rng.uniform(0.15, max(0.2, dur_s - 0.15)) * SR)
            pn = int(0.014 * SR)
            if pos + pn >= n:
                continue
            pt = np.arange(pn, dtype=np.float32) / SR
            pop = self.rng.standard_normal(pn).astype(np.float32)
            pop = self.sosfilt(self.butter(2, (1600.0, 6200.0), "band", fs=SR, output="sos"), pop)
            pop *= np.exp(-pt * 340.0) * float(self.rng.uniform(0.35, 1.0))
            pan = float(self.rng.uniform(-0.35, 0.35))
            st[pos:pos + pn, 0] += pop * (0.5 - 0.5 * pan)
            st[pos:pos + pn, 1] += pop * (0.5 + 0.5 * pan)
        env = np.minimum(1.0, t / 0.45) * np.minimum(1.0, (dur_s - t) / 0.55)
        st *= np.clip(env, 0.0, 1.0)[:, None]
        peak = float(np.max(np.abs(st))) + 1e-9
        return (st / peak * 0.24 * vel).astype(np.float32)

    def stone_well_droplet(self, vel: float = 0.85):
        """Haunting single water droplet falling into a deep dark stone palace well with resonant shaft echo."""
        np, SR = self.np, self.SR
        n_drop = int(0.14 * SR)
        t = np.arange(n_drop, dtype=np.float32) / SR
        # Realistic Minnaert bubble rising-pitch chirp (680 Hz -> 1820 Hz)
        f = 680.0 + 1140.0 * (1.0 - np.exp(-t * 38.0))
        drop = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * np.minimum(1.0, t / 0.002) * np.exp(-t * 44.0)
        # Tiny liquid splash crown
        splash = self.sosfilt(
            self.butter(2, (1800.0, 5200.0), "band", fs=SR, output="sos"),
            self.rng.standard_normal(n_drop).astype(np.float32),
        ) * np.exp(-t * 95.0) * 0.35
        dry = (drop * 0.90 + splash).astype(np.float32)

        # Deep cylindrical stone well shaft resonance (early slap echoes + 2.2s dampened tail)
        n_ir = int(2.2 * SR)
        ti = np.arange(n_ir, dtype=np.float32) / SR
        well_ir = np.zeros((n_ir, 2), dtype=np.float32)
        well_ir[0, :] = 1.0
        for k, dt in enumerate([0.055, 0.118, 0.195, 0.285, 0.390, 0.510]):
            idx = int(dt * SR)
            amp = 0.52 * (0.68 ** k)
            well_ir[idx, 0] += amp
            well_ir[min(n_ir - 1, idx + 42), 1] += amp * 0.95
        tail = self.rng.standard_normal((n_ir, 2)).astype(np.float32)
        tail = self.sosfilt(self.butter(2, (340.0, 2400.0), "band", fs=SR, output="sos"), tail, axis=0)
        well_ir += tail * np.exp(-ti * 3.2)[:, None] * 0.22

        wl = self.fftconvolve(dry, well_ir[:, 0], mode="full")[:n_ir]
        wr = self.fftconvolve(dry, well_ir[:, 1], mode="full")[:n_ir]
        st = np.stack([wl, wr], axis=1).astype(np.float32)
        peak = float(np.max(np.abs(st))) + 1e-9
        return (st / peak * 0.46 * vel).astype(np.float32)

    def stone_seal_thud(self, vel: float = 0.70):
        """Distant heavy stone slab sealing the well shaft."""
        np, SR = self.np, self.SR
        n = int(1.35 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        f = 42.0 + 46.0 * np.exp(-t * 14.0)
        sub = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * np.minimum(1.0, t / 0.008) * np.exp(-t * 3.4)
        scrape = self.sosfilt(
            self.butter(2, (140.0, 680.0), "band", fs=SR, output="sos"),
            self.rng.standard_normal(n).astype(np.float32),
        ) * np.minimum(1.0, t / 0.02) * np.exp(-t * 6.5) * 0.45
        sig = (sub * 0.85 + scrape) * vel
        peak = float(np.max(np.abs(sig))) + 1e-9
        return (sig / peak * 0.40 * vel).astype(np.float32)

    def dusk_desert_wind(self, dur_s: float = 4.8, vel: float = 0.40):
        """Warm lonely Babylonian dusk wind dissolving into silence."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / SR
        raw = self.rng.standard_normal((n, 2)).astype(np.float32)
        bed = self.sosfilt(self.butter(2, (160.0, 680.0), "band", fs=SR, output="sos"), raw, axis=0)
        env = np.minimum(1.0, t / 0.9) * np.minimum(1.0, (dur_s - t) / 1.4)
        st = bed * np.clip(env, 0.0, 1.0)[:, None]
        peak = float(np.max(np.abs(st))) + 1e-9
        return (st / peak * 0.18 * vel).astype(np.float32)


# ===========================================================================
# BESPOKE DARK CINEMATIC DOCUMENTARY SCORE COMPOSER (D Minor / D Dorian)
# ===========================================================================

def compose_alexander_score_and_foley(slots: list[dict[str, Any]], total_dur_s: float):
    """Compose a dark, aristocratic, slot-synced cinematic documentary score + diegetic foley
    using MuseScore_General.sf2 via studio_audio.py (Solo Cello GM 42, Warm Strings GM 48,
    Felt Steinway D Piano GM 0, Concert Harp GM 46, Timpani GM 47).
    """
    np, _, _, butter, _, sosfilt, _, sa = _import_dsp()
    SR = sa.SR

    def s_of(shot_id: int) -> dict[str, Any]:
        return slots[shot_id - 1]

    # Collect MIDI note lists: (start_s, dur_s, midi_note, velocity)
    cello: list[tuple[float, float, int, int]] = []
    strings: list[tuple[float, float, int, int]] = []
    piano: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = []
    harp: list[tuple[float, float, int, int]] = []
    timpani: list[tuple[float, float, int, int]] = []

    N = sa.note_name_to_midi

    def add_chord(lst, t0, dur, notes, vel):
        for idx, nm in enumerate(notes):
            # Delicate micro-strum / voice-leading offset for orchestral realism
            lst.append((t0 + idx * 0.014, dur, N(nm), vel))

    # --- SHOT 1: HOOK (Dark regal D minor tension) ---
    s1 = s_of(1)
    t0, t1 = 0.0, s1["end_s"]
    cello.append((0.0, t1 - 0.15, N("D2"), 76))
    cello.append((s1["start_s"] + 1.4, t1 - s1["start_s"] - 1.5, N("A2"), 62))
    add_chord(strings, 0.05, t1 - 0.10, ["D3", "A3", "F4"], 58)
    piano_pedals.append((0.0, 115))
    add_chord(piano, 0.06, 3.2, ["D2", "D3"], 66)
    piano.append((s1["speech_end_s"] - 0.85, 1.4, N("F4"), 52))
    piano.append((s1["speech_end_s"] - 0.12, 1.3, N("E4"), 56))
    timpani.append((0.08, 1.4, N("D2"), 52))

    # --- SHOTS 2–3: SOGDIAN ROCK & 300 CLIMBERS (Icy ascent, climbing Dm -> C/E -> F -> Gm) ---
    s2, s3 = s_of(2), s_of(3)
    d2 = s2["duration_s"]
    d3 = s3["duration_s"]
    # Strings cold hollow fifths climbing
    add_chord(strings, s2["start_s"], d2, ["D3", "A3", "E4"], 54)
    add_chord(strings, s3["start_s"], d3, ["F3", "C4", "A4"], 60)
    # Solo cello rising figure across the frozen cliff
    cello.append((s2["start_s"] + 0.1, d2 * 0.55, N("D3"), 72))
    cello.append((s2["start_s"] + d2 * 0.55, d2 * 0.45, N("E3"), 74))
    cello.append((s3["start_s"], d3 * 0.52, N("F3"), 78))
    cello.append((s3["start_s"] + d3 * 0.52, d3 * 0.48, N("G3"), 80))
    # Subtle steady climbing timpani pulse
    for k in range(5):
        tp = s2["start_s"] + 0.35 + k * ((d2 + d3 - 0.6) / 5.0)
        timpani.append((tp, 0.9, N("D2") if k % 2 == 0 else N("A1"), 46 + k * 4))
    # Felt piano cold sparse notes
    piano_pedals.append((s2["start_s"] - 0.04, 0))
    piano_pedals.append((s2["start_s"] + 0.02, 110))
    piano.append((s2["start_s"] + 0.1, 2.5, N("D2"), 56))
    piano.append((s3["start_s"] + 0.1, 2.5, N("F2"), 58))
    piano.append((s3["start_s"] + d3 * 0.55, 1.8, N("A3"), 50))

    # --- SHOT 4: ROXANA UNVEILED AT DAWN (Warm emotional bloom: BbMaj7 -> F -> C) ---
    s4 = s_of(4)
    d4 = s4["duration_s"]
    add_chord(strings, s4["start_s"], d4 * 0.58, ["Bb2", "F3", "D4", "A4"], 64)
    add_chord(strings, s4["start_s"] + d4 * 0.58, d4 * 0.44, ["C3", "G3", "E4"], 60)
    cello.append((s4["start_s"], d4 * 0.55, N("A3"), 82))
    cello.append((s4["start_s"] + d4 * 0.55, d4 * 0.45, N("G3"), 76))
    # Golden dawn harp arpeggio
    harp_s4 = ["Bb3", "D4", "F4", "A4", "F4", "G4", "E4", "C4"]
    for idx, nm in enumerate(harp_s4):
        harp.append((s4["start_s"] + 0.12 + idx * (d4 / 9.2), 1.8, N(nm), 58 - (idx % 2) * 8))
    piano_pedals.append((s4["start_s"] - 0.04, 0))
    piano_pedals.append((s4["start_s"] + 0.02, 118))
    add_chord(piano, s4["start_s"] + 0.04, d4 * 0.6, ["Bb1", "Bb2", "F3"], 60)

    # --- SHOT 5: FRACTURING EMPIRE (Dm -> Gm/D -> A7sus4 dark tension) ---
    s5 = s_of(5)
    d5 = s5["duration_s"]
    add_chord(strings, s5["start_s"], d5 * 0.55, ["D3", "G3", "Bb3"], 64)
    add_chord(strings, s5["start_s"] + d5 * 0.55, d5 * 0.46, ["A2", "E3", "A3", "D4"], 66)
    cello.append((s5["start_s"], d5 * 0.55, N("D3"), 78))
    cello.append((s5["start_s"] + d5 * 0.55, d5 * 0.45, N("C#3"), 74))
    timpani.append((s5["start_s"] + 0.1, 1.1, N("D2"), 56))
    timpani.append((s5["start_s"] + d5 * 0.52, 1.1, N("A1"), 58))

    # --- SHOTS 6–7: SUSA SILK PAVILION & TWO PERSIAN PRINCESSES (D Phrygian Dominant / Ancient Persian modal shimmer) ---
    s6, s7 = s_of(6), s_of(7)
    d6, d7 = s6["duration_s"], s7["duration_s"]
    add_chord(strings, s6["start_s"], d6, ["D3", "A3", "Eb4", "F#4"], 62)
    add_chord(strings, s7["start_s"], d7 * 0.55, ["Eb3", "Bb3", "G4"], 64)
    add_chord(strings, s7["start_s"] + d7 * 0.55, d7 * 0.47, ["D3", "A3", "F#4"], 66)
    # Regal exotic solo cello cantabile line
    cello.append((s6["start_s"], d6 * 0.45, N("A3"), 80))
    cello.append((s6["start_s"] + d6 * 0.45, d6 * 0.30, N("Bb3"), 82))
    cello.append((s6["start_s"] + d6 * 0.75, d6 * 0.25, N("A3"), 76))
    cello.append((s7["start_s"], d7 * 0.40, N("G3"), 80))
    cello.append((s7["start_s"] + d7 * 0.40, d7 * 0.32, N("F#3"), 82))
    cello.append((s7["start_s"] + d7 * 0.72, d7 * 0.28, N("D3"), 78))
    # Shimmering Persian modal harp runs
    harp_s6 = ["D4", "F#4", "A4", "Bb4", "A4", "F#4", "Eb4", "D4"]
    for idx, nm in enumerate(harp_s6):
        harp.append((s6["start_s"] + 0.10 + idx * (d6 / 9.0), 1.9, N(nm), 60))
    harp_s7 = ["Eb4", "G4", "Bb4", "A4", "F#4", "D4", "A4"]
    for idx, nm in enumerate(harp_s7):
        harp.append((s7["start_s"] + 0.15 + idx * (d7 / 8.2), 1.9, N(nm), 58))
    piano_pedals.append((s6["start_s"] - 0.04, 0))
    piano_pedals.append((s6["start_s"] + 0.02, 115))
    add_chord(piano, s6["start_s"] + 0.05, 3.0, ["D2", "A2"], 62)

    # --- SHOT 8: 10,000 SOLDIERS TOASTING — GRAND EMOTIONAL CREST ---
    s8 = s_of(8)
    d8 = s8["duration_s"]
    add_chord(strings, s8["start_s"], d8 * 0.62, ["Bb2", "F3", "D4", "F4", "A4"], 74)
    add_chord(strings, s8["start_s"] + d8 * 0.62, d8 * 0.40, ["A2", "E3", "A3", "E4", "A4"], 78)
    cello.append((s8["start_s"], d8 * 0.60, N("Bb3"), 88))
    cello.append((s8["start_s"] + d8 * 0.60, d8 * 0.40, N("A3"), 90))
    add_chord(piano, s8["start_s"] + 0.04, 2.8, ["Bb1", "Bb2", "F3"], 70)
    add_chord(piano, s8["start_s"] + d8 * 0.60, 2.2, ["A1", "A2", "E3"], 72)
    timpani.append((s8["start_s"] + 0.05, 1.2, N("Bb1"), 66))
    timpani.append((s8["start_s"] + d8 * 0.58, 1.4, N("A1"), 72))

    # --- SHOT 9: BABYLON FEVER BED (Sudden stark drop — hollow drone & dying heartbeat) ---
    s9 = s_of(9)
    d9 = s9["duration_s"]
    cello.append((s9["start_s"], d9, N("D2"), 76))
    add_chord(strings, s9["start_s"] + 0.2, d9 - 0.2, ["D3", "A3"], 46)
    piano_pedals.append((s9["start_s"] - 0.04, 0))
    piano_pedals.append((s9["start_s"] + 0.02, 118))
    piano.append((s9["start_s"] + 0.15, 2.4, N("A3"), 52))
    piano.append((s9["start_s"] + d9 * 0.46, 2.2, N("Bb3"), 54))
    piano.append((s9["start_s"] + d9 * 0.78, 1.8, N("A3"), 48))
    # Slow double-thump fever heartbeat
    for k in range(3):
        hb = s9["start_s"] + 0.35 + k * 1.25
        if hb < s9["end_s"] - 0.25:
            timpani.append((hb, 0.45, N("D2"), 52))
            timpani.append((hb + 0.28, 0.55, N("D2"), 38))

    # --- SHOT 10: DEATHBED WHISPER — SIGNET RING ("To the strongest") ---
    s10 = s_of(10)
    d10 = s10["duration_s"]
    # Near-breathless stillness: single high felt-piano tone + low D2
    piano_pedals.append((s10["start_s"] - 0.04, 0))
    piano_pedals.append((s10["start_s"] + 0.02, 120))
    piano.append((s10["start_s"] + 0.10, d10, N("D2"), 50))
    piano.append((s10["start_s"] + 0.18, d10, N("A4"), 46))
    # Whispered cello harmonic rising into the post-whisper chill pause
    cello.append((s10["speech_end_s"] - 0.55, 1.4, N("E3"), 62))

    # --- SHOT 11: ROXANA FORGING THE LETTER BY OIL LAMP (Sinister chromatic cello & low harp) ---
    s11 = s_of(11)
    d11 = s11["duration_s"]
    add_chord(strings, s11["start_s"], d11, ["D3", "Eb3", "A3"], 56)
    cello.append((s11["start_s"], d11 * 0.35, N("Eb3"), 76))
    cello.append((s11["start_s"] + d11 * 0.35, d11 * 0.35, N("D3"), 78))
    cello.append((s11["start_s"] + d11 * 0.70, d11 * 0.32, N("C#3"), 80))
    for idx, nm in enumerate(["D3", "A3", "Eb4", "C#4", "A3"]):
        harp.append((s11["start_s"] + 0.20 + idx * (d11 / 5.6), 1.8, N(nm), 54))

    # --- SHOT 12: DARK STONE WELL (Hollow tragic octave & dark bass) ---
    s12 = s_of(12)
    d12 = s12["duration_s"]
    add_chord(strings, s12["start_s"], d12, ["D2", "D3", "D4"], 64)
    cello.append((s12["start_s"], d12 * 0.55, N("D3"), 82))
    cello.append((s12["start_s"] + d12 * 0.55, d12 * 0.45, N("Bb2"), 78))
    piano_pedals.append((s12["start_s"] - 0.04, 0))
    piano_pedals.append((s12["start_s"] + 0.02, 120))
    add_chord(piano, s12["start_s"] + 0.05, 3.0, ["D2", "A2", "F3"], 60)
    timpani.append((s12["start_s"] + d12 * 0.50, 1.5, N("D2"), 62))

    # --- SHOT 13: SILENT RUINS OF BABYLON — HAUNTING CODA ---
    s13 = s_of(13)
    d13 = s13["duration_s"]
    # Lone aching solo cello lament (F3 -> E3 -> D3) over fading felt piano open fifth
    cello.append((s13["start_s"], d13 * 0.32, N("F3"), 78))
    cello.append((s13["start_s"] + d13 * 0.32, d13 * 0.28, N("E3"), 74))
    cello.append((s13["start_s"] + d13 * 0.60, max(1.6, total_dur_s - (s13["start_s"] + d13 * 0.60) - 0.25), N("D3"), 70))
    add_chord(strings, s13["start_s"], max(1.8, total_dur_s - s13["start_s"] - 0.55), ["D3", "A3"], 48)
    piano_pedals.append((s13["start_s"] - 0.04, 0))
    piano_pedals.append((s13["start_s"] + 0.02, 124))
    add_chord(piano, s13["start_s"] + 0.08, 3.6, ["D2", "A2", "D3"], 58)
    piano.append((s13["speech_end_s"] - 0.25, 2.2, N("D4"), 46))
    harp.append((s13["speech_end_s"] + 0.06, 2.0, N("A3"), 44))
    harp.append((s13["speech_end_s"] + 0.28, 2.0, N("D4"), 40))

    print("[score] Rendering FluidSynth stems (Cello GM42, Strings GM48, Felt Piano GM0, Harp GM46, Timpani GM47)...", flush=True)
    stem_cello = sa.render_fluidsynth_stem(cello, total_dur_s + 2.5, program=42, gain=0.72, expression_cc11=114)
    stem_strings = sa.render_fluidsynth_stem(strings, total_dur_s + 2.5, program=48, gain=0.58, expression_cc11=102)
    stem_piano = sa.render_fluidsynth_stem(
        piano, total_dur_s + 2.5, program=0, pedal_events=piano_pedals, gain=0.62, felt_warmth=True, expression_cc11=106
    )
    stem_harp = sa.render_fluidsynth_stem(harp, total_dur_s + 2.5, program=46, gain=0.55, expression_cc11=100)
    stem_timp = sa.render_fluidsynth_stem(timpani, total_dur_s + 2.5, program=47, gain=0.58, expression_cc11=100)

    # Smooth any bright MIDI harshness on strings & cello so the score feels like dark analog cinema
    sos_dark_str = np.vstack([
        sa._biquad_highshelf(3600.0, -4.5, slope=0.7),
        sa._biquad_peaking(2100.0, -2.5, q=0.8),  # carve narrator vocal clarity pocket!
    ])
    stem_strings = sa._apply_sos(stem_strings, sos_dark_str)
    sos_dark_cello = np.vstack([
        sa._biquad_peaking(180.0, +2.0, q=0.9),
        sa._biquad_highshelf(4200.0, -3.5, slope=0.75),
        sa._biquad_peaking(2200.0, -2.2, q=0.9),
    ])
    stem_cello = sa._apply_sos(stem_cello, sos_dark_cello)

    mixer = sa.StudioMixer(duration_s=total_dur_s, tail_s=3.0, loop_wrap=False)
    mixer.add_stem(stem_cello, gain=0.68, reverb_send=0.48)
    mixer.add_stem(stem_strings, gain=0.46, reverb_send=0.62)
    mixer.add_stem(stem_piano, gain=0.52, reverb_send=0.44)
    mixer.add_stem(stem_harp, gain=0.38, reverb_send=0.55)
    mixer.add_stem(stem_timp, gain=0.44, reverb_send=0.35)

    # --- DIEGETIC ERA FOLEY ---
    foley = EraFoley(seed=327)
    # Shot 1: Subtle velvet sub-bloom on "murdered the other"
    mixer.add_event(foley.base.velvet_sub_bloom(73.42, dur_s=2.2, vel=0.55), s1["speech_end_s"] - 0.75, gain=0.36, to_sub=True)

    # Shots 2–3: Icy Sogdian mountain wind + 3 hammered iron tent pegs
    wind_dur = (s3["end_s"] - s2["start_s"]) + 0.6
    mixer.add_event(foley.mountain_wind(wind_dur, intensity=0.60), max(0.0, s2["start_s"] - 0.2), gain=0.48, reverb_send=0.30)
    peg_offsets = [0.65, 1.75, 2.75]
    peg_pans = [-0.32, 0.28, -0.15]
    peg_pitches = [0.96, 1.05, 0.91]
    for off, pan, psc in zip(peg_offsets, peg_pans, peg_pitches):
        if off < s3["duration_s"]:
            mixer.add_event(foley.iron_peg_clink(pitch_scale=psc, vel=0.65), s3["start_s"] + off, gain=0.28, pan=pan, reverb_send=0.55)

    # Shot 4: Delicate sword-slice whisper near "cutting bread with his sword"
    mixer.add_event(foley.blade_whisper(0.55, vel=0.55), s4["speech_end_s"] - 1.15, gain=0.30, pan=0.18, reverb_send=0.42)

    # Shots 6–8: Golden Persian pavilion chime & warm brass bridge shimmer
    mixer.add_event(foley.golden_pavilion_chime(587.33, dur_s=2.8, vel=0.60), s6["start_s"] + 0.25, gain=0.34, pan=-0.12, reverb_send=0.65)
    mixer.add_event(foley.base.brass_bridge_shimmer(440.0, dur_s=2.2, vel=0.48), s7["start_s"] + 0.45, gain=0.28, reverb_send=0.60)
    mixer.add_event(foley.golden_pavilion_chime(440.0, dur_s=2.4, vel=0.52), s8["start_s"] + 0.20, gain=0.26, pan=0.22, reverb_send=0.60)

    # Shot 10: Delicate gold signet ring clink
    mixer.add_event(foley.signet_ring_clink(vel=0.55), s10["start_s"] + 1.05, gain=0.26, pan=0.10, reverb_send=0.50)

    # Shot 11: Crackling olive-oil lamp while Roxana forges the royal seal
    mixer.add_event(foley.oil_lamp_crackle(s11["duration_s"] + 0.3, vel=0.65), s11["start_s"], gain=0.46, reverb_send=0.18)

    # Shot 12: Haunting stone well droplet + distant heavy stone seal thud
    mixer.add_event(foley.stone_well_droplet(vel=0.90), s12["speech_end_s"] - 0.45, gain=0.52, pan=0.05, reverb_send=0.45)
    mixer.add_event(foley.stone_seal_thud(vel=0.72), s12["speech_end_s"] - 0.90, gain=0.38, to_sub=False, reverb_send=0.35)
    mixer.add_event(foley.base.velvet_sub_bloom(73.42, dur_s=2.0, vel=0.50), s12["speech_end_s"] - 0.85, gain=0.34, to_sub=True)

    # Shot 13: Lonely Babylonian dusk breeze fading to silence
    mixer.add_event(foley.dusk_desert_wind(s13["duration_s"], vel=0.45), s13["start_s"], gain=0.34, reverb_send=0.35)

    # Render Abbey Road pre-delayed midnight hall convolution reverb for score + foley
    rev = mixer.render_reverb(preset="midnight_hall", rt60_s=2.7, predelay_ms=28.0, wet_gain=0.48)
    # Gentle M/S stereo widening (1.24x side) on orchestral reverb return only, wrapping cinema-wide around centered narrator
    mid_r = 0.5 * (rev[:, 0] + rev[:, 1])
    side_r = 0.5 * (rev[:, 0] - rev[:, 1]) * 1.24
    rev = np.stack([mid_r + side_r, mid_r - side_r], axis=1)
    score = (mixer.dry + rev + mixer.sub)[: mixer.n_main].astype(np.float32)

    # Clean 35 Hz HPF + mono-bass <120 Hz + subtle mobile warmth ONLY on score (never on voice!)
    score = sa._apply_sos(score, butter(4, 35.0, "high", fs=SR, output="sos"), zero_phase=True)
    lo = sa._apply_sos(score, butter(4, 120.0, "low", fs=SR, output="sos"), zero_phase=True)
    hi = score - lo
    lo_m = 0.5 * (lo[:, 0] + lo[:, 1])
    lo = np.stack([lo_m, lo_m], axis=1)
    # Subtle bass harmonic warmth on score only (0.14) so cello/timpani read on phone speakers
    sos_sub = butter(3, (52.0, 175.0), "band", fs=SR, output="sos")
    bb = sa._apply_sos(lo, sos_sub, zero_phase=True)
    b_rms = float(np.sqrt(np.mean(bb ** 2))) + 1e-9
    nb = bb / (b_rms * 3.5)
    harm = np.tanh(nb * 1.35) + 0.22 * (nb ** 2)
    harm -= np.mean(harm, axis=0, keepdims=True)
    harm = sa._apply_sos(harm.astype(np.float32), butter(2, (125.0, 360.0), "band", fs=SR, output="sos"), zero_phase=True)
    h_rms = float(np.sqrt(np.mean(harm ** 2))) + 1e-9
    score = (lo + hi + harm * (b_rms / h_rms) * 0.14).astype(np.float32)

    # Smooth musical ending fade over last 0.85s
    fn = min(score.shape[0], int(round(0.85 * SR)))
    if fn > 1:
        t_f = np.linspace(0.0, 0.5 * math.pi, fn, dtype=np.float32)
        score[-fn:] *= (np.cos(t_f) ** 2)[:, None]

    # Gentle bus glue on score
    score = sa.StudioMixer._opto_glue(score, threshold_db=-14.0, ratio=2.0, atk_ms=30.0, rel_ms=220.0)
    return score


def apply_lookahead_sidechain(
    score_st,
    dry_voice_mono,
    lookahead_ms: float = 25.0,
    under_voice_db: float = -24.0,
    in_pause_db: float = -15.5,
    atk_ms: float = 35.0,
    rel_ms: float = 290.0,
):
    """25 ms lookahead broadcast sidechain ducker:
    Calibrates score so it sits cleanly at `under_voice_db` (-24 dB) relative to active voice RMS
    while speaking, and swells smoothly up to `in_pause_db` (-15.5 dB) during dramatic pauses & coda.
    """
    np, _, _, _, _, _, _, sa = _import_dsp()
    SR = sa.SR
    n = min(score_st.shape[0], dry_voice_mono.shape[0])
    score_st = score_st[:n]
    v = dry_voice_mono[:n].astype(np.float32)

    # Measure active voice RMS (top 70% energy frames) and score RMS
    block = int(round(0.005 * SR))  # 5 ms control blocks
    n_blk = (n + block - 1) // block
    pad = n_blk * block - n
    vp = np.concatenate([v, np.zeros(pad, np.float32)]) if pad else v
    v_blk = np.sqrt(np.mean(vp.reshape(n_blk, block) ** 2, axis=1)) + 1e-9

    active_thresh = float(np.percentile(v_blk, 75)) * 0.18
    active_mask = v_blk > active_thresh
    voice_rms = float(np.sqrt(np.mean(v_blk[active_mask] ** 2))) if np.any(active_mask) else float(np.sqrt(np.mean(v_blk ** 2)))
    score_rms = float(np.sqrt(np.mean(score_st ** 2))) + 1e-9

    # Normalize score to match voice_rms, then apply pause level + ducking curve
    base_gain = (voice_rms / score_rms) * (10.0 ** (in_pause_db / 20.0))
    duck_depth_db = under_voice_db - in_pause_db  # e.g. -24.0 - (-15.5) = -8.5 dB extra duck under voice

    # Smooth binary-ish voice activity detector shifted 25 ms earlier (lookahead!)
    vad = np.clip((v_blk - active_thresh * 0.45) / (active_thresh * 1.4 + 1e-9), 0.0, 1.0)
    la_blks = max(1, int(round(lookahead_ms / 5.0)))
    vad_la = np.concatenate([vad[la_blks:], np.zeros(la_blks, dtype=np.float32)])

    a_atk = math.exp(-block / (atk_ms * 0.001 * SR))
    a_rel = math.exp(-block / (rel_ms * 0.001 * SR))
    env = np.empty(n_blk, dtype=np.float32)
    cur = 0.0
    for i in range(n_blk):
        x = float(vad_la[i])
        if x > cur:
            cur = a_atk * cur + (1.0 - a_atk) * x
        else:
            cur = a_rel * cur + (1.0 - a_rel) * x
        env[i] = cur

    gain_db = env * duck_depth_db
    gain_lin_blk = (10.0 ** (gain_db / 20.0)).astype(np.float32) * base_gain
    gain_full = np.interp(np.arange(n), np.arange(n_blk) * block, gain_lin_blk).astype(np.float32)
    return (score_st * gain_full[:, None]).astype(np.float32)


def two_pass_linear_loudnorm(stereo_48k, out_wav: Path, target_lufs: float = -14.0, true_peak_db: float = -1.0, target_lra: float = 9.0) -> dict[str, Any]:
    np, sf, _, butter, _, _, _, sa = _import_dsp()
    SR = sa.SR
    y = stereo_48k.astype(np.float32)
    # Clean sub-rumble HPF @ 35 Hz
    y = sa._apply_sos(y, butter(4, 35.0, "high", fs=SR, output="sos"), zero_phase=True)
    # Transparent broadcast peak-tamer on isolated consonant spikes so crest factor stays <= 12 dB
    # and 2-pass FFmpeg loudnorm stays 100% LINEAR (zero dynamic pumping!)
    rms_active = float(np.sqrt(np.mean(y[np.abs(y) > np.percentile(np.abs(y), 55)] ** 2))) + 1e-12
    # Target crest factor ~ 10.5 dB peak-to-active-RMS via soft knee above 0.72 * ceil
    ceil = rms_active * (10.0 ** (10.5 / 20.0))
    knee = ceil * 0.72
    mag = np.abs(y)
    over = np.maximum(0.0, mag - knee)
    soft_mag = np.where(mag > knee, knee + (ceil - knee) * np.tanh(over / (ceil - knee + 1e-12)), mag)
    y = (np.sign(y) * soft_mag).astype(np.float32)
    peak = float(np.max(np.abs(y))) + 1e-12
    y = (y * (0.82 / peak)).astype(np.float32)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        raw = Path(td) / "pre_norm.wav"
        sf.write(str(raw), y, SR, subtype="PCM_24")
        p1 = subprocess.run([
            "ffmpeg", "-hide_banner", "-nostats", "-i", str(raw),
            "-af", f"loudnorm=I={target_lufs}:TP={true_peak_db}:LRA={target_lra}:print_format=json",
            "-f", "null", "-",
        ], capture_output=True, text=True, check=True)
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
        if not m:
            raise RuntimeError(f"loudnorm pass 1 failed:\n{p1.stderr[-600:]}")
        st = json.loads(m.group(0))

        ln = (
            f"loudnorm=I={target_lufs}:TP={true_peak_db}:LRA={target_lra}:"
            f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
            f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
            f"offset={st['target_offset']}:linear=true:print_format=json"
        )
        p2 = subprocess.run([
            "ffmpeg", "-hide_banner", "-nostats", "-y", "-i", str(raw),
            "-af", ln, "-ar", str(SR), "-c:a", "pcm_s24le", str(out_wav),
        ], capture_output=True, text=True, check=True)
        m2 = re.search(r"\{[^{}]*\"output_i\"[^{}]*\}", p2.stderr, re.S)
        out_st = json.loads(m2.group(0)) if m2 else {}

    final_y, _ = sf.read(str(out_wav), always_2d=True, dtype="float32")
    l_ch, r_ch = final_y[:, 0], final_y[:, 1]
    corr = float(np.dot(l_ch, r_ch) / (np.linalg.norm(l_ch) * np.linalg.norm(r_ch) + 1e-12))
    qa = {
        "duration_s": round(final_y.shape[0] / SR, 3),
        "output_i_lufs": float(out_st.get("output_i", target_lufs)),
        "output_tp_db": float(out_st.get("output_tp", true_peak_db)),
        "output_lra": float(out_st.get("output_lra", 0.0)),
        "norm_type": str(out_st.get("normalization_type", "unknown")),
        "stereo_corr": round(corr, 3),
        "peak_dbfs": round(20.0 * math.log10(float(np.max(np.abs(final_y))) + 1e-12), 2),
    }
    return qa


def build_voice_samples() -> None:
    np, sf, soxr, _, _, _, _, sa = _import_dsp()
    SR = sa.SR
    raw_dir = OUT_DIR / "voice_samples" / "raw"
    subprocess.run(
        [str(MINICONDA_PY), __file__, "--tts-worker", "samples", "--raw-dir", str(raw_dir)],
        env={**os.environ, "CUDA_VISIBLE_DEVICES": ""},
        check=True,
    )
    booth_ir = build_studio_booth_ir(0.38)
    WIN_SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    out_local = OUT_DIR / "voice_samples"
    out_local.mkdir(parents=True, exist_ok=True)

    for wav_p in sorted(raw_dir.glob("*.wav")):
        y, sr = sf.read(str(wav_p), dtype="float32")
        if y.ndim > 1:
            y = y.mean(axis=1)
        if sr != SR:
            y = soxr.resample(y, sr, SR, quality="VHQ").astype(np.float32)
        y = np.concatenate([np.zeros(int(0.12 * SR), np.float32), y, np.zeros(int(0.30 * SR), np.float32)])
        st = velvet_documentary_voice_chain(y, booth_ir)
        air = make_room_air(st.shape[0], level_dbfs=-54.0, seed=77)
        tmp_wav = out_local / f"{wav_p.stem}.wav"
        qa = two_pass_linear_loudnorm(st, tmp_wav, target_lufs=-14.0, true_peak_db=-1.0, target_lra=9.0)
        # Add exact -54 dBFS warm room air after normalization
        norm_y, _ = sf.read(str(tmp_wav), always_2d=True, dtype="float32")
        final = np.clip(norm_y + air[:norm_y.shape[0]], -0.98, 0.98).astype(np.float32)
        sf.write(str(tmp_wav), final, SR, subtype="PCM_24")
        mp3_local = out_local / f"{wav_p.stem}.mp3"
        mp3_win = WIN_SAMPLES_DIR / f"{wav_p.stem}.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp_wav), "-c:a", "libmp3lame", "-b:a", "192k", str(mp3_local)], check=True)
        subprocess.run(["cp", str(mp3_local), str(mp3_win)], check=True)
        print(f"[sample] {wav_p.stem}: {qa['duration_s']:.2f}s | {qa['output_i_lufs']:.2f} LUFS ({qa['norm_type']}) -> {mp3_win}", flush=True)


def build_master() -> None:
    np, sf, soxr, _, _, _, _, sa = _import_dsp()
    SR = sa.SR
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    raw_dir = OUT_DIR / "raw_shots"

    # 1) Synthesize all 13 shots via CPU-only Kokoro ONNX under miniconda3
    subprocess.run(
        [str(MINICONDA_PY), __file__, "--tts-worker", "shots", "--raw-dir", str(raw_dir)],
        env={**os.environ, "CUDA_VISIBLE_DEVICES": ""},
        check=True,
    )

    spec = json.loads(SCRIPT_JSON.read_text())
    vc = spec["voice_config"]
    am = spec["audio_mastering"]
    lead_in_s = float(vc.get("lead_in_s", 0.22))

    # 2) Resample shots cleanly to 48 kHz and assemble exact continuous timeline + slots
    clips_48k = []
    slots: list[dict[str, Any]] = []
    cursor_s = 0.0
    parts = []
    if lead_in_s > 0:
        parts.append(np.zeros(int(round(lead_in_s * SR)), dtype=np.float32))
        cursor_s = lead_in_s

    for idx, shot in enumerate(spec["shots"]):
        sid = int(shot["id"])
        w, sr = sf.read(str(raw_dir / f"shot_{sid:02d}.wav"), dtype="float32")
        if w.ndim > 1:
            w = w.mean(axis=1)
        if sr != SR:
            w = soxr.resample(w, sr, SR, quality="VHQ").astype(np.float32)

        speech_s = len(w) / SR
        pause_s = float(shot["post_pause_s"])
        shot_start = 0.0 if idx == 0 else cursor_s
        speech_start = cursor_s
        speech_end = speech_start + speech_s
        shot_end = speech_end + pause_s
        slot_dur = shot_end - shot_start

        # Recommend exact Google Flow Omni 1.2 Flash clip length (3s vs 4s) assuming ~0.15s head offset
        usable_3s = 3.0 - 0.15 - 0.05
        usable_4s = 4.0 - 0.15 - 0.05
        if slot_dur <= 3.70:
            rec_flow = "3s"
            est_stretch = round(max(1.0, (slot_dur + 0.28) / usable_3s), 2)
        else:
            rec_flow = "4s"
            est_stretch = round(max(1.0, (slot_dur + 0.28) / usable_4s), 2)

        slots.append({
            "id": sid,
            "slug": shot["slug"],
            "scene": shot["scene"],
            "text": shot["text"],
            "start_s": round(shot_start, 3),
            "speech_start_s": round(speech_start, 3),
            "speech_end_s": round(speech_end, 3),
            "end_s": round(shot_end, 3),
            "duration_s": round(slot_dur, 3),
            "speech_s": round(speech_s, 3),
            "post_pause_s": round(pause_s, 3),
            "recommended_flow_clip": rec_flow,
            "est_rife_stretch_with_xfade": est_stretch,
        })
        parts.append(w)
        parts.append(np.zeros(int(round(pause_s * SR)), dtype=np.float32))
        cursor_s = shot_end
        clips_48k.append(w)

    dry_voice = np.concatenate(parts).astype(np.float32)
    total_dur_s = len(dry_voice) / SR

    # Save clean 48 kHz dry voice for Whisper word-level alignment
    dry_wav_path = OUT_DIR / "voice_dry.wav"
    sf.write(str(dry_wav_path), dry_voice, SR, subtype="PCM_24")

    # 3) Apply Velvet Documentary Voice Chain (phone_bass_warmth = 0.0 on voice!)
    print("[dsp] Applying Velvet Documentary Voice Chain...", flush=True)
    booth_ir = build_studio_booth_ir(0.38, seed=42)
    velvet_voice = velvet_documentary_voice_chain(dry_voice, booth_ir)

    # 4) Compose dark cinematic documentary score + diegetic era foley
    score_st = compose_alexander_score_and_foley(slots, total_dur_s)

    # 5) 25 ms lookahead sidechain ducking (-24 dB under active voice, swelling cleanly into pauses)
    print("[mix] Applying 25 ms lookahead sidechain ducking (-24 dB under voice -> -15.5 dB pauses)...", flush=True)
    ducked_score = apply_lookahead_sidechain(
        score_st,
        dry_voice,
        lookahead_ms=float(am.get("sidechain_lookahead_ms", 25.0)),
        under_voice_db=float(am.get("music_under_voice_db", -24.0)),
        in_pause_db=float(am.get("music_in_pause_db", -15.5)),
    )

    n_min = min(velvet_voice.shape[0], ducked_score.shape[0])
    combined = (velvet_voice[:n_min] + ducked_score[:n_min]).astype(np.float32)

    # 6) Broadcast 2-pass linear mastering (-14.0 LUFS / -1.0 dBTP)
    master_wav = OUT_DIR / "alexander_master.wav"
    qa = two_pass_linear_loudnorm(
        combined,
        master_wav,
        target_lufs=float(am.get("target_lufs", -14.0)),
        true_peak_db=float(am.get("true_peak_db", -1.0)),
        target_lra=float(am.get("target_lra", 9.0)),
    )

    # Add exact -54 dBFS continuous studio room air floor post-norm so pauses breathe effortlessly
    norm_master, _ = sf.read(str(master_wav), always_2d=True, dtype="float32")
    room_air = make_room_air(norm_master.shape[0], level_dbfs=-54.0, seed=77)
    # Fade room air smoothly at final 0.35s so ending reaches true zero
    afn = min(room_air.shape[0], int(round(0.35 * SR)))
    room_air[-afn:] *= np.linspace(1.0, 0.0, afn, dtype=np.float32)[:, None]
    final_master = np.clip(norm_master + room_air, -0.99, 0.99).astype(np.float32)
    sf.write(str(master_wav), final_master, SR, subtype="PCM_24")

    # Export preview MP3 for quick listening QA
    preview_mp3 = OUT_DIR / "alexander_master_preview.mp3"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(master_wav), "-c:a", "libmp3lame", "-b:a", "192k", str(preview_mp3)],
        check=True,
    )

    # Write slots.json and update script.json with computed timeline + QA stats
    slots_payload = {
        "episode_id": spec["episode_id"],
        "selected_voice": vc["selected_voice"],
        "total_duration_s": round(total_dur_s, 3),
        "master_wav": str(master_wav),
        "master_preview_mp3": str(preview_mp3),
        "voice_dry_wav": str(dry_wav_path),
        "master_qa": qa,
        "slots": slots,
    }
    slots_path = OUT_DIR / "slots.json"
    slots_path.write_text(json.dumps(slots_payload, indent=2, ensure_ascii=False))

    spec["computed_timeline"] = {
        "total_duration_s": round(total_dur_s, 3),
        "master_qa": qa,
        "slots": slots,
    }
    SCRIPT_JSON.write_text(json.dumps(spec, indent=2, ensure_ascii=False))

    print("\n=== ALEXANDER MASTER AUDIO QA ===", flush=True)
    print(
        f"Master: {master_wav} ({qa['duration_s']:.3f}s)\n"
        f"LUFS: {qa['output_i_lufs']:.2f} | True Peak: {qa['output_tp_db']:.2f} dBTP | "
        f"LRA: {qa['output_lra']:.2f} LU | Norm: {qa['norm_type']} | "
        f"L/R corr: {qa['stereo_corr']:+.3f} | Peak: {qa['peak_dbfs']:.2f} dBFS",
        flush=True,
    )
    print("\n=== 13-SHOT TIMING MAP (slots.json) ===", flush=True)
    for sl in slots:
        print(
            f"  Shot {sl['id']:02d} [{sl['start_s']:5.2f} -> {sl['end_s']:5.2f}] "
            f"slot={sl['duration_s']:.2f}s (speech={sl['speech_s']:.2f}s, pause={sl['post_pause_s']:.2f}s) "
            f"| Flow {sl['recommended_flow_clip']} (est RIFE x{sl['est_rife_stretch_with_xfade']:.2f}) | {sl['slug']}",
            flush=True,
        )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", action="store_true", help="Regenerate 5 voice comparison samples to Downloads/HISTORY_VOICE_SAMPLES")
    ap.add_argument("--tts-worker", choices=["shots", "samples"], default=None, help=argparse.SUPPRESS)
    ap.add_argument("--raw-dir", default=None, help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.tts_worker == "shots":
        _run_tts_worker_shots(SCRIPT_JSON, Path(args.raw_dir))
        return
    if args.tts_worker == "samples":
        _run_tts_worker_samples(Path(args.raw_dir))
        return

    # Ensure DSP stage runs under rifeenv
    if Path(sys.executable).resolve() != RIFE_PY.resolve():
        cmd = [str(RIFE_PY), __file__] + (["--samples"] if args.samples else [])
        subprocess.run(cmd, env={**os.environ, "CUDA_VISIBLE_DEVICES": ""}, check=True)
        return

    if args.samples:
        build_voice_samples()
    else:
        build_master()


if __name__ == "__main__":
    main()
