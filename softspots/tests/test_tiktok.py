import subprocess
from pathlib import Path

import pytest

from softspots import cli, tiktok
from softspots.tiktok import TikTokError


class FakeRun:
    def __init__(self, codes):
        self.codes, self.calls = list(codes), []

    def __call__(self, command, **kwargs):
        self.calls.append((command, kwargs.get("input")))
        return subprocess.CompletedProcess(command, self.codes.pop(0), "", "boom")


def test_new_refresh_token_is_saved_to_github_when_running_there(monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_REPOSITORY", "me/repo")
    run = FakeRun([0])
    tiktok._store_refresh_token_on_github("new-token", run=run)
    command, given = run.calls[0]
    assert command == ["gh", "secret", "set", "SOFTSPOTS_TIKTOK_REFRESH_TOKEN", "-R", "me/repo"]
    assert given == "new-token"   # passed on stdin, never as an argument that could be logged


def test_nothing_is_sent_to_github_when_running_locally(monkeypatch):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    run = FakeRun([])
    tiktok._store_refresh_token_on_github("new-token", run=run)
    assert run.calls == []


def test_failing_to_save_the_token_is_loud_after_retries(monkeypatch):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("GITHUB_REPOSITORY", "me/repo")
    monkeypatch.setattr(tiktok.time, "sleep", lambda s: None)
    run = FakeRun([1, 1, 1])
    with pytest.raises(TikTokError, match="reconnect TikTok"):
        tiktok._store_refresh_token_on_github("new-token", run=run)
    assert len(run.calls) == 3


def test_send_to_drafts_uploads_one_chunk_and_waits_for_the_inbox(monkeypatch, tmp_path):
    video = tmp_path / "reel.mp4"
    video.write_bytes(b"x" * 1234)
    calls = []
    monkeypatch.setattr(tiktok, "refresh_tokens", lambda: {"TIKTOK_ACCESS_TOKEN": "act"})
    statuses = iter(["PROCESSING_UPLOAD", "SEND_TO_USER_INBOX"])

    def api(url, token, payload, label):
        calls.append((url, payload))
        if url == tiktok.INBOX_INIT_URL:
            return {"publish_id": "pub1", "upload_url": "https://upload.example/x"}
        return {"status": next(statuses)}

    class Response:
        def __enter__(self): return self
        def __exit__(self, *a): return False

    uploads = []
    monkeypatch.setattr(tiktok, "_api", api)
    monkeypatch.setattr(tiktok.urllib.request, "urlopen", lambda req, timeout: uploads.append(req) or Response())
    monkeypatch.setattr(tiktok.time, "sleep", lambda s: None)

    assert tiktok.send_to_drafts(video, progress=lambda m: None) == "pub1"
    assert calls[0][1]["source_info"] == {"source": "FILE_UPLOAD", "video_size": 1234,
                                          "chunk_size": 1234, "total_chunk_count": 1}
    assert uploads[0].get_header("Content-range") == "bytes 0-1233/1234"


def test_failed_processing_is_an_error(monkeypatch, tmp_path):
    video = tmp_path / "reel.mp4"
    video.write_bytes(b"x")
    monkeypatch.setattr(tiktok, "refresh_tokens", lambda: {"TIKTOK_ACCESS_TOKEN": "act"})
    monkeypatch.setattr(tiktok, "_api", lambda url, token, payload, label:
                        {"publish_id": "p", "upload_url": "https://u"} if url == tiktok.INBOX_INIT_URL else {"status": "FAILED"})

    class Response:
        def __enter__(self): return self
        def __exit__(self, *a): return False

    monkeypatch.setattr(tiktok.urllib.request, "urlopen", lambda req, timeout: Response())
    with pytest.raises(TikTokError, match="couldn't process"):
        tiktok.send_to_drafts(video, progress=lambda m: None)


def test_tiktok_is_skipped_when_not_set_up(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(tiktok, "configured", lambda: False)
    assert cli._send_to_tiktok(tmp_path, tmp_path / "v.mp4") == 0
    assert "not set up" in capsys.readouterr().out


def test_tiktok_failure_fails_the_run_but_instagram_stays_recorded(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(tiktok, "configured", lambda: True)
    monkeypatch.setattr(cli, "song_preview", lambda path: path)
    monkeypatch.setattr(tiktok, "with_song", lambda video, song, out: out)
    monkeypatch.setattr(tiktok, "send_to_drafts", lambda video: (_ for _ in ()).throw(TikTokError("nope")))
    assert cli._send_to_tiktok(tmp_path / "01-x", tmp_path / "v.mp4") == 1
    assert "Instagram is posted" in capsys.readouterr().err


def test_tiktok_files_makes_each_ready_reel_once(monkeypatch, tmp_path, capsys):
    scenes = tmp_path / "scenes"
    for name, files in {"01-toilets": ["01.jpg", "02.jpg"], "02-beds": ["01.jpg", "02.jpg"], "03-showers": ["question.txt"]}.items():
        (scenes / name).mkdir(parents=True)
        for f in files:
            (scenes / name / f).write_bytes(b"")
    monkeypatch.setattr(cli, "reel_folders", lambda: sorted(scenes.iterdir()))
    monkeypatch.setattr(cli, "TIKTOK_EXPORTED_PATH", tmp_path / "exported.json")
    monkeypatch.setattr(cli, "song_preview", lambda path: tmp_path / "song.m4a")
    monkeypatch.setattr(cli, "_render", lambda folder, args: (None, None, tmp_path / f"{folder.name}.mp4"))
    made = []
    monkeypatch.setattr(tiktok, "with_song", lambda video, song, out: made.append(out.name) or out)
    out = tmp_path / "tiktok"

    assert cli.main(["tiktok-files", "--folder", str(out)]) == 0
    assert made == ["01-toilets.mp4", "02-beds.mp4"]          # 03 has no pictures yet: skipped
    assert "comment your number" in capsys.readouterr().out

    assert cli.main(["tiktok-files", "--folder", str(out)]) == 0
    assert made == ["01-toilets.mp4", "02-beds.mp4"]          # nothing made twice
    assert "nothing new" in capsys.readouterr().out
