import os
from pathlib import Path

import pytest

from softspots import cli
from softspots.importer import ImportError_, plan_import, run_import, slugify


def _download(folder: Path, name: str, when: int) -> Path:
    path = folder / name
    path.write_bytes(name.encode())
    os.utime(path, (when, when))
    return path


@pytest.fixture
def downloads(tmp_path):
    folder = tmp_path / "Downloads"
    folder.mkdir()
    # Downloaded out of name order, on purpose: order must come from time.
    _download(folder, "Gemini_Generated_Image_zzz.jpg", 100)
    _download(folder, "Gemini_Generated_Image_aaa.jpg", 200)
    _download(folder, "Gemini_Generated_Image_mmm.png", 300)
    _download(folder, "Gemini_Generated_Video_kkk.mp4", 400)
    _download(folder, "holiday-photo.jpg", 500)   # not from Gemini: left alone
    _download(folder, "Gemini_Generated_notes.txt", 600)   # not media: left alone
    return folder


@pytest.fixture
def scenes(tmp_path):
    root = tmp_path / "scenes"
    (root / "01-toilets").mkdir(parents=True)
    (root / "02-beds").mkdir()
    return root


def test_import_files_downloads_in_order_as_the_next_reel(downloads, scenes):
    plan = plan_import("which shower are you choosing?", downloads, scenes, now=1000)
    assert plan.folder == scenes / "03-which-shower-are-you-choosing"
    assert [(s.name, d.name) for s, d in plan.moves] == [
        ("Gemini_Generated_Image_zzz.jpg", "01.jpg"), ("Gemini_Generated_Image_aaa.jpg", "02.jpg"),
        ("Gemini_Generated_Image_mmm.png", "03.png"), ("Gemini_Generated_Video_kkk.mp4", "04.mp4")]
    run_import(plan)
    assert sorted(p.name for p in plan.folder.iterdir()) == ["01.jpg", "02.jpg", "03.png", "04.mp4", "question.txt"]
    assert (plan.folder / "question.txt").read_text() == "which shower are you choosing?\n"
    assert (plan.folder / "01.jpg").read_bytes() == b"Gemini_Generated_Image_zzz.jpg"
    # Moved, not copied, and nothing else touched.
    assert sorted(p.name for p in downloads.iterdir()) == ["Gemini_Generated_notes.txt", "holiday-photo.jpg"]


def test_count_takes_only_the_newest(downloads, scenes):
    plan = plan_import("q?", downloads, scenes, count=2, now=1000)
    assert [s.name for s, _ in plan.moves] == ["Gemini_Generated_Image_mmm.png", "Gemini_Generated_Video_kkk.mp4"]


def test_too_few_downloads(tmp_path, scenes):
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(ImportError_, match="found 0"):
        plan_import("q?", empty, scenes, now=1000)


def test_too_many_downloads_points_to_count(tmp_path, scenes):
    folder = tmp_path / "many"
    folder.mkdir()
    for n in range(25):
        _download(folder, f"Gemini_Generated_Image_{n}.jpg", n)
    with pytest.raises(ImportError_, match="--count"):
        plan_import("q?", folder, scenes, now=1000)


def test_emoji_and_empty_questions_are_refused_before_anything_moves(downloads, scenes):
    with pytest.raises(ImportError_, match="emoji"):
        plan_import("which toilet? 🚽", downloads, scenes, now=1000)
    with pytest.raises(ImportError_, match="empty"):
        plan_import("   ", downloads, scenes, now=1000)
    assert len(list(downloads.glob("Gemini_Generated_*"))) == 5


def test_slugify():
    assert slugify("you haven't slept in 5 days… which bed are you choosing?") == "you-haven-t-slept-in-5-days-which-bed"
    assert slugify("¿dónde? café") == "donde-cafe"
    assert slugify("???") == "reel"


def test_cli_dry_run_moves_nothing(downloads, scenes, monkeypatch, capsys):
    monkeypatch.setattr("softspots.importer.SCENES_ROOT", scenes)
    monkeypatch.setattr(cli, "plan_import", lambda q, d, count, first, pattern, max_age_hours: plan_import(q, d, scenes, count=count, first=first, pattern=pattern, now=1000))
    assert cli.main(["import", "which bath?", "--downloads", str(downloads), "--dry-run"]) == 0
    assert "would move 4 files" in capsys.readouterr().out
    assert len(list(downloads.glob("Gemini_Generated_*"))) == 5
    assert not (scenes / "03-which-bath").exists()


def test_old_downloads_are_ignored(downloads, scenes):
    # At time 100000 everything in the fixture is over a day old.
    with pytest.raises(ImportError_, match="last 24 hours"):
        plan_import("q?", downloads, scenes, now=100_000)
    _download(downloads, "Gemini_Generated_Image_new1.jpg", 99_000)
    _download(downloads, "Gemini_Generated_Image_new2.jpg", 99_500)
    plan = plan_import("q?", downloads, scenes, now=100_000)
    assert [s.name for s, _ in plan.moves] == ["Gemini_Generated_Image_new1.jpg", "Gemini_Generated_Image_new2.jpg"]


def test_same_name_copies_sort_by_their_number_when_times_tie(tmp_path, scenes):
    folder = tmp_path / "dl"
    folder.mkdir()
    for name in ["Gemini_Generated_Image_x (2).jpg", "Gemini_Generated_Image_x.jpg", "Gemini_Generated_Image_x (1).jpg"]:
        _download(folder, name, 500)
    plan = plan_import("q?", folder, scenes, now=1000)
    assert [s.name for s, _ in plan.moves] == [
        "Gemini_Generated_Image_x.jpg", "Gemini_Generated_Image_x (1).jpg", "Gemini_Generated_Image_x (2).jpg"]


def test_first_takes_the_oldest_set_when_several_were_downloaded(tmp_path, scenes):
    folder = tmp_path / "dl"
    folder.mkdir()
    for n in range(12):   # two sets of 6, downloaded one after the other
        _download(folder, f"Gemini_Generated_Image_{n:02d}.jpg", 100 + n)
    plan = plan_import("showers?", folder, scenes, first=6, now=1000)
    assert [s.name for s, _ in plan.moves] == [f"Gemini_Generated_Image_{n:02d}.jpg" for n in range(6)]
    run_import(plan)
    second = plan_import("hot tubs?", folder, scenes, first=6, now=1000)
    assert [s.name for s, _ in second.moves] == [f"Gemini_Generated_Image_{n:02d}.jpg" for n in range(6, 12)]
