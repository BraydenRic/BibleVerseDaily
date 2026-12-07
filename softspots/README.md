# Soft Spots (@softspots3)

"Which one would you pick" Reels: an opening screen with a question ("which
path are you walking down?", "where are you sleeping the hardest?"), then 6
places, each with a small number so people comment their pick.

- **Instagram:** @softspots3 (display name "soft spots ☁️", bio "pick one ☁️")
- **Facebook Page:** Soft Spots (gets its own upload of every Reel)
- **TikTok:** @soft.spots5 (scheduled by hand in TikTok Studio, see PLAYBOOK)

It lives in the scripture repo but shares no code, settings, secrets or state
with the scripture accounts: its own folder, its own workflow
(`.github/workflows/softspots.yml`), its own secrets (`SOFTSPOTS_*`). Its tests
only run when asked for by name (`python -m pytest softspots`). Run every
command from the repo root.

**Read [PLAYBOOK.md](PLAYBOOK.md) before making images, scheduling TikTok or
changing how posting works.** It has the step-by-step procedures, the
user's decisions, and the mistakes not to repeat.

## What a Reel looks like

- **Opening screen:** the question, centered, over a blurred scene 1. The only
  big text in the Reel; its first frame is the thumbnail.
- **Scenes:** 6 pictures (or video clips), each with a slow 4% push-in and a
  small number near the top. Cuts land on the song's drum hits and the start
  of each bass slide (measured from the audio, in `account.json`). 6 scenes
  run about 22 seconds.
- **Font:** Inter SemiBold. No emoji in questions (the font can't draw them).
- **Song:** "Let Go" by Ark Patrol, **baked into the video file** at -1.1 dB.
  Instagram's API silently ignored attaching it as a sound, and TikTok's API
  can't attach library sounds, so every platform gets the same file with the
  song inside.
- **Caption:** `comment your number 👇 #aesthetic #vibes #cozy` (a folder's
  `caption.txt` overrides it).
- **Style:** every Reel has its own theme, mostly dark, cozy, warm and
  nostalgic (snow, rain, fog, Christmas, firelight). See `themes.json`.

## Folders

```
softspots/scenes/19-which-path-are-you-walking-down/
  question.txt   the question
  01.jpg … 06.jpg  the scenes (or .mp4 clips), numbered in file-name order
  caption.txt    optional
softspots/themes.json   every Reel's theme, mood and 6 scene prompts (+ the prompt template)
softspots/state.json    what has posted to Instagram/Facebook (the bot commits it)
softspots/account.json  song timing and the posting schedule
```

## Commands

```
python -m softspots queue                 # every Reel and whether it has posted
python -m softspots build   <folder>      # out/<name>.mp4 + thumbnail (silent)
python -m softspots preview <folder>      # out/<name>.preview.mp4 with the song, to check
python -m softspots import "<question>" --downloads <dir> --pattern "[0-9].jpg"
                                          # move 6 images into the next numbered scene folder
python -m softspots next                  # post the next Reel to Instagram + Facebook now
python -m softspots next --daily          # same, but only if a slot is due (what the bot runs)
python -m softspots tiktok-files          # TikTok copies (song inside) -> Downloads/softspots-tiktok
python -m softspots.serve                 # local server TikTok Studio uploads fetch from
python -m softspots.tiktok_studio <reel> <YYYY-MM-DDTHH>   # Browser MCP batch to schedule one TikTok
python -m pytest -q softspots             # tests
```

## How posting works

- **Instagram + Facebook:** the GitHub workflow posts the next unposted folder
  at **12:00 and 19:00 Pacific** (`account.json` → `schedule`). It uploads
  the video with the song inside to Instagram (resumable upload), then to the
  Facebook Page's Reels, and records both links in `state.json`.
- **GitHub's schedule is unreliable on this repo:** the cron says every 30
  minutes, but in practice it runs only every few hours. So posts can go out
  hours late. `postqueue.is_due` handles that: each post fills the earliest
  open slot of the last 24 hours, so a late post fills the slot it missed and
  the next slot still posts. That keeps Instagram/Facebook on the same Reel
  as TikTok. The user decided late is fine (no outside timer), 2026-12-05.
- **Start a run by hand:** `gh workflow run softspots.yml` posts the next Reel
  right away; `-f scheduled=true` only posts if a slot is due; `-f check=true`
  tests without publishing.
- **TikTok:** scheduled in TikTok Studio by Claude through the browser, one
  Reel per slot, same 12:00/19:00 times. See PLAYBOOK.

Secrets: `.env` locally (git-ignored); on GitHub `SOFTSPOTS_IG_USER_ID`,
`SOFTSPOTS_FB_PAGE_TOKEN` (a Page token that never expires, with
pages_manage_posts) and `SOFTSPOTS_FB_PAGE_ID`.
