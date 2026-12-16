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
