# Offbeat Zoo Playbook (`@offbeat.zoo` — Satisfying Macro ASMR)

Rebranded **2026-12-15** from `quranatnoon` (IG ID `17841417122041875`; scripture posting disabled in `accounts/islam.json`, weekly token refresh stays active via `.github/workflows/refresh-token.yml`).
**Pivoted 2026-12-18** to **Satisfying Macro ASMR** (`"enabled": true`, **2×/day** at `13:00` and `19:30` PT).
> **Meta Anti-Hijack Safety Rule:** Leave `reels/01` and `reels/02` untouched on Instagram (never bulk-delete) and wait until **~Dec 30, 2026** (14-day cooldown since Dec 15) before renaming the handle to a dedicated ASMR brand name.

---

## Brand & Creative Pillars (Owner-Approved 2026-12-18)
1. **Pillar 1 — V5 Stay-Upright Glass Cutting ASMR (`15–16.5s`, `3` cuts/Reel, `1440×2560 @ 30fps`)** — **LOCKED & APPROVED (`03–07` queued!)**
2. **Pillar 2 — Red-Hot Glowing Metal Melting Through Crystal Ice (`15–16s`, `3` cuts/Reel, `1440×2560`)** — slower sink + realistic cooling shift (`white-orange → cherry-red → dark smoking charcoal steel`) + loud steam hiss & ice cracking ASMR.
3. **Pillar 3 — Obsidian Labyrinth Molten Metal Pours (`15–16s`, `3` cuts/Reel, `1440×2560`)** — molten gold/copper/silver pouring smoothly into carved dark basalt/obsidian mazes with loud sizzling pour ASMR.
4. **Pillar 4 — Impossible Crystal Ice & Honey Mechanical Keycaps (`15–16s`, `3` cuts/Reel, `1440×2560`)** — blank translucent ice/honey/sea-glass/obsidian keycaps pressed by brass stylus (zero text/letters on keys!) with crisp thocky crystal-click ASMR.

---

## Repeatable V5 Glass ASMR Recipe & Pitfall Checklist (Locked 2026-12-18)
- **Flow Project (`/u/5/`, `fullstach@gmail.com`):** `09b05b67-2faa-4f96-99cb-8a91042fb718` (Glass) & `ccc3dac1-4255-4ae4-a527-5f3a2b794e88` (New Satisfying ASMR).
- **Step 1 — Frame-0 Stills (`Nano Banana 3 · 9:16 · 2K · High · x2 · 0 credits`):**
  - Always generate a **sleek 2-inch-tall rectangular horizontal blown-glass bar** (never bulky 4-inch bricks or rounded loaves, which cause mid-cut stops and lava/volume collapse).
  - Visually verify EVERY still before animating: gleaming Japanese chef knife must hover cleanly **1–2 inches ABOVE** the 100% intact uncut bar (reject any pre-sliced slot or crack).
- **Step 2 — Animation (`Omni 1.2 Flash · 720p · 6s · 18 cr · Return silent videos = OFF`):**
  - Queue max **2 clips per batch spaced `15s` apart** using pure native Browser MCP `click` + `type` (never synthetic JS clicks).
  - Download **`720p Original`** only (never Flow's wormy 1080p upscale) and keep Windows `Downloads` at `0` leftovers.
  - **Prompt Rules (all 3 learned from real faults):**
    1. **Zero Sideways Phase-Over:** Instruct the blade to descend **STRAIGHT VERTICALLY DOWN** at the *exact* spot where it already sits in Frame 0 (never say "move to the right third" when Frame 0 sits near center).
    2. **Continuous Crunch from First Contact:** Explicitly state loud, continuous glass-crunching ASMR starts the *exact instant* the blade edge touches the top surface all the way into the oak board tap (prevents silent-entry / single-late-pop clips).
    3. **Tight Blade-Nudged Seam (~5mm):** Instruct the flat side of the blade to gently nudge the cut right block by **only ~5mm** before lifting (never say "slides gently half an inch as the knife lifts away", which creates an unnatural wide floating gap without the blade pushing it).
- **Step 3 — Mandatory `$0` 3-Layer QA Gate (`scripts/qa_full.py`) BEFORE Upscaling:**
  ```bash
  ~/rifeenv/bin/python scripts/qa_full.py <clip.mp4> --out <qa_dir>
  ```
  Inspect BOTH `anomalies_burst.png` AND `xray.jpg` with your own eyes:
  - `anomalies_burst.png`: zero 41ms morphs, vanishing chunks, or white top-face flickers.
  - `xray.jpg`: intact Frame 0 air gap, straight vertical cut to oak board, tight natural `~3–8mm` seam, conserved silhouette (`EdgeRatio ≈ 0.95–1.05`), zero `SPARSE_AUDIO` alert (`active_audio_sec >= 0.40s` preferred).
  - Local GPU Oxford **`Synchformer` (`qa_synchformer.py`)**: `IN_SYNC` (`p0 >= 0.70`, `|exp| <= 0.08s`).
- **Step 4 — Upscale & Audio Mastering (`/home/lm1/88lab/glass_v5_factory/build_v5_reels.py`):**
  - **NEVER** use single-pass dynamic `loudnorm=I=-15` on sparse ASMR (pumps `-45 dB` silence and Omni's `5.5s` end-of-clip ghost pops by `+30 dB` and hurts AV sync!).
  - Use **constant static linear gain** targeting `-2.2 dBFS` active peak (capped at `+10 dB` boost) + gentle soft-clip above `0.82` + `30ms/60ms` boundary fades, and trim each 6s clip cleanly at `5.20–5.40s` right after the knife leaves (excising Omni's `5.5s` ghost tail pops). Upscale via GPU RIFE v4.26 (`24→30fps`) + Real-ESRGAN `realesr-general-x4v3` (`1440×2560`).

---

## Posting & Active Queue (`2×/day` `13:00` & `19:30` PT, IG-only via `instagram_login`)
| # | Slot (PT) | Status | Concept |
|---|---|---|---|
| `01` | Dec 16 13:00 | Posted (kept) | Legacy animal dance (left untouched for Meta safety) |
| `02` | Dec 16 19:30 | Posted (kept) | Legacy animal dance (left untouched for Meta safety) |
| `03` | Dec 19 13:00 | **Queued** | `V5_GLASS_01` — Honey Mango · Ruby Watermelon · Amethyst Dragonfruit (`16.4s · 1440p`) |
| `04` | Dec 19 19:30 | **Queued** | `V5_GLASS_02` — Volcanic Obsidian · Sapphire Gold Lapis · Emerald Jade Geode (`15.7s · 1440p`) |
| `05` | Dec 20 13:00 | **Queued** | `V5_GLASS_03` — Salmon Avocado Sushi · Ruby Tuna Sashimi · Bioluminescent Coral (`15.8s · 1440p`) |
| `06` | Dec 20 19:30 | **Queued** | `V5_GLASS_04` — Rainbow-Opal Prism · Golden Honeycomb · Caramel Patisserie (`15.9s · 1440p`) |
| `07` | Dec 21 13:00 | **Queued** | `V5_GLASS_05` — Emerald Kiwi · Cosmic Nebula Galaxy · Sakura Strawberry Cake (`15.7s · 1440p`) |
