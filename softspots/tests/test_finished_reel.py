"""Folders that hold the finished Reel (reel.mp4) post that file without building anything."""

import argparse

import pytest

from softspots import cli


@pytest.fixture
def folder(tmp_path, monkeypatch):
    folder = tmp_path / "17a-snowed-in"
    folder.mkdir()
    (folder / "reel.mp4").write_bytes(b"video")
    (folder / "caption.txt").write_text("send this to your best friend 👀\n#bestfriend\n")
    monkeypatch.setattr(cli, "_render", lambda *a, **k: pytest.fail("a finished Reel must not be rebuilt"))
    return folder


def test_posts_the_finished_file_with_its_caption(folder):
    video, caption = cli._finished_reel(folder, argparse.Namespace())
    assert video == folder / "reel.mp4"
    assert caption == "send this to your best friend 👀\n#bestfriend"


def test_finished_reel_counts_as_ready(folder):
    assert cli._has_media(folder)


def test_tiktok_copy_is_the_same_file(folder, tmp_path, monkeypatch):
    monkeypatch.setattr(cli, "reel_folders", lambda: [folder])
    monkeypatch.setattr(cli, "TIKTOK_EXPORTED_PATH", tmp_path / "exported.json")
    monkeypatch.setattr(cli, "song_preview", lambda path: path)
    cli._tiktok_files(argparse.Namespace(folder=str(tmp_path / "tiktok"), again=False))
    assert (tmp_path / "tiktok" / "17a-snowed-in.mp4").read_bytes() == b"video"
