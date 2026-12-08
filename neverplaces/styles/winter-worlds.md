# Style: Vibrant winter worlds, sideways (Reel 02, started 2026-12-07)

**Idea (user, 2026-12-07): Snowman is a happy song, so the places must be
EXTREMELY VIBRANT, and sideways ("rotate your phone") fits it better.**
Joyful, magical winter wonderlands in hyper-saturated color (candy-colored
lights, gold, magenta, cyan, violet skies, glowing aurora, sparkling snow),
16:9 landscapes rotated into the 1440x2560 file after the approved intro
(the @agiaayush.arts / @voidseasonart look). No people. One place per beat
section; slow camera. (First idea, dark cozy upright, replaced the same
day.) Song: a bouncy edit, 12 or 13, not the slowed one.

**Song:** Sia "Snowman" edits the user kept (`../sounds/README.md`):
12 snowman-edit-earphones, 13 snowman-edit-meh, 15 snowman-slowed-lecus.

## Plan (proposed 2026-12-07)

1. **Timing first:** measure the chosen edit's beats; per WALKER.md's rule,
   look for real edits on that audio's page and copy their cut points
   (detector only to extend/check). That fixes how many scenes (likely
   5–6, each ~2.5–4 s) and the clip length to buy (shortest that covers a
   section: 3 s or 4 s).
2. **Images (free):** Flow, Nano Banana 2.1, **16:9**, x4 per world. Shared
   look on every prompt: "Wide 16:9 cinematic fantasy landscape
   photograph, horizon level, hyper-vibrant saturated colors, joyful
   magical winter wonderland … glowing warm golden and candy-colored
   lights, deep sapphire and violet sky, pink and cyan aurora, sparkling
   fresh snow catching rainbow reflections, gently falling snowflakes.
   Epic sense of scale, crisp detail, photoreal, cinematic lighting. No
   people, no text, no watermark." (S1 Sideways note: true 16:9, rotate
   ourselves.)
   Candidate worlds: snow-globe village under a giant glass dome; lantern-
   lit train crossing a frozen viaduct over a glowing valley; endless
   library with snow falling inside; cabin glowing in a blizzard under the
   northern lights; frozen waterfall with a candle-lit chapel behind it;
   Christmas market on a floating ice island; giant sleeping polar bear-
   shaped mountain with a village on its back.
   Review at 2K with crops; regenerate weak ones; user picks.
3. **Video:** Video · Frames · Omni 1.2 Flash · **16:9** · 720p · 3–4 s · x1
   (check "9/12 credits"). Motion prompt shape: "Very slow, smooth push-in
   … snow falls gently, lights flicker warmly, chimney smoke drifts …
   everything else stays still; no people; the buildings stay rigid; calm,
   cozy, dreamy." One clip first, check, then the rest.
4. **Assembly:** `python -m neverplaces.build_walker` works for any
   sideways clip set (intro + clips cut on the hits, 1440x2560, bitrate
   cap). Cover: `../tools/covers.py` (upright crop of the best world).
5. **Cost:** ~5–6 clips × 9–12 credits ≈ 45–70.

## Log

- 2026-12-07: user OK'd the style ("fine with the snowman one") and asked
  that every style's image/video method be recorded for reuse → this file.
- 2026-12-07: first batch, 8 places × 4 (prompts in `../reels/02/prompts.json`):
  glass dome, train viaduct, floating market, giant snowman, ornament
  forest, ice palace, galaxy lake, gingerbread town. Vibrant and on-brief.
  Faults: 2 of 8 prompts silently didn't start in a batch of 8 (re-queued;
  check every tile appears); the shared look line puts a pink/cyan aurora in
  almost every sky, so the set looks samey: vary the sky per world (galaxy,
  moon, star, sunset clouds) next time. Shown to the user as a numbered
  sheet in the Flow tab; waiting for picks.
- 2026-12-07, **round 1 rejected** by the user: "they don't really scream
  Sia … color scheme messed up, more Christmas themed". Research (top Reels
  on Sia's Snowman audio, 1.5M Reels): the winners (1.9M, 2.3M, 3.6M views)
  are **real Christmas snow**: heavy snowflakes at night, warm golden
  streetlights, Christmas markets with carousels (Vienna), chandeliers over
  a street, reindeer, snowy pines, a lit tree indoors; the earphones edit's
  source Reel is a red cabin on a snowy fjord in daylight. Palette = **snow
  white + warm gold + deep Christmas red + evergreen + navy night**; no
  neon. **Lesson: before inventing a palette, look at what the song's top
  Reels look like.**
