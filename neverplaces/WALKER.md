# The walker beat-switch Reel: exact recipe (never.places)

Approved by the user on 2026-12-07 ("extremely clean"). Reel 01 is the
reference: `neverplaces/reels/01/`. Follow this file step by step for every
walker Reel; update it whenever something new is learned.

**The format:** a sideways (16:9, rotated) Reel. The "rotate your phone"
intro cards, then one tiny man walks left to right through colossal worlds;
on every 8th beat the world and his outfit switch, while he stays in exactly
the same spot, size and stride. Song: "Sleeping city" by EZ TUNZ (4 versions
timed, see the table below).

## Cost and time

| Item | Credits | Notes |
|---|---|---|
| World images | 0 | Nano Banana 2.1, x4 per prompt |
| One clip | 9 | Omni 1.2 Flash, 720p, **3 s** (sections are ~2.9 s) |
| 6-world Reel | ~54 | Reel 01 cost 60 (first two clips were 4 s by mistake) |

Downloads (2K images, 1080p clips) are free.

## 1. Worlds (images, free)

Flow project "Content Studio", collection **never.places**. Image mode,
**16:9**, Nano Banana 2.1, x4. Check the bar says "Nano Banana" before every
Enter (Video mode sticks and costs credits).

1. **Master** (text only), then shrink him with a free edit on the result:
   prompts in `reels/01/prompts.json` ("master" and "then_edit"). The model
   ignores "one tenth of the frame height" and makes him ~1/5; the edit
   "only make the knight much smaller: one third of his current size" fixes
   it. Rename the item **walker-169-ref**.
2. **Each world:** tile menu on walker-169-ref → More options → **Add to
   prompt** (re-add for every prompt; it clears after Enter), then the world
   prompt. Template (exact wording in `reels/01/prompts.json`): "Keep the
   reference image's exact camera and layout: same extremely wide 16:9
   framing, same locked level eye-level camera, a straight flat path running
   horizontally across the entire frame with its walking surface at exactly
   the same height as in the reference, the same tiny man at exactly the same
   small size and the same spot in the horizontal center, walking left to
   right in side profile mid-stride … Change only his outfit and the world.
   He now wears … World: … The world dwarfs him."
