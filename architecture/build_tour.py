"""Build a house-tour Reel: still-camera room clips cut on a song's hits.

    python architecture/build_tour.py <tour.json>

tour.json:
    {"song": "path.m4a", "song_start": 11.935, "cuts": [14.454, ...],
     "song_end": 27.098, "clips": ["clip1.mp4", ...], "out": "reel.mp4",
     "clip_offset": 0.15}

`cuts` are song times (seconds, in the song's own timeline) where the next
room starts; there must be len(clips)-1 of them. Each clip plays from
`clip_offset` (skips the first frames, which can stutter) for exactly its
slot. The song is levelled to about -16.5 LUFS like the other accounts, and
the last 0.4 s fade out.
"""
import json
import subprocess
import sys
from pathlib import Path

WIDTH, HEIGHT, FPS = 1080, 1920, 30


def build(spec_path: Path) -> Path:
    spec = json.loads(spec_path.read_text())
    base = spec_path.parent
    clips = [base / c for c in spec["clips"]]
    bounds = [spec["song_start"], *spec["cuts"], spec["song_end"]]
    if len(bounds) - 1 != len(clips):
        raise SystemExit(f"{len(clips)} clips need {len(clips) - 1} cuts, got {len(spec['cuts'])}")
    slots = [round(b - a, 3) for a, b in zip(bounds, bounds[1:])]
    offset = spec.get("clip_offset", 0.15)
    total = round(sum(slots), 3)

    inputs, chains = [], []
    for i, (clip, slot) in enumerate(zip(clips, slots)):
        inputs += ["-i", str(clip)]
        # Clips are 24 fps from Flow; fps=30 repeats frames evenly. tpad holds
        # the last frame in case a clip is shorter than offset + slot.
        chains.append(
            f"[{i}:v]trim=start={offset}:duration={slot},setpts=PTS-STARTPTS,fps={FPS},"
            f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase:flags=lanczos,crop={WIDTH}:{HEIGHT},"
            f"tpad=stop_mode=clone:stop_duration=1,trim=duration={slot},setsar=1[v{i}]"
        )
    concat = "".join(f"[v{i}]" for i in range(len(clips))) + f"concat=n={len(clips)}:v=1:a=0[vout]"
    song_index = len(clips)
    inputs += ["-ss", str(spec["song_start"]), "-t", str(total), "-i", str(base / spec["song"])]
    audio = (f"[{song_index}:a]loudnorm=I=-16.5:TP=-1.5:LRA=11,"
             f"afade=t=out:st={total - 0.4}:d=0.4,aresample=48000[aout]")
    out = base / spec["out"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex",
                    ";".join(chains + [concat, audio]), "-map", "[vout]", "-map", "[aout]",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
    print(out, f"{total:.2f}s", "slots:", slots)
    return out


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        build(Path(arg))
