# Offbeat Zoo playbook (@offbeat.zoo)

Rebranded **2026-12-15 night** from `quranatnoon` (IG ID `17841417122041875`; old scripture posting disabled in `accounts/islam.json`, weekly token refresh still active via `refresh-token.yml`).

## Brand & Creative Lane (Animal Dancing #2 — Deadpan / Smooth / Exotic)
- **Handle:** `@offbeat.zoo` | **Display Name:** `Offbeat Zoo`
- **Bio:** `zero thoughts. immaculate timing. 🐧`
- **Avatar:** `offbeatzoo/brand/profile.jpg` (deadpan capybara wearing silver retro over-ear studio headphones against pastel sky blue)
- **Lane:** Viral smooth, deadpan, or synchronized duo dance trends where the human dancer(s) are replaced via Google Flow with absurdly calm or unexpected animals — capybaras, penguins, red pandas, ducks, frogs, otters, llamas, owls — keeping completely straight faces while executing razor-clean moves.
- **Distinct from `@feral.footwork`:** `@offbeat.zoo` leans into **dry comedy, smooth/groovy choreography, duos, and chill exotic animals**; `@feral.footwork` leans into **high-energy street/hype** dancers. Never cross-post the same video across both accounts.
- **Captions:** Short, deadpan one-liners (e.g. `zero thoughts, immaculate timing 🐧`, `straight face the whole time`, `bro moves better than me`).

## Posting & Automation
- **Platforms:** Instagram only (user opted out of TikTok/Facebook for the 3 repurposed scripture accounts).
- **Schedule:** **2×/day** at **`13:00` and `19:30` America/Los_Angeles** (staggered from all other accounts).
- **Auth:** `instagram_login` (`graph.instagram.com/v26.0`, reusing `IG_USER_ID_ISLAM` + `IG_ACCESS_TOKEN_ISLAM`, refreshed every Monday by `.github/workflows/refresh-token.yml`).
- **How to queue a Reel:**
  1. Put `reel.mp4` (H.264, AAC 48 kHz, under 25 Mbps peak, 9:16 1440×2560 or 1080×1920) into `offbeatzoo/reels/NN/` (`01`, `02`, `03`, ...).
  2. Optional: `caption.txt`, `cover.jpg` (9:16 JPEG under 8 MB), `post.json` (`{"not_before": "2026-12-16T13:00"}`).
  3. Commit and push to `main` (required before posting so `video_url` is live on GitHub raw).
  4. Verify with `python3 -m reelpost offbeatzoo queue` and `python3 -m pytest -q reelpost`.
  5. Optional dry run: `gh workflow run reels.yml -f account=offbeatzoo -f mode=check`.

## Production Pipeline & Lessons Learned (2026-12-16 Overnight Sprint)
- **Flow project (`/u/5/`, `fullstach@gmail.com`):** `Animal Dance Lab` (`1e10e7ca-356a-408f-b847-f32e9c297f8e`)
- **Style formula that crushes:** Deadpan, straight-faced exotic animals in mundane 2 AM fluorescent/flash locations (laundromats, convenience stores, subways, Ring porches, foggy parking lots, bars, wet piers) PLUS raw chaotic 2 AM night-flash comedy (shadow-boxing cats, sparring trash-can raccoons, upright highway kittens, shoebill storks, sheep in headlights).
- **Max-quality local finishing (`1440×2560 @ 30fps`):** Identical Real-ESRGAN `1440×2560` + RIFE v4.26 constant-tempo beat-lock (`0.94–1.06×`) pipeline as `feralfootwork/PLAYBOOK.md`, strictly keeping separate animal casts & scenes so zero videos cross-duplicate.

## Queued Lineup (`01–20`, Dec 16–25 PT — 10 Full Days)
| # | Slot (PT) | Concept | Mode | Audio |
|---|---|---|---|---|
| 01 | Dec 16 13:00 | Deadpan capybara in silver headphones in 2 AM laundromat | Direct | Rihanna — *Lovin'* |
| 02 | Dec 16 19:30 | Orange tabby cat shadow-boxing in rainy 2 AM strip-mall lot | Direct | Shadowbox beat |
| 03 | Dec 17 13:00 | 2 deadpan emperor penguins synced on wet 2 AM crosswalk | Direct | Diana Ross — *Upside Down* |
| 04 | Dec 17 19:30 | 2 tiny kittens sprinting upright on dark highway shoulder | Direct | Highway kittens beat |
| 05 | Dec 18 13:00 | Deadpan red panda grooving in 2 AM convenience store aisle | Direct | Jackson 5 — *ABC* |
| 06 | Dec 18 19:30 | Deadpan pigeon head-bobbing on floral armchair | Direct | *MAMA MA* slowed drop |
| 07 | Dec 19 13:00 | 3 mallard ducks lockstep sync on rain-wet night dock | Direct | Viral Swiss dance mix |
| 08 | Dec 19 19:30 | Deadpan barn owl hypnotic head-tilts on 2 AM porch rail | Direct | *7 Weeks & 3 Days* |
| 09 | Dec 20 13:00 | 2 deadpan river otters synced in 2 AM convenience store | Pexels duo transfer (15s) | Silk Sonic Intro |
| 10 | Dec 20 19:30 | Deadpan white llama staring into 2 AM Ring porch bulb | Direct | Maison Kitsune — *lonely* |
| 11 | Dec 21 13:00 | 2 raccoons intense sparring match next to backyard bins | Direct | Yuki Chiba — *Annyeonghaseyo* |
| 12 | Dec 21 19:30 | Massive deadpan shoebill stork in foggy wet 2 AM parking lot | Direct | *MAMA MA* slowed drop |
| 13 | Dec 22 13:00 | Deadpan pug in silver headphones on empty 2 AM subway | Direct | Rihanna — *Lovin'* |
| 14 | Dec 22 19:30 | 3 fluffy white sheep upright step-touch in car headlights | Direct | Viral 25.2M dance track |
| 15 | Dec 23 13:00 | Deadpan alpaca hitting sassy poses in 2 AM produce aisle | Pexels groove transfer | Diana Ross — *Upside Down* |
| 16 | Dec 23 19:30 | Chunky green tree frog upright grooving on 2 AM bar counter | Direct | Maison Kitsune — *lonely* |
| 17 | Dec 24 13:00 | Deadpan gray koala hugging wet 2 AM streetlamp pole swaying | Direct | Rihanna — *Lovin'* |
| 18 | Dec 24 19:30 | Deadpan spotted hyena two-stepping in 2 AM laundromat | Direct | Shadowbox beat |
| 19 | Dec 25 13:00 | 2 deadpan pink flamingos high-stepping outside neon motel | Direct | Viral 25.2M dance track |
| 20 | Dec 25 19:30 | Chubby harbor seal in silver headphones on wet 2 AM pier | Direct | *7 Weeks & 3 Days* |
