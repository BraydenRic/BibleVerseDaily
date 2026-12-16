#!/usr/bin/env python3
"""Broadcast-grade expressive narration, atmospheric score/foley & mastering pipeline
for History Pilot v2: "The Forged Seal of Babylon" (Babylon, June 323 BCE).

Architecture:
  - Voice Engine (--gen-voice / --reroll): Runs ChatterboxTTS on CUDA under
    /home/lm1/chatterboxenv/bin/python cloning anchor_bbc_velvet.wav with per-act
    exaggeration/cfg_weight, normalized spoken text, and Shot 11 split-beat dread.
    Releases GPU VRAM cleanly upon exit.
  - Score, Foley & Broadcast Mastering (--mix): Runs strictly CPU-only under
    /home/lm1/rifeenv/bin/python (CUDA_VISIBLE_DEVICES="") using MuseScore_General.sf2
    FluidSynth stems (Solo Cello, Contrabass Drone, Breathy Persian Duduk-inspired
    Woodwind, Shadow Strings, Felt Piano, Muted Timpani), bespoke Babylonian diegetic
    foley, 25ms-lookahead broadcast sidechain ducking (-23.5 dB under voice -> -14.5 dB
    in dramatic pauses, plus dead-silence cut on Shot 11), and 2-pass linear FFmpeg
    loudnorm (-14.0 LUFS / -1.0 dBTP / LRA 10).

Outputs in /home/lm1/88lab/history_alexander_v2/:
  - raw_shots/shot_01.wav .. shot_14.wav (+ raw_meta.json)
  - voice_dry.wav (48 kHz mono 24-bit) & voice_dry_qa.mp3 (for ear QA)
  - babylon_master.wav (48 kHz stereo 24-bit)
  - babylon_master_preview.mp3 (320 kbps)
  - slots.json (exact measured timeline & shot markers)

Usage:
  ~/rifeenv/bin/python make_audio.py --gen-voice
  ~/rifeenv/bin/python make_audio.py --reroll 5 10
  CUDA_VISIBLE_DEVICES="" ~/rifeenv/bin/python make_audio.py --mix
"""
from __future__ import annotations

import argparse
import gc
import json
import math
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
SCRIPT_JSON = HERE / "script.json"
OUT_DIR = Path("/home/lm1/88lab/history_alexander_v2")
RAW_DIR = OUT_DIR / "raw_shots"
VOICE_ANCHOR = Path("/home/lm1/88lab/history_v2_voices/voice_refs/anchor_bbc_velvet.wav")

CHATTERBOX_PY = Path("/home/lm1/chatterboxenv/bin/python")
RIFE_PY = Path("/home/lm1/rifeenv/bin/python")
STUDIO_AUDIO_DIR = Path("/home/lm1/BibleVerseDaily/88chimes/lab")


# ===========================================================================
# PER-SHOT EXPRESSIVE CHATTERBOX DIRECTING PLAN
# (Edit text/seed/exag/cfg here when re-rolling any shot during Ear QA!)
# ===========================================================================

VOICE_PLAN: dict[int, dict[str, Any]] = {
    1: {
        "text": "Babylon, June, three twenty-three B.C. Alexander is dead at thirty-two.",
        "exaggeration": 0.55,
        "cfg_weight": 0.38,
        "seed": 101,
        "gain_db": 0.0,
    },
    2: {
        "text": "No named heir. Just his ring... and a whisper: to the strongest.",
        "exaggeration": 0.50,
        "cfg_weight": 0.35,
        "seed": 202,
        "gain_db": -0.6,
    },
    3: {
        "text": "From Greece to India, his generals circled. Inside these walls, a quieter war began.",
        "exaggeration": 0.55,
        "cfg_weight": 0.38,
        "seed": 303,
        "gain_db": 0.0,
    },
    4: {
        "text": "His Bactrian wife, Roxana, was pregnant — without Persian blood.",
        "exaggeration": 0.50,
        "cfg_weight": 0.35,
        "seed": 404,
        "gain_db": -0.3,
    },
    5: {
        "text": "His other wife Statyra was daughter of Persia's last king.",
        "exaggeration": 0.55,
        "cfg_weight": 0.37,
        "seed": 918,
        "gain_db": 0.0,
    },
    6: {
        "text": "She feared a rival heir. Perdiccas held the ring — and helped her.",
        "exaggeration": 0.48,
        "cfg_weight": 0.36,
        "seed": 606,
        "gain_db": -0.2,
    },
    7: {
        "text": "By lamplight, she wrote a warm letter — in her dead husband's name.",
        "exaggeration": 0.50,
        "cfg_weight": 0.35,
        "seed": 707,
        "gain_db": -0.4,
    },
    8: {
        "text": "Sealed in crimson wax... she summoned Statyra — as if he lived.",
        "exaggeration": 0.50,
        "cfg_weight": 0.35,
        "seed": 815,
        "gain_db": -0.4,
    },
    9: {
        "text": "Statyra broke the familiar seal — trusting a living king.",
        "exaggeration": 0.60,
        "cfg_weight": 0.38,
        "seed": 918,
        "gain_db": 0.0,
    },
    10: {
        "text": "She came by night, with her sister Drypeetis... unguarded.",
        "exaggeration": 0.52,
        "cfg_weight": 0.32,
        "seed": 1024,
        "gain_db": -0.4,
    },
    11: {
        # Split into 2 sentences with a real 0.55s cold silence beat before "No guards moved."
        "parts": [
            {"text": "The courtyard doors swung shut behind them.", "seed": 1101, "gain_db": 0.0},
            {"text": "No guards moved.", "seed": 1102, "gain_db": -0.9},
        ],
        "split_pause_s": 0.55,
        "exaggeration": 0.45,
        "cfg_weight": 0.35,
        "seed": 1101,
        "gain_db": -0.3,
    },
    12: {
        "text": "Before dawn, both were dead — cast down a stone well...",
        "exaggeration": 0.52,
        "cfg_weight": 0.35,
        "seed": 1215,
        "gain_db": -0.3,
    },
    13: {
        "text": "Buried beneath earth, until the courtyard looked untouched.",
        "exaggeration": 0.52,
        "cfg_weight": 0.35,
        "seed": 1321,
        "gain_db": -0.3,
    },
    14: {
        "text": "It didn't fall in battle. His empire rotted in darkness — before its king was buried.",
        "exaggeration": 0.52,
        "cfg_weight": 0.35,
        "seed": 1404,
        "gain_db": 0.0,
    },
}


# ===========================================================================
# CHATTERBOX TTS WORKER (runs under /home/lm1/chatterboxenv/bin/python on CUDA)
# ===========================================================================

