# Notes for Claude sessions in this repo

This repo runs several social accounts. Read the docs for the part you're
touching **before** working on it. **Update them as you learn or the user
decides something**: other sessions and other PCs rely on them, and the
user asked for this to happen often (2026-12-06). Put dates on decisions.

| Part | Read first |
|---|---|
| **What is in progress right now (2026-12-15 handoff to another agent)** | **`HANDOFF.md`** |
| Scripture accounts (christianity, islam, hinduism) | `README.md`, `SPEC.md` |
| Soft Spots (@softspots3, Facebook Page, TikTok @soft.spots5) | `softspots/README.md`, `softspots/PLAYBOOK.md` |
| Google Flow (images free, video credits, 2K/1080p downloads) | `docs/google-flow.md` |
| The Endless Place (@the.endless.place, dreamcore; Facebook Page + TikTok) | `endlessplace/PLAYBOOK.md`, `docs/dreamcore-account.md` |
| Posting for the video accounts (Endless Place and later ones) | `reelpost/README.md` |
| Adding more video accounts (rules, ideas) | `docs/growth-plan.md` |
| What makes satisfying/simulation Reels work (stay + send, real numbers, 88chimes concepts) | `docs/satisfying-research.md` |
| Style library (formats for the multi-theme account, reference research) | `docs/style-library.md` |
| never.places (@never.places, multi-theme; posts daily at noon when a Reel is ready) | `neverplaces/PLAYBOOK.md`, `docs/style-library.md`; walker Reels: **`neverplaces/WALKER.md`**; every style's recipe: **`neverplaces/styles/`** |
| The Same Street (@the.same.street, uniform dreamcore; Facebook Page + TikTok; started 2026-12-11; **2 posts a day, queued through Dec 24 (both slots)**) | `samestreet/PLAYBOOK.md`, `endlessplace/PLAYBOOK.md` → "Uniform dreamcore" |
| 88chimes (@88chimes, satisfying 3D & Elevated-2.5D made in Blender, multi-template; **3 posts/day `12:00/16:00/20:00 PT`, IG/FB queued through Dec 23 (`07–28`), TikTok via Buffer Free through Dec 19 noon (`07–16`)**) | `88chimes/PLAYBOOK.md`, `88chimes/lab/README.md`, `marble/README.md` |
| Planned "turn your phone sideways / wear headphones" account | `docs/growth-plan.md`; local branch `dreamy-style-wip` on the other PC (slowed Snowman + Aurora "Runaway") |

Standing rules from the user:
- **Write it down without being asked** (user, 2026-12-07, repeated): as
  soon as something works or gets approved, record the exact repeatable
  method (settings, prompts, timings, commands, file names) and every fault
  hit on the way, in the part's doc, and push. Same for anything that
  failed. The goal: once a thing is tuned, any session can repeat it.
- Don't guess UI click paths (Meta, TikTok, GitHub, Flow). Check the live
  page or official docs first, or ask for a screenshot.
- Never post or schedule anything unchecked. Verify images before use and
  regenerate weak ones.
- The repo is public, and that's fine. Never commit `.env` or tokens.
- Clean up after any test (test downloads, test images in Flow, test posts) without being asked (2026-12-06).
  Copies put in Downloads for the user to watch are temporary: once a thing
  is posted or saved in the repo, delete them; never touch the user's own
  files there (cleanup done 2026-12-07).
- New accounts must not be linked to the user's personal Instagram: don't create or add them while logged into it, and never add them to its Accounts Center (2026-12-06).
- Other bots push to `main` (post records), so `git pull --rebase` before pushing.
- **Show only the best version** (user, 2026-12-08): if you can already see
  how a preview could be better, do it before showing it; don't present a
  version and offer the improvements as options. Take the time it needs.
- **Proven never.places templates** (exact recipe at the top of each): trip walker
  (`neverplaces/styles/trip-walker.md`), Runaway worlds (`neverplaces/styles/runaway-worlds.md`,
  2026-12-09), Snowman's journey (`neverplaces/styles/snowman-journey.md`), infinite zoom
  (`neverplaces/styles/infinite-zoom.md`), house tour (`neverplaces/styles/house-tour.md`,
  2026-12-10: one impossible house, still camera, "snowfall").
