# Handoff: what is in progress (updated 2026-12-15 22:50 Pacific)

> **2026-12-15 Night Summary (all clean, queued & verified):**
> - **@88chimes LIVE on IG, FB & TikTok (Reels `01–06`):** All 6 live posts (including `05` Xmas Tree Bells and `06` Doubling Balls) have their IG, FB, and TikTok URLs recorded in `88chimes/state.json`.
> - **@88chimes TikTok PERMANENTLY UNLOCKED via Buffer Free:** TikTok Studio desktop web silently drops `@88chimes` posts even on `"Post now"` / Incognito (`POST /tiktok/web/project/post/v1/` returns `status_code: 0`, then deletes the item ~2 s later), while the account itself is healthy. Connected `@88chimes` to **Buffer Free** (official TikTok Content Posting API, channel `6b222fcdb77058c040e11d87`, schedule `12:00 / 16:00 / 20:00 PT`; login in `HANDOFF.private.md`). **Reels `07–16` (10/10 free rolling slots)** are scheduled in Buffer (`Dec 16 12:00` – `Dec 19 12:00 PT`), matching IG & FB slot-for-slot. Full repeatable Buffer upload recipe: `88chimes/PLAYBOOK.md`.
> - **@88chimes IG + FB Queue Stacked Through Dec 23 (`22 Reels`, `07–28` at `12:00 / 16:00 / 20:00 PT`):**
>   - `07–22`: owner-approved 3D Cycles lab renders (`bell` v2, `shatter`, `gravity`, `race`, `grow`, `magnet`, `escape`, `sides`, `infect`, `moonlight`, `domino`, `laser`, `canon`, `survive`, `orbit`, `wave`).
>   - `23`: longer 3D `Moonlight Sonata v2` harp (`Dec 21 16:00`).
>   - `24–28`: **Elevated-2.5D Studio** batch (`Sword vs Spear`, `Growing Ball Gap Trap`, `Red Grows vs Blue Shrinks`, `Axe vs Daggers 1-HP Clutch`, `1 Red vs 60 Blue Infection`; `Dec 21 20:00` – `Dec 23 12:00`). Additional staged Batch 2 scripts ready to render anytime: `double_2d`, `sync_2d`, `laser_2d` (plus Batch 1 prototypes in `88chimes/lab/`).
> - **Cleanup complete:** Dropped History documentary pilot (removed from git, `~/88lab`, and Downloads), deleted all temp render frames and Downloads copies from this session, stopped stale overnight daemons & `tiktok-serve`. GPU is 100% idle.
> - **Next action needed for `@88chimes`:** Around **Dec 17–19**, as Buffer slots free up, queue **Reels `17–28`** (`Dec 19 16:00` – `Dec 23 12:00 PT`) into Buffer Free using the GitHub-raw `DataTransfer` recipe in `88chimes/PLAYBOOK.md`.

For the AI agent taking over from Claude. You have this repo but not the chat. The owner is moving
to you because the Claude subscription is ending; they talk by voice, so requests can be loose.

