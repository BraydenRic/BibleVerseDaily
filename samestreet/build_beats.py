"""Build a beat-cut Reel: one still image per beat of the song, each with a
gentle push-in, cut exactly on the beat.

    python samestreet/build_beats.py samestreet/beats/<name>/beats.json

beats.json:
    {"song": "../../../endlessplace/sounds/main.m4a",
     "sections": [0.012, 3.622, 7.245, 10.879, 14.5],
     "beats_per_section": 8,
     "images": ["../../reels/01/shot1.jpg", ...],      # one per beat (32 here)
     "zoom": 0.05,                                       # push-in per image (5%)
     "out": "reel.mp4"}

Why sections instead of one BPM: "main" has its big hits at 0.012, 3.622,
7.245 and 10.879 s (measured, docs/dreamcore-account.md) and 8 beats inside
each; splitting each section into 8 equal slots lands every cut on a beat
(checked against the song's onset envelope, within ~0.03 s) and the 4 big
hits land exactly. Each slot is rendered to its own file with an exact
frame count so the cuts can't drift.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

WIDTH, HEIGHT, FPS = 1080, 1920, 30


def slot_bounds(sections, per_section):
    bounds = []
    for a, b in zip(sections, sections[1:]):
        step = (b - a) / per_section
        bounds += [a + i * step for i in range(per_section)]
    bounds.append(sections[-1])
    return bounds


def render_still(image: Path, frames: int, zoom: float, out: Path):
    # Push-in = a per-frame scale (eval=frame) then a fixed centre crop:
    # ffmpeg's crop size is set once at init, so shrinking the crop does
    # nothing. Working at 2x size keeps the steps small (no visible jitter);
    # the last scale brings it to 1080x1920 with lanczos.
    big_w, big_h = WIDTH * 2, HEIGHT * 2
    t_end = max(frames - 1, 1)
    grow = f"(1+{zoom}*n/{t_end})"
    vf = (f"scale={big_w}:{big_h}:force_original_aspect_ratio=increase:flags=lanczos,crop={big_w}:{big_h},"
          f"scale=w='trunc({big_w}*{grow}/2)*2':h='trunc({big_h}*{grow}/2)*2':eval=frame:flags=bicubic,"
          f"crop={big_w}:{big_h}:(in_w-{big_w})/2:(in_h-{big_h})/2,"
          f"scale={WIDTH}:{HEIGHT}:flags=lanczos,setsar=1,format=yuv420p")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", str(FPS), "-i", str(image),
                    "-vf", vf, "-frames:v", str(frames), "-c:v", "libx264", "-crf", "14", "-preset", "medium",
                    "-r", str(FPS), str(out)], check=True)


def build(spec_path: Path) -> Path:
    spec = json.loads(spec_path.read_text())
    base = spec_path.parent
    bounds = slot_bounds(spec["sections"], spec.get("beats_per_section", 8))
    images = [base / p for p in spec["images"]]
    if len(images) != len(bounds) - 1:
        raise SystemExit(f"{len(bounds) - 1} beats need {len(bounds) - 1} images, got {len(images)}")
    start = bounds[0]
    # Frame index of each cut, from the first beat; exact integers so the
    # total is exactly the song length and nothing drifts.
    cut_frames = [round((b - start) * FPS) for b in bounds]
    out = base / spec.get("out", "reel.mp4")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        parts = []
        for i, (img, f0, f1) in enumerate(zip(images, cut_frames, cut_frames[1:])):
            part = tmp / f"{i:03d}.mp4"
            render_still(img, f1 - f0, spec.get("zoom", 0.05), part)
            parts.append(part)
        (tmp / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
        total = cut_frames[-1] / FPS
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
                        "-ss", str(start), "-t", f"{total:.3f}", "-i", str(base / spec["song"]),
                        "-map", "0:v", "-map", "1:a",
                        "-af", f"loudnorm=I=-16.5:TP=-1.5:LRA=11,afade=t=out:st={total - 0.4:.3f}:d=0.4",
                        "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", str(out)], check=True)
    print(f"{out} {total:.2f}s, {len(images)} images, cuts every ~{(bounds[1] - bounds[0]):.3f}s")
    return out


if __name__ == "__main__":
    build(Path(sys.argv[1]))
