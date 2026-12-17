# Google Flow

Google's AI image and video studio at **https://flow.google.com**, used for
Soft Spots images and the planned dreamcore account's videos. Facts below
were checked in the user's account; re-check anything older than a few
weeks, since models and prices change. **Update this file when something
changes.**

## Plan and credits (checked 2026-12-06)

- Google AI Pro: **1,000 credits a month** (no rollover) plus **50 a day**.
  The balance shows under the account avatar ("837 Google Flow credits" on
  2026-12-06).
- **Images cost 0 credits.** The prompt bar says "Generating will use 0
  credits", and the balance stayed at 837 after generating 4.
- **Downloads in a bigger size are free:**
  - Images: Download media → **2K Upscaled** (1536×2752 for 9:16). 1K is the
    original size; 4K needs a higher plan.
  - Videos: generate at **720p**, then download upscaled to **1080p** for
    free. 4K needs a higher plan. (Superseded, see "Better still" below:
    the 720p original + Real-ESRGAN is now the default.) Earlier: 1080p download for
    anything posted (2026-12-10: the user saw the 720p-based Reels as "low
    definition"). It works one clip at a time: stay on the clip's page 45 s
    after clicking "1080p Upscaled" (method: `endlessplace/PLAYBOOK.md` →
    uniform dreamcore).
    **Better still (2026-12-11, tested on the.same.street Reel 01): download
    the 720p ORIGINAL and upscale it ourselves with Real-ESRGAN to
    1440x2560** (`architecture/sr_upscale.py`; tour.json `"sr": true,
    "size": [1440, 2560]`). Flow's own 1080p upscaler adds a wormy,
    fingerprint-like texture to roads, grass and the moon; Real-ESRGAN on
    the 720p original gives clean, smooth surfaces and sharp edges, and the
    720p download is instant (the 1080p one often fails). Instagram keeps
    up to 1440p.

## Buying more credits (checked 2026-12-07, US prices)

- **Plans** (one.google.com/about/google-ai-plans): AI Plus $4.99 (200 Flow
  credits/mo), **AI Pro $19.99 (1,000/mo, the user's plan)**, **AI Ultra 5x
  $99.99 (10,000/mo, plus 4K image/video upscaling)**, AI Ultra 20x $199.99
  (25,000/mo). Plan credits reset monthly with no rollover. Ultra replaces
  Pro, so Ultra 5x is about $80 more a month than now.
- **AI credit packs** (one.google.com/ai/credits; Pro and Ultra only):
  2,500 for $24.99, 5,000 for $49.99, 20,000 for $199.99. **Valid for 1
  year**, used for Gemini, Flow and Antigravity once the plan's limit is hit.
  Optional auto-reload. Balance and history: one.google.com/ai/activity.

**Second Google account, ULTRA plan (2026-12-08, the user):** a separate
Google account (not the PRO one) now has Flow **Ultra: 10,050 credits,
resets Jan 8**. In Chrome it's account index **/u/5/** (Flow URL
`flow.google.com/u/5/`); its project **never.places** was created
2026-12-08. Use it for never.places video work; the old PRO account (43
credits left) still holds Reels 01–05's assets. The account button in Flow
shows which account is active; don't write the address into this public repo.

**Credit balance:** the account button (top right, "Account details") opens a
menu with "**N Google Flow credits** · Resets <date>". 2026-12-08 evening:
**121 credits, resets Jan 2** (PRO plan). Read it there instead of
estimating from what was spent (the estimate said ~12; it was 121).

## Models (checked 2026-12-06)

- **Images:** **Nano Banana 3 is the default for everything (user, 2026-12-09: always the newest model; A/B any older model a recipe names, then update the recipe).** Nano Banana 2.1 (old default; Imagen is no longer offered). x1–x4
  images per prompt, all free.
- **Nano Banana 3 (launched 2026-12-08, checked live the same evening):**
  in the model menu as "Nano Banana 2 Lite / Nano Banana 2.1 / **Nano
  Banana 3**"; it replaces Nano Banana Pro. Settings with it: **Image
  resolution 1k / 2k** (native 2K on paid plans: no 62 s upscale download
  step), Thinking level Low/Medium/High, x1–x4; the bar still says **0
  credits**. Picking it reset the count to x1: set **x2** again (user rule).
  Flow's announcement (pasted by the user): better precision and text, **up
  to 14 reference images** (character consistency across worlds), an
  interactive editor (click/box-select an object to edit, recolor, move or
  remove it; up to 5 at once; style transfer; **isolate a transparent
  PNG**), and Flow Tools that split subject / background / text into
  layers or SVGs; 8K upscale only on AI Ultra. Usage limits: see Flow's
  Help Center (not checked yet); Pro hit "usage limit" after ~15 x4
  prompts, so watch for it.
  **First test (2026-12-08):** clearly more photoreal than 2.1 (details in
  `neverplaces/styles/impossible-object.md`); download "Original size (2K)"
  is instant (1530×2720 for 9:16). Default model for never.places images.
- **Video:**
  - **Omni 1.2 Flash**: the user's pick for slow, calm motion. **3 credits per
    second** at 720p (4 s = 12, 5 s = 15, 10 s = 30), times the x1–x4 count.
    Length is a slider in the settings menu (clicking it jumps to the spot
    clicked; use the arrow keys, Home/End for the ends).
  - **Length range: 3 s to 15 s** (slider positions 0–12; checked
    2026-12-07: 3 s = 9 credits, 4 s = 12, 5 s = 15, 15 s = 60). A "4 Sec"
    clip comes out 3.92 s long (24 fps), so "N Sec" is about N − 0.08 s.
  - **Don't waste seconds (user, 2026-12-07):** pick the *shortest* length
    that covers the part of the clip the edit will use. For never.places'
    ~2.9 s beat sections that is **3 s**, not 4 s (Reel 01's first two
    clips were made at 4 s by mistake, ~3 credits each thrown away, because
    this file said 4 s was the minimum). Only pay for extra seconds when the
    edit really needs the slack.
  - Veo 3.1 Lite stays.
  - Omni 1.1 Flash, Veo 3.1 Fast and Veo 3.1 Quality were marked "Leaving
    Dec 7" (2026).
  - Veo moved clouds too fast in the user's tests; Omni read "slow/subtle"
    better.
  - Single generations go up to 15 s (the slider's max, 2026-12-07; the
    earlier note "capped at 8 s" was wrong).

## Every control in the app (walked through 2026-12-07)

- **Home** (flow.google.com): a list of projects with Open / Edit project
  title / Delete project, plus **New project**. Only one project so far:
  **"Testing"**, which holds Soft Spots tests and all of The Endless Place
  reel 1 work (masters, angles, 4 clips, the canyon/lagoon tries and the 4
  accidental 60-credit profile-picture videos).
- **Project top bar:** title (click to rename), "More options for the
  project" (Rename, View trash, Delete), Search, **Filtering and sorting**
  (type, aspect ratio, generated/uploaded, favorites, duration 3–15 s,
  resolution, newest/oldest), **Add media** (Upload, New collection, Create
  character, New scene), **Settings** = view settings only (Grid/Batch view,
  grid size, sound on hover, return silent videos, show tile details, clear
  prompt on submit), and the account button, which shows the credit balance
  and reset date (**717 credits, resets Jan 2** on 2026-12-07; the balance
  hadn't grown overnight, so the "50 a day" above is unconfirmed).
- **Left side:** All media, Images, Videos, Characters, Scenes, Uploads,
  **Create collection** (folders inside a project), Create tool, Trash.
  Create collection makes "Untitled collection" with a "Rename item"
  box already open; rename later through the collection page's title (an
  "Editable text" box: fill, Enter). Checked 2026-12-07.
- **Prompt bar settings ("Settings trigger")**:
  - Image: aspect ratio (16:9, 3:2, 4:3, 5:4, 1:8, 1:4, **9:16**, 2:3, 3:4,
    4:5, 1:1), model (**Nano Banana 2.1**, **Nano Banana 3** since 2026-12-08
    (replaced Pro), Nano Banana 2 Lite), **Thinking level** (Low / Medium / High / Extra thorough), x1–x4.
    Always 0 credits.
  - Video: **Frames** (start/end image) or **Ingredients** (reference
    images), 16:9 or 9:16, model, **360p or 720p**, Length slider (**3–15 s**),
    x1–x4. Omni 1.2 Flash at 8 s x1: **720p = 24 credits, 360p = 8 credits**
    (360p is 1 credit a second, a third of 720p). Reel 1 didn't use 360p:
    every clip went straight to 720p and all four were usable. A 360p run is
    a new generation, not a preview of the 720p clip (re-running at 720p
    gives a different video), so it only tests whether a new kind of motion
    prompt works at all. Use it only for untried motion; routine clips go
    straight to 720p.
  - These settings are saved separately for Image and Video and stick. On
    2026-12-07 Image was left at 16:9 x2, so set 9:16 before generating.
- **Flow Agent** (button next to the prompt bar): turns the bar into
  "Describe your goal"; an agent plans and makes the media. Agent settings:
  "Confirm before generating" (**Always** is set; keep it, "Never" spends
  credits on its own), and default image/video settings (both 16:9). Not
  used yet.
- **Characters**: a builder ("Build and reuse characters for consistent
  videos") from a description, an upload, or **Add from project**. Could
  hold the red-raincoat wanderer; untested.
- **Tools**: build or browse custom tools (My Tools, Community, Templates).
  Not used.
- **Opening a video** (`/edit/<id>`): Favorite, Share, Download (270p GIF,
  720p original, **1080p Upscaled**, 4K locked), Move to trash, a player
  with Save frame, a timeline with **Add clip** (scene editing), and the
  **History** panel. History shows the exact prompt (Expand prompt), the
  start-frame **Ingredient**, and Reuse prompt / Download / Save to projects
  / Flag output. **It does not show the model, length or credits used**, so
  write those down when generating.
- A video page has its own "Describe how to edit this video…" box with a
  model picker; editing a video costs credits like a new one.

## Making several angles of one world (learned 2026-12-06, reel 1)

- **Reference image ("ingredient")**: "Add ingredients to the prompt box" →
  "Upload media" (or pick an asset). Through Browser MCP:
  `upload getByRole('button', { name: 'Upload media' }) /home/lm1/.../file.jpg`
  takes the WSL path (not a C:\ path); the file shows as "Uploading …" for
  ~10 s, then as an option named after the file. In the asset list the **first click only
  highlights; click the asset a second time to attach it**. Check one
  thumbnail is in the prompt bar. Escape removes it.
- A reference **pulls the composition** strongly: "new camera position"
  prompts mostly kept the master's view down the hall. What worked:
  - **High angle**: the edit box on the master's own page ("What do you
    want to change?", 0 credits) with "Create a new photograph of this exact
    same place … from a completely different camera position: high up on a
    ledge …". Edits add a version to that item's history strip; select the
    new thumbnail before downloading or you get the original.
  - **Looking up**: reference + "Use the reference image only for the
    place's style, materials, light and the wanderer's look. New
    composition: an extreme low worm's-eye … converging upward …".
  - **Walking in profile**: text only, describing the hall in detail; the
    result matched closely enough.
  - Edits on an *uploaded* asset produced nothing (twice).

## Mistake to avoid: the mode sticks

The Image/Video mode in the settings menu **stays as you left it**.
On 2026-12-06 a profile-picture prompt went out while the mode was still
Video (left there after checking video prices), so it made 4 Omni videos and
**cost 60 credits** (837 → 777). **Before every Enter, check the prompt bar
says "Nano Banana" (or open settings and see "Generating will use 0
credits").** Square images: aspect menu → "1:1 Profile".

## Using it through Browser MCP

- The prompt box is a rich-text field: `textbox "What do you want to create?"`.
  Click it, `type` the prompt, press Enter. 4 images arrive in about 40 s.
- The settings button in the prompt bar (accessible name "Settings trigger")
  opens Image/Video mode, aspect ratio, model, resolution, length, x1–x4,
  and shows the credit cost.
- Menus open in a `.cdk-overlay-container`. If a click says it's covered by
  `.cdk-overlay-backdrop`, click the backdrop to close the menu first.
- Opening a tile goes to `/project/<id>/edit/<media id>`. "Download media"
  offers 1K / 2K / 4K. Files land in Downloads named like
  `Cabin_in_snowy_pine_forest_de888ff5_2K.jpg`.
- The user's test project is "Testing".
- Tile order in the grid shifts while things load. Pick tiles by their
  `[role=group]` aria-label and tag the `img` before clicking. Downloads can
  silently not arrive, and re-clicking can download the same file twice
  ("(1)" copies); check Downloads and delete duplicates.
- **Quick preview of many tiles without downloading each (2026-12-07):** in
  the page, `fetch(img.src, {credentials:'include'})` each tile's image,
  draw them on a canvas with numbers, `toBlob`, and click a temporary
  `<a download>`: one numbered contact sheet lands in Downloads (move it out
  afterwards). Works while Browser MCP screenshots time out.
- The download menu tells images from videos: images offer 1K/2K/4K, videos
  270p GIF/720p/1080p/4K.
- **Usage limit (2026-12-08):** after ~15 Nano Banana Pro x4 prompts in a
  few hours, Pro answered "You've reached your usage limit. Please try again
  later" (not charged; delete the failed tiles: each tile's Delete button).
  Nano Banana 2.1 kept working. Pro was still limited ~9 h later. Images
  cost no credits, but Google caps how many Pro images you can make in a
  window. **User, 2026-12-08: use x2 per prompt instead of x4** (x4 only
  for a hard first image), and fall back to Nano Banana 2.1.
- **Outpainting works** (zoom out): upload a canvas with the picture shrunk
  into the middle of flat gray, attach it as the only ingredient, and say
  "keep that center picture exactly as it is … replace the gray area". The
  center stayed pixel-aligned every time. Recipe:
  `neverplaces/styles/infinite-zoom.md`.
- Image prompts can't be undone for free, but they cost nothing; video
  prompts cost credits immediately.

## Animating many stills reliably (2026-12-14 overnight, 48 Soft Spots clips, 432 credits)

Method that ran 48 clips in a row without a single mix-up
(`softspots/explore/2026-12-13-bestie/OVERNIGHT.md` has the exact commands):
- **Identify each pick by bytes, not by grid position or title.** Titles repeat and the grid
  reorders. In the page, fetch every tile thumbnail (`img.src`, credentials included), sha256 it
  with `crypto.subtle`, compare with the sha256 of the thumbnail saved when picking, and set a
  `data-pick` attribute on that `[role=group]`; then Browser MCP `click [data-pick="KEY"]`.
- On the image page: **Download media → "2K Original size (2K)"** (1530×2720, instant), then
  **Animate**: a "How should this image move?" box opens with that exact image as the start frame.
  Its settings chip resets to **"Video · 720p · 8s"** every time: click it, Select model family →
  **Omni 1.2 Flash**, focus the Length slider and press **Home** (= 3 s, 9 credits), Escape, and
  check the chip reads "Video · 720p · 3s" before typing.
- **Type** the motion prompt with Browser MCP `type` (not execCommand), click Start generation,
  one clip at a time (~2.5 min each incl. download). The first attempt (execCommand + right after
  ~100 image prompts) got "We noticed some unusual activity"; 20 min later the typed, one-at-a-time
  pace never tripped it again.
- The finished clip is the **top-left tile by position** with a `play_circle` icon (scroll the
  virtual grid to the top first; DOM order is not grid order) and a title different from the last
  clip's. Download media → "720p Original size" → `Title_<id>.mp4` in Downloads.
- **Collect downloads by name pattern and age, never "newest file"**: one 2K still silently
  didn't arrive and "newest jpg" grabbed the user's own approval sheet instead (moved back). Use
  `find -name '*_*.jpg' -mmin -6 ! -name '* *'` (Flow names have underscores and no spaces).

## True 1:1 Video-to-Video Character Swap (Proven 2026-12-16)

Google Flow's direct video editor (`/edit/<id>` → **"Make a direct edit with Omni 1.2 Flash (up to 15s)"**) can replace a human dancer with a photorealistic animal **frame-for-frame at exact `1.00×` timing**, preserving the exact background, lighting, camera motion, and every arm/body/knee movement — so the original viral dance audio syncs 1:1 with zero beat drift:

1. **Prep the reference video cleanly (fixes `"Video upload failed"` and `"Audio generation failed"`):**
   - Re-encode to standard **H.264 (`libx264 -pix_fmt yuv420p`)**, vertical **9:16 (`720×1280`)**, **`<= 14.8s`** (YouTube `yt-dlp` defaults to AV1 or `>15s`, which Flow rejects on upload).
   - **Strip all audio (`-an`)** from the uploaded file AND enable **Settings → Return silent videos** in Flow. Uploading clips with copyrighted music fails inside Flow with `"Audio generation failed"`.
   - Avoid recognizable celebrity close-ups or minors (e.g. Niana Guerrero close-up triggered `"This generation might violate our policies"` at 99% via Agent Chat; non-celebrity adult dancers pass cleanly first try).
2. **Use the Direct Video Editor in 2 Steps (NOT Agent Chat — Owner Approved 2026-12-16!):**
   - Upload via `Add ingredients` → `Upload media`, wait for `Processing...` to finish, then open the uploaded video tile directly into `/edit/<id>`.
   - **Step 1 — Character Swap ONLY (`3 cr/s`, e.g. `11s = 33 cr`):** Type directly into `"Make a direct edit with Omni 1.2 Flash (up to 15s)"` to replace the human dancers with photorealistic upright animals **while keeping the original background, lighting, cuts, and camera motion locked** (locking the background in Pass 1 maximizes 1:1 choreo/limb accuracy).
   - **Step 2 — Hyper-Realistic Background Swap ONLY (`3 cr/s`, select V2 in History!):** Keep the exact dancing animals, fur, faces, positions, and moves untouched and replace **ONLY** the background with an **extremely hyper-realistic, mundane, unedited handheld iPhone location** (real suburban driveway, concrete parking lot, ordinary street, night overhead streetlight — **NEVER** stylized clouds, fantasy beaches, starry skies, or glowing AI aesthetic!). Makes the video 100% visually original without losing choreo sync.
   - *(Known minor quirk noted 2026-12-16: Flow can occasionally introduce a tiny split-second slowdown on rapid second-section moves — always watch with audio before posting.)*
   - Download **720p Original size**.
3. **Mux original audio back on at exact `1.00×` speed + upscale locally:**
   - Upscale the 720p Flow output to `1440×2560` via local GPU Real-ESRGAN (`architecture/sr_upscale.py`) and mux the exact original song audio back on (`-c:a aac -shortest`) — zero speed-stretching or drift.

## Flow UI Gotchas (2026-12-16)
- **Length slider trap:** Clicking `input[type=range]` snaps to the center (`10 Sec · 30 cr`). Always click `.cdk-overlay-pane input[type=range]`, press `Home` (`3 Sec · 9 cr`), then `ArrowRight` once for `4 Sec · 12 cr`, and verify the text reads `"Length 4 Sec ... 12 credits"` before closing.
- **Virtual scroll & `Search assets`:** After clicking `Start generation`, the project grid auto-scrolls to top and virtualizes off-screen tiles. Always use `Search assets` (`u-style`) to attach `samestreet/brand/u-style.jpg`, and restore `scrollTop` before clicking tiles far down the grid.
