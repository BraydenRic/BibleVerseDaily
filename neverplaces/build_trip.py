"""Put a never.places "how was your trip?" walker Reel together (vertical 9:16).

    python -m neverplaces.build_trip neverplaces/reels/04 [trip.json]

Reads <folder>/trip.json:
  "song", "song_start", "gain_db"   the music (neverplaces/sounds/)
  "intro": [{"clip": "clips/portal.mp4", "start": s, "end": s, "speed": x,
             "zoom_per_s": z, "blur": r, "contrast": c, "match": true}, …]
            (zoom_per_s: digital push-in per clip-second; blur/contrast: set a
            clip's look by hand; match: fit blur + per-channel colour so its first
            frame matches the previous clip's last frame, overriding blur/contrast)
  "xfade_frames" (per intro segment) dissolve in from the previous clip's last frame
  "intro_blend"  true: mix neighbouring clip frames (no repeated frames)
            segments played back to back from Reel time 0; the last one is
            cut/extended so the intro ends exactly on the first cut (the drop)
  "cuts"    SONG times of the cuts: the first is the drop (end of the
            intro), the last is the end of the Reel
  "shots"   one per gap between cuts: {"walk": "clips/01.mp4",
            "world": "worlds/01-bridge.jpg", "start": s}
            each shot = that walk clip keyed over that world with the depth
            dolly (tools/parallax.py) running over the shot
  "area", "near", "far", "size", "fps"   compositing/motion settings
  "out"     output file (default reel.mp4)

Shots are rendered as frames (walk clip resampled to the Reel's fps at the
shot's own time), so every cut lands on its exact frame.
Needs torch + transformers for the depth maps the first time (cached as
<world>.depth.png): run with the scratch venv's python.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "tools"))
from parallax import Dolly          # noqa: E402
from walkercomp import composite    # noqa: E402


def read_frames(path: Path) -> tuple[np.ndarray, float]:
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                      "stream=width,height,r_frame_rate", "-of", "json", str(path)],
                                     capture_output=True, text=True, check=True).stdout)["streams"][0]
    num, den = (int(v) for v in info["r_frame_rate"].split("/"))
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, info["height"], info["width"], 3), num / den


def _fine_detail(img: Image.Image) -> float:
    """Variance of the Laplacian of the grey image at half size.

    Half size on purpose: at full size the measure is mostly the first clip's
    compression grain, and matching that left portal2 ~28% crisper at the
    detail you actually see (measured 2026-12-08)."""
    g = np.asarray(img.convert("L").reduce(2), np.float32)
    lap = 4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
    return float(lap.var())


def _match_blur(img: Image.Image, target: Image.Image) -> float:
    """The Gaussian blur radius that gives img the target's fine sharpness (0 if already softer)."""
    want = _fine_detail(target)
    if _fine_detail(img) <= want:
        return 0.0
    lo, hi = 0.0, 3.0
    for _ in range(14):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _fine_detail(img.filter(ImageFilter.GaussianBlur(mid))) > want else (lo, mid)
    return (lo + hi) / 2


