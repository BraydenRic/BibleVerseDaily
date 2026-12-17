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

## Approved Style Formula (LOCKED 2026-12-16 — Owner: *"Yes, this is it! Amazing!"*)
- **EXACT SAME smooth miniature-3D uniform dreamcore style as `@the.same.street`, pushed to wildly creative mega-scale buildings/structures** (NEVER realistic photos, NEVER resort architecture, NEVER non-`main` songs).
- **Flow settings (`0 cr` images):** `Nano Banana 3 · 9:16 · 2K · High · x2`, **`samestreet/brand/u-style.jpg` attached via `Search assets: u-style` on EVERY prompt**.
- **Exact prompt header:** `Uncanny dreamcore landscape, vertical 9:16. Everything is too perfect, too clean and too uniform, like a place from a dream. Smooth and soft, very slightly stylised like a pristine 3D render or a miniature model, with a tiny bit of fine leaf texture in the trees and grass, sharp and clean, no grain, no haze, no people, no text. Lighting: every lawn one single bright green, a vivid deep blue sky with a few smooth round cartoon-soft white clouds, crisp even midday light, soft clean shadows, saturated colours. Scene: <creative mega-scale building/structure concept>. Use the reference image ONLY for its visual style (rendering, smoothness, texture, colour saturation). Do NOT copy its composition, its street or its time of day: follow the scene and the lighting described here, with a completely new camera position.`
- **Audio:** Always `endlessplace/sounds/main.m4a` (`[3.622, 7.245, 10.879]`, `14.5s` animated; exact 21 melody cuts for 22-image beat-cuts).
- **Approved reference concepts (`v3` & `v4`, 2026-12-16):** 50-storey skyscraper of stacked pastel houses with lawn balconies piercing a cloud ring; extreme-wide aerial of thousands of pastel houses in concentric rings around a turquoise pond; floating square-lawn house sky-city connected by white ladders; mile-tall step-pyramid covered in thousands of pastel houses; sky-bridge of pastel houses over clouds; grid of identical green domes each topped with a pastel house; colossal pastel tower on hill.

## Production Pipeline & Queued Lineup (`01–20`, 2026-12-16 Overnight Sprint — CULLED to `02`)
- **Flow project (`/u/5/`, `fullstach@gmail.com`):** `Past The Hill` (`d3e762b0-b968-42c2-96d5-465c87e305fb`)
- **Two alternating max-quality (`1440×2560 @ 30fps`) formats:**
  1. **4-Shot Animated Skyward Meadows (`15` Reels):** `Nano Banana 3` (`0 cr`) or `Nano Banana 2.1` (`0 cr` + local Real-ESRGAN `architecture/sr_image.py` → `1520×2720`) → `Omni 1.2 Flash · 9:16 · 720p · 3s · x1` (`9 cr`/shot = **`36 cr`/Reel**) → local GPU `architecture/build_tour.py` (Real-ESRGAN `1440×2560` + RIFE v4.26 slow-mo lock to song cuts).
  2. **22-Image Melody Beat-Cuts (`5` Reels — `0 credits` each!):** 22 distinct emerald hilltop/cloud-staircase/moonlit-meadow stills → `samestreet/build_beats.py` locked to `endlessplace/sounds/main.m4a` exact 21 melody cuts (`zoom_per_second: 0.015`, `zoom_max: 0.025`, `1440×2560`).
- **Sound rotation:** `endlessplace/sounds/heavens.m4a` (`13.6s`), `endlessplace/sounds/main.m4a` (`14.5s`), `neverplaces/sounds/20-lagoon-hotel-pools.m4a` (`12.0s`), `neverplaces/sounds/26-snowfall-oneheart.m4a` (`13.9s`).
- **Queued `01–20` (10 Full Days, Dec 16–25 PT):**

