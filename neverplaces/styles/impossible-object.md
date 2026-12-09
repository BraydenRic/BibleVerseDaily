# Impossible object (one surreal idea, one calm shot)

From the research (`../../docs/style-library.md`, S3, @predmet_ai: 73M / 24M
views): one clear impossible thing, readable in the first frame, clean and
minimal, one slow 8–14 s shot with a slow push, a 1–3 word caption + emoji,
a calm song. The user liked S3 samples on 2026-12-07.

## Reel 05 brief (2026-12-08), doubles as the Nano Banana 3 test

The user, the day Nano Banana 3 launched: "experiment with it and see the
difference real quick since it's free … by trying to create Reel 05".

- **Concepts tested:** (A) sky whales: a pod of glowing whales swimming
  through the night sky over a tiny snowy village (scale from lit windows
  and chimney smoke); (B) snow-globe lighthouse: a full-size lighthouse in a
  storm inside a snow globe on a frosted windowsill (the camera can start
  inside the storm and pull back to reveal the globe).
- **Why these:** impossible, not just pretty; winter-fitting for December
  without repeating Reel 02's Christmas worlds; one idea each.
- **Test:** the same prompt per concept on Nano Banana 2.1 and Nano Banana 3,
  9:16, x2 each (8 images, 0 credits); compare detail, realism, scale
  read, prompt following, artefacts, native resolution.

## Nano Banana 3 vs 2.1 (2026-12-08): same prompts, 9:16, x2 each

Files: `../experiments/05-snowglobe/test/nb3-*.jpg`, `nb21-*.jpg`.

| | Nano Banana 2.1 | **Nano Banana 3** |
|---|---|---|
| Look | saturated, glowing, a bit "AI illustration" | **photoreal**: whale skin with barnacles and scars, real glass with droplets and reflections |
| Anatomy / objects | whales smooth, one pair overlapping oddly | correct humpback shapes and fins |
| Composition | village close, globe smaller | wider, calmer; bigger globe, lighthouse with keeper's house |
| Prompt following | took "shallow depth of field" and "glowing bellies" literally | glow subtler, background town sharper than asked |
| Size | 1K original, 2K = upscale (≈60 s download) | **native 2K 1530×2720, instant "Original size (2K)" download**; 4K/8K upscales offered |
| Cost | 0 credits | 0 credits |

Verdict: **Nano Banana 3 is the default for never.places images** from now
on (realism is what makes an impossible thing land). If you want a dreamy
glow or strong blur, ask for it more strongly with NB3. Re-test with the
green-screen walker before using it for walkers (keying needs flat green
and soft rims).

## Reel 05 plan (2026-12-08): snow-globe reveal, user "sick, but the pull back has to be extremely clean and continuous"

- **One continuous pull-back:** close on a lighthouse in a violent winter
  storm (reads as real footage) → the camera pulls back → glass, reflections,
  the wooden base, a frosty windowsill in a cozy dark room: the storm was in
  a snow globe. Hold on the globe at the end. ~10–12 s, no text, no cuts.
- **The camera move is done in code, not by the AI** (Reel 03's renderer
  method, `infinite-zoom.md`): constant zoom speed, exact alignment, so it
  can't wobble or warp. Two levels: **L2** = the room with the globe at the
  exact center and the inside of the glass **flat #00FF00** (Reel 03's
  crystal-ball portal trick: clean 4/4); **L1** = the storm, shown through
  the green disc. Glass shine/edge added on top in code.
- **Motion:** only L1 is animated by Flow (Omni, camera locked: waves, beam,
  snow; 8 s = 24 credits). L2 stays a still (or a light locked-camera clip
  later if it needs life: candle flicker, snow outside).
- Images: Nano Banana 3, 9:16, x2 each. Credits on hand: 121.

### Built so far (2026-12-08 night)
- Images (Nano Banana 3, x2 each): `experiments/05-snowglobe/test/l2-globe-a.jpg` (picked:
  room, frosty window, village, candle; globe dead center, **green disc clean
  first try**), `l2-globe-b.jpg`; `l1-storm-b.jpg` (picked: lighthouse dead
  center, huge waves), `l1-storm-a.jpg`.
- Renderer `neverplaces/portal_reveal.py` + `experiments/05-snowglobe/reveal.json`: finds the
  green disc (centre, radius), maps the inner scene into it with a slight
  sphere refraction (`lens` 0.12), rim darkening + a reflection arc, and pulls
  the camera back about ONE fixed point with a smoothstep ease in log-zoom
  (hold 2.5 s, pull 6 s, hold 2.5 s). Frame 0 = the largest 9:16 rectangle
  inside the circle (`start_fill` 0.95): only storm. **5.5x pull-back.**
