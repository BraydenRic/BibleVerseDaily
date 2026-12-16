"""Meta's Graph API: requests, Instagram and Facebook Reel publishing, and setup.

The publishing steps are the ones Soft Spots has used since 2026-12-04
(softspots/publish.py, softspots/facebook.py): a resumable upload straight
from this computer, so no public hosting is needed. Nothing here prints a
token: errors show Meta's message only, and URLs (which can carry a token)
are never printed.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

GRAPH_VERSION = "v27.0"
GRAPH = f"https://graph.facebook.com/{GRAPH_VERSION}"
IG_LOGIN_GRAPH_VERSION = "v26.0"
IG_LOGIN_GRAPH = f"https://graph.instagram.com/{IG_LOGIN_GRAPH_VERSION}"
IG_LOGIN_ATTEMPTS = 3
TIMEOUT_SECONDS = 30
UPLOAD_TIMEOUT_SECONDS = 300
# Processing a short Reel usually takes well under a minute; five minutes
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


class MetaError(RuntimeError):
    """Meta refused a request, or a value needed for it is missing."""


class UploadRejected(MetaError):
    """Instagram's upload server refused a file it may well accept on the next try."""


@dataclass(frozen=True)
class PostResult:
    container_id: str
    media_id: str | None = None
    permalink: str | None = None


def send(request: urllib.request.Request, label: str, timeout: float = TIMEOUT_SECONDS) -> dict:
    """Send a request and return its JSON, turning failures into MetaError."""
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        try:
            body = json.load(error)
            # The upload server answers with debug_info instead of error.
            debug = body.get("debug_info") or {}
            if debug.get("type") == "ProcessingFailedError":
                raise UploadRejected(f"{label} failed: {debug['type']}: {debug.get('message')}") from None
            detail = body.get("error", {})
            message = detail.get("error_user_msg") or detail.get("message", "unknown error")
            message = f"{message} (code {detail.get('code')})"
        except (ValueError, AttributeError):
            message = f"HTTP {error.code}"
        raise MetaError(f"{label} failed: {message}") from None
    except urllib.error.URLError as error:
        raise MetaError(f"couldn't reach Meta for {label}: {error.reason}") from None


def graph_get(path: str, **params: str) -> dict:
    url = f"{GRAPH}/{path.lstrip('/')}?{urllib.parse.urlencode(params)}"
    return send(urllib.request.Request(url), f"GET {path.split('?')[0]}")


def graph_post(path: str, **params: str) -> dict:
    # Parameters go in the body, not the URL, so the token stays out of logs.
    body = urllib.parse.urlencode(params).encode()
    request = urllib.request.Request(f"{GRAPH}/{path.lstrip('/')}", data=body, method="POST")
    return send(request, f"POST {path}")


def ig_login_get(path: str, token: str, **params: str) -> dict:
    query = f"?{urllib.parse.urlencode(params)}" if params else ""
    request = urllib.request.Request(
        f"{IG_LOGIN_GRAPH}/{path.lstrip('/')}{query}",
        headers={"Authorization": f"Bearer {token}"},
    )
    return send(request, f"IG GET {path.split('?')[0]}")


def ig_login_post(path: str, token: str, **params) -> dict:
    body = json.dumps(params).encode()
    request = urllib.request.Request(
        f"{IG_LOGIN_GRAPH}/{path.lstrip('/')}",
        data=body,
        method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    return send(request, f"IG POST {path}")


def _upload_file(url: str, token: str, video: Path, label: str) -> None:
    data = video.read_bytes()
    request = urllib.request.Request(
        url, data=data, method="POST",
        # The token goes in a header, as Meta's guides show, never the URL.
        headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data))},
    )
    response = send(request, label, timeout=UPLOAD_TIMEOUT_SECONDS)
    if not response.get("success"):
        raise MetaError(f"{label} wasn't accepted: {response.get('message', response)}")


def _poll(fetch, is_done, describe_failure, label: str, sleep=time.sleep, clock=time.monotonic) -> None:
    deadline = clock() + STATUS_TIMEOUT_SECONDS
    while True:
        info = fetch()
        if is_done(info):
            return
        failure = describe_failure(info)
        if failure:
            raise MetaError(f"{label}: {failure}")
        if clock() >= deadline:
            raise MetaError(f"{label}: still processing after {STATUS_TIMEOUT_SECONDS}s ({info})")
        sleep(STATUS_POLL_SECONDS)


