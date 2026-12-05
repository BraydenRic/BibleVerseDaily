"""Which Reels have been posted, and which one is next.

Each folder in scenes/ is one Reel, posted in name order (01-..., 02-...).
state.json records what went up, so nothing posts twice even if a run is
repeated.
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

# The softspots/ folder: its scenes, state and output all live inside it.
ROOT = Path(__file__).resolve().parent
SCENES_ROOT = ROOT / "scenes"
STATE_PATH = ROOT / "state.json"
ACCOUNT_PATH = ROOT / "account.json"


def _natural_key(path: Path) -> list:
    return [int(part) if part.isdigit() else part.lower() for part in re.split(r"(\d+)", path.name)]


def reel_folders(scenes_root: Path = SCENES_ROOT) -> list[Path]:
    if not scenes_root.is_dir():
        return []
    return sorted((path for path in scenes_root.iterdir()
                   if path.is_dir() and not path.name.startswith(".")), key=_natural_key)


def load_state(path: Path = STATE_PATH) -> dict:
    if not path.exists():
        return {"posted": []}
    return json.loads(path.read_text())


def posted_folders(state: dict) -> set[str]:
    return {entry["folder"] for entry in state.get("posted", [])}


def posted_today(state: dict, now: datetime | None = None) -> bool:
    """Whether a Reel already went up today (UTC), so repeat runs don't post twice."""
    today = (now or datetime.now(timezone.utc)).date()
    return any(datetime.fromisoformat(entry["posted_at"]).astimezone(timezone.utc).date() == today
               for entry in state.get("posted", []) if entry.get("posted_at"))


def next_unposted(scenes_root: Path = SCENES_ROOT, state: dict | None = None) -> Path | None:
    done = posted_folders(state if state is not None else load_state())
    return next((folder for folder in reel_folders(scenes_root) if folder.name not in done), None)


def record_post(folder: Path, media_id: str, permalink: str | None, path: Path = STATE_PATH) -> None:
    state = load_state(path)
    state.setdefault("posted", []).append({
        "folder": folder.name,
        "media_id": media_id,
        "permalink": permalink,
        "posted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    })
    # Write a temporary file and rename it, so a crash mid-write can't leave a
    # broken state.json that would make everything look unposted.
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, indent=2) + "\n")
    temporary.replace(path)


def record_extra(folder: Path, key: str, value: str, path: Path = STATE_PATH) -> None:
    """Add a detail (like the Facebook link) to the latest record of a folder's post."""
    state = load_state(path)
    for entry in reversed(state.get("posted", [])):
        if entry["folder"] == folder.name:
            entry[key] = value
            break
    else:
        return
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(state, indent=2) + "\n")
    temporary.replace(path)


def load_schedule(path: Path = ACCOUNT_PATH) -> dict:
    schedule = json.loads(path.read_text()).get("schedule", {})
    return {"timezone": schedule.get("timezone", "America/Los_Angeles"),
            "post_times": schedule.get("post_times", ["12:00"]),
            "min_hours_between_posts": schedule.get("min_hours_between_posts", 3)}


def is_due(state: dict, schedule: dict, now: datetime | None = None) -> tuple[bool, str]:
    """Whether a Reel should go up now, and why (for the log).

    Each post time that has passed today (in the account's time zone) is a
    slot; a Reel is due when fewer Reels went up today than slots have passed.
    Missed slots are caught up, but never within min_hours_between_posts of
    the last post, so two Reels can't land back to back.
    """
    zone = ZoneInfo(schedule["timezone"])
    now = (now or datetime.now(timezone.utc)).astimezone(zone)
    slots = [time.fromisoformat(value) for value in schedule["post_times"]]
    passed = sum(1 for slot in slots if now.time() >= slot)
    times = [datetime.fromisoformat(entry["posted_at"]).astimezone(zone)
             for entry in state.get("posted", []) if entry.get("posted_at")]
    today = sum(1 for moment in times if moment.date() == now.date())
    if today >= passed:
        return False, f"{today} posted today, {passed} slot(s) passed"
    if times and now - max(times) < timedelta(hours=schedule["min_hours_between_posts"]):
        return False, f"last post was under {schedule['min_hours_between_posts']}h ago"
    return True, f"{today} posted today, {passed} slot(s) passed"


if __name__ == "__main__":
    # Used by the workflow before it installs anything: standard library only.
    due, reason = is_due(load_state(), load_schedule())
    print(f"due: {due} ({reason})")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a") as handle:
            handle.write(f"due={'true' if due else 'false'}\n")
    sys.exit(0)