def _trim_utterance(wav, sr: int, head_pad_s: float = 0.065, tail_pad_s: float = 0.090):
    import numpy as np

    w = np.asarray(wav, dtype=np.float32).squeeze()
    peak = float(np.max(np.abs(w))) + 1e-12
    # Gentle envelope threshold so soft initial plosives (B, D, H) & trailing releases are NEVER clipped
    win = max(1, int(0.010 * sr))
    rms = np.sqrt(np.convolve(w * w, np.ones(win, dtype=np.float32) / win, mode="same"))
    thresh = max(0.0014, peak * 0.004)
    idx = np.where(rms > thresh)[0]
    if len(idx) > 0:
        s0 = max(0, int(idx[0]) - int(head_pad_s * sr))
        s1 = min(len(w), int(idx[-1]) + int(tail_pad_s * sr))
        w = w[s0:s1].copy()
    # Strip tiny isolated pre-speech breath/click artifact (< 0.035 RMS followed by >= 50ms silence before speech)
    blk = max(1, int(0.010 * sr))
    n_blk = len(w) // blk
    if n_blk > 30:
        b_rms = np.sqrt(np.mean(w[: n_blk * blk].reshape(n_blk, blk) ** 2, axis=1))
        speech_blks = np.where(b_rms > 0.040)[0]
        if len(speech_blks) > 0:
            first_sp = int(speech_blks[0])
            if first_sp >= 12:
                # Walk backward from first strong speech block to find quiet floor (< 0.003)
                q = first_sp
                while q > 0 and b_rms[q - 1] > 0.003:
                    q -= 1
                # If there was a >= 50ms silent gap after a spurious early blip, trim right up to the speech onset!
                if q >= 8 and np.all(b_rms[max(0, q - 5) : q] < 0.003):
                    cut_i = max(0, (q - 2) * blk)
                    w = w[cut_i:].copy()
    # Smooth 10 ms micro-fades on ends
    fn = min(len(w) // 4, int(0.010 * sr))
    if fn > 1:
        w[:fn] *= np.linspace(0.0, 1.0, fn, dtype=np.float32)
        w[-fn:] *= np.linspace(1.0, 0.0, fn, dtype=np.float32)
    return w


def _active_rms(wav, sr: int) -> float:
    import numpy as np

    w = np.asarray(wav, dtype=np.float32)
    blk = max(1, int(0.020 * sr))
    n_blk = len(w) // blk
    if n_blk < 2:
        return float(np.sqrt(np.mean(w * w))) + 1e-9
    b_rms = np.sqrt(np.mean(w[: n_blk * blk].reshape(n_blk, blk) ** 2, axis=1))
    thresh = float(np.percentile(b_rms, 75)) * 0.25
    act = b_rms[b_rms > thresh]
    return float(np.sqrt(np.mean(act ** 2))) + 1e-9 if len(act) else float(np.sqrt(np.mean(b_rms ** 2))) + 1e-9


def _run_chatterbox_worker(shot_ids: list[int], raw_dir: Path, seed_override: int | None = None) -> None:
    import numpy as np
    import soundfile as sf
    import torch
    from chatterbox.tts import ChatterboxTTS

    raw_dir.mkdir(parents=True, exist_ok=True)
    meta_path = raw_dir / "raw_meta.json"
    existing_meta: dict[str, Any] = {}
    if meta_path.exists():
        try:
            for item in json.loads(meta_path.read_text(encoding="utf-8")):
                existing_meta[str(item["id"])] = item
        except Exception:
            pass

    if not VOICE_ANCHOR.exists():
        raise FileNotFoundError(f"Missing voice anchor: {VOICE_ANCHOR}")

    print(f"[chatterbox] Loading ChatterboxTTS on CUDA (anchor={VOICE_ANCHOR.name})...", flush=True)
    t_load = time.time()
    torch.cuda.reset_peak_memory_stats()
    model = ChatterboxTTS.from_pretrained(device="cuda")
    sr = int(model.sr)
    print(f"[chatterbox] Loaded in {time.time() - t_load:.1f}s | sr={sr} | VRAM={torch.cuda.memory_allocated()/1e9:.2f} GB", flush=True)

    def gen_one(text: str, exag: float, cfg: float, seed: int):
        torch.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
        np.random.seed(seed % (2**32 - 1))
        wav = model.generate(
            text,
            audio_prompt_path=str(VOICE_ANCHOR),
            exaggeration=exag,
            cfg_weight=cfg,
        )
        torch.cuda.synchronize()
        return _trim_utterance(wav.squeeze(0).detach().cpu().numpy(), sr)

    try:
        for sid in shot_ids:
            cfg_shot = VOICE_PLAN[sid]
            exag = float(cfg_shot["exaggeration"])
            cfg = float(cfg_shot["cfg_weight"])
            t0 = time.time()

            extra: dict[str, Any] = {}
            if "parts" in cfg_shot:
                parts_cfg = cfg_shot["parts"]
                pause_s = float(cfg_shot.get("split_pause_s", 0.55))
                part_wavs = []
                part_durs = []
                for p_idx, p in enumerate(parts_cfg):
                    p_seed = (seed_override + p_idx) if seed_override is not None else int(p["seed"])
                    pw = gen_one(p["text"], exag, cfg, p_seed)
                    # Gentle internal RMS match between parts, plus subtle gain_db
                    p_rms = _active_rms(pw, sr)
                    target_rms = 10.0 ** ((-18.0 + float(p.get("gain_db", 0.0))) / 20.0)
                    pw = (pw * (target_rms / p_rms)).astype(np.float32)
                    part_wavs.append(pw)
                    part_durs.append(round(len(pw) / sr, 4))
                gap = np.zeros(int(round(pause_s * sr)), dtype=np.float32)
                stitched = []
                for idx_p, pw in enumerate(part_wavs):
                    if idx_p > 0:
                        stitched.append(gap)
                    stitched.append(pw)
                wav_np = np.concatenate(stitched).astype(np.float32)
                extra["part_durs_s"] = part_durs
                extra["split_pause_s"] = pause_s
                used_text = " / ".join(p["text"] for p in parts_cfg)
                used_seed = seed_override if seed_override is not None else int(parts_cfg[0]["seed"])
            else:
                used_seed = seed_override if seed_override is not None else int(cfg_shot["seed"])
                used_text = str(cfg_shot["text"])
                wav_np = gen_one(used_text, exag, cfg, used_seed)

            # Soft safety clip guard before writing float32/24-bit raw shot
            pk = float(np.max(np.abs(wav_np))) + 1e-12
            if pk > 0.95:
                wav_np = (wav_np * (0.95 / pk)).astype(np.float32)

            out_wav = raw_dir / f"shot_{sid:02d}.wav"
            sf.write(str(out_wav), wav_np, sr, subtype="PCM_24")
            dur_s = len(wav_np) / sr
            gen_s = time.time() - t0
            print(
                f"[chatterbox] shot_{sid:02d}: {dur_s:.3f}s (gen {gen_s:.1f}s | exag={exag} cfg={cfg} seed={used_seed}) | {used_text}",
                flush=True,
            )
            existing_meta[str(sid)] = {
                "id": sid,
                "sr": sr,
                "speech_s": round(dur_s, 4),
                "file": out_wav.name,
                "text": used_text,
                "exaggeration": exag,
                "cfg_weight": cfg,
                "seed": used_seed,
                **extra,
            }
    finally:
        vram_peak = torch.cuda.max_memory_allocated() / 1e9
        del model
        gc.collect()
        torch.cuda.empty_cache()
        print(f"[chatterbox] Released GPU VRAM cleanly (peak was {vram_peak:.2f} GB).", flush=True)

    ordered = [existing_meta[str(k)] for k in sorted(int(x) for x in existing_meta)]
    meta_path.write_text(json.dumps(ordered, indent=2, ensure_ascii=False), encoding="utf-8")


# ===========================================================================
# DSP, SCORE, FOLEY & BROADCAST MASTERING (CPU-only under rifeenv/bin/python)
# ===========================================================================

def _import_dsp():
    os.environ["CUDA_VISIBLE_DEVICES"] = ""
    sys.path.insert(0, str(STUDIO_AUDIO_DIR))
    import numpy as np
    import soundfile as sf
    import soxr
    from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt
    import studio_audio as sa
    return np, sf, soxr, butter, fftconvolve, sosfilt, sosfiltfilt, sa


def assemble_voice_dry(write_qa_mp3: bool = True):
    """Assemble all 14 raw Chatterbox shots into 48 kHz voice_dry.wav + exact slots list."""
    np, sf, soxr, _, _, _, _, sa = _import_dsp()
    SR = sa.SR
    spec = json.loads(SCRIPT_JSON.read_text(encoding="utf-8"))
    vc = spec["voice_config"]
    lead_in_s = float(vc.get("lead_in_s", 0.35))

    meta_map: dict[int, dict[str, Any]] = {}
    meta_path = RAW_DIR / "raw_meta.json"
    if meta_path.exists():
        for item in json.loads(meta_path.read_text(encoding="utf-8")):
            meta_map[int(item["id"])] = item

    # Target consistent active RMS (-18.0 dBFS) across shots while preserving subtle director gain nudges
    REF_ACTIVE_RMS = 10.0 ** (-18.0 / 20.0)

    parts = []
    slots: list[dict[str, Any]] = []
    cursor_s = 0.0
    if lead_in_s > 0:
        parts.append(np.zeros(int(round(lead_in_s * SR)), dtype=np.float32))
        cursor_s = lead_in_s

    for idx, shot in enumerate(spec["shots"]):
        sid = int(shot["id"])
        shot_wav = RAW_DIR / f"shot_{sid:02d}.wav"
        if not shot_wav.exists():
            raise FileNotFoundError(f"Missing raw voice shot: {shot_wav}")
        w, sr = sf.read(str(shot_wav), dtype="float32")
        if w.ndim > 1:
            w = w.mean(axis=1)
        if sr != SR:
            w = soxr.resample(w, sr, SR, quality="VHQ").astype(np.float32)

        # Gentle shot-to-shot active-RMS match (keeps voice completely cohesive across all 14 shots)
        blk = int(0.020 * SR)
        n_blk = len(w) // blk
        if n_blk >= 2:
            b_rms = np.sqrt(np.mean(w[: n_blk * blk].reshape(n_blk, blk) ** 2, axis=1))
            thresh = float(np.percentile(b_rms, 75)) * 0.25
            act = b_rms[b_rms > thresh]
            cur_rms = float(np.sqrt(np.mean(act ** 2))) + 1e-9 if len(act) else float(np.sqrt(np.mean(b_rms ** 2))) + 1e-9
        else:
            cur_rms = float(np.sqrt(np.mean(w * w))) + 1e-9

        nudge_db = float(VOICE_PLAN.get(sid, {}).get("gain_db", 0.0))
        target_rms = REF_ACTIVE_RMS * (10.0 ** (nudge_db / 20.0))
        w = (w * (target_rms / cur_rms)).astype(np.float32)

        # Clean micro-fade boundaries
        fn = min(len(w) // 4, int(0.008 * SR))
        if fn > 1:
            w[:fn] *= np.linspace(0.0, 1.0, fn, dtype=np.float32)
            w[-fn:] *= np.linspace(1.0, 0.0, fn, dtype=np.float32)

        speech_s = len(w) / SR
        pause_s = float(shot["post_pause_s"])
        shot_start = 0.0 if idx == 0 else cursor_s
        speech_start = cursor_s
        speech_end = speech_start + speech_s
        shot_end = speech_end + pause_s
        slot_dur = shot_end - shot_start

        flow_len = int(shot.get("flow_len_s", 4))
        usable_flow = max(0.5, flow_len - 0.04 - 0.05)
        est_stretch = round(max(1.0, (slot_dur + 0.28) / usable_flow), 2)

        slot_obj: dict[str, Any] = {
            "id": sid,
            "slug": shot["slug"],
            "scene": shot["scene"],
            "narration_text": shot["narration_text"],
            "text": shot["narration_text"],
            "musical_act": shot.get("musical_act", ""),
            "sfx": shot.get("sfx", []),
            "start_s": round(shot_start, 3),
            "speech_start_s": round(speech_start, 3),
            "speech_end_s": round(speech_end, 3),
            "end_s": round(shot_end, 3),
            "duration_s": round(slot_dur, 3),
            "speech_s": round(speech_s, 3),
            "post_pause_s": round(pause_s, 3),
            "flow_len_s": flow_len,
            "est_rife_stretch_with_xfade": est_stretch,
        }
        m_item = meta_map.get(sid, {})
        if "part_durs_s" in m_item:
            slot_obj["part_durs_s"] = m_item["part_durs_s"]
            slot_obj["split_pause_s"] = m_item.get("split_pause_s", 0.55)
            slot_obj["split_beat_start_s"] = round(speech_start + float(m_item["part_durs_s"][0]), 3)
            slot_obj["split_beat_end_s"] = round(
                speech_start + float(m_item["part_durs_s"][0]) + float(m_item.get("split_pause_s", 0.55)), 3
            )

        slots.append(slot_obj)
        parts.append(w)
        parts.append(np.zeros(int(round(pause_s * SR)), dtype=np.float32))
        cursor_s = shot_end

    dry_voice = np.concatenate(parts).astype(np.float32)
    total_dur_s = len(dry_voice) / SR

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    dry_wav_path = OUT_DIR / "voice_dry.wav"
    sf.write(str(dry_wav_path), dry_voice, SR, subtype="PCM_24")

    if write_qa_mp3:
        qa_mp3 = OUT_DIR / "voice_dry_qa.mp3"
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-i", str(dry_wav_path),
                "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                "-c:a", "libmp3lame", "-b:a", "192k",
                str(qa_mp3),
            ],
            check=True,
        )
        print(f"[voice] Assembled {dry_wav_path} & {qa_mp3} ({total_dur_s:.2f}s across {len(slots)} shots)", flush=True)

    return dry_voice, slots, total_dur_s


def build_studio_booth_ir(rt60_s: float = 0.36, seed: int = 42):
    """Treated wood-and-wool voiceover booth IR (0.36s) for natural studio intimacy."""
    np, _, _, butter, _, sosfilt, _, sa = _import_dsp()
    SR = sa.SR
    rng = np.random.default_rng(seed)
    n = int(round(rt60_s * 1.3 * SR))
    t = np.arange(n, dtype=np.float32) / SR
    ir = np.zeros((n, 2), dtype=np.float32)

    early = [0.0042, 0.0079, 0.0121, 0.0172, 0.0235]
    for k, dt in enumerate(early):
        il = int(round(dt * SR))
        ir_i = int(round((dt + (0.0008 if k % 2 == 0 else -0.0006)) * SR))
        amp = 0.36 * (0.72 ** k)
        if il < n:
            ir[il, 0] += amp
        if 0 <= ir_i < n:
            ir[ir_i, 1] += amp * 0.92

    noise = rng.standard_normal((n, 2)).astype(np.float32)
    lo = sosfilt(butter(2, 1150.0, "low", fs=SR, output="sos"), noise, axis=0)
    hi = sosfilt(butter(2, (1150.0, 5000.0), "band", fs=SR, output="sos"), noise, axis=0)
    k_lo = 6.907755 / rt60_s
    k_hi = 6.907755 / (rt60_s * 0.62)
    bloom = 1.0 - np.exp(-t / 0.008)
    ir += (lo * np.exp(-k_lo * t)[:, None] * 0.85 + hi * np.exp(-k_hi * t)[:, None] * 0.52) * bloom[:, None]
    ir = sosfilt(butter(2, (220.0, 5600.0), "band", fs=SR, output="sos"), ir, axis=0).astype(np.float32)
    ir /= np.sqrt(np.sum(ir ** 2, axis=0))[None, :] + 1e-12
    return ir


