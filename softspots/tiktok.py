"""Send finished Reels to the TikTok account's drafts (soft.spots5).

TikTok only lets an unreviewed ("sandbox") app post privately, so instead the
video goes to the account's TikTok inbox as a draft. The owner opens it in the
TikTok app, adds the "Let Go" sound from TikTok's library, and posts. That's
the "Upload" flow in TikTok's Content Posting API.

Tokens: an access token lasts 2 hours and a refresh token 180 days, and every
refresh returns a NEW refresh token that must replace the old one (TikTok's
"refresh token rotation"). Secrets live in .env locally and in GitHub secrets
on the schedule; nothing here prints them.
"""

from __future__ import annotations

import json
import os
import secrets
import subprocess
import time
import urllib.parse
import urllib.request
from pathlib import Path

from .meta import ENV_PATH, MetaError, read_env, require, send, write_env

AUTHORIZE_URL = "https://www.tiktok.com/v2/auth/authorize/"
TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
INBOX_INIT_URL = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"
STATUS_URL = "https://open.tiktokapis.com/v2/post/publish/status/fetch/"
REDIRECT_URI = "https://braydenric.github.io/softspots/"
SCOPES = "user.info.basic,video.upload"
STATE_FILE = ENV_PATH.parent / "out" / "tiktok-login-state.txt"


class TikTokError(MetaError):
    """TikTok refused a request, or a setting is missing."""


def login_link() -> str:
    """The link the owner opens once to connect their TikTok account."""
    client_key, = require(read_env(), "TIKTOK_CLIENT_KEY")
    # A random value TikTok sends back unchanged; checking it proves the
    # returned code came from this login and not from someone else's link.
    state = secrets.token_urlsafe(16)
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(state)
    query = urllib.parse.urlencode({"client_key": client_key, "response_type": "code", "scope": SCOPES,
                                    "redirect_uri": REDIRECT_URI, "state": state})
    return f"{AUTHORIZE_URL}?{query}"


def _token_request(**fields: str) -> dict:
    body = urllib.parse.urlencode(fields).encode()
    request = urllib.request.Request(TOKEN_URL, data=body, method="POST",
                                     headers={"Content-Type": "application/x-www-form-urlencoded"})
    response = send(request, "TikTok token request")
    if "access_token" not in response:
        raise TikTokError(f"TikTok didn't return a token: {response.get('error_description') or response.get('error') or response}")
    return response


def _save_tokens(response: dict, now: float | None = None) -> dict:
    now = time.time() if now is None else now
    values = {
        "TIKTOK_ACCESS_TOKEN": response["access_token"],
        "TIKTOK_REFRESH_TOKEN": response["refresh_token"],
        "TIKTOK_OPEN_ID": response.get("open_id", ""),
        "TIKTOK_REFRESH_EXPIRES_AT": str(int(now + int(response.get("refresh_expires_in", 0)))),
    }
    write_env(values)
    return values


def finish_login(returned_url: str) -> dict:
    """Swap the code in the address TikTok sent you back to for tokens."""
    env = read_env()
    client_key, client_secret = require(env, "TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET")
    params = urllib.parse.parse_qs(urllib.parse.urlparse(returned_url.strip()).query)
    if "error" in params:
        raise TikTokError(f"TikTok login was not approved: {params.get('error_description', params['error'])[0]}")
    if "code" not in params:
        raise TikTokError("that address has no ?code= in it; copy the whole address after approving")
    expected = STATE_FILE.read_text().strip() if STATE_FILE.exists() else None
    if expected is None or params.get("state", [""])[0] != expected:
        raise TikTokError("that address doesn't match the last login link; make a new link and try again")
    response = _token_request(client_key=client_key, client_secret=client_secret, code=params["code"][0],
                              grant_type="authorization_code", redirect_uri=REDIRECT_URI)
    STATE_FILE.unlink(missing_ok=True)
    saved = _save_tokens(response)
    return {"scopes": response.get("scope", ""), "refresh_token_days": round(int(response.get("refresh_expires_in", 0)) / 86400),
            "open_id_saved": bool(saved["TIKTOK_OPEN_ID"])}


GITHUB_SECRET_NAME = "SOFTSPOTS_TIKTOK_REFRESH_TOKEN"


def configured() -> bool:
    try:
        env = read_env()
    except MetaError:
        return False
    return all(env.get(key) for key in ("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN"))


