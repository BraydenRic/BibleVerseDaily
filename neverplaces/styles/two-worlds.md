# Two Different Worlds (vertical story on "Two Different Worlds", song 25)

New template, asked for by the user 2026-12-09 ("1. That sounds good"): two
characters, each alone in their own world, while the song builds from
silence; on the drop the worlds join and they meet. First Reel: **the
Tanabata lovers** (Japanese legend: the weaver princess Orihime and the
cowherd Hikoboshi, kept apart by the River of Heaven, the Milky Way, meet
once a year on a bridge of magpies). It's a couple story, but the user also
said sendable Reels are being over-pushed, so later uses of the template
don't have to be couples (sun and moon, two cities, a whale and a bird).

## Song and cut points (the template: reuse exactly)

`sounds/25-two-different-worlds.m4a` (KoruSe & mzmff, audio
1168642204301389, 30.1 s clip, **speech-checked clean**). Measured
2026-12-09 (band charts + downbeat fit, scratch `downbeats.py`):
- No hard kicks. A steady **bar grid of 1.873 s (128.1 BPM) from 0.014 s**;
  every downbeat is marked by a short gap in the 300–2000 Hz band just
  before it, so a cut on the downbeat lands where the music "restarts".
  Measured downbeats: 0.01, 1.89, 3.83, 5.61, 7.49, 9.36, 11.24, 13.11,
  15.00, 16.86, 18.74, 20.61, 22.50, 24.36, 26.24 (fit residuals < 20 ms).
- 0–15 s: build from silence (piano/pads, a rising hiss from ~8 s).
- **15.00: the sub-bass cuts out** (tension). **16.86: the drop** (bass and
  highs come back). **18.74: everything at full power** to the end.

Cuts (song time, `song_start` 0): **0.0, 3.76, 7.50, 11.24, 13.11, 15.00,
16.86, 18.74, 20.61, end 25.2** (fade out 1.6 s). 9 slots:

| Slot | Length | Clip to generate | Story job |
|---|---|---|---|
| 1 | 3.76 | 4 s | hook: both worlds in one frame, apart |
| 2 | 3.74 | 4 s | world A, character A alone |
| 3 | 3.74 | 4 s | world B, character B alone |
| 4 | 1.87 | 3 s | close detail A (longing) |
| 5 | 1.89 | 3 s | close detail B (answer) |
| 6 | 1.86 | 3 s | bass out: the magic starts |
| 7 | 1.88 | 3 s | the drop: the worlds join |
| 8 | 1.87 | 3 s | they meet (close) |
| 9 | 4.59 | 5 s | long wide ending, fade |

Clip lengths follow the slots (user rule, 2026-12-09: never longer than
needed): 4+4+4+3+3+3+3+3+5 = 32 s × 3 credits = **96 credits** (Omni 1.2
Flash, 720p, x1).

## Reel 08 brief: Tanabata (2026-12-09)

- **Hook:** the first frame shows the impossible thing at once: a literal
  glowing river of stars flowing through the night sky between two floating
  lands, one warm (lanterns), one cool (moonlit rice terraces), a tiny
  figure on each bank, and one fine glowing **red thread** across the river
  (the red string of fate: the detail that pays off at the meeting).
- **Two worlds, opposite palettes:** hers = warm gold and rose, a floating
  pavilion on clouds full of paper lanterns, where she weaves starlight on a
  wooden loom. His = cool blue and silver, moonlit rice terraces on a
  floating island, fireflies, his white ox. One grade over everything at the
  end so they still match.
- **Characters** (kept identical with Nano Banana 3 reference images:
  generate each hero first, attach it as an ingredient to every later shot):
  - Orihime: young woman, long black hair in a loose low tie with a gold
    hairpin, flowing white-and-pale-pink layered silk robe with gold
    embroidered stars, a translucent shawl; red thread tied on her left
    little finger.
  - Hikoboshi: young man, short black hair, deep indigo cotton kimono with
    rolled sleeves, a straw hat hanging on his back; red thread tied on his
    right little finger.