def velvet_documentary_voice_chain(dry_mono_48k, booth_ir):
    """Velvet Documentary Voice Chain tuned for Chatterbox BBC Velvet (warm, intimate, zero harshness):
      1) 75 Hz 4th-order zero-phase HPF
      2) +1.8 dB @ 130 Hz warm velvet chest body
      3) -1.8 dB @ 300 Hz de-box
      4) +1.0 dB @ 2.5 kHz articulate storytelling presence
      5) -1.0 dB @ 4.2 kHz smooth neural vocal polish
      6) -1.8 dB ribbon high-shelf @ 8.5 kHz
      7) FFmpeg gentle musical de-esser
      8) Gentle optical vocal glue (2.2:1, 16 ms atk / 165 ms rel)
      9) Subtle 0.36s studio-booth IR @ -30 dB
    """
    np, sf, _, butter, fftconvolve, sosfilt, sosfiltfilt, sa = _import_dsp()
    SR = sa.SR
    y = dry_mono_48k.astype(np.float32)

    y = sosfiltfilt(butter(4, 75.0, "high", fs=SR, output="sos"), y).astype(np.float32)

    sos_eq = np.vstack([
        sa._biquad_peaking(130.0, +1.8, q=0.85),
        sa._biquad_peaking(300.0, -1.8, q=1.2),
        sa._biquad_peaking(2500.0, +1.0, q=1.0),
        sa._biquad_peaking(4200.0, -1.0, q=1.3),
        sa._biquad_highshelf(8500.0, -1.8, slope=0.75),
    ])
    y = sosfilt(sos_eq, y).astype(np.float32)

    with tempfile.TemporaryDirectory() as td:
        w_in = Path(td) / "v_in.wav"
        w_out = Path(td) / "v_out.wav"
        sf.write(str(w_in), y, SR, subtype="FLOAT")
        subprocess.run([
            "ffmpeg", "-v", "error", "-y", "-i", str(w_in),
            "-af", "deesser=i=0.20:m=0.45:f=0.55:s=o",
            "-ar", str(SR), "-c:a", "pcm_f32le", str(w_out),
        ], check=True)
        y, _ = sf.read(str(w_out), dtype="float32")

    st = np.stack([y, y], axis=1)
    st = sa.StudioMixer._opto_glue(st, threshold_db=-17.5, ratio=2.2, atk_ms=16.0, rel_ms=165.0)

    wet_gain = 10.0 ** (-30.0 / 20.0)
    rev_l = fftconvolve(st[:, 0], booth_ir[:, 0], mode="full")[: st.shape[0]]
    rev_r = fftconvolve(st[:, 1], booth_ir[:, 1], mode="full")[: st.shape[0]]
    st = (st + np.stack([rev_l, rev_r], axis=1).astype(np.float32) * wet_gain).astype(np.float32)
    return st


def make_room_air(n_samples: int, level_dbfs: float = -54.0, seed: int = 77):
    """Continuous warm palace/studio room air floor so pauses breathe naturally."""
    np, _, _, butter, _, sosfilt, _, sa = _import_dsp()
    SR = sa.SR
    rng = np.random.default_rng(seed)
    air = rng.standard_normal((n_samples, 2)).astype(np.float32)
    air = sosfilt(butter(2, (95.0, 2200.0), "band", fs=SR, output="sos"), air, axis=0).astype(np.float32)
    air = sosfilt(sa._biquad_highshelf(850.0, -4.5, slope=0.7), air, axis=0).astype(np.float32)
    rms = float(np.sqrt(np.mean(air ** 2))) + 1e-12
    target_lin = 10.0 ** (level_dbfs / 20.0)
    return (air * (target_lin / rms)).astype(np.float32)


# ===========================================================================
# BESPOKE PERSIAN DUDUK-INSPIRED BREATHY WOODWIND SYNTH
# ===========================================================================

def render_duduk_phrase(
    notes: list[tuple[float, float, str, float]],
    total_dur_s: float,
    seed: int = 323,
):
    """Render an organic, velvety, breathy Persian duduk-inspired woodwind stem by blending
    real MuseScore_General.sf2 acoustic English Horn (GM 69) + whisper-soft Shakuhachi breath
    (GM 77), shaped through a dark apricot-wood cylindrical-bore EQ & soft legato swell!
    """
    np, _, _, butter, _, sosfilt, _, sa = _import_dsp()
    SR = sa.SR
    N = sa.note_name_to_midi

    eh_notes: list[tuple[float, float, int, int]] = []
    sh_notes: list[tuple[float, float, int, int]] = []
    for start_s, dur_s, nm, amp in notes:
        midi = N(nm)
        vel_eh = int(max(36, min(88, round(amp * 82))))
        vel_sh = int(max(24, min(58, round(amp * 48))))
        eh_notes.append((start_s, dur_s + 0.08, midi, vel_eh))
        sh_notes.append((start_s, dur_s + 0.08, midi + 12, vel_sh))

    stem_eh = sa.render_fluidsynth_stem(eh_notes, total_dur_s + 1.5, program=69, gain=0.62, expression_cc11=92)
    stem_sh = sa.render_fluidsynth_stem(sh_notes, total_dur_s + 1.5, program=77, gain=0.22, expression_cc11=76)

    # Apricot-wood dark double-reed EQ (remove oboe/nasal edge, enrich warm 540 Hz wooden chest!)
    sos_eh = np.vstack([
        butter(2, 1650.0, "low", fs=SR, output="sos"),
        sa._biquad_peaking(540.0, +3.2, q=0.95),
        sa._biquad_peaking(1180.0, -3.0, q=1.0),
        sa._biquad_highshelf(1400.0, -4.5, slope=0.7),
    ])
    stem_eh = sa._apply_sos(stem_eh, sos_eh)

    # Whisper-soft bamboo/wood breath halo only (band-limited 420-2100 Hz)
    stem_sh = sa._apply_sos(stem_sh, butter(2, (420.0, 2100.0), "band", fs=SR, output="sos"))

    n_min = min(stem_eh.shape[0], stem_sh.shape[0])
    out = (stem_eh[:n_min] * 0.85 + stem_sh[:n_min] * 0.28).astype(np.float32)

    # Soften each phrase onset with a gentle breath-in ramp so MIDI starts dissolve organically
    for start_s, dur_s, _, _ in notes:
        i0 = max(0, int(round(start_s * SR)))
        n_atk = min(out.shape[0] - i0, int(0.14 * SR))
        if n_atk > 1:
            ramp = 0.25 + 0.75 * (0.5 * (1.0 - np.cos(math.pi * np.linspace(0.0, 1.0, n_atk, dtype=np.float32))))
            out[i0 : i0 + n_atk] *= ramp[:, None]

    # Intimate slight right-of-center stereo placement (balances solo cello left-of-center)
    mono = 0.5 * (out[:, 0] + out[:, 1])
    out = np.stack([mono * 0.88, mono * 1.12], axis=1).astype(np.float32)
    return out


# ===========================================================================
# BESPOKE DIEGETIC BABYLONIAN FOLEY GENERATORS (Museum-Grade Film Sound Design)
# ===========================================================================

