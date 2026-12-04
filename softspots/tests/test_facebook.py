import pytest

from softspots import cli, facebook
from softspots.facebook import FacebookError


@pytest.fixture
def fake_fb(monkeypatch, tmp_path):
    calls = []
    phases = iter([{"video_status": "processing", "publishing_phase": {"status": "in_progress"}},
                   {"video_status": "ready", "publishing_phase": {"status": "complete"}}])

    def graph_post(path, **params):
        calls.append(("post", path, params))
        if params["upload_phase"] == "start":
            return {"video_id": "vid1", "upload_url": "https://rupload.facebook.com/x"}
        return {"success": True}

    def graph_get(path, **params):
        calls.append(("get", path, params))
        if params["fields"] == "status":
            return {"status": next(phases)}
        return {"permalink_url": "/reel/123"}

    monkeypatch.setattr(facebook, "read_env", lambda: {"FB_PAGE_ID": "page1", "FB_PAGE_TOKEN": "tok"})
    monkeypatch.setattr(facebook, "graph_post", graph_post)
    monkeypatch.setattr(facebook, "graph_get", graph_get)
    monkeypatch.setattr(facebook, "_upload", lambda video_id, token, video: calls.append(("upload", video_id)))
    monkeypatch.setattr(facebook.time, "sleep", lambda seconds: None)
    video = tmp_path / "reel.mp4"
    video.write_bytes(b"0" * 100)
    return calls, video


def test_reel_is_started_uploaded_finished_and_published(fake_fb):
    calls, video = fake_fb
    link = facebook.post_reel_to_page(video, "comment your number", progress=lambda message: None)
    assert link == "https://www.facebook.com/reel/123"
    start, upload, finish = calls[0], calls[1], calls[2]
    assert start[1] == "page1/video_reels" and start[2]["upload_phase"] == "start"
    assert upload == ("upload", "vid1")
    assert finish[2]["upload_phase"] == "finish"
    assert finish[2]["video_state"] == "PUBLISHED"
    assert finish[2]["description"] == "comment your number"


def test_processing_error_is_reported(fake_fb, monkeypatch):
    calls, video = fake_fb
    monkeypatch.setattr(facebook, "graph_get", lambda path, **params: {"status": {"video_status": "error"}})
    with pytest.raises(FacebookError, match="couldn't process"):
        facebook.post_reel_to_page(video, "c", progress=lambda message: None)


def test_facebook_failure_fails_the_run_but_instagram_stays_recorded(monkeypatch, tmp_path, capsys):
    def fail(video, caption):
        raise FacebookError("nope")

    monkeypatch.setattr(facebook, "post_reel_to_page", fail)
    assert cli._post_to_facebook(tmp_path / "01-x", tmp_path / "v.mp4", "c") == 1
    assert "Instagram is posted" in capsys.readouterr().err


def test_facebook_link_is_saved_with_the_instagram_record(tmp_path):
    from softspots.postqueue import load_state, record_extra, record_post
    state = tmp_path / "state.json"
    folder = tmp_path / "01-toilets"
    record_post(folder, "m1", "https://instagram.com/reel/a", path=state)
    record_extra(folder, "facebook", "https://www.facebook.com/reel/1", path=state)
    assert load_state(state)["posted"][0]["facebook"] == "https://www.facebook.com/reel/1"
