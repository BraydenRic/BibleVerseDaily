# House tour (still camera), proven template

First Reel: **never.places 09 "would you live here? 💧"** (moody jungle
waterfall villa), approved by the user 2026-12-10 ("Yeah I like this
niceee"). Scheduled Tue Dec 15 12:00 on all three (user: "yeah schedule it for dec 15"). Source files:
`architecture/tours/01-waterfall-villa/`. The format may later get its own
account (`docs/growth-plan.md`, AI architecture / house tours).

**What it is:** one ultra-realistic, impossible house per Reel, shown room by
room. Every shot is a **locked-off tripod shot**: the camera never moves; only
real things move (a waterfall, mist, leaves, a curtain). A cut to the next
room lands on each beat of the song. It should look like a real listing video
of a real house ("wait, is this real?").

User decisions (2026-12-10):
- One building per Reel as a tour, not a mix of different places.
- **Completely still camera, only the scene animated** (no pans, tilts,
  push-ins).
- Ultra realistic. **Water only ever outside the glass**: the user spotted
  "flowing water indoors on the ground" in v1.
- Song: **"snowfall" (Øneheart × reidenshi)**, picked over "Peace"
  (predmet_ai). Calm and moody, it suits misty, overcast houses. For bright
  houses use "golden hour" piano; for futuristic ones "Cornfield Chase" (the
  sound bank in `docs/style-library.md`).

## Recipe

### 1. Song and cuts (fixed for this template)

`neverplaces/sounds/26-snowfall-oneheart.m4a`. The song starts at the drop at
**11.935 s**. A deep hit follows every ~2.52 s (4 beats at 94 BPM). **Cuts at
14.454, 16.974, 19.505, 22.036, 24.555; end 27.098.** That gives **6 rooms of
~2.52 s, 15.2 s total.** Every new house reuses these exact numbers (copy
`tour-snowfall.json`, change only the clips).

### 2. Images (free): the outside first, then the rooms

- Model: **Nano Banana 3** (newest; rule). The villa used **Nano Banana Pro**
  because NB3 hit its daily limit after ~33 prompts. Pro is in the menu until
  Dec 22, has its own limit and outputs 768×1376. Settings: Image, 9:16, x2.
- Shot list (6): **outside** (hero view), **entrance**, **living room**,
  **bedroom**, **bathroom**, **the signature spot** (pool deck, roof, etc.).
  Put the most striking image first: it's the hook and the cover.
- Prompt header, every image:
  > Real estate listing photo of a real house, taken with a full-frame camera
  > and a wide-angle lens, vertical 9:16, true-to-life colours, slight lens
  > distortion at the edges, real materials with small imperfections
  > (water stains and moss on the concrete, wet stone), lived-in, not glossy,
  > not a 3D render, not CGI, no people, no text. Looks like a real photo of a
  > real house that went viral.
- Then describe the house in one sentence of fixed materials (villa: "a
  modern three-storey villa of board-formed grey concrete, dark teak wood and
  floor-to-ceiling glass, built into a mossy jungle cliff so that a huge
  waterfall pours over its flat roof …"), the camera position and the light.
- **Consistency:** make the outside first, rename it in Flow (edit page →
  "Editable text" → name → Enter, wait 6 s, check after a reload), then attach
  it as the ingredient for every room ("Add ingredients to the prompt box" →
  search the name → click the option **once**; check that one img is in the
  prompt bar). The ingredient **drops off after every submit**: re-attach it
  each time. Room prompt: header + "Use the reference image only for the
  house's materials (…), the jungle around it and its waterfall; this photo
  is taken in another part of the same house." + the room.
- **Realism rules:** add lived-in props (open book, mug and glasses,
  crumpled throw, towel on the tub's edge, rumpled bed). **Never write
  "rippling light", "watery light", "wet" or "reflective" for indoor
  floors**: v1's living room had caustic ripples on a shiny floor, and the
  video turned them into water flowing across the room. Write instead: "a
  thick wool rug on a dry matte concrete floor … soft even daylight.
  Everything inside the room is completely dry: no water, puddles,
  reflections or light ripples on the floor, rug or furniture."
- Exact prompts: `architecture/explore/2026-12-10-house-tour-waterfall-villa/prompts.json`.
- Show the images to the user before video when the house is a new kind of
  place.

### 3. Clips (credits)

- Rename each picked image (`vt2-entrance` … `vt6-deck`). The grid order
  shifts, so match tiles to your picks by file size (fetch `img.src` with
  `=s512-rw` → `=s0`, keep `?authuser=5`).
- Settings: **Video → Frames** (it jumps back to Ingredients after any image
  made with a reference), 9:16, Omni 1.2 Flash, 720p, x1, **Length 3 s = 9
  credits** (2.52 s slot + 0.15 s start offset). Clicking the Length slider
  jumped it to 8 s: use ArrowLeft until it reads "3 Sec … 9 credits".
  **One house = 6 × 9 = 54 credits.**
- Start frame: `Start` → search the name → option. Prompt:
  > Locked-off tripod shot: the camera does not move at all, no zoom, no pan,
  > no drift. [only the real motion: "The waterfall pours steadily off the
  > roof into the plunge pool, mist drifts slowly through the jungle, palm and
  > fern leaves sway gently …"]. The house, furniture and walls stay perfectly
  > still and solid. Realistic, real-time speed, like real video footage. No
  > cuts, no text, no people.
  
  Indoors, add: "Inside, the room is completely still and dry … no water,
  no reflections and no light ripples inside the room."
- Result for the villa: **zero camera drift in all clips** (phase correlation
  of the first vs. last frame: 0.0 px).
- Download: Download media → **720p Original size** (superseded 2026-12-11: Flow's 1080p upscale adds a wormy texture; `build_tour.py` upscales the 720p original with Real-ESRGAN to 1440x2560 itself, see `docs/google-flow.md`). (Before that: For all 7 villa clips Flow
  delivered the 720p original (the upscale never finished). The build scales
  720p to 1080×1920 with lanczos, and it looks fine on a phone.)

### 4. Build and check

```
python architecture/build_tour.py architecture/tours/<NN-name>/tour-snowfall.json
```
- Match the downloaded clips to rooms by first frame (mean grey difference
  of a 54×96 thumbnail vs. each image: right ≈ 4, others ≥ 27). Save them as
  `clip1.mp4` … `clip6.mp4` in room order.
- Checks: `python neverplaces/tools/cutcheck.py reel.mp4 out.png` (cuts
  within 0.04 s of the hits), loudness −16.6 LUFS (the builder levels it),
  and look at frames from each clip: camera still, nothing indoors moving.
- Post: copy the result to `neverplaces/reels/NN/reel.mp4` with
  `caption.txt`, `post.json` (`{"not_before": "YYYY-MM-DDT12:00"}`) and
  `cover.jpg` (the outside image, 1080×1920). Push, then schedule TikTok with
  `python -m reelpost neverplaces tiktok NN YYYY-MM-DDT12` (Chrome's TikTok
  must be logged in as never.places).

### Caption

"would you live here? 💧" + `#architecture #dreamhome #waterfall #housetour
#aiart`. Change the emoji and the third tag to the house's feature.

## Batch 2 (2026-12-10): 4 more tours for never.places Dec 16-21

User: "these sets are honestly really clean … make me all these four reels and
then we can look into songs after that … use the minimum number of seconds."
Cliff house (`architecture/tours/02-cliff-house/`), **vehicle tours** sleeper
train (`03-sleeper-train/`) and fjord yacht (`05-fjord-yacht/`), redwood
treehouse (`04-redwood-treehouse/`). Vehicles use the same method with the
header "Real travel photograph of a real luxury vehicle …"; for the train the
clip prompt says "The train is moving: outside the windows the snowy landscape
slides slowly past", and the camera still stays locked. 4 outside views x2,
then 20 rooms x2 with the outside view as the ingredient (Nano Banana Pro,
NB3 at its limit), every image passed. **24 clips × 3 s = 216 credits** (all
720p "Original size" downloads: quicker than waiting for 1080p, which kept
failing) **(2026-12-10: don't repeat this; download 1080p Upscaled one clip per page with a 45 s wait, which worked 12/12. The user found the 720p-based Reels soft. See `endlessplace/PLAYBOOK.md` → uniform dreamcore.)**; measured drift ≤ 0.9 px in every clip. Built on snowfall's cuts as
placeholders; the songs are to be picked with the user. Renaming tiles: match
picks by image file size (`fetch(img.src → =s0)`), then rename on the edit
page. Prompts: `architecture/tours/exteriors-02-05.json`,
`rooms-02-05.json`, `video-prompts-02-05.json`.

## Ideas for the next houses (new content, same song and cuts)

The cliff house with a pool waterfall, the treehouse mansion in the
redwoods, the sea-cave house, the underwater dome house, a house on a rock
pillar in the sea, a mountain house with a car gallery
(`architecture/explore/2026-12-10-examples/`). Keep each one moody to fit
snowfall. Bright golden-hour houses get "golden hour" piano and futuristic
ones "Cornfield Chase", as new templates.
