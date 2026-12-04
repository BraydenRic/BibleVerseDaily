# Soft Spots (@softspots3)

Makes "which one would you pick" Reels: an opening screen with a question
("where are you sleeping the hardest?", "where are you shitting the hardest?",
"which shower are you choosing?"), then a run of dreamy, impossible places,
each with a small number so people can comment their pick.

It lives in the scripture repo but shares no code, settings, secrets or state
with the scripture accounts: its own folder, its own workflow
(`.github/workflows/softspots.yml`), and its own secrets
(`SOFTSPOTS_IG_USER_ID`, `SOFTSPOTS_FB_PAGE_TOKEN`). Its tests only run when
asked for by name (`python -m pytest softspots`), so they never affect the
scripture Preview workflow. Run every command from the repo root.

## What a Reel looks like

- **Opening screen:** the question, centered, over `cover.*` (or a blurred
  scene 1 if there's no cover). This is the only text in the Reel, and its
  first frame is saved as the thumbnail.
- **Scenes:** one after another, cut exactly on the song's hits (once per bar,
  every 3.067s from 3.585s, measured from the audio and kept in
  `account.json`), each with a small, quiet number near the top. No other text.
- **Font:** Inter SemiBold (SIL Open Font License, in `assets/fonts/`).
- **Sound:** a silent track. The song ("Let Go" by Ark Patrol) is attached by
  Instagram when posting, not baked into the file, so it can't be muted for
  copyright.

## Pictures or videos

Each scene can be either, mixed freely in one Reel.

- **Pictures** are cheap: Gemini makes images in seconds with high daily
  limits. Each one gets a slow push-in, so the Reel still moves.
- **Videos** look better (rain on the window, a flickering fire) but Veo's
  daily limits are low.

A good middle path: make every scene as a picture, then animate only the best
one or two with Veo's image-to-video. You get motion where it counts without
spending a day's video limit on one Reel.

Generate everything **9:16 (vertical) at the largest size offered**. Square
images get cropped hard, and small ones look soft (the tool warns you).

## Making a Reel

```
pip install -r requirements.txt        # also needs ffmpeg

softspots/scenes/01-toilets-with-a-view/
  question.txt   the question for this Reel (optional)
  cover.jpg      optional opening screen
  01.jpg         scene 1
  02.mp4         scene 2
  03.png         scene 3 ...

python -m softspots build softspots/scenes/01-toilets-with-a-view
# -> out/toilets-with-a-view.mp4 and out/toilets-with-a-view.jpg (thumbnail)
```

The question comes from `--question` if given, else the folder's
`question.txt`, else "where are you sleeping the hardest?". Give each folder
its own `question.txt` and a week of mixed topics is ready to build.

**No emoji in the question.** The font can't draw them, so the build stops and
says which ones. Put emoji in the caption instead (🚽 💤 🥇🥈🥉).

By default the question holds through the song's quiet intro and every scene
change lands on a hit: 6 scenes run 22 seconds. To experiment, `--intro-seconds`
and `--seconds` give equal-length scenes instead.

Scenes are numbered in file-name order (`2` before `10`). Files the tool can't
use stop the build instead of being skipped, since a skipped file would shift
every number after it.

## What works (from the hits)

- **Raise the stakes in the question:** "you haven't slept in 5 days… which bed
  are you choosing?" beats the plain version.
- **5 to 7 scenes.** Fewer feels thin; more loses people.
- **Caption:** "choose your top 3 🥇🥈🥉" pulls longer comments.
- **Topics with proof:** toilets with a view (the most comments by far),
  beds, showers, houses, hot tubs. Worth trying: gaming setups, reading nooks,
  study spots ("where are you locking in?"), baths, pools, apocalypse hideouts,
  and seasonal ones like Christmas cabins.

## Tests

```
pip install -r requirements-dev.txt
python -m pytest
```

## Posting

One-time setup is done: `.env` holds the Meta app keys and a Page token that
never expires (git ignores it), and `account.json` holds the song ("Let Go",
Instagram original sound by @liverightproductions).

```
python -m softspots queue                       # list Reels and which are posted
python -m softspots preview scenes/01-toilets-with-a-view
                                                 # out/<name>.preview.mp4 with the song mixed in, to check timing
python -m softspots post scenes/01-toilets-with-a-view --check
                                                 # Instagram processes it with the song, nothing is published
python -m softspots post scenes/01-toilets-with-a-view
                                                 # posts it for real
python -m softspots next                        # posts the next Reel that hasn't gone up
```

The posted video has no sound of its own: Instagram attaches the song, so it
can't be muted for copyright. Posts upload straight from this computer, so no
public hosting is needed. `state.json` records each post, so the same folder
never posts twice (`--again` overrides).

Captions: a folder's `caption.txt` is used as written; otherwise it's the
question, "comment your number 👇 or your top 3 🥇🥈🥉", and five hashtags.

## Still to do

- **Schedule:** post one Reel a day without running `next` by hand.
