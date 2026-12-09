"""What an account has posted, and whether a post is due now.

Standard library only: the workflow asks "anything due?" before installing anything.
"""

from __future__ import annotations

import json
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo


def load_state(path: Path) -> dict:
    if not path.exists():
        return {"posted": []}
    return json.loads(path.read_text())


def posted_folders(state: dict) -> set[str]:
    return {entry["folder"] for entry in state.get("posted", [])}


def _write(state: dict, path: Path) -> None:
    # Write a temporary file and rename it, so a crash mid-write can't leave a
    # broken state.json that would make everything look unposted (a double post).
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n")
    temporary.replace(path)


def record_post(path: Path, folder_name: str, media_id: str, permalink: str | None,
                now: datetime | None = None) -> None:
    state = load_state(path)
    state.setdefault("posted", []).append({
        "folder": folder_name,
        "media_id": media_id,
        "permalink": permalink,
        "posted_at": (now or datetime.now(timezone.utc)).isoformat(timespec="seconds"),
    })
    _write(state, path)


def record_extra(path: Path, folder_name: str, key: str, value: str) -> None:
    """Add a detail (like the Facebook link) to the latest record of a folder's post."""
    state = load_state(path)
    for entry in reversed(state.get("posted", [])):
        if entry["folder"] == folder_name:
            entry[key] = value
            _write(state, path)
            return


def is_due(state: dict, schedule: dict, now: datetime | None = None) -> tuple[bool, str]:
    """Whether a Reel should go up now, and why (for the log).

    Same rules as Soft Spots (softspots/postqueue.py), which GitHub's
    unreliable schedule has tested since 2026-12-05: every post time in the
    account's time zone is a slot; each post fills the earliest open slot at
    or before it, so a late catch-up fills the slot it missed, not the next
    one. Only the last 24 hours of slots count (an outage can't trigger a
    flood) and none from before the day of the first post. Catch-ups never
    land within min_hours_between_posts of the last post.
    """
    zone = ZoneInfo(schedule["timezone"])
    now = (now or datetime.now(timezone.utc)).astimezone(zone)
    times = sorted(datetime.fromisoformat(entry["posted_at"]).astimezone(zone)
                   for entry in state.get("posted", []) if entry.get("posted_at"))
    first_day = times[0].date() if times else now.date()
    window_start = max(now - timedelta(hours=24), datetime.combine(first_day, time(0), tzinfo=zone))
    slots = sorted(datetime.combine(day, time.fromisoformat(value), tzinfo=zone)
                   for day in (now.date() - timedelta(days=1), now.date())
                   for value in schedule["post_times"])
    slots = [slot for slot in slots if window_start < slot <= now]

    unused = [moment for moment in times if moment > window_start]
    open_slots = 0
    for slot in slots:
        filler = next((moment for moment in unused if moment >= slot), None)
        if filler is None:
            open_slots += 1
        else:
            unused.remove(filler)
    if not open_slots:
        return False, f"no open slot ({len(slots)} in the last 24h, all filled)"
    if times and now - times[-1] < timedelta(hours=schedule["min_hours_between_posts"]):
        return False, f"last post was under {schedule['min_hours_between_posts']}h ago"
    return True, f"{open_slots} open slot(s) in the last 24h"


def next_slot(schedule: dict, now: datetime | None = None) -> datetime:
    """The first post time after now (today's if it's still ahead, else tomorrow's)."""
    zone = ZoneInfo(schedule["timezone"])
    now = (now or datetime.now(timezone.utc)).astimezone(zone)
    return min(datetime.combine(day, time.fromisoformat(value), tzinfo=zone)
               for day in (now.date(), now.date() + timedelta(days=1))
               for value in schedule["post_times"]
               if datetime.combine(day, time.fromisoformat(value), tzinfo=zone) > now)
