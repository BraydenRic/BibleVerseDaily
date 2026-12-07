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
  - **Omni 1.2 Flash**: the user's pick for slow, calm motion. 9:16, 720p,
    5 s, x4 clips = **60 credits** (about 15 a clip).
  - Veo 3.1 Lite stays.
  - Omni 1.1 Flash, Veo 3.1 Fast and Veo 3.1 Quality were marked "Leaving
    Dec 7" (2026).
  - Veo moved clouds too fast in the user's tests; Omni read "slow/subtle"
    better.
  - Single generations are capped at 8 s.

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
