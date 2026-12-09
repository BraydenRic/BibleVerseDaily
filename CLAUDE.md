# Notes for Claude sessions in this repo

This repo runs several social accounts. Read the docs for the part you're
touching **before** working on it. **Update them as you learn or the user
decides something**: other sessions and other PCs rely on them, and the
user asked for this to happen often (2026-12-06). Put dates on decisions.

| Part | Read first |
|---|---|
| Scripture accounts (christianity, islam, hinduism) | `README.md`, `SPEC.md` |
| Soft Spots (@softspots3, Facebook Page, TikTok @soft.spots5) | `softspots/README.md`, `softspots/PLAYBOOK.md` |
| Google Flow (images free, video credits, 2K/1080p downloads) | `docs/google-flow.md` |
| The Endless Place (@the.endless.place, dreamcore; Facebook Page + TikTok) | `endlessplace/PLAYBOOK.md`, `docs/dreamcore-account.md` |
| Posting for the video accounts (Endless Place and later ones) | `reelpost/README.md` |
| Adding more video accounts (rules, ideas) | `docs/growth-plan.md` |
| Style library (formats for the multi-theme account, reference research) | `docs/style-library.md` |
| never.places (@never.places, multi-theme; posts daily at noon when a Reel is ready) | `neverplaces/PLAYBOOK.md`, `docs/style-library.md`; walker Reels: **`neverplaces/WALKER.md`**; every style's recipe: **`neverplaces/styles/`** |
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
  (`neverplaces/styles/infinite-zoom.md`).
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

**Handoff (2026-12-08 late night, switching PCs):** never.places **Reel 06 ("Snowman's journey") is
APPROVED and scheduled Fri Dec 11 12:00 everywhere** (IG/FB via reelpost,
TikTok in Studio); it's the template for "sendable story" Reels
(`neverplaces/styles/snowman-journey.md`). **Reel 05 ("Runaway worlds")
is NOT approved yet**: the user wants 1–2 more worlds at the end (needs a
longer upload of the same Runaway version first) — exact to-do at the end
of `neverplaces/styles/runaway-worlds.md`. The user **really likes the
Japanese aesthetic** (the sakura lantern canal): use it more. Reel 07 needs a new idea
(sky whales dropped; next = a "sendable" story, e.g. two lanterns finding
each other; see `docs/style-library.md` → "STRATEGY: make Reels people SEND
to someone"). Flow work now happens on the user's second Google account
(Ultra, ~9,800 credits, Chrome `/u/5/`, project "never.places"): details in
`docs/google-flow.md`. Local tools used tonight need, besides the usual
requirements: `torch` (CPU), `transformers`, `librosa`, `matplotlib`,
`scipy`, `faster-whisper` (for `neverplaces/tools/speechcheck.py`: run it on
every new song). Checks to do Dec 9: Reel 03 posted at noon (dispatch
`gh workflow run reels.yml -f mode=scheduled` if GitHub skipped it), then a
`mode=check` run for Reel 04, and record Reel 03's TikTok link. Status in `neverplaces/PLAYBOOK.md`.
