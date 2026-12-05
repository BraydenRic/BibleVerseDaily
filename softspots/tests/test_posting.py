import json
from pathlib import Path

import pytest

from softspots import cli, publish
from softspots.caption import DEFAULT_HASHTAGS, CaptionError, build_caption
from softspots.meta import MetaError
from softspots.postqueue import load_state, next_unposted, posted_folders, record_post, reel_folders
from softspots.scenes import find_scenes


# ---- caption ---------------------------------------------------------------

def test_default_caption_matches_the_tiktok_format():
    # One line, no question (it's on screen already), same as the TikTok caption.
    assert build_caption("where are you shitting the hardest?") == "comment your number 👇 #aesthetic #vibes #cozy"


def test_caption_file_is_used_as_written():
    assert build_caption("ignored", "line one\nline two #cozy") == "line one\nline two #cozy"


def test_caption_over_instagrams_limit_is_refused():
    with pytest.raises(CaptionError, match="2200"):
        build_caption("q", "x" * 2201)


def test_too_many_hashtags_are_refused():
    with pytest.raises(CaptionError, match="hashtags"):
        build_caption("q", " ".join(f"#tag{n}" for n in range(31)))


def test_caption_file_is_read_from_the_folder(tmp_path):
    for name in ("01.jpg", "02.jpg"):
        (tmp_path / name).write_bytes(b"")
    (tmp_path / "caption.txt").write_text("custom caption 🚽\n\n#toilet\n")
    assert find_scenes(tmp_path).caption == "custom caption 🚽\n\n#toilet"


# ---- queue -----------------------------------------------------------------

def test_queue_goes_in_folder_order_and_skips_posted(tmp_path):
    scenes = tmp_path / "scenes"
    for name in ("10-pools", "02-beds", "01-toilets", ".hidden"):
        (scenes / name).mkdir(parents=True)
    state_path = tmp_path / "state.json"

    assert [folder.name for folder in reel_folders(scenes)] == ["01-toilets", "02-beds", "10-pools"]
    assert next_unposted(scenes, load_state(state_path)).name == "01-toilets"

    record_post(scenes / "01-toilets", "media1", "https://instagram.com/reel/a", path=state_path)
    state = load_state(state_path)
    assert posted_folders(state) == {"01-toilets"}
    assert next_unposted(scenes, state).name == "02-beds"
    assert state["posted"][0]["permalink"] == "https://instagram.com/reel/a"


def test_empty_queue(tmp_path):
    assert next_unposted(tmp_path / "missing", {"posted": []}) is None


def test_cli_refuses_to_post_a_folder_twice(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cli, "load_state", lambda: {"posted": [{"folder": "01-toilets"}]})
    folder = tmp_path / "01-toilets"
    folder.mkdir()
    assert cli.main(["post", str(folder)]) == 1
    assert "already posted" in capsys.readouterr().err


# ---- publishing (Meta is faked) ---------------------------------------------

@pytest.fixture
def fake_meta(monkeypatch, tmp_path):
    calls = []
    statuses = iter(["IN_PROGRESS", "FINISHED"])

    def graph_post(path, **params):
        calls.append(("post", path, params))
        if path.endswith("/media"):
            return {"id": "container1", "uri": "https://rupload.facebook.com/x"}
        if path.endswith("/media_publish"):
            return {"id": "media1"}
        raise AssertionError(path)

    def graph_get(path, **params):
        calls.append(("get", path, params))
        if path == "container1":
            return {"status_code": next(statuses)}
        if path == "media1":
            return {"permalink": "https://www.instagram.com/reel/abc/"}
        raise AssertionError(path)

    monkeypatch.setattr(publish, "read_env", lambda: {"IG_USER_ID": "ig1", "FB_PAGE_TOKEN": "tok"})
    monkeypatch.setattr(publish, "load_account", lambda: {"audio": {"audio_id": "song1"}})
    monkeypatch.setattr(publish, "graph_post", graph_post)
    monkeypatch.setattr(publish, "graph_get", graph_get)
    monkeypatch.setattr(publish, "_upload", lambda container, token, video: calls.append(("upload", container)))
    monkeypatch.setattr(publish.time, "sleep", lambda seconds: None)
    video = tmp_path / "reel.mp4"
    video.write_bytes(b"0" * 1000)
    return calls, video