class BabylonFoley:
    """Grounded, subtle, physically believable Babylonian night-palace diegetic foley."""

    def __init__(self, seed: int = 323):
        np, _, _, butter, fftconvolve, sosfilt, _, sa = _import_dsp()
        self.np = np
        self.butter = butter
        self.sosfilt = sosfilt
        self.fftconvolve = fftconvolve
        self.sa = sa
        self.SR = sa.SR
        self.rng = np.random.default_rng(seed)
        self.base = sa.FoleySynth(seed=seed)

    def palace_hall_ambience(self, dur_s: float, vel: float = 0.45):
        """Cavernous Babylonian mud-brick palace air & hushed distant masonry resonance."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / SR
        raw = self.rng.standard_normal((n, 2)).astype(np.float32)
        lo = self.sosfilt(self.butter(2, (65.0, 280.0), "band", fs=SR, output="sos"), raw, axis=0)
        mid = self.sosfilt(self.butter(2, (320.0, 1100.0), "band", fs=SR, output="sos"), raw, axis=0)
        drift = 0.72 + 0.28 * np.sin(2.0 * math.pi * 0.14 * t + 0.4)
        env = np.minimum(1.0, t / 0.9) * np.minimum(1.0, (dur_s - t) / 1.1)
        st = (lo * 0.75 + mid * 0.25) * (drift * np.clip(env, 0.0, 1.0))[:, None]
        pk = float(np.max(np.abs(st))) + 1e-9
        return (st / pk * 0.16 * vel).astype(np.float32)

    def oil_lamp_crackle(self, dur_s: float = 4.5, vel: float = 0.55, pops_per_s: float = 3.8):
        """Intimate olive-oil lamp flame hiss & delicate organic ember pops."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / SR
        bed = self.rng.standard_normal((n, 2)).astype(np.float32)
        bed = self.sosfilt(self.butter(2, (220.0, 1350.0), "band", fs=SR, output="sos"), bed, axis=0)
        flicker = 0.65 + 0.35 * np.sin(2.0 * math.pi * 3.8 * t) * np.sin(2.0 * math.pi * 1.7 * t + 0.9)
        st = bed * flicker[:, None] * 0.13
        n_pops = max(6, int(dur_s * pops_per_s))
        for _ in range(n_pops):
            pos = int(self.rng.uniform(0.15, max(0.2, dur_s - 0.15)) * SR)
            pn = int(0.014 * SR)
            if pos + pn >= n:
                continue
            pt = np.arange(pn, dtype=np.float32) / SR
            pop = self.rng.standard_normal(pn).astype(np.float32)
            pop = self.sosfilt(self.butter(2, (1500.0, 5800.0), "band", fs=SR, output="sos"), pop)
            pop *= np.exp(-pt * 320.0) * float(self.rng.uniform(0.30, 0.95))
            pan = float(self.rng.uniform(-0.35, 0.35))
            st[pos : pos + pn, 0] += pop * (0.5 - 0.5 * pan)
            st[pos : pos + pn, 1] += pop * (0.5 + 0.5 * pan)
        env = np.minimum(1.0, t / 0.45) * np.minimum(1.0, (dur_s - t) / 0.55)
        st *= np.clip(env, 0.0, 1.0)[:, None]
        pk = float(np.max(np.abs(st))) + 1e-9
        return (st / pk * 0.22 * vel).astype(np.float32)

    def signet_ring_clink(self, vel: float = 0.55):
        """Subtle heavy hammered-gold signet ring metallic contact."""
        np, SR = self.np, self.SR
        n = int(0.42 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        freqs = [2680.0, 4190.0, 6350.0]
        amps = [0.85, 0.46, 0.20]
        decays = [13.0, 19.0, 30.0]
        sig = np.zeros(n, dtype=np.float32)
        for f, a, d in zip(freqs, amps, decays):
            sig += a * np.sin(2.0 * math.pi * f * t) * np.exp(-t * d)
        sig *= np.minimum(1.0, t / 0.0006)
        pk = float(np.max(np.abs(sig))) + 1e-9
        return (sig / pk * 0.26 * vel).astype(np.float32)

    def cloth_rustle(self, dur_s: float = 0.75, vel: float = 0.42):
        """Soft coarse wool / Persian silk hem brush."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / SR
        raw = self.rng.standard_normal(n).astype(np.float32)
        sig = self.sosfilt(self.butter(2, (600.0, 2800.0), "band", fs=SR, output="sos"), raw)
        env = np.maximum(0.0, np.sin(math.pi * np.clip(t / dur_s, 0.0, 1.0))) ** 1.6
        sig = sig * env
        pk = float(np.max(np.abs(sig))) + 1e-9
        return (sig / pk * 0.18 * vel).astype(np.float32)

    def ring_slide_on_wood(self, dur_s: float = 0.68, vel: float = 0.62):
        """Heavy hammered-gold ring sliding steadily across scarred dark rough timber + soft stop tap."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / SR
        raw = self.rng.standard_normal(n).astype(np.float32)
        # Woody grain friction
        wood = self.sosfilt(self.butter(2, (340.0, 1950.0), "band", fs=SR, output="sos"), raw)
        # Micro-grain grit modulation
        grain = 0.65 + 0.35 * np.sin(2.0 * math.pi * 27.0 * t + 0.5) * np.sin(2.0 * math.pi * 11.0 * t)
        env = np.maximum(0.0, np.sin(math.pi * np.clip(t / (dur_s * 0.88), 0.0, 1.0))) ** 1.3
        env[t > dur_s * 0.88] = 0.0
        sig = wood * grain * env * 0.85
        # Tiny heavy gold-on-wood settle tap at the end of slide
        t_tap = int(dur_s * 0.84 * SR)
        tn = min(n - t_tap, int(0.10 * SR))
        if tn > 10:
            tt = np.arange(tn, dtype=np.float32) / SR
            tap = (
                0.55 * np.sin(2.0 * math.pi * 240.0 * tt) * np.exp(-tt * 42.0)
                + 0.35 * np.sin(2.0 * math.pi * 2820.0 * tt) * np.exp(-tt * 28.0)
            )
            sig[t_tap : t_tap + tn] += tap
        pk = float(np.max(np.abs(sig))) + 1e-9
        return (sig / pk * 0.30 * vel).astype(np.float32)

    def reed_pen_scratch(self, dur_s: float = 2.6, vel: float = 0.55):
        """Delicate calligraphic reed pen gliding across rough ancient cream parchment in 5 strokes."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        sig = np.zeros(n, dtype=np.float32)
        strokes = [(0.15, 0.34), (0.62, 0.42), (1.18, 0.28), (1.58, 0.44), (2.12, 0.32)]
        for st_s, sl_s in strokes:
            i0 = int(st_s * SR)
            sn = int(sl_s * SR)
            if i0 + sn >= n:
                continue
            tt = np.arange(sn, dtype=np.float32) / SR
            raw = self.rng.standard_normal(sn).astype(np.float32)
            # Warm fibrous parchment-reed whisper (1.2 kHz - 3.5 kHz, never hissy)
            scratch = self.sosfilt(self.butter(2, (1250.0, 3500.0), "band", fs=SR, output="sos"), raw)
            # Subtle hand stroke pressure modulation
            env = np.maximum(0.0, np.sin(math.pi * np.clip(tt / sl_s, 0.0, 1.0))) ** 1.15
            sig[i0 : i0 + sn] += scratch * env * float(self.rng.uniform(0.7, 1.0))
        pk = float(np.max(np.abs(sig))) + 1e-9
        return (sig / pk * 0.22 * vel).astype(np.float32)

    def hot_wax_seal_press(self, vel: float = 0.65):
        """Tactile soft viscous press of gold signet ring into warm molten crimson wax."""
        np, SR = self.np, self.SR
        n = int(0.48 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        raw = self.rng.standard_normal(n).astype(np.float32)
        # Soft muffled wood-table thump + subtle warm viscous squish
        thump = np.sin(2.0 * math.pi * (125.0 - 45.0 * np.minimum(1.0, t / 0.08)) * t) * np.exp(-t * 24.0)
        squish = self.sosfilt(self.butter(2, (480.0, 2100.0), "band", fs=SR, output="sos"), raw)
        squish *= (np.maximum(0.0, np.sin(math.pi * np.clip(t / 0.28, 0.0, 1.0))) ** 1.6) * (t < 0.28)
        sig = (thump * 0.72 + squish * 0.55) * np.minimum(1.0, t / 0.005)
        pk = float(np.max(np.abs(sig))) + 1e-9
        return (sig / pk * 0.30 * vel).astype(np.float32)

    def wax_seal_crack_and_parchment(self, vel: float = 0.62):
        """Delicate brittle snap of a hardened wax seal cracking open + soft parchment unfold."""
        np, SR = self.np, self.SR
        n = int(1.35 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        raw = self.rng.standard_normal(n).astype(np.float32)
        # Crisp tiny wax snap at t=0.06s
        snap_i = int(0.06 * SR)
        sn = int(0.035 * SR)
        st = np.arange(sn, dtype=np.float32) / SR
        snap = self.sosfilt(
            self.butter(2, (1600.0, 6800.0), "band", fs=SR, output="sos"),
            self.rng.standard_normal(sn).astype(np.float32),
        ) * np.exp(-st * 190.0)
        # Secondary tiny micro-crumb crack at t=0.14s
        snap2_i = int(0.14 * SR)
        snap2 = self.sosfilt(
            self.butter(2, (2000.0, 7200.0), "band", fs=SR, output="sos"),
            self.rng.standard_normal(sn).astype(np.float32),
        ) * np.exp(-st * 230.0) * 0.45
        # Soft parchment unfold rustle (0.22s -> 1.15s)
        fold = self.sosfilt(self.butter(2, (800.0, 3600.0), "band", fs=SR, output="sos"), raw)
        fold_env = np.where((t >= 0.20) & (t <= 1.20), np.maximum(0.0, np.sin(math.pi * np.clip((t - 0.20) / 1.00, 0.0, 1.0))) ** 1.8, 0.0)
        sig = fold * fold_env * 0.32
        sig[snap_i : snap_i + sn] += snap * 0.95
        sig[snap2_i : snap2_i + sn] += snap2
        pk = float(np.max(np.abs(sig))) + 1e-9
        return (sig / pk * 0.28 * vel).astype(np.float32)

    def soft_stone_footsteps(self, count: int = 4, step_interval_s: float = 0.78, vel: float = 0.48):
        """Quiet soft-soled royal footsteps echoing down a moonlit Babylonian stone colonnade."""
        np, SR = self.np, self.SR
        total_s = count * step_interval_s + 0.6
        n = int(round(total_s * SR))
        st = np.zeros((n, 2), dtype=np.float32)
        for k in range(count):
            i0 = int(round((0.12 + k * step_interval_s) * SR))
            sn = int(0.16 * SR)
            if i0 + sn >= n:
                break
            tt = np.arange(sn, dtype=np.float32) / SR
            raw = self.rng.standard_normal(sn).astype(np.float32)
            heel = np.sin(2.0 * math.pi * (115.0 + 30.0 * np.exp(-tt * 35.0)) * tt) * np.exp(-tt * 38.0)
            scuff = self.sosfilt(self.butter(2, (420.0, 2200.0), "band", fs=SR, output="sos"), raw) * np.exp(-tt * 55.0) * 0.45
            step = (heel * 0.75 + scuff) * float(self.rng.uniform(0.75, 1.0))
            pan = -0.10 if k % 2 == 0 else 0.10
            st[i0 : i0 + sn, 0] += step * (0.5 - 0.5 * pan)
            st[i0 : i0 + sn, 1] += step * (0.5 + 0.5 * pan)
        pk = float(np.max(np.abs(st))) + 1e-9
        return (st / pk * 0.24 * vel).astype(np.float32)

    def heavy_cedar_door_boom(self, vel: float = 0.92):
        """Towering bronze-banded cedarwood double doors swinging shut with dark courtyard finality
        + heavy bronze latch thud and 1.8s hollow masonry decay tail."""
        np, SR = self.np, self.SR
        n = int(2.2 * SR)
        t = np.arange(n, dtype=np.float32) / SR
        raw = self.rng.standard_normal(n).astype(np.float32)

        # Brief 0.18s low wooden groan right before impact
        groan_env = np.where(t < 0.20, np.maximum(0.0, np.sin(math.pi * np.clip(t / 0.20, 0.0, 1.0))) ** 1.4, 0.0)
        groan = self.sosfilt(self.butter(2, (110.0, 340.0), "band", fs=SR, output="sos"), raw) * groan_env * 0.22

        # Massive cedar wood impact at t = 0.20s
        imp_i = int(0.20 * SR)
        ti = np.maximum(0.0, t - 0.20)
        mask = (t >= 0.20).astype(np.float32)
        f_sub = 38.0 + 52.0 * np.exp(-ti * 18.0)
        sub = np.sin(2.0 * math.pi * np.cumsum(f_sub) / SR) * np.minimum(1.0, ti / 0.005) * np.exp(-ti * 4.2) * mask
        wood_body = self.sosfilt(
            self.butter(2, (85.0, 420.0), "band", fs=SR, output="sos"),
            self.rng.standard_normal(n).astype(np.float32),
        ) * np.exp(-ti * 12.0) * mask * 0.78

        # Heavy tarnished bronze strap/latch settle 0.09s after wood impact
        tb = np.maximum(0.0, t - 0.29)
        mask_b = (t >= 0.29).astype(np.float32)
        bronze = (
            0.50 * np.sin(2.0 * math.pi * 620.0 * tb) * np.exp(-tb * 22.0)
            + 0.35 * np.sin(2.0 * math.pi * 1180.0 * tb) * np.exp(-tb * 28.0)
            + 0.20 * np.sin(2.0 * math.pi * 2140.0 * tb) * np.exp(-tb * 36.0)
        ) * mask_b * 0.32

        dry = (groan + sub * 0.95 + wood_body + bronze).astype(np.float32)

        # Enclosed stone courtyard reflection IR (dark, tight, oppressive masonry slap)
        n_ir = int(1.6 * SR)
        tir = np.arange(n_ir, dtype=np.float32) / SR
        ir = np.zeros((n_ir, 2), dtype=np.float32)
        ir[0, :] = 1.0
        for k, dt in enumerate([0.042, 0.088, 0.145, 0.215, 0.310]):
            idx = int(dt * SR)
            amp = 0.44 * (0.64 ** k)
            ir[idx, 0] += amp
            ir[min(n_ir - 1, idx + 38), 1] += amp * 0.94
        tail = self.rng.standard_normal((n_ir, 2)).astype(np.float32)
        tail = self.sosfilt(self.butter(2, (70.0, 950.0), "band", fs=SR, output="sos"), tail, axis=0)
        ir += tail * np.exp(-tir * 3.8)[:, None] * 0.20

        wl = self.fftconvolve(dry, ir[:, 0], mode="full")[:n]
        wr = self.fftconvolve(dry, ir[:, 1], mode="full")[:n]
        st = np.stack([wl, wr], axis=1).astype(np.float32)
        pk = float(np.max(np.abs(st))) + 1e-9
        return (st / pk * 0.62 * vel).astype(np.float32)

    def stone_well_droplet_echo(self, vel: float = 0.85):
        """Haunting water droplet & faint rippling echo rising from a deep dark limestone well shaft."""
        np, SR = self.np, self.SR
        n_drop = int(0.16 * SR)
        t = np.arange(n_drop, dtype=np.float32) / SR
        # Realistic Minnaert rising-pitch bubble plink (620 Hz -> 1680 Hz)
        f = 620.0 + 1060.0 * (1.0 - np.exp(-t * 36.0))
        drop = np.sin(2.0 * math.pi * np.cumsum(f) / SR) * np.minimum(1.0, t / 0.002) * np.exp(-t * 40.0)
        splash = self.sosfilt(
            self.butter(2, (1600.0, 4800.0), "band", fs=SR, output="sos"),
            self.rng.standard_normal(n_drop).astype(np.float32),
        ) * np.exp(-t * 88.0) * 0.32
        dry = (drop * 0.90 + splash).astype(np.float32)

        # Deep cylindrical stone well shaft resonance (2.4s hollow dampened echo)
        n_ir = int(2.4 * SR)
        ti = np.arange(n_ir, dtype=np.float32) / SR
        well_ir = np.zeros((n_ir, 2), dtype=np.float32)
        well_ir[0, :] = 1.0
        for k, dt in enumerate([0.058, 0.125, 0.205, 0.300, 0.415, 0.545]):
            idx = int(dt * SR)
            amp = 0.54 * (0.69 ** k)
            well_ir[idx, 0] += amp
            well_ir[min(n_ir - 1, idx + 44), 1] += amp * 0.95
        tail = self.rng.standard_normal((n_ir, 2)).astype(np.float32)
        tail = self.sosfilt(self.butter(2, (280.0, 2100.0), "band", fs=SR, output="sos"), tail, axis=0)
        well_ir += tail * np.exp(-ti * 2.9)[:, None] * 0.24

        wl = self.fftconvolve(dry, well_ir[:, 0], mode="full")[:n_ir]
        wr = self.fftconvolve(dry, well_ir[:, 1], mode="full")[:n_ir]
        st = np.stack([wl, wr], axis=1).astype(np.float32)
        pk = float(np.max(np.abs(st))) + 1e-9
        return (st / pk * 0.44 * vel).astype(np.float32)

    def hollow_well_resonance(self, dur_s: float = 4.5, vel: float = 0.48):
        """Subtle dark hollow cylindrical stone-shaft sub-hum."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / SR
        raw = self.rng.standard_normal((n, 2)).astype(np.float32)
        shaft = self.sosfilt(self.butter(3, (68.0, 175.0), "band", fs=SR, output="sos"), raw, axis=0)
        # Subtle resonant stone-tube mode at 73.4 Hz (D2)
        mode = np.sin(2.0 * math.pi * 73.42 * t)[:, None] * 0.18
        env = np.minimum(1.0, t / 0.85) * np.minimum(1.0, (dur_s - t) / 1.1)
        st = (shaft * 0.82 + mode) * np.clip(env, 0.0, 1.0)[:, None]
        pk = float(np.max(np.abs(st))) + 1e-9
        return (st / pk * 0.24 * vel).astype(np.float32)

    def dry_earth_pouring(self, dur_s: float = 4.2, vel: float = 0.65):
        """Soft dry Mesopotamian sand, fine soil, and tiny mud-brick pebbles pouring steadily
        over dark limestone into a deep shaft."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / SR
        raw = self.rng.standard_normal((n, 2)).astype(np.float32)

        # Soft dry cascading soil stream (650 Hz - 3100 Hz, warm earthy texture never bright hiss)
        sand = self.sosfilt(self.butter(2, (650.0, 3100.0), "band", fs=SR, output="sos"), raw, axis=0)
        # Soft muffled low earth-pile thud body (120 Hz - 540 Hz)
        soil_body = self.sosfilt(self.butter(2, (120.0, 540.0), "band", fs=SR, output="sos"), raw, axis=0)
        # Gentle organic pour surges (shovel/basket pours)
        surge = (
            0.55
            + 0.30 * np.sin(2.0 * math.pi * 0.58 * t + 0.3)
            + 0.15 * np.sin(2.0 * math.pi * 1.45 * t + 1.1)
        )
        st = (sand * 0.58 + soil_body * 0.52) * surge[:, None]

        # Scattered tiny dry mud-brick clods / limestone pebbles trickling down
        n_clods = max(14, int(dur_s * 7.5))
        for _ in range(n_clods):
            pos = int(self.rng.uniform(0.18, max(0.25, dur_s - 0.35)) * SR)
            cn = int(0.022 * SR)
            if pos + cn >= n:
                continue
            ct = np.arange(cn, dtype=np.float32) / SR
            clod = self.sosfilt(
                self.butter(2, (600.0, 3200.0), "band", fs=SR, output="sos"),
                self.rng.standard_normal(cn).astype(np.float32),
            ) * np.exp(-ct * 185.0) * float(self.rng.uniform(0.35, 1.0))
            pan = float(self.rng.uniform(-0.30, 0.30))
            st[pos : pos + cn, 0] += clod * (0.5 - 0.5 * pan) * 0.9
            st[pos : pos + cn, 1] += clod * (0.5 + 0.5 * pan) * 0.9

        env = np.minimum(1.0, t / 0.55) * np.minimum(1.0, (dur_s - t) / 0.95)
        st *= np.clip(env, 0.0, 1.0)[:, None]
        pk = float(np.max(np.abs(st))) + 1e-9
        return (st / pk * 0.32 * vel).astype(np.float32)

    def dusk_desert_wind(self, dur_s: float = 7.5, vel: float = 0.45):
        """Warm lonely Babylonian dusk desert wind dissolving softly into silence."""
        np, SR = self.np, self.SR
        n = int(round(dur_s * SR))
        t = np.arange(n, dtype=np.float32) / SR
        raw = self.rng.standard_normal((n, 2)).astype(np.float32)
        lo = self.sosfilt(self.butter(2, (130.0, 480.0), "band", fs=SR, output="sos"), raw, axis=0)
        hi = self.sosfilt(self.butter(2, (500.0, 960.0), "band", fs=SR, output="sos"), raw, axis=0)
        sway_l = 0.62 + 0.38 * np.sin(2.0 * math.pi * 0.16 * t + 0.2)
        sway_r = 0.62 + 0.38 * np.sin(2.0 * math.pi * 0.14 * t + 1.3)
        env = np.minimum(1.0, t / 1.1) * np.minimum(1.0, (dur_s - t) / 1.45)
        env = np.clip(env, 0.0, 1.0)
        st = np.stack([
            (lo[:, 0] * 0.85 + hi[:, 0] * 0.22) * sway_l * env,
            (lo[:, 1] * 0.85 + hi[:, 1] * 0.22) * sway_r * env,
        ], axis=1).astype(np.float32)
        pk = float(np.max(np.abs(st))) + 1e-9
        return (st / pk * 0.20 * vel).astype(np.float32)


# ===========================================================================
# BESPOKE ATMOSPHERIC CINEMA SCORE & DIEGETIC SOUND DESIGN (D Minor / Hijaz)
# ===========================================================================

def compose_babylon_score_and_foley(slots: list[dict[str, Any]], total_dur_s: float):
    """Compose the intimate, haunting A24 / Fall-of-Civilizations score and grounded
    diegetic Babylonian foley, returning separate (music_st, foley_st, silence_gate)
    so music ducks cleanly under narration AND cuts sharply to near-silence on Shot 11!
    """
    np, _, _, butter, _, sosfilt, _, sa = _import_dsp()
    SR = sa.SR

    def s_of(shot_id: int) -> dict[str, Any]:
        return slots[shot_id - 1]

    N = sa.note_name_to_midi

    cello: list[tuple[float, float, int, int]] = []
    contrabass: list[tuple[float, float, int, int]] = []
    strings: list[tuple[float, float, int, int]] = []
    piano: list[tuple[float, float, int, int]] = []
    piano_pedals: list[tuple[float, int]] = []
    timpani: list[tuple[float, float, int, int]] = []
    duduk_notes: list[tuple[float, float, str, float]] = []

    def add_chord(lst, t0, dur, notes, vel):
        for idx, nm in enumerate(notes):
            lst.append((t0 + idx * 0.018, dur, N(nm), vel))

    # --- SHOT 1: BABYLON DEATHBED VIGIL (Solemn low drone + dry-bowed cello) ---
    s1 = s_of(1)
    d1 = s1["duration_s"]
    contrabass.append((0.0, d1 + 0.15, N("D2"), 72))
    cello.append((0.10, d1 * 0.48, N("D2"), 76))
    cello.append((0.10 + d1 * 0.48, d1 * 0.28, N("F2"), 72))
    cello.append((0.10 + d1 * 0.76, max(0.9, d1 * 0.28), N("E2"), 68))
    add_chord(strings, 0.25, d1 - 0.15, ["D3", "A3"], 44)
    piano_pedals.append((0.0, 118))
    piano.append((0.12, 3.6, N("D2"), 54))
    piano.append((s1["speech_end_s"] - 0.35, 1.8, N("A3"), 44))

    # --- SHOT 2: SIGNET RING WHISPER (Breathless intimate stillness -> eerie Bb2 tension) ---
    s2 = s_of(2)
    d2 = s2["duration_s"]
    contrabass.append((s2["start_s"], d2 + 0.10, N("D2"), 60))
    piano_pedals.append((s2["start_s"] - 0.04, 0))
    piano_pedals.append((s2["start_s"] + 0.02, 120))
    piano.append((s2["start_s"] + 0.12, d2 * 0.9, N("A4"), 42))
    # Solo cello enters gently near "whisper: to the strongest" and hangs in the 0.90s silence
    cello.append((s2["speech_end_s"] - 1.15, 1.05, N("A2"), 68))
    cello.append((s2["speech_end_s"] - 0.10, s2["post_pause_s"] + 0.15, N("Bb2"), 74))

    # --- SHOT 3: PALACE CORRIDOR AT NIGHT (Creeping shadow pulse: Dm -> C -> Bb -> A) ---
    s3 = s_of(3)
    d3 = s3["duration_s"]
    contrabass.append((s3["start_s"], d3 * 0.50, N("D2"), 76))
    contrabass.append((s3["start_s"] + d3 * 0.50, d3 * 0.52, N("C2"), 72))
    add_chord(strings, s3["start_s"], d3, ["D3", "A3", "E4"], 48)
    cello.append((s3["start_s"] + 0.15, d3 * 0.42, N("D3"), 76))
    cello.append((s3["start_s"] + d3 * 0.42, d3 * 0.28, N("Eb3"), 74))
    cello.append((s3["start_s"] + d3 * 0.70, d3 * 0.34, N("D3"), 72))
    timpani.append((s3["start_s"] + 0.20, 1.2, N("D2"), 42))
    timpani.append((s3["start_s"] + d3 * 0.52, 1.2, N("A1"), 44))

    # --- SHOT 4: ROXANA ALONE IN ALCOVE (Fragile empathy + dread: Bb -> A) ---
    s4 = s_of(4)
    d4 = s4["duration_s"]
    contrabass.append((s4["start_s"], d4 * 0.58, N("Bb1"), 70))
    contrabass.append((s4["start_s"] + d4 * 0.58, d4 * 0.45, N("A1"), 68))
    add_chord(strings, s4["start_s"], d4, ["Bb2", "F3", "D4"], 46)
    cello.append((s4["start_s"] + 0.08, d4 * 0.48, N("F3"), 78))
    cello.append((s4["start_s"] + d4 * 0.48, d4 * 0.24, N("E3"), 74))
    cello.append((s4["start_s"] + d4 * 0.72, d4 * 0.30, N("D3"), 72))

    # --- SHOT 5: STATEIRA ENTERS (Luminous Persian Hijaz & delicate breathy duduk motif!) ---
    s5 = s_of(5)
    d5 = s5["duration_s"]
    contrabass.append((s5["start_s"], d5 + 0.10, N("D2"), 68))
    add_chord(strings, s5["start_s"], d5, ["D3", "A3", "F#4"], 48)
    # Persian duduk motif: A3 -> Bb3 -> A3 -> F#3 blooming warmly into the 0.80s pause
    duduk_notes.extend([
        (s5["start_s"] + 0.25, d5 * 0.32, "A3", 0.72),
        (s5["start_s"] + 0.25 + d5 * 0.32, d5 * 0.24, "Bb3", 0.80),
        (s5["start_s"] + 0.25 + d5 * 0.56, d5 * 0.18, "A3", 0.76),
        (s5["start_s"] + 0.25 + d5 * 0.74, max(0.85, s5["end_s"] - (s5["start_s"] + 0.25 + d5 * 0.74)), "F#3", 0.82),
    ])
    piano_pedals.append((s5["start_s"] - 0.04, 0))
    piano_pedals.append((s5["start_s"] + 0.02, 118))
    piano.append((s5["start_s"] + 0.10, 2.8, N("D2"), 48))

    # --- SHOT 6: PERDICCAS SILENT PACT (Cold sinister turn — minor second tension) ---
    s6 = s_of(6)
    d6 = s6["duration_s"]
    contrabass.append((s6["start_s"], d6 + 0.10, N("D2"), 76))
    add_chord(strings, s6["start_s"], d6, ["D3", "Eb3", "A3"], 50)
    cello.append((s6["start_s"], d6 * 0.45, N("Eb3"), 76))
    cello.append((s6["start_s"] + d6 * 0.45, d6 * 0.55, N("C#3"), 78))

    # --- SHOT 7: FORGED LETTER BY LAMPLIGHT (Tight claustrophobic pulse) ---
    s7 = s_of(7)
    d7 = s7["duration_s"]
    contrabass.append((s7["start_s"], d7 + 0.10, N("D2"), 72))
    cello.append((s7["start_s"], d7 * 0.55, N("D3"), 70))
    cello.append((s7["start_s"] + d7 * 0.55, d7 * 0.48, N("Eb3"), 74))
    piano_pedals.append((s7["start_s"] - 0.04, 0))
    piano_pedals.append((s7["start_s"] + 0.02, 115))
    piano.append((s7["start_s"] + 0.15, 2.2, N("A2"), 44))

    # --- SHOT 8: PRESSING CRIMSON WAX (Rising ominous harmonic swell over 1.15s silence) ---
    s8 = s_of(8)
    d8 = s8["duration_s"]
    contrabass.append((s8["start_s"], d8 + 0.10, N("D2"), 78))
    add_chord(strings, s8["start_s"], d8, ["D3", "Eb3", "A3"], 56)
    cello.append((s8["start_s"], d8 * 0.42, N("D3"), 78))
    cello.append((s8["start_s"] + d8 * 0.42, d8 * 0.28, N("Eb3"), 82))
    cello.append((s8["start_s"] + d8 * 0.70, d8 * 0.34, N("E3"), 84))

    # --- SHOT 9: STATEIRA BREAKING SEAL (Tender dramatic irony — Persian duduk aching sigh!) ---
    s9 = s_of(9)
    d9 = s9["duration_s"]
    contrabass.append((s9["start_s"], d9 + 0.10, N("D2"), 64))
    add_chord(strings, s9["start_s"], d9, ["D3", "F#3", "A3", "D4"], 50)
    # Heartbreaking descending duduk sigh: A3 -> G3 -> F#3 -> Eb3 -> D3
    duduk_notes.extend([
        (s9["start_s"] + 0.12, d9 * 0.24, "A3", 0.78),
        (s9["start_s"] + 0.12 + d9 * 0.24, d9 * 0.20, "G3", 0.82),
        (s9["start_s"] + 0.12 + d9 * 0.44, d9 * 0.22, "F#3", 0.85),
        (s9["start_s"] + 0.12 + d9 * 0.66, d9 * 0.16, "Eb3", 0.76),
        (s9["start_s"] + 0.12 + d9 * 0.82, max(0.75, s9["end_s"] - (s9["start_s"] + 0.12 + d9 * 0.82)), "D3", 0.72),
    ])

    # --- SHOT 10: SISTERS WALKING AT NIGHT (Hushed footsteps, slow heartbeat, fading duduk echo) ---
    s10 = s_of(10)
    d10 = s10["duration_s"]
    contrabass.append((s10["start_s"], d10 + 0.15, N("D2"), 76))
    add_chord(strings, s10["start_s"], d10, ["D3", "A3"], 50)
    cello.append((s10["start_s"], d10 * 0.58, N("D3"), 76))
    cello.append((s10["start_s"] + d10 * 0.58, d10 * 0.45, N("Eb3"), 80))
    # Final ghostly duduk whisper before the courtyard trap shuts
    duduk_notes.extend([
        (s10["start_s"] + d10 * 0.35, d10 * 0.30, "F#3", 0.56),
        (s10["start_s"] + d10 * 0.65, max(0.85, s10["end_s"] - (s10["start_s"] + d10 * 0.65)), "D3", 0.48),
    ])
    # Slow distant muffled heartbeat bass pulse
    for k in range(4):
        hb = s10["start_s"] + 0.25 + k * 1.12
        if hb < s10["end_s"] - 0.15:
            timpani.append((hb, 0.45, N("D2"), 48))
            timpani.append((hb + 0.26, 0.50, N("D2"), 34))

    # --- SHOT 11: HEAVY DOORS CLOSING -> SUDDEN CUT TO NEAR-SILENCE! ---
    s11 = s_of(11)
    # Exact moment right after "The courtyard doors swung shut behind them."
    door_cut_s = float(s11.get("split_beat_start_s", s11["speech_start_s"] + s11["speech_s"] * 0.55))
    pre_door_dur = max(0.3, door_cut_s - s11["start_s"] + 0.12)
    # Tension holds right up to the door impact, then CUTS DEAD!
    contrabass.append((s11["start_s"], pre_door_dur, N("D2"), 82))
    cello.append((s11["start_s"], pre_door_dur, N("Eb3"), 84))
    add_chord(strings, s11["start_s"], pre_door_dur, ["D3", "Eb3", "A3"], 58)

    # --- SHOT 12: DARK STONE WELL (Empty hollow dread; solitary whisper-low cello near pause end) ---
    s12 = s_of(12)
    # Leave first ~65% of Shot 12 purely to hollow stone well resonance & water droplet echo!
    cello_reenter_s = s12["speech_end_s"] - 0.15
    cello.append((cello_reenter_s, s12["end_s"] - cello_reenter_s + 0.15, N("D2"), 62))

    # --- SHOT 13: EARTH FILLING THE WELL (Bleak sparse contrabass + cello sigh) ---
    s13 = s_of(13)
    d13 = s13["duration_s"]
    contrabass.append((s13["start_s"], d13 + 0.15, N("D2"), 64))
    cello.append((s13["start_s"] + 0.10, d13 * 0.45, N("Eb2"), 68))
    cello.append((s13["start_s"] + 0.10 + d13 * 0.45, d13 * 0.58, N("D2"), 66))
    piano_pedals.append((s13["start_s"] - 0.04, 0))
    piano_pedals.append((s13["start_s"] + 0.02, 120))
    piano.append((s13["start_s"] + 0.25, 2.8, N("D2"), 46))

    # --- SHOT 14: SILENT BABYLON RUINS CODA (Unresolved solo cello elegy + dusk desert wind) ---
    s14 = s_of(14)
    d14 = s14["duration_s"]
    rem_coda = max(1.8, total_dur_s - s14["start_s"] - 0.20)
    contrabass.append((s14["start_s"], rem_coda, N("D2"), 66))
    add_chord(strings, s14["start_s"] + 0.30, max(1.5, rem_coda - 0.45), ["D3", "A3"], 44)
    # Solo dry-bowed cello: F3 -> E3 -> D3 -> lingering unresolved E3/A2 over fading dusk wind
    cello.append((s14["start_s"] + 0.15, d14 * 0.26, N("F3"), 78))
    cello.append((s14["start_s"] + 0.15 + d14 * 0.26, d14 * 0.22, N("E3"), 76))
    cello.append((s14["start_s"] + 0.15 + d14 * 0.48, d14 * 0.20, N("D3"), 72))
    # Unresolved open suspension (E3 held softly over hollow D2 bass through the 1.50s final silence!)
    t_unres = s14["start_s"] + 0.15 + d14 * 0.68
    cello.append((t_unres, max(1.4, total_dur_s - t_unres - 0.25), N("E3"), 66))
    piano_pedals.append((s14["start_s"] - 0.04, 0))
    piano_pedals.append((s14["start_s"] + 0.02, 124))
    add_chord(piano, s14["start_s"] + 0.10, 4.0, ["D2", "A2"], 52)
    piano.append((s14["speech_end_s"] - 0.25, 2.6, N("E4"), 42))  # delicate unresolved Dsus2 bell

    print("[score] Rendering FluidSynth stems (Cello GM42, Contrabass GM43, Slow Strings GM49, Felt Piano GM0, Timpani GM47)...", flush=True)
    stem_cello = sa.render_fluidsynth_stem(cello, total_dur_s + 2.5, program=42, gain=0.72, expression_cc11=112)
    stem_bass = sa.render_fluidsynth_stem(contrabass, total_dur_s + 2.5, program=43, gain=0.74, expression_cc11=108)
    stem_strings = sa.render_fluidsynth_stem(strings, total_dur_s + 2.5, program=49, gain=0.52, expression_cc11=98)
    stem_piano = sa.render_fluidsynth_stem(
        piano, total_dur_s + 2.5, program=0, pedal_events=piano_pedals, gain=0.56, felt_warmth=True, expression_cc11=102
    )
    stem_timp = sa.render_fluidsynth_stem(timpani, total_dur_s + 2.5, program=47, gain=0.54, expression_cc11=96)
    print("[score] Rendering bespoke Persian duduk-inspired breathy woodwind stem...", flush=True)
    stem_duduk = render_duduk_phrase(duduk_notes, total_dur_s + 1.5, seed=323)

    # Analog cinema stem EQ (carve 2.1 kHz vocal pocket so narrator stays effortlessly forward!)
    sos_dark_cello = np.vstack([
        sa._biquad_peaking(175.0, +2.2, q=0.9),
        sa._biquad_peaking(2150.0, -2.6, q=0.85),
        sa._biquad_highshelf(3600.0, -4.2, slope=0.75),
    ])
    stem_cello = sa._apply_sos(stem_cello, sos_dark_cello)

    sos_dark_bass = np.vstack([
        sa._biquad_peaking(95.0, +2.0, q=0.9),
        butter(2, 520.0, "low", fs=SR, output="sos"),
    ])
    stem_bass = sa._apply_sos(stem_bass, sos_dark_bass)

    sos_dark_str = np.vstack([
        sa._biquad_highshelf(3200.0, -5.0, slope=0.7),
        sa._biquad_peaking(2100.0, -2.8, q=0.8),
    ])
    stem_strings = sa._apply_sos(stem_strings, sos_dark_str)

    # Mix musical score bus via StudioMixer with Abbey Road midnight hall convolution
    score_mixer = sa.StudioMixer(duration_s=total_dur_s, tail_s=3.0, loop_wrap=False)
    score_mixer.add_stem(stem_cello, gain=0.70, reverb_send=0.44)
    score_mixer.add_stem(stem_bass, gain=0.66, reverb_send=0.22)
    score_mixer.add_stem(stem_strings, gain=0.40, reverb_send=0.62)
    score_mixer.add_stem(stem_piano, gain=0.46, reverb_send=0.46)
    score_mixer.add_stem(stem_timp, gain=0.42, reverb_send=0.35)
    score_mixer.add_stem(stem_duduk, gain=0.46, reverb_send=0.76)

    rev_score = score_mixer.render_reverb(preset="midnight_hall", rt60_s=2.6, predelay_ms=26.0, wet_gain=0.48)
    # Gentle M/S stereo widening (1.22x) on reverb return only, framing the centered narrator
    mid_r = 0.5 * (rev_score[:, 0] + rev_score[:, 1])
    side_r = 0.5 * (rev_score[:, 0] - rev_score[:, 1]) * 1.22
    rev_score = np.stack([mid_r + side_r, mid_r - side_r], axis=1)
    music_st = (score_mixer.dry + rev_score + score_mixer.sub)[: score_mixer.n_main].astype(np.float32)

    # SUDDEN CUT TO NEAR-SILENCE on Shot 11 right at heavy cedar door boom!
    # Smooth 75 ms drop to 0.0 across [door_cut_s + 0.08s .. s12.speech_end_s - 0.35s], then smooth bloom back!
    n_main = music_st.shape[0]
    t_ax = np.arange(n_main, dtype=np.float32) / SR
    mute_env = np.ones(n_main, dtype=np.float32)
    t_cut0 = door_cut_s + 0.06
    t_cut1 = t_cut0 + 0.085
    t_back0 = max(s12["start_s"] + 1.2, s12["speech_end_s"] - 0.35)
    t_back1 = t_back0 + 0.90
    m_down = (t_ax >= t_cut0) & (t_ax < t_cut1)
    mute_env[m_down] = np.cos(0.5 * math.pi * (t_ax[m_down] - t_cut0) / (t_cut1 - t_cut0)) ** 2
    mute_env[(t_ax >= t_cut1) & (t_ax < t_back0)] = 0.0
    m_up = (t_ax >= t_back0) & (t_ax < t_back1)
    mute_env[m_up] = np.sin(0.5 * math.pi * (t_ax[m_up] - t_back0) / (t_back1 - t_back0)) ** 2
    music_st *= mute_env[:, None]

    # Clean 35 Hz HPF + mono-bass <120 Hz + subtle mobile warmth on score ONLY (never voice!)
    music_st = sa._apply_sos(music_st, butter(4, 35.0, "high", fs=SR, output="sos"), zero_phase=True)
    lo = sa._apply_sos(music_st, butter(4, 120.0, "low", fs=SR, output="sos"), zero_phase=True)
    hi = music_st - lo
    lo_m = 0.5 * (lo[:, 0] + lo[:, 1])
    lo = np.stack([lo_m, lo_m], axis=1)
    bb = sa._apply_sos(lo, butter(3, (52.0, 175.0), "band", fs=SR, output="sos"), zero_phase=True)
    b_rms = float(np.sqrt(np.mean(bb ** 2))) + 1e-9
    nb = bb / (b_rms * 3.5)
    harm = np.tanh(nb * 1.32) + 0.20 * (nb ** 2)
    harm -= np.mean(harm, axis=0, keepdims=True)
    harm = sa._apply_sos(harm.astype(np.float32), butter(2, (125.0, 360.0), "band", fs=SR, output="sos"), zero_phase=True)
    h_rms = float(np.sqrt(np.mean(harm ** 2))) + 1e-9
    music_st = (lo + hi + harm * (b_rms / h_rms) * 0.13).astype(np.float32)

    # Smooth musical coda dissolve over final 1.15s
    fn = min(music_st.shape[0], int(round(1.15 * SR)))
    if fn > 1:
        t_f = np.linspace(0.0, 0.5 * math.pi, fn, dtype=np.float32)
        music_st[-fn:] *= (np.cos(t_f) ** 2)[:, None]

    music_st = sa.StudioMixer._opto_glue(music_st, threshold_db=-14.5, ratio=2.0, atk_ms=30.0, rel_ms=220.0)

    # --- SEPARATE GROUNDED DIEGETIC FOLEY BUS (stays authentic even when music drops on Shot 11!) ---
    print("[foley] Synthesizing diegetic Babylonian palace, wax, door, stone well, and earth foley...", flush=True)
    foley = BabylonFoley(seed=323)
    fm = sa.StudioMixer(duration_s=total_dur_s, tail_s=2.5, loop_wrap=False)

    # Shots 1–3: Cavernous palace hall ambience + distant brazier / torch crackle
    fm.add_event(foley.palace_hall_ambience(s3["end_s"] + 0.4, vel=0.52), 0.0, gain=0.42, reverb_send=0.20)
    fm.add_event(foley.oil_lamp_crackle(s1["duration_s"] + 0.5, vel=0.45, pops_per_s=2.5), 0.0, gain=0.34, reverb_send=0.25)

    # Shot 2: Subtle solid-gold signet ring clink on "Just his ring..."
    fm.add_event(foley.signet_ring_clink(vel=0.60), s2["speech_start_s"] + s2["speech_s"] * 0.42, gain=0.32, pan=0.08, reverb_send=0.48)

    # Shot 3: Wall torch flicker
    fm.add_event(foley.oil_lamp_crackle(s3["duration_s"] + 0.3, vel=0.46, pops_per_s=2.8), s3["start_s"], gain=0.32, reverb_send=0.30)

    # Shot 4: Close terracotta oil lamp hum + subtle cloth rustle
    fm.add_event(foley.oil_lamp_crackle(s4["duration_s"] + 0.2, vel=0.50, pops_per_s=3.0), s4["start_s"], gain=0.38, reverb_send=0.14)
    fm.add_event(foley.cloth_rustle(0.85, vel=0.45), s4["speech_start_s"] + s4["speech_s"] * 0.45, gain=0.26, pan=-0.12, reverb_send=0.22)

    # Shot 6: Heavy hammered-gold ring sliding across rough dark timber ("Perdiccas held the ring")
    fm.add_event(foley.ring_slide_on_wood(0.72, vel=0.68), s6["speech_start_s"] + s6["speech_s"] * 0.52, gain=0.40, pan=-0.06, reverb_send=0.32)

    # Shot 7: Reed pen scratching parchment + close oil lamp crackle (delicate, tactile, never loud)
    fm.add_event(foley.oil_lamp_crackle(s7["duration_s"] + s8["duration_s"], vel=0.52, pops_per_s=3.5), s7["start_s"], gain=0.34, reverb_send=0.14)
    fm.add_event(foley.reed_pen_scratch(min(2.6, s7["speech_s"]), vel=0.50), s7["speech_start_s"] + 0.35, gain=0.20, pan=0.14, reverb_send=0.22)

    # Shot 8: Pressing gold signet into molten crimson wax ("Sealed in crimson wax...")
    fm.add_event(foley.hot_wax_seal_press(vel=0.70), s8["speech_start_s"] + 0.85, gain=0.38, pan=0.05, reverb_send=0.28)

    # Shot 9: Delicate wax seal cracking open + parchment unfolding ("Stateira broke the familiar seal")
    fm.add_event(foley.wax_seal_crack_and_parchment(vel=0.65), s9["speech_start_s"] + 0.65, gain=0.36, pan=0.10, reverb_send=0.30)

    # Shot 10: Quiet stone colonnade footsteps + whisper of Persian silk
    fm.add_event(foley.soft_stone_footsteps(count=4, step_interval_s=0.82, vel=0.55), s10["start_s"] + 0.25, gain=0.36, reverb_send=0.48)
    fm.add_event(foley.cloth_rustle(0.95, vel=0.40), s10["speech_start_s"] + 1.25, gain=0.22, pan=0.15, reverb_send=0.35)

    # Shot 11: HEAVY CEDAR DOOR BOOM + BRONZE LATCH THUD right as "behind them." ends -> DEAD TENSION!
    fm.add_event(foley.heavy_cedar_door_boom(vel=0.98), max(0.0, door_cut_s - 0.16), gain=1.12, reverb_send=0.18)

    # Shot 12: Hollow stone well sub-resonance + haunting rippling water droplet echoing up the limestone shaft
    fm.add_event(foley.hollow_well_resonance(s12["duration_s"] + 0.3, vel=0.56), s12["start_s"], gain=0.44, reverb_send=0.20)
    fm.add_event(foley.stone_well_droplet_echo(vel=0.92), s12["speech_end_s"] - 0.35, gain=0.68, pan=0.04, reverb_send=0.35)
    # Second fainter distant droplet deep inside the 1.20s silence
    fm.add_event(foley.stone_well_droplet_echo(vel=0.46), s12["speech_end_s"] + 0.58, gain=0.40, pan=-0.08, reverb_send=0.40)

    # Shot 13: Dry Mesopotamian sand & earth pouring steadily down into the stone shaft
    fm.add_event(foley.dry_earth_pouring(s13["duration_s"] + 0.2, vel=0.62), s13["start_s"] + 0.10, gain=0.34, reverb_send=0.26)

    # Shot 14: Lonely Babylonian dusk desert wind dissolving across the ruins
    fm.add_event(foley.dusk_desert_wind(s14["duration_s"], vel=0.48), s14["start_s"], gain=0.36, reverb_send=0.28)

    rev_foley = fm.render_reverb(preset="midnight_hall", rt60_s=1.8, predelay_ms=18.0, wet_gain=0.34)
    foley_st = (fm.dry + rev_foley + fm.sub)[: fm.n_main].astype(np.float32)
    foley_st = sa._apply_sos(foley_st, butter(4, 32.0, "high", fs=SR, output="sos"), zero_phase=True)
    # Smooth end fade on foley over last 0.85s
    ffn = min(foley_st.shape[0], int(round(0.85 * SR)))
    if ffn > 1:
        tf = np.linspace(0.0, 0.5 * math.pi, ffn, dtype=np.float32)
        foley_st[-ffn:] *= (np.cos(tf) ** 2)[:, None]

    return music_st, foley_st


def apply_lookahead_sidechain(
    bed_st,
    dry_voice_mono,
    lookahead_ms: float = 25.0,
    under_voice_db: float = -23.5,
    in_pause_db: float = -14.5,
    atk_ms: float = 35.0,
    rel_ms: float = 310.0,
    ref_active_bed: bool = True,
):
    """25 ms lookahead broadcast sidechain ducker:
    Calibrates bed so it sits cleanly at `under_voice_db` relative to active voice RMS
    while speaking, and blooms smoothly up to `in_pause_db` during the 0.75-1.50s silences!
    """
    np, _, _, _, _, _, _, sa = _import_dsp()
    SR = sa.SR
    n = min(bed_st.shape[0], dry_voice_mono.shape[0])
    bed_st = bed_st[:n]
    v = dry_voice_mono[:n].astype(np.float32)

    block = int(round(0.005 * SR))
    n_blk = (n + block - 1) // block
    pad = n_blk * block - n
    vp = np.concatenate([v, np.zeros(pad, np.float32)]) if pad else v
    v_blk = np.sqrt(np.mean(vp.reshape(n_blk, block) ** 2, axis=1)) + 1e-9

    active_thresh = float(np.percentile(v_blk, 75)) * 0.18
    active_mask = v_blk > active_thresh
    voice_rms = float(np.sqrt(np.mean(v_blk[active_mask] ** 2))) if np.any(active_mask) else float(np.sqrt(np.mean(v_blk ** 2)))

    # Measure active RMS of bed (ignoring intentional dead-silence drop on Shot 11!)
    if ref_active_bed:
        bp = np.mean(bed_st ** 2, axis=1)
        bp_pad = np.concatenate([bp, np.zeros(pad, np.float32)]) if pad else bp
        b_blk = np.sqrt(np.mean(bp_pad.reshape(n_blk, block), axis=1))
        b_act = b_blk[b_blk > float(np.percentile(b_blk, 50)) * 0.25]
        bed_rms = float(np.sqrt(np.mean(b_act ** 2))) + 1e-9 if len(b_act) else float(np.sqrt(np.mean(bed_st ** 2))) + 1e-9
    else:
        bed_rms = float(np.sqrt(np.mean(bed_st ** 2))) + 1e-9

    base_gain = (voice_rms / bed_rms) * (10.0 ** (in_pause_db / 20.0))
    duck_depth_db = under_voice_db - in_pause_db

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
    return (bed_st * gain_full[:, None]).astype(np.float32)


def two_pass_linear_loudnorm(
    stereo_48k,
    out_wav: Path,
    target_lufs: float = -14.0,
    true_peak_db: float = -1.0,
    target_lra: float = 10.0,
) -> dict[str, Any]:
    np, sf, _, butter, _, _, _, sa = _import_dsp()
    SR = sa.SR
    y_base = stereo_48k.astype(np.float32)
    if not np.all(np.isfinite(y_base)):
        raise ValueError("Non-finite samples detected in master mix before loudnorm!")
    y_base = sa._apply_sos(y_base, butter(4, 32.0, "high", fs=SR, output="sos"), zero_phase=True)

    def apply_soft_tamer(sig, crest_db: float):
        abs_s = np.abs(sig)
        rms_act = float(np.sqrt(np.mean(sig[abs_s > np.percentile(abs_s, 60)] ** 2))) + 1e-12
        ceil = rms_act * (10.0 ** (crest_db / 20.0))
        knee = ceil * 0.72
        over = np.maximum(0.0, abs_s - knee)
        soft_mag = np.where(abs_s > knee, knee + (ceil - knee) * np.tanh(over / (ceil - knee + 1e-12)), abs_s)
        out = (np.sign(sig) * soft_mag).astype(np.float32)
        pk = float(np.max(np.abs(out))) + 1e-12
        return (out * (0.82 / pk)).astype(np.float32)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    crest_budget = 10.2
    with tempfile.TemporaryDirectory() as td:
        raw = Path(td) / "pre_norm.wav"
        st: dict[str, Any] = {}
        # Auto-calibrate transparent soft-knee crest so FFmpeg loudnorm stays 100% LINEAR!
        for _attempt in range(3):
            y = apply_soft_tamer(y_base, crest_budget)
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
            in_i = float(st["input_i"])
            in_tp = float(st["input_tp"])
            projected_tp = in_tp + (target_lufs - in_i)
            if projected_tp <= true_peak_db - 0.15:
                break
            excess = projected_tp - (true_peak_db - 0.25)
            crest_budget = max(7.0, crest_budget - excess - 0.35)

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


def build_mix() -> None:
    np, sf, _, _, _, _, _, sa = _import_dsp()
    SR = sa.SR
    spec = json.loads(SCRIPT_JSON.read_text(encoding="utf-8"))
    am = spec["audio_mastering"]

    dry_voice, slots, total_dur_s = assemble_voice_dry(write_qa_mp3=True)

    print("[dsp] Applying Velvet Documentary Voice Chain...", flush=True)
    booth_ir = build_studio_booth_ir(0.36, seed=42)
    velvet_voice = velvet_documentary_voice_chain(dry_voice, booth_ir)

    music_st, foley_st = compose_babylon_score_and_foley(slots, total_dur_s)

    under_db = float(am.get("music_under_voice_db", -23.5))
    pause_db = float(am.get("music_in_pause_db", -14.5))
    print(f"[mix] Applying 25ms lookahead sidechain ducking ({under_db:.1f} dB under voice -> {pause_db:.1f} dB in pauses)...", flush=True)
    ducked_music = apply_lookahead_sidechain(
        music_st,
        dry_voice,
        lookahead_ms=25.0,
        under_voice_db=under_db,
        in_pause_db=pause_db,
        atk_ms=32.0,
        rel_ms=320.0,
        ref_active_bed=True,
    )
    # Subtle diegetic foley calibration (museum-grade realism under speech, vivid hero events in pauses)
    ducked_foley = apply_lookahead_sidechain(
        foley_st,
        dry_voice,
        lookahead_ms=25.0,
        under_voice_db=-27.5,
        in_pause_db=-18.5,
        atk_ms=28.0,
        rel_ms=220.0,
        ref_active_bed=True,
    )

    n_min = min(velvet_voice.shape[0], ducked_music.shape[0], ducked_foley.shape[0])
    # Subtle continuous room air floor baked before loudnorm so final file is verified dead-on!
    room_air = make_room_air(n_min, level_dbfs=-58.0, seed=77)
    afn = min(n_min, int(round(0.45 * SR)))
    room_air[-afn:] *= np.linspace(1.0, 0.0, afn, dtype=np.float32)[:, None]

    combined = (velvet_voice[:n_min] + ducked_music[:n_min] + ducked_foley[:n_min] + room_air).astype(np.float32)

    master_wav = OUT_DIR / "babylon_master.wav"
    qa = two_pass_linear_loudnorm(
        combined,
        master_wav,
        target_lufs=-14.0,
        true_peak_db=-1.0,
        target_lra=10.0,
    )

    preview_mp3 = OUT_DIR / "babylon_master_preview.mp3"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(master_wav), "-c:a", "libmp3lame", "-b:a", "320k", str(preview_mp3)],
        check=True,
    )

    slots_payload = {
        "episode_id": spec["episode_id"],
        "title": spec["title"],
        "voice_engine": "ChatterboxTTS (anchor_bbc_velvet.wav)",
        "total_duration_s": round(total_dur_s, 3),
        "master_wav": str(master_wav),
        "master_preview_mp3": str(preview_mp3),
        "voice_dry_wav": str(OUT_DIR / "voice_dry.wav"),
        "master_qa": qa,
        "slots": slots,
    }
    slots_path = OUT_DIR / "slots.json"
    slots_path.write_text(json.dumps(slots_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== BABYLON V2 MASTER AUDIO QA ===", flush=True)
    print(
        f"Master: {master_wav} ({qa['duration_s']:.3f}s)\n"
        f"LUFS: {qa['output_i_lufs']:.2f} | True Peak: {qa['output_tp_db']:.2f} dBTP | "
        f"LRA: {qa['output_lra']:.2f} LU | Norm: {qa['norm_type']} | "
        f"L/R corr: {qa['stereo_corr']:+.3f} | Peak: {qa['peak_dbfs']:.2f} dBFS",
        flush=True,
    )
    print("\n=== 14-SHOT TIMING MAP (slots.json) ===", flush=True)
    for sl in slots:
        extra_s = f" | split@{sl['split_beat_start_s']:.2f}s" if "split_beat_start_s" in sl else ""
        print(
            f"  Shot {sl['id']:02d} [{sl['start_s']:5.2f} -> {sl['end_s']:5.2f}] "
            f"slot={sl['duration_s']:.2f}s (speech={sl['speech_s']:.2f}s, pause={sl['post_pause_s']:.2f}s) "
            f"| Flow {sl['flow_len_s']}s (est RIFE x{sl['est_rife_stretch_with_xfade']:.2f}){extra_s} | {sl['slug']}",
            flush=True,
        )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen-voice", action="store_true", help="Generate all 14 Chatterbox shots on GPU + assemble voice_dry_qa.mp3")
    ap.add_argument("--reroll", type=int, nargs="+", default=None, help="Re-generate ONLY specified shot IDs (1..14) on GPU + rebuild voice_dry_qa.mp3")
    ap.add_argument("--seed", type=int, default=None, help="Optional seed override for --reroll")
    ap.add_argument("--mix", action="store_true", help="Run CPU-only score, foley, sidechain & broadcast mastering from existing raw shots")
    ap.add_argument("--tts-worker", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--shots", type=int, nargs="+", default=None, help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.tts_worker:
        shot_ids = args.shots if args.shots else list(range(1, 15))
        _run_chatterbox_worker(shot_ids, RAW_DIR, seed_override=args.seed)
        return

    # Ensure orchestration runs under rifeenv
    if Path(sys.executable).resolve() != RIFE_PY.resolve():
        os.execv(str(RIFE_PY), [str(RIFE_PY), *sys.argv])

    if args.gen_voice or args.reroll:
        shot_ids = args.reroll if args.reroll else list(range(1, 15))
        cmd = [str(CHATTERBOX_PY), __file__, "--tts-worker", "--shots", *[str(s) for s in shot_ids]]
        if args.seed is not None:
            cmd += ["--seed", str(args.seed)]
        # Make sure GPU is visible ONLY to Chatterbox worker!
        env = {k: v for k, v in os.environ.items() if k != "CUDA_VISIBLE_DEVICES"}
        subprocess.run(cmd, env=env, check=True)
        assemble_voice_dry(write_qa_mp3=True)
        if not args.mix:
            return

    if args.mix:
        build_mix()
        return

    # Default: generate missing raw shots if needed, then mix
    missing = [sid for sid in range(1, 15) if not (RAW_DIR / f"shot_{sid:02d}.wav").exists()]
    if missing:
        cmd = [str(CHATTERBOX_PY), __file__, "--tts-worker", "--shots", *[str(s) for s in missing]]
        env = {k: v for k, v in os.environ.items() if k != "CUDA_VISIBLE_DEVICES"}
        subprocess.run(cmd, env=env, check=True)
    build_mix()


if __name__ == "__main__":
    main()
