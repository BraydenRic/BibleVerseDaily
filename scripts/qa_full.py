#!/home/lm1/rifeenv/bin/python
"""Unified $0 3-Layer Full-Motion Video & Audio-Sync QA Pipeline (`scripts/qa_full.py`).

Zero paid API cost — runs 100% locally on CPU + RTX 4070 Ti SUPER, combining:
  Layer 1 — Every-Frame Morph/Flicker Inspector (`~/.agents/skills/video-qa/scripts/video_qa.py`):
            Scans EVERY single frame (24-60fps) with an 8x6 local-region morph detector +
            2nd-order jerk detector and emits `anomalies_burst.png` ([f-2..f+2] 5-frame bursts)
            to catch 41ms disappearances/jumps/morphs.
  Layer 2 — Plumb-Line X-Ray + Silhouette Conservation + Audio Pop Detector (`scripts/qa_xray.py`):
            Generates 4x4 zoomed `xray.jpg` with fixed plumb lines, synced audio waveform,
            Before-vs-After Frame-0 cyan silhouette overlay, and stray intro/tail audio pop alerts.
  Layer 3 — Local GPU Oxford Synchformer AV-Sync Verification (`scripts/qa_synchformer.py`):
            Runs AudioSet Synchformer (`24-01-04T16-39-21`) in a single GPU batch load across
            all input videos to measure audio-visual offset (±0.1s precision) and `p(0.00s)`.

Usage:
    # Single clip:
    ~/rifeenv/bin/python scripts/qa_full.py clip.mp4 --out /tmp/qa_out

    # Batch of clips (loads GPU Synchformer ONCE for the whole batch!):
    ~/rifeenv/bin/python scripts/qa_full.py clip1.mp4 clip2.mp4 ... --out /tmp/qa_batch [--crop 0.28,0.86]

    # Skip Synchformer (e.g. silent clips):
    ~/rifeenv/bin/python scripts/qa_full.py clip.mp4 --out /tmp/qa_out --no-sync
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
VIDEO_QA_SCRIPT = Path.home() / ".agents/skills/video-qa/scripts/video_qa.py"
SYNC_PYTHON = Path("/home/lm1/88lab/tools/syncenv/bin/python")
SYNC_SCRIPT = REPO_ROOT / "scripts/qa_synchformer.py"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import qa_xray  # noqa: E402


def run_synchformer_batch(videos: list[Path], out_json: Path) -> dict[str, dict]:
    if not SYNC_PYTHON.exists() or not SYNC_SCRIPT.exists():
        return {}
    cmd = [str(SYNC_PYTHON), str(SYNC_SCRIPT), *(str(v) for v in videos), "--json", str(out_json)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0 or not out_json.exists():
        print(f"[WARN] Synchformer failed (rc={res.returncode}): {res.stderr[-400:]}", file=sys.stderr)
        return {}
    rows = json.loads(out_json.read_text())
    return {str(Path(r["path"]).resolve()): r for r in rows}


def run_video_qa(video: Path, clip_dir: Path, sample_fps: float, top_anomalies: int) -> dict:
    if not VIDEO_QA_SCRIPT.exists():
        return {"enabled": False, "reason": f"Missing {VIDEO_QA_SCRIPT}"}
    cmd = [
        sys.executable, str(VIDEO_QA_SCRIPT), str(video),
        "--out", str(clip_dir),
        "--fps", str(sample_fps),
        "--top-anomalies", str(top_anomalies),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    rep_path = clip_dir / "report.json"
    if res.returncode != 0 or not rep_path.exists():
        return {"enabled": False, "error": res.stderr[-300:]}
    return json.loads(rep_path.read_text())


def classify_sync(sync_row: dict | None) -> tuple[str, float]:
    if not sync_row:
        return "SKIPPED", -1.0
    p0 = next((x["prob"] for x in sync_row.get("top3", []) if abs(x["offset_sec"]) < 0.01), 0.0)
    top1 = abs(float(sync_row.get("top1_offset_sec", 0.0)))
    exp = abs(float(sync_row.get("expected_offset_sec", 0.0)))
    if top1 >= 0.20 and float(sync_row.get("top1_prob", 0.0)) >= 0.50:
        return "DESYNC", p0
    if exp >= 0.25:
        return "DESYNC", p0
    if p0 < 0.70 or exp > 0.08:
        return "WARN_SYNC", p0
    return "IN_SYNC", p0


def measure_indoor_specks(video: Path) -> tuple[float, int]:
    """Detect true transient 1-frame bright particle leaks (Veo indoor snow/rain/sparks) in lower-32% indoor foreground.

    Uses a motion-invariant 9x9 spatial-max transient filter so slow dolly push-ins over textured
    rugs/slate floors do NOT cause false positives, while floating snow/sparks jump out immediately.
    """
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0",
         "-show_entries", "stream=width,height", "-of", "csv=p=0", str(video)],
        capture_output=True, text=True, check=True,
    ).stdout.strip().split(",")
    w, h = int(probe[0]), int(probe[1])
    raw = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", str(video),
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True,
    ).stdout
    import cv2
    import numpy as np
    fs = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    if len(fs) < 4:
        return 0.0, 0
    crop = fs[:, int(h * 0.68):, :, :].astype(np.float32).mean(axis=3)
    kernel = np.ones((9, 9), np.uint8)
    dilated = np.stack([cv2.dilate(f, kernel) for f in crop], axis=0)
    # True isolated 1-frame bright pop: > 16 luma brighter than EVERY pixel in a 9x9 neighborhood in BOTH prev & next frames
    specks = ((crop[1:-1] - dilated[:-2]) > 16.0) & ((crop[1:-1] - dilated[2:]) > 16.0)
    per_frame = specks.sum(axis=(1, 2))
    return round(float(per_frame.mean()), 2), int(per_frame.max())


def main() -> None:
    ap = argparse.ArgumentParser(description="Unified $0 3-Layer Video & Audio-Sync QA")
    ap.add_argument("videos", nargs="+", type=Path)
    ap.add_argument("--out", required=True, type=Path, help="Output directory for QA sheets & qa_summary.json")
    ap.add_argument("--crop", default="0.28,0.86", help="Vertical ROI crop y0,y1 for X-Ray & Silhouette panel (use 0.0,1.0 for full frame)")
    ap.add_argument("--fps", type=float, default=6.0, help="Filmstrip FPS for video_qa.py (default: 6.0)")
    ap.add_argument("--top-anomalies", type=int, default=4, help="Top anomaly burst rows (default: 4)")
    ap.add_argument("--no-sync", action="store_true", help="Skip Synchformer AV-sync check (for silent videos)")
    ap.add_argument("--check-indoor-specks", action="store_true", help="Flag transient bright particle leaks (Veo indoor snow/rain) on indoor foreground")
    args = ap.parse_args()

    vids = [v.resolve() for v in args.videos]
    for v in vids:
        if not v.is_file():
            raise FileNotFoundError(f"Video not found: {v}")

    out_root = args.out.resolve()
    out_root.mkdir(parents=True, exist_ok=True)
    cy0, cy1 = (float(x) for x in args.crop.split(","))

    # Layer 3 first (single GPU batch load!) so sync metrics get stamped onto each X-Ray sheet!
    sync_map: dict[str, dict] = {}
    if not args.no_sync:
        print(f"[QA 1/3] Running local GPU Synchformer AV-sync on {len(vids)} clip(s)...", flush=True)
        sync_map = run_synchformer_batch(vids, out_root / "synchformer_batch.json")

    summary = []
    print(f"[QA 2/3] Running Every-Frame Anomaly Bursts + Silhouette X-Ray on {len(vids)} clip(s)...", flush=True)
    for idx, vp in enumerate(vids, 1):
        tag = f"{idx:02d}_{vp.stem[:42]}"
        clip_dir = out_root / tag
        clip_dir.mkdir(parents=True, exist_ok=True)

        vqa = run_video_qa(vp, clip_dir, args.fps, args.top_anomalies)
        sync_row = sync_map.get(str(vp))
        sync_grade, p0 = classify_sync(sync_row)

        xray_jpg = clip_dir / "xray.jpg"
        xray_res = qa_xray.build_xray(
            vp, xray_jpg, crop_y=(cy0, cy1), label=vp.stem, sync_info=sync_row,
        )

        # Collect automatic warning flags (always verify visually on anomalies_burst.png + xray.jpg!)
        alerts: list[str] = []
        if sync_grade == "DESYNC":
            alerts.append(f"AV_DESYNC(top1={sync_row['top1_offset_sec']:+.2f}s,p0={p0:.2f})")
        elif sync_grade == "WARN_SYNC":
            alerts.append(f"AV_SOFT_SYNC(p0={p0:.2f},exp={sync_row['expected_offset_sec']:+.2f}s)")
        if xray_res.get("sparse_audio"):
            alerts.append(f"SPARSE_AUDIO({xray_res.get('active_audio_sec', 0):.2f}s)")
        if xray_res.get("intro_pop_db") is not None:
            alerts.append(f"INTRO_AUDIO_POP({xray_res['intro_pop_db']}dB)")
        if xray_res.get("tail_pop_db") is not None:
            alerts.append(f"TAIL_AUDIO_POP({xray_res['tail_pop_db']}dB)")
        if vqa.get("freezes"):
            alerts.append(f"FREEZE({len(vqa['freezes'])})")
        if vqa.get("black_frames") or vqa.get("white_frames"):
            alerts.append("FLASH_FRAME")
        indoor_specks_mean, indoor_specks_max = (None, None)
        if args.check_indoor_specks:
            indoor_specks_mean, indoor_specks_max = measure_indoor_specks(vp)
            if indoor_specks_mean > 4.0:
                alerts.append(f"INDOOR_PARTICLE_LEAK(mean={indoor_specks_mean}/f,max={indoor_specks_max})")
        top_anom = vqa.get("top_anomalies", [])
        max_anom = float(vqa.get("stats", {}).get("max_anomaly_score", 0.0))

        row = {
            "index": idx,
            "name": vp.name,
            "path": str(vp),
            "sync_grade": sync_grade,
            "sync_p0": round(p0, 3),
            "sync": sync_row,
            "peak_db": xray_res["peak_db"],
            "loud_range": xray_res["loud_range"],
            "active_audio_sec": xray_res.get("active_audio_sec"),
            "sparse_audio": xray_res.get("sparse_audio"),
            "intro_pop_db": xray_res["intro_pop_db"],
            "tail_pop_db": xray_res["tail_pop_db"],
            "silhouette": xray_res["silhouette"],
            "indoor_specks_mean": indoor_specks_mean,
            "indoor_specks_max": indoor_specks_max,
            "max_anomaly_score": round(max_anom, 1),
            "top_anomalies": top_anom,
            "alerts": alerts,
            "inspect_files": {
                "anomalies_burst": str(clip_dir / "anomalies_burst.png"),
                "xray": str(xray_jpg),
            },
        }
        summary.append(row)

    summary_path = out_root / "qa_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2))

    print("\n" + "=" * 124)
    print(f"{'#':>2s} | {'CLIP':44s} | {'SYNC':9s} | {'p0':>4s} | {'PK dB':>6s} | {'SIL MAD':>7s} | {'MAX ANOM':>8s} | ALERTS")
    print("-" * 124)
    for r in summary:
        al = ", ".join(r["alerts"]) if r["alerts"] else "CLEAN_AUTO"
        print(
            f"{r['index']:2d} | {r['name'][:44]:44s} | {r['sync_grade']:9s} | {r['sync_p0']:4.2f} | "
            f"{r['peak_db']:+5.1f}  | {r['silhouette']['subject_mad']:7.1f} | {r['max_anomaly_score']:8.1f} | {al}"
        )
    print("=" * 124)
    print(f"Summary JSON: {summary_path}")
    print("MANDATORY VISUAL SIGN-OFF: Always inspect BOTH `anomalies_burst.png` AND `xray.jpg` for every clip before PASS!")


if __name__ == "__main__":
    main()