- **Generate each clip only as long as its slot needs** (user, 2026-12-09:
  "we shouldn't waste credits by generating too long of videos … all
  templates require different seconds"): read the slot length off the
  template's `cuts`, add the trim margin the clip needs (~0.3–0.5 s), and
  pick the shortest Flow length that covers it (3 s minimum; 2 s steps past
  10 s). Never a default length.
- **New template = stop after the images** (user, 2026-12-09: "for new
  templates and not repeat reels using a similar template we should stop
  after images and show me"): perfect the images, show them, and wait for
  the OK before spending video credits. Repeat Reels on a proven template
  go straight through to the preview.
- **Queue target (user, 2026-12-09): never.places and The Endless Place
  scheduled through the same last day as Soft Spots (Dec 22 now).**
- **Max quality is the default for every video account** (user, 2026-12-11:
  "if the tools are free and legit and make it better, make them the default
  so we get the maximum quality in every post"): download Flow clips as
  **720p Original size** (Flow's own 1080p upscale adds a wormy texture),
  then `architecture/build_tour.py` upscales them with **Real-ESRGAN to
  1440x2560** (best source; Instagram streams 1080p30 at most, measured 2026-12-12) and slows them with **RIFE v4.26**
  automatically when `~/rifeenv` exists (setup: `architecture/rife_slowmo.py`,
  `architecture/sr_upscale.py`; both models from their authors, sha256
  checked, MIT/BSD, free, local on the GPU). Stills (beat cuts) render at
  1440x2560 too. Details: `samestreet/PLAYBOOK.md` → "Best-quality pipeline".
- **A template = the same song + the same cut points** (user, 2026-12-09:
  "a template is almost always a type of video with the same audio … we don't
  want to have to line up the new audio every time"). A new Reel from a
  template reuses its `edit.json` song and `cuts` exactly and only drops new
  clips into the slots. **What changes is the content** (user, 2026-12-08):
  theme, characters, worlds, story, palette, hook, so every Reel still looks
  new next to the previous ones. A new song means a new template, only when
  the user asks for one.

## Setting up another PC (written 2026-12-06)

Git has all the code, docs, Reel folders (`softspots/scenes/`,
`endlessplace/reels/`) and sounds. What git does **not** carry:

1. **Secrets**: `softspots/.env` (Meta app keys, the Soft Spots Page token
   that never expires, TikTok keys). Copy it privately (USB stick, password
   manager), never through git or chat. GitHub Actions has its own copies as
   `SOFTSPOTS_*` secrets. Same for `endlessplace/.env` and `neverplaces/.env`
   (`FB_USER_TOKEN`, `FB_PAGE_ID`, `FB_PAGE_TOKEN`, `IG_USER_ID`; GitHub has
   `ENDLESSPLACE_*` / `NEVERPLACES_*`). Brand images live in the repo
   (e.g. `softspots/brand/`), not in Downloads. Only local commands need them; the
   page tokens never expire, and one `FB_USER_TOKEN` serves every account
   (`reelpost/README.md`).
2. **Tools** (needs `ffprobe` too: on the second PC it came from
   `conda create -p ~/ffenv -c conda-forge ffmpeg`, linked into `~/.local/bin`): Python 3.12, `pip install -r requirements-dev.txt` and
   `pip install -r softspots/requirements-dev.txt`, ffmpeg (plus libfribidi0
   for the scripture text), `gh` logged in (`gh auth login`) for workflow
   runs and secrets.
3. **Browser control for Claude**: install the Browser MCP Chrome extension
   and add the `browsermcp` MCP server to Claude Code (follow Browser MCP's
   own install instructions; don't guess them). Claude uses it for Google
   Flow, TikTok Studio scheduling, Instagram/Facebook settings and Gemini.
4. **Logins in that Chrome**: Google (Flow, Gemini), Instagram
   (the.endless.place, softspots3), Facebook (the Pages), TikTok
   (soft.spots5 / the.endless.place / never.places; the website holds one account at a time;
   TikTok Studio uploads also need Chrome's "local network access" allowed for
   tiktok.com once per PC, so it can fetch videos from localhost),
   GitHub.
5. **Claude's memory notes** (`~/.claude/...`) stay on each PC. These repo
   docs are the source of truth, so keep them updated.

Posting status (2026-12-08): Soft Spots posts by itself (GitHub Actions) and
TikTok is scheduled through Dec 22. **The Endless Place and never.places post
to Instagram/Facebook at noon Pacific every day** (user, 2026-12-08; were
15:00 and 17:00) through `reelpost` + `.github/workflows/reels.yml`, whose
scheduled runs wait for the post time (`reelpost/README.md`). TikTok keeps
the times already set in TikTok Studio (Endless 15:00 through Dec 16,
never.places 17:00). The Endless Place: Reels 01–10 posted or queued Dec
7–16 (next empty day Dec 17). never.places: Reels 01–02 up everywhere, 03
queued for Dec 9, 04 (trip walker, now a proven template:
`neverplaces/styles/trip-walker.md`) for Dec 10, all three platforms.

**Update (2026-12-10):** never.places **Reel 08 "Japan dream trip"** (trip
walker) scheduled Mon Dec 14 on all three; the dream flight was shelved
(`neverplaces/experiments/08-dream-flight/`). **The Endless Place Reels 11-12**
(new "POV dreams" style) scheduled Dec 17-18 and **Reels 13-16** ("I've been
here before" nostalgic places) Dec 19-22 on all three, so **The Endless Place
is done through Dec 22; never.places is also full through Dec 22** (09-16
on all three, rebuilt from 1080p clips on 2026-12-11; **since 2026-12-11 download
Flow clips as 720p Original size**, Real-ESRGAN does the upscale, see the
max-quality rule above). Chrome's TikTok **and Instagram** are logged in
as **the.same.street** now (2026-12-11) (how to switch: `endlessplace/PLAYBOOK.md` →
Status). Use the newest image model (Nano Banana 3) everywhere.

**Update (2026-12-15 night):** **88chimes** now posts 3×/day (`12:00, 16:00, 20:00 PT`). Reels `01–06` are live across Instagram, Facebook, and TikTok (all links recorded in `88chimes/state.json`). Reels `07–28` (`22` Reels, including the new Elevated-2.5D Studio batch `24–28` and Moonlight Sonata v2 `23`) are queued on IG/FB through **Dec 23 12:00 PT**. TikTok for `@88chimes` was permanently moved off TikTok Studio web (which silently drops uploads for `@88chimes`) onto **Buffer Free** (official TikTok Content Posting API; `07–16` filled `10/10` rolling slots through **Dec 19 12:00 PT**; upload recipe in `88chimes/PLAYBOOK.md`, login in `HANDOFF.private.md`). Top up Buffer with Reels `17–28` as slots open after Dec 16–18. The History pilot idea was dropped and cleaned up.

**Handoff (2026-12-09 evening, second PC done for the day):** never.places
is scheduled through **Sun Dec 13** on all three platforms: 04 trip walker
(Thu), 05 Snowman (Fri), 06 Runaway worlds (Sat, now a proven template), 07
long-distance otters on the Snowman template (Sun). **Next: Reel 08 for Mon
Dec 14** (use a proven template: same song + cuts, new content). The Endless
Place needs **Reel 11 for Dec 17** (Chrome's TikTok is on never.places; log
the.endless.place back in for its scheduling). Soft Spots runs out Dec 22
(needs a Christmas batch). On this PC the Ultra Google account is Chrome
**/u/1/**; `ffprobe` comes from `~/ffenv` (conda-forge) linked in
`~/.local/bin`. Chrome's Instagram web login here is the user's **personal**
account: don't use it for research. Status in `neverplaces/PLAYBOOK.md`.
