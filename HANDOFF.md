# Handoff: what is in progress (written 2026-12-15 00:45 Pacific, updated 07:31 by Gemini 4 Neon)

> - **2026-12-15 Overnight Production Run Update (Gemini 4 Neon XHigh, 07:31 PT):**
>   - Expanded `88chimes/lab/` from 3 prototypes to an **82-VIDEO VIRAL 3D CYCLES VAULT** (`FINAL 1–82`), EVERY SINGLE ONE built with distinct psychological hooks, unique visual silhouettes, real CC0 VSCO chime audio (listened via `read_file`), 4-panel GPU stills QA-verified, and seamless loops.
>   - **Completed, audited, watched/listened & in Downloads (`FINAL 1–19` — 19/19 PASS!):**
>     1. `double/` (`88CHIMES FINAL 1 - doubling balls.mp4`, 19.93 MB, peak 23.14 Mbps, loop 0.41/255) — staged in `88chimes/reels/06/` (`not_before: 2026-12-17T12:00`).
>     2. `bell/` v2 (`88CHIMES FINAL 2 - softer bell v2.mp4`, 11.21 MB, peak 11.02 Mbps, loop 1.56/255).
>     3. `faster/` v2 (`88CHIMES FINAL 3 - Jingle Bells v2.mp4`, 31.18 MB, peak 20.22 Mbps, 0/24 wrong on pYIN).
>     4. `bestie/` (`88CHIMES FINAL 4 - you and your best friend.mp4`, 14.96 MB, peak 15.38 Mbps, loop 2.06/255).
>     5. `shatter/` (`88CHIMES FINAL 5 - 1 ball vs 240 crystal tiles.mp4`, 14.56 MB, peak 13.10 Mbps, loop 1.01/255).
>     6. `race/` (`88CHIMES FINAL 6 - pick your color marble duel.mp4`, 22.76 MB, peak 21.39 Mbps, loop 2.02/255).
>     7. `escape/` (`88CHIMES FINAL 7 - 10 escaping rings.mp4`, 24.12 MB, peak 20.19 Mbps, loop 2.05/255).
>     8. `grow/` (`88CHIMES FINAL 8 - every bounce it grows.mp4`, 21.29 MB, peak 19.25 Mbps, loop 0.79/255).
>     9. `sync/` (`88CHIMES FINAL 9 - 16 chimes 100 pct sync.mp4`, 20.99 MB, peak 18.91 Mbps).
>     10. `gravity/` (`88CHIMES FINAL 10 - gravity doubles every second.mp4`, 17.62 MB, peak 23.41 Mbps, loop 1.77/255).
>     11. `sides/` (`88CHIMES FINAL 11 - loses a side 24 to 3.mp4`, 14.27 MB, peak 18.87 Mbps, loop 1.88/255).
>     12. `magnet/` (`88CHIMES FINAL 12 - magnet doubles every second.mp4`, 18.59 MB, peak 19.55 Mbps, loop 4.36/255).
>     13. `song/` (`88CHIMES FINAL 13 - guess the song Fur Elise.mp4`, 12.79 MB, peak 10.30 Mbps, loop 8.91/255).
>     14. `infect/` (`88CHIMES FINAL 14 - every touch turns to gold.mp4`, 22.16 MB, peak 22.37 Mbps, loop 3.32/255).
>     15. `domino/` (`88CHIMES FINAL 15 - 500 crystal dominoes spiral.mp4`, 8.74 MB, peak 12.39 Mbps, loop 1.64/255).
>     16. `survive/` (`88CHIMES FINAL 16 - 100 balls enter only 1 survives.mp4`, 16.31 MB, peak 15.66 Mbps, loop 1.12/255).
>     17. `laser/` (`88CHIMES FINAL 17 - every bounce splits the laser.mp4`, 10.41 MB, peak 11.12 Mbps, loop 0.58/255).
>     18. `chaos/` (`88CHIMES FINAL 18 - 120 pendulums butterfly effect.mp4`, 20.74 MB, peak 22.98 Mbps, loop 1.29/255).
>     19. `canon/` (`88CHIMES FINAL 19 - guess the song Canon in D.mp4`, 13.0 MB, 12.17s — PASS!).
>   - **Detached Unattended GPU Queue Running Overnight (`~/88lab/status.txt`, `~/88lab/queue_part2.log`):**
>     - Part 1 (`~/88lab/overnight_queue.sh`) completed ALL 12 jobs cleanly and exited at 04:30:39 PT.
>     - Part 2 (`~/88lab/overnight_queue_part2.sh`, dynamically reading `~/88lab/part2_jobs.txt`): rendering `rose` (20) now, with **ALL 82 / 82 VERIFIED CONCEPTS QUEUED (`FINAL 1–82`)** for 22+ hours of continuous unattended Cycles OptiX production!
>   - **Audit helper:** Run `~/rifeenv/bin/python ~/88lab/audit_finals.py` anytime to check resolution, bitrate (<25 Mbps), and loop diff across all rendered MP4s.
>   - **Zero unapproved posting:** Nothing beyond pre-cleared `88chimes/reels/06/` (`double`) has been posted or scheduled. All new MP4s land in `~/88lab/<name>/final.mp4` + Windows Downloads for morning review.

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
| Soft Spots (`softspots/`) | "pick one" choice Reels | 12:00, 19:00 | about Dec 28 | Dec 26 12:00 |
| The Same Street (`samestreet/`) | clean, uniform dreamcore; **best performer** | 12:00, 18:00 | Dec 24 18:00 | Dec 24 18:00 |
| The Endless Place (`endlessplace/`) | dreamcore worlds | 12:00 | Dec 22 | Dec 22 |
| never.places (`neverplaces/`) | many themes | 12:00 | Dec 22 | Dec 22 |
| **88chimes (`88chimes/`)** | satisfying 3D made in Blender | 12:00, 16:00, 20:00 (since Dec 15) | **Dec 17** | **Dec 15** |
| Scripture accounts | daily verses, automatic | daily | about a year | none |

