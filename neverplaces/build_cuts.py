"""Put an upright never.places Reel together from clips cut on the beat (2026-12-08).

    python -m neverplaces.build_cuts neverplaces/reels/05 [edit-<version>.json]

The upright sibling of build_walker.py (no intro cards, no turn): Reel 06
(Snowman's journey) and Reel 07 (sky whales). Reads <folder>/edit.json:
  "song"        sound file in neverplaces/sounds/
  "song_start"  song time at Reel time 0 (default 0)
  "cuts"        SONG times: [first frame of the Reel (usually song_start),
                cut, cut, …, end of the Reel]; read the cuts off the
                waveform (big kicks), not a beat tracker alone
  "sections"    one per gap: {"clip": "clips/x.mp4", "start": s, "speed": x}
                "start" = where in the clip the section begins; "speed" 1.0 =
                as generated (keep 0.85-1.1)
  "gain_db"     loudness fix (aim -16.5 LUFS); "fade_in" / "fade_out" (s)
  "size"        [w, h] (default [1080, 1920]); clips are scaled to it with
                lanczos (Flow 1080p 9:16 upscales are already 1080x1920:
                no enlarging)
  "out"         output file (default reel.mp4; use preview.mp4 until approved:
                a committed reels/NN/reel.mp4 is what reelpost posts)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FPS = 30


def build(folder: Path, edit_name: str = "edit.json") -> Path:
    edit = json.loads((folder / edit_name).read_text())
    song_start = float(edit.get("song_start", 0.0))
    cuts = [float(c) for c in edit["cuts"]]
    sections = edit["sections"]
    if len(sections) != len(cuts) - 1:
        raise SystemExit(f"{len(cuts)} cuts need {len(cuts) - 1} sections, got {len(sections)}")
    w, h = edit.get("size", [1080, 1920])
    frames = [round((c - song_start) * FPS) for c in cuts]
    out = folder / edit.get("out", "reel.mp4")
    inputs, chains = [], []
    for i, section in enumerate(sections):
        count = frames[i + 1] - frames[i]
        speed = float(section.get("speed", 1.0))
        used = count / FPS * speed
        start = float(section.get("start", 0.0))
        clip = folder / section["clip"]
        length = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                       "csv=p=0", str(clip)], capture_output=True, text=True).stdout)
        if start < 0 or start + used > length + 0.05:
            raise SystemExit(f"{section['clip']}: needs {start:.2f}..{start + used:.2f} s but is {length:.2f} s long")
        inputs += ["-i", str(clip)]
        chains.append(
            f"[{i}:v]trim=start={start:.4f}:duration={used + 0.1:.4f},setpts=(PTS-STARTPTS)/{speed:.4f},"
            f"fps={FPS},tpad=stop_mode=clone:stop_duration=1,trim=end_frame={count},setpts=PTS-STARTPTS,"
            f"scale={w}:{h}:flags=lanczos,setsar=1[v{i}]")
    total = (frames[-1] - frames[0]) / FPS
    song = HERE / "sounds" / edit["song"]
    a = len(sections)
    inputs += ["-i", str(song)]
    fade_in = float(edit.get("fade_in", 0.0))
    fade_out = float(edit.get("fade_out", 0.25))
    audio = (f"[{a}:a]atrim=start={cuts[0]:.4f}:duration={total:.4f},asetpts=PTS-STARTPTS,"
             f"volume={float(edit.get('gain_db', 0.0)):.2f}dB,alimiter=limit=0.891:level=false,"
             + (f"afade=t=in:st=0:d={fade_in:.3f}," if fade_in > 0 else "")
             + f"afade=t=out:st={total - fade_out:.4f}:d={fade_out:.3f}[a]")
    concat = "".join(f"[v{i}]" for i in range(len(sections)))
    graph = ";".join(chains + [f"{concat}concat=n={len(sections)}:v=1:a=0,format=yuv420p[v]", audio])
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
                    "-r", str(FPS), "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-maxrate", "22M",
                    "-bufsize", "11M", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
                    str(out)], check=True)
    return out


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    print(build(Path(sys.argv[1]), *sys.argv[2:]))
