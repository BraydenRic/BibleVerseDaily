# Dream flight (vertical seamless loop on The Endless Place's "main" song)

New template, asked for by the user 2026-12-09: "another theme for
never.places is a video with the Endless Place song, just more unique,
more like dreamcode_films". Research on @dreamcode_films:
`docs/dreamcore-account.md` ("Research sweep: @dreamcode_films"): its hits
(7.6M, 2.6M, 2.3M, 1.6M) are real, warm landscapes bent impossibly
(valleys curling overhead into a terraced spiral, dunes into a rock
vortex), giant cloud banks *inside* the world for scale, a small window of
sky at the centre, a speck of a figure, golden light, ~14.5 s on this song.

## How it differs from The Endless Place (same song)

The Endless Place = concrete megastructures, the red-raincoat wanderer, 4
separate angles of one world with hard cuts. **Dream flight = one
continuous forward flight through four different bent natural worlds, with
no cuts at all:** each clip is a Flow **Frames** clip from world N's image
(start) to world N+1's image (end), so on every bass hit the camera has
just flown out of one world into the next. The last clip ends on world 1's
image, so the Reel **loops seamlessly** (the song loops seamlessly too),
which drives rewatches. Warm, natural, golden-hour palette; no wanderer
(at most a speck of a figure, different each world).

## Song and cut points (the template: reuse exactly)

`endlessplace/sounds/` "main" (anotherworldcore 25755317267452712), the
user-approved timing from `endlessplace/sounds.json`: start 0.012,
**cuts 3.622, 7.245, 10.879, end 14.5**; 4 sections of 8 beats at
132.5 BPM; loops seamlessly. Gain −1.1 dB.

Slots 3.61–3.63 s → **4 s clips** (shortest Flow length that covers them
plus trim; user rule 2026-12-09). 4 × 4 s × 3 = **48 credits** a Reel.

## Image rules (all 9:16, Nano Banana 3, x2)

> The curl-everything-overhead vortex is **this template's** look only, not
> never.places' default (user, 2026-12-09: "we are just duplicating the
> bottom to the top … shouldn't be the default"). See
> `docs/style-library.md`.

- Each world: a real landscape bent impossibly around the camera (curling
  up into a vortex/tunnel/spiral), giant cumulus clouds inside it, and a
  bright **opening at the centre** of the frame (sky window, arch, gap in
  the clouds) that the camera flies into, and that becomes the next world.
- The centre opening of world N should already hint at world N+1's colour
  (so the morph reads as flying through, not a crossfade).
- Warm golden light, deep shadows, rays, mist.
- Order the four worlds for contrast: e.g. autumn valley → desert canyon
  vortex → green sea-cliff lagoon → snowy mountain spiral → (back to 1).

## Motion prompt (per clip)

"Smooth continuous FPV drone flight straight forward into the bright
opening at the centre of the frame, accelerating gently; the landscape
curls past on all sides; we fly through the opening and emerge into [world
N+1, described in full]. One unbroken shot, no cuts, no fades, no shaking."

## Status

2026-12-09: brief written; first Reel to be built after the Two Worlds
template (Reel 08).

**2026-12-09, shelved (not posted):** after v7 (all four worlds live,
transitions on the beat) the user: "honestly this is just a mid reel and we
are on v7, maybe just go next". Files moved to
`experiments/08-dream-flight/` (render: `python -m neverplaces.zoomloop
neverplaces/experiments/08-dream-flight`); Reel 09's dreamcode images
(made for this template, no openings, curled-overhead look) to
`experiments/09-dreamcode-images/`. Credits spent: 48 (v1 Flow morph
clips) + 60 (live worlds). Lessons, in order of cost:
1. Flow Frames start→end clips morph instead of flying and stop dead at
   each cut (v1).
2. A 2-D zoom through photos looks like zooming into photos, however well
   the openings are cut (v2–v4); live worlds help but don't make it a
   flight (v5–v7).