def build(folder: Path, spec_name: str = "trip.json") -> Path:
    spec = json.loads((folder / spec_name).read_text())
    fps = int(spec.get("fps", 30))
    size = tuple(spec.get("size", [1080, 1920]))
    song_start = float(spec["song_start"])
    cuts = [float(c) for c in spec["cuts"]]
    frame_at = [round((c - song_start) * fps) for c in cuts]
    out = folder / spec.get("out", "reel.mp4")
    with tempfile.TemporaryDirectory() as tmp:
        video = Path(tmp) / "video.mp4"
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                                f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset",
                                "slow", "-crf", "15", "-maxrate", "22M", "-bufsize", "11M", "-pix_fmt", "yuv420p",
                                str(video)], stdin=subprocess.PIPE)

        def write(img: np.ndarray) -> None:
            enc.stdin.write(np.ascontiguousarray(img.astype(np.uint8)).tobytes())

        # intro: one or more clip segments played back to back up to the drop
        # (each {"clip", "start", "end", "speed"}); the last one is stretched
        # or cut so the intro ends exactly on the first cut
        parts = spec["intro"] if isinstance(spec["intro"], list) else [spec["intro"]]
        segs = []
        for part in parts:
            frames, clip_fps = read_frames(folder / part["clip"])
            start = float(part.get("start", 0.0))
            end = float(part.get("end", len(frames) / clip_fps))
            segs.append((frames, clip_fps, start, end, float(part.get("speed", 1.0)),
                         float(part.get("zoom_per_s", 1.0)), float(part.get("blur", 0.0)),
                         float(part.get("contrast", 1.0))))
        blend = bool(spec.get("intro_blend", False))
        n = 0
        last = None   # the previous segment's final frame, for "match"
        for k, (frames, clip_fps, start, end, speed, zoom, blur, contrast) in enumerate(segs):
            own = round((end - start) / speed * fps)
            if k == len(segs) - 1:
                own = frame_at[0] - n

            def raw(m: int) -> Image.Image:
                t = start + m / fps * speed
                pos = min(t * clip_fps, len(frames) - 1)
                if blend:
                    # mix the two nearest clip frames: a 24 fps clip at 1.1x into
                    # 30 fps otherwise repeats a frame every ~8 (a small stutter)
                    i0 = int(pos)
                    i1 = min(i0 + 1, len(frames) - 1)
                    w = pos - i0
                    a = frames[i0].astype(np.float32) * (1 - w) + frames[i1].astype(np.float32) * w
                    f = Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))
                else:
                    f = Image.fromarray(frames[int(round(pos))])
                if zoom != 1.0:
                    # digital push-in (per clip-second) so a locked-off clip keeps the
                    # previous clip's camera move going (the camera "stopped" at the join)
                    z = zoom ** (t - start)
                    w, h = f.size
                    f = f.crop(((w - w / z) / 2, (h - h / z) / 2, (w + w / z) / 2, (h + h / z) / 2))
                return f.resize(size, Image.LANCZOS)

            gain = offset = None
            grain = 0.0
            rng = np.random.default_rng(k)
            if parts[k].get("match") and last is not None:
                # a clip generated from a still starts crisper and a little off in
                # colour from the clip before it ended (portal2: ~45% more fine
                # detail); fit blur and per-channel colour so its first frame
                # matches the previous clip's last frame, then keep them for the clip
                first = raw(0)
                blur = _match_blur(first, last)
                a = np.asarray(first.filter(ImageFilter.GaussianBlur(blur)) if blur else first, np.float32)
                b = np.asarray(last, np.float32)
                sa, sb = a.reshape(-1, 3).std(0), b.reshape(-1, 3).std(0)
                gain = sb / np.maximum(sa, 1e-3)
                offset = b.reshape(-1, 3).mean(0) - a.reshape(-1, 3).mean(0) * gain
                # the first clip also carries a fine grain (Flow's compression)
                # that the cleaner continuation lacks; add luma grain to match:
                # 4-neighbour Laplacian of white noise has variance 20 sigma^2
                def grain_var(img: Image.Image) -> float:
                    g = np.asarray(img.convert("L"), np.float32)
                    return float((4 * g[1:-1, 1:-1] - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]).var())
                missing = grain_var(last) - grain_var(Image.fromarray(np.clip(a * gain + offset + 0.5, 0, 255).astype(np.uint8)))
                grain = float(np.sqrt(max(missing, 0.0) / 20))
                print(f"intro {k}: match blur {blur:.2f}, gain {np.round(gain, 3)}, offset {np.round(offset, 1)}, grain {grain:.2f}")
            # "xfade_frames": dissolve from the previous clip's last frame over
            # this many frames (the continuation barely moves at its start, so
            # holding that frame underneath doesn't ghost)
            xfade = int(parts[k].get("xfade_frames", 0)) if last is not None else 0
            held = np.asarray(last, np.float32) if xfade else None
            for m in range(own):
                f = raw(m)
                if blur:
                    f = f.filter(ImageFilter.GaussianBlur(blur))
                if gain is not None:
                    a = np.asarray(f, np.float32) * gain + offset
                    if grain:
                        a += rng.normal(0.0, grain, a.shape[:2])[..., None]
                    f = Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))
                elif contrast != 1.0:
                    a = np.asarray(f, np.float32)
                    a = a.mean() + (a - a.mean()) * contrast
                    f = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
                if m < xfade:
                    w = (m + 1) / (xfade + 1)
                    f = Image.fromarray(np.clip(held * (1 - w) + np.asarray(f, np.float32) * w + 0.5,
                                                0, 255).astype(np.uint8))
                write(np.asarray(f))
                last = f
            n += own
        print(f"intro: {n} frames")

        for i, shot in enumerate(spec["shots"]):
            count = frame_at[i + 1] - frame_at[i]
            frames, clip_fps = read_frames(folder / shot["walk"])
            dolly = Dolly(folder / shot["world"], size, near=float(spec.get("near", 0.30)),
                          far=float(spec.get("far", 0.03)))
            fit = None
            start = float(shot.get("start", 0.4))
            for n in range(count):
                t = start + n / fps
                f = frames[min(int(round(t * clip_fps)), len(frames) - 1)]
                # constant camera speed in seconds (dolly_seconds = the time of one
                # full near/far move), so 0.28 s shots don't lurch and long ones keep going
                world = dolly.frame(n / fps / float(spec.get("dolly_seconds", 1.0)))
                img = composite(Image.fromarray(f), None, size=size, fit=fit, world=world,
                                area=float(spec.get("area", 0.31)))
                fit = composite.last_fit
                write(np.asarray(img))
            print(f"shot {i + 1}: {shot['world']} ({count} frames)", flush=True)
        enc.stdin.close()
        enc.wait()

        total = frame_at[-1] / fps
        song = HERE / "sounds" / spec["song"]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-ss", f"{song_start:.4f}",
                        "-t", f"{total:.4f}", "-i", str(song), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-af", f"volume={float(spec.get('gain_db', 0.0)):.2f}dB,alimiter=limit=0.891:level=false,"
                               f"afade=t=out:st={total - float(spec.get('fade_out', 0.3)):.4f}:"
                               f"d={float(spec.get('fade_out', 0.3))}",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(out)],
                       check=True)
    return out


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    print(build(Path(sys.argv[1]), *sys.argv[2:]))
