# past the hill playbook (@past.the.hill)

Rebranded **2026-12-15 night** from `gitaatnoon` (IG ID `17841415865939791`; old scripture posting disabled in `accounts/hinduism.json`, weekly token refresh still active via `refresh-token.yml`).

## Brand & Creative Lane (Dreamcore #2 — Sunlit Skyward Meadows & Solitary Horizons)
- **Handle:** `@past.the.hill` | **Display Name:** `past the hill`
- **Bio:** `somewhere past the last hill ☁️`
- **Avatar:** `pastthehill/brand/profile.jpg` (solitary pure-white spiral staircase rising off a lush sunlit green hill into sculpted cumulus clouds against a vivid blue sky)
- **Visual Blueprint (distinct cousin of `@the.same.street`, NOT a duplicate):**
  - `@the.same.street` owns **uniform suburban streets & identical rows of houses**.
  - `@never.places` owns **sunlit liminal waters, turquoise infinity pools & glass coastal horizons**.
  - **`@past.the.hill`** owns **open sunlit emerald hills, cliffside meadows, and solitary impossible landmarks reaching into towering summer clouds** — floating white staircases, lone doors on green ridges, endless cloud-bridges, isolated pastel observatories, giant wind-swept grass plateaus in razor-sharp HD daylight.
  - Follow the **max-quality pipeline** in `samestreet/PLAYBOOK.md` (720p Original downloads from Flow → Real-ESRGAN 1440×2560 upscale + RIFE v4.26 slow-mo, or native 1440×2560 beat-cut stills; open with a sendable/curiosity question hook like `"would you climb it?"` or `"pick one hill to stay on forever"`).

## Posting & Automation
- **Platforms:** Instagram only (user opted out of TikTok/Facebook for the 3 repurposed scripture accounts).
- **Schedule:** **2×/day** at **`11:30` and `17:30` America/Los_Angeles** (staggered from all other accounts).
- **Auth:** `instagram_login` (`graph.instagram.com/v26.0`, reusing `IG_USER_ID_HINDUISM` + `IG_ACCESS_TOKEN_HINDUISM`, refreshed every Monday by `.github/workflows/refresh-token.yml`).
- **How to queue a Reel:**
  1. Put `reel.mp4` (H.264, AAC 48 kHz, under 25 Mbps peak, 1440×2560) into `pastthehill/reels/NN/` (`01`, `02`, `03`, ...).
  2. Optional: `caption.txt`, `cover.jpg` (9:16 JPEG under 8 MB), `post.json` (`{"not_before": "2026-12-16T11:30"}`).
  3. Commit and push to `main` (required before posting so `video_url` is live on GitHub raw).
  4. Verify with `python3 -m reelpost pastthehill queue` and `python3 -m pytest -q reelpost`.
  5. Optional dry run: `gh workflow run reels.yml -f account=pastthehill -f mode=check`.
