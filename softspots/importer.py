"""Turn freshly downloaded Gemini images into the next Reel folder.

Gemini names its downloads "Gemini_Generated_Image_<random>.jpg". The import
takes those from the Downloads folder in the order they were downloaded,
moves them into scenes/<NN>-<question>/ as 01.jpg, 02.jpg, ..., and writes the
question, so nothing has to be renamed or moved by hand.
"""

from __future__ import annotations

import os
import re
import shutil
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from .overlay import QUESTION_FONT_SIZE, _font, characters_the_font_cant_draw
from .postqueue import SCENES_ROOT, reel_folders
from .scenes import IMAGE_EXTENSIONS, MAX_SCENES, MIN_SCENES, QUESTION_FILE_NAME, VIDEO_EXTENSIONS

DEFAULT_PATTERN = "Gemini_Generated_*"
# Where Downloads lives: an explicit setting first, then Windows' folder as
# seen from WSL, then a Linux one.
DOWNLOADS_SETTING = "SOFTSPOTS_DOWNLOADS"
SLUG_MAX_LENGTH = 40


class ImportError_(ValueError):
    """The downloads can't be turned into a Reel as they are."""


@dataclass(frozen=True)
class ImportPlan:
    folder: Path
    moves: list[tuple[Path, Path]]   # (downloaded file, where it goes)
    question: str


# Only fresh downloads count, so an old Gemini image left lying in Downloads
# can never end up in a new Reel.
DEFAULT_MAX_AGE_HOURS = 24


def _downloads_candidates() -> list[Path]:
    # On WSL, Windows' Downloads is under /mnt/c/Users/<name>/; find it for any user name.
    candidates = [path for path in Path("/mnt/c/Users").glob("*/Downloads") if path.is_dir()]
    candidates.append(Path.home() / "Downloads")
    return [path for path in candidates if path.is_dir()]


def user_downloads() -> Path:
    """The person's own Downloads folder: the one most recently used."""
    if os.environ.get(DOWNLOADS_SETTING):
        return Path(os.environ[DOWNLOADS_SETTING])
    candidates = _downloads_candidates()
    if not candidates:
        raise ImportError_(f"can't find a Downloads folder; set {DOWNLOADS_SETTING} to its path")
    # Windows also has Default and Public profiles; the real one is the one in use.
    return max(candidates, key=lambda path: path.stat().st_mtime)


def find_downloads() -> Path:
    """The Downloads folder new Gemini images land in."""
    if os.environ.get(DOWNLOADS_SETTING):
        return Path(os.environ[DOWNLOADS_SETTING])
    with_gemini = [path for path in _downloads_candidates() if any(path.glob(DEFAULT_PATTERN))]
    if with_gemini:
        return max(with_gemini, key=lambda path: path.stat().st_mtime)
    return user_downloads()


def slugify(question: str) -> str:
    """'which shower are you choosing?' -> 'which-shower-are-you-choosing'"""
    ascii_text = unicodedata.normalize("NFKD", question).encode("ascii", "ignore").decode()
    words = re.findall(r"[a-z0-9]+", ascii_text.lower())
    slug = ""
    for word in words:
        candidate = f"{slug}-{word}" if slug else word
        if len(candidate) > SLUG_MAX_LENGTH:
            break
        slug = candidate
    return slug or "reel"


def _copy_number(path: Path) -> int:
    match = re.search(r" \((\d+)\)$", path.stem)
    return int(match.group(1)) if match else 0


def _next_number(scenes_root: Path) -> int:
    numbers = [int(match.group(1)) for folder in reel_folders(scenes_root)
               if (match := re.match(r"(\d+)-", folder.name))]
    return max(numbers, default=0) + 1


def plan_import(question: str, downloads: Path, scenes_root: Path = SCENES_ROOT, *,
                count: int | None = None, first: int | None = None, pattern: str = DEFAULT_PATTERN,
                max_age_hours: float = DEFAULT_MAX_AGE_HOURS, now: float | None = None) -> ImportPlan:
    question = " ".join(question.split())
    if not question:
        raise ImportError_("the question can't be empty")
    # Catch emoji now rather than at the first build: the question goes on screen.
    unsupported = characters_the_font_cant_draw(question, _font(QUESTION_FONT_SIZE))
    if unsupported:
        raise ImportError_(f"the opening screen can't show {' '.join(unsupported)}; leave emoji out of the question")

    cutoff = (now if now is not None else time.time()) - max_age_hours * 3600
    media = [path for path in downloads.glob(pattern)
             if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS
             and path.stat().st_mtime >= cutoff]
    # Download order is generation order, which is the order the scenes were asked for.
    # Browsers name repeat downloads "name (1).jpg", "name (2).jpg"...; that number
    # breaks ties when two downloads land within the same instant.
    media.sort(key=lambda path: (path.stat().st_mtime, _copy_number(path)))
    if count is not None:
        media = media[-count:]
    if first is not None:
        # Several sets downloaded in one go: the oldest images are the first set.
        media = media[:first]
    if len(media) < MIN_SCENES:
        raise ImportError_(f"found {len(media)} Gemini download(s) from the last {max_age_hours:g} hours in {downloads}; "
                           f"a Reel needs at least {MIN_SCENES} (older ones: use --max-age-hours)")
    if len(media) > MAX_SCENES:
        raise ImportError_(f"found {len(media)} Gemini downloads in {downloads}, more than {MAX_SCENES}; "
                           f"delete the ones you don't want, or use --count to take only the newest")

    folder = scenes_root / f"{_next_number(scenes_root):02d}-{slugify(question)}"
    if folder.exists():
        raise ImportError_(f"{folder} already exists")
    moves = [(path, folder / f"{index:02d}{'.jpg' if path.suffix.lower() == '.jpeg' else path.suffix.lower()}")
             for index, path in enumerate(media, start=1)]
    return ImportPlan(folder=folder, moves=moves, question=question)


def run_import(plan: ImportPlan) -> None:
    plan.folder.mkdir(parents=True)
    (plan.folder / QUESTION_FILE_NAME).write_text(plan.question + "\n")
    for source, destination in plan.moves:
        # Moved, not copied: the downloads are used up, so the next import
        # can't pick the same pictures again.
        shutil.move(str(source), destination)
