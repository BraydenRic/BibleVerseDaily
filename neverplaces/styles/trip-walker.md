# "How was your trip?" walker (vertical, beat cuts on song 24)

User, 2026-12-08: an AI version of the viral "how was your trip?" Reels on
song 24 ("MAMA MA (Instrumental Slowed)"), option 1 (one continuous walker
composited over swapping worlds), and **the walker changes clothes to match
each world**. Test images first. Reference measurements: `../../docs/style-library.md`
→ "How was your trip?" walker.

## TEMPLATE: make the next trip walker Reel (approved 2026-12-08)

**Status: proven template.** Reel 04 v6 approved by the user ("this is the
one"), scheduled Dec 10 12:00 on all three. Everything below is the exact
recipe; the dated sections further down are the history (faults and why).

**What it is:** vertical 9:16, 13.7 s, song 24. A traveller (long wavy
dark-brown hair) smiles at the camera with her passport in front of a glowing
doorway on a misty cliff, turns and walks in; on the drop she's seen from
behind walking through a new impossible world **in a new outfit on every
big beat** (13 worlds), with a depth-parallax push on each world.

### Make each one look new (user, 2026-12-08)
"When we recreate a similar reel we don't want to copy it exactly … it
should look actually different and unique." The template fixes the
**technique**, never the content. Keep: song timing method, cut checking,
green-screen walker + keying, depth parallax, intro join matching, posting
steps. **Change every time, and write the choices in the brief:**
- **A theme for the whole set** instead of "13 random worlds": e.g. only
  winter, only ocean/underwater, only cities of the future, only
  storybook/fairytale, only space, only one colour per world (a colour
  run), seasons in order, day → night across the Reel.
- **A different traveller:** another person (a man, a couple, a kid with a
  backpack, someone with red or blonde hair, a dog walking beside her), so
  the account doesn't look like one recycled girl. Keep that one person the
  same inside the Reel.
- **A new intro idea** instead of the passport + cliff doorway: stepping
  out of a plane door, a train pulling into a glowing station, opening a
  wardrobe, an elevator whose doors open onto light, falling asleep on a
  plane, a suitcase that opens into a world. Still: face the camera first,
  then enter it right on the drop.
- **Outfits tied to the theme** (snowsuits for the winter set, swimwear and
  sarongs for the ocean set) and no outfit repeated from an earlier trip Reel.
- **A different finale** and colour arc (Reel 04: cool night → warm bright
  sunflowers; next time e.g. bright day → one dark starry world).
- **A different song**, or song 24 with a new beat section (its big hits
  continue every 0.57 s to ~27 s; re-measure if the start moves). Song 25
  "Two Different Worlds" is saved for later.
- **New caption hook and cover** (not "how was your trip?" every time).
- Self-check before generating: put a frame of the new brief next to
  Reel 04's cover and worlds. If a viewer would say "I've seen this one",
  change more.

### Costs and time
13 walk clips × 9 = **117 credits** (reuse the intro clips) or **+24** for a
new portal intro (portal 5 s = 15, continuation 3 s = 9). Images are free.
About 2–3 h of session time; render ~3.5 min.

### 1. Brief (in this file, before generating)
Pick 13 worlds + 13 outfits. Rules: every world different from the others
**and from earlier trip Reels** (Reel 04 used: floating-island bridge, ice
cavern, neon rain alley, desert road between colossal statues, underwater
glass tunnel with whales, cherry-blossom path to a pagoda, endless library,
aurora over a frozen lake, autumn giant trees with a cabin, moon walkway
under a ringed planet, glass bridge to a floating castle, lantern lake,
sunflower field at sunset). Order: varied light, cool/night worlds through
the middle, **warm and bright for the last one** (the finale). Outfits: **no
green, no yellow** (the despill turns yellow orange), no hats except world 1,
light colour on her matching her world.

### 2. Images (Google Flow, **Nano Banana 3**, 9:16, **2K**, **x2** per prompt, 0 credits)

> **Model: always the newest (user, 2026-12-09: "we shouldn't make this
> mistake again, lock in").** Reel 04 used 2.1 only because Pro was
> rate-limited that day. A/B on Reel 08's walkers (same prompts): Nano
> Banana 3 = 1530×2720 vs 768×1376, half the semi-transparent edge pixels
> after keying (~1.2% vs ~2.2%), 0 green left on him, the same man in every
> image → NB3 for worlds AND walkers. Images download at full size by
> fetching the tile's `img.src` with `=s512-rw` → `=s0` in the page (the
> grid's DOM order isn't stable, so pick by media id, not by tile index).
> When a newer model appears, A/B it again and update this line.
- **World:** "Tall vertical cinematic photograph, 9:16, no people. A long
  straight [path] runs from the bottom center of the frame to a vanishing
  point in the exact middle, [world]. [Big light source] directly ahead at
  the far end, so the scene is back-lit [and the light catches the path].
  Camera at chest height, symmetrical, deep perspective, the lower middle of
  the frame is just the empty [path]. Photoreal, magical, highly detailed."
  Pick: path vanishing dead center, light behind where her head will be,
  depth along the path. Add a small real object for scale if the world is
  "giant" (the cabin under the giant trees).
- **Walker:** "A young woman with long wavy dark-brown hair, smooth and neat
  with no flyaway strands, seen from directly behind, walking away from the
  camera, framed tightly from the waist up, centered, her head at about 40%
  from the top of the frame. She wears [outfit], no hat. Soft [warm amber /
  cool white-blue / …] light from ahead gives a subtle edge on her
  shoulders, no glowing halo, no backlit frizz. Background perfectly flat
  pure green (#00FF00), evenly lit, no shadows, no objects, no green
  reflections on her. Photoreal." Pick the waist-up one on even green (the
  other often comes back full length or on pale green).
- Downloads: open the tile → Download → **2K Upscaled** (1536×2752). If a
  screenshot of the opened image times out, download both and compare
  locally. Files: `worlds/NN-name.jpg`, `walkers/NN-outfit.jpg`.
- **Check each pair before any credits:** `composite()` from
  `tools/walkercomp.py` with `area=0.31` → `comps/NN.jpg`; must have 0
  green pixels and the same size/head height as the others.

### 3. Clips (Flow video, 9 credits each)
Settings, **read them before every clip** (they revert): Video · **Frames**
· 9:16 · 720p · 3 s · **x1** · Omni 1.2 Flash · the bar says "9 credits".
Start → Upload media → the walker jpg (click the asset twice). Prompt, same
for every outfit: "She walks steadily away from the camera with a natural,
relaxed stride: her hips and shoulders sway, her arms swing gently, her
[clothes] and long hair move with every step. The camera follows right
behind her at exactly the same distance, a smooth tracking shot, so she
stays the same size in the exact center of the frame the whole time. The
background stays perfectly flat, uniform pure green (#00FF00) the whole
time: no floor, no shadows, no objects, no light changes. No cuts.
Photoreal." Download **720p Original size** (superseded 2026-12-11: Flow's 1080p upscale adds a wormy texture; `build_tour.py` upscales the 720p original with Real-ESRGAN to 1440x2560 itself, see `docs/google-flow.md`) → `clips/NN.mp4`. All 13 of Reel
04's worked first time.

**Portal intro** (only for a new one): image "Vertical cinematic
photograph, 9:16. A young woman with long wavy dark-brown hair, wearing a
flowing white linen sundress and a wide straw hat, stands facing the camera
with a warm excited smile, holding up a passport and a boarding ticket.
Right behind her stands a tall glowing doorway frame alone on a misty cliff
top at dusk; through the open doorway you can see a bright golden world of
floating islands and waterfalls at sunrise, its warm light spilling out
around her. Around the cliff: deep blue dusk sky, mist, the first stars.
She is centered, framed from the knees up, the doorway centered behind
her. Photoreal, cinematic, magical, rich detail. No text." → 5 s clip (15
credits): "She smiles excitedly at the camera holding up her passport and
ticket, then turns around and walks into the glowing doorway behind her,
stepping through into the golden light of the floating-island world beyond
until the light swallows her. The camera stays still. The stone doorway and
the cliff stay completely rigid, mist drifts slowly around the cliff, the
warm light from the doorway flickers softly. No cuts. Photoreal, cinematic,
magical. No text." → `clips/portal.mp4`; its last frame → 3 s (9 credits):
"She keeps walking forward through the glowing doorway into the bright
golden light and disappears completely into it; the light flares brighter
and fills the whole doorway with sparkles. The camera stays still. The
stone doorway and the cliff stay completely rigid, mist drifts slowly. No
cuts. Photoreal, cinematic, magical. No text." → `clips/portal2.mp4`.
World 1 should match the world seen through the doorway.

### 4. Assemble: copy `reels/04/trip.json`, change only the file names
Everything timed is already in it and verified: song 24, `song_start`
2.237, `gain_db` −8.3, intro = portal 0–4.96 s at 1.1x + portal2 at 1.1x
with `zoom_per_s` 1.0303, `match: true`, `xfade_frames: 3`,
`intro_blend: true`; **cuts (song seconds) 9.11 9.69 10.26 10.83 11.40
11.97 12.54 13.11 13.40 13.68 14.25 14.81 15.38, end 15.95** (the 13.40
extra = the song's doubled hit); shot `start` 0.4; `area` 0.31, `near`
0.30, `far` 0.03, `dolly_seconds` 1.0, `fade_out` 0.45. More or fewer
worlds = add/remove one 0.57 s beat at the end (the big hits keep coming
every 0.57 s to ~27 s; check new ones on the waveform).

    python -m neverplaces.build_trip neverplaces/reels/NN   # scratch venv python (needs the depth model)

The depth model needs a venv with `torch` (CPU), `transformers`, `numpy`,
`pillow`, `scipy` (+ `matplotlib` for the check); it caches
`worlds/*.depth.png` (commit those).

### 5. Check (never skip)
- `python neverplaces/tools/cutcheck.py reels/NN/reel.mp4 chart.png`:
  every cut within ~0.05 s of a big hit (Reel 04: 13/13).
- Loudness about −16 LUFS (`ffmpeg -i reel.mp4 -af ebur128 -f null -`).
- Look at a frame from every world: key clean, she's centered, same size.
- Send the video to the user; only their OK makes it a post.

### 6. Package and schedule
`reel.mp4` (render straight to it, `"out": "reel.mp4"`), `cover.jpg` = the
frame at 0.3 s (her smiling with the passport: the hook), `caption.txt`
"how was your trip? ✈️ which world would you stay in?" + 5 hashtags
(`#travel #fantasyworld #dreamworld #aiart #howwasyourtrip`), `post.json`
`{"not_before": "YYYY-MM-DDT12:00"}`; commit + push (the cover must be on
GitHub before posting). TikTok: `tiktok-serve` + `tiktok NN
YYYY-MM-DDT12` batch in the never.places TikTok Studio tab; on 2026-12-08
the **music copyright check was off** and the batch stopped at its guard:
switch it on, wait ~30 s for "No issues found" ×2, then Schedule.

## Brief (written before generating, 2026-12-08)

- **Format:** sideways 16:9 like the reference (and our walker Reels). Hook =
  our rotate intro through the song's quiet build, first world on the drop,
  then a new world every ~0.64 s (copy the reference's cuts).
- **Walker:** one recurring traveller seen from directly behind, hips up,
  centered, head at ~40% from the top, bottom-anchored (the reference frames
  her the same way). Identity = long wavy dark-brown hair (the only thing a
  back view shows). Generated on flat #00FF00 green, keyed out.
- **Outfit per world group:** each outfit = one 3 s green-screen walk clip
  (~9 credits), so outfits change per group of worlds, not every cut.
- **Worlds:** empty plates, a straight path/bridge/corridor to a central
  vanishing point, the lower center clear for the walker, **lit from ahead**
  (the light at the end of the path) so the walker's rim light can match.
- **Light match:** each walker image gets the rim-light colour of its world
  (warm gold / icy white-blue / magenta-cyan).
- **Model:** Nano Banana 2.1 (Pro hit its usage limit on 2026-12-08), x2.

Test set: 1 golden floating-island bridge + white linen dress & straw hat;
2 ice-crystal cavern path + long cream wool coat; 3 neon rain alley + black
leather jacket.

## Test 1 (2026-12-08): images, 0 credits

Files: `../reels/04/test/` (world-bridge/ice/neon, walker-dress/coat/jacket,
comp-*.jpg). Tool: `python neverplaces/tools/walkercomp.py <walker> <world>
<out>` (key, scale/place, grade, light wrap; same code will run per video
frame). Nano Banana 2.1, 16:9, x2.

What worked:
- World prompt: "Wide cinematic photograph, 16:9, no people. A long
  straight [path] runs from the bottom center of the frame to a vanishing
  point in the exact middle, [world]. [Light] directly ahead at the far
  end, so the scene is back-lit … Camera at chest height, symmetrical,
  deep perspective, the lower middle of the frame is just the empty path."
  All 6 images usable; picks: bridge #10, ice #8, neon #7.
- Walker prompt: "A young woman with long wavy dark-brown hair, smooth and
  neat with no flyaway strands, seen from directly behind, walking away …
  framed from the hips up, centered, head at ~40% from the top … She wears
  [outfit]. Soft [colour] light from ahead gives a subtle edge on her
  shoulders … no glowing halo, no backlit frizz. Background perfectly flat
  pure green (#00FF00) … no green reflections on her." Same hair reads as
  the same person across outfits.
- Composite: head top at 42% of the frame, bottom-anchored, centered,
  colour graded half-way toward the world, 0.6 light wrap. Zero chroma-green
  pixels left.

Faults:
- "A **bright** golden rim light outlines her hair" → glowing flyaway hair
  painted yellow-green on the green screen: a lime halo no keying could
  remove (tried: un-mixing the screen colour, capping green under red for
  warm pixels, a tighter key: all kept in the tool, all only reduced it).
  Fix was the prompt: soft rim, smooth hair, "no glowing halo, no backlit
  frizz". Never ask for strong rim light on a green screen.
- The walker framing varies (the dress one came back knee-up, the others
  hip-up), so with the same head height she looks smaller in it. Ask for
  "framed tightly from the waist up" and check sizes before the clips.

## Test 2 (2026-12-08): walking clip, 9 credits

- Flow: Video · Frames · Omni 1.2 Flash · 16:9 · 720p · 3 s · x1 = 9 credits
  (Flow had x2 = 18 left over from images: check every time). Start frame =
  `test/walker-dress.jpg` uploaded. Prompt (worked first time): "She walks
  steadily away from the camera with a natural, relaxed stride: her hips and
  shoulders sway, her arms swing gently, her dress and long hair move with
  every step and her hat bobs slightly. The camera follows right behind her
  at exactly the same distance, a smooth tracking shot, so she stays the
  same size in the exact center of the frame the whole time. The background
  stays perfectly flat, uniform pure green (#00FF00) the whole time: no
  floor, no shadows, no objects, no light changes. No cuts. Photoreal."
  Result: centered, constant size, flat green all 3 s (`test/walk-dress.mp4`,
  1080p upscale, 24 fps).
- Composite: `python neverplaces/tools/walkercomp.py test/walk-dress.mp4
  test/world-bridge.jpg test/walk-bridge.mp4 --push 1.08`: each frame keyed;
  scale, position and colour grade fixed from frame 0 (so only her own
  movement shows); the world pushes in 8% over the clip around the vanishing
  point. ~40 s for 72 frames.
- Preview with intro: `python -m neverplaces.build_walker neverplaces/reels/04
  edit-test.json` → `test/preview-walk.mp4`: song 24 from 3.69 s so the
  approved 5.06 s intro ends exactly on the drop (song 8.75 s), gain −7.6 dB
  (song is −8.9 LUFS) → −16.5. (At song_start 4.65, the original's start,
  the intro shrinks to 4.1 s and the headphones card shows only 0.7 s.)
- Faults: Chrome still held the downloaded clip, so `mv` from Downloads
  failed with "Permission denied": copy it, delete later.
- Keep test outputs out of `reels/04/reel.mp4` (posting is on).

## User verdict on test 2 (2026-12-08)

- "Looks weird cuz the background isn't moving": a slow uniform 8% zoom on
  a still has no parallax (near rail and far islands move at the same rate)
  while she walks, so it reads as a person on a photo. Needs real depth
  motion (near things passing faster than far things).
- **Not a rotate-your-phone Reel: make it vertical 9:16** with a different,
  creative intro for the song's slow build (Flow-generated or otherwise).
  So: walker plates/clips and worlds in 9:16; no rotate card.
- Decided (user, 2026-12-08): **intro = "traveller at a portal"** (she
  faces the camera in front of a glowing doorway with a passport/ticket,
  then turns and steps through it on the drop; a Flow video), and
  **background motion = free 3D depth parallax** (depth map per world, the
  camera dollies forward through it, near things pass faster than far).

## Test 3 (2026-12-08): vertical + depth parallax, 0 credits

- Depth: Depth Anything V2 Small (`depth-anything/Depth-Anything-V2-Small-hf`)
  through transformers, CPU torch (installed in a scratch venv:
  `pip install torch --index-url https://download.pytorch.org/whl/cpu` +
  `pip install transformers librosa`); ~1 s per image, cached as
  `<world>.depth.png`. The bridge map was clean (bridge near, islands mid,
  sky far).
- `neverplaces/tools/parallax.py` (Dolly): camera moves toward the centre;
  magnification 1/(1 − t·(far + (near − far)·depth)), far 0.03, near 0.30
  over the shot; backward warp with 4 fixed-point steps; rendered at 1.25x
  then downsized. No tearing at the frame edges.
- `python neverplaces/tools/walkercomp.py test/walk-dress.mp4
  test/world-bridge.jpg test/walk-bridge-parallax-v.mp4 --parallax --size
  1080x1920` (run with the venv's python), ~70 s for 72 frames.
  Preview with the drop audio: `test/preview-parallax-vertical.mp4`.
- How many worlds: the 6.2M original has ~19 shots because it runs 17.5 s;
  the user doesn't want 20. Plan ~10 worlds at the original's 0.64 s pace
  (Reel ≈ 5 s portal intro + ~6.5 s), or fewer at 1.28 s each.

## Full plan (user, 2026-12-08: "go ahead … change the outfit on every beat")

Vertical 9:16. Portal intro (5.06 s, song 24 from 3.69 s) → on the drop
(song 8.75 s) 10 worlds, one every ~0.64 s (copy the original's cuts: song
8.75, 9.38, 10.02, 10.68, 11.35, 11.98, 12.65, 13.25, 13.85, 14.55, end
15.15), a new outfit in every world. Reel ≈ 11.5 s.
Credits: 10 walk clips × 9 + portal ~15 ≈ 105 (≈ 160 left before).

| # | World (9:16, path to the centre, lit from ahead) | Outfit (never green) | Light |
|---|---|---|---|
| 1 | stone bridge between floating islands, sunrise | white linen sundress, wide straw hat | warm gold |
| 2 | path through a colossal ice-crystal cavern | long cream wool coat | cold white-blue |
| 3 | rain-soaked alley in a vertical neon megacity | black leather jacket, dark hoodie | magenta + cyan |
| 4 | road between colossal ancient desert statues, sunset | sand linen wrap dress, silk headscarf | orange sunset |
| 5 | glass tunnel on the sea floor, giant whales overhead | light blue linen shirt dress | deep blue |
| 6 | cherry-blossom path to a mountain-sized pagoda | pink silk kimono-style jacket | soft pink |
| 7 | endless library corridor, shelves to the sky | camel trench coat | warm lamplight |
| 8 | frozen lake path under huge northern lights | red wool coat, white scarf | violet aurora |
| 9 | forest of giant glowing autumn trees | burnt-orange knit sweater | amber |
| 10 | walkway on a moon, a giant ringed planet ahead | silver metallic jacket | cool white |

Portal intro image: the same woman FACING the camera in the white linen
dress and straw hat (= world 1's outfit), holding a passport and a boarding
ticket, in front of a tall glowing doorway standing alone on a misty cliff
at dusk; inside the doorway a glimpse of golden floating islands. Video
(5 s): she smiles, turns around and walks through the doorway.

## Image set built (2026-12-08), waiting for the user's OK before clips

`../reels/04/worlds/01..10`, `walkers/01..10`, `portal.jpg` (all 9:16 2K,
Nano Banana 2.1, x2), still composites in `comps/` (+ sheet sent).
Picks per batch noted in the session; prompts = the templates above with
the table's world/outfit/light. Downloading 21 picks: one helper that
finds a tile by its img src, then Download → 2K, `back` (srcs stayed valid
this time); files arrive in click order, so rename by `ls -tr`.

Faults fixed in `tools/walkercomp.py`:
- **Green spill inside the hair and white cloth** (dark-green backdrops):
  brown hair came out olive, a white scarf mint. Fix: "average despill"
  (green ≤ mean of red and blue everywhere; no outfit is green) and the
  world colour match may never raise green above red/blue.
- **Size jumps** from different framings (knees-up vs hips-up): size her by
  her visible area instead (`area=0.31`: √area = 0.31 × frame height),
  bottom-anchored, centered.
- Autumn forest: asked twice for skyscraper-sized trunks, still normal big
  trees (used as is: the calm world in the set).

## Reel 04 v1 built (2026-12-08), waiting for the user

- Credits: 10 walk clips × 9 + portal 5 s × 15 = 105. All 11 clips worked
  first time (same walk prompt for every outfit: "She walks steadily away …
  her clothes and long hair move with every step … stays the same size in
  the exact centre … background stays perfectly flat pure green …").
  Portal prompt: "She smiles excitedly at the camera holding up her passport
  and ticket, then turns around and walks into the glowing doorway behind
  her … until the light swallows her. The camera stays still. The stone
  doorway and the cliff stay completely rigid …" → turns at ~1.6 s, enters
  at ~4.9 s, golden sparkles: lands exactly on the drop.
- Autumn redo that worked: two mountain-sized trunks + "a tiny wooden cabin
  with a lit window at the foot of an even bigger tree, showing the immense
  scale" (scale anchor).
- Downloads: video tiles' previews change after opening one, so finding a
  tile by its src fails; open by grid position instead (stable while
  nothing new is generating). Files come in click order (`ls -tr`).
- Build: `neverplaces/build_trip.py` + `reels/04/trip.json` (run with the
  scratch venv python for the depth model): portal at 0.98x to 5.06 s, then
  each shot = walk clip from 0.4 s keyed over its world with the depth
  dolly over the shot; cuts = the original's song times 8.75 … 14.55, last
  shot held to 16.17 (1.6 s) so it lands. ~4 min render. 12.47 s.
- Loudness: song 24 is hotter after the drop: −7.6 dB gave −14.9 LUFS;
  **−9.2 dB → −16.5**.
- Output is `reels/04/preview-v1.mp4` (not reel.mp4: posting is on).

## v2 (2026-12-08): user feedback on v1

User: "the woman should go farther into the door before we start", "it
doesn't swap scenes on every beat like it should", "the beats change midway
… there's a section that goes faster".
- **The reference's cut times were wrong for our song.** Copying the 6.2M
  Reel's cuts (aligned at score 0.73) put the first cut 0.36 s before the
  real drop and drifted off (their spacing 0.64 s vs this song's beat 0.57 s,
  105.5 BPM). Measure the song itself (librosa onsets, full band + <150 Hz):
  **the drop is song 9.11 s** (biggest bass hit). Lesson: a reference's
  cuts are only usable when the audio alignment is good (Reel 02's was 0.93).
- **Song 24's bar (2.28 s) has 6 hits:** 0, 0.43, 0.86, 1.15, 1.43, 1.72 s
  (two slower, then a quick run 0.28 s apart = "the faster part"), the
  next bar at 2.28. Cut on every hit: 9.11 9.54 9.97 10.26 10.54 10.83
  11.39 11.82 12.24 12.53, last world (moon) held to the next bar, 13.66.
  Verified in the render: every cut within 1 frame of its hit.
- **Portal continuation:** last frame of `clips/portal.mp4` → new 3 s clip
  (9 credits): "She keeps walking forward through the glowing doorway into
  the bright golden light and disappears completely into it; the light
  flares brighter and fills the whole doorway with sparkles …" → she
  dissolves at ~2 s, sparkle burst at 2.5 s. Intro = portal at 1.15x
  (4.31 s) + continuation 0–2.5 s = 6.81 s, so song_start 2.30. Join is
  smooth (frame step 2.6 vs median 1.6).
- `build_trip.py`: intro is now a list of segments; dolly speed is
  constant in seconds (`dolly_seconds` 1.0) so 0.28 s shots don't lurch.
- Loudness with the longer quiet intro: −8.3 dB → −16.5 LUFS.
- Credits used on Reel 04 so far: 9 (test) + 105 + 9 = 123.

## v3 (2026-12-08): user "the timing is completely off … the beats are extremely noticeable"

- **v2's onset-detector cuts were wrong:** librosa onset peaks mix the big
  808/kick hits with hats and snares; v2 cut on the small in-between sounds
  (9.54, 9.97 …). And v2's "verification" compared the render to the same
  numbers: circular. **Method that works: draw the waveform envelope (and a
  spectrogram) and read the big hits off it.** Song 24: one big hit every
  0.57 s from the drop (9.11, 9.69, 10.26, 10.83, 11.40, 11.97, 12.54,
  13.11), one doubled hit at 13.40 (the "faster" bit; the 6.2M original puts
  quick flash cuts there too), 13.68, 14.25 … steady to ~27 s.
- Cuts v3: 9.11 9.69 10.26 10.83 11.40 11.97 12.54 13.11 13.40 13.68,
  end 14.25 (every beat a new world, the 10th lasts one beat).
- **Verification that is not circular:** from the rendered file, detect the
  video cuts (frame differences) and draw them as red lines over the same
  file's audio envelope (`/tmp/.../v3check.png` method): every line must sit
  at the start of a big spike. v3 passed. Do this for every beat-cut Reel.
- **Portal join "camera goes from slowly following her to stopped":**
  measured the first clip's push-in (1.0075 per 6 frames at 24 fps from
  ~2 s on); the continuation was locked off. `build_trip.py` intro segments
  take `zoom_per_s` (digital push-in): 1.0303/s on the continuation, both
  clips at 1.1x → the rendered push-in is 1.007 per 6 frames before AND
  after the join. Intro 6.87 s, song_start 2.237.
- Reel v3: 12.0 s, −16.3 LUFS (gain −8.3 dB), `reels/04/preview-v3.mp4`.
- User asked whether more clips are needed for more beats: with every beat
  cut, 10 worlds cover the drop to 14.25; more worlds = 9 credits each
  (~40 credits left).

## v4 (2026-12-08): user "clean clean" on v3, plus two notes

1. "It cuts off a bit abrupt … add one more clip at the end and extend the
   song that last beat": 11th world = glass bridge with golden edges over a
   sea of sunset clouds toward a colossal floating castle (`worlds/11-castle`,
   pick 3 of 2×2) + lavender silk slip dress (`walkers/11-lavender`, pick 1),
   walk clip `clips/11.mp4` (9 credits). Cuts … 13.68, **14.25 (castle),
   end 14.81**, `fade_out` 0.45 s. Tried holding the castle two beats to
   15.38 first: the big hit at 14.81 then went uncut (visible on the
   cut-vs-waveform chart), against "a new world on every beat", so one beat
   it is, ending as the next beat lands.
2. "The second walking intro clip seems a tiny bit different": measured the
   join: portal2 (generated from a still frame) was **twice as sharp** as
   portal's end (Laplacian 17.9 vs 9.1) and a bit more contrasty (std 67 vs
   63). `build_trip.py` intro segments take `blur` / `contrast`: portal2
   `blur 0.65, contrast 0.97` → sharpness 9.0 → 9.9 across the join (was 9 →
   18). Lesson: a continuation clip made from a frame always comes out
   crisper; match it.
- v4: 12.57 s, −16.2 LUFS, `reels/04/preview-v4.mp4`; chart: every cut on a
  big hit. Credits on Reel 04: 9 + 105 + 9 + 9 = 132.

## v5 (2026-12-08): user "just about perfect" on the intro join; "add 1 more clip at the end for 1 more beat"

Brief (written before generating):
- **12th world, the finale:** lantern lake. A long straight wooden boardwalk
  over a vast mirror-calm lake at blue-hour twilight, thousands of warm
  glowing paper lanterns rising into the deep blue sky and mirrored in the
  water, misty mountains either side, a big warm glow of lanterns straight
  ahead (back-lit). Different from all 11 worlds (no other water-at-night or
  lantern world); warm gold on blue after the castle's lavender sunset.
- **Outfit 12:** long flowing ivory chiffon dress with a soft cream knit
  shawl, no hat (like 09–11). Light on her: soft warm amber. Ivory keys
  cleanly (average despill keeps it from going mint).
- Nano Banana 2.1, 9:16, **x2** per prompt (user rule), 2K downloads;
  walk clip = the usual walk prompt, Omni 1.2 Flash, 9:16, 3 s, 9 credits.
- Cuts: … 14.25 (castle), **14.81 (lanterns)**, end **15.38** (next big
  hit, 0.57 s on) with the same 0.45 s fade; verify on the cut-vs-waveform chart.
- Result: world `worlds/12-lanterns.jpg` (pick 1 of 2: its boardwalk catches
  the lantern glow and runs deeper; the other's planks were wider/closer),
  walker `walkers/12-ivory.jpg` (pick 2 of 2: waist-up like 09–11; the other
  came back full length), clip `clips/12.mp4` worked first time (9 credits).
  Still composite: 0 green pixels, same size/head height as the castle shot.
- **Intro join, measured fix (no new clip):** the v4 hand settings matched
  sharpness at one scale only. At half size (the detail you see) portal2 was
  still ~28–45% crisper, its colour a touch off (red −1.7), and both intro
  clips repeated a frame every ~8 (24 fps at 1.1x into 30 fps: a small
  stutter). `build_trip.py` now has, per intro segment, **`match: true`**
  (fits blur by bisection on the half-size Laplacian, per-channel gain/offset,
  and luma grain σ from the full-size Laplacian gap, all to the previous
  clip's last frame; portal2 got blur 0.81, gain ≈0.98, grain 2.9),
  **`xfade_frames: 3`** (dissolve in from that last frame; portal2 barely
  moves in its first frames, so no ghosting), and **`intro_blend: true`**
  (mix the two nearest source frames). Across the join now: colour
  continuous, half-size detail 1310 → 1285, frame-to-frame change 3.8 → 1.7 →
  2.1 → 3.2 (was a 6.3 spike). Lesson: measure a join at the scale you see,
  not pixel level (pixel level is mostly the first clip's compression grain).
- v5: 13.13 s, −16.0 LUFS, `reels/04/preview-v5.mp4`; cut check (cuts found
  in the rendered video, drawn over its own audio): 12 cuts, each within
  0.04 s of a big hit, ending as the 15.38 hit lands. Credits on Reel 04:
  132 + 9 = 141.

## v6 (2026-12-08): user "1 more clip tbh and it would be perfect"

Brief: **13th world** = a narrow dirt path through an endless field of
sunflowers taller than a person, toward a huge glowing setting sun on the
horizon (golden hour, warm, bright: the set's finale after the blue lantern
night). **Outfit 13** = flowing black off-the-shoulder maxi dress (no
yellow: the average despill clamps green to (r+b)/2, which turns yellow
cloth orange). Cuts: … 14.81 (lanterns), **15.38 (sunflowers)**, end
**15.95** (next big hit; waveform peak 16.03 like the others' +0.04–0.08).
- Result: world `worlds/13-sunflowers.jpg` (pick 1 of 2: tall sunflowers
  framing the path, sun at the vanishing point; the other had short rows and
  an empty top), walker `walkers/13-black.jpg` (pick 1 of 2: waist-up on even
  green; the other was smaller on a pale green), clip `clips/13.mp4` first
  time (9 credits). Composite 0 green pixels.
- Flow fault: after switching the settings menu Image → Video, the video
  settings had reverted to **Ingredients and x2 (18 credits)**; always read
  the radio states and the credit count ("9 credits") before generating.
  Screenshots of an opened image timed out (>5 s) in this session: download
  the 2K files (free) and check them locally instead.
- v6: 13.70 s, −15.9 LUFS, `reels/04/preview-v6.mp4`; cut check: 13 cuts
  in the video, each within 0.05 s of a big hit, ending as the 15.95 hit
  lands. Credits on Reel 04: 141 + 9 = 150.

## Reel 08 brief (2026-12-09): "Japan dream trip" (Mon Dec 14)

Proven template → straight to the preview (user rule). What changes vs
Reel 04 (self-check: nothing below is in Reel 04):
- **Theme for the whole set:** an impossible trip through Japan (the user
  loves Japanese looks; one normal horizon per world, no curled-overhead
  land, per the look rule). Reel 04's cherry-blossom pagoda path and
  lantern lake are not reused.
- **Traveller:** a young **man** with short tousled black hair (Reel 04 =
  a woman with long wavy brown hair), seen from behind, waist up.
- **Intro:** he faces the camera on a misty mountain top at dusk in front of
  a giant glowing vermilion **torii gate** (Reel 04 = stone doorway on a
  cliff), holds up a train ticket, smiles, turns and walks through into the
  golden world 1 seen inside the gate.
- **Colour arc:** golden sunrise → bright day → red autumn → violet dusk →
  blue snowy night → lantern night → **finale warm golden sunset**.
- **Worlds and outfits** (no green, no yellow, no hats but world 1, no
  outfit from Reel 04):
  1. stone stairs climbing through red torii above a sea of clouds at
     sunrise — cream cable-knit sweater + a wide-brim tan hat
  2. giant bamboo forest corridor with shafts of light — white linen shirt
  3. wooden bridge with giant koi swimming through the bright sky —
     light-blue denim shirt
  4. stone stairs under a tunnel of red maple leaves to a temple —
     burgundy bomber jacket
  5. path of stepping stones across a mirror lake of floating torii at
     violet dusk — indigo yukata
  6. wisteria tunnel, violet light — white T-shirt
  7. snowy hot-spring village street at night, steam, warm windows —
     charcoal wool overcoat
  8. endless corridor of glowing vermilion torii at night — black haori
     jacket
  9. snowy shrine path under stars with a huge volcano and the Milky Way —
     navy down parka
  10. path between rice terraces as thousands of paper lanterns float up —
      grey hoodie
  11. stone-lantern path to a castle on a cliff under a giant full moon —
      dark-red flannel shirt
  12. misty mountain ridge path at dawn, huge pale-pink sun — light-grey
      knit cardigan
  13. finale: path through a field of pink cosmos flowers to a huge golden
      sunset behind a snow-capped volcano — beige linen jacket
- **Caption hook (new):** "which stop would you get off at? 🚃" (not "how
  was your trip?").
- Credits: 13 walk clips × 9 = 117 + new intro 24 = **141**.

## Reel 08 build notes (2026-12-09): what worked, what broke

- Built as briefed: 13 worlds + 13 walkers (Nano Banana 3), 13 walk clips
  (Omni 1.2 Flash, 3 s, x1, 117 credits) + torii intro 5 s (15) +
  continuation 3 s (9) = **141 credits**. Cut check 13/13 within 0.05 s,
  −15.9 LUFS, 13.7 s. `reels/08/trip.json` = Reel 04's with new file names
  and `zoom_per_s` 1.0 (this continuation clip already pushes in ~2%/s by
  itself; Reel 04's 1.0303 would have doubled it).
- **Intro image:** the first try (sunrise everywhere) didn't read as a
  portal. What worked: attach world 1 + walker 1 as ingredients and say
  "It is a dark blue night … ONLY inside the opening of the gate is a
  different world … Outside the gate everything stays night."
- **Flow picker only renders part of the asset list:** an asset further
  down is "not found". Fix: **rename every asset you'll pick** (open
  `/edit/<media-id>`, "Editable text" box, Enter, then **wait ~3 s or the
  rename is lost**; check with a reload) and search the name
  (`np08-w01` … `np08-w13`, `np08-world01`, `np08-intro`).
- **Grid DOM order ≠ tile index for `nth=`:** downloads by `nth` grabbed the
  wrong tiles. Fetch images by media id instead (`img.src` `=s512-rw` →
  `=s0`), and pick video tiles in page code by filtering the
  `main [role=group]` list each time.
- **4 of 13 "1080p Upscaled" clicks silently did nothing.** Download, then
  match every clip to its walker by first frame (mean abs diff at 54×96;
  right one ~9–12, next ~17+) and re-download only the missing ones.
- **Uploading a frame** (the continuation's start) opens Flow's "Rights to
  use this image" agreement: Claude may not accept it; ask the user to
  click "I agree" (2026-12-09: they did).
- **TikTok scheduling (Reel 08, 2026-12-09):** the first batch's final
  "Schedule" click went to /content but the post never appeared (checked
  for 10 min). Re-running the whole batch worked (one copy, Dec 14 12:00).
  Always confirm the caption shows up in the content list after scheduling.
