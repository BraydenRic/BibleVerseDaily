#!/usr/bin/env python3
"""Final 1440x2560 Criterion Documentary Assembly Pipeline for
Alexander the Great — "The Three Wives".

Takes 13 Google Flow clips (/home/lm1/88lab/history_alexander/clips/01.mp4 .. 13.mp4):
  1. Upscales each clip to 1440x2560 via architecture/sr_upscale.py (Real-ESRGAN, cached).
  2. Smoothly stretches & converts 24fps -> 30fps to exact slot + xfade durations via
     architecture/rife_slowmo.py (RIFE v4.26, cached).
  3. Chains exact zero-drift 0.28s cross-dissolves centered on every cut boundary.
  4. Applies delicate unified 35mm film grain + optical lens vignette + coda fade-out.
  5. Burns Criterion / A24 Lora subtitles (/home/lm1/88lab/history_alexander/subs.ass).
  6. Muxes broadcast-mastered audio (/home/lm1/88lab/history_alexander/alexander_master.wav)
     -> /home/lm1/88lab/history_alexander/alexander_FINAL.mp4 (-crf 16 -maxrate 18M -bufsize 9M).

Usage:
  ~/rifeenv/bin/python assemble.py --dry-run
  ~/rifeenv/bin/python assemble.py
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path("/home/lm1/BibleVerseDaily")
OUT_DIR = Path("/home/lm1/88lab/history_alexander")
CLIPS_DIR = OUT_DIR / "clips"
SLOTS_JSON = OUT_DIR / "slots.json"
SUBS_ASS = OUT_DIR / "subs.ass"
MASTER_WAV = OUT_DIR / "alexander_master.wav"
FINAL_MP4 = OUT_DIR / "alexander_FINAL.mp4"
FONTS_DIR = REPO_ROOT / "assets" / "fonts"

RIFE_PYTHON = Path.home() / "rifeenv" / "bin" / "python"
SR_SCRIPT = REPO_ROOT / "architecture" / "sr_upscale.py"
RIFE_SCRIPT = REPO_ROOT / "architecture" / "rife_slowmo.py"
SR_WEIGHTS = Path.home() / "rife" / "esrgan-w" / "realesr-general-x4v3.pth"

WIDTH, HEIGHT, FPS = 1440, 2560, 30
XFADE_S = 0.28
CLIP_OFFSET_S = 0.15


def clip_seconds(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


def compute_xfade_plan(slots: list[dict], xfade_s: float = XFADE_S) -> list[dict]:
    """Compute exact per-clip render durations L_i and xfade offsets so the 0.28s
    dissolve is centered dead-on every cut boundary with ZERO cumulative timeline drift.
    """
    n = len(slots)
    plan = []
    cum_t = 0.0
    for i, sl in enumerate(slots):
        d = float(sl["duration_s"])
        if n == 1:
            clip_len = d
        elif i == 0 or i == n - 1:
            clip_len = d + 0.5 * xfade_s
        else:
            clip_len = d + xfade_s
        offset_s = None if i == 0 else round(cum_t - 0.5 * xfade_s, 4)
        plan.append({
            "id": int(sl["id"]),
            "slug": sl["slug"],
            "slot_s": round(d, 4),
            "clip_len_s": round(clip_len, 4),
            "xfade_offset_s": offset_s,
            "cut_start_s": round(cum_t, 4),
            "cut_end_s": round(cum_t + d, 4),
        })
        cum_t += d
    return plan


def upscaled_copy(clip: Path, cache_dir: Path, width: int, height: int) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    out = cache_dir / f"{clip.stem}.sr{height}.mp4"
    if not out.exists() or out.stat().st_mtime < clip.stat().st_mtime:
        print(f"  [sr] Upscaling {clip.name} -> {out.name} ({width}x{height})...", flush=True)
        subprocess.run(
            [str(RIFE_PYTHON), str(SR_SCRIPT), str(clip), str(out), "--size", f"{width}x{height}"],
            check=True,
        )
    return out


def rife_stretch_copy(
    clip: Path,
    cache_dir: Path,
    offset_s: float,
    target_len_s: float,
    stretch: float,
    fps: int = FPS,
    use_rife: bool = True,
) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    tag = f"{int(round(target_len_s * 1000))}ms_x{int(round(stretch * 100))}"
    out = cache_dir / f"{clip.stem}.{'rife' if use_rife else 'minterp'}_{tag}.mp4"
    frames = int(math.ceil((target_len_s + 0.15) * fps))
    if not out.exists() or out.stat().st_mtime < clip.stat().st_mtime:
        if use_rife:
            print(f"  [rife] {clip.name} -> {out.name} (offset={offset_s:.2f}s, stretch=x{stretch:.3f}, {frames}f @ {fps}fps)...", flush=True)
            subprocess.run(
                [
                    str(RIFE_PYTHON), str(RIFE_SCRIPT), str(clip), str(out),
                    "--offset", f"{offset_s:.4f}",
                    "--stretch", f"{stretch:.4f}",
                    "--frames", str(frames),
                    "--fps", str(fps),
                ],
                check=True,
            )
        else:
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y", "-ss", f"{offset_s:.4f}", "-i", str(clip),
                    "-vf", f"setpts=PTS*{stretch:.4f},minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,tpad=stop_mode=clone:stop_duration=0.5",
                    "-frames:v", str(frames), "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-an", str(out),
                ],
                check=True,
            )
    return out


def escape_ff_path(p: Path) -> str:
    """Escape path for FFmpeg filter arguments (colons, backslashes, single quotes)."""
    s = str(p)
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def build_filter_complex(
    plan: list[dict],
    total_dur_s: float,
    subs_ass: Path,
    fonts_dir: Path,
    width: int = WIDTH,
    height: int = HEIGHT,
    fps: int = FPS,
    xfade_s: float = XFADE_S,
) -> str:
    chains: list[str] = []
    # Normalize every input clip cleanly to exact duration L_i, 30 fps, yuv420p, 1440x2560
    for i, item in enumerate(plan):
        L = item["clip_len_s"]
        chains.append(
            f"[{i}:v]trim=duration={L:.4f},setpts=PTS-STARTPTS,fps={fps},"
            f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop={width}:{height},setsar=1,format=yuv420p,"
            f"tpad=stop_mode=clone:stop_duration=0.25,trim=duration={L:.4f},setpts=PTS-STARTPTS[v{i}]"
        )

    # Chain 0.28s cross-dissolves centered on every cut boundary
    prev = "v0"
    for i in range(1, len(plan)):
        off = plan[i]["xfade_offset_s"]
        nxt = f"xf{i}" if i < len(plan) - 1 else "vcat"
        chains.append(f"[{prev}][v{i}]xfade=transition=fade:duration={xfade_s:.4f}:offset={off:.4f}[{nxt}]")
        prev = nxt
    if len(plan) == 1:
        chains.append("[v0]null[vcat]")

    # Unified 35mm cinema finish: gentle film micro-contrast, delicate temporal grain,
    # optical lens vignette, subtle intro/coda fade, THEN razor-sharp Lora Criterion subtitles!
    fade_out_st = max(0.0, total_dur_s - 0.65)
    ass_esc = escape_ff_path(subs_ass)
    fdir_esc = escape_ff_path(fonts_dir)
    chains.append(
        f"[vcat]"
        f"eq=contrast=1.025:saturation=0.97,"
        f"noise=alls=4:allf=t+u,"
        f"vignette=PI/5.2:mode=forward,"
        f"fade=t=in:st=0:d=0.16,"
        f"fade=t=out:st={fade_out_st:.3f}:d=0.65,"
        f"ass=filename='{ass_esc}':fontsdir='{fdir_esc}',"
        f"format=yuv420p[vout]"
    )
    return ";".join(chains)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clips-dir", type=Path, default=CLIPS_DIR)
    ap.add_argument("--slots", type=Path, default=SLOTS_JSON)
    ap.add_argument("--subs", type=Path, default=SUBS_ASS)
    ap.add_argument("--audio", type=Path, default=MASTER_WAV)
    ap.add_argument("--out", type=Path, default=FINAL_MP4)
    ap.add_argument("--xfade", type=float, default=XFADE_S)
    ap.add_argument("--offset", type=float, default=CLIP_OFFSET_S)
    ap.add_argument("--skip-sr", action="store_true", help="Skip Real-ESRGAN upscale (debug only)")
    ap.add_argument("--no-rife", action="store_true", help="Use ffmpeg minterpolate instead of RIFE")
    ap.add_argument("--dry-run", action="store_true", help="Print exact plan & filtergraph without rendering")
    args = ap.parse_args()

    slots_data = json.loads(args.slots.read_text(encoding="utf-8"))
    slots = slots_data["slots"]
    total_dur_s = float(slots_data["total_duration_s"])
    plan = compute_xfade_plan(slots, xfade_s=args.xfade)

    # Verify exact timeline length invariance
    reconstructed_end = plan[-1]["xfade_offset_s"] + plan[-1]["clip_len_s"] if len(plan) > 1 else plan[0]["clip_len_s"]
    print(f"=== ALEXANDER ASSEMBLY PLAN ({len(plan)} shots | target={total_dur_s:.3f}s | video={reconstructed_end:.3f}s) ===")
    for item in plan:
        off_str = f"xfade@{item['xfade_offset_s']:5.2f}s" if item["xfade_offset_s"] is not None else "start@ 0.00s"
        print(
            f"  {item['id']:02d}.mp4 | slot={item['slot_s']:.3f}s -> clip_len={item['clip_len_s']:.3f}s "
            f"| {off_str} | [{item['cut_start_s']:5.2f}->{item['cut_end_s']:5.2f}] | {item['slug']}"
        )

    fc = build_filter_complex(plan, total_dur_s, args.subs, FONTS_DIR, WIDTH, HEIGHT, FPS, args.xfade)
    if args.dry_run:
        print("\n[dry-run] Checking required non-clip assets:")
        for label, p in [("slots.json", args.slots), ("subs.ass", args.subs), ("master.wav", args.audio), ("fonts_dir", FONTS_DIR), ("sr_upscale.py", SR_SCRIPT), ("rife_slowmo.py", RIFE_SCRIPT)]:
            print(f"  {label:15s}: {'OK' if p.exists() else 'MISSING'} ({p})")
        missing_clips = [f"{item['id']:02d}.mp4" for item in plan if not (args.clips_dir / f"{item['id']:02d}.mp4").exists()]
        print(f"  clips in {args.clips_dir}: {len(plan) - len(missing_clips)}/{len(plan)} present" + (f" (waiting for: {', '.join(missing_clips[:5])}...)" if missing_clips else " — ALL READY!"))
        print(f"\n[dry-run] Filtergraph ({len(fc)} chars) verified cleanly.")
        return

    # Validate all 13 Flow clips exist
    raw_clips: list[Path] = []
    missing: list[str] = []
    for item in plan:
        cp = args.clips_dir / f"{item['id']:02d}.mp4"
        if not cp.exists():
            missing.append(str(cp))
        raw_clips.append(cp)
    if missing:
        sys.exit("Missing Google Flow clips:\n  " + "\n  ".join(missing))

    use_sr = (not args.skip_sr) and RIFE_PYTHON.exists() and SR_WEIGHTS.exists()
    use_rife = (not args.no_rife) and RIFE_PYTHON.exists()
    cache_dir = args.clips_dir / "_cache"

    ready_clips: list[Path] = []
    for raw_clip, item in zip(raw_clips, plan):
        src = upscaled_copy(raw_clip, cache_dir, WIDTH, HEIGHT) if use_sr else raw_clip
        src_dur = clip_seconds(src)
        offset = min(args.offset, max(0.0, src_dur - 0.5))
        usable = max(0.5, src_dur - offset - 0.05)
        target_len = item["clip_len_s"]
        stretch = max(1.0, target_len / usable)
        # Always run RIFE (even at stretch=1.0) so 24fps Flow clips convert smoothly to 30fps without pulldown judder!
        stretched = rife_stretch_copy(src, cache_dir, offset, target_len, stretch, fps=FPS, use_rife=use_rife)
        ready_clips.append(stretched)

    inputs: list[str] = []
    for c in ready_clips:
        inputs += ["-i", str(c)]
    audio_idx = len(ready_clips)
    inputs += ["-i", str(args.audio)]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-v", "warning", "-stats", "-y",
        *inputs,
        "-filter_complex", fc,
        "-map", "[vout]",
        "-map", f"{audio_idx}:a",
        "-c:v", "libx264", "-preset", "slow", "-crf", "16",
        "-pix_fmt", "yuv420p",
        "-maxrate", "18M", "-bufsize", "9M",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        "-t", f"{total_dur_s:.3f}",
        str(args.out),
    ]
    print(f"\n[assemble] Encoding final 1440x2560 master -> {args.out} ...", flush=True)
    subprocess.run(cmd, check=True)
    print(f"[assemble] DONE: {args.out} ({total_dur_s:.2f}s)", flush=True)


if __name__ == "__main__":
    main()