- **Round 2** (Christmas palette, prompts in `../reels/02/prompts.json`
  "round2_*"): giant carousel, skyscraper tree, forest train, chandelier
  avenue, red cabin fjord (daylight), giant snow globe with red ribbon,
  reindeer lake, giant snowman (red scarf). Flow fault: in a batch of 8 the
  **last 2 never start**: queue at most 6 at once, then the rest.
  Waiting for the user's verdict.
- **Round 3** (user: hyperrealistic + more Christmasy): camera-and-lens
  wording ("full-frame, 24mm, true-to-life materials, real snow, real lens
  bokeh, not CGI") + saturated crimson/emerald/gold, on **Nano Banana Pro**
  (also 0 credits). Result: clearly more real and more Christmas (red velvet
  bows, garlands, brass bells). Trade-off seen: realism pulls the
  impossible scale down (snow globe and carousel read near normal size);
  push scale words harder if the user wants it bigger. Waiting for picks.
- **Self-critique of round 3** (asked "is this the best we can do?"): no:
  Christmas-card look (hook gone with the scale), every image centered
  front-on, flat (no foreground), even lighting, no story. **Round 4**
  (prompts below in `../reels/02/prompts.json` "round4") fixes all five:
  storyline arrival train → giant carousel market → chandelier avenue →
  mountain snowman → skyscraper tree → reveal: a mountain-sized snow globe
  holding the whole town; low angles, near-foreground branch/lantern/
  garland, leading lines, toy-sized real objects for scale, blue hour
  warm-vs-cold with rays and mist. The brief-first checklist now lives in
  `README.md`.
- **Rounds 4–6 (iterating until satisfied, user: "keep iterating, they're
  free"):** round 4 got composition/light/story right; carousel, globe,
  snowman and tree still read normal-sized. Re-prompted each with explicit
  size anchors (the exact phrases are in `../reels/02/prompts.json`
  "scale_fixes_that_worked"); all four then read colossal. Every pick
  checked at full size (1376x768 canvas overlay). **Final six, story
  order:** arrival train → giant carousel market → chandelier avenue →
  mountain snowman → skyscraper tree → mountain-sized snow globe reveal.
  Recurring red-bow foreground in 4 of 6 (a deliberate thread; swap one if
  it feels repetitive). Waiting for the user's OK, then song version +
  timing, then video.

## Song + timing decided (2026-12-07)

- User: the six worlds fit "our other Christmas song" better than Snowman:
  it is **02, the Christmas bells sound** (rank.sss original audio
  30412664744990701, 11.8 s). Snowman gets its own bouncier set later.
- **Cuts copied from rank.sss's own 7.6M Reel on this audio** (DfHoldgoC1i;
  audio match 0.93, same start): a cut every ~1.03 s: 0.63, 1.63, 2.63,
  3.67, 4.70, 5.73, 6.73, 7.77, 8.80, 9.80, 10.80 (12 scenes, also
  sideways, subtle motion per scene). The user had guessed "fairly fast".
- **Our Reel 02 fits the original 11.8 s, no loop:** intro until the cut
  at 4.70, then the six worlds at 4.70 / 5.73 / 6.73 / 7.77 / 8.80 / 9.80,
  end 10.80 (≈11 s Reel). The 31 s loop (`../sounds/ranksss-art-break-loop.m4a`)
  stays as an option for a longer cut.

## Animation plan (written before generating, 2026-12-07)

Each scene is on screen ~1.03 s, so the motion must read in one second:
one strong, real-world motion per scene + falling snow + the same slow
push-in on every clip so the cuts feel like one journey. Shortest clip that
covers a section = **3 s (9 credits)**; use its liveliest 1.03 s (skip the
first ~0.4 s, which often still matches the start frame). 6 × 9 = 54
credits. Start frames: the 2K downloads of the six final picks, uploaded.

Prompt shape actually used (exact six in `../reels/02/prompts.json` →
"video"): **the world's own motion first** (Endless Place lesson: otherwise
Omni only moves clouds) → "The camera pushes in steadily and smoothly
toward the [subject], a clearly visible forward move, and [the foreground
bow branch / lamp / lantern] slides gently out past the left edge of the
frame." → "Snowflakes fall steadily close to the camera. The [named solid
things] stay completely rigid in shape: no bending, warping or morphing. No
cuts. Photoreal, magical, joyful. No text, no watermarks." Why "clearly
visible" instead of "slow": rank.sss's own shots move the camera a lot
within each 1 s shot (checked with start/end frame pairs); a slow push-in
would look like a still at this cut speed.