- **Shots (9:16):**
  1. Wide hook (above).
  2. Her at the loom in the lantern pavilion, weaving glowing threads, she
     looks up across the river.
  3. Him in the moonlit terraces beside the white ox, fireflies, he looks up.
  4. Close-up: her hand, the red thread on her little finger glowing,
     running off into the stars.
  5. Close-up: his hand, the same thread tightening; he closes his fingers
     around it.
  6. Thousands of glowing magpies rising from both banks, swirling over the
     river of stars (bass out).
  7. The magpies form an arching bridge across the river; she steps onto it
     from her side, he from his (the drop).
  8. They meet at the top: hands clasped, the red thread glowing between
     their fingers, foreheads nearly touching.
  9. Wide: two silhouettes embracing on top of the glowing bird bridge, the
     river of stars below, paper lanterns drifting up; slow pull back, fade.
- **Caption idea:** "two different worlds, one red thread 🎋✨" + one line
  of the legend (they meet once a year on a bridge of magpies).

Self-critique against the checklist (`styles/README.md`):
- References: Instagram couldn't be opened this session (the permission
  check blocked reading the logged-in account), so the design rests on the
  song analysis and on the approved Snowman story recipe.
- Story: apart → longing → the thread → bridge → meeting → home: a real arc.
- Composition: wide / medium / close-up mix; low angle for the bridge; near
  foreground lanterns and rice stalks for depth.
- Risk: faces at medium distance can drift between shots; keep the
  meeting close-up on hands and profiles, not full frontal faces.
- Risk: the red thread must read at phone size: make it glow.

## Reel 08 built (2026-12-09), waiting for the user

- **Images** (Nano Banana 3, 9:16, 2K, x2): heroes first, text only
  (`08-her` = weaver at the loom, `08-him` = cowherd with the white ox),
  then every shot with the heroes attached as ingredients ("the exact same
  young man as in the first reference image…"). Identity held in every
  image. **Fault:** the text-only wide shots came out painterly next to the
  photoreal heroes; fixed by attaching the painterly hook as a third
  reference and asking to "recreate the first reference image as a
  photorealistic cinematic photograph, keeping its exact composition". The
  magpie swirl needed "real wildlife photography".
- Flow UI (2026-12-09): in "Add ingredients" and the Start-frame picker,
  **one click on a searched asset attaches it now** (was two). Tiles in the
  grid are 288x512 thumbnails (fine for a contact sheet), 2K via Download →
  "Original size (2K)". Rename an image on its edit page (the "Editable
  text" title box) so the pickers can find it ("08-1 hook" … "08-9 ending").
- **Clips** (Omni 1.2 Flash, Frames, 9:16, 720p, x1): 4+4+4+3+3+3+3+3+5 s
  = **96 credits**, all usable first time; 1080p upscales (free) arrive in
  ~20–40 s each.
- Build: `python -m neverplaces.build_cuts neverplaces/reels/08` →
  `preview.mp4` 1080x1920, 25.2 s, −17.0 LUFS. Cover = the meeting.
- **Fault (process):** this was a NEW template and went straight to video;
  the user's rule (2026-12-09): new templates stop after the images for
  their OK. Repeat Reels on a proven template go straight through.

## Verdict (user, 2026-12-09): dropped

"I just don't really know if it makes much sense and the song doesn't
really fit the vibe at all." Why, as far as we can tell: the story leans on
a legend most viewers don't know (red-thread close-ups and magpies read as
random without it), and "Two Different Worlds" is an EDM build that suits a
hype reveal, not a tender love story. Moved to
`experiments/08-tanabata/` (96 credits spent). Lessons: a story Reel must
read with zero background knowledge; match the song's mood to the story
before building (this song = energy/reveal, not romance). The template is
not proven; don't reuse it as is.
