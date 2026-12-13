"""TikTok for the video accounts: Claude uploads in TikTok Studio through the user's Chrome.

TikTok's API can't post publicly for an unreviewed app, so (as for Soft Spots,
softspots/tiktok_studio.py) Claude drives TikTok Studio with Browser MCP. This
prints one Browser MCP command batch per Reel:

    python -m reelpost endlessplace tiktok-serve                 serve the account's reels/ on :8765
    python -m reelpost endlessplace tiktok 02 2026-12-08T15      schedule Reel 02 for that hour
    python -m reelpost endlessplace tiktok 01 now                post Reel 01 right away

Chrome must be logged into the account's TikTok (the website holds one
account at a time). Browser MCP can't hand files of 5 MB+ to a file input, so
the page fetches the video from the local server.

The guard step throws, and Browser MCP stops before the final click, unless
the music copyright check is on and both checks say "No issues found", the
caption is the account's, and (when scheduling) the date and time fields show
the intended slot. "You've reached your check limit for today" means wait
until tomorrow; never schedule or post unchecked. If the guard says the
checks aren't clear yet, give them a minute and rerun only the guard line
and the steps after it.

First time on a PC (learned 2026-12-07): Chrome holds tiktok.com's requests to
localhost until the user allows "local network access" for tiktok.com (a
prompt by the address bar); a new account also shows a one-time "Turn on
automatic content checks?" dialog (Turn on) and a "New editing features"
tooltip (Got it), which the batch clears.
"""

from __future__ import annotations

import http.server
import json
from datetime import datetime
from functools import partial

from .account import Account, AccountError, load_reel

UPLOAD_URL = "https://www.tiktok.com/tiktokstudio/upload"
PORT = 8765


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


def tiktok_caption(caption: str) -> str:
    # A trailing space closes TikTok's hashtag suggestion list after the last tag.
    return " ".join(caption.split()) + " "