# ---- Instagram ----------------------------------------------------------------

def post_instagram_reel(ig_user_id: str, token: str, video: Path, caption: str, *, cover_url: str | None = None,
                        publish: bool = True, progress=print, sleep=time.sleep) -> PostResult:
    """Create a Reel container, upload the file, wait for processing, publish.

    publish=False stops once Instagram has processed the video: a full check
    with nothing appearing on the account (unpublished containers expire by
    themselves after 24 hours).
    """
    progress("creating the Instagram Reel")
    # cover_url (a public JPEG) beats thumb_offset; without one the cover is the
    # first frame, which is black for videos that open on a black card.
    cover = {"cover_url": cover_url} if cover_url else {"thumb_offset": "0"}
    for attempt in range(1, UPLOAD_ATTEMPTS + 1):
        container_id = graph_post(f"{ig_user_id}/media", media_type="REELS", upload_type="resumable",
                                  caption=caption, share_to_feed="true", access_token=token, **cover)["id"]
        progress(f"uploading {video.name} ({video.stat().st_size / 1_000_000:.1f} MB)")
        try:
            _upload_file(f"https://rupload.facebook.com/ig-api-upload/{GRAPH_VERSION}/{container_id}",
                         token, video, "Instagram upload")
            break
        except UploadRejected as error:
            progress(f"{error} (try {attempt} of {UPLOAD_ATTEMPTS})")
            sleep(UPLOAD_RETRY_SECONDS)
            info = graph_get(container_id, fields="status_code", access_token=token)
            if info.get("status_code") == "FINISHED":
                break
            if attempt == UPLOAD_ATTEMPTS:
                raise
    progress("waiting for Instagram to process it")

    def failure(info: dict) -> str | None:
        if info.get("status_code") in {"ERROR", "EXPIRED"}:
            return f"Instagram couldn't process the Reel ({info['status_code']}): {info.get('status', 'no details')}"
        return None

    _poll(lambda: graph_get(container_id, fields="status_code,status", access_token=token),
          lambda info: info.get("status_code") == "FINISHED", failure, "Instagram processing", sleep=sleep)
    if not publish:
        progress("checked: Instagram accepted the video (not published)")
        return PostResult(container_id=container_id)
    media_id = graph_post(f"{ig_user_id}/media_publish", creation_id=container_id, access_token=token)["id"]
    permalink = graph_get(media_id, fields="permalink", access_token=token).get("permalink")
    return PostResult(container_id=container_id, media_id=media_id, permalink=permalink)


def post_instagram_login_reel(ig_user_id: str, token: str, video_url: str, caption: str, *,
                              cover_url: str | None = None, publish: bool = True,
                              progress=print, sleep=time.sleep) -> PostResult:
    """Publish a Reel via Instagram API with Instagram Login (graph.instagram.com).

    Used for accounts authenticated with IG_ACCESS_TOKEN_* (no Facebook Page).
    Instagram fetches the video from its public GitHub raw URL (push before posting).
    """
    progress("creating the Instagram Reel (Instagram Login)")
    cover = {"cover_url": cover_url} if cover_url else {"thumb_offset": 0}
    last_error: MetaError | None = None
    container_id = ""
    for attempt in range(1, IG_LOGIN_ATTEMPTS + 1):
        container_id = ig_login_post(
            f"{ig_user_id}/media", token, media_type="REELS", video_url=video_url,
            caption=caption, share_to_feed=True, **cover,
        )["id"]
        progress(f"waiting for Instagram to fetch & process {video_url.rsplit('/', 1)[-1]} (try {attempt}/{IG_LOGIN_ATTEMPTS})")

        def failure(info: dict) -> str | None:
            if info.get("status_code") in {"ERROR", "EXPIRED"}:
                return f"Instagram couldn't process the Reel ({info['status_code']}): {info.get('status', 'no details')}"
            return None

        try:
            _poll(lambda: ig_login_get(container_id, token, fields="status_code,status"),
                  lambda info: info.get("status_code") == "FINISHED",
                  failure, "Instagram processing", sleep=sleep)
            break
        except MetaError as error:
            last_error = error
            progress(f"{error} (try {attempt} of {IG_LOGIN_ATTEMPTS})")
            if attempt == IG_LOGIN_ATTEMPTS:
                raise
            sleep(UPLOAD_RETRY_SECONDS)
    else:
        raise last_error or MetaError("Instagram processing failed")
    if not publish:
        progress("checked: Instagram accepted the video (not published)")
        return PostResult(container_id=container_id)
    media_id = ig_login_post(f"{ig_user_id}/media_publish", token, creation_id=container_id)["id"]
    permalink = ig_login_get(media_id, token, fields="permalink").get("permalink")
    return PostResult(container_id=container_id, media_id=media_id, permalink=permalink)