def test_post_attaches_the_song_uploads_waits_and_publishes(fake_meta):
    calls, video = fake_meta
    result = publish.post_reel(video, "caption", progress=lambda message: None)

    create = calls[0]
    assert create[1] == "ig1/media"
    assert create[2]["media_type"] == "REELS"
    assert create[2]["upload_type"] == "resumable"
    assert "audio_configuration" not in create[2]   # the song is in the file instead
    assert ("upload", "container1") in calls
    assert result.media_id == "media1"
    assert result.permalink == "https://www.instagram.com/reel/abc/"


def test_check_mode_never_publishes(fake_meta):
    calls, video = fake_meta
    result = publish.post_reel(video, "caption", publish=False, progress=lambda message: None)
    assert result.media_id is None
    assert not any(call[1].endswith("media_publish") for call in calls)


def test_processing_error_is_reported_with_instagrams_reason(fake_meta, monkeypatch):
    calls, video = fake_meta
    monkeypatch.setattr(publish, "graph_get",
                        lambda path, **params: {"status_code": "ERROR", "status": "Audio not available"})
    with pytest.raises(MetaError, match="Audio not available"):
        publish.post_reel(video, "caption", progress=lambda message: None)
    assert not any(call[1].endswith("media_publish") for call in calls)


def test_processing_that_never_finishes_times_out(fake_meta, monkeypatch):
    calls, video = fake_meta
    monkeypatch.setattr(publish, "graph_get", lambda path, **params: {"status_code": "IN_PROGRESS"})
    clock = iter(range(0, 10_000, 100))
    with pytest.raises(MetaError, match="still processing"):
        publish._wait_until_processed("container1", "tok", sleep=lambda s: None, clock=lambda: next(clock))


def test_missing_song_in_account_file(tmp_path):
    (tmp_path / "account.json").write_text('{"audio": {}}')
    with pytest.raises(MetaError, match="audio_id"):
        publish.load_account(tmp_path / "account.json")


# ---- settings from GitHub secrets -----------------------------------------------

def test_github_secrets_fill_in_when_there_is_no_env_file(tmp_path, monkeypatch):
    from softspots.meta import read_env
    monkeypatch.setenv("SOFTSPOTS_IG_USER_ID", "ig-from-github")
    monkeypatch.setenv("SOFTSPOTS_FB_PAGE_TOKEN", "token-from-github")
    values = read_env(tmp_path / "missing.env")
    assert values == {"IG_USER_ID": "ig-from-github", "FB_PAGE_TOKEN": "token-from-github"}


def test_github_secrets_win_over_the_env_file(tmp_path, monkeypatch):
    from softspots.meta import read_env
    env_file = tmp_path / ".env"
    env_file.write_text("IG_USER_ID=local\nFB_APP_ID=app\n")
    monkeypatch.setenv("SOFTSPOTS_IG_USER_ID", "github")
    monkeypatch.delenv("SOFTSPOTS_FB_PAGE_TOKEN", raising=False)
    assert read_env(env_file) == {"IG_USER_ID": "github", "FB_APP_ID": "app"}


def test_no_settings_at_all_is_a_clear_error(tmp_path, monkeypatch):
    from softspots.meta import read_env
    monkeypatch.delenv("SOFTSPOTS_IG_USER_ID", raising=False)
    monkeypatch.delenv("SOFTSPOTS_FB_PAGE_TOKEN", raising=False)
    with pytest.raises(MetaError, match="SOFTSPOTS_IG_USER_ID"):
        read_env(tmp_path / "missing.env")


def _schedule():
    return {"timezone": "America/Los_Angeles", "post_times": ["12:00", "19:00"], "min_hours_between_posts": 3}


def _at(hour, minute=0, day=5):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime(2026, 12, day, hour, minute, tzinfo=ZoneInfo("America/Los_Angeles"))


def _posted(*moments):
    return {"posted": [{"folder": f"0{i}", "posted_at": m.isoformat()} for i, m in enumerate(moments)]}


def test_nothing_is_due_before_the_first_slot():
    from softspots.postqueue import is_due
    assert is_due(_posted(), _schedule(), _at(11, 59))[0] is False


