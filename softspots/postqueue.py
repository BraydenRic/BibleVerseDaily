"""Which Reels have been posted, and which one is next.

Each folder in scenes/ is one Reel, posted in name order (01-..., 02-...).
state.json records what went up, so nothing posts twice even if a run is
repeated.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

# The softspots/ folder: its scenes, state and output all live inside it.
ROOT = Path(__file__).resolve().parent
SCENES_ROOT = ROOT / "scenes"
STATE_PATH = ROOT / "state.json"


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
