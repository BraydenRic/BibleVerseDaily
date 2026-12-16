# Feral Footwork playbook (@feral.footwork)

Rebranded **2026-12-15 night** from `bibleatnoon` (IG ID `17841458868136012`; old scripture posting disabled in `accounts/christianity.json`, weekly token refresh still active via `refresh-token.yml`).

## Brand & Creative Lane (Animal Dancing #1 — Street / Hype)
- **Handle:** `@feral.footwork` | **Display Name:** `Feral Footwork`
- **Bio:** `untrained. still on beat. 🐾`
- **Avatar:** `feralfootwork/brand/profile.jpg` (fluffy tuxedo cat in tiny oval sunglasses hitting a hip-hop freeze on a sunlit urban crosswalk)
- **Lane:** High-energy viral human street, hip-hop, gym, parking-lot, living-room, and club dance videos where the human dancer is replaced with an expressive hyper-real animal via Google Flow (cats, dogs, raccoons, bears, gorillas, huskies, foxes). Crisp, authentic real-world phone-cam / street lighting — NOT glossy CGI, NOT corny meme borders.
- **Distinct from `@offbeat.zoo`:** `@feral.footwork` owns **high-energy / street / hype** solo & crew choreography; `@offbeat.zoo` owns **deadpan / absurd / smooth exotic** animals. Never cross-post the same video across both accounts.
- **Captions:** Short, dry, witty one-liners (e.g. `untrained, still on beat 🐾`, `he did not have to go that hard 🐾`, `nobody taught him this`). Keep tags minimal or none.

## Posting & Automation
- **Platforms:** Instagram only (user opted out of TikTok/Facebook for the 3 repurposed scripture accounts).
- **Schedule:** **2×/day** at **`10:30` and `16:30` America/Los_Angeles** (staggered from all other accounts).
- **Auth:** `instagram_login` (`graph.instagram.com/v26.0`, reusing `IG_USER_ID_CHRISTIANITY` + `IG_ACCESS_TOKEN_CHRISTIANITY`, refreshed every Monday by `.github/workflows/refresh-token.yml`).
- **How to queue a Reel:**
  1. Put `reel.mp4` (H.264, AAC 48 kHz, under 25 Mbps peak, 9:16 1440×2560 or 1080×1920) into `feralfootwork/reels/NN/` (`01`, `02`, `03`, ...).
  2. Optional: `caption.txt` (overrides default caption), `cover.jpg` (9:16 JPEG under 8 MB), `post.json` (`{"not_before": "2026-12-16T10:30"}` to pin an exact slot).
  3. Commit and push to `main` (**required** before posting because `instagram_login` serves the video via GitHub raw URL).
  4. Verify with `python3 -m reelpost feralfootwork queue` and `python3 -m pytest -q reelpost`.
  5. Optional dry run: `gh workflow run reels.yml -f account=feralfootwork -f mode=check`.
