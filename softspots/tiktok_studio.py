"""Browser MCP commands that schedule one Reel in TikTok Studio.

TikTok's API can't schedule public posts for this (unreviewed) app, so
Claude schedules them by driving TikTok Studio in the user's Chrome. This
prints the exact command batch that worked for Reels 04-37 (Dec 2026):

    python -m softspots.tiktok_studio 31-where-are-you-bathing-the-hardest 2026-12-19T12

Paste the output into one Browser MCP call. It needs `python -m softspots.serve`
running and the copy made by `python -m softspots tiktok-files`.

The guard step throws (and Browser MCP stops before "Schedule") unless:
- the music copyright check is ON and both checks say "No issues found"
  (the music switch is sometimes off on a fresh upload; the batch turns it on),
- the date and time fields show the intended slot,
- the caption is the account caption.
If it stops on "You've reached your check limit for today", TikTok's
content check is out for the day (about 17 uploads): wait until tomorrow
rather than scheduling unchecked. NEVER click "Post now".
"""

from __future__ import annotations

import sys
from datetime import datetime

CAPTION = "comment your number 👇 #aesthetic #vibes #cozy "
UPLOAD_URL = "https://www.tiktok.com/tiktokstudio/upload"


def _ordinal(day: int) -> str:
    if 11 <= day % 100 <= 13:
        return f"{day}th"
    return f"{day}{ {1: 'st', 2: 'nd', 3: 'rd'}.get(day % 10, 'th') }"


def day_label(when: datetime) -> str:
    """The date picker's button name, e.g. 'Monday, December 21st, 2026'."""
    return f"{when:%A}, {when:%B} {_ordinal(when.day)}, {when.year}"


def listed_time(when: datetime) -> str:
    """How the content list shows the slot, e.g. 'Dec 21, 7:00 PM'."""
    hour = when.hour % 12 or 12
    return f"{when:%b} {when.day}, {hour}:{when.minute:02d} {'PM' if when.hour >= 12 else 'AM'}"


def commands(reel: str, when: datetime) -> str:
    field_date = f"{when:%b} {when.day}, {when.year}"
    hour = f"{when.hour:02d}"
    music = ("const el=[...document.querySelectorAll('*')].find(e=>e.textContent.trim()==='Music copyright check');"
             " const s=el.parentElement.querySelector('input[role=switch]');")
    return f"""goto {UPLOAD_URL}
wait 6000
eval "async () => {{ const name = '{reel}.mp4'; const b = await (await fetch('http://localhost:8765/' + name)).blob(); const f = new File([b], name, {{type: 'video/mp4'}}); const dt = new DataTransfer(); dt.items.add(f); const i = document.querySelector('input[type=file]'); i.files = dt.files; i.dispatchEvent(new Event('change', {{bubbles: true}})); return 'attached ' + b.size; }}"
wait 25000
find "Uploaded"
click div[contenteditable='true']
press Control+a
press Backspace
type "{CAPTION}"
wait 1500
press Escape
click getByRole('radio', {{ name: 'Schedule' }})
wait 1500
click getByRole('combobox', {{ name: 'Select date' }})
wait 1200
click getByRole('button', {{ name: '{day_label(when)}' }})
wait 800
click getByRole('combobox', {{ name: 'Select time' }})
wait 1200
scroll getByRole('option', {{ name: 'Hours {hour}' }})
click getByRole('option', {{ name: 'Hours {hour}' }})
wait 800
scroll getByRole('option', {{ name: 'Minutes {when.minute:02d}' }})
click getByRole('option', {{ name: 'Minutes {when.minute:02d}' }})
wait 800
press Escape
wait 3000
eval "() => {{ {music} if(!s.checked){{ s.parentElement.click(); return 'turned music check on'; }} return 'music check already on'; }}"
wait 18000
eval "() => {{ {music} const t=el.parentElement.parentElement.innerText; const cap=document.querySelector('div[contenteditable=true]').innerText.trim(); const dt=[...document.querySelectorAll('[role=combobox]')].map(c=>c.innerText.trim()).join(' | '); if(!s.checked || (t.match(/No issues found/g)||[]).length<2) throw new Error('checks not clear: '+t.slice(0,300)); if(!dt.includes('{field_date}') || !dt.includes('{hour}:{when.minute:02d}')) throw new Error('wrong time: '+dt); if(!cap.startsWith('comment your number')) throw new Error('caption: '+cap); return 'ok ' + dt; }}"
click getByRole('button', {{ name: 'Schedule', exact: true }})
wait 8000
find "{listed_time(when)}\""""


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python -m softspots.tiktok_studio <reel-folder-name> <YYYY-MM-DDTHH>")
    print(commands(sys.argv[1], datetime.strptime(sys.argv[2], "%Y-%m-%dT%H")))