Read in this order: this file, `CLAUDE.md` (the owner's standing rules: they apply to you too), then
the doc for the part you touch. `HANDOFF.private.md` (on this PC only, git-ignored) has the account
logins. The old agent's notes on the owner's taste are plain text files in
`~/.claude/projects/-home-lm1-BibleVerseDaily/memory/` (start with `MEMORY.md`).

## 1. The project in one minute

Social accounts that mostly run themselves. GitHub Actions posts to Instagram and Facebook from
queues in this repo. TikTok is scheduled by hand in TikTok Studio through the owner's Chrome.
The goal is growth from short videos that people watch to the end and send to friends.

| Account | What | Posts (Pacific) | Instagram/Facebook queue ends | TikTok ends |
|---|---|---|---|---|
| Soft Spots (`softspots/`) | "pick one" choice Reels | 12:00, 19:00 | Dec 28 (`26` ready) | Dec 26 12:00 |
| The Same Street (`samestreet/`) | clean, uniform dreamcore; **best performer** | 12:00, 18:00 | Dec 24 18:00 (`18` ready) | Dec 24 18:00 |
| The Endless Place (`endlessplace/`) | dreamcore worlds | 12:00 | Dec 22 12:00 (`7` ready) | Dec 22 |
| never.places (`neverplaces/`) | many themes | 12:00 | Dec 22 12:00 (`7` ready) | Dec 22 |
| **88chimes (`88chimes/`)** | satisfying 3D + Elevated-2.5D Blender | 12:00, 16:00, 20:00 | **Dec 23 12:00 (`22` ready, `07–28`)** | **Dec 19 12:00 (`10/10` in Buffer, `07–16`)** |
| Scripture accounts | daily verses, automatic | daily | about a year | none |

The owner said not to worry about the scripture accounts. All 4 `reelpost` accounts + Soft Spots were verified caught up on Dec 15 night (zero overdue slots).

## 2. Immediate next actions (updated Dec 15 night)

- **Done (Dec 15):** Reel 04 (Carol), Reel 05 (Xmas Tree Bells), and Reel 06 (Doubling Balls) are all LIVE on Instagram, Facebook, and TikTok with all links recorded in `88chimes/state.json`. Jingle Bells `faster` v2 was dropped by the owner.
- **Next for `@88chimes` TikTok (starting ~Dec 17–19):** Buffer Free holds 10 rolling scheduled posts (`07–16` through Dec 19 12:00 PT). As slots publish, queue **Reels `17–28`** (`Dec 19 16:00` – `Dec 23 12:00 PT`) into Buffer (`88chimes/PLAYBOOK.md` → Buffer upload recipe).
- **Watch GitHub Actions `reels.yml`:** GitHub occasionally skips/delays cron runs. If a slot passes without posting on IG/FB, run `gh workflow run reels.yml -f mode=scheduled`.

## 3. In progress: short satisfying videos for 88chimes

**Why.** The owner felt the marble videos weren't getting results and asked for simpler satisfying
formats, planned around what makes people stay and send. The research, with real TikTok numbers, is in
`docs/satisfying-research.md`. In short: one rule you understand in a second, a counter, it speeds up,
a payoff, then a seamless loop. Marble races were the weakest format found, so that plan was dropped.

**Three demos were made on Dec 14-15.** Code and exact steps: `88chimes/lab/README.md`.

| Demo | The owner said | State |
|---|---|---|
| 1. "every bounce, it doubles" (`lab/double`) | "extremely good" | **Done and queued:** `88chimes/reels/06`, Instagram + Facebook, Dec 17 12:00. TikTok not scheduled |
| 2. "this bell gets 10% softer every hit" (`lab/bell`) | "not bad" | Preview only, needs fixes |
| 3. "every lap, it goes faster", the ball plays Jingle Bells (`lab/faster`) | "could be improved" | Version 2: owner said "mid, throw it out" (Dec 15). **Dropped** |

**Owner feedback, Dec 15 morning:** FINAL 1 (`double`) and FINAL 2 (`bell` v2) approved; FINAL 2 is
`88chimes/reels/07` (Dec 16 12:00). **Make future videos longer to keep watch time up**: the lab concepts
are all ~12 s; aim for longer builds on new ones.

**Owner verdicts on overnight FINALs (Dec 15):** kept and queued as `88chimes/reels/08-21` (Dec 16 16:00 to
Dec 20 20:00): 5 shatter, 6 race, 7 escape, 8 grow, 10 gravity, 11 sides, 12 magnet, 14 infect, 15 domino
("a bit bright"), 16 survive, 17 laser, 19 canon ("really satisfying"), 21 orbit, 22 moonlight ("really good"), 24 wave ("good concept, execution poor, but that style could have potential"; reels/22, Dec 21 12:00).
Dropped: 3 faster, 4 bestie, 9 sync, 13 song (Fur Elise), 18 chaos, 20 rose. Standing notes from the owner,
**apply to every new video without being told again**: (1) longer, for watch time; (2) better theme and
look (the balls, materials, overall style), 15 felt too bright. **Idea:** the owner loves Moonlight Sonata;
make a longer, more in-depth video built around it later.

**Elevated-2.5D Studio upgrade (Dec 15 afternoon/evening):** built `88chimes/lab/elevated_2d_kit.py`,
`elevated_hud.py`, and `lookdev_2d_themes.py` (3 approved themes: `travertine_studio`, `midnight_jewel`,
`obsidian_gold`; minimal HUD; longer ~20–35 s escalating tension). Approved and queued as `88chimes/reels/23–28`
(`Dec 21 16:00` – `Dec 23 12:00 PT`): `23` Moonlight Sonata v2 (3D harp), `24` Sword vs Spear Duel,
`25` Growing Ball Gap Trap, `26` Red Grows vs Blue Shrinks, `27` Axe vs Daggers 1-HP Clutch, `28` 1 Red vs
60 Blue Infection. Ready-to-render Batch 2 scripts in `88chimes/lab/`: `double_2d`, `sync_2d`, `laser_2d`
(plus Batch 1 prototypes `race_2d`, `turf_war_2d`, `escape_2d`, `survive_2d`, `dvd_2d`).

**Dropped (Dec 15):** History documentary pilot (`history_pilot/`) was tested and thrown out by the owner;
all repo, lab, and Downloads copies were removed.

**Next steps for `@88chimes`**
1. Top up Buffer Free with Reels `17–28` as slots open after Dec 16–18 (10 rolling slots max on free tier).
2. Review engagement (watch time, sends, comments) on the first Elevated-2.5D posts (`24–28`) and Moonlight v2 (`23`), then render the next winners (`double_2d`, `sync_2d`, `laser_2d`, or fresh variations) before Dec 23.

## 4. Other work that is waiting

- **Soft Spots:** 8 new best-friend Reels (17a-17h) go first; 17a is posted. Nothing to do except watch
  the numbers. The text rules the owner approved are in `softspots/PLAYBOOK.md` (Dec 14): a full
  sentence that sets the scene, a line saying what to pick, and a plain label on every scene.
- **The Same Street:** leave the schedule alone. The three Reels over 1,000 views share one look: blue
  sky, green grass, one impossible object, daylight. Compare around Dec 24, then make the next batch.
  Numbers: `docs/growth-plan.md`, last section.
- **The Endless Place and never.places** need new Reels after Dec 22. Try that blue-sky look on a few.
- **Stats:** `python scripts/reel_stats.py` prints Instagram numbers for every Reel and saves a snapshot
  in `stats/`.
- All `@88chimes` TikTok links (`01–06`) are now recorded in `88chimes/state.json`.

## 5. How posting works

- **Instagram/Facebook, all accounts except Soft Spots:** `reelpost/` + `.github/workflows/reels.yml`. A
  Reel is a folder `<account>/reels/NN/`; `post.json` holds the earliest time.
  `python -m reelpost <account> queue` lists it. `python -m reelpost due` shows what is overdue.
- **Soft Spots:** `.github/workflows/softspots.yml`, posts `softspots/scenes/` in name order.
- **GitHub often starts scheduled runs hours late.** To catch up an overdue post:
  `gh workflow run reels.yml -f mode=scheduled` or `gh workflow run softspots.yml -f scheduled=true`.
  Both post only if a slot is due.
- Instagram randomly rejects uploads. Since Dec 14 the code retries up to 10 times.
- **TikTok:** one account at a time in Chrome via TikTok Studio (`softspots/PLAYBOOK.md` and
  `reelpost/README.md`), EXCEPT **@88chimes** which uses **Buffer Free** (official TikTok Content
  Posting API, `88chimes/PLAYBOOK.md`) because TikTok Studio desktop web silently drops `@88chimes`
  uploads. Check which account is logged in before scheduling in TikTok Studio.
- Pause a workflow with `gh workflow disable <file>`, resume with `enable`.

## 6. Rules that matter most

- **Never post or schedule anything the owner hasn't seen and liked.** New kind of video: show still
  images first. Show only your best version, not a list of options.
- **The repo is public.** Never commit `.env` files, tokens, emails or copyrighted audio.
- Never connect these accounts to the owner's personal Instagram.
- `git pull --rebase` before every push: bots push to `main` too.
- Write down what worked and what failed in the matching doc, without being asked.
- You probably can't hear audio. The owner checks sound by ear.
- Keep all the owner's own files in Downloads. Delete only copies you made, once posted or saved.
- Don't write that something is done until you have checked it.
- Don't make copies of a specific account's videos. Use the format, with our own idea and look.

## 7. This PC

- Windows with WSL. Blender 4.5 runs on the Windows side (RTX 4070 Ti SUPER): see any `run.sh` in
  `88chimes/lab/`. Use `~/rifeenv/bin/python` for audio, upscaling and slow motion.
- Secrets are in git-ignored `.env` files in `softspots/`, `samestreet/` and `88chimes/`. GitHub has its
  own copies. The Endless Place and never.places have no local `.env` here; they post through GitHub.
- AI images and video come from Google Flow in Chrome: `docs/google-flow.md`. Images are free, a 3 s clip
  costs 9 credits. Don't waste credits, but they are not the limit.
- Voice notes: the owner's Voice Bridge app. `python3 ~/.antigravity_wait_voice.py --channel "claude"`
  waits for the next note on Claude's channel; ask the owner which channel to use for you.
