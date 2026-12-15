"""Command line.

    python -m softspots build   softspots/scenes/<reel>    render the Reel to out/
    python -m softspots preview softspots/scenes/<reel>    render it with the song mixed in, to check timing
    python -m softspots post    softspots/scenes/<reel>    render and post it (--check: test without publishing)
    python -m softspots next                     post the next Reel in scenes/ that hasn't gone up
    python -m softspots tiktok-files             save TikTok copies of new Reels to Downloads/softspots-tiktok
    python -m softspots tiktok  softspots/scenes/<reel>    send one Reel to the TikTok app's inbox instead
    python -m softspots queue                    list the Reels and which are posted
    python -m softspots import "<question>"       file new Gemini downloads as the next Reel
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

from .caption import CaptionError, build_caption
from .frames import FPS, FrameError
from .importer import (DEFAULT_MAX_AGE_HOURS, DEFAULT_PATTERN, ImportError_, find_downloads, plan_import,
                       run_import, user_downloads)
from .meta import MetaError
from .postqueue import ROOT, is_due, load_schedule, load_state, posted_folders, record_extra, record_post, reel_folders
from . import facebook, tiktok
from .publish import load_account, post_reel, song_preview
from .reel import (DEFAULT_INTRO_SECONDS, DEFAULT_QUESTION, DEFAULT_SCENE_SECONDS,
                   RenderError, build_reel, even_cut_times, song_cut_times)
from .scenes import COVER_STEM, IMAGE_EXTENSIONS, VIDEO_EXTENSIONS, SceneError, SceneSet, find_scenes

OUTPUT_FOLDER = ROOT / "out"
# A Reel already built, with the song inside; posted as it is.
FINISHED_REEL_NAME = "reel.mp4"
SONG_PREVIEW_PATH = OUTPUT_FOLDER / "song-preview.m4a"


def _question_for(scene_set: SceneSet, flag: str | None) -> tuple[str, str]:
    # The flag wins for one-off tries; question.txt is the normal place, so a
    # queue of folders can each carry its own question; the default is last.
    if flag is not None:
        return flag, "--question"
    if scene_set.question is not None:
        return scene_set.question, "question.txt"
    return DEFAULT_QUESTION, "default"


def _render(folder: Path, args: argparse.Namespace, output: Path | None = None) -> tuple[SceneSet, str, Path]:
    scene_set = find_scenes(folder)
    question, source = _question_for(scene_set, getattr(args, "question", None))
    output = output or OUTPUT_FOLDER / f"{folder.name}.mp4"

    cut_times, timing = _cut_times(args, len(scene_set.scenes))

    kinds = ["video" if scene.is_video else "picture" for scene in scene_set.scenes]
    cover = scene_set.cover.path.name if scene_set.cover else "none (blurred scene 1)"
    print(f'question ({source}): "{question}"')
    print(f"{len(kinds)} scenes ({kinds.count('picture')} pictures, {kinds.count('video')} videos), "
          f"cover: {cover}, length: {cut_times[-1]:.1f}s at {FPS} fps, timing: {timing}")

    build_reel(scene_set, output, question=question, cut_times=cut_times)
    print(f"wrote {output} and {output.with_suffix('.jpg')}")
    return scene_set, question, output


def _cut_times(args: argparse.Namespace, scene_count: int) -> tuple[list[float], str]:
    # Lengths typed on the command line win, for one-off experiments.
    if args.intro_seconds is not None or args.seconds is not None:
        intro = args.intro_seconds if args.intro_seconds is not None else DEFAULT_INTRO_SECONDS
        scene = args.seconds if args.seconds is not None else DEFAULT_SCENE_SECONDS
        return even_cut_times(intro, scene, scene_count), f"even ({intro}s intro, {scene}s scenes)"
    # Normally the cuts follow the song's hits, measured once and kept in account.json.
    try:
        audio = load_account().get("audio", {})
    except MetaError:
        audio = {}
    if audio.get("hit_seconds") and audio.get("bar_seconds"):
        return (song_cut_times(audio["hit_seconds"], audio["bar_seconds"], scene_count),
                f"on the song's measured hits (first at {audio['hit_seconds'][0]}s)")
    return (even_cut_times(DEFAULT_INTRO_SECONDS, DEFAULT_SCENE_SECONDS, scene_count),
            f"even ({DEFAULT_INTRO_SECONDS}s intro, {DEFAULT_SCENE_SECONDS}s scenes; no song timing in account.json)")


def _build(args: argparse.Namespace) -> int:
    _render(Path(args.folder), args, Path(args.output) if args.output else None)
    return 0


def _preview(args: argparse.Namespace) -> int:
    folder = Path(args.folder)
    _, _, video = _render(folder, args)
    song = song_preview(SONG_PREVIEW_PATH)
    preview = OUTPUT_FOLDER / f"{folder.name}.preview.mp4"
    # Only for checking the timing locally. The posted Reel stays silent and
    # Instagram attaches the song itself.
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(song),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-shortest", str(preview)],
                   check=True)
    print(f"preview with the song: {preview}")
    return 0


def _finished_reel(folder: Path, args: argparse.Namespace) -> tuple[Path, str]:
    """The file to post (song inside) and its caption.

    A folder can hold the finished file itself, reel.mp4 (with caption.txt): animated Reels are
    built on the PC, because their 1440x2560 clips are ~100 MB per Reel, too heavy for git.
    """
    finished = folder / FINISHED_REEL_NAME
    if finished.is_file():
        caption_file = folder / "caption.txt"
        return finished, build_caption("", caption_file.read_text() if caption_file.is_file() else None)
    scene_set, question, video = _render(folder, args)
    # The song goes inside the file (the same copy TikTok gets), because
    # Instagram ignored songs attached through its Audio API.
    song = song_preview(SONG_PREVIEW_PATH)
    return (tiktok.with_song(video, song, OUTPUT_FOLDER / f"{folder.name}.withsong.mp4"),
            build_caption(question, scene_set.caption))


def _post_folder(folder: Path, args: argparse.Namespace) -> int:
    if folder.name in posted_folders(load_state()) and not args.again:
        print(f"error: {folder.name} was already posted (see state.json); use --again to post it anyway",
              file=sys.stderr)
        return 1
    with_song, caption = _finished_reel(folder, args)
    print("caption:\n  " + caption.replace("\n", "\n  "))
    result = post_reel(with_song, caption, publish=not args.check)
    if args.check:
        return 0
    record_post(folder, result.media_id, result.permalink)
    print(f"posted: {result.permalink or result.media_id}")
    # Instagram is recorded first, so a Facebook problem can never cause a
    # double post on Instagram; it still fails the run so GitHub emails.
    return _post_to_facebook(folder, with_song, caption)


def _post_to_facebook(folder: Path, video: Path, caption: str) -> int:
    try:
        link = facebook.post_reel_to_page(video, caption)
    except MetaError as error:
        print(f"error: Instagram is posted, but Facebook failed: {error}", file=sys.stderr)
        return 1
    record_extra(folder, "facebook", link)
    print(f"facebook: {link}")
    return 0


def _facebook(args: argparse.Namespace) -> int:
    """Post one Reel to the Facebook Page by itself (for example after a Facebook failure)."""
    folder = Path(args.folder)
    with_song, caption = _finished_reel(folder, args)
    return _post_to_facebook(folder, with_song, caption)


def _send_to_tiktok(folder: Path, video: Path) -> int:
    if not tiktok.configured():
        print("tiktok: not set up, skipping")
        return 0
    try:
        song = song_preview(SONG_PREVIEW_PATH)
        copy = tiktok.with_song(video, song, OUTPUT_FOLDER / f"{folder.name}.tiktok.mp4")
        tiktok.send_to_drafts(copy)
    except (MetaError, subprocess.CalledProcessError, OSError) as error:
        print(f"error: Instagram is posted, but sending to TikTok failed: {error}", file=sys.stderr)
        return 1
    return 0


# TikTok copies for uploading and scheduling by hand in TikTok Studio on desktop.
# Which Reels already got one is remembered locally (out/ is never committed),
# so each Reel lands in the folder exactly once.
TIKTOK_FOLDER_NAME = "softspots-tiktok"
TIKTOK_EXPORTED_PATH = OUTPUT_FOLDER / "tiktok-exported.json"
TIKTOK_CAPTION = "comment your number 👇 #aesthetic #vibes #cozy"


def _tiktok_exported() -> list[str]:
    return json.loads(TIKTOK_EXPORTED_PATH.read_text()) if TIKTOK_EXPORTED_PATH.exists() else []


def _tiktok_files(args: argparse.Namespace) -> int:
    destination = Path(args.folder) if args.folder else user_downloads() / TIKTOK_FOLDER_NAME
    done = set(_tiktok_exported())
    todo = []
    for folder in reel_folders():
        if folder.name in done and not args.again:
            continue
        if not (folder / FINISHED_REEL_NAME).is_file():
            try:
                find_scenes(folder)
            except SceneError:
                continue   # still waiting for its pictures
        todo.append(folder)
    if not todo:
        print(f"nothing new: every ready Reel already has a TikTok copy (in {destination} or already uploaded)")
        return 0

    destination.mkdir(parents=True, exist_ok=True)
    song = song_preview(SONG_PREVIEW_PATH)
    made = []
    for folder in todo:
        output = destination / f"{folder.name}.mp4"
        if (folder / FINISHED_REEL_NAME).is_file():
            shutil.copyfile(folder / FINISHED_REEL_NAME, output)
        else:
            _, _, video = _render(folder, args)
            tiktok.with_song(video, song, output)
        done.add(folder.name)
        # Saved after each one, so an interruption never makes a Reel twice.
        TIKTOK_EXPORTED_PATH.parent.mkdir(parents=True, exist_ok=True)
        TIKTOK_EXPORTED_PATH.write_text(json.dumps(sorted(done), indent=2) + "\n")
        made.append(output.name)

    print(f"\nTikTok copies (song built in) in {destination}:")
    for name in made:
        print(f"  {name}")
    print("\nUpload them at https://www.tiktok.com/tiktokstudio/upload in name order, one per day,")
    print(f"schedule each, and use this caption:\n  {TIKTOK_CAPTION}")
    return 0


def _tiktok(args: argparse.Namespace) -> int:
    folder = Path(args.folder)
    _, _, video = _render(folder, args)
    return _send_to_tiktok(folder, video)


def _post(args: argparse.Namespace) -> int:
    return _post_folder(Path(args.folder), args)


def _next(args: argparse.Namespace) -> int:
    if args.daily:
        # The workflow checks every 30 minutes; only post when a slot is due
        # (see account.json "schedule"), so repeat runs never double up.
        due, reason = is_due(load_state(), load_schedule())
        if not due:
            print(f"not due: {reason}")
            return 0
    done = posted_folders(load_state())
    for folder in reel_folders():
        if folder.name in done:
            continue
        if not _has_media(folder):
            # A folder with only its question.txt is still being made; skip it
            # rather than fail every day. One with scenes but a problem (a bad
            # file, a single scene) still stops the run, since that's a mistake.
            print(f"skipping {folder.name}: no pictures or clips yet")
            continue
        print(f"next up: {folder.name}")
        return _post_folder(folder, args)
    # Not a failure: the queue just ran dry. Say so plainly.
    print("nothing ready to post: make more scenes in softspots/scenes/")
    return 0


def _has_media(folder: Path) -> bool:
    return any(path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS | VIDEO_EXTENSIONS
               and path.stem.lower() != COVER_STEM for path in folder.iterdir())


def _import(args: argparse.Namespace) -> int:
    downloads = Path(args.downloads) if args.downloads else find_downloads()
    plan = plan_import(args.question, downloads, count=args.count, first=args.first, pattern=args.pattern,
                       max_age_hours=args.max_age_hours)
    print(f"{'would move' if args.dry_run else 'moving'} {len(plan.moves)} files from {downloads} into {plan.folder}:")
    for source, destination in plan.moves:
        print(f"  {source.name} -> {destination.name}")
    if args.dry_run:
        return 0
    run_import(plan)
    print(f'question: "{plan.question}"')
    print(f"next: python -m softspots preview {plan.folder.relative_to(ROOT.parent)}")
    return 0


def _queue(args: argparse.Namespace) -> int:
    done = posted_folders(load_state())
    folders = reel_folders()
    if not folders:
        print("scenes/ has no Reel folders yet")
    for folder in folders:
        if folder.name in done:
            status = "posted"
        elif (folder / FINISHED_REEL_NAME).is_file():
            status = f"ready ({FINISHED_REEL_NAME})"
        else:
            try:
                status = f"ready ({len(find_scenes(folder).scenes)} scenes)"
            except SceneError as error:
                status = f"not ready: {error}"
        print(f"{folder.name:<32} {status}")
    return 0


def _add_render_options(parser: argparse.ArgumentParser, with_question: bool = True) -> None:
    if with_question:
        parser.add_argument("--question",
                            help="text on the opening screen (default: the folder's question.txt, "
                                 f'else "{DEFAULT_QUESTION}")')
    parser.add_argument("--intro-seconds", type=float,
                        help="how long the question shows (default: until the song's first hit)")
    parser.add_argument("--seconds", type=float,
                        help="give every scene this length instead of cutting on the song's hits")


def _add_post_options(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--check", action="store_true",
                        help="upload and let Instagram check the video and song, but don't publish")
    parser.add_argument("--again", action="store_true", help="post even if this folder was posted before")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="softspots",
                                     description="Make and post 'which one would you pick' Reels.")
    commands = parser.add_subparsers(dest="command", required=True)

    build = commands.add_parser("build", help="turn a folder of scenes into a Reel")
    build.add_argument("folder", help="folder of scenes: 01.jpg, 02.mp4, ... and an optional cover.*")
    build.add_argument("-o", "--output", help="where to write the .mp4 (default: out/<folder name>.mp4)")
    _add_render_options(build)
    build.set_defaults(handler=_build)

    preview = commands.add_parser("preview", help="build a Reel with the song mixed in, to check timing")
    preview.add_argument("folder")
    _add_render_options(preview)
    preview.set_defaults(handler=_preview)

    post = commands.add_parser("post", help="build a Reel and post it with the song")
    post.add_argument("folder")
    _add_render_options(post, with_question=False)
    _add_post_options(post)
    post.set_defaults(handler=_post, question=None)

    next_parser = commands.add_parser("next", help="post the next Reel in scenes/ that hasn't gone up")
    _add_render_options(next_parser, with_question=False)
    _add_post_options(next_parser)
    next_parser.add_argument("--daily", action="store_true",
                             help="only post if a scheduled slot is due (for the workflow)")
    next_parser.set_defaults(handler=_next, question=None)

    fb = commands.add_parser("facebook", help="post one Reel to the Facebook Page only")
    fb.add_argument("folder")
    _add_render_options(fb, with_question=False)
    fb.set_defaults(handler=_facebook, question=None)

    files = commands.add_parser("tiktok-files", help="save TikTok copies (song built in) of new Reels to Downloads")
    files.add_argument("--folder", help=f"where to save them (default: Downloads/{TIKTOK_FOLDER_NAME})")
    files.add_argument("--again", action="store_true", help="also remake Reels that already got a TikTok copy")
    _add_render_options(files, with_question=False)
    files.set_defaults(handler=_tiktok_files, question=None)

    tiktok_parser = commands.add_parser("tiktok", help="send one Reel (song built in) to the TikTok app's inbox")
    tiktok_parser.add_argument("folder")
    _add_render_options(tiktok_parser, with_question=False)
    tiktok_parser.set_defaults(handler=_tiktok, question=None)

    importer = commands.add_parser("import", help="turn new Gemini downloads into the next Reel folder")
    importer.add_argument("question", help='the question the Gem gave you, e.g. "which shower are you choosing?"')
    importer.add_argument("--count", type=int, help="take only the newest COUNT downloads")
    importer.add_argument("--first", type=int,
                          help="take only the oldest FIRST downloads (several sets downloaded at once)")
    importer.add_argument("--downloads", help="the Downloads folder (default: found automatically)")
    importer.add_argument("--pattern", default=DEFAULT_PATTERN, help=f"which files count (default: {DEFAULT_PATTERN})")
    importer.add_argument("--max-age-hours", type=float, default=DEFAULT_MAX_AGE_HOURS,
                          help=f"only downloads from the last N hours count (default: {DEFAULT_MAX_AGE_HOURS})")
    importer.add_argument("--dry-run", action="store_true", help="show what would move, without moving anything")
    importer.set_defaults(handler=_import)

    queue = commands.add_parser("queue", help="list the Reels in scenes/ and which are posted")
    queue.set_defaults(handler=_queue)

    args = parser.parse_args(argv)
    try:
        return args.handler(args)
    except (SceneError, FrameError, RenderError, CaptionError, MetaError, ImportError_, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
