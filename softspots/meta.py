"""Talk to Meta's Graph API for softspots3: tokens, account IDs, and song search.

Secrets live in .env (ignored by git). Nothing here prints a token or the app
secret: errors show Meta's message only, and the URL (which carries the token)
is never printed.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

GRAPH = "https://graph.facebook.com/v27.0"
ENV_PATH = Path(__file__).resolve().parent / ".env"
TIMEOUT_SECONDS = 30


class MetaError(RuntimeError):
    """Meta refused a request, or setup is missing a value."""


class UploadRejected(MetaError):
    """Instagram's upload server refused a file it may well accept on the next try."""


# On GitHub there's no .env: the posting values come from repository secrets,
# passed in as SOFTSPOTS_<KEY>. The prefix keeps them apart from the scripture
# accounts' secrets in the same repo.
SECRET_PREFIX = "SOFTSPOTS_"
POSTING_KEYS = ("IG_USER_ID", "FB_PAGE_TOKEN", "FB_PAGE_ID",
                "TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN")


def read_env(path: Path = ENV_PATH) -> dict[str, str]:
    values: dict[str, str] = {}
    if path.exists():
        for line in path.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            # Tolerate pasted quotes and stray spaces, the most common paste slips.
            values[key.strip()] = value.strip().strip("'\"")
    for key in POSTING_KEYS:
        if os.environ.get(SECRET_PREFIX + key):
            values[key] = os.environ[SECRET_PREFIX + key]
    if not values:
        raise MetaError(f"no settings: create {path}, or set {', '.join(SECRET_PREFIX + key for key in POSTING_KEYS)}")
    return values


def write_env(updates: dict[str, str], path: Path = ENV_PATH) -> None:
    """Set keys in .env, keeping every other line as it was."""
    lines = path.read_text().splitlines() if path.exists() else []
    remaining = dict(updates)
    for index, line in enumerate(lines):
        key = line.split("=", 1)[0].strip() if "=" in line and not line.lstrip().startswith("#") else None
        if key in remaining:
            lines[index] = f"{key}={remaining.pop(key)}"
    lines.extend(f"{key}={value}" for key, value in remaining.items())
    path.write_text("\n".join(lines) + "\n")
    path.chmod(0o600)


def require(env: dict[str, str], *keys: str) -> list[str]:
    missing = [key for key in keys if not env.get(key)]
    if missing:
        raise MetaError(f"{', '.join(missing)} missing from .env")
    return [env[key] for key in keys]


def send(request: urllib.request.Request, label: str, timeout: float = TIMEOUT_SECONDS) -> dict:
    """Send a request and return its JSON, turning failures into MetaError.

    label names the call in errors. The URL is never shown, since it can hold
    the token.
    """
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
    # Parameters go in the body, not the URL, so the token stays out of any
    # proxy or server logs that record URLs.
    body = urllib.parse.urlencode(params).encode()
    request = urllib.request.Request(f"{GRAPH}/{path.lstrip('/')}", data=body, method="POST")
    return send(request, f"POST {path}")


def connect(instagram_username: str) -> dict[str, str]:
    """Turn the short Explorer token into a Page token that doesn't expire.

    Meta: a Page token taken from a long-lived User token has no expiry date.
    Saves FB_PAGE_ID, FB_PAGE_TOKEN and IG_USER_ID to .env.
    """
    env = read_env()
    app_id, app_secret, user_token = require(env, "FB_APP_ID", "FB_APP_SECRET", "FB_USER_TOKEN")

    long_user = graph_get("oauth/access_token", grant_type="fb_exchange_token", client_id=app_id,
                          client_secret=app_secret, fb_exchange_token=user_token)["access_token"]

    page_fields = "id,name,access_token,instagram_business_account{id,username}"
    pages = graph_get("me/accounts", access_token=long_user, fields=page_fields).get("data", [])
    if not pages:
        # me/accounts can come back empty for Pages made in Meta's newer Page
        # setup, even with every permission granted. The token still lists the
        # Pages it was granted, so ask for each of those directly.
        grants = graph_get("debug_token", input_token=long_user,
                           access_token=f"{app_id}|{app_secret}")["data"].get("granular_scopes", [])
        page_ids = {target for grant in grants if grant.get("scope") == "pages_show_list"
                    for target in grant.get("target_ids", [])}
        pages = [graph_get(page_id, access_token=long_user, fields=page_fields) for page_id in sorted(page_ids)]
    match = next((page for page in pages
                  if page.get("instagram_business_account", {}).get("username", "").lower()
                  == instagram_username.lower()), None)
    if match is None:
        seen = ", ".join(f"{page.get('name')} -> @{page.get('instagram_business_account', {}).get('username', 'none')}"
                         for page in pages) or "no Pages"
        raise MetaError(f"no Page linked to @{instagram_username} (the token sees: {seen})")

    page_token = match["access_token"]
    # Check the expiry with Meta rather than trusting the docs blindly.
    info = graph_get("debug_token", input_token=page_token, access_token=f"{app_id}|{app_secret}")["data"]
    expires = "never" if info.get("expires_at", 0) == 0 else f"unix time {info['expires_at']}"

    write_env({"FB_USER_TOKEN": long_user, "FB_PAGE_ID": match["id"], "FB_PAGE_TOKEN": page_token,
               "IG_USER_ID": match["instagram_business_account"]["id"]})
    return {"page": match["name"], "instagram": f"@{match['instagram_business_account']['username']}",
            "ig_user_id": match["instagram_business_account"]["id"], "page_token_expires": expires,
            "scopes": ", ".join(info.get("scopes", []))}


def search_audio(query: str, audio_type: str) -> list[dict]:
    env = read_env()
    ig_user_id, page_token, user_token = require(env, "IG_USER_ID", "FB_PAGE_TOKEN", "FB_USER_TOKEN")
    # Meta's Audio API page says "User access token"; publishing uses the Page
    # token. Try the Page token first and fall back, so we learn which works.
    last_error: MetaError | None = None
    for token in (page_token, user_token):
        try:
            return graph_get("ig_audio", audio_type=audio_type, user_id=ig_user_id,
                             search_query=query, access_token=token).get("audio", [])
        except MetaError as error:
            last_error = error
    raise last_error