# ---- Facebook Page ------------------------------------------------------------

def post_facebook_reel(page_id: str, token: str, video: Path, caption: str, *,
                       progress=print, sleep=time.sleep) -> str:
    """Publish the Reel on the Page; returns its link (or the video ID).

    Instagram's auto-share to Facebook only works for Reels posted in the app,
    not through the API (Soft Spots, 2026-12-04), so the Page gets its own upload.
    """
    video_id = graph_post(f"{page_id}/video_reels", upload_phase="start", access_token=token)["video_id"]
    progress(f"uploading {video.name} to Facebook")
    _upload_file(f"https://rupload.facebook.com/video-upload/{GRAPH_VERSION}/{video_id}",
                 token, video, "Facebook upload")
    finish = graph_post(f"{page_id}/video_reels", upload_phase="finish", video_id=video_id,
                        video_state="PUBLISHED", description=caption, access_token=token)
    if not finish.get("success"):
        raise MetaError(f"Facebook didn't accept the finish step: {finish}")
    progress("waiting for Facebook to publish it")

    def status() -> dict:
        # Right after the finish step Facebook can answer "Object ... does not
        # exist" (code 100) for a few seconds although the Reel is publishing:
        # on 2026-12-13 that failed the run for the.same.street 03, whose Reel
        # was live on the Page a second later. Treat it as still processing;
        # _poll's deadline still ends a real failure.
        try:
            return graph_get(video_id, fields="status", access_token=token).get("status", {})
        except MetaError as error:
            if "(code 100)" in str(error):
                return {}
            raise

    def failure(info: dict) -> str | None:
        return f"Facebook couldn't process the Reel: {info}" if info.get("video_status") == "error" else None

    _poll(status, lambda info: info.get("publishing_phase", {}).get("status") == "complete",
          failure, "Facebook publishing", sleep=sleep)
    try:
        link = graph_get(video_id, fields="permalink_url", access_token=token).get("permalink_url")
    except MetaError:
        link = f"/reel/{video_id}/"   # the Reel is published; its link has this form
    if link and link.startswith("/"):
        link = f"https://www.facebook.com{link}"
    return link or video_id


# ---- Setup --------------------------------------------------------------------

def find_page_for(instagram_username: str, user_token: str) -> dict:
    """The Page linked to the Instagram account, with its Page token.

    A Page token taken from a long-lived User token never expires (Meta's
    access token guide), so the token passed in should be long-lived.
    """
    fields = "id,name,access_token,instagram_business_account{id,username}"
    pages = graph_get("me/accounts", access_token=user_token, fields=fields).get("data", [])
    if not pages:
        # me/accounts can come back empty for Pages made in Meta's newer Page
        # setup (Soft Spots hit this); the token still lists the Pages it was
        # granted, so ask for each of those directly.
        grants = graph_get("debug_token", input_token=user_token,
                           access_token=user_token)["data"].get("granular_scopes", [])
        page_ids = sorted({target for grant in grants if grant.get("scope") == "pages_show_list"
                           for target in grant.get("target_ids", [])})
        pages = [graph_get(page_id, access_token=user_token, fields=fields) for page_id in page_ids]
    for page in pages:
        if page.get("instagram_business_account", {}).get("username", "").lower() == instagram_username.lower():
            return page
    seen = ", ".join(f"{page.get('name')} -> @{page.get('instagram_business_account', {}).get('username', 'none')}"
                     for page in pages) or "no Pages"
    raise MetaError(f"no Page linked to @{instagram_username} (the token sees: {seen})")


def token_expiry(token: str, inspector_token: str) -> str:
    info = graph_get("debug_token", input_token=token, access_token=inspector_token)["data"]
    return "never" if info.get("expires_at", 0) == 0 else f"unix time {info['expires_at']}"
