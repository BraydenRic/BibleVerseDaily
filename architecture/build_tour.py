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


def clip_seconds(path: Path) -> float:
    """Length of a video file in seconds (ffprobe)."""
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", str(path)], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


RIFE_PYTHON = Path.home() / "rifeenv" / "bin" / "python"
RIFE_SCRIPT = Path(__file__).with_name("rife_slowmo.py")
SR_SCRIPT = Path(__file__).with_name("sr_upscale.py")
SR_WEIGHTS = Path.home() / "rife" / "esrgan-w" / "realesr-general-x4v3.pth"


def upscaled_copy(clip: Path, width: int, height: int) -> Path:
    """Real-ESRGAN copy of `clip` at width x height (cached next to it)."""
    out = clip.with_name(f"{clip.stem}.sr{height}.mp4")
    if not out.exists() or out.stat().st_mtime < clip.stat().st_mtime:
        subprocess.run([str(RIFE_PYTHON), str(SR_SCRIPT), str(clip), str(out), "--size", f"{width}x{height}"],
                       check=True)
    return out


def stretched_copy(clip: Path, offset: float, slot: float, stretch: float, rife: bool) -> Path:
    """Slow `clip` by `stretch` with frame interpolation; at least slot + 0.2 s long.

    rife=True ("interp": "rife" in tour.json) uses RIFE on the GPU (crisp
    in-between frames; needs ~/rifeenv, see rife_slowmo.py). Otherwise
    ffmpeg's minterpolate, which softens the in-between frames a little.
    """
    out = clip.with_name(clip.stem + ".stretched.mp4")
    frames = int((slot + 0.2) * FPS) + 1
    if rife:
        subprocess.run([str(RIFE_PYTHON), str(RIFE_SCRIPT), str(clip), str(out),
                        "--offset", str(offset), "--stretch", f"{stretch:.4f}",
                        "--frames", str(frames), "--fps", str(FPS)], check=True)
        if clip_seconds(out) < slot:
            raise SystemExit(f"{out.name} is shorter than its {slot:.3f}s slot")
        return out
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(offset), "-i", str(clip), "-vf",
                    f"setpts=PTS*{stretch:.4f},minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,"
                    f"tpad=stop_mode=clone:stop_duration=0.5",
                    "-frames:v", str(frames), "-c:v", "libx264", "-crf", "12", "-preset", "fast", "-an", str(out)],
                   check=True)
    if clip_seconds(out) < slot:
        raise SystemExit(f"{out.name} is shorter than its {slot:.3f}s slot")
    return out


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
    # "size": [1440, 2560] builds at Instagram's top size (it keeps 1440p);
    # "sr": true upscales each Flow clip with Real-ESRGAN first (sharper than
    # a plain resize). Default stays 1080x1920.
    # Max quality is the DEFAULT (user, 2026-12-11: "make them the default so
    # we get the maximum quality in every post"): when ~/rifeenv and the
    # Real-ESRGAN weights are installed, clips are upscaled to 1440x2560 and
    # slowed with RIFE. A spec can still opt out ("sr": false,
    # "interp": "minterpolate", "size": [1080, 1920]).
    tools = RIFE_PYTHON.exists() and SR_WEIGHTS.exists()
    use_sr = spec.get("sr", tools)
    width, height = spec.get("size", [1440, 2560] if use_sr else [WIDTH, HEIGHT])
    interp = spec.get("interp", "rife" if tools else "minterpolate")
    if use_sr:
        clips = [upscaled_copy(clip, width, height) for clip in clips]

    inputs, chains = [], []
    for i, (clip, slot) in enumerate(zip(clips, slots)):
        inputs += ["-i", str(clip)]
        # A clip shorter than its slot (we buy the shortest Flow length, 3 s,
        # to save credits) is slowed just enough to fill the slot instead of
        # freezing on its last frame. minterpolate blends new in-between
        # frames so slow scenes (drifting clouds, swaying trees) stay smooth.
        usable = clip_seconds(clip) - offset - 0.05
        stretch = max(1.0, slot / usable)
        start = offset
        if stretch > 1.0:
            # Pre-render the slowed clip to a file with an exact frame count:
            # inside one filter graph minterpolate drops a few frames per
            # clip, which made every later cut land ~0.1 s early.
            clip = stretched_copy(clip, offset, slot, stretch, interp == "rife")
            start = 0
        print(f"  {clip.name}: slot {slot:.3f}s, stretch x{stretch:.2f}")
        inputs[-2:] = ["-i", str(clip)]
        # Clips are 24 fps from Flow (stretched copies 30); fps=30 evens them out.
        timing = f"trim=start={start}:duration={slot},setpts=PTS-STARTPTS,fps={FPS}"
        # tpad holds the last frame for any rounding gap at the end.
        chains.append(
            f"[{i}:v]{timing},"
            f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,crop={width}:{height},"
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
                    # Instagram re-encodes anything over 25 Mbps (reelpost/README.md)
                    "-maxrate", "22M", "-bufsize", "11M",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)], check=True)
    print(out, f"{total:.2f}s", "slots:", slots)
    return out


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        build(Path(arg))
