# Infinite zoom (perfect loop), upright 9:16

User, 2026-12-08: "that infinite zoom would be absolutely fire … if we
could somehow perfect that … it can be upright so its perfectly looping".
Research on the loop methods: `../../docs/style-library.md` → "Perfect-loop Reels".

## References (checked 2026-12-08, #infinitezoom on Instagram)

| Reel | Account | Likes | Audio |
|---|---|---|---|
| C2XnXTjRB4f (mega zoom, hand-drawn) | jesse_martin_ | 6M | Hotel Pools, Lucy In Disguise "Lagoon" (library, 3.9K Reels) |
| DKUVzMtMzku (apple & arrow loop, photo superzoom) | in_visible_world | 3M | ATLXS "PASSO BEM SOLTO (Slowed)" (1M Reels) |
| DL3EjhUPzGX (Lion King zoom, ZoomArt app) | vortexo.art | 2M | vortexo.art original audio 1234570264584724 (**20K Reels, top 27.5M plays**) |
| DQi8xwUk70B (Spider-Man loop) | the.ogarno | 752K | Danny Elfman "Spidey Suite" |
| DYHfnMnovi0 (texture superzoom) | in_visible_world | 211K | Ogryzek "AURA" |

What they share: one continuous zoom, every level hides the next world in
a detail, and the end lands exactly on the start (people rewatch to find
the seam). Audio is either the format's own trend sound (vortexo) or
dreamy/slowed tracks. Song candidates sent to the user: Z1 vortexo
original audio, Z2 "Lagoon" (waiting for the pick).

## Brief (written before generating)

- **Hook / story (first plan): the universe is inside a crystal ball on a
  desk.** Study → crystal ball → galaxy → planet → city → lit window →
  study. Changed after the city level failed (see faults): the built chain
  is study → crystal ball → a steam train flying through a galaxy → one lit
  train window → the cozy compartment → its window shows a canal town →
  one lit townhouse window → the study.
- **Composition:** every level's next world sits at the frame's exact
  center (the zoom heads for the center the whole time), about 1/3 of the
  frame height, so each level is a 3x zoom. Foreground detail around the
  center so the edges fly past.
- **Light / color:** warm amber lamplight vs deep blue night and space
  across every level, so the levels feel like one film.
- **Model:** Nano Banana Pro, 9:16, x4, 0 credits; 2K downloads
  (1536x2752). No video credits at all: the zoom is rendered locally.

## How the loop closes (the method)

Levels W1 (start) → W2 → … → W6 → W1, each one "contains" the next at its
center. Images are made by **outpainting outward** (zoom-out), so each
container is generated around its exact content:

1. W1 = the study, generated freely, with the inside of the crystal ball
   **filled flat green** (a chroma-key portal).
2. W6 = outpaint(W1): the study is the room behind a lit window.
   W5 = outpaint(W6), W4 = outpaint(W5), W3 = outpaint(W4), W2 = outpaint(W3)
   (city → planet → galaxy). Outpaint = W(k) shrunk to the center 1/3 of a
   9:16 canvas, the rest empty, and a prompt that describes the bigger
   world around it.
3. W2 (the galaxy) is shown inside W1's green ball. The chain closes with no
   generated seam: every other level was painted around its real content.
4. Renderer (local, Python): a camera that zooms at a constant rate (equal
   time per 3x) toward the center, drawing every visible level on top of the
   one around it (inner levels pasted at their exact pixels with a soft
   edge, the ball through its green mask). After one full cycle the view is
   W1 again at the same size: frame N = frame 0, a perfect loop.

## What was built (2026-12-08, Reel 03 v1, waiting for the user)

Files: `../reels/03/levels/w1..w6` (2K), `../reels/03/zoom.json`,
`../reels/03/prompts.json` (every prompt, pick and why), renderer
`../zoomloop.py`, canvas maker `../tools/zoomcanvas.py`.

Steps that worked, in order:
1. **W1** generated freely (Nano Banana Pro, 9:16, x4) with the crystal
   ball's inside **flat green #00FF00**. All 4 came out with a clean green
   disc. (Don't ask for any other green object; the lamp shade was green
   and only harmless because the renderer keeps the largest green region.)
2. **Each outpaint:** `python neverplaces/tools/zoomcanvas.py <inner>.jpg
   <canvas>.png 3` → in Flow: Add ingredients → Upload media → click the
   new asset **twice** (an asset already in the list attaches with one
   click) → check exactly one canvas is attached → prompt starting with the
   "Zoom out. The attached image is the small center …" prefix in
   `prompts.json` → pick → 2K download.
3. **Check alignment** before going on: Nano Banana kept the inner picture
   at scale 1.000, offset 0 px every time (correlation 0.74–0.99).
4. Render: `python -m neverplaces.zoomloop neverplaces/reels/03`
   (`--frames 0,60,120 --preview` for quick stills). 1080x1920, 30 fps,
   2 s per 3x zoom → 6 levels, 497x total, 339 frames = 11.30 s; ~2 min.
   v3 (2026-12-08): no green, drift max 0.1 px, last→first 13.5 vs median
   step 15.5. Waiting for the user's verdict and song pick.