3. The curled-overhead vortex look itself is part of what reads as "AI"
   (user's look rule, `docs/style-library.md`).
Reusable from it: `zoomloop.py` "hole" levels + `tools/holemask.py`
(GrabCut cut-outs), live-world clips (locked-off camera prompt, half-speed
4 s clips), `visual_lead`, `loop_seam`.

## Reel 08 images (2026-12-09), shown to the user before any video (new-template rule)

Nano Banana 3, 9:16, 2K, x2, text only, one prompt per world (all four in
the first try). Prompt pattern: "Photorealistic cinematic drone photograph,
vertical, [light], epic impossible scale. A real [landscape] bent
impossibly: [walls] curl up on all sides and overhead into a colossal
spiral … around the camera. Enormous cumulus clouds float inside … At the
exact center of the frame, at the far end of the spiral, a bright round
opening [glows with / shows] [the NEXT world's colors and landmark] beyond.
[light details]; a tiny [farmhouse / camel caravan / sailboat / cabin] far
below for scale. Real-world photographic detail, no illustration. No
people, no text, no watermarks." Picks (`experiments/08-dream-flight/images/`, Flow names
`df-1 autumn` … `df-4 snow`): autumn valley (sun-lit canyon in the opening)
→ desert vortex (turquoise cove) → jungle-waterfall tunnel (pink snowy
peaks) → snowy spiral (red-gold autumn valley, which loops to world 1).

## Reel 08 clips + preview (2026-12-09)

User on the images: "pretty good but not what I had in mind, make this and
then let's make another reel using this same template but more like
dreamcode_films".
- Clips: Omni 1.2 Flash, **Frames with Start = world N and End = world
  N+1** (Start → search "df-1", End → search "df-2"; one click each), 9:16,
  720p, 4 s, x1 = 12 credits each, **48 total**. Motion prompt: "Smooth
  continuous FPV drone flight straight forward through [world N] toward the
  bright opening at the centre, gently accelerating; [details] stream past
  on all sides; the camera flies through the opening and emerges into
  [world N+1]. One unbroken shot, no cuts, no fades, no crossfade, no
  shaking." All four flew through (no crossfade).
- **Fault found by measuring motion** (mean frame difference per 0.25 s):
  every clip accelerates, goes through the opening at **2.67–3.0 s**, then
  nearly freezes on the end image for the last ~1 s. Using whole clips
  would stop-start at every cut. Fix: use 0..arrival only, slowed to fill
  the 3.62 s section so the fly-through lands on the bass hit, with motion
  interpolation (24 fps × ~0.8 speed would stutter):

      ffmpeg -i clip.mp4 -vf "trim=end=ARRIVAL,setpts=(PTS-STARTPTS)*((SECTION+0.12)/ARRIVAL),minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" -an -c:v libx264 -crf 14 clips/retimed/clip.mp4

  Arrival = the frame after the last one with mean diff > 6 (90x160 gray).
  Interpolation looked clean even in the fast part.
- Build: `edit.json` uses `"song": "../../endlessplace/sounds/main.m4a"`
  (build_cuts resolves songs under neverplaces/sounds/), gain −1.1, no
  fades (it loops). preview.mp4 14.5 s. The desert→jungle cut jumps from
  "jungle seen through the rock rim" to the full jungle image: reads as a
  punch-in on the hit. Loop seam (14.4 → 0.0) matches.

## Reel 08 v2: transitions rendered locally (2026-12-09) — USE THIS METHOD

User on the Flow-clip preview: "not horrible but the transitions are
pretty bad". Measured why:
- **Dead stop at every cut**: motion ~14 right before each cut, ~2.5 right
  after (every Frames clip starts from rest on its start image).
- **Morph, not flight**: Flow never really flies through the opening; the
  next world grows inside the hole while the rim dissolves. Sharpness
  (mean Laplacian, 540x960) falls from ~20–39 at 0 s to ~2–6 at 2.0–2.5 s:
  over a second of mush per transition. Retiming can't fix that.

Fix, **0 credits, no Flow clips at all**: the infinite-zoom renderer
(`neverplaces/zoomloop.py`, see `infinite-zoom.md`) with a new
`"hole"` child type. Each world image's opening is an oval
`[cx, cy, rx, ry]` (original image pixels, read off a 50 px grid crop);
the image is cropped so the oval is dead center, and the next world shows
through a soft oval mask (`hole_feather` 0.3). The worlds' own "preview"
inside the opening is replaced by the real next world, which holds the
one after it, and so on, so the camera flies into nested tunnels and the
previous world's rim slides out past the frame edges. Snow's opening
holds autumn: a perfect loop (seam diff = normal per-frame motion).

v2 settings: oval masks (`hole_feather` 0.3), common `"scale": 3.4`,
ramp 0.6, blur 4 x 0.5. **User on v2 (2026-12-09): "it's like we are
zooming in on low definition images instead of videos … the image zooms
look a bit off, they just look weird".** What was wrong, and the v3/v4
fixes (all in `zoomloop.py` + `tools/holemask.py`):
1. **Double exposure**: the soft oval let two worlds show through each other
   in a wide ring, and the next world sat in the rock like a round sticker.
   Fix: cut each opening along its painted edge with GrabCut
   (`python neverplaces/tools/holemask.py IMAGE masks/N.png cx cy rx ry`;
   the oval is only the rough guess) and give the level `"mask"`. Check the
   masks with a magenta overlay before rendering.
2. **Crossfade instead of fly-through**: forcing one common scale onto a
   small opening (desert: natural 4.85, forced 2.8) meant the next world
   "filled the frame" while the opening was still half the frame wide, so
   the rock just dissolved. Fix: **no "scale"**, each level zooms exactly to
   its own opening (2.85 / 4.85 / 3.55 / 3.37 here); the speed schedule
   glides between the levels' mean speeds, so it stays continuous anyway.
3. **Old walls hanging**: a round opening in a tall frame leaves the wall at
   the top and bottom, blown up and soft, for most of the next level. Fix:
   `"rim_fade": 0.18` (fades it over the first 18% of the next level,
   ~0.6 s, while the camera is fastest). 0.3 ghosted visibly.
4. **Elastic speed**: ramp 0.6 pumped 0.4–1.6x; now `"amount": 0.3`.
   Less blur too: `"motion_blur": {"samples": 3, "shutter": 0.35}`.
5. Lower zoom per level = less up-scaling = sharper (v2's 3.4 everywhere
   blew the 2K images up ~2.4x at the end of each level).

Current settings (`experiments/08-dream-flight/zoom.json`, v4): masks `masks/1-autumn.png`
etc., `level_seconds` = the template's cut intervals `[3.61, 3.623, 3.634,
3.621]` (each next world fills the frame exactly on a bass hit), ramp
0.3 / peak 0.9, rim_fade 0.18, blur 3 x 0.35, song
`../../endlessplace/sounds/main.m4a` start 0.012, gain −1.1,
`loop_crossfade` 0.

Render: `python -m neverplaces.zoomloop neverplaces/experiments/08-dream-flight` (~12 min;
`--frames 0,100` for quick checks; needs `opencv-python-headless` only for
holemask). Output `reel-v4.mp4` (gitignored, rebuild from zoom.json).

User on v4 (2026-12-09): "the transition is still a bit mid" → chose
"keep it and animate the worlds … start with just 1 world first, then 2,
then the rest".

**Live worlds (v5, 2026-12-09):** each world becomes a Flow clip of its own
image with a locked-off camera, and the renderer plays it in place of the
still (`"video"` on the level + top-level `"loop_seconds"`).
- Flow: Video, **Frames, Start = the world image (df-1 autumn), no End**,
  Omni 1.2 Flash, 9:16, 720p, **8 s** (slider Home + 5× ArrowRight),
  x1 = **24 credits**. 8 s because every world is on screen in some form
  for the whole loop: the clip loops every 7.25 s (half the Reel) with a
  0.6 s crossfade, so it needs 7.85 s.
- Prompt: "Locked-off static camera on a tripod: absolutely no camera
  movement, no zoom, no pan, no tilt, no rotation, no dolly. The frame stays
  exactly as in the image; the landscape, [the world's features] and the
  round bright opening in the centre stay perfectly still and unchanged.
  Only natural ambient motion: [clouds drift slowly and gently billow, mist
  flows, river glints, trees sway very slightly, light shimmers]. Calm,
  slow, peaceful, like a living photograph. One continuous shot, no cuts."
- Result for autumn: **zero camera drift** over 8 s (phase correlation
  0,0 at every checked frame), frame 0 aligned with the still (0,0), clouds
  and mist moving (mean frame diff ~1.1). Download **1080p Upscaled**
  (free; **4K costs 50 credits a clip** on this account). Saved as
  `experiments/08-dream-flight/clips/live/1-autumn.mp4` (committed, 13 MB).
- Check every new clip the same way (drift and alignment) before rendering:
  a moving camera would slide the opening off its cut-out.

**Timing fix (v6, 2026-12-09):** user on v5: "the transition needs to
happen a bit earlier … I can hear the beat change and then the transition
happens". Each next world fills the frame exactly on the cut, but the old
wall keeps fading for ~0.6 s after (rim_fade), so the eye sees the change
late. Fix: `"visual_lead": 0.45` (the whole flight runs 0.45 s ahead of
the music; the fade's midpoint now lands ~0.1 s before the hit). The loop
stays seamless (the flight is periodic).
**Per Reel, not a template rule** (user, 2026-12-09: "the timing fix might
not be what it is for every type of this template, but at least for this
one it needs to change"): set `visual_lead` in each Reel's own zoom.json;
start at 0, watch with sound, and shift until the change you see sits on
the beat you hear (it depends on the openings' shapes and rim_fade).

**Clip length (user, 2026-12-09: "why are we doing an 8 second clip?
Shouldn't it only be like 2 seconds"):** a world here is on screen far
longer than its 3.6 s slot: it fills the previous world's opening for that
whole section, then its own, then its wall flies out (~8 s in all), and the
Flow minimum is 3 s anyway. Cheaper than 8 s: a **4 s clip (12 credits)
played at half speed** with motion interpolation (calm clouds/mist look
natural slowed; tested on autumn's first 4 s, no smearing):

    ffmpeg -i clip-4s.mp4 -vf "trim=end=3.92,setpts=(PTS-STARTPTS)*2.0,minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" -an -c:v libx264 -crf 14 clips/live/N-half.mp4

That gives 187 frames (7.79 s): enough for the 7.25 s loop with a 0.5 s
crossfade (set `"crossfade": 0.5` on the level). Autumn was already made
at 8 s (24 credits) before this.

**All four live (v7, 2026-12-09, user: "go ahead"):** desert, jungle,
snow as 4 s clips (12 credits each, 36 total; Reel 08's live worlds came to
60 credits in all). Same locked-camera prompt with each world's own motion
(desert: sand blowing off crests, heat haze; jungle: waterfalls, spray,
mist, small waves, "the tiny sailboat stays in place"; snow: snow wisps
off ridges, clouds through the spiral). All three: drift 0,0 and aligned
with the stills. Half speed comes out at **185 frames (7.71 s)**, so the
crossfade is 0.45 s. Files: `clips/live/N-4s.mp4` (Flow) and
`N-half.mp4` (used). Faults: the camels walk a few metres (a moving thing
ghosts at the loop's crossfade), so each level gets `"loop_seam"` = the
Reel time when its own wall is flying out of frame (next level's start
− visual_lead + ~0.6 s: autumn 3.8, desert 7.4, jungle 11.0, snow 0.1);
the loop's other restart, 7.25 s away, falls while the world is still
small inside the previous opening.

**For later Reels on this template**: every world needs a clear opening
with a solid edge (rock, snow, cliff) roughly in the middle; the bigger
the opening, the less the picture gets blown up. What the opening shows
doesn't matter (it gets replaced).

## Reel 09: "more like dreamcode_films" (2026-12-09), images shown before video

User: "there's just something about his and a few others that I feel like
we aren't completely capturing, maybe cuz they use seedance … but I feel
like we could mimic it". Web search found no breakdown of dreamcode's
workflow (Higgsfield partner; Higgsfield runs Seedance, Kling, Veo; a
dreamcore tutorial credits Seedance's forgiving transitions). What we
changed against Reel 08's look, from our Dec 7 notes on their hits:
- **Grounded view, not a top-down vortex:** a drone a few metres above
  the ground looking straight ahead; the land runs ahead and **rises like
  a wave into a wall that folds overhead** (an Inception fold), instead of
  a symmetric radial tunnel (which reads as "AI vortex").
- **Photographic restraint:** "35mm film photograph, Kodak Portra 400,
  natural muted colours, soft hazy/overcast light, atmospheric
  perspective, subtle film grain, not HDR, not oversaturated, no lens
  flare, no fisheye". Reel 08 was saturated golden "wallpaper".
- **A tiny human for scale** (hiker, farmer, figure in a dark jacket;
  never the red raincoat, which is The Endless Place's) + a small sky
  window **off centre**, clouds inside the fold at mid height.
- Mood words: "peaceful and eerie at the same time".
Worlds (all usable first try; `experiments/09-dreamcode-images/images/`, Flow `dc-1 moor` …
`dc-4 iceland`): Scottish moor with a hiker → Norwegian fjord with a
sailboat → rice terraces with a farmer → Icelandic black sand and moss with
the glacial river running up into the ceiling → (loops to the moor).
Next, if approved: same Frames chaining, but a **slow drone glide**
instead of an accelerating FPV, so it feels calm like theirs.
