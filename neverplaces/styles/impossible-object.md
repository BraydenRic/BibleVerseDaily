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

Files: `../reels/05/test/nb3-*.jpg`, `nb21-*.jpg`.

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
- Images (Nano Banana 3, x2 each): `reels/05/test/l2-globe-a.jpg` (picked:
  room, frosty window, village, candle; globe dead center, **green disc clean
  first try**), `l2-globe-b.jpg`; `l1-storm-b.jpg` (picked: lighthouse dead
  center, huge waves), `l1-storm-a.jpg`.
- Renderer `neverplaces/portal_reveal.py` + `reels/05/reveal.json`: finds the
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
- Still-storm test `reels/05/test/preview-still.mp4`: 11 s, frame-to-frame
  change smooth (max 9.4, median 7.1, step-size jumps ≤ 0.41: no jerks).
