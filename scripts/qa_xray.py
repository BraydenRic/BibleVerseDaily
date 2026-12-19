#!/home/lm1/rifeenv/bin/python
"""High-Precision Visual + Audio-Sync + Silhouette-Conservation X-Ray QA Tool (`scripts/qa_xray.py`).

Solves the 1-fps blind spot of raw video inspection by generating a high-resolution
4x4 zoomed 16-frame X-Ray contact sheet (~3 fps across the action window) PLUS a
Before-vs-After Silhouette Conservation strip with:
  1. Fixed color-coded vertical & horizontal plumb lines (catches sideways blade/object
     phase-over, shallow cuts, camera zoom/drift, and volume shrinking instantaneously).
  2. Synchronized audio transient analysis: stamps bright `AUDIO PEAK (dB)` badges
     directly onto the exact video frame(s) where loud crunches/taps occur + draws a
     full timeline waveform bar at the bottom with all 16 frame markers.
  3. Stray tail/intro audio pop detector (catches Omni 1.2 Flash's 5.5s end-of-clip pops
     and loudnorm-pumped silent intro blasts when visual motion is near-zero).
  4. Before (t=0.10s) vs After (settled end) Silhouette Conservation panel: overlays
     Frame-0 cyan edge contour onto the final frame and highlights mass/geometry drift.
  5. Frame-to-frame pixel-diff spike detector flagging sudden mid-clip glitches.

Usage:
    ~/rifeenv/bin/python scripts/qa_xray.py <video.mp4> <out.jpg> [--crop 0.28,0.86]
    ~/rifeenv/bin/python scripts/qa_xray.py <reel.mp4> <out.jpg> --start 6.0 --end 12.0
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def load_audio_envelope(path: Path, t_start: float, t_end: float, sr: int = 16000) -> tuple[np.ndarray, int]:
    """Return 1D float32 mono waveform for [t_start, t_end] and sample rate."""
    dur = max(0.1, t_end - t_start)
    cmd = [
        "ffmpeg", "-nostdin", "-v", "error",
        "-ss", f"{t_start:.3f}", "-t", f"{dur:.3f}", "-i", str(path),
        "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-",
    ]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0 or not res.stdout:
        return np.zeros(int(dur * sr), dtype=np.float32), sr
    return np.frombuffer(res.stdout, dtype=np.float32), sr


def load_video_frames(path: Path, t_start: float, t_end: float) -> tuple[list[tuple[float, np.ndarray]], float]:
    """Decode all frames in [t_start, t_end] using OpenCV for exact timestamps & glitch detection."""
    cap = cv2.VideoCapture(str(path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    f0 = max(0, int(round(t_start * fps)))
    f1 = int(round(t_end * fps))
    cap.set(cv2.CAP_PROP_POS_FRAMES, f0)
    frames: list[tuple[float, np.ndarray]] = []
    idx = f0
    while idx < f1:
        ok, bgr = cap.read()
        if not ok:
            break
        t_rel = (idx - f0) / fps
        frames.append((t_rel, cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)))
        idx += 1
    cap.release()
    return frames, fps


def build_silhouette_panel(
    roi_before: np.ndarray,
    roi_after: np.ndarray,
    panel_w: int,
    panel_h: int,
) -> tuple[Image.Image, dict]:
    """Build 3-column Before | After | Frame-0 Contour Overlay + Change Heatmap strip."""
    b_res = cv2.resize(roi_before, (panel_w, panel_h), interpolation=cv2.INTER_AREA)
    a_res = cv2.resize(roi_after, (panel_w, panel_h), interpolation=cv2.INTER_AREA)

    # Edge contour of Before (Frame 0) overlaid in bright cyan onto After (final frame)
    b_gray = cv2.cvtColor(b_res, cv2.COLOR_RGB2GRAY)
    a_gray = cv2.cvtColor(a_res, cv2.COLOR_RGB2GRAY)
    b_edges = cv2.Canny(cv2.GaussianBlur(b_gray, (5, 5), 0), 45, 130)
    b_edges = cv2.dilate(b_edges, np.ones((2, 2), np.uint8), iterations=1)

    overlay = a_res.copy()
    overlay[b_edges > 0] = (0, 245, 255)

    # Pixel diff heatmap in lower subject band (y 38%..92% of ROI) to spot shrunk/vanished chunks
    diff = np.mean(np.abs(a_res.astype(np.float32) - b_res.astype(np.float32)), axis=2)
    diff_norm = np.clip(diff / 60.0, 0.0, 1.0)
    heat = (a_res.astype(np.float32) * 0.45).astype(np.uint8)
    heat[:, :, 0] = np.clip(heat[:, :, 0] + (diff_norm * 220).astype(np.uint8), 0, 255)
    heat[:, :, 2] = np.clip(heat[:, :, 2] + (diff_norm * 140).astype(np.uint8), 0, 255)
    heat[b_edges > 0] = (0, 245, 255)

    # Measure camera stability on top/bottom border margins (excluding moving hands)
    y_sub0, y_sub1 = int(panel_h * 0.40), int(panel_h * 0.92)
    sub_b = b_gray[y_sub0:y_sub1]
    sub_a = a_gray[y_sub0:y_sub1]
    # Foreground non-background edge density retention proxy (before vs after)
    eb = float((cv2.Canny(sub_b, 40, 120) > 0).mean())
    ea = float((cv2.Canny(sub_a, 40, 120) > 0).mean())
    edge_ratio = round(ea / max(eb, 1e-5), 2)
    sub_mad = round(float(np.mean(np.abs(sub_a.astype(np.float32) - sub_b.astype(np.float32)))), 1)

    strip = Image.new("RGB", (panel_w * 4, panel_h), (14, 14, 18))
    imgs = [
        (Image.fromarray(b_res), "BEFORE (t~0.1s)  — Reference Geometry"),
        (Image.fromarray(a_res), "AFTER (Settled End)  — Final Geometry"),
        (Image.fromarray(overlay), "SILHOUETTE CHECK (Cyan = Frame-0 Outline)"),
        (Image.fromarray(heat), f"CHANGE MAP (Subject MAD={sub_mad}, EdgeRatio={edge_ratio})"),
    ]
    for idx, (im, cap) in enumerate(imgs):
        dr = ImageDraw.Draw(im)
        dr.rectangle([4, 4, min(panel_w - 4, 8 + len(cap) * 6), 22], fill=(0, 0, 0))
        dr.text((8, 7), cap, fill=(0, 245, 255) if idx >= 2 else (255, 235, 100))
        dr.rectangle([0, 0, panel_w - 1, panel_h - 1], outline=(70, 80, 100), width=1)
        strip.paste(im, (idx * panel_w, 0))

    return strip, {"subject_mad": sub_mad, "edge_retention_ratio": edge_ratio}


def build_xray(
    video_path: Path,
    out_jpg: Path,
    t_start: float = 0.0,
    t_end: float | None = None,
    crop_y: tuple[float, float] = (0.28, 0.86),
    label: str = "",
    sync_info: dict | None = None,
) -> dict:
    total_dur = probe_duration(video_path)
    if t_end is None or t_end > total_dur:
        t_end = total_dur
    dur = max(0.2, t_end - t_start)

    frames, fps = load_video_frames(video_path, t_start, t_end)
    if len(frames) < 2:
        raise RuntimeError(f"Too few frames decoded from {video_path} [{t_start}..{t_end}]")

    wav, sr = load_audio_envelope(video_path, t_start, t_end)
    overall_peak = float(np.max(np.abs(wav))) if len(wav) else 0.0
    overall_peak_db = 20.0 * math.log10(max(overall_peak, 1e-6))

    # Compute per-frame motion delta (mean abs pixel diff on downsampled ROI)
    h0, w0 = frames[0][1].shape[:2]
    y0_px = int(round(h0 * crop_y[0]))
    y1_px = int(round(h0 * crop_y[1]))
    diffs = [0.0]
    prev_small = cv2.resize(frames[0][1][y0_px:y1_px], (160, 160)).astype(np.float32)
    for _, rgb in frames[1:]:
        cur_small = cv2.resize(rgb[y0_px:y1_px], (160, 160)).astype(np.float32)
        diffs.append(float(np.mean(np.abs(cur_small - prev_small))))
        prev_small = cur_small
    diffs_arr = np.array(diffs, dtype=np.float32)
    med_diff = float(np.median(diffs_arr[1:])) if len(diffs_arr) > 2 else 1.0
    glitch_frames = [
        (frames[i][0], float(diffs_arr[i]))
        for i in range(2, len(frames) - 1)
        if diffs_arr[i] > max(6.0, med_diff * 3.4)
    ]

    # Sample 16 dense frames across the clip
    if dur >= 5.5:
        sample_ts = [0.05, 0.40, 0.75, 1.10, 1.40, 1.70, 2.00, 2.30, 2.60, 2.90, 3.20, 3.55, 3.95, 4.40, 4.90, min(dur - 0.15, 5.55)]
    else:
        sample_ts = list(np.linspace(0.05, max(0.1, dur - 0.10), 16))

    # Audio peak per 0.05s bin
    win = max(1, int(0.05 * sr))
    n_bins = max(1, len(wav) // win)
    bin_peaks = np.array([
        float(np.max(np.abs(wav[b * win : (b + 1) * win]))) if (b + 1) * win <= len(wav) else 0.0
        for b in range(n_bins)
    ], dtype=np.float32)
    bin_db = 20.0 * np.log10(np.maximum(bin_peaks, 1e-6))

    loud_thresh_db = max(-18.0, overall_peak_db - 10.0)
    loud_times = [round(b * 0.05, 2) for b in range(n_bins) if bin_db[b] >= loud_thresh_db]

    # Active audio duration (bins within 18 dB of clip peak, excluding tail pops > 5.2s)
    # Catches single-needle / silent-cut defects (e.g. old R4 V1 RainbowPrism = 0.10s) with 0 false positives
    active_thresh_db = max(-32.0, overall_peak_db - 18.0)
    active_bins = [b for b in range(n_bins) if (b * 0.05 < 5.20) and (bin_db[b] >= active_thresh_db)]
    active_audio_sec = round(len(active_bins) * 0.05, 2)
    sparse_audio = active_audio_sec < 0.25

    # Detect stray tail pop (loud spike in last 0.85s while motion is near-still)
    tail_pop_db = None
    if dur >= 4.5:
        t_tail_start = max(dur - 0.85, 4.8)
        tail_bins = [b for b in range(n_bins) if b * 0.05 >= t_tail_start]
        tail_frames_idx = [i for i, (ft, _) in enumerate(frames) if ft >= t_tail_start]
        if tail_bins and tail_frames_idx:
            t_max_db = float(np.max(bin_db[tail_bins]))
            t_mean_motion = float(np.mean(diffs_arr[tail_frames_idx]))
            # Quiet/still ending (< 1.5 mean pixel delta) yet loud audio spike (> -16 dB)
            if t_max_db > -16.0 and t_mean_motion < 1.8:
                tail_pop_db = round(t_max_db, 1)

    # Detect loud intro blast (t < 0.45s > -12 dB while motion < 1.5)
    intro_pop_db = None
    intro_bins = [b for b in range(n_bins) if b * 0.05 <= 0.45]
    intro_fidx = [i for i, (ft, _) in enumerate(frames) if 0.04 <= ft <= 0.45]
    if intro_bins and intro_fidx:
        i_max_db = float(np.max(bin_db[intro_bins]))
        i_mean_motion = float(np.mean(diffs_arr[intro_fidx]))
        if i_max_db > -12.0 and i_mean_motion < 1.5:
            intro_pop_db = round(i_max_db, 1)

    tile_w = 400
    roi_h = y1_px - y0_px
    tile_h = int(round(tile_w * roi_h / w0))
    tiles: list[Image.Image] = []

    for i_s, ts in enumerate(sample_ts):
        best_idx = min(range(len(frames)), key=lambda k: abs(frames[k][0] - ts))
        actual_t, rgb = frames[best_idx]
        roi = rgb[y0_px:y1_px, :, :]
        im = Image.fromarray(roi).resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        dr = ImageDraw.Draw(im)

        v_specs = [
            (0.30, (120, 120, 120)),
            (0.40, (90, 170, 255)),
            (0.50, (255, 55, 55)),
            (0.60, (0, 240, 255)),
            (0.70, (255, 220, 40)),
            (0.80, (120, 120, 120)),
        ]
        for pct, col in v_specs:
            x = int(round(tile_w * pct))
            dr.line([(x, 0), (x, tile_h)], fill=col, width=1)
            if i_s == 0:
                dr.text((x + 2, tile_h - 14), f"{int(pct*100)}", fill=col)

        for hpct in (0.50, 0.65, 0.80):
            y = int(round(tile_h * hpct))
            dr.line([(0, y), (tile_w, y)], fill=(80, 255, 120), width=1)

        s0 = max(0, int((actual_t - 0.16) * sr))
        s1 = min(len(wav), int((actual_t + 0.16) * sr))
        loc_peak = float(np.max(np.abs(wav[s0:s1]))) if s1 > s0 else 0.0
        loc_db = 20.0 * math.log10(max(loc_peak, 1e-6))
        near_glitch = any(abs(gt - actual_t) <= 0.18 for gt, _ in glitch_frames)

        dr.rectangle([4, 4, 72, 22], fill=(0, 0, 0))
        dr.text((8, 7), f"t={actual_t:.2f}s", fill=(255, 255, 0))

        if loc_db >= loud_thresh_db and loc_db > -20.0:
            dr.rectangle([tile_w - 94, 4, tile_w - 4, 22], fill=(210, 20, 20))
            dr.text((tile_w - 90, 7), f"SND {loc_db:.1f}dB", fill=(255, 255, 255))
        else:
            dr.rectangle([tile_w - 72, 4, tile_w - 4, 22], fill=(20, 20, 20))
            dr.text((tile_w - 68, 7), f"{loc_db:.0f}dB", fill=(150, 150, 150))

        if near_glitch:
            dr.rectangle([4, 26, 98, 44], fill=(255, 130, 0))
            dr.text((8, 29), "MOTION SPIKE", fill=(0, 0, 0))

        dr.rectangle([0, 0, tile_w - 1, tile_h - 1], outline=(50, 50, 50), width=1)
        tiles.append(im)

    # Build Before-vs-After Silhouette Conservation Strip
    idx_before = min(range(len(frames)), key=lambda k: abs(frames[k][0] - 0.10))
    t_settled = min(dur - 0.25, 5.10) if dur >= 5.2 else max(0.2, dur - 0.15)
    idx_after = min(range(len(frames)), key=lambda k: abs(frames[k][0] - t_settled))
    sil_strip, sil_stats = build_silhouette_panel(
        frames[idx_before][1][y0_px:y1_px],
        frames[idx_after][1][y0_px:y1_px],
        tile_w,
        tile_h,
    )

    footer_h = 128
    grid_w = tile_w * 4
    grid_h = tile_h * 4
    canvas = Image.new("RGB", (grid_w, grid_h + tile_h + footer_h), (14, 14, 18))
    for idx, im in enumerate(tiles):
        canvas.paste(im, ((idx % 4) * tile_w, (idx // 4) * tile_h))
    canvas.paste(sil_strip, (0, grid_h))

    y_foot = grid_h + tile_h
    dr = ImageDraw.Draw(canvas)
    hdr = label or f"{video_path.name} [{t_start:.1f}s..{t_end:.1f}s]"
    loud_range = f"{loud_times[0]:.2f}s..{loud_times[-1]:.2f}s" if loud_times else "SILENT"
    gl_str = ", ".join(f"{gt:.2f}s({gv:.1f})" for gt, gv in glitch_frames[:4]) if glitch_frames else "none"
    flags = []
    if sparse_audio:
        flags.append(f"SPARSE_AUDIO({active_audio_sec:.2f}s)")
    if intro_pop_db is not None:
        flags.append(f"INTRO_AUDIO_POP({intro_pop_db}dB)")
    if tail_pop_db is not None:
        flags.append(f"TAIL_AUDIO_POP({tail_pop_db}dB)")
    flag_str = " | ".join(flags) if flags else "clean"

    sync_str = ""
    if sync_info:
        p0 = next((x["prob"] for x in sync_info.get("top3", []) if abs(x["offset_sec"]) < 0.01), 0.0)
        sync_str = (
            f"  |  SYNCHFORMER: {sync_info.get('verdict')} "
            f"top1={sync_info.get('top1_offset_sec'):+.2f}s p0={p0:.2f} exp={sync_info.get('expected_offset_sec'):+.2f}s"
        )

    dr.text(
        (14, y_foot + 8),
        f"X-RAY QA: {hdr}  |  Peak={overall_peak_db:.1f}dB  |  Loud={loud_range}  |  Spikes={gl_str}",
        fill=(240, 240, 245),
    )
    dr.text(
        (14, y_foot + 24),
        f"AUDIO FLAGS: {flag_str}  |  SILHOUETTE: MAD={sil_stats['subject_mad']} EdgeRatio={sil_stats['edge_retention_ratio']}{sync_str}",
        fill=(255, 130, 100) if flags else (120, 240, 180),
    )

    wx0, wx1 = 20, grid_w - 20
    wy0, wy1 = y_foot + 46, y_foot + footer_h - 18
    dr.rectangle([wx0, wy0, wx1, wy1], fill=(26, 26, 34), outline=(70, 70, 85))
    mid_y = (wy0 + wy1) // 2
    half_h = (wy1 - wy0) // 2 - 2
    for b in range(n_bins):
        x = wx0 + int((b / max(1, n_bins)) * (wx1 - wx0))
        amp = float(bin_peaks[b]) / max(overall_peak, 1e-4)
        bar_h = int(amp * half_h)
        col = (255, 70, 70) if bin_db[b] >= loud_thresh_db else (80, 190, 255)
        dr.line([(x, mid_y - bar_h), (x, mid_y + bar_h)], fill=col, width=2)
    for ts in sample_ts:
        x = wx0 + int((ts / dur) * (wx1 - wx0))
        dr.line([(x, wy0), (x, wy1)], fill=(255, 230, 80), width=1)
        dr.text((x - 10, wy1 + 2), f"{ts:.1f}", fill=(200, 200, 140))

    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_jpg, quality=90)
    return {
        "out": str(out_jpg),
        "duration_sec": round(dur, 3),
        "peak_db": round(overall_peak_db, 1),
        "loud_range": loud_range,
        "active_audio_sec": active_audio_sec,
        "sparse_audio": sparse_audio,
        "glitch_count": len(glitch_frames),
        "glitches": gl_str,
        "intro_pop_db": intro_pop_db,
        "tail_pop_db": tail_pop_db,
        "silhouette": sil_stats,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video", type=Path)
    ap.add_argument("out_jpg", type=Path)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--crop", type=str, default="0.28,0.86")
    ap.add_argument("--label", type=str, default="")
    args = ap.parse_args()
    cy0, cy1 = (float(x) for x in args.crop.split(","))
    res = build_xray(args.video, args.out_jpg, args.start, args.end, (cy0, cy1), args.label)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