5. **Verify the loop numerically:** mean frame-to-frame change (median
   14.7) vs last→first (13.6): no jump. No spikes at level switches.
   **Verify no drift:** predict each frame as the previous one zoomed about
   the center, search a vertical shift (-3..3 px, 0.1 steps): v2 max 0.1 px.

Renderer rules that made it seamless (all in `zoomloop.py`):
- **Every level's child must sit at the exact center** (user, 2026-12-08:
  "I don't like how the camera moves up/down a tiny bit"). The crystal ball
  was at 57% of the height, so the camera drifted toward it in that level
  and changed direction at the level switches (measured up to 2.2 px per
  frame at 540x960). The renderer now crops a portal level to the largest
  9:16 frame centered on the portal (`center_on_portal`, on by default;
  W1 becomes 1330x2382). After: max 0.1 px, i.e. none. Outpaint canvases
  already put the child dead center. Next time, also ask for the portal in
  the exact center and check it before outpainting from it.
- **Crop/regenerate a level ⇒ regenerate the levels painted around it.**
  v2 cropped W1 after W6 had been painted around the uncropped W1: W6's
  repaint no longer lined up, the "match" rule kept it, and a green crescent
  (the old ball's bottom) plus faint window bars showed over the opening
  frames (user: "what is the green circle under it?"). v3: W1 saved already
  centered (`w1-study.jpg`; original kept as `w1-study-original.jpg`), W6 and
  W5 repainted around it (Nano Banana 2.1; the `*-old.jpg` files are v1/v2).
  W4 (the compartment) was NOT redone: its window frame hides the swap, and
  `"match_band": 0.05` stops its old canal repaint from ghosting through.
- **Check the render for leftover chroma green** (count pixels with
  g > 140 and g − max(r, b) > 70 per frame): v3 = 0 frames.
- Constant log-zoom speed; inside each level the camera follows the exact
  map from the level's frame to its child's rectangle, so frame N = frame 0.
- **Draw from two levels further out**, otherwise the outer image vanishes
  in one frame at each level switch (the study around the ball popped).
- Inner levels are pasted at their real pixels with a soft edge (2.5% of
  the width; 12% where both sides are plain space or plain sky, where a
  slightly different shade showed as a box: galaxy→train, canal→townhouse).
- Where the outer level painted something over the inner one from the edge
  (steam, a roof line), keep the outer pixels ("match": diff of the two,
  only regions touching the rectangle's edge, so no blurry holes in the
  middle). Tune per link with `match_range`.
- Mipmaps so far-away levels don't shimmer.

Faults hit (don't repeat):
- **Viewpoint jumps fail without a frame.** Canal street (street level)
  inside an aerial city view came back as a hard pasted rectangle in 4/4.
  Same viewpoint continues fine (townhouse → canal row); a new viewpoint
  needs a window/frame between the levels.
- "Two smaller glowing windows above and below" → a **vertical** carriage
  that reads as a tower; say "runs HORIZONTALLY across the frame".
- Without "the SAME size", the outpainted carriages came out much smaller
  than the inner one (a giant carriage in a small train) and two galaxies
  appeared.
- **Nano Banana Pro hit "You've reached your usage limit. Please try again
  later"** after ~15 x4 prompts in this session (not charged; delete the
  failed tiles), and was still limited ~9 h later. Nano Banana 2.1 kept
  working and did the outpaints at least as well (W2, W6, W5 of v3).
  User, 2026-12-08: generate **x2 instead of x4** from now on to stretch the
  free quota (x4 only for a hard first image).
- W5 repainted the inner townhouse's sky as facade, so a blend of the two
  showed as a flat blue bar; `match_range [12, 30]` on that link keeps the
  outer facade there.
- The steam kept from W2 is magnified 3x at the end of the train level:
  soft, reads as steam, watch it.

Song (2026-12-08): both built, waiting for the user's ear.
- `zoom.json` = **Lagoon**, `"seconds": 12.0`, `song_start` 2.4, gain −7.7 dB
  → `reel.mp4` (−16.7 LUFS). Claude's pick.
- `zoom-vortexo.json` = vortexo audio, 13.25 s (398 frames = 13.27 s),
  start 3.95, gain −9.1 dB → `reel-vortexo.mp4` (−16.4 LUFS).
- Why Lagoon: its 1.5 s phrase repeats exactly, so the music loop is as
  seamless as the picture; dreamy synthwave matches the cozy night/space
  palette; proven on the 6M-like zoom. vortexo's draw is being THE trend
  sound, but our audio is built into the file (the API can't attach
  Instagram audio), so the Reel shows as our own "Original audio" and
  doesn't join that sound's page anyway.
- The loop point: see `../sounds/README.md` → "Finding a loop point".
  4 ms fades at the ends only remove a click.

Still to do: the user's song verdict, cover, caption.