| Scene | The one motion that must read in 1 s |
|---|---|
| 1 arrival train | thick white steam billows up from the chimney, the train rolls slowly toward the camera, lantern flames flicker |
| 2 carousel | the carousel turns, horses rising and falling, its bulbs twinkling |
| 3 chandelier avenue | the chandeliers sway gently on their chains, crystals glittering, the light rays shimmering in the snow |
| 4 giant snowman | clouds drift across his chest, his scarf ripples in the wind, the lantern flame flickers |
| 5 giant tree | its lights twinkle and sparkle in a spiral, light beams sweep slowly, clouds drift past |
| 6 snow globe | snow swirls inside the glass, the tiny train circles the base, clouds drift around it |

Test scene 1 first, check it frame by frame, then the other five.

## Clips + assembly: what worked (2026-12-07, waiting for the user's OK)

- **All six clips came out usable on the first try** (54 credits, no
  rerolls). Checked with 8-frame sheets plus full-res crops of the risky
  parts: locomotive, chandeliers, snowman scarf, globe glass. Nothing
  warped; the scarf flutters (it gets shorter after ~2 s, outside the used
  window); the tiny train on the globe's base circles with steam by itself.
- What each clip does: train rolls forward with billowing steam while the
  bow tree slides out (~1.6 s); carousel turns, branch slides out; avenue
  is more a sideways glide past the bow lamp than a forward move (still
  reads); snowman push-in past the lantern; tree push-in past the bow
  branch; globe push-in from the ridge.
- **Window used: 0.4 s → 1.43 s of every clip at 1x** (`edit.json`). At
  1x the motion already reads in 1 s, so no speed-up (snow would look
  sped up).
- Song 02 is mastered loud (−9.6 LUFS), hence `gain_db −6.9` → −16.5.
- **Music swell into the first world (user's idea, 2026-12-07):** `edit.json`
  `"fade_in": 4.70` (= the first cut) and `"fade_from_db": -32` (−24 was
  "a tiny bit" too gentle, user). The level rises in a straight line in dB
  under the intro and is at full volume exactly when the train hits.
  Measured at −32: −54 dB at 0.3 s, −40 at 2.3 s, −21 at 4.0 s, full (−18)
  at 4.7 s. First try was ffmpeg `afade`
  `curve=cub`: the first ~2 s were silent (−80..−40 dB), which risks
  scrolls during the intro. Use the dB-linear swell on any Reel whose intro
  runs over the song.
- Built with `python -m neverplaces.build_walker neverplaces/reels/02`
  (the walker builder works for any sideways cut list): 10.8 s,
  1440x2560, ~11 Mbps.
- **Cover:** center crops miss off-center subjects, so `covers.py` now
  takes an x (0–1): `python neverplaces/tools/covers.py neverplaces/reels/02 5-tree 0.66`
  (the tree over the cathedral; the globe crop lost its sense of scale).
- Caption draft (`caption.txt`): "Which Christmas world would you visit? 🎄"
  + #christmas #winterwonderland #christmasvibes #fantasyworld #aiart.

Faults on the way:
- After going back to the grid, Flow's tile `img` srcs change (new signed
  `/asb/` URLs), so a saved src no longer finds the tile. Re-list the
  tiles, and when labels repeat (9 "Giant Christmas tree in town"), draw
  the candidates numbered on a canvas and `screenshot` just that canvas
  element (a full-page screenshot timed out; the element one didn't).
  Then compare with the approved sheet.
- Video tiles can get the same name as an image ("Snow globe in snowy
  valley"): the download menu tells them apart (1080p vs 2K).

