"""Put a Reel together: the question screen, then each scene with its number."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageFilter

from .frames import FPS, HEIGHT, WIDTH, scene_frames
from .overlay import number_layer, question_layer
from .scenes import SceneSet

DEFAULT_QUESTION = "where are you sleeping the hardest?"

# Used only when there's no song timing (account.json) and no lengths are given.
DEFAULT_INTRO_SECONDS = 3.5
DEFAULT_SCENE_SECONDS = 2.5

# Without a cover file, the question goes over a blurred scene 1. Blurring it
# keeps the opening screen from looking like scene 1 shown twice.
_FALLBACK_BLUR_RADIUS = 6
_BLUR_WORKING_SHRINK = 4


class RenderError(RuntimeError):
    """ffmpeg is missing or failed."""


def _blurred(frame: Image.Image) -> Image.Image:
    # Blurring at quarter size and scaling back up looks the same as a full
    # size blur and is many times faster, which matters at 30 frames a second.
    small = frame.resize((WIDTH // _BLUR_WORKING_SHRINK, HEIGHT // _BLUR_WORKING_SHRINK),
                         Image.Resampling.BILINEAR)
    small = small.filter(ImageFilter.GaussianBlur(_FALLBACK_BLUR_RADIUS))
    return small.resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC)


def _with_layer(frame: Image.Image, layer: Image.Image) -> Image.Image:
    composed = frame.convert("RGBA")
    composed.alpha_composite(layer)
    return composed.convert("RGB")


def _encoder_command(output: Path) -> list[str]:
    return [
        "ffmpeg", "-y", "-v", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}", "-r", str(FPS), "-i", "-",
        # A silent audio track: the song is attached by Instagram when posting,
        # and some upload paths reject a Reel with no audio stream at all.
        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
        "-map", "0:v", "-map", "1:a",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
        # Same settings as the scripture accounts' Reels, which hold up well
        # through Instagram's re-encode.
        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-level", "5.1",
        # Instagram's cap is 25 Mbps at every moment (reelpost/README.md); 1440x2560 animated
        # clips can peak above it at crf 17 alone.
        "-maxrate", "22M", "-bufsize", "11M",
        "-x264-params", "aq-mode=3",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", "-shortest", str(output),
    ]


def even_cut_times(intro_seconds: float, scene_seconds: float, scene_count: int) -> list[float]:
    """Cut times for equal-length scenes: when each scene starts, then the end."""
    return [intro_seconds + index * scene_seconds for index in range(scene_count + 1)]


def song_cut_times(hit_seconds: list[float], bar_seconds: float, scene_count: int) -> list[float]:
    """Cut times on the song's measured hits: scene 1 on the first, then one per hit.

    The question holds through the quiet intro, and every scene change lands
    on a hit. The hits aren't evenly spaced, so they're measured times, not a
    grid; past the end of the list they continue one bar apart.
    """
    if not hit_seconds:
        raise ValueError("the song has no hit times")
    times = list(hit_seconds[:scene_count + 1])
    while len(times) < scene_count + 1:
        times.append(times[-1] + bar_seconds)
    return times


def _frame_counts(cut_times: list[float], scene_count: int) -> tuple[int, list[int]]:
    if len(cut_times) != scene_count + 1:
        raise ValueError(f"need {scene_count + 1} cut times for {scene_count} scenes, got {len(cut_times)}")
    if cut_times[0] <= 0 or any(later <= earlier for earlier, later in zip(cut_times, cut_times[1:])):
        raise ValueError("cut times must start after 0 and keep increasing")
    # Each cut is placed on the frame nearest its exact time, measured from
    # the start, so rounding never adds up and the last cut is as tight as the first.
    frames = [round(time * FPS) for time in cut_times]
    counts = [later - earlier for earlier, later in zip(frames, frames[1:])]
    if frames[0] < 1 or min(counts) < 1:
        raise ValueError("a scene would be shorter than one frame")
    return frames[0], counts


def build_reel(scene_set: SceneSet, output: Path, *, question: str = DEFAULT_QUESTION,
               cut_times: list[float] | None = None,
               intro_seconds: float = DEFAULT_INTRO_SECONDS,
               scene_seconds: float = DEFAULT_SCENE_SECONDS) -> Path:
    """Render the Reel to output (an .mp4) and its first frame to output.jpg.

    cut_times says when each scene starts, plus when the Reel ends; without
    them, scenes get equal lengths from intro_seconds and scene_seconds. The
    first frame is the question screen, which makes the best thumbnail.
    """
    if shutil.which("ffmpeg") is None:
        raise RenderError("ffmpeg isn't installed (on Ubuntu: sudo apt install ffmpeg)")
    if cut_times is None:
        if intro_seconds <= 0 or scene_seconds <= 0:
            raise ValueError("intro and scene lengths must be more than 0 seconds")
        cut_times = even_cut_times(intro_seconds, scene_seconds, len(scene_set.scenes))
    intro_count, scene_counts = _frame_counts(cut_times, len(scene_set.scenes))

    output.parent.mkdir(parents=True, exist_ok=True)
    # Write to a temporary name and rename at the end, so a failed or
    # interrupted render never leaves a broken file that looks finished.
    partial = output.with_name(f".{output.stem}.partial{output.suffix}")
    poster = output.with_suffix(".jpg")

    encoder = subprocess.Popen(_encoder_command(partial), stdin=subprocess.PIPE)
    try:
        intro_source = scene_set.cover or scene_set.scenes[0]
        blur = scene_set.cover is None
        question_overlay = question_layer(question, scene_set.instruction)
        for index, frame in enumerate(scene_frames(intro_source.path, intro_source.is_video, intro_count)):
            frame = _with_layer(_blurred(frame) if blur else frame, question_overlay)
            if index == 0:
                frame.save(poster, quality=92)
            encoder.stdin.write(frame.tobytes())

        labels = scene_set.labels or [None] * len(scene_set.scenes)
        for number, (scene, count, label) in enumerate(zip(scene_set.scenes, scene_counts, labels), start=1):
            overlay = number_layer(number, label)
            for frame in scene_frames(scene.path, scene.is_video, count):
                encoder.stdin.write(_with_layer(frame, overlay).tobytes())
        encoder.stdin.close()
    except BaseException:
        encoder.kill()
        encoder.wait()
        partial.unlink(missing_ok=True)
        raise

    if encoder.wait() != 0:
        partial.unlink(missing_ok=True)
        raise RenderError("ffmpeg failed while encoding the Reel")
    os.replace(partial, output)
    return output