| # | Slot (PT) | Format | Sound | Hook / Theme |
|---|---|---|---|---|
| 01 | Dec 16 11:30 | 4-shot Animated | Heavens (`13.6s`) | `would you climb it? ☁️` (skyward white spiral staircases & ridge portals) |
| 02 | Dec 16 17:30 | 22-img Beat-Cut (`0 cr`) | Main (`14.5s`) | `pick one hill to wake up on ☁️🌿` (sunlit emerald meadows & impossible hills) |
| 03 | Dec 17 11:30 | 4-shot Animated | Main (`14.5s`) | `pick one hill to stay on forever 🌿☁️` (endless rolling pastures & cloud bridges) |
| 04 | Dec 17 17:30 | 4-shot Animated | Lagoon (`12.0s`) | `would you cross to the other side? 🌿☁️` (ridge walkways & hilltop pavilions) |
| 05 | Dec 18 11:30 | 4-shot Animated | Snowfall (`13.9s`) | `the hill after sunset 🌅🌙` (dusk silhouettes & glowing hilltop lanterns) |
| 06 | Dec 18 17:30 | 4-shot Animated | Heavens (`13.6s`) | `built on a hill nobody remembers 🏛️☁️` (solitary marble domes & white arches) |
| 07 | Dec 19 11:30 | 4-shot Animated | Main (`14.5s`) | `golden hour above the clouds 🌅☁️` (amber sunlit ridges over cumulus seas) |
| 08 | Dec 19 17:30 | 4-shot Animated | Snowfall (`13.9s`) | `when the hills go quiet at 3am 🌙✨` (starlit hills & floating night beacons) |
| 09 | Dec 20 11:30 | 4-shot Animated | Heavens (`13.6s`) | `walk through the arch at the top of the hill 🏛️☁️` (hilltop white portals & sunlit grass) |
| 10 | Dec 20 17:30 | 22-img Beat-Cut (`0 cr`) | Main (`14.5s`) | `pick one hill to stay on forever ☁️🌿` (daylight meadow landmarks & observatories) |
| 11 | Dec 21 11:30 | 4-shot Animated | Lagoon (`12.0s`) | `the hill you remember from childhood 🌿☁️` (lone oak, swing, breezy sunlit hilltop) |
| 12 | Dec 21 17:30 | 4-shot Animated | Main (`14.5s`) | `pastel twilight past the last hill 🌅☁️` (pink-blue twilight horizons & grass ridges) |
| 13 | Dec 22 11:30 | 4-shot Animated | Snowfall (`13.9s`) | `stairs to the moon after midnight 🌙✨` (moonlit staircases & starry sky meadows) |
| 14 | Dec 22 17:30 | 22-img Beat-Cut (`0 cr`) | Main (`14.5s`) | `which door would you open at 3am? 🚪🌙` (twilight & moonlit hilltop doors) |
| 15 | Dec 23 11:30 | 4-shot Animated | Lagoon (`12.0s`) | `cross the bridge above the clouds ☁️🌿` (cloud bridge, hilltop gate, stone stairs) |
| 16 | Dec 23 17:30 | 22-img Beat-Cut (`0 cr`) | Main (`14.5s`) | `pick one hill to explore all afternoon ☁️🌿` (22 NB2.1+SR sunlit emerald hilltop relics) |
| 17 | Dec 24 11:30 | 4-shot Animated | Main (`14.5s`) | `floating over a hill nobody can find ☁️✨` (floating meadow island, marble temple, grass spiral) |
| 18 | Dec 24 17:30 | 4-shot Animated | Heavens (`13.6s`) | `sunset from the quietest hill 🌅☁️` (amber hill bench, golden arch, clouds below ridge) |
| 19 | Dec 25 11:30 | 4-shot Animated | Snowfall (`13.9s`) | `lantern stairs all the way to the moon 🌙✨` (lantern staircase, glowing hill gazebo, full moon) |
| 20 | Dec 25 17:30 | 22-img Beat-Cut (`0 cr`) | Main (`14.5s`) | `when the hills glow after midnight 🌙✨` (22 NB2.1+SR sunset-to-starlight meadows) |