def commands(account: Account, reel_name: str, when: datetime | None) -> str:
    """The Browser MCP batch for one Reel; when=None posts right away instead of scheduling."""
    reel = load_reel(account, account.reels_folder / reel_name)
    if reel is None:
        raise AccountError(f"{reel_name} has no video yet")
    file_path = f"{reel_name}/{reel.video.name}"
    caption = tiktok_caption(reel.caption)
    caption_start = json.dumps(caption.split()[0])
    # A folder's cover.jpg replaces TikTok's default cover (the first frame,
    # black for Reels that open on a black card). Learned 2026-12-07.
    # The cover editor's Save can sit above the viewport (y = -29 on
    # 2026-12-09, twice) where Browser MCP's click can't reach it, even after
    # scrollIntoView; a pointer-event click dispatched from the page works.
    cover = reel.folder / "cover.jpg"
    cover_steps = (f"""click getByText('Edit cover')
wait 2500
upload getByText('Upload cover') {cover}
wait 4000
eval "() => {{ const el=[...document.querySelectorAll('button')].find(x=>x.offsetParent && x.innerText.trim()==='Save'); if(!el) throw new Error('no cover Save button'); const r=el.getBoundingClientRect(); const o={{bubbles:true,cancelable:true,view:window,clientX:r.x+r.width/2,clientY:r.y+r.height/2,button:0}}; for (const e of ['pointerover','mouseover','pointerdown','mousedown','pointerup','mouseup','click']) el.dispatchEvent(e.startsWith('pointer')?new PointerEvent(e,{{...o,pointerType:'mouse',isPrimary:true}}):new MouseEvent(e,o)); return 'cover Save clicked'; }}"
wait 2500
eval "() => {{ if([...document.querySelectorAll('button')].some(b=>b.offsetParent && b.innerText.trim()==='Save')) throw new Error('cover editor still open'); return 'cover saved'; }}"
""" if cover.is_file() else "")
    # TikTok's "AI-generated content" label: switched on for the AI-video
    # accounts; accounts that set "ai_generated": false (real 3D renders) get
    # an explicit check that it stays off instead (2026-12-12, 88chimes).
    ai_steps = (f"""eval "() => {{ const m=[...document.querySelectorAll('span')].find(e=>e.innerText.trim()==='Show more' && e.offsetParent); if(m) m.click(); const c=document.querySelector('[data-e2e=aigc_container]'); if(c) c.scrollIntoView({{block:'center'}}); const s=c && c.querySelector('[role=switch]'); return s ? (s.checked ? 'AI label already on' : 'AI label off: turning on') : 'no AI label switch found'; }}"
wait 800
eval "() => {{ const s=document.querySelector('[data-e2e=aigc_container] [role=switch]'); return s && s.checked ? 'already on' : 'needs the click'; }}"
click "[data-e2e=aigc_container] .Switch__thumb"
wait 1500
eval "() => {{ const d=[...document.querySelectorAll('[role=dialog]')].filter(e=>e.offsetParent)[0]; const b=d && [...d.querySelectorAll('button')].find(x=>x.innerText.trim()==='Turn on'); if(b) b.click(); return b ? 'confirmed the AI label dialog' : 'no dialog'; }}"
wait 1200
eval "() => {{ const d=[...document.querySelectorAll('[role=dialog]')].filter(e=>e.offsetParent).map(e=>e.innerText.slice(0,200)); const s=document.querySelector('[data-e2e=aigc_container] [role=switch]'); if(!s || !s.checked) throw new Error('AI label not on; dialogs: '+d.join(' / ')); return 'AI label on'; }}"
wait 1000
""" if account.ai_generated else
                """eval "() => { const m=[...document.querySelectorAll('span')].find(e=>e.innerText.trim()==='Show more' && e.offsetParent); if(m) m.click(); const s=document.querySelector('[data-e2e=aigc_container] [role=switch]'); if(s && s.checked) throw new Error('AI label is on but this account is not AI-made'); return 'AI label off (not AI-made)'; }"
wait 1000
""")
    # The fetch runs in the background on the page: a 27 MB Reel took over a
    # minute through WSL's localhost, past Browser MCP's 30 s limit for one step.
    upload = f"""goto {UPLOAD_URL}
wait 6000
eval "() => {{ window.__attach='fetching'; fetch('http://localhost:{PORT}/{file_path}').then(r=>r.blob()).then(b=>{{ const f=new File([b], '{reel.video.name}', {{type: 'video/mp4'}}); const dt=new DataTransfer(); dt.items.add(f); const i=document.querySelector('input[type=file]'); i.files=dt.files; i.dispatchEvent(new Event('change', {{bubbles: true}})); window.__attach='attached '+b.size; }}).catch(e=>{{ window.__attach='failed: '+e.message; }}); return 'fetch started'; }}"
wait --text "Uploaded"
eval "() => {{ for (const name of ['Turn on','Got it']) {{ const b=[...document.querySelectorAll('button')].find(x=>x.innerText.trim()===name && x.offsetParent); if(b) b.click(); }} return 'first-time popups cleared'; }}"
{cover_steps}{ai_steps}click div[contenteditable='true']
press Control+a
press Backspace
type {json.dumps(caption, ensure_ascii=False)}
wait 1500
press Escape"""
    # The music check switch is often off on a fresh upload; a script .click()
    # doesn't flip it, and on 2026-12-09 Browser MCP's own click on the thumb
    # didn't either, but a pointer-event click dispatched from the page did.
    # The guard below still stops the batch if it is off. On 2026-12-13
    # (88chimes 03) the pointer-event click left it off; Browser MCP's own
    # `click "[data-e2e=copyright_container] .Switch__root"` (the outer root,
    # not the thumb) turned it on. A batch can't branch, so that click is the
    # manual follow-up the message names; then re-run the checks and guard.
    checks = f"""wait 3000
eval "() => {{ const s=document.querySelector('[data-e2e=copyright_container] [role=switch]'); if (s.checked) return 'music check on'; s.scrollIntoView({{block:'center'}}); const el=document.querySelector('[data-e2e=copyright_container] .Switch__thumb') || s; const r=el.getBoundingClientRect(); const o={{bubbles:true,cancelable:true,view:window,clientX:r.x+r.width/2,clientY:r.y+r.height/2,button:0}}; for (const e of ['pointerover','mouseover','pointerdown','mousedown','pointerup','mouseup','click']) el.dispatchEvent(e.startsWith('pointer')?new PointerEvent(e,{{...o,pointerType:'mouse',isPrimary:true}}):new MouseEvent(e,o)); return 'music check was off: clicked'; }}"
wait 2000
eval "() => document.querySelector('[data-e2e=copyright_container] [role=switch]').checked ? 'music check on' : 'MUSIC CHECK STILL OFF: browser click \\"[data-e2e=copyright_container] .Switch__root\\" then re-check'"
wait --text "Content check lite"
eval "async () => {{ for (let i=0;i<55;i++) {{ const t=document.body.innerText; if ((t.match(/No issues found/g)||[]).length>=2 || /limit for today|issues? found:|Violat/i.test(t)) return 'checks finished'; await new Promise(r=>setTimeout(r,500)); }} return 'still checking'; }}"
wait 25000"""
    guard_common = ("const s=document.querySelector('[data-e2e=copyright_container] [role=switch]');"
                    " const all=document.body.innerText; const t=all.slice(all.indexOf('Checks'), all.indexOf('Checks')+320);"
                    " const cap=document.querySelector('div[contenteditable=true]').innerText.trim();"
                    " if(!s.checked || (t.match(/No issues found/g)||[]).length<2) throw new Error('checks not clear: '+t.slice(0,300));"
                    f" if(!cap.startsWith({caption_start})) throw new Error('caption: '+cap);")
    if when is None:
        return f"""{upload}
{checks}
eval "() => {{ {guard_common} return 'ok, posting now'; }}"
click getByRole('button', {{ name: 'Post', exact: true }})
wait 8000
get url"""
    field_date = f"{when:%b} {when.day}, {when.year}"
    hour = f"{when.hour:02d}"
    return f"""{upload}
click getByRole('radio', {{ name: 'Schedule' }})
wait 1500
eval "() => {{ const d=[...document.querySelectorAll('[role=dialog]')].find(e=>e.offsetParent && /saved for scheduled posting/i.test(e.innerText)); const b=d && [...d.querySelectorAll('button')].find(x=>x.innerText.trim()==='Allow'); if(b) b.click(); return b ? 'allowed scheduled posting (first time on this account)' : 'no first-time dialog'; }}"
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
{checks}
eval "() => {{ {guard_common} const dt=[...document.querySelectorAll('[role=combobox]')].map(c=>c.innerText.trim()).join(' | '); if(!dt.includes('{field_date}') || !dt.includes('{hour}:{when.minute:02d}')) throw new Error('wrong time: '+dt); return 'ok ' + dt; }}"
click getByRole('button', {{ name: 'Schedule', exact: true }})
wait 8000
find "{listed_time(when)}\""""


class _CorsHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # The page is on tiktok.com; it fetches the video from this server.
        self.send_header("Access-Control-Allow-Origin", "https://www.tiktok.com")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        super().end_headers()

    def log_message(self, *args):
        pass


def serve(account: Account) -> None:
    folder = account.reels_folder
    print(f"serving {folder} on http://localhost:{PORT}/ (Ctrl+C to stop)")
    http.server.ThreadingHTTPServer(("0.0.0.0", PORT),
                                    partial(_CorsHandler, directory=str(folder))).serve_forever()