3. **Review every option** with a crop around the frame center and a center
   line (path height, his size, x position, feet on the path). Reject:
   - a path that sits higher or lower than the reference (the mushroom
     world's log path did; "flat stone bridge … never higher" fixed it);
   - him off center (2 of 44 were off to the right);
   - a changed face/age (the wizard came out old and bearded, a Gandalf
     look: add "the same young man as in the reference, short dark hair,
     clean-shaven, no beard", and avoid iconic outfits like a pointed hat);
   - distractions such as a diver's trailing air hose.
4. Make every world **extremely different** (biome, color, era, scale
   object). Show the user a numbered sheet in the Flow tab (canvas overlay,
   see below) and get their picks.

## 2. Clips (credits: test one first)

1. Download the approved image at **2K** (item page → Download media → 2K
   Upscaled) and upload that exact file as the Start frame (Start →
   `upload getByRole('button', { name: 'Upload media' }) <file>` → click the
   uploaded asset **twice**). Picking a Flow item from the list risks a
   wrong version.
2. Settings: Video · **Frames** · Omni 1.2 Flash · 16:9 · **720p** · **3 s**
   · **x1** → "9 credits". Flow carried over Ingredients and x4 once (48
   credits shown): check every time.
3. Motion prompt (worked first time on all 6 worlds; swap in the world's
   details): "Smooth sideways tracking shot: the camera glides steadily to
   the right at exactly walking pace, keeping the tiny [astronaut] in the
   exact horizontal center of the frame the whole time as he walks left to
   right along the [flat rock ledge] with a steady, natural, unhurried
   stride. [The canyon walls and cliffs slide slowly past behind him with
   gentle parallax; the giant ringed planet stays still far away in the sky;
   fine dust drifts in the warm haze.] The camera's height and level stay
   fixed: no zoom, no tilt, no shake, no cuts. The [rock] stays completely
   rigid with no bending or warping. Epic, calm, dreamlike. No text, no
   watermarks." (All six in `reels/01/prompts.json` and the PLAYBOOK.)
4. Several clips can be queued back to back (the Start slot empties after
   Enter); they render in parallel in ~1–2 min.
5. Download **720p Original size** (superseded 2026-12-11: Flow's 1080p upscale adds a wormy texture; `build_tour.py` upscales the 720p original with Real-ESRGAN to 1440x2560 itself, see `docs/google-flow.md`). Save as `reels/NN/clips/0N-name.mp4`.
6. Check each clip: frames sheet + leg close-ups. It must be a real tracking
   shot (ground moves fastest, far background slowest: parallax), not a
   moonwalk on a frozen background, and he must stay centered.

## 3. Timing (the song)

Cut on the **deep-bass hits every 8 beats**, the way @pazgtmc (the original
Minecraft-shader account) cuts this song; he does not speed up in the
song's double-time part. Get a version's cuts with:

    python -m neverplaces.beatgrid neverplaces/sounds/<file>.m4a [--every 4]

It finds the tempo, lays an 8-beat grid on the strongest bass rises and
snaps each cut to the steepest bass rise within 80 ms. The intro always
lasts **5.2 s**, so `song_start = first_cut - 5.2` (negative = silence
before the song).

**The 8-beat phase is the trap.** With `--every 4` every hit looks equally
strong, and a grid that is half a bar off still lands "on a hit" (every cut
within a frame of a bass rise) but feels completely wrong. That happened to
Slowed (user: "3 is completely off"). How to get the phase right:
- If the version is the **same recording at another speed** as an approved
  one (Slowed = Speed Up x0.795; check with an onset cross-correlation over
  a range of speed ratios), **map the approved cuts across** (`t_new =
  t_approved / ratio + offset`) and refine to the nearest bass hit. That is
  how Slowed was fixed.
- Otherwise build both phases and let the user listen. Neither "first big
  hit" (wrong for Slowed) nor the tool's strongest-phase pick (wrong for
  Speed Up) was right every time.

**All four approved by the user (2026-12-07).** Aura, Speed Up and Piano
"perfect" on the first try; Slowed "good now" on the third timing, copied
from a real edit after two detector grids were rejected (see "Slowed"
below).

| Version (`neverplaces/sounds/`) | BPM | Scene length | Cuts (song s): intro ends on the first | song_start | pace | gain |
|---|---|---|---|---|---|---|
| Aura `sleeping-city-aura.m4a` (main) | 166.7 | 2.88 s | 5.215, 8.12, 11.0, 13.875, 16.755, 19.61, 22.465 | 0 | 1.0 | +4.6 dB |
| Speed Up `sleeping-city-speedup.m4a` | 187.5 | 2.56 s | 4.655, 7.235, 9.8, 12.36, 14.925, 17.47, 20.01 | −0.545 | 1.125 | +4.5 dB |
| Slowed `sleeping-city-slowed.m4a` | 150 | 3.21 s | 5.71, 8.96, 12.17, 15.34, 18.55, 21.76, 24.97 | 0.51 | 0.9 | +4.7 dB |
| Piano `sleeping-city-piano.m4a` (niche) | 166.7 | 2.87 s | 3.255, 6.12, 8.975, 11.845, 14.71, 17.58, 20.575 | −1.945 | 1.0 | −4.3 dB |

**Slowed, what went wrong twice (2026-12-07):**
1. 10.73, 13.965, 17.19 … (first big hit + 8 beats): half a bar off.
2. 9.145, 12.35, 15.575 … (mapped from approved Speed Up, then snapped to
   the steepest bass rise): right phase but ~0.2 s late. In the slowed,
   reverb-heavy mix the bass swells slowly, so the steepest rise of the
   bass comes after the hit you hear. Every cut was "on a bass rise" by the
   numbers and it still sounded "way off".
3. **Fix: copy a human edit.** Open the version's Instagram audio page,
   open Reels that use it, keep one whose audio matches ours (onset
   cross-correlation score ~0.9) and that has real cuts (Df-FeSqM9AJ: cuts
   every 3.2 s), map its cuts into song time and continue the grid. Our
   rebuilt cuts then sit within 10 ms of that editor's.

Rule for a new song or version: find a real edit on its audio page first
and measure its cuts (`refcuts.py` idea: align audio, detect frame jumps);
use `beatgrid.py` only to extend or check. Detector-only timing is safe only
for punchy, dry mixes (it matched Aura, Speed Up and Piano).
Many Reels on an audio page are single shots with no cuts (3 of 4 checked);
Instagram CDN hosts like `instagram.fcps4-2.fna.fbcdn.net` don't connect
from WSL, so rewrite the host to `scontent-sea5-1.cdninstagram.com` (same
path and query) to download. Reel lengths: Aura 22.5 s, Speed Up 20.6 s, Slowed 24.5 s,
Piano 22.6 s.
Checked on the rendered files: every cut lands within 25 ms of its bass hit
(under one frame); loudness −16 to −17 LUFS. The three Instagram clips are
mastered at −21 LUFS and the piano cover at −12, hence the gains (a limiter
keeps peaks under −1 dB). More scenes: keep adding cuts every 8 beats; the
Instagram clips are only ~30 s (piano 40 s).

## 4. Assembly

    python -m neverplaces.build_walker neverplaces/reels/01 [edit-<version>.json]

`reels/NN/edit.json` (and `edit-speedup/slowed/piano.json`) hold the song,
cuts, song_start, pace, gain and one section per world (clip, start or end,
speed). Optional `fade_in` (s) + `fade_from_db`: the music swells in over
the intro and is at full volume on the first cut (added for Reel 02,
2026-12-07; recipe in `styles/winter-worlds.md`). The script renders the intro to end exactly on the first cut, snaps
every cut to a 30 fps frame, trims/speeds each clip, scales it to 2560x1440
(lanczos), turns it clockwise (`transpose=1`), adds the song and writes a
**1440x2560** file (H.264 High, CRF 14 capped at 22 Mbps with an 11 Mbit
buffer, AAC 192k 48 kHz, ~37 MB). Only the version that gets posted is
committed; the others are rebuilt from their edit files (`.gitignore`).

- **Stride match:** clips are longer than their section only by a little,
  but where there is room choose the start (or `"end"`) so his legs pass
  each other at the cut. Reel 01: Mars ends at clip 3.44 s, underwater starts
  at 0.27 s (leg close-ups: crop 120x80 at x 900, y 705 of the 1080p clip,
  every frame, tiled).
- **Walking pace:** measure each clip's stride period from leg motion
  (autocorrelation of the leg crop) and even them out with "speed" (Reel 01:
  periods 15/18/18/16/17/15 frames at 24 fps → speeds 0.91, 1.06, 1.0, 0.97,
  1.0, 0.91). Keep speeds within about 0.9–1.1. The user spotted the
  unevened diver as "a tiny bit slower".
- "pace" scales the whole walk with the song (faster for Speed Up, slower
  for Slowed); the script refuses a section that needs more clip than exists.

## Cover (user, 2026-12-07: "should the thumbnail be something different than black?")

The Reel opens on the black intro card, so every platform's default cover
(the first frame) is black: an empty tile in the profile grid and search.
Each Reel gets **`reels/NN/cover.jpg`**: an **upright 9:16 crop of its most
striking world** (center 864x1536 of the 2752x1536 2K image, lanczos to
1080x1920, JPEG q95), with the walker centered. TikTok's profile grid crops
it to 3:4 from the middle, which keeps the walker. Reel 01 uses the
underwater whale world. Make the candidates, look at the sheet, pick one:

    python neverplaces/tools/covers.py neverplaces/reels/NN            # covers/*.jpg + covers/sheet.jpg
    python neverplaces/tools/covers.py neverplaces/reels/NN 03-underwater   # writes reels/NN/cover.jpg

(`covers/` is scratch; don't commit it.)

- **Instagram:** `reelpost` sends a folder's `cover.jpg` as `cover_url`
  (public raw GitHub link; the file must be pushed before the post).
  Reel 01 went out before this existed and has the black cover: change it
  in the Instagram app (Edit → Edit cover → add from camera roll) or leave
  it.
- **TikTok:** the batch from `python -m reelpost <account> tiktok NN …`
  uploads `cover.jpg` (Edit cover → Upload cover → Save).
- **Facebook Page:** still the first frame (not handled yet).

## Export quality (checked 2026-12-07)

- **Resolution 1440x2560.** Meta's docs only recommend 1080x1920 (min
  540x960, max 300 MB); third-party upload specs give 1920 px wide max and
  **25 Mbps max**. Instagram does keep and serve 1440x2560 (@agiaayush.arts'
  Reels come down as 1440x2560 VP9).
- **Bitrate:** plain CRF 14 peaked at 34.5 Mbps in one-second windows, over
  25. The cap brings the peak to 21–23 Mbps (mean ~13), still far above what
  Instagram streams (~5 Mbps), so no visible loss.
- **Upload path:** `reelpost` sends the file byte for byte (resumable upload
  to rupload.facebook.com for Instagram and the Page); nothing re-encodes it
  on our side, so the master is what Meta receives. Check one posted Reel's
  served size to confirm.

## 5. Intro

`neverplaces/intro.py` (approved design, details in
`docs/style-library.md`): upright gold "Rotate Your Phone / For Better
Experience" card with a turning phone and a green ring + check, then a
sideways headphones card, 1440x2560, ending on the first cut.

## Pitfalls we hit (don't repeat)

- Clip **length**: Flow goes down to 3 s. Two clips were made at 4 s
  because a doc said 4 s was the minimum: ~6 credits wasted.
- Flow settings **carry over** (Ingredients, x4, 8 s). Read the bar/credit
  line before every Enter.
- The **grid order in Flow shifts** after new items and reloads: find
  tiles by image `src` or aria-label, and re-check picks with a sheet
  before downloading.
- Chrome on this PC blocks repeated **script downloads** from Flow and a
  page fetch to localhost hangs: review sheets as a canvas overlay in the
  Flow tab (the user can see it too) and download real files from the item
  page's Download menu.
- First image of the master came out with him far too big despite the
  prompt: always shrink with an edit and check at 2K.
- Cutting on every bass hit (including the double-time part) was the first
  plan; the reference cuts every 8 beats, which reads better.
- Upscaled clips are 24 fps; the Reel is 30 fps (frames are repeated
  evenly), so cuts are snapped to 30 fps frames.