def test_each_slot_posts_once():
    from softspots.postqueue import is_due
    assert is_due(_posted(), _schedule(), _at(12, 7))[0] is True
    assert is_due(_posted(_at(12, 8)), _schedule(), _at(12, 37))[0] is False      # noon slot used
    assert is_due(_posted(_at(12, 8)), _schedule(), _at(19, 7))[0] is True        # evening slot
    assert is_due(_posted(_at(12, 8), _at(19, 8)), _schedule(), _at(21, 7))[0] is False


def test_yesterdays_posts_dont_count_today():
    from softspots.postqueue import is_due
    assert is_due(_posted(_at(12, 8, day=4), _at(19, 8, day=4)), _schedule(), _at(12, 7))[0] is True


def test_missed_slots_catch_up_but_never_back_to_back():
    from softspots.postqueue import is_due
    # GitHub skipped the noon runs: at 19:07 nothing is up yet, so one posts.
    assert is_due(_posted(), _schedule(), _at(19, 7))[0] is True
    # The second catch-up post waits until 3 hours after the first.
    due, reason = is_due(_posted(_at(19, 8)), _schedule(), _at(19, 37))
    assert due is False and "3h" in reason
    assert is_due(_posted(_at(19, 8)), _schedule(), _at(22, 10))[0] is True


def test_a_late_catch_up_fills_the_slot_it_missed_not_the_next_one():
    from softspots.postqueue import is_due
    # 2026-12-04: the 7 pm run never came, so that Reel went up at 1:20 am.
    state = _posted(_at(12, 46, day=4), _at(1, 20, day=5))
    assert is_due(state, _schedule(), _at(11, 59))[0] is False
    assert is_due(state, _schedule(), _at(12, 7))[0] is True       # noon still owed
    after_noon = _posted(_at(12, 46, day=4), _at(1, 20, day=5), _at(12, 8))
    assert is_due(after_noon, _schedule(), _at(12, 37))[0] is False
    assert is_due(after_noon, _schedule(), _at(19, 7))[0] is True


def test_a_missed_evening_is_caught_up_after_midnight():
    from softspots.postqueue import is_due
    assert is_due(_posted(_at(12, 8, day=4)), _schedule(), _at(0, 20))[0] is True


def test_a_long_outage_owes_at_most_a_days_slots():
    from softspots.postqueue import is_due
    state = _posted(_at(12, 8, day=1))
    due, reason = is_due(state, _schedule(), _at(19, 7))
    assert due is True and reason.startswith("2 open")


def test_daily_run_does_nothing_when_no_slot_is_due(monkeypatch, capsys):
    monkeypatch.setattr(cli, "is_due", lambda state, schedule: (False, "1 posted today, 1 slot(s) passed"))
    monkeypatch.setattr(cli, "load_state", lambda: {"posted": []})
    monkeypatch.setattr(cli, "reel_folders", lambda: (_ for _ in ()).throw(AssertionError("should not look")))
    assert cli.main(["next", "--daily"]) == 0
    assert "not due" in capsys.readouterr().out


def _queue_in(tmp_path, monkeypatch, folders: dict[str, list[str]]):
    scenes = tmp_path / "scenes"
    for name, files in folders.items():
        (scenes / name).mkdir(parents=True)
        for file in files:
            (scenes / name / file).write_bytes(b"")
    monkeypatch.setattr(cli, "reel_folders", lambda: sorted(p for p in scenes.iterdir()))
    monkeypatch.setattr(cli, "load_state", lambda: {"posted": []})
    posted = []
    monkeypatch.setattr(cli, "_post_folder", lambda folder, args: posted.append(folder.name) or 0)
    return posted


def test_next_skips_folders_still_waiting_for_scenes(tmp_path, monkeypatch, capsys):
    posted = _queue_in(tmp_path, monkeypatch, {"01-toilets": ["question.txt"], "02-beds": ["01.jpg", "02.jpg"]})
    assert cli.main(["next"]) == 0
    assert posted == ["02-beds"]
    assert "skipping 01-toilets" in capsys.readouterr().out


def test_next_with_nothing_ready_is_not_a_failure(tmp_path, monkeypatch, capsys):
    posted = _queue_in(tmp_path, monkeypatch, {"01-toilets": ["question.txt", "cover.jpg"]})
    assert cli.main(["next"]) == 0
    assert posted == []
    assert "nothing ready" in capsys.readouterr().out
