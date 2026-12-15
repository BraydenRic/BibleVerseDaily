from pathlib import Path

import pytest

from softspots.scenes import MAX_SCENES, SceneError, find_scenes


def _touch(folder: Path, *names: str) -> None:
    for name in names:
        (folder / name).write_bytes(b"")


def test_scenes_sort_by_number_not_by_text(tmp_path):
    _touch(tmp_path, "10.jpg", "2.jpg", "1.mp4")
    names = [scene.path.name for scene in find_scenes(tmp_path).scenes]
    assert names == ["1.mp4", "2.jpg", "10.jpg"]


def test_pictures_and_videos_mix(tmp_path):
    _touch(tmp_path, "01.jpg", "02.MP4", "03.webp")
    assert [scene.is_video for scene in find_scenes(tmp_path).scenes] == [False, True, False]


def test_cover_is_kept_apart_from_the_numbered_scenes(tmp_path):
    _touch(tmp_path, "cover.png", "01.jpg", "02.jpg")
    scene_set = find_scenes(tmp_path)
    assert scene_set.cover.path.name == "cover.png"
    assert len(scene_set.scenes) == 2


def test_no_cover_is_fine(tmp_path):
    _touch(tmp_path, "01.jpg", "02.jpg")
    assert find_scenes(tmp_path).cover is None


def test_two_covers_are_refused(tmp_path):
    _touch(tmp_path, "cover.png", "cover.mp4", "01.jpg", "02.jpg")
    with pytest.raises(SceneError, match="two cover"):
        find_scenes(tmp_path)


def test_windows_and_hidden_files_are_ignored(tmp_path):
    _touch(tmp_path, "01.jpg", "01.jpg:Zone.Identifier", "02.jpg", ".DS_Store", "desktop.ini", "Thumbs.db")
    assert len(find_scenes(tmp_path).scenes) == 2


def test_unsupported_files_are_refused_not_skipped(tmp_path):
    # Skipping one would renumber every scene after it.
    _touch(tmp_path, "01.jpg", "02.heic", "03.jpg")
    with pytest.raises(SceneError, match="02.heic"):
        find_scenes(tmp_path)


def test_too_few_scenes(tmp_path):
    _touch(tmp_path, "cover.jpg", "01.jpg")
    with pytest.raises(SceneError, match="at least 2"):
        find_scenes(tmp_path)


def test_too_many_scenes(tmp_path):
    _touch(tmp_path, *[f"{index}.jpg" for index in range(MAX_SCENES + 1)])
    with pytest.raises(SceneError, match="the most is"):
        find_scenes(tmp_path)


def test_missing_folder(tmp_path):
    with pytest.raises(SceneError, match="not a folder"):
        find_scenes(tmp_path / "nope")


def test_question_file_is_read_and_not_counted_as_a_scene(tmp_path):
    _touch(tmp_path, "01.jpg", "02.jpg")
    (tmp_path / "question.txt").write_text("where are you\nshitting the hardest?\n")
    scene_set = find_scenes(tmp_path)
    assert scene_set.question == "where are you shitting the hardest?"
    assert len(scene_set.scenes) == 2


def test_question_file_from_windows_notepad(tmp_path):
    _touch(tmp_path, "01.jpg", "02.jpg")
    (tmp_path / "Question.txt").write_bytes("﻿which shower are you choosing?\r\n".encode("utf-8"))
    assert find_scenes(tmp_path).question == "which shower are you choosing?"


def test_no_question_file_means_no_question(tmp_path):
    _touch(tmp_path, "01.jpg", "02.jpg")
    assert find_scenes(tmp_path).question is None


def test_empty_question_file_is_refused(tmp_path):
    _touch(tmp_path, "01.jpg", "02.jpg")
    (tmp_path / "question.txt").write_text("  \n")
    with pytest.raises(SceneError, match="empty"):
        find_scenes(tmp_path)


def test_other_text_files_are_still_refused(tmp_path):
    _touch(tmp_path, "01.jpg", "02.jpg", "notes.txt")
    with pytest.raises(SceneError, match="notes.txt"):
        find_scenes(tmp_path)


def test_labels_follow_scene_order_and_blank_means_none(tmp_path):
    _touch(tmp_path, "01.jpg", "02.jpg", "03.jpg")
    (tmp_path / "labels.txt").write_text("hot air balloon\n\nflamingo raft\n")
    assert find_scenes(tmp_path).labels == ["hot air balloon", None, "flamingo raft"]


def test_no_labels_file_means_no_labels(tmp_path):
    _touch(tmp_path, "01.jpg", "02.jpg")
    assert find_scenes(tmp_path).labels is None


def test_label_count_must_match_the_scenes(tmp_path):
    _touch(tmp_path, "01.jpg", "02.jpg", "03.jpg")
    (tmp_path / "labels.txt").write_text("one\ntwo\n")
    with pytest.raises(SceneError, match="2 lines for 3 scenes"):
        find_scenes(tmp_path)


def test_instruction_is_read_and_not_a_scene(tmp_path):
    from PIL import Image
    for number in (1, 2):
        Image.new("RGB", (90, 160)).save(tmp_path / f"0{number}.jpg")
    (tmp_path / "instruction.txt").write_text("pick one thing\nto bring\n")
    scene_set = find_scenes(tmp_path)
    assert scene_set.instruction == "pick one thing to bring"
    assert len(scene_set.scenes) == 2
