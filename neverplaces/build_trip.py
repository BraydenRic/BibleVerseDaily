"""Put a never.places "how was your trip?" walker Reel together (vertical 9:16).

    python -m neverplaces.build_trip neverplaces/reels/04 [trip.json]

Reads <folder>/trip.json:
  "song", "song_start", "gain_db"   the music (neverplaces/sounds/)
  "intro": [{"clip": "clips/portal.mp4", "start": s, "end": s, "speed": x,
             "zoom_per_s": z, "blur": r, "contrast": c}, …]   (zoom_per_s: digital
            push-in per clip-second; blur/contrast: match a clip's look to the one before)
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
        n = 0
        for k, (frames, clip_fps, start, end, speed, zoom, blur, contrast) in enumerate(segs):
            own = round((end - start) / speed * fps)
            if k == len(segs) - 1:
                own = frame_at[0] - n
            for m in range(own):
                t = start + m / fps * speed
                f = Image.fromarray(frames[min(int(round(t * clip_fps)), len(frames) - 1)])
                if zoom != 1.0:
                    # digital push-in (per clip-second) so a locked-off clip keeps the
                    # previous clip's camera move going (the camera "stopped" at the join)
                    z = zoom ** (t - start)
                    w, h = f.size
                    f = f.crop(((w - w / z) / 2, (h - h / z) / 2, (w + w / z) / 2, (h + h / z) / 2))
                f = f.resize(size, Image.LANCZOS)
                if blur:
                    # a clip generated from a still starts much crisper than the
                    # clip before it ended (portal2: sharpness 17.9 vs 9.1), which
                    # reads as a jump at the join; soften it to match
                    f = f.filter(ImageFilter.GaussianBlur(blur))
                if contrast != 1.0:
                    a = np.asarray(f, np.float32)
                    a = a.mean() + (a - a.mean()) * contrast
                    f = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
                write(np.asarray(f))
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
