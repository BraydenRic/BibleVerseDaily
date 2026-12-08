"""Put a never.places walker Reel together (sideways, 1440x2560).

    python -m neverplaces.build_walker neverplaces/reels/01

Reads <folder>/edit.json:
  "song"      sound file in neverplaces/sounds/
  "cuts"      song times (s) of the cuts: the first is where the intro ends
              and the first world hits; the last is where the Reel ends
  "intro"     true to open with neverplaces/intro.py cards (rendered to fit
              exactly up to the first cut)
  "sections"  one per gap between cuts: {"clip": "clips/NN-x.mp4",
              "start": s, "speed": x}. "start" picks where in the clip the
              section begins (stride matching), "speed" evens out walking
              pace (1.0 = as generated; keep within about 0.9-1.1).

Every cut is snapped to the nearest 30 fps frame. Clips (Flow 1080p
upscales, 16:9) are scaled to 2560x1440 with lanczos and turned clockwise
(transpose=1) so the scene is upright when the phone is turned
counterclockwise, the same way the intro asks. Output: <folder>/reel.mp4.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FPS = 30


def frame(t: float) -> int:
    return round(t * FPS)


def build(folder: Path) -> Path:
    edit = json.loads((folder / "edit.json").read_text())
    cuts = edit["cuts"]
    sections = edit["sections"]
    if len(sections) != len(cuts) - 1:
        raise SystemExit(f"{len(cuts)} cuts need {len(cuts) - 1} sections, got {len(sections)}")
    frames = [frame(t) for t in cuts]
    out = folder / "reel.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        intro = Path(tmp) / "intro.mp4"
        subprocess.run([sys.executable, str(HERE / "intro.py"), str(intro), f"{frames[0] / FPS:.4f}"], check=True)
        inputs = ["-i", str(intro)]
        chains = [f"[0:v]fps={FPS},trim=end_frame={frames[0]},setpts=PTS-STARTPTS,setsar=1[v0]"]
        for i, section in enumerate(sections, start=1):
            count = frames[i] - frames[i - 1]
            speed = float(section.get("speed", 1.0))
            need = count / FPS * speed + 0.1
            inputs += ["-i", str(folder / section["clip"])]
            chains.append(
                f"[{i}:v]trim=start={section['start']}:duration={need:.4f},setpts=(PTS-STARTPTS)/{speed},"
                f"fps={FPS},tpad=stop_mode=clone:stop_duration=1,trim=end_frame={count},setpts=PTS-STARTPTS,"
                f"scale=2560:1440:flags=lanczos,transpose=1,setsar=1[v{i}]")
        song = HERE / "sounds" / edit["song"]
        audio_index = len(sections) + 1
        inputs += ["-i", str(song)]
        total = frames[-1] / FPS
        fade = 0.25
        concat = "".join(f"[v{i}]" for i in range(len(sections) + 1))
        graph = ";".join(chains + [
            f"{concat}concat=n={len(sections) + 1}:v=1:a=0,format=yuv420p[v]",
            f"[{audio_index}:a]atrim=0:{total:.4f},asetpts=PTS-STARTPTS,afade=t=out:st={total - fade:.4f}:d={fade}[a]",
        ])
        subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
                        "-r", str(FPS), "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", str(out)], check=True)
    return out


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    print(build(Path(sys.argv[1])))