def _store_refresh_token_on_github(token: str, run=subprocess.run) -> None:
    """On GitHub Actions, save the new refresh token as the repo secret.

    TikTok invalidates the old refresh token on every refresh, so if the new
    one weren't saved, tomorrow's run would be locked out until someone
    reconnected the account by hand. Tried a few times for that reason.
    """
    repository = os.environ.get("GITHUB_REPOSITORY")
    if not (os.environ.get("GITHUB_ACTIONS") and repository):
        return   # running locally: .env already has the new token
    last_error = ""
    for _ in range(3):
        result = run(["gh", "secret", "set", GITHUB_SECRET_NAME, "-R", repository],
                     input=token, text=True, capture_output=True)
        if result.returncode == 0:
            return
        last_error = (result.stderr or "").strip()
        time.sleep(5)
    raise TikTokError(f"couldn't save the new TikTok refresh token to GitHub ({last_error}); "
                      f"reconnect TikTok and update {GITHUB_SECRET_NAME}")


def refresh_tokens() -> dict:
    """Get a fresh access token. The refresh token changes too, and the new one is saved."""
    env = read_env()
    client_key, client_secret, refresh = require(env, "TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN")
    response = _token_request(client_key=client_key, client_secret=client_secret,
                              grant_type="refresh_token", refresh_token=refresh)
    saved = _save_tokens(response)
    _store_refresh_token_on_github(saved["TIKTOK_REFRESH_TOKEN"])
    return saved


# The song as uploaded measured -15.9 LUFS with peaks at -0.4 dBTP. Taking
# 1.1 dB off lands it near -17 LUFS (a touch softer, which suits the calm
# style) with peaks at -1.5 dBTP, so Instagram's and TikTok's re-encoding
# can't push it into crackle. Same song every time, so a fixed gain is enough.
SONG_GAIN_DB = -1.1


def with_song(video: Path, song: Path, output: Path) -> Path:
    """The TikTok copy: the Reel with the song mixed in from the start, so its
    cuts land on the beats. TikTok's API can't attach a sound from its library,
    so the song travels inside the file instead."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-i", str(song),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", f"volume={SONG_GAIN_DB}dB", "-c:a", "aac", "-b:a", "128k",
                    "-movflags", "+faststart", "-shortest", str(output)], check=True)
    return output


def _api(url: str, token: str, payload: dict, label: str) -> dict:
    request = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST",
                                     headers={"Authorization": f"Bearer {token}",
                                              "Content-Type": "application/json; charset=UTF-8"})
    response = send(request, label)
    error = response.get("error", {})
    if error.get("code") not in (None, "ok"):
        raise TikTokError(f"{label} failed: {error.get('message') or error.get('code')}")
    return response.get("data", {})


def send_to_drafts(video: Path, *, progress=print, poll_seconds: float = 5, timeout_seconds: float = 300) -> str:
    """Upload a finished Reel to the TikTok inbox; the owner finishes it in the app.
    Returns TikTok's publish ID."""
    token = refresh_tokens()["TIKTOK_ACCESS_TOKEN"]
    data = video.read_bytes()
    size = len(data)
    # One chunk: TikTok allows a single chunk for files up to 64 MB, and a Reel is about 20 MB.
    init = _api(INBOX_INIT_URL, token, {"source_info": {"source": "FILE_UPLOAD", "video_size": size,
                                                        "chunk_size": size, "total_chunk_count": 1}},
                "TikTok upload start")
    progress(f"uploading {video.name} to TikTok ({size / 1_000_000:.1f} MB)")
    upload = urllib.request.Request(init["upload_url"], data=data, method="PUT",
                                    headers={"Content-Range": f"bytes 0-{size - 1}/{size}", "Content-Type": "video/mp4"})
    with urllib.request.urlopen(upload, timeout=300):
        pass
    publish_id = init["publish_id"]
    deadline = time.monotonic() + timeout_seconds
    while True:
        status = _api(STATUS_URL, token, {"publish_id": publish_id}, "TikTok status check").get("status")
        if status in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"):
            progress("sent to TikTok: open TikTok, tap the inbox notification, then Post")
            return publish_id
        if status == "FAILED":
            raise TikTokError("TikTok couldn't process the upload")
        if time.monotonic() > deadline:
            raise TikTokError(f"TikTok was still processing after {timeout_seconds:.0f}s (last status: {status})")
        time.sleep(poll_seconds)
