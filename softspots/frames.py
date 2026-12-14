"""Turn one scene file, a picture or a clip, into vertical 1440x2560 frames.

Pictures get a slow push-in, so a still image still feels like a video and
the Reel never looks like a slideshow. Clips play as they are, cropped to fill
the screen.
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

from PIL import Image, ImageOps

# 1440x2560 since 2026-12-14 (the user's max-quality rule for every video account: Instagram
# keeps the best source; it was 1080x1920). Text sizes scale with SCALE.
WIDTH, HEIGHT, FPS = 1440, 2560, 30
SCALE = WIDTH / 1080

# How far a picture zooms in over its scene (halved from 8% on 2026-12-04 at
# the user's request). Enough to feel alive, slow enough
# to read as calm.
PUSH_IN_ZOOM = 1.04

# Sources much larger than the screen are shrunk once up front: resizing a
# 4K image for every frame is slow, and the extra pixels never reach the Reel.
_WORKING_SCALE = 1.25

# Upscaling beyond this softens the picture enough to notice on a phone.
_UPSCALE_WARNING = 1.5


class FrameError(RuntimeError):
    """A scene file couldn't be read."""


def _warn(message: str) -> None:
    print(f"warning: {message}", file=sys.stderr)


def _cover_box(source_width: int, source_height: int) -> tuple[float, float]:
    """The largest 9:16 box that fits inside the source (a centered crop)."""
    target_ratio = WIDTH / HEIGHT
    if source_width / source_height > target_ratio:
        return source_height * target_ratio, float(source_height)
    return float(source_width), source_width / target_ratio


def image_frames(path: Path, count: int) -> Iterator[Image.Image]:
    try:
        with Image.open(path) as opened:
            # Phones and some apps store rotation as a tag, not in the pixels.
            image = ImageOps.exif_transpose(opened).convert("RGB")
    except OSError as error:
        raise FrameError(f"can't read {path.name}: {error}") from error

    box_width, box_height = _cover_box(*image.size)
    if box_width > WIDTH * _WORKING_SCALE:
        shrink = WIDTH * _WORKING_SCALE / box_width
        image = image.resize((round(image.width * shrink), round(image.height * shrink)),
                             Image.Resampling.LANCZOS)
        box_width, box_height = _cover_box(*image.size)
    elif box_width < WIDTH / _UPSCALE_WARNING:
        _warn(f"{path.name} is small ({image.width}x{image.height}) and will look soft; "
              f"use the largest 9:16 size the generator offers")

    center_x, center_y = image.width / 2, image.height / 2
    for index in range(count):
        # Linear, not eased: a constant drift is what reads as a calm camera.
        progress = index / (count - 1) if count > 1 else 0.0
        zoom = 1 + (PUSH_IN_ZOOM - 1) * progress
        half_width, half_height = box_width / zoom / 2, box_height / zoom / 2
        # A fractional crop box gives sub-pixel movement, so the zoom glides
        # instead of stepping one pixel at a time.
        yield image.resize((WIDTH, HEIGHT), Image.Resampling.BICUBIC,
                           box=(center_x - half_width, center_y - half_height,
                                center_x + half_width, center_y + half_height))


def video_frames(path: Path, count: int) -> Iterator[Image.Image]:
    video_filter = (f"fps={FPS},"
                    f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase:flags=bicubic,"
                    f"crop={WIDTH}:{HEIGHT},setsar=1")
    command = ["ffmpeg", "-v", "error", "-i", str(path), "-an", "-vf", video_filter,
               "-frames:v", str(count), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    frame_size = WIDTH * HEIGHT * 3
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    produced = 0
    last_frame: Image.Image | None = None
    try:
        while produced < count:
            data = process.stdout.read(frame_size)
            if len(data) < frame_size:
                break
            last_frame = Image.frombytes("RGB", (WIDTH, HEIGHT), data)
            produced += 1
            yield last_frame
    finally:
        # Also runs if the caller stops early, so no ffmpeg is left running.
        process.stdout.close()
        errors = process.stderr.read().decode(errors="replace").strip()
        process.stderr.close()
        if process.poll() is None:
            process.kill()
        process.wait()

    if last_frame is None:
        raise FrameError(f"can't read {path.name}: {errors or 'no video frames'}")
    if produced < count:
        # A short clip holds its last frame rather than looping, since a loop
        # would visibly jump back to the start.
        _warn(f"{path.name} is {produced / FPS:.1f}s, shorter than its "
              f"{count / FPS:.1f}s scene; holding its last frame")
        for _ in range(count - produced):
            yield last_frame


def scene_frames(path: Path, is_video: bool, count: int) -> Iterator[Image.Image]:
    return video_frames(path, count) if is_video else image_frames(path, count)