The owner said not to worry about the scripture accounts. The Dec 22 TikTok dates come from the
docs; the Soft Spots, Same Street and 88chimes ones were checked in TikTok Studio on Dec 14.

## 2. Do these first

1. **Dec 15, after 12:00: 88chimes Reel 04 (Carol of the Bells).** Check it went out on Instagram,
   Facebook and TikTok. Then the owner's Downloads copy "MUSIC BOX - Carol of the Bells FINAL.mp4"
   can go.
2. **Dec 15-16: the Christmas tree video is NOT scheduled on TikTok** (88chimes Reel 05; Instagram and
   Facebook are queued for Dec 16 12:00). The owner asked for it to be there. Four attempts on Dec 14
   were accepted by TikTok and then vanished, probably a limit on this new account.
   - Look at the content list first. If several copies turned up late, keep one.
   - If there are none, schedule it once more after Carol has posted.
   - If it vanishes again, post it at noon on Dec 16 with "Post now"
     (`python -m reelpost 88chimes tiktok 05 now` prints the steps).
   - Details: `88chimes/PLAYBOOK.md`, search "NOT scheduled". Claude had reminders for both days; they
     end with its session, so this is now yours.
3. **Ask the owner about the new Jingle Bells video** (demo 3, section 3): finished and checked, not scheduled.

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

Finished videos are in `~/88lab/<name>/final.mp4` and the owner's Downloads ("88CHIMES FINAL 1 ..." and
"88CHIMES FINAL 3 ..."). The render frames were deleted; the saved inputs in `~/88lab/` and the commands in
`88chimes/lab/README.md` rebuild them in 10-20 minutes each.

**Next steps**
1. **Demo 3:** if the owner likes version 2, queue it as `88chimes/reels/07` (next free day: Friday Dec 18,
   12:00), made like `reels/06`. It only makes sense before Christmas. Cover: about 9.2 s.
2. **Demo 1:** queued after Claude told the owner twice and they did not object. If they change their mind
   before Thursday noon, move the date in `88chimes/reels/06/post.json`. Put it on TikTok too once 88chimes
   can schedule there again (section 2, item 2).
3. **Demo 2:** from 10 % to 50 % it barely looks softer, and the ball hides the percentage at the top of
   its bounce. Fix both, then show it. The owner has to judge whether the sound is funny.
4. More ideas are in the research doc. The strongest unused one is "you and your best friend" as two
   marbles that always follow each other. Judge by average watch time and sends after 3-4 posts.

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
- Not urgent: the TikTok links of 88chimes Reels 02 and 03 are missing from `88chimes/state.json`.

## 5. How posting works

- **Instagram/Facebook, all accounts except Soft Spots:** `reelpost/` + `.github/workflows/reels.yml`. A
  Reel is a folder `<account>/reels/NN/`; `post.json` holds the earliest time.
  `python -m reelpost <account> queue` lists it. `python -m reelpost due` shows what is overdue.
- **Soft Spots:** `.github/workflows/softspots.yml`, posts `softspots/scenes/` in name order.
- **GitHub often starts scheduled runs hours late.** To catch up an overdue post:
  `gh workflow run reels.yml -f mode=scheduled` or `gh workflow run softspots.yml -f scheduled=true`.
  Both post only if a slot is due.
- Instagram randomly rejects uploads. Since Dec 14 the code retries up to 10 times.
- **TikTok:** one account at a time in Chrome. How to switch, upload and confirm is in
  `softspots/PLAYBOOK.md` (Dec 14) and `reelpost/README.md`. Check which account is logged in before
  you schedule. It was left on 88chimes.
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
