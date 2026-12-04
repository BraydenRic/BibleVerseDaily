"""Post a finished Reel to the Soft Spots Facebook Page.

Instagram's "automatically share reels to Facebook" only works for Reels
posted in the Instagram app, not through the API (three API-posted Reels
never reached the Page, 2026-12-04), so the Page gets its own upload.

The steps, from Meta's Reels Publishing guide:
1. start an upload session on the Page's video_reels edge,
2. send the video file to rupload.facebook.com,
3. finish with video_state=PUBLISHED and the caption,
4. wait until Facebook reports it published.

Needs a Page token with pages_manage_posts (plus pages_show_list and
pages_read_engagement). The file is the same one Instagram gets, with the
song built in, since this API can't attach music either.
"""

from __future__ import annotations

import time
import urllib.request
from pathlib import Path

from .meta import GRAPH, MetaError, graph_get, graph_post, read_env, require, send

UPLOAD_TIMEOUT_SECONDS = 300
STATUS_POLL_SECONDS = 5
STATUS_TIMEOUT_SECONDS = 300


class FacebookError(MetaError):
    """Facebook refused the Reel or couldn't finish publishing it."""


def _upload(video_id: str, token: str, video: Path) -> None:
    data = video.read_bytes()
    request = urllib.request.Request(
        f"https://rupload.facebook.com/video-upload/{GRAPH.rsplit('/', 1)[1]}/{video_id}",
        data=data, method="POST",
        # The token goes in a header, never the URL.
        headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data))},
    )
    response = send(request, "Facebook upload", timeout=UPLOAD_TIMEOUT_SECONDS)
    if not response.get("success"):
        raise FacebookError(f"Facebook didn't accept the upload: {response}")


def _wait_until_published(video_id: str, token: str, sleep=time.sleep, clock=time.monotonic) -> None:
    deadline = clock() + STATUS_TIMEOUT_SECONDS
    while True:
        status = graph_get(video_id, fields="status", access_token=token).get("status", {})
        if status.get("video_status") == "error":
            raise FacebookError(f"Facebook couldn't process the Reel: {status}")
        if status.get("publishing_phase", {}).get("status") == "complete":
            return
        if clock() >= deadline:
            raise FacebookError(f"Facebook was still publishing after {STATUS_TIMEOUT_SECONDS}s: {status}")
        sleep(STATUS_POLL_SECONDS)


def post_reel_to_page(video: Path, caption: str, *, progress=print) -> str:
    """Publish the Reel on the Page. Returns the Facebook link (or the video ID)."""
    env = read_env()
    page_id, token = require(env, "FB_PAGE_ID", "FB_PAGE_TOKEN")
    start = graph_post(f"{page_id}/video_reels", upload_phase="start", access_token=token)
    video_id = start["video_id"]
    progress(f"uploading {video.name} to Facebook ({video.stat().st_size / 1_000_000:.1f} MB)")
    _upload(video_id, token, video)
    finish = graph_post(f"{page_id}/video_reels", upload_phase="finish", video_id=video_id,
                        video_state="PUBLISHED", description=caption, access_token=token)
    if not finish.get("success"):
        raise FacebookError(f"Facebook didn't accept the finish step: {finish}")
    progress("waiting for Facebook to publish it")
    _wait_until_published(video_id, token)
    link = graph_get(video_id, fields="permalink_url", access_token=token).get("permalink_url")
    if link and link.startswith("/"):
        link = f"https://www.facebook.com{link}"
    return link or video_id
