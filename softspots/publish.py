"""Post a finished Reel to softspots3.

The steps, from Meta's Content Publishing guide:
1. create a Reel container,
2. upload the .mp4 straight from this computer (resumable upload, so no
   public hosting is needed),
3. wait for Instagram to finish processing it,
4. publish.

The song is inside the uploaded file: Instagram ignored songs attached
through its Audio API (it showed "Original audio", silent, on both tries).

Passing publish=False stops after step 3: Instagram has checked the video,
but nothing appears on the account. Unpublished containers expire by
themselves after 24 hours.
"""

from __future__ import annotations

import json
import time
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from .meta import GRAPH, MetaError, UploadRejected, graph_get, graph_post, read_env, require, send

ACCOUNT_PATH = Path(__file__).resolve().parent / "account.json"

# Processing a 20 second Reel usually takes well under a minute; five minutes
# leaves room for a slow day without hanging forever.
STATUS_POLL_SECONDS = 5
STATUS_TIMEOUT_SECONDS = 300
# Instagram's upload server sometimes answers "ProcessingFailedError: Request
# processing failed" at random (2026-12-14: 10 of 15 test uploads, the same file
# passing once and failing the next time). Nothing is published at that point, so a
# fresh container and another upload is safe. The wait also lets a rejected
# container finish after all, which 2 of those 10 did.
UPLOAD_ATTEMPTS = 10
UPLOAD_RETRY_SECONDS = 20
UPLOAD_TIMEOUT_SECONDS = 300


@dataclass(frozen=True)
class PostResult:
    container_id: str
    media_id: str | None = None
    permalink: str | None = None


def load_account(path: Path = ACCOUNT_PATH) -> dict:
    if not path.exists():
        raise MetaError(f"{path} is missing; it holds the account's username and song")
    account = json.loads(path.read_text())
    if not account.get("audio", {}).get("audio_id"):
        raise MetaError(f"{path} has no audio.audio_id; the song can't be attached")
    return account


def _create_container(ig_user_id: str, token: str, caption: str) -> str:
    # No audio_configuration: Meta's Audio API accepted the song but silently
    # dropped it on both tries (Page token and user token, 2026-12-04), so the
    # song now comes inside the video file instead.
    response = graph_post(
        f"{ig_user_id}/media",
        media_type="REELS",
        upload_type="resumable",
        caption=caption,
        # The first frame is the question screen, the best hook for the grid.
        thumb_offset="0",
        share_to_feed="true",
        access_token=token,
    )
    return response["id"]


def _upload(container_id: str, token: str, video: Path) -> None:
    data = video.read_bytes()
    request = urllib.request.Request(
        f"https://rupload.facebook.com/ig-api-upload/{GRAPH.rsplit('/', 1)[1]}/{container_id}",
        data=data, method="POST",
        # The token goes in a header here, as Meta's guide shows, never the URL.
        headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data))},
    )
    response = send(request, "upload", timeout=UPLOAD_TIMEOUT_SECONDS)
    if not response.get("success"):
        raise MetaError(f"upload wasn't accepted: {response.get('message', response)}")


def _wait_until_processed(container_id: str, token: str, sleep=time.sleep, clock=time.monotonic) -> None:
    deadline = clock() + STATUS_TIMEOUT_SECONDS
    while True:
        info = graph_get(container_id, fields="status_code,status", access_token=token)
        code = info.get("status_code")
        if code == "FINISHED":
            return
        if code in {"ERROR", "EXPIRED"}:
            # "status" carries Instagram's reason, for example a bad audio_id.
            raise MetaError(f"Instagram couldn't process the Reel ({code}): {info.get('status', 'no details')}")
        if clock() >= deadline:
            raise MetaError(f"Instagram was still processing after {STATUS_TIMEOUT_SECONDS}s (last status: {code})")
        sleep(STATUS_POLL_SECONDS)


def post_reel(video: Path, caption: str, *, publish: bool = True, progress=print,
              sleep=time.sleep) -> PostResult:
    env = read_env()
    ig_user_id, token = require(env, "IG_USER_ID", "FB_PAGE_TOKEN")

    progress("creating the Reel")
    for attempt in range(1, UPLOAD_ATTEMPTS + 1):
        container_id = _create_container(ig_user_id, token, caption)
        progress(f"uploading {video.name} ({video.stat().st_size / 1_000_000:.1f} MB)")
        try:
            _upload(container_id, token, video)
            break
        except UploadRejected as error:
            progress(f"{error} (try {attempt} of {UPLOAD_ATTEMPTS})")
            sleep(UPLOAD_RETRY_SECONDS)
            if graph_get(container_id, fields="status_code", access_token=token).get("status_code") == "FINISHED":
                break
            if attempt == UPLOAD_ATTEMPTS:
                raise
    progress("waiting for Instagram to process it")
    _wait_until_processed(container_id, token)

    if not publish:
        progress("checked: Instagram accepted the video (not published)")
        return PostResult(container_id=container_id)

    media_id = graph_post(f"{ig_user_id}/media_publish", creation_id=container_id, access_token=token)["id"]
    permalink = graph_get(media_id, fields="permalink", access_token=token).get("permalink")
    return PostResult(container_id=container_id, media_id=media_id, permalink=permalink)


def song_preview(path: Path) -> Path:
    """Download the account's song (Instagram's preview of it) for local previews.

    The preview link Meta gives out expires after about a day and a half, so a
    fresh one is asked for each time the cached file is missing.
    """
    if path.exists():
        return path
    env = read_env()
    ig_user_id, token = require(env, "IG_USER_ID", "FB_PAGE_TOKEN")
    audio_id = load_account()["audio"]["audio_id"]
    info = graph_get(audio_id, user_id=ig_user_id, access_token=token)
    url = info.get("download_url")
    if not url:
        raise MetaError("Instagram didn't offer a preview of the song")
    path.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(url, path)
    return path
