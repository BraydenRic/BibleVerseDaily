"""Build the 8 bestie Reels (song inside) into softspots/scenes/17a..17h, ahead of 18-…

    python softspots/explore/2026-12-13-bestie/to_queue.py      (from the repo root)

Only the finished reel.mp4 goes to git (~35 MB each); the clips stay on this PC (~100 MB each).
Order: neighbours differ in colour and time of day.
"""
import shutil
from pathlib import Path

from softspots import tiktok
from softspots.cli import SONG_PREVIEW_PATH
from softspots.publish import load_account, song_preview
from softspots.reel import build_reel, song_cut_times
from softspots.scenes import find_scenes

REELS = Path(__file__).resolve().parent / "reels"
SCENES = Path("softspots/scenes")
OUT = Path("softspots/out")
ORDER = [("B", "snowed-in"), ("E", "stranded"), ("H", "sleepover"), ("F", "superpower"),
         ("D", "at-eighty"), ("I", "road-trip"), ("G", "another-life"), ("C", "one-week-here")]
audio = load_account()["audio"]
for letter, (reel, name) in zip("abcdefgh", ORDER):
    scenes = find_scenes(REELS / reel)
    silent = OUT / f"{reel}.mp4"
    build_reel(scenes, silent, question=scenes.question,
               cut_times=song_cut_times(audio["hit_seconds"], audio["bar_seconds"], len(scenes.scenes)))
    folder = SCENES / f"17{letter}-best-friend-{name}"
    folder.mkdir(exist_ok=True)
    tiktok.with_song(silent, song_preview(SONG_PREVIEW_PATH), folder / "reel.mp4")
    shutil.copyfile(REELS / reel / "caption.txt", folder / "caption.txt")
    print(folder, round((folder / "reel.mp4").stat().st_size / 1e6, 1), "MB", flush=True)
