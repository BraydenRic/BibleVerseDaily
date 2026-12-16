# Handoff: what is in progress (updated 2026-12-16 afternoon Pacific)

> **⚠️ 2026-12-16 META SECURITY INCIDENT — POSTING PAUSED (`reels.yml` & `softspots.yml` DISABLED):**
> - **Both `.github/workflows/reels.yml` and `.github/workflows/softspots.yml` are DISABLED on GitHub** (disabled `2026-12-16 ~13:08 PT`). **Do NOT re-enable until the owner says so** and the token/cooldown checklist below is completed.
> - **What happened (`2026-12-16` morning PT, between `06:21` and `10:35 PT`):** After the Dec 15 late-night automated Chrome session rebranded 4 linked accounts and bulk-deleted **172 Reels** (`feral.footwork` 53, `offbeat.zoo` 53, `past.the.hill` 57, `never.places` 9), Meta's automated fraud/compromise protection (`Prohibited Commercial Practices` / account-flipping detector):
>   1. **Split all 9 profiles** (the owner's personal account + all 8 content accounts) out of the shared Accounts Center into **separate standalone Meta accounts**.
>   2. **Security-locked `@feral.footwork` and `@past.the.hill`** (*"suspicious activity, locked to keep it safe"* — email verification + password reset required). All accounts were unlocked by the owner on Dec 16 afternoon.
>   3. **Put a 30-day messaging restriction (ends `2027-01-15`) on `@never.places`** under *"prohibited commercial practices"* (*"deceive others to take their money, property, or personal information"*), which **spilled over to the owner's personal main account** because `@never.places` was linked in Accounts Center.
>   4. **Invalidated OAuth tokens** (`code 190`: *"Facebook has changed the session for security reasons"* confirmed on `@feral.footwork` in [Run `49871750118`](https://github.com/BraydenRic/BibleVerseDaily/actions/runs/49871750118) at `10:35 PT`).
> - **Current status (`2026-12-16` ~14:55 PT):**
>   - **Restriction LIFTED (`~14:52 PT`):** All accounts are unlocked in **separate standalone Meta accounts** (**NEVER re-link them** to each other or to the owner's personal Accounts Center), and the ID-verified review on `@never.places` **PASSED** (~30 min after submission), lifting the restriction!
>   - **Facebook checkpoint blocking all 5 `FB_PAGE_TOKEN`s (verified live `14:54 PT`):** Read-only checks on `endlessplace` / `neverplaces` Page tokens and `FB_USER_TOKEN` returned `code 190`: *"You cannot access the app till you log in to www.facebook.com and follow the instructions given."* Owner must log into `https://www.facebook.com/` (in a normal browser/phone, not automated Chrome) and clear the checkpoint first, then re-verify the 5 Page tokens (`softspots3`, `endlessplace`, `neverplaces`, `samestreet`, `88chimes`). If Facebook doesn't require a password change, existing Page tokens may resume automatically; if a Facebook password reset is required, regenerate one `FB_USER_TOKEN` (`Soft Spots Poser`) and run `connect` + `push-secrets` for each Page account.
>   - **Dead `instagram_login` secrets (must be re-minted before enabling):** `IG_ACCESS_TOKEN_CHRISTIANITY` (`@feral.footwork`), `IG_ACCESS_TOKEN_HINDUISM` (`@past.the.hill`), and verify/re-mint `IG_ACCESS_TOKEN_ISLAM` (`@offbeat.zoo`) — password resets revoke all Instagram Login tokens. Replace or pause before **Monday Dec 21** so `refresh-token.yml` doesn't fail on dead tokens.
>   - **Before re-enabling `reels.yml` / `softspots.yml`:** (1) Clear the `facebook.com` checkpoint and re-verify `FB_PAGE_TOKEN`s (and `Never Places` Page ↔ IG link); (2) temporarily set `"enabled": false` on any `instagram_login` account whose fresh token isn't saved yet; (3) stage accounts back on cleanly once tokens test green.
>   - **TikTok & Buffer (`@88chimes`) are unaffected** (separate from Meta); pre-scheduled TikToks keep posting normally.

> **2026-12-16 Overnight Production Sprint COMPLETE — FULL WORK-LAPTOP GUIDE IN `OVERNIGHT_HANDOFF.md` (see also `REBRAND_HANDOFF.md`):**
> - **80 Brand-New Max-Quality (`1440×2560`, Real-ESRGAN + RIFE v4.26) Reels Built, QA'd & Queued (`20` per account = 10 FULL DAYS, Dec 16–25 PT):**
>   1. **`@feral.footwork`** (`feralfootwork/reels/01..20`, ex-`bibleatnoon`): **Animal Dancing #1** (street/hype), `10:30 / 16:30 PT` (IG-only via `instagram_login`) — **20 ready through Dec 25 16:30 PT**.
>   2. **`@offbeat.zoo`** (`offbeatzoo/reels/01..20`, ex-`quranatnoon`): **Animal Dancing #2** (deadpan/smooth/exotic + 2 AM flash), `13:00 / 19:30 PT` (IG-only via `instagram_login`) — **20 ready through Dec 25 19:30 PT**.
>   3. **`@never.places`** (`neverplaces/reels/10..29`, handle kept): **Dreamcore #1** (sunlit liminal waters & glass horizons), `11:00 / 17:00 PT` (IG + FB Page) — **20 ready through Dec 25 17:00 PT** (`15` animated + `5` beat-cut).
>   4. **`@past.the.hill`** (`pastthehill/reels/01..20`, ex-`gitaatnoon`): **Dreamcore #2** (sunlit skyward meadows & solitary horizons), `11:30 / 17:30 PT` (IG-only via `instagram_login`) — **20 ready through Dec 25 17:30 PT** (`15` animated + `5` beat-cut).
> - **Flow Credit Spend:** **`2,745 / 3,000` credits** (`24,362` → **`21,617`** live verified in Chrome; `255 cr` under cap).
> - **Old scripture posting disabled** (`accounts/{christianity,islam,hinduism}.json` set to `"enabled": false`); weekly token refresh (`refresh-token.yml`) stays active so `IG_ACCESS_TOKEN_*` tokens never expire.
> - **ALL active accounts post ≥ 2×/day** (staggered across the day): `@the.endless.place` runs through **Dec 19 12:30 PT** (`7` ready, `10–16`); `@88chimes` IG/FB runs through **Dec 23 12:00 PT** (`22` ready, `07–28`) with TikTok Buffer Free (`07–16`) through **Dec 19 12:00 PT** (top up `17–28` Dec 17–19).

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
| The Endless Place (`endlessplace/`) | dreamcore worlds | **12:30, 18:30** | **Dec 19 12:30** (`7` ready) | Dec 22 (1×/day) |
| **88chimes (`88chimes/`)** | satisfying 3D + Elevated-2.5D Blender | 12:00, 16:00, 20:00 | **Dec 23 12:00 (`22` ready, `07–28`)** | **Dec 19 12:00 (`10/10` in Buffer, `07–16`)** |
| **Feral Footwork (`feralfootwork/`)** | Animal Dancing #1 (street/hype, ex-`bibleatnoon`) | **10:30, 16:30** | **Dec 25 16:30 (`20` ready, `01–20`)** | none |
| **Offbeat Zoo (`offbeatzoo/`)** | Animal Dancing #2 (deadpan/exotic, ex-`quranatnoon`) | **13:00, 19:30** | **Dec 25 19:30 (`20` ready, `01–20`)** | none |
| **never.places (`neverplaces/`)** | Dreamcore #1 (sunlit liminal waters) | **11:00, 17:00** | **Dec 25 17:00 (`20` ready, `10–29`)** | Dec 22 (pre-rebrand) |
| **past the hill (`pastthehill/`)** | Dreamcore #2 (sunlit skyward meadows, ex-`gitaatnoon`) | **11:30, 17:30** | **Dec 25 17:30 (`20` ready, `01–20`)** | none |
| Scripture (`dailyverse/`) | retired Dec 15 night (accounts rebranded above) | disabled | off (`refresh-token.yml` stays active) | none |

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
- Never connect these accounts to the owner's personal Instagram, and **never bundle multiple content accounts into one shared Meta Accounts Center** (keep every Instagram account in its own standalone Meta account with its own email/password; never create fake personal Facebook profiles — see `docs/growth-plan.md`, `2026-12-16`).
- **NEVER use Browser MCP / automated Chrome while logged into `instagram.com`, `facebook.com`, or `accountscenter.facebook.com`** (2026-12-16: bulk-deleting 172 Reels + rebranding 4 accounts in Chrome triggered Meta's account-flipping/compromise lock across all 9 profiles and a 30-day linked messaging restriction on the owner's personal account). Official APIs (`reelpost` / `softspots`) only for automated posting; manual phone app for profile edits; **logged-out only** (separate clean browser profile, light/slow) for any Instagram web research.
- **NEVER bulk-delete an account's grid or rebrand/rename established accounts overnight** — Meta's fraud AI flags mass grid wipes + sudden handle/avatar/bio swaps as *"Prohibited Commercial Practices"* (account flipping). If pivoting, start a fresh account or archive gradually by hand.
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