- Fault: first try started with the inner frame filling the screen, which
  already showed the whole globe (the circle is narrower than the inner
  frame). Starting inside the circle means ~2x enlargement of the inner
  scene, so the storm video must be downloaded at **4K Upscaled** (Flow
  offers 270p GIF / 720p / 1080p / 4K for videos).
- Still-storm test `experiments/05-snowglobe/test/preview-still.mp4`: 11 s, frame-to-frame
  change smooth (max 9.4, median 7.1, step-size jumps ≤ 0.41: no jerks).

## Reel 05 built (2026-12-08 night): the BOTTLED STORM (jar), not the globe

User, on the still-storm globe test: "has potential when it gets animated,
is this the best best u think"; then "u shouldn't even have presented me
with the option if u think it could be improved … take ur time" (standing
rule now: show only the best version).

**Why a jar, not a snow globe (measured):** the opening must be only storm,
so it starts with the largest 9:16 rectangle that fits INSIDE the portal. In
a round globe that rectangle is ~46% of the storm frame's width → the storm
clip shown 2.2x enlarged. Flow caps this plan at **1080p** (the **4K
Upscaled** download is greyed out for videos AND images on this plan,
2026-12-08), and 2.2x on Flow's upscale looked painted (stones, waves). A
tall straight jar is the phone's shape: 81% of the frame → 1.3x. Same idea
("a storm trapped in glass on a windowsill"), sharp opening, and every part
inside the glass is moving footage.

**Recipe that worked:**
1. Storm (inner): Nano Banana 3, "lone stone lighthouse … in the exact
   center … violent winter storm … seen straight on from sea level,
   symmetrical" → `test/l1-storm-b.jpg`. Flow video from it, Omni, 9:16,
   **10 s = 30 credits**: "Locked-off camera on a tripod, completely still …
   huge dark waves … explode white … the lamp's bright beam slowly sweeps …
   snow blows sideways … Sound: roaring wind, crashing waves, no music, no
   voices. No cuts." → `clips/storm.mp4` (locked, centred, with storm audio).
