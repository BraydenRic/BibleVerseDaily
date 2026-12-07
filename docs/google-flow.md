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
    free. 4K needs a higher plan.

## Models (checked 2026-12-06)

- **Images:** Nano Banana 2.1 (default; Imagen is no longer offered). x1–x4
  images per prompt, all free.
- **Video:**
  - **Omni 1.2 Flash**: the user's pick for slow, calm motion. **3 credits per
    second** at 720p (4 s = 12, 5 s = 15, 10 s = 30), times the x1–x4 count.
    Length is a slider in the settings menu (clicking it jumps to the spot
    clicked; use the arrow keys).
  - Veo 3.1 Lite stays.
  - Omni 1.1 Flash, Veo 3.1 Fast and Veo 3.1 Quality were marked "Leaving
    Dec 7" (2026).
  - Veo moved clouds too fast in the user's tests; Omni read "slow/subtle"
    better.
  - Single generations are capped at 8 s.

## Making several angles of one world (learned 2026-12-06, reel 1)

- **Reference image ("ingredient")**: "Add ingredients to the prompt box" →
  "Upload media" (or pick an asset). In the asset list the **first click only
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
- The download menu tells images from videos: images offer 1K/2K/4K, videos
  270p GIF/720p/1080p/4K.
- Image prompts can't be undone for free, but they cost nothing; video
  prompts cost credits immediately.
