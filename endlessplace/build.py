"""Put a The Endless Place Reel together: 4 clips cut on a sound's beats.

    python -m endlessplace.build <folder> [--sound main|sped-up|heavens|all]

<folder> holds clip1.mp4 … clip4.mp4 (Flow downloads, 1080p upscaled). Each
clip plays from its start for exactly one beat section of the chosen sound
(endlessplace/sounds.json), so every cut lands on a hit. The sound's file
comes from endlessplace/out/<sound file> (see SOUND_FILES); the result is
<folder>/reel-<sound>.mp4. No text on screen.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FPS = 30
WIDTH, HEIGHT = 1080, 1920
SOUND_FILES = {
    "main": "sound1-anotherworldcore.m4a",
    "sped-up": "sound2-allcore.m4a",
    "heavens": "sound3-heavens.m4a",
}


def load_sounds(path: Path = HERE / "sounds.json") -> dict[str, dict]:
    return {sound["name"]: sound for sound in json.loads(path.read_text())["sounds"]}


def section_frames(sound: dict, clip_count: int) -> list[int]:
    """Frames per clip. Cuts are placed on the frame nearest each beat,
    counted from the start, so rounding never drifts across the Reel."""
    points = [sound["start_seconds"], *sound["cut_seconds"], sound["end_seconds"]]
    if len(points) != clip_count + 1:
        raise ValueError(f"{sound['name']} has {len(points) - 1} sections but there are {clip_count} clips")
    if any(later <= earlier for earlier, later in zip(points, points[1:])):
        raise ValueError(f"{sound['name']}: cut times must keep increasing")
    frames = [round((point - points[0]) * FPS) for point in points]
    return [later - earlier for earlier, later in zip(frames, frames[1:])]


def build(folder: Path, sound_name: str, sounds: dict[str, dict] | None = None,
          sound_dir: Path = HERE / "out") -> Path:
    sounds = sounds or load_sounds()
    sound = sounds[sound_name]
    clips = sorted(folder.glob("clip[0-9].mp4"))
    if not clips:
        raise SystemExit(f"no clip1.mp4 … in {folder}")
    counts = section_frames(sound, len(clips))
    audio = sound_dir / SOUND_FILES[sound_name]
    output = folder / f"reel-{sound_name}.mp4"

    inputs: list[str] = []
    chains: list[str] = []
    for index, (clip, count) in enumerate(zip(clips, counts)):
        inputs += ["-i", str(clip)]
        # Upscaled clips are 24 fps; fps=30 duplicates frames evenly. tpad holds
        # the last frame if a section is a hair longer than the clip.
        chains.append(f"[{index}:v]fps={FPS},scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
                      f"crop={WIDTH}:{HEIGHT},tpad=stop_mode=clone:stop_duration=1,"
                      f"trim=end_frame={count},setpts=PTS-STARTPTS[v{index}]")
    inputs += ["-i", str(audio)]
    audio_index = len(clips)
    total = sum(counts) / FPS
    concat = "".join(f"[v{index}]" for index in range(len(clips)))
    graph = ";".join(chains + [
        f"{concat}concat=n={len(clips)}:v=1:a=0,format=yuv420p[v]",
        f"[{audio_index}:a]atrim=start={sound['start_seconds']}:duration={total:.4f},asetpts=PTS-STARTPTS,"
        f"volume={sound.get('gain_db', 0)}dB[a]",
    ])
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", graph,
                    "-map", "[v]", "-map", "[a]", "-r", str(FPS),
                    "-c:v", "libx264", "-crf", "17", "-preset", "slow",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(output)], check=True)
    return output


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--sound", default="main", choices=[*SOUND_FILES, "all"])
    args = parser.parse_args(argv)
    names = list(SOUND_FILES) if args.sound == "all" else [args.sound]
    for name in names:
        print(build(args.folder, name))


if __name__ == "__main__":
    main(sys.argv[1:])