2. Room (outer): Nano Banana 3, "a tall, straight-sided cylindrical glass
   jar with a cork stopper … exact center … about one third of the frame
   height … body about 1.8 times as tall as wide … inside filled completely
   with flat, uniform pure green (#00FF00) … right up to the glass … a lit
   candle in a brass holder … frost … snowy village … Nothing else green" →
   `test/l2-jar-a.jpg` (pick 1 of 2: straight jar; the other was a
   shouldered bottle, 1:2.3, worse fit). Green came out clean first try.
3. Room clip from that still, Omni 8 s = 24 credits: "Locked-off camera …
   Nothing in the room moves except the candle … snow falls slowly outside
   the window. The glass jar stays perfectly still and its flat green inside
   stays exactly the same flat green" → `clips/room-jar.mp4`.
4. `python -m neverplaces.portal_reveal neverplaces/reels/05` (scratch venv)
   with `reveal.json`: `shape: cylinder` (bounding box of the green, sideways
   refraction `lens` 0.08, darker walls, a cool reflection streak left and a
   warm candle glint right, faded in over the first 30% of the pull so frame
   0 shows no glass), `inner_start` 0.8 / `inner_speed` 0.8 (slow-mo waves,
   the clip lasts exactly the Reel), timing 2.5 s hold / 6 s pull / 3 s hold
   = 11.5 s, 4.3x pull-back about one fixed point.
   **Room = cinemagraph:** the sharp 2K still everywhere, the clip only in
   `outer_clip_region` (everything above 63.5% of the height: window +
   candle, plus a circle round the candle holder), never on the jar/lid box.
   A motion map was tried first: 80% of the frame "moved" (AI texture boil);
   tightened it got patchy (sparse snow barely registers) → regions instead.
5. Sound (`sound` in reveal.json): the storm clip's own roar at full volume,
   cross-faded with a 320 Hz low-passed copy at −12 dB as the camera pulls
   out ("trapped behind glass"); the room clip's crackle (+4 dB) and the
   song (26 "snowfall", from −16 dB) rise with the pull; soft limiter;
   normalised to −16 LUFS (got −16.3); 1.2 s fade at the end.
6. Checks: 0 frames with chroma green; frame-to-frame change smooth (max
   9.96 mid-pull, median 3.16); a 1-per-second contact sheet.
- Faults fixed on the way: a green strip under the lid (the neck ring split
  the green into two regions: the mask now takes green inside the main
  region's box grown 15%); reflection streaks gave the glass away at frame 0
  (now faded in with the pull).
- Credits: storm 30 + globe room clip 24 (wasted when the globe was
  dropped; kept as `clips/room-globe.mp4`) + jar room clip 24 = **78**.
- Cover = the frame at 4.8 s (the corked jar filling the frame, storm
  inside); caption "Bottled storm ⛈️" + 5 tags.
- Preview `experiments/05-snowglobe/test/preview-jar.mp4`, 11.5 s; waiting for the user.

## v2 (2026-12-08 late): back to the SNOW GLOBE, clean song

User on the jar version: "kinda mid af … the snowglobe would've been better
and the audio is talking about event horizon in a black hole". Two causes:
1. **The song upload had a voice-over.** "Original sound" uploads of songs
   often carry someone talking (this one from a physics account). Claude
   can't listen, so: **`tools/speechcheck.py`** (faster-whisper "small",
   CPU, audio decoded with ffmpeg) now runs on every song and clip. It caught
   the black-hole voice-over word for word; 4 of 6 "snowfall" uploads had
   speech. Song 26 is now the speech-free @zhuanghongyiart upload (chroma
   match 0.70 to the song vs 0.53 for an unrelated one). The whole library
   was checked: only real lyrics (Airplane Mode, Runaway, shader).
2. **The jar was the wrong call** (it was technically sharper, but the
   user's taste wins: a snow globe is the magical object). The globe's
   sharpness problem was solved instead: Flow's **1080p upscale** enlarged
   2.2x looks painted; the **720p ORIGINAL** download enlarged with Lanczos
   to the on-screen size + unsharp mask (2 px, 60%) + film grain (σ 4.5 over
   the whole frame) looks photographic even at ~3.3x (`inner_sharpen`,
   `grain`; compared side by side on the same crop).
- Globe config (`reveal.json`; the jar one is `reveal-jar.json`):
  `clips/storm-720.mp4` from 0.8 s at 0.8x, `cover` 1.02, `lens` 0.12,
  start inside the circle (`start_fill` 0.95), glass rim darkening + upper-
  left reflection arc + a small warm candle glint on the rim (`glint`
  [12°, 0.9, 0.035]; at rho 0.74 it read as a light inside the storm), room
  cinemagraph from `clips/room-globe.mp4` (window above 55.3% of the height
  + a circle round the candle; the globe and its base always from the
  still), end on a 1.15x crop centred at x 0.545 / y 0.47 (the full frame
  left a big dark band under the globe; centred, the candle was cut in half).
  4.74x pull-back, 11.5 s, -16.4 LUFS, no speech, 0 green frames, no jumps.
- Cover = frame at 5.2 s (globe and base filling the frame); caption "A
  storm in a snow globe ❄️" + 5 tags.

## v3 (2026-12-08 night): sharp opening + music-box sound options

User on v2: "the resolution of it is horrible at least at the start and the
audio is mid af".
- **Detail transfer (`inner_detail`):** the lighthouse and rocks never move,
  and the Nano Banana 3 still they were animated from has ~2x the clip's
  real detail. The renderer adds the still's fine texture (the band finer
  than the 720p clip can show, σ 1.3 still px) onto the enlarged clip inside
  fixed regions (tower rect [0.415, 0.295, 0.595, 0.64], rocks ellipse
  [0.5, 0.68, 0.37, 0.065]), scaled by the clip's local brightness, backing
  off where the clip is >1.12x brighter than the still (spray, the beam
  flaring into the lens: at the first threshold 1.35 the railings were drawn
  over the glare), much darker, or near white. Camera checked locked first
  (phase correlation: 0 px shift all clip long). Result: stone blocks,
  railings, icicles crisp at the opening. Sky and sea stay clip-only (they
  move; a still's texture there would look like dirt on the lens).
- **Sound:** a snow globe is a music box, so the storm roars alone for
  2.3 s, then gets muffled while a music-box-like melody comes in (`song_at`
  2.3, `song_fade_in` 1.5, `song_start_db` -8, each song pre-balanced to
  ~-16 LUFS by `gain_db`). Three options rendered with `--remux` (sound only,
  same picture): A Hedwig's Theme (celesta), B Once Upon a December (piano),
  C a real music-box lullaby; configs in `experiments/05-snowglobe/sound-options/`. All three
  speech-checked clean, 0 green frames, -16.2..-16.3 LUFS. Waiting for the
  user's pick.

## Verdict on the snow-globe/jar reveal (user, 2026-12-08 night): "mid ass reel"

"The waves audio is just mid and the resolution isn't fixed." Dropped.
**Lesson (the root cause, not the symptoms):** Flow video is ~720p of real
detail on this plan (4K locked). A shot that starts *inside* a small object
must enlarge the clip 2–3x, and no amount of upscaling, sharpening, grain or
detail transfer makes that look right to the user. Design shots so every
AI clip is shown at about its own size (≤1.3x): one slow push-in on a full
frame, cuts between full frames, or code camera moves that only *shrink*
the clip. Don't build a concept that fights the tool's resolution, and
don't lean on AI-generated ambient sound (the storm roar) as the payoff.
Hours spent: ~4; credits: 78 (storm 30, two room clips 24 + 24).
The renderer (`neverplaces/portal_reveal.py`) still works for shots that
pull back from a FULL-frame scene (it shrinks, never enlarges).
