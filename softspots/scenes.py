"""Find the scenes for one Reel in a folder and put them in order.

A Reel's folder holds one file per scene, named so they sort in viewing order
(01.jpg, 02.mp4, ...). Scenes can be pictures or video clips, mixed freely.
An optional file named cover.* is the opening screen, where the question goes,
and an optional question.txt holds that Reel's question.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

IMAGE_EXTENSIONS = frozenset({".jpg", ".jpeg", ".png", ".webp"})
VIDEO_EXTENSIONS = frozenset({".mp4", ".mov", ".m4v", ".webm"})
COVER_STEM = "cover"
QUESTION_FILE_NAME = "question.txt"
CAPTION_FILE_NAME = "caption.txt"
# Optional: one short label per scene, one per line, in scene order (an empty line = no label).
LABELS_FILE_NAME = "labels.txt"
# One line under the opening question saying exactly what to do ("pick one thing to bring").
INSTRUCTION_FILE_NAME = "instruction.txt"

# Two scenes is the least that still makes a choice; past 20 the numbers get
# hard to follow and the Reel runs long.
MIN_SCENES = 2
MAX_SCENES = 20

# Files Windows leaves next to downloads and in folders. Downloads saved
# through Windows into WSL get a "name.jpg:Zone.Identifier" twin.
_IGNORED_SUFFIXES = (":Zone.Identifier",)
_IGNORED_NAMES = frozenset({"desktop.ini", "thumbs.db"})


class SceneError(ValueError):
    """The folder can't be made into a Reel as it is."""


@dataclass(frozen=True)
class Scene:
    path: Path

    @property
    def is_video(self) -> bool:
        return self.path.suffix.lower() in VIDEO_EXTENSIONS


@dataclass(frozen=True)
class SceneSet:
    cover: Scene | None
    scenes: list[Scene]
    # None when the folder has no question.txt; the caller picks the default.
    question: str | None = None
    # None when the folder has no caption.txt; a caption is built instead.
    caption: str | None = None
    # One entry per scene (None = no label), or None when the folder has no labels.txt.
    labels: list[str | None] | None = None
    # The line under the question, or None when the folder has no instruction.txt.
    instruction: str | None = None


def _read_text(path: Path) -> str:
    # "utf-8-sig" also reads files from Windows Notepad, which start with an
    # invisible marker that would otherwise end up on screen.
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise SceneError(f"{path} isn't plain UTF-8 text") from error


def _read_question(path: Path) -> str:
    # Line breaks in the file don't matter: the question is rewrapped to fit.
    question = " ".join(_read_text(path).split())
    if not question:
        raise SceneError(f"{path} is empty; write the question in it or delete it")
    return question


def _natural_sort_key(path: Path) -> list:
    # Sort "2.jpg" before "10.jpg": plain string order would put 10 first and
    # number the scenes wrong whenever someone doesn't zero-pad.
    return [int(part) if part.isdigit() else part.lower()
            for part in re.split(r"(\d+)", path.name)]


def _is_ignored(path: Path) -> bool:
    return (path.name.startswith(".")
            or path.name.lower() in _IGNORED_NAMES
            or path.name.endswith(_IGNORED_SUFFIXES))


def find_scenes(folder: Path) -> SceneSet:
    if not folder.is_dir():
        raise SceneError(f"{folder} is not a folder")

    cover: Scene | None = None
    question: str | None = None
    caption: str | None = None
    label_lines: list[str] | None = None
    instruction: str | None = None
    scenes: list[Scene] = []
    unsupported: list[str] = []

    for path in sorted(folder.iterdir(), key=_natural_sort_key):
        if path.is_dir() or _is_ignored(path):
            continue
        if path.name.lower() == QUESTION_FILE_NAME:
            question = _read_question(path)
            continue
        if path.name.lower() == INSTRUCTION_FILE_NAME:
            instruction = " ".join(_read_text(path).split()) or None
            continue
        if path.name.lower() == LABELS_FILE_NAME:
            label_lines = _read_text(path).splitlines()
            continue
        if path.name.lower() == CAPTION_FILE_NAME:
            # Kept as written: line breaks in a caption are deliberate.
            caption = _read_text(path).strip() or None
            continue
        extension = path.suffix.lower()
        if extension not in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS:
            unsupported.append(path.name)
            continue
        if path.stem.lower() == COVER_STEM:
            if cover is not None:
                raise SceneError(f"two cover files in {folder}: {cover.path.name} and {path.name}")
            cover = Scene(path)
            continue
        scenes.append(Scene(path))

    # Refuse rather than skip: a silently dropped scene would shift every
    # number after it, and the comments would argue about the wrong rooms.
    if unsupported:
        supported = ", ".join(sorted(IMAGE_EXTENSIONS | VIDEO_EXTENSIONS))
        raise SceneError(f"can't use {', '.join(unsupported)} (supported: {supported})")
    if len(scenes) < MIN_SCENES:
        raise SceneError(f"{folder} has {len(scenes)} scene(s); a Reel needs at least {MIN_SCENES}")
    if len(scenes) > MAX_SCENES:
        raise SceneError(f"{folder} has {len(scenes)} scenes; the most is {MAX_SCENES}")

    labels: list[str | None] | None = None
    if label_lines is not None:
        while label_lines and not label_lines[-1].strip():
            label_lines.pop()
        # Refuse a mismatch: a label under the wrong number would mislead every comment.
        if len(label_lines) != len(scenes):
            raise SceneError(f"{folder / LABELS_FILE_NAME} has {len(label_lines)} lines for {len(scenes)} scenes")
        labels = [line.strip() or None for line in label_lines]
    return SceneSet(cover=cover, scenes=scenes, question=question, caption=caption, labels=labels,
                    instruction=instruction)
