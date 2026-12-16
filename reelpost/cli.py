"""Command line.

    python -m reelpost wait [--up-to MIN]             sleep until the next post time if it's within MIN minutes (the workflow's first step)
    python -m reelpost due                            which accounts have a Reel due now
    python -m reelpost <account> queue                list the Reels and which are posted
    python -m reelpost <account> next [--daily]       post the next unposted Reel (--daily: only if a slot is due)
    python -m reelpost <account> post <folder>        post one Reel folder
    python -m reelpost <account> facebook <folder>    post one Reel to the Facebook Page only (after a Facebook failure)
    python -m reelpost <account> connect              turn FB_USER_TOKEN in <account>/.env into the posting values
    python -m reelpost <account> push-secrets         copy the posting values from <account>/.env to GitHub secrets
    python -m reelpost <account> tiktok-serve         serve reels/ to TikTok Studio uploads (port 8765)
    python -m reelpost <account> tiktok <reel> <YYYY-MM-DDTHH|now>   print the Browser MCP batch for one Reel

--check on next/post: Instagram uploads and processes the Reel, nothing is published.
Everything here is standard library, so the workflow installs nothing.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from .account import (REPO_ROOT, SECRET_KEYS, Account, AccountError, default_video_name, discover_accounts,
                      load_account, load_reel,
                      read_secrets, reel_folders, write_secrets)
from .meta import (MetaError, find_page_for, post_facebook_reel, post_instagram_login_reel,
                   post_instagram_reel, token_expiry)
from . import tiktok_studio
from .schedule import is_due, load_state, next_slot, posted_folders, record_extra, record_post


def _next_reel(account: Account, now: datetime | None = None, ignore_hold: bool = False):
    """The first unposted folder that has its video, plus the folders skipped on the way.

    A Reel held by its post.json "not_before" stops the queue (None): later
    Reels never jump ahead of it, unless ignore_hold is True (used by --check).
    """
    done = posted_folders(load_state(account.state_path))
    skipped = []
    for folder in reel_folders(account):
        if folder.name in done:
            continue
        reel = load_reel(account, folder)
        if reel is None:
            skipped.append(folder.name)
            continue
        if not ignore_hold and reel.not_before and (now or datetime.now(reel.not_before.tzinfo)) < reel.not_before:
            skipped.append(f"{folder.name} (held until {reel.not_before:%b %d %H:%M})")
            return None, skipped
        return reel, skipped
    return None, skipped


def _require(values: dict[str, str], account: Account, *keys: str) -> list[str]:
    missing = [key for key in keys if not values.get(key)]
    if missing:
        names = ", ".join(account.secret_key_name(key) for key in missing)
        raise AccountError(f"missing {', '.join(missing)}: set them in {account.env_path} or as secrets {names}")
    return [values[key] for key in keys]


def _due(args: argparse.Namespace) -> int:
    names = [n for n in args.account.replace(",", " ").split() if n] if args.account else discover_accounts()
    due_accounts = []
    for name in names:
        account = load_account(name)
        if not account.enabled and not args.account:
            print(f"{name}: off (\"enabled\" is not true)")
            continue
        due, reason = (True, "asked for by name") if args.force else \
            is_due(load_state(account.state_path), account.schedule)
        reel, _ = _next_reel(account, ignore_hold=getattr(args, "ignore_hold", False))
        if due and reel is None:
            held = [entry for entry in _ if "held until" in entry]
            if held:
                print(f"{name}: waiting: {held[0]}")
                continue
            # Say it every run: an empty queue is the one thing that needs a person.
            print(f"{name}: a slot is open but nothing is ready to post; add Reels to {account.reels_folder.name}/")
            continue
        print(f"{name}: {'due' if due else 'not due'} ({reason})")
        if due:
            due_accounts.append(name)
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a") as handle:
            handle.write(f"accounts={' '.join(due_accounts)}\n")
    return 0


def _wait(args: argparse.Namespace, now: datetime | None = None, sleep=time.sleep) -> int:
    """Sleep until the next slot of any account that's on, if it's within args.up_to minutes.

    GitHub starts this repo's scheduled runs only 2-3 times a day (and drops
    the rest), so a run every 30 minutes can't be counted on. Instead, any run
    that lands in the hours before a slot stays up and posts it on time.
    Nothing to wait for (a slot is already open, or the next one is too far
    off) means no sleep: the normal "due" check runs straight away.
    """
    now = now or datetime.now(timezone.utc)
    upcoming = []
    for name in discover_accounts():
        account = load_account(name)
        if not account.enabled:
            continue
        if is_due(load_state(account.state_path), account.schedule, now=now)[0]:
            if _next_reel(account, now)[0] is not None:
                print(f"{name}: a slot is open now, no wait")
                return 0
            print(f"{name}: slot open now, but nothing ready; skipping wait check")
            continue
        slot = next_slot(account.schedule, now)
        if _next_reel(account, slot)[0] is None:
            print(f"{name}: nothing ready for {slot:%b %d %H:%M}, not waiting for it")
            continue
        upcoming.append((slot, name))
    if not upcoming:
        print("no account is on")
        return 0
    slot, name = min(upcoming)
    seconds = (slot - now).total_seconds() + 30
    if seconds > args.up_to * 60:
        print(f"next slot {name} {slot:%b %d %H:%M %Z} is over {args.up_to} min away; not waiting")
        return 0
    print(f"waiting {seconds / 60:.0f} min for {name}'s slot at {slot:%b %d %H:%M %Z}")
    sys.stdout.flush()
    sleep(seconds)
    return 0


def _queue(account: Account, args: argparse.Namespace) -> int:
    state = load_state(account.state_path)
    links = {entry["folder"]: entry.get("permalink") or entry.get("media_id") for entry in state.get("posted", [])}
    print(f"@{account.instagram_username}: {'on' if account.enabled else 'off'}, posts at "
          f"{', '.join(account.schedule['post_times'])} ({account.schedule['timezone']})")
    ready = 0
    for folder in reel_folders(account):
        reel = None if folder.name in links else load_reel(account, folder)
        if folder.name in links:
            print(f"  posted  {folder.name}  {links[folder.name]}")
        elif reel is None:
            print(f"  making  {folder.name}  (no {default_video_name(account, folder)} yet)")
        else:
            ready += 1
            hold = f", not before {reel.not_before:%b %d %H:%M}" if reel.not_before else ""
            print(f"  ready   {folder.name}  ({reel.video.name}{hold})")
    print(f"{ready} ready to post")
    return 0


def _post(account: Account, folder: Path, args: argparse.Namespace) -> int:
    if folder.name in posted_folders(load_state(account.state_path)) and not args.again:
        print(f"error: {folder.name} was already posted (see {account.state_path.name}); use --again to repeat it",
              file=sys.stderr)
        return 1
    reel = load_reel(account, folder)
    if reel is None:
        print(f"error: {folder} has no {default_video_name(account, folder)}", file=sys.stderr)
        return 1
    secrets = read_secrets(account)
    print(f"@{account.instagram_username}: {reel.name} ({reel.video.name})")
    print("caption:\n  " + reel.caption.replace("\n", "\n  "))
    print(f"cover: {reel.cover_url or 'first frame (no cover.jpg)'}")
    if account.auth == "instagram_login":
        ig_user_id, token = _require(secrets, account, "IG_USER_ID", "IG_ACCESS_TOKEN")
        result = post_instagram_login_reel(ig_user_id, token, reel.video_url, reel.caption,
                                           cover_url=reel.cover_url, publish=not args.check)
    else:
        ig_user_id, token = _require(secrets, account, "IG_USER_ID", "FB_PAGE_TOKEN")
        result = post_instagram_reel(ig_user_id, token, reel.video, reel.caption, cover_url=reel.cover_url,
                                     publish=not args.check)
    if args.check:
        return 0
    # Instagram is recorded before Facebook is tried, so a Facebook problem can
    # never cause a second Instagram post; it still fails the run so GitHub emails.
    record_post(account.state_path, reel.name, result.media_id, result.permalink)
    print(f"instagram: {result.permalink or result.media_id}")
    if not account.facebook:
        return 0
    return _post_to_facebook(account, reel, secrets)


def _post_to_facebook(account: Account, reel, secrets: dict[str, str]) -> int:
    try:
        page_id, token = _require(secrets, account, "FB_PAGE_ID", "FB_PAGE_TOKEN")
        link = post_facebook_reel(page_id, token, reel.video, reel.caption)
    except (MetaError, AccountError) as error:
        print(f"error: Instagram is posted, but Facebook failed: {error}", file=sys.stderr)
        return 1
    record_extra(account.state_path, reel.name, "facebook", link)
    print(f"facebook: {link}")
    return 0


def _next(account: Account, args: argparse.Namespace) -> int:
    if args.daily:
        if not account.enabled:
            print(f"{account.name} is off (\"enabled\" is not true in account.json)")
            return 0
        due, reason = is_due(load_state(account.state_path), account.schedule)
        if not due:
            print(f"not due: {reason}")
            return 0
    reel, skipped = _next_reel(account, ignore_hold=bool(args.check))
    for name in skipped:
        if "held until" in name:
            print(f"waiting: {name}")
        else:
            print(f"skipping {name}: no {default_video_name(account, account.reels_folder / name)} yet")
    if reel is None:
        # Not a failure: the queue ran dry. Say so plainly.
        print(f"nothing ready to post: add Reels to {account.reels_folder}")
        return 0
    return _post(account, reel.folder, args)


def _facebook(account: Account, folder: Path, args: argparse.Namespace) -> int:
    reel = load_reel(account, folder)
    if reel is None:
        print(f"error: {folder} has no {default_video_name(account, folder)}", file=sys.stderr)
        return 1
    return _post_to_facebook(account, reel, read_secrets(account))


def _connect(account: Account, args: argparse.Namespace) -> int:
    """FB_USER_TOKEN (long-lived, from Meta's Access Token Debugger) -> the Page's posting values."""
    # FB_USER_TOKEN is only ever local: GitHub never needs it.
    (user_token,) = _require(read_secrets(account, environ={}), account, "FB_USER_TOKEN")
    page = find_page_for(account.instagram_username, user_token)
    page_token = page["access_token"]
    write_secrets(account, {"FB_PAGE_ID": page["id"], "FB_PAGE_TOKEN": page_token,
                            "IG_USER_ID": page["instagram_business_account"]["id"]})
    print(f"Page: {page['name']} ({page['id']})")
    print(f"Instagram: @{page['instagram_business_account']['username']} ({page['instagram_business_account']['id']})")
    print(f"Page token expires: {token_expiry(page_token, user_token)}")
    print(f"saved to {account.env_path} (git-ignored); next: python -m reelpost {account.name} push-secrets")
    return 0


def _push_secrets(account: Account, args: argparse.Namespace) -> int:
    values = read_secrets(account, environ={})
    if account.auth == "instagram_login":
        keys = ("IG_USER_ID", "IG_ACCESS_TOKEN")
    else:
        keys = SECRET_KEYS if account.facebook else ("IG_USER_ID", "FB_PAGE_TOKEN")
    _require(values, account, *keys)
    for key in keys:
        secret_name = account.secret_key_name(key)
        # The value goes through stdin, never the command line or the log.
        subprocess.run(["gh", "secret", "set", secret_name], input=values[key].encode(),
                       check=True, cwd=REPO_ROOT, stdout=subprocess.DEVNULL)
        print(f"set {secret_name}")
    return 0


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["wait"]:
        parser = argparse.ArgumentParser(prog="python -m reelpost wait")
        parser.add_argument("--up-to", type=int, default=330, help="longest wait in minutes")
        return _run(lambda: _wait(parser.parse_args(argv[1:])))
    if argv[:1] == ["due"]:
        parser = argparse.ArgumentParser(prog="python -m reelpost due")
        parser.add_argument("--account", help="only this account or comma/space-separated accounts (also when off)")
        parser.add_argument("--force", action="store_true", help="treat it as due now")
        parser.add_argument("--ignore-hold", action="store_true", help="include Reels held by post.json not_before")
        return _run(lambda: _due(parser.parse_args(argv[1:])))

    parser = argparse.ArgumentParser(prog="python -m reelpost", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("account", help=f"account folder ({', '.join(discover_accounts()) or 'none yet'})")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("queue")
    for name in ("next", "post"):
        command = commands.add_parser(name)
        if name == "post":
            command.add_argument("folder")
        else:
            command.add_argument("--daily", action="store_true", help="only post if a slot is due")
        command.add_argument("--check", action="store_true", help="upload and process, but don't publish")
        command.add_argument("--again", action="store_true", help="post even if this folder already went up")
    commands.add_parser("facebook").add_argument("folder")
    commands.add_parser("connect")
    commands.add_parser("push-secrets")
    commands.add_parser("tiktok-serve")
    tiktok_parser = commands.add_parser("tiktok")
    tiktok_parser.add_argument("reel", help="Reel folder name, e.g. 02")
    tiktok_parser.add_argument("when", help="YYYY-MM-DDTHH in the account's time zone, or 'now'")
    args = parser.parse_args(argv)

    def run() -> int:
        account = load_account(args.account)
        if args.command == "queue":
            return _queue(account, args)
        if args.command == "next":
            return _next(account, args)
        if args.command == "post":
            return _post(account, Path(args.folder), args)
        if args.command == "facebook":
            return _facebook(account, Path(args.folder), args)
        if args.command == "connect":
            return _connect(account, args)
        if args.command == "tiktok-serve":
            tiktok_studio.serve(account)
            return 0
        if args.command == "tiktok":
            when = None if args.when == "now" else datetime.strptime(args.when, "%Y-%m-%dT%H")
            print(tiktok_studio.commands(account, args.reel, when))
            return 0
        return _push_secrets(account, args)

    return _run(run)


def _run(action) -> int:
    try:
        return action()
    except (AccountError, MetaError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
