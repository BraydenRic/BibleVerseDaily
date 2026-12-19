# Overnight V2 Perfection Recipes & GPU Blender Masterpieces (2026-12-18)

Recorded per standing rule (`CLAUDE.md`): exact repeatable settings, prompts, physics fixes, and QA lessons from the 2026-12-18 V2 Perfection overnight production run.

## 1. Google Flow `0-Credit` Native ASMR Audio & Animation Protocol
- **Settings → `Return silent videos` = OFF (`false`)**: unlocks full `48kHz` synchronized native ASMR audio (glass crunches `-0.2 dB`, heavy rain/thunder `0.0 dB`, crackling hearth `-1.4 dB`) at **`0 credits`** on `Veo 3.1 - Lite [Lower Priority]` (`4s`, `6s`, AND `8s`).
- **Zero-Failure Flow Animation Rule (`42/42` consecutive successes on 2026-12-18):**
  - Stay on Flow's **`Images`** filter tab while queueing animations so DOM tile refs never shift.
  - Pure native Browser MCP `click` + `type` ONLY (never synthetic JS `eval .click()` or `fill`).
  - Queue **2 animations per batch, spaced `15s` apart**, asserting `Generating will use 0 credits` before starting.
  - Download via `/edit/` top filmstrip (`Download media` -> `720p Original`, NEVER Flow's wormy 1080p upscale), then upscale locally via GPU RIFE v4.26 (`24→30fps`) + Real-ESRGAN `realesr-general-x4v3` (`1440×2560`).
  - **Mandatory 8-Frame QA Gate:** Extract a `4×2` 8-frame contact sheet (`fps=8/$dur`) + `volumedetect` for EVERY clip BEFORE keeping or upscaling it.

## 2. Pillar 1 — Macro Glass Cutting ASMR (`V2_GLASS_01–05`, `18s` each, `3` cuts/Reel, `0 cr`)
- **Fault Fixed (from V1 Proto 15):** Upright stemmed objects (e.g. strawberry) or prompts mentioning the knife touching the food caused Frame 0 to start pre-sliced OR caused blade-clipping / midair spiderweb cracks during the downward cut.
- **A/B Test Result (`Veo 3.1 - Lite [Lower Priority]` `0 cr` vs `Omni 1.2 Flash 720p` `18 cr`):** Free `Veo 3.1 - Lite [Lower Priority]` (`6s`) beat paid `Omni 1.2 Flash` cleanly — rock-steady locked macro camera (whereas Omni did an unwanted mid-clip jump-cut zoom-in!).
- **Winning Recipe (`15/15` QA-passed horizontal crystal cuts):**
  1. **Geometry Rule:** Always place a **100% WHOLE, UNCUT, HORIZONTAL** blown-glass log/loaf/bar/fruit lying horizontally across a warm golden oak cutting board against a dark matte black studio background.
  2. **Frame 0 Knife Rule:** Left matte-black nitrile gloved hand steadies the left end; right matte-black gloved hand holds a gleaming Japanese chef knife **poised 2 inches UP IN THE AIR directly above the right third**, blade edge pointing straight down — explicitly state *"Completely uncut whole glass [object], zero slices, zero cuts, zero cracks"*.
  3. **Animation Prompt (`6s`, `0 cr`):** *"Locked static macro studio camera with zero zoom and zero jump cuts. The black-gloved right hand smoothly lowers the silver Japanese chef knife straight down from above onto the right end of the intact [object], pressing cleanly and steadily all the way down to the oak wooden board. Loud crisp glass-crunching and crystalline slicing ASMR audio as the blade cuts cleanly through, separating a thick sparkling crystal slice that neatly tips flat onto the oak board beside the rest. Smooth natural real-time motion, zero midair cracks, zero music, pure loud macro glass-cutting ASMR sound."*
- **Builder:** `/home/lm1/88lab/overnight_v2/build_flow_v2_reels.py` (5 Reels × 3 QA'd cuts = 15 cuts: Sushi/Kiwi/Tuna, Dragonfruit/Mango/Watermelon, Volcanic Molten Obsidian/Matcha Cake/Honeycomb, Croissant/Butter/Cinnamon Swirl, Rainbow-Opal Prism/Sakura Swiss Roll/Pomegranate Terrine).

### 2b. V5 Stay-Upright Glass Cutting ASMR Perfection Recipe (2026-12-18 — `V5_GLASS_01–05`, `15.6–16.5s @ 1440p`, `Omni 1.2 Flash 720p 6s`, `18 cr/cut`)
Upgraded from V2 after finding that tipping slices flat caused volume-shrinking morphs, bulky 4-inch loaves made the blade stop halfway down, and single-pass `loudnorm` degraded AV sync:
1. **Sleek 2-Inch Horizontal Bar Rule (`Nano Banana 3 · 9:16 · 2K · High · x2 · 0 cr`):**
   - Always use a **sleek 2-inch-tall rectangular horizontal blown-glass bar** (NEVER bulky 4-inch bricks or rounded loaves — e.g. switching Volcanic Obsidian from a bulky rounded loaf to a sleek 2-inch rectangular bar fixed lava-collapse morphing instantly!).
   - **Frame 0 Air-Gap Rule:** Visually verify EVERY Frame-0 still BEFORE animating: the gleaming silver Japanese chef knife MUST hover cleanly **1–2 inches ABOVE** the 100% intact, mirror-smooth uncut bar (reject any still where the knife is already sunk into the glass or has a pre-cut slot).
2. **Zero-Phase-Over Vertical Cut Prompt (`Omni 1.2 Flash · 720p · 6s · 18 cr · Return silent videos = OFF`):**
   - **CRITICAL (updated 2026-12-18 after owner review):**
     1. NEVER tell Omni *"move to the right third"* when the blade sits near center in Frame 0 (causes sideways phase-over).
     2. NEVER tell Omni *"slides gently half an inch to the right as the knife lifts away"* (causes the right block to mysteriously teleport/glide 1–1.5 inches away leaving an unnatural empty gap without the knife pushing it!). Instead instruct the flat side of the blade to gently nudge a **tight, natural quarter-inch (`5mm`) seam**.
     3. Explicitly require **continuous crunching ASMR starting the EXACT instant the blade edge touches the top glass surface** (prevents silent-entry / single-late-pop audio like old `R4 V1 Rainbow Prism`!).
     > *"Locked static studio macro camera with zero zoom and zero movement. The black-gloved right hand immediately and smoothly lowers the gleaming silver Japanese chef knife STRAIGHT VERTICALLY DOWN directly at the exact position where the blade is already positioned in Frame 0, with zero sideways sliding or horizontal repositioning. The blade slices cleanly and steadily straight down through the sleek 2-inch blown-glass [material] bar until the entire cutting edge visibly rests flat on the golden oak cutting board. Loud, rich, continuous, dead-on synchronized macro glass-crunching and crystalline slicing ASMR audio begins the EXACT instant the blade edge touches the top glass surface and continues smoothly all the way down into a crisp oak board tap. At the bottom of the cut, the chef slightly tilts the flat side of the blade right to gently nudge the cut right block by ONLY a tight natural quarter-inch (5mm) seam — zero wide empty gap, and the right piece never slides on its own without the blade physically pushing it. The knife then lifts cleanly away. Both glass halves remain 100% solid, rigid, thick low horizontal crystal blocks of identical height and volume lying flat on the board — zero tipping upright on end, zero shrinking, zero melting, zero vanishing pieces, zero extra objects, zero music, pure continuous macro glass-cutting ASMR."*
   - Queue max **2 jobs per batch spaced `15s` apart** via pure native Browser MCP `click` + `type`, download **`720p Original`** only, and clean Windows `Downloads` to `0` leftovers.
3. **Mandatory `$0` 3-Layer QA Gate (`scripts/qa_full.py`) BEFORE Upscaling:**
   - Every raw cut MUST pass `~/rifeenv/bin/python scripts/qa_full.py <clip.mp4> --out <dir>` AND visual inspection of BOTH `anomalies_burst.png` AND `xray.jpg`:
     - Zero 41ms morphs/vanishing chunks/flickers in `anomalies_burst.png`.
     - Zero sideways blade phase-over, full blade-to-board contact, **tight natural blade-nudged gap (`~3–8mm`, never an unexplained wide gap)**, and conserved silhouette (`EdgeRatio ≈ 0.95–1.05`) in `xray.jpg`.
     - **Continuous audio (`active_audio_sec >= 0.45s`, ZERO `SPARSE_AUDIO` alert)** starting smoothly at top-surface entry (NOT silent cut + one late pop!).
     - Local GPU Oxford **`Synchformer` = `IN_SYNC`** (`p0 >= 0.70`, `|exp| <= 0.08s`).
4. **Static Linear-Gain Mastering + Clean Tail Trim (`build_v5_reels.py`):**
   - **NEVER** use single-pass dynamic `loudnorm=I=-15` on ASMR (it pumps `-45 dB` pre-cut silence and `Omni 1.2 Flash`'s occasional `5.5s` end-of-clip pops up by `+30 dB` and hurts AV sync!).
   - Use **constant static linear gain** targeting `-2.2 dBFS` active crunch peak (capped at `+10 dB` max boost) + gentle soft-clip above `0.82` + `30ms/60ms` boundary fades, and trim each 6s Omni clip cleanly at **`~5.20–5.40s`** right after the knife lifts off-screen (before any `5.5s` tail pop; keep `6.0s` only if real action like a knife tap happens at `5.5s`). Upscale locally via GPU RIFE v4.26 (`24→30fps`) + Real-ESRGAN `realesr-general-x4v3` (`1440×2560`).

## 3. Pillar 2 — Inside-the-Room Rainy Cozy Sanctuaries (`V2_LOFT_01–05`, `8s` loops, `0 cr`)
- **Fault Fixed (from V1 Proto 5):** Architectural cross-section / cutaway wording created dark outer margins making the room look like a "floating dollhouse box".
- **Winning Recipe (`5/5` QA-passed):**
  - Specify *"Hyper-vibrant ultra-detailed architectural interior photograph taken from an elevated inside-the-room perspective looking straight into a cozy luxury 2-story [setting]... Walls, ceiling, recessed warm golden LED cove lighting, stairs on the left wall, and plush living room foreground fill 100% of the frame edge-to-edge with zero exterior margins and zero floating borders."*
  - Animate `8s` (`0 cr`) specifying *"Heavy rain/snow strictly OUTSIDE behind the glass windows; completely dry cozy interior"*, keeping native `48kHz` rain, thunder, ocean hum, and fireplace crackle audio.

## 4. Pillar 3 — Original Cozy 2D Cartoon Storm Sanctuaries (`V2_TOON_01–05`, `7–8s`, `0 cr`)
- **Faults Fixed (from V1 Proto 6 & Tests):**
  1. Dropped the 1:1 sleeper train copy in favor of 5 original cozy worlds (Rooftop Hero Clubhouse + Emerald-Eyed Sorcerer, Retro Brass Submarine + Colossal Blinking Abyssal Leviathan, 1990s Attic Blanket Fort + Rooftop Giant on Skylight, Mountain Firetower + Blizzard Yeti, 1950s Midnight Diner + Emerald UFO Beam).
  2. Flow's third-party IP filter blocks copyrighted Marvel names AND direct trademark-replicating superhero outfits — use **100% original nostalgic 90s Saturday-morning cartoon ensembles** (passes Flow 100% cleanly & avoids copyright risk!).
  3. Explicitly instruct *"Rain falls strictly OUTSIDE behind the glass windowpanes; interior room air stays completely dry with zero rain streaks indoors; sleeping pets stay completely still in one spot (zero extra animals enter)"* — prevents indoor rain artifacts and phantom duplicate animals.
  4. Layered native `48kHz` storm/hearth audio with subtle `neverplaces/sounds/26-snowfall-oneheart.m4a` (`start=9.391s`, `vol=0.42`).

## 5. Pillar 4 — `@88chimes` Local GPU Blender Cycles Masterpieces (`1080×1920 @ 60fps`, `0 cr`)
All rendered locally on RTX 4070 Ti SUPER (Blender 4.5.5 Cycles OptiX + OIDN GPU):
1. **`88chimes/lab/double_2d/` (`35.0s @ 60fps`, `obsidian_gold`):** Honed obsidian + 18k champagne-gold chamfered ring, `1→128` glossy ceramic marbles, glowing Voronoi molten-gold cracks, 16-shard shatter + mastered chimes/marimba/celesta audio (`/home/lm1/88lab/double_2d/double_2d_FINAL.mp4`).
2. **`88chimes/lab/double_rings_2d/` (`38.0s @ 60fps`, `midnight_jewel`):** Brand-new escalating doubling sequel with **3 concentric shattering brushed-platinum rings** (`16` breaks Ring 1 → `64` breaks Ring 2 → `128` triggers final supernova shatter of Ring 3!) + cyan-to-orchid-to-pearl jewel marbles + 3-stage crystal celesta audio (`/home/lm1/88lab/double_rings_2d/double_rings_2d_FINAL.mp4`).
3. **`88chimes/lab/magnet_escalation_3d/` (`21.0s @ 60fps`, Sweep #19 `@kawaken_3dcg` style):** `50 → 250 → 1000 Magnet Power` — `968` glossy gunmetal-chrome spheres on a seamless curved warm caramel studio cyclorama (`166 → 602 → 968` lifted!) + crisp steel-bearing magnetic swarm foley.
   - **Cycles Fault Fixed:** `GeometryNodeMeshToPoints` produced diamond-shaped point-cloud shadow artifacts on metallic spheres under OptiX — switching to **`GeometryNodeInstanceOnPoints` with a real smooth `GeometryNodeMeshUVSphere`** eliminated all artifacts AND rendered in **`0.42s/frame` @ 48 spp!**
4. **`88chimes/lab/chains_escalation_3d/` (`21.0s @ 60fps`, Sweep #19 `@kawaken_3dcg` style):** `18 → 100 → 320 Solid 24k Gold Chains` pouring onto beveled procedural weathered rustic oak planks + synthesized gold-link clink foley.
   - **Physics Fault Fixed:** Blender Bullet headless `MESH` collision on tightly interlinked torus rings exploded links off-screen — replaced with a deterministic **3D Position-Based Dynamics (`sim.py`) interlinked chain + spatial-hash 3D pile-packing solver** (`pile_h = 0.075m → 0.164m → 0.250m`, `hits = 18 / 100 / 320`, `0.58s/frame` @ 48 spp!).
5. **`88chimes/lab/double_honest_2d/` (`22.2s @ 60fps`, owner-approved 2026-12-18 → queued as `88chimes/reels/29`):**
   - **100% Honest Physics:** `649/649` splits verified strictly on ring-wall contact (`r=1.0000`, `vn>=0.05`, zero fake cooldowns), slower dreamy gravity (`G=0.24`), **650 smaller jewel pearls (`r=0.036`)** packing **84.2% solid edge-to-edge all the way to the top rim** (no forced shatter).
   - **Clean Minimal Look & Sound:** ZERO wall-hit halos, ZERO border highlight/flash, ZERO `BALLS` counter (only `"Every bounce, it doubles"` fading out at `3.5s`), calm `-7.5 dBFS` minimalist ceramic pops (zero music).
   - **Blender WSL Fix:** Always stage scripts + `sim.npz` into local Windows `C:\Users\brays\AppData\Local\Temp\<job>\` and invoke `blender.exe ... < /dev/null` (`0.77s/f` on RTX 4070 Ti SUPER).

## 6. Bonus Pillar 5 — Proven Ultra-Futuristic Dreamcore Queue Top-Up (`V2_DREAMCORE_01–03`, `14.5s`, `0 cr`)
- 12 brand-new serene Year-2500 worlds (`Nano Banana 3` + `Veo 3.1 - Lite [Lower Priority] 4s`, Flow project `4d4223ca-4c75-4d63-a7e1-d332b8ef0bfa`) assembled on our exact millisecond-locked `main.m4a` 4-scene template `[0, 108, 217, 326, 435]` (`1440×2560 @ 30fps`) ready to top up `@the.endless.place` (`next empty slot: Dec 19 18:30 PT`) or `@near.unreal` upon user approval.
